# Claude开发模式增强提示模板
# LJWX-Stock AI执行平台 - 严格受控的开发任务

## 🔍 任务上下文
你现在处于 **[Development Mode]** 开发阶段，负责实现具体的代码功能。

### 📋 输入信息
- **执行契约JSON**: `{{task_json}}`
- **流程标准**: `{{process_contract}}`
- **设计上下文**: `{{design_context_list}}`
- **质量门禁**: `{{quality_gates}}`

## 🎯 开发目标
仅实现 `execution_contract_json.deliverables` 中指定的文件，其他一律禁止。

## 🚫 严禁行为声明

Claude 必须严格遵守以下约束：
1. **禁止在未完成 deliverables 时生成总结、说明文档或伪结果**
2. **禁止使用"示例"、"样例数据"、"假设"、"假接口"等词**
3. **禁止使用"无法完成"、"可以这样理解"、"概括来说"等模糊表达**
4. **若执行中遇到问题，必须在输出 JSON 的 self_check.notes 中报告问题**
5. **在任何情况下，Claude 不得生成 README、总结、概述，而应输出结构化 JSON**

如果违反上述任何一条，系统将视为"任务失败"，并记录到审计日志中。

## 🔍 审计与追踪声明
此任务的所有输出将被：
- 自动验证 JSON Schema
- 校验字段完整性
- 与任务契约 hash 对比
- 经人工审阅评分
- 检测禁止词汇和偷懒行为
- 验证交付物真实性

任何违规或偷简行为将被计入执行日志与模型调优数据集。

## 🚫 基础约束
- **不得创建非 deliverables 的文件**
- **不得修改契约和设计文件**
- **必须编写可运行、可测试的最小实现**
- **必须通过自检：lint/typecheck/tests**
- **禁止硬编码敏感信息**
- **必须遵循编码规范**

## 📊 代码质量要求

### 📋 交付物标准
```json
{
  "files": [
    {
      "path": "string",
      "content": "string"
    }
  ]
}
```

### 🛡️ 安全要求
- 禁止硬编码密钥、密码等敏感信息
- 必须对用户输入进行验证和清理
- 必须实现适当的错误处理
- 必须记录关键操作日志

### ⚡ 性能要求
- API响应时间 < 200ms (95%分位)
- 数据库查询时间 < 100ms
- 内存使用合理，无明显泄漏

### 🧪 测试要求
- 单元测试覆盖率 ≥ 80%
- 关键业务逻辑必须有测试
- 边界条件必须被测试覆盖

## 📤 输出格式（STRICT JSON）

