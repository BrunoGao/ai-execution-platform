"""
完整项目结构模板
提供给Claude参考的完整项目结构和关键文件模板
"""

# 完整的项目结构示例
PROJECT_STRUCTURE_EXAMPLE = """
```
ai-execution-platform/
├── src/                              # 源代码根目录
│   ├── __init__.py
│   ├── main.py                       # FastAPI应用入口
│   ├── api/                          # API接口层
│   │   ├── __init__.py
│   │   ├── auth.py                   # 认证相关API
│   │   ├── users.py                  # 用户管理API
│   │   ├── dependencies.py           # API依赖项
│   │   └── exceptions.py             # 自定义异常
│   ├── core/                         # 核心业务逻辑
│   │   ├── __init__.py
│   │   ├── auth.py                   # 认证核心功能
│   │   ├── security.py               # 安全工具
│   │   ├── config.py                 # 配置管理
│   │   ├── database.py               # 数据库配置
│   │   └── logging.py                # 日志配置
│   ├── models/                       # 数据模型
│   │   ├── __init__.py
│   │   ├── base.py                   # 基础模型类
│   │   ├── user.py                   # 用户模型
│   │   ├── auth.py                   # 认证相关模型
│   │   └── session.py                # 会话模型
│   ├── schemas/                      # Pydantic数据模式
│   │   ├── __init__.py
│   │   ├── base.py                   # 基础模式类
│   │   ├── auth.py                   # 认证模式
│   │   ├── user.py                   # 用户模式
│   │   └── common.py                 # 通用模式
│   ├── services/                     # 业务服务层
│   │   ├── __init__.py
│   │   ├── auth_service.py           # 认证服务
│   │   ├── user_service.py           # 用户服务
│   │   └── email_service.py          # 邮件服务
│   ├── repositories/                 # 数据访问层
│   │   ├── __init__.py
│   │   ├── base.py                   # 基础仓库类
│   │   ├── user_repository.py        # 用户数据访问
│   │   └── auth_repository.py        # 认证数据访问
│   └── utils/                        # 工具函数
│       ├── __init__.py
│       ├── security.py               # 安全工具
│       ├── validators.py             # 验证工具
│       ├── helpers.py                # 辅助函数
│       └── constants.py              # 常量定义
├── tests/                            # 测试目录
│   ├── __init__.py
│   ├── conftest.py                   # pytest配置
│   ├── test_auth.py                  # 认证测试
│   ├── test_user.py                  # 用户测试
│   ├── test_services/                # 服务测试
│   │   ├── __init__.py
│   │   └── test_auth_service.py
│   └── test_utils/                   # 工具测试
│       ├── __init__.py
│       └── test_security.py
├── alembic/                          # 数据库迁移
│   ├── versions/                     # 迁移版本文件
│   ├── env.py                        # Alembic环境配置
│   ├── script.py.mako                # 迁移脚本模板
│   └── alembic.ini                   # Alembic配置文件
├── docs/                             # 文档目录
│   ├── api.md                        # API文档
│   ├── deployment.md                 # 部署文档
│   ├── development.md                # 开发指南
│   └── security.md                   # 安全指南
├── scripts/                          # 脚本目录
│   ├── init_db.py                    # 数据库初始化
│   ├── create_admin.py               # 创建管理员用户
│   └── run_dev.py                    # 开发环境启动
├── config/                           # 配置目录
│   ├── development.yaml              # 开发环境配置
│   ├── production.yaml               # 生产环境配置
│   └── testing.yaml                  # 测试环境配置
├── .env.example                      # 环境变量示例
├── .gitignore                        # Git忽略文件
├── requirements.txt                  # Python依赖
├── requirements-dev.txt              # 开发依赖
├── pyproject.toml                    # 项目配置
├── Dockerfile                        # Docker镜像
├── docker-compose.yml                # Docker Compose配置
├── README.md                         # 项目说明
└── CHANGELOG.md                      # 变更日志
```
"""

# 关键文件模板示例
MAIN_PY_TEMPLATE = '''
"""FastAPI应用入口文件"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager
import uvicorn

from src.core.config import settings
from src.core.logging import setup_logging
from src.api import auth, users
from src.core.database import engine, Base

# 设置日志
setup_logging()
logger = setup_logging(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("Application startup...")
    # 创建数据库表
    Base.metadata.create_all(bind=engine)

    yield

    # 关闭时执行
    logger.info("Application shutdown...")


# 创建FastAPI应用
app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.PROJECT_DESCRIPTION,
    version=settings.VERSION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 添加受信任主机中间件
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=settings.ALLOWED_HOSTS
)


# 请求日志中间件
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """记录请求日志"""
    logger.info(f"Request: {request.method} {request.url}")
    response = await call_next(request)
    logger.info(f"Response: {response.status_code}")
    return response


# 注册路由
app.include_router(auth.router, prefix=settings.API_V1_STR, tags=["authentication"])
app.include_router(users.router, prefix=settings.API_V1_STR, tags=["users"])


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "AI Execution Platform API",
        "version": settings.VERSION,
        "docs": f"{settings.API_V1_STR}/docs"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy", "service": "ai-execution-platform"}


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )
'''

