-- QA质量审核工作流系统数据库表结构
-- 版本: 1.0
-- 创建时间: 2025-10-30
-- 描述: 基于REQ-EPIC-QA-001和专业评审设计

-- 启用UUID扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- =====================================
-- 审核主表 (qa_review)
-- =====================================
CREATE TABLE qa_reviews (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- 基本信息
    title VARCHAR(255) NOT NULL,
    description TEXT,

    -- 审核对象
    subject_type VARCHAR(50) NOT NULL, -- 'contract', 'requirement', 'code', 'document'
    subject_id UUID NOT NULL,
    subject_version VARCHAR(50) DEFAULT 'v1.0',

    -- 状态管理
    state VARCHAR(50) NOT NULL DEFAULT 'Draft',
    priority VARCHAR(20) DEFAULT 'medium', -- 'low', 'medium', 'high', 'critical'

    -- 分配和SLA
    assigned_to UUID, -- 审核员ID
    created_by UUID NOT NULL,
    sla_deadline_at TIMESTAMP,

    -- 评分和门禁
    overall_score INTEGER CHECK (overall_score >= 0 AND overall_score <= 100),
    gate_result VARCHAR(20), -- 'passed', 'failed', 'pending'
    gate_policy_id UUID,

    -- 元数据
    metadata JSONB DEFAULT '{}',
    tags TEXT[] DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_by UUID,
    version INTEGER DEFAULT 1
);

-- 索引
CREATE INDEX idx_qa_reviews_state_priority ON qa_reviews(state, priority);
CREATE INDEX idx_qa_reviews_subject ON qa_reviews(subject_type, subject_id, subject_version);
CREATE INDEX idx_qa_reviews_assigned_to ON qa_reviews(assigned_to) WHERE assigned_to IS NOT NULL;
CREATE INDEX idx_qa_reviews_created_at ON qa_reviews(created_at DESC);
CREATE INDEX idx_qa_reviews_sla_deadline ON qa_reviews(sla_deadline_at) WHERE sla_deadline_at IS NOT NULL;

-- =====================================
-- 审核项表 (qa_review_item)
-- =====================================
CREATE TABLE qa_review_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    review_id UUID NOT NULL REFERENCES qa_reviews(id) ON DELETE CASCADE,

    -- 评分维度
    dimension VARCHAR(50) NOT NULL, -- 'completeness', 'correctness', 'style', 'security', 'performance', 'testability'
    dimension_name VARCHAR(100) NOT NULL,
    weight DECIMAL(3,2) DEFAULT 1.0 CHECK (weight >= 0 AND weight <= 1),

    -- 评分结果
    score INTEGER CHECK (score >= 0 AND score <= 100),
    max_score INTEGER DEFAULT 100,

    -- 详细反馈
    comments TEXT,
    feedback JSONB DEFAULT '{}',

    -- 阻塞项
    blockers TEXT[] DEFAULT '{}',
    blocker_severity VARCHAR(20), -- 'low', 'medium', 'high', 'critical'

    -- 证据和附件
    evidences TEXT[] DEFAULT '{}',
    attachments JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID,
    updated_by UUID
);

-- 索引
CREATE INDEX idx_qa_review_items_review_id ON qa_review_items(review_id);
CREATE INDEX idx_qa_review_items_dimension ON qa_review_items(dimension);
CREATE INDEX idx_qa_review_items_score ON qa_review_items(score);

-- =====================================
-- 快照表 (qa_snapshot)
-- =====================================
CREATE TABLE qa_snapshots (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    review_id UUID NOT NULL REFERENCES qa_reviews(id) ON DELETE CASCADE,

    -- 快照信息
    snapshot_type VARCHAR(50) NOT NULL, -- 'input_contract', 'model_output', 'validator_report', 'human_edits', 'merged_result', 'final_artifact'
    snapshot_role VARCHAR(20) NOT NULL, -- 'original', 'current', 'reference'

    -- 内容信息
    content_hash VARCHAR(64) NOT NULL, -- SHA-256哈希
    content_size BIGINT,
    content_type VARCHAR(100), -- 'application/json', 'text/markdown', 'text/plain'

    -- 存储信息
    storage_uri TEXT NOT NULL, -- MinIO存储路径
    storage_provider VARCHAR(20) DEFAULT 'minio',
    compression_algorithm VARCHAR(20), -- 'gzip', 'lz4', 'none'

    -- 版本和模式
    schema_version VARCHAR(20) DEFAULT 'v1.0',
    format_version VARCHAR(20) DEFAULT 'v1.0',

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID
);

