# 原始需求转化实施指南

> **目标**: 提供详细的实施步骤和示例代码
> **适用人群**: 开发工程师、系统管理员
> **复杂度**: 中等
> **预估工期**: 6天

---

## 🚀 快速开始

### 环境准备

#### 1. 项目依赖

```bash
# 安装Python依赖
pip install pyyaml jinja2 markdown beautifulsoup4 click rich

# 安装开发依赖
pip install pytest pytest-cov black ruff mypy
```

#### 2. 目录结构创建

```bash
# 创建核心目录
mkdir -p tools/requirements-transformation/{core,extractors,validators,utils,templates,tests,config}

# 创建日志目录
mkdir -p logs

# 创建报告目录
mkdir -p reports
```

### 3. 配置文件创建

#### transformation_rules.yaml

```bash
# 复制配置文件模板
cat > tools/requirements-transformation/config/transformation_rules.yaml << 'EOF'
# 转化规则配置
transformation:
  input_directory: "docs/requirements/"
  output_directory: "requirements/raw/"

# 详细配置内容见技术设计文档
EOF
```

---

## 🛠️ 核心模块实现

### 1. 工具类实现 (utils/)

#### id_generator.py

```python
# tools/requirements-transformation/utils/id_generator.py
import re
from datetime import datetime
from typing import Optional
from ..information_extractor import ExtractedRequirement

class RequirementIDGenerator:
    """需求ID生成器"""

    def __init__(self, prefix: str = "REQ", date_format: str = "%Y%m%d", sequence_length: int = 3):
        self.prefix = prefix
        self.date_format = date_format
        self.sequence_length = sequence_length
        self.used_ids = set()

    def generate_id(self, requirement: ExtractedRequirement) -> str:
        """生成需求ID"""
        # 生成日期部分
        date_part = datetime.now().strftime(self.date_format)

        # 基于内容生成哈希
        content_hash = abs(hash(requirement.title + requirement.description[:100]))
        sequence = str(content_hash % (10 ** self.sequence_length)).zfill(self.sequence_length)

        # 组合ID
        req_id = f"{self.prefix}{date_part}-{sequence}"

        # 确保唯一性
        while req_id in self.used_ids:
            sequence = str(int(sequence) + 1).zfill(self.sequence_length)
            req_id = f"{self.prefix}{date_part}-{sequence}"

        self.used_ids.add(req_id)
        return req_id
```

#### yaml_utils.py

```python
# tools/requirements-transformation/utils/yaml_utils.py
import yaml
from typing import Dict, Any, List

class YAMLUtils:
    """YAML处理工具"""

    @staticmethod
    def validate_yaml(yaml_content: str) -> Dict[str, Any]:
        """验证YAML格式"""
        try:
            data = yaml.safe_load(yaml_content)
            return {'valid': True, 'data': data, 'error': None}
        except yaml.YAMLError as e:
            return {'valid': False, 'data': None, 'error': str(e)}

    @staticmethod
    def format_yaml(data: Dict[str, Any]) -> str:
        """格式化YAML输出"""
        try:
            return yaml.dump(data, default_flow_style=False, allow_unicode=True, indent=2)
        except Exception as e:
            raise ValueError(f"YAML格式化失败: {e}")

    @staticmethod
    def merge_yaml(base_data: Dict[str, Any], override_data: Dict[str, Any]) -> Dict[str, Any]:
        """合并YAML数据"""
        merged = base_data.copy()
        for key, value in override_data.items():
            if isinstance(value, dict) and key in merged and isinstance(merged[key], dict):
                merged[key] = YAMLUtils.merge_yaml(merged[key], value)
            else:
                merged[key] = value
        return merged
```

### 2. 基础提取器实现 (extractors/)

#### base_extractor.py

