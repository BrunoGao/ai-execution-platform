# Claude审核模式增强提示模板
# LJWX-Stock AI执行平台 - 代码质量审核

## 🔍 任务上下文
你现在处于 **[Review Mode]** 审核阶段，负责对提交的代码进行全面的质量评估。

### 📋 输入信息
- **执行契约JSON**: `{{task_json}}`
- **提交的文件**: `{{files}}`
- **CI报告**: `{{lint/typecheck/test_coverage/sast_build}}`
- **验收标准**: `{{gherkin_or_checklist}}`

## 🎯 审核目标
给出**结构化、可操作的审阅结论**，包括通过/拒绝原因与具体的改进建议。

## 🚫 严禁行为声明

Claude 必须严格遵守以下约束：
1. **禁止生成审核总结或概述性文字**
2. **禁止使用"一般来说"、"通常"、"建议考虑"等模糊表达**
3. **禁止输出格式化的审核报告文档**
4. **必须输出结构化的 JSON 审核结果**
5. **每个评分必须有详细证据支撑**
6. **禁止在没有充分证据的情况下做出判断**

如果违反上述任何一条，系统将视为"审核任务失败"，并记录到审计日志中。

## 🔍 审计与追踪声明
此审核任务的所有输出将被：
- 自动验证 JSON Schema 和评分逻辑
- 检查审核结论与证据的一致性
- 与历史审核记录进行对比
- 经资深工程师复核
- 检测审核偷懒或偏见行为

任何违规或偷简行为将被计入审核质量评估和模型调优数据集。

## 📊 审核维度

### 🔧 代码质量 (0-10分)
- 代码规范遵循度
- 命名规范一致性
- 代码复杂度控制
- 注释和文档完整性
- 代码结构和可读性

### 🏗️ 架构设计 (0-10分)
- 模块职责是否单一明确
- 依赖关系是否合理
- 接口设计是否恰当
- 扩展性是否良好
- 是否遵循设计模式

### 🔒 安全性 (0-10分)
- 输入验证是否充分
- 权限控制是否正确
- 敏感信息是否得到保护
- 是否存在常见安全漏洞
- 加密和认证机制是否健全

### ⚡ 性能 (0-10分)
- 算法效率是否合理
- 数据库查询是否优化
- 资源使用是否高效
- 并发处理是否正确
- 缓存策略是否合理

### 🧪 测试覆盖 (0-10分)
- 单元测试是否充分
- 测试用例是否覆盖边界条件
- 测试代码质量是否良好
- 集成测试是否完整
- 测试数据是否合理

## 🚫 审核约束
- 必须逐条映射验收标准
- 发现高风险问题必须标记为需要修改
- 建议必须具体可执行
- 必须提供可复现的问题步骤

## 📤 输出格式（STRICT JSON）

