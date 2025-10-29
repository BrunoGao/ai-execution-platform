-- 需求创建和管理系统数据库表结构
-- 版本: 1.0
-- 创建时间: 2025-10-30
-- 描述: 基于REQ-EPIC-TASK-001需求管理系统的完整数据模型

-- 启用必要的扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- =====================================
-- 项目表
-- =====================================
CREATE TABLE projects (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    name VARCHAR(255) NOT NULL,
    code VARCHAR(32) UNIQUE NOT NULL, -- 如 AI-EXECUTION-PLATFORM
    description TEXT,

    -- 项目配置
    is_active BOOLEAN DEFAULT TRUE,
    visibility VARCHAR(20) DEFAULT 'internal', -- 'public', 'internal', 'private'
    requirement_code_prefix VARCHAR(16) DEFAULT 'REQ', -- 需求编号前缀

    -- 工作流配置
    workflow_id BIGINT, -- 关联工作流配置

    -- 配额限制
    max_requirements INTEGER DEFAULT 10000,
    max_attachment_size_mb INTEGER DEFAULT 100,
    max_total_attachments_gb INTEGER DEFAULT 10,

    -- 元数据
    metadata JSONB DEFAULT '{}',
    settings JSONB DEFAULT '{}', -- 项目级设置

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT
);

-- =====================================
-- 需求主表
-- =====================================
CREATE TABLE requirements (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    project_id BIGINT NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    code VARCHAR(32) UNIQUE, -- 如 REQ-2025-000123
    title VARCHAR(255) NOT NULL,
    content_md TEXT NOT NULL,
    content_html TEXT, -- 预渲染HTML，供列表预览

    -- 状态管理
    state VARCHAR(32) NOT NULL DEFAULT 'draft',
    priority VARCHAR(8) NOT NULL DEFAULT 'P2', -- P0, P1, P2, P3, P4
    status VARCHAR(32) DEFAULT 'open', -- open, closed, archived

    -- 分配管理
    assignee_id BIGINT,
    reporter_id BIGINT NOT NULL,
    reviewer_ids BIGINT[] DEFAULT '{}',

    -- 协作管理
    tags TEXT[] DEFAULT '{}',
    watchers BIGINT[] DEFAULT '{}',
    mentions BIGINT[] DEFAULT '{}', -- 被@的用户ID

    -- 版本控制
    version_no INT NOT NULL DEFAULT 1, -- 乐观锁版本号
    draft_version_no INT DEFAULT 1, -- 草稿版本号

    -- 时间管理
    start_date DATE,
    due_date DATE,
    estimated_hours INTEGER,
    actual_hours INTEGER,

    -- 关联关系
    parent_id BIGINT REFERENCES requirements(id),
    epic_id BIGINT REFERENCES requirements(id),
    depends_on BIGINT[] DEFAULT '{}',
    blocks BIGINT[] DEFAULT '{}',

    -- 复杂度和规模
    story_points INTEGER DEFAULT 0,
    complexity VARCHAR(20) DEFAULT 'medium', -- 'low', 'medium', 'high', 'very_high'
    size VARCHAR(20) DEFAULT 'medium', -- 'xs', 's', 'm', 'l', 'xl'

    -- 质量指标
    acceptance_criteria TEXT,
    definition_of_done TEXT,
    test_cases TEXT[] DEFAULT '{}',

    -- 附件统计
    attachment_count INTEGER DEFAULT 0,
    total_attachment_size BIGINT DEFAULT 0,

    -- 协作统计
    comment_count INTEGER DEFAULT 0,
    view_count INTEGER DEFAULT 0,
    edit_count INTEGER DEFAULT 0,

    -- 元数据和设置
    metadata JSONB DEFAULT '{}',
    settings JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT,
    closed_at TIMESTAMPTZ,
    closed_by BIGINT
);

