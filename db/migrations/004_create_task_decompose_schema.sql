-- 任务分解和分配系统数据库表结构
-- 版本: 1.0
-- 创建时间: 2025-10-30
-- 描述: 基于REQ-EPIC-TASK-002任务分解和分配系统的完整数据模型

-- 启用必要的扩展
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "btree_gin";

-- =====================================
-- 任务主表（由需求分解产生）
-- =====================================
CREATE TABLE task_item (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    project_id BIGINT NOT NULL,
    req_id BIGINT NOT NULL REFERENCES req_requirement(id) ON DELETE CASCADE,
    code VARCHAR(32) UNIQUE,                   -- TASK-2025-000123
    title VARCHAR(255) NOT NULL,
    description_md TEXT NOT NULL,
    description_html TEXT,

    -- 优先级和状态
    priority VARCHAR(4) NOT NULL DEFAULT 'P2', -- P0, P1, P2, P3
    state VARCHAR(24) NOT NULL DEFAULT 'todo', -- todo, doing, review, done, blocked
    status VARCHAR(20) DEFAULT 'active',     -- active, archived, cancelled

    -- 工时估算和实际消耗
    estimate_hours NUMERIC(6,2) DEFAULT 0,
    spend_hours NUMERIC(6,2) DEFAULT 0,
    remaining_hours NUMERIC(6,2) GENERATED ALWAYS AS (
        GREATEST(estimate_hours - spend_hours, 0)
    ) STORED,

    -- 分配信息
    assignee_id BIGINT,
    reporter_id BIGINT NOT NULL,
    reviewer_ids BIGINT[] DEFAULT '{}',

    -- 技能要求
    skills_required TEXT[] DEFAULT '{}',       -- ['python:3', 'fastapi:2', 'sql:2']
    skill_level VARCHAR(20) DEFAULT 'intermediate', -- junior, intermediate, senior, expert
    experience_years_min INTEGER DEFAULT 0,

    -- 迭代和时间管理
    sprint_id BIGINT,
    iteration_id BIGINT,
    start_date DATE,
    due_date DATE,
    estimated_completion_date DATE,

    -- 复杂度和风险
    complexity_score NUMERIC(3,2) DEFAULT 1.0, -- 1.0-5.0
    risk_level VARCHAR(20) DEFAULT 'low',     -- low, medium, high, critical
    dependency_ids BIGINT[] DEFAULT '{}',     -- 依赖的其他任务
    blocked_by_ids BIGINT[] DEFAULT '{}',      -- 被哪些任务阻塞

    -- 质量指标
    story_points INTEGER DEFAULT 0,
    acceptance_criteria TEXT,
    definition_of_done TEXT,

    -- 协作信息
    tags TEXT[] DEFAULT '{}',
    watchers BIGINT[] DEFAULT '{}',
    comments_count INTEGER DEFAULT 0,
    attachments_count INTEGER DEFAULT 0,

    -- 元数据和版本控制
    metadata JSONB DEFAULT '{}',
    settings JSONB DEFAULT '{}',
    version_no INT NOT NULL DEFAULT 1,         -- 乐观锁版本号
    draft_version_no INT DEFAULT 1,            -- 草稿版本号

    -- 算法相关字段
    decomposition_source VARCHAR(64),          -- 分解来源：manual, auto, template
    assignment_score NUMERIC(5,2),             -- 分配评分
    last_assignment_at TIMESTAMPTZ,
    auto_suggested_assignee BIGINT,             -- 算法建议的分配人

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT,
    completed_at TIMESTAMPTZ,
    completed_by BIGINT
);

-- 索引
CREATE INDEX idx_task_item_project_state ON task_item(project_id, state);
CREATE INDEX idx_task_item_req_id ON task_item(req_id);
CREATE INDEX idx_task_item_assignee ON task_item(assignee_id) WHERE assignee_id IS NOT NULL;
CREATE INDEX idx_task_item_priority ON task_item(priority);
CREATE INDEX idx_task_item_sprint ON task_item(sprint_id) WHERE sprint_id IS NOT NULL;
CREATE INDEX idx_task_item_due_date ON task_item(due_date) WHERE due_date IS NOT NULL;
CREATE INDEX idx_task_item_skills ON task_item USING GIN (skills_required);
CREATE INDEX idx_task_item_created_at ON task_item(created_at DESC);
CREATE INDEX idx_task_item_updated_at ON task_item(updated_at DESC);

-- 全文搜索索引
CREATE INDEX idx_task_item_search ON task_item USING GIN (
    to_tsvector('chinese', title || ' ' || description_md)
);

