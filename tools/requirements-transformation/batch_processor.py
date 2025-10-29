#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量处理器 - 完整的需求转化批量处理系统
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

from document_parser import DocumentParser
from information_extractor import InformationExtractor
from yaml_generator import YAMLGenerator
from quality_validator import QualityValidator, ValidationReport

logger = logging.getLogger(__name__)

class BatchProcessor:
    """批量处理器"""

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.logger = logging.getLogger(__name__)

        # 配置参数
        self.config = config or self._default_config()

        # 初始化组件
        self.document_parser = DocumentParser()
        self.information_extractor = InformationExtractor()
        self.yaml_generator = YAMLGenerator()
        self.quality_validator = QualityValidator()

        # 统计信息
        self.stats = {
            'processed_files': 0,
            'failed_files': 0,
            'total_requirements': 0,
            'generated_yaml_files': 0,
            'processing_time': 0,
            'validation_issues': 0
        }

        # 线程锁
        self._lock = threading.Lock()

    def _default_config(self) -> Dict[str, Any]:
        """默认配置"""
        return {
            'input_directory': 'docs/requirements',
            'output_directory': 'requirements/raw',
            'report_directory': 'reports',
            'file_patterns': ['*.md'],
            'exclude_patterns': ['README.md', 'INDEX.md'],
            'parallel_processing': True,
            'max_workers': 4,
            'enable_validation': True,
            'generate_report': True,
            'backup_existing': True,
            'encoding': 'utf-8'
        }

    def process_all_documents(self) -> Dict[str, Any]:
        """处理所有文档"""
        start_time = datetime.now()
        self.logger.info("开始批量处理需求文档")

        try:
            # 准备输出目录
            self._prepare_directories()

            # 发现文档文件
            document_files = self._discover_documents()
            if not document_files:
                self.logger.warning("未发现任何文档文件")
                return self._create_result("no_documents", [])

            # 处理文档
            if self.config.get('parallel_processing', True):
                results = self._process_documents_parallel(document_files)
            else:
                results = self._process_documents_sequential(document_files)

            # 生成和保存YAML文件
            all_requirements = self._extract_all_requirements(results)
            yaml_files = self._generate_yaml_files(all_requirements)

            # 质量验证
            validation_report = None
            if self.config.get('enable_validation', True) and all_requirements:
                validation_report = self.quality_validator.validate_requirements(all_requirements)
                self.stats['validation_issues'] = validation_report.total_issues

            # 生成报告
            if self.config.get('generate_report', True):
                self._generate_reports(results, all_requirements, validation_report)

            # 更新统计信息
            self.stats['processing_time'] = (datetime.now() - start_time).total_seconds()
            self.stats['total_requirements'] = len(all_requirements)
            self.stats['generated_yaml_files'] = len(yaml_files)

            # 创建最终结果
            result = self._create_result("success", results, validation_report)
            self.logger.info(f"批量处理完成: {self._format_stats()}")
            return result

        except Exception as e:
            self.logger.error(f"批量处理失败: {e}")
            return self._create_result("error", [], error_message=str(e))

    def _prepare_directories(self):
        """准备输出目录"""
        directories = [
            self.config.get('output_directory', 'requirements/raw'),
            self.config.get('report_directory', 'reports')
        ]

        for directory in directories:
            Path(directory).mkdir(parents=True, exist_ok=True)

        # 备份现有文件
        if self.config.get('backup_existing', True):
            self._backup_existing_files()

    def _backup_existing_files(self):
        """备份现有文件"""
        output_dir = Path(self.config.get('output_directory', 'requirements/raw'))
        if output_dir.exists():
            backup_dir = output_dir.parent / f"{output_dir.name}_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            output_dir.rename(backup_dir)
            self.logger.info(f"现有文件已备份到: {backup_dir}")

    def _discover_documents(self) -> List[Path]:
        """发现文档文件"""
        input_dir = Path(self.config.get('input_directory', 'docs/requirements'))
        document_files = []

        if not input_dir.exists():
            self.logger.error(f"输入目录不存在: {input_dir}")
            return document_files

        # 查找匹配的文件
        for pattern in self.config.get('file_patterns', ['*.md']):
            for file_path in input_dir.glob(pattern):
                if file_path.is_file():
                    # 检查排除模式
                    exclude = any(file_path.match(exclude_pattern) for exclude_pattern in self.config.get('exclude_patterns', ['README.md', 'INDEX.md']))
                    if not exclude:
                        document_files.append(file_path)

        self.logger.info(f"发现 {len(document_files)} 个文档文件")
        return document_files

    def _process_documents_parallel(self, document_files: List[Path]) -> List[Dict[str, Any]]:
        """并行处理文档"""
        results = []
        max_workers = min(self.config.get('max_workers', 4), len(document_files))

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交任务
            future_to_file = {
                executor.submit(self._process_single_document, file_path): file_path
                for file_path in document_files
            }

            # 收集结果
            for future in as_completed(future_to_file):
                file_path = future_to_file[future]
                try:
                    result = future.result()
                    if result:
                        results.append(result)
                        with self._lock:
                            self.stats['processed_files'] += 1
                    else:
                        with self._lock:
                            self.stats['failed_files'] += 1
                except Exception as e:
                    self.logger.error(f"处理文档失败 {file_path}: {e}")
                    with self._lock:
                        self.stats['failed_files'] += 1

        return results

    def _process_documents_sequential(self, document_files: List[Path]) -> List[Dict[str, Any]]:
        """顺序处理文档"""
        results = []

        for file_path in document_files:
            try:
                result = self._process_single_document(file_path)
                if result:
                    results.append(result)
                    self.stats['processed_files'] += 1
                else:
                    self.stats['failed_files'] += 1
            except Exception as e:
                self.logger.error(f"处理文档失败 {file_path}: {e}")
                self.stats['failed_files'] += 1

        return results

    def _process_single_document(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """处理单个文档"""
        try:
            self.logger.debug(f"处理文档: {file_path}")

            # 解析文档
            document = self.document_parser.parse_document(str(file_path))
            if not document:
                return None

            # 提取需求
            requirements = self.information_extractor.extract_requirements(document)
            if not requirements:
                self.logger.warning(f"文档中未提取到需求: {file_path}")
                return {
                    'file_path': str(file_path),
                    'document': document,
                    'requirements': [],
                    'status': 'no_requirements',
                    'error': None
                }

            return {
                'file_path': str(file_path),
                'document': document,
                'requirements': requirements,
                'status': 'success',
                'error': None
            }

        except Exception as e:
            self.logger.error(f"处理文档异常 {file_path}: {e}")
            return {
                'file_path': str(file_path),
                'document': None,
                'requirements': [],
                'status': 'error',
                'error': str(e)
            }

    def _extract_all_requirements(self, results: List[Dict[str, Any]]) -> List[Any]:
        """提取所有需求"""
        all_requirements = []

        for result in results:
            if result['status'] == 'success':
                all_requirements.extend(result['requirements'])

        # 重新分配ID以避免冲突
        self._reassign_requirement_ids(all_requirements)

        return all_requirements

    def _reassign_requirement_ids(self, requirements: List[Any]):
        """重新分配需求ID"""
        date_str = datetime.now().strftime("%Y%m%d")
        for i, req in enumerate(requirements, 1):
            req.id = f"REQ-{date_str}-{i:03d}"

    def _generate_yaml_files(self, requirements: List[Any]) -> List[str]:
        """生成YAML文件"""
        if not requirements:
            return []

        yaml_files = self.yaml_generator.generate_batch_yaml(
            requirements,
            self.config.get('output_directory', 'requirements/raw')
        )

        return yaml_files

    def _generate_reports(self, results: List[Dict[str, Any]], requirements: List[Any], validation_report: Optional[ValidationReport]):
        """生成报告"""
        report_dir = Path(self.config.get('report_directory', 'reports'))

        # 生成处理报告
        processing_report = self._create_processing_report(results, requirements)
        self._save_report(report_dir / "processing_report.json", processing_report)

        # 生成质量报告
        if validation_report:
            quality_report_text = self.quality_validator.generate_quality_report(validation_report)
            self._save_report(report_dir / "quality_report.md", quality_report_text, is_text=True)

            # 保存详细验证数据
            validation_data = self._serialize_validation_report(validation_report)
            self._save_report(report_dir / "validation_report.json", validation_data)

        # 生成统计报告
        stats_report = self._create_stats_report()
        self._save_report(report_dir / "stats_report.json", stats_report)

        self.logger.info(f"报告已保存到: {report_dir}")

    def _create_processing_report(self, results: List[Dict[str, Any]], requirements: List[Any]) -> Dict[str, Any]:
        """创建处理报告"""
        successful_results = [r for r in results if r['status'] == 'success']
        failed_results = [r for r in results if r['status'] == 'error']

        # 按文档类型统计
        doc_type_stats = {}
        for result in successful_results:
            doc_title = result['document'].title if result['document'] else 'Unknown'
            doc_type = self._classify_document_type(doc_title)
            if doc_type not in doc_type_stats:
                doc_type_stats[doc_type] = {'files': 0, 'requirements': 0}
            doc_type_stats[doc_type]['files'] += 1
            doc_type_stats[doc_type]['requirements'] += len(result['requirements'])

        # 按需求类型统计
        req_type_stats = {}
        for req in requirements:
            req_type = req.type
            if req_type not in req_type_stats:
                req_type_stats[req_type] = 0
            req_type_stats[req_type] += 1

        return {
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_files': len(results),
                'successful_files': len(successful_results),
                'failed_files': len(failed_results),
                'success_rate': f"{(len(successful_results) / len(results) * 100):.1f}%" if results else "0%",
                'total_requirements': len(requirements)
            },
            'document_types': doc_type_stats,
            'requirement_types': req_type_stats,
            'files': [
                {
                    'file_path': result['file_path'],
                    'status': result['status'],
                    'requirement_count': len(result['requirements']) if result['requirements'] else 0,
                    'error': result.get('error')
                }
                for result in results
            ]
        }

    def _serialize_validation_report(self, validation_report: ValidationReport) -> Dict[str, Any]:
        """序列化验证报告"""
        def serialize_issue(issue):
            return {
                'level': issue.level.value,
                'code': issue.code,
                'message': issue.message,
                'suggestion': issue.suggestion,
                'requirement_id': issue.requirement_id
            }

        return {
            'timestamp': datetime.now().isoformat(),
            'total_requirements': validation_report.total_requirements,
            'overall_score': validation_report.overall_score,
            'issues': {
                'critical': [serialize_issue(issue) for issue in validation_report.critical_issues],
                'warning': [serialize_issue(issue) for issue in validation_report.warning_issues],
                'info': [serialize_issue(issue) for issue in validation_report.info_issues]
            },
            'recommendations': validation_report.recommendations
        }

    def _create_stats_report(self) -> Dict[str, Any]:
        """创建统计报告"""
        return {
            'timestamp': datetime.now().isoformat(),
            'statistics': self.stats,
            'performance': {
                'files_per_second': self.stats['processed_files'] / self.stats['processing_time'] if self.stats['processing_time'] > 0 else 0,
                'requirements_per_second': self.stats['total_requirements'] / self.stats['processing_time'] if self.stats['processing_time'] > 0 else 0,
                'average_requirements_per_file': self.stats['total_requirements'] / self.stats['processed_files'] if self.stats['processed_files'] > 0 else 0
            },
            'quality': {
                'success_rate': f"{(self.stats['processed_files'] / (self.stats['processed_files'] + self.stats['failed_files']) * 100):.1f}%" if (self.stats['processed_files'] + self.stats['failed_files']) > 0 else "0%",
                'average_issues_per_requirement': self.stats['validation_issues'] / self.stats['total_requirements'] if self.stats['total_requirements'] > 0 else 0
            }
        }

    def _save_report(self, file_path: Path, data: Any, is_text: bool = False):
        """保存报告"""
        try:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            if is_text:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(data)
            else:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2, default=str)
        except Exception as e:
            self.logger.error(f"保存报告失败 {file_path}: {e}")

    def _classify_document_type(self, title: str) -> str:
        """分类文档类型"""
        title_lower = title.lower()

        if any(keyword in title_lower for keyword in ['用户故事', 'user story', '故事']):
            return '用户故事'
        elif any(keyword in title_lower for keyword in ['技术', 'technical', '架构']):
            return '技术规范'
        elif any(keyword in title_lower for keyword in ['实施', 'implementation', '计划']):
            return '实施计划'
        elif any(keyword in title_lower for keyword in ['api', '接口']):
            return 'API规范'
        elif any(keyword in title_lower for keyword in ['ui', '界面', '设计']):
            return 'UI设计'
        elif any(keyword in title_lower for keyword in ['概述', 'overview', '平台']):
            return '平台概述'
        else:
            return '其他'

    def _create_result(self, status: str, results: List[Dict[str, Any]], validation_report: Optional[ValidationReport] = None, error_message: str = None) -> Dict[str, Any]:
        """创建处理结果"""
        return {
            'status': status,
            'timestamp': datetime.now().isoformat(),
            'statistics': self.stats,
            'results': results,
            'validation_report': validation_report,
            'error_message': error_message
        }

    def _format_stats(self) -> str:
        """格式化统计信息"""
        return (f"处理文件: {self.stats['processed_files']}, "
                f"失败文件: {self.stats['failed_files']}, "
                f"生成需求: {self.stats['total_requirements']}, "
                f"生成YAML: {self.stats['generated_yaml_files']}, "
                f"处理时间: {self.stats['processing_time']:.2f}s")