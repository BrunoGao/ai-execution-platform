# 质量审核工作流系统架构设计

## 🎯 概述

基于REQ-EPIC-QA-001需求和专业评审建议，设计企业级质量审核工作流系统，实现AI产出审核、质量门禁控制、审核意见反馈和审核流程管理的完整闭环，确保"Claude执行 → 人工审阅 → 可追踪落地"的硬约束闭环。

## 🔄 工作流状态机设计

### 核心状态流转图
```mermaid
stateDiagram-v2
    [*] --> Draft: 创建审核任务
    Draft --> PendingReview: 提交审核
    PendingReview --> InReview: 审核员开始审核
    InReview --> RevisionsRequested: 需要修改
    InReview --> Approved: 审核通过
    InReview --> Rejected: 审核拒绝
    RevisionsRequested --> ReSubmitted: 重新提交
    ReSubmitted --> PendingReview: 进入审核队列
    Approved --> Archived: 自动归档
    Rejected --> Archived: 自动归档
    Archived --> [*]

    %% 分支流程
    PendingReview --> AutoEscalate: 超时自动升级
    AutoEscalate --> InReview: 二线审核
    InReview --> TwoPersonReview: 双人会签流程
    TwoPersonReview --> Approved: 双方通过
    TwoPersonReview --> Rejected: 任一方拒绝
```

### 状态详细定义
| 状态 | 含义 | 触发条件 | 权限要求 | SLA |
|------|------|---------|---------|-----|
| **Draft** | 草稿 | 任务创建 | 创建者 | - |
| **PendingReview** | 待审核 | 提交审核 | 提交者 | 24小时内分配 |
| **InReview** | 审核中 | 审核员开始 | 审核员 | 4小时完成初评 |
| **RevisionsRequested** | 需修改 | 审核不通过 | 审核员 | 7天内重新提交 |
| **ReSubmitted** | 重新提交 | 修改后重提 | 提交者 | 立即进入队列 |
| **Approved** | 通过 | 质量达标 | 审核员/会签 | 立即生效 |
| **Rejected** | 拒绝 | 严重问题 | 审核员/会签 | 需重新开始 |
| **AutoEscalate** | 自动升级 | 超SLA未处理 | 系统 | 自动触发 |
| **Archived** | 已归档 | 完成流程 | 系统 | 永久保存 |

## 🏗️ 系统架构总览

```mermaid
graph TB
    subgraph "📋 前端审核界面"
        subgraph "三栏式审核组件"
            LEFT_PANEL[左栏：原始内容]
            CENTER_PANEL[中栏：当前输出]
            RIGHT_PANEL[右栏：差异对比]
        end

        subgraph "辅助功能"
            SCORE_PANEL[评分面板]
            COMMENT_PANEL[评论面板]
            BATCH_PANEL[批量操作]
        end
    end

    subgraph "🚀 后端服务层"
        subgraph "核心服务"
            REVIEW_SERVICE[审核服务]
            WORKFLOW_ENGINE[工作流引擎]
            SCORE_ENGINE[评分引擎]
            GATE_ENGINE[门禁引擎]
        end

        subgraph "数据处理"
            SNAPSHOT_SERVICE[快照服务]
            DIFF_SERVICE[差异计算]
            CACHE_SERVICE[缓存服务]
        end
    end

    subgraph "💾 数据存储层"
        subgraph "主数据库"
            POSTGRES[(PostgreSQL)]
        end

        subgraph "对象存储"
            MINIO[(MinIO)]
        end

        subgraph "缓存"
            REDIS[(Redis)]
        end
    end

    subgraph "🔗 外部集成"
        AI_VALIDATOR[AI-003验证器]
        CI_SYSTEM[CI/CD系统]
        NOTIFICATION[通知服务]
        MONITORING[监控系统]
    end

    %% 数据流连接
    LEFT_PANEL --> REVIEW_SERVICE
    CENTER_PANEL --> REVIEW_SERVICE
    RIGHT_PANEL --> DIFF_SERVICE

    SCORE_PANEL --> SCORE_ENGINE
    COMMENT_PANEL --> REVIEW_SERVICE
    BATCH_PANEL --> WORKFLOW_ENGINE

    REVIEW_SERVICE --> WORKFLOW_ENGINE
    WORKFLOW_ENGINE --> GATE_ENGINE
    SCORE_ENGINE --> POSTGRES
    GATE_ENGINE --> AI_VALIDATOR

    REVIEW_SERVICE --> SNAPSHOT_SERVICE
    DIFF_SERVICE --> MINIO
    WORKFLOW_ENGINE --> REDIS

    GATE_ENGINE --> CI_SYSTEM
    REVIEW_SERVICE --> NOTIFICATION
    WORKFLOW_ENGINE --> MONITORING
```

