# 技术规格说明书

## 系统架构

### 总体架构图

```mermaid
graph TB
    subgraph "用户层"
        A[Web管理台]
        B[移动端]
        C[API客户端]
    end

    subgraph "接入层"
        D[Nginx网关]
        E[负载均衡]
        F[SSL终端]
    end

    subgraph "应用层"
        G[用户服务]
        H[需求服务]
        I[任务服务]
        J[AI执行服务]
        K[审核服务]
        L[集成服务]
    end

    subgraph "数据层"
        M[PostgreSQL主库]
        N[PostgreSQL从库]
        O[Redis缓存]
        P[MinIO存储]
        Q[Elasticsearch]
    end

    subgraph "外部集成"
        R[Claude API]
        S[Gitea]
        T[CI/CD]
        U[监控系统]
    end

    A --> D
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    F --> H
    F --> I
    F --> J
    F --> K
    F --> L

    G --> M
    H --> M
    I --> M
    J --> M
    K --> M
    L --> M

    G --> O
    H --> O
    I --> O
    J --> O

    J --> P
    L --> P

    H --> Q
    I --> Q

    J --> R
    L --> S
    L --> T
    L --> U

    M --> N
```

### 微服务架构

#### 服务拆分原则
1. **业务边界清晰**: 按业务域拆分服务
2. **数据独立性**: 每个服务拥有独立的数据存储
3. **接口标准化**: 统一的API规范和协议
4. **故障隔离**: 服务间故障不会相互影响

#### 服务清单

| 服务名称 | 职责 | 技术栈 | 端口 |
|----------|------|--------|------|
| user-service | 用户认证和权限管理 | FastAPI + PostgreSQL | 8001 |
| requirement-service | 需求和方案管理 | FastAPI + PostgreSQL | 8002 |
| task-service | 任务管理和分配 | FastAPI + PostgreSQL | 8003 |
| ai-execution-service | AI任务执行引擎 | FastAPI + Redis | 8004 |
| review-service | 审核工作流管理 | FastAPI + PostgreSQL | 8005 |
| integration-service | 第三方系统集成 | FastAPI + PostgreSQL | 8006 |
| notification-service | 消息通知服务 | FastAPI + Redis | 8007 |
| gateway-service | API网关和路由 | Kong/Nginx | 8000 |

## 技术栈详细说明

### 后端技术栈

#### Web框架: FastAPI
```python
# 版本要求
fastapi==0.104.1
uvicorn[standard]==0.24.0
pydantic==2.5.0
pydantic-settings==2.1.0

# 核心特性
- 自动API文档生成
- 类型验证和序列化
- 异步支持
- 依赖注入
- 中间件支持
```

#### 数据库: PostgreSQL 15
```sql
-- 配置参数
shared_buffers = 256MB
effective_cache_size = 1GB
maintenance_work_mem = 64MB
checkpoint_completion_target = 0.9
wal_buffers = 16MB
default_statistics_target = 100
random_page_cost = 1.1
effective_io_concurrency = 200
```

#### ORM: SQLAlchemy 2.0
```python
# 配置示例
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base

engine = create_async_engine(
    "postgresql+asyncpg://user:password@localhost/dbname",
    echo=True,
    pool_size=20,
    max_overflow=0,
    pool_pre_ping=True,
    pool_recycle=3600
)

AsyncSessionLocal = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

Base = declarative_base()
```

#### 缓存: Redis 7.0
```python
# Redis配置
import redis.asyncio as redis

redis_client = redis.Redis(
    host='localhost',
    port=6379,
    db=0,
    password=None,
    encoding='utf-8',
    decode_responses=True,
    max_connections=20
)

# 缓存策略
- 用户会话缓存: 30分钟
- API响应缓存: 5分钟
- 查询结果缓存: 10分钟
- 配置信息缓存: 1小时
```

### 前端技术栈

