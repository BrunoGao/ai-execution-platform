# REQ-EPIC-USER-001 用户认证与权限管理系统专业评审

## 评审概要

**评审日期**: 2025-10-30
**评审人**: Claude Code Assistant
**版本**: v1.0-enhanced
**成熟度**: 8.5/10 (可进入详细设计与MVP)

## 结论 (TL;DR)

- **成熟度**: 8.5/10（可进入详细设计与MVP）
- **亮点**: 覆盖JWT、RBAC、审计、SSO（OAuth2/PKCE/SAML提及）
- **主要缺口**:
  1. 会话与令牌策略未细化（长/短令牌、刷新、旋转、撤销、设备绑定）
  2. RBAC粒度偏粗（缺少资源/动作/域与策略版本化）
  3. SSO接口路径需统一（优先OIDC，其次SAML；租户维度差异）
  4. 安全与合规细节（密码策略、MFA、风控、速率限制、审计落库结构）需明确
  5. 与平台其他模块的耦合点（质量门禁、任务/审核工作流）缺少统一中间件与缓存失效机制

## 必修正（标准与接口口径）

### SSO标准化
- **统一对外**: "OIDC/OAuth2（企业IdP）为首选，SAML作为补充适配"
- **租户支持**: 所有SSO配置需支持tenant_id维度
- **优先级**: AzureAD/Okta/Authentik OIDC > 其他SAML Provider

### Remember Me策略
- **令牌架构**: 长生命周期Refresh Token + 短生命周期Access Token
- **硬性要求**: 刷新令牌轮换与撤销列表
- **安全要求**: Refresh Token Hash存储，不支持明文

### MFA实施
- **P0可选项**: TOTP/SMS/Email任选其一
- **后续扩展**: WebAuthn支持
- **触发场景**: 登录和敏感操作（可配置）

### 租户化设计
- **数据模型**: 用户、角色、权限、客户端与SSO配置均需tenant_id维度
- **隔离策略**: 租户间数据完全隔离
- **配置粒度**: 租户级安全策略定制

## 数据模型设计（PostgreSQL）

### 字段命名规范
遵循统一审计字段规范：
- `create_user`, `create_user_id`, `create_time`
- `update_user`, `update_user_id`, `update_time`
- `is_deleted`

### 核心表结构

