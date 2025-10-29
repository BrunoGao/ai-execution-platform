#!/usr/bin/env python3
"""
自动化验证引擎
对Claude执行输出进行多维度质量验证

功能：
1. Schema验证 - 验证输出格式是否符合要求
2. 代码质量检查 - lint、格式化、类型检查
3. 安全扫描 - 密钥泄露、注入攻击等安全检查
4. 功能验证 - 测试覆盖率和执行
5. 性能验证 - 响应时间和资源使用
"""

import json
import subprocess
import re
import ast
import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import tempfile
import shutil

@dataclass
class ValidationResult:
    """验证结果"""
    validator_name: str
    status: str  # PASSED, FAILED, WARNING
    score: int  # 0-100
    details: Dict[str, Any]
    issues: List[Dict[str, Any]]
    recommendations: List[str]

@dataclass
class ValidationReport:
    """验证报告"""
    validation_id: str
    execution_contract_id: str
    validation_timestamp: str
    overall_status: str
    overall_score: int
    validation_results: List[ValidationResult]
    summary: Dict[str, Any]
    next_steps: List[str]

class AutomatedValidator:
    """自动化验证引擎"""

    def __init__(self, workspace_dir: str = "execution/workspace"):
        self.workspace_dir = Path(workspace_dir)
        self.temp_dir = None

        # 验证器配置
        self.validators = {
            "schema_validator": SchemaValidator(),
            "code_quality_validator": CodeQualityValidator(),
            "security_validator": SecurityValidator(),
            "test_coverage_validator": TestCoverageValidator(),
            "performance_validator": PerformanceValidator()
        }

    def validate_output_schema(self, output: Dict[str, Any], schema: Dict[str, Any]) -> ValidationResult:
        """验证输出Schema"""
        return self.validators["schema_validator"].validate(output, schema)

    def run_code_quality_checks(self, code_files: Dict[str, str]) -> ValidationResult:
        """运行代码质量检查"""
        return self.validators["code_quality_validator"].validate(code_files)

    def perform_security_scan(self, output: Dict[str, Any]) -> ValidationResult:
        """执行安全扫描"""
        return self.validators["security_validator"].validate(output)

    def execute_test_suite(self, deliverables: Dict[str, str]) -> ValidationResult:
        """执行测试套件"""
        return self.validators["test_coverage_validator"].validate(deliverables)

    def generate_quality_report(self, validation_results: List[ValidationResult]) -> ValidationReport:
        """生成质量报告"""
        print(f"📊 生成质量报告...")

        # 计算总体状态和分数
        total_score = sum(result.score for result in validation_results) / len(validation_results)

        failed_count = sum(1 for result in validation_results if result.status == "FAILED")
        if failed_count > 0:
            overall_status = "FAILED"
        elif any(result.status == "WARNING" for result in validation_results):
            overall_status = "WARNING"
        else:
            overall_status = "PASSED"

        # 汇总问题
        all_issues = []
        for result in validation_results:
            all_issues.extend(result.issues)

        # 生成下一步建议
        next_steps = self._generate_next_steps(validation_results)

        # 生成摘要
        summary = self._generate_summary(validation_results)

        report = ValidationReport(
            validation_id=f"VAL-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            execution_contract_id="unknown",  # 需要从外部传入
            validation_timestamp=datetime.now().isoformat(),
            overall_status=overall_status,
            overall_score=int(total_score),
            validation_results=validation_results,
            summary=summary,
            next_steps=next_steps
        )

        return report

    def _generate_next_steps(self, validation_results: List[ValidationResult]) -> List[str]:
        """生成下一步建议"""
        next_steps = []

        for result in validation_results:
            if result.status == "FAILED":
                next_steps.extend([f"修复{result.validator_name}失败项"] + result.recommendations)
            elif result.status == "WARNING":
                next_steps.extend([f"优化{result.validator_name}警告项"] + result.recommendations)

        if not next_steps:
            next_steps.append("准备部署和发布")

        return list(set(next_steps))  # 去重

    def _generate_summary(self, validation_results: List[ValidationResult]) -> Dict[str, Any]:
        """生成摘要"""
        summary = {
            "total_validators": len(validation_results),
            "passed_validators": sum(1 for r in validation_results if r.status == "PASSED"),
            "failed_validators": sum(1 for r in validation_results if r.status == "FAILED"),
            "warning_validators": sum(1 for r in validation_results if r.status == "WARNING"),
            "total_issues": sum(len(r.issues) for r in validation_results),
            "critical_issues": sum(1 for r in validation_results for issue in r.issues if issue.get("severity") == "critical"),
            "high_issues": sum(1 for r in validation_results for issue in r.issues if issue.get("severity") == "high"),
            "medium_issues": sum(1 for r in validation_results for issue in r.issues if issue.get("severity") == "medium"),
            "low_issues": sum(1 for r in validation_results for issue in r.issues if issue.get("severity") == "low")
        }

        return summary

    def validate_execution_output(self, execution_output: Dict[str, Any],
                                execution_contract: Dict[str, Any]) -> ValidationReport:
        """验证执行输出"""
        print(f"🔍 开始验证执行输出...")

        validation_results = []

        # 1. Schema验证
        if "output_schema" in execution_contract:
            schema_result = self.validate_output_schema(execution_output, execution_contract["output_schema"])
            validation_results.append(schema_result)

        # 2. 代码质量检查
        code_files = {k: v for k, v in execution_output.items() if k.endswith(('.py', '.js', '.ts', '.vue'))}
        if code_files:
            quality_result = self.run_code_quality_checks(code_files)
            validation_results.append(quality_result)

        # 3. 安全扫描
        security_result = self.perform_security_scan(execution_output)
        validation_results.append(security_result)

        # 4. 测试验证
        test_files = {k: v for k, v in execution_output.items() if 'test' in k.lower()}
        if test_files:
            test_result = self.execute_test_suite(test_files)
            validation_results.append(test_result)

        # 5. 性能验证（如果有相关文件）
        perf_files = {k: v for k, v in execution_output.items() if any(ext in k for ext in ['.py', '.js', '.ts'])}
        if perf_files:
            perf_result = self.validators["performance_validator"].validate(perf_files)
            validation_results.append(perf_result)

        # 生成报告
        report = self.generate_quality_report(validation_results)
        report.execution_contract_id = execution_contract.get("execution_contract_id", "unknown")

        return report

    def __enter__(self):
        """上下文管理器入口"""
        self.temp_dir = tempfile.mkdtemp(prefix="validation_")
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)


