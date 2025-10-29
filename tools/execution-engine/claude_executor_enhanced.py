#!/usr/bin/env python3
"""
增强版Claude执行器 - 集成防偷简化闭环
严格监控Claude执行，确保完全符合契约要求
"""

import json
import sys
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Callable
from datetime import datetime

# 添加项目根目录到Python路径
base_dir = Path(__file__).parent.parent.parent
sys.path.insert(0, str(base_dir))

from tools.execution_engine.validator import ClaudeOutputValidator, ValidationResult
from tools.execution_engine.auto_retry_executor import AutoRetryExecutor, ExecutionContext, ExecutionResult

class EnhancedClaudeExecutor:
    """增强版Claude执行器"""

    def __init__(self, claude_client: Optional[Callable] = None):
        self.validator = ClaudeOutputValidator()
        self.retry_executor = AutoRetryExecutor(claude_client)
        self.logger = logging.getLogger(__name__)

        # 执行模式配置
        self.execution_modes = {
            "design": {
                "prompt_file": "prompts/design-mode-enhanced.md",
                "required_output_schema": "technical_design",
                "validation_rules": ["design_completeness", "no_code_implementation", "structured_json"]
            },
            "development": {
                "prompt_file": "prompts/development-mode-enhanced.md",
                "required_output_schema": "code_implementation",
                "validation_rules": ["code_quality", "deliverable_completeness", "no_placeholders"]
            },
            "review": {
                "prompt_file": "prompts/review-mode-enhanced.md",
                "required_output_schema": "code_review",
                "validation_rules": ["review_completeness", "evidence_based", "structured_json"]
            }
        }

    def execute_task(self, contract_file: str, output_file: Optional[str] = None,
                    mode: str = "auto", max_retries: int = 3) -> ExecutionResult:
        """
        执行Claude任务，带完整的防偷简化闭环

        Args:
            contract_file: 执行契约文件路径
            output_file: 输出文件路径
            mode: 执行模式 (auto/design/development/review)
            max_retries: 最大重试次数

        Returns:
            ExecutionResult: 执行结果
        """
        # 读取执行契约
        contract = self._load_contract(contract_file)
        task_id = contract.get("task_id", "unknown")

        self.logger.info(f"🚀 开始执行任务: {task_id} (模式: {mode})")

        # 确定执行模式
        execution_mode = self._determine_execution_mode(contract, mode)

        # 加载对应的prompt模板
        prompt_template = self._load_prompt_template(execution_mode)

        # 构建执行上下文
        context = ExecutionContext(
            task_id=task_id,
            contract=contract,
            prompt_template=prompt_template,
            max_retries=max_retries
        )

        # 执行任务（带自动重试和验证）
        result = self.retry_executor.execute_with_guard(context)

        # 保存结果
        if output_file and result.success:
            self._save_execution_result(result, output_file)

        # 记录审计日志
        self._record_audit_log(task_id, contract, result)

        return result

    def execute_batch(self, contract_files: List[str], output_dir: str,
                     mode: str = "auto", max_concurrent: int = 3) -> Dict[str, Any]:
        """批量执行任务"""
        self.logger.info(f"🚀 开始批量执行 {len(contract_files)} 个任务")

        # 创建执行上下文列表
        contexts = []
        for contract_file in contract_files:
            contract = self._load_contract(contract_file)
            task_id = contract.get("task_id", f"task_{len(contexts)}")

            execution_mode = self._determine_execution_mode(contract, mode)
            prompt_template = self._load_prompt_template(execution_mode)

            context = ExecutionContext(
                task_id=task_id,
                contract=contract,
                prompt_template=prompt_template,
                max_retries=3
            )
            contexts.append(context)

        # 批量执行
        results = self.retry_executor.batch_execute(contexts, max_concurrent)

        # 保存结果
        self._save_batch_results(results, output_dir)

        # 生成批量报告
        report = self.retry_executor.generate_execution_report(results)

        self.logger.info(f"📊 批量执行完成: {report['summary']['successful_tasks']}/{report['summary']['total_tasks']} 成功")

        return report

    def validate_existing_output(self, output_file: str, contract_file: str) -> ValidationResult:
        """验证已存在的输出文件"""
        contract = self._load_contract(contract_file)
        output_content = self._load_output_file(output_file)

        return self.validator.validate_output_strict(output_content, contract)

    def _load_contract(self, contract_file: str) -> Dict[str, Any]:
        """加载执行契约"""
        with open(contract_file, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _load_output_file(self, output_file: str) -> str:
        """加载输出文件"""
        with open(output_file, 'r', encoding='utf-8') as f:
            return f.read()

    def _determine_execution_mode(self, contract: Dict[str, Any], requested_mode: str) -> str:
        """确定执行模式"""
        if requested_mode != "auto":
            return requested_mode

        # 基于契约类型自动确定模式
        task_type = contract.get("type", "")
        title = contract.get("title", "").lower()

        if "设计" in title or "架构" in title or task_type == "architecture":
            return "design"
        elif "审核" in title or "review" in title or task_type == "review":
            return "review"
        else:
            return "development"

    def _load_prompt_template(self, mode: str) -> str:
        """加载prompt模板"""
        mode_config = self.execution_modes.get(mode, self.execution_modes["development"])
        prompt_file = base_dir / mode_config["prompt_file"]

        try:
            with open(prompt_file, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            self.logger.error(f"❌ Prompt模板文件未找到: {prompt_file}")
            raise FileNotFoundError(f"Prompt template not found: {prompt_file}")

    def _save_execution_result(self, result: ExecutionResult, output_file: str):
        """保存执行结果"""
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        result_data = {
            "task_id": result.task_id,
            "success": result.success,
            "final_output": result.final_output,
            "attempts": result.attempts,
            "execution_time_seconds": result.execution_time_seconds,
            "violation_count": result.violation_count,
            "error_message": result.error_message,
            "validation_summary": {
                "final_validation": asdict(result.validation_results[-1]) if result.validation_results else None,
                "total_violations": sum(len(vr.violations) for vr in result.validation_results),
                "confidence_score": result.validation_results[-1].confidence_score if result.validation_results else 0
            },
            "executed_at": datetime.now().isoformat()
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(result_data, f, ensure_ascii=False, indent=2)

        self.logger.info(f"💾 执行结果已保存: {output_file}")

    def _save_batch_results(self, results: List[ExecutionResult], output_dir: str):
        """保存批量执行结果"""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        for result in results:
            result_file = output_path / f"{result.task_id}_result.json"
            self._save_execution_result(result, str(result_file))

        # 保存汇总报告
        report = self.retry_executor.generate_execution_report(results)
        report_file = output_path / "batch_execution_report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2)

    def _record_audit_log(self, task_id: str, contract: Dict[str, Any], result: ExecutionResult):
        """记录审计日志"""
        audit_log_dir = base_dir / "logs" / "audit"
        audit_log_dir.mkdir(parents=True, exist_ok=True)

        audit_entry = {
            "timestamp": datetime.now().isoformat(),
            "task_id": task_id,
            "contract_hash": self.validator._generate_contract_hash(contract),
            "execution_result": {
                "success": result.success,
                "attempts": result.attempts,
                "violation_count": result.violation_count,
                "execution_time": result.execution_time_seconds
            },
            "violations_detected": []
        }

        # 记录所有违规行为
        for i, validation_result in enumerate(result.validation_results):
            for violation in validation_result.violations:
                audit_entry["violations_detected"].append({
                    "attempt": i + 1,
                    "violation": violation,
                    "timestamp": datetime.now().isoformat()
                })

        # 写入审计日志
        audit_file = audit_log_dir / f"audit_{task_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(audit_file, 'w', encoding='utf-8') as f:
            json.dump(audit_entry, f, ensure_ascii=False, indent=2)

        self.logger.info(f"📝 审计日志已记录: {audit_file}")

    def get_violation_statistics(self, days: int = 7) -> Dict[str, Any]:
        """获取违规统计信息"""
        audit_log_dir = base_dir / "logs" / "audit"
        if not audit_log_dir.exists():
            return {"error": "No audit logs found"}

        # 扫描最近的审计日志
        recent_logs = []
        cutoff_date = datetime.now().timestamp() - (days * 24 * 3600)

        for log_file in audit_log_dir.glob("audit_*.json"):
            if log_file.stat().st_mtime > cutoff_date:
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        recent_logs.append(json.load(f))
                except Exception as e:
                    self.logger.warning(f"⚠️ 无法读取审计日志 {log_file}: {e}")

        # 统计违规类型
        violation_stats = {}
        total_tasks = len(recent_tasks) if (total_tasks := set(log["task_id"] for log in recent_logs)) else 0

        for log in recent_logs:
            for violation in log.get("violations_detected", []):
                violation_text = violation["violation"]
                # 提取违规类型
                if "禁止词汇" in violation_text:
                    vtype = "forbidden_keywords"
                elif "缺少字段" in violation_text:
                    vtype = "missing_fields"
                elif "交付物" in violation_text:
                    vtype = "delivery_issues"
                elif "占位符" in violation_text:
                    vtype = "placeholder_content"
                else:
                    vtype = "other"

                violation_stats[vtype] = violation_stats.get(vtype, 0) + 1

        return {
            "period_days": days,
            "total_tasks": total_tasks,
            "total_violations": sum(violation_stats.values()),
            "violation_breakdown": violation_stats,
            "audit_logs_analyzed": len(recent_logs)
        }

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='增强版Claude执行器')
    parser.add_argument('--contract', required=True, help='执行契约文件路径')
    parser.add_argument('--output', help='输出文件路径')
    parser.add_argument('--mode', default='auto',
                       choices=['auto', 'design', 'development', 'review'],
                       help='执行模式')
    parser.add_argument('--max-retries', type=int, default=3, help='最大重试次数')
    parser.add_argument('--batch', action='store_true', help='批量执行模式')
    parser.add_argument('--contracts', nargs='+', help='批量执行的契约文件列表')
    parser.add_argument('--output-dir', help='批量输出目录')
    parser.add_argument('--validate-only', action='store_true', help='仅验证现有输出')
    parser.add_argument('--stats', type=int, help='获取违规统计（指定天数）')

    args = parser.parse_args()

    # 设置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # 创建执行器
    executor = EnhancedClaudeExecutor()

    try:
        if args.stats:
            # 显示统计信息
            stats = executor.get_violation_statistics(args.stats)
            print(json.dumps(stats, ensure_ascii=False, indent=2))

        elif args.validate_only:
            # 验证模式
            if not args.output:
                print("❌ 验证模式需要指定输出文件")
                sys.exit(1)

            result = executor.validate_existing_output(args.output, args.contract)
            print(f"验证结果: {'✅ 通过' if result.is_valid else '❌ 失败'}")
            if result.violations:
                print("违规项:")
                for violation in result.violations:
                    print(f"  - {violation}")

        elif args.batch:
            # 批量执行模式
            if not args.contracts or not args.output_dir:
                print("❌ 批量模式需要指定 --contracts 和 --output-dir")
                sys.exit(1)

            report = executor.execute_batch(args.contracts, args.output_dir, args.mode)
            print(f"批量执行完成: {report['summary']['successful_tasks']}/{report['summary']['total_tasks']} 成功")

        else:
            # 单任务执行模式
            result = executor.execute_task(
                args.contract, args.output, args.mode, args.max_retries
            )

            if result.success:
                print(f"✅ 任务执行成功")
                print(f"   尝试次数: {result.attempts}")
                print(f"   执行时间: {result.execution_time_seconds:.2f}秒")
                print(f"   违规次数: {result.violation_count}")
            else:
                print(f"❌ 任务执行失败")
                print(f"   错误信息: {result.error_message}")
                print(f"   总尝试次数: {result.attempts}")
                sys.exit(1)

    except Exception as e:
        print(f"💥 执行异常: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()