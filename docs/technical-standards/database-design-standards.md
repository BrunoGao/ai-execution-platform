# 数据库设计标准和模板

## 🎯 设计原则

### 核心原则
1. **一致性**: 统一命名规范、字段类型、约束条件
2. **可扩展性**: 支持水平扩展、数据分片、读写分离
3. **性能优化**: 合理的索引设计、查询优化、缓存策略
4. **数据完整性**: 外键约束、检查约束、业务规则
5. **安全性**: 权限控制、数据加密、审计追踪
6. **可维护性**: 清晰的表结构、完善的文档、版本控制

### 命名规范

#### 表命名规范
```sql
-- 基本格式: {业务模块}_{实体类型}
-- 示例: sys_user, task_item, wf_definition, audit_log
-- 规则:
-- 1. 小写字母
-- 2. 下划线分隔
-- 3. 业务模块前缀
-- 4. 实体类型后缀
-- 5. 复数形式（可选）

-- 业务模块前缀
sys_    -- 系统管理 (system)
user_   -- 用户相关
task_   -- 任务相关
req_    -- 需求相关 (requirement)
wf_    -- 工作流 (workflow)
ai_    -- AI相关
config_ -- 配置管理
monitor_ -- 监控相关
integration_ -- 集成相关
audit_  -- 审计相关
```

#### 字段命名规范
```sql
-- 基本格式: {描述性名称}
-- 规则:
-- 1. 小写字母
-- 2. 下划线分隔
-- 3. 描述性强
-- 4. 避免缩写
-- 5. 使用完整的单词

-- 标准字段
id               -- 主键ID
tenant_id        -- 租户ID
code             -- 编码
name             -- 名称
description      -- 描述
status           -- 状态
type             -- 类型
priority         -- 优先级
create_user_id   -- 创建人ID
create_time      -- 创建时间
update_user_id   -- 更新人ID
update_time      -- 更新时间
is_deleted       -- 是否删除
delete_time      -- 删除时间
delete_user_id   -- 删除人ID
```

#### 索引命名规范
```sql
-- 基本格式: idx_{表名}_{字段名}_{类型}
-- 规则:
-- 1. idx前缀表示索引
-- 2. 表名使用简称（可选）
-- 3. 字段名使用完整名称
-- 4. 类型前缀表示索引类型

-- 索引类型前缀
idx_  -- 普通索引
uk_  -- 唯一索引
fk_  -- 外键索引
gk_  -- 复合索引 (GIN)
bk_  -- 复合索引 (B-Tree)
```

## 🏗️ 标准字段定义

### 统一审计字段
```sql
-- 所有业务表都应该包含以下审计字段
CREATE TABLE standard_audit_fields (
    -- 主键
    id BIGSERIAL PRIMARY KEY,

    -- 租户隔离
    tenant_id BIGINT NOT NULL DEFAULT 0,

    -- 基础业务字段
    code VARCHAR(64) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,

    -- 审计字段
    create_user_id BIGINT NOT NULL,
    create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    update_user_id BIGINT,
    update_time TIMESTAMPTZ,
    is_deleted TINYINT DEFAULT 0,
    delete_time TIMESTAMPTZ,
    delete_user_id BIGINT,

    -- 状态字段
    status VARCHAR(32) DEFAULT 'active',
    version INT DEFAULT 1,

    -- 扩展字段
    metadata JSONB,
    tags TEXT[]
);
```

### 标准时间字段
```sql
-- 统一时间字段定义
-- 使用TIMESTAMPTZ时区感知时间戳
-- 默认使用UTC时间
-- 格式: YYYY-MM-DD HH:MM:SS.sss+00

-- 创建时间
create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),

-- 更新时间
update_time TIMESTAMPTZ,

-- 删除时间
delete_time TIMESTAMPTZ,

-- 业务时间字段
start_time TIMESTAMPTZ,
end_time TIMESTAMPTZ,
due_time TIMESTAMPTZ,
last_access_time TIMESTAMPTZ,
expire_time TIMESTAMPTZ
```

### 标准状态字段
```sql
-- 标准状态字段定义
-- 使用VARCHAR存储，便于状态扩展
-- 定义清晰的状态枚举

-- 用户状态
user_status VARCHAR(32) DEFAULT 'active'
-- 状态值: active, inactive, locked, suspended, deleted

-- 任务状态
task_status VARCHAR(32) DEFAULT 'todo'
-- 状态值: todo, in_progress, completed, failed, cancelled, blocked

-- 审核状态
audit_status VARCHAR(32) DEFAULT 'pending'
-- 状态值: pending, in_review, approved, rejected

-- 流程状态
workflow_status VARCHAR(32) DEFAULT 'pending'
-- 状态值: pending, running, completed, failed, stopped
```

