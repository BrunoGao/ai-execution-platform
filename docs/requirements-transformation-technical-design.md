# 原始需求转化技术设计文档

> **目标**: 实现docs/requirements到requirements/raw的自动化转化
> **技术栈**: Python + Markdown解析 + 正则表达式 + YAML生成
> **复杂度**: 中等
> **预估工期**: 6天

---

## 🏗️ 技术架构概览

### 系统架构图

```mermaid
graph TB
    subgraph "输入层"
        A[Markdown文档] --> B[文档扫描器]
        B --> C[文档队列]
    end

    subgraph "处理层"
        C --> D[文档解析器]
        D --> E[内容分析器]
        E --> F[信息提取器]
        F --> G[需求分类器]
        G --> H[YAML生成器]
    end

    subgraph "验证层"
        H --> I[质量验证器]
        I --> J[结果聚合器]
    end

    subgraph "输出层"
        J --> K[标准化YAML文件]
        J --> L[转化报告]
        J --> M[质量指标]
    end
```

### 核心模块设计

| 模块 | 功能 | 输入 | 输出 | 复杂度 |
|------|------|------|------|--------|
| DocumentScanner | 文档扫描和队列管理 | 目录路径 | 文档列表 | 简单 |
| DocumentParser | Markdown结构解析 | 文档内容 | 结构化AST | 中等 |
| ContentAnalyzer | 内容类型识别 | 结构化内容 | 内容分析结果 | 中等 |
| InformationExtractor | 关键信息提取 | 内容分析结果 | 需求信息 | 复杂 |
| RequirementClassifier | 需求分类 | 需求信息 | 分类需求 | 中等 |
| YAMLGenerator | 标准化生成 | 分类需求 | YAML文件 | 简单 |
| QualityValidator | 质量验证 | YAML文件 | 验证报告 | 中等 |

---

## 🔧 详细技术实现

### 1. 项目结构设计

```
tools/requirements-transformation/
├── __init__.py
├── main.py                      # 主入口文件
├── config/
│   ├── __init__.py
│   ├── settings.py              # 配置管理
│   └── transformation_rules.yaml # 转化规则配置
├── core/
│   ├── __init__.py
│   ├── document_scanner.py      # 文档扫描器
│   ├── document_parser.py       # 文档解析器
│   ├── content_analyzer.py      # 内容分析器
│   ├── information_extractor.py # 信息提取器
│   ├── requirement_classifier.py # 需求分类器
│   ├── yaml_generator.py        # YAML生成器
│   └── quality_validator.py     # 质量验证器
├── extractors/
│   ├── __init__.py
│   ├── base_extractor.py        # 基础提取器
│   ├── user_story_extractor.py  # 用户故事提取器
│   ├── functional_extractor.py  # 功能需求提取器
│   ├── technical_extractor.py   # 技术规范提取器
│   └── implementation_extractor.py # 实施计划提取器
├── validators/
│   ├── __init__.py
│   ├── base_validator.py        # 基础验证器
│   ├── completeness_validator.py # 完整性验证器
│   ├── accuracy_validator.py     # 准确性验证器
│   ├── consistency_validator.py  # 一致性验证器
│   └── usability_validator.py    # 可用性验证器
├── utils/
│   ├── __init__.py
│   ├── text_utils.py            # 文本处理工具
│   ├── yaml_utils.py            # YAML处理工具
│   ├── id_generator.py          # ID生成工具
│   └── logger.py                # 日志工具
├── templates/
│   ├── requirement.yaml.j2      # 需求模板
│   ├── user_story.yaml.j2      # 用户故事模板
│   └── technical.yaml.j2       # 技术规范模板
├── tests/
│   ├── __init__.py
│   ├── test_document_parser.py
│   ├── test_information_extractor.py
│   ├── test_yaml_generator.py
│   └── test_quality_validator.py
└── README.md
```

### 2. 核心类设计

#### DocumentParser (core/document_parser.py)

