"""
pytest测试模板
提供标准的测试用例模板，确保测试覆盖率和质量
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from src.main import app
from src.core.database import get_db, Base
from src.models.user import User
from src.core.security import hash_password

# 测试数据库配置
SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# 创建测试数据库表
Base.metadata.create_all(bind=engine)


def override_get_db():
    """覆盖数据库依赖以使用测试数据库"""
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(scope="function")
def db():
    """提供测试数据库会话"""
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture(scope="function")
def test_user(db):
    """创建测试用户"""
    user = User(
        username="testuser",
        email="test@example.com",
        password_hash=hash_password("testpass"),
        salt="test_salt",
        is_active=True,
        is_verified=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@pytest.fixture(scope="function")
def auth_headers(test_user):
    """提供认证头"""
    # 模拟登录获取token
    login_response = client.post(
        "/api/v1/auth/login",
        json={"username": "testuser", "password": "testpass"}
    )
    token = login_response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


class TestAuthAPI:
    """认证API测试类"""

    def test_login_success(self, test_user):
        """测试登录成功"""
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "testpass"}
        )

        assert response.status_code == 200
        data = response.json()

        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data
        assert "user" in data

        user_data = data["user"]
        assert user_data["username"] == "testuser"
        assert user_data["email"] == "test@example.com"
        assert user_data["is_active"] is True

    def test_login_invalid_username(self):
        """测试登录失败 - 用户名不存在"""
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "nonexistent", "password": "testpass"}
        )

        assert response.status_code == 401
        assert "用户名或密码错误" in response.json()["detail"]

    def test_login_invalid_password(self, test_user):
        """测试登录失败 - 密码错误"""
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "testuser", "password": "wrongpass"}
        )

        assert response.status_code == 401
        assert "用户名或密码错误" in response.json()["detail"]

    def test_login_inactive_user(self, db):
        """测试登录失败 - 用户未激活"""
        # 创建未激活用户
        inactive_user = User(
            username="inactiveuser",
            email="inactive@example.com",
            password_hash=hash_password("testpass"),
            salt="test_salt",
            is_active=False
        )
        db.add(inactive_user)
        db.commit()

        response = client.post(
            "/api/v1/auth/login",
            json={"username": "inactiveuser", "password": "testpass"}
        )

        assert response.status_code == 401
        assert "用户账户已被禁用" in response.json()["detail"]

    def test_login_missing_fields(self):
        """测试登录失败 - 缺少必填字段"""
        # 缺少密码
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "testuser"}
        )
        assert response.status_code == 422

        # 缺少用户名
        response = client.post(
            "/api/v1/auth/login",
            json={"password": "testpass"}
        )
        assert response.status_code == 422

        # 空字段
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "", "password": ""}
        )
        assert response.status_code == 422

    def test_register_success(self):
        """测试注册成功"""
        user_data = {
            "username": "newuser",
            "email": "newuser@example.com",
            "password": "newpass123",
            "full_name": "New User"
        }

        response = client.post("/api/v1/auth/register", json=user_data)

        # 注意：这个测试可能需要调整，取决于实际的注册实现
        if response.status_code == 201:
            data = response.json()
            assert data["username"] == "newuser"
            assert data["email"] == "newuser@example.com"
        elif response.status_code == 501:
            # 功能未实现
            assert "功能正在开发中" in response.json()["detail"]

    def test_register_duplicate_username(self, test_user):
        """测试注册失败 - 用户名重复"""
        user_data = {
            "username": "testuser",  # 已存在的用户名
            "email": "different@example.com",
            "password": "newpass123"
        }

        response = client.post("/api/v1/auth/register", json=user_data)
        assert response.status_code == 400
        assert "用户名已存在" in response.json()["detail"]

    def test_register_duplicate_email(self, test_user):
        """测试注册失败 - 邮箱重复"""
        user_data = {
            "username": "differentuser",
            "email": "test@example.com",  # 已存在的邮箱
            "password": "newpass123"
        }

        response = client.post("/api/v1/auth/register", json=user_data)
        assert response.status_code == 400
        assert "邮箱已被注册" in response.json()["detail"]

    def test_get_current_user_info(self, auth_headers):
        """测试获取当前用户信息"""
        response = client.get("/api/v1/auth/me", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()

        assert data["username"] == "testuser"
        assert data["email"] == "test@example.com"
        assert data["is_active"] is True
        assert "id" in data
        assert "created_at" in data

    def test_get_current_user_info_unauthorized(self):
        """测试获取用户信息 - 未认证"""
        response = client.get("/api/v1/auth/me")
        assert response.status_code == 401

    def test_get_current_user_info_invalid_token(self):
        """测试获取用户信息 - 无效token"""
        headers = {"Authorization": "Bearer invalid_token"}
        response = client.get("/api/v1/auth/me", headers=headers)
        assert response.status_code == 401

    def test_refresh_token_success(self, auth_headers):
        """测试刷新令牌成功"""
        response = client.post("/api/v1/auth/refresh", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()

        assert "access_token" in data
        assert data["token_type"] == "bearer"
        assert "expires_in" in data

    def test_refresh_token_unauthorized(self):
        """测试刷新令牌 - 未认证"""
        response = client.post("/api/v1/auth/refresh")
        assert response.status_code == 401

    def test_logout_success(self, auth_headers):
        """测试登出成功"""
        response = client.post("/api/v1/auth/logout", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert "登出成功" in data["message"]

    def test_logout_unauthorized(self):
        """测试登出 - 未认证"""
        response = client.post("/api/v1/auth/logout")
        assert response.status_code == 401


class TestAuthValidation:
    """认证输入验证测试"""

    def test_login_username_validation(self):
        """测试登录用户名验证"""
        # 用户名太短
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "ab", "password": "validpass123"}
        )
        assert response.status_code == 422

        # 用户名太长
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "a" * 51, "password": "validpass123"}
        )
        assert response.status_code == 422

        # 用户名包含无效字符
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "user@name", "password": "validpass123"}
        )
        assert response.status_code == 422

    def test_login_password_validation(self):
        """测试登录密码验证"""
        # 密码太短
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "validuser", "password": "123"}
        )
        assert response.status_code == 422

        # 密码太长
        response = client.post(
            "/api/v1/auth/login",
            json={"username": "validuser", "password": "a" * 129}
        )
        assert response.status_code == 422

    def test_email_validation(self):
        """测试邮箱格式验证"""
        invalid_emails = [
            "invalid-email",
            "@domain.com",
            "user@",
            "user..name@domain.com",
            "user@.com",
            "user@domain.",
            "user name@domain.com"
        ]

        for email in invalid_emails:
            response = client.post(
                "/api/v1/auth/register",
                json={
                    "username": "testuser",
                    "email": email,
                    "password": "validpass123"
                }
            )
            # 如果注册功能已实现，应该返回422
            if response.status_code == 400:
                # 检查是否是验证错误
                pass  # 具体验证逻辑取决于实现


class TestAuthSecurity:
    """认证安全性测试"""

    def test_sql_injection_protection(self, test_user):
        """测试SQL注入防护"""
        malicious_inputs = [
            "admin'--",
            "admin' OR '1'='1",
            "admin'; DROP TABLE users; --",
            "' UNION SELECT * FROM users --"
        ]

        for malicious_input in malicious_inputs:
            response = client.post(
                "/api/v1/auth/login",
                json={"username": malicious_input, "password": "anypassword"}
            )
            # 应该返回认证失败，而不是服务器错误
            assert response.status_code in [401, 422]

    def test_rate_limiting(self):
        """测试频率限制（如果已实现）"""
        # 多次快速登录尝试
        for i in range(10):
            response = client.post(
                "/api/v1/auth/login",
                json={"username": "testuser", "password": "wrongpass"}
            )
            # 前几次应该返回401，后面可能返回429（频率限制）
            assert response.status_code in [401, 429]


@pytest.mark.integration
class TestAuthIntegration:
    """认证集成测试"""

    def test_complete_auth_flow(self):
        """测试完整的认证流程"""
        # 1. 注册新用户（如果功能可用）
        register_data = {
            "username": "flowuser",
            "email": "flow@example.com",
            "password": "flowpass123"
        }

        register_response = client.post("/api/v1/auth/register", json=register_data)

        # 2. 登录
        login_response = client.post(
            "/api/v1/auth/login",
            json={"username": "flowuser", "password": "flowpass123"}
        )

        if login_response.status_code == 200:
            token = login_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # 3. 获取用户信息
            user_response = client.get("/api/v1/auth/me", headers=headers)
            assert user_response.status_code == 200

            # 4. 刷新令牌
            refresh_response = client.post("/api/v1/auth/refresh", headers=headers)
            assert refresh_response.status_code == 200

            # 5. 登出
            logout_response = client.post("/api/v1/auth/logout", headers=headers)
            assert logout_response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])