#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文档解析器 - 高级Markdown文档解析和结构化提取
"""

import re
import logging
from typing import Dict, List, Any, Optional
from pathlib import Path
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class DocumentSection:
    """文档章节"""
    level: int
    title: str
    content: str
    raw_lines: List[str]
    subsections: List['DocumentSection'] = None

    def __post_init__(self):
        if self.subsections is None:
            self.subsections = []

@dataclass
class ParsedDocument:
    """解析后的文档"""
    file_path: str
    title: str
    sections: List[DocumentSection]
    raw_content: str
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

class DocumentParser:
    """高级文档解析器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # 改进的章节标题正则表达式
        self.section_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)

        # 用户故事模式
        self.user_story_patterns = [
            re.compile(r'作为\s+(.*?)，我希望能够\s+(.*?)，(?:以便|以便于)\s+(.*?)(?=\n|$)', re.IGNORECASE),
            re.compile(r'As a\s+(.*?),\s+I want to\s+(.*?)(?:, so that|,以便)\s+(.*?)(?=\n|$)', re.IGNORECASE),
            re.compile(r'作为\s+(.*?)，我需要\s+(.*?)，(?:以便|以便于)\s+(.*?)(?=\n|$)', re.IGNORECASE)
        ]

        # Epic模式
        self.epic_pattern = re.compile(r'(?:Epic|史诗)\s*(\d+)[:：]\s*(.+?)(?=\n\n|\n#|$)', re.IGNORECASE)

        # Story模式
        self.story_pattern = re.compile(r'(?:Story|故事)\s*(\d+\.?\d*)[:：]\s*(.+?)(?=\n|$)', re.IGNORECASE)

        # 功能需求模式
        self.feature_patterns = [
            re.compile(r'(?:功能|特性|Feature)\s*[:：]\s*(.+?)(?=\n|$)', re.IGNORECASE),
            re.compile(r'^[-*+]\s*(.+?)(?=\n|$)', re.MULTILINE)
        ]

        # 验收标准模式
        self.acceptance_criteria_patterns = [
            re.compile(r'(?:验收标准|Acceptance Criteria|AC)\s*[:：]\s*(.+?)(?=\n\n|\n#|$)', re.IGNORECASE | re.DOTALL),
            re.compile(r'^\s*[-*+]\s*(.+?)(?=\n|$)', re.MULTILINE)
        ]

        # 优先级模式
        self.priority_patterns = [
            re.compile(r'(?:优先级|Priority)\s*[:：]\s*([Pp](\d))', re.IGNORECASE),
            re.compile(r'(?:高|中|低|重要|一般|不重要)\s*[:：]?\s*(高|中|低|重要|一般|不重要)', re.IGNORECASE)
        ]

        # 技术要求模式
        self.tech_requirement_patterns = [
            re.compile(r'(?:技术要求|技术规范|Technical Requirement)\s*[:：]\s*(.+?)(?=\n\n|\n#|$)', re.IGNORECASE | re.DOTALL),
            re.compile(r'(?:性能要求|Performance)\s*[:：]\s*(.+?)(?=\n\n|\n#|$)', re.IGNORECASE | re.DOTALL),
            re.compile(r'(?:安全要求|Security)\s*[:：]\s*(.+?)(?=\n\n|\n#|$)', re.IGNORECASE | re.DOTALL)
        ]

    def parse_document(self, file_path: str) -> Optional[ParsedDocument]:
        """解析Markdown文档"""
        try:
            file_path = Path(file_path)
            if not file_path.exists():
                self.logger.error(f"文件不存在: {file_path}")
                return None

            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 提取文档标题
            title = self._extract_title(content)

            # 解析章节结构
            sections = self._parse_sections(content)

            # 构建解析结果
            document = ParsedDocument(
                file_path=str(file_path),
                title=title,
                sections=sections,
                raw_content=content,
                metadata={
                    'file_size': len(content),
                    'line_count': len(content.split('\n')),
                    'section_count': len(sections)
                }
            )

            self.logger.info(f"成功解析文档: {file_path} (标题: {title}, 章节数: {len(sections)})")
            return document

        except Exception as e:
            self.logger.error(f"解析文档失败 {file_path}: {e}")
            return None

    def _extract_title(self, content: str) -> str:
        """提取文档标题"""
        lines = content.split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('# '):
                return line[2:].strip()

        # 如果没有找到一级标题，使用文件名
        return "未命名文档"

    def _parse_sections(self, content: str) -> List[DocumentSection]:
        """解析文档章节结构"""
        lines = content.split('\n')
        sections = []
        current_section = None
        current_content = []

        for line in lines:
            # 检查是否是章节标题
            header_match = self.section_pattern.match(line)
            if header_match:
                # 保存前一个章节
                if current_section:
                    current_section.content = '\n'.join(current_content).strip()
                    current_section.raw_lines = current_content.copy()
                    sections.append(current_section)

                # 创建新章节
                level = len(header_match.group(1))
                title = header_match.group(2).strip()
                current_section = DocumentSection(
                    level=level,
                    title=title,
                    content='',
                    raw_lines=[]
                )
                current_content = []
            else:
                # 添加到当前章节内容
                if current_section is not None:
                    current_content.append(line)
                else:
                    # 文档开头的内容，创建一个默认章节
                    if line.strip():
                        if current_section is None:
                            current_section = DocumentSection(
                                level=1,
                                title="文档开头",
                                content='',
                                raw_lines=[]
                            )
                        current_content.append(line)

        # 保存最后一个章节
        if current_section:
            current_section.content = '\n'.join(current_content).strip()
            current_section.raw_lines = current_content.copy()
            sections.append(current_section)

        return sections

    def extract_user_stories(self, section: DocumentSection) -> List[Dict[str, Any]]:
        """提取用户故事"""
        stories = []
        content = section.content + '\n' + '\n'.join(section.raw_lines)

        for pattern in self.user_story_patterns:
            matches = pattern.finditer(content)
            for match in matches:
                story = {
                    'type': 'user_story',
                    'actor': match.group(1).strip(),
                    'goal': match.group(2).strip(),
                    'purpose': match.group(3).strip() if len(match.groups()) >= 3 else '',
                    'raw_text': match.group(0).strip(),
                    'section': section.title
                }
                stories.append(story)

        return stories

    def extract_epics(self, section: DocumentSection) -> List[Dict[str, Any]]:
        """提取Epic"""
        epics = []
        content = section.content + '\n' + '\n'.join(section.raw_lines)

        matches = self.epic_pattern.finditer(content)
        for match in matches:
            epic = {
                'type': 'epic',
                'id': match.group(1),
                'title': match.group(2).strip(),
                'raw_text': match.group(0).strip(),
                'section': section.title
            }
            epics.append(epic)

        return epics

    def extract_stories(self, section: DocumentSection) -> List[Dict[str, Any]]:
        """提取Story"""
        stories = []
        content = section.content + '\n' + '\n'.join(section.raw_lines)

        matches = self.story_pattern.finditer(content)
        for match in matches:
            story = {
                'type': 'story',
                'id': match.group(1),
                'title': match.group(2).strip(),
                'raw_text': match.group(0).strip(),
                'section': section.title
            }
            stories.append(story)

        return stories

    def extract_features(self, section: DocumentSection) -> List[str]:
        """提取功能特性"""
        features = []
        content = section.content + '\n' + '\n'.join(section.raw_lines)

        for pattern in self.feature_patterns:
            matches = pattern.finditer(content)
            for match in matches:
                feature = match.group(1).strip()
                if feature and len(feature) > 5:  # 过滤太短的内容
                    features.append(feature)

        return features

    def extract_acceptance_criteria(self, section: DocumentSection) -> List[str]:
        """提取验收标准"""
        criteria = []
        content = section.content + '\n' + '\n'.join(section.raw_lines)

        for pattern in self.acceptance_criteria_patterns:
            matches = pattern.finditer(content)
            for match in matches:
                criterion_text = match.group(1).strip()
                # 分割多行标准
                lines = [line.strip() for line in criterion_text.split('\n') if line.strip()]
                for line in lines:
                    if line.startswith(('-', '*', '+')):
                        line = line[1:].strip()
                    if line and len(line) > 3:
                        criteria.append(line)

        return criteria

    def extract_priority(self, section: DocumentSection) -> str:
        """提取优先级"""
        content = section.content + '\n' + '\n'.join(section.raw_lines)

        for pattern in self.priority_patterns:
            match = pattern.search(content)
            if match:
                if match.group(1).upper().startswith('P'):
                    return match.group(1).upper()
                else:
                    # 映射中文优先级
                    priority_map = {
                        '高': 'P1', '重要': 'P1',
                        '中': 'P2', '一般': 'P2',
                        '低': 'P3', '不重要': 'P3'
                    }
                    return priority_map.get(match.group(1), 'P2')

        return 'P2'  # 默认优先级

    def extract_technical_requirements(self, section: DocumentSection) -> List[str]:
        """提取技术要求"""
        requirements = []
        content = section.content + '\n' + '\n'.join(section.raw_lines)

        for pattern in self.tech_requirement_patterns:
            matches = pattern.finditer(content)
            for match in matches:
                req_text = match.group(1).strip()
                # 分割多行要求
                lines = [line.strip() for line in req_text.split('\n') if line.strip()]
                for line in lines:
                    if line.startswith(('-', '*', '+')):
                        line = line[1:].strip()
                    if line and len(line) > 5:
                        requirements.append(line)

        return requirements

    def extract_section_content(self, section: DocumentSection) -> str:
        """提取章节主要内容"""
        # 清理内容，移除多余的空白和格式符号
        content = section.content.strip()

        # 移除多余的空行
        content = re.sub(r'\n\s*\n', '\n\n', content)

        # 移除行首行尾空白
        lines = [line.strip() for line in content.split('\n') if line.strip()]

        return '\n'.join(lines)

    def classify_section_type(self, section: DocumentSection) -> str:
        """分类章节类型"""
        title_lower = section.title.lower()
        content_lower = section.content.lower()

        # Epic章节
        if 'epic' in title_lower or '史诗' in title_lower:
            return 'epic'

        # 用户故事章节
        if any(keyword in title_lower for keyword in ['用户故事', 'user story', '故事地图']):
            return 'user_stories'

        # 功能需求章节
        if any(keyword in title_lower for keyword in ['功能', '特性', 'feature', '需求']):
            return 'functional'

        # 技术规范章节
        if any(keyword in title_lower for keyword in ['技术', '架构', 'api', '技术规范', 'technical']):
            return 'technical'

        # 实施计划章节
        if any(keyword in title_lower for keyword in ['实施', '计划', 'roadmap', 'implementation']):
            return 'implementation'

        # 验收标准章节
        if any(keyword in title_lower for keyword in ['验收', 'acceptance', '标准']):
            return 'acceptance_criteria'

        # UI设计章节
        if any(keyword in title_lower for keyword in ['ui', '界面', '设计', 'design']):
            return 'ui'

        # 默认类型
        return 'general'