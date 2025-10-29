#!/usr/bin/env python3
"""
任务工作流服务
实现状态机与规则引擎，支持可配置的工作流规则
"""

import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
from datetime import datetime
import asyncpg

logger = logging.getLogger(__name__)

class TaskState(Enum):
    """任务状态枚举"""
    TODO = "todo"
    DOING = "doing"
    REVIEW = "review"
    DONE = "done"
    BLOCKED = "blocked"

class TransitionResult(Enum):
    """状态转移结果"""
    SUCCESS = "success"
    INVALID_TRANSITION = "invalid_transition"
    CONDITIONS_NOT_MET = "conditions_not_met"
    PERMISSION_DENIED = "permission_denied"
    RULE_ERROR = "rule_error"

@dataclass
class StateTransition:
    """状态转移定义"""
    from_state: TaskState
    to_state: TaskState
    conditions: Dict[str, Any]
    actions: Dict[str, Any]
    required_roles: List[str]

@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    result_type: TransitionResult
    message: str
    failed_conditions: List[str]
    missing_permissions: List[str]

@dataclass
class TransitionContext:
    """状态转移上下文"""
    task_id: int
    from_state: TaskState
    to_state: TaskState
    user_id: int
    user_role: str
    task_data: Dict[str, Any]
    additional_data: Dict[str, Any]

