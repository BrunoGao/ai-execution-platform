#!/usr/bin/env python3
"""
Process Gatekeeper验证器
实现三层验证体系：预执行检查、实时监控、执行后验证
"""

import json
import os
import sys
import re
import time
import subprocess
import asyncio
import logging
import argparse
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from enum import Enum
from dataclasses import dataclass

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ViolationSeverity(Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"

@dataclass
class Violation:
    type: str
    severity: ViolationSeverity
    message: str
    file_path: Optional[str] = None
    line_number: Optional[int] = None
    pattern: Optional[str] = None
    suggestion: Optional[str] = None

@dataclass
class ValidationResult:
    valid: bool
    violations: List[Violation]
    message: str = ""
    details: Dict[str, Any] = None

class ProcessGatekeeper:
    """流程守卫器"""

    def __init__(self, config_path: Optional[str] = None):
        self.config = self._load_config(config_path)
        self.violations = []
        self.execution_start_time = None

    def _load_config(self, config_path: Optional[str]) -> Dict[str, Any]:
        """加载配置"""
        default_config = {
            "strict_mode": True,
            "max_violations": {
                "critical": 0,
                "high": 0,
                "medium": 5,
                "low": 10
            },
            "quality_gates": {
                "enabled": True,
                "timeout": 300
            },
            "security_rules": {
                "forbidden_patterns": [
                    r"password\s*=\s*[\"'][^\"']+[\"']",
                    r"api_key\s*=\s*[\"'][^\"']+[\"']",
                    r"secret\s*=\s*[\"'][^\"']+[\"']",
                    r"token\s*=\s*[\"'][^\"']+[\"']"
                ],
                "forbidden_actions": [
                    "eval(",
                    "exec(",
                    "subprocess.call",
                    "os.system"
                ]
            }
        }

        if config_path and os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                user_config = json.load(f)
                # 合并配置
                default_config.update(user_config)

        return default_config

    async def validate_execution(self, contract_path: str, execution_result_path: Optional[str] = None) -> ValidationResult:
        """完整执行验证流程"""
        logger.info("开始Process Gatekeeper验证流程")

        self.execution_start_time = datetime.now()
        self.violations = []

        try:
            # 第一层：预执行检查
            pre_check_result = await self._pre_execution_validation(contract_path)
            if not pre_check_result.valid:
                return pre_check_result

            # 第二层：实时监控（如果有执行结果）
            if execution_result_path:
                monitor_result = await self._real_time_monitoring(execution_result_path)
                if not monitor_result.valid:
                    return monitor_result

            # 第三层：执行后验证
            post_check_result = await self._post_execution_validation(contract_path, execution_result_path)

            # 汇总结果
            return self._generate_final_result(post_check_result)

        except Exception as e:
            logger.error(f"验证流程失败: {str(e)}")
            return ValidationResult(
                valid=False,
                violations=[Violation(
                    type="system_error",
                    severity=ViolationSeverity.CRITICAL,
                    message=f"验证流程失败: {str(e)}"
                )],
                message="系统错误"
            )

    async def _pre_execution_validation(self, contract_path: str) -> ValidationResult:
        """预执行验证"""
        logger.info("开始预执行验证")

        violations = []

        # 1. 契约完整性验证
        contract_violations = self._validate_contract_integrity(contract_path)
        violations.extend(contract_violations)

        # 2. 权限和资源验证
        if os.path.exists(contract_path):
            with open(contract_path, 'r', encoding='utf-8') as f:
                contract = json.load(f)

            permission_violations = self._validate_permissions_and_resources(contract)
            violations.extend(permission_violations)

        # 3. 检查违规数量限制
        if not self._check_violation_limits(violations):
            return ValidationResult(
                valid=False,
                violations=violations,
                message="预检查违规数量超过限制"
            )

        return ValidationResult(
            valid=len([v for v in violations if v.severity in [ViolationSeverity.CRITICAL, ViolationSeverity.HIGH]]) == 0,
            violations=violations,
            message="预执行验证完成"
        )

    def _validate_contract_integrity(self, contract_path: str) -> List[Violation]:
        """验证契约完整性"""
        violations = []

        # 检查文件是否存在
        if not os.path.exists(contract_path):
            violations.append(Violation(
                type="contract_not_found",
                severity=ViolationSeverity.CRITICAL,
                message=f"契约文件不存在: {contract_path}"
            ))
            return violations

        try:
            with open(contract_path, 'r', encoding='utf-8') as f:
                contract = json.load(f)

            # 检查必需字段
            required_fields = [
                "execution_id", "phase", "mode", "requirement_id",
                "process_standard", "quality_gates", "deliverables",
                "constraints", "verification"
            ]

            missing_fields = [field for field in required_fields if field not in contract]
            if missing_fields:
                violations.append(Violation(
                    type="missing_required_fields",
                    severity=ViolationSeverity.HIGH,
                    message=f"契约缺少必需字段: {missing_fields}",
                    suggestion="补充所有必需字段"
                ))

            # 检查格式规范
            execution_id = contract.get("execution_id", "")
            if not re.match(r"^EXE-\d{4}-\d{4}$", execution_id):
                violations.append(Violation(
                    type="invalid_execution_id",
                    severity=ViolationSeverity.MEDIUM,
                    message=f"执行ID格式错误: {execution_id}",
                    suggestion="使用格式 EXE-YYYY-NNNN"
                ))

            # 检查阶段和模式兼容性
            phase = contract.get("phase", "")
            mode = contract.get("mode", "")
            if not self._is_phase_mode_compatible(phase, mode):
                violations.append(Violation(
                    type="phase_mode_mismatch",
                    severity=ViolationSeverity.HIGH,
                    message=f"阶段 {phase} 与模式 {mode} 不兼容"
                ))

            # 检查交付物
            deliverables = contract.get("deliverables", [])
            if not deliverables:
                violations.append(Violation(
                    type="no_deliverables",
                    severity=ViolationSeverity.HIGH,
                    message="必须至少定义一个交付物"
                ))

        except json.JSONDecodeError as e:
            violations.append(Violation(
                type="invalid_json",
                severity=ViolationSeverity.CRITICAL,
                message=f"契约JSON格式错误: {str(e)}"
            ))

        return violations

    def _is_phase_mode_compatible(self, phase: str, mode: str) -> bool:
        """检查阶段和模式兼容性"""
        compatibility = {
            "requirement": ["design"],
            "design": ["design"],
            "development": ["development"],
            "testing": ["review"],
            "review": ["review", "optimization"]
        }
        return mode in compatibility.get(phase, [])

    def _validate_permissions_and_resources(self, contract: Dict[str, Any]) -> List[Violation]:
        """验证权限和资源"""
        violations = []

        # 检查相关文档是否存在
        context = contract.get("context", {})
        related_docs = context.get("related_docs", [])

        for doc_path in related_docs:
            if not os.path.exists(doc_path):
                violations.append(Violation(
                    type="document_not_found",
                    severity=ViolationSeverity.MEDIUM,
                    message=f"相关文档不存在: {doc_path}",
                    file_path=doc_path
                ))

        # 检查质量门禁工具可用性
        quality_gates = contract.get("quality_gates", {})
        required_gates = quality_gates.get("required_gates", [])

        for gate in required_gates:
            if not self._is_quality_gate_available(gate):
                violations.append(Violation(
                    type="quality_gate_unavailable",
                    severity=ViolationSeverity.MEDIUM,
                    message=f"质量门禁工具不可用: {gate}"
                ))

        return violations

    def _is_quality_gate_available(self, gate: str) -> bool:
        """检查质量门禁工具是否可用"""
        gate_tools = {
            "lint": ["eslint", "pylint"],
            "typecheck": ["tsc", "mypy"],
            "unit_test": ["pytest", "vitest"],
            "security_scan": ["bandit", "trivy"],
            "schema_validation": []  # 内置功能
        }

        tools = gate_tools.get(gate, [])
        if not tools:
            return True  # 内置功能或无需工具

        return any(self._is_tool_available(tool) for tool in tools)

    def _is_tool_available(self, tool: str) -> bool:
        """检查工具是否可用"""
        try:
            result = subprocess.run([tool, "--version"],
                                  capture_output=True,
                                  timeout=5)
            return result.returncode == 0
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return False

    def _check_violation_limits(self, violations: List[Violation]) -> bool:
        """检查违规数量限制"""
        max_violations = self.config["max_violations"]

        violation_counts = {
            ViolationSeverity.CRITICAL: 0,
            ViolationSeverity.HIGH: 0,
            ViolationSeverity.MEDIUM: 0,
            ViolationSeverity.LOW: 0
        }

        for violation in violations:
            violation_counts[violation.severity] += 1

        for severity, max_count in max_violations.items():
            severity_enum = ViolationSeverity(severity)
            if violation_counts[severity_enum] > max_count:
                logger.warning(f"{severity}级别违规数量超过限制: {violation_counts[severity_enum]} > {max_count}")
                return False

        return True

    async def _real_time_monitoring(self, execution_result_path: str) -> ValidationResult:
        """实时监控（基于执行结果）"""
        logger.info("开始实时监控验证")

        violations = []

        try:
            with open(execution_result_path, 'r', encoding='utf-8') as f:
                result = json.load(f)

            # 检查交付物文件
            deliverables = result.get("deliverables", [])
            for deliverable in deliverables:
                file_path = deliverable.get("path", "")
                if os.path.exists(file_path):
                    file_violations = self._scan_file_violations(file_path)
                    violations.extend(file_violations)

            # 检查执行状态
            status = result.get("status", "")
            if status == "failed":
                violations.append(Violation(
                    type="execution_failed",
                    severity=ViolationSeverity.CRITICAL,
                    message=f"执行失败: {result.get('error', '未知错误')}"
                ))

        except Exception as e:
            violations.append(Violation(
                type="monitoring_error",
                severity=ViolationSeverity.MEDIUM,
                message=f"监控过程出错: {str(e)}"
            ))

        return ValidationResult(
            valid=len([v for v in violations if v.severity == ViolationSeverity.CRITICAL]) == 0,
            violations=violations,
            message="实时监控完成"
        )

    def _scan_file_violations(self, file_path: str) -> List[Violation]:
        """扫描文件违规"""
        violations = []

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            lines = content.split('\n')

            # 检查禁止模式
            forbidden_patterns = self.config["security_rules"]["forbidden_patterns"]
            for pattern in forbidden_patterns:
                for line_num, line in enumerate(lines, 1):
                    if re.search(pattern, line, re.IGNORECASE):
                        violations.append(Violation(
                            type="forbidden_pattern",
                            severity=ViolationSeverity.HIGH,
                            message=f"发现禁止模式: {pattern}",
                            file_path=file_path,
                            line_number=line_num,
                            pattern=pattern,
                            suggestion="移除或重构敏感信息"
                        ))

            # 检查禁止操作
            forbidden_actions = self.config["security_rules"]["forbidden_actions"]
            for action in forbidden_actions:
                for line_num, line in enumerate(lines, 1):
                    if action in line:
                        violations.append(Violation(
                            type="forbidden_action",
                            severity=ViolationSeverity.MEDIUM,
                            message=f"发现禁止操作: {action}",
                            file_path=file_path,
                            line_number=line_num,
                            pattern=action,
                            suggestion="使用更安全的替代方案"
                        ))

        except Exception as e:
            violations.append(Violation(
                type="file_scan_error",
                severity=ViolationSeverity.LOW,
                message=f"扫描文件失败 {file_path}: {str(e)}",
                file_path=file_path
            ))

        return violations

    async def _post_execution_validation(self, contract_path: str, execution_result_path: Optional[str]) -> ValidationResult:
        """执行后验证"""
        logger.info("开始执行后验证")

        violations = []

        # 加载契约
        with open(contract_path, 'r', encoding='utf-8') as f:
            contract = json.load(f)

        # 执行质量门禁检查
        if self.config["quality_gates"]["enabled"]:
            quality_violations = await self._run_quality_gates(contract)
            violations.extend(quality_violations)

        # 验证交付物完整性
        if execution_result_path:
            completeness_violations = await self._validate_deliverable_completeness(contract, execution_result_path)
            violations.extend(completeness_violations)

        return ValidationResult(
            valid=len([v for v in violations if v.severity in [ViolationSeverity.CRITICAL, ViolationSeverity.HIGH]]) == 0,
            violations=violations,
            message="执行后验证完成"
        )

    async def _run_quality_gates(self, contract: Dict[str, Any]) -> List[Violation]:
        """运行质量门禁"""
        violations = []

        quality_gates = contract.get("quality_gates", {})
        required_gates = quality_gates.get("required_gates", [])

        for gate in required_gates:
            try:
                if gate == "lint":
                    gate_violations = await self._run_lint_check()
                elif gate == "typecheck":
                    gate_violations = await self._run_typecheck()
                elif gate == "unit_test":
                    gate_violations = await self._run_unit_test()
                elif gate == "security_scan":
                    gate_violations = await self._run_security_scan()
                elif gate == "schema_validation":
                    gate_violations = await self._run_schema_validation()
                else:
                    gate_violations = []

                violations.extend(gate_violations)

            except Exception as e:
                violations.append(Violation(
                    type="quality_gate_error",
                    severity=ViolationSeverity.MEDIUM,
                    message=f"质量门禁 {gate} 执行失败: {str(e)}"
                ))

        return violations

    async def _run_lint_check(self) -> List[Violation]:
        """运行代码规范检查"""
        violations = []

        # 检测项目类型并运行相应的linter
        if os.path.exists("package.json"):
            violations.extend(await self._run_eslint())
        elif os.path.exists("pyproject.toml") or os.path.exists("setup.py"):
            violations.extend(await self._run_pylint())

        return violations

    async def _run_eslint(self) -> List[Violation]:
        """运行ESLint检查"""
        violations = []

        try:
            result = subprocess.run(
                ["npx", "eslint", ".", "--format", "json"],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode != 0:
                try:
                    eslint_results = json.loads(result.stdout)
                    for file_result in eslint_results:
                        for message in file_result.get("messages", []):
                            severity = "high" if message.get("severity") == 2 else "medium"
                            violations.append(Violation(
                                type="lint_violation",
                                severity=ViolationSeverity(severity),
                                message=f"ESLint: {message.get('message')}",
                                file_path=file_result.get("filePath"),
                                line_number=message.get("line"),
                                suggestion=message.get("ruleId")
                            ))
                except json.JSONDecodeError:
                    violations.append(Violation(
                        type="lint_error",
                        severity=ViolationSeverity.MEDIUM,
                        message=f"ESLint执行失败: {result.stderr}"
                    ))

        except subprocess.TimeoutExpired:
            violations.append(Violation(
                type="lint_timeout",
                severity=ViolationSeverity.LOW,
                message="ESLint检查超时"
            ))

        return violations

    async def _run_pylint(self) -> List[Violation]:
        """运行Pylint检查"""
        violations = []

        try:
            result = subprocess.run(
                ["pylint", ".", "--output-format", "json"],
                capture_output=True,
                text=True,
                timeout=60
            )

            if result.returncode != 0 and result.stdout:
                try:
                    pylint_results = json.loads(result.stdout)
                    for message in pylint_results:
                        severity_map = {
                            "error": "high",
                            "warning": "medium",
                            "convention": "low",
                            "refactor": "low"
                        }
                        severity = severity_map.get(message.get("type"), "medium")

                        violations.append(Violation(
                            type="lint_violation",
                            severity=ViolationSeverity(severity),
                            message=f"Pylint: {message.get('message')}",
                            file_path=message.get("path"),
                            line_number=message.get("line"),
                            suggestion=message.get("message-id")
                        ))
                except json.JSONDecodeError:
                    violations.append(Violation(
                        type="lint_error",
                        severity=ViolationSeverity.MEDIUM,
                        message=f"Pylint执行失败: {result.stderr}"
                    ))

        except subprocess.TimeoutExpired:
            violations.append(Violation(
                type="lint_timeout",
                severity=ViolationSeverity.LOW,
                message="Pylint检查超时"
            ))

        return violations

    async def _run_typecheck(self) -> List[Violation]:
        """运行类型检查"""
        violations = []

        # TypeScript类型检查
        if os.path.exists("tsconfig.json"):
            try:
                result = subprocess.run(
                    ["npx", "tsc", "--noEmit"],
                    capture_output=True,
                    text=True,
                    timeout=60
                )

                if result.returncode != 0:
                    for line in result.stderr.split('\n'):
                        if line.strip() and '(' in line:
                            violations.append(Violation(
                                type="type_error",
                                severity=ViolationSeverity.MEDIUM,
                                message=f"TypeScript: {line.strip()}"
                            ))

            except subprocess.TimeoutExpired:
                violations.append(Violation(
                    type="typecheck_timeout",
                    severity=ViolationSeverity.LOW,
                    message="TypeScript类型检查超时"
                ))

        # Python类型检查
        elif os.path.exists("pyproject.toml"):
            try:
                result = subprocess.run(
                    ["mypy", ".", "--show-error-codes"],
                    capture_output=True,
                    text=True,
                    timeout=60
                )

                if result.returncode != 0:
                    for line in result.stdout.split('\n'):
                        if line.strip() and ':' in line:
                            violations.append(Violation(
                                type="type_error",
                                severity=ViolationSeverity.MEDIUM,
                                message=f"MyPy: {line.strip()}"
                            ))

            except subprocess.TimeoutExpired:
                violations.append(Violation(
                    type="typecheck_timeout",
                    severity=ViolationSeverity.LOW,
                    message="MyPy类型检查超时"
                ))

        return violations

    async def _run_unit_test(self) -> List[Violation]:
        """运行单元测试"""
        violations = []

        # Python测试
        if os.path.exists("pytest.ini") or os.path.exists("pyproject.toml"):
            try:
                result = subprocess.run(
                    ["pytest", "--cov=.", "--cov-report=json", "--cov-report=term-missing"],
                    capture_output=True,
                    text=True,
                    timeout=300
                )

                if result.returncode != 0:
                    violations.append(Violation(
                        type="test_failure",
                        severity=ViolationSeverity.HIGH,
                        message=f"测试失败: {result.stderr}"
                    ))

                # 检查覆盖率
                coverage_file = "coverage.json"
                if os.path.exists(coverage_file):
                    with open(coverage_file, 'r') as f:
                        coverage_data = json.load(f)

                    total_coverage = coverage_data.get("totals", {}).get("percent_covered", 0)
                    if total_coverage < 80:
                        violations.append(Violation(
                            type="low_coverage",
                            severity=ViolationSeverity.MEDIUM,
                            message=f"测试覆盖率过低: {total_coverage:.1f}% (要求: ≥80%)",
                            suggestion="增加测试用例以提高覆盖率"
                        ))

            except subprocess.TimeoutExpired:
                violations.append(Violation(
                    type="test_timeout",
                    severity=ViolationSeverity.MEDIUM,
                    message="单元测试执行超时"
                ))

        return violations

    async def _run_security_scan(self) -> List[Violation]:
        """运行安全扫描"""
        violations = []

        # Python安全扫描
        if os.path.exists("pyproject.toml") or any(f.endswith('.py') for f in os.listdir('.')):
            try:
                result = subprocess.run(
                    ["bandit", "-r", ".", "-f", "json"],
                    capture_output=True,
                    text=True,
                    timeout=120
                )

                if result.stdout:
                    try:
                        bandit_results = json.loads(result.stdout)
                        for issue in bandit_results.get("results", []):
                            severity_map = {
                                "high": "high",
                                "medium": "medium",
                                "low": "low"
                            }
                            severity = severity_map.get(issue.get("issue_severity"), "medium")

                            violations.append(Violation(
                                type="security_violation",
                                severity=ViolationSeverity(severity),
                                message=f"Bandit: {issue.get('issue_text')}",
                                file_path=issue.get("filename"),
                                line_number=issue.get("line_number"),
                                suggestion=issue.get("issue_cwe", {}).get("link")
                            ))
                    except json.JSONDecodeError:
                        pass

            except subprocess.TimeoutExpired:
                violations.append(Violation(
                    type="security_scan_timeout",
                    severity=ViolationSeverity.LOW,
                    message="安全扫描超时"
                ))

        return violations

    async def _run_schema_validation(self) -> List[Violation]:
        """运行Schema验证"""
        violations = []

        # 验证执行契约Schema
        contract_files = list(Path("contracts").glob("*.json")) if os.path.exists("contracts") else []

        for contract_file in contract_files:
            try:
                with open(contract_file, 'r') as f:
                    contract = json.load(f)

                # 加载Schema
                schema_path = Path("docs/process/schemas/execution-contract-schema.json")
                if schema_path.exists():
                    with open(schema_path, 'r') as f:
                        schema = json.load(f)

                    # 简单的Schema验证（实际项目中应使用jsonschema库）
                    required_fields = schema.get("required", [])
                    for field in required_fields:
                        if field not in contract:
                            violations.append(Violation(
                                type="schema_violation",
                                severity=ViolationSeverity.MEDIUM,
                                message=f"契约 {contract_file.name} 缺少必需字段: {field}",
                                file_path=str(contract_file)
                            ))

            except Exception as e:
                violations.append(Violation(
                    type="schema_validation_error",
                    severity=ViolationSeverity.LOW,
                    message=f"Schema验证失败 {contract_file.name}: {str(e)}"
                ))

        return violations

    async def _validate_deliverable_completeness(self, contract: Dict[str, Any], execution_result_path: str) -> List[Violation]:
        """验证交付物完整性"""
        violations = []

        try:
            with open(execution_result_path, 'r', encoding='utf-8') as f:
                result = json.load(f)

            expected_deliverables = {d["path"]: d for d in contract.get("deliverables", [])}
            actual_deliverables = result.get("deliverables", [])

            actual_paths = {d.get("path") for d in actual_deliverables}

            # 检查缺失的交付物
            missing_deliverables = set(expected_deliverables.keys()) - actual_paths
            for missing in missing_deliverables:
                violations.append(Violation(
                    type="missing_deliverable",
                    severity=ViolationSeverity.HIGH,
                    message=f"缺少交付物: {missing}",
                    suggestion="确保生成所有必需的交付物"
                ))

            # 检查文件是否实际存在
            for deliverable in actual_deliverables:
                file_path = deliverable.get("path", "")
                if not os.path.exists(file_path):
                    violations.append(Violation(
                        type="deliverable_file_not_found",
                        severity=ViolationSeverity.MEDIUM,
                        message=f"交付物文件不存在: {file_path}",
                        file_path=file_path
                    ))

        except Exception as e:
            violations.append(Violation(
                type="deliverable_validation_error",
                severity=ViolationSeverity.MEDIUM,
                message=f"交付物验证失败: {str(e)}"
            ))

        return violations

    def _generate_final_result(self, post_check_result: ValidationResult) -> ValidationResult:
        """生成最终验证结果"""
        all_violations = self.violations + post_check_result.violations

        # 统计违规
        violation_counts = {}
        for severity in ViolationSeverity:
            violation_counts[severity.value] = len([v for v in all_violations if v.severity == severity])

        # 生成消息
        total_violations = len(all_violations)
        critical_violations = violation_counts["critical"]
        high_violations = violation_counts["high"]

        if critical_violations > 0:
            message = f"验证失败: 发现 {critical_violations} 个严重违规"
        elif high_violations > 0:
            message = f"验证通过但有警告: 发现 {high_violations} 个高风险违规"
        elif total_violations > 0:
            message = f"验证通过: 发现 {total_violations} 个低风险违规"
        else:
            message = "验证完全通过: 未发现违规"

        return ValidationResult(
            valid=critical_violations == 0 and high_violations == 0,
            violations=all_violations,
            message=message,
            details={
                "violation_counts": violation_counts,
                "execution_time": (datetime.now() - self.execution_start_time).total_seconds() if self.execution_start_time else None,
                "strict_mode": self.config["strict_mode"]
            }
        )

async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Process Gatekeeper验证器")
    parser.add_argument("--contract", required=True, help="执行契约文件路径")
    parser.add_argument("--result", help="执行结果文件路径")
    parser.add_argument("--config", help="配置文件路径")
    parser.add_argument("--output", help="验证报告输出路径")

    args = parser.parse_args()

    try:
        # 创建守卫器
        gatekeeper = ProcessGatekeeper(args.config)

        # 执行验证
        print(f"🛡️ 开始Process Gatekeeper验证")
        print(f"   契约文件: {args.contract}")
        if args.result:
            print(f"   结果文件: {args.result}")

        result = await gatekeeper.validate_execution(args.contract, args.result)

        # 保存结果
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump({
                    "valid": result.valid,
                    "message": result.message,
                    "violations": [
                        {
                            "type": v.type,
                            "severity": v.severity.value,
                            "message": v.message,
                            "file_path": v.file_path,
                            "line_number": v.line_number,
                            "suggestion": v.suggestion
                        }
                        for v in result.violations
                    ],
                    "details": result.details
                }, f, indent=2, ensure_ascii=False, default=str)

            print(f"✅ 验证报告已保存到: {args.output}")

        # 显示摘要
        print(f"\n📊 验证摘要:")
        print(f"   结果: {'✅ 通过' if result.valid else '❌ 失败'}")
        print(f"   消息: {result.message}")

        if result.violations:
            print(f"\n⚠️  发现的违规 ({len(result.violations)}个):")
            for violation in result.violations:
                icon = {"critical": "🚨", "high": "⚠️", "medium": "⚡", "low": "ℹ️"}.get(violation.severity.value, "•")
                location = f" ({violation.file_path}:{violation.line_number})" if violation.file_path else ""
                print(f"   {icon} [{violation.severity.value.upper()}] {violation.message}{location}")

        # 设置退出码
        if not result.valid:
            sys.exit(1)

    except Exception as e:
        print(f"❌ 验证失败: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())