## 📊 数据模型设计模板

### 主表模板
```sql
-- 主表设计模板
CREATE TABLE {table_name} (
    -- 主键
    id BIGSERIAL PRIMARY KEY,

    -- 租户隔离
    tenant_id BIGINT NOT NULL DEFAULT 0,

    -- 业务标识
    code VARCHAR(64) UNIQUE NOT NULL,
    name VARCHAR(255) NOT NULL,
    description TEXT,

    -- 业务字段
    {business_fields}

    -- 状态字段
    status VARCHAR(32) DEFAULT 'active',
    priority VARCHAR(8) DEFAULT 'P2',

    -- 关联字段
    {relation_fields}

    -- 扩展字段
    metadata JSONB DEFAULT '{}',
    tags TEXT[] DEFAULT '{}',

    -- 审计字段
    create_user_id BIGINT NOT NULL,
    create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    update_user_id BIGINT,
    update_time TIMESTAMPTZ,
    is_deleted TINYINT DEFAULT 0,
    delete_time TIMESTAMPTZ,
    delete_user_id BIGINT,

    -- 版本控制
    version INT DEFAULT 1,

    -- 约束
    CONSTRAINT {table_name}_code_unique UNIQUE (tenant_id, code),
    CONSTRAINT {table_name}_status_check CHECK (status IN ({valid_status_values}))
);

-- 索引
CREATE INDEX idx_{table_name}_tenant_id ON {table_name}(tenant_id);
CREATE INDEX idx_{table_name}_status ON {table_name}(status);
CREATE INDEX idx_{table_name}_create_time ON {table_name}(create_time);
CREATE INDEX idx_{table_name}_code ON {table_name}(code);

-- 外键约束
ALTER TABLE {table_name}
ADD CONSTRAINT fk_{table_name}_tenant_id
FOREIGN KEY (tenant_id) REFERENCES sys_tenant(id);
```

### 关联表模板
```sql
-- 多对多关联表模板
CREATE TABLE rel_{table1}_{table2} (
    -- 主键
    id BIGSERIAL PRIMARY KEY,

    -- 外键字段
    {table1}_id BIGINT NOT NULL,
    {table2}_id BIGINT NOT NULL,

    -- 关联属性
    relation_type VARCHAR(32) DEFAULT 'default',
    priority INT DEFAULT 0,
    properties JSONB DEFAULT '{}',

    -- 审计字段
    create_user_id BIGINT NOT NULL,
    create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    update_user_id BIGINT,
    update_time TIMESTAMPTZ,
    is_deleted TINYINT DEFAULT 0,

    -- 约束
    CONSTRAINT rel_{table1}_{table2}_unique UNIQUE ({table1}_id, {table2}_id),
    CONSTRAINT fk_rel_{table1}_{table2}_{table1}_id
        FOREIGN KEY ({table1}_id) REFERENCES {table1}(id) ON DELETE CASCADE,
    CONSTRAINT fk_rel_{table1}_{table2}_{table2}_id
        FOREIGN KEY ({table2}_id) REFERENCES {table2}(id) ON DELETE CASCADE
);

-- 索引
CREATE INDEX idx_rel_{table1}_{table2}_{table1}_id ON rel_{table1}_{table2}({table1}_id);
CREATE INDEX idx_rel_{table1}_{table2}_{table2}_id ON rel_{table1}_{table2}({table2}_id);
```

### 审计日志表模板
```sql
-- 审计日志表模板
CREATE TABLE audit_log (
    -- 主键
    id BIGSERIAL PRIMARY KEY,

    -- 租户隔离
    tenant_id BIGINT NOT NULL DEFAULT 0,

    -- 审计信息
    user_id BIGINT,
    action VARCHAR(64) NOT NULL,
    resource_type VARCHAR(64) NOT NULL,
    resource_id VARCHAR(64),

    -- 操作详情
    old_value JSONB,
    new_value JSONB,
    change_summary TEXT,

    -- 请求信息
    request_id VARCHAR(128),
    request_method VARCHAR(8),
    request_path VARCHAR(255),

    -- 环境信息
    ip_address INET,
    user_agent TEXT,
    browser VARCHAR(255),
    platform VARCHAR(50),

    -- 结果信息
    success BOOLEAN NOT NULL DEFAULT TRUE,
    error_code VARCHAR(32),
    error_message TEXT,

    -- 执行信息
    execution_time_ms INTEGER,
    database_queries INTEGER,

    -- 审计字段
    create_time TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_audit_log_tenant_id ON audit_log(tenant_id);
CREATE INDEX idx_audit_log_user_id ON audit_log(user_id);
CREATE INDEX idx_audit_log_action ON audit_log(action);
CREATE INDEX idx_audit_log_resource ON audit_log(resource_type, resource_id);
CREATE INDEX idx_audit_log_create_time ON audit_log(create_time);
CREATE INDEX idx_audit_log_request_id ON audit_log(request_id);

-- 分区表（按月分区）
CREATE TABLE audit_log_y2024m01 PARTITION OF audit_log
FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
```

