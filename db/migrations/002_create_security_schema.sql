-- 安全防护和合规管理系统数据库表结构
-- 版本: 1.0
-- 创建时间: 2025-10-30
-- 描述: 基于REQ-EPIC-SECURITY-001和专业评审的安全系统数据库设计

-- 启用必要的扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- =====================================
-- 审计日志表（不可变记录）
-- =====================================
CREATE TABLE audit_log (
    id BIGSERIAL PRIMARY KEY,

    -- 实体信息
    entity_type VARCHAR(64) NOT NULL,
    entity_id VARCHAR(64) NOT NULL,
    action VARCHAR(64) NOT NULL,

    -- 执行者信息
    actor_id BIGINT NOT NULL,
    actor_type VARCHAR(20) DEFAULT 'user', -- 'user', 'service', 'system'
    actor_name VARCHAR(255) NOT NULL,

    -- 上下文信息
    session_id VARCHAR(255),
    request_id VARCHAR(255),
    ip_address INET,
    user_agent TEXT,

    -- 变更数据
    before_data JSONB,
    after_data JSONB,
    changed_fields TEXT[] DEFAULT '{}',

    -- 安全信息
    risk_level VARCHAR(20) DEFAULT 'low', -- 'low', 'medium', 'high', 'critical'
    classification VARCHAR(20), -- 'public', 'internal', 'confidential', 'restricted'

    -- 完整性保护（哈希链）
    hash_prev CHAR(64), -- 前一条记录的哈希
    hash_curr CHAR(64) NOT NULL, -- 当前记录的哈希

    -- 时间戳
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_audit_entity ON audit_log(entity_type, entity_id, created_at DESC);
CREATE INDEX idx_audit_actor ON audit_log(actor_id, created_at DESC);
CREATE INDEX idx_audit_action ON audit_log(action, created_at DESC);
CREATE INDEX idx_audit_session ON audit_log(session_id, created_at DESC) WHERE session_id IS NOT NULL;
CREATE INDEX idx_audit_ip ON audit_log(ip_address, created_at DESC) WHERE ip_address IS NOT NULL;
CREATE INDEX idx_audit_risk ON audit_log(risk_level, created_at DESC);
CREATE INDEX idx_audit_hash_curr ON audit_log(hash_curr);

-- 唯一约束确保哈希唯一性
CREATE UNIQUE INDEX idx_audit_hash_unique ON audit_log(hash_curr);

-- =====================================
-- 用户表（增强安全字段）
-- =====================================
CREATE TABLE users (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    username VARCHAR(255) UNIQUE NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255),

    -- 认证信息
    password_hash VARCHAR(255), -- Argon2哈希
    salt VARCHAR(255) NOT NULL,

    -- MFA配置
    mfa_enabled BOOLEAN DEFAULT FALSE,
    mfa_secret VARCHAR(255), -- TOTP密钥（加密存储）
    mfa_backup_codes TEXT[], -- 备份码（加密存储）
    webauthn_credentials JSONB DEFAULT '[]', -- WebAuthn凭据

    -- 状态信息
    is_active BOOLEAN DEFAULT TRUE,
    is_locked BOOLEAN DEFAULT FALSE,
    failed_login_attempts INTEGER DEFAULT 0,
    locked_until TIMESTAMPTZ,

    -- 密码策略
    password_changed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    password_expires_at TIMESTAMPTZ,
    last_password_change TIMESTAMPTZ,

    -- 登录信息
    last_login_at TIMESTAMPTZ,
    last_login_ip INET,
    last_login_user_agent TEXT,

    -- 安全设置
    require_password_change BOOLEAN DEFAULT FALSE,
    allowed_ip_ranges INET[], -- IP白名单
    device_trust_enabled BOOLEAN DEFAULT FALSE,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT
);

-- 索引
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_active ON users(is_active) WHERE is_active = TRUE;
CREATE INDEX idx_users_locked ON users(is_locked) WHERE is_locked = TRUE;
CREATE INDEX idx_users_mfa ON users(mfa_enabled);
CREATE INDEX idx_users_last_login ON users(last_login_at DESC);

