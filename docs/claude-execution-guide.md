# Claude执行优化指南

## 🎯 文件结构优化建议

当前生成的文件结构需要补充以下关键文件，以便Claude更好地执行：

### 📁 建议的完整文件结构

```
execution-output/
├── README.md                           # 📖 执行指南和项目说明
├── requirements.txt                    # 📦 Python依赖包
├── .env.example                       # 🔧 环境变量配置示例
├── pyproject.toml                     # 🏗️ 项目配置
├── src/                               # 📂 源代码目录
│   ├── __init__.py
│   ├── api/                           # API接口层
│   │   ├── __init__.py
│   │   ├── auth.py                    # 认证相关API
│   │   └── dependencies.py            # API依赖项
│   ├── core/                          # 🔧 核心业务逻辑
│   │   ├── __init__.py
│   │   ├── auth.py                    # 认证核心逻辑
│   │   ├── security.py                # 安全相关功能
│   │   └── config.py                  # 配置管理
│   ├── models/                        # 🗄️ 数据模型
│   │   ├── __init__.py
│   │   ├── user.py                    # 用户模型
│   │   └── auth.py                    # 认证模型
│   ├── schemas/                       # 📋 Pydantic模式
│   │   ├── __init__.py
│   │   ├── auth.py                    # 认证相关模式
│   │   └── user.py                    # 用户相关模式
│   └── utils/                         # 🛠️ 工具函数
│       ├── __init__.py
│       ├── database.py               # 数据库工具
│       └── security.py               # 安全工具
├── tests/                             # 🧪 测试目录
│   ├── __init__.py
│   ├── conftest.py                   # pytest配置
│   ├── test_auth.py                  # 认证测试
│   └── test_user.py                  # 用户测试
├── alembic/                          # 🔄 数据库迁移
│   ├── versions/
│   └── alembic.ini
├── docs/                             # 📚 文档目录
│   ├── api.md                        # API文档
│   └── deployment.md                 # 部署文档
├── scripts/                          # 📜 脚本目录
│   ├── init_db.py                    # 数据库初始化
│   └── run_dev.py                    # 开发环境启动
├── work-items.json                   # 📋 工作项定义
├── design/                           # 🎨 技术设计契约
├── contracts/                        # 📄 Claude执行契约
├── templates/                        # 📝 代码模板
│   ├── api_template.py               # API模板
│   ├── model_template.py             # 模型模板
│   └── test_template.py              # 测试模板
└── examples/                         # 💡 代码示例
    ├── auth_example.py               # 认证示例
    └── user_example.py               # 用户示例
```

## 🚀 Prompt优化策略

### 1. 增强任务描述的明确性

**当前问题**: 任务描述过于泛泛
**优化方案**:
- 添加具体的实现步骤
- 提供代码示例和模板
- 明确文件结构和命名约定

### 2. 添加代码模板和示例

**关键文件**:
- `templates/api_template.py` - FastAPI标准模板
- `templates/model_template.py` - SQLAlchemy模型模板
- `templates/test_template.py` - pytest测试模板
- `examples/auth_example.py` - 完整认证示例

### 3. 完善技术设计契约

**改进内容**:
- 详细的API schema定义
- 完整的数据模型字段说明
- 数据库连接和配置信息
- 错误处理和异常定义

### 4. 优化执行上下文

**增强内容**:
- 添加代码示例和模板文件
- 提供项目结构指导
- 详细的实现步骤说明
- 质量标准和检查清单

## 📝 Prompt模板优化示例

### 优化前 vs 优化后

#### 优化前的任务描述
```
## 任务目标
实现用户认证功能 - API开发，确保满足所有业务需求和技术要求。
```

#### 优化后的任务描述
```
## 任务目标
实现用户认证功能 - API开发，包含登录、注册、令牌刷新和登出功能。

## 具体实现步骤
1. **创建用户模型** (src/models/user.py)
   - 定义User表结构，包含id, username, email, password_hash等字段
   - 实现用户创建和验证方法

2. **实现认证API** (src/api/auth.py)
   - POST /api/v1/auth/login - 用户登录
   - POST /api/v1/auth/register - 用户注册
   - POST /api/v1/auth/refresh - 令牌刷新
   - POST /api/v1/auth/logout - 用户登出

3. **创建Pydantic模式** (src/schemas/auth.py)
   - LoginRequest/Response模式
   - RegisterRequest/Response模式
   - User模式定义

4. **实现安全工具** (src/utils/security.py)
   - 密码哈希和验证
   - JWT令牌生成和验证
   - 密码强度验证

## 代码模板参考
参考 templates/ 目录中的标准模板，确保代码风格一致。

## 质量检查清单
- [ ] 所有API端点都有输入验证
- [ ] 密码使用bcrypt哈希存储
- [ ] JWT令牌包含必要的声明
- [ ] 错误处理覆盖所有边界条件
- [ ] 单元测试覆盖率达到90%+
```

## 🔧 实施建议

1. **立即实施**: 创建优化的prompt模板
2. **短期优化**: 添加代码模板和示例
3. **中期完善**: 完善技术设计契约
4. **长期维护**: 建立模板库和最佳实践文档

这样的优化将大大提高Claude执行任务的准确性和代码质量。