## 🔐 RBAC + ABAC 权限模型

### 角色定义
```mermaid
graph TB
    subgraph "👥 角色体系"
        SUBMITTER[提交者]
        REVIEWER[审核员]
        LEAD_REVIEWER[主审核员]
        QA_MANAGER[QA经理]
        AUDITOR[审计员]
        ADMIN[系统管理员]
    end

    subgraph "🔐 权限矩阵"
        CREATE[创建审核]
        ASSIGN[分配审核]
        REVIEW[执行审核]
        APPROVE[最终批准]
        OVERRIDE[特批权限]
        AUDIT[审计查看]
        ADMIN_OP[系统管理]
    end

    SUBMITTER --> CREATE
    REVIEWER --> REVIEW
    LEAD_REVIEWER --> ASSIGN
    LEAD_REVIEWER --> APPROVE
    QA_MANAGER --> OVERRIDE
    AUDITOR --> AUDIT
    ADMIN --> ADMIN_OP
```

### 细粒度权限策略
| 角色 | 项目权限 | 模块权限 | 任务类型权限 | 特殊权限 |
|------|---------|---------|-------------|----------|
| **Submitter** | 所属项目 | 所有模块 | 创建任务 | - |
| **Reviewer** | 指派项目 | 指派模块 | 审核任务 | - |
| **Lead Reviewer** | 所有项目 | 所有模块 | 所有任务 | 会签审批 |
| **QA Manager** | 所有项目 | 所有模块 | 所有任务 | 特批门禁 |
| **Auditor** | 只读 | 只读 | 只读 | 审计标签 |
| **Admin** | 所有 | 所有 | 所有 | 系统配置 |

## 📊 结构化评分量表 (Rubric)

### 评分维度定义
```mermaid
graph TB
    subgraph "📈 评分维度体系"
        OVERALL[总体评分]

        subgraph "一级维度"
            COMPLETENESS[完整性 15%]
            CORRECTNESS[正确性 35%]
            STYLE[规范性 10%]
            SECURITY[安全性 15%]
            PERFORMANCE[性能 10%]
            TESTABILITY[可测试性 15%]
        end

        subgraph "二级指标"
            COMP_AC[验收标准覆盖]
            COMP_EC[边界情况覆盖]

            CORR_JS[JSON Schema有效]
            CORR_SM[规格匹配]
            CORR_FA[事实准确性]

            STYLE_NC[命名规范]
            STYLE_FMT[格式规范]

            SEC_NS[无敏感信息]
            SEC_IV[输入验证]
            SEC_INJ[注入安全]

            PERF_TB[时间边界]
            PERF_MB[内存边界]

            TEST_UT[单元测试]
            TEST_IT[集成测试]
            TEST_E2E[端到端测试]
        end
    end

    OVERALL --> COMPLETENESS
    OVERALL --> CORRECTNESS
    OVERALL --> STYLE
    OVERALL --> SECURITY
    OVERALL --> PERFORMANCE
    OVERALL --> TESTABILITY

    COMPLETENESS --> COMP_AC
    COMPLETENESS --> COMP_EC
    CORRECTNESS --> CORR_JS
    CORRECTNESS --> CORR_SM
    CORRECTNESS --> CORR_FA
```