-- =====================================
-- 任务分解模板表
-- =====================================
CREATE TABLE task_decomposition_template (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    name VARCHAR(255) NOT NULL,
    description TEXT,
    category VARCHAR(64),                     -- frontend, backend, api, database, testing, deployment

    -- 适用条件
    requirement_types TEXT[] DEFAULT '{}',      -- ['feature', 'bug', 'enhancement']
    complexity_min NUMERIC(3,2) DEFAULT 1.0,
    complexity_max NUMERIC(3,2) DEFAULT 5.0,

    -- 模板内容
    subtask_templates JSONB NOT NULL DEFAULT '[]', -- 子任务模板数组
    -- 每个子任务模板包含：title_template, description_template, estimate_hours, skills_required, etc.

    -- 历史统计
    usage_count INTEGER DEFAULT 0,
    success_rate NUMERIC(5,2) DEFAULT 0,     -- 使用成功率

    -- 权限控制
    is_active BOOLEAN DEFAULT TRUE,
    is_public BOOLEAN DEFAULT TRUE,
    created_by BIGINT,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 插入默认分解模板
INSERT INTO task_decomposition_template (name, description, category, subtask_templates, created_by) VALUES
(
    'Web API开发模板',
    '用于Web API功能的标准分解模板',
    'backend',
    '[
        {
            "title_template": "API接口设计与开发",
            "description_template": "设计RESTful API接口，包括请求/响应格式、错误处理、状态码等",
            "estimate_hours": 8.0,
            "skills_required": ["api_design:2", "rest:2", "json_schema:1"],
            "complexity_score": 2.0,
            "risk_level": "low"
        },
        {
            "title_template": "数据库设计与迁移",
            "description_template": "设计数据库表结构，编写迁移脚本，考虑性能优化和索引策略",
            "estimate_hours": 6.0,
            "skills_required": ["database:2", "sql:2", "schema_design:2"],
            "complexity_score": 2.5,
            "risk_level": "medium"
        },
        {
            "title_template": "业务逻辑实现",
            "description_template": "实现核心业务逻辑，包括数据处理、业务规则、异常处理等",
            "estimate_hours": 12.0,
            "skills_required": ["backend_framework:3", "business_logic:2", "error_handling:2"],
            "complexity_score": 3.0,
            "risk_level": "medium"
        },
        {
            "title_template": "单元测试编写",
            "description_template": "编写全面的单元测试，包括正常流程、边界条件、异常情况等",
            "estimate_hours": 4.0,
            "skills_required": ["testing:2", "tdd:2", "mocking:1"],
            "complexity_score": 1.5,
            "risk_level": "low"
        },
        {
            "title_template": "API文档编写",
            "description_template": "编写API接口文档，包括接口说明、参数定义、示例等",
            "estimate_hours": 2.0,
            "skills_required": ["documentation:2", "api_spec:1"],
            "complexity_score": 1.0,
            "risk_level": "low"
        }
    ]',
    1
),
(
    '前端组件开发模板',
    '用于前端UI组件开发的标准分解模板',
    'frontend',
    '[
        {
            "title_template": "组件UI设计",
            "description_template": "设计组件的UI界面，包括布局、样式、交互效果等",
            "estimate_hours": 4.0,
            "skills_required": ["ui_design:2", "css:2", "responsive:1"],
            "complexity_score": 1.5,
            "risk_level": "low"
        },
        {
            "title_template": "组件逻辑实现",
            "description_template": "实现组件的业务逻辑，包括状态管理、事件处理、数据流等",
            "estimate_hours": 6.0,
            "skills_required": ["javascript:3", "react:2", "state_management:2"],
            "complexity_score": 2.5,
            "risk_level": "medium"
        },
        {
            "title_template": "组件测试",
            "description_template": "编写组件的单元测试和集成测试，确保功能正确性",
            "estimate_hours": 3.0,
            "skills_required": ["testing:2", "jest:2", "component_testing:1"],
            "complexity_score": 1.5,
            "risk_level": "low"
        }
    ]',
    1
);