-- =====================================
-- 角色表（RBAC核心）
-- =====================================
CREATE TABLE roles (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    code VARCHAR(64) UNIQUE NOT NULL,
    name VARCHAR(128) NOT NULL,
    description TEXT,

    -- 权限级别
    level INTEGER NOT NULL DEFAULT 1, -- 1=普通, 5=管理员, 10=超级管理员
    is_system_role BOOLEAN DEFAULT FALSE, -- 系统内置角色

    -- 约束条件
    max_sessions INTEGER DEFAULT 10, -- 最大会话数
    allowed_ip_ranges INET[],
    time_restrictions JSONB, -- 时间限制 {start_hour, end_hour, days}

    -- 状态
    is_active BOOLEAN DEFAULT TRUE,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT
);

-- 插入默认角色
INSERT INTO roles (code, name, description, level, is_system_role) VALUES
('super_admin', '超级管理员', '拥有系统所有权限', 10, TRUE),
('admin', '系统管理员', '拥有大部分管理权限', 7, TRUE),
('security_admin', '安全管理员', '负责安全配置和审计', 6, TRUE),
('auditor', '审计员', '只读权限，负责审计', 5, TRUE),
('developer', '开发者', '开发和部署权限', 4, TRUE),
('operator', '运维人员', '运维操作权限', 3, TRUE),
('user', '普通用户', '基本业务权限', 2, TRUE),
('guest', '访客', '只读权限', 1, TRUE);