### Rubric JSON Schema
```json
{
  "version": "1.0",
  "dimensions": [
    {
      "key": "completeness",
      "name": "完整性",
      "weight": 0.15,
      "description": "需求覆盖度和边界情况处理",
      "rules": [
        {
          "key": "acceptance_criteria_covered",
          "name": "验收标准覆盖",
          "weight": 0.6,
          "scoring": {
            "0": "未覆盖验收标准",
            "50": "部分覆盖验收标准",
            "100": "完全覆盖验收标准"
          }
        },
        {
          "key": "edge_cases_covered",
          "name": "边界情况覆盖",
          "weight": 0.4,
          "scoring": {
            "0": "未考虑边界情况",
            "50": "考虑部分边界情况",
            "100": "全面覆盖边界情况"
          }
        }
      ]
    },
    {
      "key": "correctness",
      "name": "正确性",
      "weight": 0.35,
      "description": "技术正确性和事实准确性",
      "rules": [
        {
          "key": "json_schema_valid",
          "name": "JSON Schema有效",
          "weight": 0.3,
          "scoring": {
            "0": "Schema无效",
            "100": "Schema有效"
          }
        },
        {
          "key": "spec_match",
          "name": "规格匹配",
          "weight": 0.4,
          "scoring": {
            "0": "完全不匹配规格",
            "50": "部分匹配规格",
            "100": "完全匹配规格"
          }
        },
        {
          "key": "factual_accuracy",
          "name": "事实准确性",
          "weight": 0.3,
          "scoring": {
            "0": "事实错误",
            "50": "部分事实错误",
            "100": "事实完全正确"
          }
        }
      ]
    }
  ],
  "gate": {
    "minOverall": 85,
    "minByDimension": {
      "correctness": 90,
      "security": 85
    },
    "requiredChecks": [
      "no_blockers",
      "schema_valid",
      "tests_green"
    ]
  }
}
```

## 🚪 质量门禁策略

### 门禁评估流程
```mermaid
sequenceDiagram
    participant Reviewer as 审核员
    participant GateEngine as 门禁引擎
    participant RuleEngine as 规则引擎
    participant CI as CI/CD系统
    participant Config as 配置中心

    Reviewer->>GateEngine: 请求门禁检查
    GateEngine->>Config: 获取门禁策略
    Config-->>GateEngine: 返回Rubric配置
    GateEngine->>RuleEngine: 执行规则评估

    alt 整体评分达标
        RuleEngine-->>GateEngine: 通过
        GateEngine-->>Reviewer: 门禁通过
        GateEngine->>CI: 触发合并流程
    else 整体评分不达标
        RuleEngine-->>GateEngine: 不通过
        GateEngine-->>Reviewer: 门禁失败+原因
        GateEngine->>CI: 阻塞合并流程
    end
```

### 门禁规则示例
| 规则类型 | 条件 | 说明 | 处理方式 |
|---------|------|------|----------|
| **整体评分** | overall_score >= 85 | 最低质量要求 | 强制阻塞 |
| **关键维度** | correctness >= 90 | 正确性要求 | 强制阻塞 |
| **安全要求** | security >= 85 | 安全性要求 | 强制阻塞 |
| **阻塞项** | no_blockers == true | 无阻塞问题 | 强制阻塞 |
| **测试要求** | tests_green == true | 测试通过 | 强制阻塞 |
| **SLA要求** | response_time < 2s | 性能要求 | 警告 |

## 📸 快照与可回放机制

### 快照架构
```mermaid
graph TB
    subgraph "📸 快照生成流程"
        ORIGINAL[原始输入]
        CURRENT[当前输出]
        VALIDATOR[验证报告]
        HUMAN_EDITS[人工修改]
        FINAL_ARTIFACT[最终产物]
    end

    subgraph "💾 存储层"
        SNAPSHOT_DB[(快照元数据)]
        MINIO_STORAGE[(MinIO对象存储)]
        CONTENT_HASH[内容哈希索引]
    end

    subgraph "🔄 回放机制"
        REPLAY_ENGINE[回放引擎]
        VERSION_CONTROL[版本控制]
        AUDIT_TRAIL[审计追踪]
    end

    ORIGINAL --> SNAPSHOT_DB
    CURRENT --> MINIO_STORAGE
    VALIDATOR --> CONTENT_HASH
    HUMAN_EDITS --> SNAPSHOT_DB
    FINAL_ARTIFACT --> MINIO_STORAGE

    SNAPSHOT_DB --> REPLAY_ENGINE
    MINIO_STORAGE --> VERSION_CONTROL
    CONTENT_HASH --> AUDIT_TRAIL
```

