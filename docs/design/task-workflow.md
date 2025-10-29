# 需求管理工作流设计文档

## 🎯 概述

基于REQ-EPIC-TASK-001需求创建和管理系统，设计可配置、可扩展的需求管理工作流体系，支持项目级自定义流程、细粒度权限控制和完整的审计追踪。

## 🔄 工作流架构设计

### 核心架构
```mermaid
graph TB
    subgraph "🏗️ 工作流引擎"
        ENGINE[工作流引擎]
        RULES[规则引擎]
        STATE_MACHINE[状态机]
        PERMISSIONS[权限控制]
    end

    subgraph "📋 状态管理"
        STATES[状态定义]
        TRANSITIONS[转移规则]
        CONDITIONS[条件检查]
        ACTIONS[执行动作]
    end

    subgraph "👥 角色权限"
        ROLES[角色定义]
        RBAC[基于角色访问控制]
        ABAC[基于属性访问控制]
        DELEGATION[权限委托]
    end

    subgraph "🔍 审计追踪"
        AUDIT[审计日志]
        HISTORY[历史记录]
        VERSIONS[版本管理]
        ACTIVITIES[活动记录]
    end

    ENGINE --> STATE_MACHINE
    RULES --> CONDITIONS
    STATE_MACHINE --> TRANSITIONS
    PERMISSIONS --> RBAC
    RBAC --> ABAC
    ABAC --> DELEGATION

    TRANSITIONS --> ACTIONS
    CONDITIONS --> PERMISSIONS
    ACTIONS --> AUDIT
    AUDIT --> HISTORY
    HISTORY --> VERSIONS
    VERSIONS --> ACTIVITIES
```

### 默认工作流状态机
```mermaid
stateDiagram-v2
    [*] --> Draft: 创建需求

    Draft --> Review: 提交评审
    Draft --> Closed: 废弃需求

    Review --> InProgress: 评审通过
    Review --> Draft: 评审退回
    Review --> Closed: 关闭需求

    InProgress --> InAcceptance: 开发完成
    InProgress --> Review: 退回评审

    InAcceptance --> Done: 验收通过
    InAcceptance --> InProgress: 验收退回

    Done --> Closed: 归档关闭
    Closed --> [*]

    note right of Draft
        草稿状态
        - Reporter/PM可编辑
        - 可修改所有字段
        - 可添加附件和评论
    end note

    note right of Review
        评审状态
        - 需至少1个通过评审
        - Reviewer/PM可操作
        - 可添加评审意见
    end note

    note right of InProgress
        进行状态
        - Assignee负责开发
        - 可更新进度和工时
        - 可添加技术文档
    end note

    note right of InAcceptance
        验收状态
        - PM/Owner验收
        - 验收标准检查
        - 可添加测试结果
    end note

    note right of Done
        完成状态
        - 只读状态
        - 生成完成报告
        - 归档到知识库
    end note
```

## 📊 状态定义与配置

### 状态分类体系
| 状态分类 | 状态值 | 中文名称 | 颜色 | 描述 | 操作权限 |
|---------|--------|---------|------|------|---------|
| **初始状态** | `draft` | 草稿 | #6c757d | 需求初始编辑状态 | Reporter/PM |
| **活跃状态** | `review` | 评审中 | #ffc107 | 正在评审需求 | Reviewer/PM |
| **活跃状态** | `in_progress` | 进行中 | #17a2b8 | 正在开发实现 | Assignee/PM |
| **活跃状态** | `in_acceptance` | 验收中 | #6f42c1 | 正在验收测试 | PM/Owner |
| **终态状态** | `done` | 已完成 | #28a745 | 需求完成交付 | 只读 |
| **终态状态** | `closed` | 已关闭 | #dc3545 | 需求关闭归档 | 只读 |

