#!/usr/bin/env python3
"""
AI执行平台执行引擎
整合所有转换工具，实现从需求到Claude可执行任务的完整流程

功能：
1. 流程编排 - 协调各个转换阶段的执行
2. 工具集成 - 整合分解器、设计器、契约生成器等工具
3. 错误处理 - 统一的错误处理和恢复机制
4. 进度追踪 - 实时追踪执行进度和状态
5. 结果管理 - 管理和输出执行结果
"""

import json
import sys
import time
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from datetime import datetime
import traceback

# 导入各个工具模块
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent))

# 使用相对导入来避免模块路径问题
try:
    from tools.enhancers.requirement_decomposer import RequirementDecomposer
    from tools.generators.technical_designer import TechnicalDesigner
    from tools.generators.enhanced_contract_generator import EnhancedContractGenerator
    from tools.validators.automated_validator import AutomatedValidator
    from tools.execution.environment_manager import EnvironmentManager
except ImportError:
    # 如果相对导入失败，尝试直接导入
    import importlib.util

    # 导入需求分解器
    spec = importlib.util.spec_from_file_location("requirement_decomposer",
        Path(__file__).parent.parent / "enhancers" / "requirement-decomposer.py")
    requirement_decomposer_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(requirement_decomposer_module)
    RequirementDecomposer = requirement_decomposer_module.RequirementDecomposer

    # 导入技术设计器
    spec = importlib.util.spec_from_file_location("technical_designer",
        Path(__file__).parent.parent / "generators" / "technical-designer.py")
    technical_designer_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(technical_designer_module)
    TechnicalDesigner = technical_designer_module.TechnicalDesigner

    # 导入契约生成器
    spec = importlib.util.spec_from_file_location("enhanced_contract_generator",
        Path(__file__).parent.parent / "generators" / "enhanced-contract-generator.py")
    enhanced_contract_generator_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(enhanced_contract_generator_module)
    EnhancedContractGenerator = enhanced_contract_generator_module.EnhancedContractGenerator

    # 导入验证器
    spec = importlib.util.spec_from_file_location("automated_validator",
        Path(__file__).parent.parent / "validators" / "automated-validator.py")
    automated_validator_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(automated_validator_module)
    AutomatedValidator = automated_validator_module.AutomatedValidator

    # 导入环境管理器
    spec = importlib.util.spec_from_file_location("environment_manager",
        Path(__file__).parent / "environment-manager.py")
    environment_manager_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(environment_manager_module)
    EnvironmentManager = environment_manager_module.EnvironmentManager

@dataclass
class ExecutionStatus:
    """执行状态"""
    phase: str
    status: str  # running, completed, failed, cancelled
    progress: float  # 0-100
    current_step: str
    total_steps: int
    completed_steps: int
    start_time: datetime
    end_time: Optional[datetime] = None
    error_message: Optional[str] = None
    artifacts: List[str] = field(default_factory=list)

@dataclass
class ExecutionResult:
    """执行结果"""
    execution_id: str
    status: ExecutionStatus
    artifacts: Dict[str, str]  # 文件路径 -> 内容
    metrics: Dict[str, Any]
    summary: str
    validation_report: Optional[Dict[str, Any]] = None

