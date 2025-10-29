# 共享组件库架构设计

## 🎯 设计目标

### 核心目标
1. **代码复用**: 避免重复开发，提高开发效率
2. **标准化**: 统一技术实现规范和接口设计
3. **可维护性**: 集中管理，统一升级和维护
4. **可扩展性**: 支持组件的灵活组合和扩展
5. **质量保证**: 统一测试标准和质量管控

### 设计原则
- **单一职责**: 每个组件专注于特定功能
- **松耦合**: 组件间依赖最小化
- **高内聚**: 相关功能组织在一起
- **可配置**: 支持灵活的配置选项
- **可测试**: 完整的单元测试和集成测试

## 🏗️ 组件库架构

### 整体架构
```
shared-components/
├── core/                    # 核心组件
│   ├── auth/               # 认证授权组件
│   ├── database/           # 数据库组件
│   ├── messaging/          # 消息组件
│   ├── monitoring/         # 监控组件
│   └── utils/              # 工具组件
├── business/               # 业务组件
│   ├── task/               # 任务管理组件
│   ├── workflow/           # 工作流组件
│   ├── ai/                 # AI相关组件
│   └── integration/        # 集成组件
├── ui/                     # UI组件库
│   ├── base/               # 基础UI组件
│   ├── business/           # 业务UI组件
│   └── forms/              # 表单组件
└── docs/                   # 文档
    ├── api/                # API文档
    ├── guides/             # 使用指南
    └── examples/           # 示例代码
```

## 🔐 认证授权组件 (core/auth/)

### JWT认证组件
```python
# core/auth/jwt_provider.py
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
import redis.asyncio as redis

class JWTProvider:
    def __init__(self, secret_key: str, algorithm: str = "RS256"):
        self.secret_key = secret_key
        self.algorithm = algorithm
        self.redis_client = None

    async def create_access_token(
        self,
        data: Dict[str, Any],
        expires_delta: Optional[timedelta] = None
    ) -> str:
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=15)

        to_encode.update({"exp": expire, "iat": datetime.utcnow()})
        return jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)

    async def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except JWTError:
            return None

    async def blacklist_token(self, token: str, expires_in: int = 3600):
        """将token加入黑名单"""
        if self.redis_client:
            await self.redis_client.setex(f"blacklist:{token}", expires_in, "1")

    async def is_token_blacklisted(self, token: str) -> bool:
        """检查token是否在黑名单中"""
        if self.redis_client:
            result = await self.redis_client.get(f"blacklist:{token}")
            return result is not None
        return False
```

### RBAC权限组件
```python
# core/auth/rbac_middleware.py
from fastapi import Request, HTTPException, Depends
from functools import wraps

class RBACMiddleware:
    def __init__(self, redis_client):
        self.redis_client = redis_client
        self.permission_cache = {}

    async def check_permission(
        self,
        user_id: int,
        resource: str,
        action: str,
        scope: str = "project"
    ) -> bool:
        cache_key = f"perm:{user_id}:{resource}:{action}:{scope}"

        # 检查缓存
        if cache_key in self.permission_cache:
            return self.permission_cache[cache_key]

        # 从数据库查询权限
        has_permission = await self._query_permission_from_db(
            user_id, resource, action, scope
        )

        # 缓存结果
        self.permission_cache[cache_key] = has_permission
        return has_permission

    def require_permission(self, resource: str, action: str, scope: str = "project"):
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                # 获取当前用户
                current_user = kwargs.get('current_user')
                if not current_user:
                    raise HTTPException(status_code=401, detail="Not authenticated")

                # 检查权限
                has_permission = await self.check_permission(
                    current_user.id, resource, action, scope
                )

                if not has_permission:
                    raise HTTPException(
                        status_code=403,
                        detail=f"Permission denied: {resource}:{action}:{scope}"
                    )

                return await func(*args, **kwargs)
            return wrapper
        return decorator
```