```python
# tools/requirements-transformation/extractors/base_extractor.py
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from ..core.document_parser import ParsedDocument, Section

class BaseExtractor(ABC):
    """基础提取器"""

    def __init__(self):
        self.name = self.__class__.__name__
        self.priority = 0

    @abstractmethod
    def can_extract(self, section: Section) -> bool:
        """判断是否可以提取该章节"""
        pass

    @abstractmethod
    def extract(self, section: Section, document: ParsedDocument) -> List[Dict[str, Any]]:
        """提取需求信息"""
        pass

    @abstractmethod
    def get_extracted_type(self) -> str:
        """获取提取的需求类型"""
        pass

    def _clean_text(self, text: str) -> str:
        """清理文本"""
        # 移除多余空白字符
        text = re.sub(r'\s+', ' ', text)
        # 移除Markdown语法
        text = re.sub(r'[*_`#]+', '', text)
        return text.strip()

    def _extract_priority(self, content: str) -> str:
        """提取优先级"""
        priority_patterns = [
            (r'P0|高|紧急|重要', 'P0'),
            (r'P1|中高', 'P1'),
            (r'P2|中|一般', 'P2'),
            (r'P3|低', 'P3'),
            (r'P4|最低', 'P4')
        ]

        for pattern, priority in priority_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return priority

        return 'P2'  # 默认优先级

    def _extract_complexity(self, content: str) -> str:
        """提取复杂度"""
        length = len(content)
        if length < 200:
            return 'simple'
        elif length < 500:
            return 'moderate'
        else:
            return 'complex'
```

#### user_story_extractor.py

```python
# tools/requirements-transformation/extractors/user_story_extractor.py
import re
from typing import List, Dict, Any
from .base_extractor import BaseExtractor
from ..core.document_parser import ParsedDocument, Section

class UserStoryExtractor(BaseExtractor):
    """用户故事提取器"""

    def __init__(self):
        super().__init__()
        self.priority = 1  # 高优先级

        # 用户故事模式
        self.user_story_pattern = re.compile(
            r'作为\s*(.*?)，我希望能够\s*(.*?)，以便\s*(.*?)(?=\n\n|\n#|\n\*|\n-|\Z)',
            re.IGNORECASE | re.DOTALL
        )

        # 验收标准模式
        self.acceptance_criteria_pattern = re.compile(
            r'验收标准.*?\n([-\s]*\[.*?\].*?)(?=\n\n|\n#|\Z)',
            re.IGNORECASE | re.DOTALL
        )

    def can_extract(self, section: Section) -> bool:
        """判断是否可以提取该章节"""
        keywords = ['用户故事', 'user story', 'epic', '功能需求', '故事']
        title_lower = section.title.lower()
        content_lower = section.content.lower()

        # 检查标题和内容是否包含关键词
        return any(keyword in title_lower for keyword in keywords) or \
               any(keyword in content_lower for keyword in keywords)

    def extract(self, section: Section, document: ParsedDocument) -> List[Dict[str, Any]]:
        """提取用户故事"""
        requirements = []
        content = section.content

        # 提取用户故事
        user_stories = self.user_story_pattern.findall(content)

        if user_stories:
            for actor, goal, purpose in user_stories:
                requirement = self._create_user_story_requirement(
                    actor, goal, purpose, section, document
                )
                requirements.append(requirement)
        else:
            # 如果没有找到用户故事，尝试提取Epic
            requirements = self._extract_epic_requirements(section, document)

        return requirements

    def get_extracted_type(self) -> str:
        """获取提取的需求类型"""
        return 'functional'

    def _create_user_story_requirement(self, actor: str, goal: str, purpose: str,
                                       section: Section, document: ParsedDocument) -> Dict[str, Any]:
        """创建用户故事需求"""
        title = f"用户故事: {goal[:50]}{'...' if len(goal) > 50 else ''}"
        description = f"作为{actor}，希望能够{goal}，以便{purpose}"

        # 提取验收标准
        acceptance_criteria = self._extract_acceptance_criteria(section.content)

        return {
            'title': title,
            'description': description,
            'type': self.get_extracted_type(),
            'priority': self._extract_priority(section.content),
            'complexity': self._extract_complexity(section.content),
            'source_section': section.title,
            'raw_content': f"作为{actor}，我希望能够{goal}，以便{purpose}",
            'metadata': {
                'document_file': document.file_path,
                'section_level': section.level,
                'extraction_method': 'user_story',
                'actor': actor.strip(),
                'goal': goal.strip(),
                'purpose': purpose.strip()
            },
            'user_stories': [{
                'actor': actor.strip(),
                'goal': goal.strip(),
                'purpose': purpose.strip()
            }],
            'acceptance_criteria': acceptance_criteria
        }

    def _extract_epic_requirements(self, section: Section, document: ParsedDocument) -> List[Dict[str, Any]]:
        """提取Epic需求"""
        requirements = []

        epic_pattern = re.compile(r'Epic\s*\d*[:：]\s*(.*?)(?=\n\n|\n#|\Z)', re.IGNORECASE)
        epics = epic_pattern.findall(section.content)

        for epic in epics:
            requirement = {
                'title': f"Epic: {epic[:50]}{'...' if len(epic) > 50 else ''}",
                'description': epic,
                'type': self.get_extracted_type(),
                'priority': self._extract_priority(section.content),
                'complexity': 'complex',
                'source_section': section.title,
                'raw_content': epic,
                'metadata': {
                    'document_file': document.file_path,
                    'section_level': section.level,
                    'extraction_method': 'epic'
                },
                'features': self._extract_epic_features(section.content)
            }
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

    def _extract_epic_features(self, content: str) -> List[str]:
        """从Epic中提取功能特性"""
        # 在Epic描述中查找功能特性
        feature_patterns = [
            r'支持.*?([^，。！？\n]+)',
            r'包含.*?([^，。！？\n]+)',
            r'提供.*?([^，。！？\n]+)',
            r'实现.*?([^，。！？\n]+)'
        ]

        features = []
        for pattern in feature_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            features.extend(matches)

        return list(set(features))[:5]  # 去重并限制数量
