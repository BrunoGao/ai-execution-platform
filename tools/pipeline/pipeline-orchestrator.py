#!/usr/bin/env python3
"""
需求到Claude执行的完整流水线编排器
实现从原始需求到Claude可执行任务的全流程自动化
"""

import json
import yaml
import asyncio
import logging
import argparse
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class PipelineOrchestrator:
    """流水线编排器"""

    def __init__(self, workspace_dir: str = "."):
        self.workspace_dir = Path(workspace_dir)
        self.requirements_dir = self.workspace_dir / "requirements"
        self.parsed_dir = self.workspace_dir / "requirements" / "parsed"
        self.tasks_dir = self.workspace_dir / "development" / "tasks"
        self.contracts_dir = self.workspace_dir / "contracts"
        self.results_dir = self.workspace_dir / "results"
        self.reports_dir = self.workspace_dir / "reports"

        # 确保目录存在
        for directory in [self.parsed_dir, self.tasks_dir, self.contracts_dir, self.results_dir, self.reports_dir]:
            directory.mkdir(parents=True, exist_ok=True)

        # 初始化各个组件
        self.requirement_parser = None
        self.task_decomposer = None
        self.contract_generator = None
        self.claude_executor = None
        self.gatekeeper = None

    async def initialize_components(self):
        """初始化各个组件"""
        logger.info("初始化流水线组件...")

        # 导入并初始化需求解析器
        from tools.requirements_engine.requirement_parser import RequirementParser
        self.requirement_parser = RequirementParser()

        # 导入并初始化任务分解器
        from tools.task_generator.task_decomposer import TaskDecomposer
        self.task_decomposer = TaskDecomposer()

        # 导入并初始化契约生成器
        from tools.execution_engine.contract_generator import ExecutionContractGenerator
        self.contract_generator = ExecutionContractGenerator()

        # 导入并初始化Claude执行器
        from tools.execution_engine.claude_executor import ClaudeExecutor
        claude_api_key = os.getenv("CLAUDE_API_KEY")
        if not claude_api_key:
            raise ValueError("CLAUDE_API_KEY环境变量未设置")
        self.claude_executor = ClaudeExecutor(claude_api_key)

        # 导入并初始化Process Gatekeeper
        from tools.validators.process_gatekeeper import ProcessGatekeeper
        self.gatekeeper = ProcessGatekeeper()

    async def execute_full_pipeline(self,
                                   raw_requirement_file: str,
                                   options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """执行完整的流水线"""
        pipeline_id = f"PIPELINE-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        logger.info(f"开始执行流水线: {pipeline_id}")

        execution_result = {
            "pipeline_id": pipeline_id,
            "started_at": datetime.now().isoformat(),
            "stages": {},
            "final_result": None,
            "success": False
        }

        try:
            # 阶段1: 加载和验证原始需求
            logger.info("🔍 阶段1: 加载原始需求")
            raw_requirement = await self._load_raw_requirement(raw_requirement_file)
            execution_result["stages"]["load_requirement"] = {
                "status": "completed",
                "requirement_id": raw_requirement['requirement']['id'],
                "timestamp": datetime.now().isoformat()
            }

            # 阶段2: 智能需求解析
            logger.info("🧠 阶段2: 智能需求解析")
            parsed_requirement = await self._parse_requirement(raw_requirement)
            execution_result["stages"]["parse_requirement"] = {
                "status": "completed",
                "complexity_score": parsed_requirement.complexity_score,
                "confidence_score": parsed_requirement.confidence_score,
                "timestamp": datetime.now().isoformat()
            }

            # 阶段3: 任务智能分解
            logger.info("⚡ 阶段3: 任务智能分解")
            decomposition_result = await self._decompose_tasks(parsed_requirement)
            execution_result["stages"]["decompose_tasks"] = {
                "status": "completed",
                "task_count": len(decomposition_result.tasks),
                "total_hours": decomposition_result.total_estimate['total_hours'],
                "confidence_score": decomposition_result.confidence_score,
                "timestamp": datetime.now().isoformat()
            }

            # 阶段4: 执行Claude任务
            logger.info("🤖 阶段4: 执行Claude任务")
            execution_results = await self._execute_claude_tasks(decomposition_result.tasks, options)
            execution_result["stages"]["execute_tasks"] = {
                "status": "completed",
                "total_tasks": len(decomposition_result.tasks),
                "successful_tasks": len([r for r in execution_results if r.get("success", False)]),
                "timestamp": datetime.now().isoformat()
            }

            # 阶段5: 质量验证
            logger.info("🛡️ 阶段5: 质量验证")
            validation_results = await self._validate_executions(decomposition_result.tasks, execution_results)
            execution_result["stages"]["validation"] = {
                "status": "completed",
                "validation_passed": len([v for v in validation_results if v.get("valid", False)]),
                "total_validations": len(validation_results),
                "timestamp": datetime.now().isoformat()
            }

            # 生成最终报告
            execution_result["final_result"] = self._generate_final_report(
                raw_requirement,
                parsed_requirement,
                decomposition_result,
                execution_results,
                validation_results
            )
            execution_result["success"] = True
            execution_result["completed_at"] = datetime.now().isoformat()

            logger.info(f"✅ 流水线执行成功: {pipeline_id}")

        except Exception as e:
            logger.error(f"❌ 流水线执行失败: {str(e)}")
            execution_result["error"] = str(e)
            execution_result["completed_at"] = datetime.now().isoformat()
            execution_result["success"] = False

        # 保存执行报告
        report_file = self.reports_dir / f"{pipeline_id}-report.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(execution_result, f, indent=2, ensure_ascii=False, default=str)

        logger.info(f"📊 执行报告已保存: {report_file}")

        return execution_result

    async def _load_raw_requirement(self, raw_requirement_file: str) -> Dict[str, Any]:
        """加载原始需求"""
        logger.info(f"加载原始需求: {raw_requirement_file}")

        if not os.path.exists(raw_requirement_file):
            raise FileNotFoundError(f"原始需求文件不存在: {raw_requirement_file}")

        with open(raw_requirement_file, 'r', encoding='utf-8') as f:
            if raw_requirement_file.endswith('.yaml') or raw_requirement_file.endswith('.yml'):
                raw_requirement = yaml.safe_load(f)
            else:
                raw_requirement = json.load(f)

        # 验证原始需求格式
        required_fields = ['requirement', 'raw_content']
        for field in required_fields:
            if field not in raw_requirement:
                raise ValueError(f"原始需求缺少必需字段: {field}")

        return raw_requirement

    async def _parse_requirement(self, raw_requirement: dict) -> Any:
        """解析需求"""
        logger.info("解析需求...")

        parsed_requirement = await self.requirement_parser.parse_requirement(raw_requirement)

        # 保存解析结果
        parsed_file = self.parsed_dir / f"{parsed_requirement.requirement_id}-parsed.json"
        self.requirement_parser.save_parsed_requirement(parsed_requirement, str(parsed_file))

        logger.info(f"需求解析完成: 复杂度={parsed_requirement.complexity_score:.1f}, 置信度={parsed_requirement.confidence_score:.1%}")

        return parsed_requirement

    async def _decompose_tasks(self, parsed_requirement: dict) -> Any:
        """分解任务"""
        logger.info("分解任务...")

        # 加载系统契约（如果存在）
        system_contract = None
        system_contract_file = self.workspace_dir / "architecture" / "system-contract.yaml"
        if system_contract_file.exists():
            with open(system_contract_file, 'r', encoding='utf-8') as f:
                system_contract = yaml.safe_load(f)

        # 执行任务分解
        decomposition_result = await self.task_decomposer.decompose_requirement(
            parsed_requirement.__dict__,
            system_contract
        )

        # 保存分解结果
        tasks_file = self.tasks_dir / f"{parsed_requirement.requirement_id}-tasks.json"
        self.task_decomposer.save_decomposition_result(decomposition_result, str(tasks_file))

        logger.info(f"任务分解完成: 生成{len(decomposition_result.tasks)}个任务")

        return decomposition_result

    async def _execute_claude_tasks(self, tasks: List[Any], options: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """执行Claude任务"""
        logger.info(f"执行{len(tasks)}个Claude任务...")

        execution_results = []

        # 选项默认值
        if options is None:
            options = {
                "parallel_execution": False,
                "max_concurrent": 3,
                "skip_failed": False
            }

        if options.get("parallel_execution", False):
            # 并行执行
            semaphore = asyncio.Semaphore(options.get("max_concurrent", 3))

            async def execute_single_task(task):
                async with semaphore:
                    return await self._execute_single_task(task)

            tasks_to_execute = [execute_single_task(task) for task in tasks]
            execution_results = await asyncio.gather(*tasks_to_execute, return_exceptions=True)
        else:
            # 顺序执行
            for task in tasks:
                try:
                    result = await self._execute_single_task(task)
                    execution_results.append(result)
                except Exception as e:
                    logger.error(f"任务执行失败 {task.task_id}: {str(e)}")
                    if not options.get("skip_failed", False):
                        raise
                    execution_results.append({
                        "task_id": task.task_id,
                        "success": False,
                        "error": str(e)
                    })

        successful_count = len([r for r in execution_results if r.get("success", False)])
        logger.info(f"Claude任务执行完成: {successful_count}/{len(tasks)} 成功")

        return execution_results

    async def _execute_single_task(self, task: Any) -> Dict[str, Any]:
        """执行单个Claude任务"""
        logger.info(f"执行任务: {task.task_id}")

        try:
            # 生成执行契约
            contract = self.contract_generator.generate_contract(
                requirement_id=task.requirement_id,
                phase=task.task_type.value,
                mode="development",
                work_item_id=task.task_id
            )

            # 添加任务特定的交付物和约束
            contract["deliverables"] = [
                {
                    "path": d.path,
                    "type": d.type,
                    "description": d.description
                }
                for d in task.deliverables
            ]
            contract["constraints"] = task.constraints
            contract["quality_gates"] = task.quality_gates

            # 保存执行契约
            contract_file = self.contracts_dir / f"{task.task_id}-contract.json"
            with open(contract_file, 'w', encoding='utf-8') as f:
                json.dump(contract, f, indent=2, ensure_ascii=False)

            # 执行Claude任务
            execution_result = await self.claude_executor.execute_contract(str(contract_file))

            # 保存执行结果
            result_file = self.results_dir / f"{task.task_id}-result.json"
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(execution_result, f, indent=2, ensure_ascii=False, default=str)

            logger.info(f"任务执行成功: {task.task_id}")

            return {
                "task_id": task.task_id,
                "success": True,
                "execution_time": execution_result.get("duration_seconds", 0),
                "deliverables_count": len(execution_result.get("deliverables", [])),
                "violations_count": len(execution_result.get("violations", [])),
                "contract_file": str(contract_file),
                "result_file": str(result_file)
            }

        except Exception as e:
            logger.error(f"任务执行失败 {task.task_id}: {str(e)}")
            return {
                "task_id": task.task_id,
                "success": False,
                "error": str(e)
            }

    async def _validate_executions(self, tasks: List[Any], execution_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """验证执行结果"""
        logger.info("验证执行结果...")

        validation_results = []

        for task, execution_result in zip(tasks, execution_results):
            if not execution_result.get("success", False):
                continue

            try:
                contract_file = execution_result.get("contract_file")
                result_file = execution_result.get("result_file")

                if contract_file and result_file and os.path.exists(result_file):
                    # 运行Process Gatekeeper验证
                    validation_result = await self.gatekeeper.validate_execution(
                        contract_file,
                        result_file
                    )

                    # 保存验证报告
                    validation_file = self.reports_dir / f"{task.task_id}-validation.json"
                    with open(validation_file, 'w', encoding='utf-8') as f:
                        json.dump(validation_result.__dict__, f, indent=2, ensure_ascii=False, default=str)

                    validation_results.append({
                        "task_id": task.task_id,
                        "valid": validation_result.valid,
                        "violations_count": len(validation_result.violations),
                        "validation_file": str(validation_file)
                    })

            except Exception as e:
                logger.error(f"验证失败 {task.task_id}: {str(e)}")
                validation_results.append({
                    "task_id": task.task_id,
                    "valid": False,
                    "error": str(e)
                })

        passed_count = len([v for v in validation_results if v.get("valid", False)])
        logger.info(f"验证完成: {passed_count}/{len(validation_results)} 通过")

        return validation_results

    def _generate_final_report(self,
                             raw_requirement: dict,
                             parsed_requirement: Any,
                             decomposition_result: Any,
                             execution_results: List[Dict[str, Any]],
                             validation_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成最终报告"""
        logger.info("生成最终报告...")

        # 统计数据
        total_tasks = len(decomposition_result.tasks)
        successful_tasks = len([r for r in execution_results if r.get("success", False)])
        passed_validations = len([v for v in validation_results if v.get("valid", False)])

        total_violations = sum(r.get("violations_count", 0) for r in execution_results)
        total_execution_time = sum(r.get("execution_time", 0) for r in execution_results)

        # 成功率计算
        execution_success_rate = successful_tasks / total_tasks if total_tasks > 0 else 0
        validation_pass_rate = passed_validations / len(validation_results) if validation_results else 0

        # 质量评估
        quality_score = 0
        if execution_success_rate > 0.9 and validation_pass_rate > 0.8:
            quality_score = min(100, (execution_success_rate + validation_pass_rate) * 50)
        else:
            quality_score = (execution_success_rate + validation_pass_rate) * 40

        return {
            "requirement_summary": {
                "id": raw_requirement['requirement']['id'],
                "title": raw_requirement['requirement']['title'],
                "priority": raw_requirement['requirement'].get('priority', 'unknown')
            },
            "execution_metrics": {
                "total_tasks": total_tasks,
                "successful_tasks": successful_tasks,
                "execution_success_rate": execution_success_rate,
                "validation_pass_rate": validation_pass_rate,
                "total_violations": total_violations,
                "total_execution_time_minutes": total_execution_time / 60,
                "quality_score": quality_score
            },
            "task_breakdown": {
                task_type: len([t for t in decomposition_result.tasks if t.task_type.value == task_type])
                for task_type in set(t.task_type.value for t in decomposition_result.tasks)
            },
            "deliverables_summary": {
                "total_deliverables": sum(len(t.deliverables) for t in decomposition_result.tasks),
                "files_generated": sum(r.get("deliverables_count", 0) for r in execution_results if r.get("success", False))
            },
            "risk_assessment": decomposition_result.risk_assessment,
            "recommendations": self._generate_recommendations(
                execution_success_rate,
                validation_pass_rate,
                total_violations,
                decomposition_result
            ),
            "next_steps": self._generate_next_steps(execution_results, validation_results)
        }

    def _generate_recommendations(self,
                                execution_success_rate: float,
                                validation_pass_rate: float,
                                total_violations: int,
                                decomposition_result: Any) -> List[str]:
        """生成改进建议"""
        recommendations = []

        if execution_success_rate < 0.8:
            recommendations.append("Claude执行成功率偏低，建议优化Prompt模板和任务定义")

        if validation_pass_rate < 0.7:
            recommendations.append("质量验证通过率较低，建议加强代码质量标准审查")

        if total_violations > 0:
            recommendations.append(f"发现{total_violations}个违规，建议分析违规模式并改进约束规则")

        if decomposition_result.confidence_score < 0.8:
            recommendations.append("需求分解置信度偏低，建议提供更详细的需求描述")

        if decomposition_result.risk_assessment.get("schedule_risks"):
            recommendations.append("存在进度风险，建议优化任务依赖关系或增加资源投入")

        return recommendations

    def _generate_next_steps(self, execution_results: List[Dict[str, Any]], validation_results: List[Dict[str, Any]]) -> List[str]:
        """生成后续步骤"""
        next_steps = []

        # 检查失败的执行结果
        failed_tasks = [r for r in execution_results if not r.get("success", False)]
        if failed_tasks:
            next_steps.append(f"重新执行失败的{len(failed_tasks)}个任务")

        # 检查未通过验证的任务
        failed_validations = [v for v in validation_results if not v.get("valid", False)]
        if failed_validations:
            next_steps.append(f"修复{len(failed_validations)}个验证失败的问题")

        # 检查需要人工审核的任务
        tasks_needing_review = []
        for v in validation_results:
            if v.get("violations_count", 0) > 0:
                tasks_needing_review.append(v["task_id"])

        if tasks_needing_review:
            next_steps.append(f"对{len(tasks_needing_review)}个任务进行人工审核")

        if not failed_tasks and not failed_validations:
            next_steps.append("准备部署到测试环境")
            next_steps.append("开始下一轮需求开发")

        return next_steps

    async def execute_stage(self, stage_name: str, input_data: Any, **kwargs) -> Any:
        """执行单个阶段（用于调试和分段执行）"""
        logger.info(f"执行阶段: {stage_name}")

        if stage_name == "parse_requirement":
            return await self._parse_requirement(input_data)
        elif stage_name == "decompose_tasks":
            return await self._decompose_tasks(input_data)
        elif stage_name == "execute_tasks":
            return await self._execute_claude_tasks(input_data, kwargs.get("options"))
        else:
            raise ValueError(f"未知阶段: {stage_name}")

async def main():
    """主函数"""
    import os
    import argparse

    parser = argparse.ArgumentParser(description="需求到Claude执行流水线编排器")
    parser.add_argument("--requirement", required=True, help="原始需求文件路径")
    parser.add_argument("--workspace", default=".", help="工作目录路径")
    parser.add_argument("--parallel", action="store_true", help="并行执行任务")
    parser.add_argument("--max-concurrent", type=int, default=3, help="最大并发数")
    parser.add_argument("--skip-failed", action="store_true", help="跳过失败的任务")
    parser.add_argument("--stage", help="只执行指定阶段 (parse_requirement|decompose_tasks|execute_tasks)")
    parser.add_argument("--stage-input", help="阶段输入文件路径")

    args = parser.parse_args()

    try:
        # 初始化编排器
        orchestrator = PipelineOrchestrator(args.workspace)
        await orchestrator.initialize_components()

        if args.stage:
            # 执行单个阶段
            with open(args.stage_input, 'r', encoding='utf-8') as f:
                input_data = json.load(f) if args.stage_input.endswith('.json') else yaml.safe_load(f)

            options = {
                "parallel_execution": args.parallel,
                "max_concurrent": args.max_concurrent,
                "skip_failed": args.skip_failed
            }

            result = await orchestrator.execute_stage(args.stage, input_data, **options)

            # 保存阶段结果
            output_file = f"stage-{args.stage}-result.json"
            with open(output_file, 'w', encoding='utf-8') as f:
                if hasattr(result, '__dict__'):
                    json.dump(result.__dict__, f, indent=2, ensure_ascii=False, default=str)
                else:
                    json.dump(result, f, indent=2, ensure_ascii=False, default=str)

            print(f"✅ 阶段 {args.stage} 执行完成，结果保存到: {output_file}")

        else:
            # 执行完整流水线
            options = {
                "parallel_execution": args.parallel,
                "max_concurrent": args.max_concurrent,
                "skip_failed": args.skip_failed
            }

            result = await orchestrator.execute_full_pipeline(args.requirement, options)

            # 显示执行摘要
            print(f"\n🎉 流水线执行完成!")
            print(f"   流水线ID: {result['pipeline_id']}")
            print(f"   执行状态: {'✅ 成功' if result['success'] else '❌ 失败'}")

            if result.get('final_result'):
                metrics = result['final_result']['execution_metrics']
                print(f"   任务总数: {metrics['total_tasks']}")
                print(f"   成功任务: {metrics['successful_tasks']}")
                print(f"   执行成功率: {metrics['execution_success_rate']:.1%}")
                print(f"   验证通过率: {metrics['validation_pass_rate']:.1%}")
                print(f"   质量评分: {metrics['quality_score']:.1f}/100")

                if result['final_result']['recommendations']:
                    print(f"\n💡 改进建议:")
                    for rec in result['final_result']['recommendations']:
                        print(f"   - {rec}")

                if result['final_result']['next_steps']:
                    print(f"\n📋 后续步骤:")
                    for step in result['final_result']['next_steps']:
                        print(f"   - {step}")

    except Exception as e:
        print(f"❌ 执行失败: {str(e)}")
        return 1

    return 0

if __name__ == "__main__":
    import os
    exit(asyncio.run(main()))