### 状态配置JSON Schema
```json
{
  "states": {
    "draft": {
      "name": "草稿",
      "description": "需求初始状态，可自由编辑",
      "color": "#6c757d",
      "category": "initial",
      "icon": "edit",
      "permissions": {
        "read": ["owner", "pm", "reviewer", "contributor", "viewer"],
        "update": ["owner", "pm", "reporter"],
        "delete": ["owner", "pm"],
        "assign": ["owner", "pm"],
        "comment": ["owner", "pm", "reviewer", "contributor"]
      },
      "actions": ["edit", "assign", "add_attachment", "add_comment"],
      "rules": {
        "can_delete": true,
        "can_edit": true,
        "require_comment_on_close": false
      }
    },
    "review": {
      "name": "评审中",
      "description": "需求正在评审阶段",
      "color": "#ffc107",
      "category": "active",
      "icon": "search",
      "permissions": {
        "read": ["owner", "pm", "reviewer", "contributor", "viewer"],
        "update": ["owner", "pm", "reviewer"],
        "approve": ["reviewer", "pm"],
        "reject": ["reviewer", "pm"],
        "comment": ["owner", "pm", "reviewer", "contributor"]
      },
      "actions": ["approve", "reject", "request_changes", "add_comment"],
      "rules": {
        "min_approvals": 1,
        "approval_rate": 0.5,
        "auto_assign_reviewers": true
      }
    },
    "in_progress": {
      "name": "进行中",
      "description": "需求正在开发实现",
      "color": "#17a2b8",
      "category": "active",
      "icon": "cogs",
      "permissions": {
        "read": ["owner", "pm", "reviewer", "contributor", "viewer"],
        "update": ["owner", "pm", "assignee"],
        "update_progress": ["assignee"],
        "comment": ["owner", "pm", "reviewer", "contributor"]
      },
      "actions": ["update_progress", "log_time", "add_attachment", "add_comment"],
      "rules": {
        "require_assignee": true,
        "require_start_date": true,
        "can_update_progress": true
      }
    },
    "in_acceptance": {
      "name": "验收中",
      "description": "需求正在验收测试",
      "color": "#6f42c1",
      "category": "active",
      "icon": "check-circle",
      "permissions": {
        "read": ["owner", "pm", "reviewer", "contributor", "viewer"],
        "accept": ["owner", "pm"],
        "reject": ["owner", "pm"],
        "comment": ["owner", "pm", "reviewer", "contributor"]
      },
      "actions": ["accept", "reject", "add_test_result", "add_comment"],
      "rules": {
        "require_test_evidence": true,
        "require_acceptance_criteria": true
      }
    },
    "done": {
      "name": "已完成",
      "description": "需求已完成并交付",
      "color": "#28a745",
      "category": "final",
      "icon": "check",
      "permissions": {
        "read": ["owner", "pm", "reviewer", "contributor", "viewer"],
        "comment": ["owner", "pm", "reviewer"]
      },
      "actions": ["view", "export", "add_comment"],
      "rules": {
        "is_readonly": true,
        "auto_archive": true,
        "archive_after_days": 30
      }
    },
    "closed": {
      "name": "已关闭",
      "description": "需求已关闭归档",
      "color": "#dc3545",
      "category": "final",
      "icon": "times",
      "permissions": {
        "read": ["owner", "pm", "reviewer"],
        "comment": ["owner", "pm"]
      },
      "actions": ["view", "reopen"],
      "rules": {
        "is_readonly": true,
        "can_reopen": ["owner", "pm"],
        "require_reopen_reason": true
      }
    }
  }
}
```

## 🔄 转移规则设计