#### 框架: Vue 3.3
```typescript
// vite.config.ts
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': '/src'
    }
  },
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  },
  build: {
    rollupOptions: {
      output: {
        manualChunks: {
          vendor: ['vue', 'vue-router', 'pinia'],
          ui: ['element-plus'],
          charts: ['echarts']
        }
      }
    }
  }
})
```

#### UI组件库: Element Plus 2.4
```typescript
// element-plus配置
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import * as ElementPlusIconsVue from '@element-plus/icons-vue'

const app = createApp(App)

// 注册所有图标
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.use(ElementPlus, {
  size: 'default',
  zIndex: 3000
})
```

#### 状态管理: Pinia 2.1
```typescript
// stores/user.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { User } from '@/types/user'

export const useUserStore = defineStore('user', () => {
  const user = ref<User | null>(null)
  const token = ref<string>('')

  const isLoggedIn = computed(() => !!token.value)

  const login = async (credentials: LoginCredentials) => {
    const response = await authApi.login(credentials)
    user.value = response.user
    token.value = response.token
  }

  const logout = () => {
    user.value = null
    token.value = ''
  }

  return {
    user,
    token,
    isLoggedIn,
    login,
    logout
  }
})
```

## 数据模型设计

### 数据库设计原则

1. **规范化设计**: 遵循第三范式，避免数据冗余
2. **性能优化**: 合理使用索引，避免N+1查询
3. **扩展性**: 预留扩展字段，支持业务增长
4. **一致性**: 使用事务保证数据一致性
5. **审计追踪**: 记录数据变更历史

### 核心数据模型

#### 用户和权限模型

```sql
-- 用户表
CREATE TABLE sys_user (
    id BIGSERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    avatar_url VARCHAR(255),
    is_active BOOLEAN DEFAULT true,
    last_login_at TIMESTAMP,
    create_time TIMESTAMP DEFAULT NOW(),
    update_time TIMESTAMP,
    create_user VARCHAR(40),
    update_user VARCHAR(40)
);

-- 角色表
CREATE TABLE sys_role (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(50) UNIQUE NOT NULL,
    display_name VARCHAR(100),
    description TEXT,
    permissions JSONB DEFAULT '[]',
    is_active BOOLEAN DEFAULT true,
    create_time TIMESTAMP DEFAULT NOW(),
    update_time TIMESTAMP
);

-- 用户角色关联表
CREATE TABLE sys_user_role (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL REFERENCES sys_user(id),
    role_id BIGINT NOT NULL REFERENCES sys_role(id),
    assigned_at TIMESTAMP DEFAULT NOW(),
    assigned_by BIGINT REFERENCES sys_user(id),
    UNIQUE(user_id, role_id)
);
```

#### 业务模型

