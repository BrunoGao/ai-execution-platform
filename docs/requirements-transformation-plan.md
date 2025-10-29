# 原始需求转化方案设计

> **目标**: 将docs/requirements目录中的需求文档转化为requirements/raw目录中的标准化YAML格式
> **版本**: v1.0
> **创建日期**: 2025-01-29
> **状态**: 方案设计阶段

---

## 🎯 转化目标与原则

### 转化目标

1. **结构化提取**: 从Markdown文档中提取结构化的需求信息
2. **标准化格式**: 将需求转换为统一的YAML格式，便于AI解析和执行
3. **完整性保证**: 确保关键信息不丢失，保持需求的完整性
4. **自动化处理**: 通过工具链实现自动化的批量转化
5. **质量验证**: 对转化结果进行验证和质量评估

### 转化原则

- **最小信息损失**: 尽可能保留原始需求的所有关键信息
- **语义等价性**: 转化后的需求在语义上与原始需求等价
- **结构一致性**: 使用统一的YAML结构标准
- **可追溯性**: 保留原始文档的来源和版本信息
- **可扩展性**: 支持新的需求类型和字段扩展

---

## 📋 现有需求文档分析

### 文档结构概览

```
docs/requirements/
├── README.md                      # 总体需求规格说明书
├── 01-platform-overview.md        # 平台概述
├── 02-user-stories.md             # 用户故事
├── 03-mvp-implementation-plan.md  # MVP实施计划
├── 04-technical-specifications.md # 技术规范
├── 05-frontend-ui-design-optimization.md # 前端UI设计优化
├── 06-implementation-roadmap.md   # 实施路线图
├── 07-api-specification.md        # API规范
├── INDEX.md                       # 索引
└── README.md                      # 说明文档
```

### 文档类型分类

#### 1. 概述类文档
- `01-platform-overview.md` - 平台概述和背景
- `README.md` - 总体需求规格说明书

#### 2. 功能需求类文档
- `02-user-stories.md` - 用户故事和功能需求
- `07-api-specification.md` - API接口需求

#### 3. 实施计划类文档
- `03-mvp-implementation-plan.md` - MVP实施计划
- `06-implementation-roadmap.md` - 实施路线图

#### 4. 技术规范类文档
- `04-technical-specifications.md` - 技术架构和规范
- `05-frontend-ui-design-optimization.md` - UI设计需求

### 关键信息提取点

#### 1. 基本信息
- 需求ID和标题
- 优先级 (P0-P4)
- 需求类型 (functional/non-functional)
- 负责人和相关方
- 时间计划

#### 2. 功能描述
- 业务场景和用户故事
- 功能特性清单
- 验收标准
- 约束条件

#### 3. 技术要求
- 技术栈要求
- 性能指标
- 安全要求
- 集成要求

#### 4. 上下文信息
- 依赖关系
- 风险评估
- 影响范围
- 成功标准

---

## 🏗️ 转化架构设计

### 转化流程架构

```mermaid
graph TD
    A[Markdown需求文档] --> B[文档解析器]
    B --> C[信息提取器]
    C --> D[需求分类器]
    D --> E[YAML生成器]
    E --> F[质量验证器]
    F --> G[标准化YAML文件]

    subgraph "处理阶段"
        B[文档解析器]
        C[信息提取器]
        D[需求分类器]
    end

    subgraph "输出阶段"
        E[YAML生成器]
        F[质量验证器]
    end
```

### 核心组件设计

#### 1. 文档解析器 (DocumentParser)

**功能**: 解析Markdown文档结构，提取章节和内容

**输入**: Markdown文件路径
**输出**: 结构化的文档内容

**主要方法**:
- `parse_markdown(file_path)`: 解析Markdown文件
- `extract_sections(content)`: 提取章节结构
- `identify_content_type(section)`: 识别内容类型

#### 2. 信息提取器 (InformationExtractor)

**功能**: 从结构化内容中提取关键需求信息

**支持的提取模式**:
- **用户故事模式**: 提取As/I/So/验收标准
- **功能需求模式**: 提取功能描述和特性
- **技术规范模式**: 提取技术要求和指标
- **计划任务模式**: 提取任务和时间安排

**提取规则**:
```python
EXTRACTION_RULES = {
    "user_story": {
        "pattern": r"作为\s+(.*?)，我希望能够\s+(.*?)，以便\s+(.*?)(?=\n\n|\n#|\Z)",
        "fields": ["actor", "goal", "purpose"]
    },
    "acceptance_criteria": {
        "pattern": r"验收标准.*?\n([-\s]*\[.*?\].*?)(?=\n\n|\n#|\Z)",
        "fields": ["criteria"]
    },
    "priority": {
        "pattern": r"优先级.*?[Pp](\d+)",
        "fields": ["priority"]
    },
    "epic": {
        "pattern": r"Epic\s+\d+[:：]\s*(.*?)(?=\n\n|\n#|\Z)",
        "fields": ["epic"]
    }
}
```