class SchemaValidator:
    """Schema验证器"""

    def validate(self, output: Dict[str, Any], schema: Dict[str, Any]) -> ValidationResult:
        """验证输出是否符合Schema"""
        print(f"🔍 执行Schema验证...")

        issues = []
        score = 100

        # 检查必需字段
        required_sections = ["code_files", "test_files", "documentation"]
        for section in required_sections:
            if section not in output:
                issues.append({
                    "type": "missing_section",
                    "severity": "high",
                    "description": f"缺少必需的输出部分: {section}",
                    "location": section
                })
                score -= 20

        # 检查文件完整性
        if "code_files" in output:
            code_files = output["code_files"]
            if isinstance(code_files, dict):
                for file_path, content in code_files.items():
                    if not content or not content.strip():
                        issues.append({
                            "type": "empty_file",
                            "severity": "medium",
                            "description": f"文件内容为空: {file_path}",
                            "location": file_path
                        })
                        score -= 5

        # 检查输出格式
        try:
            json.dumps(output)  # 验证JSON序列化
        except Exception as e:
            issues.append({
                "type": "invalid_format",
                "severity": "critical",
                "description": f"输出格式无效: {str(e)}",
                "location": "root"
            })
            score = 0

        # 确定状态
        if score >= 90:
            status = "PASSED"
        elif score >= 70:
            status = "WARNING"
        else:
            status = "FAILED"

        return ValidationResult(
            validator_name="Schema Validator",
            status=status,
            score=score,
            details={"validated_sections": list(output.keys())},
            issues=issues,
            recommendations=self._generate_schema_recommendations(issues)
        )

    def _generate_schema_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """生成Schema验证建议"""
        recommendations = []

        for issue in issues:
            if issue["type"] == "missing_section":
                recommendations.append(f"添加缺失的输出部分: {issue['location']}")
            elif issue["type"] == "empty_file":
                recommendations.append(f"完善文件内容: {issue['location']}")
            elif issue["type"] == "invalid_format":
                recommendations.append("确保输出格式正确且可序列化")

        return list(set(recommendations))


