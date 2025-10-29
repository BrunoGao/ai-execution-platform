"""
优化的Claude执行Prompt模板
提供更详细、更具体的任务指导，提高Claude执行准确性
"""

class OptimizedPromptTemplate:
    """优化的Prompt模板生成器"""

    @staticmethod
    def generate_enhanced_task_description(work_item: dict, design_contract: dict) -> str:
        """生成增强的任务描述"""

        # 提取关键信息
        title = work_item.get("title", "")
        work_item_id = work_item.get("work_item_id", "")
        acceptance_criteria = work_item.get("acceptance_criteria", [])
        technical_requirements = work_item.get("technical_requirements", {})
        deliverables = work_item.get("deliverables", [])

        # 获取API规范信息
        api_endpoints = []
        data_models = []
        if "api_specifications" in design_contract:
            api_endpoints = design_contract["api_specifications"].get("endpoints", [])
        if "data_models" in design_contract:
            data_models = design_contract["data_models"].get("tables", [])

        # 生成具体的实现步骤
        implementation_steps = OptimizedPromptTemplate._generate_implementation_steps(
            work_item_id, title, api_endpoints, data_models
        )

        # 生成代码结构指导
        code_structure = OptimizedPromptTemplate._generate_code_structure(work_item_id, deliverables)

        # 生成质量检查清单
        quality_checklist = OptimizedPromptTemplate._generate_quality_checklist(
            technical_requirements, acceptance_criteria
        )

        return f"""## 🎯 任务目标
{title}

## 📋 工作项ID
{work_item_id}

## 🚀 具体实现步骤
{implementation_steps}

## 🏗️ 代码结构指导
{code_structure}

## ✅ 验收标准
{chr(10).join(f"{i+1}. {criteria}" for i, criteria in enumerate(acceptance_criteria))}

## 🛠️ 技术要求
- **框架**: {technical_requirements.get('framework', 'FastAPI')}
- **测试**: {technical_requirements.get('testing', 'pytest')}
- **文档**: {technical_requirements.get('documentation', 'OpenAPI/Swagger')}
- **验证**: {technical_requirements.get('validation', 'Pydantic')}

## 📝 代码模板参考
请参考以下标准模板，确保代码风格一致：

### API模板 (FastAPI)
```python
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from src.schemas.auth import LoginRequest, LoginResponse
from src.core.auth import authenticate_user
from src.api.dependencies import get_db

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])

@router.post("/login", response_model=LoginResponse)
async def login(
    request: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    用户登录接口

    - **username**: 用户名
    - **password**: 密码
    """
    try:
        user = authenticate_user(db, request.username, request.password)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="用户名或密码错误"
            )

        # 生成JWT令牌
        access_token = create_access_token(data={"sub": user.username})

        return LoginResponse(
            access_token=access_token,
            token_type="bearer",
            user=user
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"登录失败: {str(e)}"
        )
```

### 模型模板 (SQLAlchemy)
```python
from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.sql import func
from src.core.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    is_superuser = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}')>"
```

### 测试模板 (pytest)
```python
import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.core.database import get_db, Base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def test_login_success():
    """测试登录成功"""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "testuser", "password": "testpass"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"

def test_login_invalid_credentials():
    """测试登录失败 - 错误凭据"""
    response = client.post(
        "/api/v1/auth/login",
        json={"username": "testuser", "password": "wrongpass"}
    )
    assert response.status_code == 401
    assert "用户名或密码错误" in response.json()["detail"]
```

## 🔍 质量检查清单
{quality_checklist}

## 📦 交付要求
1. **代码完整性**: 所有交付物必须完整实现，无占位符
2. **错误处理**: 必须包含完整的异常处理和边界条件
3. **输入验证**: 所有API输入必须经过Pydantic验证
4. **安全要求**: 密码必须哈希存储，JWT必须安全生成
5. **测试覆盖**: 单元测试覆盖率必须达到90%以上
6. **文档完整**: 必须包含API文档和代码注释
7. **代码风格**: 遵循PEP 8规范和项目编码标准

## 🎯 输出格式要求
请严格按照以下格式输出：

### 1. 源代码文件
```python
# 文件路径: src/具体路径/文件名.py
[完整的代码实现]
```

### 2. 测试文件
```python
# 文件路径: tests/具体路径/test_文件名.py
[完整的测试代码]
```

### 3. 配置文件
```python
# 文件路径: src/core/config.py
[完整的配置代码]
```

### 4. 数据库迁移
```python
# 文件路径: alembic/versions/xxx_add_user_table.py
[完整的迁移代码]
```

### 5. 实现总结
```markdown
## 实现总结
### 关键设计决策
[说明重要的技术选择和设计决策]

### 安全考虑
[说明安全措施和最佳实践]

### 性能优化
[说明性能相关的优化措施]