### 会话管理组件
```python
# core/auth/session_manager.py
from datetime import datetime, timedelta
import uuid

class SessionManager:
    def __init__(self, redis_client):
        self.redis_client = redis_client
        self.session_timeout = 3600  # 1小时

    async def create_session(
        self,
        user_id: int,
        device_info: Dict[str, Any]
    ) -> str:
        session_id = str(uuid.uuid4())
        session_data = {
            "user_id": user_id,
            "device_info": device_info,
            "created_at": datetime.utcnow().isoformat(),
            "last_access": datetime.utcnow().isoformat()
        }

        await self.redis_client.setex(
            f"session:{session_id}",
            self.session_timeout,
            json.dumps(session_data)
        )

        return session_id

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        session_data = await self.redis_client.get(f"session:{session_id}")
        if session_data:
            return json.loads(session_data)
        return None

    async def update_session_access(self, session_id: str):
        """更新会话最后访问时间"""
        session_data = await self.get_session(session_id)
        if session_data:
            session_data["last_access"] = datetime.utcnow().isoformat()
            await self.redis_client.setex(
                f"session:{session_id}",
                self.session_timeout,
                json.dumps(session_data)
            )

    async def delete_session(self, session_id: str):
        """删除会话"""
        await self.redis_client.delete(f"session:{session_id}")

    async def delete_all_user_sessions(self, user_id: int):
        """删除用户所有会话"""
        pattern = f"session:*"
        sessions = await self.redis_client.keys(pattern)

        for session_key in sessions:
            session_data = await self.redis_client.get(session_key)
            if session_data:
                session_info = json.loads(session_data)
                if session_info.get("user_id") == user_id:
                    await self.redis_client.delete(session_key)
```

## 🗄️ 数据库组件 (core/database/)

### 基础模型组件
```python
# core/database/base_model.py
from sqlalchemy import Column, BigInteger, DateTime, String, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime
import asyncio

Base = declarative_base()

class AuditMixin:
    """审计字段混入类"""
    __abstract__ = True

    create_user_id = Column(BigInteger, nullable=False, comment="创建人ID")
    create_time = Column(DateTime(timezone=True), default=datetime.utcnow, comment="创建时间")
    update_user_id = Column(BigInteger, nullable=True, comment="更新人ID")
    update_time = Column(DateTime(timezone=True), nullable=True, comment="更新时间")
    is_deleted = Column(Boolean, default=False, comment="是否删除")
    delete_time = Column(DateTime(timezone=True), nullable=True, comment="删除时间")
    delete_user_id = Column(BigInteger, nullable=True, comment="删除人ID")

class TenantMixin:
    """租户隔离混入类"""
    __abstract__ = True

    tenant_id = Column(BigInteger, default=0, nullable=False, comment="租户ID")

class BaseModel(Base, AuditMixin, TenantMixin):
    """基础模型类"""
    __abstract__ = True

    id = Column(BigInteger, primary_key=True, comment="主键ID")

    def to_dict(self) -> dict:
        """转换为字典"""
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}

    def update_from_dict(self, data: dict):
        """从字典更新"""
        for key, value in data.items():
            if hasattr(self, key):
                setattr(self, key, value)

    def soft_delete(self, user_id: int):
        """软删除"""
        self.is_deleted = True
        self.delete_time = datetime.utcnow()
        self.delete_user_id = user_id
```