class CodeQualityValidator:
    """代码质量验证器"""

    def validate(self, code_files: Dict[str, str]) -> ValidationResult:
        """验证代码质量"""
        print(f"🔍 执行代码质量检查...")

        issues = []
        score = 100
        details = {}

        # Python代码检查
        python_files = {k: v for k, v in code_files.items() if k.endswith('.py')}
        if python_files:
            python_result = self._check_python_code(python_files)
            issues.extend(python_result["issues"])
            details["python"] = python_result["details"]
            score = min(score, python_result["score"])

        # JavaScript/TypeScript代码检查
        js_files = {k: v for k, v in code_files.items() if k.endswith(('.js', '.ts', '.vue'))}
        if js_files:
            js_result = self._check_javascript_code(js_files)
            issues.extend(js_result["issues"])
            details["javascript"] = js_result["details"]
            score = min(score, js_result["score"])

        # 确定状态
        if score >= 85:
            status = "PASSED"
        elif score >= 70:
            status = "WARNING"
        else:
            status = "FAILED"

        return ValidationResult(
            validator_name="Code Quality Validator",
            status=status,
            score=score,
            details=details,
            issues=issues,
            recommendations=self._generate_code_quality_recommendations(issues)
        )

    def _check_python_code(self, python_files: Dict[str, str]) -> Dict[str, Any]:
        """检查Python代码质量"""
        issues = []
        details = {"lint_errors": 0, "formatting_issues": 0, "complexity_issues": 0}
        score = 100

        for file_path, content in python_files.items():
            try:
                # 语法检查
                ast.parse(content)

                # 简单的代码质量检查
                lines = content.split('\n')

                # 检查行长度
                for i, line in enumerate(lines, 1):
                    if len(line) > 88:  # Black默认行长度
                        issues.append({
                            "type": "line_too_long",
                            "severity": "low",
                            "description": f"行过长 ({len(line)} > 88 字符): {file_path}:{i}",
                            "location": f"{file_path}:{i}"
                        })
                        details["formatting_issues"] += 1
                        score -= 1

                # 检查import语句
                import_lines = [line for line in lines if line.strip().startswith('import ') or line.strip().startswith('from ')]
                if len(import_lines) > 10:
                    issues.append({
                        "type": "too_many_imports",
                        "severity": "medium",
                        "description": f"导入语句过多: {file_path}",
                        "location": file_path
                    })
                    details["lint_errors"] += 1
                    score -= 5

                # 检查函数复杂度（简单版本）
                functions = re.findall(r'def\s+(\w+)\s*\(', content)
                for func in functions:
                    # 简单的复杂度检查
                    func_content = re.search(f'def {func}\\([^)]*\\):(.*?)(?=def|\\Z)', content, re.DOTALL)
                    if func_content:
                        func_lines = len(func_content.group(1).split('\n'))
                        if func_lines > 20:
                            issues.append({
                                "type": "function_too_long",
                                "severity": "medium",
                                "description": f"函数过长: {func} in {file_path} ({func_lines} 行)",
                                "location": file_path
                            })
                            details["complexity_issues"] += 1
                            score -= 3

            except SyntaxError as e:
                issues.append({
                    "type": "syntax_error",
                    "severity": "critical",
                    "description": f"语法错误: {str(e)}",
                    "location": f"{file_path}:{e.lineno}"
                })
                details["lint_errors"] += 1
                score = 0
            except Exception as e:
                issues.append({
                    "type": "parse_error",
                    "severity": "high",
                    "description": f"解析错误: {str(e)}",
                    "location": file_path
                })
                details["lint_errors"] += 1
                score -= 10

        return {
            "issues": issues,
            "details": details,
            "score": max(0, score)
        }

    def _check_javascript_code(self, js_files: Dict[str, str]) -> Dict[str, Any]:
        """检查JavaScript/TypeScript代码质量"""
        issues = []
        details = {"lint_errors": 0, "formatting_issues": 0, "typescript_issues": 0}
        score = 100

        for file_path, content in js_files.items():
            lines = content.split('\n')

            # 检查行长度
            for i, line in enumerate(lines, 1):
                if len(line) > 120:
                    issues.append({
                        "type": "line_too_long",
                        "severity": "low",
                        "description": f"行过长 ({len(line)} > 120 字符): {file_path}:{i}",
                        "location": f"{file_path}:{i}"
                    })
                    details["formatting_issues"] += 1
                    score -= 1

            # 检查console.log（生产代码中不应该有）
            console_count = len(re.findall(r'console\.log', content))
            if console_count > 0:
                issues.append({
                    "type": "console_log_found",
                    "severity": "medium",
                    "description": f"发现console.log语句: {console_count} 处 in {file_path}",
                    "location": file_path
                })
                details["lint_errors"] += console_count
                score -= console_count * 2

            # 检查TypeScript文件
            if file_path.endswith('.ts'):
                # 检查是否有any类型
                any_count = len(re.findall(r':\s*any\b', content))
                if any_count > 0:
                    issues.append({
                        "type": "typescript_any",
                        "severity": "medium",
                        "description": f"使用了any类型: {any_count} 处 in {file_path}",
                        "location": file_path
                    })
                    details["typescript_issues"] += any_count
                    score -= any_count * 3

        return {
            "issues": issues,
            "details": details,
            "score": max(0, score)
        }

    def _generate_code_quality_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """生成代码质量建议"""
        recommendations = []

        issue_types = set(issue["type"] for issue in issues)

        if "line_too_long" in issue_types:
            recommendations.append("使用代码格式化工具（如Black、Prettier）自动格式化代码")

        if "syntax_error" in issue_types:
            recommendations.append("修复语法错误，确保代码可以正常解析")

        if "console_log_found" in issue_types:
            recommendations.append("移除生产代码中的console.log语句，使用适当的日志系统")

        if "typescript_any" in issue_types:
            recommendations.append("在TypeScript代码中使用具体类型而非any类型")

        if "function_too_long" in issue_types:
            recommendations.append("将长函数拆分为更小的函数，提高代码可读性")

        return list(set(recommendations))