-- 索引
CREATE INDEX idx_qa_snapshots_review_id ON qa_snapshots(review_id);
CREATE INDEX idx_qa_snapshots_type ON qa_snapshots(snapshot_type);
CREATE INDEX idx_qa_snapshots_hash ON qa_snapshots(content_hash);

-- =====================================
-- 差异表 (qa_diff)
-- =====================================
CREATE TABLE qa_diffs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    review_id UUID NOT NULL REFERENCES qa_reviews(id) ON DELETE CASCADE,

    -- 差异范围
    diff_scope VARCHAR(50) NOT NULL, -- 'overall', 'section', 'file', 'line'
    scope_path TEXT, -- 路径或范围标识

    -- 算法信息
    algorithm VARCHAR(50) NOT NULL DEFAULT 'text', -- 'text', 'semantic', 'ast'
    algo_version VARCHAR(20) DEFAULT 'v1.0',

    -- 统计信息
    stats JSONB NOT NULL DEFAULT '{}', -- 包含additions, deletions, modifications等统计
    diff_ratio DECIMAL(5,2), -- 差异比例

    -- 存储信息
    storage_uri TEXT NOT NULL, -- 差异详情存储路径
    storage_format VARCHAR(20) DEFAULT 'json', -- 'json', 'binary'

    -- 差异类型
    is_semantic BOOLEAN DEFAULT FALSE, -- 是否语义差异
    is_structural BOOLEAN DEFAULT FALSE, -- 是否结构差异

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID
);

-- 索引
CREATE INDEX idx_qa_diffs_review_id ON qa_diffs(review_id);
CREATE INDEX idx_qa_diffs_scope ON qa_diffs(diff_scope, diff_path);

-- =====================================
-- 评论表 (qa_comment)
-- =====================================
CREATE TABLE qa_comments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    review_id UUID NOT NULL REFERENCES qa_reviews(id) ON DELETE CASCADE,
    review_item_id UUID REFERENCES qa_review_items(id) ON DELETE CASCADE,

    -- 评论内容
    body TEXT NOT NULL,
    comment_type VARCHAR(50) DEFAULT 'general', -- 'general', 'suggestion', 'issue', 'approval'

    -- 引用和关联
    range_ref JSONB, -- 文档范围引用 {start_line, end_line, file_path}
    parent_id UUID REFERENCES qa_comments(id), -- 回复评论
    mentions UUID[] DEFAULT '{}', -- @提醒的用户

    -- 严重程度和状态
    severity VARCHAR(20) DEFAULT 'low', -- 'low', 'medium', 'high', 'critical'
    status VARCHAR(20) DEFAULT 'open', -- 'open', 'resolved', 'dismissed'

    -- 模板和片段
    template_id VARCHAR(100), -- 预设模板ID
    snippet_category VARCHAR(100), -- 片段分类

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID,
    updated_by UUID,
    resolved_by UUID,
    resolved_at TIMESTAMP WITH TIME ZONE
);

-- 索引
CREATE INDEX idx_qa_comments_review_id ON qa_comments(review_id);
CREATE INDEX idx_qa_comments_created_by ON qa_comments(created_by);
CREATE INDEX idx_qa_comments_parent_id ON qa_comments(parent_id) WHERE parent_id IS NOT NULL;
CREATE INDEX idx_qa_comments_status ON qa_comments(status);

-- =====================================
-- 工作流转换表 (qa_transition)
-- =====================================
CREATE TABLE qa_transitions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    review_id UUID NOT NULL REFERENCES qa_reviews(id) ON DELETE CASCADE,

    -- 转换信息
    from_state VARCHAR(50) NOT NULL,
    to_state VARCHAR(50) NOT NULL,
    transition_type VARCHAR(50) NOT NULL, -- 'manual', 'automatic', 'escalation', 'timeout'

    -- 执行者信息
    actor_id UUID NOT NULL,
    actor_role VARCHAR(50) NOT NULL, -- 'submitter', 'reviewer', 'lead_reviewer', 'qa_manager', 'system'

    -- 转换原因
    reason TEXT,
    reason_category VARCHAR(100), -- 'approval', 'rejection', 'request_changes', 'escalation', 'timeout'

    -- 决策信息
    decision_data JSONB DEFAULT '{}',
    conditions JSONB DEFAULT '{}',

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    ip_address INET,
    user_agent TEXT,
    session_id VARCHAR(255)
);