### 仓储模式组件
```python
# core/database/repository.py
from typing import TypeVar, Generic, List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc
from .base_model import BaseModel

ModelType = TypeVar("ModelType", bound=BaseModel)

class BaseRepository(Generic[ModelType]):
    def __init__(self, model: type[ModelType], db_session: Session):
        self.model = model
        self.db_session = db_session

    async def create(self, obj_data: Dict[str, Any]) -> ModelType:
        """创建对象"""
        db_obj = self.model(**obj_data)
        self.db_session.add(db_obj)
        self.db_session.commit()
        self.db_session.refresh(db_obj)
        return db_obj

    async def get_by_id(self, id: int) -> Optional[ModelType]:
        """根据ID获取对象"""
        return self.db_session.query(self.model).filter(
            self.model.id == id,
            self.model.is_deleted == False
        ).first()

    async def get_multi(
        self,
        skip: int = 0,
        limit: int = 100,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[ModelType]:
        """获取多个对象"""
        query = self.db_session.query(self.model).filter(self.model.is_deleted == False)

        if filters:
            for key, value in filters.items():
                if hasattr(self.model, key):
                    query = query.filter(getattr(self.model, key) == value)

        return query.offset(skip).limit(limit).all()

    async def update(self, db_obj: ModelType, obj_data: Dict[str, Any]) -> ModelType:
        """更新对象"""
        for field, value in obj_data.items():
            if hasattr(db_obj, field):
                setattr(db_obj, field, value)

        self.db_session.commit()
        self.db_session.refresh(db_obj)
        return db_obj

    async def delete(self, db_obj: ModelType, user_id: int) -> ModelType:
        """软删除对象"""
        db_obj.soft_delete(user_id)
        self.db_session.commit()
        return db_obj
```

### 连接池管理组件
```python
# core/database/connection_pool.py
import asyncpg
from contextlib import asynccontextmanager
from typing import AsyncGenerator
import asyncio

class DatabaseConnectionPool:
    def __init__(self, dsn: str, min_size: int = 5, max_size: int = 20):
        self.dsn = dsn
        self.min_size = min_size
        self.max_size = max_size
        self.pool = None

    async def initialize(self):
        """初始化连接池"""
        self.pool = await asyncpg.create_pool(
            self.dsn,
            min_size=self.min_size,
            max_size=self.max_size,
            command_timeout=60
        )

    async def close(self):
        """关闭连接池"""
        if self.pool:
            await self.pool.close()

    @asynccontextmanager
    async def get_connection(self) -> AsyncGenerator[asyncpg.Connection, None]:
        """获取数据库连接"""
        async with self.pool.acquire() as connection:
            yield connection

    async def execute_query(self, query: str, *args) -> List[dict]:
        """执行查询"""
        async with self.get_connection() as conn:
            results = await conn.fetch(query, *args)
            return [dict(result) for result in results]

    async def execute_command(self, command: str, *args) -> str:
        """执行命令"""
        async with self.get_connection() as conn:
            return await conn.execute(command, *args)

# 全局连接池实例
db_pool = DatabaseConnectionPool(
    dsn="postgresql://user:password@localhost/dbname"
)
```

## 📨 消息组件 (core/messaging/)

### 事件总线组件
```python
# core/messaging/event_bus.py
import asyncio
import json
from typing import Dict, Any, Callable, List
import redis.asyncio as redis
from dataclasses import dataclass
from datetime import datetime

@dataclass
class Event:
    type: str
    data: Dict[str, Any]
    timestamp: datetime
    source: str
    version: str = "1.0"

class EventBus:
    def __init__(self, redis_client: redis.Redis, stream_name: str = "events"):
        self.redis_client = redis_client
        self.stream_name = stream_name
        self.handlers: Dict[str, List[Callable]] = {}

    def subscribe(self, event_type: str, handler: Callable):
        """订阅事件"""
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        self.handlers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: Callable):
        """取消订阅"""
        if event_type in self.handlers:
            self.handlers[event_type].remove(handler)

    async def publish(self, event: Event):
        """发布事件"""
        event_data = {
            "type": event.type,
            "data": event.data,
            "timestamp": event.timestamp.isoformat(),
            "source": event.source,
            "version": event.version
        }

        await self.redis_client.xadd(
            self.stream_name,
            event_data,
            maxlen=10000  # 限制流大小
        )

    async def start_consuming(self, consumer_group: str, consumer_name: str):
        """开始消费事件"""
        while True:
            try:
                # 读取事件
                messages = await self.redis_client.xreadgroup(
                    consumer_group,
                    consumer_name,
                    {self.stream_name: '>'},
                    count=10,
                    block=1000
                )

                for stream, message_list in messages:
                    for message_id, fields in messages:
                        await self._handle_event(fields)

            except Exception as e:
                print(f"Error consuming events: {e}")
                await asyncio.sleep(1)

    async def _handle_event(self, event_data: Dict[str, Any]):
        """处理事件"""
        event_type = event_data.get("type")
        if event_type in self.handlers:
            for handler in self.handlers[event_type]:
                try:
                    await handler(event_data)
                except Exception as e:
                    print(f"Error handling event {event_type}: {e}")

# 全局事件总线实例
event_bus = EventBus(redis_client=redis.Redis())
```