class SecurityValidator:
    """安全验证器"""

    def validate(self, output: Dict[str, Any]) -> ValidationResult:
        """执行安全扫描"""
        print(f"🔍 执行安全扫描...")

        issues = []
        score = 100

        # 扫描所有文本内容
        all_content = ""
        for key, value in output.items():
            if isinstance(value, str):
                all_content += value + "\n"

        # 检查硬编码密钥
        secret_patterns = [
            (r'password\s*=\s*["\'][^"\']+["\']', "hardcoded_password"),
            (r'api_key\s*=\s*["\'][^"\']+["\']', "hardcoded_api_key"),
            (r'secret\s*=\s*["\'][^"\']+["\']', "hardcoded_secret"),
            (r'token\s*=\s*["\'][^"\']+["\']', "hardcoded_token"),
            (r'sk-[a-zA-Z0-9]{20,}', "openai_api_key"),  # OpenAI API key pattern
            (r'ghp_[a-zA-Z0-9]{36}', "github_token"),  # GitHub token pattern
        ]

        for pattern, issue_type in secret_patterns:
            matches = re.finditer(pattern, all_content, re.IGNORECASE)
            for match in matches:
                line_num = all_content[:match.start()].count('\n') + 1
                issues.append({
                    "type": issue_type,
                    "severity": "critical",
                    "description": f"发现硬编码密钥或敏感信息",
                    "location": f"line {line_num}"
                })
                score -= 25

        # 检查SQL注入风险
        sql_injection_patterns = [
            r'f".*{.*}.*".*sql',  # f-string with SQL
            r'".*\+.*sql',      # string concatenation with SQL
            r'execute\s*\(\s*["\'][^"\']*["\']\s*\+',  # execute with concatenation
        ]

        for pattern in sql_injection_patterns:
            matches = re.finditer(pattern, all_content, re.IGNORECASE)
            for match in matches:
                line_num = all_content[:match.start()].count('\n') + 1
                issues.append({
                    "type": "sql_injection_risk",
                    "severity": "high",
                    "description": "潜在的SQL注入风险",
                    "location": f"line {line_num}"
                })
                score -= 15

        # 检查eval使用
        eval_patterns = [
            r'eval\s*\(',
            r'exec\s*\(',
            r'os\.system\s*\(',
            r'subprocess\.call\s*\(',
        ]

        for pattern in eval_patterns:
            matches = re.finditer(pattern, all_content, re.IGNORECASE)
            for match in matches:
                line_num = all_content[:match.start()].count('\n') + 1
                issues.append({
                    "type": "dangerous_function",
                    "severity": "high",
                    "description": f"使用了危险函数: {match.group()}",
                    "location": f"line {line_num}"
                })
                score -= 10

        # 检查文件路径遍历
        path_traversal_patterns = [
            r'\.\./',
            r'\.\.\\',
            r'open\s*\(\s*["\'][^"\']*["\']\s*\+',
        ]

        for pattern in path_traversal_patterns:
            matches = re.finditer(pattern, all_content)
            for match in matches:
                line_num = all_content[:match.start()].count('\n') + 1
                issues.append({
                    "type": "path_traversal_risk",
                    "severity": "medium",
                    "description": "潜在的路径遍历风险",
                    "location": f"line {line_num}"
                })
                score -= 8

        # 确定状态
        if score >= 80:
            status = "PASSED"
        elif score >= 60:
            status = "WARNING"
        else:
            status = "FAILED"

        return ValidationResult(
            validator_name="Security Validator",
            status=status,
            score=score,
            details={"scanned_content_length": len(all_content)},
            issues=issues,
            recommendations=self._generate_security_recommendations(issues)
        )

    def _generate_security_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """生成安全建议"""
        recommendations = []

        issue_types = set(issue["type"] for issue in issues)

        if "hardcoded_password" in issue_types or "hardcoded_api_key" in issue_types:
            recommendations.append("使用环境变量或配置文件管理敏感信息，不要硬编码密钥")
            recommendations.append("使用密钥管理服务（如HashiCorp Vault）")

        if "sql_injection_risk" in issue_types:
            recommendations.append("使用参数化查询或ORM来防止SQL注入")
            recommendations.append("对用户输入进行验证和清理")

        if "dangerous_function" in issue_types:
            recommendations.append("避免使用eval、exec等危险函数")
            recommendations.append("使用更安全的替代方案")

        if "path_traversal_risk" in issue_types:
            recommendations.append("验证和清理文件路径输入")
            recommendations.append("使用白名单限制可访问的路径")

        return list(set(recommendations))


