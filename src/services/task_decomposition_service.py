#!/usr/bin/env python3
"""
任务智能分解服务
基于模板、历史数据和AI的混合式任务分解引擎
"""

import json
import logging
import math
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime, date
import asyncpg
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

logger = logging.getLogger(__name__)

class TaskComplexity(Enum):
    LOW = 1.0
    MEDIUM = 2.0
    HIGH = 3.0
    CRITICAL = 4.0

@dataclass
class TaskTemplate:
    """任务模板"""
    title_template: str
    description_template: str
    estimate_hours: float
    skills_required: List[str]
    complexity_score: float
    risk_level: str
    deliverables: List[str]
    acceptance_criteria: List[str]

@dataclass
class TaskSuggestion:
    """任务建议"""
    title: str
    description: str
    estimate_hours: float
    skills_required: List[str]
    complexity_score: float
    risk_level: str
    priority: str
    deliverables: List[str]
    acceptance_criteria: List[str]
    confidence_score: float
    source: str  # template, history, ai_generated

@dataclass
class DecompositionResult:
    """分解结果"""
    requirement_id: str
    tasks: List[TaskSuggestion]
    total_estimate_hours: float
    confidence_score: float
    strategy_used: str
    template_match_score: float
    decomposition_metadata: Dict[str, Any]

