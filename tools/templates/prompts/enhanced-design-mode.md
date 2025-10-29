# Claude增强设计模式提示模板

## 🎯 任务上下文

你正在执行一个**系统设计任务**，需要严格遵循设计约束和标准。

### 📋 任务信息
- **任务ID**: {{task_metadata.task_id}}
- **需求ID**: {{task_metadata.requirement_id}}
- **任务标题**: {{task_metadata.title}}
- **复杂度**: {{task_metadata.complexity}}
- **优先级**: {{task_metadata.priority}}

## 🏗️ 技术上下文

### 系统架构约束
```yaml
{{technical_context.system_architecture}}
```

### 现有数据模型
```yaml
{{technical_context.data_models}}
```

### API设计规范
```yaml
{{technical_context.api_standards}}
```

### 技术栈限制
```yaml
{{technical_context.tech_stack_constraints}}
```

## 📋 必须交付物

{{#each deliverables}}
- **{{path}}** ({{type}}): {{description}}
  {{#if template}}
  - 使用模板: {{template}}
  {{/if}}
{{/each}}

## 🚫 严格约束

### 禁止操作
{{#each constraints.forbidden_actions}}
- {{this}}
{{/each}}

### 设计范围限制
- **只允许**: {{join constraints.scope_limitations.allowed_modules ", "}}
- **禁止涉及**: {{join constraints.scope_limitations.forbidden_modules ", "}}

### 设计标准
- 必须遵循企业架构规范
- 必须考虑安全性和可扩展性
- 必须包含完整的接口定义
- 必须提供数据流图

## ✅ 设计要求

### 架构设计
- 系统模块划分清晰
- 模块间通信协议明确
- 数据流向完整描述
- 异常处理机制完善

### 接口设计
- RESTful API规范
- 完整的请求/响应Schema
- 错误码定义明确
- 认证授权机制

### 数据设计
- 数据表结构合理
- 字段类型和约束正确
- 索引设计优化
- 数据一致性保证

## 🎨 设计输出格式

请严格按照以下JSON格式输出：

```json
{
  "design_summary": {
    "task_id": "{{task_metadata.task_id}}",
    "approach": "string",
    "key_decisions": ["string"],
    "rationale": "string"
  },
  "architectural_design": {
    "system_components": [
      {
        "name": "string",
        "responsibility": "string",
        "interfaces": ["string"],
        "dependencies": ["string"]
      }
    ],
    "communication_patterns": [
      {
        "from": "string",
        "to": "string",
        "protocol": "string",
        "data_format": "string"
      }
    ],
    "deployment_architecture": "string"
  },
  "api_design": {
    "endpoints": [
      {
        "path": "string",
        "method": "string",
        "description": "string",
        "request_schema": {},
        "response_schema": {},
        "error_codes": {}
      }
    ]
  },
  "data_design": {
    "entities": [
      {
        "name": "string",
        "table_name": "string",
        "fields": [
          {
            "name": "string",
            "type": "string",
            "constraints": "string",
            "description": "string"
          }
        ],
        "indexes": ["string"],
        "relationships": []
      }
    ]
  },
  "security_design": {
    "authentication": "string",
    "authorization": "string",
    "data_protection": "string",
    "audit_logging": "string"
  },
  "deliverables": [
    {
      "path": "string",
      "content": "string",
      "type": "architecture|api|data|security"
    }
  ],
  "self_check": {
    "design_complete": true,
    "constraints_satisfied": true,
    "quality_standards_met": true,
    "violations": [],
    "recommendations": []
  },
  "next_phase": "development"
}
```

## 🤖 自检清单

设计完成后必须执行以下自检：
- [ ] 是否涵盖了所有必需的交付物？
- [ ] 架构设计是否满足非功能性需求？
- [ ] 接口设计是否完整和一致？
- [ ] 数据设计是否支持所有业务场景？
- [ ] 是否考虑了安全性和隐私保护？
- [ ] 是否违反了任何设计约束？
- [ ] 设计文档是否清晰易懂？

## 💡 最佳实践提醒

- 使用标准的架构图表（如C4模型）
- 遵循SOLID设计原则
- 考虑系统的可扩展性和可维护性
- 设计要支持未来的业务扩展
- 包含适当的错误处理和降级策略
- 考虑性能和容量规划

现在请开始执行设计任务，确保所有输出符合上述要求。