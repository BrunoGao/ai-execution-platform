#!/usr/bin/env python3
"""
需求管理集成服务
与REQ-EPIC-TASK-001需求管理系统的联动集成
"""

import json
import logging
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import asyncpg

from .task_decomposition_service import TaskDecompositionService
from .task_assignment_service import TaskAssignmentService
from .websocket_service import get_websocket_service

logger = logging.getLogger(__name__)

@dataclass
class RequirementTaskLink:
    """需求任务关联"""
    requirement_id: str
    task_ids: List[int]
    completion_percentage: float
    created_at: datetime
    updated_at: datetime

@dataclass
class RequirementStatusUpdate:
    """需求状态更新"""
    requirement_id: str
    old_status: str
    new_status: str
    reason: str
    updated_by: int
    affected_task_ids: List[int]

class RequirementIntegrationService:
    """需求管理集成服务"""

    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.decomposition_service = None
        self.assignment_service = None

    async def initialize(self):
        """初始化服务"""
        self.decomposition_service = TaskDecompositionService(db_pool)
        await self.decomposition_service.initialize()

        self.assignment_service = TaskAssignmentService(db_pool)
        await self.assignment_service.initialize()

        logger.info("需求管理集成服务初始化完成")

    async def process_requirement_creation(
        self,
        requirement_id: str,
        requirement_data: Dict[str, Any]
    ) -> bool:
        """
        处理需求创建事件
        当新需求创建时，自动分析并准备任务分解
        """
        try:
            logger.info(f"处理需求创建事件: {requirement_id}")

            # 提取需求关键信息
            analysis_result = await self._analyze_requirement(requirement_data)

            # 保存需求分析结果
            await self._save_requirement_analysis(requirement_id, analysis_result)

            # 根据需求复杂度决定是否自动分解
            if self._should_auto_decompose(requirement_data, analysis_result):
                await self._auto_decompose_requirement(requirement_id, requirement_data)

            # 发送通知
            await self._notify_requirement_processed(requirement_id, "created")

            return True

        except Exception as e:
            logger.error(f"处理需求创建失败 {requirement_id}: {e}")
            return False

    async def process_requirement_update(
        self,
        requirement_id: str,
        old_data: Dict[str, Any],
        new_data: Dict[str, Any],
        changed_fields: List[str]
    ) -> bool:
        """
        处理需求更新事件
        当需求变更时，同步更新相关任务
        """
        try:
            logger.info(f"处理需求更新事件: {requirement_id}, 变更字段: {changed_fields}")

            # 检查是否需要重新分解
            if self._should_redecompose(changed_fields, old_data, new_data):
                await self._handle_requirement_redecomposition(requirement_id, new_data)

            # 更新相关任务的优先级和标签
            await self._sync_task_metadata(requirement_id, new_data)

            # 发送通知
            await self._notify_requirement_processed(requirement_id, "updated")

            return True

        except Exception as e:
            logger.error(f"处理需求更新失败 {requirement_id}: {e}")
            return False

    async def process_requirement_status_change(
        self,
        requirement_id: str,
        old_status: str,
        new_status: str,
        changed_by: int,
        reason: str = ""
    ) -> bool:
        """
        处理需求状态变更事件
        同步任务状态和工作流
        """
        try:
            logger.info(f"处理需求状态变更: {requirement_id} {old_status} -> {new_status}")

            # 获取需求关联的任务
            linked_tasks = await self._get_requirement_tasks(requirement_id)

            # 根据需求状态调整任务状态
            status_update = await self._sync_task_statuses(
                linked_tasks, old_status, new_status, changed_by
            )

            # 更新需求-任务关联记录
            await self._update_requirement_task_link(requirement_id, status_update)

            # 发送WebSocket通知
            ws_service = get_websocket_service()
            if ws_service:
                await ws_service.notify_system_message(
                    f"需求 {requirement_id} 状态变更为 {new_status}",
                    "info",
                    [task.assignee_id for task in linked_tasks if task.assignee_id]
                )

            return True

        except Exception as e:
            logger.error(f"处理需求状态变更失败 {requirement_id}: {e}")
            return False

    async def auto_decompose_requirement(
        self,
        requirement_id: str,
        options: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        自动分解需求为任务
        支持手动触发和自动触发
        """
        try:
            # 获取需求详情
            requirement_data = await self._get_requirement_details(requirement_id)
            if not requirement_data:
                raise ValueError(f"需求不存在: {requirement_id}")

            logger.info(f"开始自动分解需求: {requirement_id}")

            # 执行任务分解
            decomposition_result = await self.decomposition_service.decompose_requirement(
                requirement_id=requirement_id,
                requirement_title=requirement_data.get('title', ''),
                requirement_description=requirement_data.get('description', ''),
                complexity_score=requirement_data.get('complexity_score', 2.0),
                category=requirement_data.get('category', 'general'),
                max_tasks=options.get('max_tasks', 8) if options else 8
            )

            # 创建任务记录
            created_tasks = await self._create_tasks_from_decomposition(
                requirement_id, decomposition_result
            )

            # 保存需求-任务关联
            await self._save_requirement_task_link(requirement_id, created_tasks)

            # 生成智能分配建议（如果需要）
            if options and options.get('suggest_assignment', False):
                assignment_suggestions = await self._generate_assignment_suggestions(created_tasks)

            # 更新需求状态
            await self._update_requirement_status_after_decomposition(
                requirement_id, decomposition_result
            )

            # 发送通知
            await self._notify_decomposition_completed(requirement_id, decomposition_result)

            result = {
                "requirement_id": requirement_id,
                "decomposition_result": decomposition_result,
                "created_tasks": len(created_tasks),
                "task_ids": [task["id"] for task in created_tasks],
                "assignment_suggestions": assignment_suggestions if options and options.get('suggest_assignment') else None
            }

            logger.info(f"需求分解完成: {requirement_id}, 生成 {len(created_tasks)} 个任务")
            return result

        except Exception as e:
            logger.error(f"自动分解需求失败 {requirement_id}: {e}")
            raise

    async def get_requirement_task_summary(self, requirement_id: str) -> Dict[str, Any]:
        """
        获取需求任务汇总信息
        """
        try:
            # 获取需求详情
            requirement_data = await self._get_requirement_details(requirement_id)
            if not requirement_data:
                return {"error": "需求不存在"}

            # 获取关联任务
            tasks = await self._get_requirement_tasks(requirement_id)

            # 计算统计信息
            summary = self._calculate_task_summary(tasks)

            # 获取工作负载分布
            workload_distribution = await self._get_workload_distribution(tasks)

            # 获取时间线信息
            timeline = await self._get_requirement_timeline(requirement_id, tasks)

            return {
                "requirement": requirement_data,
                "task_summary": summary,
                "workload_distribution": workload_distribution,
                "timeline": timeline,
                "generated_at": datetime.utcnow().isoformat()
            }

        except Exception as e:
            logger.error(f"获取需求任务汇总失败 {requirement_id}: {e}")
            return {"error": str(e)}

    async def sync_requirement_completion(self, requirement_id: str) -> bool:
        """
        同步需求完成状态
        当所有相关任务完成时，自动将需求标记为完成
        """
        try:
            tasks = await self._get_requirement_tasks(requirement_id)

            # 检查是否所有任务都已完成
            completed_tasks = [task for task in tasks if task['state'] == 'done']
            total_tasks = len(tasks)

            if total_tasks == 0:
                return False

            completion_percentage = len(completed_tasks) / total_tasks

            # 更新需求完成度
            await self._update_requirement_completion(requirement_id, completion_percentage)

            # 如果全部完成，更新需求状态
            if completion_percentage == 1.0:
                await self._mark_requirement_completed(requirement_id)

                # 发送完成通知
                ws_service = get_websocket_service()
                if ws_service:
                    await ws_service.notify_system_message(
                        f"需求 {requirement_id} 已完成！",
                        "success"
                    )

            return True

        except Exception as e:
            logger.error(f"同步需求完成状态失败 {requirement_id}: {e}")
            return False

    # 私有方法

    async def _analyze_requirement(self, requirement_data: Dict[str, Any]) -> Dict[str, Any]:
        """分析需求"""
        return {
            "complexity_indicators": self._extract_complexity_indicators(requirement_data),
            "estimated_effort": self._estimate_effort(requirement_data),
            "skill_requirements": self._extract_skill_requirements(requirement_data),
            "recommended_approach": self._recommend_approach(requirement_data)
        }

    def _extract_complexity_indicators(self, requirement_data: Dict[str, Any]) -> Dict[str, Any]:
        """提取复杂度指标"""
        title = requirement_data.get('title', '').lower()
        description = requirement_data.get('description', '').lower()

        indicators = {
            "has_integration": any(keyword in description for keyword in ['集成', '接口', 'api', 'integration']),
            "has_database": any(keyword in description for keyword in ['数据库', '存储', 'database', 'storage']),
            "has_ui": any(keyword in description for keyword in ['界面', 'ui', '前端', '界面']),
            "has_security": any(keyword in description for keyword in ['安全', '权限', '认证', 'security']),
            "has_performance": any(keyword in description for keyword in ['性能', '优化', 'performance']),
            "word_count": len(description.split()),
            "entity_count": len(set([word for word in description.split() if word.isalpha() and len(word) > 5]))
        }

        return indicators

    def _estimate_effort(self, requirement_data: Dict[str, Any]) -> Dict[str, Any]:
        """估算工作量"""
        indicators = self._extract_complexity_indicators(requirement_data)

        # 基础工时（小时）
        base_hours = 16

        # 复杂度因子
        complexity_factors = {
            "has_integration": 1.5,
            "has_database": 1.3,
            "has_ui": 1.4,
            "has_security": 1.6,
            "has_performance": 1.8
        }

        total_factor = 1.0
        for indicator, factor in complexity_factors.items():
            if indicators[indicator]:
                total_factor *= factor

        estimated_hours = base_hours * total_factor

        return {
            "base_hours": base_hours,
            "complexity_factor": total_factor,
            "estimated_hours": estimated_hours,
            "estimated_days": estimated_hours / 8
        }

    def _extract_skill_requirements(self, requirement_data: Dict[str, Any]) -> List[str]:
        """提取技能要求"""
        title = requirement_data.get('title', '')
        description = requirement_data.get('description', '')
        text = (title + ' ' + description).lower()

        skill_keywords = {
            'python': ['python', 'django', 'flask', 'fastapi'],
            'javascript': ['javascript', 'js', 'node', 'react', 'vue', 'angular'],
            'database': ['数据库', 'sql', 'mysql', 'postgresql', 'mongodb'],
            'api': ['api', '接口', 'rest', 'graphql'],
            'ui': ['ui', '界面', '前端', 'css', 'html'],
            'testing': ['测试', 'test', '质量', 'qa'],
            'devops': ['部署', 'devops', 'docker', 'kubernetes'],
            'security': ['安全', '权限', '认证', '加密']
        }

        required_skills = []
        for skill, keywords in skill_keywords.items():
            if any(keyword in text for keyword in keywords):
                required_skills.append(skill)

        return required_skills

    def _recommend_approach(self, requirement_data: Dict[str, Any]) -> Dict[str, Any]:
        """推荐实现方法"""
        indicators = self._extract_complexity_indicators(requirement_data)
        effort = self._estimate_effort(requirement_data)

        approach = {
            "strategy": "incremental" if effort["estimated_hours"] < 40 else "phased",
            "team_size": max(1, min(4, int(effort["estimated_hours"] / 40))),
            "estimated_duration_weeks": max(1, int(effort["estimated_hours"] / 40)),
            "risk_level": "low" if effort["complexity_factor"] < 1.5 else "high" if effort["complexity_factor"] > 2.0 else "medium"
        }

        return approach

    def _should_auto_decompose(self, requirement_data: Dict[str, Any], analysis: Dict[str, Any]) -> bool:
        """判断是否应该自动分解"""
        # 基于复杂度和工作量判断
        effort = analysis.get("estimated_effort", {})
        estimated_hours = effort.get("estimated_hours", 0)

        # 工时超过24小时或复杂度因子超过1.5时自动分解
        return estimated_hours > 24 or effort.get("complexity_factor", 1.0) > 1.5

    async def _auto_decompose_requirement(self, requirement_id: str, requirement_data: Dict[str, Any]):
        """自动分解需求"""
        try:
            result = await self.auto_decompose_requirement(requirement_id, {
                "max_tasks": 6,
                "suggest_assignment": False
            })
            logger.info(f"自动分解需求完成: {requirement_id}, 生成 {result['created_tasks']} 个任务")
        except Exception as e:
            logger.error(f"自动分解需求失败 {requirement_id}: {e}")

    def _should_redecompose(self, changed_fields: List[str], old_data: Dict, new_data: Dict) -> bool:
        """判断是否需要重新分解"""
        # 关键字段变更时需要重新分解
        critical_fields = ['title', 'description', 'complexity_score', 'priority']
        return any(field in changed_fields for field in critical_fields)

    async def _handle_requirement_redecomposition(self, requirement_id: str, new_data: Dict[str, Any]):
        """处理需求重新分解"""
        try:
            # 删除现有的任务分解
            await self._delete_existing_tasks(requirement_id)

            # 重新分解
            await self.auto_decompose_requirement(requirement_id)

            logger.info(f"需求重新分解完成: {requirement_id}")
        except Exception as e:
            logger.error(f"需求重新分解失败 {requirement_id}: {e}")

    async def _sync_task_metadata(self, requirement_id: str, requirement_data: Dict[str, Any]):
        """同步任务元数据"""
        try:
            tasks = await self._get_requirement_tasks(requirement_id)

            for task in tasks:
                # 更新任务优先级
                if requirement_data.get('priority'):
                    await self._update_task_priority(task['id'], requirement_data['priority'])

                # 更新任务标签
                if requirement_data.get('tags'):
                    await self._update_task_tags(task['id'], requirement_data['tags'])

        except Exception as e:
            logger.error(f"同步任务元数据失败 {requirement_id}: {e}")

    async def _save_requirement_analysis(self, requirement_id: str, analysis: Dict[str, Any]):
        """保存需求分析结果"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO requirement_analysis
                    (requirement_id, analysis_data, created_at)
                    VALUES ($1, $2, NOW())
                    ON CONFLICT (requirement_id) DO UPDATE SET
                    analysis_data = $2, updated_at = NOW()
                """, requirement_id, json.dumps(analysis))
        except Exception as e:
            logger.error(f"保存需求分析失败 {requirement_id}: {e}")

    async def _get_requirement_details(self, requirement_id: str) -> Optional[Dict[str, Any]]:
        """获取需求详情"""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT * FROM req_requirement WHERE id = $1
                """, requirement_id)

                return dict(row) if row else None
        except Exception as e:
            logger.error(f"获取需求详情失败 {requirement_id}: {e}")
            return None

    async def _get_requirement_tasks(self, requirement_id: str) -> List[Dict[str, Any]]:
        """获取需求关联的任务"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT * FROM task_item
                    WHERE req_id = $1 AND status = 'active'
                    ORDER BY priority ASC, created_at ASC
                """, requirement_id)

                return [dict(row) for row in rows]
        except Exception as e:
            logger.error(f"获取需求任务失败 {requirement_id}: {e}")
            return []

    async def _create_tasks_from_decomposition(self, requirement_id: str, decomposition_result) -> List[Dict[str, Any]]:
        """根据分解结果创建任务"""
        created_tasks = []

        try:
            async with self.db_pool.acquire() as conn:
                async with conn.transaction():
                    for i, task_suggestion in enumerate(decomposition_result.tasks):
                        # 生成任务编号
                        task_code = await self._generate_task_code()

                        # 创建任务
                        task_id = await conn.fetchval("""
                            INSERT INTO task_item
                            (project_id, req_id, code, title, description_md,
                             priority, state, estimate_hours, skills_required,
                             complexity_score, risk_level, created_at, created_by,
                             decomposition_source)
                            VALUES (
                                (SELECT project_id FROM req_requirement WHERE id = $1),
                                $1, $2, $3, $4, $5, 'todo', $6, $7, $8, $9,
                                NOW(), 1, $10
                            )
                            RETURNING id
                        """, requirement_id, task_code, task_suggestion.title,
                            task_suggestion.description, 'P1', task_suggestion.estimate_hours,
                            task_suggestion.skills_required, task_suggestion.complexity_score,
                            task_suggestion.risk_level, task_suggestion.source)

                        created_tasks.append({
                            "id": task_id,
                            "code": task_code,
                            "title": task_suggestion.title,
                            "estimate_hours": task_suggestion.estimate_hours
                        })

        except Exception as e:
            logger.error(f"创建任务失败 {requirement_id}: {e}")
            raise

        return created_tasks

    async def _generate_task_code(self) -> str:
        """生成任务编号"""
        try:
            async with self.db_pool.acquire() as conn:
                # 获取当前年份和序号
                year = datetime.now().year
                sequence = await conn.fetchval("""
                    SELECT nextval('task_code_sequence')
                """)

                return f"TASK-{year}-{sequence:06d}"
        except Exception as e:
            logger.error(f"生成任务编号失败: {e}")
            return f"TASK-{datetime.now().year}-{datetime.now().strftime('%H%M%S')}"

    async def _save_requirement_task_link(self, requirement_id: str, tasks: List[Dict[str, Any]]):
        """保存需求-任务关联"""
        try:
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO requirement_task_links
                    (requirement_id, task_ids, completion_percentage, created_at, updated_at)
                    VALUES ($1, $2, 0.0, NOW(), NOW())
                    ON CONFLICT (requirement_id) DO UPDATE SET
                    task_ids = $2, updated_at = NOW()
                """, requirement_id, [task['id'] for task in tasks])
        except Exception as e:
            logger.error(f"保存需求-任务关联失败 {requirement_id}: {e}")

    async def _update_requirement_status_after_decomposition(self, requirement_id: str, decomposition_result):
        """分解完成后更新需求状态"""
        try:
            new_status = "进行中" if decomposition_result.confidence_score > 0.7 else "待分解"

            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    UPDATE req_requirement
                    SET status = $1, updated_at = NOW()
                    WHERE id = $2
                """, new_status, requirement_id)

        except Exception as e:
            logger.error(f"更新需求状态失败 {requirement_id}: {e}")

    async def _notify_decomposition_completed(self, requirement_id: str, decomposition_result):
        """发送分解完成通知"""
        try:
            ws_service = get_websocket_service()
            if ws_service:
                await ws_service.notify_system_message(
                    f"需求 {requirement_id} 已分解为 {len(decomposition_result.tasks)} 个任务",
                    "success"
                )
        except Exception as e:
            logger.error(f"发送分解完成通知失败 {requirement_id}: {e}")

    async def _notify_requirement_processed(self, requirement_id: str, action: str):
        """发送需求处理通知"""
        try:
            ws_service = get_websocket_service()
            if ws_service:
                await ws_service.notify_system_message(
                    f"需求 {requirement_id} 已{action}",
                    "info"
                )
        except Exception as e:
            logger.error(f"发送需求处理通知失败 {requirement_id}: {e}")

    def _calculate_task_summary(self, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """计算任务汇总统计"""
        if not tasks:
            return {
                "total_tasks": 0,
                "completed_tasks": 0,
                "completion_percentage": 0.0,
                "total_estimate_hours": 0.0,
                "total_spend_hours": 0.0,
                "tasks_by_state": {},
                "tasks_by_priority": {}
            }

        total_tasks = len(tasks)
        completed_tasks = len([t for t in tasks if t['state'] == 'done'])
        total_estimate_hours = sum(t['estimate_hours'] for t in tasks)
        total_spend_hours = sum(t['spend_hours'] for t in tasks)

        # 按状态分组
        tasks_by_state = {}
        for task in tasks:
            state = task['state']
            tasks_by_state[state] = tasks_by_state.get(state, 0) + 1

        # 按优先级分组
        tasks_by_priority = {}
        for task in tasks:
            priority = task['priority']
            tasks_by_priority[priority] = tasks_by_priority.get(priority, 0) + 1

        return {
            "total_tasks": total_tasks,
            "completed_tasks": completed_tasks,
            "completion_percentage": completed_tasks / total_tasks if total_tasks > 0 else 0,
            "total_estimate_hours": total_estimate_hours,
            "total_spend_hours": total_spend_hours,
            "tasks_by_state": tasks_by_state,
            "tasks_by_priority": tasks_by_priority
        }

    async def _get_workload_distribution(self, tasks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """获取工作负载分布"""
        try:
            async with self.db_pool.acquire() as conn:
                # 按分配人统计工时
                workload_data = await conn.fetch("""
                    SELECT
                        t.assignee_id,
                        u.full_name,
                        SUM(t.estimate_hours) as total_hours,
                        COUNT(*) as task_count
                    FROM task_item t
                    LEFT JOIN users u ON t.assignee_id = u.id
                    WHERE t.id = ANY($1) AND t.assignee_id IS NOT NULL
                    GROUP BY t.assignee_id, u.full_name
                    ORDER BY total_hours DESC
                """, [task['id'] for task in tasks])

                return [dict(row) for row in workload_data]
        except Exception as e:
            logger.error(f"获取工作负载分布失败: {e}")
            return []

    async def _get_requirement_timeline(self, requirement_id: str, tasks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """获取需求时间线"""
        try:
            async with self.db_pool.acquire() as conn:
                timeline_events = await conn.fetch("""
                    SELECT
                        'task_created' as event_type,
                        created_at as timestamp,
                        title as description,
                        id as reference_id
                    FROM task_item
                    WHERE req_id = $1

                    UNION ALL

                    SELECT
                        'task_completed' as event_type,
                        completed_at as timestamp,
                        title as description,
                        id as reference_id
                    FROM task_item
                    WHERE req_id = $1 AND completed_at IS NOT NULL

                    ORDER BY timestamp ASC
                """, requirement_id)

                return [dict(row) for row in timeline_events]
        except Exception as e:
            logger.error(f"获取需求时间线失败 {requirement_id}: {e}")
            return []