```sql
-- 需求表
CREATE TABLE req_requirement (
    id BIGSERIAL PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    priority SMALLINT DEFAULT 3 CHECK (priority BETWEEN 1 AND 5),
    status VARCHAR(32) DEFAULT 'draft'
        CHECK (status IN ('draft', 'in_review', 'approved', 'rejected', 'closed')),
    tags JSONB DEFAULT '[]',
    business_value TEXT,
    acceptance_criteria TEXT,
    estimated_effort INTEGER,
    actual_effort INTEGER,
    assignee_id BIGINT REFERENCES sys_user(id),
    reviewer_id BIGINT REFERENCES sys_user(id),
    create_user VARCHAR(40) NOT NULL,
    create_user_id BIGINT NOT NULL,
    create_time TIMESTAMP DEFAULT NOW(),
    update_user VARCHAR(40),
    update_user_id BIGINT,
    update_time TIMESTAMP,
    is_deleted TINYINT DEFAULT 0
);

-- 方案表
CREATE TABLE des_spec (
    id BIGSERIAL PRIMARY KEY,
    requirement_id BIGINT NOT NULL REFERENCES req_requirement(id),
    spec_type VARCHAR(32) NOT NULL
        CHECK (spec_type IN ('arch', 'detailed', 'api', 'ui', 'ops')),
    title VARCHAR(200) NOT NULL,
    content_md TEXT NOT NULL,
    version VARCHAR(32) DEFAULT 'v1.0',
    status VARCHAR(32) DEFAULT 'draft'
        CHECK (status IN ('draft', 'in_review', 'approved', 'rejected')),
    attachments JSONB DEFAULT '[]',
    tech_stack JSONB DEFAULT '[]',
    risks JSONB DEFAULT '[]',
    create_user VARCHAR(40) NOT NULL,
    create_user_id BIGINT NOT NULL,
    create_time TIMESTAMP DEFAULT NOW(),
    update_user VARCHAR(40),
    update_user_id BIGINT,
    update_time TIMESTAMP,
    is_deleted TINYINT DEFAULT 0,

    CONSTRAINT des_spec_requirement_version UNIQUE (requirement_id, version)
);

-- 任务表
CREATE TABLE dev_work_item (
    id BIGSERIAL PRIMARY KEY,
    spec_id BIGINT NOT NULL REFERENCES des_spec(id),
    parent_task_id BIGINT REFERENCES dev_work_item(id),
    type VARCHAR(32) NOT NULL
        CHECK (type IN ('feature', 'bugfix', 'refactor', 'test', 'doc', 'ops')),
    title VARCHAR(200) NOT NULL,
    description TEXT,
    acceptance_criteria TEXT NOT NULL,
    effort_estimate INTEGER,
    effort_actual INTEGER,
    owner_id BIGINT REFERENCES sys_user(id),
    status VARCHAR(32) DEFAULT 'pending'
        CHECK (status IN ('pending', 'in_progress', 'in_review', 'blocked', 'done', 'cancelled')),
    priority SMALLINT DEFAULT 3 CHECK (priority BETWEEN 1 AND 5),
    labels JSONB DEFAULT '[]',
    dependencies JSONB DEFAULT '[]',
    related_repos JSONB DEFAULT '[]',
    due_date DATE,
    started_at TIMESTAMP,
    completed_at TIMESTAMP,
    prompt_contract_id BIGINT,
    create_user VARCHAR(40) NOT NULL,
    create_user_id BIGINT NOT NULL,
    create_time TIMESTAMP DEFAULT NOW(),
    update_user VARCHAR(40),
    update_user_id BIGINT,
    update_time TIMESTAMP,
    is_deleted TINYINT DEFAULT 0
);
```

#### AI执行模型

```sql
-- Prompt契约表
CREATE TABLE ai_prompt_contract (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(128) UNIQUE NOT NULL,
    description TEXT,
    category VARCHAR(50),
    context_yaml TEXT NOT NULL,
    guardrails_yaml TEXT NOT NULL,
    output_schema JSONB NOT NULL,
    quality_checklist JSONB NOT NULL,
    examples JSONB DEFAULT '[]',
    version VARCHAR(32) NOT NULL,
    is_active BOOLEAN DEFAULT true,
    usage_count INTEGER DEFAULT 0,
    success_rate DECIMAL(5,2) DEFAULT 0.00,
    create_user VARCHAR(40) NOT NULL,
    create_user_id BIGINT NOT NULL,
    create_time TIMESTAMP DEFAULT NOW(),
    update_user VARCHAR(40),
    update_user_id BIGINT,
    update_time TIMESTAMP,
    is_deleted TINYINT DEFAULT 0,

    CONSTRAINT ai_prompt_contract_name_version UNIQUE (name, version)
);

-- 执行记录表
CREATE TABLE exec_run (
    id BIGSERIAL PRIMARY KEY,
    work_item_id BIGINT NOT NULL REFERENCES dev_work_item(id),
    prompt_contract_id BIGINT NOT NULL REFERENCES ai_prompt_contract(id),
    agent VARCHAR(32) DEFAULT 'claude',
    trigger_type VARCHAR(32) DEFAULT 'manual'
        CHECK (trigger_type IN ('manual', 'auto', 'scheduled')),
    input_prompt TEXT NOT NULL,
    input_context JSONB,
    output_summary TEXT,
    output_content TEXT,
    output_artifacts JSONB DEFAULT '[]',
    gitea_branch VARCHAR(255),
    gitea_pr_url VARCHAR(500),
    gitea_commit_sha VARCHAR(64),
    ci_pipeline_id VARCHAR(100),
    ci_status VARCHAR(32),
    quality_score DECIMAL(5,2),
    quality_details JSONB,
    status VARCHAR(32) DEFAULT 'running'
        CHECK (status IN ('running', 'succeeded', 'failed', 'cancelled', 'needs_review')),
    error_message TEXT,
    error_type VARCHAR(50),
    retry_count INTEGER DEFAULT 0,
    started_at TIMESTAMP DEFAULT NOW(),
    finished_at TIMESTAMP,
    create_user VARCHAR(40) NOT NULL,
    create_user_id BIGINT NOT NULL
);
```

