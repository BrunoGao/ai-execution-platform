#!/usr/bin/env python3
"""
AI执行平台依赖关系图生成工具

功能：
1. 分析EPIC之间的依赖关系
2. 生成Mermaid格式的依赖图
3. 生成依赖关系矩阵
4. 识别关键路径和风险点

使用方法：
python scripts/generate_dependency_graph.py
"""

import os
import sys
import yaml
from pathlib import Path
from typing import Dict, List, Set, Any, Tuple
from collections import defaultdict, deque
import argparse
import json

class DependencyGraphGenerator:
    """依赖关系图生成器"""

    def __init__(self, requirements_dir: str = "requirements/epics"):
        self.requirements_dir = Path(requirements_dir)
        self.epic_data = {}
        self.dependencies = defaultdict(set)
        self.reverse_dependencies = defaultdict(set)
        self.epic_info = {}

    def load_epic_data(self):
        """加载所有EPIC数据"""
        epic_files = list(self.requirements_dir.glob("*-enhanced.yaml"))

        for epic_file in epic_files:
            try:
                with open(epic_file, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    if data and 'metadata' in data:
                        epic_id = data['metadata'].get('id', epic_file.stem)
                        self.epic_data[epic_id] = data
                        self.epic_info[epic_id] = {
                            'title': data.get('overview', {}).get('title', epic_id),
                            'priority': data.get('metadata', {}).get('priority', 'P2'),
                            'file': epic_file.name
                        }
            except Exception as e:
                print(f"警告: 无法加载文件 {epic_file}: {e}")

    def extract_dependencies(self):
        """提取依赖关系"""
        for epic_id, data in self.epic_data.items():
            dependencies = data.get('dependencies', {})

            # 提取功能依赖
            functional_deps = dependencies.get('functional', [])
            for dep in functional_deps:
                if isinstance(dep, dict) and 'epic' in dep:
                    self.dependencies[epic_id].add(dep['epic'])
                    self.reverse_dependencies[dep['epic']].add(epic_id)

            # 提取技术依赖
            technical_deps = dependencies.get('technical', [])
            for dep in technical_deps:
                if isinstance(dep, dict) and 'epic' in dep:
                    self.dependencies[epic_id].add(dep['epic'])
                    self.reverse_dependencies[dep['epic']].add(epic_id)

            # 提取数据依赖
            data_deps = dependencies.get('data', [])
            for dep in data_deps:
                if isinstance(dep, dict) and 'epic' in dep:
                    self.dependencies[epic_id].add(dep['epic'])
                    self.reverse_dependencies[dep['epic']].add(epic_id)

    def detect_circular_dependencies(self) -> List[List[str]]:
        """检测循环依赖"""
        visited = set()
        rec_stack = set()
        cycles = []

        def dfs(node: str, path: List[str]) -> bool:
            if node in rec_stack:
                # 找到循环，提取循环路径
                cycle_start = path.index(node)
                cycles.append(path[cycle_start:] + [node])
                return True

            if node in visited:
                return False

            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for neighbor in self.dependencies[node]:
                if dfs(neighbor, path.copy()):
                    return True

            rec_stack.remove(node)
            return False

        for epic_id in self.epic_data:
            if epic_id not in visited:
                dfs(epic_id, [])

        return cycles

    def topological_sort(self) -> List[str]:
        """拓扑排序"""
        in_degree = {epic: 0 for epic in self.epic_data}

        # 计算入度
        for epic in self.epic_data:
            for dep in self.dependencies[epic]:
                if dep in in_degree:
                    in_degree[epic] += 1

        # 使用队列进行拓扑排序
        queue = deque([epic for epic, degree in in_degree.items() if degree == 0])
        result = []

        while queue:
            current = queue.popleft()
            result.append(current)

            for neighbor in self.dependencies[current]:
                if neighbor in in_degree:
                    in_degree[neighbor] -= 1
                    if in_degree[neighbor] == 0:
                        queue.append(neighbor)

        return result

    def find_critical_path(self) -> List[str]:
        """找到关键路径"""
        # 按优先级加权计算最长路径
        priority_weights = {'P0': 4, 'P1': 3, 'P2': 2, 'P3': 1}

        # 使用动态规划找到最长路径
        longest_path = {epic: 0 for epic in self.epic_data}
        predecessor = {epic: None for epic in self.epic_data}

        sorted_epics = self.topological_sort()

        for epic in sorted_epics:
            weight = priority_weights.get(self.epic_info[epic]['priority'], 1)

            for dep in self.dependencies[epic]:
                if dep in longest_path:
                    if longest_path[dep] + weight > longest_path[epic]:
                        longest_path[epic] = longest_path[dep] + weight
                        predecessor[epic] = dep

        # 找到路径的起点和终点
        max_weight = max(longest_path.values()) if longest_path else 0
        end_epic = max(longest_path, key=longest_path.get) if longest_path else None

        # 重建路径
        path = []
        current = end_epic
        while current:
            path.append(current)
            current = predecessor[current]

        return list(reversed(path))

    def generate_mermaid_graph(self) -> str:
        """生成Mermaid格式的依赖图"""
        graph_lines = ["graph TD"]

        # 添加节点定义
        for epic_id, info in self.epic_info.items():
            title = info['title']
            priority = info['priority']
            short_id = epic_id.replace('REQ-EPIC-', '').replace('-001', '')
            label = f"{short_id}[{short_id}\\n{title}\\n优先级: {priority}]"
            graph_lines.append(f"    {label}")

        # 添加依赖关系
        for epic_id, deps in self.dependencies.items():
            source_short = epic_id.replace('REQ-EPIC-', '').replace('-001', '')
            for dep in deps:
                if dep in self.epic_info:
                    target_short = dep.replace('REQ-EPIC-', '').replace('-001', '')
                    graph_lines.append(f"    {source_short} --> {target_short}")

        # 添加样式定义
        graph_lines.extend([
            "    %% 样式定义",
            "    classDef infrastructure fill:#e1f5fe",
            "    classDef core fill:#f3e5f5",
            "    classDef extended fill:#e8f5e8",
            "    classDef support fill:#fff3e0"
        ])

        # 分类EPIC并添加样式
        infrastructure_epics = []
        core_epics = []
        extended_epics = []
        support_epics = []

        for epic_id, info in self.epic_info.items():
            short_id = epic_id.replace('REQ-EPIC-', '').replace('-001', '')
            if epic_id in ['REQ-EPIC-USER-001', 'REQ-EPIC-CONFIG-001']:
                infrastructure_epics.append(short_id)
            elif epic_id in ['REQ-EPIC-TASK-001', 'REQ-EPIC-WORKFLOW-001']:
                core_epics.append(short_id)
            elif epic_id in ['REQ-EPIC-AI-001', 'REQ-EPIC-QA-001', 'REQ-EPIC-INTEGRATION-001', 'REQ-EPIC-ANALYTICS-001']:
                extended_epics.append(short_id)
            else:
                support_epics.append(short_id)

        if infrastructure_epics:
            graph_lines.append(f"    class {' '.join(infrastructure_epics)} infrastructure")
        if core_epics:
            graph_lines.append(f"    class {' '.join(core_epics)} core")
        if extended_epics:
            graph_lines.append(f"    class {' '.join(extended_epics)} extended")
        if support_epics:
            graph_lines.append(f"    class {' '.join(support_epics)} support")

        return "\n".join(graph_lines)

    def generate_dependency_matrix(self) -> List[List[str]]:
        """生成依赖关系矩阵"""
        epics = sorted(self.epic_data.keys())
        matrix = []

        # 添加表头
        header = ["EPIC"] + [epic.replace('REQ-EPIC-', '').replace('-001', '') for epic in epics]
        matrix.append(header)

        # 添加每一行
        for epic in epics:
            row = [epic.replace('REQ-EPIC-', '').replace('-001', '')]
            for other_epic in epics:
                if other_epic in self.dependencies[epic]:
                    row.append("✅")
                else:
                    row.append("❌")
            matrix.append(row)

        return matrix

    def generate_risk_analysis(self) -> Dict[str, Any]:
        """生成风险分析"""
        # 计算每个EPIC的依赖数量和被依赖数量
        risk_scores = {}
        for epic_id in self.epic_data:
            out_degree = len(self.dependencies[epic_id])
            in_degree = len(self.reverse_dependencies[epic_id])
            priority = self.epic_info[epic_id]['priority']

            # 风险评分计算
            priority_score = {'P0': 4, 'P1': 3, 'P2': 2, 'P3': 1}[priority]
            dependency_score = out_degree * 0.3 + in_degree * 0.7
            risk_score = priority_score + dependency_score

            risk_scores[epic_id] = {
                'risk_score': risk_score,
                'out_degree': out_degree,
                'in_degree': in_degree,
                'priority': priority,
                'risk_level': self._calculate_risk_level(risk_score)
            }

        # 排序并返回高风险EPIC
        sorted_risks = sorted(risk_scores.items(), key=lambda x: x[1]['risk_score'], reverse=True)

        return {
            'risk_scores': risk_scores,
            'high_risk_epics': sorted_risks[:5],  # 前5个高风险EPIC
            'critical_path': self.find_critical_path(),
            'circular_dependencies': self.detect_circular_dependencies()
        }

    def _calculate_risk_level(self, score: float) -> str:
        """计算风险等级"""
        if score >= 8:
            return "HIGH"
        elif score >= 5:
            return "MEDIUM"
        else:
            return "LOW"

    def generate_report(self) -> Dict[str, Any]:
        """生成完整的依赖分析报告"""
        self.load_epic_data()
        self.extract_dependencies()

        # 检测循环依赖
        cycles = self.detect_circular_dependencies()

        # 生成各种分析结果
        mermaid_graph = self.generate_mermaid_graph()
        dependency_matrix = self.generate_dependency_matrix()
        topological_order = self.topological_sort()
        critical_path = self.find_critical_path()
        risk_analysis = self.generate_risk_analysis()

        report = {
            'summary': {
                'total_epics': len(self.epic_data),
                'total_dependencies': sum(len(deps) for deps in self.dependencies.values()),
                'circular_dependencies': len(cycles),
                'critical_path_length': len(critical_path)
            },
            'mermaid_graph': mermaid_graph,
            'dependency_matrix': dependency_matrix,
            'topological_order': topological_order,
            'critical_path': critical_path,
            'risk_analysis': risk_analysis,
            'epic_info': self.epic_info
        }

        return report

    def print_report(self, report: Dict[str, Any]):
        """打印分析报告"""
        print("\n" + "="*60)
        print("🔗 AI执行平台依赖关系分析报告")
        print("="*60)

        # 摘要信息
        summary = report['summary']
        print(f"\n📊 依赖关系摘要:")
        print(f"   总EPIC数量: {summary['total_epics']}")
        print(f"   总依赖关系: {summary['total_dependencies']}")
        print(f"   循环依赖: {summary['circular_dependencies']}")
        print(f"   关键路径长度: {summary['critical_path_length']}")

        # 拓扑排序结果
        print(f"\n📈 推荐开发顺序:")
        for i, epic in enumerate(report['topological_order'], 1):
            short_id = epic.replace('REQ-EPIC-', '').replace('-001', '')
            info = report['epic_info'][epic]
            print(f"   {i}. {short_id} (优先级: {info['priority']})")

        # 关键路径
        if report['critical_path']:
            print(f"\n🎯 关键路径:")
            path = report['critical_path']
            for i, epic in enumerate(path, 1):
                short_id = epic.replace('REQ-EPIC-', '').replace('-001', '')
                print(f"   {i}. {short_id}")

        # 风险分析
        risk_analysis = report['risk_analysis']
        print(f"\n⚠️ 风险分析:")
        print(f"   高风险EPIC:")
        for epic, risk_info in risk_analysis['high_risk_epics']:
            short_id = epic.replace('REQ-EPIC-', '').replace('-001', '')
            print(f"   - {short_id} (风险评分: {risk_info['risk_score']:.1f}, "
                  f"风险等级: {risk_info['risk_level']})")

        # 循环依赖警告
        if risk_analysis['circular_dependencies']:
            print(f"\n🚨 循环依赖警告:")
            for i, cycle in enumerate(risk_analysis['circular_dependencies'], 1):
                cycle_str = " → ".join([epic.replace('REQ-EPIC-', '').replace('-001', '')
                                       for epic in cycle])
                print(f"   {i}. {cycle_str}")

        # Mermaid图
        print(f"\n📊 Mermaid依赖图:")
        print(report['mermaid_graph'])

        print("\n" + "="*60)

    def save_report(self, report: Dict[str, Any], output_file: str = None):
        """保存分析报告"""
        if output_file is None:
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_file = f"reports/dependency_report_{timestamp}.json"

        # 确保报告目录存在
        Path(output_file).parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"📄 依赖分析报告已保存到: {output_file}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='AI执行平台依赖关系图生成工具')
    parser.add_argument('--requirements-dir', default='requirements/epics',
                       help='需求文档目录路径 (默认: requirements/epics)')
    parser.add_argument('--output', '-o', help='输出报告文件路径')
    parser.add_argument('--mermaid-only', action='store_true',
                       help='只生成Mermaid图')

    args = parser.parse_args()

    # 创建生成器
    generator = DependencyGraphGenerator(args.requirements_dir)

    # 生成报告
    report = generator.generate_report()

    if args.mermaid_only:
        print(report['mermaid_graph'])
    else:
        generator.print_report(report)
        if args.output:
            generator.save_report(report, args.output)


if __name__ == "__main__":
    main()