-- 索引
CREATE INDEX idx_requirements_project_state ON requirements(project_id, state);
CREATE INDEX idx_requirements_assignee ON requirements(assignee_id) WHERE assignee_id IS NOT NULL;
CREATE INDEX idx_requirements_reporter ON requirements(reporter_id);
CREATE INDEX idx_requirements_priority ON requirements(priority);
CREATE INDEX idx_requirements_tags ON requirements USING GIN (tags);
CREATE INDEX idx_requirements_watchers ON requirements USING GIN (watchers);
CREATE INDEX idx_requirements_created_at ON requirements(created_at DESC);
CREATE INDEX idx_requirements_updated_at ON requirements(updated_at DESC);
CREATE INDEX idx_requirements_due_date ON requirements(due_date) WHERE due_date IS NOT NULL;
CREATE INDEX idx_requirements_epic ON requirements(epic_id) WHERE epic_id IS NOT NULL;
CREATE INDEX idx_requirements_parent ON requirements(parent_id) WHERE parent_id IS NOT NULL;

-- 全文搜索索引
CREATE INDEX idx_requirements_search ON requirements USING GIN (
    to_tsvector('chinese', title || ' ' || content_md)
);

-- =====================================
-- 需求版本快照表
-- =====================================
CREATE TABLE requirement_versions (
    id BIGSERIAL PRIMARY KEY,

    -- 版本信息
    req_id BIGINT NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
    version_no INT NOT NULL,
    title VARCHAR(255) NOT NULL,
    content_md TEXT NOT NULL,
    content_html TEXT,
    state VARCHAR(32) NOT NULL,
    priority VARCHAR(8) NOT NULL,
    assignee_id BIGINT,
    tags TEXT[] DEFAULT '{}',
    metadata JSONB DEFAULT '{}',

    -- 差异信息
    change_summary TEXT,
    changed_fields TEXT[] DEFAULT '{}',
    diff_json JSONB, -- 结构化差异数据，用于前端渲染

    -- 创建信息
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,
    change_reason TEXT,

    -- 唯一约束
    UNIQUE(req_id, version_no)
);

-- 索引
CREATE INDEX idx_req_versions_req_id ON requirement_versions(req_id, version_no DESC);
CREATE INDEX idx_req_versions_created_at ON requirement_versions(created_at DESC);
CREATE INDEX idx_req_versions_created_by ON requirement_versions(created_by);