### 索引策略

```sql
-- 用户相关索引
CREATE INDEX idx_sys_user_username ON sys_user(username);
CREATE INDEX idx_sys_user_email ON sys_user(email);
CREATE INDEX idx_sys_user_active ON sys_user(is_active);

-- 需求相关索引
CREATE INDEX idx_req_requirement_status ON req_requirement(status);
CREATE INDEX idx_req_requirement_priority ON req_requirement(priority);
CREATE INDEX idx_req_requirement_assignee ON req_requirement(assignee_id);
CREATE INDEX idx_req_requirement_create_time ON req_requirement(create_time);
CREATE INDEX idx_req_requirement_tags ON req_requirement USING GIN(tags);

-- 任务相关索引
CREATE INDEX idx_dev_work_item_spec_id ON dev_work_item(spec_id);
CREATE INDEX idx_dev_work_item_owner_id ON dev_work_item(owner_id);
CREATE INDEX idx_dev_work_item_status ON dev_work_item(status);
CREATE INDEX idx_dev_work_item_type ON dev_work_item(type);
CREATE INDEX idx_dev_work_item_priority ON dev_work_item(priority);
CREATE INDEX idx_dev_work_item_due_date ON dev_work_item(due_date);
CREATE INDEX idx_dev_work_item_parent ON dev_work_item(parent_task_id);

-- 执行相关索引
CREATE INDEX idx_exec_run_work_item_id ON exec_run(work_item_id);
CREATE INDEX idx_exec_run_status ON exec_run(status);
CREATE INDEX idx_exec_run_started_at ON exec_run(started_at);
CREATE INDEX idx_exec_run_agent ON exec_run(agent);
CREATE INDEX idx_exec_run_gitea_pr ON exec_run(gitea_pr_url);

-- 复合索引
CREATE INDEX idx_dev_work_item_status_priority ON dev_work_item(status, priority);
CREATE INDEX idx_req_requirement_status_priority ON req_requirement(status, priority);
```

## API设计规范

### RESTful API原则

1. **资源导向**: URL表示资源，HTTP方法表示操作
2. **统一接口**: 标准化的请求和响应格式
3. **无状态**: 每个请求包含完整的上下文信息
4. **分层系统**: 支持代理和网关等中间层
5. **缓存支持**: 明确标识可缓存的响应

### API版本控制

```http
# URL版本控制
GET /api/v1/requirements
POST /api/v1/tasks
PUT /api/v1/users/123

# 请求头版本控制
GET /api/requirements
Accept: application/vnd.api+json;version=1
```

### 统一响应格式

