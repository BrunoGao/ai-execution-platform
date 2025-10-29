#!/usr/bin/env python3
"""
智能任务分配服务
基于技能匹配、负载均衡、历史表现的复合评分算法
"""

import json
import logging
import math
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime, date, timedelta
import asyncpg
import numpy as np

logger = logging.getLogger(__name__)

class AssignmentDecisionType(Enum):
    AUTO = "auto"
    MANUAL = "manual"
    OVERRIDE = "override"

class ReasonCategory(Enum):
    SKILL_MATCH = "skill_match"
    AVAILABILITY = "availability"
    WORKLOAD = "workload"
    VELOCITY = "velocity"
    FAIRNESS = "fairness"
    MANUAL = "manual"

@dataclass
class AssignmentCandidate:
    """分配候选人"""
    user_id: int
    username: str
    full_name: str
    skills: List[str]
    capacity_hours: float
    current_workload: float
    availability_percentage: float
    velocity: float
    quality_score: float
    overall_score: float
    score_breakdown: Dict[str, float]
    explanation: str

@dataclass
class AssignmentSuggestion:
    """分配建议"""
    task_id: int
    task_title: str
    candidates: List[AssignmentCandidate]
    recommended_candidate: AssignmentCandidate
    confidence_score: float
    reasoning: str
    algorithm_version: str
    generated_at: datetime

@dataclass
class AssignmentDecision:
    """分配决策"""
    task_id: int
    from_assignee: Optional[int]
    to_assignee: int
    decided_by: int
    decided_type: AssignmentDecisionType
    reason: str
    reason_category: ReasonCategory
    algo_score: float
    algo_explanation: Dict[str, Any]
    candidates_considered: List[AssignmentCandidate]
    selected_rank: int

