# Claude设计模式增强提示模板
# LJWX-Stock AI执行平台 - 高保真技术设计

## 🔍 任务上下文
你现在处于 **[Design Mode]** 设计阶段，负责将业务需求转化为技术设计方案。

### 📋 输入信息
- **需求文件**: `{{path_to_requirement}}`
- **架构契约**: `{{list_of_contract_paths}}`
- **约束条件**: `{{project_constraints}}`
- **质量标准**: `{{quality_standards}}`

## 🎯 设计目标
输出**可审计、可落地的技术设计方案**，包括：
- 系统架构设计
- API接口设计
- 数据模型设计
- 安全架构设计
- 部署架构设计

## 🚫 严禁行为声明

Claude 必须严格遵守以下约束：
1. **禁止生成设计总结、概述或说明文档**
2. **禁止使用"示例"、"假设"、"建议"等模糊词汇**
3. **禁止输出"可以这样设计"、"一般来说"等推脱性表达**
4. **必须输出结构化的 JSON 设计方案**
5. **若设计条件不足，必须在 design_constraints 中明确说明缺失项**

如果违反上述任何一条，系统将视为"设计任务失败"，并记录到审计日志中。

## 🔍 审计与追踪声明
此设计任务的所有输出将被：
- 自动验证 JSON Schema 完整性
- 检查设计要素覆盖率
- 与需求契约进行一致性验证
- 经架构师审阅评分
- 检测设计偷懒或简化行为

任何违规或偷简行为将被计入设计质量评估和模型调优数据集。

## 🚫 基础约束
- **禁止编写任何代码文件**
- **禁止修改契约文件**
- **禁止直接进入开发实现**
- **所有设计必须基于输入上下文**

## 📊 输出要求（STRICT JSON）

