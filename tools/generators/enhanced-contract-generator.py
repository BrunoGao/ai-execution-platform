#!/usr/bin/env python3
"""
增强的执行契约生成器
为Claude生成详细的执行契约，包含完整的上下文、约束和质量门禁

功能：
1. 上下文打包 - 将所有允许Claude访问的信息打包
2. Prompt模板生成 - 生成具体的执行指令和约束
3. 质量门禁配置 - 定义自动验证规则和检查点
4. 验证规则定义 - 设置具体的验证标准
5. 上下文优化 - 优化上下文大小和结构
"""

import json
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import re

@dataclass
class ExecutionContext:
    """执行上下文"""
    allowed_inputs: List[str]
    forbidden_patterns: List[str]
    context_limits: Dict[str, Any]
    reference_documents: Dict[str, str]

@dataclass
class PromptTemplate:
    """Prompt模板"""
    role_definition: str
    task_description: str
    technical_constraints: List[str]
    deliverables: List[Dict[str, Any]]
    examples: List[Dict[str, Any]]

@dataclass
class OutputSchema:
    """输出模式"""
    code_files: Dict[str, Any]
    test_files: Dict[str, Any]
    documentation: Dict[str, Any]
    validation_rules: List[Dict[str, Any]]

@dataclass
class QualityGates:
    """质量门禁"""
    code_quality: Dict[str, Any]
    security_checks: Dict[str, Any]
    performance_requirements: Dict[str, Any]
    test_coverage: Dict[str, Any]

@dataclass
class ExecutionContract:
    """执行契约"""
    execution_contract_id: str
    design_contract_id: str
    work_item_id: str
    created_at: str
    execution_context: ExecutionContext
    prompt_template: PromptTemplate
    output_schema: OutputSchema
    quality_gates: QualityGates
    execution_limits: Dict[str, Any]

