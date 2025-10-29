"""
增强的Prompt生成器
生成更详细、更具体的Claude执行prompts，提高执行准确性
"""

import sys
from pathlib import Path
from typing import Dict, List, Any
import importlib.util

# 导入优化的prompt模板
sys.path.append(str(Path(__file__).parent.parent))
from tools.templates.optimized_prompt_template import OptimizedPromptTemplate


class EnhancedPromptGenerator:
    """增强的Prompt生成器"""

    def __init__(self):
        self.optimizer = OptimizedPromptTemplate()

    def generate_enhanced_prompt(self, work_item: Dict[str, Any], design_contract: Dict[str, Any]) -> Dict[str, Any]:
        """生成增强的prompt内容"""
        print(f"🚀 生成增强Prompt模板: {work_item['title']}")

        # 使用优化的模板生成任务描述
        enhanced_task_description = self.optimizer.generate_enhanced_task_description(
            work_item, design_contract
        )

        # 生成增强的角色定义
        enhanced_role_definition = self._generate_enhanced_role_definition(work_item)

        # 生成增强的技术约束
        enhanced_technical_constraints = self._generate_enhanced_technical_constraints(
            work_item, design_contract
        )

        # 生成增强的交付物说明
        enhanced_deliverables = self._generate_enhanced_deliverables(work_item, design_contract)

        # 生成代码示例和模板
        code_examples = self._generate_code_examples(work_item, design_contract)

        # 生成项目结构指导
        project_structure = self._generate_project_structure(work_item)

        return {
            "role_definition": enhanced_role_definition,
            "task_description": enhanced_task_description,
            "technical_constraints": enhanced_technical_constraints,
            "deliverables": enhanced_deliverables,
            "code_examples": code_examples,
            "project_structure": project_structure,
            "quality_checklist": self._generate_quality_checklist(work_item),
            "environment_setup": self._generate_environment_setup(work_item)
        }

    def _generate_enhanced_role_definition(self, work_item: Dict[str, Any]) -> str:
        """生成增强的角色定义"""
        work_item_type = work_item.get("type", "")
        title = work_item.get("title", "").lower()

        # 基础角色定义
        role_mapping = {
            "backend": "资深的后端开发工程师",
            "frontend": "资深的前端开发工程师",
            "database": "资深的数据库架构师",
            "testing": "资深的测试工程师",
            "infra": "资深的DevOps工程师",
            "documentation": "资深的技术文档工程师"
        }

        base_role = role_mapping.get(work_item_type, "资深的软件工程师")

        # 根据任务类型添加专长
        expertise = []
        if "auth" in title or "认证" in title:
            expertise.extend([
                "JWT令牌认证和授权",
                "密码安全哈希和验证",
                "OAuth2.0和OpenID Connect",
                "会话管理和令牌刷新"
            ])

        if "api" in title:
            expertise.extend([
                "RESTful API设计和实现",
                "OpenAPI/Swagger文档规范",
                "API版本控制和兼容性",
                "接口性能优化"
            ])

        if "test" in title:
            expertise.extend([
                "pytest测试框架",
                "单元测试和集成测试",
                "TDD和BDD实践",
                "测试覆盖率优化"
            ])

        expertise_text = ""
        if expertise:
            expertise_text = "\n### 专业领域:\n- " + "\n- ".join(expertise)

        return f"""你是一个{base_role}，拥有丰富的企业级项目开发经验。

## 你的核心能力:
- 精通现代化的技术栈和最佳实践
- 编写高质量、可维护、可扩展的代码
- 重视安全性、性能和用户体验
- 熟悉敏捷开发流程和团队协作{expertise_text}

## 工作原则:
1. **代码质量第一**: 始终编写清晰、高效、可测试的代码
2. **安全优先**: 在设计和实现中始终考虑安全性
3. **用户体验**: 确保功能易用且符合用户期望
4. **文档完整**: 编写清晰的文档和注释
5. **测试覆盖**: 确保代码有充分的测试覆盖

## 实现要求:
- **完整实现**: 不要使用占位符或TODO注释，提供完整的可运行代码
- **错误处理**: 必须处理所有可能的异常和边界条件
- **输入验证**: 所有用户输入都必须经过验证和清理
- **安全编码**: 遵循安全编码最佳实践
- **代码风格**: 遵循PEP 8规范和项目编码标准

## 输出要求:
- 提供完整的代码实现，包括必要的导入和配置
- 每个文件都要有清晰的文件路径注释
- 包含详细的错误处理和日志记录
- 提供充分的测试用例
- 添加必要的文档和注释"""

    def _generate_enhanced_technical_constraints(self, work_item: Dict[str, Any],
                                               design_contract: Dict[str, Any]) -> List[str]:
        """生成增强的技术约束"""
        constraints = []

        # 基础技术要求
        tech_requirements = work_item.get("technical_requirements", {})
        framework = tech_requirements.get("framework", "FastAPI")
        testing = tech_requirements.get("testing", "pytest")
        validation = tech_requirements.get("validation", "Pydantic")
        documentation = tech_requirements.get("documentation", "OpenAPI/Swagger")

        constraints.extend([
            f"使用 {framework} 作为Web框架",
            f"使用 {validation} 进行数据验证",
            f"使用 {testing} 编写测试",
            f"使用 {documentation} 生成API文档",
            "实现适当的错误处理和异常管理",
            "添加结构化日志记录",
            "确保代码的可测试性"
        ])

        # 根据工作项类型添加特定约束
        work_item_type = work_item.get("type", "")
        title = work_item.get("title", "").lower()

        if "backend" in work_item_type:
            constraints.extend([
                "使用SQLAlchemy作为ORM",
                "实现数据库连接池和事务管理",
                "添加API版本控制",
                "实现请求限流和安全防护"
            ])

        if "auth" in title or "认证" in title:
            constraints.extend([
                "使用bcrypt进行密码哈希",
                "实现JWT令牌生成和验证",
                "添加密码强度验证",
                "实现会话管理和令牌刷新",
                "遵循安全编码最佳实践"
            ])

        if "test" in title:
            constraints.extend([
                "实现完整的单元测试",
                "添加集成测试用例",
                "确保测试覆盖率达到90%以上",
                "使用测试数据库和fixture",
                "模拟外部依赖"
            ])

        # 从设计契约中提取API规范相关的约束
        if "api_specifications" in design_contract:
            endpoints = design_contract["api_specifications"].get("endpoints", [])
            if endpoints:
                constraints.append(f"实现 {len(endpoints)} 个API端点")

        # 从设计契约中提取数据模型相关的约束
        if "data_models" in design_contract:
            tables = design_contract["data_models"].get("tables", [])
            if tables:
                constraints.append(f"设计 {len(tables)} 个数据表")

        return constraints

    def _generate_enhanced_deliverables(self, work_item: Dict[str, Any],
                                      design_contract: Dict[str, Any]) -> List[Dict[str, Any]]:
        """生成增强的交付物说明"""
        deliverables = []
        work_item_id = work_item.get("work_item_id", "")
        title = work_item.get("title", "")
        work_item_type = work_item.get("type", "")

        # 根据工作项类型和ID生成具体的交付物
        if "API" in work_item_id:
            deliverables.extend([
                {
                    "type": "code",
                    "path": f"src/api/auth.py",
                    "description": f"{title}的API端点实现",
                    "required": True,
                    "template": "api_template.py"
                },
                {
                    "type": "code",
                    "path": f"src/schemas/auth.py",
                    "description": "Pydantic数据模式定义",
                    "required": True
                },
                {
                    "type": "code",
                    "path": f"src/core/auth.py",
                    "description": "认证核心业务逻辑",
                    "required": True
                },
                {
                    "type": "code",
                    "path": f"src/models/user.py",
                    "description": "用户数据模型定义",
                    "required": True
                },
                {
                    "type": "code",
                    "path": f"src/utils/security.py",
                    "description": "安全工具函数",
                    "required": True
                }
            ])

        elif "LOGIC" in work_item_id:
            deliverables.extend([
                {
                    "type": "code",
                    "path": f"src/services/auth_service.py",
                    "description": f"{title}的业务逻辑实现",
                    "required": True
                },
                {
                    "type": "code",
                    "path": f"src/repositories/user_repository.py",
                    "description": "用户数据访问层",
                    "required": True
                },
                {
                    "type": "code",
                    "path": f"src/core/security.py",
                    "description": "安全核心功能",
                    "required": True
                }
            ])

        elif "TEST" in work_item_id:
            deliverables.extend([
                {
                    "type": "test",
                    "path": f"tests/test_auth.py",
                    "description": f"{title}的单元测试",
                    "required": True,
                    "template": "test_template.py"
                },
                {
                    "type": "test",
                    "path": f"tests/test_integration.py",
                    "description": "集成测试用例",
                    "required": True
                },
                {
                    "type": "test",
                    "path": f"tests/conftest.py",
                    "description": "pytest配置和fixture",
                    "required": True
                }
            ])

        # 添加通用的配置和文档交付物
        deliverables.extend([
            {
                "type": "config",
                "path": f"src/core/config.py",
                "description": "配置管理模块",
                "required": True
            },
            {
                "type": "migration",
                "path": f"alembic/versions/001_create_user_table.py",
                "description": "数据库迁移文件",
                "required": True
            },
            {
                "type": "docs",
                "path": f"docs/api.md",
                "description": "API使用文档",
                "required": True
            },
            {
                "type": "requirements",
                "path": f"requirements.txt",
                "description": "Python依赖包列表",
                "required": True
            }
        ])

        return deliverables

    def _generate_code_examples(self, work_item: Dict[str, Any], design_contract: Dict[str, Any]) -> Dict[str, str]:
        """生成代码示例"""
        examples = {}
        work_item_id = work_item.get("work_item_id", "")

        # 读取模板文件内容
        template_dir = Path(__file__).parent.parent / "templates"

        try:
            # API模板示例
            api_template_path = template_dir / "api_template.py"
            if api_template_path.exists():
                with open(api_template_path, 'r', encoding='utf-8') as f:
                    examples["api_example"] = f.read()

            # 模型模板示例
            model_template_path = template_dir / "model_template.py"
            if model_template_path.exists():
                with open(model_template_path, 'r', encoding='utf-8') as f:
                    examples["model_example"] = f.read()

            # 测试模板示例
            test_template_path = template_dir / "test_template.py"
            if test_template_path.exists():
                with open(test_template_path, 'r', encoding='utf-8') as f:
                    examples["test_example"] = f.read()

        except Exception as e:
            print(f"⚠️ 警告: 无法读取模板文件: {e}")

        return examples

    def _generate_project_structure(self, work_item: Dict[str, Any]) -> str:
        """生成项目结构指导"""
        return """## 🏗️ 推荐的项目结构

```
project/
├── src/                           # 源代码目录
│   ├── __init__.py
│   ├── api/                       # API接口层
│   │   ├── __init__.py
│   │   ├── auth.py               # 认证API端点
│   │   └── dependencies.py       # API依赖项
│   ├── core/                      # 核心业务逻辑
│   │   ├── __init__.py
│   │   ├── auth.py               # 认证核心功能
│   │   ├── security.py           # 安全工具
│   │   ├── config.py             # 配置管理
│   │   └── database.py           # 数据库配置
│   ├── models/                    # 数据模型
│   │   ├── __init__.py
│   │   ├── user.py               # 用户模型
│   │   └── auth.py               # 认证相关模型
│   ├── schemas/                   # Pydantic模式
│   │   ├── __init__.py
│   │   ├── auth.py               # 认证模式
│   │   └── user.py               # 用户模式
│   ├── services/                  # 业务服务层
│   │   ├── __init__.py
│   │   ├── auth_service.py       # 认证服务
│   │   └── user_service.py       # 用户服务
│   ├── repositories/              # 数据访问层
│   │   ├── __init__.py
│   │   └── user_repository.py    # 用户数据访问
│   └── utils/                     # 工具函数
│       ├── __init__.py
│       ├── security.py           # 安全工具
│       └── helpers.py            # 辅助函数
├── tests/                         # 测试目录
│   ├── __init__.py
│   ├── conftest.py              # pytest配置
│   ├── test_auth.py             # 认证测试
│   └── test_user.py             # 用户测试
├── alembic/                       # 数据库迁移
│   ├── versions/                # 迁移版本
│   └── alembic.ini              # Alembic配置
├── docs/                         # 文档目录
│   ├── api.md                   # API文档
│   └── deployment.md            # 部署文档
├── requirements.txt               # Python依赖
├── .env.example                  # 环境变量示例
├── pyproject.toml               # 项目配置
└── README.md                    # 项目说明
```"""

    def _generate_quality_checklist(self, work_item: Dict[str, Any]) -> str:
        """生成质量检查清单"""
        return """## ✅ 质量检查清单

### 代码质量
- [ ] 代码遵循PEP 8规范
- [ ] 使用类型提示(Type Hints)
- [ ] 函数和类有清晰的docstring
- [ ] 变量和函数命名清晰且有意义
- [ ] 代码逻辑清晰，避免过度复杂的嵌套

### 功能完整性
- [ ] 所有API端点都有完整实现
- [ ] 错误处理覆盖所有边界条件
- [ ] 输入验证和数据清洗完整
- [ ] 业务逻辑实现正确
- [ ] 数据库操作包含事务处理

### 安全性
- [ ] 密码使用bcrypt哈希存储
- [ ] JWT令牌安全生成和验证
- [ ] 输入验证防止注入攻击
- [ ] 敏感信息不记录到日志
- [ ] API有适当的认证和授权

### 测试覆盖
- [ ] 单元测试覆盖率≥90%
- [ ] 集成测试覆盖主要业务流程
- [ ] 测试用例包含正常和异常情况
- [ ] 使用适当的测试数据和fixture
- [ ] 测试独立且可重复运行

### 文档完整性
- [ ] API有OpenAPI/Swagger文档
- [ ] 代码有充分的注释
- [ ] README包含使用说明
- [ ] 部署文档清晰完整
- [ ] 配置文件有详细说明"""

    def _generate_environment_setup(self, work_item: Dict[str, Any]) -> str:
        """生成环境设置指导"""
        return """## 🛠️ 环境设置

### 1. Python环境
```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\\Scripts\\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 环境变量配置
创建 `.env` 文件：
```env
DATABASE_URL=postgresql://user:password@localhost/dbname
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
DEBUG=True
```

### 3. 数据库设置
```bash
# 初始化数据库迁移
alembic init alembic
alembic revision --autogenerate -m "Initial migration"
alembic upgrade head
```

### 4. 运行项目
```bash
# 开发模式
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000

# 运行测试
pytest tests/ -v --cov=src
```"""