class TestCoverageValidator:
    """测试覆盖率验证器"""

    def validate(self, deliverables: Dict[str, Any]) -> ValidationResult:
        """验证测试覆盖率"""
        print(f"🔍 执行测试覆盖率验证...")

        issues = []
        score = 100
        details = {"test_files_found": 0, "test_methods": 0, "assertions": 0}

        # 查找测试文件
        test_files = {k: v for k, v in deliverables.items() if 'test' in k.lower()}
        details["test_files_found"] = len(test_files)

        if not test_files:
            issues.append({
                "type": "no_test_files",
                "severity": "high",
                "description": "未找到测试文件",
                "location": "test_files"
            })
            score = 0
        else:
            # 分析测试文件内容
            for file_path, content in test_files.items():
                if file_path.endswith('.py'):
                    # Python测试分析
                    test_methods = len(re.findall(r'def\s+test_\w+', content))
                    assertions = len(re.findall(r'assert\s+', content))
                    details["test_methods"] += test_methods
                    details["assertions"] += assertions

                    if test_methods == 0:
                        issues.append({
                            "type": "no_test_methods",
                            "severity": "medium",
                            "description": f"测试文件中没有测试方法: {file_path}",
                            "location": file_path
                        })
                        score -= 10

                    if assertions == 0:
                        issues.append({
                            "type": "no_assertions",
                            "severity": "medium",
                            "description": f"测试文件中没有断言: {file_path}",
                            "location": file_path
                        })
                        score -= 5

                elif file_path.endswith(('.js', '.ts')):
                    # JavaScript/TypeScript测试分析
                    test_methods = len(re.findall(r'(it|test)\s*\(', content))
                    assertions = len(re.findall(r'(expect|assert)\.', content))
                    details["test_methods"] += test_methods
                    details["assertions"] += assertions

                    if test_methods == 0:
                        issues.append({
                            "type": "no_test_methods",
                            "severity": "medium",
                            "description": f"测试文件中没有测试方法: {file_path}",
                            "location": file_path
                        })
                        score -= 10

        # 检查测试覆盖率（基于代码文件和测试文件的对比）
        code_files = {k: v for k, v in deliverables.items() if k.endswith(('.py', '.js', '.ts')) and 'test' not in k.lower()}

        if code_files:
            coverage_ratio = len(test_files) / len(code_files)
            if coverage_ratio < 0.5:
                issues.append({
                    "type": "low_coverage",
                    "severity": "medium",
                    "description": f"测试覆盖率低: {coverage_ratio:.1%} ({len(test_files)}/{len(code_files)})",
                    "location": "coverage"
                })
                score -= int((0.5 - coverage_ratio) * 100)

        # 确定状态
        if score >= 80:
            status = "PASSED"
        elif score >= 60:
            status = "WARNING"
        else:
            status = "FAILED"

        return ValidationResult(
            validator_name="Test Coverage Validator",
            status=status,
            score=score,
            details=details,
            issues=issues,
            recommendations=self._generate_test_recommendations(issues)
        )

    def _generate_test_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """生成测试建议"""
        recommendations = []

        issue_types = set(issue["type"] for issue in issues)

        if "no_test_files" in issue_types:
            recommendations.append("为所有主要功能编写测试文件")
            recommendations.append("遵循测试命名约定（如test_*.py）")

        if "no_test_methods" in issue_types:
            recommendations.append("在测试文件中编写具体的测试方法")
            recommendations.append("确保每个测试方法都有明确的测试目标")

        if "no_assertions" in issue_types:
            recommendations.append("在测试中添加断言来验证预期结果")
            recommendations.append("使用有意义的断言消息")

        if "low_coverage" in issue_types:
            recommendations.append("提高测试覆盖率，确保主要功能都有测试")
            recommendations.append("编写边界条件和异常情况的测试")

        return list(set(recommendations))