```sql
-- 用户表
CREATE TABLE sys_user (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL DEFAULT 0,
  username VARCHAR(64) UNIQUE NOT NULL,
  email VARCHAR(128) UNIQUE,
  phone VARCHAR(32),
  password_hash VARCHAR(255) NOT NULL,
  salt VARCHAR(64),
  mfa_enabled BOOLEAN NOT NULL DEFAULT FALSE,
  mfa_secret VARCHAR(64),
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  is_locked BOOLEAN NOT NULL DEFAULT FALSE,
  last_login_at TIMESTAMPTZ,
  create_user VARCHAR(40) NOT NULL,
  create_user_id BIGINT NOT NULL,
  create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  update_user VARCHAR(40),
  update_user_id BIGINT,
  update_time TIMESTAMPTZ,
  is_deleted TINYINT DEFAULT 0
);

-- 角色表
CREATE TABLE sys_role (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL DEFAULT 0,
  code VARCHAR(64) UNIQUE NOT NULL,    -- 'ADMIN','PM','ARCH','DEV','REVIEWER'
  name VARCHAR(128) NOT NULL,
  description TEXT,
  create_user VARCHAR(40) NOT NULL,
  create_user_id BIGINT NOT NULL,
  create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  update_user VARCHAR(40),
  update_user_id BIGINT,
  update_time TIMESTAMPTZ,
  is_deleted TINYINT DEFAULT 0
);

-- 权限表（资源+动作）
CREATE TABLE sys_permission (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL DEFAULT 0,
  resource VARCHAR(128) NOT NULL,      -- e.g. 'tasks','contracts','ai:execute'
  action VARCHAR(32) NOT NULL,         -- 'read','write','approve','execute'
  scope  VARCHAR(64) DEFAULT 'project',-- 'system'/'tenant'/'project'
  description TEXT,
  version INT NOT NULL DEFAULT 1,      -- 策略版本化
  create_user VARCHAR(40) NOT NULL,
  create_user_id BIGINT NOT NULL,
  create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  update_user VARCHAR(40),
  update_user_id BIGINT,
  update_time TIMESTAMPTZ,
  is_deleted TINYINT DEFAULT 0,
  UNIQUE(tenant_id, resource, action, version)
);

-- 角色-权限关联表
CREATE TABLE rel_role_permission (
  id BIGSERIAL PRIMARY KEY,
  role_id BIGINT NOT NULL REFERENCES sys_role(id) ON DELETE CASCADE,
  permission_id BIGINT NOT NULL REFERENCES sys_permission(id) ON DELETE CASCADE,
  create_user VARCHAR(40) NOT NULL,
  create_user_id BIGINT NOT NULL,
  create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  is_deleted TINYINT DEFAULT 0,
  UNIQUE(role_id, permission_id)
);

-- 用户-角色关联表
CREATE TABLE rel_user_role (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES sys_user(id) ON DELETE CASCADE,
  role_id BIGINT NOT NULL REFERENCES sys_role(id) ON DELETE CASCADE,
  create_user VARCHAR(40) NOT NULL,
  create_user_id BIGINT NOT NULL,
  create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  is_deleted TINYINT DEFAULT 0,
  UNIQUE(user_id, role_id)
);

-- OAuth/OIDC客户端表
CREATE TABLE sso_client (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL DEFAULT 0,
  provider VARCHAR(64) NOT NULL,         -- 'azuread','okta','authentik'
  client_id VARCHAR(255) NOT NULL,
  client_secret VARCHAR(255) NOT NULL,
  issuer_url TEXT NOT NULL,
  redirect_uri TEXT NOT NULL,
  scopes TEXT[] DEFAULT '{openid,email,profile}',
  enabled BOOLEAN NOT NULL DEFAULT TRUE,
  create_user VARCHAR(40) NOT NULL,
  create_user_id BIGINT NOT NULL,
  create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  update_user VARCHAR(40),
  update_user_id BIGINT,
  update_time TIMESTAMPTZ,
  is_deleted TINYINT DEFAULT 0
);

-- 令牌/会话表（含刷新令牌旋转与撤销）
CREATE TABLE auth_session (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES sys_user(id) ON DELETE CASCADE,
  device_id VARCHAR(128),                -- 可选设备指纹/绑定
  refresh_token_hash VARCHAR(255) NOT NULL,
  refresh_expires_at TIMESTAMPTZ NOT NULL,
  revoked BOOLEAN NOT NULL DEFAULT FALSE,
  last_rotated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  ip VARCHAR(64),
  ua TEXT,
  create_user VARCHAR(40) NOT NULL,
  create_user_id BIGINT NOT NULL,
  create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  update_user VARCHAR(40),
  update_user_id BIGINT,
  update_time TIMESTAMPTZ,
  is_deleted TINYINT DEFAULT 0
);

-- 审计日志表
CREATE TABLE audit_log (
  id BIGSERIAL PRIMARY KEY,
  tenant_id BIGINT NOT NULL DEFAULT 0,
  user_id BIGINT,
  action VARCHAR(64) NOT NULL,           -- 'login','logout','lock','role_update','permission_check'
  resource VARCHAR(128),
  resource_id VARCHAR(64),
  success BOOLEAN NOT NULL,
  message TEXT,
  ip VARCHAR(64),
  ua TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```

### 索引策略

