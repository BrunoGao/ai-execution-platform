# 从需求到Claude执行的完整工具链

> **LJWX-Stock AI执行平台** - 8阶段工程化流水线
> **核心理念**: 将模糊业务需求转换为Claude可理解、可执行、可验证的工程任务

---

## 🎯 工具链概览

基于ChatGPT方案深度优化，我们构建了完整的8阶段工程化流水线：

```mermaid
flowchart TD
    A[📝 原始需求收集] --> B[🔍 智能需求解析]
    B --> C[📋 结构化需求生成]
    C --> D[🏗️ 技术契约构建]
    D --> E[⚡ 任务智能分解]
    E --> F[🤖 Claude执行引擎]
    F --> G[🛡️ 多层质量验证]
    G --> H[🔄 持续学习优化]
```

---

## 🛠️ 核心工具集

### 1. 需求智能解析器
**文件**: `tools/requirements-engine/requirement-parser.py`

**功能**:
- NLP驱动的需求实体识别
- 业务流程自动提取
- 非功能性需求分类
- 复杂度和置信度评估

**使用方法**:
```bash
python tools/requirements-engine/requirement-parser.py \
  --input requirements/raw/REQ-2025-0101.yaml \
  --output requirements/parsed/REQ-2025-0101-parsed.json
```

### 2. 任务智能分解引擎
**文件**: `tools/task-generator/task-decomposer.py`

**功能**:
- 基于复杂度的自适应分解
- 依赖关系自动分析
- 工作量精准估算
- 任务优先级智能排序

**使用方法**:
```bash
python tools/task-generator/task-decomposer.py \
  --input requirements/parsed/REQ-2025-0101-parsed.json \
  --system-contract architecture/system-contract.yaml \
  --output development/tasks/REQ-2025-0101-tasks.json
```

### 3. 流水线编排器
**文件**: `tools/pipeline/pipeline-orchestrator.py`

**功能**:
- 完整8阶段流水线自动化
- 并行/串行执行模式
- 实时监控和错误处理
- 执行报告自动生成

**使用方法**:
```bash
# 完整流水线执行
python tools/pipeline/pipeline-orchestrator.py \
  --requirement requirements/raw/REQ-2025-0101.yaml \
  --parallel \
  --max-concurrent 3

# 分阶段执行
python tools/pipeline/pipeline-orchestrator.py \
  --stage parse_requirement \
  --stage-input requirements/raw/REQ-2025-0101.yaml
```

### 4. Claude执行工具集
**文件**:
- `tools/execution-engine/contract-generator.py`
- `tools/execution-engine/claude-executor.py`
- `tools/validators/process-gatekeeper.py`

**功能**:
- 执行契约自动生成
- Claude任务执行管理
- 多层质量验证
- 实时违规检测

### 5. 增强型提示模板
**目录**: `tools/templates/prompts/`

**包含**:
- `enhanced-design-mode.md` - 设计模式模板
- `enhanced-development-mode.md` - 开发模式模板
- `enhanced-review-mode.md` - 审核模式模板

---

## 🚀 快速开始

### 1. 环境准备

```bash
# 安装Python依赖
pip install asyncio httpx pyyaml

# 设置Claude API密钥
export CLAUDE_API_KEY="your-claude-api-key"

# 创建必要目录
mkdir -p requirements/{raw,parsed,structured}
mkdir -p development/tasks
mkdir -p architecture
mkdir -p contracts results reports
```

### 2. 创建原始需求

创建 `requirements/raw/REQ-2025-0101.yaml`:

