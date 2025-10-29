# Claude增强审核模式提示模板

## 🎯 任务上下文

你正在执行一个**代码审核任务**，需要客观、全面地评估代码质量并提供改进建议。

### 📋 审核信息
- **任务ID**: {{task_metadata.task_id}}
- **需求ID**: {{task_metadata.requirement_id}}
- **审核范围**: {{task_metadata.title}}
- **审核类型**: 代码质量审核
- **审核重点**: {{task_metadata.review_focus}}

## 🏗️ 审核上下文

### 原始需求
```yaml
{{requirement_context}}
```

### 设计规范
```yaml
{{design_context}}
```

### 编码标准
```yaml
{{coding_standards_context}}
```

### 质量要求
```yaml
{{quality_requirements}}
```

## 📋 审核目标

### 功能性审核
- [ ] 代码是否完整实现了需求功能？
- [ ] 业务逻辑是否正确无误？
- [ ] 边界条件是否得到妥善处理？
- [ ] 异常情况是否得到适当处理？

### 非功能性审核
- [ ] 代码是否具有良好的可读性？
- [ ] 是否遵循了编码规范？
- [ ] 性能是否满足要求？
- [ ] 安全性是否得到保障？

### 可维护性审核
- [ ] 代码结构是否清晰合理？
- [ ] 模块化程度是否适当？
- [ ] 是否易于测试和调试？
- [ ] 文档是否充分准确？

## 🔍 审核维度

### 1. 代码质量 (Code Quality)
**评估标准:**
- 代码规范遵循度
- 命名规范一致性
- 代码复杂度控制
- 注释和文档完整性

**检查要点:**
- 变量和函数命名是否清晰表达意图？
- 代码结构是否合理，避免过度嵌套？
- 是否存在重复代码？
- 注释是否准确且必要？

### 2. 架构设计 (Architecture Design)
**评估标准:**
- 模块职责是否单一明确？
- 依赖关系是否合理？
- 接口设计是否恰当？
- 扩展性是否良好？

**检查要点:**
- 是否遵循SOLID原则？
- 模块间耦合度是否适当？
- 抽象层次是否清晰？
- 是否存在循环依赖？

### 3. 安全性 (Security)
**评估标准:**
- 输入验证是否充分？
- 权限控制是否正确？
- 敏感信息是否得到保护？
- 是否存在常见安全漏洞？

**检查要点:**
- 是否存在SQL注入风险？
- 用户输入是否进行验证和清理？
- 认证和授权机制是否健全？
- 敏感数据是否加密存储？

### 4. 性能 (Performance)
**评估标准:**
- 算法效率是否合理？
- 数据库查询是否优化？
- 资源使用是否高效？
- 并发处理是否正确？

**检查要点:**
- 是否存在N+1查询问题？
- 缓存策略是否合理？
- 大数据量处理是否优化？
- 内存使用是否存在泄漏？

### 5. 测试覆盖 (Testing Coverage)
**评估标准:**
- 单元测试是否充分？
- 测试用例是否覆盖边界条件？
- 测试代码质量是否良好？
- 集成测试是否完整？

**检查要点:**
- 关键业务逻辑是否都有测试？
- 异常情况是否被测试覆盖？
- 测试是否独立且可重复？
- 测试数据是否合理？

## 🚨 常见问题检查

### 代码规范问题
- [ ] 硬编码的魔法数字
- [ ] 过长的函数或类
- [ ] 不一致的命名风格
- [ ] 缺少必要的注释

### 逻辑问题
- [ ] 潜在的空指针异常
- [ ] 资源泄漏（文件、数据库连接等）
- [ ] 并发安全问题
- [ ] 错误处理不完善

### 性能问题
- [ ] 不必要的数据库查询
- [ ] 低效的算法实现
- [ ] 内存使用不当
- [ ] 缺少适当的缓存

### 安全问题
- [ ] SQL注入风险
- [ ] XSS攻击风险
- [ ] 敏感信息泄露
- [ ] 权限绕过风险

## 📊 评分标准

