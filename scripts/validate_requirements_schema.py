#!/usr/bin/env python3
"""
AI执行平台需求文档自动校验工具

功能：
1. 校验所有EPIC YAML文件是否符合标准格式
2. 检查metadata字段的一致性
3. 验证依赖关系的完整性
4. 生成校验报告

使用方法：
python scripts/validate_requirements_schema.py
"""

import os
import sys
import yaml
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import argparse

class RequirementValidator:
    """需求文档校验器"""

    def __init__(self, requirements_dir: str = "requirements/epics"):
        self.requirements_dir = Path(requirements_dir)
        self.errors = []
        self.warnings = []
        self.epic_files = []
        self.epic_data = {}

        # 标准metadata字段定义
        self.required_metadata_fields = [
            'id', 'epic', 'source_document', 'created_at', 'author', 'owner'
        ]

        self.optional_metadata_fields = [
            'source_section', 'updated_at', 'version', 'review_status',
            'story_points', 'priority'
        ]

        # 标准EPIC结构字段
        self.required_epic_fields = [
            'metadata', 'overview', 'features', 'acceptance_criteria',
            'technical_requirements', 'dependencies'
        ]

        # 标准priority值
        self.valid_priorities = ['P0', 'P1', 'P2', 'P3']

        # 标准review_status值
        self.valid_review_statuses = ['draft', 'in_review', 'reviewed', 'approved']

    def find_epic_files(self) -> List[Path]:
        """查找所有EPIC YAML文件"""
        epic_files = list(self.requirements_dir.glob("*-enhanced.yaml"))
        epic_files.sort()
        self.epic_files = epic_files
        return epic_files

    def load_epic_data(self) -> Dict[str, Any]:
        """加载所有EPIC数据"""
        for epic_file in self.epic_files:
            try:
                with open(epic_file, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    if data and 'metadata' in data:
                        epic_id = data['metadata'].get('id', epic_file.stem)
                        self.epic_data[epic_id] = {
                            'data': data,
                            'file': epic_file,
                            'loaded_at': datetime.now()
                        }
            except Exception as e:
                self.errors.append(f"文件 {epic_file} 加载失败: {str(e)}")

        return self.epic_data

    def validate_metadata(self, epic_id: str, epic_info: Dict[str, Any]) -> List[str]:
        """校验metadata字段"""
        errors = []
        warnings = []
        metadata = epic_info['data'].get('metadata', {})

        # 检查必填字段
        for field in self.required_metadata_fields:
            if field not in metadata:
                errors.append(f"缺少必填metadata字段: {field}")
            elif not metadata[field]:
                errors.append(f"metadata字段 {field} 不能为空")

        # 检查字段格式
        if 'id' in metadata:
            epic_id_pattern = metadata['id']
            if not epic_id_pattern.startswith('REQ-EPIC-'):
                errors.append(f"EPIC ID格式错误，应以'REQ-EPIC-'开头: {epic_id_pattern}")

        if 'priority' in metadata:
            priority = metadata['priority']
            if priority not in self.valid_priorities:
                errors.append(f"无效的priority值: {priority}，有效值: {self.valid_priorities}")

        if 'review_status' in metadata:
            status = metadata['review_status']
            if status not in self.valid_review_statuses:
                warnings.append(f"未知的review_status值: {status}，有效值: {self.valid_review_statuses}")

        if 'story_points' in metadata:
            try:
                points = int(metadata['story_points'])
                if points <= 0:
                    errors.append(f"story_points必须大于0: {points}")
            except (ValueError, TypeError):
                errors.append(f"story_points必须是数字: {metadata['story_points']}")

        # 检查日期格式
        for date_field in ['created_at', 'updated_at']:
            if date_field in metadata:
                date_str = metadata[date_field]
                try:
                    datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                except ValueError:
                    errors.append(f"无效的日期格式 {date_field}: {date_str}")

        return errors, warnings

    def validate_epic_structure(self, epic_id: str, epic_info: Dict[str, Any]) -> List[str]:
        """校验EPIC结构"""
        errors = []
        data = epic_info['data']

        # 检查必填的顶级字段
        for field in self.required_epic_fields:
            if field not in data:
                errors.append(f"缺少必填字段: {field}")

        # 检查overview字段
        if 'overview' in data:
            overview = data['overview']
            required_overview_fields = ['title', 'description', 'business_value']
            for field in required_overview_fields:
                if field not in overview:
                    errors.append(f"overview缺少必填字段: {field}")

        # 检查features字段
        if 'features' in data:
            features = data['features']
            if not isinstance(features, list):
                errors.append("features必须是列表格式")
            else:
                for i, feature in enumerate(features):
                    if not isinstance(feature, dict):
                        errors.append(f"feature[{i}]必须是字典格式")
                        continue

                    required_feature_fields = ['id', 'title', 'description', 'acceptance_criteria']
                    for field in required_feature_fields:
                        if field not in feature:
                            errors.append(f"feature[{i}]缺少必填字段: {field}")

        # 检查acceptance_criteria字段
        if 'acceptance_criteria' in data:
            criteria = data['acceptance_criteria']
            if not isinstance(criteria, list):
                errors.append("acceptance_criteria必须是列表格式")

        # 检查technical_requirements字段
        if 'technical_requirements' in data:
            tech_req = data['technical_requirements']
            if not isinstance(tech_req, dict):
                errors.append("technical_requirements必须是字典格式")
            else:
                # 检查API标准引用
                if 'api_standard' in tech_req:
                    api_standard = tech_req['api_standard']
                    if api_standard != 'docs/api/API_STANDARD.md':
                        errors.append(f"API标准引用路径错误: {api_standard}")

        return errors

    def validate_dependencies(self, epic_id: str, epic_info: Dict[str, Any]) -> List[str]:
        """校验依赖关系"""
        errors = []
        warnings = []
        data = epic_info['data']

        if 'dependencies' not in data:
            warnings.append("未定义dependencies字段")
            return errors, warnings

        dependencies = data['dependencies']
        if not isinstance(dependencies, dict):
            errors.append("dependencies必须是字典格式")
            return errors, warnings

        # 检查依赖类型
        valid_dep_types = ['functional', 'technical', 'data', 'external']
        for dep_type, dep_list in dependencies.items():
            if dep_type not in valid_dep_types:
                errors.append(f"未知的依赖类型: {dep_type}，有效类型: {valid_dep_types}")
                continue

            if not isinstance(dep_list, list):
                errors.append(f"依赖列表 {dep_type} 必须是列表格式")
                continue

            for dep in dep_list:
                if not isinstance(dep, dict):
                    errors.append(f"依赖项 {dep} 必须是字典格式")
                    continue

                # 检查EPIC依赖是否存在
                if 'epic' in dep:
                    dep_epic = dep['epic']
                    if dep_epic not in self.epic_data:
                        errors.append(f"依赖的EPIC不存在: {dep_epic}")

        return errors, warnings

    def validate_all(self) -> Dict[str, Any]:
        """执行所有校验"""
        print("🔍 开始校验需求文档...")

        # 查找和加载EPIC文件
        epic_files = self.find_epic_files()
        if not epic_files:
            self.errors.append("未找到任何EPIC文件")
            return self.generate_report()

        print(f"📁 找到 {len(epic_files)} 个EPIC文件")

        # 加载EPIC数据
        self.load_epic_data()
        if not self.epic_data:
            self.errors.append("无法加载任何EPIC数据")
            return self.generate_report()

        print(f"📊 成功加载 {len(self.epic_data)} 个EPIC数据")

        # 逐个校验EPIC
        for epic_id, epic_info in self.epic_data.items():
            print(f"🔍 校验EPIC: {epic_id}")

            # 校验metadata
            metadata_errors, metadata_warnings = self.validate_metadata(epic_id, epic_info)
            self.errors.extend([f"{epic_id}: {error}" for error in metadata_errors])
            self.warnings.extend([f"{epic_id}: {warning}" for warning in metadata_warnings])

            # 校验结构
            structure_errors = self.validate_epic_structure(epic_id, epic_info)
            self.errors.extend([f"{epic_id}: {error}" for error in structure_errors])

            # 校验依赖关系
            dep_errors, dep_warnings = self.validate_dependencies(epic_id, epic_info)
            self.errors.extend([f"{epic_id}: {error}" for error in dep_errors])
            self.warnings.extend([f"{epic_id}: {warning}" for warning in dep_warnings])

        return self.generate_report()

    def generate_report(self) -> Dict[str, Any]:
        """生成校验报告"""
        total_epics = len(self.epic_data)
        error_count = len(self.errors)
        warning_count = len(self.warnings)

        report = {
            'summary': {
                'total_epics': total_epics,
                'error_count': error_count,
                'warning_count': warning_count,
                'status': 'PASS' if error_count == 0 else 'FAIL',
                'validated_at': datetime.now().isoformat()
            },
            'errors': self.errors,
            'warnings': self.warnings,
            'epic_list': list(self.epic_data.keys()),
            'statistics': {
                'epic_files_found': len(self.epic_files),
                'epic_data_loaded': total_epics,
                'validation_coverage': (total_epics / len(self.epic_files) * 100) if self.epic_files else 0
            }
        }

        return report

    def print_report(self, report: Dict[str, Any]):
        """打印校验报告"""
        print("\n" + "="*60)
        print("📋 AI执行平台需求文档校验报告")
        print("="*60)

        # 摘要信息
        summary = report['summary']
        print(f"\n📊 校验摘要:")
        print(f"   总EPIC数量: {summary['total_epics']}")
        print(f"   错误数量: {summary['error_count']}")
        print(f"   警告数量: {summary['warning_count']}")
        print(f"   校验状态: {summary['status']}")
        print(f"   校验时间: {summary['validated_at']}")

        # 统计信息
        stats = report['statistics']
        print(f"\n📈 统计信息:")
        print(f"   EPIC文件找到: {stats['epic_files_found']}")
        print(f"   EPIC数据加载: {stats['epic_data_loaded']}")
        print(f"   校验覆盖率: {stats['validation_coverage']:.1f}%")

        # 错误信息
        if report['errors']:
            print(f"\n❌ 错误详情 ({len(report['errors'])}):")
            for i, error in enumerate(report['errors'], 1):
                print(f"   {i}. {error}")

        # 警告信息
        if report['warnings']:
            print(f"\n⚠️ 警告详情 ({len(report['warnings'])}):")
            for i, warning in enumerate(report['warnings'], 1):
                print(f"   {i}. {warning}")

        # EPIC列表
        if report['epic_list']:
            print(f"\n📚 已校验的EPIC列表:")
            for epic in report['epic_list']:
                print(f"   ✅ {epic}")

        print("\n" + "="*60)

        if summary['status'] == 'PASS':
            print("🎉 校验通过！所有需求文档符合标准规范。")
        else:
            print("🚨 校验失败！请修复上述错误后重新校验。")

        print("="*60)

    def save_report(self, report: Dict[str, Any], output_file: str = None):
        """保存校验报告"""
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"reports/validation_report_{timestamp}.json"

        # 确保报告目录存在
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"📄 校验报告已保存到: {output_file}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='AI执行平台需求文档校验工具')
    parser.add_argument('--requirements-dir', default='requirements/epics',
                       help='需求文档目录路径 (默认: requirements/epics)')
    parser.add_argument('--output', '-o', help='输出报告文件路径')
    parser.add_argument('--quiet', '-q', action='store_true',
                       help='静默模式，只输出错误和警告')

    args = parser.parse_args()

    # 创建校验器
    validator = RequirementValidator(args.requirements_dir)

    # 执行校验
    if not args.quiet:
        print("🚀 启动AI执行平台需求文档校验工具")
        print(f"📁 校验目录: {args.requirements_dir}")

    report = validator.validate_all()

    # 输出报告
    if not args.quiet:
        validator.print_report(report)

    # 保存报告
    if args.output or report['summary']['error_count'] > 0:
        validator.save_report(report, args.output)

    # 设置退出码
    sys.exit(0 if report['summary']['status'] == 'PASS' else 1)


if __name__ == "__main__":
    main()