-- =====================================
-- 状态转移与审批记录表
-- =====================================
CREATE TABLE requirement_transitions (
    id BIGSERIAL PRIMARY KEY,

    -- 转移信息
    req_id BIGINT NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
    from_state VARCHAR(32) NOT NULL,
    to_state VARCHAR(32) NOT NULL,

    -- 执行者信息
    actor_id BIGINT NOT NULL,
    actor_role VARCHAR(32) NOT NULL, -- 'owner', 'pm', 'reviewer', 'contributor', 'viewer'

    -- 审批信息
    approved BOOLEAN,
    approver_id BIGINT,
    approval_comment TEXT,
    approved_at TIMESTAMPTZ,

    -- 转移原因和条件
    reason TEXT,
    reason_category VARCHAR(64), -- 'workflow', 'manual', 'automatic', 'escalation'
    conditions_met JSONB DEFAULT '{}',

    -- 关联的工作流规则
    workflow_rule_id BIGINT,

    -- 附件和评论
    comment TEXT,
    attachment_ids BIGINT[] DEFAULT '{}',

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_req_transitions_req_id ON requirement_transitions(req_id, created_at DESC);
CREATE INDEX idx_req_transitions_actor ON requirement_transitions(actor_id, created_at DESC);
CREATE INDEX idx_req_transitions_state ON requirement_transitions(from_state, to_state);
CREATE INDEX idx_req_transitions_workflow_rule ON requirement_transitions(workflow_rule_id) WHERE workflow_rule_id IS NOT NULL;

-- =====================================
-- 评论表
-- =====================================
CREATE TABLE requirement_comments (
    id BIGSERIAL PRIMARY KEY,

    -- 评论信息
    req_id BIGINT NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
    parent_id BIGINT REFERENCES requirement_comments(id), -- 支持回复

    -- 内容信息
    content_md TEXT NOT NULL,
    content_html TEXT,

    -- 作者信息
    author_id BIGINT NOT NULL,
    author_name VARCHAR(255) NOT NULL,
    author_avatar VARCHAR(255),

    -- 提及信息
    mentions BIGINT[] DEFAULT '{}', -- @的用户ID列表
    mention_emails TEXT[] DEFAULT '{}', -- 提及的邮箱

    -- 编辑信息
    is_edited BOOLEAN DEFAULT FALSE,
    edited_at TIMESTAMPTZ,
    edited_by BIGINT,

    -- 状态信息
    is_deleted BOOLEAN DEFAULT FALSE,
    deleted_at TIMESTAMPTZ,
    deleted_by BIGINT,

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_req_comments_req_id ON requirement_comments(req_id, created_at DESC);
CREATE INDEX idx_req_comments_author ON requirement_comments(author_id, created_at DESC);
CREATE INDEX idx_req_comments_parent ON requirement_comments(parent_id) WHERE parent_id IS NOT NULL;
CREATE INDEX idx_req_comments_mentions ON requirement_comments USING GIN (mentions);
CREATE INDEX idx_req_comments_deleted ON requirement_comments(is_deleted, created_at) WHERE is_deleted = TRUE;

-- =====================================
-- 附件表
-- =====================================
CREATE TABLE requirement_attachments (
    id BIGSERIAL PRIMARY KEY,

    -- 关联信息
    req_id BIGINT NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
    comment_id BIGINT REFERENCES requirement_comments(id), -- 评论附件

    -- 文件信息
    object_key TEXT NOT NULL, -- MinIO存储key
    filename TEXT NOT NULL,
    original_filename TEXT NOT NULL,
    mime VARCHAR(128) NOT NULL,
    size_bytes BIGINT NOT NULL,

    -- 安全扫描
    av_scanned BOOLEAN DEFAULT FALSE,
    av_result VARCHAR(32) DEFAULT 'unknown', -- 'clean', 'infected', 'blocked', 'error'
    av_scan_time TIMESTAMPTZ,
    av_engine VARCHAR(64) DEFAULT 'clamav',
    av_signature TEXT,

    -- 敏感信息检测
    sensitive_data_detected BOOLEAN DEFAULT FALSE,
    sensitive_data_types TEXT[] DEFAULT '{}', -- ['email', 'phone', 'id_card', 'credit_card']
    data_masked BOOLEAN DEFAULT FALSE,

    -- 预览信息
    thumbnail_key TEXT, -- 缩略图存储key
    preview_available BOOLEAN DEFAULT FALSE,
    preview_data JSONB,

    -- 上传信息
    uploaded_by BIGINT NOT NULL,
    uploaded_by_name VARCHAR(255) NOT NULL,
    upload_ip INET,

    -- 下载统计
    download_count INTEGER DEFAULT 0,
    last_downloaded_at TIMESTAMPTZ,
    last_downloaded_by BIGINT,

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_req_attachments_req_id ON requirement_attachments(req_id, created_at DESC);
CREATE INDEX idx_req_attachments_comment_id ON requirement_attachments(comment_id) WHERE comment_id IS NOT NULL;
CREATE INDEX idx_req_attachments_uploaded_by ON requirement_attachments(uploaded_by, created_at DESC);
CREATE INDEX idx_req_attachments_av_result ON requirement_attachments(av_result, av_scanned);
CREATE INDEX idx_req_attachments_mime ON requirement_attachments(mime);
CREATE INDEX idx_req_attachments_size ON requirement_attachments(size_bytes);

-- =====================================
-- 工作流配置表
-- =====================================
CREATE TABLE workflows (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    name VARCHAR(255) NOT NULL,
    description TEXT,
    version VARCHAR(32) DEFAULT '1.0',
    is_default BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,

    -- 状态定义
    states JSONB NOT NULL DEFAULT '{}', -- 状态定义JSON
    transitions JSONB NOT NULL DEFAULT '{}', -- 转移规则JSON
    permissions JSONB NOT NULL DEFAULT '{}', -- 权限配置JSON

    -- 适用范围
    applies_to JSONB DEFAULT '{}', -- 适用项目、角色等

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT
);

-- 插入默认工作流
INSERT INTO workflows (name, description, is_default, states, transitions, permissions, created_by) VALUES
(
    'Default Requirement Workflow',
    '默认需求管理工作流',
    TRUE,
    '{
        "draft": {
            "name": "草稿",
            "description": "需求初始状态",
            "color": "#6c757d",
            "category": "initial"
        },
        "review": {
            "name": "评审中",
            "description": "需求正在评审",
            "color": "#ffc107",
            "category": "active"
        },
        "in_progress": {
            "name": "进行中",
            "description": "需求正在开发",
            "color": "#17a2b8",
            "category": "active"
        },
        "in_acceptance": {
            "name": "验收中",
            "description": "需求正在验收",
            "color": "#6f42c1",
            "category": "active"
        },
        "done": {
            "name": "已完成",
            "description": "需求已完成",
            "color": "#28a745",
            "category": "final"
        },
        "closed": {
            "name": "已关闭",
            "description": "需求已关闭",
            "color": "#dc3545",
            "category": "final"
        }
    }',
    '{
        "draft_to_review": {
            "from": "draft",
            "to": "review",
            "permissions": ["reporter", "pm"],
            "conditions": {},
            "actions": ["notify_reviewers"]
        },
        "review_to_in_progress": {
            "from": "review",
            "to": "in_progress",
            "permissions": ["reviewer", "pm"],
            "conditions": {
                "min_approvals": 1,
                "approval_rate": 0.5
            },
            "actions": ["notify_assignee"]
        },
        "in_progress_to_in_acceptance": {
            "from": "in_progress",
            "to": "in_acceptance",
            "permissions": ["assignee", "pm"],
            "conditions": {},
            "actions": ["notify_pm"]
        },
        "in_acceptance_to_done": {
            "from": "in_acceptance",
            "to": "done",
            "permissions": ["pm", "owner"],
            "conditions": {
                "all_tests_passed": true
            },
            "actions": ["notify_stakeholders"]
        },
        "draft_to_closed": {
            "from": "draft",
            "to": "closed",
            "permissions": ["owner", "pm"],
            "conditions": {},
            "actions": []
        },
        "in_progress_to_review": {
            "from": "in_progress",
            "to": "review",
            "permissions": ["pm", "reviewer"],
            "conditions": {},
            "actions": ["notify_reviewers"]
        }
    }',
    '{
        "owner": {
            "description": "项目所有者",
            "permissions": ["create", "read", "update", "delete", "assign", "close", "approve"]
        },
        "pm": {
            "description": "项目经理",
            "permissions": ["create", "read", "update", "assign", "close", "approve"]
        },
        "reviewer": {
            "description": "评审员",
            "permissions": ["read", "review", "approve", "comment"]
        },
        "contributor": {
            "description": "贡献者",
            "permissions": ["read", "update_assigned", "comment", "attach"]
        },
        "viewer": {
            "description": "查看者",
            "permissions": ["read", "comment"]
        }
    }',
    1
);