### 转移规则定义
```json
{
  "transitions": {
    "draft_to_review": {
      "from": "draft",
      "to": "review",
      "name": "提交评审",
      "description": "将草稿状态的需求提交评审",
      "permissions": ["owner", "pm", "reporter"],
      "conditions": {
        "required_fields": ["title", "description", "acceptance_criteria"],
        "min_description_length": 50,
        "max_description_length": 10000,
        "require_assignee": false
      },
      "validations": [
        {
          "type": "field_required",
          "field": "title",
          "message": "标题不能为空"
        },
        {
          "type": "field_required",
          "field": "acceptance_criteria",
          "message": "验收标准不能为空"
        },
        {
          "type": "custom",
          "script": "validate_requirement_content",
          "message": "需求内容不符合规范"
        }
      ],
      "actions": [
        {
          "type": "notify_reviewers",
          "template": "requirement_submitted_for_review",
          "channels": ["email", "webhook"]
        },
        {
          "type": "auto_assign_reviewers",
          "rules": [
            {
              "condition": "component == 'frontend'",
              "assignees": ["frontend_lead"]
            },
            {
              "condition": "component == 'backend'",
              "assignees": ["backend_lead"]
            }
          ]
        },
        {
          "type": "create_activity_log",
          "template": "requirement_submitted_for_review"
        }
      ],
      "ui": {
        "button_text": "提交评审",
        "button_icon": "send",
        "button_color": "primary",
        "require_confirmation": false,
        "confirmation_message": ""
      }
    },
    "review_to_in_progress": {
      "from": "review",
      "to": "in_progress",
      "name": "开始开发",
      "description": "评审通过后开始开发实现",
      "permissions": ["reviewer", "pm"],
      "conditions": {
        "min_approvals": 1,
        "approval_rate": 0.5,
        "no_blocking_issues": true,
        "require_assignee": true
      },
      "validations": [
        {
          "type": "custom",
          "script": "validate_review_approvals",
          "message": "需要足够的审批才能开始开发"
        }
      ],
      "actions": [
        {
          "type": "notify_assignee",
          "template": "requirement_approved_for_development"
        },
        {
          "type": "update_project_metrics",
          "metrics": ["active_requirements", "cycle_time_start"]
        }
      ]
    },
    "in_progress_to_in_acceptance": {
      "from": "in_progress",
      "to": "in_acceptance",
      "name": "提交验收",
      "description": "开发完成后提交验收",
      "permissions": ["assignee", "pm"],
      "conditions": {
        "require_completion_percentage": 100,
        "require_test_evidence": true,
        "require_documentation": true
      },
      "actions": [
        {
          "type": "notify_pm",
          "template": "requirement_ready_for_acceptance"
        },
        {
          "type": "create_acceptance_ticket",
          "template": "acceptance_checklist"
        }
      ]
    },
    "in_acceptance_to_done": {
      "from": "in_acceptance",
      "to": "done",
      "name": "验收通过",
      "description": "验收测试通过",
      "permissions": ["pm", "owner"],
      "conditions": {
        "all_tests_passed": true,
        "acceptance_criteria_met": true,
        "documentation_complete": true
      },
      "actions": [
        {
          "type": "notify_stakeholders",
          "template": "requirement_completed"
        },
        {
          "type": "archive_requirement",
          "delay_days": 30
        },
        {
          "type": "update_metrics",
          "metrics": ["completed_requirements", "cycle_time_end"]
        }
      ]
    },
    "review_to_draft": {
      "from": "review",
      "to": "draft",
      "name": "退回草稿",
      "description": "评审不通过，退回修改",
      "permissions": ["reviewer", "pm"],
      "conditions": {
        "require_comment": true
      },
      "actions": [
        {
          "type": "notify_reporter",
          "template": "requirement_returned_for_changes"
        }
      ]
    },
    "draft_to_closed": {
      "from": "draft",
      "to": "closed",
      "name": "关闭需求",
      "description": "关闭不需要的需求",
      "permissions": ["owner", "pm"],
      "conditions": {
        "require_close_reason": true
      },
      "actions": [
        {
          "type": "notify_stakeholders",
          "template": "requirement_closed"
        }
      ]
    }
  }
}
```

## 👥 角色权限模型

### 角色定义
```json
{
  "roles": {
    "owner": {
      "name": "项目所有者",
      "description": "项目的最高权限拥有者",
      "level": 100,
      "permissions": [
        "create", "read", "update", "delete",
        "assign", "close", "reopen", "approve",
        "manage_workflow", "manage_settings",
        "export", "archive"
      ],
      "ui": {
        "color": "#dc3545",
        "icon": "crown"
      }
    },
    "pm": {
      "name": "项目经理",
      "description": "负责项目管理和需求协调",
      "level": 80,
      "permissions": [
        "create", "read", "update",
        "assign", "close", "reopen", "approve",
        "manage_requirements", "export"
      ],
      "ui": {
        "color": "#6f42c1",
        "icon": "user-tie"
      }
    },
    "reviewer": {
      "name": "评审员",
      "description": "负责需求评审和质量控制",
      "level": 60,
      "permissions": [
        "read", "review", "approve", "reject",
        "comment", "attach"
      ],
      "ui": {
        "color": "#17a2b8",
        "icon": "search"
      }
    },
    "contributor": {
      "name": "贡献者",
      "description": "参与需求实现和讨论",
      "level": 40,
      "permissions": [
        "read", "update_assigned", "comment",
        "attach", "log_time"
      ],
      "ui": {
        "color": "#28a745",
        "icon": "code"
      }
    },
    "viewer": {
      "name": "查看者",
      "description": "只读权限，可查看和评论",
      "level": 20,
      "permissions": [
        "read", "comment"
      ],
      "ui": {
        "color": "#6c757d",
        "icon": "eye"
      }
    }
  }
}
```

