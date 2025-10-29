#!/usr/bin/env python3
"""
Claude执行器
基于Execution Contract启动和监控Claude任务执行
"""

import json
import os
import sys
import time
import asyncio
import logging
import argparse
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path
import httpx
import yaml

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class ClaudeExecutor:
    """Claude执行器"""

    def __init__(self, claude_api_key: str):
        self.claude_api_key = claude_api_key
        self.base_url = "https://api.anthropic.com/v1"
        self.templates_dir = Path("tools/templates")
        self.execution_context = {}

    async def execute_contract(self, contract_path: str) -> Dict[str, Any]:
        """执行契约"""

        # 加载契约
        contract = self._load_contract(contract_path)

        # 初始化执行上下文
        execution_id = contract["execution_id"]
        self.execution_context[execution_id] = {
            "contract": contract,
            "status": "initializing",
            "start_time": datetime.now(),
            "deliverables": [],
            "violations": [],
            "quality_results": {}
        }

        try:
            # 1. 预执行检查
            await self._pre_execution_check(execution_id)

            # 2. 加载执行模式模板
            prompt = self._build_execution_prompt(contract)

            # 3. 调用Claude API
            response = await self._call_claude(prompt, contract)

            # 4. 解析响应
            parsed_response = self._parse_claude_response(response, contract)

            # 5. 后处理验证
            await self._post_execution_validation(execution_id, parsed_response)

            # 6. 更新执行状态
            self.execution_context[execution_id]["status"] = "completed"
            self.execution_context[execution_id]["end_time"] = datetime.now()

            return self._generate_execution_summary(execution_id)

        except Exception as e:
            logger.error(f"执行失败 {execution_id}: {str(e)}")
            self.execution_context[execution_id]["status"] = "failed"
            self.execution_context[execution_id]["error"] = str(e)
            self.execution_context[execution_id]["end_time"] = datetime.now()

            raise e

    def _load_contract(self, contract_path: str) -> Dict[str, Any]:
        """加载执行契约"""
        try:
            with open(contract_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            raise ValueError(f"无法加载契约文件 {contract_path}: {str(e)}")

    async def _pre_execution_check(self, execution_id: str):
        """预执行检查"""
        logger.info(f"开始预执行检查: {execution_id}")

        contract = self.execution_context[execution_id]["contract"]

        # 检查相关文档是否存在
        related_docs = contract["context"]["related_docs"]
        for doc_path in related_docs:
            if not os.path.exists(doc_path):
                raise FileNotFoundError(f"相关文档不存在: {doc_path}")

        # 检查输出目录
        for deliverable in contract["deliverables"]:
            output_path = deliverable["path"]
            os.makedirs(os.path.dirname(output_path), exist_ok=True)

        # 验证Claude API密钥
        if not self.claude_api_key:
            raise ValueError("Claude API密钥未配置")

        logger.info(f"预执行检查通过: {execution_id}")

    def _build_execution_prompt(self, contract: Dict[str, Any]) -> str:
        """构建执行提示词"""

        # 加载执行模式模板
        mode = contract["mode"]
        template_path = self.templates_dir / f"{mode}-mode-prompt.md"

        if not template_path.exists():
            # 使用内置模板
            template = self._get_builtin_mode_template(mode)
        else:
            with open(template_path, 'r', encoding='utf-8') as f:
                template = f.read()

        # 构建上下文信息
        context_info = self._build_context_info(contract)

        # 替换模板变量
        prompt = template.replace("{{execution_contract_json}}", json.dumps(contract, indent=2, ensure_ascii=False))
        prompt = prompt.replace("{{context_info}}", context_info)

        return prompt

    def _get_builtin_mode_template(self, mode: str) -> str:
        """获取内置模式模板"""

        templates = {
            "design": """
# 🎨 Claude Design Mode
## 执行契约
{{execution_contract_json}}

## 上下文信息
{{context_info}}

## 🚫 严格约束
- 仅限设计工作，禁止编写任何代码
- 只能输出设计文档和图表
- 必须符合JSON Schema格式
- 设计方案必须满足需求文档要求

## ✅ 必须交付
根据契约中的deliverables生成设计文档

## 📤 输出格式
请输出JSON格式：
{
  "design_deliverables": [
    {"path": "string", "content": "string", "type": "string"}
  ],
  "self_check": {"constraints_satisfied": true, "violations": []},
  "next_phase_recommendation": "development"
}
""",

            "development": """
# 💻 Claude Development Mode
## 执行契约
{{execution_contract_json}}

## 上下文信息
{{context_info}}

## 🚫 严格约束
- 严格遵守scope_limitations定义的目录范围
- 禁止执行forbidden_actions中的操作
- 必须通过所有quality_gates
- 必须编写充分的测试用例

## ✅ 必须交付
根据契约中的deliverables生成代码和测试文件

## 📤 输出格式
请输出JSON格式：
{
  "code_deliverables": [
    {"path": "string", "content": "string", "type": "string", "language": "string"}
  ],
  "quality_metrics": {"lint_passed": true, "test_coverage": 85},
  "self_check": {"constraints_satisfied": true, "violations": []},
  "next_phase_recommendation": "testing"
}
""",

            "review": """
# 🔍 Claude Review Mode
## 执行契约
{{execution_contract_json}}

## 上下文信息
{{context_info}}

## 🚫 严格约束
- 只读模式，禁止修改任何文件
- 基于客观标准进行评价
- 提供建设性的反馈和建议

## ✅ 必须交付
详细的审核报告和改进建议

## 📤 输出格式
请输出JSON格式：
{
  "review_report": {
    "summary": "string",
    "overall_score": 85,
    "issues": [{"severity": "string", "description": "string", "suggestion": "string"}],
    "recommendations": [{"priority": "string", "action": "string"}]
  },
  "self_check": {"impartiality_confirmed": true}
}
"""
        }

        return templates.get(mode, templates["development"])

    def _build_context_info(self, contract: Dict[str, Any]) -> str:
        """构建上下文信息"""
        context = contract["context"]

        info = f"""
项目: {context['project_name']}
技术栈: {', '.join(context['tech_stack'])}
开发标准: {', '.join(context['standards'])}
相关文档: {len(context['related_docs'])}个文档
质量门禁: {', '.join(contract['quality_gates']['required_gates'])}
交付物数量: {len(contract['deliverables'])}
"""
        return info.strip()

    async def _call_claude(self, prompt: str, contract: Dict[str, Any]) -> Dict[str, Any]:
        """调用Claude API"""
        logger.info("开始调用Claude API")

        headers = {
            "x-api-key": self.claude_api_key,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json"
        }

        execution_config = contract.get("execution_config", {})

        data = {
            "model": execution_config.get("model", "claude-3-sonnet-20240229"),
            "max_tokens": execution_config.get("max_tokens", 4000),
            "temperature": execution_config.get("temperature", 0.7),
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }

        timeout = execution_config.get("timeout", 300)

        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                response = await client.post(
                    f"{self.base_url}/messages",
                    headers=headers,
                    json=data
                )

                if response.status_code != 200:
                    raise Exception(f"Claude API调用失败: {response.status_code} - {response.text}")

                result = response.json()
                logger.info("Claude API调用成功")
                return result

        except httpx.TimeoutException:
            raise Exception(f"Claude API调用超时 ({timeout}秒)")

    def _parse_claude_response(self, response: Dict[str, Any], contract: Dict[str, Any]) -> Dict[str, Any]:
        """解析Claude响应"""
        logger.info("解析Claude响应")

        try:
            content = response.get("content", [])
            if not content:
                raise ValueError("Claude响应内容为空")

            text_content = content[0].get("text", "")

            # 尝试解析JSON
            try:
                parsed = json.loads(text_content)
                logger.info("成功解析JSON响应")
                return parsed
            except json.JSONDecodeError:
                logger.warning("响应不是JSON格式，进行结构化处理")

                # 如果不是JSON，尝试结构化处理
                return {
                    "raw_response": text_content,
                    "parsed_content": self._structure_text_response(text_content, contract),
                    "self_check": {
                        "constraints_satisfied": False,
                        "issues": ["响应格式不符合JSON要求"]
                    }
                }

        except Exception as e:
            logger.error(f"解析响应失败: {str(e)}")
            raise ValueError(f"无法解析Claude响应: {str(e)}")

    def _structure_text_response(self, text: str, contract: Dict[str, Any]) -> Dict[str, Any]:
        """结构化文本响应"""
        mode = contract["mode"]

        if mode == "design":
            return {
                "design_deliverables": [
                    {
                        "path": deliverable["path"],
                        "content": text,
                        "type": deliverable["type"]
                    }
                    for deliverable in contract["deliverables"]
                ]
            }
        elif mode == "development":
            return {
                "code_deliverables": [
                    {
                        "path": deliverable["path"],
                        "content": text,
                        "type": deliverable["type"],
                        "language": "python"
                    }
                    for deliverable in contract["deliverables"]
                ]
            }
        elif mode == "review":
            return {
                "review_report": {
                    "summary": text[:500],
                    "overall_score": 75,
                    "issues": [],
                    "recommendations": []
                }
            }

        return {"content": text}

    async def _post_execution_validation(self, execution_id: str, response: Dict[str, Any]):
        """执行后验证"""
        logger.info(f"开始执行后验证: {execution_id}")

        contract = self.execution_context[execution_id]["contract"]

        # 验证交付物完整性
        await self._validate_deliverables(execution_id, response)

        # 保存交付物文件
        await self._save_deliverables(execution_id, response)

        # 执行自检
        await self._run_self_check(execution_id, response)

        logger.info(f"执行后验证完成: {execution_id}")

    async def _validate_deliverables(self, execution_id: str, response: Dict[str, Any]):
        """验证交付物完整性"""
        contract = self.execution_context[execution_id]["contract"]
        expected_deliverables = {d["path"]: d for d in contract["deliverables"]}

        # 检查响应中的交付物
        response_deliverables = self._extract_deliverables_from_response(response)

        missing_deliverables = []
        for expected_path, expected_deliverable in expected_deliverables.items():
            if expected_path not in response_deliverables:
                missing_deliverables.append(expected_path)

        if missing_deliverables:
            issue = {
                "type": "incomplete_deliverables",
                "severity": "high",
                "message": f"缺少交付物: {missing_deliverables}",
                "missing_items": missing_deliverables
            }
            self.execution_context[execution_id]["violations"].append(issue)

    def _extract_deliverables_from_response(self, response: Dict[str, Any]) -> Dict[str, Dict]:
        """从响应中提取交付物"""
        deliverables = {}

        # 尝试从不同字段提取交付物
        for key in ["design_deliverables", "code_deliverables", "deliverables"]:
            if key in response:
                for item in response[key]:
                    if "path" in item:
                        deliverables[item["path"]] = item

        return deliverables

    async def _save_deliverables(self, execution_id: str, response: Dict[str, Any]):
        """保存交付物文件"""
        logger.info(f"保存交付物文件: {execution_id}")

        deliverables = self._extract_deliverables_from_response(response)

        for path, deliverable in deliverables.items():
            try:
                # 确保目录存在
                os.makedirs(os.path.dirname(path), exist_ok=True)

                # 写入文件
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(deliverable.get("content", ""))

                logger.info(f"文件已保存: {path}")

                # 记录到执行上下文
                self.execution_context[execution_id]["deliverables"].append({
                    "path": path,
                    "size": len(deliverable.get("content", "")),
                    "type": deliverable.get("type", "unknown")
                })

            except Exception as e:
                logger.error(f"保存文件失败 {path}: {str(e)}")

                violation = {
                    "type": "file_save_error",
                    "severity": "medium",
                    "message": f"无法保存文件 {path}: {str(e)}",
                    "file_path": path
                }
                self.execution_context[execution_id]["violations"].append(violation)

    async def _run_self_check(self, execution_id: str, response: Dict[str, Any]):
        """运行自检"""
        logger.info(f"运行自检: {execution_id}")

        contract = self.execution_context[execution_id]["contract"]
        violations = []

        # 检查自检结果
        if "self_check" in response:
            self_check = response["self_check"]

            if not self_check.get("constraints_satisfied", False):
                violations.extend([
                    {
                        "type": "constraint_violation",
                        "severity": "high",
                        "message": issue
                    }
                    for issue in self_check.get("violations", [])
                ])

        # 检查违规模式
        for deliverable in self.execution_context[execution_id]["deliverables"]:
            await self._check_deliverable_violations(execution_id, deliverable["path"])

        self.execution_context[execution_id]["violations"].extend(violations)

    async def _check_deliverable_violations(self, execution_id: str, file_path: str):
        """检查交付物违规"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 检查禁止模式
            contract = self.execution_context[execution_id]["contract"]
            forbidden_patterns = contract.get("constraints", {}).get("forbidden_patterns", [])

            for pattern in forbidden_patterns:
                if pattern.lower() in content.lower():
                    violation = {
                        "type": "forbidden_pattern",
                        "severity": "high",
                        "message": f"文件包含禁止模式: {pattern}",
                        "file_path": file_path,
                        "pattern": pattern
                    }
                    self.execution_context[execution_id]["violations"].append(violation)

        except Exception as e:
            logger.error(f"检查文件违规失败 {file_path}: {str(e)}")

    def _generate_execution_summary(self, execution_id: str) -> Dict[str, Any]:
        """生成执行摘要"""
        context = self.execution_context[execution_id]

        start_time = context["start_time"]
        end_time = context.get("end_time", datetime.now())
        duration = (end_time - start_time).total_seconds()

        return {
            "execution_id": execution_id,
            "status": context["status"],
            "duration_seconds": duration,
            "deliverables_count": len(context["deliverables"]),
            "violations_count": len(context["violations"]),
            "deliverables": context["deliverables"],
            "violations": context["violations"],
            "error": context.get("error"),
            "summary": {
                "success": context["status"] == "completed" and len(context["violations"]) == 0,
                "has_issues": len(context["violations"]) > 0,
                "needs_review": len(context["violations"]) > 0 or context["status"] != "completed"
            }
        }

async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="执行Claude任务")
    parser.add_argument("--contract", required=True, help="执行契约文件路径")
    parser.add_argument("--api-key", help="Claude API密钥")
    parser.add_argument("--output", help="执行结果输出路径")

    args = parser.parse_args()

    # 获取API密钥
    claude_api_key = args.api_key or os.getenv("CLAUDE_API_KEY")
    if not claude_api_key:
        print("❌ 错误: 请设置CLAUDE_API_KEY环境变量或使用--api-key参数")
        sys.exit(1)

    try:
        # 创建执行器
        executor = ClaudeExecutor(claude_api_key)

        # 执行契约
        print(f"🚀 开始执行契约: {args.contract}")
        result = await executor.execute_contract(args.contract)

        # 保存结果
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False, default=str)
            print(f"✅ 执行结果已保存到: {args.output}")

        # 显示摘要
        print(f"\n📊 执行摘要:")
        print(f"   执行ID: {result['execution_id']}")
        print(f"   状态: {result['status']}")
        print(f"   耗时: {result['duration_seconds']:.1f}秒")
        print(f"   交付物: {result['deliverables_count']}个")
        print(f"   违规: {result['violations_count']}个")
        print(f"   成功: {'✅' if result['summary']['success'] else '❌'}")
        print(f"   需要审核: {'是' if result['summary']['needs_review'] else '否'}")

        if result['violations']:
            print(f"\n⚠️  发现的违规:")
            for violation in result['violations']:
                print(f"   - {violation['severity']}: {violation['message']}")

    except Exception as e:
        print(f"❌ 执行失败: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    asyncio.run(main())