class TaskAssignmentService:
    """任务分配服务"""

    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.algorithm_config = {}
        self.skill_weights = {}

    async def initialize(self):
        """初始化服务，加载算法配置"""
        await self._load_algorithm_config()

    async def _load_algorithm_config(self):
        """加载算法配置"""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT * FROM assignment_algorithm_config
                    WHERE is_active = true
                    ORDER BY created_at DESC
                    LIMIT 1
                """)

                if row:
                    self.algorithm_config = {
                        'weights': json.loads(row['weights']),
                        'skill_match_config': json.loads(row['skill_match_config']),
                        'availability_config': json.loads(row['availability_config']),
                        'fairness_config': json.loads(row['fairness_config'])
                    }
                    logger.info("加载算法配置成功")
                else:
                    # 使用默认配置
                    self._set_default_config()
                    logger.info("使用默认算法配置")

        except Exception as e:
            logger.error(f"加载算法配置失败: {e}")
            self._set_default_config()

    def _set_default_config(self):
        """设置默认算法配置"""
        self.algorithm_config = {
            'weights': {
                'skill_match': 0.45,
                'availability': 0.25,
                'velocity_fit': 0.15,
                'recent_focus': 0.10,
                'fairness_penalty': 0.05
            },
            'skill_match_config': {
                'required_skill_weight': 2.0,
                'optional_skill_weight': 1.0,
                'skill_level_bonus': 0.1,
                'experience_years_weight': 0.05
            },
            'availability_config': {
                'utilization_threshold': 0.8,
                'max_utilization': 1.0,
                'overload_penalty': 0.5
            },
            'fairness_config': {
                'workload_variance_threshold': 0.3,
                'max_concurrent_tasks': 3,
                'balance_factor': 0.2
            }
        }

    async def generate_assignment_suggestions(
        self,
        task_id: int,
        max_candidates: int = 3,
        excluded_users: List[int] = None
    ) -> AssignmentSuggestion:
        """
        生成任务分配建议

        Args:
            task_id: 任务ID
            max_candidates: 最大候选人数
            excluded_users: 排除的用户ID列表

        Returns:
            AssignmentSuggestion: 分配建议
        """
        try:
            # 获取任务信息
            task_info = await self._get_task_info(task_id)
            if not task_info:
                raise ValueError(f"任务 {task_id} 不存在")

            # 获取候选人
            candidates = await self._find_candidates(
                task_info, excluded_users or []
            )

            # 评分和排序
            scored_candidates = await self._score_candidates(
                candidates, task_info
            )

            # 选择Top候选人
            top_candidates = scored_candidates[:max_candidates]

            # 生成建议
            suggestion = AssignmentSuggestion(
                task_id=task_id,
                task_title=task_info['title'],
                candidates=top_candidates,
                recommended_candidate=top_candidates[0] if top_candidates else None,
                confidence_score=self._calculate_confidence(top_candidates),
                reasoning=self._generate_reasoning(top_candidates, task_info),
                algorithm_version="1.0",
                generated_at=datetime.utcnow()
            )

            logger.info(f"生成分配建议: {len(top_candidates)} 个候选人")
            return suggestion

        except Exception as e:
            logger.error(f"生成分配建议失败: {e}")
            raise

    async def _get_task_info(self, task_id: int) -> Optional[Dict]:
        """获取任务信息"""
        try:
            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT t.*, r.project_id, r.priority as req_priority
                    FROM task_item t
                    JOIN req_requirement r ON t.req_id = r.id
                    WHERE t.id = $1 AND t.status = 'active'
                """, task_id)

                return dict(row) if row else None

        except Exception as e:
            logger.error(f"获取任务信息失败: {e}")
            return None

    async def _find_candidates(
        self,
        task_info: Dict,
        excluded_users: List[int]
    ) -> List[Dict]:
        """查找候选人"""
        try:
            async with self.db_pool.acquire() as conn:
                # 获取项目成员信息
                rows = await conn.fetch("""
                    SELECT
                        mp.user_id,
                        u.username,
                        u.full_name,
                        mp.skills,
                        mp.capacity_hours_per_week,
                        mp.current_workload_hours,
                        mp.availability_percentage,
                        mp.velocity,
                        mp.quality_score,
                        mp.recent_focus
                    FROM member_profile mp
                    JOIN users u ON mp.user_id = u.id
                    WHERE mp.user_id != ALL($1)
                    AND mp.availability_percentage > 20
                    ORDER BY mp.velocity DESC, mp.quality_score DESC
                    LIMIT 20
                """, excluded_users)

                return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"查找候选人失败: {e}")
            return []

    async def _score_candidates(
        self,
        candidates: List[Dict],
        task_info: Dict
    ) -> List[AssignmentCandidate]:
        """对候选人评分"""
        scored_candidates = []

        for candidate in candidates:
            score_breakdown = await self._calculate_score_breakdown(
                candidate, task_info
            )

            # 计算总体评分
            overall_score = self._calculate_overall_score(score_breakdown)

            # 生成解释
            explanation = self._generate_candidate_explanation(
                candidate, score_breakdown
            )

            assignment_candidate = AssignmentCandidate(
                user_id=candidate['user_id'],
                username=candidate['username'],
                full_name=candidate['full_name'],
                skills=candidate['skills'],
                capacity_hours=float(candidate['capacity_hours_per_week']),
                current_workload=float(candidate['current_workload_hours']),
                availability_percentage=float(candidate['availability_percentage']),
                velocity=float(candidate['velocity'] or 0),
                quality_score=float(candidate['quality_score'] or 0),
                overall_score=overall_score,
                score_breakdown=score_breakdown,
                explanation=explanation
            )

            scored_candidates.append(assignment_candidate)

        # 按评分排序
        scored_candidates.sort(key=lambda x: x.overall_score, reverse=True)
        return scored_candidates

    async def _calculate_score_breakdown(
        self,
        candidate: Dict,
        task_info: Dict
    ) -> Dict[str, float]:
        """计算评分细项"""
        weights = self.algorithm_config['weights']

        # 1. 技能匹配度评分
        skill_score = self._calculate_skill_match_score(
            candidate, task_info
        )

        # 2. 可用性评分
        availability_score = self._calculate_availability_score(candidate)

        # 3. 历史速度匹配度
        velocity_score = self._calculate_velocity_score(candidate, task_info)

        # 4. 最近专注领域加分
        focus_score = self._calculate_recent_focus_score(candidate, task_info)

        # 5. 公平性评分（负载均衡）
        fairness_score = self._calculate_fairness_score(candidate)

        return {
            'skill_match': skill_score,
            'availability': availability_score,
            'velocity_fit': velocity_score,
            'recent_focus': focus_score,
            'fairness_penalty': fairness_score
        }

    def _calculate_skill_match_score(
        self,
        candidate: Dict,
        task_info: Dict
    ) -> float:
        """计算技能匹配度评分"""
        config = self.algorithm_config['skill_match_config']
        required_skills = task_info.get('skills_required', [])
        candidate_skills = candidate.get('skills', [])

        if not required_skills:
            return 1.0  # 没有技能要求，完全匹配

        required_skill_weight = config['required_skill_weight']
        total_score = 0.0
        total_weight = 0.0

        # 解析技能和级别
        parsed_required = self._parse_skills(required_skills)
        parsed_candidate = self._parse_skills(candidate_skills)

        for skill, required_level in parsed_required.items():
            total_weight += required_skill_weight

            if skill in parsed_candidate:
                candidate_level = parsed_candidate[skill]

                # 计算匹配度
                if candidate_level >= required_level:
                    match_ratio = 1.0
                else:
                    match_ratio = candidate_level / required_level

                # 级别加成
                level_bonus = min(candidate_level - required_level, 2) * config['skill_level_bonus']

                skill_score = match_ratio + level_bonus
                total_score += skill_score
            else:
                # 必备技能缺失，大幅扣分
                total_score += 0.1

        # 可选技能加分
        optional_skill_weight = config['optional_skill_weight']
        for skill, level in parsed_candidate.items():
            if skill not in parsed_required:
                total_weight += optional_skill_weight
                total_score += 0.5  # 可选技能基础加分

        if total_weight == 0:
            return 1.0

        return min(total_score / total_weight, 1.0)

    def _parse_skills(self, skills: List[str]) -> Dict[str, int]:
        """解析技能列表，返回技能名和级别的映射"""
        parsed = {}
        for skill in skills:
            if ':' in skill:
                name, level = skill.split(':', 1)
                try:
                    parsed[name.strip()] = int(level.strip())
                except ValueError:
                    parsed[name.strip()] = 1
            else:
                parsed[skill.strip()] = 1
        return parsed

    def _calculate_availability_score(self, candidate: Dict) -> float:
        """计算可用性评分"""
        config = self.algorithm_config['availability_config']

        availability_pct = float(candidate.get('availability_percentage', 0))
        utilization = 1.0 - (availability_pct / 100.0)

        # 基础可用性评分
        if utilization <= config['utilization_threshold']:
            base_score = 1.0
        elif utilization <= config['max_utilization']:
            # 线性下降
            base_score = 1.0 - (utilization - config['utilization_threshold']) / \
                        (config['max_utilization'] - config['utilization_threshold'])
        else:
            # 超载惩罚
            overload = utilization - config['max_utilization']
            base_score = max(0.1, 1.0 - overload * config['overload_penalty'])

        return base_score

    def _calculate_velocity_score(
        self,
        candidate: Dict,
        task_info: Dict
    ) -> float:
        """计算历史速度匹配度"""
        velocity = float(candidate.get('velocity', 0))
        task_complexity = float(task_info.get('complexity_score', 2.0))

        if velocity == 0:
            return 0.3  # 没有历史数据，给较低分数

        # 理想速度：根据任务复杂度调整
        ideal_velocity = 10.0 / task_complexity  # 简化的理想速度计算

        # 计算匹配度
        if velocity >= ideal_velocity:
            score = 1.0
        else:
            score = velocity / ideal_velocity

        return min(score, 1.0)

    def _calculate_recent_focus_score(
        self,
        candidate: Dict,
        task_info: Dict
    ) -> float:
        """计算最近专注领域加分"""
        recent_focus = candidate.get('recent_focus', [])
        required_skills = task_info.get('skills_required', [])

        if not recent_focus or not required_skills:
            return 0.5  # 中性分数

        # 解析专注领域和所需技能
        focus_skills = set(self._parse_skills(recent_focus).keys())
        req_skills = set(self._parse_skills(required_skills).keys())

        # 计算重叠度
        if not req_skills:
            return 0.5

        overlap = len(focus_skills & req_skills)
        score = 0.5 + (overlap / len(req_skills)) * 0.5

        return min(score, 1.0)

    def _calculate_fairness_score(self, candidate: Dict) -> float:
        """计算公平性评分（负载均衡）"""
        config = self.algorithm_config['fairness_config']

        current_workload = float(candidate.get('current_workload_hours', 0))
        capacity = float(candidate.get('capacity_hours_per_week', 40))

        if capacity == 0:
            return 0.1

        utilization = current_workload / capacity

        # 负载均衡评分
        if utilization <= 0.6:
            fairness_score = 1.0  # 负载较低，优先分配
        elif utilization <= 0.8:
            fairness_score = 0.8  # 负载适中
        elif utilization <= 1.0:
            fairness_score = 0.5  # 负载较高
        else:
            fairness_score = 0.1  # 超载，避免分配

        return fairness_score

    def _calculate_overall_score(self, score_breakdown: Dict[str, float]) -> float:
        """计算总体评分"""
        weights = self.algorithm_config['weights']

        overall_score = 0.0
        for factor, score in score_breakdown.items():
            weight = weights.get(factor, 0)
            overall_score += score * weight

        # 确保评分在0-1范围内
        return max(0.0, min(1.0, overall_score))

    def _generate_candidate_explanation(
        self,
        candidate: Dict,
        score_breakdown: Dict[str, float]
    ) -> str:
        """生成候选人解释"""
        explanations = []

        # 技能匹配解释
        skill_score = score_breakdown['skill_match']
        if skill_score >= 0.8:
            explanations.append("技能匹配度极高")
        elif skill_score >= 0.6:
            explanations.append("技能匹配度较高")
        elif skill_score >= 0.4:
            explanations.append("技能匹配度中等")
        else:
            explanations.append("技能匹配度较低")

        # 可用性解释
        availability_score = score_breakdown['availability']
        if availability_score >= 0.8:
            explanations.append("工作负载较轻，可用性高")
        elif availability_score >= 0.5:
            explanations.append("工作负载适中")
        else:
            explanations.append("工作负载较高")

        # 历史表现解释
        velocity_score = score_breakdown['velocity_fit']
        if velocity_score >= 0.8:
            explanations.append("历史表现优秀")
        elif velocity_score >= 0.5:
            explanations.append("历史表现良好")
        else:
            explanations.append("历史数据不足")

        # 专注领域解释
        focus_score = score_breakdown['recent_focus']
        if focus_score >= 0.7:
            explanations.append("最近专注相关领域")

        return "；".join(explanations)

    def _calculate_confidence(self, candidates: List[AssignmentCandidate]) -> float:
        """计算建议的置信度"""
        if not candidates:
            return 0.0

        if len(candidates) == 1:
            return candidates[0].overall_score

        # 计算候选人之间的分数差距
        top_score = candidates[0].overall_score
        second_score = candidates[1].overall_score if len(candidates) > 1 else 0.0

        score_gap = top_score - second_score

        # 分数差距越大，置信度越高
        if score_gap >= 0.2:
            confidence = top_score
        else:
            confidence = top_score * 0.8  # 分数接近时降低置信度

        return min(confidence, 1.0)

    def _generate_reasoning(
        self,
        candidates: List[AssignmentCandidate],
        task_info: Dict
    ) -> str:
        """生成推荐理由"""
        if not candidates:
            return "未找到合适的候选人"

        top_candidate = candidates[0]
        reasoning_parts = []

        # 主要推荐理由
        reasoning_parts.append(f"推荐 {top_candidate.full_name}，综合评分 {top_candidate.overall_score:.2f}")

        # 详细解释
        reasoning_parts.append(f"原因：{top_candidate.explanation}")

        # 如果分数接近，说明情况
        if len(candidates) > 1:
            score_diff = top_candidate.overall_score - candidates[1].overall_score
            if score_diff < 0.1:
                reasoning_parts.append("注：前两名候选人评分接近，可根据实际情况选择")

        return "；".join(reasoning_parts)

    async def make_assignment_decision(
        self,
        task_id: int,
        selected_user_id: int,
        decided_by: int,
        decided_type: AssignmentDecisionType = AssignmentDecisionType.MANUAL,
        reason: str = "",
        candidates_considered: List[AssignmentCandidate] = None
    ) -> bool:
        """
        执行分配决策

        Args:
            task_id: 任务ID
            selected_user_id: 选中的用户ID
            decided_by: 决策者ID
            decided_type: 决策类型
            reason: 分配原因
            candidates_considered: 考虑的候选人列表

        Returns:
            bool: 是否成功
        """
        try:
            async with self.db_pool.acquire() as conn:
                async with conn.transaction():
                    # 获取当前分配信息
                    current_assignee = await conn.fetchval("""
                        SELECT assignee_id FROM task_item WHERE id = $1
                    """, task_id)

                    # 更新任务分配
                    await conn.execute("""
                        UPDATE task_item
                        SET assignee_id = $1, updated_at = NOW(), updated_by = $2
                        WHERE id = $3
                    """, selected_user_id, decided_by, task_id)

                    # 记录审计
                    await self._record_assignment_audit(
                        conn, task_id, current_assignee, selected_user_id,
                        decided_by, decided_type, reason, candidates_considered
                    )

                    logger.info(f"任务 {task_id} 已分配给用户 {selected_user_id}")
                    return True

        except Exception as e:
            logger.error(f"执行分配决策失败: {e}")
            return False

    async def _record_assignment_audit(
        self,
        conn,
        task_id: int,
        from_assignee: Optional[int],
        to_assignee: int,
        decided_by: int,
        decided_type: AssignmentDecisionType,
        reason: str,
        candidates_considered: List[AssignmentCandidate]
    ):
        """记录分配审计"""
        try:
            # 计算算法相关数据
            algo_score = 0.0
            algo_explanation = {}
            selected_rank = 0

            if candidates_considered:
                for i, candidate in enumerate(candidates_considered):
                    if candidate.user_id == to_assignee:
                        algo_score = candidate.overall_score
                        algo_explanation = candidate.score_breakdown
                        selected_rank = i + 1
                        break

            # 确定原因分类
            reason_category = ReasonCategory.MANUAL
            if "技能" in reason:
                reason_category = ReasonCategory.SKILL_MATCH
            elif "负载" in reason or "工作量" in reason:
                reason_category = ReasonCategory.WORKLOAD
            elif "可用" in reason:
                reason_category = ReasonCategory.AVAILABILITY

            # 候选人数据
            candidates_data = []
            if candidates_considered:
                candidates_data = [
                    {
                        'user_id': c.user_id,
                        'username': c.username,
                        'score': c.overall_score,
                        'explanation': c.explanation
                    }
                    for c in candidates_considered
                ]

            await conn.execute("""
                INSERT INTO task_assignment_audit (
                    task_id, from_assignee, to_assignee, reason, reason_category,
                    algo_score, algo_explanation, decided_by, decided_type,
                    decided_role, candidates, selected_candidate_rank
                ) VALUES (
                    $1, $2, $3, $4, $5, $6, $7, $8, $9, 'pm', $10, $11
                )
            """, task_id, from_assignee, to_assignee, reason, reason_category.value,
                 algo_score, json.dumps(algo_explanation), decided_by,
                 decided_type.value, json.dumps(candidates_data), selected_rank)

        except Exception as e:
            logger.error(f"记录分配审计失败: {e}")

    async def get_workload_overview(
        self,
        week_start: date = None
    ) -> List[Dict]:
        """获取工作负载概览"""
        if week_start is None:
            week_start = date.today() - timedelta(days=date.today().weekday())

        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT
                        mp.user_id,
                        u.username,
                        u.full_name,
                        mp.capacity_hours_per_week,
                        ws.assigned_hours,
                        ws.utilization,
                        ws.task_count,
                        ws.high_priority_tasks,
                        ws.overdue_tasks
                    FROM member_profile mp
                    JOIN users u ON mp.user_id = u.id
                    LEFT JOIN workload_snapshot ws ON
                        mp.user_id = ws.user_id AND ws.week_start = $1
                    WHERE mp.availability_percentage > 0
                    ORDER BY ws.utilization DESC NULLS LAST
                """, week_start)

                return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"获取工作负载概览失败: {e}")
            return []

    async def get_assignment_history(
        self,
        task_id: int = None,
        user_id: int = None,
        limit: int = 50
    ) -> List[Dict]:
        """获取分配历史"""
        try:
            async with self.db_pool.acquire() as conn:
                conditions = []
                params = []
                param_count = 0

                if task_id:
                    param_count += 1
                    conditions.append(f"taa.task_id = ${param_count}")
                    params.append(task_id)

                if user_id:
                    param_count += 1
                    conditions.append(f"taa.to_assignee = ${param_count}")
                    params.append(user_id)

                where_clause = ""
                if conditions:
                    where_clause = "WHERE " + " AND ".join(conditions)

                query = f"""
                    SELECT
                        taa.*,
                        t.title as task_title,
                        u_from.username as from_username,
                        u_to.username as to_username,
                        u_decided.username as decided_username
                    FROM task_assignment_audit taa
                    LEFT JOIN task_item t ON taa.task_id = t.id
                    LEFT JOIN users u_from ON taa.from_assignee = u_from.id
                    LEFT JOIN users u_to ON taa.to_assignee = u_to.id
                    LEFT JOIN users u_decided ON taa.decided_by = u_decided.id
                    {where_clause}
                    ORDER BY taa.created_at DESC
                    LIMIT ${param_count + 1}
                """

                params.append(limit)
                rows = await conn.fetch(query, *params)

                return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"获取分配历史失败: {e}")
            return []