### ABAC权限策略
```yaml
# 基于属性的访问控制示例
abac_policies:
  - name: "requirement_owner_full_access"
    effect: "allow"
    actions: ["*"]
    resources: ["requirement"]
    conditions:
      - attribute: "user.id"
        operator: "equals"
        value: "resource.reporter_id"

  - name: "project_team_access"
    effect: "allow"
    actions: ["read", "comment"]
    resources: ["requirement"]
    conditions:
      - attribute: "user.project_memberships"
        operator: "contains"
        value: "resource.project_id"

  - name: "assigned_user_access"
    effect: "allow"
    actions: ["read", "update", "comment", "attach"]
    resources: ["requirement"]
    conditions:
      - attribute: "user.id"
        operator: "equals"
        value: "resource.assignee_id"

  - name: "high_priority_requirement_restriction"
    effect: "deny"
    actions: ["delete", "close"]
    resources: ["requirement"]
    conditions:
      - attribute: "resource.priority"
        operator: "in"
        value: ["P0", "P1"]
      - attribute: "user.role"
        operator: "not_in"
        value: ["owner", "pm"]
```

## 🔧 条件检查引擎

### 条件类型定义
```json
{
  "condition_types": {
    "field_required": {
      "name": "字段必填",
      "description": "检查指定字段是否必填",
      "parameters": ["field_name"],
      "validator": "validate_field_required"
    },
    "field_length": {
      "name": "字段长度",
      "description": "检查字段长度限制",
      "parameters": ["field_name", "min_length", "max_length"],
      "validator": "validate_field_length"
    },
    "approval_check": {
      "name": "审批检查",
      "description": "检查审批数量和比例",
      "parameters": ["min_approvals", "approval_rate", "required_reviewers"],
      "validator": "validate_approvals"
    },
    "time_based": {
      "name": "时间条件",
      "description": "基于时间的条件检查",
      "parameters": ["field_name", "operator", "value"],
      "validator": "validate_time_condition"
    },
    "custom_script": {
      "name": "自定义脚本",
      "description": "执行自定义验证脚本",
      "parameters": ["script_name", "script_params"],
      "validator": "execute_custom_script"
    }
  }
}
```

### 条件验证器实现示例
```python
# 条件验证器示例
class ConditionValidator:
    def validate_field_required(self, requirement, field_name):
        """验证字段必填"""
        value = getattr(requirement, field_name, None)
        if not value or (isinstance(value, str) and not value.strip()):
            return False, f"字段 {field_name} 不能为空"
        return True, ""

    def validate_approvals(self, requirement, min_approvals=1, approval_rate=0.5):
        """验证审批条件"""
        approvals = self.get_approvals(requirement.id)
        total_reviews = len(approvals)
        approved_count = sum(1 for a in approvals if a.approved)

        if total_reviews == 0:
            return False, "需要至少一个评审"

        current_rate = approved_count / total_reviews
        if approved_count < min_approvals:
            return False, f"需要至少 {min_approvals} 个通过审批"

        if current_rate < approval_rate:
            return False, f"审批通过率需要达到 {approval_rate*100}%"

        return True, ""

    def validate_time_condition(self, requirement, field_name, operator, value):
        """验证时间条件"""
        field_value = getattr(requirement, field_name, None)
        if not field_value:
            return True, ""  # 时间字段为空时跳过验证

        # 实现时间比较逻辑
        if operator == "after":
            return field_value > value, f"时间必须晚于 {value}"
        elif operator == "before":
            return field_value < value, f"时间必须早于 {value}"
        elif operator == "within_days":
            days_diff = (datetime.now() - field_value).days
            return days_diff <= value, f"时间必须在 {value} 天内"

        return True, ""
```

## 📊 工作流配置管理

### 项目级工作流配置
```json
{
  "project_workflow_config": {
    "workflow_id": "default_requirement_workflow",
    "project_id": 1,
    "is_active": true,
    "customizations": {
      "state_customizations": {
        "review": {
          "name": "技术评审",
          "description": "技术架构和实现方案评审",
          "color": "#fd7e14"
        }
      },
      "transition_customizations": {
        "draft_to_review": {
          "conditions": {
            "require_component_lead": true,
            "require_architecture_review": true
          },
          "permissions": ["owner", "pm", "tech_lead"]
        }
      },
      "role_customizations": {
        "tech_lead": {
          "permissions": ["read", "review", "approve", "assign"]
        }
      }
    },
    "validation_rules": [
      {
        "name": "complex_requirement_review",
        "condition": "story_points > 8",
        "actions": [
          "require_architecture_review",
          "require_security_review",
          "require_performance_review"
        ]
      }
    ]
  }
}
```