-- 索引
CREATE INDEX idx_qa_transitions_review_id ON qa_transitions(review_id);
CREATE INDEX idx_qa_transitions_actor ON qa_transitions(actor_id);
CREATE INDEX idx_qa_transitions_created_at ON qa_transitions(created_at DESC);

-- =====================================
-- 审计日志表 (qa_audit_log)
-- =====================================
CREATE TABLE qa_audit_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- 实体信息
    entity_type VARCHAR(50) NOT NULL, -- 'review', 'comment', 'snapshot', 'transition'
    entity_id UUID NOT NULL,

    -- 操作信息
    action VARCHAR(100) NOT NULL, -- 'create', 'update', 'delete', 'approve', 'reject', 'escalate'
    operation_type VARCHAR(50) NOT NULL, -- 'manual', 'automatic', 'system', 'api'

    -- 执行者信息
    actor_id UUID,
    actor_role VARCHAR(50),
    actor_type VARCHAR(20) DEFAULT 'user', -- 'user', 'system', 'service'

    -- 变更数据
    before_data JSONB,
    after_data JSONB,
    changed_fields TEXT[] DEFAULT '{}',

    -- 上下文信息
    context JSONB DEFAULT '{}',
    request_id VARCHAR(255),
    session_id VARCHAR(255),

    -- 技术信息
    ip_address INET,
    user_agent TEXT,
    api_endpoint VARCHAR(255),

    -- 安全和完整性
    integrity_hash VARCHAR(64) NOT NULL, -- SHA-256哈希，防止篡改
    is_sensitive BOOLEAN DEFAULT FALSE,

    -- 审计字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_qa_audit_logs_entity ON qa_audit_logs(entity_type, entity_id);
CREATE INDEX idx_qa_audit_logs_actor ON qa_audit_logs(actor_id);
CREATE INDEX idx_qa_audit_logs_action ON qa_audit_logs(action);
CREATE INDEX idx_qa_audit_logs_created_at ON qa_audit_logs(created_at DESC);
CREATE UNIQUE INDEX idx_qa_audit_logs_hash ON qa_audit_logs(integrity_hash);

-- =====================================
-- 门禁策略表 (qa_gate_policy)
-- =====================================
CREATE TABLE qa_gate_policies (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),

    -- 策略信息
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    version VARCHAR(20) DEFAULT '1.0',

    -- 适用范围
    applies_to JSONB NOT NULL DEFAULT '{}', -- {subject_types, projects, teams}
    priority INTEGER DEFAULT 1, -- 策略优先级

    -- 规则定义
    rule_expression TEXT, -- SQL WHERE表达式
    rule_config JSONB NOT NULL DEFAULT '{}',

    -- 评分要求
    min_overall_score INTEGER DEFAULT 85,
    min_dimension_scores JSONB DEFAULT '{}', -- {"correctness": 90, "security": 85}

    -- 必需检查项
    required_checks JSONB DEFAULT '[]', -- ["no_blockers", "schema_valid", "tests_green"]

    -- 特殊处理
    allow_override BOOLEAN DEFAULT FALSE,
    override_roles TEXT[] DEFAULT '{}', -- 可特批的角色
    escalation_rules JSONB DEFAULT '{}',

    -- 状态和元数据
    is_active BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID,
    updated_by UUID
);

-- 索引
CREATE INDEX idx_qa_gate_policies_active ON qa_gate_policies(is_active) WHERE is_active = TRUE;
CREATE INDEX idx_qa_gate_policies_priority ON qa_gate_policies(priority DESC);

-- =====================================
-- 审核历史表 (qa_review_history)
-- =====================================
CREATE TABLE qa_review_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    review_id UUID NOT NULL REFERENCES qa_reviews(id) ON DELETE CASCADE,

    -- 版本信息
    version INTEGER NOT NULL,
    version_type VARCHAR(20) NOT NULL, -- 'major', 'minor', 'patch'

    -- 历史状态快照
    state_at_time VARCHAR(50) NOT NULL,
    overall_score_at_time INTEGER,
    gate_result_at_time VARCHAR(20),

    -- 完整数据快照
    snapshot_data JSONB NOT NULL DEFAULT '{}',

    -- 变更摘要
    changes_summary JSONB DEFAULT '{}',
    changed_fields TEXT[] DEFAULT '{}',

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_by UUID
);