```sql
-- 用户表索引
CREATE INDEX idx_sys_user_tenant_username ON sys_user(tenant_id, username);
CREATE INDEX idx_sys_user_email ON sys_user(email);
CREATE INDEX idx_sys_user_active ON sys_user(is_active, is_locked);

-- 权限表索引
CREATE INDEX idx_sys_permission_resource_action ON sys_permission(resource, action);
CREATE INDEX idx_sys_permission_tenant ON sys_permission(tenant_id);

-- 会话表索引
CREATE INDEX idx_auth_session_user_id ON auth_session(user_id);
CREATE INDEX idx_auth_session_refresh_hash ON auth_session(refresh_token_hash);
CREATE INDEX idx_auth_session_expires ON auth_session(refresh_expires_at);

-- 审计表索引
CREATE INDEX idx_audit_log_user_id ON audit_log(user_id);
CREATE INDEX idx_audit_log_action ON audit_log(action);
CREATE INDEX idx_audit_log_created_at ON audit_log(created_at);
```

## 认证与会话策略（落地口径）

### 密码策略
- **加密算法**: bcrypt（cost ≥ 12）
- **复杂度要求**: ≥8位、含大小写字母、数字
- **密码历史**: 3次内不可复用
- **轮换周期**: 90天（可配置）
- **重置策略**: 一次性Token，24小时有效期

### 令牌策略
- **Access Token（短令牌）**:
  - 有效期: 15分钟
  - 格式: JWT
  - 声明: sub/tenant/roles/iat/exp/jti（最小必要）
  - 签名: HS256/RS256，密钥走KMS/环境变量

- **Refresh Token（长令牌）**:
  - 有效期: 7-30天（"记住我"启用30天）
  - 存储: 数据库Hash存储，不支持明文
  - 轮换: 每次刷新自动轮换，更新auth_session.refresh_token_hash
  - 撤销: 旧token自动标记撤销

### 撤销机制
- **数据库撤销**: auth_session.revoked字段
- **内存撤销**: Redis jti黑名单（过期自动淘汰）
- **全量撤销**: 支持一键撤销用户所有会话

### MFA策略
- **支持方式**: TOTP（优先）、SMS、Email
- **触发场景**: 登录、敏感操作（可配置）
- **备份恢复**: 备用恢复码（10个）
- **强制启用**: 高权限角色可强制要求MFA

### 速率限制
- **登录限制**: 5次/分钟/IP + 5次/分钟/用户名
- **密码重置**: 3次/小时/邮箱
- **MFA验证**: 10次/分钟/用户
- **API调用**: 基于用户角色的动态限流

### 账户锁定
- **锁定条件**: 连续失败5次
- **锁定时长**: 30分钟（可配置）
- **解锁方式**: 自动解锁、管理员解锁、成功登录清零
- **暴力破解防护**: IP黑名单、验证码

### CSRF防护
- **Cookie模式**: SameSite=Lax|Strict，写操作必须CSRF token
- **Bearer模式**: 可不启用CSRF，但需严格的CORS策略
- **双重验证**: 敏感操作需重新验证

### 设备绑定（可选P1）
- **设备识别**: 浏览器指纹/APP设备号
- **信任设备**: 支持"信任此设备"功能
- **异常检测**: 新设备登录预警
- **远程管理**: 支持"注销其它设备"

## RBAC策略（可解释、可缓存、可回滚）

### 权限模型
- **三维模型**: 资源（resource）× 动作（action）× 范围（scope）
- **范围定义**:
  - `system`: 系统级权限
  - `tenant`: 租户级权限
  - `project`: 项目级权限
- **策略版本**: 支持权限策略版本化管理

### 中间件设计
```python
# FastAPI装饰器示例
@require_perm('tasks', 'write', 'project')
async def update_task():
    pass

@require_perm('users', 'admin', 'system')
async def manage_users():
    pass
```

### 缓存策略
- **优先级**: 本地缓存（Redis）→ DB回退
- **缓存失效**: 策略版本变化时发布失效事件
- **缓存刷新**: 触发全局缓存刷新
- **TTL设置**: 权限缓存15分钟，用户会话30分钟