## 🔧 索引设计标准

### 索引设计原则
1. **主键索引**: 自动创建的PRIMARY KEY索引
2. **外键索引**: 所有外键字段都应该有索引
3. **查询索引**: 根据查询模式创建合适的索引
4. **复合索引**: 根据多字段查询创建复合索引
5. **唯一索引**: 保证数据唯一性约束
6. **覆盖索引**: 避免回表查询，提高查询性能

### 标准索引定义
```sql
-- 主键索引（自动创建）
CREATE TABLE example_table (
    id BIGSERIAL PRIMARY KEY
);

-- 唯一索引
CREATE UNIQUE INDEX uk_example_table_code ON example_table(tenant_id, code);

-- 外键索引
CREATE INDEX idx_example_table_user_id ON example_table(user_id);
CREATE INDEX idx_example_table_tenant_id ON example_table(tenant_id);

-- 查询索引（单字段）
CREATE INDEX idx_example_table_status ON example_table(status);
CREATE INDEX idx_example_table_create_time ON example_table(create_time);

-- 复合索引（多字段）
CREATE INDEX idx_example_table_tenant_status ON example_table(tenant_id, status);
CREATE INDEX idx_example_table_user_status_time ON example_table(user_id, status, create_time);

-- 覆盖索引
CREATE INDEX idx_example_table_cover ON example_table(tenant_id, id, code, status)
    WHERE is_deleted = 0;

-- 部分索引（JSON字段）
CREATE INDEX idx_example_table_metadata ON example_table USING GIN (metadata);
CREATE INDEX idx_example_table_tags ON example_table USING GIN (tags);
```

### 索引命名规范
```sql
-- 命名格式: {type}_{table}_{columns}
-- 类型前缀:
-- idx_: 普通索引
-- uk_: 唯一索引
-- fk_: 外键索引
-- gk_: GIN索引（用于JSON数组字段）
-- bk_: B-Tree索引
-- ix_: 备选索引

-- 示例
CREATE INDEX idx_user_email ON user(email);
CREATE UNIQUE INDEX uk_user_username ON user(username);
CREATE INDEX fk_user_tenant_id ON user(tenant_id);
CREATE INDEX gk_user_metadata ON user USING GIN (metadata);
```

## 🎛 数据类型标准

### 基础数据类型
```sql
-- 主键类型
id BIGSERIAL PRIMARY KEY

-- 文本类型
name VARCHAR(255)           -- 短文本
description TEXT             -- 长文本
content TEXT                -- 内容字段

-- 数值类型
price DECIMAL(18,8)         -- 金额（精确到分）
count INTEGER                -- 计数
weight DECIMAL(8,2)          -- 权重
rating DECIMAL(3,1)          -- 评分

-- 时间类型
create_time TIMESTAMPTZ       -- 创建时间
update_time TIMESTAMPTZ       -- 更新时间
due_time TIMESTAMPTZ          -- 截止时间

-- 布尔类型
is_active BOOLEAN DEFAULT TRUE
is_deleted BOOLEAN DEFAULT FALSE
is_enabled BOOLEAN DEFAULT TRUE
is_required BOOLEAN DEFAULT FALSE

-- JSON类型
metadata JSONB DEFAULT '{}'     -- 元数据
properties JSONB DEFAULT '{}'    -- 属性字段
config JSONB DEFAULT '{}'       -- 配置字段

-- 数组类型
tags TEXT[] DEFAULT '{}'          -- 标签数组
roles VARCHAR(64)[] DEFAULT '{}' -- 角色数组
```

