"""
SQLAlchemy模型模板
提供标准的数据库模型定义模板，确保数据层的一致性
"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from src.core.database import Base

class User(Base):
    """
    用户模型
    存储系统用户的基本信息和认证数据
    """
    __tablename__ = "users"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="用户ID")

    # 基本信息
    username = Column(
        String(50),
        unique=True,
        index=True,
        nullable=False,
        comment="用户名"
    )
    email = Column(
        String(100),
        unique=True,
        index=True,
        nullable=False,
        comment="邮箱地址"
    )
    full_name = Column(
        String(100),
        nullable=True,
        comment="全名"
    )

    # 认证信息
    password_hash = Column(
        String(255),
        nullable=False,
        comment="密码哈希值"
    )
    salt = Column(
        String(32),
        nullable=False,
        comment="密码盐值"
    )

    # 状态信息
    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        comment="是否激活"
    )
    is_superuser = Column(
        Boolean,
        default=False,
        nullable=False,
        comment="是否超级用户"
    )
    is_verified = Column(
        Boolean,
        default=False,
        nullable=False,
        comment="邮箱是否已验证"
    )

    # 登录信息
    last_login_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="最后登录时间"
    )
    login_count = Column(
        Integer,
        default=0,
        nullable=False,
        comment="登录次数"
    )

    # 时间戳
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="创建时间"
    )
    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True,
        comment="更新时间"
    )

    # 软删除
    deleted_at = Column(
        DateTime(timezone=True),
        nullable=True,
        comment="删除时间"
    )

    # 关系定义
    # user_roles = relationship("UserRole", back_populates="user")
    # user_sessions = relationship("UserSession", back_populates="user")

    # 索引定义
    __table_args__ = (
        Index('idx_user_email_active', 'email', 'is_active'),
        Index('idx_user_username_active', 'username', 'is_active'),
        Index('idx_user_created_at', 'created_at'),
        {'comment': '用户表'}
    )

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', email='{self.email}')>"

    def to_dict(self):
        """转换为字典格式"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'full_name': self.full_name,
            'is_active': self.is_active,
            'is_verified': self.is_verified,
            'last_login_at': self.last_login_at,
            'login_count': self.login_count,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }

    @property
    def is_deleted(self) -> bool:
        """检查是否已删除"""
        return self.deleted_at is not None


class UserSession(Base):
    """
    用户会话模型
    管理用户登录会话和令牌
    """
    __tablename__ = "user_sessions"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="会话ID")

    # 关联用户
    user_id = Column(
        Integer,
        nullable=False,
        index=True,
        comment="用户ID"
    )

    # 会话信息
    session_token = Column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
        comment="会话令牌"
    )
    refresh_token = Column(
        String(255),
        unique=True,
        index=True,
        nullable=True,
        comment="刷新令牌"
    )

    # 设备信息
    device_id = Column(
        String(100),
        nullable=True,
        comment="设备ID"
    )
    device_type = Column(
        String(50),
        nullable=True,
        comment="设备类型"
    )
    user_agent = Column(
        Text,
        nullable=True,
        comment="用户代理"
    )
    ip_address = Column(
        String(45),
        nullable=True,
        comment="IP地址"
    )

    # 状态信息
    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        comment="是否活跃"
    )
    expires_at = Column(
        DateTime(timezone=True),
        nullable=False,
        comment="过期时间"
    )

    # 时间戳
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="创建时间"
    )
    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True,
        comment="更新时间"
    )
    last_accessed_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="最后访问时间"
    )

    # 关系定义
    # user = relationship("User", back_populates="user_sessions")

    # 索引定义
    __table_args__ = (
        Index('idx_session_user_active', 'user_id', 'is_active'),
        Index('idx_session_token_active', 'session_token', 'is_active'),
        Index('idx_session_expires', 'expires_at'),
        {'comment': '用户会话表'}
    )

    def __repr__(self):
        return f"<UserSession(id={self.id}, user_id={self.user_id}, active={self.is_active})>"

    @property
    def is_expired(self) -> bool:
        """检查会话是否过期"""
        from datetime import datetime, timezone
        return datetime.now(timezone.utc) > self.expires_at

    @property
    def is_valid(self) -> bool:
        """检查会话是否有效"""
        return self.is_active and not self.is_expired


class UserRole(Base):
    """
    用户角色关联模型
    管理用户和角色的多对多关系
    """
    __tablename__ = "user_roles"

    # 主键
    id = Column(Integer, primary_key=True, index=True, comment="关联ID")

    # 关联信息
    user_id = Column(
        Integer,
        nullable=False,
        index=True,
        comment="用户ID"
    )
    role_id = Column(
        Integer,
        nullable=False,
        index=True,
        comment="角色ID"
    )

    # 状态信息
    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
        comment="是否激活"
    )

    # 时间戳
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="创建时间"
    )
    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now(),
        nullable=True,
        comment="更新时间"
    )

    # 关系定义
    # user = relationship("User", back_populates="user_roles")
    # role = relationship("Role", back_populates="role_users")

    # 索引定义
    __table_args__ = (
        Index('idx_user_role_user', 'user_id'),
        Index('idx_user_role_role', 'role_id'),
        Index('idx_user_role_active', 'user_id', 'role_id', 'is_active'),
        {'comment': '用户角色关联表'}
    )

    def __repr__(self):
        return f"<UserRole(user_id={self.user_id}, role_id={self.role_id}, active={self.is_active})>"