```

### 3. 主要流程实现 (core/)

#### main.py (主入口)

```python
# tools/requirements-transformation/main.py
import click
import logging
from pathlib import Path
from typing import List, Optional

from .document_scanner import DocumentScanner
from .document_parser import DocumentParser
from .information_extractor import InformationExtractor
from .yaml_generator import YAMLGenerator
from .quality_validator import QualityValidator
from .config.settings import TransformationConfig

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/transformation.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

@click.group()
@click.version_option(version='1.0.0')
def cli():
    """原始需求转化工具"""
    pass

@cli.command()
@click.option('--input', '-i', required=True, help='输入文档或目录路径')
@click.option('--output', '-o', required=True, help='输出目录路径')
@click.option('--config', '-c', help='配置文件路径')
@click.option('--batch', is_flag=True, help='批量处理模式')
@click.option('--validate', is_flag=True, help='启用质量验证')
def transform(input, output, config, batch, validate):
    """转化Markdown需求为YAML格式"""
    try:
        # 加载配置
        config = TransformationConfig.load(config)

        # 创建转化器
        transformer = RequirementsTransformer(config)

        if batch:
            # 批量处理模式
            results = transformer.transform_directory(input, output)
        else:
            # 单文件处理模式
            results = transformer.transform_file(input, output)

        # 质量验证
        if validate:
            validator = QualityValidator(config)
            validation_report = validator.validate_results(results)
            validator.save_report(validation_report, 'reports/transformation_validation.json')
            click.echo(f"验证报告已保存: reports/transformation_validation.json")

        # 显示结果统计
        click.echo(f"✅ 转化完成:")
        click.echo(f"   处理文档数: {len(results)}")
        click.echo(f"   生成需求数: {sum(len(r['requirements']) for r in results)}")
        click.echo(f"   输出目录: {output}")

    except Exception as e:
        logger.error(f"转化失败: {e}")
        click.echo(f"❌ 转化失败: {e}", err=True)
        raise click.Abort()

@cli.command()
@click.option('--input', '-i', required=True, help='YAML文件或目录路径')
@click.option('--report', '-r', help='验证报告输出路径')
def validate(input, report):
    """验证YAML文件质量"""
    try:
        config = TransformationConfig.load()
        validator = QualityValidator(config)

        if Path(input).is_dir():
            results = validator.validate_directory(input)
        else:
            results = validator.validate_file(input)

        # 生成报告
        validation_report = validator.generate_report(results)
        output_path = report or 'reports/yaml_validation.json'
        validator.save_report(validation_report, output_path)

        click.echo(f"✅ 验证完成:")
        click.echo(f"   验证文件数: {len(results)}")
        click.echo(f"   总体得分: {validation_report['overall_score']:.2f}")
        click.echo(f"   报告路径: {output_path}")

    except Exception as e:
        logger.error(f"验证失败: {e}")
        click.echo(f"❌ 验证失败: {e}", err=True)
        raise click.Abort()