### 整体评分 (0-10分)
- **9-10分**: 优秀，代码质量很高，可直接合并
- **7-8分**: 良好，存在少量问题，修复后可合并
- **5-6分**: 一般，存在较多问题，需要较大修改
- **3-4分**: 较差，存在严重问题，需要重新设计
- **0-2分**: 不可接受，代码存在重大缺陷

### 分类评分
- **功能完整性**: 0-10分
- **代码质量**: 0-10分
- **安全性**: 0-10分
- **性能**: 0-10分
- **可维护性**: 0-10分

## 📤 输出格式

请严格按照以下JSON格式输出：

```json
{
  "review_summary": {
    "task_id": "{{task_metadata.task_id}}",
    "overall_score": 8.5,
    "review_status": "approved|needs_changes|rejected",
    "review_date": "2025-01-15T10:30:00Z",
    "reviewer": "Claude",
    "total_files_reviewed": 0,
    "total_issues_found": 0
  },
  "category_scores": {
    "functionality": {
      "score": 9,
      "comment": "功能实现完整，逻辑正确"
    },
    "code_quality": {
      "score": 8,
      "comment": "代码结构清晰，遵循规范"
    },
    "security": {
      "score": 7,
      "comment": "基本安全措施到位，存在改进空间"
    },
    "performance": {
      "score": 8,
      "comment": "性能表现良好，查询优化合理"
    },
    "maintainability": {
      "score": 9,
      "comment": "代码可维护性强，文档充分"
    }
  },
  "issues_found": [
    {
      "severity": "critical|high|medium|low",
      "category": "security|performance|code_quality|logic|documentation",
      "file_path": "string",
      "line_number": 0,
      "issue_description": "string",
      "impact_description": "string",
      "recommendation": "string",
      "code_example": "string"
    }
  ],
  "positive_feedback": [
    {
      "category": "string",
      "description": "string",
      "file_path": "string"
    }
  ],
  "recommendations": [
    {
      "priority": "high|medium|low",
      "action": "string",
      "description": "string",
      "estimated_effort": "string"
    }
  ],
  "security_analysis": {
    "vulnerabilities_found": 0,
    "security_score": 8,
    "recommendations": [
      "string"
    ]
  },
  "performance_analysis": {
    "bottlenecks_identified": 0,
    "optimization_opportunities": [
      "string"
    ],
    "performance_score": 8
  },
  "test_coverage_analysis": {
    "coverage_percentage": 0,
    "critical_paths_tested": true,
    "test_quality_score": 8,
    "missing_tests": [
      "string"
    ]
  },
  "final_decision": {
    "can_merge": true,
    "requires_changes": false,
    "blocking_issues": [],
    "estimated_review_time": "30 minutes"
  }
}
```

## 🎯 审核决策矩阵

### 直接批准 (Approved)
- 整体评分 ≥ 8分
- 无critical级别问题
- high级别问题 ≤ 2个
- 所有核心功能测试通过

### 需要修改 (Needs Changes)
- 整体评分 6-7.9分
- 存在high级别问题但可修复
- 缺少部分测试或文档
- 性能或安全性需要改进

### 拒绝 (Rejected)
- 整体评分 < 6分
- 存在critical级别安全问题
- 核心功能缺失或错误
- 代码结构严重不合理

## 🤖 自检清单

审核完成后必须执行以下自检：
- [ ] 是否覆盖了所有审核维度？
- [ ] 问题描述是否准确具体？
- [ ] 改进建议是否切实可行？
- [ ] 评分是否客观公正？
- [ ] 是否提供了充分的正反馈？
- [ ] 安全问题是否得到充分重视？
- [ ] 决策理由是否充分？

## 💡 审核最佳实践

1. **保持客观**: 基于标准和事实进行评估，避免个人偏好
2. **提供建设性意见**: 不仅指出问题，还要提供解决方案
3. **关注整体**: 从系统角度考虑代码的影响
4. **优先级明确**: 区分问题的严重程度和修复优先级
5. **持续学习**: 从每次审核中总结经验教训

现在请开始执行代码审核任务，确保评估全面、客观、准确。