-- 索引
CREATE INDEX idx_qa_review_history_review_id ON qa_review_history(review_id);
CREATE INDEX idx_qa_review_history_version ON qa_review_history(review_id, version);

-- =====================================
-- 触发器：自动更新时间戳
-- =====================================
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    NEW.version = OLD.version + 1;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- 应用触发器
CREATE TRIGGER update_qa_reviews_updated_at
    BEFORE UPDATE ON qa_reviews
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_qa_review_items_updated_at
    BEFORE UPDATE ON qa_review_items
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_qa_comments_updated_at
    BEFORE UPDATE ON qa_comments
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- =====================================
-- 初始数据
-- =====================================

-- 插入默认门禁策略
INSERT INTO qa_gate_policies (
    id, name, description, rule_config, min_overall_score, min_dimension_scores, required_checks, created_by
) VALUES (
    uuid_generate_v4(),
    'Default Quality Gate Policy',
    '默认质量门禁策略，适用于所有审核任务',
    '{
        "dimensions": ["completeness", "correctness", "style", "security", "performance", "testability"],
        "weights": {
            "completeness": 0.15,
            "correctness": 0.35,
            "style": 0.10,
            "security": 0.15,
            "performance": 0.10,
            "testability": 0.15
        }
    }',
    85,
    '{"correctness": 90, "security": 85}',
    '["no_blockers", "schema_valid"]',
    uuid_generate_v4()
);

-- =====================================
-- 视图定义
-- =====================================

-- 审核队列视图
CREATE VIEW v_qa_review_queue AS
SELECT
    r.id,
    r.title,
    r.subject_type,
    r.subject_id,
    r.state,
    r.priority,
    r.assigned_to,
    r.sla_deadline_at,
    r.created_at,
    u.username as assigned_to_name,
    CASE
        WHEN r.sla_deadline_at < NOW() THEN true
        ELSE false
    END as is_overdue
FROM qa_reviews r
LEFT JOIN users u ON r.assigned_to = u.id
WHERE r.state IN ('PendingReview', 'InReview', 'RevisionsRequested')
ORDER BY
    r.priority DESC,
    is_overdue DESC,
    r.created_at ASC;

-- 审核统计视图
CREATE VIEW v_qa_review_stats AS
SELECT
    DATE_TRUNC('day', created_at) as review_date,
    state,
    COUNT(*) as review_count,
    AVG(overall_score) as avg_score,
    MIN(overall_score) as min_score,
    MAX(overall_score) as max_score
FROM qa_reviews
WHERE created_at >= NOW() - INTERVAL '30 days'
GROUP BY DATE_TRUNC('day', created_at), state
ORDER BY review_date DESC;

-- =====================================
-- 注释
-- =====================================

-- 审核主表注释
COMMENT ON TABLE qa_reviews IS '质量审核主表，存储审核任务的基本信息和状态';
COMMENT ON COLUMN qa_reviews.state IS '审核状态：Draft, PendingReview, InReview, RevisionsRequested, ReSubmitted, Approved, Rejected, Archived';
COMMENT ON COLUMN qa_reviews.subject_type IS '审核对象类型：contract, requirement, code, document';

-- 审核项表注释
COMMENT ON TABLE qa_review_items IS '审核项表，存储多维度评分的详细信息';
COMMENT ON COLUMN qa_review_items.dimension IS '评分维度：completeness, correctness, style, security, performance, testability';

-- 快照表注释
COMMENT ON TABLE qa_snapshots IS '快照表，存储审核过程中的各种数据快照，确保可回溯性';
COMMENT ON COLUMN qa_snapshots.snapshot_type IS '快照类型：input_contract, model_output, validator_report, human_edits, merged_result, final_artifact';

-- 审计日志表注释
COMMENT ON TABLE qa_audit_logs IS '审计日志表，记录所有系统操作的完整审计信息，支持合规性要求';
COMMENT ON COLUMN qa_audit_logs.integrity_hash IS '完整性哈希，防止审计记录被篡改';

COMMIT;