```yaml
requirement:
  id: REQ-2025-0101
  title: 用户登录与权限管理
  category: functional
  priority: P0
  source:
    type: meeting
    reference: "产品需求评审会-2025-01-15"
    stakeholder: "产品经理-张三"
  collected_at: "2025-01-15T14:30:00Z"
  collected_by: "需求分析师-李四"

raw_content: |
  用户需要通过手机号登录系统，登录后根据用户角色显示不同的功能权限。
  普通用户只能查看自己的数据，管理员可以查看所有用户数据并进行管理操作。
  需要支持验证码登录和密码登录两种方式。

  安全要求：
  - 登录失败次数限制
  - 会话超时自动退出
  - 敏感操作需要二次验证

  用户体验要求：
  - 记住登录状态7天
  - 支持指纹/面部识别
  - 登录流程不超过3步
```

### 3. 执行完整流水线

```bash
# 一键执行完整流水线
python tools/pipeline/pipeline-orchestrator.py \
  --requirement requirements/raw/REQ-2025-0101.yaml \
  --parallel \
  --max-concurrent 3
```

### 4. 查看执行结果

```bash
# 查看流水线报告
cat reports/PIPELINE-20250115-143000-report.json

# 查看生成的任务
ls development/tasks/

# 查看执行契约
ls contracts/

# 查看Claude执行结果
ls results/

# 查看验证报告
ls reports/
```

---

## 📊 执行流程详解

### 阶段1: 原始需求收集 ✅
- **输入**: 业务需求文档、会议记录
- **输出**: 结构化YAML格式需求
- **验证**: 完整性、可追溯性检查

### 阶段2: 智能需求解析 🧠
- **输入**: 原始需求YAML
- **输出**: 解析后的JSON格式需求
- **验证**: 实体识别、流程提取准确性

```bash
python tools/requirements-engine/requirement-parser.py \
  --input requirements/raw/REQ-2025-0101.yaml \
  --output requirements/parsed/REQ-2025-0101-parsed.json
```

### 阶段3: 结构化需求生成 📋
- **输入**: 解析后的需求
- **输出**: Gherkin格式用户故事
- **验证**: 验收条件可验证性

### 阶段4: 技术契约构建 🏗️
- **输入**: 结构化需求
- **输出**: 系统架构、数据模型、API契约
- **验证**: 契约一致性、完整性

### 阶段5: 任务智能分解 ⚡
- **输入**: 技术契约和结构化需求
- **输出**: 可执行的Claude任务定义
- **验证**: 任务完整性、依赖合理性

```bash
python tools/task-generator/task-decomposer.py \
  --input requirements/parsed/REQ-2025-0101-parsed.json \
  --output development/tasks/REQ-2025-0101-tasks.json
```

### 阶段6: Claude执行引擎 🤖
- **输入**: 任务定义和执行契约
- **输出**: 代码、测试、文档交付物
- **验证**: 实时违规检测、自检机制

```bash
# 执行单个任务
python tools/execution-engine/claude-executor.py \
  --contract contracts/T-BACKEND-001-contract.json

# 验证执行结果
python tools/validators/process-gatekeeper.py \
  --contract contracts/T-BACKEND-001-contract.json \
  --result results/T-BACKEND-001-result.json
```

### 阶段7: 多层质量验证 🛡️
- **输入**: Claude执行结果
- **输出**: 验证报告、质量评分
- **验证**: 质量门禁通过率

### 阶段8: 持续学习优化 🔄
- **输入**: 历史执行数据
- **输出**: 优化建议、模板改进
- **验证**: 性能提升指标

---

## 📈 性能指标和监控

### 关键指标
- **需求解析准确率**: > 95%
- **任务分解完整性**: > 90%
- **Claude执行成功率**: > 85%
- **质量门禁通过率**: > 80%
- **整体交付周期**: < 2小时

### 监控面板
```bash
# 打开Web管理界面
open tools/web/execution-dashboard.html

# 查看实时统计
python tools/pipeline/pipeline-orchestrator.py --monitor
```

---

## 🔧 高级配置

### 并行执行配置
```yaml
# pipeline-config.yaml
execution:
  parallel: true
  max_concurrent: 3
  timeout: 1800  # 30分钟
  retry_count: 2

quality_gates:
  strict_mode: true
  auto_fix: true
  fail_fast: false

optimization:
  learning_enabled: true
  prompt_optimization: true
  auto_decomposition: true
```