#### 3. 需求分类器 (RequirementClassifier)

**功能**: 根据内容特征对需求进行分类

**分类维度**:
- **需求类型**: functional, non-functional, constraint, enhancement
- **复杂度**: simple, moderate, complex
- **优先级**: P0, P1, P2, P3, P4
- **模块归属**: frontend, backend, infrastructure, integration

**分类规则**:
```python
CLASSIFICATION_RULES = {
    "functional": ["功能", "特性", "用户故事", "Epic"],
    "non_functional": ["性能", "安全", "可用性", "可维护性"],
    "technical": ["架构", "技术栈", "API", "数据库"],
    "ui": ["界面", "UI", "交互", "设计"],
    "infrastructure": ["部署", "监控", "环境", "配置"]
}
```

#### 4. YAML生成器 (YAMLGenerator)

**功能**: 根据提取的信息生成标准化YAML格式

**YAML模板结构**:
```yaml
requirement:
  id: "REQ-YYYY-MMDD-XXX"
  title: "需求标题"
  type: "functional|non-functional|technical|ui|infrastructure"
  priority: "P0|P1|P2|P3|P4"
  complexity: "simple|moderate|complex"

  # 元数据
  metadata:
    source_document: "docs/requirements/XX-xxx.md"
    section: "章节名称"
    extracted_at: "2025-01-29T10:30:00Z"
    extracted_by: "requirement_transformation_tool"
    version: "v1.0"

  # 需求来源
  source:
    type: "user_story|technical_spec|implementation_plan|api_spec"
    stakeholder: "PM|Architect|Developer|Admin"
    business_context: "业务背景描述"
    related_epics: ["EPIC-001", "EPIC-002"]

  # 核心内容
  content:
    description: "详细需求描述"
    user_stories:
      - actor: "用户角色"
        goal: "用户目标"
        purpose: "实现目的"
        acceptance_criteria: ["验收标准1", "验收标准2"]
    features: ["功能特性1", "功能特性2"]
    constraints: ["约束条件1", "约束条件2"]

  # 技术要求
  technical:
    tech_stack: ["技术栈1", "技术栈2"]
    performance_requirements:
      response_time: "< 200ms"
      throughput: "> 1000 tps"
    security_requirements: ["安全要求1", "安全要求2"]
    integration_points: ["集成点1", "集成点2"]

  # 验收标准
  acceptance_criteria:
    functional: ["功能验收标准1", "功能验收标准2"]
    non_functional: ["非功能验收标准1", "非功能验收标准2"]
    definition_of_done: ["完成标准1", "完成标准2"]

  # 依赖和约束
  dependencies:
    upstream_requirements: ["REQ-001", "REQ-002"]
    downstream_requirements: ["REQ-003", "REQ-004"]
    external_dependencies: ["外部依赖1", "外部依赖2"]
    blockers: ["阻塞因素1", "阻塞因素2"]

  # 质量属性
  quality_attributes:
    testability: "high|medium|low"
    maintainability: "high|medium|low"
    scalability: "high|medium|low"
    security: "high|medium|low"

  # 成功指标
  success_metrics:
    business_metrics: ["业务指标1", "业务指标2"]
    technical_metrics: ["技术指标1", "技术指标2"]
    quality_metrics: ["质量指标1", "质量指标2"]
```

---

## 🔧 实现方案

### 转化工具设计

#### 1. 核心工具架构

```
tools/requirements-transformation/
├── document_parser.py          # 文档解析器
├── information_extractor.py    # 信息提取器
├── requirement_classifier.py   # 需求分类器
├── yaml_generator.py           # YAML生成器
├── quality_validator.py        # 质量验证器
├── transformation_config.py    # 转化配置
└── batch_processor.py          # 批量处理器
```

#### 2. 主要工具类设计

##### DocumentParser (document_parser.py)

```python
class DocumentParser:
    """Markdown文档解析器"""

    def __init__(self):
        self.markdown_parser = MarkdownParser()
        self.section_extractor = SectionExtractor()

    def parse_document(self, file_path: str) -> ParsedDocument:
        """解析Markdown文档"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 解析文档结构
        ast = self.markdown_parser.parse(content)
        sections = self.section_extractor.extract(ast)

        return ParsedDocument(
            file_path=file_path,
            title=self._extract_title(content),
            sections=sections,
            raw_content=content
        )

    def _extract_title(self, content: str) -> str:
        """提取文档标题"""
        lines = content.split('\n')
        for line in lines:
            if line.startswith('# '):
                return line[2:].strip()
        return "Untitled"
```

##### InformationExtractor (information_extractor.py)