#### 成功响应
```json
{
  "success": true,
  "code": 200,
  "message": "操作成功",
  "data": {
    "id": 1,
    "title": "需求标题",
    "description": "需求描述"
  },
  "meta": {
    "timestamp": "2025-10-28T00:00:00Z",
    "request_id": "req_123456",
    "version": "v1"
  }
}
```

#### 列表响应
```json
{
  "success": true,
  "code": 200,
  "message": "获取列表成功",
  "data": [
    {
      "id": 1,
      "title": "需求标题",
      "status": "draft"
    }
  ],
  "pagination": {
    "page": 1,
    "size": 20,
    "total": 100,
    "pages": 5,
    "has_next": true,
    "has_prev": false
  },
  "filters": {
    "status": "draft",
    "priority": "high"
  },
  "meta": {
    "timestamp": "2025-10-28T00:00:00Z",
    "request_id": "req_123456",
    "version": "v1"
  }
}
```

#### 错误响应
```json
{
  "success": false,
  "code": 400,
  "message": "请求参数错误",
  "errors": [
    {
      "field": "title",
      "code": "required",
      "message": "标题不能为空"
    },
    {
      "field": "priority",
      "code": "range",
      "message": "优先级必须在1-5之间"
    }
  ],
  "meta": {
    "timestamp": "2025-10-28T00:00:00Z",
    "request_id": "req_123456",
    "version": "v1"
  }
}
```

### API接口设计

#### 需求管理API

```python
# 路由定义
from fastapi import APIRouter, Depends, Query, Path
from typing import List, Optional

router = APIRouter(prefix="/requirements", tags=["需求管理"])

@router.get("/", response_model=RequirementListResponse)
async def list_requirements(
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
    status: Optional[str] = Query(None, description="状态筛选"),
    priority: Optional[int] = Query(None, ge=1, le=5, description="优先级筛选"),
    assignee_id: Optional[int] = Query(None, description="负责人筛选"),
    search: Optional[str] = Query(None, description="搜索关键词"),
    sort_by: str = Query("create_time", description="排序字段"),
    sort_order: str = Query("desc", regex="^(asc|desc)$", description="排序方向"),
    current_user: User = Depends(get_current_user)
):
    """
    获取需求列表

    - **page**: 页码，从1开始
    - **size**: 每页数量，最大100
    - **status**: 状态筛选 (draft|in_review|approved|rejected|closed)
    - **priority**: 优先级筛选 (1-5)
    - **assignee_id**: 负责人ID筛选
    - **search**: 搜索关键词，匹配标题和描述
    - **sort_by**: 排序字段 (create_time|update_time|priority|title)
    - **sort_order**: 排序方向 (asc|desc)
    """
    pass

@router.post("/", response_model=RequirementResponse)
async def create_requirement(
    requirement: RequirementCreate,
    current_user: User = Depends(get_current_user)
):
    """
    创建新需求

    - **title**: 需求标题，必填，最大200字符
    - **description**: 需求描述，必填
    - **priority**: 优先级，1-5，默认3
    - **tags**: 标签列表，可选
    - **business_value**: 业务价值，可选
    - **acceptance_criteria**: 验收标准，可选
    - **estimated_effort**: 预估工作量，可选
    """
    pass

@router.get("/{requirement_id}", response_model=RequirementResponse)
async def get_requirement(
    requirement_id: int = Path(..., description="需求ID"),
    current_user: User = Depends(get_current_user)
):
    """获取需求详情"""
    pass

@router.put("/{requirement_id}", response_model=RequirementResponse)
async def update_requirement(
    requirement_id: int = Path(..., description="需求ID"),
    requirement: RequirementUpdate = Body(...),
    current_user: User = Depends(get_current_user)
):
    """更新需求信息"""
    pass

@router.patch("/{requirement_id}/status")
async def update_requirement_status(
    requirement_id: int = Path(..., description="需求ID"),
    status_update: RequirementStatusUpdate = Body(...),
    current_user: User = Depends(get_current_user)
):
    """更新需求状态"""
    pass
```