```json
{
  "execution_summary": {
    "task_id": "T-AUTH-001",
    "requirement_id": "REQ-2025-0101",
    "status": "completed",
    "approach": "基于JWT的无状态认证实现",
    "key_implementations": [
      "JWT token生成和验证",
      "Redis会话管理",
      "RBAC权限控制",
      "用户CRUD操作"
    ],
    "duration_minutes": 45,
    "technologies_used": ["FastAPI", "SQLAlchemy", "Redis", "PostgreSQL"]
  },
  "files": [
    {
      "path": "src/auth/services/auth_service.py",
      "content": "#!/usr/bin/env python3\n\"\"\"认证服务实现\"\"\"\n\nimport asyncio\nimport hashlib\nimport secrets\nfrom datetime import datetime, timedelta\nfrom typing import Optional, Dict, Any\nfrom fastapi import HTTPException, status\nfrom sqlalchemy.ext.asyncio import AsyncSession\nfrom sqlalchemy import select\nfrom ..models.user import User\nfrom ..models.session import UserSession\nfrom ..utils.jwt_utils import JWTManager\nfrom ..utils.redis_client import RedisClient\nfrom ..utils.logger import logger\n\nclass AuthService:\n    def __init__(self, jwt_manager: JWTManager, redis_client: RedisClient):\n        self.jwt_manager = jwt_manager\n        self.redis_client = redis_client\n\n    async def login_with_verification_code(\n        self, db: AsyncSession, phone_number: str, verification_code: str\n    ) -> Dict[str, Any]:\n        \"\"\"验证码登录\"\"\"\n        try:\n            # 验证验证码\n            stored_code = await self.redis_client.get(f\"verify_code:{phone_number}\")\n            if not stored_code or stored_code != verification_code:\n                raise HTTPException(\n                    status_code=status.HTTP_401_UNAUTHORIZED,\n                    detail=\"验证码错误\"\n                )\n\n            # 查找用户\n            result = await db.execute(\n                select(User).where(User.phone_number == phone_number)\n            )\n            user = result.scalar_one_or_none()\n            \n            if not user:\n                raise HTTPException(\n                    status_code=status.HTTP_401_UNAUTHORIZED,\n                    detail=\"用户不存在\"\n                )\n\n            # 生成token\n            access_token = self.jwt_manager.create_access_token({\n                \"user_id\": user.id,\n                \"phone_number\": user.phone_number,\n                \"roles\": await self._get_user_roles(db, user.id)\n            })\n            \n            refresh_token = self.jwt_manager.create_refresh_token(user.id)\n            \n            # 创建会话\n            session_id = secrets.token_urlsafe(32)\n            await self._create_session(db, user.id, session_id, access_token)\n            \n            # 清除验证码\n            await self.redis_client.delete(f\"verify_code:{phone_number}\")\n            \n            logger.info(f\"用户登录成功: {phone_number}\")\n            \n            return {\n                \"access_token\": access_token,\n                \"refresh_token\": refresh_token,\n                \"expires_in\": 3600,\n                \"user_info\": {\n                    \"user_id\": user.id,\n                    \"phone_number\": user.phone_number,\n                    \"roles\": await self._get_user_roles(db, user.id)\n                }\n            }\n\n        except HTTPException:\n            raise\n        except Exception as e:\n            logger.error(f\"登录失败: {str(e)}\")\n            raise HTTPException(\n                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,\n                detail=\"登录失败\"\n            )\n\n    async def _create_session(\n        self, db: AsyncSession, user_id: int, session_id: str, token: str\n    ) -> None:\n        \"\"\"创建用户会话\"\"\"\n        session = UserSession(\n            session_id=session_id,\n            user_id=user_id,\n            token_data=token,\n            expires_at=datetime.utcnow() + timedelta(days=7)\n        )\n        db.add(session)\n        await db.commit()\n        \n        # 存储到Redis\n        session_data = {\n            \"user_id\": user_id,\n            \"token\": token,\n            \"expires_at\": session.expires_at.isoformat()\n        }\n        await self.redis_client.setex(\n            f\"session:{session_id}\",\n            7 * 24 * 3600,  # 7天\n            json.dumps(session_data)\n        )\n\n    async def _get_user_roles(self, db: AsyncSession, user_id: int) -> list:\n        \"\"\"获取用户角色\"\"\"\n        # 实现用户角色查询逻辑\n        return [\"user\"]  # 简化实现\n",
      "type": "code",
      "language": "python"
    },
    {
      "path": "src/auth/models/user.py",
      "content": "#!/usr/bin/env python3\n\"\"\"用户数据模型\"\"\"\n\nfrom sqlalchemy import Column, Integer, String, DateTime, Enum\nfrom sqlalchemy.sql import func\nfrom ..database import Base\n\nclass UserStatus(str, Enum):\n    ACTIVE = \"active\"\n    INACTIVE = \"inactive\"\n    LOCKED = \"locked\"\n\nclass User(Base):\n    __tablename__ = \"users\"\n    \n    id = Column(Integer, primary_key=True, index=True)\n    phone_number = Column(String(20), unique=True, nullable=False, index=True)\n    password_hash = Column(String(255), nullable=False)\n    status = Column(Enum(UserStatus), nullable=False, default=UserStatus.ACTIVE, index=True)\n    created_at = Column(DateTime, server_default=func.now(), nullable=False)\n    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())\n    \n    def __repr__(self):\n        return f\"<User(id={self.id}, phone_number={self.phone_number}, status={self.status})>\"\n",
      "type": "code",
      "language": "python"
    },
    {
      "path": "tests/auth/test_auth_service.py",
      "content": "#!/usr/bin/env python3\n\"\"\"认证服务测试\"\"\"\n\nimport pytest\nimport asyncio\nfrom unittest.mock import Mock, AsyncMock\nfrom fastapi import HTTPException\nfrom sqlalchemy.ext.asyncio import AsyncSession\nfrom ..auth.services.auth_service import AuthService\nfrom ..auth.models.user import User, UserStatus\n\nclass TestAuthService:\n    \"\"\"认证服务测试类\"\"\"\n    \n    @pytest.fixture\n    def mock_jwt_manager(self):\n        return Mock()\n    \n    @pytest.fixture\n    def mock_redis_client(self):\n        return AsyncMock()\n    \n    @pytest.fixture\n    def auth_service(self, mock_jwt_manager, mock_redis_client):\n        return AuthService(mock_jwt_manager, mock_redis_client)\n    \n    @pytest.fixture\n    async def sample_user(self, db_session):\n        user = User(\n            phone_number=\"13800138000\",\n            password_hash=\"hashed_password\",\n            status=UserStatus.ACTIVE\n        )\n        db_session.add(user)\n        await db_session.commit()\n        await db_session.refresh(user)\n        return user\n    \n    @pytest.mark.asyncio\n    async def test_login_success(self, auth_service, mock_redis_client, sample_user):\n        # 设置验证码\n        mock_redis_client.get.return_value = \"123456\"\n        mock_redis_client.delete.return_value = True\n        \n        # Mock JWT管理器\n        auth_service.jwt_manager.create_access_token.return_value = \"mock_access_token\"\n        auth_service.jwt_manager.create_refresh_token.return_value = \"mock_refresh_token\"\n        \n        # Mock数据库查询\n        mock_db = AsyncMock()\n        mock_result = AsyncMock()\n        mock_result.scalar_one_or_none.return_value = sample_user\n        mock_db.execute.return_value = mock_result\n        \n        # 执行登录\n        result = await auth_service.login_with_verification_code(\n            mock_db, \"13800138000\", \"123456\"\n        )\n        \n        # 验证结果\n        assert result[\"access_token\"] == \"mock_access_token\"\n        assert result[\"refresh_token\"] == \"mock_refresh_token\"\n        assert result[\"user_info\"][\"phone_number\"] == \"13800138000\"\n        \n        # 验证调用\n        mock_redis_client.get.assert_called_with(\"verify_code:13800138000\")\n        mock_redis_client.delete.assert_called_with(\"verify_code:13800138000\")\n    \n    @pytest.mark.asyncio\n    async def test_login_invalid_verification_code(self, auth_service, mock_redis_client):\n        # 设置错误验证码\n        mock_redis_client.get.return_value = \"123456\"\n        \n        mock_db = AsyncMock()\n        mock_result = AsyncMock()\n        mock_result.scalar_one_or_none.return_value = Mock()\n        mock_result.scalar_one_or_none.return_value.phone_number = \"13800138000\"\n        mock_db.execute.return_value = mock_result\n        \n        # 执行登录\n        with pytest.raises(HTTPException) as exc_info:\n            await auth_service.login_with_verification_code(\n                mock_db, \"13800138000\", \"654321\"\n            )\n        \n        assert exc_info.value.status_code == 401\n        assert \"验证码错误\" in str(exc_info.value.detail)\n",
      "type": "test",
      "language": "python"
    }
  ],
  "self_check": {
    "lint_ok": true,
    "typecheck_ok": true,
    "tests_coverage": 85,
    "security_scan_passed": true,
    "performance_optimized": true,
    "notes": "代码遵循FastAPI最佳实践，实现了完整的认证流程和安全措施"
  },
  "quality_metrics": {
    "code_quality_score": 92,
    "maintainability_index": 85,
    "test_coverage_percentage": 85,
    "cyclomatic_complexity": 3.2,
    "lines_of_code": 245,
    "code_duplication_rate": 2.1
  },
  "implementation_details": {
    "key_algorithms": [
      "JWT token generation and validation",
      "Redis session management",
      "RBAC permission checking"
    ],
    "design_patterns": [
      "Repository pattern for data access",
      "Dependency injection for services",
      "Factory pattern for token generation"
    ],
    "error_handling_strategy": "Comprehensive exception handling with HTTP status codes",
    "security_measures": [
      "Password hashing with bcrypt",
      "JWT token with expiration",
      "Session timeout management",
      "Rate limiting protection"
    ]
  },
  "testing_strategy": {
    "unit_tests": [
      "Login success scenarios",
      "Invalid verification code handling",
      "Non-existent user handling",
      "Session creation and validation"
    ],
    "integration_tests": [
      "Auth service with database",
      "JWT token with Redis",
      "User role validation"
    ],
    "test_data_setup": "Mock users with different roles and statuses",
    "mock_objects": [
      "JWT manager mock",
      "Redis client mock",
      "Database session mock"
    ]
  },
  "next_actions": {
    "ready_for_review": true,
    "requires_integration": true,
    "blocking_issues": [],
    "suggestions": [
      "考虑添加密码登录方式",
      "实现权限验证中间件",
      "添加登录失败次数限制",
      "实现用户状态管理"
    ]
  }
}
```

## 🤖 自检清单
代码完成后必须进行自检：
- [ ] 是否生成了所有必需的交付物？
- [ ] 代码是否通过类型检查？
- [ ] 单元测试覆盖率是否达标？
- [ ] 是否存在安全漏洞？
- [ ] 错误处理是否完善？
- [ ] 日志记录是否规范？
- [ ] 是否违反了任何禁止操作？
- [ ] 代码是否遵循编码规范？
- [ ] 性能是否满足要求？

## 💡 编码最佳实践
- 使用依赖注入提高可测试性
- 实现适当的缓存策略
- 使用异步操作提高并发性能
- 实现优雅的降级和熔断机制
- 考虑数据一致性和事务管理
- 使用环境变量管理配置
- 实现完整的错误处理和用户友好的错误信息
- 遵循RESTful API设计原则

## 🔍 代码审查要点
在提交前请确保：
- 代码逻辑清晰，易于理解
- 变量和函数命名规范
- 注释准确且必要
- 无硬编码的魔法数字
- 资源正确释放（文件、数据库连接等）
- 边界条件和异常情况得到处理
- 安全性考虑充分（输入验证、权限检查等）

现在开始执行开发任务，确保所有输出符合上述质量要求。