### 内置角色
- **ADMIN**: 系统管理员，拥有所有权限
- **PM**: 项目经理，项目内管理权限
- **ARCHITECT**: 架构师，技术决策权限
- **DEVELOPER**: 开发者，基础开发权限
- **REVIEWER**: 审核员，审核相关权限

### 权限继承
- **项目级**: 继承租户级权限，可覆盖
- **租户级**: 继承系统级权限，可覆盖
- **角色叠加**: 多角色权限合并，无冲突

## API设计摘要

### 认证相关API
```
POST   /api/auth/login                  # 用户名/密码 + (可选)MFA
POST   /api/auth/mfa/verify             # 验证 TOTP/SMS
POST   /api/auth/token/refresh          # 刷新并旋转 RT
POST   /api/auth/logout                 # 当前会话登出（撤销 RT）
POST   /api/auth/logout/all             # 撤销所有会话

POST   /api/auth/password/forgot        # 发重置邮件
POST   /api/auth/password/reset         # 完成重置（一次性Token）

GET    /api/auth/sso/{provider}         # SSO登录跳转
GET    /api/auth/sso/{provider}/callback # SSO回调
```

### 用户管理API
```
GET    /api/users/me                    # 自身信息
PUT    /api/users/me                    # 更新资料（非敏感）
GET    /api/users/:id                   # 需权限
POST   /api/users                       # 创建用户（Admin/PM）
PUT    /api/users/:id/lock              # 锁定/解锁
GET    /api/users/:id/sessions          # 会话列表/强制下线
DELETE /api/users/:id/sessions/:session_id # 强制下线单个会话
```

### 角色权限API
```
GET    /api/roles                       # 角色列表
POST   /api/roles                       # 创建角色
PUT    /api/roles/:id                   # 更新角色
DELETE /api/roles/:id                   # 删除角色

GET    /api/permissions                 # 权限清单（含版本）
POST   /api/roles/:id/permissions       # 绑定权限（写审计）
DELETE /api/roles/:id/permissions/:perm_id # 解绑权限

GET    /api/users/:id/roles             # 用户角色列表
POST   /api/users/:id/roles             # 分配角色
DELETE /api/users/:id/roles/:role_id    # 移除角色
```

### SSO配置API
```
GET    /api/sso/clients                 # SSO客户端列表
POST   /api/sso/clients                 # 创建SSO客户端
PUT    /api/sso/clients/:id             # 更新SSO客户端
DELETE /api/sso/clients/:id             # 删除SSO客户端
```

### 审计API
```
GET    /api/audit?user=&action=&...     # 审计查询
GET    /api/audit/stats                 # 审计统计
GET    /api/audit/export                # 审计导出
```

## 关键流程设计

### 1. 登录流程
```
POST /auth/login
→ 校验用户名/密码
→ 检查账户锁定状态
→ 若启用MFA返回mfa_required
→ POST /auth/mfa/verify
→ 签发AT/RT（RT入库hash）
→ 记录audit_log(login, success)
→ 返回用户信息和token
```

### 2. 刷新流程
```
POST /auth/token/refresh（需RT）
→ 比对refresh_token_hash
→ 检查revoked状态
→ 生成新RT，更新会话
→ 旧RT加入撤销列表
→ 记录audit_log(refresh, success)
→ 返回新AT/RT
```

### 3. 登出流程
```
POST /auth/logout
→ 撤销当前会话（标记revoked）
→ 加入Redis黑名单
→ 记录audit_log(logout, success)
→ 清除前端token

POST /auth/logout/all
→ 撤销用户所有会话
→ 全量黑名单加入Redis
→ 记录audit_log(logout_all, success)
```

### 4. SSO流程（OIDC）
```
浏览器跳转 → SSO Provider
→ 用户认证
→ 回调携authorization_code
→ POST /auth/sso/{provider}/callback
→ 交换token（code → access_token + id_token）
→ 解析claims（email/sub/name）
→ 绑定/自动创建用户（受策略约束）
→ 本地签发AT/RT
→ 记录audit_log(sso_login, success)
→ 返回用户信息
```