### 特殊数据类型
```sql
-- 编码字段
code VARCHAR(64) UNIQUE NOT NULL  -- 编码，唯一约束

-- 枚举字段
status VARCHAR(32) DEFAULT 'active'  -- 状态，业务定义枚举值

-- 大文本字段
content TEXT                    -- 内容，无长度限制
description TEXT               -- 描述，无长度限制

-- 时间戳字段
timestamp BIGINT                -- Unix时间戳（可选）

-- 哈希字段
content_hash VARCHAR(64)          -- 内容哈希值

-- 版本字段
version INT DEFAULT 1            -- 版本号

-- 权重字段
weight DECIMAL(5,2) DEFAULT 1.0  -- 权重，精确到小数点后2位

-- 百分比字段
percentage DECIMAL(5,2) DEFAULT 0.0 -- 百分比，精确到小数点后2位
```

## 📋 数据完整性约束

### 基础约束
```sql
-- 非空约束
name VARCHAR(255) NOT NULL,
create_time TIMESTAMPTZ NOT NULL DEFAULT NOW(),

-- 唯一约束
CONSTRAINT uk_user_username UNIQUE (username),
CONSTRAINT uk_tenant_name UNIQUE (tenant_id, name),

-- 检查约束
CONSTRAINT chk_priority CHECK (priority IN ('P0', 'P1', 'P2', 'P3')),
CONSTRAINT chk_status CHECK (status IN ('active', 'inactive', 'deleted')),
CONSTRAINT chk_price CHECK (price >= 0),
CONSTRAINT chk_rating CHECK (rating >= 0 AND rating <= 10),

-- 外键约束
CONSTRAINT fk_user_tenant_id
    FOREIGN KEY (tenant_id) REFERENCES tenant(id)
    ON DELETE RESTRICT ON UPDATE CASCADE,

-- 默认值约束
is_active BOOLEAN DEFAULT TRUE,
create_time TIMESTAMPTZ DEFAULT NOW(),
status VARCHAR(32) DEFAULT 'active'
```

### 业务约束
```sql
-- 状态约束示例
CREATE TABLE task_item (
    -- ... 其他字段
    status VARCHAR(32) DEFAULT 'todo',

    CONSTRAINT chk_task_status
        CHECK (status IN ('todo', 'in_progress', 'completed', 'failed', 'blocked', 'cancelled'))
);

-- 优先级约束示例
CREATE TABLE requirement (
    -- ... 其他字段
    priority VARCHAR(8) DEFAULT 'P2',

    CONSTRAINT chk_requirement_priority
        CHECK (priority IN ('P0', 'P1', 'P2', 'P3'))
);

-- 数值范围约束示例
CREATE TABLE user_rating (
    -- ... 其他字段
    rating DECIMAL(3,1) DEFAULT 0.0,

    CONSTRAINT chk_user_rating_range
        CHECK (rating >= 0.0 AND rating <= 10.0)
);
```

## 🔒 安全设计标准

### 权限控制
```sql
-- 租户隔离
tenant_id BIGINT NOT NULL DEFAULT 0,

-- 数据访问权限（基于应用层控制）
-- 数据库层面不实现行级安全，依赖应用层权限控制

-- 敏感数据脱敏（在应用层实现）
-- 数据库层面存储原始数据
```

### 数据加密
```sql
-- 敏感字段加密（在应用层实现）
-- 数据库层面存储加密后的数据

-- 例如：手机号、邮箱、身份证等敏感信息
encrypted_phone VARCHAR(255),  -- 存储加密后的手机号
encrypted_email VARCHAR(255),  -- 存储加密后的邮箱
```

### 审计要求
```sql
-- 审计日志表
CREATE TABLE audit_log (
    -- ... 审计字段

    -- 不可修改（应用层控制）
    -- 数据库层面通过触发器保证完整性
);

-- 触发器示例
CREATE OR REPLACE FUNCTION audit_trigger_function()
RETURNS TRIGGER AS $$
BEGIN
    -- 插入审计记录
    INSERT INTO audit_log (tenant_id, user_id, action, ...)
    VALUES (NEW.tenant_id, NEW.update_user_id, 'UPDATE', ...);

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 创建触发器
CREATE TRIGGER audit_trigger
AFTER UPDATE ON target_table
FOR EACH ROW
EXECUTE FUNCTION audit_trigger_function();
```

## 📈 性能优化标准

### 查询优化
```sql
-- 避免SELECT *
-- 只选择需要的字段

-- 避免在WHERE子句中使用函数
-- 错误：WHERE UPPER(name) = 'TEST'
-- 正确：WHERE name = 'TEST' AND status = 'active'

-- 使用索引优化查询
-- 确保WHERE条件中使用索引字段

-- 使用LIMIT限制结果集
-- 避免无限制的查询

-- 使用EXISTS代替IN
-- 当子查询结果较小时
```