```python
import re
import yaml
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from pathlib import Path

@dataclass
class Section:
    """文档章节"""
    level: int
    title: str
    content: str
    start_line: int
    end_line: int
    subsections: List['Section']

@dataclass
class ParsedDocument:
    """解析后的文档"""
    file_path: str
    title: str
    sections: List[Section]
    metadata: Dict[str, Any]
    raw_content: str

class DocumentParser:
    """Markdown文档解析器"""

    def __init__(self):
        self.heading_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
        self.code_block_pattern = re.compile(r'```[\s\S]*?```')
        self.link_pattern = re.compile(r'\[([^\]]+)\]\(([^)]+)\)')

    def parse_document(self, file_path: str) -> ParsedDocument:
        """解析Markdown文档"""
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(f"文档文件不存在: {file_path}")

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 提取标题
        title = self._extract_title(content)

        # 移除代码块（避免干扰解析）
        clean_content = self._remove_code_blocks(content)

        # 解析章节结构
        sections = self._parse_sections(clean_content)

        # 提取元数据
        metadata = self._extract_metadata(content)

        return ParsedDocument(
            file_path=str(file_path),
            title=title,
            sections=sections,
            metadata=metadata,
            raw_content=content
        )

    def _extract_title(self, content: str) -> str:
        """提取文档标题"""
        lines = content.split('\n')
        for line in lines:
            match = self.heading_pattern.match(line)
            if match and match.group(1) == '#':
                return match.group(2).strip()
        return "Untitled"

    def _remove_code_blocks(self, content: str) -> str:
        """移除代码块"""
        return self.code_block_pattern.sub('[CODE_BLOCK]', content)

    def _parse_sections(self, content: str) -> List[Section]:
        """解析章节结构"""
        lines = content.split('\n')
        sections = []
        current_section = None

        for i, line in enumerate(lines):
            match = self.heading_pattern.match(line)

            if match:
                # 保存前一个章节
                if current_section:
                    current_section.end_line = i - 1
                    current_section.content = '\n'.join(
                        lines[current_section.start_line:i].strip()
                    )
                    sections.append(current_section)

                # 创建新章节
                current_section = Section(
                    level=len(match.group(1)),
                    title=match.group(2).strip(),
                    content='',
                    start_line=i + 1,
                    end_line=0,
                    subsections=[]
                )

        # 保存最后一个章节
        if current_section:
            current_section.end_line = len(lines) - 1
            current_section.content = '\n'.join(
                lines[current_section.start_line:].strip()
            )
            sections.append(current_section)

        return sections

    def _extract_metadata(self, content: str) -> Dict[str, Any]:
        """提取文档元数据"""
        metadata = {}

        # 提取YAML前置元数据
        if content.startswith('---\n'):
            end_index = content.find('\n---\n', 4)
            if end_index > 0:
                yaml_content = content[4:end_index]
                try:
                    metadata = yaml.safe_load(yaml_content) or {}
                except yaml.YAMLError:
                    pass

        # 提取文件信息
        metadata['file_type'] = 'markdown'
        metadata['content_length'] = len(content)
        metadata['line_count'] = content.count('\n') + 1

        return metadata
```

#### InformationExtractor (core/information_extractor.py)