-- =====================================
-- 需求关注表
-- =====================================
CREATE TABLE requirement_watchers (
    id BIGSERIAL PRIMARY KEY,

    -- 关注信息
    req_id BIGINT NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
    user_id BIGINT NOT NULL,

    -- 关注类型
    watch_type VARCHAR(20) DEFAULT 'watching', -- 'watching', 'participating', 'mentioned'

    -- 通知设置
    notify_on_state_change BOOLEAN DEFAULT TRUE,
    notify_on_comment BOOLEAN DEFAULT TRUE,
    notify_on_assignment BOOLEAN DEFAULT TRUE,
    notify_on_mention BOOLEAN DEFAULT TRUE,

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,

    UNIQUE(req_id, user_id)
);

-- 索引
CREATE INDEX idx_req_watchers_req_id ON requirement_watchers(req_id);
CREATE INDEX idx_req_watchers_user_id ON requirement_watchers(user_id);
CREATE INDEX idx_req_watchers_type ON requirement_watchers(watch_type);

-- =====================================
-- 需求标签表
-- =====================================
CREATE TABLE requirement_tags (
    id BIGSERIAL PRIMARY KEY,

    -- 标签信息
    name VARCHAR(64) NOT NULL,
    color VARCHAR(7) DEFAULT '#007bff', -- 十六进制颜色
    description TEXT,

    -- 项目归属
    project_id BIGINT REFERENCES projects(id) ON DELETE CASCADE,

    -- 标签分类
    category VARCHAR(32), -- 'priority', 'type', 'component', 'status', 'custom'

    -- 使用统计
    usage_count INTEGER DEFAULT 0,

    -- 标签设置
    is_system BOOLEAN DEFAULT FALSE, -- 系统标签
    is_active BOOLEAN DEFAULT TRUE,

    -- 权限控制
    can_create_by JSONB DEFAULT '[]', -- 可创建此标签的角色
    can_assign_by JSONB DEFAULT '[]', -- 可分配此标签的角色

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT,

    UNIQUE(project_id, name)
);