### 注意事项
[说明需要注意的边界条件和特殊情况]
```

## ⚠️ 重要提醒
1. **不要使用占位符**: 所有代码必须是完整可运行的
2. **错误处理**: 必须处理所有可能的异常情况
3. **安全性**: 密码必须使用bcrypt哈希，不要明文存储
4. **测试**: 必须提供充分的单元测试和集成测试
5. **文档**: 代码必须有清晰的注释和文档字符串
6. **依赖**: 在requirements.txt中添加所有必要的依赖包

请开始实现！"""

    @staticmethod
    def _generate_implementation_steps(work_item_id: str, title: str,
                                     api_endpoints: list, data_models: list) -> str:
        """生成具体的实现步骤"""
        steps = []

        # 根据工作项类型生成不同的步骤
        if "API" in work_item_id:
            steps.extend([
                "1. **创建Pydantic模式** (src/schemas/auth.py)",
                "   - 定义请求和响应的数据模式",
                "   - 添加输入验证和序列化规则",
                "",
                "2. **实现数据库模型** (src/models/user.py)",
                "   - 定义用户表结构和字段",
                "   - 添加必要的索引和约束",
                "",
                "3. **创建认证核心逻辑** (src/core/auth.py)",
                "   - 实现用户认证逻辑",
                "   - JWT令牌生成和验证",
                "   - 密码哈希和验证",
                "",
                "4. **实现API端点** (src/api/auth.py)",
                f"   - 实现以下API端点："
            ])

            for endpoint in api_endpoints:
                method = endpoint.get("method", "")
                path = endpoint.get("path", "")
                summary = endpoint.get("summary", "")
                steps.append(f"     - {method} {path} - {summary}")

        elif "LOGIC" in work_item_id:
            steps.extend([
                "1. **实现业务逻辑层** (src/services/auth_service.py)",
                "   - 用户注册和验证逻辑",
                "   - 密码策略和强度检查",
                "   - 用户状态管理",
                "",
                "2. **创建安全工具** (src/utils/security.py)",
                "   - 密码哈希和验证函数",
                "   - JWT令牌处理工具",
                "   - 安全相关的辅助函数",
                "",
                "3. **实现数据访问层** (src/repositories/user_repository.py)",
                "   - 用户数据CRUD操作",
                "   - 数据库查询优化",
                "   - 事务处理"
            ])

        elif "TEST" in work_item_id:
            steps.extend([
                "1. **创建测试配置** (tests/conftest.py)",
                "   - 数据库测试设置",
                "   - 测试数据fixture",
                "   - 测试环境配置",
                "",
                "2. **实现单元测试** (tests/test_auth.py)",
                "   - API端点测试",
                "   - 业务逻辑测试",
                "   - 边界条件测试",
                "",
                "3. **实现集成测试** (tests/test_integration.py)",
                "   - 完整的认证流程测试",
                "   - 数据库集成测试",
                "   - 错误场景测试"
            ])

        return "\n".join(steps)

    @staticmethod
    def _generate_code_structure(work_item_id: str, deliverables: list) -> str:
        """生成代码结构指导"""
        structure = """```
project/
├── src/
│   ├── api/                    # API接口层
│   │   ├── auth.py            # 认证API端点
│   │   └── dependencies.py    # API依赖项
│   ├── core/                   # 核心业务逻辑
│   │   ├── auth.py            # 认证核心功能
│   │   ├── security.py        # 安全工具
│   │   └── config.py          # 配置管理
│   ├── models/                 # 数据模型
│   │   ├── user.py            # 用户模型
│   │   └── auth.py            # 认证相关模型
│   ├── schemas/                # Pydantic模式
│   │   ├── auth.py            # 认证模式
│   │   └── user.py            # 用户模式
│   └── utils/                  # 工具函数
│       ├── database.py        # 数据库工具
│       └── security.py        # 安全工具
├── tests/                      # 测试目录
│   ├── conftest.py            # pytest配置
│   ├── test_auth.py           # 认证测试
│   └── test_user.py           # 用户测试
├── alembic/                    # 数据库迁移
│   └── versions/              # 迁移版本
├── requirements.txt            # Python依赖
├── .env.example               # 环境变量示例
└── README.md                  # 项目说明
```"""

        return structure

    @staticmethod
    def _generate_quality_checklist(technical_requirements: dict,
                                  acceptance_criteria: list) -> str:
        """生成质量检查清单"""
        checklist = [
            "- [ ] **代码质量**: 遵循PEP 8规范，使用类型提示",
            "- [ ] **错误处理**: 所有可能的异常都有适当的处理",
            "- [ ] **输入验证**: 所有API输入都经过Pydantic验证",
            "- [ ] **安全性**: 密码使用bcrypt哈希，JWT安全生成",
            "- [ ] **测试覆盖**: 单元测试覆盖率达到90%以上",
            "- [ ] **文档完整**: 所有函数都有docstring，API有OpenAPI文档",
            "- [ ] **数据库**: 包含必要的迁移文件和索引",
            "- [ ] **配置管理**: 环境变量配置正确",
            "- [ ] **性能**: 数据库查询优化，避免N+1问题",
            "- [ ] **日志**: 实现结构化日志记录"
        ]

        return "\n".join(checklist)