```python
import re
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from .document_parser import ParsedDocument, Section

@dataclass
class ExtractedRequirement:
    """提取的需求信息"""
    title: str
    description: str
    type: str
    priority: str
    complexity: str
    source_section: str
    raw_content: str
    metadata: Dict[str, Any]
    user_stories: List[Dict[str, Any]] = None
    features: List[str] = None
    constraints: List[str] = None
    acceptance_criteria: List[str] = None

class InformationExtractor:
    """信息提取器"""

    def __init__(self):
        # 用户故事提取模式
        self.user_story_pattern = re.compile(
            r'作为\s*(.*?)，我希望能够\s*(.*?)，以便\s*(.*?)(?=\n\n|\n#|\n\*|\Z)',
            re.IGNORECASE | re.DOTALL
        )

        # 验收标准提取模式
        self.acceptance_criteria_pattern = re.compile(
            r'验收标准.*?\n([-\s]*\[.*?\].*?)(?=\n\n|\n#|\Z)',
            re.IGNORECASE | re.DOTALL
        )

        # 优先级提取模式
        self.priority_pattern = re.compile(
            r'优先级.*?[Pp](\d+)',
            re.IGNORECASE
        )

        # Epic提取模式
        self.epic_pattern = re.compile(
            r'Epic\s+\d+[:：]\s*(.*?)(?=\n\n|\n#|\Z)',
            re.IGNORECASE
        )

        # 功能特性提取模式
        self.feature_pattern = re.compile(
            r'[-*]\s*(.*?)(?=\n[-*]|\n\n|\n#|\Z)',
            re.MULTILINE
        )

    def extract_requirements(self, document: ParsedDocument) -> List[ExtractedRequirement]:
        """从文档中提取需求"""
        requirements = []

        for section in document.sections:
            # 根据章节内容选择提取策略
            section_requirements = self._extract_from_section(section, document)
            requirements.extend(section_requirements)

        return requirements

    def _extract_from_section(self, section: Section, document: ParsedDocument) -> List[ExtractedRequirement]:
        """从章节中提取需求"""
        content = section.content
        requirements = []

        # 根据章节标题判断提取类型
        if self._is_user_story_section(section):
            requirements = self._extract_user_stories(section, document)
        elif self._is_technical_section(section):
            requirements = self._extract_technical_requirements(section, document)
        elif self._is_implementation_section(section):
            requirements = self._extract_implementation_requirements(section, document)
        else:
            requirements = self._extract_general_requirements(section, document)

        return requirements

    def _is_user_story_section(self, section: Section) -> bool:
        """判断是否为用户故事章节"""
        keywords = ['用户故事', 'user story', 'epic', '功能需求']
        return any(keyword in section.title.lower() for keyword in keywords)

    def _is_technical_section(self, section: Section) -> bool:
        """判断是否为技术章节"""
        keywords = ['技术', '架构', 'api', '数据库', '设计']
        return any(keyword in section.title.lower() for keyword in keywords)

    def _is_implementation_section(self, section: Section) -> bool:
        """判断是否为实施计划章节"""
        keywords = ['实施', '计划', 'sprint', 'roadmap', 'mvp']
        return any(keyword in section.title.lower() for keyword in keywords)

    def _extract_user_stories(self, section: Section, document: ParsedDocument) -> List[ExtractedRequirement]:
        """提取用户故事"""
        requirements = []
        content = section.content

        # 提取用户故事
        user_stories = self.user_story_pattern.findall(content)

        for i, (actor, goal, purpose) in enumerate(user_stories):
            title = f"用户故事: {goal}"
            description = f"作为{actor}，希望能够{goal}，以便{purpose}"

            # 提取验收标准
            acceptance_criteria = self._extract_acceptance_criteria(content)

            # 提取优先级
            priority = self._extract_priority(content) or 'P3'

            requirement = ExtractedRequirement(
                title=title,
                description=description,
                type='functional',
                priority=priority,
                complexity='moderate',
                source_section=section.title,
                raw_content=content,
                metadata={
                    'document_file': document.file_path,
                    'section_level': section.level,
                    'extraction_method': 'user_story'
                },
                user_stories=[{
                    'actor': actor.strip(),
                    'goal': goal.strip(),
                    'purpose': purpose.strip()
                }],
                acceptance_criteria=acceptance_criteria
            )

            requirements.append(requirement)

        # 如果没有找到用户故事，尝试提取功能需求
        if not requirements:
            requirements = self._extract_functional_requirements(section, document)

        return requirements

    def _extract_technical_requirements(self, section: Section, document: ParsedDocument) -> List[ExtractedRequirement]:
        """提取技术需求"""
        requirements = []
        content = section.content

        # 按段落分割内容
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]

        for paragraph in paragraphs:
            if self._is_requirement_paragraph(paragraph):
                title = self._extract_title_from_paragraph(paragraph) or f"技术需求: {section.title}"

                requirement = ExtractedRequirement(
                    title=title,
                    description=paragraph,
                    type='technical',
                    priority=self._extract_priority(content) or 'P2',
                    complexity='complex',
                    source_section=section.title,
                    raw_content=paragraph,
                    metadata={
                        'document_file': document.file_path,
                        'section_level': section.level,
                        'extraction_method': 'technical'
                    },
                    constraints=self._extract_constraints(paragraph)
                )

                requirements.append(requirement)

        return requirements

    def _extract_implementation_requirements(self, section: Section, document: ParsedDocument) -> List[ExtractedRequirement]:
        """提取实施计划需求"""
        requirements = []
        content = section.content

        # 查找Sprint或任务列表
        task_pattern = re.compile(r'[*-]\s*\[?\s*\]\s*(.*?)(?=\n[*-]|\n\n|\n#|\Z)', re.MULTILINE)
        tasks = task_pattern.findall(content)

        if tasks:
            for i, task in enumerate(tasks):
                title = f"实施任务: {task[:50]}{'...' if len(task) > 50 else ''}"

                requirement = ExtractedRequirement(
                    title=title,
                    description=task,
                    type='implementation',
                    priority=self._extract_priority(content) or 'P2',
                    complexity='moderate',
                    source_section=section.title,
                    raw_content=task,
                    metadata={
                        'document_file': document.file_path,
                        'section_level': section.level,
                        'extraction_method': 'implementation',
                        'task_number': i + 1
                    }
                )

                requirements.append(requirement)
        else:
            # 如果没有找到任务，创建一个综合的实施需求
            requirement = ExtractedRequirement(
                title=f"实施计划: {section.title}",
                description=content[:500] + '...' if len(content) > 500 else content,
                type='implementation',
                priority=self._extract_priority(content) or 'P2',
                complexity='complex',
                source_section=section.title,
                raw_content=content,
                metadata={
                    'document_file': document.file_path,
                    'section_level': section.level,
                    'extraction_method': 'implementation_summary'
                }
            )

            requirements.append(requirement)

        return requirements

    def _extract_general_requirements(self, section: Section, document: ParsedDocument) -> List[ExtractedRequirement]:
        """提取一般需求"""
        requirements = []
        content = section.content

        # 如果内容较短，创建一个综合需求
        if len(content) < 1000:
            requirement = ExtractedRequirement(
                title=section.title,
                description=content,
                type='functional',
                priority=self._extract_priority(content) or 'P3',
                complexity='moderate',
                source_section=section.title,
                raw_content=content,
                metadata={
                    'document_file': document.file_path,
                    'section_level': section.level,
                    'extraction_method': 'general'
                }
            )

            requirements.append(requirement)
        else:
            # 长内容按段落分割
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]

            for i, paragraph in enumerate(paragraphs[:5]):  # 最多5个段落
                if len(paragraph) > 50:  # 只处理有意义的段落
                    title = f"{section.title} - 第{i+1}部分"

                    requirement = ExtractedRequirement(
                        title=title,
                        description=paragraph,
                        type='functional',
                        priority=self._extract_priority(content) or 'P3',
                        complexity='moderate',
                        source_section=section.title,
                        raw_content=paragraph,
                        metadata={
                            'document_file': document.file_path,
                            'section_level': section.level,
                            'extraction_method': 'paragraph_split',
                            'paragraph_number': i + 1
                        }
                    )

                    requirements.append(requirement)

        return requirements

    def _extract_functional_requirements(self, section: Section, document: ParsedDocument) -> List[ExtractedRequirement]:
        """提取功能需求"""
        requirements = []
        content = section.content

        # 提取功能特性列表
        features = self.feature_pattern.findall(content)

        if features:
            for feature in features:
                if len(feature.strip()) > 20:  # 过滤掉太短的条目
                    requirement = ExtractedRequirement(
                        title=f"功能特性: {feature[:50]}{'...' if len(feature) > 50 else ''}",
                        description=feature,
                        type='functional',
                        priority=self._extract_priority(content) or 'P3',
                        complexity='simple',
                        source_section=section.title,
                        raw_content=feature,
                        metadata={
                            'document_file': document.file_path,
                            'section_level': section.level,
                            'extraction_method': 'feature_list'
                        }
                    )

                    requirements.append(requirement)

        return requirements

    def _extract_acceptance_criteria(self, content: str) -> List[str]:
        """提取验收标准"""
        match = self.acceptance_criteria_pattern.search(content)
        if match:
            criteria_text = match.group(1)
            # 提取列表项
            criteria = re.findall(r'[-*]\s*\[?\s*\]\s*(.*?)(?=\n[-*]|\n\n|\Z)', criteria_text, re.MULTILINE)
            return [c.strip() for c in criteria if c.strip()]
        return []

    def _extract_priority(self, content: str) -> Optional[str]:
        """提取优先级"""
        match = self.priority_pattern.search(content)
        if match:
            return f"P{match.group(1)}"
        return None

    def _extract_constraints(self, content: str) -> List[str]:
        """提取约束条件"""
        constraints = []

        # 查找约束相关关键词
        constraint_keywords = ['约束', '限制', '必须', '禁止', '只能', '要求']

        sentences = re.split(r'[。！？]', content)
        for sentence in sentences:
            if any(keyword in sentence for keyword in constraint_keywords):
                constraints.append(sentence.strip())

        return constraints[:5]  # 最多返回5个约束

    def _extract_title_from_paragraph(self, paragraph: str) -> Optional[str]:
        """从段落中提取标题"""
        lines = paragraph.split('\n')
        for line in lines[:3]:  # 检查前3行
            line = line.strip()
            if len(line) > 10 and len(line) < 100:
                return line
        return None

    def _is_requirement_paragraph(self, paragraph: str) -> bool:
        """判断段落是否包含需求信息"""
        requirement_keywords = [
            '需要', '应该', '必须', '支持', '提供', '实现', '包含',
            '功能', '特性', '接口', '系统', '模块', '组件'
        ]

        return any(keyword in paragraph for keyword in requirement_keywords)
```