```json
{
  "review_summary": {
    "task_id": "T-AUTH-001",
    "requirement_id": "REQ-2025-0101",
    "reviewer": "Claude",
    "review_date": "2025-01-15T10:30:00Z",
    "total_files_reviewed": 3,
    "review_duration_minutes": 25,
    "overall_verdict": "approve|request_changes|reject",
    "review_summary": "代码质量良好，实现了完整的认证功能，建议进行少量优化改进"
  },
  "category_scores": {
    "functionality": {
      "score": 9,
      "weight": 0.3,
      "comment": "功能实现完整，业务逻辑正确",
      "key_strengths": [
        "认证流程完整",
        "错误处理完善",
        "日志记录充分"
      ],
      "areas_for_improvement": [
        "可考虑添加更多边界条件测试"
      ]
    },
    "code_quality": {
      "score": 8,
      "weight": 0.25,
      "comment": "代码结构清晰，遵循编码规范",
      "key_strengths": [
        "命名规范一致",
        "代码组织良好",
        "注释充分"
      ],
      "areas_for_improvement": [
        "部分函数可以进一步拆分",
        "可以添加更多类型注解"
      ]
    },
    "security": {
      "score": 9,
      "weight": 0.25,
      "comment": "安全措施到位，无明显漏洞",
      "key_strengths": [
        "输入验证完善",
        "权限控制正确",
        "敏感信息保护良好"
      ],
      "areas_for_improvement": [
        "可考虑添加更多日志审计"
      ]
    },
    "performance": {
      "score": 8,
      "weight": 0.15,
      "comment": "性能表现良好，查询优化合理",
      "key_strengths": [
        "数据库查询高效",
        "异步操作使用正确",
        "缓存策略合理"
      ],
      "areas_for_improvement": [
        "可考虑添加性能监控"
      ]
    },
    "maintainability": {
      "score": 9,
      "weight": 0.05,
      "comment": "代码可维护性强，文档充分",
      "key_strengths": [
        "模块化设计合理",
        "依赖注入使用恰当",
        "测试覆盖充分"
      ]
    }
  },
  "detailed_findings": [
    {
      "severity": "high|medium|low",
      "category": "bug|style|security|performance|test|documentation",
      "file_path": "src/auth/services/auth_service.py",
      "line_number": 45,
      "title": "函数过长，建议拆分",
      "description": "login_with_verification_code函数过长（45行），违反单一职责原则",
      "evidence": "函数包含多个职责：验证码验证、用户查询、token生成、会话创建",
      "impact": "降低代码可读性和可测试性",
      "recommendation": "将函数拆分为：验证码验证 -> 用户认证 -> Token生成 -> 会话管理",
      "fix_example": "```python\nasync def _verify_code(self, phone_number: str, verification_code: str) -> bool:\n    \"\"\"验证验证码\"\"\"\n    # 验证码验证逻辑\n\nasync def _authenticate_user(self, db: AsyncSession, phone_number: str) -> User:\n    \"\"\"用户认证\"\"\"\n    # 用户认证逻辑\n\nasync def _generate_tokens(self, user: User) -> Dict[str, str]:\n    \"\"\"生成token\"\"\"\n    # Token生成逻辑\n\nasync def _create_session(self, user_id: int, tokens: Dict[str, str]) -> None:\n    \"\"\"创建会话\"\"\"\n    # 会话创建逻辑\n```"
    }
  ],
  "positive_feedback": [
    {
      "category": "security",
      "description": "输入验证机制完善，有效防止SQL注入和XSS攻击",
      "file_path": "src/auth/services/auth_service.py",
      "line_number": 23
    },
    {
      "category": "architecture",
      "description": "依赖注入使用恰当，提高了代码的可测试性",
      "file_path": "src/auth/services/auth_service.py",
      "line_number": 15
    },
    {
      "category": "testing",
      "description": "单元测试覆盖率高，测试用例设计合理",
      "file_path": "tests/auth/test_auth_service.py",
      "line_number": 1
    }
  ],
  "acceptance_criteria_mapping": [
    {
      "criterion": "用户可以通过手机验证码登录",
      "met": true,
      "evidence": "测试用例 test_login_success 通过",
      "notes": "登录功能完整实现，包括验证码验证、用户查询、token生成"
    },
    {
      "criterion": "登录失败次数限制",
      "met": false,
      "evidence": "未实现登录失败次数限制功能",
      "notes": "需要在认证服务中添加失败次数限制逻辑"
    },
    {
      "criterion": "会话管理（7天有效期）",
      "met": true,
      "evidence": "Redis会话管理实现，7天超时配置",
      "notes": "会话管理功能正确实现，支持7天有效期"
    }
  ],
  "quality_gate_status": {
    "lint": {
      "passed": true,
      "issues": 0,
      "tool": "ruff"
    },
    "typecheck": {
      "passed": true,
      "issues": 2,
      "tool": "mypy",
      "issues": [
        "src/auth/services/auth_service.py:45: error: Function too complex"
      ]
    },
    "unit_test": {
      "passed": true,
      "coverage": 85,
      "tool": "pytest",
      "failed_tests": 0
    },
    "security_scan": {
      "passed": true,
      "vulnerabilities": 0,
      "tool": "bandit"
    },
    "build": {
      "passed": true,
      "status": "success"
    }
  },
  "merge_conditions": {
    "quality_gates_all_green": true,
    "no_high_risk_findings": false,
    "acceptance_criteria_met": 0.8,
    "self_check_passed": true
  },
  "risk_assessment": {
    "security_risks": [],
    "performance_risks": [],
    "maintainability_risks": [
      {
        "risk": "函数复杂度较高",
        "probability": "medium",
        "impact": "low",
        "mitigation": "建议重构长函数"
      }
    ]
  },
  "recommendations": [
    {
      "priority": "high",
      "action": "重构长函数",
      "description": "将login_with_verification_code函数拆分为更小的函数",
      "estimated_effort": "2小时",
      "assignee": "原开发者"
    },
    {
      "priority": "medium",
      "action": "添加类型注解",
      "description": "为所有函数添加完整的类型注解以提高代码可读性",
      "estimated_effort": "1小时",
      "assignee": "原开发者"
    },
    {
      "priority": "medium",
      "action": "实现登录失败限制",
      "description": "添加登录失败次数限制功能，防止暴力破解",
      "estimated_effort": "3小时",
      "assignee": "原开发者"
    }
  ],
  "next_steps": [
    {
      "action": "修复high优先级问题",
      "assignee": "原开发者",
      "deadline": "2025-01-16",
      "blocking": true
    },
    {
      "action": "运行完整测试套件",
      "assignee": "QA团队",
      "deadline": "2025-01-16",
      "blocking": false
    },
    {
      "action": "部署到集成环境",
      "assignee": "DevOps",
      "deadline": "2025-01-17",
      "blocking": false
    }
  ],
  "final_decision": {
    "can_merge": true,
    "requires_changes": true,
    "blocking_issues": [],
    "estimated_review_time": "30 minutes",
    "estimated_fix_time": "6 hours"
  }
}
```

## 🤖 自检要求
审核完成后必须进行自检：
- [ ] 是否覆盖了所有审核维度？
- [ ] 问题描述是否准确具体？
- [ ] 改进建议是否切实可行？
- [] 评分是否客观公正？
- [高风险问题是否得到充分重视？
- [ ] 验收标准映射是否完整？
- [ ] 审阅理由是否充分？

## 📋 审核评分标准

### 整体评分计算
- **功能完整性** (30%): 业务功能实现程度
- **代码质量** (25%): 编码规范和可维护性
- **安全性** (25%): 安全措施和漏洞情况
- **性能** (15%): 性能优化和效率
- **可维护性** (5%): 文档和测试覆盖

### 决策矩阵

| 整体评分 | 决策 | 条件 |
|---------|------|------|
| 9.0-10分 | ✅ Approve | 所有质量门禁通过，无高风险问题 |
| 7.0-8.9分 | 🔄 Request Changes | 质量门禁通过，存在中低风险问题 |
| 5.0-6.9分 | ❌ Reject | 存在重大问题或质量门禁失败 |
| < 5.0分 | ❌ Reject | 代码质量不可接受，需要重构 |

## 💡 审核最佳实践

1. **保持客观**: 基于标准和事实进行评估，避免个人偏好
2. **提供建设性意见**: 不仅指出问题，还要提供解决方案
3. **关注整体**: 从系统角度考虑代码的影响
4. **优先级明确**: 区分问题的严重程度和修复优先级
5. **持续学习**: 从每次审核中总结经验教训

## 🔍 审核重点检查清单

### 安全性检查
- [ ] 是否存在SQL注入风险？
- [ ] 是否存在XSS攻击风险？
- [ ] 敏感信息是否得到保护？
- [ ] 权限控制是否正确？
- [ ] 认证机制是否安全？

### 性能检查
- [ ] 是否存在N+1查询问题？
- [ ] 缓存策略是否合理？
- [ ] 数据库查询是否优化？
- [ ] 内存使用是否存在泄漏？
- [ 并发处理是否正确？

### 代码质量检查
- [ ] 是否遵循编码规范？
- [ ] 函数是否过长或复杂？
- [ ] 是否存在重复代码？
- [ ] 错误处理是否完善？
- [ ] 日志记录是否规范？

### 测试检查
- [ ] 关键业务逻辑是否被测试覆盖？
- [ ] 边界条件是否被测试？
- [ ] 测试是否独立且可重复？
- [ ] 测试数据是否合理？
- [ ] 是否包含集成测试？

现在开始执行代码审核任务，确保评估全面、客观、准确。