class TaskWorkflowService:
    """任务工作流服务"""

    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.state_transitions = {}
        self.workflow_rules = {}

    async def initialize(self):
        """初始化工作流服务"""
        await self._load_default_workflow()
        await self._load_custom_rules()

    async def _load_default_workflow(self):
        """加载默认工作流配置"""
        # 默认状态转移规则
        self.state_transitions = {
            (TaskState.TODO, TaskState.DOING): StateTransition(
                from_state=TaskState.TODO,
                to_state=TaskState.DOING,
                conditions={
                    "assignee_required": True,
                    "estimate_hours_min": 0.1,
                    "blocked_by_empty": True
                },
                actions={
                    "set_started_at": True,
                    "notifications": ["task_started"],
                    "update_sprint": True
                },
                required_roles=["assignee", "pm", "tech_lead"]
            ),
            (TaskState.DOING, TaskState.REVIEW): StateTransition(
                from_state=TaskState.DOING,
                to_state=TaskState.REVIEW,
                conditions={
                    "completion_percentage_min": 90,
                    "code_review_required": True,
                    "test_coverage_min": 80,
                    "work_logged": True
                },
                actions={
                    "set_review_started_at": True,
                    "notifications": ["ready_for_review"],
                    "assign_reviewers": True
                },
                required_roles=["assignee", "pm", "tech_lead"]
            ),
            (TaskState.REVIEW, TaskState.DONE): StateTransition(
                from_state=TaskState.REVIEW,
                to_state=TaskState.DONE,
                conditions={
                    "review_approved": True,
                    "all_tests_passed": True,
                    "documentation_complete": True
                },
                actions={
                    "set_completed_at": True,
                    "notifications": ["task_completed"],
                    "update_metrics": True,
                    "archive_task": False
                },
                required_roles=["reviewer", "pm", "tech_lead"]
            ),
            (TaskState.TODO, TaskState.BLOCKED): StateTransition(
                from_state=TaskState.TODO,
                to_state=TaskState.BLOCKED,
                conditions={
                    "block_reason_required": True
                },
                actions={
                    "set_blocked_at": True,
                    "notifications": ["task_blocked"]
                },
                required_roles=["assignee", "pm", "tech_lead"]
            ),
            (TaskState.DOING, TaskState.BLOCKED): StateTransition(
                from_state=TaskState.DOING,
                to_state=TaskState.BLOCKED,
                conditions={
                    "block_reason_required": True
                },
                actions={
                    "set_blocked_at": True,
                    "notifications": ["task_blocked"],
                    "pause_work": True
                },
                required_roles=["assignee", "pm", "tech_lead"]
            ),
            (TaskState.BLOCKED, TaskState.TODO): StateTransition(
                from_state=TaskState.BLOCKED,
                to_state=TaskState.TODO,
                conditions={
                    "block_resolved": True
                },
                actions={
                    "clear_blocked_at": True,
                    "notifications": ["task_unblocked"]
                },
                required_roles=["assignee", "pm", "tech_lead"]
            ),
            (TaskState.BLOCKED, TaskState.DOING): StateTransition(
                from_state=TaskState.BLOCKED,
                to_state=TaskState.DOING,
                conditions={
                    "block_resolved": True,
                    "assignee_assigned": True
                },
                actions={
                    "clear_blocked_at": True,
                    "set_started_at": True,
                    "notifications": ["task_resumed"]
                },
                required_roles=["assignee", "pm", "tech_lead"]
            ),
            # 允许从任何状态回到 TODO（重新开始）
            (TaskState.DOING, TaskState.TODO): StateTransition(
                from_state=TaskState.DOING,
                to_state=TaskState.TODO,
                conditions={},
                actions={
                    "reset_started_at": True,
                    "notifications": ["task_reset"]
                },
                required_roles=["pm", "tech_lead"]
            ),
            (TaskState.REVIEW, TaskState.DOING): StateTransition(
                from_state=TaskState.REVIEW,
                to_state=TaskState.DOING,
                conditions={
                    "review_rejected": True,
                    "feedback_required": True
                },
                actions={
                    "set_review_rejected_at": True,
                    "notifications": ["review_rejected"]
                },
                required_roles=["reviewer", "pm", "tech_lead"]
            )
        }

        logger.info(f"加载了 {len(self.state_transitions)} 个默认状态转移规则")

    async def _load_custom_rules(self):
        """从数据库加载自定义规则"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT * FROM task_workflow_rule
                    WHERE is_active = true
                    ORDER BY priority DESC
                """)

                for row in rows:
                    rule_key = f"{row['rule_type']}_{row['id']}"
                    self.workflow_rules[rule_key] = {
                        'id': row['id'],
                        'name': row['name'],
                        'type': row['rule_type'],
                        'priority': row['priority'],
                        'conditions': json.loads(row['conditions']),
                        'actions': json.loads(row['actions']),
                        'required_roles': row['required_roles']
                    }

                logger.info(f"加载了 {len(self.workflow_rules)} 个自定义工作流规则")

        except Exception as e:
            logger.error(f"加载自定义规则失败: {e}")

    async def validate_transition(
        self,
        context: TransitionContext
    ) -> ValidationResult:
        """
        验证状态转移

        Args:
            context: 状态转移上下文

        Returns:
            ValidationResult: 验证结果
        """
        try:
            # 1. 检查状态转移是否有效
            transition_key = (context.from_state, context.to_state)
            if transition_key not in self.state_transitions:
                return ValidationResult(
                    is_valid=False,
                    result_type=TransitionResult.INVALID_TRANSITION,
                    message=f"无效的状态转移: {context.from_state.value} -> {context.to_state.value}",
                    failed_conditions=[],
                    missing_permissions=[]
                )

            transition = self.state_transitions[transition_key]

            # 2. 检查权限
            permission_result = await self._check_permissions(context, transition)
            if not permission_result:
                return ValidationResult(
                    is_valid=False,
                    result_type=TransitionResult.PERMISSION_DENIED,
                    message=f"权限不足，需要角色: {', '.join(transition.required_roles)}",
                    failed_conditions=[],
                    missing_permissions=transition.required_roles
                )

            # 3. 检查条件
            condition_result = await self._check_conditions(context, transition)
            if not condition_result[0]:
                return ValidationResult(
                    is_valid=False,
                    result_type=TransitionResult.CONDITIONS_NOT_MET,
                    message=f"条件不满足: {', '.join(condition_result[1])}",
                    failed_conditions=condition_result[1],
                    missing_permissions=[]
                )

            # 4. 检查自定义规则
            custom_rule_result = await self._check_custom_rules(context)
            if not custom_rule_result[0]:
                return ValidationResult(
                    is_valid=False,
                    result_type=TransitionResult.CONDITIONS_NOT_MET,
                    message=f"自定义规则不满足: {', '.join(custom_rule_result[1])}",
                    failed_conditions=custom_rule_result[1],
                    missing_permissions=[]
                )

            return ValidationResult(
                is_valid=True,
                result_type=TransitionResult.SUCCESS,
                message="状态转移验证通过",
                failed_conditions=[],
                missing_permissions=[]
            )

        except Exception as e:
            logger.error(f"状态转移验证失败: {e}")
            return ValidationResult(
                is_valid=False,
                result_type=TransitionResult.RULE_ERROR,
                message=f"规则执行错误: {str(e)}",
                failed_conditions=[],
                missing_permissions=[]
            )

    async def execute_transition(
        self,
        context: TransitionContext
    ) -> Tuple[bool, str]:
        """
        执行状态转移

        Args:
            context: 状态转移上下文

        Returns:
            Tuple[bool, str]: (是否成功, 消息)
        """
        try:
            # 1. 验证转移
            validation = await self.validate_transition(context)
            if not validation.is_valid:
                return False, validation.message

            # 2. 获取转移定义
            transition_key = (context.from_state, context.to_state)
            transition = self.state_transitions[transition_key]

            # 3. 执行数据库更新
            success = await self._execute_database_update(context, transition)
            if not success:
                return False, "数据库更新失败"

            # 4. 执行动作
            await self._execute_actions(context, transition)

            # 5. 记录状态转移历史
            await self._record_transition_history(context, transition)

            logger.info(f"任务 {context.task_id} 状态转移成功: {context.from_state.value} -> {context.to_state.value}")
            return True, "状态转移成功"

        except Exception as e:
            logger.error(f"执行状态转移失败: {e}")
            return False, f"执行失败: {str(e)}"

    async def _check_permissions(
        self,
        context: TransitionContext,
        transition: StateTransition
    ) -> bool:
        """检查权限"""
        # 获取用户在项目中的角色
        try:
            async with self.db_pool.acquire() as conn:
                user_roles = await conn.fetchval("""
                    SELECT roles FROM project_members
                    WHERE project_id = $1 AND user_id = $2
                """, context.task_data.get('project_id'), context.user_id)

                if not user_roles:
                    user_roles = []

            # 检查是否有必需的角色
            user_role_list = json.loads(user_roles) if isinstance(user_roles, str) else user_roles
            user_role_list.append(context.user_role)  # 添加上下文中的角色

            return any(role in transition.required_roles for role in user_role_list)

        except Exception as e:
            logger.error(f"权限检查失败: {e}")
            return False

    async def _check_conditions(
        self,
        context: TransitionContext,
        transition: StateTransition
    ) -> Tuple[bool, List[str]]:
        """检查条件"""
        failed_conditions = []

        for condition_name, condition_value in transition.conditions.items():
            try:
                if not await self._evaluate_condition(
                    condition_name, condition_value, context
                ):
                    failed_conditions.append(condition_name)
            except Exception as e:
                logger.error(f"条件评估失败 {condition_name}: {e}")
                failed_conditions.append(f"{condition_name}(评估错误)")

        return len(failed_conditions) == 0, failed_conditions

    async def _evaluate_condition(
        self,
        condition_name: str,
        condition_value: Any,
        context: TransitionContext
    ) -> bool:
        """评估单个条件"""
        task_data = context.task_data

        if condition_name == "assignee_required":
            return task_data.get('assignee_id') is not None

        elif condition_name == "estimate_hours_min":
            return float(task_data.get('estimate_hours', 0)) >= float(condition_value)

        elif condition_name == "blocked_by_empty":
            blocked_by = task_data.get('blocked_by_ids', [])
            return len(blocked_by) == 0

        elif condition_name == "completion_percentage_min":
            # 简化计算：基于已用工时和预估工时
            estimate_hours = float(task_data.get('estimate_hours', 1))
            spend_hours = float(task_data.get('spend_hours', 0))
            if estimate_hours <= 0:
                return False
            completion_pct = min((spend_hours / estimate_hours) * 100, 100)
            return completion_pct >= float(condition_value)

        elif condition_name == "code_review_required":
            # 检查是否有代码审查记录
            async with self.db_pool.acquire() as conn:
                review_count = await conn.fetchval("""
                    SELECT COUNT(*) FROM task_reviews
                    WHERE task_id = $1 AND status = 'approved'
                """, context.task_id)
                return review_count > 0 if condition_value else True

        elif condition_name == "test_coverage_min":
            # 简化处理：假设测试覆盖率满足要求
            return True  # 实际应该从测试系统获取

        elif condition_name == "work_logged":
            # 检查是否有工时记录
            async with self.db_pool.acquire() as conn:
                time_log_count = await conn.fetchval("""
                    SELECT COUNT(*) FROM task_time_log
                    WHERE task_id = $1
                """, context.task_id)
                return time_log_count > 0

        elif condition_name == "review_approved":
            # 检查审查是否通过
            async with self.db_pool.acquire() as conn:
                approval_status = await conn.fetchval("""
                    SELECT status FROM task_reviews
                    WHERE task_id = $1
                    ORDER BY created_at DESC
                    LIMIT 1
                """, context.task_id)
                return approval_status == 'approved'

        elif condition_name == "all_tests_passed":
            # 简化处理：假设测试通过
            return True  # 实际应该从CI/CD系统获取

        elif condition_name == "documentation_complete":
            # 检查文档是否完整
            return bool(task_data.get('description_md'))

        elif condition_name == "block_reason_required":
            return bool(context.additional_data.get('block_reason'))

        elif condition_name == "block_resolved":
            # 检查阻塞是否已解决
            return not bool(task_data.get('blocked_by_ids'))

        elif condition_name == "assignee_assigned":
            return task_data.get('assignee_id') is not None

        elif condition_name == "review_rejected":
            # 检查审查是否被拒绝
            async with self.db_pool.acquire() as conn:
                rejection_status = await conn.fetchval("""
                    SELECT status FROM task_reviews
                    WHERE task_id = $1
                    ORDER BY created_at DESC
                    LIMIT 1
                """, context.task_id)
                return rejection_status == 'rejected'

        elif condition_name == "feedback_required":
            return bool(context.additional_data.get('review_feedback'))

        else:
            logger.warning(f"未知条件类型: {condition_name}")
            return True  # 未知条件默认通过

    async def _check_custom_rules(
        self,
        context: TransitionContext
    ) -> Tuple[bool, List[str]]:
        """检查自定义规则"""
        failed_rules = []

        for rule_key, rule in self.workflow_rules.items():
            if rule['type'] == 'state_transition':
                # 检查规则是否适用于当前转移
                conditions = rule['conditions']
                if (conditions.get('from_state') == context.from_state.value and
                    conditions.get('to_state') == context.to_state.value):

                    # 评估规则条件
                    rule_conditions = conditions.get('conditions', {})
                    for condition_name, condition_value in rule_conditions.items():
                        try:
                            if not await self._evaluate_condition(
                                condition_name, condition_value, context
                            ):
                                failed_rules.append(f"规则:{rule['name']}:{condition_name}")
                        except Exception as e:
                            logger.error(f"自定义规则评估失败 {rule_key}:{condition_name}: {e}")
                            failed_rules.append(f"规则:{rule['name']}:{condition_name}(错误)")

        return len(failed_rules) == 0, failed_rules

    async def _execute_database_update(
        self,
        context: TransitionContext,
        transition: StateTransition
    ) -> bool:
        """执行数据库更新"""
        try:
            async with self.db_pool.acquire() as conn:
                async with conn.transaction():
                    # 更新任务状态
                    await conn.execute("""
                        UPDATE task_item
                        SET state = $1, updated_at = NOW(), updated_by = $2
                        WHERE id = $3
                    """, context.to_state.value, context.user_id, context.task_id)

                    # 更新特定字段
                    if context.to_state == TaskState.DOING:
                        await conn.execute("""
                            UPDATE task_item
                            SET started_at = NOW()
                            WHERE id = $1 AND started_at IS NULL
                        """, context.task_id)

                    elif context.to_state == TaskState.BLOCKED:
                        block_reason = context.additional_data.get('block_reason', '')
                        await conn.execute("""
                            UPDATE task_item
                            SET blocked_at = NOW(), block_reason = $1
                            WHERE id = $1
                        """, block_reason, context.task_id)

                    elif context.to_state == TaskState.DONE:
                        await conn.execute("""
                            UPDATE task_item
                            SET completed_at = NOW(), completed_by = $1
                            WHERE id = $2 AND completed_at IS NULL
                        """, context.user_id, context.task_id)

            return True

        except Exception as e:
            logger.error(f"数据库更新失败: {e}")
            return False

    async def _execute_actions(
        self,
        context: TransitionContext,
        transition: StateTransition
    ):
        """执行转移动作"""
        try:
            for action_name, action_config in transition.actions.items():
                if action_name == "notifications":
                    await self._send_notifications(context, action_config)

                elif action_name == "assign_reviewers":
                    await self._assign_reviewers(context, action_config)

                elif action_name == "update_metrics":
                    await self._update_metrics(context, action_config)

                elif action_name == "update_sprint":
                    await self._update_sprint(context, action_config)

        except Exception as e:
            logger.error(f"执行动作失败: {e}")

    async def _send_notifications(self, context: TransitionContext, notification_types: List[str]):
        """发送通知"""
        for notification_type in notification_types:
            try:
                # 这里应该集成通知服务
                logger.info(f"发送通知 {notification_type}: 任务 {context.task_id} 状态变更为 {context.to_state.value}")

            except Exception as e:
                logger.error(f"发送通知失败 {notification_type}: {e}")

    async def _assign_reviewers(self, context: TransitionContext, config: bool):
        """分配审查员"""
        if not config:
            return

        try:
            async with self.db_pool.acquire() as conn:
                # 查找合适的审查员（基于技能匹配）
                reviewers = await conn.fetch("""
                    SELECT mp.user_id, u.username, u.full_name
                    FROM member_profile mp
                    JOIN users u ON mp.user_id = u.id
                    WHERE mp.user_id != $1
                    AND mp.availability_percentage > 20
                    ORDER BY mp.quality_score DESC
                    LIMIT 2
                """, context.task_data.get('assignee_id'))

                for reviewer in reviewers:
                    await conn.execute("""
                        INSERT INTO task_assignments (task_id, user_id, role, assigned_at, assigned_by)
                        VALUES ($1, $2, 'reviewer', NOW(), $3)
                        ON CONFLICT (task_id, user_id, role) DO NOTHING
                    """, context.task_id, reviewer['user_id'], context.user_id)

        except Exception as e:
            logger.error(f"分配审查员失败: {e}")

    async def _update_metrics(self, context: TransitionContext, config: bool):
        """更新指标"""
        if not config:
            return

        try:
            # 更新项目指标、团队成员指标等
            logger.info(f"更新指标: 任务 {context.task_id} 完成状态变更")

        except Exception as e:
            logger.error(f"更新指标失败: {e}")

    async def _update_sprint(self, context: TransitionContext, config: bool):
        """更新冲刺信息"""
        if not config:
            return

        try:
            # 如果任务有关联的冲刺，更新冲刺统计
            sprint_id = context.task_data.get('sprint_id')
            if sprint_id:
                async with self.db_pool.acquire() as conn:
                    await conn.execute("""
                        UPDATE sprint SET updated_at = NOW()
                        WHERE id = $1
                    """, sprint_id)

        except Exception as e:
            logger.error(f"更新冲刺失败: {e}")

    async def _record_transition_history(
        self,
        context: TransitionContext,
        transition: StateTransition
    ):
        """记录状态转移历史"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO task_state_history
                    (task_id, from_state, to_state, changed_by, changed_at, reason, metadata)
                    VALUES ($1, $2, $3, $4, NOW(), $5, $6)
                """, context.task_id, context.from_state.value, context.to_state.value,
                     context.user_id, context.additional_data.get('reason', ''),
                     json.dumps(context.additional_data))

        except Exception as e:
            logger.error(f"记录状态转移历史失败: {e}")

    async def get_available_transitions(
        self,
        task_id: int,
        user_id: int,
        user_role: str
    ) -> List[Dict[str, Any]]:
        """获取可用的状态转移"""
        try:
            # 获取任务当前状态
            async with self.db_pool.acquire() as conn:
                task_data = await conn.fetchrow("""
                    SELECT * FROM task_item WHERE id = $1
                """, task_id)

                if not task_data:
                    return []

            current_state = TaskState(task_data['state'])
            available_transitions = []

            # 查找所有可能的转移
            for (from_state, to_state), transition in self.state_transitions.items():
                if from_state == current_state:
                    context = TransitionContext(
                        task_id=task_id,
                        from_state=from_state,
                        to_state=to_state,
                        user_id=user_id,
                        user_role=user_role,
                        task_data=dict(task_data),
                        additional_data={}
                    )

                    # 快速验证权限和条件
                    permission_ok = await self._check_permissions(context, transition)
                    if permission_ok:
                        condition_check = await self._check_conditions(context, transition)
                        if condition_check[0]:
                            available_transitions.append({
                                'from_state': from_state.value,
                                'to_state': to_state.value,
                                'description': self._get_transition_description(from_state, to_state)
                            })

            return available_transitions

        except Exception as e:
            logger.error(f"获取可用转移失败: {e}")
            return []

    def _get_transition_description(self, from_state: TaskState, to_state: TaskState) -> str:
        """获取状态转移描述"""
        descriptions = {
            (TaskState.TODO, TaskState.DOING): "开始执行任务",
            (TaskState.DOING, TaskState.REVIEW): "提交审查",
            (TaskState.REVIEW, TaskState.DONE): "完成任务",
            (TaskState.TODO, TaskState.BLOCKED): "阻塞任务",
            (TaskState.DOING, TaskState.BLOCKED): "阻塞进行中的任务",
            (TaskState.BLOCKED, TaskState.TODO): "解除阻塞，重新回到待办",
            (TaskState.BLOCKED, TaskState.DOING): "解除阻塞，继续执行",
            (TaskState.DOING, TaskState.TODO): "重置任务到待办状态",
            (TaskState.REVIEW, TaskState.DOING): "审查未通过，返回执行"
        }
        return descriptions.get((from_state, to_state), f"{from_state.value} -> {to_state.value}")