### 请求验证

#### Pydantic模型
```python
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from datetime import datetime, date
from enum import Enum

class RequirementStatus(str, Enum):
    DRAFT = "draft"
    IN_REVIEW = "in_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    CLOSED = "closed"

class RequirementCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200, description="需求标题")
    description: str = Field(..., min_length=10, description="需求描述")
    priority: int = Field(3, ge=1, le=5, description="优先级，1-5")
    tags: List[str] = Field(default=[], description="标签列表")
    business_value: Optional[str] = Field(None, description="业务价值")
    acceptance_criteria: Optional[str] = Field(None, description="验收标准")
    estimated_effort: Optional[int] = Field(None, ge=0, description="预估工作量")

    @validator('tags')
    def validate_tags(cls, v):
        if len(v) > 10:
            raise ValueError('标签数量不能超过10个')
        for tag in v:
            if len(tag) > 20:
                raise ValueError('单个标签长度不能超过20字符')
        return v

    @validator('title')
    def validate_title(cls, v):
        if not v.strip():
            raise ValueError('标题不能为空')
        return v.strip()

class RequirementUpdate(BaseModel):
    title: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, min_length=10)
    priority: Optional[int] = Field(None, ge=1, le=5)
    tags: Optional[List[str]] = None
    business_value: Optional[str] = None
    acceptance_criteria: Optional[str] = None
    estimated_effort: Optional[int] = Field(None, ge=0)

class RequirementStatusUpdate(BaseModel):
    status: RequirementStatus
    comment: Optional[str] = Field(None, max_length=1000, description="状态变更说明")
```

## 安全设计

### 认证和授权

#### JWT认证
```python
from jose import JWTError, jwt
from datetime import datetime, timedelta

class JWTService:
    def __init__(self, secret_key: str, algorithm: str = "HS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.access_token_expire_minutes = 30
        self.refresh_token_expire_days = 7

    def create_access_token(self, data: dict) -> str:
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        to_encode.update({"exp": expire, "type": "access"})
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)

    def create_refresh_token(self, data: dict) -> str:
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(days=self.refresh_token_expire_days)
        to_encode.update({"exp": expire, "type": "refresh"})
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)

    def verify_token(self, token: str) -> dict:
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError:
            raise ValueError("Invalid token")
```

#### RBAC权限控制
```python
from functools import wraps
from fastapi import HTTPException, Depends

def require_permission(permission: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            current_user = kwargs.get('current_user')
            if not current_user:
                raise HTTPException(status_code=401, detail="Not authenticated")

            if not has_permission(current_user, permission):
                raise HTTPException(status_code=403, detail="Permission denied")

            return await func(*args, **kwargs)
        return wrapper
    return decorator

def has_permission(user: User, permission: str) -> bool:
    user_permissions = []
    for role in user.roles:
        user_permissions.extend(role.permissions)
    return permission in user_permissions
```

### 数据安全

#### 敏感数据加密
```python
from cryptography.fernet import Fernet
import base64
import os

class EncryptionService:
    def __init__(self):
        self.key = os.getenv('ENCRYPTION_KEY')
        if not self.key:
            self.key = Fernet.generate_key()
        self.cipher = Fernet(self.key)

    def encrypt(self, data: str) -> str:
        encrypted_data = self.cipher.encrypt(data.encode())
        return base64.b64encode(encrypted_data).decode()

    def decrypt(self, encrypted_data: str) -> str:
        encrypted_bytes = base64.b64decode(encrypted_data.encode())
        decrypted_data = self.cipher.decrypt(encrypted_bytes)
        return decrypted_data.decode()
```

#### SQL注入防护
```python
# 使用SQLAlchemy ORM避免SQL注入
from sqlalchemy.orm import Session

def get_user_by_username(db: Session, username: str):
    return db.query(User).filter(User.username == username).first()

# 参数化查询
def search_requirements(db: Session, keyword: str):
    return db.execute(
        "SELECT * FROM req_requirement WHERE title ILIKE :keyword",
        {"keyword": f"%{keyword}%"}
    ).fetchall()
```