-- =====================================
-- 分配/变更审计表
-- =====================================
CREATE TABLE task_assignment_audit (
    id BIGSERIAL PRIMARY KEY,

    -- 关联信息
    task_id BIGINT NOT NULL REFERENCES task_item(id) ON DELETE CASCADE,

    -- 分配变更信息
    from_assignee BIGINT,                    -- 原分配人ID
    to_assignee BIGINT,                      -- 新分配人ID

    -- 决策信息
    reason TEXT,                               -- 分配原因
    reason_category VARCHAR(64),              -- 分配原因分类：skill_match, availability, workload, manual
    algo_score NUMERIC(5,2),                  -- 算法建议得分 (0-1)
    algo_explanation JSONB DEFAULT '{}',      -- 算法解释详情

    -- 决策者信息
    decided_by BIGINT NOT NULL,               -- 决策者ID
    decided_type VARCHAR(16) NOT NULL,         -- 决策类型：auto, manual, override
    decided_role VARCHAR(32) NOT NULL,         -- 决策者角色：pm, tech_lead, system

    -- 候选人信息
    candidates JSONB DEFAULT '[]',           -- 算法推荐的候选人列表
    selected_candidate_rank INTEGER,           -- 选择的候选人在推荐列表中的排名

    -- 影响评估
    impact_score NUMERIC(5,2),               -- 预期影响评分
    risk_assessment JSONB DEFAULT '{}',       -- 风险评估详情

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_task_assignment_audit_task_id ON task_assignment_audit(task_id, created_at DESC);
CREATE INDEX idx_task_assignment_audit_assignee ON task_assignment_audit(to_assignee, created_at DESC) WHERE to_assignee IS NOT NULL;
CREATE INDEX idx_task_assignment_audit_decided_by ON task_assignment_audit(decided_by, created_at DESC);

-- =====================================
-- 人员能力档案表
-- =====================================
CREATE TABLE member_profile (
    user_id BIGINT PRIMARY KEY,

    -- 基础工作能力
    capacity_hours_per_week NUMERIC(5,2) NOT NULL DEFAULT 40, -- 每周可用工时
    max_concurrent_tasks INTEGER DEFAULT 3,                       -- 最大并发任务数

    -- 技能向量
    skills TEXT[] DEFAULT '{}',                                      -- ['python:3', 'vue:2', 'ml:4']
    skill_level VARCHAR(20) DEFAULT 'intermediate',              -- 整体技能级别
    experience_years_total INTEGER DEFAULT 0,                     -- 总工作年限

    -- 学习和提升信息
    recent_focus TEXT[] DEFAULT '{}',                               -- 最近专注领域（提升权重）
    learning_goals TEXT[] DEFAULT '{}',                              -- 学习目标
    certifications TEXT[] DEFAULT '{}',                              -- 专业认证

    -- 历史表现指标
    velocity NUMERIC(6,2) DEFAULT 0,                                 -- 历史速度（点数/周）
    quality_score NUMERIC(5,2) DEFAULT 0,                           -- 工作质量评分
    on_time_delivery_rate NUMERIC(5,2) DEFAULT 0,                  -- 按时交付率
    collaboration_score NUMERIC(5,2) DEFAULT 0,                       -- 协作能力评分

    -- 负载和可用性
    current_workload_hours NUMERIC(6,2) DEFAULT 0,                -- 当前工作负载
    availability_percentage NUMERIC(5,2) DEFAULT 100,             -- 可用性百分比
    preferred_work_types TEXT[] DEFAULT '{}',                       -- 偏好的工作类型

    -- 个人设置
    timezone VARCHAR(50) DEFAULT 'UTC',
    working_hours JSONB DEFAULT '{
        "monday": {"start": "09:00", "end": "18:00"},
        "tuesday": {"start": "09:00", "end": "18:00"},
        "wednesday": {"start": "09:00", "end": "18:00"},
        "thursday": {"start": "09:00", "end": "18:00"},
        "friday": {"start": "09:00", "end": "18:00"}
    }',

    -- 元数据
    metadata JSONB DEFAULT '{}',
    settings JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_profile_update TIMESTAMPTZ
);

-- 插入默认配置
INSERT INTO member_profile (user_id, capacity_hours_per_week, skills, created_at) VALUES
(1, 40, ARRAY['python:3', 'fastapi:2', 'sql:2', 'docker:1'], NOW()),
(2, 40, ARRAY['javascript:3', 'vue:2', 'css:2', 'typescript:2'], NOW()),
(3, 35, ARRAY['testing:2', 'jest:2', 'cypress:1', 'playwright:1'], NOW()),
(4, 45, ARRAY['database:3', 'sql:3', 'performance:2', 'monitoring:1'], NOW());

-- 索引
CREATE INDEX idx_member_profile_skills ON member_profile USING GIN (skills);
CREATE INDEX idx_member_profile_velocity ON member_profile(velocity DESC) WHERE velocity > 0;
CREATE INDEX idx_member_profile_workload ON member_profile(current_workload_hours, availability_percentage);

