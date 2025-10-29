#!/usr/bin/env python3
"""
Claude输出验证器 - 防偷简化闭环核心组件
严格检测和阻止Claude的简化、概括、幻觉行为
"""

import json
import re
import hashlib
import logging
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime

@dataclass
class ValidationResult:
    is_valid: bool
    violations: List[str]
    warnings: List[str]
    confidence_score: float
    details: Dict[str, Any]

class ClaudeOutputValidator:
    """Claude输出验证器"""

    def __init__(self):
        # 严禁的简化行为关键词
        self.forbidden_keywords = [
            # 简化概括类
            "示例", "样例", "假设", "假", "模拟", "demo", "Demo",
            "概括来说", "总的来说", "简单来说", "简而言之",
            "总结", "概述", "介绍", "说明", "解释",

            # 模糊推脱类
            "无法完成", "不能完成", "无法实现", "做不到",
            "可以这样理解", "可以这样想", "可以理解为",
            "建议", "推荐", "可以考虑", "或许应该",

            # 虚假生成类
            "Lorem ipsum", "placeholder", "待填充", "TODO", "FIXME",
            "这是一个示例", "这是一个模板", "这是一个假",

            # 责任推卸类
            "需要更多信息", "请提供更多细节", "这不明确",
            "取决于", "视情况而定", "需要确认"
        ]

        # 必需的JSON字段
        self.required_fields = [
            "files", "self_check", "execution_summary"
        ]

        # 交付物质量检查
        self.content_quality_checks = [
            "no_placeholder_text",
            "no_todo_comments",
            "has_real_implementation",
            "matches_contract_requirements"
        ]

        # 设置日志
        self.logger = logging.getLogger(__name__)

    def validate_output_strict(self, output_text: str, contract: Dict[str, Any]) -> ValidationResult:
        """
        严格验证Claude输出，检测任何偷懒简化行为

        Args:
            output_text: Claude的原始输出
            contract: 执行契约JSON

        Returns:
            ValidationResult: 验证结果和详细信息
        """
        violations = []
        warnings = []
        details = {}

        # 1. 检查输出格式
        json_valid, json_msg = self._check_json_format(output_text)
        if not json_valid:
            violations.append(json_msg)
            return ValidationResult(False, violations, warnings, 0.0, details)

        try:
            output_data = json.loads(output_text)
            details["parsed_json"] = True
        except json.JSONDecodeError as e:
            violations.append(f"❌ JSON解析失败: {str(e)}")
            return ValidationResult(False, violations, warnings, 0.0, details)

        # 2. 检查必需字段
        missing_fields = self._check_required_fields(output_data)
        if missing_fields:
            violations.append(f"❌ 缺少必需字段: {', '.join(missing_fields)}")

        # 3. 检查禁止词汇
        forbidden_found = self._check_forbidden_keywords(output_text)
        if forbidden_found:
            violations.append(f"❌ 检测到禁止简化词汇: {', '.join(forbidden_found)}")

        # 4. 检查交付物完整性
        delivery_issues = self._check_deliverables(output_data, contract)
        violations.extend(delivery_issues)

        # 5. 检查内容质量
        quality_issues = self._check_content_quality(output_data)
        violations.extend(quality_issues["violations"])
        warnings.extend(quality_issues["warnings"])

        # 6. 检查契约一致性
        contract_issues = self._check_contract_consistency(output_data, contract)
        violations.extend(contract_issues)

        # 7. 检查自检诚实性
        honesty_issues = self._check_self_check_honesty(output_data)
        violations.extend(honesty_issues)

        # 计算置信度分数
        confidence_score = self._calculate_confidence_score(violations, warnings)

        # 构建详细信息
        details.update({
            "output_length": len(output_text),
            "files_count": len(output_data.get("files", [])),
            "has_self_check": "self_check" in output_data,
            "validation_timestamp": datetime.now().isoformat(),
            "contract_hash": self._generate_contract_hash(contract)
        })

        is_valid = len(violations) == 0

        # 记录验证结果
        self._log_validation_result(is_valid, violations, warnings, details)

        return ValidationResult(is_valid, violations, warnings, confidence_score, details)

    def _check_json_format(self, output_text: str) -> Tuple[bool, str]:
        """检查输出是否为有效JSON"""
        try:
            json.loads(output_text)
            return True, "✅ JSON格式正确"
        except json.JSONDecodeError as e:
            return False, f"❌ 输出不是有效JSON，可能生成了总结文档: {str(e)[:100]}"

    def _check_required_fields(self, output_data: Dict[str, Any]) -> List[str]:
        """检查必需的JSON字段"""
        missing = []
        for field in self.required_fields:
            if field not in output_data:
                missing.append(field)
        return missing

    def _check_forbidden_keywords(self, output_text: str) -> List[str]:
        """检查禁止的简化关键词"""
        found = []
        for keyword in self.forbidden_keywords:
            if re.search(rf'\b{re.escape(keyword)}\b', output_text, re.IGNORECASE):
                found.append(keyword)
        return found

    def _check_deliverables(self, output_data: Dict[str, Any], contract: Dict[str, Any]) -> List[str]:
        """检查交付物完整性"""
        issues = []

        files = output_data.get("files", [])
        if not files:
            issues.append("❌ 未生成任何交付物文件")
            return issues

        # 检查契约要求的交付物是否都生成了
        expected_deliverables = contract.get("deliverables", [])
        if expected_deliverables:
            actual_paths = {f.get("path", "") for f in files}
            expected_paths = {d.get("path", "") if isinstance(d, dict) else str(d)
                            for d in expected_deliverables}

            missing_deliverables = expected_paths - actual_paths
            if missing_deliverables:
                issues.append(f"❌ 缺少契约要求的交付物: {', '.join(missing_deliverables)}")

        # 检查文件内容质量
        for file_data in files:
            file_path = file_data.get("path", "")
            content = file_data.get("content", "")

            if not content:
                issues.append(f"❌ 文件 {file_path} 内容为空")
            elif len(content.strip()) < 50:
                issues.append(f"❌ 文件 {file_path} 内容过短，可能是占位符")
            elif self._is_placeholder_content(content):
                issues.append(f"❌ 文件 {file_path} 包含占位符或模板内容")

        return issues

    def _check_content_quality(self, output_data: Dict[str, Any]) -> Dict[str, List[str]]:
        """检查内容质量"""
        violations = []
        warnings = []

        files = output_data.get("files", [])

        for file_data in files:
            content = file_data.get("content", "")
            file_path = file_data.get("path", "")

            # 检查TODO和FIXME
            if "TODO" in content or "FIXME" in content:
                violations.append(f"❌ 文件 {file_path} 包含TODO/FIXME标记")

            # 检查是否为真正的实现
            if file_path.endswith(('.py', '.js', '.ts', '.java', '.cpp')):
                if not self._has_real_implementation(content, file_path):
                    violations.append(f"❌ 文件 {file_path} 缺少真正的实现代码")

            # 检查注释和代码的比例
            if self._is_comment_heavy(content):
                warnings.append(f"⚠️ 文件 {file_path} 注释过多，可能缺少实际实现")

        return {"violations": violations, "warnings": warnings}

    def _check_contract_consistency(self, output_data: Dict[str, Any],
                                  contract: Dict[str, Any]) -> List[str]:
        """检查与契约的一致性"""
        issues = []

        # 检查任务类型
        contract_type = contract.get("type", "")
        execution_summary = output_data.get("execution_summary", {})
        implemented_type = execution_summary.get("task_type", "")

        if contract_type and implemented_type and contract_type != implemented_type:
            issues.append(f"❌ 任务类型不一致: 契约要求{contract_type}, 实际{implemented_type}")

        # 检查优先级
        contract_priority = contract.get("priority", "")
        if contract_priority:
            # 可以添加更多优先级一致性检查
            pass

        return issues

    def _check_self_check_honesty(self, output_data: Dict[str, Any]) -> List[str]:
        """检查自检的诚实性"""
        issues = []

        self_check = output_data.get("self_check", {})

        # 如果自检都说有问题，但仍然声称完成，这是不诚实的
        has_critical_issues = (
            not self_check.get("lint_ok", False) or
            not self_check.get("typecheck_ok", False) or
            self_check.get("tests_coverage", 100) < 50
        )

        if has_critical_issues:
            notes = self_check.get("notes", "")
            if "完成" in notes or "成功" in notes or "通过" in notes:
                issues.append("❌ 自检结果与实际情况不符，存在不诚实报告")

        return issues

    def _is_placeholder_content(self, content: str) -> bool:
        """检查是否为占位符内容"""
        placeholder_patterns = [
            r'#.*TODO',
            r'//.*TODO',
            r'/\*.*TODO.*\*/',
            r'placeholder',
            r'Lorem ipsum',
            r'dummy',
            r'fake',
            r'mock',
            r'sample',
            r'example'
        ]

        for pattern in placeholder_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return True
        return False

    def _has_real_implementation(self, content: str, file_path: str) -> bool:
        """检查是否有真正的实现"""
        if file_path.endswith('.py'):
            # Python文件检查
            has_functions = bool(re.search(r'def\s+\w+\s*\(', content))
            has_classes = bool(re.search(r'class\s+\w+', content))
            has_logic = bool(re.search(r'(if|for|while|try|return)\s', content))
            return has_functions or has_classes or has_logic

        elif file_path.endswith(('.js', '.ts')):
            # JavaScript/TypeScript文件检查
            has_functions = bool(re.search(r'function\s+\w+|const\s+\w+\s*=', content))
            has_logic = bool(re.search(r'(if|for|while|try|return)\s', content))
            return has_functions or has_logic

        return len(content.strip()) > 200  # 其他文件的基本长度检查

    def _is_comment_heavy(self, content: str) -> bool:
        """检查是否注释过多"""
        lines = content.split('\n')
        comment_lines = sum(1 for line in lines if line.strip().startswith('#') or
                          line.strip().startswith('//') or
                          line.strip().startswith('/*'))

        if len(lines) > 0:
            comment_ratio = comment_lines / len(lines)
            return comment_ratio > 0.6  # 注释超过60%
        return False

    def _calculate_confidence_score(self, violations: List[str], warnings: List[str]) -> float:
        """计算置信度分数"""
        base_score = 100.0

        # 每个违规扣20分
        score = base_score - (len(violations) * 20)

        # 每个警告扣5分
        score = score - (len(warnings) * 5)

        return max(0.0, round(score / 100, 2))

    def _generate_contract_hash(self, contract: Dict[str, Any]) -> str:
        """生成契约的哈希值"""
        contract_str = json.dumps(contract, sort_keys=True)
        return hashlib.md5(contract_str.encode()).hexdigest()[:8]

    def _log_validation_result(self, is_valid: bool, violations: List[str],
                              warnings: List[str], details: Dict[str, Any]):
        """记录验证结果"""
        if is_valid:
            self.logger.info(f"✅ Claude输出验证通过，置信度: {details.get('confidence_score', 0)}")
        else:
            self.logger.error(f"❌ Claude输出验证失败，违规项: {len(violations)}")
            for violation in violations:
                self.logger.error(f"   - {violation}")

        if warnings:
            self.logger.warning(f"⚠️ 验证警告: {len(warnings)}项")
            for warning in warnings:
                self.logger.warning(f"   - {warning}")

