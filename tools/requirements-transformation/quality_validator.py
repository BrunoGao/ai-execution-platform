#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
质量验证器 - 转化质量验证和评估
"""

import logging
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from information_extractor import ExtractedRequirement

logger = logging.getLogger(__name__)

class ValidationLevel(Enum):
    """验证级别"""
    CRITICAL = "critical"
    WARNING = "warning"
    INFO = "info"

@dataclass
class ValidationIssue:
    """验证问题"""
    level: ValidationLevel
    code: str
    message: str
    suggestion: Optional[str] = None
    requirement_id: Optional[str] = None

@dataclass
class ValidationReport:
    """验证报告"""
    total_requirements: int
    critical_issues: List[ValidationIssue]
    warning_issues: List[ValidationIssue]
    info_issues: List[ValidationIssue]
    overall_score: float
    recommendations: List[str]

    @property
    def total_issues(self) -> int:
        return len(self.critical_issues) + len(self.warning_issues) + len(self.info_issues)

    @property
    def critical_count(self) -> int:
        return len(self.critical_issues)

    @property
    def warning_count(self) -> int:
        return len(self.warning_issues)

class QualityValidator:
    """质量验证器"""

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # 验证规则配置
        self.validation_rules = {
            'min_description_length': 20,
            'max_description_length': 2000,
            'min_title_length': 3,
            'max_title_length': 100,
            'required_fields': ['id', 'title', 'type', 'priority', 'description'],
            'valid_types': ['functional', 'technical', 'epic', 'user_stories', 'implementation', 'ui', 'general'],
            'valid_priorities': ['P0', 'P1', 'P2', 'P3', 'P4'],
            'valid_complexities': ['simple', 'moderate', 'complex']
        }

        # 质量权重
        self.quality_weights = {
            'completeness': 0.3,
            'clarity': 0.25,
            'consistency': 0.2,
            'correctness': 0.15,
            'structure': 0.1
        }

    def validate_requirements(self, requirements: List[ExtractedRequirement]) -> ValidationReport:
        """验证需求列表"""
        self.logger.info(f"开始验证 {len(requirements)} 个需求")

        all_issues = []

        # 验证每个需求
        for requirement in requirements:
            issues = self.validate_single_requirement(requirement)
            all_issues.extend(issues)

        # 分类问题
        critical_issues = [issue for issue in all_issues if issue.level == ValidationLevel.CRITICAL]
        warning_issues = [issue for issue in all_issues if issue.level == ValidationLevel.WARNING]
        info_issues = [issue for issue in all_issues if issue.level == ValidationLevel.INFO]

        # 计算总体质量分数
        overall_score = self._calculate_overall_score(requirements, all_issues)

        # 生成改进建议
        recommendations = self._generate_recommendations(all_issues, requirements)

        # 创建验证报告
        report = ValidationReport(
            total_requirements=len(requirements),
            critical_issues=critical_issues,
            warning_issues=warning_issues,
            info_issues=info_issues,
            overall_score=overall_score,
            recommendations=recommendations
        )

        self.logger.info(f"验证完成，发现 {report.total_issues} 个问题 (严重: {report.critical_count}, 警告: {report.warning_count})")
        return report

    def validate_single_requirement(self, requirement: ExtractedRequirement) -> List[ValidationIssue]:
        """验证单个需求"""
        issues = []

        # 验证基本信息
        issues.extend(self._validate_basic_info(requirement))

        # 验证内容质量
        issues.extend(self._validate_content_quality(requirement))

        # 验证结构完整性
        issues.extend(self._validate_structure_completeness(requirement))

        # 验证一致性
        issues.extend(self._validate_consistency(requirement))

        # 验证语义正确性
        issues.extend(self._validate_semantic_correctness(requirement))

        return issues

    def _validate_basic_info(self, requirement: ExtractedRequirement) -> List[ValidationIssue]:
        """验证基本信息"""
        issues = []

        # 验证ID格式
        if not requirement.id or not re.match(r'^REQ-\d{8}-\d{3}$', requirement.id):
            issues.append(ValidationIssue(
                level=ValidationLevel.CRITICAL,
                code="INVALID_ID",
                message=f"需求ID格式无效: {requirement.id}",
                suggestion="需求ID应格式为 REQ-YYYYMMDD-XXX",
                requirement_id=requirement.id
            ))

        # 验证标题长度
        if not requirement.title or len(requirement.title.strip()) < self.validation_rules['min_title_length']:
            issues.append(ValidationIssue(
                level=ValidationLevel.CRITICAL,
                code="TITLE_TOO_SHORT",
                message=f"标题过短: '{requirement.title}'",
                suggestion="标题应至少包含3个字符",
                requirement_id=requirement.id
            ))
        elif len(requirement.title) > self.validation_rules['max_title_length']:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="TITLE_TOO_LONG",
                message=f"标题过长: {len(requirement.title)} 字符",
                suggestion="标题建议不超过100个字符",
                requirement_id=requirement.id
            ))

        # 验证需求类型
        if requirement.type not in self.validation_rules['valid_types']:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="INVALID_TYPE",
                message=f"无效的需求类型: {requirement.type}",
                suggestion=f"有效类型: {', '.join(self.validation_rules['valid_types'])}",
                requirement_id=requirement.id
            ))

        # 验证优先级
        if requirement.priority not in self.validation_rules['valid_priorities']:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="INVALID_PRIORITY",
                message=f"无效的优先级: {requirement.priority}",
                suggestion=f"有效优先级: {', '.join(self.validation_rules['valid_priorities'])}",
                requirement_id=requirement.id
            ))

        # 验证复杂度
        if requirement.complexity not in self.validation_rules['valid_complexities']:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="INVALID_COMPLEXITY",
                message=f"无效的复杂度: {requirement.complexity}",
                suggestion=f"有效复杂度: {', '.join(self.validation_rules['valid_complexities'])}",
                requirement_id=requirement.id
            ))

        return issues

    def _validate_content_quality(self, requirement: ExtractedRequirement) -> List[ValidationIssue]:
        """验证内容质量"""
        issues = []

        # 验证描述长度
        if not requirement.description or len(requirement.description.strip()) < self.validation_rules['min_description_length']:
            issues.append(ValidationIssue(
                level=ValidationLevel.CRITICAL,
                code="DESCRIPTION_TOO_SHORT",
                message=f"描述过短或为空",
                suggestion=f"描述应至少包含{self.validation_rules['min_description_length']}个字符",
                requirement_id=requirement.id
            ))
        elif len(requirement.description) > self.validation_rules['max_description_length']:
            issues.append(ValidationIssue(
                level=ValidationLevel.INFO,
                code="DESCRIPTION_TOO_LONG",
                message=f"描述较长: {len(requirement.description)} 字符",
                suggestion="考虑简化描述或分解为多个需求",
                requirement_id=requirement.id
            ))

        # 检查占位符和模板内容
        placeholder_patterns = [
            r'\b(TODO|FIXME|XXX|待定|待补充|待完善)\b',
            r'\b(这里|此部分|该功能)\s*(需要|应该|将要)\s*(实现|开发|设计)',
            r'\.\.\.+$',
            r'^\s*[-*+]\s*$'
        ]

        content_to_check = requirement.description + ' ' + requirement.raw_content
        for pattern in placeholder_patterns:
            if re.search(pattern, content_to_check, re.IGNORECASE):
                issues.append(ValidationIssue(
                    level=ValidationLevel.WARNING,
                    code="PLACEHOLDER_CONTENT",
                    message="内容包含占位符或模板文本",
                    suggestion="请用具体的描述替换占位符内容",
                    requirement_id=requirement.id
                ))
                break

        # 检查重复内容
        if self._has_repetitive_content(requirement.description):
            issues.append(ValidationIssue(
                level=ValidationLevel.INFO,
                code="REPETITIVE_CONTENT",
                message="描述可能包含重复内容",
                suggestion="检查并简化重复的表述",
                requirement_id=requirement.id
            ))

        return issues

    def _validate_structure_completeness(self, requirement: ExtractedRequirement) -> List[ValidationIssue]:
        """验证结构完整性"""
        issues = []

        # 检查功能需求是否有验收标准
        if requirement.type in ['functional', 'epic'] and not requirement.acceptance_criteria:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="MISSING_ACCEPTANCE_CRITERIA",
                message="功能需求缺少验收标准",
                suggestion="添加具体的验收标准以便验证功能实现",
                requirement_id=requirement.id
            ))

        # 检查技术需求是否有技术要求
        if requirement.type == 'technical' and not requirement.technical_requirements:
            issues.append(ValidationIssue(
                level=ValidationLevel.INFO,
                code="MISSING_TECHNICAL_SPECS",
                message="技术需求缺少技术规范",
                suggestion="添加具体的技术要求和规范",
                requirement_id=requirement.id
            ))

        # 检查用户故事是否有完整结构
        if requirement.user_stories:
            for i, story in enumerate(requirement.user_stories):
                if not story.get('actor') or not story.get('goal'):
                    issues.append(ValidationIssue(
                        level=ValidationLevel.WARNING,
                        code="INCOMPLETE_USER_STORY",
                        message=f"用户故事 {i+1} 结构不完整",
                        suggestion="确保用户故事包含角色、目标和目的",
                        requirement_id=requirement.id
                    ))

        return issues

    def _validate_consistency(self, requirement: ExtractedRequirement) -> List[ValidationIssue]:
        """验证一致性"""
        issues = []

        # 检查标题和描述的一致性
        title_words = set(re.findall(r'\w+', requirement.title.lower()))
        description_words = set(re.findall(r'\w+', requirement.description.lower()))

        # 如果标题和描述几乎没有共同词汇，可能存在不一致
        common_words = title_words.intersection(description_words)
        if title_words and len(common_words) / len(title_words) < 0.2:
            issues.append(ValidationIssue(
                level=ValidationLevel.INFO,
                code="TITLE_DESCRIPTION_INCONSISTENCY",
                message="标题和描述内容相关性较低",
                suggestion="确保标题和描述内容一致",
                requirement_id=requirement.id
            ))

        # 检查复杂度和内容长度的一致性
        content_length = len(requirement.description)
        if requirement.complexity == 'simple' and content_length > 500:
            issues.append(ValidationIssue(
                level=ValidationLevel.INFO,
                code="COMPLEXITY_MISMATCH",
                message="标记为简单需求但描述较长",
                suggestion="考虑调整复杂度评级或简化描述",
                requirement_id=requirement.id
            ))
        elif requirement.complexity == 'complex' and content_length < 50:
            issues.append(ValidationIssue(
                level=ValidationLevel.INFO,
                code="COMPLEXITY_MISMATCH",
                message="标记为复杂需求但描述较短",
                suggestion="补充详细描述或调整复杂度评级",
                requirement_id=requirement.id
            ))

        return issues

    def _validate_semantic_correctness(self, requirement: ExtractedRequirement) -> List[ValidationIssue]:
        """验证语义正确性"""
        issues = []

        # 检查模糊表述
        vague_patterns = [
            r'\b(相关|某些|各种|一些|多个|若干)\b',
            r'\b(可能|也许|大概|左右)\b',
            r'\b(优化|改进|增强|提升)\s*(性能|体验|效果)\b'
        ]

        for pattern in vague_patterns:
            if re.search(pattern, requirement.description, re.IGNORECASE):
                issues.append(ValidationIssue(
                    level=ValidationLevel.INFO,
                    code="VAGUE_EXPRESSION",
                    message="描述包含模糊表述",
                    suggestion="使用更具体和量化的描述",
                    requirement_id=requirement.id
                ))
                break

        # 检查是否包含可执行的操作
        action_patterns = [
            r'\b(实现|开发|创建|构建|设计|提供|支持)\b',
            r'\b(用户可以|系统应该|功能需要)\b'
        ]

        has_action = any(re.search(pattern, requirement.description, re.IGNORECASE) for pattern in action_patterns)
        if not has_action and requirement.type in ['functional', 'epic']:
            issues.append(ValidationIssue(
                level=ValidationLevel.WARNING,
                code="MISSING_ACTION",
                message="功能需求缺少明确的操作描述",
                suggestion="明确需要实现的具体功能或操作",
                requirement_id=requirement.id
            ))

        return issues

    def _has_repetitive_content(self, text: str) -> bool:
        """检查是否有重复内容"""
        sentences = re.split(r'[。！？\n]', text)
        sentences = [s.strip() for s in sentences if len(s.strip()) > 10]

        if len(sentences) < 2:
            return False

        # 检查是否有相似的句子
        for i in range(len(sentences)):
            for j in range(i + 1, len(sentences)):
                similarity = self._calculate_similarity(sentences[i], sentences[j])
                if similarity > 0.8:
                    return True

        return False

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """计算文本相似度"""
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 or not words2:
            return 0.0

        intersection = words1.intersection(words2)
        union = words1.union(words2)

        return len(intersection) / len(union)

    def _calculate_overall_score(self, requirements: List[ExtractedRequirement], issues: List[ValidationIssue]) -> float:
        """计算总体质量分数"""
        if not requirements:
            return 0.0

        # 基础分数
        base_score = 100.0

        # 根据问题扣分
        for issue in issues:
            if issue.level == ValidationLevel.CRITICAL:
                base_score -= 10
            elif issue.level == ValidationLevel.WARNING:
                base_score -= 5
            elif issue.level == ValidationLevel.INFO:
                base_score -= 2

        # 计算平均值
        score_per_requirement = base_score / len(requirements)

        # 确保分数在0-100范围内
        return max(0.0, min(100.0, score_per_requirement))

    def _generate_recommendations(self, issues: List[ValidationIssue], requirements: List[ExtractedRequirement]) -> List[str]:
        """生成改进建议"""
        recommendations = []

        # 统计问题类型
        issue_counts = {}
        for issue in issues:
            code = issue.code
            if code not in issue_counts:
                issue_counts[code] = 0
            issue_counts[code] += 1

        # 根据问题类型生成建议
        if 'DESCRIPTION_TOO_SHORT' in issue_counts:
            recommendations.append(f"有 {issue_counts['DESCRIPTION_TOO_SHORT']} 个需求描述过短，建议补充详细的功能描述")

        if 'MISSING_ACCEPTANCE_CRITERIA' in issue_counts:
            recommendations.append(f"有 {issue_counts['MISSING_ACCEPTANCE_CRITERIA']} 个功能需求缺少验收标准，建议添加具体的验收条件")

        if 'PLACEHOLDER_CONTENT' in issue_counts:
            recommendations.append(f"发现 {issue_counts['PLACEHOLDER_CONTENT']} 个占位符内容，请替换为具体的描述")

        if 'INVALID_PRIORITY' in issue_counts:
            recommendations.append(f"有 {issue_counts['INVALID_PRIORITY']} 个需求的优先级无效，请使用标准优先级格式 (P0-P4)")

        # 通用建议
        critical_count = len([i for i in issues if i.level == ValidationLevel.CRITICAL])
        if critical_count > 0:
            recommendations.append(f"发现 {critical_count} 个严重问题，建议优先处理")

        if len(requirements) > 0:
            avg_issues_per_req = len(issues) / len(requirements)
            if avg_issues_per_req > 3:
                recommendations.append("平均每个需求问题较多，建议整体检查需求的完整性和准确性")

        return recommendations

    def generate_quality_report(self, validation_report: ValidationReport) -> str:
        """生成质量报告文本"""
        report_lines = [
            "# 需求转化质量报告",
            f"\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"验证需求数量: {validation_report.total_requirements}",
            f"总体质量分数: {validation_report.overall_score:.1f}/100",
            f"\n问题统计:",
            f"  严重问题: {validation_report.critical_count}",
            f"  警告问题: {validation_report.warning_count}",
            f"  信息问题: {len(validation_report.info_issues)}",
            f"  总问题数: {validation_report.total_issues}",
        ]

        # 添加主要问题
        if validation_report.critical_issues:
            report_lines.append("\n## 严重问题")
            for issue in validation_report.critical_issues[:5]:  # 只显示前5个
                report_lines.append(f"- **{issue.code}**: {issue.message} ({issue.requirement_id})")

        if validation_report.warning_issues:
            report_lines.append("\n## 警告问题")
            for issue in validation_report.warning_issues[:5]:  # 只显示前5个
                report_lines.append(f"- **{issue.code}**: {issue.message} ({issue.requirement_id})")

        # 添加改进建议
        if validation_report.recommendations:
            report_lines.append("\n## 改进建议")
            for rec in validation_report.recommendations:
                report_lines.append(f"- {rec}")

        # 添加质量评级
        score = validation_report.overall_score
        if score >= 90:
            rating = "优秀 ⭐⭐⭐⭐⭐"
        elif score >= 80:
            rating = "良好 ⭐⭐⭐⭐"
        elif score >= 70:
            rating = "合格 ⭐⭐⭐"
        elif score >= 60:
            rating = "需要改进 ⭐⭐"
        else:
            rating = "不合格 ⭐"

        report_lines.append(f"\n## 质量评级: {rating}")

        return '\n'.join(report_lines)