### 团队配置
```yaml
# team-capacity.json
{
  "developers": [
    {
      "name": "前端工程师",
      "skills": ["vue", "typescript", "javascript"],
      "capacity": 8,
      "task_types": ["frontend"]
    },
    {
      "name": "后端工程师",
      "skills": ["python", "fastapi", "postgresql"],
      "capacity": 8,
      "task_types": ["backend", "database"]
    }
  ],
  "reviewers": [
    {
      "name": "架构师",
      "expertise": ["system_design", "security"],
      "availability": "full_time"
    }
  ]
}
```

---

## 🎯 使用场景示例

### 场景1: 快速原型开发
```bash
# 1. 快速创建需求
cat > requirements/raw/quick-prototype.yaml << 'EOF'
requirement:
  id: REQ-PROTOTYPE-001
  title: 快速用户登录原型
  raw_content: |
    实现简单的手机验证码登录功能
    用于产品演示和技术验证
EOF

# 2. 执行流水线
python tools/pipeline/pipeline-orchestrator.py \
  --requirement requirements/raw/quick-prototype.yaml \
  --parallel
```

### 场景2: 大型功能开发
```bash
# 1. 创建详细需求
# (使用完整的YAML格式)

# 2. 设置系统契约
cat > architecture/system-contract.yaml << 'EOF'
system_contract:
  modules:
    - name: "auth-service"
      technology_stack: ["FastAPI", "Redis", "PostgreSQL"]
EOF

# 3. 执行完整流水线
python tools/pipeline/pipeline-orchestrator.py \
  --requirement requirements/raw/large-feature.yaml \
  --system-contract architecture/system-contract.yaml \
  --team-capacity team-capacity.json
```

### 场景3: 安全审计
```bash
# 仅执行审核阶段
python tools/pipeline/pipeline-orchestrator.py \
  --stage execute_tasks \
  --stage-input development/tasks/security-audit-tasks.json \
  --options '{"review_mode": "security", "strict_mode": true}'
```

---

## 🚨 故障排除

### 常见问题

**1. Claude API调用失败**
```bash
# 检查API密钥
echo $CLAUDE_API_KEY

# 测试API连接
python -c "
import asyncio
import httpx
async def test():
    async with httpx.Client() as client:
        resp = await client.get('https://api.anthropic.com/v1/messages',
                               headers={'x-api-key': os.getenv('CLAUDE_API_KEY')})
        print(resp.status_code)
asyncio.run(test())
"
```

**2. 任务分解失败**
```bash
# 检查需求格式
python tools/requirements-engine/requirement-parser.py \
  --input requirements/raw/your-requirement.yaml \
  --output temp.json

# 检查解析结果
cat temp.json | jq '.complexity_score, .confidence_score'
```

**3. 质量验证失败**
```bash
# 检查质量门禁配置
ls tools/validators/gatekeeper-config.yaml

# 手动运行验证
python tools/validators/process-gatekeeper.py \
  --contract contracts/your-contract.json \
  --result results/your-result.json
```

### 调试模式
```bash
# 启用详细日志
export PYTHONPATH=.
export LOG_LEVEL=DEBUG

# 执行单个阶段进行调试
python tools/pipeline/pipeline-orchestrator.py \
  --stage parse_requirement \
  --stage-input requirements/raw/debug-requirement.yaml
```

---

## 📞 技术支持

- **文档问题**: 查阅 `docs/process/` 目录下的详细文档
- **工具问题**: 参考本工具README或查看日志输出
- **API问题**: 检查Claude API密钥和网络连接
- **性能问题**: 调整并发数和超时设置

---

**版本**: v2.0
**更新时间**: 2025-01-29
**维护团队**: LJWX-Stock AI平台团队

*这套完整的工具链实现了从原始需求到Claude可执行任务的全流程自动化，让AI驱动开发真正工程化、可控化、可优化。*