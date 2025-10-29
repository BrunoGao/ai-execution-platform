#!/usr/bin/env python3
"""
任务智能分解引擎
基于复杂度的自适应任务分解
"""

import json
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum

class DecompositionStrategy(Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"

@dataclass
class TaskSuggestion:
    task_id: str
    title: str
    description: str
    type: str
    priority: str
    estimated_hours: int
    dependencies: List[str]
    deliverables: List[str]
    acceptance_criteria: List[str]

class TaskDecomposer:
    def __init__(self):
        # 任务类型映射
        self.task_type_mapping = {
            "登录": "auth",
            "权限": "auth",
            "认证": "auth",
            "接口": "api",
            "API": "api",
            "数据": "data",
            "数据库": "data",
            "前端": "frontend",
            "界面": "frontend",
            "测试": "testing",
            "部署": "deployment",
            "安全": "security"
        }

        # 策略配置
        self.strategy_config = {
            DecompositionStrategy.SIMPLE: {
                "max_tasks": 2,
                "task_size": "large",
                "detail_level": "low"
            },
            DecompositionStrategy.MODERATE: {
                "max_tasks": 5,
                "task_size": "medium",
                "detail_level": "medium"
            },
            DecompositionStrategy.COMPLEX: {
                "max_tasks": 8,
                "task_size": "small",
                "detail_level": "high"
            }
        }

    def decompose_requirement(self, req_file: str, output_dir: str,
                            strategy: str = "auto") -> List[TaskSuggestion]:
        """分解需求为任务"""
        # 读取解析后的需求文件
        req_data = self._read_requirement_file(req_file)

        # 确定分解策略
        complexity_score = req_data.get('complexity_score', 5.0)
        strategy_enum = self._determine_strategy(complexity_score, strategy)

        # 生成任务建议
        tasks = self._generate_tasks(req_data, strategy_enum)

        # 保存任务文件
        self._save_tasks(tasks, output_dir)

        return tasks

    def _read_requirement_file(self, file_path: str) -> Dict[str, Any]:
        """读取需求文件"""
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def _determine_strategy(self, complexity_score: float, strategy: str) -> DecompositionStrategy:
        """确定分解策略"""
        if strategy != "auto":
            return DecompositionStrategy(strategy)

        if complexity_score <= 3.0:
            return DecompositionStrategy.SIMPLE
        elif complexity_score <= 7.0:
            return DecompositionStrategy.MODERATE
        else:
            return DecompositionStrategy.COMPLEX

    def _generate_tasks(self, req_data: Dict[str, Any],
                       strategy: DecompositionStrategy) -> List[TaskSuggestion]:
        """生成任务建议"""
        requirement_id = req_data.get('requirement_id', '')
        entities = req_data.get('entities', [])
        business_flows = req_data.get('business_flows', [])
        constraints = req_data.get('constraints', [])
        acceptance_criteria = req_data.get('acceptance_criteria', [])

        tasks = []
        config = self.strategy_config[strategy]

        # 基于业务流程生成任务
        for i, flow in enumerate(business_flows[:config['max_tasks']]):
            task = self._create_flow_task(
                requirement_id, flow, i + 1, entities, acceptance_criteria
            )
            tasks.append(task)

        # 基于实体类型生成额外任务
        entity_tasks = self._generate_entity_tasks(
            requirement_id, entities, len(tasks), config['max_tasks']
        )
        tasks.extend(entity_tasks)

        # 基于约束生成任务
        constraint_tasks = self._generate_constraint_tasks(
            requirement_id, constraints, len(tasks), config['max_tasks']
        )
        tasks.extend(constraint_tasks)

        # 确保不超过最大任务数
        return tasks[:config['max_tasks']]

    def _create_flow_task(self, requirement_id: str, flow: Dict[str, Any],
                         index: int, entities: List[Dict], acceptance_criteria: List[str]) -> TaskSuggestion:
        """创建基于流程的任务"""
        task_id = f"T-{requirement_id.replace('-', '_')}-{index:03d}"
        flow_name = flow.get('name', f'流程{index}')

        # 确定任务类型
        task_type = self._determine_task_type(flow_name + ' ' + ' '.join(flow.get('steps', [])))

        # 估算工作量
        steps_count = len(flow.get('steps', []))
        decision_points = len(flow.get('decision_points', []))
        estimated_hours = max(4, steps_count * 2 + decision_points * 1)

        return TaskSuggestion(
            task_id=task_id,
            title=f"[{task_type.upper()}] {flow_name}",
            description=f"实现{flow_name}，包含{steps_count}个主要步骤",
            type=task_type,
            priority="P0" if index == 1 else "P1",
            estimated_hours=estimated_hours,
            dependencies=[],
            deliverables=self._generate_deliverables(task_type, flow_name),
            acceptance_criteria=self._extract_flow_acceptance_criteria(flow, acceptance_criteria)
        )

    def _generate_entity_tasks(self, requirement_id: str, entities: List[Dict],
                             start_index: int, max_tasks: int) -> List[TaskSuggestion]:
        """基于实体生成任务"""
        tasks = []
        current_index = start_index

        # 按类型分组实体
        entity_groups = {}
        for entity in entities:
            entity_type = entity.get('type', 'unknown')
            if entity_type not in entity_groups:
                entity_groups[entity_type] = []
            entity_groups[entity_type].append(entity)

        # 为每种实体类型生成任务
        for entity_type, entity_list in entity_groups.items():
            if current_index >= max_tasks:
                break

            if entity_type in ['system', 'data'] and len(entity_list) > 0:
                task = self._create_entity_task(
                    requirement_id, entity_type, entity_list, current_index
                )
                tasks.append(task)
                current_index += 1

        return tasks

    def _create_entity_task(self, requirement_id: str, entity_type: str,
                           entities: List[Dict], index: int) -> TaskSuggestion:
        """创建基于实体的任务"""
        task_id = f"T-{requirement_id.replace('-', '_')}-{index:03d}"
        entity_names = [e.get('name', '') for e in entities]
        task_type = self._map_entity_type_to_task_type(entity_type)

        return TaskSuggestion(
            task_id=task_id,
            title=f"[{task_type.upper()}] {entity_type}模块开发",
            description=f"实现{', '.join(entity_names)}相关的{entity_type}功能",
            type=task_type,
            priority="P1",
            estimated_hours=8,
            dependencies=[],
            deliverables=self._generate_entity_deliverables(task_type, entity_type),
            acceptance_criteria=[f"{entity_type}功能正常运行", "相关测试通过"]
        )

    def _generate_constraint_tasks(self, requirement_id: str, constraints: List[str],
                                 start_index: int, max_tasks: int) -> List[TaskSuggestion]:
        """基于约束生成任务"""
        tasks = []
        current_index = start_index

        # 为特殊约束生成任务
        security_constraints = [c for c in constraints if any(
            keyword in c for keyword in ['安全', '权限', '认证', '加密']
        )]
        performance_constraints = [c for c in constraints if any(
            keyword in c for keyword in ['性能', '响应', '并发', '速度']
        )]

        if security_constraints and current_index < max_tasks:
            task = TaskSuggestion(
                task_id=f"T-{requirement_id.replace('-', '_')}-{current_index:03d}",
                title="[SECURITY] 安全功能实现",
                description="实现安全相关的功能和要求",
                type="security",
                priority="P0",
                estimated_hours=6,
                dependencies=[],
                deliverables=["安全配置文件", "安全中间件", "安全测试"],
                acceptance_criteria=security_constraints
            )
            tasks.append(task)
            current_index += 1

        if performance_constraints and current_index < max_tasks:
            task = TaskSuggestion(
                task_id=f"T-{requirement_id.replace('-', '_')}-{current_index:03d}",
                title="[PERFORMANCE] 性能优化",
                description="实现性能相关的优化和要求",
                type="performance",
                priority="P1",
                estimated_hours=4,
                dependencies=[],
                deliverables=["性能测试", "优化配置", "监控指标"],
                acceptance_criteria=performance_constraints
            )
            tasks.append(task)

        return tasks

    def _determine_task_type(self, content: str) -> str:
        """确定任务类型"""
        for keyword, task_type in self.task_type_mapping.items():
            if keyword in content:
                return task_type
        return "backend"

    def _map_entity_type_to_task_type(self, entity_type: str) -> str:
        """将实体类型映射到任务类型"""
        mapping = {
            'system': 'backend',
            'data': 'data',
            'actor': 'frontend',
            'action': 'api'
        }
        return mapping.get(entity_type, 'backend')

    def _generate_deliverables(self, task_type: str, task_name: str) -> List[str]:
        """生成交付物列表"""
        base_deliverables = {
            'auth': [
                f"src/auth/services/{task_name.lower()}_service.py",
                f"src/auth/middleware/{task_name.lower()}_middleware.py",
                f"tests/auth/test_{task_name.lower()}.py"
            ],
            'api': [
                f"src/api/{task_name.lower()}_routes.py",
                f"src/schemas/{task_name.lower()}_schemas.py",
                f"tests/api/test_{task_name.lower()}.py"
            ],
            'data': [
                f"src/models/{task_name.lower()}_model.py",
                f"migrations/create_{task_name.lower()}_table.py",
                f"tests/data/test_{task_name.lower()}.py"
            ],
            'frontend': [
                f"src/views/{task_name.title()}.vue",
                f"src/components/{task_name.title()}Component.vue",
                f"tests/frontend/test_{task_name.lower()}.spec.ts"
            ],
            'backend': [
                f"src/services/{task_name.lower()}_service.py",
                f"src/models/{task_name.lower()}_model.py",
                f"tests/backend/test_{task_name.lower()}.py"
            ]
        }

        return base_deliverables.get(task_type, [
            f"src/{task_type}/{task_name.lower()}_implementation.py",
            f"tests/{task_type}/test_{task_name.lower()}.py"
        ])

    def _generate_entity_deliverables(self, task_type: str, entity_type: str) -> List[str]:
        """生成实体相关的交付物"""
        return [
            f"src/{task_type}/{entity_type}_service.py",
            f"src/models/{entity_type}_model.py",
            f"tests/{task_type}/test_{entity_type}.py"
        ]

    def _extract_flow_acceptance_criteria(self, flow: Dict[str, Any],
                                        global_criteria: List[str]) -> List[str]:
        """提取流程相关的验收标准"""
        flow_criteria = []

        # 基于流程步骤生成验收标准
        for step in flow.get('steps', []):
            if '登录' in step:
                flow_criteria.append("用户登录功能正常")
            elif '验证' in step:
                flow_criteria.append("验证逻辑正确")
            elif '查询' in step:
                flow_criteria.append("查询功能正常")
            else:
                flow_criteria.append(f"{step}完成")

        # 添加全局验收标准
        flow_criteria.extend(global_criteria)

        return list(set(flow_criteria))  # 去重

    def _save_tasks(self, tasks: List[TaskSuggestion], output_dir: str):
        """保存任务文件"""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        for task in tasks:
            task_file = output_path / f"{task.task_id}.json"

            task_data = {
                'task_id': task.task_id,
                'title': task.title,
                'description': task.description,
                'type': task.type,
                'priority': task.priority,
                'estimated_hours': task.estimated_hours,
                'dependencies': task.dependencies,
                'deliverables': task.deliverables,
                'acceptance_criteria': task.acceptance_criteria,
                'status': 'pending',
                'created_at': '2025-01-29T10:30:00Z'
            }

            with open(task_file, 'w', encoding='utf-8') as f:
                json.dump(task_data, f, ensure_ascii=False, indent=2)

        # 生成任务索引文件
        index_file = output_path / "tasks_index.json"
        index_data = {
            'requirement_id': tasks[0].task_id.split('_')[1] if tasks else '',
            'total_tasks': len(tasks),
            'tasks': [task.task_id for task in tasks],
            'generated_at': '2025-01-29T10:30:00Z'
        }

        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index_data, f, ensure_ascii=False, indent=2)

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='任务智能分解引擎')
    parser.add_argument('--req', required=True, help='解析后的需求文件路径')
    parser.add_argument('--output', required=True, help='输出任务目录路径')
    parser.add_argument('--strategy', default='auto',
                       choices=['auto', 'simple', 'moderate', 'complex'],
                       help='分解策略')

    args = parser.parse_args()

    # 创建分解器
    decomposer = TaskDecomposer()

    try:
        # 分解需求
        tasks = decomposer.decompose_requirement(args.req, args.output, args.strategy)

        print(f"✅ 任务分解完成")
        print(f"   生成任务数: {len(tasks)}")
        print(f"   输出目录: {args.output}")
        print(f"   任务列表:")
        for task in tasks:
            print(f"     - {task.task_id}: {task.title}")

    except Exception as e:
        print(f"❌ 任务分解失败: {e}")
        exit(1)

if __name__ == '__main__':
    main()