```python
class InformationExtractor:
    """信息提取器"""

    def __init__(self):
        self.extractors = {
            'user_story': UserStoryExtractor(),
            'functional': FunctionalRequirementExtractor(),
            'technical': TechnicalRequirementExtractor(),
            'implementation': ImplementationPlanExtractor()
        }

    def extract_information(self, document: ParsedDocument) -> List[ExtractedRequirement]:
        """提取需求信息"""
        requirements = []

        for section in document.sections:
            # 根据章节内容类型选择提取器
            extractor_type = self._identify_extractor_type(section)
            extractor = self.extractors.get(extractor_type)

            if extractor:
                extracted = extractor.extract(section)
                requirements.extend(extracted)

        return requirements

    def _identify_extractor_type(self, section: Section) -> str:
        """识别提取器类型"""
        content = section.content.lower()

        if '用户故事' in content or 'as a' in content:
            return 'user_story'
        elif '功能' in content or '特性' in content:
            return 'functional'
        elif '技术' in content or '架构' in content or 'api' in content:
            return 'technical'
        elif '实施' in content or '计划' in content or 'sprint' in content:
            return 'implementation'

        return 'functional'  # 默认类型
```

##### YAMLGenerator (yaml_generator.py)

```python
class YAMLGenerator:
    """YAML生成器"""

    def __init__(self):
        self.template_engine = Jinja2Environment(
            loader=FileSystemLoader('templates/requirements/')
        )
        self.id_generator = RequirementIDGenerator()

    def generate_yaml(self, requirements: List[ExtractedRequirement]) -> List[YAMLRequirement]:
        """生成YAML需求文件"""
        yaml_files = []

        for req in requirements:
            # 生成需求ID
            req_id = self.id_generator.generate_id(req)

            # 构建YAML数据
            yaml_data = self._build_yaml_data(req, req_id)

            # 渲染YAML模板
            yaml_content = self._render_template(yaml_data)

            yaml_files.append(YAMLRequirement(
                id=req_id,
                content=yaml_content,
                file_name=f"REQ-{req_id}.yaml",
                source_requirement=req
            ))

        return yaml_files

    def _build_yaml_data(self, req: ExtractedRequirement, req_id: str) -> Dict:
        """构建YAML数据结构"""
        return {
            'requirement': {
                'id': req_id,
                'title': req.title,
                'type': req.type,
                'priority': req.priority,
                'complexity': req.complexity,
                'metadata': {
                    'source_document': req.source_document,
                    'section': req.section_title,
                    'extracted_at': datetime.now().isoformat(),
                    'extracted_by': 'requirement_transformation_tool',
                    'version': 'v1.0'
                },
                'source': {
                    'type': req.source_type,
                    'stakeholder': req.stakeholder,
                    'business_context': req.business_context,
                    'related_epics': req.related_epics
                },
                'content': {
                    'description': req.description,
                    'user_stories': req.user_stories,
                    'features': req.features,
                    'constraints': req.constraints
                },
                'technical': req.technical_requirements,
                'acceptance_criteria': req.acceptance_criteria,
                'dependencies': req.dependencies,
                'quality_attributes': req.quality_attributes,
                'success_metrics': req.success_metrics
            }
        }
```

### 批量处理流程

#### 1. 命令行工具设计

```bash
# 转化单个文档
python tools/requirements-transformation/transform.py \
  --input docs/requirements/02-user-stories.md \
  --output requirements/raw/ \
  --format yaml

# 批量转化所有文档
python tools/requirements-transformation/transform.py \
  --input docs/requirements/ \
  --output requirements/raw/ \
  --batch \
  --config config/transformation_config.yaml

# 验证转化结果
python tools/requirements-transformation/validate.py \
  --input requirements/raw/ \
  --report reports/transformation_validation.json
```

#### 2. 配置文件设计

```yaml
# config/transformation_config.yaml
transformation:
  input_directory: "docs/requirements/"
  output_directory: "requirements/raw/"

  # 文档处理规则
  document_rules:
    include_patterns: ["*.md"]
    exclude_patterns: ["README.md", "INDEX.md"]

  # 提取规则配置
  extraction_rules:
    user_story:
      enabled: true
      priority: high
      auto_split: true

    functional:
      enabled: true
      min_length: 50
      auto_enhance: true

    technical:
      enabled: true
      extract_metrics: true

  # 分类规则
  classification:
    auto_classify: true
    confidence_threshold: 0.8
    fallback_type: "functional"

  # ID生成规则
  id_generation:
    prefix: "REQ"
    date_format: "%Y%m%d"
    sequence_length: 3

  # 质量要求
  quality_requirements:
    min_description_length: 20
    require_acceptance_criteria: true
    require_priority: true

  # 输出格式
  output:
    format: "yaml"
    encoding: "utf-8"
    file_naming: "REQ-{id}.yaml"

  # 验证规则
  validation:
    schema_validation: true
    duplicate_check: true
    completeness_check: true
```