#### YAMLGenerator (core/yaml_generator.py)

```python
import yaml
from datetime import datetime
from typing import List, Dict, Any
from jinja2 import Environment, FileSystemLoader
from .information_extractor import ExtractedRequirement
from ..utils.id_generator import RequirementIDGenerator

class YAMLGenerator:
    """YAML生成器"""

    def __init__(self, template_dir: str = None):
        self.id_generator = RequirementIDGenerator()

        # 设置Jinja2模板环境
        if template_dir:
            self.jinja_env = Environment(
                loader=FileSystemLoader(template_dir),
                trim_blocks=True,
                lstrip_blocks=True
            )
        else:
            self.jinja_env = Environment(
                loader=FileSystemLoader('tools/requirements-transformation/templates'),
                trim_blocks=True,
                lstrip_blocks=True
            )

    def generate_yaml_files(self, requirements: List[ExtractedRequirement]) -> List[Dict[str, Any]]:
        """生成YAML文件"""
        yaml_files = []

        for req in requirements:
            # 生成需求ID
            req_id = self.id_generator.generate_id(req)

            # 构建YAML数据
            yaml_data = self._build_yaml_data(req, req_id)

            # 渲染YAML模板
            yaml_content = self._render_yaml_template(yaml_data, req.type)

            yaml_files.append({
                'id': req_id,
                'file_name': f"REQ-{req_id}.yaml",
                'content': yaml_content,
                'requirement': req
            })

        return yaml_files

    def _build_yaml_data(self, req: ExtractedRequirement, req_id: str) -> Dict[str, Any]:
        """构建YAML数据结构"""

        # 构建基础数据
        yaml_data = {
            'requirement': {
                'id': f"REQ-{req_id}",
                'title': req.title,
                'type': req.type,
                'priority': req.priority,
                'complexity': req.complexity,
                'metadata': {
                    'source_document': req.metadata.get('document_file', ''),
                    'section': req.source_section,
                    'extracted_at': datetime.now().isoformat(),
                    'extracted_by': 'requirements_transformation_tool',
                    'version': 'v1.0'
                },
                'content': {
                    'description': req.description,
                    'raw_content': req.raw_content[:1000] + '...' if len(req.raw_content) > 1000 else req.raw_content
                },
                'acceptance_criteria': {
                    'functional': req.acceptance_criteria or []
                }
            }
        }

        # 添加用户故事
        if req.user_stories:
            yaml_data['requirement']['content']['user_stories'] = req.user_stories

        # 添加功能特性
        if req.features:
            yaml_data['requirement']['content']['features'] = req.features

        # 添加约束条件
        if req.constraints:
            yaml_data['requirement']['content']['constraints'] = req.constraints

        # 添加技术要求（如果是技术需求）
        if req.type == 'technical':
            yaml_data['requirement']['technical'] = {
                'tech_stack': self._extract_tech_stack(req.raw_content),
                'requirements': self._extract_tech_requirements(req.raw_content)
            }

        # 添加实施要求（如果是实施需求）
        if req.type == 'implementation':
            yaml_data['requirement']['implementation'] = {
                'timeline': self._extract_timeline(req.raw_content),
                'dependencies': self._extract_dependencies(req.raw_content)
            }

        return yaml_data

    def _render_yaml_template(self, data: Dict[str, Any], req_type: str) -> str:
        """渲染YAML模板"""

        # 根据需求类型选择模板
        template_name = f"{req_type}_requirement.yaml"

        try:
            template = self.jinja_env.get_template(template_name)
            rendered = template.render(**data)

            # 转换为YAML格式
            yaml_data = yaml.safe_load(rendered)
            return yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True, indent=2)

        except Exception:
            # 如果模板不存在，使用通用模板
            return yaml.dump(data, default_flow_style=False, allow_unicode=True, indent=2)

    def _extract_tech_stack(self, content: str) -> List[str]:
        """从内容中提取技术栈"""
        tech_keywords = [
            'Python', 'Java', 'JavaScript', 'TypeScript', 'Vue', 'React',
            'FastAPI', 'Django', 'Flask', 'Spring', 'Node.js',
            'PostgreSQL', 'MySQL', 'MongoDB', 'Redis', 'Elasticsearch',
            'Docker', 'Kubernetes', 'Nginx', 'Apache',
            'AWS', 'Azure', 'GCP', 'Alibaba Cloud'
        ]

        found_tech = []
        for tech in tech_keywords:
            if tech.lower() in content.lower():
                found_tech.append(tech)

        return list(set(found_tech))

    def _extract_tech_requirements(self, content: str) -> List[str]:
        """提取技术要求"""
        requirements = []

        # 查找技术相关的句子
        tech_patterns = [
            r'支持.*?(?:协议|格式|标准)',
            r'符合.*?(?:规范|标准)',
            r'兼容.*?(?:版本|平台)',
            r'集成.*?(?:系统|服务|接口)'
        ]

        for pattern in tech_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            requirements.extend(matches)

        return requirements[:5]  # 最多返回5个要求

    def _extract_timeline(self, content: str) -> Dict[str, Any]:
        """提取时间线信息"""
        timeline = {}

        # 查找时间相关信息
        time_patterns = [
            (r'Sprint\s*(\d+)', 'sprint'),
            (r'第(\d+)天', 'days'),
            (r'(\d+)周', 'weeks'),
            (r'(\d+)个月', 'months')
        ]

        for pattern, unit in time_patterns:
            match = re.search(pattern, content)
            if match:
                timeline[unit] = int(match.group(1))
                break

        return timeline

    def _extract_dependencies(self, content: str) -> List[str]:
        """提取依赖关系"""
        dependencies = []

        # 查找依赖关键词
        dep_patterns = [
            r'依赖.*?([^，。！？\n]+)',
            r'需要.*?([^，。！？\n]+)',
            r'基于.*?([^，。！？\n]+)',
            r'集成.*?([^，。！？\n]+)'
        ]

        for pattern in dep_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            dependencies.extend(matches)

        return list(set(dependencies))[:5]  # 去重并限制数量
```