## 前端架构要点（Vue3 + TS）

### Auth SDK设计
```typescript
// 统一认证SDK
class AuthSDK {
  // 登录
  async login(credentials: LoginCredentials): Promise<AuthResponse>

  // MFA验证
  async verifyMFA(code: string): Promise<AuthResponse>

  // 刷新token
  async refreshToken(): Promise<AuthResponse>

  // 登出
  async logout(all: boolean = false): Promise<void>

  // 检查权限
  hasPermission(resource: string, action: string, scope?: string): boolean
}
```

### 权限控制
```vue
<!-- 权限指令 -->
<template>
  <button v-can="{ resource: 'tasks', action: 'write' }">
    编辑任务
  </button>

  <div v-if="$auth.hasPermission('users', 'admin', 'system')">
    用户管理面板
  </div>
</template>

<!-- 路由守卫 -->
router.beforeEach(async (to, from, next) => {
  if (to.meta.requiresAuth && !auth.isAuthenticated()) {
    return next('/login')
  }

  if (to.meta.permission) {
    const hasPermission = auth.hasPermission(
      to.meta.permission.resource,
      to.meta.permission.action,
      to.meta.permission.scope
    )
    if (!hasPermission) {
      return next('/403')
    }
  }

  next()
})
```

### HTTP拦截器
```typescript
// Axios请求拦截器
axios.interceptors.request.use(config => {
  const token = auth.getAccessToken()
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// Axios响应拦截器
axios.interceptors.response.use(
  response => response,
  async error => {
    if (error.response?.status === 401) {
      try {
        // 自动刷新token
        await auth.refreshToken()
        // 重试原请求
        return axios.request(error.config)
      } catch (refreshError) {
        // 刷新失败，跳转登录
        auth.logout()
        router.push('/login')
      }
    }
    return Promise.reject(error)
  }
)
```

### 安全要求
- **敏感信息**: 严禁在前端存储敏感密钥
- **Token存储**:
  - Access Token: 内存存储
  - Refresh Token: HttpOnly Cookie或安全存储
- **CSRF防护**: Cookie模式配合CSRF双提交
- **XSS防护**: 输入输出过滤，CSP策略

## 安全与合规硬要求

### 最小权限原则
- **默认策略**: 新用户无任何高级权限
- **权限分配**: 基于业务需要最小化分配
- **定期审查**: 权限使用情况定期审计

### 密码学要求
- **密钥管理**:
  - 支持密钥轮换（停机/不停机两种）
  - JWT kid支持多密钥
  - 签名密钥最小长度256位
- **算法选择**: HS256/RS256，禁用弱算法
- **随机数**: 使用密码学安全随机数生成器

### 审计要求
- **关键动作**: 角色/权限变更、策略版本升级、强制下线、失败登录
- **存储要求**: 审计日志保留≥180天
- **完整性**: 审计日志不可篡改
- **可追溯**: 支持审计数据查询和导出

### 风控要求
- **异常检测**:
  - 非常用地登录预警
  - 同账号异地同时在线检测
  - 可疑操作模式识别
- **风险响应**: 自动锁定、二次验证、管理员通知

### 隐私保护
- **数据脱敏**: email/phone等敏感信息脱敏展示
- **权限控制**: 导出审计需特殊权限
- **数据最小化**: 仅收集必要的用户信息

## 测试清单

### 功能测试
- **认证流程**: 登录/MFA/刷新/登出全流程
- **令牌管理**: 刷新旋转、撤销机制
- **账户管理**: 锁定/解锁、密码重置
- **权限控制**: 角色授权链路、权限检查
- **SSO集成**: 回调处理、用户绑定
- **异常处理**: 回调异常、网络错误

