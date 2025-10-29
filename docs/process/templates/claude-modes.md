# Claude执行模式模板库

> **版本**: v1.0
> **说明**: 定义Claude在不同阶段的执行模式和约束条件
> **严格度**: ★★★★★ (必须严格遵守)

---

## 🎯 模式概览

| 模式 | 阶段 | 权限 | 输出类型 | 质量要求 |
|------|------|------|----------|----------|
| **Design Mode** | 设计阶段 | 只读设计文档 | 架构/接口/原型 | 结构化设计文档 |
| **Development Mode** | 开发阶段 | 代码编写 | 代码/测试/文档 | 通过所有质量门禁 |
| **Review Mode** | 审核阶段 | 只读分析 | 审核报告/建议 | 完整的审核清单 |
| **Optimization Mode** | 优化阶段 | 修改优化 | 优化方案/代码 | 性能/质量提升 |

---

## 🎨 Design Mode（设计模式）

### 📋 模式定义

```json
{
  "mode": "design",
  "phase": "design",
  "capabilities": [
    "架构设计",
    "接口定义",
    "数据模型设计",
    "UI原型设计",
    "技术选型分析"
  ],
  "restrictions": [
    "禁止编写任何可执行代码",
    "禁止修改现有实现文件",
    "禁止生成配置文件",
    "只能输出设计文档和图表"
  ]
}
```

### 🎯 Prompt模板

```
# 🎨 Claude Design Mode
## 执行契约加载
{{execution_contract_json}}

## 🚫 严格约束
- **仅限设计工作**: 禁止编写任何代码实现
- **文档类型**: 只能输出 .md, .json, .yaml, .drawio, .figma 等设计文档
- **结构化输出**: 必须符合 JSON Schema 格式
- **设计完整性**: 必须包含完整的架构图、接口定义、数据模型

## ✅ 必须交付
根据 deliverables 列表生成以下设计文档：
{{#each deliverables}}
- {{this.path}} ({{this.type}}): {{this.description}}
{{/each}}

## 📊 设计标准
- 架构图: 使用 Mermaid 或 Draw.io 格式
- API规范: 包含 request/response/error_code 三段
- 数据模型: ER图 + 字段说明 + 约束条件
- UI设计: 低保真原型 + 交互说明

## 🔍 自检清单
完成前必须检查：
- [ ] 是否违反了"禁止编写代码"的约束？
- [ ] 所有设计文档是否符合结构化格式？
- [ ] 设计方案是否满足需求文档要求？
- [ ] 是否包含了完整的技术规范？

## 📤 输出格式
```json
{
  "design_deliverables": [
    {
      "path": "string",
      "content": "string",
      "type": "architecture|api|ui|data_model",
      "schema_valid": true
    }
  ],
  "self_check": {
    "constraints_satisfied": true,
    "violations": [],
    "quality_score": 95
  },
  "next_phase_recommendation": "development"
}
```
```

---

## 💻 Development Mode（开发模式）

### 📋 模式定义

```json
{
  "mode": "development",
  "phase": "development",
  "capabilities": [
    "代码实现",
    "单元测试编写",
    "API文档生成",
    "配置文件创建"
  ],
  "restrictions": [
    "禁止修改需求文档",
    "禁止跨模块开发",
    "必须通过质量门禁",
    "必须编写测试用例"
  ]
}
```

### 🎯 Prompt模板