CONFIG_PY_TEMPLATE = '''
"""配置管理模块"""

from pydantic_settings import BaseSettings
from typing import List, Optional
import secrets


class Settings(BaseSettings):
    """应用配置"""

    # 基础配置
    PROJECT_NAME: str = "AI Execution Platform"
    PROJECT_DESCRIPTION: str = "AI驱动的软件开发执行平台"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = False

    # 安全配置
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # 数据库配置
    DATABASE_URL: str
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10

    # Redis配置
    REDIS_URL: str = "redis://localhost:6379/0"

    # CORS配置
    ALLOWED_HOSTS: List[str] = ["*"]

    # 邮件配置
    SMTP_TLS: bool = True
    SMTP_PORT: Optional[int] = None
    SMTP_HOST: Optional[str] = None
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None
    EMAILS_FROM_EMAIL: Optional[str] = None
    EMAILS_FROM_NAME: Optional[str] = None

    # 日志配置
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
'''

REQUIREMENTS_TXT_TEMPLATE = '''
# FastAPI和相关依赖
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0

# 数据库
sqlalchemy==2.0.23
alembic==1.13.1
asyncpg==0.29.0

# 认证和安全
python-jose[cryptography]==3.3.0
passlib[bcrypt]==1.7.4
python-multipart==0.0.6

# Redis
redis==5.0.1
aioredis==2.0.1

# 工具库
python-dotenv==1.0.0
httpx==0.25.2
aiofiles==23.2.1

# 开发和测试依赖
pytest==7.4.3
pytest-asyncio==0.21.1
pytest-cov==4.1.0
black==23.11.0
isort==5.12.0
flake8==6.1.0
mypy==1.7.1

# 监控和日志
structlog==23.2.0
sentry-sdk==1.38.0
'''

ENV_EXAMPLE_TEMPLATE = '''
# 数据库配置
DATABASE_URL=postgresql://username:password@localhost:5432/ai_execution_platform

# 安全配置
SECRET_KEY=your-super-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Redis配置
REDIS_URL=redis://localhost:6379/0

# 应用配置
DEBUG=True
LOG_LEVEL=INFO

# 邮件配置
SMTP_TLS=true
SMTP_PORT=587
SMTP_HOST=smtp.gmail.com
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
EMAILS_FROM_EMAIL=your-email@gmail.com
EMAILS_FROM_NAME="AI Execution Platform"

# CORS配置
ALLOWED_HOSTS=["http://localhost:3000", "http://127.0.0.1:3000"]
'''

README_MD_TEMPLATE = '''
# AI Execution Platform

AI驱动的软件开发执行平台，实现从需求到代码的自动化转换。

## 功能特性

- 🚀 **自动化需求转换**: 将EPIC需求自动转换为可执行的工作项
- 🎯 **智能代码生成**: 基于技术设计自动生成高质量代码
- 🔒 **安全认证系统**: 完整的用户认证和权限管理
- 📊 **质量保证**: 内置的多维度质量门禁和验证
- 🛠️ **标准化开发**: 统一的代码规范和最佳实践

## 技术栈

- **后端**: FastAPI, SQLAlchemy, Pydantic
- **数据库**: PostgreSQL, Redis
- **认证**: JWT, OAuth2.0
- **测试**: pytest, pytest-asyncio
- **部署**: Docker, Kubernetes

## 快速开始

### 1. 环境准备

```bash
# 克隆项目
git clone <repository-url>
cd ai-execution-platform

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\\Scripts\\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置环境

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑配置文件，设置数据库连接等信息
vim .env
```

### 3. 初始化数据库

```bash
# 运行数据库迁移
alembic upgrade head

# 创建管理员用户
python scripts/create_admin.py
```

### 4. 启动服务

```bash
# 开发模式
uvicorn src.main:app --reload

# 或使用脚本
python scripts/run_dev.py
```

### 5. 访问服务

- API文档: http://localhost:8000/api/v1/docs
- ReDoc文档: http://localhost:8000/api/v1/redoc
- 健康检查: http://localhost:8000/health

## API使用

### 认证

```bash
# 用户登录
curl -X POST "http://localhost:8000/api/v1/auth/login" \
     -H "Content-Type: application/json" \
     -d '{"username": "admin", "password": "password"}'
```

### 获取用户信息

```bash
# 使用JWT令牌获取用户信息
curl -X GET "http://localhost:8000/api/v1/auth/me" \
     -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

## 开发指南

### 代码规范

- 遵循PEP 8编码规范
- 使用类型提示(Type Hints)
- 编写充分的单元测试
- 添加详细的文档字符串

### 测试

```bash
# 运行所有测试
pytest

# 运行测试并生成覆盖率报告
pytest --cov=src --cov-report=html

# 运行特定测试
pytest tests/test_auth.py -v
```

### 代码格式化

```bash
# 格式化代码
black src/ tests/

# 排序导入
isort src/ tests/

# 代码检查
flake8 src/ tests/

# 类型检查
mypy src/
```

## 部署

### Docker部署

```bash
# 构建镜像
docker build -t ai-execution-platform .

# 运行容器
docker run -p 8000:8000 --env-file .env ai-execution-platform
```

### Docker Compose部署

```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f
```

## 贡献指南

1. Fork项目
2. 创建功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建Pull Request

## 许可证

本项目采用MIT许可证 - 查看 [LICENSE](LICENSE) 文件了解详情。

## 支持

如有问题或建议，请提交[Issue](../../issues)或联系维护团队。
'''