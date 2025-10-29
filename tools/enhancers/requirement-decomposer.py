#!/usr/bin/env python3
"""
需求分解增强器
将标准化的EPIC需求分解为Claude可执行的工作项

功能：
1. 智能需求分解 - 将EPIC分解为具体工作项
2. 复杂度评估 - 评估每个工作项的复杂度和工时
3. 优先级排序 - 根据依赖关系和业务价值排序
4. 依赖验证 - 验证工作项之间的依赖关系
5. 执行顺序优化 - 优化任务执行顺序
"""

import json
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import re

@dataclass
class WorkItem:
    """工作项数据结构"""
    work_item_id: str
    title: str
    type: str  # backend, frontend, database, testing, infra, documentation
    priority: str  # P0, P1, P2, P3
    estimated_hours: int
    complexity: str  # simple, medium, complex
    acceptance_criteria: List[str]
    technical_requirements: Dict[str, Any]
    dependencies: List[str]
    deliverables: List[str]
    business_value: str
    risk_level: str  # low, medium, high

@dataclass
class EpicDecomposition:
    """EPIC分解结果"""
    epic_id: str
    decomposition_strategy: str
    total_work_items: int
    total_estimated_hours: int
    work_items: List[WorkItem]
    execution_phases: List[Dict[str, Any]]
    risk_assessment: Dict[str, Any]