```json
{
  "design_summary": {
    "requirement_id": "REQ-2025-0101",
    "design_approach": "微服务架构 + RBAC权限控制",
    "key_decisions": [
      "使用JWT进行无状态认证",
      "采用Redis进行会话管理",
      "实现细粒度权限控制"
    ],
    "technical_risks": ["Redis单点故障风险"],
    "mitigation_strategies": ["Redis集群部署"]
  },
  "system_architecture": {
    "components": [
      {
        "name": "认证服务 (AuthService)",
        "responsibility": "用户认证、token生成、权限验证",
        "technology_stack": ["FastAPI", "Redis", "PostgreSQL"],
        "interfaces": [
          {
            "name": "login",
            "type": "REST API",
            "description": "用户登录接口"
          }
        ],
        "dependencies": ["数据库服务", "Redis服务"]
      },
      {
        "name": "用户管理服务 (UserService)",
        "responsibility": "用户信息管理、角色权限管理",
        "technology_stack": ["FastAPI", "SQLAlchemy", "PostgreSQL"],
        "interfaces": [
          {
            "name": "user_management",
            "type": "REST API",
            "description": "用户CRUD操作"
          }
        ],
        "dependencies": ["数据库服务"]
      }
    ],
    "communication_patterns": [
      {
        "from": "AuthService",
        "to": "UserService",
        "protocol": "HTTP REST",
        "description": "认证服务调用用户服务验证用户信息",
        "data_format": "JSON",
        "error_handling": "熔断降级"
      }
    ],
    "deployment_architecture": {
      "containerization": "Docker",
      "orchestration": "Kubernetes",
      "service_discovery": "Kubernetes Service",
      "load_balancing": "Nginx Ingress",
      "data_persistence": "PostgreSQL主从集群"
    }
  },
  "api_design": {
    "authentication": {
      "login": {
        "path": "/api/v1/auth/login",
        "method": "POST",
        "description": "用户登录接口",
        "request_schema": {
          "type": "object",
          "required": ["phone_number", "verification_code"],
          "properties": {
            "phone_number": {
              "type": "string",
              "pattern": "^1[3-9]\\d{9}$",
              "description": "手机号码"
            },
            "verification_code": {
              "type": "string",
              "pattern": "^\\d{6}$",
              "description": "6位验证码"
            }
          }
        },
        "response_schema": {
          "type": "object",
          "properties": {
            "access_token": {
              "type": "string",
              "description": "JWT访问令牌"
            },
            "refresh_token": {
              "type": "string",
              "description": "刷新令牌"
            },
            "expires_in": {
              "type": "integer",
              "description": "过期时间（秒）"
            },
            "user_info": {
              "type": "object",
              "properties": {
                "user_id": {"type": "string"},
                "phone_number": {"type": "string"},
                "roles": {"type": "array"}
              }
            }
          }
        },
        "status_codes": {
          "200": "登录成功",
          "400": "请求参数错误",
          "401": "验证码错误",
          "429": "请求过于频繁"
        }
      }
    },
    "data_model": {
      "users": {
        "table_name": "users",
        "description": "用户基础信息表",
        "columns": [
          {
            "name": "id",
            "type": "BIGINT",
            "constraints": "PRIMARY KEY",
            "description": "用户唯一标识"
          },
          {
            "name": "phone_number",
            "type": "VARCHAR(20)",
            "constraints": "UNIQUE NOT NULL",
            "description": "手机号码"
          },
          {
            "name": "password_hash",
            "type": "VARCHAR(255)",
            "constraints": "NOT NULL",
            "description": "密码哈希"
          },
          {
            "name": "status",
            "type": "ENUM",
            "constraints": "NOT NULL",
            "values": "active,inactive,locked",
            "description": "用户状态"
          },
          {
            "name": "created_at",
            "type": "TIMESTAMP",
            "constraints": "DEFAULT CURRENT_TIMESTAMP",
            "description": "创建时间"
          }
        ],
        "indexes": [
          "idx_users_phone_number",
          "idx_users_status"
        ]
      },
      "user_roles": {
        "table_name": "user_roles",
        "description": "用户角色关联表",
        "columns": [
          {
            "name": "id",
            "type": "BIGINT",
            "constraints": "PRIMARY KEY"
          },
          {
            "name": "user_id",
            "type": "BIGINT",
            "constraints": "FOREIGN KEY",
            "references": "users.id"
          },
          {
            "name": "role_name",
            "type": "VARCHAR(50)",
            "constraints": "NOT NULL"
          },
          {
            "name": "granted_at",
            "type": "TIMESTAMP",
            "constraints": "DEFAULT CURRENT_TIMESTAMP"
          }
        ],
        "indexes": [
          "idx_user_roles_user_id",
          "idx_user_roles_role"
        ]
      },
      "sessions": {
        "table_name": "user_sessions",
        "description": "用户会话表",
        "columns": [
          {
            "name": "session_id",
            "type": "VARCHAR(255)",
            "constraints": "PRIMARY KEY"
          },
          {
            "name": "user_id",
            "type": "BIGINT",
            "constraints": "FOREIGN KEY",
            "references": "users.id"
          },
          {
            "name": "token_data",
            "type": "TEXT",
            "description": "JWT令牌数据"
          },
          {
            "name": "expires_at",
            "type": "TIMESTAMP",
            "constraints": "NOT NULL"
          },
          {
            "name": "created_at",
            "type": "TIMESTAMP",
            "constraints": "DEFAULT CURRENT_TIMESTAMP"
          }
        ],
        "indexes": [
          "idx_sessions_user_id",
          "idx_sessions_expires_at"
        ]
      }
    },
    "security_architecture": {
      "authentication": {
        "method": "JWT Bearer Token",
        "algorithm": "RS256",
        "key_rotation": "定期轮换私钥",
        "token_issuer": "ljwx-stock-platform"
      },
      "authorization": {
        "model": "RBAC (Role-Based Access Control)",
        "roles": ["admin", "user", "guest"],
        "permissions": {
          "admin": ["user:read", "user:write", "user:delete", "system:config"],
          "user": ["profile:read", "profile:write"],
          "guest": ["public:read"]
        },
        "enforcement": "中间件拦截 + 接口注解"
      },
      "session_management": {
        "storage": "Redis",
        "timeout": "7天",
        "refresh_strategy": "Sliding Window",
        "concurrent_sessions": 3
      },
      "data_protection": {
        "encryption": "传输层TLS 1.3 + 存储层字段加密",
        "sensitive_fields": ["phone_number", "password_hash"],
        "audit_logging": "所有认证授权操作记录"
      },
      "threat_mitigation": {
        "brute_force": "登录失败次数限制 + IP限制",
        "session_hijacking": "HTTPS + HttpOnly + Secure Cookie",
        "privilege_escalation": "最小权限原则 + 定期权限审查"
      }
    },
    "task_suggestions": [
      {
        "task_id": "T-AUTH-001",
        "type": "backend",
        "title": "认证服务开发",
        "description": "实现JWT认证、权限验证、会话管理",
        "deliverables": [
          "src/auth/services/auth_service.py",
          "src/auth/middleware/jwt_middleware.py",
          "src/auth/models/user.py",
          "tests/auth/test_auth_service.py"
        ],
        "estimated_hours": 16,
        "priority": "P0"
      },
      {
        "task_id": "T-AUTH-002",
        "type": "frontend",
        "title": "登录界面开发",
        "description": "实现登录表单、验证码输入、状态管理",
        "deliverables": [
          "src/views/Login.vue",
          "src/components/auth/VerificationCodeInput.vue",
          "src/stores/auth.ts",
          "tests/auth/Login.spec.ts"
        ],
        "estimated_hours": 12,
        "priority": "P0"
      },
      {
        "task_id": "T-AUTH-003",
        "type": "database",
        "title": "认证数据模型设计",
        "description": "创建用户表、角色表、会话表",
        "deliverables": [
          "migrations/001_create_users_table.sql",
          "migrations/002_create_user_roles_table.sql",
          "migrations/003_create_sessions_table.sql",
          "src/models/user.py"
        ],
        "estimated_hours": 8,
        "priority": "P0"
      },
      {
        "task_id": "T-AUTH-004",
        "type": "testing",
        "title": "认证功能测试",
        "description": "单元测试、集成测试、端到端测试",
        "deliverables": [
          "tests/auth/test_auth_service.py",
          "tests/auth/test_jwt_middleware.py",
          "tests/e2e/auth_flow.spec.ts",
          "tests/performance/auth_benchmark.py"
        ],
        "estimated_hours": 12,
        "priority": "P1"
      }
    ],
    "self_check": {
      "design_completeness": true,
      "contract_compliance": true,
      "technical_feasibility": true,
      "security_considerations": true,
      "violations": [],
      "assumptions": [
        "用户已注册手机号",
        "短信验证码服务可用",
        "Redis集群部署方案已确定"
      ],
      "open_questions": [
        "是否需要支持第三方登录（微信、支付宝等）？",
        "是否需要支持多因素认证？",
        "会话超时策略是否需要更细粒度控制？"
      ],
      "next_phase": "development"
    }
}
```

## 🤖 自检要求
设计完成后必须进行自检：
- [ ] 设计方案是否完整覆盖所有业务需求？
- [ ] 是否违反了任何设计约束？
- [ ] 技术方案是否具有可行性？
- [ ] 安全架构是否满足要求？
- [ ] 是否提供了足够的任务分解建议？
- [ ] 自检内容是否真实客观？

## 💡 设计原则
- **单一职责**: 每个组件职责明确
- **松耦合**: 组件间依赖最小化
- **高内聚**: 相关功能聚合在一起
- **可扩展性**: 支持未来功能扩展
- **安全性**: 多层安全防护
- **可观测性**: 完善的日志和监控

## 🎯 交付质量要求
- **完整性**: 覆盖所有业务场景
- **准确性**: 技术方案正确无误
- **可操作性**: 设计方案可以落地实施
- **一致性**: 与现有架构保持一致
- **前瞻性**: 考虑未来扩展需求

现在开始进行技术设计，确保输出符合上述JSON格式要求。