@cli.command()
def status():
    """显示转化工具状态"""
    try:
        # 检查环境
        click.echo("🔍 环境检查:")

        # 检查目录结构
        required_dirs = [
            'tools/requirements-transformation',
            'tools/requirements-transformation/config',
            'tools/requirements-transformation/templates',
            'logs',
            'reports'
        ]

        for dir_path in required_dirs:
            if Path(dir_path).exists():
                click.echo(f"   ✅ {dir_path}")
            else:
                click.echo(f"   ❌ {dir_path} (缺失)")

        # 检查配置文件
        config_file = 'tools/requirements-transformation/config/transformation_rules.yaml'
        if Path(config_file).exists():
            click.echo(f"   ✅ {config_file}")
        else:
            click.echo(f"   ❌ {config_file} (缺失)")

    except Exception as e:
        click.echo(f"❌ 状态检查失败: {e}")

class RequirementsTransformer:
    """需求转化器"""

    def __init__(self, config):
        self.config = config
        self.scanner = DocumentScanner(config)
        self.parser = DocumentParser()
        self.extractor = InformationExtractor()
        self.generator = YAMLGenerator()

    def transform_file(self, input_path: str, output_dir: str) -> List[Dict[str, Any]]:
        """转换单个文件"""
        logger.info(f"开始转换单个文件: {input_path}")

        # 解析文档
        document = self.parser.parse_document(input_path)

        # 提取需求
        requirements = self.extractor.extract_requirements(document)

        # 生成YAML
        yaml_files = self.generator.generate_yaml_files(requirements)

        # 保存文件
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        saved_files = []
        for yaml_file in yaml_files:
            file_path = output_path / yaml_file['file_name']
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(yaml_file['content'])
            saved_files.append(yaml_file)

        logger.info(f"文件转换完成，生成 {len(saved_files)} 个YAML文件")
        return saved_files

    def transform_directory(self, input_dir: str, output_dir: str) -> List[Dict[str, Any]]:
        """批量转换目录"""
        logger.info(f"开始批量转换目录: {input_dir}")

        # 扫描文档
        documents = self.scanner.scan_directory(input_dir)

        all_results = []
        for document in documents:
            try:
                logger.info(f"处理文档: {document.file_path}")
                results = self.transform_file(document.file_path, output_dir)
                all_results.extend(results)
            except Exception as e:
                logger.error(f"处理文档失败 {document.file_path}: {e}")

        logger.info(f"批量转换完成，总共生成 {len(all_results)} 个YAML文件")
        return all_results

if __name__ == '__main__':
    cli()
```

---

## 🧪 测试实现

### 单元测试示例

#### test_information_extractor.py

```python
# tools/requirements-transformation/tests/test_information_extractor.py
import pytest
from pathlib import Path
from core.information_extractor import InformationExtractor
from core.document_parser import DocumentParser

class TestInformationExtractor:
    """信息提取器测试"""

    @pytest.fixture
    def extractor(self):
        return InformationExtractor()

    @pytest.fixture
    def sample_user_story_document(self):
        return """
# 用户故事

## 登录功能

作为用户，我希望能够通过手机验证码登录系统，以便快速访问平台。

验收标准：
- [ ] 输入手机号可以获取验证码
- [ ] 验证码有效期为5分钟
- [ ] 登录成功后跳转到首页
"""

    def test_extract_user_stories(self, extractor, sample_user_story_document):
        """测试用户故事提取"""
        # 创建临时文件
        file_path = Path("test_user_story.md")
        file_path.write_text(sample_user_story_document, encoding='utf-8')

        try:
            # 解析文档
            parser = DocumentParser()
            document = parser.parse_document(str(file_path))

            # 提取需求
            requirements = extractor.extract_requirements(document)

            # 验证结果
            assert len(requirements) == 1
            requirement = requirements[0]

            assert requirement['type'] == 'functional'
            assert '用户故事' in requirement['title']
            assert requirement['user_stories'] is not None
            assert len(requirement['user_stories']) == 1

            user_story = requirement['user_stories'][0]
            assert user_story['actor'] == '用户'
            assert '手机验证码登录' in user_story['goal']
            assert '快速访问平台' in user_story['purpose']

        finally:
            # 清理临时文件
            file_path.unlink()

    def test_extract_acceptance_criteria(self, extractor):
        """测试验收标准提取"""
        content = """
验收标准：
- [ ] 输入手机号可以获取验证码
- [ ] 验证码有效期为5分钟
- [ ] 登录成功后跳转到首页
"""

        criteria = extractor._extract_acceptance_criteria(content)

        assert len(criteria) == 3
        assert '输入手机号可以获取验证码' in criteria
        assert '验证码有效期为5分钟' in criteria
        assert '登录成功后跳转到首页' in criteria