class RequirementDecomposer:
    """需求分解器"""

    def __init__(self, standards_dir: str = "docs/technical-standards"):
        self.standards_dir = Path(standards_dir)
        self.api_standard = self.standards_dir / "tech-stack-standardization.md"
        self.data_models = self.standards_dir.parent / "data_models" / "index.yaml"

        # 工作项类型定义
        self.work_item_types = {
            "backend": {
                "description": "后端服务开发",
                "typical_tasks": ["API开发", "业务逻辑", "数据处理", "服务集成"],
                "avg_hours": 16,
                "complexity_factor": 1.2
            },
            "frontend": {
                "description": "前端界面开发",
                "typical_tasks": ["组件开发", "页面实现", "交互逻辑", "状态管理"],
                "avg_hours": 14,
                "complexity_factor": 1.0
            },
            "database": {
                "description": "数据库相关",
                "typical_tasks": ["表设计", "索引优化", "数据迁移", "查询优化"],
                "avg_hours": 8,
                "complexity_factor": 0.8
            },
            "testing": {
                "description": "测试相关",
                "typical_tasks": ["单元测试", "集成测试", "E2E测试", "性能测试"],
                "avg_hours": 10,
                "complexity_factor": 0.9
            },
            "infra": {
                "description": "基础设施",
                "typical_tasks": ["部署配置", "监控设置", "CI/CD", "环境管理"],
                "avg_hours": 8,
                "complexity_factor": 0.7
            },
            "documentation": {
                "description": "文档编写",
                "typical_tasks": ["API文档", "用户手册", "技术文档", "操作指南"],
                "avg_hours": 6,
                "complexity_factor": 0.5
            }
        }

        # 复杂度评估规则
        self.complexity_rules = {
            "simple": {
                "hours_range": (4, 12),
                "story_points_range": (1, 3),
                "indicators": ["单一功能", "明确需求", "少量依赖", "标准实现"]
            },
            "medium": {
                "hours_range": (12, 24),
                "story_points_range": (3, 5),
                "indicators": ["多个功能", "需要设计", "中等依赖", "常规实现"]
            },
            "complex": {
                "hours_range": (24, 48),
                "story_points_range": (5, 8),
                "indicators": ["复杂业务", "需要架构", "多个依赖", "创新实现"]
            }
        }

    def decompose_epic_to_work_items(self, epic_data: Dict[str, Any]) -> EpicDecomposition:
        """将EPIC分解为工作项"""

        epic_id = epic_data.get("epic_id", "")
        epic_title = epic_data.get("metadata", {}).get("title", "")
        business_requirements = epic_data.get("business_requirements", {})
        technical_constraints = epic_data.get("technical_constraints", {})

        print(f"🔍 开始分解EPIC: {epic_id} - {epic_title}")

        # 1. 分析功能特性
        features = self._extract_features(epic_data)
        print(f"📋 识别到 {len(features)} 个主要功能特性")

        # 2. 生成工作项
        work_items = []
        for i, feature in enumerate(features):
            feature_work_items = self._generate_work_items_for_feature(
                epic_id, feature, i + 1, business_requirements, technical_constraints
            )
            work_items.extend(feature_work_items)

        # 3. 添加通用工作项
        common_work_items = self._generate_common_work_items(epic_id, epic_data)
        work_items.extend(common_work_items)

        # 4. 评估复杂度和工时
        self._estimate_complexity_and_hours(work_items, epic_data)

        # 5. 设置优先级
        self._set_priorities(work_items, epic_data)

        # 6. 验证依赖关系
        self._validate_dependencies(work_items)

        # 7. 优化执行顺序
        execution_phases = self._optimize_execution_order(work_items)

        # 8. 风险评估
        risk_assessment = self._assess_risks(work_items, epic_data)

        # 9. 生成分解结果
        decomposition = EpicDecomposition(
            epic_id=epic_id,
            decomposition_strategy="functional_technical",
            total_work_items=len(work_items),
            total_estimated_hours=sum(item.estimated_hours for item in work_items),
            work_items=work_items,
            execution_phases=execution_phases,
            risk_assessment=risk_assessment
        )

        print(f"✅ EPIC分解完成: {len(work_items)} 个工作项，总计 {decomposition.total_estimated_hours} 小时")

        return decomposition

    def _extract_features(self, epic_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从EPIC数据中提取功能特性"""
        features = []

        # 从acceptance_criteria提取功能
        business_requirements = epic_data.get("business_requirements", {})
        acceptance_criteria = business_requirements.get("acceptance_criteria", [])

        for i, criterion in enumerate(acceptance_criteria):
            if isinstance(criterion, str):
                # 将验收标准转换为功能特性
                feature = {
                    "id": f"feature_{i+1}",
                    "title": self._extract_feature_title(criterion),
                    "description": criterion,
                    "type": self._classify_feature_type(criterion),
                    "priority": self._extract_feature_priority(criterion)
                }
                features.append(feature)

        # 从technical_constraints提取技术特性
        tech_constraints = epic_data.get("technical_constraints", {})
        if tech_constraints.get("technology_stack"):
            tech_stack = tech_constraints["technology_stack"]
            if isinstance(tech_stack, list):
                for tech in tech_stack:
                    if "database" in tech.lower() or "db" in tech.lower():
                        features.append({
                            "id": f"tech_feature_{len(features)+1}",
                            "title": "数据库设计和实现",
                            "description": f"基于{tech}的数据库设计",
                            "type": "database",
                            "priority": "P1"
                        })

        # 确保至少有基本的工作项
        if not features:
            features = [
                {
                    "id": "feature_1",
                    "title": "核心功能实现",
                    "description": "实现主要业务功能",
                    "type": "backend",
                    "priority": "P0"
                }
            ]

        return features

    def _extract_feature_title(self, criterion: str) -> str:
        """从验收标准中提取功能标题"""
        # 简单的标题提取逻辑
        if "登录" in criterion or "认证" in criterion:
            return "用户认证功能"
        elif "注册" in criterion:
            return "用户注册功能"
        elif "权限" in criterion or "授权" in criterion:
            return "权限管理功能"
        elif "API" in criterion:
            return "API接口实现"
        elif "数据库" in criterion or "数据" in criterion:
            return "数据管理功能"
        elif "界面" in criterion or "UI" in criterion:
            return "用户界面实现"
        else:
            # 提取前20个字符作为标题
            return criterion[:20] + "..." if len(criterion) > 20 else criterion

    def _classify_feature_type(self, criterion: str) -> str:
        """分类功能类型"""
        criterion_lower = criterion.lower()

        if any(word in criterion_lower for word in ["api", "接口", "服务", "后端"]):
            return "backend"
        elif any(word in criterion_lower for word in ["界面", "ui", "前端", "页面"]):
            return "frontend"
        elif any(word in criterion_lower for word in ["数据库", "数据", "表", "存储"]):
            return "database"
        elif any(word in criterion_lower for word in ["测试", "验证", "质量"]):
            return "testing"
        elif any(word in criterion_lower for word in ["部署", "运维", "监控"]):
            return "infra"
        else:
            return "backend"  # 默认为后端

    def _extract_feature_priority(self, criterion: str) -> str:
        """提取功能优先级"""
        criterion_lower = criterion.lower()

        if any(word in criterion_lower for word in ["必须", "核心", "关键", "重要"]):
            return "P0"
        elif any(word in criterion_lower for word in ["应该", "需要", "主要"]):
            return "P1"
        elif any(word in criterion_lower for word in ["可以", "次要", "辅助"]):
            return "P2"
        else:
            return "P1"  # 默认P1

    def _generate_work_items_for_feature(self, epic_id: str, feature: Dict[str, Any],
                                       feature_index: int, business_requirements: Dict[str, Any],
                                       technical_constraints: Dict[str, Any]) -> List[WorkItem]:
        """为单个功能生成工作项"""
        work_items = []
        feature_id = feature["id"]
        feature_title = feature["title"]
        feature_type = feature["type"]

        # 根据功能类型生成相应的工作项
        if feature_type == "backend":
            work_items.extend(self._generate_backend_work_items(epic_id, feature, feature_index))
        elif feature_type == "frontend":
            work_items.extend(self._generate_frontend_work_items(epic_id, feature, feature_index))
        elif feature_type == "database":
            work_items.extend(self._generate_database_work_items(epic_id, feature, feature_index))

        # 总是生成测试工作项
        test_work_item = self._generate_testing_work_item(epic_id, feature, feature_index)
        work_items.append(test_work_item)

        return work_items

    def _generate_backend_work_items(self, epic_id: str, feature: Dict[str, Any],
                                   feature_index: int) -> List[WorkItem]:
        """生成后端工作项"""
        work_items = []
        feature_id = feature["id"]
        feature_title = feature["title"]

        # API开发工作项
        api_work_item = WorkItem(
            work_item_id=f"WI-{epic_id.split('-')[-1]}-{feature_index:02d}-API",
            title=f"{feature_title} - API开发",
            type="backend",
            priority=feature.get("priority", "P1"),
            estimated_hours=16,  # 将在后续步骤中调整
            complexity="medium",
            acceptance_criteria=[
                f"实现{feature_title}的核心API接口",
                "API响应格式符合规范",
                "错误处理完整",
                "API文档完整"
            ],
            technical_requirements={
                "framework": "FastAPI",
                "documentation": "OpenAPI/Swagger",
                "testing": "pytest",
                "validation": "Pydantic"
            },
            dependencies=[],
            deliverables=[
                f"src/api/{feature_id.lower()}.py",
                f"src/services/{feature_id.lower()}_service.py",
                f"src/models/{feature_id.lower()}.py",
                f"tests/test_{feature_id.lower()}.py",
                f"docs/api-{feature_id.lower()}.md"
            ],
            business_value=feature["description"],
            risk_level="medium"
        )
        work_items.append(api_work_item)

        # 业务逻辑工作项
        logic_work_item = WorkItem(
            work_item_id=f"WI-{epic_id.split('-')[-1]}-{feature_index:02d}-LOGIC",
            title=f"{feature_title} - 业务逻辑",
            type="backend",
            priority=feature.get("priority", "P1"),
            estimated_hours=12,
            complexity="medium",
            acceptance_criteria=[
                f"实现{feature_title}的业务逻辑",
                "数据处理正确",
                "业务规则完整",
                "异常处理完善"
            ],
            technical_requirements={
                "pattern": "Service Layer Pattern",
                "validation": "Input validation",
                "error_handling": "Custom exceptions",
                "logging": "Structured logging"
            },
            dependencies=[api_work_item.work_item_id],
            deliverables=[
                f"src/services/{feature_id.lower()}_service.py",
                f"src/utils/{feature_id.lower()}_utils.py",
                f"src/exceptions/{feature_id.lower()}_exceptions.py"
            ],
            business_value=feature["description"],
            risk_level="medium"
        )
        work_items.append(logic_work_item)

        return work_items

    def _generate_frontend_work_items(self, epic_id: str, feature: Dict[str, Any],
                                    feature_index: int) -> List[WorkItem]:
        """生成前端工作项"""
        work_items = []
        feature_id = feature["id"]
        feature_title = feature["title"]

        # 组件开发工作项
        component_work_item = WorkItem(
            work_item_id=f"WI-{epic_id.split('-')[-1]}-{feature_index:02d}-COMP",
            title=f"{feature_title} - 组件开发",
            type="frontend",
            priority=feature.get("priority", "P1"),
            estimated_hours=14,
            complexity="medium",
            acceptance_criteria=[
                f"实现{feature_title}的UI组件",
                "组件响应式设计",
                "用户体验良好",
                "组件可复用"
            ],
            technical_requirements={
                "framework": "Vue 3",
                "language": "TypeScript",
                "ui_library": "Element Plus",
                "state_management": "Pinia"
            },
            dependencies=[],
            deliverables=[
                f"src/components/{feature_id.lower()}/",
                f"src/views/{feature_id.lower()}.vue",
                f"src/stores/{feature_id.lower()}.ts",
                f"src/types/{feature_id.lower()}.ts"
            ],
            business_value=feature["description"],
            risk_level="medium"
        )
        work_items.append(component_work_item)

        return work_items

    def _generate_database_work_items(self, epic_id: str, feature: Dict[str, Any],
                                     feature_index: int) -> List[WorkItem]:
        """生成数据库工作项"""
        work_items = []
        feature_id = feature["id"]
        feature_title = feature["title"]

        # 数据模型设计工作项
        model_work_item = WorkItem(
            work_item_id=f"WI-{epic_id.split('-')[-1]}-{feature_index:02d}-DB",
            title=f"{feature_title} - 数据模型设计",
            type="database",
            priority=feature.get("priority", "P1"),
            estimated_hours=8,
            complexity="simple",
            acceptance_criteria=[
                f"设计{feature_title}的数据模型",
                "表结构符合规范",
                "索引设计合理",
                "数据完整性约束"
            ],
            technical_requirements={
                "database": "PostgreSQL",
                "orm": "SQLAlchemy",
                "migration": "Alembic",
                "validation": "Data integrity"
            },
            dependencies=[],
            deliverables=[
                f"src/models/{feature_id.lower()}.py",
                f"migrations/create_{feature_id.lower()}_table.py",
                f"src/schemas/{feature_id.lower()}_schema.py"
            ],
            business_value=feature["description"],
            risk_level="low"
        )
        work_items.append(model_work_item)

        return work_items

    def _generate_testing_work_item(self, epic_id: str, feature: Dict[str, Any],
                                  feature_index: int) -> WorkItem:
        """生成测试工作项"""
        feature_id = feature["id"]
        feature_title = feature["title"]

        testing_work_item = WorkItem(
            work_item_id=f"WI-{epic_id.split('-')[-1]}-{feature_index:02d}-TEST",
            title=f"{feature_title} - 测试",
            type="testing",
            priority=feature.get("priority", "P1"),
            estimated_hours=10,
            complexity="medium",
            acceptance_criteria=[
                f"完成{feature_title}的单元测试",
                "测试覆盖率 > 80%",
                "集成测试通过",
                "性能测试满足要求"
            ],
            technical_requirements={
                "framework": "pytest",
                "coverage": "pytest-cov",
                "mocking": "pytest-mock",
                "assertions": "Custom assertions"
            },
            dependencies=[
                f"WI-{epic_id.split('-')[-1]}-{feature_index:02d}-API",
                f"WI-{epic_id.split('-')[-1]}-{feature_index:02d}-LOGIC"
            ],
            deliverables=[
                f"tests/test_{feature_id.lower()}.py",
                f"tests/integration/test_{feature_id.lower()}.py",
                f"tests/conftest.py",
                f"reports/coverage_{feature_id.lower()}.html"
            ],
            business_value=f"确保{feature_title}的质量和稳定性",
            risk_level="medium"
        )

        return testing_work_item

    def _generate_common_work_items(self, epic_id: str, epic_data: Dict[str, Any]) -> List[WorkItem]:
        """生成通用工作项"""
        common_work_items = []

        # 文档工作项
        doc_work_item = WorkItem(
            work_item_id=f"WI-{epic_id.split('-')[-1]}-DOC",
            title=f"{epic_id} - 文档编写",
            type="documentation",
            priority="P2",
            estimated_hours=6,
            complexity="simple",
            acceptance_criteria=[
                "API文档完整",
                "用户手册清晰",
                "技术文档详细",
                "部署文档准确"
            ],
            technical_requirements={
                "format": "Markdown",
                "api_docs": "OpenAPI/Swagger",
                "diagrams": "Mermaid",
                "examples": "Code examples"
            },
            dependencies=[],
            deliverables=[
                f"docs/api/{epic_id.lower()}.md",
                f"docs/user/{epic_id.lower()}.md",
                f"docs/deployment/{epic_id.lower()}.md"
            ],
            business_value="确保项目文档完整，便于维护和使用",
            risk_level="low"
        )
        common_work_items.append(doc_work_item)

        # 部署配置工作项
        deploy_work_item = WorkItem(
            work_item_id=f"WI-{epic_id.split('-')[-1]}-DEPLOY",
            title=f"{epic_id} - 部署配置",
            type="infra",
            priority="P2",
            estimated_hours=8,
            complexity="medium",
            acceptance_criteria=[
                "Docker配置完整",
                "部署脚本可用",
                "环境配置正确",
                "监控配置到位"
            ],
            technical_requirements={
                "containerization": "Docker",
                "orchestration": "Docker Compose",
                "environment": "Environment variables",
                "monitoring": "Health checks"
            },
            dependencies=[],
            deliverables=[
                f"Dockerfile.{epic_id.lower()}",
                f"docker-compose.{epic_id.lower()}.yml",
                f".env.{epic_id.lower()}.example",
                f"scripts/deploy-{epic_id.lower()}.sh"
            ],
            business_value="确保项目可以顺利部署和运行",
            risk_level="medium"
        )
        common_work_items.append(deploy_work_item)

        return common_work_items

    def _estimate_complexity_and_hours(self, work_items: List[WorkItem], epic_data: Dict[str, Any]):
        """评估工作项的复杂度和工时"""
        epic_complexity = epic_data.get("metadata", {}).get("complexity", "medium")
        base_story_points = epic_data.get("metadata", {}).get("story_points", 5)

        for work_item in work_items:
            # 基于工作项类型和EPIC复杂度调整
            type_config = self.work_item_types.get(work_item.type, self.work_item_types["backend"])
            base_hours = type_config["avg_hours"]
            complexity_factor = type_config["complexity_factor"]

            # 根据EPIC复杂度调整
            if epic_complexity == "complex":
                complexity_factor *= 1.5
            elif epic_complexity == "simple":
                complexity_factor *= 0.8

            # 根据工作项数量调整（避免工作量过大）
            if len(work_items) > 10:
                complexity_factor *= 0.9

            # 计算最终工时
            estimated_hours = int(base_hours * complexity_factor)

            # 确保工时在合理范围内
            estimated_hours = max(4, min(48, estimated_hours))

            work_item.estimated_hours = estimated_hours

            # 根据工时确定复杂度
            if estimated_hours <= 12:
                work_item.complexity = "simple"
            elif estimated_hours <= 24:
                work_item.complexity = "medium"
            else:
                work_item.complexity = "complex"

    def _set_priorities(self, work_items: List[WorkItem], epic_data: Dict[str, Any]):
        """设置工作项优先级"""
        epic_priority = epic_data.get("metadata", {}).get("priority", "P1")

        # 根据工作项类型和依赖关系调整优先级
        for work_item in work_items:
            if work_item.type in ["backend", "database"]:
                # 后端和数据库通常是高优先级
                if work_item.priority == "P1" and epic_priority == "P0":
                    work_item.priority = "P0"
            elif work_item.type == "testing":
                # 测试的优先级通常比被测试的功能低一级
                if work_item.priority == "P0":
                    work_item.priority = "P1"
                elif work_item.priority == "P1":
                    work_item.priority = "P2"

    def _validate_dependencies(self, work_items: List[WorkItem]):
        """验证工作项之间的依赖关系"""
        work_item_ids = {item.work_item_id for item in work_items}

        for work_item in work_items:
            # 检查依赖的工作项是否存在
            valid_dependencies = []
            for dep_id in work_item.dependencies:
                if dep_id in work_item_ids:
                    valid_dependencies.append(dep_id)
                else:
                    print(f"⚠️ 警告: 工作项 {work_item.work_item_id} 依赖的 {dep_id} 不存在")

            work_item.dependencies = valid_dependencies

            # 避免循环依赖（简单检查）
            if work_item.work_item_id in work_item.dependencies:
                work_item.dependencies.remove(work_item.work_item_id)

    def _optimize_execution_order(self, work_items: List[WorkItem]) -> List[Dict[str, Any]]:
        """优化工作项执行顺序"""
        # 按优先级分组
        priority_groups = {"P0": [], "P1": [], "P2": [], "P3": []}
        for item in work_items:
            priority_groups[item.priority].append(item)

        phases = []
        phase_number = 1

        # Phase 1: 无依赖的P0任务
        p0_no_deps = [item for item in priority_groups["P0"] if not item.dependencies]
        if p0_no_deps:
            phases.append({
                "phase": phase_number,
                "name": "核心基础功能",
                "work_items": [item.work_item_id for item in p0_no_deps],
                "estimated_hours": sum(item.estimated_hours for item in p0_no_deps),
                "description": "实现核心业务功能，为后续功能提供基础"
            })
            phase_number += 1

        # Phase 2: 有依赖的P0任务和无依赖的P1任务
        remaining_p0 = [item for item in priority_groups["P0"] if item not in p0_no_deps]
        p1_no_deps = [item for item in priority_groups["P1"] if not item.dependencies]
        phase_2_items = remaining_p0 + p1_no_deps
        if phase_2_items:
            phases.append({
                "phase": phase_number,
                "name": "主要功能实现",
                "work_items": [item.work_item_id for item in phase_2_items],
                "estimated_hours": sum(item.estimated_hours for item in phase_2_items),
                "description": "实现主要业务功能和辅助功能"
            })
            phase_number += 1

        # Phase 3: 剩余的P1任务和P2任务
        remaining_p1 = [item for item in priority_groups["P1"] if item not in p1_no_deps]
        p2_items = remaining_p1 + priority_groups["P2"]
        if p2_items:
            phases.append({
                "phase": phase_number,
                "name": "完善和优化",
                "work_items": [item.work_item_id for item in p2_items],
                "estimated_hours": sum(item.estimated_hours for item in p2_items),
                "description": "完善功能细节，进行测试和优化"
            })
            phase_number += 1

        # Phase 4: P3任务和文档
        if priority_groups["P3"]:
            phases.append({
                "phase": phase_number,
                "name": "收尾和文档",
                "work_items": [item.work_item_id for item in priority_groups["P3"]],
                "estimated_hours": sum(item.estimated_hours for item in priority_groups["P3"]),
                "description": "完成收尾工作和文档编写"
            })

        return phases

    def _assess_risks(self, work_items: List[WorkItem], epic_data: Dict[str, Any]) -> Dict[str, Any]:
        """评估项目风险"""
        risk_factors = []

        # 技术复杂度风险
        complex_items = [item for item in work_items if item.complexity == "complex"]
        if len(complex_items) > len(work_items) * 0.3:
            risk_factors.append({
                "type": "技术复杂度",
                "level": "high",
                "description": f"复杂工作项占比过高 ({len(complex_items)}/{len(work_items)})",
                "mitigation": "增加技术调研时间，考虑分阶段实现"
            })

        # 依赖关系风险
        high_dep_items = [item for item in work_items if len(item.dependencies) > 3]
        if high_dep_items:
            risk_factors.append({
                "type": "依赖关系",
                "level": "medium",
                "description": f"存在依赖过多的工作项: {[item.work_item_id for item in high_dep_items]}",
                "mitigation": "优化依赖关系，考虑并行开发"
            })

        # 工作量风险
        total_hours = sum(item.estimated_hours for item in work_items)
        if total_hours > 200:
            risk_factors.append({
                "type": "工作量",
                "level": "medium",
                "description": f"总工作量较大 ({total_hours}小时)",
                "mitigation": "考虑分阶段交付，优先实现核心功能"
            })

        # 技能风险
        type_distribution = {}
        for item in work_items:
            type_distribution[item.type] = type_distribution.get(item.type, 0) + 1

        if "backend" in type_distribution and type_distribution["backend"] > 5:
            risk_factors.append({
                "type": "技能需求",
                "level": "medium",
                "description": "后端开发工作量较大，需要足够的后端开发资源",
                "mitigation": "确保团队有足够的后端开发技能，考虑培训或外包"
            })

        # 计算总体风险等级
        risk_levels = {"low": 0, "medium": 1, "high": 2}
        overall_risk_score = sum(risk_levels[factor["level"]] for factor in risk_factors)

        if overall_risk_score == 0:
            overall_risk = "low"
        elif overall_risk_score <= 2:
            overall_risk = "medium"
        else:
            overall_risk = "high"

        return {
            "overall_risk": overall_risk,
            "risk_factors": risk_factors,
            "mitigation_strategies": [factor["mitigation"] for factor in risk_factors],
            "recommended_actions": self._generate_risk_actions(risk_factors)
        }

    def _generate_risk_actions(self, risk_factors: List[Dict[str, Any]]) -> List[str]:
        """生成风险应对行动建议"""
        actions = []

        for factor in risk_factors:
            if factor["type"] == "技术复杂度":
                actions.extend([
                    "增加技术调研和原型开发时间",
                    "考虑引入技术专家进行咨询",
                    "制定详细的技术实现方案"
                ])
            elif factor["type"] == "依赖关系":
                actions.extend([
                    "重新审视工作项分解逻辑",
                    "建立清晰的工作项依赖管理机制",
                    "考虑使用项目管理工具跟踪依赖"
                ])
            elif factor["type"] == "工作量":
                actions.extend([
                    "与利益相关者确认优先级",
                    "考虑分阶段交付策略",
                    "增加团队资源或调整预期时间"
                ])
            elif factor["type"] == "技能需求":
                actions.extend([
                    "评估团队当前技能水平",
                    "安排技能培训或知识分享",
                    "考虑外部技术支持"
                ])

        return list(set(actions))  # 去重

    def save_decomposition(self, decomposition: EpicDecomposition, output_path: str):
        """保存分解结果"""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # 转换为可序列化的格式
        result = {
            "epic_id": decomposition.epic_id,
            "decomposition_strategy": decomposition.decomposition_strategy,
            "total_work_items": decomposition.total_work_items,
            "total_estimated_hours": decomposition.total_estimated_hours,
            "work_items": [
                {
                    "work_item_id": item.work_item_id,
                    "title": item.title,
                    "type": item.type,
                    "priority": item.priority,
                    "estimated_hours": item.estimated_hours,
                    "complexity": item.complexity,
                    "acceptance_criteria": item.acceptance_criteria,
                    "technical_requirements": item.technical_requirements,
                    "dependencies": item.dependencies,
                    "deliverables": item.deliverables,
                    "business_value": item.business_value,
                    "risk_level": item.risk_level
                }
                for item in decomposition.work_items
            ],
            "execution_phases": decomposition.execution_phases,
            "risk_assessment": decomposition.risk_assessment,
            "generated_at": datetime.now().isoformat()
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"📄 分解结果已保存到: {output_file}")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='需求分解增强器')
    parser.add_argument('--input', '-i', required=True, help='输入的标准化需求文件路径')
    parser.add_argument('--output', '-o', help='输出的工作项文件路径')
    parser.add_argument('--standards-dir', default='docs/technical-standards', help='技术标准目录')

    args = parser.parse_args()

    # 创建分解器
    decomposer = RequirementDecomposer(args.standards_dir)

    # 读取输入文件
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"❌ 错误: 输入文件不存在: {input_path}")
        return 1

    with open(input_path, 'r', encoding='utf-8') as f:
        epic_data = json.load(f)

    # 执行分解
    decomposition = decomposer.decompose_epic_to_work_items(epic_data)

    # 保存结果
    if args.output:
        output_path = args.output
    else:
        epic_id = epic_data.get("epic_id", "unknown")
        output_path = f"development/tasks/{epic_id}/work-items.json"

    decomposer.save_decomposition(decomposition, output_path)

    print(f"✅ 需求分解完成!")
    print(f"📊 统计信息:")
    print(f"   总工作项: {decomposition.total_work_items}")
    print(f"   总工时: {decomposition.total_estimated_hours} 小时")
    print(f"   执行阶段: {len(decomposition.execution_phases)}")
    print(f"   风险等级: {decomposition.risk_assessment['overall_risk']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())