### 快照类型定义
| 快照类型 | 内容描述 | 存储位置 | 保留策略 |
|---------|---------|----------|----------|
| **input_contract** | 输入契约和参数 | MinIO | 永久保留 |
| **model_output** | AI模型原始输出 | MinIO | 1年 |
| **validator_report** | 验证器报告 | MinIO | 1年 |
| **human_edits** | 人工修改记录 | MinIO | 1年 |
| **merged_result** | 合并后结果 | MinIO | 永久保留 |
| **final_artifact** | 最终产出物 | MinIO | 永久保留 |

## 🎯 三栏式审核界面设计

### 界面布局
```mermaid
graph TB
    subgraph "🖥️ 三栏式审核界面"
        subgraph "顶部工具栏"
            TOOLBAR[工具栏]
            STATUS_BAR[状态栏]
        end

        subgraph "主要内容区"
            LEFT_COLUMN[左栏：原始内容]
            CENTER_COLUMN[中栏：当前输出]
            RIGHT_COLUMN[右栏：差异对比]
        end

        subgraph "底部面板"
            SCORE_PANEL[评分面板]
            COMMENT_PANEL[评论面板]
            ACTION_PANEL[操作面板]
        end
    end

    TOOLBAR --> LEFT_COLUMN
    TOOLBAR --> CENTER_COLUMN
    TOOLBAR --> RIGHT_COLUMN

    LEFT_COLUMN --> SCORE_PANEL
    CENTER_COLUMN --> COMMENT_PANEL
    RIGHT_COLUMN --> ACTION_PANEL
```

### 组件功能规范
| 栏位 | 主要功能 | 性能要求 | 交互特性 |
|------|---------|----------|----------|
| **左栏** | 显示原始输入、契约内容 | 加载时间 < 1s | 只读、支持搜索 |
| **中栏** | 显示AI当前输出、可编辑 | 渲染时间 < 2s | 支持内联标注 |
| **右栏** | 显示差异对比、校验结果 | 计算时间 < 500ms | 语义diff优先 |

### 性能优化策略
```mermaid
graph LR
    subgraph "📊 性能优化流程"
        INPUT[大文档输入] --> SPLIT[分片处理]
        SPLIT --> PARALLEL[并行计算]
        PARALLEL --> CACHE[缓存结果]
        CACHE --> LAZY_LOAD[懒加载渲染]
    end

    subgraph "🔍 Diff算法优化"
        TEXT_DIFF[文本行级diff]
        SEMANTIC_DIFF[语义结构diff]
        AST_DIFF[AST节点diff]
        CHUNKED_DIFF[分块diff]
    end

    SPLIT --> TEXT_DIFF
    PARALLEL --> SEMANTIC_DIFF
    CACHE --> AST_DIFF
    LAZY_LOAD --> CHUNKED_DIFF
```

## 🔄 批量审核体验设计

### 批量操作流程
```mermaid
flowchart TD
    START([开始批量审核]) --> FILTER[队列筛选]
    FILTER --> QUEUE[审核队列]
    QUEUE --> SELECT[选择任务]
    SELECT --> TEMPLATE[应用评分模板]
    TEMPLATE --> BATCH_SCORE[批量评分]
    BATCH_SCORE --> BATCH_COMMENT[批量评论]
    BATCH_COMMENT --> SUBMIT[提交审核]
    SUBMIT --> END([完成])

    FILTER --> FILTER_PROJECT[按项目筛选]
    FILTER --> FILTER_MODULE[按模块筛选]
    FILTER --> FILTER_PRIORITY[按优先级筛选]
    FILTER --> FILTER_RISK[按风险等级筛选]
```