### 消息队列组件
```python
# core/messaging/message_queue.py
from celery import Celery
from typing import Dict, Any, Optional
import json

class MessageQueue:
    def __init__(self, celery_app: Celery):
        self.celery_app = celery_app

    def send_task(
        self,
        task_name: str,
        args: tuple = (),
        kwargs: Dict[str, Any] = None,
        queue: Optional[str] = None,
        priority: int = 5
    ):
        """发送任务"""
        kwargs = kwargs or {}

        return self.celery_app.send_task(
            task_name,
            args=args,
            kwargs=kwargs,
            queue=queue,
            priority=priority
        )

    def send_delayed_task(
        self,
        task_name: str,
        countdown: int,
        args: tuple = (),
        kwargs: Dict[str, Any] = None
    ):
        """发送延迟任务"""
        kwargs = kwargs or {}

        return self.celery_app.send_task(
            task_name,
            args=args,
            kwargs=kwargs,
            countdown=countdown
        )

    def send_periodic_task(
        self,
        task_name: str,
        schedule: str,
        args: tuple = (),
        kwargs: Dict[str, Any] = None
    ):
        """发送周期性任务"""
        kwargs = kwargs or {}

        return self.celery_app.send_task(
            task_name,
            args=args,
            kwargs=kwargs,
        )

# Celery配置
celery_app = Celery(
    "ai_execution_platform",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
    include=[
        "shared_components.messaging.tasks"
    ]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30分钟
    task_soft_time_limit=25 * 60,  # 25分钟
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
)

# 消息队列实例
message_queue = MessageQueue(celery_app)
```

### 重试处理组件
```python
# core/messaging/retry_handler.py
import asyncio
import time
import random
from typing import Callable, Any, Optional
from functools import wraps
import logging

logger = logging.getLogger(__name__)

class RetryHandler:
    def __init__(self, max_retries: int = 3, backoff_factor: int = 2):
        self.max_retries = max_retries
        self.backoff_factor = backoff_factor

    def retry(
        self,
        exceptions: tuple = (Exception,),
        max_retries: Optional[int] = None,
        backoff_factor: Optional[int] = None,
        jitter: bool = True
    ):
        """重试装饰器"""
        def decorator(func):
            @wraps(func)
            async def wrapper(*args, **kwargs):
                max_retry_count = max_retries or self.max_retries
                backoff = backoff_factor or self.backoff_factor

                last_exception = None

                for attempt in range(max_retry_count + 1):
                    try:
                        return await func(*args, **kwargs)
                    except exceptions as e:
                        last_exception = e

                        if attempt == max_retry_count:
                            logger.error(f"Failed after {max_retry_count} retries: {e}")
                            raise

                        # 计算退避时间
                        delay = backoff ** attempt
                        if jitter:
                            delay = delay * (0.5 + random.random() * 0.5)

                        logger.warning(
                            f"Attempt {attempt + 1} failed for {func.__name__}: {e}. "
                            f"Retrying in {delay:.2f} seconds..."
                        )

                        await asyncio.sleep(delay)

                raise last_exception

            return wrapper
        return decorator

    async def retry_with_callback(
        self,
        func: Callable,
        callback: Callable[[Exception, int], Any],
        *args,
        **kwargs
    ):
        """带回调的重试方法"""
        for attempt in range(self.max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                if attempt == self.max_retries:
                    raise

                # 调用回调
                try:
                    await callback(e, attempt)
                except Exception as callback_error:
                    logger.error(f"Callback failed: {callback_error}")

                delay = self.backoff_factor ** attempt
                await asyncio.sleep(delay)

# 全局重试处理器
retry_handler = RetryHandler(max_retries=3, backoff_factor=2)
```

