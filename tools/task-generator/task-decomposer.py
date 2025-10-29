#!/usr/bin/env python3
"""
任务智能分解引擎
将结构化需求智能分解为Claude可执行的独立任务
"""

import json
import yaml
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, field
from enum import Enum

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class TaskType(Enum):
    FRONTEND = "frontend"
    BACKEND = "backend"
    DATABASE = "database"
    INFRASTRUCTURE = "infrastructure"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    SECURITY = "security"

class ComplexityLevel(Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"

@dataclass
class TaskDependency:
    task_id: str
    dependency_type: str  # "blocks", "depends_on", "conflicts_with"
    description: str

@dataclass
class TaskEstimate:
    hours: float
    confidence: float
    skill_level: str
    risk_factors: List[str]

@dataclass
class Deliverable:
    path: str
    type: str
    description: str
    template: Optional[str] = None
    size_estimate: Optional[int] = None

@dataclass
class TaskDefinition:
    task_id: str
    requirement_id: str
    title: str
    description: str
    task_type: TaskType
    complexity: ComplexityLevel
    priority: str
    deliverables: List[Deliverable]
    dependencies: List[TaskDependency]
    estimates: TaskEstimate
    acceptance_criteria: List[str]
    quality_gates: Dict[str, Any]
    constraints: Dict[str, Any]
    assignee_suggestions: List[str]

@dataclass
class DecompositionResult:
    requirement_id: str
    tasks: List[TaskDefinition]
    dependencies: Dict[str, List[TaskDependency]]
    total_estimate: Dict[str, float]
    decomposition_strategy: Dict[str, Any]
    confidence_score: float
    risk_assessment: Dict[str, Any]

class TaskDecomposer:
    """智能任务分解器"""

    def __init__(self):
        self.decomposition_rules = self._load_decomposition_rules()
        self.complexity_analyzer = ComplexityAnalyzer()
        self.dependency_analyzer = DependencyAnalyzer()
        self.estimation_model = EstimationModel()

    def _load_decomposition_rules(self) -> Dict[str, Any]:
        """加载分解规则"""
        return {
            "task_type_mapping": {
                "用户界面": TaskType.FRONTEND,
                "前端页面": TaskType.FRONTEND,
                "UI组件": TaskType.FRONTEND,
                "接口": TaskType.BACKEND,
                "服务": TaskType.BACKEND,
                "API": TaskType.BACKEND,
                "数据库": TaskType.DATABASE,
                "表结构": TaskType.DATABASE,
                "测试": TaskType.TESTING,
                "文档": TaskType.DOCUMENTATION,
                "部署": TaskType.INFRASTRUCTURE,
                "安全": TaskType.SECURITY
            },
            "complexity_thresholds": {
                "simple": {"max_entities": 3, "max_flows": 1, "max_nfrs": 2},
                "moderate": {"max_entities": 7, "max_flows": 3, "max_nfrs": 5},
                "complex": {"max_entities": 20, "max_flows": 10, "max_nfrs": 10}
            },
            "task_templates": self._load_task_templates()
        }

    def _load_task_templates(self) -> Dict[str, Dict]:
        """加载任务模板"""
        return {
            "frontend_feature": {
                "deliverables": [
                    {"path": "src/views/{feature_name}.vue", "type": "code", "description": "主页面组件"},
                    {"path": "src/components/{feature_name}/", "type": "code", "description": "子组件目录"},
                    {"path": "src/store/modules/{feature_name}.js", "type": "code", "description": "状态管理"},
                    {"path": "tests/{feature_name}.spec.ts", "type": "test", "description": "单元测试"}
                ],
                "quality_gates": {
                    "required": ["lint", "typecheck", "unit_test"],
                    "thresholds": {"test_coverage": 80, "accessibility_score": 90}
                },
                "estimation_base": 8.0
            },
            "backend_api": {
                "deliverables": [
                    {"path": "src/api/{module_name}/", "type": "code", "description": "API模块"},
                    {"path": "src/services/{service_name}.py", "type": "code", "description": "业务逻辑服务"},
                    {"path": "src/models/{model_name}.py", "type": "code", "description": "数据模型"},
                    {"path": "tests/api/test_{module_name}.py", "type": "test", "description": "API测试"}
                ],
                "quality_gates": {
                    "required": ["lint", "typecheck", "unit_test", "integration_test", "security_scan"],
                    "thresholds": {"test_coverage": 90, "api_documentation": 100}
                },
                "estimation_base": 12.0
            },
            "database_schema": {
                "deliverables": [
                    {"path": "migrations/{version}_create_{table_name}.sql", "type": "code", "description": "数据库迁移"},
                    {"path": "src/models/{model_name}.py", "type": "code", "description": "ORM模型"},
                    {"path": "tests/models/test_{model_name}.py", "type": "test", "description": "模型测试"}
                ],
                "quality_gates": {
                    "required": ["schema_validation", "migration_test"],
                    "thresholds": {"performance_test": 100}
                },
                "estimation_base": 6.0
            }
        }

    async def decompose_requirement(self,
                                   parsed_requirement: dict,
                                   system_contract: Optional[dict] = None,
                                   team_capacity: Optional[dict] = None) -> DecompositionResult:
        """智能分解需求为可执行任务"""

        logger.info(f"开始分解需求: {parsed_requirement['requirement_id']}")

        try:
            # 1. 分析需求特征
            requirement_features = await self._analyze_requirement_features(parsed_requirement)

            # 2. 确定分解策略
            strategy = self._determine_decomposition_strategy(requirement_features)

            # 3. 生成任务列表
            tasks = await self._generate_tasks(parsed_requirement, strategy, system_contract)

            # 4. 分析任务依赖关系
            dependencies = await self.dependency_analyzer.analyze_dependencies(tasks)

            # 5. 估算工作量
            estimates = await self.estimation_model.estimate_tasks(tasks, team_capacity)

            # 6. 优化任务分配
            optimized_tasks = await self._optimize_task_assignment(tasks, estimates)

            # 7. 风险评估
            risk_assessment = await self._assess_risks(optimized_tasks, strategy)

            # 8. 计算置信度
            confidence_score = self._calculate_decomposition_confidence(
                parsed_requirement, optimized_tasks, strategy
            )

            return DecompositionResult(
                requirement_id=parsed_requirement['requirement_id'],
                tasks=optimized_tasks,
                dependencies=dependencies,
                total_estimate=estimates,
                decomposition_strategy=strategy,
                confidence_score=confidence_score,
                risk_assessment=risk_assessment
            )

        except Exception as e:
            logger.error(f"任务分解失败: {str(e)}")
            raise

    async def _analyze_requirement_features(self, parsed_requirement: dict) -> Dict[str, Any]:
        """分析需求特征"""
        entities = parsed_requirement.get('entities', [])
        flows = parsed_requirement.get('business_flows', [])
        nfrs = parsed_requirement.get('non_functional_requirements', [])

        return {
            "entity_count": len(entities),
            "flow_count": len(flows),
            "nfr_count": len(nfrs),
            "constraint_count": len(parsed_requirement.get('technical_constraints', [])),
            "complexity_score": parsed_requirement.get('complexity_score', 0),
            "has_security_requirements": any(nfr['category'] == 'security' for nfr in nfrs),
            "has_performance_requirements": any(nfr['category'] == 'performance' for nfr in nfrs),
            "frontend_components": [e for e in entities if e['type'] == 'actor'],
            "backend_systems": [e for e in entities if e['type'] == 'system'],
            "data_entities": [e for e in entities if e['type'] == 'data']
        }

    def _determine_decomposition_strategy(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """确定分解策略"""
        complexity_score = features['complexity_score']

        if complexity_score <= 3:
            return {
                "type": "simple",
                "granularity": "coarse",
                "parallelism": "low",
                "task_count_target": 2,
                "decomposition_method": "functional"
            }
        elif complexity_score <= 7:
            return {
                "type": "moderate",
                "granularity": "medium",
                "parallelism": "medium",
                "task_count_target": 5,
                "decomposition_method": "layered"
            }
        else:
            return {
                "type": "complex",
                "granularity": "fine",
                "parallelism": "high",
                "task_count_target": 8,
                "decomposition_method": "domain_driven"
            }

    async def _generate_tasks(self,
                             parsed_requirement: dict,
                             strategy: Dict[str, Any],
                             system_contract: Optional[dict] = None) -> List[TaskDefinition]:
        """生成任务列表"""
        tasks = []
        requirement_id = parsed_requirement['requirement_id']

        # 根据分解方法生成任务
        if strategy['decomposition_method'] == 'functional':
            tasks.extend(await self._generate_functional_tasks(parsed_requirement, strategy))
        elif strategy['decomposition_method'] == 'layered':
            tasks.extend(await self._generate_layered_tasks(parsed_requirement, strategy, system_contract))
        elif strategy['decomposition_method'] == 'domain_driven':
            tasks.extend(await self._generate_domain_driven_tasks(parsed_requirement, strategy, system_contract))

        # 调整任务数量以匹配目标
        tasks = self._adjust_task_count(tasks, strategy['task_count_target'])

        return tasks

    async def _generate_functional_tasks(self, parsed_requirement: dict, strategy: Dict[str, Any]) -> List[TaskDefinition]:
        """生成功能导向的任务"""
        tasks = []
        requirement_id = parsed_requirement['requirement_id']
        flows = parsed_requirement.get('business_flows', [])

        # 为每个主要流程创建任务
        for i, flow in enumerate(flows):
            task_id = f"{requirement_id}-T-F{i+1:03d}"

            # 确定任务类型
            task_type = self._determine_task_type_from_flow(flow)

            # 创建任务定义
            task = TaskDefinition(
                task_id=task_id,
                requirement_id=requirement_id,
                title=f"实现{flow['name']}",
                description=f"实现业务流程：{flow['name']}",
                task_type=task_type,
                complexity=self._map_complexity(strategy['type']),
                priority="high",
                deliverables=self._generate_deliverables_for_task(task_type, flow['name']),
                dependencies=[],
                estimates=self._generate_base_estimate(task_type, strategy),
                acceptance_criteria=self._generate_acceptance_criteria_from_flow(flow),
                quality_gates=self._get_quality_gates_for_type(task_type),
                constraints=self._generate_default_constraints(),
                assignee_suggestions=self._suggest_assignees(task_type)
            )
            tasks.append(task)

        return tasks

    async def _generate_layered_tasks(self,
                                     parsed_requirement: dict,
                                     strategy: Dict[str, Any],
                                     system_contract: Optional[dict] = None) -> List[TaskDefinition]:
        """生成分层架构的任务"""
        tasks = []
        requirement_id = parsed_requirement['requirement_id']

        # 数据层任务
        data_task = self._create_data_layer_task(requirement_id, parsed_requirement, strategy)
        tasks.append(data_task)

        # 后端服务层任务
        backend_task = self._create_backend_layer_task(requirement_id, parsed_requirement, strategy)
        tasks.append(backend_task)

        # 前端界面层任务
        frontend_task = self._create_frontend_layer_task(requirement_id, parsed_requirement, strategy)
        tasks.append(frontend_task)

        # 集成测试任务
        if strategy['type'] != 'simple':
            test_task = self._create_integration_test_task(requirement_id, parsed_requirement, strategy)
            tasks.append(test_task)

        return tasks

    async def _generate_domain_driven_tasks(self,
                                          parsed_requirement: dict,
                                          strategy: Dict[str, Any],
                                          system_contract: Optional[dict] = None) -> List[TaskDefinition]:
        """生成领域驱动设计的任务"""
        tasks = []
        requirement_id = parsed_requirement['requirement_id']

        # 分析领域实体
        entities = parsed_requirement.get('entities', [])
        domain_entities = [e for e in entities if e['type'] in ['actor', 'data']]

        # 为每个领域实体创建任务
        for entity in domain_entities:
            entity_name = entity['name']

            # 领域模型任务
            domain_task = self._create_domain_model_task(requirement_id, entity_name, strategy)
            tasks.append(domain_task)

            # 应用服务任务
            service_task = self._create_application_service_task(requirement_id, entity_name, strategy)
            tasks.append(service_task)

            # 接口层任务
            interface_task = self._create_interface_layer_task(requirement_id, entity_name, strategy)
            tasks.append(interface_task)

        # 跨领域关注点任务
        cross_cutting_tasks = self._create_cross_cutting_tasks(requirement_id, parsed_requirement, strategy)
        tasks.extend(cross_cutting_tasks)

        return tasks

    def _determine_task_type_from_flow(self, flow: Dict[str, Any]) -> TaskType:
        """根据流程确定任务类型"""
        actors = flow.get('actors', [])
        systems = flow.get('systems', [])

        if any('用户' in actor or '界面' in actor for actor in actors):
            return TaskType.FRONTEND
        elif systems:
            return TaskType.BACKEND
        else:
            return TaskType.BACKEND

    def _map_complexity(self, strategy_type: str) -> ComplexityLevel:
        """映射复杂度等级"""
        mapping = {
            "simple": ComplexityLevel.SIMPLE,
            "moderate": ComplexityLevel.MODERATE,
            "complex": ComplexityLevel.COMPLEX
        }
        return mapping.get(strategy_type, ComplexityLevel.MODERATE)

    def _generate_deliverables_for_task(self, task_type: TaskType, feature_name: str) -> List[Deliverable]:
        """为任务生成交付物"""
        templates = self.decomposition_rules["task_templates"]

        if task_type == TaskType.FRONTEND:
            template = templates["frontend_feature"]
        elif task_type == TaskType.BACKEND:
            template = templates["backend_api"]
        elif task_type == TaskType.DATABASE:
            template = templates["database_schema"]
        else:
            template = templates["backend_api"]  # 默认模板

        deliverables = []
        for item in template["deliverables"]:
            path = item["path"].format(
                feature_name=feature_name.lower().replace(' ', '_'),
                module_name=feature_name.lower().replace(' ', '_'),
                service_name=f"{feature_name.lower().replace(' ', '_')}_service",
                model_name=feature_name.lower().replace(' ', '_'),
                table_name=feature_name.lower().replace(' ', '_')
            )
            deliverable = Deliverable(
                path=path,
                type=item["type"],
                description=item["description"],
                template=item.get("template")
            )
            deliverables.append(deliverable)

        return deliverables

    def _generate_base_estimate(self, task_type: TaskType, strategy: Dict[str, Any]) -> TaskEstimate:
        """生成基础估算"""
        templates = self.decomposition_rules["task_templates"]

        if task_type == TaskType.FRONTEND:
            base_hours = templates["frontend_feature"]["estimation_base"]
        elif task_type == TaskType.BACKEND:
            base_hours = templates["backend_api"]["estimation_base"]
        elif task_type == TaskType.DATABASE:
            base_hours = templates["database_schema"]["estimation_base"]
        else:
            base_hours = 8.0

        # 根据策略调整估算
        multiplier = {"simple": 0.8, "moderate": 1.0, "complex": 1.5}
        adjusted_hours = base_hours * multiplier.get(strategy["type"], 1.0)

        return TaskEstimate(
            hours=adjusted_hours,
            confidence=0.8,
            skill_level="intermediate",
            risk_factors=[]
        )

    def _generate_acceptance_criteria_from_flow(self, flow: Dict[str, Any]) -> List[str]:
        """从流程生成验收标准"""
        criteria = []

        # 为每个步骤生成验收标准
        for step in flow.get('steps', [])[:3]:  # 限制数量
            criteria.append(f"支持{step}")

        # 为决策点生成验收标准
        for decision in flow.get('decision_points', [])[:2]:
            criteria.append(f"正确处理{decision}")

        return criteria

    def _get_quality_gates_for_type(self, task_type: TaskType) -> Dict[str, Any]:
        """获取任务类型的质量门禁"""
        templates = self.decomposition_rules["task_templates"]

        if task_type == TaskType.FRONTEND:
            return templates["frontend_feature"]["quality_gates"]
        elif task_type == TaskType.BACKEND:
            return templates["backend_api"]["quality_gates"]
        elif task_type == TaskType.DATABASE:
            return templates["database_schema"]["quality_gates"]
        else:
            return {
                "required": ["lint", "unit_test"],
                "thresholds": {"test_coverage": 80}
            }

    def _generate_default_constraints(self) -> Dict[str, Any]:
        """生成默认约束"""
        return {
            "forbidden_actions": [
                "直接修改生产数据",
                "硬编码敏感信息",
                "跳过安全检查"
            ],
            "scope_limitations": {
                "allowed_modules": [],
                "forbidden_modules": ["production", "admin"]
            }
        }

    def _suggest_assignees(self, task_type: TaskType) -> List[str]:
        """建议任务分配人员"""
        suggestions = {
            TaskType.FRONTEND: ["前端工程师", "UI工程师"],
            TaskType.BACKEND: ["后端工程师", "API工程师"],
            TaskType.DATABASE: ["数据库工程师", "后端工程师"],
            TaskType.TESTING: ["测试工程师", "QA工程师"],
            TaskType.DOCUMENTATION: ["技术写手", "产品经理"],
            TaskType.SECURITY: ["安全工程师", "后端工程师"],
            TaskType.INFRASTRUCTURE: ["运维工程师", "DevOps工程师"]
        }
        return suggestions.get(task_type, ["全栈工程师"])

    def _adjust_task_count(self, tasks: List[TaskDefinition], target_count: int) -> List[TaskDefinition]:
        """调整任务数量"""
        current_count = len(tasks)

        if current_count == target_count:
            return tasks
        elif current_count > target_count:
            # 合并任务
            return self._merge_tasks(tasks, target_count)
        else:
            # 拆分任务
            return self._split_tasks(tasks, target_count)

    def _merge_tasks(self, tasks: List[TaskDefinition], target_count: int) -> List[TaskDefinition]:
        """合并任务"""
        if len(tasks) <= target_count:
            return tasks

        # 简单合并策略：合并相似类型的任务
        merged_tasks = []
        task_groups = {}

        for task in tasks:
            key = task.task_type.value
            if key not in task_groups:
                task_groups[key] = []
            task_groups[key].append(task)

        for task_type, type_tasks in task_groups.items():
            if len(type_tasks) == 1:
                merged_tasks.extend(type_tasks)
            else:
                # 合并同类型任务
                merged_task = self._merge_task_group(type_tasks)
                merged_tasks.append(merged_task)

        return merged_tasks[:target_count]

    def _merge_task_group(self, tasks: List[TaskDefinition]) -> TaskDefinition:
        """合并任务组"""
        primary_task = tasks[0]

        # 合并交付物
        all_deliverables = []
        for task in tasks:
            all_deliverables.extend(task.deliverables)

        # 合并验收标准
        all_criteria = []
        for task in tasks:
            all_criteria.extend(task.acceptance_criteria)

        # 合并估算
        total_hours = sum(task.estimates.hours for task in tasks)
        avg_confidence = sum(task.estimates.confidence for task in tasks) / len(tasks)

        return TaskDefinition(
            task_id=primary_task.task_id,
            requirement_id=primary_task.requirement_id,
            title=f"合并任务: {', '.join(task.title for task in tasks)}",
            description=f"合并多个相关任务的实现",
            task_type=primary_task.task_type,
            complexity=primary_task.complexity,
            priority=primary_task.priority,
            deliverables=all_deliverables,
            dependencies=primary_task.dependencies,
            estimates=TaskEstimate(
                hours=total_hours,
                confidence=avg_confidence,
                skill_level=primary_task.estimates.skill_level,
                risk_factors=[]
            ),
            acceptance_criteria=list(set(all_criteria)),
            quality_gates=primary_task.quality_gates,
            constraints=primary_task.constraints,
            assignee_suggestions=primary_task.assignee_suggestions
        )

    def _split_tasks(self, tasks: List[TaskDefinition], target_count: int) -> List[TaskDefinition]:
        """拆分任务"""
        # 简单拆分策略：将大任务拆分为更小的子任务
        result = []

        for task in tasks:
            if task.estimates.hours > 16 and len(result) < target_count:
                # 拆分大任务
                sub_tasks = self._split_single_task(task)
                result.extend(sub_tasks)
            else:
                result.append(task)

        return result[:target_count]

    def _split_single_task(self, task: TaskDefinition) -> List[TaskDefinition]:
        """拆分单个任务"""
        # 按交付物拆分
        if len(task.deliverables) > 2:
            sub_tasks = []
            for i, deliverable in enumerate(task.deliverables):
                sub_task = TaskDefinition(
                    task_id=f"{task.task_id}-{i+1}",
                    requirement_id=task.requirement_id,
                    title=f"{task.title} - 第{i+1}部分",
                    description=f"实现{deliverable.description}",
                    task_type=task.task_type,
                    complexity=ComplexityLevel.SIMPLE,
                    priority=task.priority,
                    deliverables=[deliverable],
                    dependencies=task.dependencies,
                    estimates=TaskEstimate(
                        hours=task.estimates.hours / len(task.deliverables),
                        confidence=task.estimates.confidence,
                        skill_level=task.estimates.skill_level,
                        risk_factors=[]
                    ),
                    acceptance_criteria=[f"完成{deliverable.description}"],
                    quality_gates=task.quality_gates,
                    constraints=task.constraints,
                    assignee_suggestions=task.assignee_suggestions
                )
                sub_tasks.append(sub_task)
            return sub_tasks
        else:
            return [task]

    def _create_data_layer_task(self, requirement_id: str, parsed_requirement: dict, strategy: Dict[str, Any]) -> TaskDefinition:
        """创建数据层任务"""
        entities = parsed_requirement.get('entities', [])
        data_entities = [e for e in entities if e['type'] == 'data']

        return TaskDefinition(
            task_id=f"{requirement_id}-T-DATA-001",
            requirement_id=requirement_id,
            title="数据模型设计与实现",
            description="设计和实现业务数据模型",
            task_type=TaskType.DATABASE,
            complexity=self._map_complexity(strategy['type']),
            priority="high",
            deliverables=[
                Deliverable(
                    path="src/models/user.py",
                    type="code",
                    description="用户数据模型"
                ),
                Deliverable(
                    path="migrations/001_create_users_table.sql",
                    type="code",
                    description="用户表创建脚本"
                )
            ],
            dependencies=[],
            estimates=self._generate_base_estimate(TaskType.DATABASE, strategy),
            acceptance_criteria=[
                "数据模型支持所有业务实体",
                "数据库表结构合理",
                "支持数据迁移"
            ],
            quality_gates=self._get_quality_gates_for_type(TaskType.DATABASE),
            constraints=self._generate_default_constraints(),
            assignee_suggestions=self._suggest_assignees(TaskType.DATABASE)
        )

    def _create_backend_layer_task(self, requirement_id: str, parsed_requirement: dict, strategy: Dict[str, Any]) -> TaskDefinition:
        """创建后端服务层任务"""
        return TaskDefinition(
            task_id=f"{requirement_id}-T-BACKEND-001",
            requirement_id=requirement_id,
            title="后端服务实现",
            description="实现业务逻辑和API接口",
            task_type=TaskType.BACKEND,
            complexity=self._map_complexity(strategy['type']),
            priority="high",
            deliverables=[
                Deliverable(
                    path="src/services/auth_service.py",
                    type="code",
                    description="认证服务"
                ),
                Deliverable(
                    path="src/api/auth.py",
                    type="code",
                    description="认证API接口"
                )
            ],
            dependencies=[TaskDependency(
                task_id=f"{requirement_id}-T-DATA-001",
                dependency_type="depends_on",
                description="依赖数据模型完成"
            )],
            estimates=self._generate_base_estimate(TaskType.BACKEND, strategy),
            acceptance_criteria=[
                "API接口功能完整",
                "业务逻辑正确",
                "错误处理完善"
            ],
            quality_gates=self._get_quality_gates_for_type(TaskType.BACKEND),
            constraints=self._generate_default_constraints(),
            assignee_suggestions=self._suggest_assignees(TaskType.BACKEND)
        )

    def _create_frontend_layer_task(self, requirement_id: str, parsed_requirement: dict, strategy: Dict[str, Any]) -> TaskDefinition:
        """创建前端界面层任务"""
        return TaskDefinition(
            task_id=f"{requirement_id}-T-FRONTEND-001",
            requirement_id=requirement_id,
            title="前端界面实现",
            description="实现用户界面和交互逻辑",
            task_type=TaskType.FRONTEND,
            complexity=self._map_complexity(strategy['type']),
            priority="high",
            deliverables=[
                Deliverable(
                    path="src/views/Login.vue",
                    type="code",
                    description="登录页面组件"
                ),
                Deliverable(
                    path="src/components/auth/",
                    type="code",
                    description="认证相关组件"
                )
            ],
            dependencies=[TaskDependency(
                task_id=f"{requirement_id}-T-BACKEND-001",
                dependency_type="depends_on",
                description="依赖后端API完成"
            )],
            estimates=self._generate_base_estimate(TaskType.FRONTEND, strategy),
            acceptance_criteria=[
                "界面美观易用",
                "交互流程正确",
                "响应式设计"
            ],
            quality_gates=self._get_quality_gates_for_type(TaskType.FRONTEND),
            constraints=self._generate_default_constraints(),
            assignee_suggestions=self._suggest_assignees(TaskType.FRONTEND)
        )

    def _create_integration_test_task(self, requirement_id: str, parsed_requirement: dict, strategy: Dict[str, Any]) -> TaskDefinition:
        """创建集成测试任务"""
        return TaskDefinition(
            task_id=f"{requirement_id}-T-TEST-001",
            requirement_id=requirement_id,
            title="集成测试实现",
            description="实现端到端集成测试",
            task_type=TaskType.TESTING,
            complexity=self._map_complexity(strategy['type']),
            priority="medium",
            deliverables=[
                Deliverable(
                    path="tests/integration/test_auth_flow.py",
                    type="test",
                    description="认证流程集成测试"
                )
            ],
            dependencies=[
                TaskDependency(
                    task_id=f"{requirement_id}-T-BACKEND-001",
                    dependency_type="depends_on",
                    description="依赖后端服务完成"
                ),
                TaskDependency(
                    task_id=f"{requirement_id}-T-FRONTEND-001",
                    dependency_type="depends_on",
                    description="依赖前端界面完成"
                )
            ],
            estimates=self._generate_base_estimate(TaskType.TESTING, strategy),
            acceptance_criteria=[
                "测试覆盖主要业务流程",
                "测试环境稳定",
                "测试结果可靠"
            ],
            quality_gates=self._get_quality_gates_for_type(TaskType.TESTING),
            constraints=self._generate_default_constraints(),
            assignee_suggestions=self._suggest_assignees(TaskType.TESTING)
        )

    async def _assess_risks(self, tasks: List[TaskDefinition], strategy: Dict[str, Any]) -> Dict[str, Any]:
        """评估风险"""
        risks = {
            "technical_risks": [],
            "schedule_risks": [],
            "resource_risks": [],
            "dependency_risks": []
        }

        # 技术风险
        for task in tasks:
            if task.complexity == ComplexityLevel.COMPLEX:
                risks["technical_risks"].append({
                    "task_id": task.task_id,
                    "risk": "复杂任务实现难度大",
                    "mitigation": "增加技术评审和原型验证"
                })

        # 进度风险
        total_hours = sum(task.estimates.hours for task in tasks)
        if total_hours > 40:  # 假设40小时为一周工作量
            risks["schedule_risks"].append({
                "risk": f"总工作量{total_hours}小时可能超出预期",
                "mitigation": "考虑分阶段交付或增加人力"
            })

        # 资源风险
        task_types = [task.task_type for task in tasks]
        if task_types.count(TaskType.BACKEND) > 2:
            risks["resource_risks"].append({
                "risk": "后端开发任务较多，可能资源不足",
                "mitigation": "合理安排开发优先级或增加后端人力"
            })

        # 依赖风险
        for task in tasks:
            if len(task.dependencies) > 2:
                risks["dependency_risks"].append({
                    "task_id": task.task_id,
                    "risk": f"任务有{len(task.dependencies)}个依赖，可能阻塞",
                    "mitigation": "优化依赖关系或并行化开发"
                })

        return risks

    def _calculate_decomposition_confidence(self,
                                           parsed_requirement: dict,
                                           tasks: List[TaskDefinition],
                                           strategy: Dict[str, Any]) -> float:
        """计算分解置信度"""
        confidence_factors = []

        # 基于需求解析置信度
        req_confidence = parsed_requirement.get('confidence_score', 0.5)
        confidence_factors.append(req_confidence)

        # 基于任务覆盖度
        if tasks:
            task_coverage = min(len(tasks) / strategy['task_count_target'], 1.0)
            confidence_factors.append(task_coverage)
        else:
            confidence_factors.append(0.0)

        # 基于估算一致性
        if tasks:
            estimates = [task.estimates.confidence for task in tasks]
            avg_estimate_confidence = sum(estimates) / len(estimates)
            confidence_factors.append(avg_estimate_confidence)
        else:
            confidence_factors.append(0.5)

        # 基于策略匹配度
        strategy_match = 0.8  # 假设策略选择合理
        confidence_factors.append(strategy_match)

        return sum(confidence_factors) / len(confidence_factors)

    def save_decomposition_result(self, result: DecompositionResult, output_path: str):
        """保存分解结果"""
        output_data = {
            "requirement_id": result.requirement_id,
            "decomposed_at": datetime.now().isoformat(),
            "tasks": [
                {
                    "task_id": task.task_id,
                    "requirement_id": task.requirement_id,
                    "title": task.title,
                    "description": task.description,
                    "task_type": task.task_type.value,
                    "complexity": task.complexity.value,
                    "priority": task.priority,
                    "deliverables": [
                        {
                            "path": d.path,
                            "type": d.type,
                            "description": d.description,
                            "template": d.template
                        }
                        for d in task.deliverables
                    ],
                    "dependencies": [
                        {
                            "task_id": dep.task_id,
                            "type": dep.dependency_type,
                            "description": dep.description
                        }
                        for dep in task.dependencies
                    ],
                    "estimates": {
                        "hours": task.estimates.hours,
                        "confidence": task.estimates.confidence,
                        "skill_level": task.estimates.skill_level,
                        "risk_factors": task.estimates.risk_factors
                    },
                    "acceptance_criteria": task.acceptance_criteria,
                    "quality_gates": task.quality_gates,
                    "constraints": task.constraints,
                    "assignee_suggestions": task.assignee_suggestions
                }
                for task in result.tasks
            ],
            "dependencies": result.dependencies,
            "total_estimate": result.total_estimate,
            "decomposition_strategy": result.decomposition_strategy,
            "confidence_score": result.confidence_score,
            "risk_assessment": result.risk_assessment
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

# 辅助类
class ComplexityAnalyzer:
    """复杂度分析器"""
    pass

class DependencyAnalyzer:
    """依赖关系分析器"""

    async def analyze_dependencies(self, tasks: List[TaskDefinition]) -> Dict[str, List[TaskDependency]]:
        """分析任务依赖关系"""
        dependencies = {}

        for task in tasks:
            task_deps = []

            # 分析任务类型间的依赖关系
            if task.task_type == TaskType.FRONTEND:
                # 前端任务通常依赖后端任务
                backend_tasks = [t for t in tasks if t.task_type == TaskType.BACKEND]
                for backend_task in backend_tasks:
                    task_deps.append(TaskDependency(
                        task_id=backend_task.task_id,
                        dependency_type="depends_on",
                        description="前端依赖后端API"
                    ))

            elif task.task_type == TaskType.BACKEND:
                # 后端任务通常依赖数据层任务
                data_tasks = [t for t in tasks if t.task_type == TaskType.DATABASE]
                for data_task in data_tasks:
                    task_deps.append(TaskDependency(
                        task_id=data_task.task_id,
                        dependency_type="depends_on",
                        description="后端依赖数据模型"
                    ))

            elif task.task_type == TaskType.TESTING:
                # 测试任务依赖所有实现任务
                impl_tasks = [t for t in tasks if t.task_type != TaskType.TESTING]
                for impl_task in impl_tasks:
                    task_deps.append(TaskDependency(
                        task_id=impl_task.task_id,
                        dependency_type="depends_on",
                        description="测试依赖功能实现"
                    ))

            dependencies[task.task_id] = task_deps

        return dependencies

class EstimationModel:
    """估算模型"""

    async def estimate_tasks(self, tasks: List[TaskDefinition], team_capacity: Optional[dict] = None) -> Dict[str, float]:
        """估算任务工作量"""
        total_hours = sum(task.estimates.hours for task in tasks)

        return {
            "total_hours": total_hours,
            "working_days": total_hours / 8,  # 假设8小时工作日
            "calendar_days": total_hours / 6,  # 考虑效率损失
            "confidence": sum(task.estimates.confidence for task in tasks) / len(tasks) if tasks else 0
        }

async def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="任务智能分解引擎")
    parser.add_argument("--input", required=True, help="结构化需求文件路径")
    parser.add_argument("--system-contract", help="系统契约文件路径")
    parser.add_argument("--team-capacity", help="团队能力配置文件路径")
    parser.add_argument("--output", required=True, help="分解结果输出路径")

    args = parser.parse_args()

    try:
        # 加载结构化需求
        with open(args.input, 'r', encoding='utf-8') as f:
            parsed_requirement = json.load(f)

        # 加载系统契约（可选）
        system_contract = None
        if args.system_contract:
            with open(args.system_contract, 'r', encoding='utf-8') as f:
                system_contract = yaml.safe_load(f)

        # 加载团队能力（可选）
        team_capacity = None
        if args.team_capacity:
            with open(args.team_capacity, 'r', encoding='utf-8') as f:
                team_capacity = json.load(f)

        # 创建分解器
        decomposer = TaskDecomposer()

        # 执行分解
        result = await decomposer.decompose_requirement(
            parsed_requirement,
            system_contract,
            team_capacity
        )

        # 保存结果
        decomposer.save_decomposition_result(result, args.output)

        print(f"✅ 任务分解完成")
        print(f"   需求ID: {result.requirement_id}")
        print(f"   生成任务: {len(result.tasks)}个")
        print(f"   总工作量: {result.total_estimate['total_hours']:.1f}小时")
        print(f"   置信度: {result.confidence_score:.1%}")
        print(f"   分解策略: {result.decomposition_strategy['type']}")
        print(f"   输出文件: {args.output}")

        # 显示任务概览
        print(f"\n📋 任务概览:")
        for task in result.tasks:
            print(f"   {task.task_id}: {task.title} ({task.task_type.value}, {task.estimates.hours:.1f}h)")

    except Exception as e:
        print(f"❌ 分解失败: {str(e)}")
        return 1

    return 0

if __name__ == "__main__":
    exit(asyncio.run(main()))