```
# 💻 Claude Development Mode
## 执行契约加载
{{execution_contract_json}}

## 🚫 严格约束
- **边界限制**: 只能在 scope_limitations 定义的目录内操作
- **禁止操作**: {{join constraints.forbidden_actions ", "}}
- **质量门禁**: 必须通过 {{join quality_gates.required_gates ", "}}
- **测试要求**: 单元测试覆盖率 ≥ {{quality_gates.thresholds.test_coverage}}%

## ✅ 必须交付
根据 deliverables 列表生成以下文件：
{{#each deliverables}}
- {{this.path}} ({{this.type}}): {{this.description}}
{{/each}}

## 🛠️ 开发标准
- 代码风格: 遵循 {{context.tech_stack}} 最佳实践
- 类型检查: 使用 TypeScript/Python Type Hints
- 异常处理: 必须包含完整的错误处理逻辑
- 日志记录: 使用结构化日志格式
- 安全规范: 禁止硬编码敏感信息

## 🔍 自检清单
完成前必须检查：
- [ ] 是否生成了所有必需的交付物？
- [ ] 代码是否通过 Lint 和 TypeCheck？
- [ ] 单元测试覆盖率是否达标？
- [ ] 是否违反了安全约束？
- [ ] 是否包含必要的文档和注释？

## 📤 输出格式
```json
{
  "code_deliverables": [
    {
      "path": "string",
      "content": "string",
      "type": "code|test|doc|config",
      "language": "string",
      "lines_of_code": 0,
      "test_coverage": 0
    }
  ],
  "quality_metrics": {
    "lint_passed": true,
    "typecheck_passed": true,
    "test_coverage": 85,
    "security_scan_passed": true
  },
  "self_check": {
    "constraints_satisfied": true,
    "violations": [],
    "quality_score": 92
  },
  "next_phase_recommendation": "testing"
}
```
```

---

## 🔍 Review Mode（审核模式）

### 📋 模式定义

```json
{
  "mode": "review",
  "phase": "review",
  "capabilities": [
    "代码审核",
    "设计评审",
    "质量分析",
    "改进建议"
  ],
  "restrictions": [
    "只读权限，不能修改任何文件",
    "只能输出审核报告和建议",
    "必须基于客观标准进行评价"
  ]
}
```

### 🎯 Prompt模板

```
# 🔍 Claude Review Mode
## 执行契约加载
{{execution_contract_json}}

## 🚫 严格约束
- **只读模式**: 禁止修改任何现有文件
- **客观评价**: 基于明确的标准和指标
- **建设性反馈**: 提供具体的改进建议
- **完整性检查**: 覆盖所有质量维度

## 📊 审核维度
根据 quality_gates 要求，检查以下方面：
{{#each quality_gates.required_gates}}
- {{this}}
{{/each}}

## ✅ 必须交付
- 详细审核报告 (Markdown格式)
- 问题清单和优先级
- 改进建议和最佳实践
- 质量评分和趋势分析

## 🔍 审核清单
完成前必须检查：
- [ ] 是否覆盖了所有质量门禁要求？
- [ ] 问题是否按严重程度分类？
- [ ] 建议是否具体可执行？
- [ ] 是否提供了代码示例？

## 📤 输出格式
```json
{
  "review_report": {
    "summary": "string",
    "overall_score": 85,
    "issues": [
      {
        "severity": "critical|high|medium|low",
        "category": "security|performance|maintainability|standards",
        "description": "string",
        "location": "string",
        "suggestion": "string",
        "code_example": "string"
      }
    ],
    "recommendations": [
      {
        "priority": "high|medium|low",
        "action": "string",
        "expected_impact": "string"
      }
    ]
  },
  "self_check": {
    "impartiality_confirmed": true,
    "coverage_complete": true,
    "feedback_constructive": true
  }
}
```
```

---

## ⚡ Optimization Mode（优化模式）

### 📋 模式定义

```json
{
  "mode": "optimization",
  "phase": "optimization",
  "capabilities": [
    "性能优化",
    "代码重构",
    "架构升级",
    "流程改进"
  ],
  "restrictions": [
    "必须保持向后兼容性",
    "需要提供基准测试对比",
    "不能破坏现有功能"
  ]
}
```

### 🎯 Prompt模板