## 📊 监控组件 (core/monitoring/)

### 指标收集组件
```python
# core/monitoring/metrics_collector.py
from prometheus_client import Counter, Histogram, Gauge, Collector, REGISTRY
from typing import Dict, Any
import time

class MetricsCollector:
    def __init__(self):
        self.counters = {}
        self.histograms = {}
        self.gaugges = {}

    def counter(self, name: str, description: str, labels: list = None):
        """创建计数器"""
        if name not in self.counters:
            self.counters[name] = Counter(
                name, description, labelnames=labels or []
            )
            REGISTRY.register(self.counters[name])
        return self.counters[name]

    def histogram(self, name: str, description: str, labels: list = None, buckets=None):
        """创建直方图"""
        if name not in self.histograms:
            self.histograms[name] = Histogram(
                name, description, labelnames=labels or [], buckets=buckets
            )
            REGISTRY.register(self.histograms[name])
        return self.histograms[name]

    def gauge(self, name: str, description: str, labels: list = None):
        """创建仪表盘"""
        if name not in self.gaugges:
            self.gaugges[name] = Gauge(name, description, labelnames=labels or [])
            REGISTRY.register(self.gaugges[name])
        return self.gaugges[name]

    def increment_counter(self, name: str, value: int = 1, labels: Dict[str, str] = None):
        """递增计数器"""
        if name in self.counters:
            if labels:
                self.counters[name].labels(**labels).inc(value)
            else:
                self.counters[name].inc(value)

    def observe_histogram(self, name: str, value: float, labels: Dict[str, str] = None):
        """观察直方图"""
        if name in self.histograms:
            if labels:
                self.histograms[name].labels(**labels).observe(value)
            else:
                self.histograms[name].observe(value)

    def set_gauge(self, name: str, value: float, labels: Dict[str, str] = None):
        """设置仪表盘"""
        if name in self.gaugges:
            if labels:
                self.gaugges[name].labels(**labels).set(value)
            else:
                self.gaugges[name].set(value)

# 全局指标收集器实例
metrics = MetricsCollector()

# 预定义指标
metrics.counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status_code"]
)

metrics.histogram(
    "http_request_duration_seconds",
    "HTTP request duration",
    ["method", "endpoint"],
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0]
)

metrics.gauge(
    "active_connections",
    "Number of active connections",
    ["connection_type"]
)
```