### 3. 配置文件设计

#### transformation_rules.yaml

```yaml
# 转化规则配置
transformation:
  # 输入输出配置
  input_directory: "docs/requirements/"
  output_directory: "requirements/raw/"

  # 文档处理规则
  document_processing:
    include_patterns:
      - "*.md"
      - "*.markdown"
    exclude_patterns:
      - "README.md"
      - "INDEX.md"
      - "*_toc.md"
    max_file_size: 10485760  # 10MB

  # 提取规则配置
  extraction_rules:
    user_story:
      enabled: true
      min_description_length: 20
      auto_split: true
      extract_acceptance_criteria: true
      extract_actor: true

    functional:
      enabled: true
      min_description_length: 50
      auto_enhance: true
      extract_features: true

    technical:
      enabled: true
      extract_tech_stack: true
      extract_requirements: true
      extract_constraints: true

    implementation:
      enabled: true
      extract_timeline: true
      extract_dependencies: true
      extract_tasks: true

  # 分类规则
  classification:
    auto_classify: true
    confidence_threshold: 0.8
    fallback_type: "functional"

    type_mapping:
      "用户故事": "functional"
      "功能需求": "functional"
      "技术规范": "technical"
      "实施计划": "implementation"
      "api": "technical"
      "架构": "technical"
      "设计": "technical"
      "sprint": "implementation"
      "mvp": "implementation"
      "epic": "functional"

    priority_mapping:
      "高": "P0"
      "紧急": "P0"
      "重要": "P1"
      "中等": "P2"
      "低": "P3"
      "一般": "P3"

    complexity_mapping:
      "简单": "simple"
      "基础": "simple"
      "中等": "moderate"
      "标准": "moderate"
      "复杂": "complex"
      "困难": "complex"

  # ID生成规则
  id_generation:
    prefix: "REQ"
    date_format: "%Y%m%d"
    sequence_length: 3
    separator: "-"

  # 质量要求
  quality_requirements:
    min_title_length: 5
    max_title_length: 200
    min_description_length: 20
    max_description_length: 2000
    require_priority: false
    require_acceptance_criteria: false

  # 输出格式配置
  output:
    format: "yaml"
    encoding: "utf-8"
    file_naming: "REQ-{id}.yaml"
    include_metadata: true
    include_raw_content: true

# 验证规则配置
validation:
  enabled: true

  # 完整性验证
  completeness:
    required_fields:
      - "id"
      - "title"
      - "type"
      - "priority"
      - "content.description"

    min_description_length: 20
    max_description_length: 5000

  # 准确性验证
  accuracy:
    semantic_similarity_threshold: 0.8
    keyword_match_threshold: 0.7

  # 一致性验证
  consistency:
    field_format_validation: true
    enum_value_validation: true

  # 可用性验证
  usability:
    yaml_syntax_validation: true
    schema_validation: true

# 日志配置
logging:
  level: "INFO"
  format: "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
  file: "logs/transformation.log"
  max_size: 10485760  # 10MB
  backup_count: 5

# 报告配置
reporting:
  enabled: true
  output_directory: "reports/"
  include_quality_metrics: true
  include_transformation_statistics: true
  include_recommendations: true
```

---

## 📊 实施效果预期

### 转化指标

| 指标 | 目标值 | 当前状态 |
|------|--------|----------|
| **文档处理速度** | < 5秒/文档 | 待实现 |
| **信息提取准确率** | > 85% | 待实现 |
| **YAML格式正确率** | 100% | 待实现 |
| **自动化程度** | > 90% | 待实现 |
| **批量处理能力** | > 50个文档/批次 | 待实现 |

### 质量提升

**标准化程度**:
- 100%符合YAML标准格式
- 统一的字段结构和命名规范
- 一致的元数据管理

**可用性提升**:
- 转化后的需求可直接用于AI解析
- 支持自动化需求处理流水线
- 便于需求管理和追踪

**效率提升**:
- 需求整理时间减少80%
- 手工转化错误率降至0
- 支持大批量需求处理

---

**总结**: 本技术设计文档详细规划了原始需求转化系统的实现方案，包括核心模块设计、关键算法实现、配置文件设计等，为实际开发提供了完整的技术指导。

*版本*: v1.0
*创建日期*: 2025-01-29
*状态*: 技术设计完成，待开发实施