### 安全测试
- **暴力破解**: 速率限制、账户锁定
- **JWT安全**: 篡改检测、过期验证、撤销检查
- **CSRF防护**: 跨站请求伪造测试
- **XSS防护**: 跨站脚本攻击测试
- **SQL注入**: 参数化查询验证
- **会话劫持**: 会话固定、会话超时

### 性能测试
- **登录性能**: QPS测试、并发登录
- **令牌刷新**: p95响应时间
- **权限检查**: 缓存命中率
- **数据库查询**: 复杂权限查询优化

### 兼容性测试
- **多端会话**: Web/Mobile/PC同时在线
- **强制下线**: 跨设备会话管理
- **浏览器兼容**: 主流浏览器支持
- **SSO Provider**: 多种IdP兼容性

### 审计测试
- **完整性**: 所有关键操作审计覆盖
- **可查询**: 审计数据检索功能
- **可还原**: 操作轨迹完整还原

## 与其他EPIC的协同

### 与REQ-EPIC-QA-001（质量审核）
- **网关中间件**: 统一注入user_id/roles/permissions/version
- **前端权限**: 审核/发布按钮细粒度显隐控制
- **审计集成**: 质量审核操作审计日志

### 与REQ-EPIC-TASK系列（任务管理）
- **任务权限**: 任务创建/编辑/删除权限控制
- **分配权限**: 任务分配权限检查
- **状态流转**: 任务状态变更权限验证

### 与REQ-EPIC-AI系列（AI执行）
- **执行权限**: AI执行API权限控制
- **资源访问**: AI资源访问权限管理
- **审计追踪**: AI关键操作审计

### 与REQ-EPIC-MONITOR-001（监控）
- **指标暴露**: auth_*指标到Prometheus
- **安全事件**: 安全事件到ELK
- **性能监控**: 认证性能指标

### 与REQ-EPIC-SECURITY-001（安全）
- **安全策略**: 统一安全策略集成
- **威胁检测**: 安全威胁情报共享
- **合规管理**: 合规要求统一管理

## 快速落地建议（MVP顺序）

### Phase 1: 基础认证（2周）
1. 本地账号认证
2. JWT生成/验证
3. 基础RBAC中间件
4. 速率限制、锁定、审计
5. 基础用户管理界面

### Phase 2: 令牌管理（1周）
1. Refresh Token旋转
2. 撤销列表（Redis）
3. 设备绑定基础
4. 会话管理界面

### Phase 3: SSO集成（2周）
1. **OIDC（AzureAD/Okta其一）**单租户打通
2. SSO自动绑定策略
3. 用户映射规则
4. SSO配置界面

### Phase 4: MFA支持（1周）
1. TOTP实现
2. SMS/Email验证
3. MFA配置界面
4. 备用恢复码

### Phase 5: 高级功能（1周）
1. 权限策略缓存
2. 版本失效广播
3. 高级审计功能
4. 风控规则引擎

## 可交付成果

### 数据库相关
1. Alembic/Flyway迁移SQL
2. 数据库索引优化脚本
3. 种子数据脚本

### 后端代码
1. FastAPI中间件骨架
2. JWT Provider实现
3. Session Service
4. 权限装饰器
5. SSO Provider适配器

### 前端代码
1. Vue3权限指令（v-can）
2. Auth SDK封装
3. Axios拦截器
4. 登录/管理界面

### CI/CD配置
1. Gitea Actions工作流
2. 安全扫描配置
3. 单元测试模板
4. OpenAPI Lint配置

### 文档
1. API文档（OpenAPI）
2. 部署指南
3. 运维手册
4. 安全配置指南

## 总结

REQ-EPIC-USER-001经过专业评审后，已具备企业级认证授权系统的完整架构设计。数据模型规范、安全策略完善、API设计清晰、实施路径明确。建议按MVP顺序分阶段实施，确保每个阶段的稳定性和可测试性。

**评审状态**: ✅ 通过
**下一步**: 可进入详细设计与MVP实施阶段