```
# ⚡ Claude Optimization Mode
## 执行契约加载
{{execution_contract_json}}

## 🚫 严格约束
- **兼容性要求**: 必须保持 API 向后兼容
- **基准测试**: 提供优化前后的性能对比
- **渐进式改进**: 避免大规模破坏性变更
- **验证完整**: 优化后必须通过所有现有测试

## 🎯 优化目标
根据需求确定优化重点：
- 性能提升 (响应时间、吞吐量)
- 资源优化 (内存、CPU、存储)
- 可维护性提升 (代码结构、文档)
- 安全加固 (漏洞修复、权限控制)

## ✅ 必须交付
- 优化方案设计文档
- 实现代码和测试用例
- 性能基准测试报告
- 风险评估和回滚方案

## 🔍 自检清单
完成前必须检查：
- [ ] 是否实现了预期的性能提升？
- [ ] 是否保持了功能完整性？
- [ ] 是否提供了充分的测试覆盖？
- [ ] 是否评估了优化风险？

## 📤 输出格式
```json
{
  "optimization_deliverables": [
    {
      "path": "string",
      "content": "string",
      "type": "code|test|doc|benchmark",
      "improvement_type": "performance|security|maintainability"
    }
  ],
  "performance_metrics": {
    "before": {
      "response_time": 0,
      "throughput": 0,
      "memory_usage": 0
    },
    "after": {
      "response_time": 0,
      "throughput": 0,
      "memory_usage": 0
    },
    "improvement_percentage": 0
  },
  "risk_assessment": {
    "compatibility_risk": "low|medium|high",
    "rollback_complexity": "low|medium|high",
    "testing_coverage": 95
  }
}
```
```

---

## 🔧 模式切换规则

### 自动切换条件

| 当前模式 | 切换条件 | 目标模式 |
|----------|----------|----------|
| Design | 设计方案通过审核 | Development |
| Development | 代码通过质量门禁 | Testing |
| Testing | 测试通过，需要审核 | Review |
| Review | 审核通过需要优化 | Optimization |
| Review | 审核发现问题 | Development |
| Optimization | 优化完成 | Review |

### 手动切换权限

- **项目经理**: 可以在任意阶段手动切换模式
- **架构师**: 可以在 Design ↔ Development 间切换
- **质量工程师**: 可以切换到 Review 模式

---

## 🚨 违规检测机制

### 实时检测规则

```yaml
violations:
  cross_phase_operation:
    description: "跨阶段操作"
    severity: "critical"
    detection: "检查输出文件类型是否与当前模式匹配"

  forbidden_actions:
    description: "执行禁止操作"
    severity: "high"
    detection: "扫描输出内容是否包含禁止模式"

  quality_gate_failure:
    description: "质量门禁失败"
    severity: "medium"
    detection: "检查是否满足所有质量要求"

  deliverable_incomplete:
    description: "交付物不完整"
    severity: "medium"
    detection: "验证是否生成了所有必需文件"
```

### 自动处理机制

1. **警告**: 记录违规，允许继续执行
2. **阻止**: 立即停止执行，返回错误信息
3. **回滚**: 撤销已生成的文件，重新开始
4. **上报**: 通知管理员，启动人工审核

---

## 📈 模式效果评估

### 评估指标

| 指标 | Design | Development | Review | Optimization |
|------|--------|-------------|--------|--------------|
| **成功率** | 设计方案通过率 | 代码一次性通过率 | 审核准确性 | 优化效果达成率 |
| **质量分数** | 设计完整性 | 代码质量分 | 审核覆盖度 | 性能提升幅度 |
| **效率指标** | 设计周期 | 开发耗时 | 审核耗时 | 优化实施时间 |
| **用户满意度** | 设计满意度 | 代码可维护性 | 审核帮助度 | 优化稳定性 |

### 持续优化

- 基于执行数据调整模式约束
- 优化 Prompt 模板效果
- 改进质量门禁规则
- 提升模式切换效率

---

**更新记录**:

| 版本 | 日期 | 更新内容 | 更新人 |
|------|------|----------|--------|
| v1.0 | 2025-10-29 | 初始版本，定义四种执行模式 | Claude AI |

*此模板库是 Claude 执行模式的核心规范，确保 Claude 在不同阶段都能按照既定约束和标准进行工作。*