-- =====================================
-- 每周工作负载快照表
-- =====================================
CREATE TABLE workload_snapshot (
    id BIGSERIAL PRIMARY KEY,

    -- 时间信息
    week_start DATE NOT NULL,                      -- 周开始日期
    week_end DATE GENERATED ALWAYS AS (week_start + 6) STORED,
    year_week VARCHAR(10) GENERATED ALWAYS AS (to_char(week_start, 'YYYY-"WW"')) STORED,

    -- 人员信息
    user_id BIGINT NOT NULL,

    -- 工作负载数据
    assigned_hours NUMERIC(6,2) NOT NULL DEFAULT 0,      -- 已分配工时
    capacity_hours NUMERIC(6,2) NOT NULL DEFAULT 40,     -- 可用工时容量
    utilization NUMERIC(5,2) GENERATED ALWAYS AS (
        CASE
            WHEN capacity_hours > 0 THEN (assigned_hours / capacity_hours) * 100
            ELSE 0
        END
    ) STORED,                                                      -- 利用率百分比

    -- 任务分布
    task_count INTEGER DEFAULT 0,                    -- 分配的任务数量
    high_priority_tasks INTEGER DEFAULT 0,           -- 高优先级任务数量
    overdue_tasks INTEGER DEFAULT 0,                -- 逾期任务数量

    -- 技能匹配度
    avg_skill_match_score NUMERIC(5,2) DEFAULT 0,     -- 平均技能匹配度

    -- 预测和趋势
    predicted_utilization NUMERIC(5,2) DEFAULT 0,    -- 预测利用率
    workload_trend VARCHAR(20) DEFAULT 'stable',     -- 负载趋势：increasing, decreasing, stable

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 唯一约束
CREATE UNIQUE INDEX idx_workload_snapshot_unique ON workload_snapshot(week_start, user_id);

-- 索引
CREATE INDEX idx_workload_snapshot_week ON workload_snapshot(week_start);
CREATE INDEX idx_workload_snapshot_user ON workload_snapshot(user_id);
CREATE INDEX idx_workload_snapshot_utilization ON workload_snapshot(utilization DESC);

-- =====================================
-- 任务工作流规则配置表
-- =====================================
CREATE TABLE task_workflow_rule (
    id BIGSERIAL PRIMARY KEY,

    -- 基本信息
    name VARCHAR(255) NOT NULL,
    description TEXT,
    project_id BIGINT,                           -- NULL表示全局规则
    team_id BIGINT,

    -- 规则类型和优先级
    rule_type VARCHAR(64) NOT NULL,              -- state_transition, assignment, validation
    priority INTEGER NOT NULL DEFAULT 1,         -- 规则优先级，数字越大优先级越高
    is_active BOOLEAN DEFAULT TRUE,

    -- 条件定义
    conditions JSONB NOT NULL DEFAULT '{}',     -- 触发条件
    conditions_type VARCHAR(32) DEFAULT 'all',   -- all, any

    -- 执行动作
    actions JSONB NOT NULL DEFAULT '{}',         -- 执行的动作
    actions_type VARCHAR(32) DEFAULT 'sequential', -- sequential, parallel

    -- 权限控制
    required_roles TEXT[] DEFAULT '{}',          -- 执行规则需要的角色
    excluded_roles TEXT[] DEFAULT '{}',          -- 不能执行规则的角色

    -- 规则元数据
    metadata JSONB DEFAULT '{}',
    version INTEGER DEFAULT 1,

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT
);

-- 插入默认工作流规则
INSERT INTO task_workflow_rule (name, description, rule_type, priority, conditions, actions, created_by) VALUES
(
    'Todo到Doing状态转移规则',
    '任务从待办状态转移到进行中状态需要满足的基本条件',
    'state_transition',
    10,
    '{
        "from_state": "todo",
        "to_state": "doing",
        "conditions": {
            "assignee_required": true,
            "estimate_hours_min": 0.1,
            "blocked_by_empty": true
        }
    }',
    '{
        "validate": true,
        "auto_transition": false,
        "notifications": ["assignee_assigned", "state_changed"],
        "update_fields": {
            "started_at": "now()"
        }
    }',
    1
),
(
    'Doing到Review状态转移规则',
    '任务从进行中状态转移到评审状态需要满足的条件',
    'state_transition',
    10,
    '{
        "from_state": "doing",
        "to_state": "review",
        "conditions": {
            "completion_percentage_min": 90,
            "code_review_required": true,
            "test_coverage_min": 80
        }
    }',
    '{
        "validate": true,
        "auto_transition": false,
        "notifications": ["ready_for_review"],
        "update_fields": {
            "review_started_at": "now()"
        }
    }',
    1
),
(
    '智能分配建议规则',
    '基于技能匹配度、可用性、历史表现等因素的智能任务分配算法',
    'assignment',
    20,
    '{
        "task_type": "auto_assignment",
        "min_score_threshold": 0.3,
        "max_candidates": 3,
        "excluded_users": []
    }',
    '{
        "algorithm": "weighted_scoring",
        "weights": {
            "skill_match": 0.45,
            "availability": 0.25,
            "velocity_fit": 0.15,
            "recent_focus": 0.10,
            "fairness_penalty": 0.05
        },
        "generate_audit": true,
        "auto_assign": false
    }',
    1
);