### 分区表设计
```sql
-- 时间分区表（按月分区）
CREATE TABLE audit_log (
    -- ... 字段定义
    create_time TIMESTAMPTZ NOT NULL DEFAULT NOW()
) PARTITION BY RANGE (create_time);

-- 创建分区
CREATE TABLE audit_log_y2024m01 PARTITION OF audit_log
    FOR VALUES FROM ('2024-01-01') TO ('2024-02-01');
CREATE TABLE audit_log_y2024m02 PARTITION OF audit_log
    FOR VALUES FROM ('2024-02-01') TO ('2024-03-01');

-- 自动分区管理
-- 定期创建新分区，删除旧分区
```

### 缓存策略
```sql
-- 应用层缓存热点数据
-- 数据库层面使用查询缓存

-- 物化视图（Materialized View）
CREATE MATERIALIZED VIEW mv_user_summary AS
SELECT
    tenant_id,
    COUNT(*) as user_count,
    status,
    MAX(create_time) as latest_time
FROM user
WHERE is_deleted = false
GROUP BY tenant_id, status;

-- 定期刷新物化视图
CREATE OR REPLACE FUNCTION refresh_materialized_views()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW mv_user_summary;
    -- 刷新其他物化视图...
END;
$$ LANGUAGE plpgsql;

-- 设置定时任务
-- 使用PostgreSQL的pg_cron扩展或其他调度工具
```

## 🛠️ 数据库版本管理

### 迁移脚本标准
```sql
-- 迁移脚本命名格式
-- V{version}__{description}.sql
-- 版本号：001, 002, 003...
-- 描述：简短描述变更内容

-- 示例
-- 001__create_initial_tables.sql
-- 002__add_user_table_indexes.sql
-- 003__add_audit_log_table.sql
-- 004__add_tenant_isolation.sql

-- 迁移脚本模板
-- V{version}__{description}.sql
-- ============================================
-- Migration {version}: {description}
-- Author: {author}
-- Date: {date}
-- ============================================

-- 1. 新增表
CREATE TABLE example_table (
    -- 表结构
);

-- 2. 修改表结构
ALTER TABLE existing_table
ADD COLUMN new_column VARCHAR(255);

-- 3. 创建索引
CREATE INDEX idx_table_column ON table(column);

-- 4. 添加约束
ALTER TABLE table
ADD CONSTRAINT chk_column CHECK (column > 0);

-- 5. 数据迁移
UPDATE table SET column = 'default_value' WHERE column IS NULL;

-- 6. 创建触发器
CREATE OR REPLACE FUNCTION trigger_function()
-- 触发器实现

-- 7. 删除废弃对象
DROP TABLE IF EXISTS deprecated_table;

-- ============================================
-- Migration end
```

### 版本控制
```sql
-- 版本控制表
CREATE TABLE schema_version (
    version VARCHAR(16) PRIMARY KEY,
    description TEXT,
    applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    applied_by VARCHAR(100)
);

-- 初始化版本
INSERT INTO schema_version (version, description, applied_by)
VALUES ('001', 'Initial schema creation', 'system');
```

## 📚 文档标准

### 表设计文档模板
```markdown
# {table_name} 表设计文档

## 概述
{table_description}

## 表结构

### 字段说明
| 字段名 | 类型 | 约束 | 默认值 | 说明 |
|--------|------|------|--------|------|
| id | BIGSERIAL | PRIMARY KEY | 自增 | 主键ID |
| tenant_id | BIGINT | NOT NULL | 0 | 租户ID |
| ... | ... | ... | ... | ... |

## 索引

### 索引列表
| 索引名 | 类型 | 字段 | 用途 |
|--------|------|------|------|
| idx_table_tenant_id | btree | tenant_id | 租户隔离查询 |
| uk_table_code | unique | code | 编码唯一性约束 |
| ... | ... | ... | ... |

## 约束
- **主键约束**: id
- **唯一约束**: tenant_id + code
- **外键约束**: tenant_id → tenant(id)
- **检查约束**: status IN ('active', 'inactive', 'deleted')

## 使用示例

### 插入数据
```sql
INSERT INTO {table_name} (tenant_id, code, name, description)
VALUES (1, 'TEST_001', '测试项目', '测试项目描述');
```

### 查询数据
```sql
SELECT id, code, name, description
FROM {table_name}
WHERE tenant_id = 1
  AND status = 'active';
```

## 注意事项
- 所有操作都应该包含tenant_id进行租户隔离
- 删除操作使用软删除（is_deleted = 1）
- 审计字段会自动更新，无需手动设置
```

这个数据库设计标准和模板为整个AI执行平台提供了统一的数据库设计规范，确保数据模型的一致性、完整性和性能优化。