-- =====================================
-- 权限表
-- =====================================
CREATE TABLE permissions (
    id BIGSERIAL PRIMARY KEY,

    -- 权限标识
    resource VARCHAR(128) NOT NULL, -- 资源类型，如 'user', 'role', 'system'
    action VARCHAR(64) NOT NULL, -- 操作类型，如 'create', 'read', 'update', 'delete'
    scope VARCHAR(64), -- 权限范围，如 'own', 'department', 'all'

    -- 权限描述
    name VARCHAR(255) NOT NULL,
    description TEXT,

    -- 权限分类
    category VARCHAR(64), -- 'read', 'write', 'admin', 'security'
    risk_level VARCHAR(20) DEFAULT 'low',

    -- 约束条件
    requires_mfa BOOLEAN DEFAULT FALSE,
    requires_approval BOOLEAN DEFAULT FALSE,
    approver_role_id BIGINT REFERENCES roles(id),

    -- 状态
    is_active BOOLEAN DEFAULT TRUE,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 唯一约束
CREATE UNIQUE INDEX idx_permissions_unique ON permissions(resource, action, scope);

-- 插入基础权限
INSERT INTO permissions (resource, action, scope, name, category, risk_level) VALUES
-- 用户权限
('user', 'create', 'own', '创建自己的信息', 'write', 'low'),
('user', 'read', 'own', '查看自己的信息', 'read', 'low'),
('user', 'update', 'own', '更新自己的信息', 'write', 'medium'),
('user', 'delete', 'own', '删除自己的账户', 'write', 'high'),
('user', 'read', 'all', '查看所有用户', 'read', 'medium'),
('user', 'update', 'all', '更新所有用户', 'write', 'high'),
('user', 'delete', 'all', '删除所有用户', 'write', 'critical'),

-- 角色权限
('role', 'read', 'all', '查看所有角色', 'read', 'medium'),
('role', 'create', 'all', '创建角色', 'write', 'high'),
('role', 'update', 'all', '更新角色', 'write', 'high'),
('role', 'delete', 'all', '删除角色', 'write', 'critical'),
('role', 'assign', 'all', '分配角色', 'write', 'high'),

-- 系统权限
('system', 'config', 'all', '系统配置', 'admin', 'high'),
('system', 'audit', 'all', '查看审计日志', 'read', 'medium'),
('system', 'backup', 'all', '系统备份', 'admin', 'high'),
('system', 'restore', 'all', '系统恢复', 'admin', 'critical'),

-- 安全权限
('security', 'mfa_manage', 'all', '管理MFA设置', 'security', 'high'),
('security', 'key_manage', 'all', '管理密钥', 'security', 'critical'),
('security', 'policy_manage', 'all', '管理安全策略', 'security', 'high');

-- =====================================
-- 角色权限关联表
-- =====================================
CREATE TABLE role_permissions (
    role_id BIGINT NOT NULL REFERENCES roles(id) ON DELETE CASCADE,
    permission_id BIGINT NOT NULL REFERENCES permissions(id) ON DELETE CASCADE,

    -- 授权条件
    conditions JSONB DEFAULT '{}', -- 额外的ABAC条件
    granted_by BIGINT REFERENCES users(id),
    granted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ, -- 权限过期时间

    PRIMARY KEY (role_id, permission_id)
);

-- 插入默认角色权限关联
-- 超级管理员拥有所有权限
INSERT INTO role_permissions (role_id, permission_id)
SELECT r.id, p.id FROM roles r, permissions p WHERE r.code = 'super_admin';

-- =====================================
-- 用户角色关联表（支持ABAC）
-- =====================================
CREATE TABLE user_roles (
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role_id BIGINT NOT NULL REFERENCES roles(id) ON DELETE CASCADE,

    -- ABAC范围控制
    scope JSONB DEFAULT '{}', -- 访问范围：{department: "IT", projects: ["proj1", "proj2"]}
    constraints JSONB DEFAULT '{}', -- 约束条件：{ip_ranges: [], time_restrictions: {}}

    -- 授权信息
    assigned_by BIGINT REFERENCES users(id),
    assigned_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ,

    -- 状态
    is_active BOOLEAN DEFAULT TRUE,

    PRIMARY KEY (user_id, role_id)
);

-- 索引
CREATE INDEX idx_user_roles_user ON user_roles(user_id) WHERE is_active = TRUE;
CREATE INDEX idx_user_roles_role ON user_roles(role_id) WHERE is_active = TRUE;
CREATE INDEX idx_user_roles_expires ON user_roles(expires_at) WHERE expires_at IS NOT NULL;

-- =====================================
-- 会话表（JWT令牌管理）
-- =====================================
CREATE TABLE user_sessions (
    id BIGSERIAL PRIMARY KEY,

    -- 会话标识
    session_id VARCHAR(255) UNIQUE NOT NULL,
    user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,

    -- 令牌信息
    access_token_hash VARCHAR(255) NOT NULL, -- JWT访问令牌哈希
    refresh_token_hash VARCHAR(255), -- 刷新令牌哈希
    token_type VARCHAR(20) DEFAULT 'Bearer',

    -- 设备信息
    device_id VARCHAR(255),
    device_fingerprint JSONB, -- 设备指纹
    device_trusted BOOLEAN DEFAULT FALSE,

    -- 网络信息
    ip_address INET NOT NULL,
    user_agent TEXT,
    location_country VARCHAR(2), -- 国家代码
    location_city VARCHAR(100),

    -- 时间信息
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_activity_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,

    -- 状态
    is_active BOOLEAN DEFAULT TRUE,
    revoked_at TIMESTAMPTZ,
    revoked_reason VARCHAR(255),

    -- 安全信息
    mfa_verified BOOLEAN DEFAULT FALSE,
    risk_score DECIMAL(3,2) DEFAULT 0.0, -- 0-1风险评分
    anomalies_detected TEXT[] DEFAULT '{}'
);

-- 索引
CREATE INDEX idx_sessions_user ON user_sessions(user_id, created_at DESC);
CREATE INDEX idx_sessions_active ON user_sessions(is_active, expires_at) WHERE is_active = TRUE;
CREATE INDEX idx_sessions_token ON user_sessions(access_token_hash);
CREATE INDEX idx_sessions_device ON user_sessions(device_fingerprint) WHERE device_fingerprint IS NOT NULL;
CREATE INDEX idx_sessions_ip ON user_sessions(ip_address, created_at DESC);

-- =====================================
-- 密钥引用表（不存储明文）
-- =====================================
CREATE TABLE secret_references (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    name VARCHAR(128) UNIQUE NOT NULL,
    description TEXT,
    category VARCHAR(64), -- 'database', 'api_key', 'certificate', 'encryption'

    -- Vault引用
    vault_path TEXT NOT NULL, -- Vault KV存储路径或Transit密钥名
    vault_version INTEGER DEFAULT 1,

    -- 轮换策略
    rotation_days INTEGER NOT NULL DEFAULT 90,
    auto_rotate BOOLEAN DEFAULT TRUE,
    last_rotated_at TIMESTAMPTZ,
    next_rotation_at TIMESTAMPTZ,

    -- 访问控制
    allowed_roles BIGINT[] DEFAULT '{}', -- 允许访问的角色ID
    allowed_services TEXT[] DEFAULT '{}', -- 允许访问的服务名
    requires_approval BOOLEAN DEFAULT FALSE,

    -- 使用统计
    access_count INTEGER DEFAULT 0,
    last_accessed_at TIMESTAMPTZ,
    last_accessed_by BIGINT REFERENCES users(id),

    -- 状态
    is_active BOOLEAN DEFAULT TRUE,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT REFERENCES users(id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT REFERENCES users(id)
);

-- 索引
CREATE INDEX idx_secret_refs_category ON secret_references(category);
CREATE INDEX idx_secret_refs_rotation ON secret_references(next_rotation_at) WHERE is_active = TRUE;
CREATE INDEX idx_secret_refs_active ON secret_references(is_active) WHERE is_active = TRUE;

-- =====================================
-- 安全事件表
-- =====================================
CREATE TABLE security_events (
    id BIGSERIAL PRIMARY KEY,

    -- 事件基本信息
    event_id UUID DEFAULT uuid_generate_v4() UNIQUE NOT NULL,
    event_type VARCHAR(64) NOT NULL, -- 'login', 'permission_change', 'data_access', 'threat_detected'
    severity VARCHAR(20) NOT NULL, -- 'low', 'medium', 'high', 'critical'
    status VARCHAR(20) DEFAULT 'open', -- 'open', 'investigating', 'resolved', 'closed'

    -- 事件描述
    title VARCHAR(255) NOT NULL,
    description TEXT,

    -- 关联信息
    user_id BIGINT REFERENCES users(id),
    session_id VARCHAR(255) REFERENCES user_sessions(session_id),
    ip_address INET,
    user_agent TEXT,

    -- 事件详情
    event_data JSONB DEFAULT '{}',
    affected_resources TEXT[] DEFAULT '{}',
    mitigation_actions TEXT[] DEFAULT '{}',

    -- 威胁情报
    threat_indicators JSONB DEFAULT '{}', -- 威胁指标
    ioc_list TEXT[] DEFAULT '{}', -- 失陷指标

    -- 响应信息
    detected_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    detected_by VARCHAR(64), -- 'system', 'user', 'external'
    assigned_to BIGINT REFERENCES users(id),

    -- 处理信息
    investigation_started_at TIMESTAMPTZ,
    investigation_completed_at TIMESTAMPTZ,
    resolution_method VARCHAR(255),
    resolution_notes TEXT,
    resolved_at TIMESTAMPTZ,
    resolved_by BIGINT REFERENCES users(id),

    -- 业务影响
    impact_level VARCHAR(20), -- 'none', 'low', 'medium', 'high', 'critical'
    impact_description TEXT,
    affected_users INTEGER DEFAULT 0,
    affected_systems TEXT[] DEFAULT '{}',

    -- 合规信息
    compliance_references TEXT[] DEFAULT '{}', -- 相关合规条款
    report_required BOOLEAN DEFAULT FALSE,
    report_generated BOOLEAN DEFAULT FALSE,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT REFERENCES users(id)
);

-- 索引
CREATE INDEX idx_security_events_type ON security_events(event_type, created_at DESC);
CREATE INDEX idx_security_events_severity ON security_events(severity, status, created_at DESC);
CREATE INDEX idx_security_events_user ON security_events(user_id, created_at DESC) WHERE user_id IS NOT NULL;
CREATE INDEX idx_security_events_ip ON security_events(ip_address, created_at DESC) WHERE ip_address IS NOT NULL;
CREATE INDEX idx_security_events_status ON security_events(status, detected_at DESC);
CREATE INDEX idx_security_events_assigned ON security_events(assigned_to, status) WHERE assigned_to IS NOT NULL;

-- =====================================
-- 系统配置表（安全相关）
-- =====================================
CREATE TABLE security_config (
    id BIGSERIAL PRIMARY KEY,

    -- 配置标识
    key VARCHAR(255) UNIQUE NOT NULL,
    category VARCHAR(64) NOT NULL, -- 'auth', 'password', 'mfa', 'session', 'encryption'

    -- 配置值
    value JSONB NOT NULL,
    value_type VARCHAR(20) DEFAULT 'json', -- 'json', 'string', 'number', 'boolean', 'array'

    -- 配置描述
    name VARCHAR(255) NOT NULL,
    description TEXT,

    -- 约束条件
    is_required BOOLEAN DEFAULT FALSE,
    is_encrypted BOOLEAN DEFAULT FALSE, -- 值是否需要加密存储
    validation_regex VARCHAR(255),
    allowed_values JSONB, -- 允许的值列表

    -- 变更管理
    requires_approval BOOLEAN DEFAULT FALSE,
    approval_role_id BIGINT REFERENCES roles(id),

    -- 状态
    is_active BOOLEAN DEFAULT TRUE,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT REFERENCES users(id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT REFERENCES users(id)
);

-- 插入默认安全配置
INSERT INTO security_config (key, category, name, value, value_type, is_required) VALUES
-- 密码策略
('password.min_length', 'password', '最小密码长度', '12', 'number', TRUE),
('password.require_uppercase', 'password', '需要大写字母', 'true', 'boolean', TRUE),
('password.require_lowercase', 'password', '需要小写字母', 'true', 'boolean', TRUE),
('password.require_numbers', 'password', '需要数字', 'true', 'boolean', TRUE),
('password.require_symbols', 'password', '需要特殊字符', 'true', 'boolean', TRUE),
('password.max_age_days', 'password', '密码有效期天数', '90', 'number', TRUE),
('password.history_count', 'password', '密码历史记录数', '5', 'number', TRUE),

-- MFA配置
('mfa.required', 'mfa', '强制MFA验证', 'true', 'boolean', TRUE),
('mfa.grace_period_days', 'mfa', 'MFA宽限期天数', '7', 'number', FALSE),
('mfa.backup_codes_count', 'mfa', '备份码数量', '10', 'number', TRUE),

-- 会话配置
('session.timeout_minutes', 'session', '会话超时分钟数', '15', 'number', TRUE),
('session.max_sessions_per_user', 'session', '每用户最大会话数', '5', 'number', TRUE),
('session.refresh_token_days', 'session', '刷新令牌有效期天数', '30', 'number', TRUE),

-- 登录限制
('login.max_attempts', 'auth', '最大登录尝试次数', '5', 'number', TRUE),
('login.lockout_minutes', 'auth', '账户锁定分钟数', '15', 'number', TRUE),
('login.require_ip_whitelist', 'auth', '需要IP白名单', 'false', 'boolean', FALSE);

-- =====================================
-- 数据分类表
-- =====================================
CREATE TABLE data_classification (
    id BIGSERIAL PRIMARY KEY,

    -- 分类标识
    code VARCHAR(32) UNIQUE NOT NULL, -- 'PUBLIC', 'INTERNAL', 'CONFIDENTIAL', 'RESTRICTED'
    name VARCHAR(128) NOT NULL,
    description TEXT,

    -- 保护级别
    level INTEGER NOT NULL, -- 1=公开, 2=内部, 3=机密, 4=限制
    color_code VARCHAR(7), -- 十六进制颜色代码

    -- 访问控制
    default_retention_days INTEGER, -- 默认保留天数
    requires_approval BOOLEAN DEFAULT FALSE,
    allowed_access_roles BIGINT[] DEFAULT '{}',

    -- 加密要求
    encryption_required BOOLEAN DEFAULT FALSE,
    encryption_algorithm VARCHAR(64),
    key_rotation_days INTEGER,

    -- 审计要求
    audit_level VARCHAR(20) DEFAULT 'full', -- 'none', 'basic', 'full'
    log_access BOOLEAN DEFAULT TRUE,

    -- 状态
    is_active BOOLEAN DEFAULT TRUE,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT REFERENCES users(id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT REFERENCES users(id)
);

-- 插入默认数据分类
INSERT INTO data_classification (code, name, description, level, color_code, default_retention_days, encryption_required) VALUES
('PUBLIC', '公开数据', '可以公开访问的信息', 1, '#28a745', 365, FALSE),
('INTERNAL', '内部数据', '仅限内部员工访问的信息', 2, '#ffc107', 1095, FALSE),
('CONFIDENTIAL', '机密数据', '包含敏感信息，需要特殊保护', 3, '#fd7e14', 2555, TRUE),
('RESTRICTED', '限制数据', '最高级别的敏感数据，严格访问控制', 4, '#dc3545', -1, TRUE); -- -1表示永久保留

-- =====================================
-- 合规控制表
-- =====================================
CREATE TABLE compliance_controls (
    id BIGSERIAL PRIMARY KEY,

    -- 控制标识
    code VARCHAR(64) UNIQUE NOT NULL, -- 'SOC2.CC6.1', 'ISO27001.A.9.1'
    framework VARCHAR(32) NOT NULL, -- 'SOC2', 'ISO27001', 'GDPR', 'HIPAA'
    category VARCHAR(128) NOT NULL, -- 'Access Control', 'Encryption', 'Audit'

    -- 控制描述
    title VARCHAR(255) NOT NULL,
    description TEXT NOT NULL,
    requirements TEXT[] DEFAULT '{}',

    -- 实现信息
    implementation_status VARCHAR(20) DEFAULT 'not_implemented', -- 'not_implemented', 'in_progress', 'implemented', 'tested'
    implementation_details TEXT,

    -- 技术实现
    technical_controls JSONB DEFAULT '{}', -- 技术控制措施
    procedural_controls JSONB DEFAULT '{}', -- 流程控制措施

    -- 测试信息
    test_frequency VARCHAR(32), -- 'monthly', 'quarterly', 'annually'
    last_tested_at TIMESTAMPTZ,
    test_results JSONB DEFAULT '{}',

    -- 证据管理
    evidence_types TEXT[] DEFAULT '{}', -- 'screenshot', 'config_file', 'log_entry'
    evidence_locations TEXT[] DEFAULT '{}',
    auto_evidence_collection BOOLEAN DEFAULT FALSE,

    -- 责任人
    control_owner BIGINT REFERENCES users(id),
    review_frequency VARCHAR(32) DEFAULT 'quarterly',
    last_reviewed_at TIMESTAMPTZ,

    -- 状态
    is_active BOOLEAN DEFAULT TRUE,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT REFERENCES users(id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT REFERENCES users(id)
);

-- 插入SOC2合规控制示例
INSERT INTO compliance_controls (code, framework, category, title, description, implementation_status) VALUES
('SOC2.CC6.1', 'SOC2', 'Access Control', 'Logical Access Controls', 'Implement logical access controls that address information security', 'implemented'),
('SOC2.CC6.2', 'SOC2', 'Access Control', 'Logical Access Security', 'Implement logical access security software, infrastructure, and architectures', 'implemented'),
('SOC2.CC6.7', 'SOC2', 'Access Control', 'Transmission Encryption', 'Implement logical access security software, infrastructure, and architectures', 'implemented'),
('SOC2.CC6.8', 'SOC2', 'Access Control', 'Encryption at Rest', 'Encrypt data at rest', 'implemented'),
('SOC2.CC7.1', 'SOC2', 'System Boundaries', 'Boundary Protection', 'Use firewalls, intrusion detection systems, and other security tools', 'implemented');

-- =====================================
-- 安全策略表
-- =====================================
CREATE TABLE security_policies (
    id BIGSERIAL PRIMARY KEY,

    -- 策略标识
    name VARCHAR(255) UNIQUE NOT NULL,
    category VARCHAR(64) NOT NULL, -- 'password', 'access', 'encryption', 'network', 'incident_response'

    -- 策略内容
    title VARCHAR(255) NOT NULL,
    description TEXT,
    rules JSONB NOT NULL DEFAULT '{}', -- 策略规则

    -- 适用范围
    applies_to JSONB DEFAULT '{}', -- {roles: [], departments: [], systems: []}
    exceptions JSONB DEFAULT '{}', -- 例外情况

    -- 强制执行
    enforcement_level VARCHAR(20) DEFAULT 'advisory', -- 'advisory', 'warning', 'enforced'
    violation_actions JSONB DEFAULT '{}', -- 违规时的处理措施

    -- 审查和更新
    review_frequency VARCHAR(32) DEFAULT 'annually',
    last_reviewed_at TIMESTAMPTZ,
    next_review_at TIMESTAMPTZ,

    -- 状态
    version INTEGER DEFAULT 1,
    is_active BOOLEAN DEFAULT TRUE,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT REFERENCES users(id),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT REFERENCES users(id)
);

-- =====================================
-- 触发器和函数
-- =====================================

-- 更新时间戳触发器函数
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 为需要更新时间戳的表创建触发器
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_roles_updated_at BEFORE UPDATE ON roles FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_permissions_updated_at BEFORE UPDATE ON permissions FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_security_config_updated_at BEFORE UPDATE ON security_config FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_data_classification_updated_at BEFORE UPDATE ON data_classification FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_compliance_controls_updated_at BEFORE UPDATE ON compliance_controls FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_security_policies_updated_at BEFORE UPDATE ON security_policies FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 审计日志触发器函数
CREATE OR REPLACE FUNCTION audit_trigger_function()
RETURNS TRIGGER AS $$
BEGIN
    -- 计算当前记录的哈希
    DECLARE
        prev_hash CHAR(64);
        current_hash TEXT;
    BEGIN
        -- 获取前一条记录的哈希
        SELECT hash_curr INTO prev_hash
        FROM audit_log
        ORDER BY created_at DESC
        LIMIT 1;

        -- 构建当前记录数据
        current_hash :=
            COALESCE(NEW.id::TEXT, '') ||
            COALESCE(NEW.entity_type, '') ||
            COALESCE(NEW.entity_id, '') ||
            COALESCE(NEW.action, '') ||
            COALESCE(NEW.actor_id::TEXT, '') ||
            COALESCE(NEW.session_id, '') ||
            COALESCE(NEW.ip_address::TEXT, '') ||
            COALESCE(NEW.before_data::TEXT, '') ||
            COALESCE(NEW.after_data::TEXT, '') ||
            COALESCE(EXTRACT(EPOCH FROM NEW.created_at)::TEXT, '');

        -- 插入审计记录
        INSERT INTO audit_log (
            entity_type,
            entity_id,
            action,
            actor_id,
            actor_type,
            actor_name,
            session_id,
            request_id,
            ip_address,
            user_agent,
            before_data,
            after_data,
            changed_fields,
            risk_level,
            classification,
            hash_prev,
            hash_curr,
            created_at
        ) VALUES (
            TG_TABLE_NAME,
            COALESCE(NEW.id::TEXT, OLD.id::TEXT),
            TG_OP,
            COALESCE(current_setting('app.current_user_id', 'true')::BIGINT, 0),
            'user',
            COALESCE(current_setting('app.current_user_name', 'true'), 'system'),
            current_setting('app.session_id', 'true'),
            current_setting('app.request_id', 'true'),
            COALESCE(current_setting('app.client_ip', 'true')::INET, '0.0.0.0'::INET),
            current_setting('app.user_agent', 'true'),
            CASE WHEN TG_OP = 'DELETE' THEN row_to_json(OLD) ELSE NULL END,
            CASE WHEN TG_OP = 'INSERT' OR TG_OP = 'UPDATE' THEN row_to_json(NEW) ELSE NULL END,
            CASE
                WHEN TG_OP = 'UPDATE' THEN
                    ARRAY(SELECT jsonb_object_keys(row_to_json(NEW) - row_to_json(OLD)))
                ELSE '{}'
            END,
            CASE
                WHEN TG_TABLE_NAME IN ('users', 'roles', 'user_roles') THEN 'medium'
                WHEN TG_TABLE_NAME IN ('security_config', 'secret_references') THEN 'high'
                ELSE 'low'
            END,
            'internal',
            prev_hash,
            encode(sha256(current_hash::BYTEA), 'hex'),
            NOW()
        );

        RETURN COALESCE(NEW, OLD);
    END;
END;
$$ LANGUAGE plpgsql;

-- 为关键表创建审计触发器
CREATE TRIGGER audit_users_trigger AFTER INSERT OR UPDATE OR DELETE ON users FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();
CREATE TRIGGER audit_roles_trigger AFTER INSERT OR UPDATE OR DELETE ON roles FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();
CREATE TRIGGER audit_user_roles_trigger AFTER INSERT OR UPDATE OR DELETE ON user_roles FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();
CREATE TRIGGER audit_role_permissions_trigger AFTER INSERT OR UPDATE OR DELETE ON role_permissions FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();
CREATE TRIGGER audit_security_config_trigger AFTER INSERT OR UPDATE OR DELETE ON security_config FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();
CREATE TRIGGER audit_secret_references_trigger AFTER INSERT OR UPDATE OR DELETE ON secret_references FOR EACH ROW EXECUTE FUNCTION audit_trigger_function();

-- =====================================
-- 视图定义
-- =====================================

-- 用户权限视图
CREATE VIEW v_user_permissions AS
SELECT DISTINCT
    u.id as user_id,
    u.username,
    p.resource,
    p.action,
    p.scope,
    ur.conditions as abac_conditions,
    r.name as role_name,
    r.level as role_level
FROM users u
JOIN user_roles ur ON u.id = ur.user_id
JOIN roles r ON ur.role_id = r.id
JOIN role_permissions rp ON r.id = rp.role_id
JOIN permissions p ON rp.permission_id = p.id
WHERE u.is_active = TRUE
  AND ur.is_active = TRUE
  AND r.is_active = TRUE
  AND p.is_active = TRUE
  AND (ur.expires_at IS NULL OR ur.expires_at > NOW());

-- 活跃会话视图
CREATE VIEW v_active_sessions AS
SELECT
    s.id,
    s.session_id,
    s.user_id,
    u.username,
    u.full_name,
    s.ip_address,
    s.device_id,
    s.created_at,
    s.last_activity_at,
    s.expires_at,
    s.mfa_verified,
    s.risk_score,
    s.device_trusted,
    CASE
        WHEN s.expires_at < NOW() THEN 'expired'
        WHEN s.risk_score > 0.7 THEN 'high_risk'
        WHEN s.last_activity_at < NOW() - INTERVAL '1 hour' THEN 'idle'
        ELSE 'active'
    END as status
FROM user_sessions s
JOIN users u ON s.user_id = u.id
WHERE s.is_active = TRUE
  AND s.expires_at > NOW();

-- 安全事件统计视图
CREATE VIEW v_security_event_stats AS
SELECT
    DATE_TRUNC('day', detected_at) as event_date,
    event_type,
    severity,
    COUNT(*) as event_count,
    COUNT(CASE WHEN status = 'open' THEN 1 END) as open_count,
    COUNT(CASE WHEN status = 'resolved' THEN 1 END) as resolved_count,
    AVG(CASE WHEN resolved_at IS NOT NULL THEN
        EXTRACT(EPOCH FROM (resolved_at - detected_at))/3600
    END) as avg_resolution_hours
FROM security_events
WHERE detected_at >= NOW() - INTERVAL '30 days'
GROUP BY DATE_TRUNC('day', detected_at), event_type, severity
ORDER BY event_date DESC, event_type, severity;

-- =====================================
-- 数据库注释
-- =====================================

COMMENT ON TABLE audit_log IS '审计日志表，记录所有系统操作的不可变记录';
COMMENT ON COLUMN audit_log.hash_curr IS '当前记录的SHA-256哈希，用于完整性验证';
COMMENT ON COLUMN audit_log.hash_prev IS '前一条记录的哈希，形成哈希链';

COMMENT ON TABLE users IS '用户表，存储用户基本信息和安全设置';
COMMENT ON COLUMN users.mfa_enabled IS '是否启用多因子认证';
COMMENT ON COLUMN users.webauthn_credentials IS 'WebAuthn凭据列表，JSON数组格式';

COMMENT ON TABLE roles IS '角色表，RBAC权限模型的核心';
COMMENT ON COLUMN roles.level IS '角色权限级别，数值越大权限越高';

COMMENT ON TABLE permissions IS '权限表，定义具体的资源操作权限';
COMMENT ON COLUMN permissions.requires_mfa IS '执行此权限是否需要多因子认证';

COMMENT ON TABLE user_sessions IS '用户会话表，管理JWT令牌和会话状态';
COMMENT ON COLUMN user_sessions.risk_score IS '会话风险评分，0-1之间，越高越危险';

COMMENT ON TABLE secret_references IS '密钥引用表，只存储Vault路径，不存储明文密钥';
COMMENT ON COLUMN secret_references.vault_path IS 'Vault中的密钥存储路径或Transit密钥名称';

COMMENT ON TABLE security_events IS '安全事件表，记录安全相关的事件和威胁';
COMMENT ON COLUMN security_events.threat_indicators IS '威胁情报指标，JSON格式';

COMMENT ON TABLE data_classification IS '数据分类表，定义不同敏感级别的数据处理要求';
COMMENT ON COLUMN data_classification.level IS '数据敏感级别，1-公开到4-限制';

COMMENT ON TABLE compliance_controls IS '合规控制表，管理各种合规框架的控制要求';
COMMENT ON COLUMN compliance_controls.implementation_status IS '控制实现状态：not_implemented, in_progress, implemented, tested';

COMMIT;