-- =====================================
-- 分配算法配置表
-- =====================================
CREATE TABLE assignment_algorithm_config (
    id BIGSERIAL PRIMARY KEY,

    -- 配置基本信息
    name VARCHAR(255) NOT NULL UNIQUE,
    description TEXT,
    version VARCHAR(20) DEFAULT '1.0',
    is_active BOOLEAN DEFAULT TRUE,

    -- 算法参数
    weights JSONB NOT NULL DEFAULT '{
        "skill_match": 0.45,
        "availability": 0.25,
        "velocity_fit": 0.15,
        "recent_focus": 0.10,
        "fairness_penalty": 0.05
    }',

    -- 技能匹配参数
    skill_match_config JSONB NOT NULL DEFAULT '{
        "required_skill_weight": 2.0,
        "optional_skill_weight": 1.0,
        "skill_level_bonus": 0.1,
        "experience_years_weight": 0.05
    }',

    -- 可用性参数
    availability_config JSONB NOT NULL DEFAULT '{
        "utilization_threshold": 0.8,
        "max_utilization": 1.0,
        "overload_penalty": 0.5
    }',

    -- 公平性参数
    fairness_config JSONB NOT NULL DEFAULT '{
        "workload_variance_threshold": 0.3,
        "max_concurrent_tasks": 3,
        "balance_factor": 0.2
    }',

    -- 候选人过滤
    candidate_filters JSONB DEFAULT '{}',

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT
);

-- 插入默认算法配置
INSERT INTO assignment_algorithm_config (name, description, created_by) VALUES
(
    '标准分配算法',
    '基于技能匹配、可用性、历史表现和公平性的标准任务分配算法',
    1
);

-- =====================================
-- 技能库表
-- =====================================
CREATE TABLE skill_library (
    id BIGSERIAL PRIMARY KEY,

    -- 技能基本信息
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,               -- programming, database, frontend, testing, devops, etc.
    description TEXT,

    -- 技能级别定义
    levels JSONB NOT NULL DEFAULT '{
        "junior": {
            "description": "初级水平，1-2年经验",
            "years_min": 0,
            "years_max": 2,
            "weight": 1.0
        },
        "intermediate": {
            "description": "中级水平，2-5年经验",
            "years_min": 2,
            "years_max": 5,
            "weight": 2.0
        },
        "senior": {
            "description": "高级水平，5-10年经验",
            "years_min": 5,
            "years_max": 10,
            "weight": 3.0
        },
        "expert": {
            "description": "专家水平，10年以上经验",
            "years_min": 10,
            "years_max": 999,
            "weight": 4.0
        }
    }',

    -- 相关技能（技能关联）
    related_skills TEXT[] DEFAULT '{}',
    prerequisite_skills TEXT[] DEFAULT '{}',

    -- 技能使用统计
    usage_count INTEGER DEFAULT 0,
    demand_score NUMERIC(5,2) DEFAULT 0,     -- 市场需求评分

    -- 状态和元数据
    is_active BOOLEAN DEFAULT TRUE,
    is_tech_skill BOOLEAN DEFAULT TRUE,
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_by BIGINT
);

-- 插入常用技能
INSERT INTO skill_library (name, category, description, created_by) VALUES
('Python', 'programming', 'Python编程语言，适用于后端开发、数据分析、机器学习等', 1),
('JavaScript', 'programming', 'JavaScript编程语言，适用于前端开发、Node.js后端等', 1),
('React', 'frontend', 'React前端框架，用于构建用户界面', 1),
('Vue.js', 'frontend', 'Vue.js前端框架，渐进式JavaScript框架', 1),
('TypeScript', 'programming', 'TypeScript是JavaScript的超集，提供静态类型检查', 1),
('SQL', 'database', '结构化查询语言，用于数据库操作和管理', 1),
('Docker', 'devops', 'Docker容器化技术，用于应用部署和运维', 1),
('Kubernetes', 'devops', 'Kubernetes容器编排平台，用于大规模容器管理', 1),
('FastAPI', 'backend', 'FastAPI是现代、快速的Python Web框架', 1),
('Testing', 'testing', '软件测试相关的技能和工具', 1);