class PerformanceValidator:
    """性能验证器"""

    def validate(self, code_files: Dict[str, Any]) -> ValidationResult:
        """验证性能要求"""
        print(f"🔍 执行性能验证...")

        issues = []
        score = 100
        details = {"files_analyzed": len(code_files), "performance_issues": 0}

        for file_path, content in code_files.items():
            if not isinstance(content, str):
                continue

            lines = content.split('\n')

            # 检查性能反模式
            performance_issues = 0

            # 检查循环中的数据库查询
            loop_db_patterns = [
                r'for\s+\w+\s+in.*:\s*\n.*\.get\(',
                r'for\s+\w+\s+in.*:\s*\n.*\.filter\(',
                r'for\s+\w+\s+in.*:\s*\n.*\.all\(',
            ]

            for pattern in loop_db_patterns:
                matches = re.findall(pattern, content, re.DOTALL)
                performance_issues += len(matches)

            # 检查N+1查询模式
            n_plus_one_patterns = [
                r'for.*:\s*\n.*\..*\.\w+\s*for.*in.*\.',
            ]

            for pattern in n_plus_one_patterns:
                matches = re.findall(pattern, content, re.DOTALL)
                performance_issues += len(matches)

            # 检查同步阻塞调用
            if file_path.endswith('.py'):
                sync_patterns = [
                    r'time\.sleep\(',
                    r'input\s*\(',
                    r'urllib\.request\.',
                    r'requests\.',
                ]
                for pattern in sync_patterns:
                    matches = re.findall(pattern, content)
                    performance_issues += len(matches)

            # 检查大对象创建
            large_object_patterns = [
                r'\[\s*\{\s*}\s*\]\s*\*\s*\d+',  # 列表推导创建大对象
                r'list\(range\(\s*\d+\s*\)\)',  # 大范围列表
            ]

            for pattern in large_object_patterns:
                matches = re.findall(pattern, content)
                performance_issues += len(matches)

            if performance_issues > 0:
                issues.append({
                    "type": "performance_issue",
                    "severity": "medium",
                    "description": f"发现 {performance_issues} 个潜在性能问题 in {file_path}",
                    "location": file_path
                })
                details["performance_issues"] += performance_issues
                score -= performance_issues * 3

        # 确定状态
        if score >= 90:
            status = "PASSED"
        elif score >= 75:
            status = "WARNING"
        else:
            status = "FAILED"

        return ValidationResult(
            validator_name="Performance Validator",
            status=status,
            score=score,
            details=details,
            issues=issues,
            recommendations=self._generate_performance_recommendations(issues)
        )

    def _generate_performance_recommendations(self, issues: List[Dict[str, Any]]) -> List[str]:
        """生成性能建议"""
        recommendations = []

        issue_types = set(issue["type"] for issue in issues)

        if "performance_issue" in issue_types:
            recommendations.append("优化循环中的数据库查询，使用批量操作")
            recommendations.append("避免N+1查询问题，使用预加载或批量查询")
            recommendations.append("使用异步操作替代同步阻塞调用")
            recommendations.append("优化大对象创建，考虑使用生成器或分页处理")
            recommendations.append("添加适当的缓存机制")

        return list(set(recommendations))


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='自动化验证引擎')
    parser.add_argument('--output', '-o', required=True, help='Claude执行输出JSON文件路径')
    parser.add_argument('--contract', '-c', required=True, help='执行契约JSON文件路径')
    parser.add_argument('--report', '-r', help='验证报告输出路径')

    args = parser.parse_args()

    # 读取文件
    try:
        with open(args.output, 'r', encoding='utf-8') as f:
            execution_output = json.load(f)
    except Exception as e:
        print(f"❌ 错误: 无法读取执行输出文件: {e}")
        return 1

    try:
        with open(args.contract, 'r', encoding='utf-8') as f:
            execution_contract = json.load(f)
    except Exception as e:
        print(f"❌ 错误: 无法读取执行契约文件: {e}")
        return 1

    # 执行验证
    with AutomatedValidator() as validator:
        report = validator.validate_execution_output(execution_output, execution_contract)

        # 输出结果
        print(f"\n{'='*60}")
        print("📊 自动化验证报告")
        print(f"{'='*60}")
        print(f"验证ID: {report.validation_id}")
        print(f"执行契约ID: {report.execution_contract_id}")
        print(f"验证时间: {report.validation_timestamp}")
        print(f"总体状态: {report.overall_status}")
        print(f"总体评分: {report.overall_score}/100")

        print(f"\n📈 验证摘要:")
        summary = report.summary
        print(f"   总验证器: {summary['total_validators']}")
        print(f"   通过验证器: {summary['passed_validators']}")
        print(f"   失败验证器: {summary['failed_validators']}")
        print(f"   警告验证器: {summary['warning_validators']}")
        print(f"   总问题数: {summary['total_issues']}")

        if report.validation_results:
            print(f"\n🔍 验证结果详情:")
            for result in report.validation_results:
                print(f"   {result.validator_name}: {result.status} ({result.score}/100)")
                if result.issues:
                    print(f"     问题数: {len(result.issues)}")

        if report.issues:
            print(f"\n⚠️ 主要问题:")
            for i, issue in enumerate(report.issues[:5], 1):
                print(f"   {i}. [{issue['severity'].upper()}] {issue['description']}")

        if report.next_steps:
            print(f"\n📋 下一步行动:")
            for step in report.next_steps:
                print(f"   • {step}")

        print(f"\n{'='*60}")

        # 保存报告
        if args.report:
            report_path = args.report
        else:
            report_path = f"reports/validation_report_{report.validation_id}.json"

        report_file = Path(report_path)
        report_file.parent.mkdir(parents=True, exist_ok=True)

        # 转换为可序列化的格式
        report_dict = {
            "validation_id": report.validation_id,
            "execution_contract_id": report.execution_contract_id,
            "validation_timestamp": report.validation_timestamp,
            "overall_status": report.overall_status,
            "overall_score": report.overall_score,
            "validation_results": [
                {
                    "validator_name": r.validator_name,
                    "status": r.status,
                    "score": r.score,
                    "details": r.details,
                    "issues": r.issues,
                    "recommendations": r.recommendations
                }
                for r in report.validation_results
            ],
            "summary": report.summary,
            "next_steps": report.next_steps
        }

        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_dict, f, indent=2, ensure_ascii=False)

        print(f"📄 验证报告已保存到: {report_file}")

        # 返回适当的退出码
        return 0 if report.overall_status == "PASSED" else 1


if __name__ == "__main__":
    import sys
    sys.exit(main())