#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
YAML生成器 - 标准化YAML格式生成
"""

import yaml
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from pathlib import Path

from information_extractor import ExtractedRequirement

logger = logging.getLogger(__name__)

class YAMLGenerator:
    """YAML格式生成器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # YAML输出配置
        self.yaml_config = {
            'default_flow_style': False,
            'allow_unicode': True,
            'indent': 2,
            'sort_keys': False
        }

    def generate_yaml(self, requirement: ExtractedRequirement) -> str:
        """生成标准化YAML格式"""

        # 构建YAML数据结构
        yaml_data = self._build_yaml_structure(requirement)

        # 生成YAML内容
        yaml_content = yaml.dump(yaml_data, **self.yaml_config)

        return yaml_content

    def _build_yaml_structure(self, requirement: ExtractedRequirement) -> Dict[str, Any]:
        """构建YAML数据结构"""

        yaml_data = {
            'requirement': {
                # 基本信息
                'id': requirement.id,
                'title': requirement.title,
                'type': requirement.type,
                'priority': requirement.priority,
                'complexity': requirement.complexity,

                # 元数据
                'metadata': {
                    'source_document': requirement.source_document,
                    'source_section': requirement.source_section,
                    'created_at': requirement.metadata.get('created_at', datetime.now().isoformat()),
                    'version': 'v1.0',
                    'converter': 'advanced_requirements_transformation_tool',
                    'extraction_method': requirement.metadata.get('extraction_method', 'unknown')
                },

                # 需求来源
                'source': {
                    'type': 'document_extraction',
                    'original_format': 'markdown',
                    'extraction_confidence': self._calculate_confidence(requirement)
                },

                # 核心内容
                'content': {
                    'description': requirement.description,
                    'raw_content': requirement.raw_content[:1000] + '...' if len(requirement.raw_content) > 1000 else requirement.raw_content
                },

                # 验收标准
                'acceptance_criteria': {
                    'functional': requirement.acceptance_criteria if requirement.acceptance_criteria else []
                }
            }
        }

        # 添加用户故事（如果有）
        if requirement.user_stories:
            yaml_data['requirement']['content']['user_stories'] = self._format_user_stories(requirement.user_stories)

        # 添加功能特性（如果有）
        if requirement.features:
            yaml_data['requirement']['content']['features'] = requirement.features

        # 添加技术要求（如果有）
        if requirement.technical_requirements:
            yaml_data['requirement']['technical'] = {
                'requirements': requirement.technical_requirements,
                'category': 'technical_specification'
            }

        # 添加约束条件（如果有）
        constraints = self._extract_constraints(requirement.raw_content)
        if constraints:
            yaml_data['requirement']['content']['constraints'] = constraints

        # 添加依赖关系（基于内容推断）
        dependencies = self._infer_dependencies(requirement)
        if dependencies:
            yaml_data['requirement']['dependencies'] = dependencies

        # 添加质量属性
        yaml_data['requirement']['quality_attributes'] = {
            'testability': self._assess_testability(requirement),
            'maintainability': self._assess_maintainability(requirement),
            'clarity': self._assess_clarity(requirement)
        }

        # 添加成功指标
        yaml_data['requirement']['success_metrics'] = self._generate_success_metrics(requirement)

        return yaml_data

    def _format_user_stories(self, user_stories: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """格式化用户故事"""
        formatted_stories = []

        for story in user_stories:
            formatted_story = {
                'actor': story.get('actor', ''),
                'goal': story.get('goal', ''),
                'purpose': story.get('purpose', ''),
                'acceptance_criteria': []  # 可以从故事内容中提取
            }
            formatted_stories.append(formatted_story)

        return formatted_stories

    def _extract_constraints(self, content: str) -> List[str]:
        """从内容中提取约束条件"""
        constraints = []

        # 约束关键词模式
        constraint_patterns = [
            r'(?:约束|限制|Constraint|Restriction)\s*[:：]\s*(.+?)(?:\n|$)',
            r'(?:必须|必须满足|Must|Required)\s*[:：]?\s*(.+?)(?:\n|$)',
            r'(?:不能|不可|禁止|Cannot|Prohibited)\s*[:：]?\s*(.+?)(?:\n|$)'
        ]

        import re
        for pattern in constraint_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                constraint = match.group(1).strip()
                if len(constraint) > 5:
                    constraints.append(constraint)

        return constraints

    def _infer_dependencies(self, requirement: ExtractedRequirement) -> Dict[str, List[str]]:
        """推断依赖关系"""
        dependencies = {
            'upstream_requirements': [],
            'downstream_requirements': [],
            'external_dependencies': []
        }

        # 基于内容推断依赖
        content = requirement.description + ' ' + requirement.raw_content

        # 上游依赖关键词
        upstream_patterns = [
            r'(?:依赖|基于|在.*基础上|depends on|based on)\s*(.+?)(?:\n|$)',
            r'(?:需要|前提|requires|prerequisite)\s*(.+?)(?:\n|$)'
        ]

        # 外部依赖关键词
        external_patterns = [
            r'(?:第三方|外部服务|API|第三方库|third-party|external service)\s*(.+?)(?:\n|$)'
        ]

        import re
        for pattern in upstream_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                dep = match.group(1).strip()
                if len(dep) > 3:
                    dependencies['upstream_requirements'].append(dep)

        for pattern in external_patterns:
            matches = re.finditer(pattern, content, re.IGNORECASE)
            for match in matches:
                dep = match.group(1).strip()
                if len(dep) > 3:
                    dependencies['external_dependencies'].append(dep)

        return dependencies

    def _assess_testability(self, requirement: ExtractedRequirement) -> str:
        """评估可测试性"""
        # 如果有验收标准，可测试性高
        if requirement.acceptance_criteria and len(requirement.acceptance_criteria) > 0:
            return 'high'

        # 如果描述具体，可测试性中等
        if len(requirement.description) > 100:
            return 'medium'

        # 否则可测试性低
        return 'low'

    def _assess_maintainability(self, requirement: ExtractedRequirement) -> str:
        """评估可维护性"""
        # 技术需求可维护性通常较高
        if requirement.type == 'technical':
            return 'high'

        # 功能需求可维护性中等
        if requirement.type in ['functional', 'epic']:
            return 'medium'

        # 其他类型可维护性较低
        return 'low'

    def _assess_clarity(self, requirement: ExtractedRequirement) -> str:
        """评估清晰度"""
        # 基于描述长度和内容评估
        desc_length = len(requirement.description)

        if desc_length > 200 and requirement.type != 'general':
            return 'high'
        elif desc_length > 50:
            return 'medium'
        else:
            return 'low'

    def _calculate_confidence(self, requirement: ExtractedRequirement) -> float:
        """计算提取置信度"""
        confidence = 0.5  # 基础置信度

        # 有用户故事提高置信度
        if requirement.user_stories:
            confidence += 0.2

        # 有功能特性提高置信度
        if requirement.features:
            confidence += 0.1

        # 有验收标准提高置信度
        if requirement.acceptance_criteria:
            confidence += 0.15

        # 描述详细提高置信度
        if len(requirement.description) > 100:
            confidence += 0.1

        # 有技术要求提高置信度
        if requirement.technical_requirements:
            confidence += 0.1

        return min(confidence, 1.0)

    def _generate_success_metrics(self, requirement: ExtractedRequirement) -> Dict[str, List[str]]:
        """生成成功指标"""
        metrics = {
            'business_metrics': [],
            'technical_metrics': [],
            'quality_metrics': []
        }

        # 基于需求类型生成指标
        if requirement.type == 'functional':
            metrics['business_metrics'] = ['用户满意度', '功能使用率']
            metrics['technical_metrics'] = ['功能完整性', '性能指标']
            metrics['quality_metrics'] = ['缺陷率', '代码覆盖率']

        elif requirement.type == 'technical':
            metrics['technical_metrics'] = ['系统性能', '可扩展性', '稳定性']
            metrics['quality_metrics'] = ['代码质量', '架构合规性']

        elif requirement.type == 'epic':
            metrics['business_metrics'] = ['业务价值实现', '用户采纳率']
            metrics['technical_metrics'] = ['系统整体性能', '集成度']
            metrics['quality_metrics'] = ['整体质量水平']

        # 通用质量指标
        if not metrics['quality_metrics']:
            metrics['quality_metrics'] = ['基本功能验证', '用户体验评估']

        return metrics

    def save_yaml_file(self, requirement: ExtractedRequirement, output_dir: str) -> str:
        """保存YAML文件"""
        try:
            # 生成YAML内容
            yaml_content = self.generate_yaml(requirement)

            # 确定文件路径
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)

            file_name = f"{requirement.id}.yaml"
            file_path = output_path / file_name

            # 保存文件
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(yaml_content)

            self.logger.info(f"YAML文件已保存: {file_path}")
            return str(file_path)

        except Exception as e:
            self.logger.error(f"保存YAML文件失败 {requirement.id}: {e}")
            raise

    def generate_batch_yaml(self, requirements: List[ExtractedRequirement], output_dir: str) -> List[str]:
        """批量生成YAML文件"""
        saved_files = []

        for requirement in requirements:
            try:
                file_path = self.save_yaml_file(requirement, output_dir)
                saved_files.append(file_path)
            except Exception as e:
                self.logger.error(f"生成YAML文件失败 {requirement.id}: {e}")
                continue

        self.logger.info(f"批量生成完成，成功保存 {len(saved_files)}/{len(requirements)} 个YAML文件")
        return saved_files