-- =====================================
-- 任务依赖关系表
-- =====================================
CREATE TABLE task_dependency (
    id BIGSERIAL PRIMARY KEY,

    -- 依赖关系
    predecessor_id BIGINT NOT NULL REFERENCES task_item(id) ON DELETE CASCADE,
    successor_id BIGINT NOT NULL REFERENCES task_item(id) ON DELETE CASCADE,

    -- 依赖类型
    dependency_type VARCHAR(32) NOT NULL DEFAULT 'finish_to_start', -- finish_to_start, start_to_start, finish_to_finish
    lag_days INTEGER DEFAULT 0,                    -- 延迟天数

    -- 描述和状态
    description TEXT,
    is_blocking BOOLEAN DEFAULT FALSE,            -- 是否阻塞依赖
    is_soft_dependency BOOLEAN DEFAULT FALSE,     -- 是否为软依赖

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_by BIGINT NOT NULL
);

-- 唯一约束（防止重复依赖）
CREATE UNIQUE INDEX idx_task_dependency_unique ON task_dependency(predecessor_id, successor_id, dependency_type);

-- 索引
CREATE INDEX idx_task_dependency_predecessor ON task_dependency(predecessor_id);
CREATE INDEX idx_task_dependency_successor ON task_dependency(successor_id);
CREATE INDEX idx_task_dependency_blocking ON task_dependency(is_blocking) WHERE is_blocking = TRUE;