### 工作流版本管理
```json
{
  "workflow_versioning": {
    "current_version": "1.2.0",
    "version_history": [
      {
        "version": "1.2.0",
        "release_date": "2025-10-30",
        "changes": [
          "添加安全评审状态",
          "优化转移条件检查",
          "增加批量操作支持"
        ],
        "migration_required": true,
        "migration_script": "migrate_to_v1_2_0.sql"
      },
      {
        "version": "1.1.0",
        "release_date": "2025-09-15",
        "changes": [
          "添加ABAC权限支持",
          "优化条件验证引擎",
          "增加工作流导出功能"
        ],
        "migration_required": false
      }
    ]
  }
}
```

## 🔍 审计与追踪

### 审计事件定义
```json
{
  "audit_events": {
    "requirement_created": {
      "event_type": "requirement_created",
      "description": "需求创建",
      "severity": "info",
      "retention_days": 2555,
      "fields": ["id", "title", "project_id", "reporter_id", "created_at"]
    },
    "state_changed": {
      "event_type": "state_changed",
      "description": "状态变更",
      "severity": "medium",
      "retention_days": 2555,
      "fields": ["id", "from_state", "to_state", "actor_id", "reason", "created_at"]
    },
    "permission_denied": {
      "event_type": "permission_denied",
      "description": "权限拒绝",
      "severity": "high",
      "retention_days": 1095,
      "fields": ["user_id", "resource_id", "action", "reason", "ip_address", "created_at"]
    },
    "workflow_config_changed": {
      "event_type": "workflow_config_changed",
      "description": "工作流配置变更",
      "severity": "high",
      "retention_days": 2555,
      "fields": ["project_id", "workflow_id", "changes", "actor_id", "created_at"]
    }
  }
}
```

### 性能监控指标
```yaml
workflow_metrics:
  performance:
    - name: "state_transition_duration"
      description: "状态转移处理时间"
      unit: "milliseconds"
      threshold: 1000

    - name: "condition_validation_time"
      description: "条件验证耗时"
      unit: "milliseconds"
      threshold: 500

    - name: "permission_check_time"
      description: "权限检查耗时"
      unit: "milliseconds"
      threshold: 100

  business:
    - name: "requirement_cycle_time"
      description: "需求从创建到完成的周期"
      unit: "days"
      target: 14

    - name: "review_efficiency"
      description: "评审效率（通过率/平均时间）"
      unit: "percentage"
      target: 85

    - name: "workflow_compliance_rate"
      description: "工作流合规率"
      unit: "percentage"
      target: 95

  system:
    - name: "concurrent_transitions"
      description: "并发状态转移数量"
      unit: "count"
      threshold: 100

    - name: "workflow_cache_hit_rate"
      description: "工作流缓存命中率"
      unit: "percentage"
      target: 90
```

## 🚀 实施路线图

### Phase 1: 核心工作流引擎 (2周)
- [x] 状态机基础实现
- [x] 默认工作流配置
- [x] 基础权限控制
- [x] 审计日志记录

### Phase 2: 高级功能 (2周)
- [ ] 条件验证引擎
- [ ] 自定义工作流支持
- [ ] ABAC权限模型
- [ ] 批量操作支持

### Phase 3: 监控与优化 (1周)
- [ ] 性能监控集成
- [ ] 工作流分析报表
- [ ] 异常检测和告警
- [ ] 自动化优化建议

### Phase 4: 企业级功能 (2周)
- [ ] 工作流版本管理
- [ ] 跨项目工作流模板
- [ ] 高级审计功能
- [ ] 合规性支持

## 📋 验收标准

### 功能验收
- [ ] 状态转移正确执行，支持所有默认流程
- [ ] 权限控制有效，不同角色按权限访问
- [ ] 条件验证准确，阻止不合规转移
- [ ] 审计日志完整，记录所有操作
- [ ] 性能满足要求，转移响应时间<1秒

### 质量验收
- [ ] 代码测试覆盖率>90%
- [ ] 工作流配置正确性100%
- [ ] 权限控制无绕过可能
- [ ] 异常处理完善，系统稳定性>99.9%

### 安全验收
- [ ] 权限验证无漏洞
- [ ] 审计日志不可篡改
- [ ] 敏感操作需要二次确认
- [ ] 支持安全扫描和合规检查

这个工作流设计为需求管理系统提供了完整的流程控制能力，支持灵活的配置和严格的权限管理，确保需求管理过程的规范性和可追溯性。