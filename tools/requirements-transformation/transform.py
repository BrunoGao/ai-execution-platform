#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
需求转化工具主程序
"""

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Dict, Any, Optional

from batch_processor import BatchProcessor

def setup_logging(log_level: str = "INFO"):
    """设置日志"""
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('requirements_transformation.log', encoding='utf-8')
        ]
    )

def load_config(config_file: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """加载配置文件"""
    if not config_file:
        return None

    try:
        with open(config_file, 'r', encoding='utf-8') as f:
            if config_file.endswith('.json'):
                return json.load(f)
            else:
                import yaml
                return yaml.safe_load(f)
    except Exception as e:
        print(f"加载配置文件失败: {e}")
        return None

def create_sample_config():
    """创建示例配置文件"""
    config = {
        "input_directory": "docs/requirements",
        "output_directory": "requirements/raw",
        "report_directory": "reports",
        "file_patterns": ["*.md"],
        "exclude_patterns": ["README.md", "INDEX.md"],
        "parallel_processing": True,
        "max_workers": 4,
        "enable_validation": True,
        "generate_report": True,
        "backup_existing": True,
        "encoding": "utf-8"
    }

    config_file = Path("transformation_config.json")
    with open(config_file, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    print(f"示例配置文件已创建: {config_file}")
    return str(config_file)

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="LJWX-Stock AI执行平台 - 需求转化工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例用法:
  # 转化所有文档
  python transform.py

  # 指定输入输出目录
  python transform.py --input docs/requirements --output requirements/raw

  # 使用配置文件
  python transform.py --config config.json

  # 单线程处理
  python transform.py --no-parallel

  # 跳过质量验证
  python transform.py --no-validation

  # 创建示例配置
  python transform.py --create-config
        """
    )

    parser.add_argument(
        "--input", "-i",
        help="输入目录路径 (默认: docs/requirements)"
    )

    parser.add_argument(
        "--output", "-o",
        help="输出目录路径 (默认: requirements/raw)"
    )

    parser.add_argument(
        "--config", "-c",
        help="配置文件路径 (JSON或YAML格式)"
    )

    parser.add_argument(
        "--no-parallel",
        action="store_true",
        help="禁用并行处理"
    )

    parser.add_argument(
        "--no-validation",
        action="store_true",
        help="跳过质量验证"
    )

    parser.add_argument(
        "--no-report",
        action="store_true",
        help="跳过报告生成"
    )

    parser.add_argument(
        "--no-backup",
        action="store_true",
        help="不备份现有文件"
    )

    parser.add_argument(
        "--max-workers",
        type=int,
        default=4,
        help="最大并行工作线程数 (默认: 4)"
    )

    parser.add_argument(
        "--log-level",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        default="INFO",
        help="日志级别 (默认: INFO)"
    )

    parser.add_argument(
        "--create-config",
        action="store_true",
        help="创建示例配置文件并退出"
    )

    parser.add_argument(
        "--version", "-v",
        action="version",
        version="LJWX-Stock 需求转化工具 v2.0"
    )

    args = parser.parse_args()

    # 设置日志
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)

    # 创建示例配置文件
    if args.create_config:
        create_sample_config()
        return 0

    print("🚀 LJWX-Stock AI执行平台 - 需求转化工具 v2.0")
    print("=" * 60)

    # 加载配置
    config = load_config(args.config)

    # 命令行参数覆盖配置
    if config is None:
        config = {}

    if args.input:
        config['input_directory'] = args.input
    if args.output:
        config['output_directory'] = args.output
    if args.no_parallel:
        config['parallel_processing'] = False
    if args.no_validation:
        config['enable_validation'] = False
    if args.no_report:
        config['generate_report'] = False
    if args.no_backup:
        config['backup_existing'] = False
    if args.max_workers:
        config['max_workers'] = args.max_workers

    # 显示配置
    logger.info("配置信息:")
    logger.info(f"  输入目录: {config.get('input_directory', 'docs/requirements')}")
    logger.info(f"  输出目录: {config.get('output_directory', 'requirements/raw')}")
    logger.info(f"  并行处理: {config.get('parallel_processing', True)}")
    logger.info(f"  质量验证: {config.get('enable_validation', True)}")
    logger.info(f"  报告生成: {config.get('generate_report', True)}")
    logger.info(f"  备份文件: {config.get('backup_existing', True)}")

    try:
        # 创建批量处理器
        processor = BatchProcessor(config)

        # 执行处理
        result = processor.process_all_documents()

        # 显示结果
        print("\n" + "=" * 60)
        print("📊 处理结果:")
        print(f"  状态: {result['status']}")

        if result['status'] == 'success':
            stats = result['statistics']
            print(f"  ✅ 成功处理: {stats['processed_files']} 个文档")
            print(f"  📄 生成需求: {stats['total_requirements']} 个")
            print(f"  💾 生成YAML: {stats['generated_yaml_files']} 个文件")
            print(f"  ⏱️  处理时间: {stats['processing_time']:.2f} 秒")

            if stats['validation_issues'] > 0:
                print(f"  ⚠️  质量问题: {stats['validation_issues']} 个")

            # 显示质量评分
            if result.get('validation_report'):
                score = result['validation_report'].overall_score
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
                print(f"  🏆 质量评分: {score:.1f}/100 ({rating})")

            print("\n🎉 转化完成！")
            print(f"📁 输出目录: {config.get('output_directory', 'requirements/raw')}")
            print(f"📋 报告目录: {config.get('report_directory', 'reports')}")

            return 0

        elif result['status'] == 'no_documents':
            print("❌ 未发现任何文档文件")
            print(f"请检查输入目录: {config.get('input_directory', 'docs/requirements')}")
            return 1

        else:
            print(f"❌ 处理失败: {result.get('error_message', '未知错误')}")
            return 1

    except KeyboardInterrupt:
        print("\n⏹️  用户中断处理")
        return 1
    except Exception as e:
        logger.error(f"程序异常: {e}", exc_info=True)
        print(f"❌ 程序异常: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())