### API安全

#### 请求限流
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)

@app.exception_handler(RateLimitExceeded)
async def rate_limit_exception_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"detail": "请求过于频繁，请稍后再试"}
    )

@app.get("/api/v1/requirements")
@limiter.limit("100/minute")
async def list_requirements(request: Request):
    pass
```

#### 输入验证和清理
```python
from html import escape
import re

def sanitize_input(text: str) -> str:
    """清理用户输入，防止XSS攻击"""
    # HTML转义
    text = escape(text)
    # 移除潜在的脚本标签
    text = re.sub(r'<script.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
    return text.strip()
```

## 性能优化

### 数据库优化

#### 查询优化
```python
# 预加载关联数据，避免N+1查询
from sqlalchemy.orm import joinedload, selectinload

def get_requirements_with_details(db: Session):
    return db.query(Requirement)\
        .options(
            joinedload(Requirement.assignee),
            selectinload(Requirement.specs),
            selectinload(Requirement.tasks)
        )\
        .all()

# 分页查询优化
def get_requirements_paginated(
    db: Session,
    page: int,
    size: int,
    filters: dict
):
    query = db.query(Requirement)

    # 应用筛选条件
    if filters.get('status'):
        query = query.filter(Requirement.status == filters['status'])
    if filters.get('priority'):
        query = query.filter(Requirement.priority == filters['priority'])

    # 计算总数（使用子查询优化）
    total = query.count()

    # 分页查询
    requirements = query.offset((page - 1) * size).limit(size).all()

    return requirements, total
```

#### 索引优化
```sql
-- 复合索引优化查询
CREATE INDEX CONCURRENTLY idx_requirement_status_priority
ON req_requirement(status, priority DESC);

-- 部分索引
CREATE INDEX CONCURRENTLY idx_active_users
ON sys_user(id) WHERE is_active = true;

-- 表达式索引
CREATE INDEX CONCURRENTLY idx_requirement_lower_title
ON req_requirement(LOWER(title));
```

### 缓存策略

#### Redis缓存
```python
import json
from typing import Optional, Any

class CacheService:
    def __init__(self, redis_client):
        self.redis = redis_client

    async def get(self, key: str) -> Optional[Any]:
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return None

    async def set(self, key: str, value: Any, ttl: int = 300):
        await self.redis.setex(key, ttl, json.dumps(value))

    async def delete(self, key: str):
        await self.redis.delete(key)

    async def get_or_set(self, key: str, factory, ttl: int = 300):
        data = await self.get(key)
        if data is None:
            data = await factory()
            await self.set(key, data, ttl)
        return data

# 缓存装饰器
def cache_result(key_prefix: str, ttl: int = 300):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            cache_key = f"{key_prefix}:{hash(str(args) + str(kwargs))}"

            # 尝试从缓存获取
            cached_result = await cache_service.get(cache_key)
            if cached_result is not None:
                return cached_result

            # 执行函数并缓存结果
            result = await func(*args, **kwargs)
            await cache_service.set(cache_key, result, ttl)

            return result
        return wrapper
    return decorator
```

### API性能优化

#### 异步处理
```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor(max_workers=10)

async def process_heavy_task(data: dict):
    """异步处理重任务"""
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        executor,
        sync_heavy_processing,
        data
    )
    return result

def sync_heavy_processing(data: dict):
    """同步重处理逻辑"""
    # 耗时的计算或IO操作
    pass
```

#### 批量操作
```python
from sqlalchemy.dialects.postgresql import insert

def bulk_create_requirements(db: Session, requirements: List[dict]):
    """批量创建需求"""
    stmt = insert(Requirement).returning(Requirement.id)
    result = db.execute(stmt, requirements)
    db.commit()
    return result.scalars().all()