-- =====================================
-- 任务时间记录表
-- =====================================
CREATE TABLE task_time_log (
    id BIGSERIAL PRIMARY KEY,

    -- 关联信息
    task_id BIGINT NOT NULL REFERENCES task_item(id) ON DELETE CASCADE,
    user_id BIGINT NOT NULL,

    -- 时间记录
    log_date DATE NOT NULL,
    start_time TIMESTAMPTZ NOT NULL,
    end_time TIMESTAMPTZ,
    duration_minutes INTEGER GENERATED ALWAYS AS (
        EXTRACT(EPOCH FROM (end_time - start_time)) / 60
    ) STORED,

    -- 工作类型
    work_type VARCHAR(50) DEFAULT 'development',   -- development, testing, review, meeting, planning
    description TEXT,

    -- 元数据
    metadata JSONB DEFAULT '{}',

    -- 审计字段
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 索引
CREATE INDEX idx_task_time_log_task_date ON task_time_log(task_id, log_date);
CREATE INDEX idx_task_time_log_user_date ON task_time_log(user_id, log_date);
CREATE INDEX idx_task_time_log_duration ON task_time_log(duration_minutes DESC);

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
CREATE TRIGGER update_task_item_updated_at BEFORE UPDATE ON task_item FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_member_profile_updated_at BEFORE UPDATE ON member_profile FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_workload_snapshot_updated_at BEFORE UPDATE ON workload_snapshot FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_skill_library_updated_at BEFORE UPDATE ON skill_library FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER update_assignment_algorithm_config_updated_at BEFORE UPDATE ON assignment_algorithm_config FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- 工作负载快照自动生成函数
CREATE OR REPLACE FUNCTION generate_workload_snapshot()
RETURNS TRIGGER AS $$
BEGIN
    -- 当任务分配变更时，自动生成工作负载快照
    IF TG_OP = 'INSERT' OR TG_OP = 'UPDATE' THEN
        INSERT INTO workload_snapshot (
            week_start,
            user_id,
            assigned_hours,
            capacity_hours,
            task_count,
            high_priority_tasks,
            overdue_tasks
        )
        SELECT
            date_trunc('week', CURRENT_DATE) as week_start,
            COALESCE(NEW.assignee_id, OLD.assignee_id) as user_id,
            COALESCE(
                (SELECT COALESCE(SUM(estimate_hours), 0)
                 FROM task_item
                 WHERE assignee_id = COALESCE(NEW.assignee_id, OLD.assignee_id)
                   AND state IN ('todo', 'doing', 'review')
                   AND date_trunc('week', CURRENT_DATE) BETWEEN start_date AND COALESCE(due_date, end_of_week(CURRENT_DATE))
                ), 0
            ) as assigned_hours,
            COALESCE(mp.capacity_hours_per_week, 40) as capacity_hours,
            COALESCE(
                (SELECT COUNT(*)
                 FROM task_item
                 WHERE assignee_id = COALESCE(NEW.assignee_id, OLD.assignee_id)
                   AND state IN ('todo', 'doing', 'review')
                   AND date_trunc('week', CURRENT_DATE) BETWEEN start_date AND COALESCE(due_date, end_of_week(CURRENT_DATE))
                ), 0
            ) as task_count,
            COALESCE(
                (SELECT COUNT(*)
                 FROM task_item
                 WHERE assignee_id = COALESCE(NEW.assignee_id, OLD.assignee_id)
                   AND priority IN ('P0', 'P1')
                   AND state IN ('todo', 'doing', 'review')
                   AND date_trunc('week', CURRENT_DATE) BETWEEN start_date AND COALESCE(due_date, end_of_week(CURRENT_DATE))
                ), 0
            ) as high_priority_tasks,
            COALESCE(
                (SELECT COUNT(*)
                 FROM task_item
                 WHERE assignee_id = COALESCE(NEW.assignee_id, OLD.assignee_id)
                   AND due_date < CURRENT_DATE
                   AND state IN ('todo', 'doing', 'review')
                ), 0
            ) as overdue_tasks
        FROM member_profile mp
        WHERE mp.user_id = COALESCE(NEW.assignee_id, OLD.assignee_id)
        ON CONFLICT (week_start, user_id)
        DO UPDATE SET
            assigned_hours = EXCLUDED.assigned_hours,
            capacity_hours = EXCLUDED.capacity_hours,
            task_count = EXCLUDED.task_count,
            high_priority_tasks = EXCLUDED.high_priority_tasks,
            overdue_tasks = EXCLUDED.overdue_tasks,
            updated_at = NOW();
    END IF;

    RETURN COALESCE(NEW, OLD);
END;
$$ LANGUAGE plpgsql;

-- 创建工作负载快照触发器
CREATE TRIGGER generate_workload_snapshot_trigger
    AFTER INSERT OR UPDATE ON task_item
    FOR EACH ROW
    WHEN (NEW.assignee_id IS NOT NULL OR OLD.assignee_id IS NOT NULL)
    EXECUTE FUNCTION generate_workload_snapshot();

-- 计算工作负载的辅助函数
CREATE OR REPLACE FUNCTION calculate_workload_hours(
    p_user_id BIGINT,
    p_week_start DATE
) RETURNS NUMERIC(6,2) AS $$
DECLARE
    total_hours NUMERIC(6,2);
BEGIN
    SELECT COALESCE(SUM(estimate_hours), 0)
    INTO total_hours
    FROM task_item
    WHERE assignee_id = p_user_id
      AND state IN ('todo', 'doing', 'review')
      AND p_week_start BETWEEN start_date AND COALESCE(due_date, p_week_start + 6);

    RETURN total_hours;
END;
$$ LANGUAGE plpgsql;

-- 计算技能匹配度的函数
CREATE OR REPLACE FUNCTION calculate_skill_match_score(
    p_required_skills TEXT[],
    p_member_skills TEXT[]
) RETURNS NUMERIC(5,2) AS $$
DECLARE
    required_count INTEGER;
    matched_count INTEGER;
    score NUMERIC(5,2);
BEGIN
    required_count := array_length(p_required_skills);

    IF required_count = 0 THEN
        RETURN 1.0;  -- 没有技能要求，完全匹配
    END IF;

    -- 计算匹配的技能数量（考虑技能级别）
    SELECT COUNT(*) INTO matched_count
    FROM (
        SELECT skill
        FROM unnest(p_required_skills) AS skill
        WHERE skill = ANY(p_member_skills)
    ) matched;

    score := (matched_count::NUMERIC / required_count::NUMERIC) * 100;

    RETURN ROUND(score, 2);
END;
$$ LANGUAGE plpgsql;

-- =====================================
-- 视图定义
-- =====================================

-- 任务统计视图
CREATE VIEW v_task_statistics AS
SELECT
    project_id,
    COUNT(*) as total_tasks,
    COUNT(*) FILTER (WHERE state = 'todo') as todo_count,
    COUNT(*) FILTER (WHERE state = 'doing') as doing_count,
    COUNT(*) FILTER (WHERE state = 'review') as review_count,
    COUNT(*) FILTER (WHERE state = 'done') as done_count,
    COUNT(*) FILTER (WHERE state = 'blocked') as blocked_count,
    AVG(estimate_hours) FILTER (WHERE estimate_hours > 0) as avg_estimate_hours,
    SUM(estimate_hours) FILTER (WHERE estimate_hours > 0) as total_estimate_hours,
    SUM(spend_hours) FILTER (spend_hours > 0) as total_spend_hours,
    AVG(estimate_hours) FILTER (WHERE estimate_hours > 0) FILTER (state = 'done') as avg_actual_hours,
    AVG(assignment_score) FILTER (assignment_score > 0) as avg_assignment_score
FROM task_item
WHERE status = 'active'
GROUP BY project_id;

-- 成员工作负载视图
CREATE VIEW v_member_workload AS
SELECT
    mp.user_id,
    u.username,
    u.full_name,
    mp.capacity_hours_per_week,
    ws.assigned_hours,
    ws.capacity_hours,
    ws.utilization,
    ws.task_count,
    ws.high_priority_tasks,
    ws.overdue_tasks,
    ws.avg_skill_match_score,
    ws.week_start,
    ws.week_end
FROM member_profile mp
JOIN users u ON mp.user_id = u.id
LEFT JOIN LATERAL (
    SELECT *
    FROM workload_snapshot
    WHERE user_id = mp.user_id
      AND week_start = date_trunc('week', CURRENT_DATE)
    ORDER BY week_start DESC
    LIMIT 1
) ws ON true;

-- 技能需求统计视图
CREATE VIEW v_skill_demand AS
SELECT
    skill,
    COUNT(*) as demand_count,
    AVG(estimate_hours) as avg_estimate_hours,
    MAX(estimate_hours) as max_estimate_hours,
    SUM(estimate_hours) as total_estimate_hours
FROM (
    SELECT unnest(skills_required) as skill,
           estimate_hours
    FROM task_item
    WHERE status = 'active'
      AND array_length(skills_required) > 0
) skill_demand
GROUP BY skill
ORDER BY demand_count DESC, total_estimate_hours DESC;

-- =====================================
-- 数据库注释
-- =====================================

COMMENT ON TABLE task_item IS '任务主表，存储由需求分解产生的任务信息';
COMMENT ON COLUMN task_item.code IS '任务编号，格式：TASK-年份-6位序号';
COMMENT ON COLUMN task_item.estimate_hours IS '预估工时，单位小时';
COMMENT ON COLUMN task_item.spend_hours IS '已消耗工时，单位小时';
COMMENT ON COLUMN task_item.skills_required IS '任务所需技能列表，格式：技能:级别';

COMMENT ON TABLE task_assignment_audit IS '任务分配变更审计表，记录所有分配决策和算法建议';
COMMENT ON COLUMN task_assignment_audit.algo_score IS '算法建议得分，范围0-1';
COMMENT ON COLUMN task_assignment_audit.decided_type IS '决策类型：auto-自动，manual-人工，override-强制';

COMMENT ON TABLE member_profile IS '人员能力档案表，存储成员的技能、负载、历史表现等信息';
COMMENT ON COLUMN member_profile.capacity_hours_per_week IS '每周可用工时容量';
COMMENT ON COLUMN member_profile.velocity IS '历史速度，点数/周';
COMMENT ON COLUMN member_profile.skills IS '技能向量，格式：技能:级别';

COMMENT ON TABLE workload_snapshot IS '每周工作负载快照表，用于负载分析和可视化';
COMMENT ON COLUMN workload_snapshot.utilization IS '利用率百分比，计算公式：已分配工时/可用工时容量×100';

COMMENT ON TABLE task_decomposition_template IS '任务分解模板表，存储不同类型需求的标准分解模式';
COMMENT ON TABLE task_decomposition_template.subtask_templates IS '子任务模板数组，JSON格式存储模板信息';

COMMENT ON TABLE task_workflow_rule IS '任务工作流规则配置表，支持项目级自定义状态转移和分配规则';
COMMENT ON TABLE task_workflow_rule.conditions IS '触发条件，JSON格式存储条件定义';
COMMENT ON TABLE task_workflow_rule.actions IS '执行动作，JSON格式存储动作列表';

COMMENT ON TABLE assignment_algorithm_config IS '分配算法配置表，用于调整智能分配算法的权重和参数';
COMMENT ON TABLE assignment_algorithm_config.weights IS '算法权重配置，影响分配决策的各因素权重';

COMMENT ON TABLE skill_library IS '技能库表，定义系统中所有技能及其级别要求';
COMMENT ON TABLE skill_library.levels IS '技能级别定义，包含各级别的经验年限要求和权重';

COMMENT ON TABLE task_dependency IS '任务依赖关系表，存储任务之间的依赖关系和约束';
COMMENT ON TABLE task_dependency.dependency_type IS '依赖类型：finish_to_start-完成到开始，start_to_start-开始到开始等';

COMMENT ON TABLE task_time_log IS '任务时间记录表，记录成员在具体任务上花费的时间';

COMMIT;