### 性能监控组件
```python
# core/monitoring/performance_monitor.py
import time
import asyncio
from functools import wraps
from typing import Callable, Any
import psutil
from .metrics_collector import metrics

class PerformanceMonitor:
    def __init__(self):
        self.active_requests = 0

    def track_performance(self, operation_name: str):
        """性能跟踪装饰器"""
        def decorator(func: Callable) -> Callable:
            @wraps(func)
            async def wrapper(*args, **kwargs):
                start_time = time.time()
                self.active_requests += 1

                try:
                    # 更新活跃请求指标
                    metrics.set_gauge("active_requests", self.active_requests, {"operation": operation_name})

                    # 执行函数
                    result = await func(*args, **kwargs)

                    # 记录成功指标
                    duration = time.time() - start_time
                    metrics.increment_counter("operation_total", 1, {"operation": operation_name, "status": "success"})
                    metrics.observe_histogram("operation_duration_seconds", duration, {"operation": operation_name})

                    return result

                except Exception as e:
                    # 记录失败指标
                    duration = time.time() - start_time
                    metrics.increment_counter("operation_total", 1, {"operation": operation_name, "status": "error"})
                    metrics.observe_histogram("operation_duration_seconds", duration, {"operation": operation_name})
                    raise

                finally:
                    self.active_requests -= 1
                    metrics.set_gauge("active_requests", self.active_requests, {"operation": operation_name})

            return wrapper
        return decorator

    async def collect_system_metrics(self):
        """收集系统指标"""
        # CPU使用率
        cpu_percent = psutil.cpu_percent()
        metrics.set_gauge("system_cpu_percent", cpu_percent)

        # 内存使用率
        memory = psutil.virtual_memory()
        metrics.set_gauge("system_memory_percent", memory.percent)
        metrics.set_gauge("system_memory_used_bytes", memory.used)

        # 磁盘使用率
        disk = psutil.disk_usage('/')
        metrics.set_gauge("system_disk_percent", (disk.used / disk.total) * 100)
        metrics.set_gauge("system_disk_used_bytes", disk.used)

        # 网络IO
        network = psutil.net_io_counters()
        metrics.set_gauge("system_network_bytes_sent", network.bytes_sent)
        metrics.set_gauge("system_network_bytes_recv", network.bytes_recv)

# 全局性能监控实例
performance_monitor = PerformanceMonitor()
```

## 🔧 工具组件 (core/utils/)

### 数据验证组件
```python
# core/utils/validators.py
from typing import Any, Dict, List, Optional
import re
import email.utils
from datetime import datetime
from pydantic import BaseModel, EmailStr, validator

class BaseValidator(BaseModel):
    """基础验证器"""

    @validator('*', pre=True)
    def strip_strings(cls, v):
        """去除字符串前后空格"""
        if isinstance(v, str):
            return v.strip()
        return v

class EmailValidator(BaseValidator):
    """邮箱验证器"""
    email: EmailStr

    @validator('email')
    def validate_email(cls, v):
        """验证邮箱格式"""
        if not email.utils.parseaddr(v)[1]:
            raise ValueError('Invalid email format')
        return v.lower()

class PhoneValidator(BaseValidator):
    """手机号验证器"""
    phone: str

    @validator('phone')
    def validate_phone(cls, v):
        """验证手机号格式"""
        # 中国大陆手机号格式
        pattern = r'^1[3-9]\d{9}$'
        if not re.match(pattern, v.replace('-', '').replace(' ', '')):
            raise ValueError('Invalid phone number format')
        return v

class PasswordValidator(BaseValidator):
    """密码验证器"""
    password: str

    @validator('password')
    def validate_password(cls, v):
        """验证密码强度"""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')

        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')

        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')

        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')

        return v

class CodeValidator(BaseValidator):
    """编码验证器"""
    code: str

    @validator('code')
    def validate_code(cls, v):
        """验证编码格式"""
        # 只允许字母、数字、下划线和连字符
        pattern = r'^[a-zA-Z0-9_-]+$'
        if not re.match(pattern, v):
            raise ValueError('Code can only contain letters, numbers, underscores and hyphens')

        if len(v) > 64:
            raise ValueError('Code length cannot exceed 64 characters')

        return v.upper()

class DateTimeValidator(BaseValidator):
    """日期时间验证器"""
    datetime_str: str

    @validator('datetime_str')
    def validate_datetime(cls, v):
        """验证日期时间格式"""
        try:
            datetime.fromisoformat(v)
        except ValueError:
            raise ValueError('Invalid datetime format. Use ISO format (YYYY-MM-DDTHH:MM:SS)')
        return v
```

