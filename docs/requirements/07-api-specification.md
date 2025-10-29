# AI执行平台API规范说明书

## 概述

本文档定义了AI执行平台的完整API规范，包括接口设计、数据模型、认证授权、错误处理等。API遵循RESTful设计原则，使用JSON格式进行数据交换。

## 🏗️ API架构

### 基础信息
- **Base URL**: `http://localhost:8000/api/v1`
- **协议**: HTTP/HTTPS
- **数据格式**: JSON
- **字符编码**: UTF-8
- **API版本**: v1

### 通用响应格式

#### 成功响应
```json
{
  "success": true,
  "code": 200,
  "message": "操作成功",
  "data": {
    // 具体数据内容
  },
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

#### 列表响应
```json
{
  "success": true,
  "code": 200,
  "message": "获取列表成功",
  "data": [
    // 数据列表
  ],
  "pagination": {
    "page": 1,
    "size": 20,
    "total": 100,
    "pages": 5,
    "has_next": true,
    "has_prev": false
  },
  "filters": {
    // 当前筛选条件
  },
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

#### 错误响应
```json
{
  "success": false,
  "code": 400,
  "message": "请求参数错误",
  "errors": [
    {
      "field": "title",
      "code": "required",
      "message": "标题不能为空"
    }
  ],
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

## 🔐 认证和授权

### JWT认证
```http
Authorization: Bearer <token>
```

### 权限级别
- **admin**: 系统管理员，拥有所有权限
- **reviewer**: 审核员，可以审核执行记录
- **executor**: 执行者，可以创建和执行任务
- **viewer**: 查看者，只能查看数据

## 📋 API接口详细说明

### 1. 需求管理 (Requirements)

#### 获取需求列表
```http
GET /api/v1/requirements
```

**查询参数:**
```
page: int = 1           # 页码
size: int = 20          # 每页数量
status?: string        # 状态筛选 (New|Refining|Approved|In Progress|Completed|Deprecated)
priority?: string     # 优先级筛选 (P0|P1|P2|P3)
assignee_id?: string   # 负责人筛选
search?: string        # 搜索关键词
sort_by?: string       # 排序字段 (created_at|updated_at|priority|title)
sort_order?: string    # 排序方向 (asc|desc)
```

**响应示例:**
```json
{
  "success": true,
  "code": 200,
  "message": "获取需求列表成功",
  "data": [
    {
      "id": "req-001",
      "title": "用户权限管理系统",
      "description": "企业级权限管理，支持RBAC模型",
      "priority": "P0",
      "status": "Approved",
      "owner_id": "user-001",
      "version": "v1.0",
      "tags": ["权限", "RBAC", "安全"],
      "content_md": "# 需求描述\n实现企业级权限管理系统...",
      "acceptance_criteria": "- 支持角色和权限管理\n- 支持用户认证",
      "business_value": "提升系统安全性，支持精细化管理",
      "estimated_effort": 40,
      "actual_effort": 35,
      "linked_tasks": ["task-001", "task-002"],
      "linked_executions": ["exec-001"],
      "created_at": "2025-10-28T00:00:00Z",
      "updated_at": "2025-10-28T12:00:00Z"
    }
  ],
  "pagination": {
    "page": 1,
    "size": 20,
    "total": 50,
    "pages": 3,
    "has_next": true,
    "has_prev": false
  },
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

#### 创建需求
```http
POST /api/v1/requirements
Content-Type: application/json
```

**请求体:**
```json
{
  "title": "新需求标题",
  "description": "详细的需求描述",
  "priority": "P1",
  "tags": ["标签1", "标签2"],
  "acceptance_criteria": "验收标准描述",
  "business_value": "业务价值说明",
  "estimated_effort": 20
}
```

#### 获取需求详情
```http
GET /api/v1/requirements/{requirement_id}
```

#### 更新需求
```http
PUT /api/v1/requirements/{requirement_id}
Content-Type: application/json
```

#### 删除需求
```http
DELETE /api/v1/requirements/{requirement_id}
```

### 2. 任务管理 (Tasks)

#### 获取任务列表
```http
GET /api/v1/tasks
```

**查询参数:**
```
status?: string        # 状态筛选 (Todo|Doing|Review|Blocked|Done)
assignee_id?: string   # 负责人筛选
type?: string          # 任务类型 (FE|BE|AI|Data|Ops)
priority?: string     # 优先级筛选 (P0|P1|P2|P3)
requirement_id?: string # 关联需求筛选
search?: string        # 搜索关键词
```

**响应示例:**
```json
{
  "success": true,
  "code": 200,
  "message": "获取任务列表成功",
  "data": [
    {
      "id": "task-001",
      "req_id": "req-001",
      "title": "权限数据库设计",
      "description": "设计用户权限相关的数据库表结构",
      "type": "BE",
      "status": "Doing",
      "assignee_id": "user-001",
      "priority": "P1",
      "quality_gate": {
        "lint": true,
        "typecheck": true,
        "tests": {
          "passed": 10,
          "failed": 0,
          "coverage": 0.85
        },
        "sec_high": 0
      },
      "claude_plan_id": "plan-001",
      "pr_id": "pr-001",
      "executions": ["exec-001"],
      "created_at": "2025-10-28T00:00:00Z",
      "updated_at": "2025-10-28T12:00:00Z"
    }
  ],
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

#### 创建任务
```http
POST /api/v1/tasks
Content-Type: application/json
```

**请求体:**
```json
{
  "req_id": "req-001",
  "title": "任务标题",
  "description": "任务描述",
  "type": "BE",
  "priority": "P1",
  "assignee_id": "user-001",
  "estimated_effort": 8
}
```

#### 分配任务给Claude
```http
POST /api/v1/tasks/{task_id}/assign-to-claude
Content-Type: application/json
```

**请求体:**
```json
{
  "prompt_template_id": "template-001",
  "variables": {
    "task_description": "实现用户权限管理功能",
    "tech_stack": "FastAPI + PostgreSQL",
    "requirements": "支持RBAC模型"
  }
}
```

### 3. AI执行流 (Executions)

#### 获取执行列表
```http
GET /api/v1/executions
```

**查询参数:**
```
status?: string        # 状态筛选 (Created|Running|NeedsReview|Revisions|Approved|Rejected|Merged|Failed)
task_id?: string       # 关联任务筛选
req_id?: string        # 关联需求筛选
model?: string         # 模型筛选
score_min?: number     # 最小质量分数
score_max?: number     # 最大质量分数
created_after?: string  # 创建时间筛选（之后）
created_before?: string # 创建时间筛选（之前）
```

**响应示例:**
```json
{
  "success": true,
  "code": 200,
  "message": "获取执行列表成功",
  "data": [
    {
      "id": "exec-001",
      "task_id": "task-001",
      "req_id": "req-001",
      "model": {
        "name": "claude-3-sonnet",
        "temperature": 0.7,
        "max_tokens": 4000
      },
      "prompt": {
        "template_id": "template-001",
        "variables": {
          "task_description": "实现用户权限管理功能"
        },
        "version": "v1.0"
      },
      "artifacts": [
        {
          "path": "src/models/user.py",
          "kind": "code",
          "content": "用户模型代码...",
          "language": "python",
          "size": 2048
        },
        {
          "path": "tests/test_user.py",
          "kind": "test",
          "content": "用户模型测试...",
          "language": "python",
          "size": 1024
        }
      ],
      "checks": {
        "schema_ok": true,
        "unit_tests": {
          "passed": 15,
          "failed": 0,
          "coverage": 0.92
        },
        "eslint": {
          "errors": 0,
          "warnings": 2
        },
        "security": {
          "high": 0,
          "medium": 1,
          "low": 3
        }
      },
      "status": "NeedsReview",
      "state_history": [
        {
          "status": "Created",
          "timestamp": "2025-10-28T14:00:00Z",
          "user_id": "user-001"
        },
        {
          "status": "Running",
          "timestamp": "2025-10-28T14:01:00Z",
          "user_id": "system"
        },
        {
          "status": "NeedsReview",
          "timestamp": "2025-10-28T14:05:00Z",
          "user_id": "system"
        }
      ],
      "reviews": [],
      "ci": {
        "run_id": "ci-001",
        "status": "success",
        "url": "http://ci.example.com/runs/001"
      },
      "created_by": "user-001",
      "created_at": "2025-10-28T14:00:00Z",
      "updated_at": "2025-10-28T14:05:00Z",
      "duration": 300,
      "retry_count": 0
    }
  ],
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

#### 创建执行
```http
POST /api/v1/executions
Content-Type: application/json
```

**请求体:**
```json
{
  "task_id": "task-001",
  "prompt_template_id": "template-001",
  "variables": {
    "task_description": "实现用户权限管理功能",
    "tech_stack": "FastAPI + PostgreSQL",
    "requirements": "支持RBAC模型"
  },
  "model_config": {
    "name": "claude-3-sonnet",
    "temperature": 0.7,
    "max_tokens": 4000
  }
}
```

#### 获取执行详情
```http
GET /api/v1/executions/{execution_id}
```

#### 执行Schema校验
```http
POST /api/v1/executions/{execution_id}/validate
Content-Type: application/json
```

**请求体:**
```json
{
  "artifacts": [
    {
      "path": "src/models/user.py",
      "kind": "code",
      "content": "代码内容"
    }
  ]
}
```

**响应示例:**
```json
{
  "success": true,
  "code": 200,
  "message": "Schema校验完成",
  "data": {
    "valid": true,
    "errors": [],
    "warnings": [
      {
        "path": "src/models/user.py",
        "line": 15,
        "message": "建议添加类型注解"
      }
    ],
    "schema_compliance": {
      "passed": 10,
      "failed": 0,
      "total": 10
    }
  },
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

#### 提交评审
```http
POST /api/v1/executions/{execution_id}/review
Content-Type: application/json
```

**请求体:**
```json
{
  "decision": "approved",
  "scores": {
    "structure": 5,
    "quality": 4,
    "security": 5,
    "maintainability": 4
  },
  "checklist": [
    {
      "id": "check-001",
      "category": "structure",
      "title": "JSON Schema校验通过",
      "value": "pass",
      "comment": "输出数据完全符合Schema约束",
      "required": true
    },
    {
      "id": "check-002",
      "category": "security",
      "title": "无敏感信息泄露",
      "value": "pass",
      "comment": "已检查，无敏感信息",
      "required": true
    }
  ],
  "comments": "代码质量良好，结构清晰，建议增加单元测试覆盖率"
}
```

#### 创建分支和PR
```http
POST /api/v1/executions/{execution_id}/land
Content-Type: application/json
```

**请求体:**
```json
{
  "branch_name": "feature/user-permission-management",
  "commit_message": "feat: 实现用户权限管理功能\n\n- 支持RBAC模型\n- 实现角色和权限管理\n- 添加用户认证功能",
  "pr_title": "feat: 实现用户权限管理功能",
  "pr_description": "## 功能描述\n实现了企业级用户权限管理系统，支持RBAC模型\n\n## 主要变更\n- 添加用户模型\n- 实现角色权限管理\n- 集成JWT认证\n\n## 测试\n- 单元测试覆盖率: 92%\n- 集成测试通过"
}
```

**响应示例:**
```json
{
  "success": true,
  "code": 200,
  "message": "分支和PR创建成功",
  "data": {
    "branch": {
      "name": "feature/user-permission-management",
      "url": "http://git.example.com/repo/tree/feature/user-permission-management"
    },
    "pull_request": {
      "id": "pr-001",
      "url": "http://git.example.com/repo/pull/1",
      "status": "open"
    },
    "ci_pipeline": {
      "run_id": "ci-001",
      "url": "http://ci.example.com/runs/001",
      "status": "pending"
    }
  },
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

#### 重试执行
```http
POST /api/v1/executions/{execution_id}/retry
Content-Type: application/json
```

### 4. 评审管理 (Reviews)

#### 获取待评审列表
```http
GET /api/v1/reviews/pending
```

**查询参数:**
```
priority?: string      # 优先级筛选 (P0|P1|P2|P3)
reviewer_id?: string   # 评审人筛选
overdue_only?: boolean # 仅显示超时的评审
limit?: int           # 返回数量限制
```

#### 获取评审历史
```http
GET /api/v1/reviews/history
```

**查询参数:**
```
execution_id?: string # 执行ID筛选
reviewer_id?: string  # 评审人筛选
decision?: string     # 决策筛选 (approved|rejected|revision)
start_date?: string   # 开始日期
end_date?: string     # 结束日期
```

#### 获取质检清单
```http
GET /api/v1/reviews/{execution_id}/checklist
```

**响应示例:**
```json
{
  "success": true,
  "code": 200,
  "message": "获取质检清单成功",
  "data": [
    {
      "id": "check-001",
      "category": "structure",
      "title": "JSON Schema校验通过",
      "description": "输出数据必须完全符合预定义的JSON Schema约束",
      "required": true,
      "weight": 10,
      "value": "pass",
      "comment": "输出数据完全符合Schema约束",
      "evidence_url": "http://example.com/evidence/001"
    },
    {
      "id": "check-002",
      "category": "security",
      "title": "无敏感信息泄露",
      "description": "输出内容不包含密码、密钥等敏感信息",
      "required": true,
      "weight": 10,
      "value": "pass",
      "comment": "已通过安全扫描，无敏感信息",
      "evidence_url": "http://example.com/security-scan/001"
    },
    {
      "id": "check-003",
      "category": "quality",
      "title": "代码规范遵循",
      "description": "代码风格符合项目规范，命名清晰",
      "required": false,
      "weight": 7,
      "value": "pass",
      "comment": "代码风格良好，命名规范"
    }
  ],
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

#### 获取质量门禁状态
```http
GET /api/v1/reviews/{execution_id}/quality-gates
```

**响应示例:**
```json
{
  "success": true,
  "code": 200,
  "message": "获取质量门禁状态成功",
  "data": {
    "gates": [
      {
        "id": "gate-001",
        "title": "类型检查",
        "description": "TypeScript类型检查通过",
        "status": "passed",
        "required": true,
        "details": {
          "errors": 0,
          "warnings": 2
        }
      },
      {
        "id": "gate-002",
        "title": "代码规范",
        "description": "ESLint规范检查通过",
        "status": "warning",
        "required": true,
        "details": {
          "errors": 0,
          "warnings": 5
        }
      },
      {
        "id": "gate-003",
        "title": "单元测试",
        "description": "单元测试覆盖率达标",
        "status": "passed",
        "required": true,
        "details": {
          "passed": 126,
          "failed": 0,
          "coverage": 0.86
        }
      },
      {
        "id": "gate-004",
        "title": "安全扫描",
        "description": "安全扫描通过",
        "status": "passed",
        "required": true,
        "details": {
          "high": 0,
          "medium": 2,
          "low": 5
        }
      }
    ],
    "overall_status": "warning",
    "can_proceed": true,
    "warnings": [
      "代码规范检查有5个警告，建议修复"
    ]
  },
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

### 5. Prompt模板管理 (Prompts)

#### 获取Prompt模板列表
```http
GET /api/v1/prompts
```

**查询参数:**
```
category?: string     # 分类筛选 (FE|BE|AI|Data|Ops|FullStack)
is_active?: boolean   # 是否激活
search?: string        # 搜索关键词
sort_by?: string       # 排序字段 (usage|pass_rate|avg_turns|updated_at)
sort_order?: string    # 排序方向 (asc|desc)
```

#### 创建Prompt模板
```http
POST /api/v1/prompts
Content-Type: application/json
```

**请求体:**
```json
{
  "name": "用户权限管理Prompt模板",
  "category": "BE",
  "description": "用于生成用户权限管理相关代码的Prompt模板",
  "input_schema": {
    "type": "object",
    "properties": {
      "task_description": {
        "type": "string",
        "description": "任务描述"
      },
      "tech_stack": {
        "type": "string",
        "description": "技术栈"
      },
      "requirements": {
        "type": "array",
        "items": { "type": "string" },
        "description": "功能需求"
      }
    },
    "required": ["task_description", "tech_stack"]
  },
  "output_schema": {
    "type": "object",
    "properties": {
      "code_files": {
        "type": "array",
        "items": {
          "type": "object",
          "properties": {
            "path": { "type": "string" },
            "content": { "type": "string" },
            "language": { "type": "string" }
          }
        }
      },
      "test_files": {
        "type": "array",
        "items": {
          "type": "object",
          "properties": {
            "path": { "type": "string" },
            "content": { "type": "string" }
          }
        }
      },
      "documentation": {
        "type": "object",
        "properties": {
          "readme": { "type": "string" },
          "api_docs": { "type": "string" }
        }
      }
    }
  },
  "body": "请基于以下要求实现{{ tech_stack }}的{{ task_description }}功能：\n\n功能需求：\n{% for req in requirements %}\n- {{ req }}\n{% endfor %}\n\n请提供：\n1. 完整的代码实现\n2. 对应的单元测试\n3. 详细的文档说明",
  "examples": [
    {
      "input": {
        "task_description": "实现用户认证功能",
        "tech_stack": "FastAPI + PostgreSQL",
        "requirements": ["JWT认证", "密码加密", "登录/注销"]
      },
      "output": {
        "code_files": [
          {
            "path": "src/auth/jwt_handler.py",
            "content": "JWT处理代码...",
            "language": "python"
          }
        ]
      },
      "description": "用户认证功能实现示例"
    }
  ],
  "guardrails": {
    "forbidden": ["硬编码密钥", "明文密码", "SQL注入"],
    "required": ["异常处理", "输入验证", "日志记录"],
    "format": ["遵循项目代码规范", "包含注释"]
  }
}
```

#### 执行Prompt模板
```http
POST /api/v1/prompts/{prompt_id}/execute
Content-Type: application/json
```

**请求体:**
```json
{
  "variables": {
    "task_description": "实现用户权限管理功能",
    "tech_stack": "FastAPI + PostgreSQL",
    "requirements": ["RBAC模型", "角色管理", "权限控制"]
  },
  "model_config": {
    "name": "claude-3-sonnet",
    "temperature": 0.7,
    "max_tokens": 4000
  }
}
```

#### A/B测试
```http
POST /api/v1/prompts/ab-test
Content-Type: application/json
```

**请求体:**
```json
{
  "prompt_a_id": "template-001",
  "prompt_b_id": "template-002",
  "test_cases": [
    {
      "variables": {
        "task_description": "测试任务1",
        "tech_stack": "FastAPI"
      },
      "expected_output": "预期的输出结构"
    }
  ]
}
```

### 6. DevOps集成

#### 获取PR列表
```http
GET /api/v1/devops/prs
```

**查询参数:**
```
repo?: string          # 仓库名称筛选
status?: string        # PR状态筛选 (open|closed|merged)
author?: string        # 作者筛选
created_after?: string # 创建时间筛选
```

#### 获取CI/CD状态
```http
GET /api/v1/devops/ci/{run_id}
```

#### 获取Runner状态
```http
GET /api/v1/devops/runners
```

#### 获取镜像仓库信息
```http
GET /api/v1/devops/artifacts
```

### 7. 审计和报表

#### 获取审计轨迹
```http
GET /api/v1/audit/trail
```

**查询参数:**
```
execution_id?: string # 执行ID筛选
user_id?: string      # 用户ID筛选
action?: string       # 操作类型筛选
start_date?: string   # 开始日期
end_date?: string     # 结束日期
```

**响应示例:**
```json
{
  "success": true,
  "code": 200,
  "message": "获取审计轨迹成功",
  "data": [
    {
      "id": "audit-001",
      "execution_id": "exec-001",
      "user_id": "user-001",
      "action": "create_execution",
      "details": {
        "prompt_template_id": "template-001",
        "variables": {
          "task_description": "实现用户权限管理"
        }
      },
      "ip_address": "192.168.1.100",
      "user_agent": "Mozilla/5.0...",
      "timestamp": "2025-10-28T14:00:00Z"
    }
  ],
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

#### 获取KPI指标
```http
GET /api/v1/audit/kpi
```

**查询参数:**
```
period?: string       # 时间周期 (day|week|month|quarter|year)
start_date?: string  # 开始日期
end_date?: string    # 结束日期
```

**响应示例:**
```json
{
  "success": true,
  "code": 200,
  "message": "获取KPI指标成功",
  "data": {
    "executions": {
      "total": 150,
      "completed": 120,
      "failed": 10,
      "success_rate": 80.0,
      "avg_duration": 180
    },
    "reviews": {
      "total": 120,
      "approved": 100,
      "rejected": 15,
      "revision": 5,
      "approval_rate": 83.3
    },
    "quality": {
      "avg_score": 4.2,
      "pass_rate": 85.0,
      "avg_turns": 1.2
    },
    "efficiency": {
      "avg_completion_time": "2.5天",
      "bottleneck_stages": ["review", "ci_pipeline"]
    }
  },
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

## 🚨 错误码说明

### HTTP状态码
- `200 OK`: 请求成功
- `201 Created`: 资源创建成功
- `400 Bad Request`: 请求参数错误
- `401 Unauthorized`: 未授权
- `403 Forbidden`: 权限不足
- `404 Not Found`: 资源不存在
- `409 Conflict`: 资源冲突
- `422 Unprocessable Entity`: 数据验证失败
- `429 Too Many Requests`: 请求过于频繁
- `500 Internal Server Error`: 服务器内部错误
- `503 Service Unavailable`: 服务不可用

### 业务错误码
```json
{
  "success": false,
  "code": 4001,
  "message": "Prompt模板不存在",
  "errors": [
    {
      "code": "PROMPT_NOT_FOUND",
      "message": "Prompt模板 template-001 不存在"
    }
  ],
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

### 常见业务错误码
- `4001`: Prompt模板不存在
- `4002`: 执行记录不存在
- `4003`: 任务状态不允许此操作
- `4004`: Schema校验失败
- `4005`: 质量门禁不通过
- `4006`: 评审条件不满足
- `4007`: 变量验证失败
- `4008`: 模型配置错误
- `4009`: 文件生成失败
- `4010`: CI/CD集成失败

## 📊 限流策略

### API限流
- **默认限制**: 每分钟100次请求
- **认证用户**: 每分钟200次请求
- **管理员**: 每分钟500次请求

### 特殊接口限流
- **创建执行**: 每分钟10次请求
- **提交评审**: 每分钟20次请求
- **文件上传**: 每分钟5次请求

## 🔄 WebSocket接口

### 执行状态推送
```javascript
// 连接WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/executions')

// 订阅执行状态更新
ws.send(JSON.stringify({
  action: 'subscribe',
  execution_id: 'exec-001'
}))

// 接收状态更新
ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  console.log('执行状态更新:', data)
}
```

### 实时指标推送
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/metrics')

ws.send(JSON.stringify({
  action: 'subscribe',
  metrics: ['executions', 'reviews', 'quality_gates']
}))
```

## 📚 API版本管理

### 版本策略
- **URL版本控制**: `/api/v1/`, `/api/v2/`
- **向后兼容**: 保持至少2个版本的支持
- **废弃通知**: 提前3个月通知版本废弃

### 版本变更通知
```json
{
  "success": true,
  "code": 200,
  "message": "API版本更新通知",
  "data": {
    "current_version": "v1.0",
    "new_version": "v2.0",
    "deprecation_date": "2026-01-01",
    "removal_date": "2026-04-01",
    "migration_guide": "https://docs.example.com/api/v2/migration",
    "breaking_changes": [
      "response.data结构变更",
      "认证方式更新",
      "部分接口废弃"
    ]
  },
  "meta": {
    "timestamp": "2025-10-28T14:30:00Z",
    "request_id": "req_123456789",
    "version": "v1.0"
  }
}
```

## 🔧 开发工具

### API文档
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`

### SDK和客户端库
- **TypeScript SDK**: `npm install @ai-platform/typescript-sdk`
- **Python SDK**: `pip install ai-platform-python-sdk`
- **JavaScript SDK**: `npm install ai-platform-js-sdk`

---

本API规范为AI执行平台提供了完整的接口定义，支持从需求管理到代码落地的全流程操作，确保系统的可扩展性和可维护性。