class TaskDecompositionService:
    """任务分解服务"""

    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.tfidf_vectorizer = TfidfVectorizer(
            max_features=1000,
            stop_words=['english', 'chinese'],
            ngram_range=(1, 2)
        )
        self._vectorizer_fitted = False

    async def initialize(self):
        """初始化服务"""
        # 加载历史数据用于相似度计算
        await self._load_historical_data()

    async def _load_historical_data(self):
        """加载历史数据"""
        try:
            async with self.db_pool.acquire() as conn:
                # 获取历史任务数据
                rows = await conn.fetch("""
                    SELECT title, description_md, skills_required, estimate_hours,
                           complexity_score, priority, created_at
                    FROM task_item
                    WHERE status = 'active'
                    AND created_at > NOW() - INTERVAL '90 days'
                    ORDER BY created_at DESC
                    LIMIT 1000
                """)

                if rows:
                    # 准备TF-IDF训练数据
                    texts = []
                    self._historical_tasks = []

                    for row in rows:
                        text = f"{row['title']} {row['description_md']}"
                        texts.append(text)

                        self._historical_tasks.append({
                            'title': row['title'],
                            'description': row['description_md'],
                            'skills_required': row['skills_required'],
                            'estimate_hours': float(row['estimate_hours']),
                            'complexity_score': float(row['complexity_score'] or 1.0),
                            'priority': row['priority']
                        })

                    # 训练TF-IDF向量化器
                    self.tfidf_vectorizer.fit(texts)
                    self._task_vectors = self.tfidf_vectorizer.transform(texts)
                    self._vectorizer_fitted = True

                    logger.info(f"加载了 {len(self._historical_tasks)} 个历史任务用于相似度计算")

        except Exception as e:
            logger.error(f"加载历史数据失败: {e}")
            self._vectorizer_fitted = False

    async def decompose_requirement(
        self,
        requirement_id: str,
        requirement_title: str,
        requirement_description: str,
        complexity_score: float = 2.0,
        category: str = "general",
        max_tasks: int = 8
    ) -> DecompositionResult:
        """
        分解需求为任务

        Args:
            requirement_id: 需求ID
            requirement_title: 需求标题
            requirement_description: 需求描述
            complexity_score: 复杂度评分 (1-5)
            category: 需求分类
            max_tasks: 最大任务数

        Returns:
            DecompositionResult: 分解结果
        """
        logger.info(f"开始分解需求 {requirement_id}: {requirement_title}")

        # 1. 模板匹配
        template_tasks = await self._template_matching(
            requirement_title, requirement_description, category
        )

        # 2. 历史数据相似度分析
        similar_tasks = await self._find_similar_tasks(
            requirement_title, requirement_description
        )

        # 3. 基于规则的任务生成
        rule_based_tasks = self._generate_rule_based_tasks(
            requirement_title, requirement_description, complexity_score
        )

        # 4. 智能合并和优化
        final_tasks = await self._merge_and_optimize_tasks(
            template_tasks, similar_tasks, rule_based_tasks,
            complexity_score, max_tasks
        )

        # 5. 计算总体指标
        total_hours = sum(task.estimate_hours for task in final_tasks)
        avg_confidence = sum(task.confidence_score for task in final_tasks) / len(final_tasks) if final_tasks else 0

        result = DecompositionResult(
            requirement_id=requirement_id,
            tasks=final_tasks,
            total_estimate_hours=total_hours,
            confidence_score=avg_confidence,
            strategy_used=self._determine_strategy(complexity_score),
            template_match_score=len(template_tasks) / max(len(final_tasks), 1),
            decomposition_metadata={
                'template_count': len(template_tasks),
                'similar_task_count': len(similar_tasks),
                'rule_based_count': len(rule_based_tasks),
                'final_count': len(final_tasks),
                'complexity_score': complexity_score,
                'category': category
            }
        )

        logger.info(f"需求分解完成: {len(final_tasks)} 个任务, 总工时: {total_hours:.1f}h")
        return result

    async def _template_matching(
        self,
        title: str,
        description: str,
        category: str
    ) -> List[TaskSuggestion]:
        """基于模板的任务匹配"""
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT name, description, category, subtask_templates, usage_count, success_rate
                    FROM task_decomposition_template
                    WHERE is_active = true
                    AND (category = $1 OR is_public = true)
                    ORDER BY success_rate DESC, usage_count DESC
                    LIMIT 5
                """, category)

                tasks = []
                for row in rows:
                    subtask_templates = json.loads(row['subtask_templates'])
                    for template in subtask_templates:
                        task = TaskSuggestion(
                            title=template['title_template'],
                            description=template['description_template'],
                            estimate_hours=float(template['estimate_hours']),
                            skills_required=template.get('skills_required', []),
                            complexity_score=float(template.get('complexity_score', 2.0)),
                            risk_level=template.get('risk_level', 'medium'),
                            priority='P1',
                            deliverables=template.get('deliverables', []),
                            acceptance_criteria=template.get('acceptance_criteria', []),
                            confidence_score=float(row.get('success_rate', 0.8)),
                            source='template'
                        )
                        tasks.append(task)

                return tasks

        except Exception as e:
            logger.error(f"模板匹配失败: {e}")
            return []

    async def _find_similar_tasks(
        self,
        title: str,
        description: str
    ) -> List[TaskSuggestion]:
        """查找相似的历史任务"""
        if not self._vectorizer_fitted:
            return []

        try:
            # 向量化当前需求
            text = f"{title} {description}"
            query_vector = self.tfidf_vectorizer.transform([text])

            # 计算相似度
            similarities = cosine_similarity(query_vector, self._task_vectors)[0]

            # 获取最相似的任务
            top_indices = np.argsort(similarities)[::-1][:5]  # 取前5个

            tasks = []
            for idx in top_indices:
                if similarities[idx] > 0.3:  # 相似度阈值
                    historical_task = self._historical_tasks[idx]

                    task = TaskSuggestion(
                        title=f"类似: {historical_task['title']}",
                        description=f"基于相似历史任务生成: {historical_task['description'][:100]}...",
                        estimate_hours=historical_task['estimate_hours'],
                        skills_required=historical_task['skills_required'],
                        complexity_score=historical_task['complexity_score'],
                        risk_level='medium',
                        priority=historical_task['priority'],
                        deliverables=[],
                        acceptance_criteria=[],
                        confidence_score=float(similarities[idx]),
                        source='history'
                    )
                    tasks.append(task)

            return tasks

        except Exception as e:
            logger.error(f"历史任务匹配失败: {e}")
            return []

    def _generate_rule_based_tasks(
        self,
        title: str,
        description: str,
        complexity_score: float
    ) -> List[TaskSuggestion]:
        """基于规则生成任务"""
        tasks = []

        # 根据需求类型生成基础任务
        if any(keyword in title.lower() for keyword in ['api', '接口']):
            tasks.extend(self._generate_api_tasks(title, description, complexity_score))

        if any(keyword in title.lower() for keyword in ['ui', '界面', '页面', '前端']):
            tasks.extend(self._generate_frontend_tasks(title, description, complexity_score))

        if any(keyword in title.lower() for keyword in ['数据', '数据库', '存储']):
            tasks.extend(self._generate_data_tasks(title, description, complexity_score))

        if any(keyword in title.lower() for keyword in ['测试', '质量']):
            tasks.extend(self._generate_testing_tasks(title, description, complexity_score))

        # 如果没有匹配到特定类型，生成通用任务
        if not tasks:
            tasks.extend(self._generate_general_tasks(title, description, complexity_score))

        return tasks

    def _generate_api_tasks(self, title: str, description: str, complexity: float) -> List[TaskSuggestion]:
        """生成API相关任务"""
        base_tasks = [
            TaskSuggestion(
                title="API接口设计与开发",
                description="设计并实现RESTful API接口",
                estimate_hours=8.0 * complexity,
                skills_required=["api_design:2", "fastapi:2", "json_schema:1"],
                complexity_score=complexity,
                risk_level="medium",
                priority="P1",
                deliverables=["API路由文件", "数据模型", "接口文档"],
                acceptance_criteria=["API接口正常响应", "数据格式正确", "错误处理完善"],
                confidence_score=0.7,
                source="rule_based"
            ),
            TaskSuggestion(
                title="数据库设计与迁移",
                description="设计数据表结构并实现数据库迁移",
                estimate_hours=6.0 * complexity,
                skills_required=["database:2", "sql:2", "schema_design:2"],
                complexity_score=complexity * 0.8,
                risk_level="medium",
                priority="P1",
                deliverables=["数据库迁移脚本", "表结构设计", "索引优化"],
                acceptance_criteria=["数据表创建成功", "数据完整性保证", "性能符合要求"],
                confidence_score=0.6,
                source="rule_based"
            ),
            TaskSuggestion(
                title="API单元测试",
                description="编写API接口的单元测试",
                estimate_hours=4.0 * complexity,
                skills_required=["testing:2", "pytest:2", "http_testing:1"],
                complexity_score=complexity * 0.6,
                risk_level="low",
                priority="P2",
                deliverables=["测试用例", "测试报告", "覆盖率报告"],
                acceptance_criteria=["测试覆盖率>80%", "所有测试通过", "边界条件测试完整"],
                confidence_score=0.8,
                source="rule_based"
            )
        ]
        return base_tasks

    def _generate_frontend_tasks(self, title: str, description: str, complexity: float) -> List[TaskSuggestion]:
        """生成前端相关任务"""
        base_tasks = [
            TaskSuggestion(
                title="组件设计与实现",
                description="设计和实现前端组件",
                estimate_hours=6.0 * complexity,
                skills_required=["vue:2", "javascript:2", "css:2"],
                complexity_score=complexity,
                risk_level="medium",
                priority="P1",
                deliverables=["Vue组件", "样式文件", "组件文档"],
                acceptance_criteria=["组件功能完整", "界面美观", "交互流畅"],
                confidence_score=0.7,
                source="rule_based"
            ),
            TaskSuggestion(
                title="状态管理实现",
                description="实现组件状态管理和数据流",
                estimate_hours=4.0 * complexity,
                skills_required=["state_management:2", "javascript:2", "reactivity:1"],
                complexity_score=complexity * 0.8,
                risk_level="low",
                priority="P2",
                deliverables=["状态管理代码", "数据流图", "状态文档"],
                acceptance_criteria=["状态管理正确", "数据同步及时", "状态持久化正常"],
                confidence_score=0.6,
                source="rule_based"
            )
        ]
        return base_tasks

    def _generate_data_tasks(self, title: str, description: str, complexity: float) -> List[TaskSuggestion]:
        """生成数据相关任务"""
        return [
            TaskSuggestion(
                title="数据模型设计",
                description="设计数据模型和关系结构",
                estimate_hours=5.0 * complexity,
                skills_required=["database:2", "data_modeling:2", "sql:2"],
                complexity_score=complexity,
                risk_level="medium",
                priority="P1",
                deliverables=["ER图", "数据字典", "模型代码"],
                acceptance_criteria=["数据模型完整", "关系设计合理", "性能优化到位"],
                confidence_score=0.7,
                source="rule_based"
            )
        ]

    def _generate_testing_tasks(self, title: str, description: str, complexity: float) -> List[TaskSuggestion]:
        """生成测试相关任务"""
        return [
            TaskSuggestion(
                title="测试用例设计",
                description="设计全面的测试用例",
                estimate_hours=4.0 * complexity,
                skills_required=["testing:2", "test_design:2", "qa_process:1"],
                complexity_score=complexity * 0.7,
                risk_level="low",
                priority="P2",
                deliverables=["测试用例文档", "测试数据", "测试计划"],
                acceptance_criteria=["测试用例覆盖完整", "边界条件测试充分", "异常场景考虑周全"],
                confidence_score=0.8,
                source="rule_based"
            )
        ]

    def _generate_general_tasks(self, title: str, description: str, complexity: float) -> List[TaskSuggestion]:
        """生成通用任务"""
        return [
            TaskSuggestion(
                title="需求分析与设计",
                description="详细分析需求并设计技术方案",
                estimate_hours=4.0 * complexity,
                skills_required=["analysis:2", "design:2", "documentation:1"],
                complexity_score=complexity * 0.5,
                risk_level="low",
                priority="P1",
                deliverables=["需求分析文档", "技术设计文档", "原型图"],
                acceptance_criteria=["需求理解正确", "设计方案可行", "文档完整清晰"],
                confidence_score=0.6,
                source="rule_based"
            ),
            TaskSuggestion(
                title="核心功能开发",
                description="实现核心业务功能",
                estimate_hours=12.0 * complexity,
                skills_required=["backend:3", "business_logic:2", "programming:2"],
                complexity_score=complexity,
                risk_level="medium",
                priority="P1",
                deliverables=["功能代码", "配置文件", "部署脚本"],
                acceptance_criteria=["功能运行正常", "性能符合要求", "代码质量达标"],
                confidence_score=0.7,
                source="rule_based"
            )
        ]

    async def _merge_and_optimize_tasks(
        self,
        template_tasks: List[TaskSuggestion],
        similar_tasks: List[TaskSuggestion],
        rule_based_tasks: List[TaskSuggestion],
        complexity_score: float,
        max_tasks: int
    ) -> List[TaskSuggestion]:
        """智能合并和优化任务"""
        # 合并所有任务
        all_tasks = template_tasks + similar_tasks + rule_based_tasks

        if not all_tasks:
            return []

        # 去重和相似度合并
        deduplicated_tasks = await self._deduplicate_tasks(all_tasks)

        # 按优先级和置信度排序
        deduplicated_tasks.sort(key=lambda x: (
            self._priority_order(x.priority),
            -x.confidence_score,
            -x.estimate_hours
        ))

        # 根据复杂度调整任务数量
        target_task_count = self._calculate_optimal_task_count(complexity_score, max_tasks)

        # 选择最优任务组合
        final_tasks = self._select_optimal_task_combination(
            deduplicated_tasks, target_task_count, complexity_score
        )

        # 调整工时估算
        final_tasks = self._adjust_estimates(final_tasks, complexity_score)

        return final_tasks

    async def _deduplicate_tasks(self, tasks: List[TaskSuggestion]) -> List[TaskSuggestion]:
        """去重任务"""
        if not tasks:
            return []

        deduplicated = []
        task_signatures = set()

        for task in tasks:
            # 创建任务签名用于去重
            signature = self._create_task_signature(task)

            if signature not in task_signatures:
                deduplicated.append(task)
                task_signatures.add(signature)
            else:
                # 如果签名重复，选择置信度更高的版本
                existing_idx = next(
                    i for i, existing_task in enumerate(deduplicated)
                    if self._create_task_signature(existing_task) == signature
                )

                if task.confidence_score > deduplicated[existing_idx].confidence_score:
                    deduplicated[existing_idx] = task

        return deduplicated

    def _create_task_signature(self, task: TaskSuggestion) -> str:
        """创建任务签名用于去重"""
        # 简化标题和技能要求作为签名
        simplified_title = ''.join(c for c in task.title.lower() if c.isalnum())
        simplified_skills = sorted(task.skills_required)
        return f"{simplified_title}_{hash(str(simplified_skills))}"

    def _priority_order(self, priority: str) -> int:
        """优先级排序权重"""
        priority_map = {'P0': 0, 'P1': 1, 'P2': 2, 'P3': 3}
        return priority_map.get(priority, 4)

    def _calculate_optimal_task_count(self, complexity: float, max_tasks: int) -> int:
        """计算最优任务数量"""
        if complexity <= 1.5:
            return min(3, max_tasks)
        elif complexity <= 2.5:
            return min(5, max_tasks)
        elif complexity <= 3.5:
            return min(7, max_tasks)
        else:
            return max_tasks

    def _select_optimal_task_combination(
        self,
        tasks: List[TaskSuggestion],
        target_count: int,
        complexity_score: float
    ) -> List[TaskSuggestion]:
        """选择最优任务组合"""
        if len(tasks) <= target_count:
            return tasks

        # 多目标优化：覆盖度、置信度、工时合理性
        selected_tasks = []
        remaining_tasks = tasks.copy()

        # 优先选择高优先级任务
        p0_tasks = [t for t in remaining_tasks if t.priority == 'P0']
        selected_tasks.extend(p0_tasks[:min(len(p0_tasks), 2)])
        remaining_tasks = [t for t in remaining_tasks if t not in selected_tasks]

        # 填充剩余位置
        while len(selected_tasks) < target_count and remaining_tasks:
            # 选择置信度最高的任务
            next_task = max(remaining_tasks, key=lambda x: x.confidence_score)
            selected_tasks.append(next_task)
            remaining_tasks.remove(next_task)

        return selected_tasks[:target_count]

    def _adjust_estimates(self, tasks: List[TaskSuggestion], complexity_score: float) -> List[TaskSuggestion]:
        """调整工时估算"""
        for task in tasks:
            # 根据复杂度调整工时
            complexity_factor = complexity_score / 2.0  # 基准复杂度为2.0
            task.estimate_hours *= complexity_factor

            # 确保最小工时
            task.estimate_hours = max(task.estimate_hours, 1.0)

            # 调整置信度
            if task.source == 'template':
                task.confidence_score = min(task.confidence_score * 1.1, 1.0)
            elif task.source == 'history':
                task.confidence_score = min(task.confidence_score * 1.05, 1.0)

        return tasks

    def _determine_strategy(self, complexity_score: float) -> str:
        """确定分解策略"""
        if complexity_score <= 1.5:
            return "simple"
        elif complexity_score <= 2.5:
            return "moderate"
        elif complexity_score <= 3.5:
            return "complex"
        else:
            return "very_complex"

    async def save_decomposition_result(self, result: DecompositionResult) -> bool:
        """保存分解结果到数据库"""
        try:
            async with self.db_pool.acquire() as conn:
                async with conn.transaction():
                    # 更新模板使用统计
                    template_counts = {}
                    for task in result.tasks:
                        if task.source == 'template':
                            template_counts[task.title] = template_counts.get(task.title, 0) + 1

                    for template_name, count in template_counts.items():
                        await conn.execute("""
                            UPDATE task_decomposition_template
                            SET usage_count = usage_count + $1
                            WHERE name = $2
                        """, count, template_name)

                    logger.info(f"保存分解结果: {len(result.tasks)} 个任务")
                    return True

        except Exception as e:
            logger.error(f"保存分解结果失败: {e}")
            return False

    async def get_decomposition_templates(self, category: str = None) -> List[Dict]:
        """获取分解模板"""
        try:
            async with self.db_pool.acquire() as conn:
                if category:
                    rows = await conn.fetch("""
                        SELECT * FROM task_decomposition_template
                        WHERE category = $1 AND is_active = true
                        ORDER BY success_rate DESC, usage_count DESC
                    """, category)
                else:
                    rows = await conn.fetch("""
                        SELECT * FROM task_decomposition_template
                        WHERE is_active = true
                        ORDER BY success_rate DESC, usage_count DESC
                    """)

                return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"获取分解模板失败: {e}")
            return []