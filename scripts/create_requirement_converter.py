#!/usr/bin/env python3
"""
需求转化快速原型
将docs/requirements目录中的Markdown文档转化为requirements/raw目录中的YAML格式

使用方法:
  python scripts/create_requirement_converter.py

功能特点:
- 自动识别用户故事、功能需求、技术规范
- 生成标准YAML格式
- 保持信息完整性
- 支持批量处理
"""

import os
import re
import yaml
import json
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RequirementConverter:
    """需求转化器快速原型"""

    def __init__(self):
        self.requirements_dir = Path("docs/requirements")
        self.output_dir = Path("requirements/raw")
        self.processed_count = 0
        self.failed_count = 0

        # 需求ID生成器
        self.id_counter = 1

        # 正则表达式模式
        self.patterns = {
            'user_story': re.compile(r'作为\s*(.*?)，我希望能够\s*(.*?)，以便\s*(.*?)(?=\n\n|\n#|\n\*|\n-|\Z)', re.IGNORECASE | re.DOTALL),
            'acceptance_criteria': re.compile(r'验收标准.*?\n([-\s]*\[.*?\].*?)(?=\n\n|\n#|\Z)', re.IGNORECASE | re.DOTALL),
            'priority': re.compile(r'[Pp](\d+)|优先级.*?([高中低])|高|中|低', re.IGNORECASE),
            'epic': re.compile(r'Epic\s*\d*[:：]\s*(.*?)(?=\n\n|\n#|\Z)', re.IGNORECASE),
            'features': re.compile(r'[-*]\s*(.*?)(?=\n[-*]|\n\n|\n#|\Z)', re.MULTILINE)
        }

    def create_directories(self):
        """创建必要的目录"""
        self.output_dir.mkdir(parents=True, exist_ok=True)
        logger.info(f"创建输出目录: {self.output_dir}")

    def scan_documents(self) -> List[Path]:
        """扫描需求文档"""
        documents = []

        if not self.requirements_dir.exists():
            logger.error(f"需求目录不存在: {self.requirements_dir}")
            return documents

        # 查找Markdown文件
        for file_path in self.requirements_dir.glob("*.md"):
            if file_path.name not in ['README.md', 'INDEX.md']:
                documents.append(file_path)
                logger.info(f"发现文档: {file_path}")

        return sorted(documents)

    def parse_markdown(self, file_path: Path) -> Dict[str, Any]:
        """解析Markdown文档"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 提取标题
            title = self._extract_title(content)

            # 提取章节
            sections = self._extract_sections(content)

            return {
                'file_path': str(file_path),
                'title': title,
                'content': content,
                'sections': sections
            }

        except Exception as e:
            logger.error(f"解析文档失败 {file_path}: {e}")
            return None

    def _extract_title(self, content: str) -> str:
        """提取文档标题"""
        lines = content.split('\n')
        for line in lines:
            if line.startswith('# '):
                return line[2:].strip()
        return "Untitled"

    def _extract_sections(self, content: str) -> List[Dict[str, Any]]:
        """提取文档章节"""
        sections = []
        lines = content.split('\n')
        current_section = None
        current_content = []

        for line in lines:
            if line.startswith('#'):
                # 保存前一个章节
                if current_section:
                    current_section['content'] = '\n'.join(current_content).strip()
                    sections.append(current_section)

                # 创建新章节
                level = len(line) - len(line.lstrip('#'))
                title = line.lstrip('#').strip()
                current_section = {
                    'level': level,
                    'title': title,
                    'content': '',
                    'raw_lines': []
                }
            elif current_section:
                current_section['raw_lines'].append(line)

        # 保存最后一个章节
        if current_section:
            current_section['content'] = '\n'.join(current_section['raw_lines']).strip()
            sections.append(current_section)

        return sections

    def extract_requirements(self, document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从文档中提取需求"""
        requirements = []

        for section in document.get('sections', []):
            # 根据章节类型选择提取策略
            if self._is_user_story_section(section):
                section_reqs = self._extract_user_stories(section, document)
                requirements.extend(section_reqs)
            elif self._is_technical_section(section):
                section_reqs = self._extract_technical_requirements(section, document)
                requirements.extend(section_reqs)
            else:
                section_reqs = self._extract_general_requirements(section, document)
                requirements.extend(section_reqs)

        return requirements

    def _is_user_story_section(self, section: Dict[str, Any]) -> bool:
        """判断是否为用户故事章节"""
        keywords = ['用户故事', 'user story', 'epic', '功能需求', '故事']
        title_lower = section['title'].lower()
        content_lower = section['content'].lower()

        return any(keyword in title_lower or keyword in content_lower for keyword in keywords)

    def _is_technical_section(self, section: Dict[str, Any]) -> bool:
        """判断是否为技术章节"""
        keywords = ['技术', '架构', 'api', '数据库', '设计', '接口']
        title_lower = section['title'].lower()
        content_lower = section['content'].lower()

        return any(keyword in title_lower or keyword in content_lower for keyword in keywords)

    def _extract_user_stories(self, section: Dict[str, Any], document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """提取用户故事"""
        requirements = []
        content = section['content']

        # 提取用户故事
        user_stories = self.patterns['user_story'].findall(content)

        if user_stories:
            for actor, goal, purpose in user_stories:
                req_id = self._generate_id()
                requirement = {
                    'id': req_id,
                    'title': f"用户故事: {goal[:50]}{'...' if len(goal) > 50 else ''}",
                    'type': 'functional',
                    'priority': self._extract_priority(content),
                    'complexity': 'moderate',
                    'source_document': document['file_path'],
                    'source_section': section['title'],
                    'description': f"作为{actor}，希望能够{goal}，以便{purpose}",
                    'raw_content': f"作为{actor}，我希望能够{goal}，以便{purpose}",
                    'metadata': {
                        'actor': actor.strip(),
                        'goal': goal.strip(),
                        'purpose': purpose.strip(),
                        'extraction_method': 'user_story'
                    },
                    'user_stories': [{
                        'actor': actor.strip(),
                        'goal': goal.strip(),
                        'purpose': purpose.strip()
                    }],
                    'acceptance_criteria': self._extract_acceptance_criteria(content),
                    'created_at': datetime.now().isoformat()
                }
                requirements.append(requirement)

        # 如果没有找到用户故事，尝试提取Epic
        if not requirements:
            epic_reqs = self._extract_epic_requirements(section, document)
            requirements.extend(epic_reqs)

        return requirements

    def _extract_technical_requirements(self, section: Dict[str, Any], document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """提取技术需求"""
        requirements = []
        content = section['content']

        # 按段落分割
        paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]

        for paragraph in paragraphs:
            if len(paragraph) > 30:  # 只处理有意义的段落
                req_id = self._generate_id()
                requirement = {
                    'id': req_id,
                    'title': f"技术需求: {paragraph[:50]}{'...' if len(paragraph) > 50 else ''}",
                    'type': 'technical',
                    'priority': self._extract_priority(content),
                    'complexity': 'complex',
                    'source_document': document['file_path'],
                    'source_section': section['title'],
                    'description': paragraph,
                    'raw_content': paragraph,
                    'metadata': {
                        'extraction_method': 'technical_paragraph'
                    },
                    'technical_requirements': self._extract_tech_requirements(paragraph),
                    'constraints': self._extract_constraints(paragraph),
                    'created_at': datetime.now().isoformat()
                }
                requirements.append(requirement)

        return requirements

    def _extract_general_requirements(self, section: Dict[str, Any], document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """提取一般需求"""
        requirements = []
        content = section['content']

        # 如果内容较短，创建一个综合需求
        if len(content) < 2000:
            req_id = self._generate_id()
            requirement = {
                'id': req_id,
                'title': section['title'],
                'type': 'functional',
                'priority': self._extract_priority(content),
                'complexity': 'moderate',
                'source_document': document['file_path'],
                'source_section': section['title'],
                'description': content,
                'raw_content': content,
                'metadata': {
                    'extraction_method': 'general_section'
                },
                'features': self._extract_features(content),
                'created_at': datetime.now().isoformat()
            }
            requirements.append(requirement)
        else:
            # 长内容按段落分割，最多5个段落
            paragraphs = [p.strip() for p in content.split('\n\n') if p.strip()]

            for i, paragraph in enumerate(paragraphs[:5]):
                if len(paragraph) > 50:
                    req_id = self._generate_id()
                    requirement = {
                        'id': req_id,
                        'title': f"{section['title']} - 第{i+1}部分",
                        'type': 'functional',
                        'priority': self._extract_priority(content),
                        'complexity': 'moderate',
                        'source_document': document['file_path'],
                        'source_section': section['title'],
                        'description': paragraph,
                        'raw_content': paragraph,
                        'metadata': {
                            'extraction_method': 'paragraph_split',
                            'paragraph_number': i + 1
                        },
                        'created_at': datetime.now().isoformat()
                    }
                    requirements.append(requirement)

        return requirements

    def _extract_epic_requirements(self, section: Dict[str, Any], document: Dict[str, Any]) -> List[Dict[str, Any]]:
        """提取Epic需求"""
        requirements = []
        content = section['content']

        epics = self.patterns['epic'].findall(content)

        for epic in epics:
            req_id = self._generate_id()
            requirement = {
                'id': req_id,
                'title': f"Epic: {epic[:50]}{'...' if len(epic) > 50 else ''}",
                'type': 'functional',
                'priority': self._extract_priority(content),
                'complexity': 'complex',
                'source_document': document['file_path'],
                'source_section': section['title'],
                'description': epic,
                'raw_content': epic,
                'metadata': {
                    'extraction_method': 'epic'
                },
                'features': self._extract_epic_features(content),
                'created_at': datetime.now().isoformat()
            }
            requirements.append(requirement)

        return requirements

    def _extract_acceptance_criteria(self, content: str) -> List[str]:
        """提取验收标准"""
        match = self.patterns['acceptance_criteria'].search(content)
        if match:
            criteria_text = match.group(1)
            criteria = re.findall(r'[-*]\s*\[?\s*\]\s*(.*?)(?=\n[-*]|\n\n|\Z)', criteria_text, re.MULTILINE)
            return [c.strip() for c in criteria if c.strip()]
        return []

    def _extract_features(self, content: str) -> List[str]:
        """提取功能特性"""
        features = self.patterns['features'].findall(content)
        # 过滤掉太短的条目
        return [f.strip() for f in features if len(f.strip()) > 10]

    def _extract_tech_requirements(self, content: str) -> List[str]:
        """提取技术要求"""
        tech_patterns = [
            r'支持.*?(?:协议|格式|标准)',
            r'符合.*?(?:规范|标准)',
            r'兼容.*?(?:版本|平台)',
            r'集成.*?(?:系统|服务|接口)'
        ]

        requirements = []
        for pattern in tech_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            requirements.extend(matches)

        return list(set(requirements))[:5]

    def _extract_constraints(self, content: str) -> List[str]:
        """提取约束条件"""
        constraints = []

        constraint_keywords = ['约束', '限制', '必须', '禁止', '只能', '要求']
        sentences = re.split(r'[。！？]', content)

        for sentence in sentences:
            if any(keyword in sentence for keyword in constraint_keywords):
                constraints.append(sentence.strip())

        return constraints[:5]

    def _extract_epic_features(self, content: str) -> List[str]:
        """从Epic中提取功能特性"""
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

        return list(set(features))[:5]

    def _extract_priority(self, content: str) -> str:
        """提取优先级"""
        # 查找P1-P4格式
        priority_match = self.patterns['priority'].search(content)
        if priority_match:
            if priority_match.group(1):
                return f"P{priority_match.group(1)}"
            elif priority_match.group(2):
                priority_map = {
                    '高': 'P0',
                    '中高': 'P1',
                    '中': 'P2',
                    '低': 'P3'
                }
                return priority_map.get(priority_match.group(2), 'P2')

        return 'P2'  # 默认优先级

    def _generate_id(self) -> str:
        """生成需求ID"""
        date_str = datetime.now().strftime("%Y%m%d")
        req_id = f"REQ-{date_str}-{self.id_counter:03d}"
        self.id_counter += 1
        return req_id

    def convert_to_yaml(self, requirement: Dict[str, Any]) -> str:
        """将需求转换为YAML格式"""
        yaml_data = {
            'requirement': {
                'id': requirement['id'],
                'title': requirement['title'],
                'type': requirement['type'],
                'priority': requirement['priority'],
                'complexity': requirement['complexity'],
                'metadata': {
                    'source_document': requirement.get('source_document', ''),
                    'source_section': requirement.get('source_section', ''),
                    'created_at': requirement.get('created_at', ''),
                    'version': 'v1.0',
                    'converter': 'requirements_transformation_prototype'
                },
                'content': {
                    'description': requirement['description'],
                    'raw_content': requirement.get('raw_content', '')[:1000] + '...' if len(requirement.get('raw_content', '')) > 1000 else requirement.get('raw_content', '')
                },
                'acceptance_criteria': {
                    'functional': requirement.get('acceptance_criteria', [])
                }
            }
        }

        # 添加用户故事
        if 'user_stories' in requirement:
            yaml_data['requirement']['content']['user_stories'] = requirement['user_stories']

        # 添加功能特性
        if 'features' in requirement:
            yaml_data['requirement']['content']['features'] = requirement['features']

        # 添加约束条件
        if 'constraints' in requirement:
            yaml_data['requirement']['content']['constraints'] = requirement['constraints']

        # 添加技术要求
        if 'technical_requirements' in requirement:
            yaml_data['requirement']['technical'] = {
                'requirements': requirement['technical_requirements']
            }

        return yaml.dump(yaml_data, default_flow_style=False, allow_unicode=True, indent=2)

    def process_document(self, file_path: Path) -> Dict[str, Any]:
        """处理单个文档"""
        logger.info(f"处理文档: {file_path}")

        try:
            # 解析文档
            document = self.parse_markdown(file_path)
            if not document:
                return None

            # 提取需求
            requirements = self.extract_requirements(document)

            if not requirements:
                logger.warning(f"文档中未找到需求: {file_path}")
                return None

            # 转换为YAML
            yaml_files = []
            for req in requirements:
                yaml_content = self.convert_to_yaml(req)
                file_name = f"{req['id']}.yaml"
                yaml_files.append({
                    'file_name': file_name,
                    'content': yaml_content,
                    'requirement': req
                })

            return {
                'document': document,
                'requirements': requirements,
                'yaml_files': yaml_files,
                'status': 'success'
            }

        except Exception as e:
            logger.error(f"处理文档失败 {file_path}: {e}")
            return {
                'document': file_path,
                'error': str(e),
                'status': 'failed'
            }

    def save_yaml_files(self, yaml_files: List[Dict[str, Any]]) -> int:
        """保存YAML文件"""
        saved_count = 0

        for yaml_file in yaml_files:
            try:
                file_path = self.output_dir / yaml_file['file_name']
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(yaml_file['content'])
                saved_count += 1
                logger.info(f"保存文件: {file_path}")
            except Exception as e:
                logger.error(f"保存文件失败 {yaml_file['file_name']}: {e}")

        return saved_count

    def process_all_documents(self) -> Dict[str, Any]:
        """处理所有文档"""
        logger.info("开始批量处理需求文档")

        # 创建输出目录
        self.create_directories()

        # 扫描文档
        documents = self.scan_documents()
        if not documents:
            logger.error("未找到任何需求文档")
            return {'status': 'no_documents'}

        logger.info(f"找到 {len(documents)} 个文档")

        # 处理每个文档
        all_results = []
        total_requirements = 0
        total_yaml_files = 0

        for document_path in documents:
            result = self.process_document(document_path)
            if result:
                all_results.append(result)

                if result['status'] == 'success':
                    self.processed_count += 1
                    total_requirements += len(result['requirements'])
                    total_yaml_files += self.save_yaml_files(result['yaml_files'])
                else:
                    self.failed_count += 1

        # 生成报告
        report = {
            'processed_files': self.processed_count,
            'failed_files': self.failed_count,
            'total_files': len(documents),
            'total_requirements': total_requirements,
            'total_yaml_files': total_yaml_files,
            'success_rate': f"{(self.processed_count / len(documents) * 100):.1f}%" if documents else "0%",
            'results': all_results,
            'timestamp': datetime.now().isoformat()
        }

        # 保存报告
        report_path = Path("reports") / "transformation_report.json"
        report_path.parent.mkdir(exist_ok=True)
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

        logger.info(f"批量处理完成:")
        logger.info(f"   成功处理: {self.processed_count}/{len(documents)} 个文档")
        logger.info(f"   生成需求: {total_requirements} 个")
        logger.info(f"   生成YAML文件: {total_yaml_files} 个")
        logger.info(f"   成功率: {report['success_rate']}")
        logger.info(f"   报告已保存: {report_path}")

        return report

def main():
    """主函数"""
    print("🚀 LJWX-Stock AI执行平台 - 需求转化工具")
    print("=" * 50)

    converter = RequirementConverter()

    try:
        # 处理所有文档
        report = converter.process_all_documents()

        if report['status'] == 'no_documents':
            print("❌ 未找到任何需求文档")
            return 1

        # 显示结果统计
        print("\n📊 转化结果统计:")
        print(f"   📁 处理文档数: {report['total_files']}")
        print(f"   ✅ 成功处理: {report['processed_files']}")
        print(f"   ❌ 处理失败: {report['failed_files']}")
        print(f"   📋 生成需求: {report['total_requirements']}")
        print(f"   📄 生成YAML: {report['total_yaml_files']}")
        print(f"   📈 成功率: {report['success_rate']}")

        if report['processed_files'] > 0:
            print(f"\n📁 输出目录: {converter.output_dir}")
            print("📊 详细报告: reports/transformation_report.json")

        print("\n✅ 转化完成！")

        return 0

    except Exception as e:
        logger.error(f"批量处理失败: {e}")
        print(f"❌ 处理失败: {e}")
        return 1

if __name__ == "__main__":
    exit(main())