# 便捷函数
def validate_claude_output(output_text: str, contract: Dict[str, Any]) -> ValidationResult:
    """验证Claude输出的便捷函数"""
    validator = ClaudeOutputValidator()
    return validator.validate_output_strict(output_text, contract)

# 检查函数（用于快速验证）
def quick_validate(output_text: str) -> Tuple[bool, List[str]]:
    """快速验证输出，不依赖契约"""
    validator = ClaudeOutputValidator()

    # 检查JSON格式
    try:
        data = json.loads(output_text)
    except json.JSONDecodeError:
        return False, ["输出不是有效JSON"]

    # 检查基本字段
    missing = []
    for field in ["files", "self_check"]:
        if field not in data:
            missing.append(f"缺少{field}")

    # 检查禁止词汇
    forbidden = validator._check_forbidden_keywords(output_text)

    issues = missing + [f"禁止词汇: {word}" for word in forbidden]
    return len(issues) == 0, issues

if __name__ == '__main__':
    # 测试用例
    test_output = """
    {
        "files": [
            {
                "path": "test.py",
                "content": "# TODO: implement this\\nprint('hello')"
            }
        ],
        "self_check": {
            "lint_ok": true,
            "typecheck_ok": false
        }
    }
    """

    contract = {
        "deliverables": [{"path": "test.py", "type": "code"}],
        "type": "backend"
    }

    result = validate_claude_output(test_output, contract)
    print(f"验证结果: {result.is_valid}")
    print(f"违规项: {result.violations}")
    print(f"警告: {result.warnings}")
    print(f"置信度: {result.confidence_score}")