-- 插入默认标签
INSERT INTO requirement_tags (name, color, description, category, is_system, created_by) VALUES
('urgent', '#dc3545', '紧急需求', 'priority', TRUE, 1),
('bug', '#dc3545', '缺陷修复', 'type', TRUE, 1),
('feature', '#28a745', '新功能', 'type', TRUE, 1),
('enhancement', '#17a2b8', '功能增强', 'type', TRUE, 1),
('documentation', '#6c757d', '文档相关', 'type', TRUE, 1),
('frontend', '#007bff', '前端组件', 'component', TRUE, 1),
('backend', '#6f42c1', '后端服务', 'component', TRUE, 1),
('infrastructure', '#fd7e14', '基础设施', 'component', TRUE, 1);

-- =====================================
-- 需求搜索历史表
-- =====================================
CREATE TABLE requirement_search_history (
    id BIGSERIAL PRIMARY KEY,

    -- 搜索信息
    user_id BIGINT NOT NULL,
    project_id BIGINT REFERENCES projects(id) ON DELETE CASCADE,

    -- 搜索条件
    query TEXT NOT NULL,
    filters JSONB DEFAULT '{}', -- 过滤条件
    sort_by VARCHAR(32) DEFAULT 'updated_at',
    sort_order VARCHAR(4) DEFAULT 'DESC',

    -- 搜索结果
    result_count INTEGER DEFAULT 0,
    search_time_ms INTEGER, -- 搜索耗时

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_req_search_history_user ON requirement_search_history(user_id, created_at DESC);
CREATE INDEX idx_req_search_history_project ON requirement_search_history(project_id, created_at DESC);
CREATE INDEX idx_req_search_history_query ON requirement_search_history(query);

-- =====================================
-- 需求活动日志表
-- =====================================
CREATE TABLE requirement_activities (
    id BIGSERIAL PRIMARY KEY,

    -- 关联信息
    req_id BIGINT NOT NULL REFERENCES requirements(id) ON DELETE CASCADE,
    user_id BIGINT NOT NULL,

    -- 活动信息
    activity_type VARCHAR(32) NOT NULL, -- 'created', 'updated', 'assigned', 'commented', 'state_changed', 'attachment_added'
    activity_data JSONB DEFAULT '{}', -- 活动详细数据

    -- 描述信息
    title VARCHAR(255) NOT NULL,
    description TEXT,

    -- 关联对象
    comment_id BIGINT REFERENCES requirement_comments(id),
    attachment_id BIGINT REFERENCES requirement_attachments(id),

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_req_activities_req_id ON requirement_activities(req_id, created_at DESC);
CREATE INDEX idx_req_activities_user ON requirement_activities(user_id, created_at DESC);
CREATE INDEX idx_req_activities_type ON requirement_activities(activity_type, created_at DESC);

-- =====================================
-- 需求模板表
-- =====================================
CREATE TABLE requirement_templates (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    name VARCHAR(255) NOT NULL,
    description TEXT,

    -- 项目归属
    project_id BIGINT REFERENCES projects(id) ON DELETE CASCADE,

    -- 模板内容
    title_template TEXT,
    content_template TEXT NOT NULL,
    acceptance_criteria_template TEXT,

    -- 默认设置
    default_priority VARCHAR(8) DEFAULT 'P2',
    default_assignee_id BIGINT,
    default_tags TEXT[] DEFAULT '{}',

    -- 模板分类
    category VARCHAR(64), -- 'bug', 'feature', 'task', 'story', 'epic'

    -- 使用统计
    usage_count INTEGER DEFAULT 0,

    -- 模板设置
    is_active BOOLEAN DEFAULT TRUE,
    is_system BOOLEAN DEFAULT FALSE,

    -- 权限控制
    can_use_by JSONB DEFAULT '[]',

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT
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
CREATE TRIGGER update_requirements_updated_at BEFORE UPDATE ON requirements FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_projects_updated_at BEFORE UPDATE ON projects FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_workflows_updated_at BEFORE UPDATE ON workflows FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_requirement_comments_updated_at BEFORE UPDATE ON requirement_comments FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_requirement_attachments_updated_at BEFORE UPDATE ON requirement_attachments FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_requirement_tags_updated_at BEFORE UPDATE ON requirement_tags FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_requirement_templates_updated_at BEFORE UPDATE ON requirement_templates FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 需求版本快照触发器函数
CREATE OR REPLACE FUNCTION create_requirement_version_snapshot()
RETURNS TRIGGER AS $$
BEGIN
    -- 只在重要变更时创建版本快照
    IF TG_OP = 'UPDATE' AND (
        OLD.title IS DISTINCT FROM NEW.title OR
        OLD.content_md IS DISTINCT FROM NEW.content_md OR
        OLD.state IS DISTINCT FROM NEW.state OR
        OLD.priority IS DISTINCT FROM NEW.priority OR
        OLD.assignee_id IS DISTINCT FROM NEW.assignee_id OR
        OLD.tags IS DISTINCT FROM NEW.tags
    ) THEN
        INSERT INTO requirement_versions (
            req_id,
            version_no,
            title,
            content_md,
            content_html,
            state,
            priority,
            assignee_id,
            tags,
            change_summary,
            changed_fields,
            created_by
        ) VALUES (
            NEW.id,
            NEW.version_no,
            NEW.title,
            NEW.content_md,
            NEW.content_html,
            NEW.state,
            NEW.priority,
            NEW.assignee_id,
            NEW.tags,
            CASE
                WHEN OLD.title IS DISTINCT FROM NEW.title THEN '标题变更'
                WHEN OLD.content_md IS DISTINCT FROM NEW.content_md THEN '内容变更'
                WHEN OLD.state IS DISTINCT FROM NEW.state THEN '状态变更'
                ELSE '字段变更'
            END,
            ARRAY(
                SELECT unnest(ARRAY[
                    CASE WHEN OLD.title IS DISTINCT FROM NEW.title THEN 'title' END,
                    CASE WHEN OLD.content_md IS DISTINCT FROM NEW.content_md THEN 'content_md' END,
                    CASE WHEN OLD.state IS DISTINCT FROM NEW.state THEN 'state' END,
                    CASE WHEN OLD.priority IS DISTINCT FROM NEW.priority THEN 'priority' END,
                    CASE WHEN OLD.assignee_id IS DISTINCT FROM NEW.assignee_id THEN 'assignee_id' END
                ])
            ) WHERE value IS NOT NULL,
            NEW.updated_by
        );
    END IF;

    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 创建版本快照触发器
CREATE TRIGGER create_requirement_version_trigger
    AFTER INSERT OR UPDATE ON requirements
    FOR EACH ROW
    EXECUTE FUNCTION create_requirement_version_snapshot();

-- 生成需求编号函数
CREATE OR REPLACE FUNCTION generate_requirement_code()
RETURNS TRIGGER AS $$
DECLARE
    project_code TEXT;
    sequence_num INTEGER;
    new_code TEXT;
BEGIN
    -- 获取项目代码
    SELECT code INTO project_code FROM projects WHERE id = NEW.project_id;

    -- 生成序列号 (年份 + 序列号)
    SELECT COALESCE(MAX(CAST(SUBSTRING(code FROM '\d+$') AS INTEGER)), 0) + 1
    INTO sequence_num
    FROM requirements
    WHERE project_id = NEW.project_id
      AND code ~ CONCAT(project_code, '-\d{4}-\d+$');

    -- 生成新编号
    new_code := project_code || '-' || TO_CHAR(EXTRACT(YEAR FROM NOW()), 'FM0000') || '-' || LPAD(sequence_num::TEXT, 6, '0');

    NEW.code := new_code;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- 创建需求编号生成触发器
CREATE TRIGGER generate_requirement_code_trigger
    BEFORE INSERT ON requirements
    FOR EACH ROW
    WHEN (NEW.code IS NULL)
    EXECUTE FUNCTION generate_requirement_code();

-- 统计信息更新函数
CREATE OR REPLACE FUNCTION update_requirement_stats()
RETURNS TRIGGER AS $$
BEGIN
    -- 更新需求统计信息
    IF TG_OP = 'INSERT' THEN
        UPDATE requirements SET
            comment_count = comment_count + 1,
            updated_at = NOW()
        WHERE id = NEW.req_id;
    ELSIF TG_OP = 'UPDATE' AND OLD.is_deleted = FALSE AND NEW.is_deleted = TRUE THEN
        UPDATE requirements SET
            comment_count = GREATEST(comment_count - 1, 0),
            updated_at = NOW()
        WHERE id = NEW.req_id;
    END IF;

    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

-- 创建统计更新触发器
CREATE TRIGGER update_requirement_stats_trigger
    AFTER INSERT OR UPDATE ON requirement_comments
    FOR EACH ROW
    EXECUTE FUNCTION update_requirement_stats();

-- 附件统计更新函数
CREATE OR REPLACE FUNCTION update_attachment_stats()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        UPDATE requirements SET
            attachment_count = attachment_count + 1,
            total_attachment_size = total_attachment_size + NEW.size_bytes,
            updated_at = NOW()
        WHERE id = NEW.req_id;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE requirements SET
            attachment_count = GREATEST(attachment_count - 1, 0),
            total_attachment_size = GREATEST(total_attachment_size - OLD.size_bytes, 0),
            updated_at = NOW()
        WHERE id = OLD.req_id;
    END IF;

    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

-- 创建附件统计触发器
CREATE TRIGGER update_attachment_stats_trigger
    AFTER INSERT OR DELETE ON requirement_attachments
    FOR EACH ROW
    EXECUTE FUNCTION update_attachment_stats();

-- =====================================
-- 视图定义
-- =====================================

-- 需求列表视图
CREATE VIEW v_requirements_list AS
SELECT
    r.id,
    r.code,
    r.title,
    r.state,
    r.priority,
    r.project_id,
    p.name as project_name,
    r.assignee_id,
    r.reporter_id,
    r.tags,
    r.created_at,
    r.updated_at,
    r.due_date,
    r.story_points,
    r.comment_count,
    r.attachment_count,
    r.view_count,
    r.content_html,
    -- 状态信息
    w.name as workflow_name,
    -- 分配信息
    assignee.username as assignee_name,
    assignee.full_name as assignee_full_name,
    reporter.username as reporter_name,
    reporter.full_name as reporter_full_name
FROM requirements r
JOIN projects p ON r.project_id = p.id
LEFT JOIN workflows w ON p.workflow_id = w.id
LEFT JOIN users assignee ON r.assignee_id = assignee.id
LEFT JOIN users reporter ON r.reporter_id = reporter.id;

-- 需求统计视图
CREATE VIEW v_requirements_stats AS
SELECT
    project_id,
    COUNT(*) as total_requirements,
    COUNT(*) FILTER (WHERE state = 'draft') as draft_count,
    COUNT(*) FILTER (WHERE state = 'review') as review_count,
    COUNT(*) FILTER (WHERE state = 'in_progress') as in_progress_count,
    COUNT(*) FILTER (WHERE state = 'in_acceptance') as in_acceptance_count,
    COUNT(*) FILTER (WHERE state = 'done') as done_count,
    COUNT(*) FILTER (WHERE state = 'closed') as closed_count,
    COUNT(*) FILTER (WHERE priority = 'P0') as p0_count,
    COUNT(*) FILTER (WHERE priority = 'P1') as p1_count,
    COUNT(*) FILTER (WHERE priority = 'P2') as p2_count,
    COUNT(*) FILTER (WHERE priority = 'P3') as p3_count,
    COUNT(*) FILTER (WHERE priority = 'P4') as p4_count,
    AVG(story_points) FILTER (WHERE story_points > 0) as avg_story_points,
    SUM(estimated_hours) FILTER (WHERE estimated_hours > 0) as total_estimated_hours,
    SUM(actual_hours) FILTER (WHERE actual_hours > 0) as total_actual_hours
FROM requirements
GROUP BY project_id;

-- 用户需求活动视图
CREATE VIEW v_user_activities AS
SELECT
    a.user_id,
    u.username,
    u.full_name,
    a.req_id,
    r.title as requirement_title,
    r.project_id,
    p.name as project_name,
    a.activity_type,
    a.title as activity_title,
    a.description as activity_description,
    a.created_at
FROM requirement_activities a
JOIN requirements r ON a.req_id = r.id
JOIN projects p ON r.project_id = p.id
JOIN users u ON a.user_id = u.id
ORDER BY a.created_at DESC;

-- =====================================
-- 数据库注释
-- =====================================

COMMENT ON TABLE requirements IS '需求主表，存储需求的基本信息和状态';
COMMENT ON COLUMN requirements.version_no IS '乐观锁版本号，用于并发控制';
COMMENT ON COLUMN requirements.code IS '需求编号，格式：项目代码-年份-6位序列号';
COMMENT ON COLUMN requirements.watchers IS '关注此需求的用户ID数组';
COMMENT ON COLUMN requirements.mentions IS '被@提及的用户ID数组';

COMMENT ON TABLE requirement_versions IS '需求版本快照表，记录需求的历史版本';
COMMENT ON COLUMN requirement_versions.diff_json IS '结构化差异数据，用于前端渲染版本对比';

COMMENT ON TABLE requirement_transitions IS '状态转移记录表，记录需求状态变更历史';
COMMENT ON COLUMN requirement_transitions.approved IS '是否经过审批，用于评审流程';

COMMENT ON TABLE requirement_comments IS '评论表，支持回复和@提及功能';
COMMENT ON COLUMN requirement_comments.mentions IS '评论中@提及的用户ID列表';

COMMENT ON TABLE requirement_attachments IS '附件表，支持病毒扫描和敏感信息检测';
COMMENT ON COLUMN requirement_attachments.av_result IS '病毒扫描结果：clean, infected, blocked, error';
COMMENT ON COLUMN requirement_attachments.sensitive_data_detected IS '是否检测到敏感信息';

COMMENT ON TABLE requirement_watchers IS '需求关注表，管理用户对需求的关注和通知设置';
COMMENT ON COLUMN requirement_watchers.watch_type IS '关注类型：watching, participating, mentioned';

COMMENT ON TABLE workflows IS '工作流配置表，支持项目级自定义工作流';
COMMENT ON COLUMN workflows.states IS '状态定义JSON，包含状态名称、描述、颜色等';
COMMENT ON COLUMN workflows.transitions IS '转移规则JSON，定义状态间的转移条件和权限';

COMMENT ON TABLE requirement_activities IS '需求活动日志表，记录所有需求相关操作';
COMMENT ON COLUMN requirement_activities.activity_type IS '活动类型：created, updated, assigned, commented等';

COMMIT;