def bulk_update_status(db: Session, ids: List[int], status: str):
    """批量更新状态"""
    db.query(Requirement)\
        .filter(Requirement.id.in_(ids))\
        .update({"status": status}, synchronize_session=False)
    db.commit()
```

## 监控和日志

### 结构化日志

```python
import structlog
import logging

# 配置structlog
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# 使用示例
@app.post("/api/v1/requirements")
async def create_requirement(requirement: RequirementCreate):
    logger.info(
        "Creating new requirement",
        user_id=current_user.id,
        title=requirement.title,
        priority=requirement.priority
    )

    try:
        result = await requirement_service.create(requirement)
        logger.info(
            "Requirement created successfully",
            requirement_id=result.id,
            user_id=current_user.id
        )
        return result
    except Exception as e:
        logger.error(
            "Failed to create requirement",
            user_id=current_user.id,
            error=str(e),
            exc_info=True
        )
        raise
```

### 性能监控

#### Prometheus指标
```python
from prometheus_client import Counter, Histogram, Gauge

# 定义指标
REQUEST_COUNT = Counter(
    'http_requests_total',
    'Total HTTP requests',
    ['method', 'endpoint', 'status']
)

REQUEST_DURATION = Histogram(
    'http_request_duration_seconds',
    'HTTP request duration',
    ['method', 'endpoint']
)

ACTIVE_USERS = Gauge(
    'active_users_total',
    'Number of active users'
)

# 中间件
@app.middleware("http")
async def monitoring_middleware(request: Request, call_next):
    start_time = time.time()

    response = await call_next(request)

    duration = time.time() - start_time

    # 记录指标
    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()

    REQUEST_DURATION.labels(
        method=request.method,
        endpoint=request.url.path
    ).observe(duration)

    return response
```

### 健康检查

```python
from sqlalchemy import text
from redis.asyncio import Redis

@app.get("/health")
async def health_check():
    """系统健康检查"""
    checks = {
        "database": await check_database(),
        "redis": await check_redis(),
        "external_apis": await check_external_apis()
    }

    all_healthy = all(checks.values())

    return {
        "status": "healthy" if all_healthy else "unhealthy",
        "checks": checks,
        "timestamp": datetime.utcnow().isoformat()
    }

async def check_database() -> bool:
    """检查数据库连接"""
    try:
        result = await db.execute(text("SELECT 1"))
        return result.scalar() == 1
    except Exception:
        return False

async def check_redis() -> bool:
    """检查Redis连接"""
    try:
        await redis_client.ping()
        return True
    except Exception:
        return False
```

## 部署架构

### Docker化部署

#### 后端Dockerfile
```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# 复制依赖文件
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 复制应用代码
COPY . .

# 创建非root用户
RUN useradd --create-home --shell /bin/bash app
RUN chown -R app:app /app
USER app

# 暴露端口
EXPOSE 8000

# 启动命令
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### 前端Dockerfile
```dockerfile
# 构建阶段
FROM node:18-alpine as builder

WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

COPY . .
RUN npm run build

# 生产阶段
FROM nginx:alpine

# 复制构建产物
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### Kubernetes部署

#### 部署配置
```yaml
# api-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ai-platform-api
  labels:
    app: ai-platform-api
spec:
  replicas: 3
  selector:
    matchLabels:
      app: ai-platform-api
  template:
    metadata:
      labels:
        app: ai-platform-api
    spec:
      containers:
      - name: api
        image: ai-platform/api:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
        - name: REDIS_URL
          valueFrom:
            configMapKeyRef:
              name: redis-config
              key: url
        resources:
          requests:
            memory: "256Mi"
            cpu: "250m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
```

这个技术规格说明书为LJWX-Stock AI执行平台提供了完整的技术实现指导，涵盖了系统架构、数据模型、API设计、安全、性能、监控和部署等各个方面。