### 快捷键设计
| 快捷键 | 功能 | 说明 |
|--------|------|------|
| **1-5** | 快速评分 | 1-5分快速评分 |
| **N/P** | 导航问题 | 下一个/上一个问题 |
| **Ctrl+S** | 保存草稿 | 保存当前审核状态 |
| **Ctrl+Enter** | 提交审核 | 完成并提交审核 |
| **Ctrl+/** | 快速评论 | 插入预设评论 |
| **F1** | 帮助文档 | 显示帮助信息 |

### 评论片段库
```json
{
  "categories": [
    {
      "name": "完整性问题",
      "templates": [
        {
          "id": "missing_acceptance_criteria",
          "title": "缺少验收标准",
          "content": "请补充具体的验收标准，确保功能可验证。",
          "severity": "medium"
        },
        {
          "id": "missing_edge_cases",
          "title": "未考虑边界情况",
          "content": "建议补充边界情况的处理逻辑。",
          "severity": "low"
        }
      ]
    },
    {
      "name": "安全性问题",
      "templates": [
        {
          "id": "hardcoded_secrets",
          "title": "硬编码敏感信息",
          "content": "发现硬编码的敏感信息，请使用环境变量或配置文件。",
          "severity": "high"
        }
      ]
    }
  ]
}
```

## 📊 与现有EPIC集成方案

### 集成架构图
```mermaid
graph TB
    subgraph "🤖 AI执行引擎"
        AI_002[AI-002 调度器]
        AI_003[AI-003 验证器]
        AI_OUTPUT[AI输出]
    end

    subgraph "🔍 QA审核系统"
        QA_WORKFLOW[QA工作流]
        QA_GATE[质量门禁]
        QA_AUDIT[审核审计]
    end

    subgraph "⚙️ 支撑系统"
        CONFIG[CONFIG-001 配置中心]
        INTEGRATION[INTEGRATION-001 集成平台]
        MONITOR[MONITOR-001 监控系统]
    end

    subgraph "🚀 CI/CD流水线"
        GITEA[Gitea]
        RUNNER[CI Runner]
        PIPELINE[部署流水线]
    end

    AI_002 --> AI_003
    AI_003 --> AI_OUTPUT
    AI_OUTPUT --> QA_WORKFLOW

    QA_WORKFLOW --> QA_GATE
    QA_GATE --> GITEA
    QA_AUDIT --> MONITOR

    CONFIG --> QA_WORKFLOW
    INTEGRATION --> QA_GATE
    MONITOR --> QA_AUDIT

    GITEA --> RUNNER
    RUNNER --> PIPELINE
```

### API集成点
| 源系统 | 目标系统 | 触发时机 | 数据格式 | 处理方式 |
|--------|---------|----------|---------|----------|
| **AI-003** | QA工作流 | 验证完成 | JSON报告 | 创建审核任务 |
| **QA工作流** | CI/CD | 门禁通过 | Webhook | 触发合并 |
| **QA工作流** | 监控系统 | 状态变更 | 指标推送 | 实时监控 |
| **配置中心** | QA工作流 | 策略更新 | 配置JSON | 热更新 |

## 📈 MVP实施路线图

### Phase 1: 核心功能 (2周)
- [x] 工作流状态机实现
- [x] 基础三栏式UI界面
- [x] 简单评分量表
- [x] 基础门禁策略
- [x] 快照存储机制

### Phase 2: 高级功能 (2周)
- [ ] RBAC权限体系
- [ ] 批量审核功能
- [ ] 性能优化（分片diff）
- [ ] 评论片段库
- [ ] 审计日志完善

### Phase 3: 集成优化 (1周)
- [ ] CI/CD门禁集成
- [ ] 监控指标对接
- [ ] 外部通知集成
- [ ] 性能监控优化
- [ ] 安全加固

### Phase 4: 智能化增强 (2周)
- [ ] AI辅助审阅
- [ ] 智能评分建议
- [ ] 自动问题检测
- [ ] 质量趋势分析
- [ ] 审核效率优化

## 📋 关键验收标准

### 功能验收
- [ ] 工作流状态机完整实现
- [ ] 三栏式界面响应流畅
- [ ] 评分量表可配置
- [ ] 门禁策略有效执行
- [ ] 批量操作效率提升

### 性能验收
- [ ] 界面加载时间 < 2秒
- [ ] 版本对比响应时间 < 500ms
- [ ] 支持100+并发审核
- [ ] 大文档（5MB）处理 < 3秒
- [ ] 系统可用性 > 99.9%

### 安全验收
- [ ] RBAC权限控制有效
- [ ] 审计日志完整性100%
- [ ] 数据加密存储
- [ ] 敏感信息脱敏
- [ ] 安全漏洞扫描通过

这个架构设计为质量审核工作流系统提供了完整的技术方案，确保AI产出经过严格的质量控制和审核流程，实现"执行→验证→审核→落地"的完整闭环。