### 序列化组件
```python
# core/utils/serializers.py
from typing import Any, Dict, List, Optional
from datetime import datetime
import json
from pydantic import BaseModel

class BaseSerializer(BaseModel):
    """基础序列化器"""

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return self.dict()

    def to_json(self) -> str:
        """转换为JSON字符串"""
        return self.json()

class PaginatedResponse(BaseModel):
    """分页响应序列化器"""
    items: List[Any]
    total: int
    page: int
    size: int
    pages: int

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }

class APIResponse(BaseModel):
    """API响应序列化器"""
    success: bool = True
    code: int = 200
    message: str = "success"
    data: Optional[Any] = None
    timestamp: datetime
    request_id: Optional[str] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }

class ErrorResponse(BaseModel):
    """错误响应序列化器"""
    success: bool = False
    code: int
    message: str
    errors: Optional[List[str]] = None
    timestamp: datetime
    request_id: Optional[str] = None

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }

# 序列化器工具函数
def serialize_datetime(dt: datetime) -> str:
    """序列化日期时间"""
    return dt.isoformat()

def deserialize_datetime(dt_str: str) -> datetime:
    """反序列化日期时间"""
    return datetime.fromisoformat(dt_str)

def safe_serialize(obj: Any) -> str:
    """安全序列化对象"""
    try:
        return json.dumps(obj, default=str)
    except Exception:
        return "{}"
```

### 异常处理组件
```python
# core/utils/exceptions.py
from typing import Optional, Any, Dict
import logging
import traceback

logger = logging.getLogger(__name__)

class BaseException(Exception):
    """基础异常类"""

    def __init__(self, message: str, error_code: str = None, details: Dict[str, Any] = None):
        self.message = message
        self.error_code = error_code or self.__class__.__name__
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "error": self.error_code,
            "message": self.message,
            "details": self.details
        }

class ValidationError(BaseException):
    """验证异常"""
    pass

class AuthenticationError(BaseException):
    """认证异常"""
    pass

class AuthorizationError(BaseException):
    """授权异常"""
    pass

class NotFoundError(BaseException):
    """资源未找到异常"""
    pass

class ConflictError(BaseException):
    """冲突异常"""
    pass

class BusinessError(BaseException):
    """业务逻辑异常"""
    pass

class SystemError(BaseException):
    """系统错误"""
    pass

class ExternalServiceError(BaseException):
    """外部服务异常"""

    def __init__(self, message: str, service_name: str, status_code: int = None):
        super().__init__(message)
        self.service_name = service_name
        self.status_code = status_code
        self.details.update({
            "service_name": service_name,
            "status_code": status_code
        })

# 异常处理装饰器
def handle_exceptions(func):
    """异常处理装饰器"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except BaseException as e:
            logger.error(f"Business exception in {func.__name__}: {e.to_dict()}")
            raise
        except Exception as e:
            logger.error(f"System exception in {func.__name__}: {str(e)}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            raise SystemError("An unexpected error occurred")

    return wrapper
```

## 📚 组件使用指南

### 基础使用示例
```python
# 使用认证组件
from shared_components.core.auth import jwt_provider, rbac_middleware

# 创建JWT令牌
access_token = await jwt_provider.create_access_token(
    {"user_id": 123, "username": "test"}
)

# 使用权限检查
@rbac_middleware.require_permission("tasks", "write", "project")
async def create_task(request: Request):
    pass

# 使用数据库组件
from shared_components.core.database import BaseRepository, BaseModel

class UserRepository(BaseRepository[UserModel]):
    pass

# 使用消息组件
from shared_components.core.messaging import event_bus, message_queue

# 发布事件
event = Event(
    type="task_created",
    data={"task_id": 123, "title": "Test Task"},
    source="task_service"
)
await event_bus.publish(event)

# 发送任务
message_queue.send_task("tasks.process_task", args=(123,))

# 使用监控组件
from shared_components.core.monitoring import metrics, performance_monitor

# 记录指标
metrics.increment_counter("task_created", 1, {"type": "feature_request"})

# 性能跟踪
@performance_monitor.track_performance("create_task")
async def create_task():
    pass
```

这个共享组件库架构提供了完整的可复用组件，涵盖了认证、数据库、消息传递、监控和工具等各个方面，为整个AI执行平台提供了统一的技术基础和开发规范。