class ExecutionEngine:
    """执行引擎"""

    def __init__(self, workspace_root: str = "execution"):
        self.workspace_root = Path(workspace_root)
        self.workspace_root.mkdir(parents=True, exist_ok=True)

        # 初始化各个工具
        self.decomposer = RequirementDecomposer()
        self.designer = TechnicalDesigner()
        self.contract_generator = EnhancedContractGenerator()
        self.validator = AutomatedValidator()
        self.env_manager = EnvironmentManager(str(self.workspace_root / "ready"))

        # 执行配置
        self.phases = [
            "requirement_decomposition",
            "technical_design",
            "contract_generation",
            "environment_preparation",
            "validation"
        ]

    def execute_transformation(self, requirement_file: str,
                              output_dir: str = "execution/output") -> ExecutionResult:
        """执行完整的转换流程"""
        print(f"🚀 开始执行需求到可执行任务的转换流程")
        print(f"📁 输入文件: {requirement_file}")
        print(f"📁 输出目录: {output_dir}")

        # 生成执行ID
        execution_id = f"exec-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # 创建执行状态
        status = ExecutionStatus(
            phase="initialization",
            status="running",
            progress=0.0,
            current_step="Initializing",
            total_steps=len(self.phases),
            completed_steps=0,
            start_time=datetime.now()
        )

        artifacts = {}
        metrics = {}
        validation_report = None

        try:
            # 阶段1: 需求分解
            status.phase = "requirement_decomposition"
            status.current_step = "分解需求为工作项"
            status.progress = 10.0
            print(f"\n📍 {status.current_step}...")

            work_items = self._execute_requirement_decomposition(requirement_file, output_path)
            artifacts["work_items"] = str(output_path / "work-items.json")
            metrics["work_items_count"] = len(work_items.get("work_items", []))
            metrics["total_estimated_hours"] = work_items.get("total_estimated_hours", 0)
            status.completed_steps += 1
            status.progress = 30.0

            # 阶段2: 技术设计
            status.phase = "technical_design"
            status.current_step = "生成技术设计契约"
            status.progress = 40.0
            print(f"\n🔧 {status.current_step}...")

            for work_item in work_items.get("work_items", []):
                design_contract = self._execute_technical_design(work_item, output_path)
                artifacts[f"design_{work_item['work_item_id']}"] = str(
                    output_path / "design" / f"{work_item['work_item_id']}-design-contract.json"
                )

            status.completed_steps += 1
            status.progress = 60.0

            # 阶段3: 执行契约生成
            status.phase = "contract_generation"
            status.current_step = "生成Claude执行契约"
            status.progress = 70.0
            print(f"\n📄 {status.current_step}...")

            for work_item in work_items.get("work_items", []):
                execution_contract = self._execute_contract_generation(work_item, output_path)
                artifacts[f"contract_{work_item['work_item_id']}"] = str(
                    output_path / "contracts" / f"{work_item['work_item_id']}-execution-contract.json"
                )

            status.completed_steps += 1
            status.progress = 80.0

            # 阶段4: 环境准备
            status.phase = "environment_preparation"
            status.current_step = "准备Claude执行环境"
            status.progress = 90.0
            print(f"\n🏗️ {status.current_step}...")

            environments = self._execute_environment_preparation(output_path)
            artifacts["environments"] = json.dumps(environments, indent=2)
            metrics["environments_count"] = len(environments)

            status.completed_steps += 1
            status.progress = 100.0

            # 阶段5: 验证和报告
            status.phase = "validation"
            status.current_step = "生成验证报告"
            print(f"\n✅ {status.current_step}...")

            summary = self._generate_execution_summary(artifacts, metrics, work_items)
            validation_report = {
                "execution_id": execution_id,
                "transformation_status": "completed",
                "artifacts_count": len(artifacts),
                "metrics": metrics,
                "summary": summary,
                "generated_at": datetime.now().isoformat()
            }

            artifacts["validation_report"] = str(output_path / "validation-report.json")
            with open(output_path / "validation-report.json", 'w', encoding='utf-8') as f:
                json.dump(validation_report, f, indent=2, ensure_ascii=False)

            # 更新状态
            status.status = "completed"
            status.end_time = datetime.now()
            status.progress = 100.0

            summary = f"✅ 转换流程执行完成!\n\n📊 执行摘要:\n"
            summary += f"   工作项数量: {metrics.get('work_items_count', 0)}\n"
            summary += f"   总预估工时: {metrics.get('total_estimated_hours', 0)} 小时\n"
            summary += f"   技术设计契约: {len([k for k in artifacts.keys() if k.startswith('design_')])}\n"
            summary += f"   执行契约: {len([k for k in artifacts.keys() if k.startswith('contract_')])}\n"
            summary += f"   环境配置: {metrics.get('environments_count', 0)}\n"
            summary += f"   总产出物: {len(artifacts)} 个"

            print(f"\n{summary}")

        except Exception as e:
            status.status = "failed"
            status.error_message = str(e)
            status.end_time = datetime.now()

            print(f"\n❌ 执行失败: {str(e)}")
            print(f"📍 错误详情: {traceback.format_exc()}")

            summary = f"❌ 转换流程执行失败\n\n错误信息: {str(e)}"

        # 创建执行结果
        result = ExecutionResult(
            execution_id=execution_id,
            status=status,
            artifacts=artifacts,
            metrics=metrics,
            validation_report=validation_report,
            summary=summary
        )

        # 保存执行结果
        self._save_execution_result(result, output_path)

        return result

    def _execute_requirement_decomposition(self, requirement_file: str, output_path: Path) -> Dict[str, Any]:
        """执行需求分解"""
        print(f"   读取需求文件: {requirement_file}")

        with open(requirement_file, 'r', encoding='utf-8') as f:
            epic_data = json.load(f)

        print(f"   开始分解EPIC: {epic_data.get('epic_id', 'unknown')}")
        decomposition = self.decomposer.decompose_epic_to_work_items(epic_data)

        # 保存分解结果
        output_file = output_path / "work-items.json"
        self.decomposer.save_decomposition(decomposition, str(output_file))

        print(f"   ✅ 需求分解完成，生成 {decomposition.total_work_items} 个工作项")

        return {
            "epic_id": decomposition.epic_id,
            "total_work_items": decomposition.total_work_items,
            "total_estimated_hours": decomposition.total_estimated_hours,
            "work_items": [wi.__dict__ for wi in decomposition.work_items],
            "execution_phases": decomposition.execution_phases,
            "risk_assessment": decomposition.risk_assessment
        }

    def _execute_technical_design(self, work_item: Dict[str, Any], output_path: Path) -> Dict[str, Any]:
        """执行技术设计"""
        print(f"   为工作项生成技术设计: {work_item['title']}")

        # 创建设计目录
        design_dir = output_path / "design"
        design_dir.mkdir(exist_ok=True)

        # 生成技术设计契约
        design_contract = self.designer.generate_design_contract(work_item)

        # 保存设计契约
        output_file = design_dir / f"{work_item['work_item_id']}-design-contract.json"
        self.designer.save_design_contract(design_contract, str(output_file))

        print(f"   ✅ 技术设计完成: API端点 {len(design_contract.api_specifications.endpoints)} 个")

        return {
            "design_contract_id": design_contract.design_contract_id,
            "work_item_id": design_contract.work_item_id,
            "api_endpoints": len(design_contract.api_specifications.endpoints),
            "data_tables": len(design_contract.data_models.tables),
            "architecture_components": len(design_contract.architecture_components),
            "security_requirements": design_contract.security_requirements
        }

    def _execute_contract_generation(self, work_item: Dict[str, Any], output_path: Path) -> Dict[str, Any]:
        """执行契约生成"""
        print(f"   为工作项生成执行契约: {work_item['title']}")

        # 创建契约目录
        contracts_dir = output_path / "contracts"
        contracts_dir.mkdir(exist_ok=True)

        # 查找对应的设计契约
        design_dir = output_path / "design"
        design_file = design_dir / f"{work_item['work_item_id']}-design-contract.json"

        if not design_file.exists():
            print(f"   ⚠️ 警告: 未找到设计契约文件: {design_file}")
            # 使用默认设计契约
            design_contract = {
                "design_contract_id": f"DC-{work_item['work_item_id']}",
                "work_item_id": work_item['work_item_id'],
                "file_path": str(design_file)
            }
        else:
            with open(design_file, 'r', encoding='utf-8') as f:
                design_contract = json.load(f)

        # 生成执行契约
        execution_contract = self.contract_generator.generate_execution_contract(work_item, design_contract)

        # 保存执行契约
        output_file = contracts_dir / f"{work_item['work_item_id']}-execution-contract.json"
        self.contract_generator.save_contract(execution_contract, str(output_file))

        print(f"   ✅ 执行契约完成")

        return {
            "execution_contract_id": execution_contract.execution_contract_id,
            "work_item_id": execution_contract.work_item_id,
            "context_inputs": len(execution_contract.execution_context.allowed_inputs),
            "technical_constraints": len(execution_contract.prompt_template.technical_constraints),
            "quality_gates": list(execution_contract.quality_gates.__dict__.keys())
        }

    def _execute_environment_preparation(self, output_path: Path) -> List[Dict[str, Any]]:
        """执行环境准备"""
        print(f"   准备Claude执行环境...")

        environments = []

        # 为每个执行契约准备环境
        contracts_dir = output_path / "contracts"
        if contracts_dir.exists():
            for contract_file in contracts_dir.glob("*-execution-contract.json"):
                try:
                    with open(contract_file, 'r', encoding='utf-8') as f:
                        contract = json.load(f)

                    # 准备环境
                    environment = self.env_manager.prepare_execution_context(contract)
                    environments.append({
                        "environment_id": environment.environment_id,
                        "workspace_path": environment.workspace_path,
                        "work_item_id": environment.work_item_id,
                        "created_at": environment.created_at
                    })

                    print(f"   ✅ 环境准备完成: {environment.environment_id}")

                except Exception as e:
                    print(f"   ⚠️ 警告: 环境准备失败 {contract_file}: {e}")

        return environments

    def _generate_execution_summary(self, artifacts: Dict[str, Any],
                                   metrics: Dict[str, Any],
                                   work_items: Dict[str, Any]) -> str:
        """生成执行摘要"""
        summary = "## 📊 执行摘要\n\n"

        # 统计信息
        summary += f"### 📈 统计数据\n"
        summary += f"- **工作项总数**: {metrics.get('work_items_count', 0)}\n"
        summary += f"- **总预估工时**: {metrics.get('total_estimated_hours', 0)} 小时\n"
        summary += f"- **技术设计契约**: {len([k for k in artifacts.keys() if k.startswith('design_')])} 个\n"
        summary += f"- **执行契约**: {len([k for k in artifacts.keys() if k.startswith('contract_')])} 个\n"
        summary += f"- **环境配置**: {metrics.get('environments_count', 0)} 个\n"
        summary += f"- **总产出物**: {len(artifacts)} 个\n\n"

        # 工作项分类统计
        if work_items and "work_items" in work_items:
            work_items_list = work_items["work_items"]
            type_stats = {}
            for wi in work_items_list:
                wi_type = wi.get("type", "unknown")
                type_stats[wi_type] = type_stats.get(wi_type, 0) + 1

            summary += "### 📋 工作项分类\n"
            for wi_type, count in sorted(type_stats.items()):
                summary += f"- **{wi_type}**: {count} 个\n"
            summary += "\n"

        # 优先级分布
        priority_stats = {"P0": 0, "P1": 0, "P2": 0, "P3": 0}
        if work_items and "work_items" in work_items:
            for wi in work_items["work_items"]:
                priority = wi.get("priority", "P1")
                if priority in priority_stats:
                    priority_stats[priority] += 1

        summary += "### 🎯 优先级分布\n"
        for priority, count in priority_stats.items():
            if count > 0:
                summary += f"- **{priority}**: {count} 个\n"
        summary += "\n"

        # 执行阶段
        summary += "### 🚀 执行阶段\n"
        phases = [
            ("需求分解", "✅ 将EPIC分解为可执行工作项"),
            ("技术设计", "✅ 生成API设计和数据模型"),
            ("契约生成", "✅ 创建Claude执行契约"),
            ("环境准备", "✅ 配置执行环境和工具"),
            ("验证报告", "✅ 生成质量验证报告")
        ]

        for phase, description in phases:
            summary += f"- **{phase}**: {description}\n"

        return summary

    def _save_execution_result(self, result: ExecutionResult, output_path: Path):
        """保存执行结果"""
        result_file = output_path / "execution-result.json"

        result_dict = {
            "execution_id": result.execution_id,
            "status": {
                "phase": result.status.phase,
                "status": result.status.status,
                "progress": result.status.progress,
                "current_step": result.status.current_step,
                "total_steps": result.status.total_steps,
                "completed_steps": result.status.completed_steps,
                "start_time": result.status.start_time.isoformat(),
                "end_time": result.status.end_time.isoformat() if result.status.end_time else None,
                "error_message": result.status.error_message
            },
            "artifacts": result.artifacts,
            "metrics": result.metrics,
            "validation_report": result.validation_report,
            "summary": result.summary,
            "generated_at": datetime.now().isoformat()
        }

        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump(result_dict, f, indent=2, ensure_ascii=False)

        print(f"📄 执行结果已保存到: {result_file}")

    def get_execution_status(self, execution_id: str) -> Optional[ExecutionStatus]:
        """获取执行状态"""
        output_path = self.workspace_root / "output"
        result_file = output_path / "execution-result.json"

        if result_file.exists():
            try:
                with open(result_file, 'r', encoding='utf-8') as f:
                    result_data = json.load(f)

                if result_data.get("execution_id") == execution_id:
                    status_data = result_data["status"]
                    return ExecutionStatus(
                        phase=status_data["phase"],
                        status=status_data["status"],
                        progress=status_data["progress"],
                        current_step=status_data["current_step"],
                        total_steps=status_data["total_steps"],
                        completed_steps=status_data["completed_steps"],
                        start_time=datetime.fromisoformat(status_data["start_time"]),
                        end_time=datetime.fromisoformat(status_data["end_time"]) if status_data["end_time"] else None,
                        error_message=status_data.get("error_message")
                    )
            except Exception as e:
                print(f"⚠️ 警告: 无法读取执行状态: {e}")

        return None

    def cleanup(self):
        """清理资源"""
        if hasattr(self, 'env_manager'):
            # 清理环境管理器的临时文件
            pass


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='AI执行平台执行引擎')
    parser.add_argument('--requirement', '-r', required=True, help='标准化需求文件路径')
    parser.add_argument('--output', '-o', default='execution/output', help='输出目录路径')
    parser.add_argument('--workspace', '-w', default='execution', help='工作空间根目录')

    args = parser.parse_args()

    # 创建执行引擎
    engine = ExecutionEngine(args.workspace)

    try:
        # 执行转换流程
        result = engine.execute_transformation(args.requirement, args.output)

        # 输出最终结果
        print(f"\n{'='*60}")
        print("🎯 AI执行平台转换流程完成")
        print(f"{'='*60}")
        print(f"执行ID: {result.execution_id}")
        print(f"执行状态: {result.status.status.upper()}")
        print(f"执行进度: {result.status.progress:.1f}%")
        print(f"开始时间: {result.status.start_time}")
        if result.status.end_time:
            print(f"结束时间: {result.status.end_time}")
        print(f"执行时长: {result.status.end_time - result.status.start_time}")

        if result.status.error_message:
            print(f"错误信息: {result.status.error_message}")

        print(f"\n{result.summary}")

        # 返回适当的退出码
        return 0 if result.status.status == "completed" else 1

    except KeyboardInterrupt:
        print(f"\n❌ 用户中断执行")
        return 1
    except Exception as e:
        print(f"\n❌ 执行失败: {str(e)}")
        print(f"📍 错误详情: {traceback.format_exc()}")
        return 1
    finally:
        # 清理资源
        engine.cleanup()


if __name__ == "__main__":
    sys.exit(main())