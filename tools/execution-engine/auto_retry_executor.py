#!/usr/bin/env python3
"""
自动重试执行器 - 防偷简化闭环执行引擎
自动检测Claude违规输出并强制重试，确保严格执行契约
"""

import json
import time
import logging
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime

from .validator import ClaudeOutputValidator, ValidationResult

@dataclass
class ExecutionContext:
    task_id: str
    contract: Dict[str, Any]
    prompt_template: str
    max_retries: int = 3
    timeout_seconds: int = 300
    retry_delay: float = 2.0

@dataclass
class ExecutionResult:
    task_id: str
    success: bool
    final_output: str
    attempts: int
    validation_results: List[ValidationResult]
    execution_time_seconds: float
    error_message: Optional[str] = None
    violation_count: int = 0

class AutoRetryExecutor:
    """自动重试执行器"""

    def __init__(self, claude_client: Optional[Callable] = None):
        self.validator = ClaudeOutputValidator()
        self.claude_client = claude_client
        self.logger = logging.getLogger(__name__)

        # 违规重试策略配置
        self.retry_strategies = {
            "forbidden_keywords": {
                "retry": True,
                "penalty_message": "检测到禁止使用的简化词汇。请严格按照契约执行，不要使用任何总结性、示例性词汇。"
            },
            "missing_fields": {
                "retry": True,
                "penalty_message": "输出JSON缺少必需字段。请确保包含所有必需字段：files、self_check、execution_summary。"
            },
            "empty_deliverables": {
                "retry": True,
                "penalty_message": "未生成契约要求的交付物或内容为空。必须生成完整的、可运行的代码文件。"
            },
            "placeholder_content": {
                "retry": True,
                "penalty_message": "检测到占位符或TODO内容。必须提供完整的实现，不要使用模板或占位符。"
            },
            "json_format_error": {
                "retry": True,
                "penalty_message": "输出不是有效的JSON格式。不要生成说明文档，必须输出结构化JSON。"
            },
            "contract_violation": {
                "retry": False,
                "penalty_message": "严重违反契约要求。任务将标记为失败。"
            }
        }

    def execute_with_guard(self, context: ExecutionContext) -> ExecutionResult:
        """
        带守卫的执行，自动检测和重试违规输出

        Args:
            context: 执行上下文

        Returns:
            ExecutionResult: 执行结果
        """
        start_time = time.time()
        attempts = 0
        validation_results = []
        violation_count = 0
        last_error = None

        self.logger.info(f"🚀 开始执行任务: {context.task_id}")

        # 加载Guard Header
        guard_prompt = self._load_guard_header()

        for attempt in range(context.max_retries + 1):
            attempts = attempt + 1
            self.logger.info(f"📍 尝试第 {attempts} 次执行...")

            try:
                # 构建完整的prompt
                full_prompt = self._build_full_prompt(
                    guard_prompt, context.prompt_template, context,
                    last_error if attempt > 0 else None
                )

                # 调用Claude
                raw_output = self._call_claude_with_timeout(
                    full_prompt, context.timeout_seconds
                )

                if not raw_output:
                    last_error = "Claude返回空输出"
                    continue

                # 验证输出
                validation_result = self.validator.validate_output_strict(
                    raw_output, context.contract
                )
                validation_results.append(validation_result)

                if validation_result.is_valid:
                    # 验证通过
                    execution_time = time.time() - start_time
                    self.logger.info(f"✅ 任务 {context.task_id} 执行成功，尝试次数: {attempts}")

                    return ExecutionResult(
                        task_id=context.task_id,
                        success=True,
                        final_output=raw_output,
                        attempts=attempts,
                        validation_results=validation_results,
                        execution_time_seconds=execution_time,
                        violation_count=violation_count
                    )
                else:
                    # 验证失败，分析原因并决定是否重试
                    violation_count += len(validation_result.violations)
                    retry_decision = self._analyze_violations(validation_result.violations)

                    if retry_decision["should_retry"]:
                        self.logger.warning(
                            f"⚠️ 第 {attempts} 次执行出现违规，准备重试: {retry_decision['reason']}"
                        )
                        last_error = retry_decision["penalty_message"]
                        time.sleep(context.retry_delay * attempt)  # 指数退避
                    else:
                        # 严重违规，不重试
                        self.logger.error(f"❌ 严重违规，不再重试: {retry_decision['reason']}")
                        last_error = retry_decision["penalty_message"]
                        break

            except Exception as e:
                self.logger.error(f"💥 第 {attempts} 次执行异常: {str(e)}")
                last_error = str(e)
                if attempt < context.max_retries:
                    time.sleep(context.retry_delay * attempt)

        # 所有重试都失败了
        execution_time = time.time() - start_time
        self.logger.error(f"❌ 任务 {context.task_id} 执行失败，总尝试次数: {attempts}")

        return ExecutionResult(
            task_id=context.task_id,
            success=False,
            final_output="",
            attempts=attempts,
            validation_results=validation_results,
            execution_time_seconds=execution_time,
            error_message=last_error,
            violation_count=violation_count
        )

    def _load_guard_header(self) -> str:
        """加载Guard Header"""
        try:
            with open('prompts/guard-header.md', 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            self.logger.warning("⚠️ Guard Header文件未找到，使用默认守卫")
            return self._get_default_guard()

    def _get_default_guard(self) -> str:
        """获取默认守卫内容"""
        return """
# [Guard Header] Execution Contract Enforcement

你现在处于 Execution Contract Mode。必须严格按照契约执行任务，生成结构化JSON，不得简化、总结或解释。任何违规行为将被记录并导致任务失败。

## 严禁行为：
- 禁止使用"示例"、"假设"、"总结"等词汇
- 禁止生成说明文档或README
- 必须生成完整的、可运行的代码
- 遇到问题必须在self_check.notes中诚实报告

现在开始执行任务。
        """

    def _build_full_prompt(self, guard_prompt: str, template: str,
                          context: ExecutionContext, previous_error: Optional[str]) -> str:
        """构建完整的执行prompt"""
        prompt_parts = [
            guard_prompt,
            "",
            "## 📋 任务契约",
            f"```json",
            json.dumps(context.contract, ensure_ascii=False, indent=2),
            f"```",
            ""
        ]

        if previous_error:
            prompt_parts.extend([
                "## ⚠️ 上次执行问题",
                f"你的上次输出存在问题：{previous_error}",
                "请严格按照契约重新执行，避免同样的问题。",
                ""
            ])

        prompt_parts.extend([
            "## 🎯 执行要求",
            template,
            "",
            "现在请严格按照上述要求执行任务，只输出JSON格式的结果。"
        ])

        return "\n".join(prompt_parts)

    def _call_claude_with_timeout(self, prompt: str, timeout: int) -> str:
        """调用Claude API，带超时控制"""
        if self.claude_client:
            # 使用提供的Claude客户端
            return self.claude_client(prompt, timeout=timeout)
        else:
            # 模拟调用（实际使用时需要替换为真实的Claude API调用）
            self.logger.warning("⚠️ 使用模拟Claude客户端，实际使用时需要配置真实的API客户端")
            return self._mock_claude_response(prompt)

    def _mock_claude_response(self, prompt: str) -> str:
        """模拟Claude响应（仅用于测试）"""
        # 这是一个模拟响应，实际使用时会调用真实的Claude API
        return json.dumps({
            "execution_summary": {
                "task_id": "mock_task",
                "status": "completed",
                "approach": "模拟实现",
                "key_implementations": ["模拟要点"],
                "duration_minutes": 10,
                "technologies_used": ["Python"]
            },
            "files": [
                {
                    "path": "mock_file.py",
                    "content": "# 模拟代码实现\nprint('Hello World')",
                    "type": "code",
                    "language": "python"
                }
            ],
            "self_check": {
                "lint_ok": True,
                "typecheck_ok": True,
                "tests_coverage": 80,
                "security_scan_passed": True,
                "performance_optimized": True,
                "notes": "模拟自检通过"
            },
            "quality_metrics": {
                "code_quality_score": 85,
                "maintainability_index": 80,
                "lines_of_code": 10
            }
        }, ensure_ascii=False)

    def _analyze_violations(self, violations: List[str]) -> Dict[str, Any]:
        """分析违规行为，决定是否重试"""
        if not violations:
            return {"should_retry": False, "reason": "无违规"}

        # 分类违规
        violation_types = {
            "forbidden_keywords": [],
            "missing_fields": [],
            "empty_deliverables": [],
            "placeholder_content": [],
            "json_format_error": [],
            "contract_violation": []
        }

        for violation in violations:
            for vtype in violation_types.keys():
                if any(keyword in violation.lower() for keyword in vtype.split('_')):
                    violation_types[vtype].append(violation)
                    break

        # 决定重试策略
        for vtype, vlist in violation_types.items():
            if vlist:
                strategy = self.retry_strategies.get(vtype, {"retry": False, "penalty_message": "未知违规类型"})
                if strategy["retry"]:
                    return {
                        "should_retry": True,
                        "reason": f"{vtype}: {'; '.join(vlist)}",
                        "penalty_message": strategy["penalty_message"]
                    }

        # 如果所有违规都是不可重试的
        return {
            "should_retry": False,
            "reason": f"严重违规: {'; '.join(violations)}",
            "penalty_message": "严重违反契约要求，任务失败"
        }

    def batch_execute(self, contexts: List[ExecutionContext],
                     max_concurrent: int = 3) -> List[ExecutionResult]:
        """批量执行任务"""
        results = []
        self.logger.info(f"🚀 开始批量执行 {len(contexts)} 个任务，最大并发: {max_concurrent}")

        # 简单的串行执行（可以扩展为并发执行）
        for context in contexts:
            result = self.execute_with_guard(context)
            results.append(result)

        # 统计结果
        successful = sum(1 for r in results if r.success)
        total_violations = sum(r.violation_count for r in results)
        avg_attempts = sum(r.attempts for r in results) / len(results) if results else 0

        self.logger.info(f"📊 批量执行完成: {successful}/{len(contexts)} 成功，"
                        f"总违规 {total_violations} 次，平均尝试 {avg_attempts:.1f} 次")

        return results

    def generate_execution_report(self, results: List[ExecutionResult]) -> Dict[str, Any]:
        """生成执行报告"""
        successful_results = [r for r in results if r.success]
        failed_results = [r for r in results if not r.success]

        return {
            "summary": {
                "total_tasks": len(results),
                "successful_tasks": len(successful_results),
                "failed_tasks": len(failed_results),
                "success_rate": len(successful_results) / len(results) if results else 0,
                "total_violations": sum(r.violation_count for r in results),
                "total_attempts": sum(r.attempts for r in results),
                "avg_attempts": sum(r.attempts for r in results) / len(results) if results else 0,
                "total_execution_time": sum(r.execution_time_seconds for r in results)
            },
            "successful_tasks": [
                {
                    "task_id": r.task_id,
                    "attempts": r.attempts,
                    "execution_time": r.execution_time_seconds,
                    "violation_count": r.violation_count
                }
                for r in successful_results
            ],
            "failed_tasks": [
                {
                    "task_id": r.task_id,
                    "attempts": r.attempts,
                    "error_message": r.error_message,
                    "violation_count": r.violation_count,
                    "final_violations": r.validation_results[-1].violations if r.validation_results else []
                }
                for r in failed_results
            ],
            "quality_metrics": {
                "avg_confidence_score": sum(
                    r.validation_results[-1].confidence_score
                    for r in successful_results if r.validation_results
                ) / len(successful_results) if successful_results else 0,
                "common_violations": self._analyze_common_violations(results)
            },
            "generated_at": datetime.now().isoformat()
        }

    def _analyze_common_violations(self, results: List[ExecutionResult]) -> Dict[str, int]:
        """分析常见违规类型"""
        violation_counts = {}

        for result in results:
            for validation_result in result.validation_results:
                for violation in validation_result.violations:
                    # 提取违规类型
                    if "禁止词汇" in violation:
                        violation_type = "forbidden_keywords"
                    elif "缺少字段" in violation:
                        violation_type = "missing_fields"
                    elif "交付物" in violation:
                        violation_type = "empty_deliverables"
                    elif "占位符" in violation:
                        violation_type = "placeholder_content"
                    elif "JSON" in violation:
                        violation_type = "json_format_error"
                    else:
                        violation_type = "other"

                    violation_counts[violation_type] = violation_counts.get(violation_type, 0) + 1

        return violation_counts

# 便捷函数
def execute_task_with_guard(task_json: Dict[str, Any], prompt_template: str,
                          claude_client: Optional[Callable] = None) -> ExecutionResult:
    """执行单个任务的便捷函数"""
    executor = AutoRetryExecutor(claude_client)
    context = ExecutionContext(
        task_id=task_json.get("task_id", "unknown"),
        contract=task_json,
        prompt_template=prompt_template
    )
    return executor.execute_with_guard(context)

if __name__ == '__main__':
    # 测试用例
    test_contract = {
        "task_id": "TEST-001",
        "title": "测试任务",
        "type": "backend",
        "deliverables": [{"path": "test.py", "type": "code"}]
    }

    test_prompt = """
    请实现一个简单的Python函数，计算斐波那契数列的第n项。
    要求：
    1. 函数名为fibonacci
    2. 参数为n（整数）
    3. 返回斐波那契数
    4. 包含错误处理
    """

    result = execute_task_with_guard(test_contract, test_prompt)
    print(f"执行结果: {result.success}")
    print(f"尝试次数: {result.attempts}")
    print(f"违规次数: {result.violation_count}")