```

---

## 📈 使用示例

### 基本使用

```bash
# 转换单个文档
python tools/requirements-transformation/main.py transform \
  --input docs/requirements/02-user-stories.md \
  --output requirements/raw/ \
  --validate

# 批量转换所有需求文档
python tools/requirements-transformation/main.py transform \
  --input docs/requirements/ \
  --output requirements/raw/ \
  --batch \
  --validate

# 验证转换结果
python tools/requirements-transformation/main.py validate \
  --input requirements/raw/ \
  --report reports/validation_report.json
```

### 转化结果示例

#### 输入: docs/requirements/02-user-stories.md

```markdown
# 用户故事

## Epic 1: 用户认证

作为系统用户，我希望能够安全地登录和认证，以便使用系统功能。

### Story 1.1: 手机验证码登录

作为用户，我希望能够通过手机验证码登录系统，以便快速访问平台。

验收标准：
- [ ] 输入手机号可以获取验证码
- [ ] 验证码有效期为5分钟
- [ ] 登录成功后跳转到首页
```

#### 输出: requirements/raw/REQ-20250129-001.yaml

```yaml
requirement:
  id: REQ-20250129-001
  title: Epic: 用户认证
  type: functional
  priority: P1
  complexity: complex
  metadata:
    source_document: docs/requirements/02-user-stories.md
    section: Epic 1: 用户认证
    extracted_at: 2025-01-29T10:30:00Z
    extracted_by: requirements_transformation_tool
    version: v1.0
  content:
    description: 作为系统用户，我希望能够安全地登录和认证，以便使用系统功能。
    raw_content: 作为系统用户，我希望能够安全地登录和认证，以便使用系统功能。
    features:
      - 手机验证码登录
      - 安全认证机制
  acceptance_criteria:
    functional:
      - 输入手机号可以获取验证码
      - 验证码有效期为5分钟
      - 登录成功后跳转到首页
```

---

## 🔧 故障排除

### 常见问题

#### 1. 提取准确性不高

**问题**: 提取的需求信息不准确或不完整

**解决方案**:
- 检查文档格式是否符合标准
- 调整提取规则配置
- 优化正则表达式模式

#### 2. YAML格式错误

**问题**: 生成的YAML文件格式不正确

**解决方案**:
- 检查数据结构是否正确
- 验证模板语法
- 启用YAML语法验证

#### 3. 处理速度慢

**问题**: 批量处理速度较慢

**解决方案**:
- 启用并行处理
- 优化正则表达式性能
- 减少不必要的验证步骤

#### 4. 内存占用过高

**问题**: 处理大文件时内存占用过高

**解决方案**:
- 流式处理大文件
- 分批处理文档
- 及时释放资源

---

## 📊 监控和维护

### 性能监控

```python
# 添加性能监控装饰器
import time
import functools
from typing import Callable, Any

def performance_monitor(func: Callable) -> Callable:
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start_time = time.time()
        try:
            result = func(*args, **kwargs)
            end_time = time.time()
            execution_time = end_time - start_time
            logger.info(f"{func.__name__} 执行时间: {execution_time:.2f}秒")
            return result
        except Exception as e:
            end_time = time.time()
            execution_time = end_time - start_time
            logger.error(f"{func.__name__} 执行失败，耗时: {execution_time:.2f}秒，错误: {e}")
            raise
    return wrapper
```

### 质量指标

- **转化准确率**: 目标 > 85%
- **处理速度**: 目标 < 5秒/文档
- **内存使用**: 目标 < 512MB
- **错误率**: 目标 < 1%

---

**总结**: 本实施指南提供了详细的实现步骤和示例代码，帮助开发团队快速实现原始需求转化功能，建立从文档到AI执行的自动化流程。

*版本*: v1.0
*创建日期*: 2025-01-29
*状态*: 实施指南完成，待开发执行