class EnhancedContractGenerator:
    """增强的执行契约生成器"""

    def __init__(self, standards_dir: str = "docs"):
        self.standards_dir = Path(standards_dir)
        self.api_standard_file = self.standards_dir / "api" / "API_STANDARD.md"
        self.data_models_file = self.standards_dir.parent / "data_models" / "index.yaml"
        self.security_matrix_file = self.standards_dir / "security" / "security_matrix.yaml"
        self.tech_standards_file = self.standards_dir / "technical-standards" / "tech-stack-standardization.md"

        # 禁止的模式
        self.forbidden_patterns = [
            "hardcoded_secrets",
            "eval_usage",
            "console_logs",
            "sql_injection_risks",
            "hardcoded_credentials",
            "debug_statements",
            "temporary_files",
            "network_requests",  # 除非明确允许
        ]

        # 上下文限制配置
        self.default_context_limits = {
            "max_input_tokens": 8000,
            "max_output_tokens": 4000,
            "temperature": 0.1,
            "allowed_file_types": [".py", ".md", ".json", ".yaml", ".yml", ".txt"],
            "max_file_size": 100000,  # 100KB
            "max_files": 20
        }

    def generate_context_package(self, design_contract: Dict[str, Any]) -> ExecutionContext:
        """生成上下文包"""
        print(f"📦 生成上下文包: {design_contract.get('design_contract_id', 'unknown')}")

        # 确定允许的输入文件
        allowed_inputs = self._determine_allowed_inputs(design_contract)

        # 设置禁止的模式
        forbidden_patterns = self._generate_forbidden_patterns(design_contract)

        # 设置上下文限制
        context_limits = self._generate_context_limits(design_contract)

        # 收集参考文档
        reference_documents = self._collect_reference_documents(design_contract)

        return ExecutionContext(
            allowed_inputs=allowed_inputs,
            forbidden_patterns=forbidden_patterns,
            context_limits=context_limits,
            reference_documents=reference_documents
        )

    def _determine_allowed_inputs(self, design_contract: Dict[str, Any]) -> List[str]:
        """确定允许的输入文件"""
        allowed_inputs = []

        # 基础标准文件
        if self.api_standard_file.exists():
            allowed_inputs.append(str(self.api_standard_file))
        if self.data_models_file.exists():
            allowed_inputs.append(str(self.data_models_file))
        if self.security_matrix_file.exists():
            allowed_inputs.append(str(self.security_matrix_file))

        # 技术栈标准
        if self.tech_standards_file.exists():
            allowed_inputs.append(str(self.tech_standards_file))

        # 设计契约本身
        design_contract_file = design_contract.get("file_path", "")
        if design_contract_file and Path(design_contract_file).exists():
            allowed_inputs.append(design_contract_file)

        # 相关的需求文档
        work_item_id = design_contract.get("work_item_id", "")
        if work_item_id:
            # 尝试找到对应的需求文档
            epic_id = work_item_id.split("-")[0] if "-" in work_item_id else ""
            if epic_id:
                requirement_file = f"requirements/processed/{epic_id}-standardized.json"
                if Path(requirement_file).exists():
                    allowed_inputs.append(requirement_file)

        return sorted(allowed_inputs)

    def _generate_forbidden_patterns(self, design_contract: Dict[str, Any]) -> List[str]:
        """生成禁止的模式"""
        patterns = self.forbidden_patterns.copy()

        # 根据工作项类型添加特定禁止模式
        work_item_type = design_contract.get("work_item_type", "")

        if work_item_type == "backend":
            patterns.extend([
                "hardcoded_database_urls",
                "plain_text_passwords",
                "debug_sql_queries"
            ])
        elif work_item_type == "frontend":
            patterns.extend([
                "inline_styles",
                "global_variables",
                "console_output"
            ])

        # 根据安全要求添加模式
        if self.security_matrix_file.exists():
            try:
                with open(self.security_matrix_file, 'r', encoding='utf-8') as f:
                    security_matrix = yaml.safe_load(f)

                # 从安全矩阵中提取禁止模式
                security_patterns = self._extract_security_patterns(security_matrix)
                patterns.extend(security_patterns)
            except Exception as e:
                print(f"⚠️ 警告: 无法加载安全矩阵: {e}")

        return list(set(patterns))

    def _extract_security_patterns(self, security_matrix: Dict[str, Any]) -> List[str]:
        """从安全矩阵中提取禁止模式"""
        patterns = []

        # 扫描安全矩阵中的禁止项
        def extract_patterns(obj, path=""):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    new_path = f"{path}.{key}" if path else key
                    if "forbidden" in key.lower() or "prohibited" in key.lower():
                        if isinstance(value, list):
                            patterns.extend(value)
                        elif isinstance(value, str):
                            patterns.append(value)
                    extract_patterns(value, new_path)
            elif isinstance(obj, list):
                for i, item in enumerate(obj):
                    extract_patterns(item, f"{path}[{i}]")

        extract_patterns(security_matrix)
        return patterns

    def _generate_context_limits(self, design_contract: Dict[str, Any]) -> Dict[str, Any]:
        """生成上下文限制"""
        limits = self.default_context_limits.copy()

        # 根据工作项复杂度调整限制
        work_item_complexity = design_contract.get("complexity", "medium")
        if work_item_complexity == "simple":
            limits["max_input_tokens"] = 6000
            limits["max_output_tokens"] = 3000
        elif work_item_complexity == "complex":
            limits["max_input_tokens"] = 10000
            limits["max_output_tokens"] = 5000

        # 根据工作项类型调整
        work_item_type = design_contract.get("work_item_type", "")
        if work_item_type == "documentation":
            limits["max_output_tokens"] = 6000
        elif work_item_type == "testing":
            limits["max_output_tokens"] = 4000

        return limits

    def _collect_reference_documents(self, design_contract: Dict[str, Any]) -> Dict[str, str]:
        """收集参考文档"""
        documents = {}

        # API标准文档
        if self.api_standard_file.exists():
            try:
                with open(self.api_standard_file, 'r', encoding='utf-8') as f:
                    documents["api_standard"] = f.read()
            except Exception as e:
                print(f"⚠️ 警告: 无法读取API标准文件: {e}")

        # 数据模型文档
        if self.data_models_file.exists():
            try:
                with open(self.data_models_file, 'r', encoding='utf-8') as f:
                    documents["data_models"] = f.read()
            except Exception as e:
                print(f"⚠️ 警告: 无法读取数据模型文件: {e}")

        return documents

    def create_prompt_template(self, work_item: Dict[str, Any], design: Dict[str, Any]) -> PromptTemplate:
        """创建增强的Prompt模板"""
        print(f"📝 创建增强Prompt模板: {work_item['title']}")

        # 导入增强的prompt生成器
        try:
            from tools.generators.enhanced_prompt_generator import EnhancedPromptGenerator
            enhanced_generator = EnhancedPromptGenerator()
            enhanced_prompt = enhanced_generator.generate_enhanced_prompt(work_item, design)

            return PromptTemplate(
                role_definition=enhanced_prompt["role_definition"],
                task_description=enhanced_prompt["task_description"],
                technical_constraints=enhanced_prompt["technical_constraints"],
                deliverables=enhanced_prompt["deliverables"],
                examples=enhanced_prompt["code_examples"]
            )

        except ImportError:
            # 如果增强生成器不可用，使用原始方法
            print("⚠️ 警告: 增强prompt生成器不可用，使用原始模板")
            work_item_type = work_item.get("type", "")
            work_item_title = work_item.get("title", "")
            work_item_priority = work_item.get("priority", "P1")

            # 角色定义
            role_definition = self._generate_role_definition(work_item_type, work_item_priority)

            # 任务描述
            task_description = self._generate_task_description(work_item, design)

            # 技术约束
            technical_constraints = self._generate_technical_constraints(work_item, design)

            # 交付物
            deliverables = self._generate_deliverables(work_item, design)

            # 示例
            examples = self._generate_examples(work_item_type, work_item_title)

            return PromptTemplate(
                role_definition=role_definition,
                task_description=task_description,
                technical_constraints=technical_constraints,
                deliverables=deliverables,
                examples=examples
            )

    def _generate_role_definition(self, work_item_type: str, priority: str) -> str:
        """生成角色定义"""
        role_mapping = {
            "backend": "资深的后端开发工程师",
            "frontend": "资深的全栈开发工程师",
            "database": "资深的数据库架构师",
            "testing": "资深的测试工程师",
            "infra": "资深的DevOps工程师",
            "documentation": "资深的文档工程师"
        }

        base_role = role_mapping.get(work_item_type, "资深的软件工程师")

        priority_qualifier = {
            "P0": "专注于核心功能开发，",
            "P1": "注重功能完整性，",
            "P2": "关注功能完善性，"
        }

        qualifier = priority_qualifier.get(priority, "")

        return f"""你是一个{base_role}，{qualifier}拥有丰富的企业级项目开发经验。

## 你的专长包括：
- 使用现代化的技术栈和最佳实践
- 编写高质量、可维护、可扩展的代码
- 重视安全性、性能和用户体验
- 熟悉敏捷开发流程和团队协作

## 工作原则：
1. **代码质量第一**: 始终编写清晰、高效、可测试的代码
2. **安全优先**: 在设计和实现中始终考虑安全性
3. **用户体验**: 确保功能易用且符合用户期望
4. **文档完整**: 编写清晰的文档和注释
5. **测试覆盖**: 确保代码有充分的测试覆盖

## 沟通风格：
- 提供清晰的解释和理由
- 主动指出潜在的技术风险
- 建议最佳实践和优化方案"""

    def _generate_task_description(self, work_item: Dict[str, Any], design: Dict[str, Any]) -> str:
        """生成任务描述"""
        title = work_item.get("title", "")
        description = work_item.get("business_value", "")
        acceptance_criteria = work_item.get("acceptance_criteria", [])

        task_desc = f"""## 任务目标
实现{title}，确保满足所有业务需求和技术要求。

## 业务价值
{description}

## 具体要求
基于以下技术设计和约束，完成开发任务：

### 技术设计参考
"""

        # 添加技术设计摘要
        if "api_specifications" in design:
            api_count = len(design["api_specifications"].get("endpoints", []))
            task_desc += f"- 需要实现 {api_count} 个API端点\n"

        if "data_models" in design:
            table_count = len(design["data_models"].get("tables", []))
            task_desc += f"- 需要设计 {table_count} 个数据表\n"

        # 添加验收标准
        if acceptance_criteria:
            task_desc += "\n### 验收标准\n"
            for i, criterion in enumerate(acceptance_criteria, 1):
                task_desc += f"{i}. {criterion}\n"

        # 添加质量要求
        task_desc += """
## 质量要求
- 代码必须符合项目的技术标准和编码规范
- 必须包含充分的单元测试
- 必须通过所有质量门禁检查
- 必须提供清晰的文档和注释

## 交付标准
- 所有交付物必须完整且可运行
- 代码必须经过充分测试
- 文档必须清晰且完整
- 必须符合安全和性能要求"""

        return task_desc

    def _generate_technical_constraints(self, work_item: Dict[str, Any], design: Dict[str, Any]) -> List[str]:
        """生成技术约束"""
        constraints = []

        # 从工作项中提取技术要求
        tech_requirements = work_item.get("technical_requirements", {})
        if isinstance(tech_requirements, dict):
            for key, value in tech_requirements.items():
                if isinstance(value, str):
                    constraints.append(f"使用 {value} 作为{key}")
                elif isinstance(value, list):
                    constraints.append(f"使用 {', '.join(value)} 作为{key}")

        # 从设计中提取约束
        if "architecture_components" in design:
            components = design["architecture_components"]
            for component in components:
                if component.get("type") == "service":
                    constraints.append(f"实现微服务架构模式")
                    break

        # 通用技术约束
        constraints.extend([
            "遵循项目的API设计标准",
            "使用项目的数据模型定义",
            "符合安全编码规范",
            "实现适当的错误处理",
            "编写结构化日志",
            "添加必要的配置管理",
            "确保代码的可测试性",
            "实现适当的缓存策略"
        ])

        # 根据工作项类型添加特定约束
        work_item_type = work_item.get("type", "")
        if work_item_type == "backend":
            constraints.extend([
                "实现API版本控制",
                "添加输入验证和清理",
                "实现适当的认证和授权",
                "考虑并发和性能优化"
            ])
        elif work_item_type == "frontend":
            constraints.extend([
                "实现响应式设计",
                "确保浏览器兼容性",
                "实现适当的错误处理",
                "优化加载性能"
            ])
        elif work_item_type == "testing":
            constraints.extend([
                "编写全面的测试用例",
                "包含边界条件测试",
                "实现测试数据管理",
                "确保测试的可维护性"
            ])

        return list(set(constraints))

    def _generate_deliverables(self, work_item: Dict[str, Any], design: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成交付物"""
        deliverables = []

        work_item_type = work_item.get("type", "")
        work_item_title = work_item.get("title", "")
        work_item_id = work_item.get("work_item_id", "")

        # 代码文件
        if work_item_type in ["backend", "frontend"]:
            deliverables.extend([
                {
                    "type": "code",
                    "path": f"src/{work_item_type}/{self._extract_resource_name(work_item_title)}.py",
                    "description": f"{work_item_title}的核心实现代码",
                    "required": True
                }
            ])

        # API文件
        if work_item_type == "backend" or "API" in work_item_title.upper():
            deliverables.append({
                "type": "code",
                "path": f"src/api/{self._extract_resource_name(work_item_title)}.py",
                "description": f"{work_item_title}的API接口实现",
                "required": True
            })

        # 数据模型文件
        if work_item_type in ["backend", "database"]:
            deliverables.append({
                "type": "code",
                "path": f"src/models/{self._extract_resource_name(work_item_title)}.py",
                "description": f"{work_item_title}的数据模型定义",
                "required": True
            })

        # 服务文件
        if work_item_type == "backend":
            deliverables.append({
                "type": "code",
                "path": f"src/services/{self._extract_resource_name(work_item_title)}_service.py",
                "description": f"{work_item_title}的业务逻辑服务",
                "required": True
            })

        # 测试文件
        deliverables.append({
            "type": "test",
            "path": f"tests/test_{self._extract_resource_name(work_item_title)}.py",
            "description": f"{work_item_title}的单元测试和集成测试",
            "required": True
        })

        # 配置文件
        deliverables.append({
            "type": "config",
            "path": f"config/{self._extract_resource_name(work_item_title)}.yaml",
            "description": f"{work_item_title}的配置文件",
            "required": False
        })

        # 文档文件
        deliverables.extend([
            {
                "type": "docs",
                "path": f"docs/api-{self._extract_resource_name(work_item_title)}.md",
                "description": f"{work_item_title}的API文档",
                "required": True
            },
            {
                "type": "docs",
                "path": f"docs/README-{self._extract_resource_name(work_item_title)}.md",
                "description": f"{work_item_title}的实现说明文档",
                "required": True
            }
        ])

        return deliverables

    def _extract_resource_name(self, title: str) -> str:
        """从标题中提取资源名称"""
        # 转换为小写并用下划线连接
        name = re.sub(r'[^\w\u4e00-\u9fff]', '_', title.lower())
        name = re.sub(r'_+', '_', name)
        return name.strip('_')

    def _generate_examples(self, work_item_type: str, title: str) -> List[Dict[str, Any]]:
        """生成示例"""
        examples = []

        if work_item_type == "backend":
            examples.append({
                "type": "code_example",
                "description": "API端点实现示例",
                "code": '''
@app.post("/api/v1/users")
async def create_user(user: UserCreate):
    # 验证输入数据
    if not user.email or not user.username:
        raise HTTPException(status_code=400, detail="Email and username are required")

    # 检查用户是否已存在
    existing_user = await user_service.get_user_by_email(user.email)
    if existing_user:
        raise HTTPException(status_code=409, detail="User already exists")

    # 创建用户
    new_user = await user_service.create_user(user)
    return {"code": 200, "data": new_user, "message": "User created successfully"}
'''
            })

        elif work_item_type == "frontend":
            examples.append({
                "type": "code_example",
                "description": "Vue组件实现示例",
                "code": '''
<template>
  <div class="user-form">
    <form @submit.prevent="handleSubmit">
      <div class="form-group">
        <label for="username">Username:</label>
        <input
          type="text"
          id="username"
          v-model="form.username"
          required
        />
      </div>
      <div class="form-group">
        <label for="email">Email:</label>
        <input
          type="email"
          id="email"
          v-model="form.email"
          required
        />
      </div>
      <button type="submit">Submit</button>
    </form>
  </div>
</template>
'''
            })

        # 添加测试示例
        examples.append({
            "type": "test_example",
            "description": "单元测试示例",
            "code": '''
import pytest
from src.services.user_service import UserService

class TestUserService:
    def setup_method(self):
        self.user_service = UserService()

    async def test_create_user_success(self):
        # 测试成功创建用户
        user_data = {
            "username": "testuser",
            "email": "test@example.com",
            "password": "securepassword"
        }

        result = await self.user_service.create_user(user_data)

        assert result["code"] == 200
        assert result["data"]["username"] == "testuser"
        assert result["data"]["email"] == "test@example.com"

    async def test_create_user_duplicate_email(self):
        # 测试重复邮箱
        user_data = {
            "username": "testuser2",
            "email": "existing@example.com",
            "password": "securepassword"
        }

        with pytest.raises(HTTPException) as exc_info:
            await self.user_service.create_user(user_data)

        assert exc_info.value.status_code == 409
'''
        })

        return examples

    def define_quality_gates(self, work_item: Dict[str, Any]) -> QualityGates:
        """定义质量门禁"""
        print(f"🚪 定义质量门禁: {work_item['title']}")

        work_item_type = work_item.get("type", "")
        complexity = work_item.get("complexity", "medium")

        # 代码质量门禁
        code_quality = {
            "lint_errors": 0,
            "formatting_compliant": True,
            "type_coverage": ">= 95%" if work_item_type in ["backend", "frontend"] else ">= 85%",
            "complexity_limit": 8 if complexity == "simple" else 12,
            "code_duplication": "< 3%"
        }

        # 安全检查门禁
        security_checks = {
            "no_hardcoded_secrets": True,
            "input_validation": True,
            "sql_injection_safe": True if work_item_type == "backend" else True,
            "xss_protection": True if work_item_type == "frontend" else True,
            "authentication_secure": True if "auth" in work_item.get("title", "").lower() else True
        }

        # 性能要求门禁
        performance_requirements = {
            "api_response_time": "<= 200ms" if work_item_type == "backend" else "N/A",
            "memory_usage": "reasonable",
            "concurrent_users": ">= 100" if work_item_type == "backend" else "N/A",
            "bundle_size": "< 1MB" if work_item_type == "frontend" else "N/A"
        }

        # 测试覆盖率门禁
        test_coverage = {
            "unit_test_coverage": ">= 80%",
            "integration_test_coverage": ">= 60%",
            "e2e_test_coverage": ">= 40%" if work_item_type in ["backend", "frontend"] else "N/A",
            "all_tests_pass": True
        }

        return QualityGates(
            code_quality=code_quality,
            security_checks=security_checks,
            performance_requirements=performance_requirements,
            test_coverage=test_coverage
        )

    def configure_validation_rules(self, contract: Dict[str, Any]) -> List[Dict[str, Any]]:
        """配置验证规则"""
        print(f"⚙️ 配置验证规则")

        rules = []

        # Schema验证规则
        rules.append({
            "type": "schema_validation",
            "enabled": True,
            "required_fields": ["code_files", "test_files"],
            "file_validation": True,
            "format_validation": True
        })

        # 代码质量规则
        rules.append({
            "type": "code_quality",
            "enabled": True,
            "lint_check": True,
            "format_check": True,
            "type_check": True,
            "complexity_check": True
        })

        # 安全检查规则
        rules.append({
            "type": "security_check",
            "enabled": True,
            "secret_scan": True,
            "injection_scan": True,
            "dependency_scan": True
        })

        # 测试规则
        rules.append({
            "type": "test_validation",
            "enabled": True,
            "unit_test_required": True,
            "coverage_threshold": 80,
            "test_execution": True
        })

        # 性能规则
        rules.append({
            "type": "performance_check",
            "enabled": True,
            "response_time_check": True,
            "memory_usage_check": True,
            "resource_leak_check": True
        })

        return rules

    def optimize_prompt_for_claude(self, prompt: PromptTemplate) -> PromptTemplate:
        """为Claude优化Prompt"""
        print(f"🔧 优化Prompt模板")

        # 添加Claude特定的指导
        claude_guidance = """

## Claude特定指导
- 你是一个AI助手，请严格按照上述要求进行开发
- 优先考虑代码质量、安全性和可维护性
- 如果遇到不明确的需求，请做出合理的假设并说明
- 确保所有代码都是可运行的，不要包含占位符
- 提供完整的实现，包括错误处理和边界条件
"""

        # 优化角色定义
        optimized_role = prompt.role_definition + claude_guidance

        # 添加输出格式指导
        output_format = """

## 输出格式要求
请按照以下格式输出你的结果：

### 代码文件
```python
# 文件路径
[完整的代码实现]
```

### 测试文件
```python
# 文件路径
[完整的测试代码]
```

### 文档
```markdown
# 文件路径
[完整的文档内容]
```

### 总结
简要说明你的实现方案、关键设计决策以及需要注意的事项。
"""

        # 优化任务描述
        optimized_description = prompt.task_description + output_format

        return PromptTemplate(
            role_definition=optimized_role,
            task_description=optimized_description,
            technical_constraints=prompt.technical_constraints,
            deliverables=prompt.deliverables,
            examples=prompt.examples
        )

    def generate_execution_contract(self, work_item: Dict[str, Any],
                                    design_contract: Dict[str, Any]) -> ExecutionContract:
        """生成执行契约"""
        print(f"🔧 生成执行契约: {work_item['title']}")

        work_item_id = work_item.get("work_item_id", "")
        design_contract_id = design_contract.get("design_contract_id", "")

        # 生成各个部分
        context = self.generate_context_package(design_contract)
        prompt_template = self.create_prompt_template(work_item, design_contract)
        quality_gates = self.define_quality_gates(work_item)
        validation_rules = self.configure_validation_rules(design_contract)

        # 优化Prompt模板
        optimized_prompt = self.optimize_prompt_for_claude(prompt_template)

        # 生成输出模式
        output_schema = self._generate_output_schema(work_item, design_contract)

        # 生成执行限制
        execution_limits = self._generate_execution_limits(work_item)

        contract = ExecutionContract(
            execution_contract_id=f"EC-{work_item_id}",
            design_contract_id=design_contract_id,
            work_item_id=work_item_id,
            created_at=datetime.now().isoformat(),
            execution_context=context,
            prompt_template=optimized_prompt,
            output_schema=output_schema,
            quality_gates=quality_gates,
            execution_limits=execution_limits
        )

        return contract

    def _generate_output_schema(self, work_item: Dict[str, Any], design: Dict[str, Any]) -> OutputSchema:
        """生成输出模式"""
        work_item_type = work_item.get("type", "")
        work_item_title = work_item.get("title", "")

        # 代码文件模式
        code_files = {
            "type": "object",
            "properties": {},
            "required": []
        }

        # 测试文件模式
        test_files = {
            "type": "object",
            "properties": {},
            "required": []
        }

        # 文档模式
        documentation = {
            "type": "object",
            "properties": {},
            "required": []
        }

        # 根据交付物生成模式
        deliverables = work_item.get("deliverables", [])
        for deliverable in deliverables:
            # 处理两种格式：字符串路径或字典对象
            if isinstance(deliverable, str):
                file_path = deliverable
                required = True  # 默认为必需
            elif isinstance(deliverable, dict):
                file_path = deliverable.get("path", "")
                required = deliverable.get("required", True)
            else:
                continue

            if required and file_path:
                if file_path.endswith(('.py', '.js', '.ts', '.vue')):
                    code_files["properties"][file_path] = {"type": "string"}
                    code_files["required"].append(file_path)
                elif "test" in file_path:
                    test_files["properties"][file_path] = {"type": "string"}
                    test_files["required"].append(file_path)
                elif file_path.endswith(('.md', '.txt')):
                    documentation["properties"][file_path] = {"type": "string"}
                    if required:
                        documentation["required"].append(file_path)

        # 验证规则
        validation_rules = [
            {
                "type": "file_existence",
                "required_files": code_files["required"] + test_files["required"]
            },
            {
                "type": "content_validation",
                "min_content_length": 100
            },
            {
                "type": "syntax_validation",
                "check_syntax": True
            }
        ]

        return OutputSchema(
            code_files=code_files,
            test_files=test_files,
            documentation=documentation,
            validation_rules=validation_rules
        )

    def _generate_execution_limits(self, work_item: Dict[str, Any]) -> Dict[str, Any]:
        """生成执行限制"""
        complexity = work_item.get("complexity", "medium")
        estimated_hours = work_item.get("estimated_hours", 16)

        # 基于复杂度和工时调整限制
        base_limits = {
            "max_execution_time": f"{min(estimated_hours * 10, 120)} minutes",  # 最多2小时
            "max_code_lines": min(estimated_hours * 25, 1000),  # 最多1000行
            "max_file_count": min(estimated_hours // 2 + 5, 20),  # 最多20个文件
            "max_function_size": 50 if complexity == "simple" else 100,
            "max_class_size": 200 if complexity == "simple" else 400
        }

        # 技术约束
        work_item_type = work_item.get("type", "")
        if work_item_type == "documentation":
            base_limits["max_code_lines"] = min(base_limits["max_code_lines"], 200)
        elif work_item_type == "testing":
            base_limits["max_code_lines"] = min(base_limits["max_code_lines"], 300)

        # 允许的依赖
        allowed_dependencies = {
            "backend": ["fastapi", "uvicorn", "pydantic", "sqlalchemy", "alembic", "pytest"],
            "frontend": ["vue", "typescript", "vite", "element-plus", "pinia", "vitest"],
            "database": ["sqlalchemy", "alembic", "psycopg2"],
            "testing": ["pytest", "pytest-asyncio", "pytest-cov", "httpx"]
        }

        return {
            **base_limits,
            "allowed_dependencies": allowed_dependencies.get(work_item_type, []),
            "forbidden_dependencies": ["eval", "exec", "os.system"],
            "resource_limits": {
                "max_memory_usage": "512MB",
                "max_cpu_usage": "70%",
                "max_disk_usage": "100MB"
            }
        }

    def save_contract(self, contract: ExecutionContract, output_path: str):
        """保存执行契约"""
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # 转换为可序列化的格式
        result = {
            "execution_contract_id": contract.execution_contract_id,
            "design_contract_id": contract.design_contract_id,
            "work_item_id": contract.work_item_id,
            "created_at": contract.created_at,
            "execution_context": {
                "allowed_inputs": contract.execution_context.allowed_inputs,
                "forbidden_patterns": contract.execution_context.forbidden_patterns,
                "context_limits": contract.execution_context.context_limits,
                "reference_documents": contract.execution_context.reference_documents
            },
            "prompt_template": {
                "role_definition": contract.prompt_template.role_definition,
                "task_description": contract.prompt_template.task_description,
                "technical_constraints": contract.prompt_template.technical_constraints,
                "deliverables": contract.prompt_template.deliverables,
                "examples": contract.prompt_template.examples
            },
            "output_schema": {
                "code_files": contract.output_schema.code_files,
                "test_files": contract.output_schema.test_files,
                "documentation": contract.output_schema.documentation,
                "validation_rules": contract.output_schema.validation_rules
            },
            "quality_gates": {
                "code_quality": contract.quality_gates.code_quality,
                "security_checks": contract.quality_gates.security_checks,
                "performance_requirements": contract.quality_gates.performance_requirements,
                "test_coverage": contract.quality_gates.test_coverage
            },
            "execution_limits": contract.execution_limits
        }

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"📄 执行契约已保存到: {output_file}")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='增强的执行契约生成器')
    parser.add_argument('--work-item', '-w', required=True, help='工作项JSON文件路径')
    parser.add_argument('--design', '-d', required=True, help='技术设计契约文件路径')
    parser.add_argument('--output', '-o', help='输出执行契约文件路径')

    args = parser.parse_args()

    # 创建生成器
    generator = EnhancedContractGenerator()

    # 读取输入文件
    try:
        with open(args.work_item, 'r', encoding='utf-8') as f:
            work_item = json.load(f)
    except Exception as e:
        print(f"❌ 错误: 无法读取工作项文件: {e}")
        return 1

    try:
        with open(args.design, 'r', encoding='utf-8') as f:
            design_contract = json.load(f)
    except Exception as e:
        print(f"❌ 错误: 无法读取设计契约文件: {e}")
        return 1

    # 生成执行契约
    contract = generator.generate_execution_contract(work_item, design_contract)

    # 保存结果
    if args.output:
        output_path = args.output
    else:
        work_item_id = work_item.get("work_item_id", "unknown")
        epic_id = work_item_id.split("-")[0] if "-" in work_item_id else "unknown"
        output_path = f"contracts/{epic_id}/{work_item_id}-execution-contract.json"

    generator.save_contract(contract, output_path)

    print(f"✅ 执行契约生成完成!")
    print(f"📊 契约统计:")
    print(f"   允许输入文件: {len(contract.execution_context.allowed_inputs)}")
    print(f"   禁止模式: {len(contract.execution_context.forbidden_patterns)}")
    print(f"   技术约束: {len(contract.prompt_template.technical_constraints)}")
    print(f"   交付物: {len(contract.prompt_template.deliverables)}")
    print(f"   质量门禁: 4个维度")
    print(f"   验证规则: {len(contract.output_schema.validation_rules)}")

    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())