#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
信息提取器 - 智能需求信息提取和分类
"""

import re
import logging
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass

from document_parser import DocumentParser, DocumentSection, ParsedDocument

logger = logging.getLogger(__name__)

@dataclass
class ExtractedRequirement:
    """提取的需求"""
    id: str
    title: str
    type: str
    priority: str
    complexity: str
    description: str
    source_document: str
    source_section: str
    raw_content: str
    user_stories: List[Dict[str, Any]] = None
    features: List[str] = None
    acceptance_criteria: List[str] = None
    technical_requirements: List[str] = None
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.user_stories is None:
            self.user_stories = []
        if self.features is None:
            self.features = []
        if self.acceptance_criteria is None:
            self.acceptance_criteria = []
        if self.technical_requirements is None:
            self.technical_requirements = []
        if self.metadata is None:
            self.metadata = {}

class InformationExtractor:
    """智能信息提取器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.document_parser = DocumentParser()
        self.id_counter = 1

        # 章节类型映射
        self.section_type_mapping = {
            'epic': 'epic',
            'user_stories': 'user_stories',
            'functional': 'functional',
            'technical': 'technical',
            'implementation': 'implementation',
            'acceptance_criteria': 'acceptance_criteria',
            'ui': 'ui',
            'general': 'general'
        }

        # 复杂度关键词
        self.complexity_keywords = {
            'simple': ['简单', '基础', '基本', 'simple', 'basic', 'straightforward'],
            'moderate': ['中等', '适中', '一般', 'moderate', 'medium', 'average'],
            'complex': ['复杂', '困难', '高级', 'complex', 'difficult', 'advanced', 'challenging']
        }

    def extract_requirements(self, document: ParsedDocument) -> List[ExtractedRequirement]:
        """从文档中提取需求"""
        requirements = []

        self.logger.info(f"开始提取需求，文档: {document.title}")

        # 按章节处理
        for section in document.sections:
            section_requirements = self._extract_from_section(section, document.file_path)
            requirements.extend(section_requirements)

        # 如果没有提取到需求，为每个主要章节创建一个基础需求
        if not requirements:
            requirements = self._create_basic_requirements(document)

        self.logger.info(f"提取完成，共生成 {len(requirements)} 个需求")
        return requirements

    def _extract_from_section(self, section: DocumentSection, file_path: str) -> List[ExtractedRequirement]:
        """从单个章节提取需求"""
        requirements = []
        section_type = self.document_parser.classify_section_type(section)

        # 根据章节类型采用不同的提取策略
        if section_type == 'user_stories':
            requirements = self._extract_user_story_requirements(section, file_path)
        elif section_type == 'epic':
            requirements = self._extract_epic_requirements(section, file_path)
        elif section_type == 'functional':
            requirements = self._extract_functional_requirements(section, file_path)
        elif section_type == 'technical':
            requirements = self._extract_technical_requirements(section, file_path)
        elif section_type == 'implementation':
            requirements = self._extract_implementation_requirements(section, file_path)
        else:
            # 通用章节处理
            requirements = self._extract_general_requirements(section, file_path)

        return requirements

    def _extract_user_story_requirements(self, section: DocumentSection, file_path: str) -> List[ExtractedRequirement]:
        """提取用户故事需求"""
        requirements = []

        # 提取用户故事
        user_stories = self.document_parser.extract_user_stories(section)

        if user_stories:
            # 按Epic分组用户故事
            epic_groups = self._group_stories_by_epic(user_stories)

            for epic_title, stories in epic_groups.items():
                # 为每个Epic创建一个需求
                req_id = self._generate_id()

                # 提取功能特性
                features = []
                for story in stories:
                    if story.get('goal'):
                        features.append(story['goal'])

                # 提取验收标准
                acceptance_criteria = self.document_parser.extract_acceptance_criteria(section)

                requirement = ExtractedRequirement(
                    id=req_id,
                    title=epic_title or section.title,
                    type='functional',
                    priority=self.document_parser.extract_priority(section),
                    complexity=self._determine_complexity(section.content),
                    description=self._compose_description_from_stories(stories),
                    source_document=file_path,
                    source_section=section.title,
                    raw_content=section.content,
                    user_stories=stories,
                    features=features,
                    acceptance_criteria=acceptance_criteria,
                    metadata={
                        'extraction_method': 'user_story_grouping',
                        'story_count': len(stories),
                        'created_at': datetime.now().isoformat()
                    }
                )
                requirements.append(requirement)

        # 如果没有用户故事，为章节创建一个基础需求
        if not requirements:
            requirements.append(self._create_basic_requirement_from_section(section, file_path))

        return requirements

    def _extract_epic_requirements(self, section: DocumentSection, file_path: str) -> List[ExtractedRequirement]:
        """提取Epic需求"""
        requirements = []

        # 提取Epic
        epics = self.document_parser.extract_epics(section)

        for epic in epics:
            req_id = self._generate_id()

            # 提取相关的Stories
            stories = self.document_parser.extract_stories(section)
            related_stories = [s for s in stories if epic['title'] in s.get('raw_text', '') or s.get('section') == section.title]

            # 提取功能特性
            features = self.document_parser.extract_features(section)

            requirement = ExtractedRequirement(
                id=req_id,
                title=epic['title'],
                type='epic',
                priority=self.document_parser.extract_priority(section),
                complexity=self._determine_complexity(section.content),
                description=section.content,
                source_document=file_path,
                source_section=section.title,
                raw_content=section.content,
                user_stories=related_stories,
                features=features,
                metadata={
                    'extraction_method': 'epic_based',
                    'epic_id': epic['id'],
                    'story_count': len(related_stories),
                    'created_at': datetime.now().isoformat()
                }
            )
            requirements.append(requirement)

        # 如果没有Epic，为章节创建基础需求
        if not requirements:
            requirements.append(self._create_basic_requirement_from_section(section, file_path))

        return requirements

    def _extract_functional_requirements(self, section: DocumentSection, file_path: str) -> List[ExtractedRequirement]:
        """提取功能需求"""
        requirements = []

        # 提取功能特性
        features = self.document_parser.extract_features(section)

        if features:
            # 将每个主要功能特性作为独立需求
            for i, feature in enumerate(features):
                if len(feature.strip()) > 10:  # 过滤太短的内容
                    req_id = self._generate_id()

                    requirement = ExtractedRequirement(
                        id=req_id,
                        title=feature[:50] + '...' if len(feature) > 50 else feature,
                        type='functional',
                        priority=self.document_parser.extract_priority(section),
                        complexity=self._determine_complexity(feature),
                        description=feature,
                        source_document=file_path,
                        source_section=section.title,
                        raw_content=feature,
                        features=[feature],
                        metadata={
                            'extraction_method': 'feature_based',
                            'feature_index': i,
                            'created_at': datetime.now().isoformat()
                        }
                    )
                    requirements.append(requirement)

        # 如果没有提取到功能特性，创建一个综合需求
        if not requirements:
            requirements.append(self._create_basic_requirement_from_section(section, file_path))

        return requirements

    def _extract_technical_requirements(self, section: DocumentSection, file_path: str) -> List[ExtractedRequirement]:
        """提取技术需求"""
        requirements = []

        # 提取技术要求
        tech_requirements = self.document_parser.extract_technical_requirements(section)

        if tech_requirements:
            req_id = self._generate_id()

            requirement = ExtractedRequirement(
                id=req_id,
                title=section.title,
                type='technical',
                priority=self.document_parser.extract_priority(section),
                complexity=self._determine_complexity(section.content),
                description=self.document_parser.extract_section_content(section),
                source_document=file_path,
                source_section=section.title,
                raw_content=section.content,
                technical_requirements=tech_requirements,
                metadata={
                    'extraction_method': 'technical_requirements',
                    'requirement_count': len(tech_requirements),
                    'created_at': datetime.now().isoformat()
                }
            )
            requirements.append(requirement)
        else:
            # 创建技术章节的基础需求
            requirements.append(self._create_basic_requirement_from_section(section, file_path))

        return requirements

    def _extract_implementation_requirements(self, section: DocumentSection, file_path: str) -> List[ExtractedRequirement]:
        """提取实施计划需求"""
        requirements = []

        # 将实施计划的每个主要部分作为需求
        content = self.document_parser.extract_section_content(section)

        req_id = self._generate_id()

        requirement = ExtractedRequirement(
            id=req_id,
            title=section.title,
            type='implementation',
            priority=self.document_parser.extract_priority(section),
            complexity=self._determine_complexity(section.content),
            description=content,
            source_document=file_path,
            source_section=section.title,
            raw_content=section.content,
            features=self.document_parser.extract_features(section),
            metadata={
                'extraction_method': 'implementation_plan',
                'content_length': len(content),
                'created_at': datetime.now().isoformat()
            }
        )
        requirements.append(requirement)

        return requirements

    def _extract_general_requirements(self, section: DocumentSection, file_path: str) -> List[ExtractedRequirement]:
        """提取通用章节需求"""
        requirements = []

        # 如果章节内容足够丰富，创建一个需求
        content = self.document_parser.extract_section_content(section)

        if len(content.strip()) > 20:  # 至少20个字符
            requirements.append(self._create_basic_requirement_from_section(section, file_path))

        return requirements

    def _create_basic_requirement_from_section(self, section: DocumentSection, file_path: str) -> ExtractedRequirement:
        """从章节创建基础需求"""
        req_id = self._generate_id()

        return ExtractedRequirement(
            id=req_id,
            title=section.title,
            type='general',
            priority=self.document_parser.extract_priority(section),
            complexity=self._determine_complexity(section.content),
            description=self.document_parser.extract_section_content(section),
            source_document=file_path,
            source_section=section.title,
            raw_content=section.content,
            features=self.document_parser.extract_features(section),
            acceptance_criteria=self.document_parser.extract_acceptance_criteria(section),
            metadata={
                'extraction_method': 'basic_section',
                'section_level': section.level,
                'content_length': len(section.content),
                'created_at': datetime.now().isoformat()
            }
        )

    def _create_basic_requirements(self, document: ParsedDocument) -> List[ExtractedRequirement]:
        """为文档创建基础需求"""
        requirements = []

        # 为每个主要章节创建一个需求
        for section in document.sections:
            if section.level <= 2 and len(section.content.strip()) > 10:  # 主要章节
                requirements.append(self._create_basic_requirement_from_section(section, document.file_path))

        return requirements

    def _group_stories_by_epic(self, user_stories: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """按Epic分组用户故事"""
        groups = {}

        # 简单的分组策略：如果没有明确的Epic，按章节标题分组
        for story in user_stories:
            section_title = story.get('section', '未分类')
            if section_title not in groups:
                groups[section_title] = []
            groups[section_title].append(story)

        return groups

    def _compose_description_from_stories(self, stories: List[Dict[str, Any]]) -> str:
        """从用户故事组合描述"""
        if not stories:
            return ""

        descriptions = []
        for story in stories:
            desc = f"作为 {story.get('actor', '用户')}，希望能够 {story.get('goal', '实现功能')}"
            if story.get('purpose'):
                desc += f"，以便 {story.get('purpose')}"
            descriptions.append(desc)

        return '\n'.join(descriptions)

    def _determine_complexity(self, content: str) -> str:
        """确定需求复杂度"""
        content_lower = content.lower()

        # 计算各种复杂度关键词的出现次数
        simple_count = sum(1 for keyword in self.complexity_keywords['simple'] if keyword in content_lower)
        moderate_count = sum(1 for keyword in self.complexity_keywords['moderate'] if keyword in content_lower)
        complex_count = sum(1 for keyword in self.complexity_keywords['complex'] if keyword in content_lower)

        # 根据关键词数量和内容长度判断复杂度
        if complex_count > 0 or len(content) > 1000:
            return 'complex'
        elif moderate_count > 0 or len(content) > 300:
            return 'moderate'
        else:
            return 'simple'

    def _generate_id(self) -> str:
        """生成需求ID"""
        date_str = datetime.now().strftime("%Y%m%d")
        req_id = f"REQ-{date_str}-{self.id_counter:03d}"
        self.id_counter += 1
        return req_id