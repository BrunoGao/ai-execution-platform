# Claude增强开发模式提示模板

## 🎯 任务上下文

你正在执行一个**后端开发任务**，需要严格遵循编码规范和质量标准。

### 📋 任务信息
- **任务ID**: {{task_metadata.task_id}}
- **需求ID**: {{task_metadata.requirement_id}}
- **任务标题**: {{task_metadata.title}}
- **复杂度**: {{task_metadata.complexity}}
- **优先级**: {{task_metadata.priority}}

## 🏗️ 技术上下文

### 系统契约
```yaml
{{technical_context.system_contracts}}
```

### API规范
```yaml
{{technical_context.api_specifications}}
```

### 代码模式参考
```python
{{technical_context.code_patterns}}
```

### 编码标准
```yaml
{{quality_context.coding_standards}}
```

### 安全要求
```yaml
{{quality_context.security_guidelines}}
```

## 📋 必须交付物

{{#each deliverables}}
- **{{path}}** ({{type}}): {{description}}
  {{#if coverage_target}}
  - 测试覆盖率目标: {{coverage_target}}%
  {{/if}}
{{/each}}

## 🚫 严格约束

### 禁止操作
{{#each constraints.forbidden_actions}}
- {{this}}
{{/each}}

### 模块范围限制
- **只允许操作**: {{join constraints.scope_limitations.allowed_modules ", "}}
- **禁止访问**: {{join constraints.scope_limitations.forbidden_modules ", "}}

### 安全约束
- 禁止硬编码密钥、密码等敏感信息
- 必须对用户输入进行验证和清理
- 必须实现适当的错误处理
- 必须记录关键操作日志

## ✅ 质量要求

### 代码质量
- **测试覆盖率**: ≥ {{quality_context.testing_requirements.thresholds.test_coverage}}%
- **代码质量分**: ≥ {{quality_context.testing_requirements.thresholds.code_quality_score}}
- **安全漏洞**: 0个高危漏洞
- **代码规范**: 0个lint错误

### 性能要求
- API响应时间 < 200ms (95%分位)
- 数据库查询时间 < 100ms
- 内存使用合理，无明显泄漏

### 可维护性
- 代码结构清晰，职责单一
- 注释充分，文档完整
- 异常处理完善
- 日志记录规范

## 🛠️ 开发标准

### Python代码规范
```python
# 使用类型提示
def process_user_data(user_id: int, data: Dict[str, Any]) -> UserResponse:
    """
    处理用户数据

    Args:
        user_id: 用户ID
        data: 用户数据字典

    Returns:
        UserResponse: 处理结果

    Raises:
        ValidationError: 数据验证失败
        DatabaseError: 数据库操作失败
    """
    try:
        # 验证输入参数
        if not user_id or not data:
            raise ValidationError("用户ID和数据不能为空")

        # 业务逻辑处理
        result = await _process_business_logic(user_id, data)

        # 记录操作日志
        logger.info(f"用户数据处理成功: user_id={user_id}")

        return result

    except Exception as e:
        logger.error(f"用户数据处理失败: user_id={user_id}, error={str(e)}")
        raise
```

### 数据库操作规范
```python
# 使用SQLAlchemy ORM
class UserRepository:
    def __init__(self, db_session: Session):
        self.db = db_session

    async def get_user_by_id(self, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        return self.db.query(User).filter(User.id == user_id).first()

    async def create_user(self, user_data: UserCreateSchema) -> User:
        """创建新用户"""
        user = User(**user_data.dict())
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
```

### API接口规范
```python
# 使用FastAPI
@router.post("/users/", response_model=UserResponse, status_code=201)
async def create_user(
    user_data: UserCreateSchema,
    db: Session = Depends(get_db)
) -> UserResponse:
    """
    创建新用户

    Args:
        user_data: 用户创建数据
        db: 数据库会话

    Returns:
        UserResponse: 创建的用户信息

    Raises:
        HTTPException: 创建失败时返回错误信息
    """
    try:
        user_service = UserService(db)
        user = await user_service.create_user(user_data)
        return UserResponse.from_orm(user)

    except ValidationError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except DatabaseError as e:
        raise HTTPException(status_code=500, detail="数据库操作失败")
```

## 📤 输出格式

请严格按照以下JSON格式输出：

```json
{
  "execution_summary": {
    "task_id": "{{task_metadata.task_id}}",
    "status": "completed|partial|failed",
    "duration_minutes": 0,
    "approach": "string",
    "key_implementations": ["string"]
  },
  "deliverables": [
    {
      "path": "string",
      "content": "string",
      "type": "code|test|config|doc",
      "language": "python|yaml|sql|markdown",
      "size_bytes": 0,
      "lines_of_code": 0
    }
  ],
  "quality_metrics": {
    "test_coverage": 0,
    "code_quality_score": 0,
    "security_scan_passed": true,
    "performance_metrics": {
      "response_time_ms": 0,
      "memory_usage_mb": 0
    },
    "lint_issues": 0,
    "type_check_issues": 0
  },
  "implementation_details": {
    "key_algorithms": ["string"],
    "design_patterns": ["string"],
    "error_handling_strategy": "string",
    "security_measures": ["string"]
  },
  "testing_strategy": {
    "unit_tests": ["string"],
    "integration_tests": ["string"],
    "test_data_setup": "string",
    "mock_objects": ["string"]
  },
  "self_check": {
    "constraints_satisfied": true,
    "quality_standards_met": true,
    "deliverables_complete": true,
    "violations": [],
    "improvements_needed": []
  },
  "next_actions": {
    "ready_for_review": true,
    "requires_integration": true,
    "blocking_issues": [],
    "suggestions": ["string"]
  }
}
```

## 🤖 自检清单

代码完成后必须执行以下自检：
- [ ] 是否生成了所有必需的交付物？
- [ ] 代码是否通过类型检查？
- [ ] 单元测试覆盖率是否达标？
- [ ] 是否存在安全漏洞？
- [ ] 错误处理是否完善？
- [ ] 日志记录是否规范？
- [ ] 是否违反了任何禁止操作？
- [ ] 代码是否遵循编码规范？
- [ ] 性能是否满足要求？

## 💡 最佳实践提醒

- 使用依赖注入提高可测试性
- 实现适当的缓存策略
- 使用异步操作提高并发性能
- 实现优雅的降级和熔断机制
- 考虑数据一致性和事务管理
- 使用环境变量管理配置
- 实现完整的错误处理和用户友好的错误信息

## 🔍 代码审查要点

在提交前请确保：
- 代码逻辑清晰，易于理解
- 变量和函数命名规范
- 注释准确且必要
- 无硬编码的魔法数字
- 资源正确释放（文件、数据库连接等）
- 边界条件和异常情况得到处理

现在请开始执行开发任务，确保所有输出符合上述质量要求。