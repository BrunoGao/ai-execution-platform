#!/usr/bin/env python3
"""
Claude执行契约生成器
根据需求文档和流程标准自动生成Execution Contract
"""

import json
import os
import sys
import uuid
import argparse
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

class ExecutionContractGenerator:
    """执行契约生成器"""

    def __init__(self, docs_root: str = "docs"):
        self.docs_root = Path(docs_root)
        self.process_standard = self.docs_root / "process" / "development-standards.md"
        self.requirements_dir = self.docs_root / "requirements"
        self.templates_dir = Path("tools/templates")

    def generate_contract(self,
                         requirement_id: str,
                         phase: str,
                         mode: str,
                         work_item_id: Optional[str] = None,
                         custom_config: Optional[Dict] = None) -> Dict[str, Any]:
        """生成执行契约"""

        # 验证输入参数
        self._validate_inputs(requirement_id, phase, mode)

        # 生成基础契约结构
        contract = {
            "execution_id": self._generate_execution_id(),
            "phase": phase,
            "mode": mode,
            "requirement_id": requirement_id,
            "work_item_id": work_item_id or self._generate_work_item_id(),
            "process_standard": str(self.process_standard),
            "context": self._build_context(requirement_id, phase),
            "quality_gates": self._build_quality_gates(phase, mode),
            "deliverables": self._build_deliverables(phase, mode, requirement_id),
            "constraints": self._build_constraints(phase, mode),
            "verification": self._build_verification(phase),
            "execution_config": self._build_execution_config(mode),
            "metadata": self._build_metadata()
        }

        # 应用自定义配置
        if custom_config:
            contract = self._merge_config(contract, custom_config)

        # 验证生成的契约
        self._validate_contract(contract)

        return contract

    def _generate_execution_id(self) -> str:
        """生成执行ID"""
        year = datetime.now().year
        sequence = str(uuid.uuid4())[:4].upper()
        return f"EXE-{year}-{sequence}"

    def _generate_work_item_id(self) -> str:
        """生成工作项ID"""
        year = datetime.now().year
        sequence = str(uuid.uuid4())[:4].upper()
        return f"WI-{year}-{sequence}"

    def _validate_inputs(self, requirement_id: str, phase: str, mode: str):
        """验证输入参数"""
        valid_phases = ["requirement", "design", "development", "testing", "review"]
        valid_modes = ["design", "development", "review", "optimization"]

        if phase not in valid_phases:
            raise ValueError(f"无效的阶段: {phase}. 有效值: {valid_phases}")

        if mode not in valid_modes:
            raise ValueError(f"无效的模式: {mode}. 有效值: {valid_modes}")

        # 验证阶段和模式的兼容性
        if not self._is_phase_mode_compatible(phase, mode):
            raise ValueError(f"阶段 {phase} 与模式 {mode} 不兼容")

    def _is_phase_mode_compatible(self, phase: str, mode: str) -> bool:
        """检查阶段和模式是否兼容"""
        compatibility = {
            "requirement": ["design"],
            "design": ["design"],
            "development": ["development"],
            "testing": ["review"],
            "review": ["review", "optimization"]
        }
        return mode in compatibility.get(phase, [])

    def _build_context(self, requirement_id: str, phase: str) -> Dict[str, Any]:
        """构建执行上下文"""
        return {
            "project_name": "LJWX-Stock AI执行平台",
            "tech_stack": self._get_tech_stack(),
            "standards": self._get_development_standards(),
            "related_docs": self._get_related_docs(requirement_id, phase)
        }

    def _get_tech_stack(self) -> List[str]:
        """获取技术栈"""
        return [
            "FastAPI",
            "SQLAlchemy",
            "PostgreSQL",
            "Vue3",
            "TypeScript",
            "Docker",
            "Redis"
        ]

    def _get_development_standards(self) -> List[str]:
        """获取开发标准"""
        return [
            "企业级代码规范",
            "安全编码标准",
            "性能优化指南",
            "测试驱动开发",
            "CI/CD自动化"
        ]

    def _get_related_docs(self, requirement_id: str, phase: str) -> List[str]:
        """获取相关文档路径"""
        docs = []

        # 基础文档
        docs.extend([
            str(self.requirements_dir / "README.md"),
            str(self.process_standard)
        ])

        # 根据阶段添加特定文档
        if phase in ["design", "development"]:
            docs.extend([
                str(self.requirements_dir / "04-technical-specifications.md"),
                str(self.requirements_dir / "07-api-specification.md")
            ])

        if phase == "development":
            docs.extend([
                str(self.requirements_dir / "03-mvp-implementation-plan.md")
            ])

        return docs

    def _build_quality_gates(self, phase: str, mode: str) -> Dict[str, Any]:
        """构建质量门禁配置"""
        base_gates = {
            "required_gates": ["lint", "schema_validation"],
            "thresholds": {
                "quality_score": 80
            }
        }

        if mode == "development":
            base_gates.update({
                "required_gates": ["lint", "typecheck", "unit_test", "security_scan", "schema_validation"],
                "thresholds": {
                    "test_coverage": 80,
                    "quality_score": 85
                }
            })
        elif mode == "design":
            base_gates.update({
                "required_gates": ["schema_validation", "completeness_check"],
                "thresholds": {
                    "quality_score": 90
                }
            })
        elif mode == "review":
            base_gates.update({
                "required_gates": ["completeness_check", "accuracy_validation"],
                "thresholds": {
                    "quality_score": 85
                }
            })

        return base_gates

    def _build_deliverables(self, phase: str, mode: str, requirement_id: str) -> List[Dict[str, Any]]:
        """构建交付物清单"""

        if mode == "design":
            return [
                {
                    "path": f"docs/design/{requirement_id}-architecture.md",
                    "type": "doc",
                    "description": "系统架构设计文档"
                },
                {
                    "path": f"docs/design/{requirement_id}-api-spec.md",
                    "type": "doc",
                    "description": "API接口规范文档"
                }
            ]

        elif mode == "development":
            return [
                {
                    "path": "src/backend/services/user_service.py",
                    "type": "code",
                    "description": "用户服务实现"
                },
                {
                    "path": "tests/test_user_service.py",
                    "type": "test",
                    "description": "用户服务单元测试"
                },
                {
                    "path": "docs/api/user-service.md",
                    "type": "doc",
                    "description": "API文档"
                }
            ]

        elif mode == "review":
            return [
                {
                    "path": f"docs/review/{requirement_id}-review-report.md",
                    "type": "doc",
                    "description": "代码审核报告"
                }
            ]

        return []

    def _build_constraints(self, phase: str, mode: str) -> Dict[str, Any]:
        """构建约束条件"""
        base_constraints = {
            "forbidden_actions": [
                "修改需求文档",
                "跨阶段操作"
            ],
            "forbidden_patterns": [
                "eval(",
                "exec(",
                "hardcoded password",
                "console.log"
            ]
        }

        if mode == "design":
            base_constraints["forbidden_actions"].extend([
                "编写可执行代码",
                "生成配置文件"
            ])
        elif mode == "development":
            base_constraints["scope_limitations"] = {
                "allowed_directories": ["src/", "tests/", "docs/"],
                "forbidden_directories": ["docs/requirements/"],
                "max_file_size": 1024000  # 1MB
            }

        return base_constraints

    def _build_verification(self, phase: str) -> Dict[str, Any]:
        """构建验证配置"""
        return {
            "self_check_required": True,
            "peer_review_required": phase in ["development", "testing"],
            "reviewers": ["bruno.gao"] if phase == "development" else [],
            "auto_validation_rules": [
                {
                    "rule_name": "deliverable_exists",
                    "rule_type": "file_exists",
                    "parameters": {}
                },
                {
                    "rule_name": "schema_compliance",
                    "rule_type": "schema_validation",
                    "parameters": {}
                }
            ]
        }

    def _build_execution_config(self, mode: str) -> Dict[str, Any]:
        """构建执行配置"""
        base_config = {
            "timeout": 300,  # 5分钟
            "max_retries": 2,
            "model": "claude-3-sonnet-20240229",
            "temperature": 0.7
        }

        if mode == "design":
            base_config["temperature"] = 0.8  # 设计阶段需要更多创造性
        elif mode == "development":
            base_config["temperature"] = 0.3  # 开发阶段需要更精确

        return base_config

    def _build_metadata(self) -> Dict[str, Any]:
        """构建元数据"""
        return {
            "created_by": os.getenv("USER", "system"),
            "created_at": datetime.now().isoformat(),
            "version": "1.0.0",
            "tags": ["ai-execution", "claude", "process-driven"]
        }

    def _merge_config(self, base: Dict, custom: Dict) -> Dict:
        """合并自定义配置"""
        result = base.copy()
        for key, value in custom.items():
            if isinstance(value, dict) and key in result and isinstance(result[key], dict):
                result[key] = self._merge_config(result[key], value)
            else:
                result[key] = value
        return result

    def _validate_contract(self, contract: Dict[str, Any]):
        """验证契约完整性"""
        required_fields = [
            "execution_id", "phase", "mode", "requirement_id",
            "process_standard", "quality_gates", "deliverables",
            "constraints", "verification"
        ]

        missing_fields = [field for field in required_fields if field not in contract]
        if missing_fields:
            raise ValueError(f"契约缺少必需字段: {missing_fields}")

        # 验证格式
        if not contract["execution_id"].startswith("EXE-"):
            raise ValueError("执行ID格式错误")

        if not contract["deliverables"]:
            raise ValueError("必须至少定义一个交付物")

    def save_contract(self, contract: Dict[str, Any], output_path: Optional[str] = None):
        """保存契约到文件"""
        if not output_path:
            execution_id = contract["execution_id"]
            output_path = f"contracts/{execution_id}.json"

        # 确保目录存在
        os.makedirs(os.path.dirname(output_path), exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(contract, f, indent=2, ensure_ascii=False)

        print(f"✅ 执行契约已保存到: {output_path}")
        return output_path

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="生成Claude执行契约")
    parser.add_argument("--requirement-id", required=True, help="需求ID")
    parser.add_argument("--phase", required=True,
                       choices=["requirement", "design", "development", "testing", "review"],
                       help="执行阶段")
    parser.add_argument("--mode", required=True,
                       choices=["design", "development", "review", "optimization"],
                       help="Claude执行模式")
    parser.add_argument("--work-item-id", help="工作项ID")
    parser.add_argument("--output", help="输出文件路径")
    parser.add_argument("--config", help="自定义配置文件(JSON)")

    args = parser.parse_args()

    # 创建生成器
    generator = ExecutionContractGenerator()

    # 加载自定义配置
    custom_config = None
    if args.config:
        with open(args.config, 'r', encoding='utf-8') as f:
            custom_config = json.load(f)

    try:
        # 生成契约
        contract = generator.generate_contract(
            requirement_id=args.requirement_id,
            phase=args.phase,
            mode=args.mode,
            work_item_id=args.work_item_id,
            custom_config=custom_config
        )

        # 保存契约
        output_path = generator.save_contract(contract, args.output)

        # 显示契约摘要
        print(f"\n📋 执行契约摘要:")
        print(f"   执行ID: {contract['execution_id']}")
        print(f"   阶段: {contract['phase']}")
        print(f"   模式: {contract['mode']}")
        print(f"   需求ID: {contract['requirement_id']}")
        print(f"   交付物数量: {len(contract['deliverables'])}")
        print(f"   质量门禁: {', '.join(contract['quality_gates']['required_gates'])}")

    except Exception as e:
        print(f"❌ 生成契约失败: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()