---

## 📊 质量保证体系

### 1. 转化质量验证

#### 验证维度

**完整性验证**:
- 必需字段完整性检查
- 信息缺失度评估
- 语义完整性验证

**准确性验证**:
- 语义等价性检查
- 信息提取准确性验证
- 分类准确性验证

**一致性验证**:
- 格式一致性检查
- 术语一致性验证
- 结构一致性验证

**可用性验证**:
- YAML格式有效性检查
- 字段类型验证
- 业务逻辑验证

#### 验证实现

```python
class QualityValidator:
    """质量验证器"""

    def __init__(self):
        self.validators = [
            CompletenessValidator(),
            AccuracyValidator(),
            ConsistencyValidator(),
            UsabilityValidator()
        ]

    def validate_transformation(self, yaml_files: List[YAMLRequirement]) -> ValidationReport:
        """验证转化质量"""
        report = ValidationReport()

        for validator in self.validators:
            result = validator.validate(yaml_files)
            report.add_result(validator.name, result)

        return report

    def generate_quality_metrics(self, report: ValidationReport) -> QualityMetrics:
        """生成质量指标"""
        return QualityMetrics(
            overall_score=report.calculate_overall_score(),
            completeness_score=report.get_completeness_score(),
            accuracy_score=report.get_accuracy_score(),
            consistency_score=report.get_consistency_score(),
            usability_score=report.get_usability_score(),
            issues_count=report.get_issues_count(),
            recommendations=report.get_recommendations()
        )
```

### 2. 转化报告生成

#### 报告内容

**转化统计**:
- 处理文档数量
- 生成需求数量
- 转化成功率
- 处理耗时统计

**质量指标**:
- 各维度质量得分
- 问题分布统计
- 改进建议列表

**详细分析**:
- 按文档类型分析
- 按需求类型分析
- 按优先级分布分析

**可视化展示**:
- 质量趋势图表
- 分布统计图表
- 问题分布图表

---

## 🚀 实施计划

### Phase 1: 基础工具开发 (3天)

#### Day 1: 核心解析器
- [ ] DocumentParser实现
- [ ] 基础Markdown解析功能
- [ ] 章节结构提取功能
- [ ] 单元测试编写

#### Day 2: 信息提取器
- [ ] InformationExtractor实现
- [ ] 用户故事提取规则
- [ ] 功能需求提取规则
- [ ] 技术规范提取规则
- [ ] 提取准确性测试

#### Day 3: 分类器和生成器
- [ ] RequirementClassifier实现
- [ ] YAMLGenerator实现
- [ ] YAML模板设计
- [ ] 集成测试

### Phase 2: 批量处理和质量验证 (2天)

#### Day 4: 批量处理
- [ ] BatchProcessor实现
- [ ] 命令行工具开发
- [ ] 配置文件支持
- [ ] 批量处理测试

#### Day 5: 质量保证
- [ ] QualityValidator实现
- [ ] 各维度验证器开发
- [ ] 质量报告生成
- [ ] 端到端测试

### Phase 3: 验证和优化 (1天)

#### Day 6: 验证和优化
- [ ] 完整流程测试
- [ ] 性能优化
- [ ] 错误处理完善
- [ ] 文档编写

---

## 📈 预期效果

### 转化效率提升

**自动化程度**: 90%以上的需求可自动转化
**处理速度**: 单个文档处理时间 < 5秒
**准确率**: 信息提取准确率 > 85%
**完整率**: 关键信息保留率 > 90%

### 质量改善效果

**标准化程度**: 100%符合YAML标准格式
**一致性**: 格式和结构完全一致
**可用性**: 转化后的需求可直接用于AI解析

### 业务价值

**效率提升**: 需求整理时间减少80%
**质量提升**: 需求结构化和标准化程度显著提高
**自动化**: 为后续AI执行提供标准化输入

---

## 🔮 后续优化方向

### 1. 智能化增强
- 基于ML的信息提取优化
- 自动质量评估和改进建议
- 智能需求分类和优先级建议

### 2. 扩展性提升
- 支持更多文档格式 (Word, PDF等)
- 支持多语言需求文档
- 支持自定义提取规则

### 3. 集成优化
- 与需求管理系统集成
- 与项目管理工具集成
- 与AI执行平台深度集成

### 4. 可视化增强
- 转化过程可视化
- 质量分析可视化
- 需求关系图谱生成

---

**总结**: 本方案设计了一个完整的原始需求转化系统，能够将docs/requirements目录中的Markdown需求文档自动转化为标准化的YAML格式，为AI执行平台提供结构化的需求输入，实现从文档到执行的自动化流程。

*版本*: v1.0
*创建日期*: 2025-01-29
*状态*: 方案设计完成，待实施