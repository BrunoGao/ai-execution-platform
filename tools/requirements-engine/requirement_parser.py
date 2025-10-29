#!/usr/bin/env python3
"""
需求智能解析器
NLP驱动的需求实体识别和复杂度评估
"""

import json
import yaml
import re
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

@dataclass
class Entity:
    type: str
    name: str
    confidence: float
    attributes: Dict[str, Any] = None

@dataclass
class BusinessFlow:
    name: str
    steps: List[str]
    decision_points: List[str]
    complexity: float

@dataclass
class RequirementParseResult:
    requirement_id: str
    entities: List[Entity]
    business_flows: List[BusinessFlow]
    complexity_score: float
    confidence_score: float
    constraints: List[str]
    acceptance_criteria: List[str]

class RequirementParser:
    def __init__(self):
        # 实体识别模式
        self.entity_patterns = {
            'actor': [
                r'(用户|管理员|运营者|客户|开发者|测试人员)',
                r'(user|admin|operator|customer|developer|tester)',
            ],
            'system': [
                r'(系统|平台|应用|服务|接口|模块)',
                r'(system|platform|application|service|interface|module)',
            ],
            'data': [
                r'(数据|信息|记录|文件|文档|报告)',
                r'(data|information|record|file|document|report)',
            ],
            'action': [
                r'(登录|注册|查询|创建|删除|修改|审核|导出)',
                r'(login|register|query|create|delete|modify|review|export)',
            ]
        }

        # 复杂度评估权重
        self.complexity_weights = {
            'entities_count': 0.2,
            'flows_count': 0.3,
            'steps_per_flow': 0.25,
            'decision_points': 0.15,
            'constraints_count': 0.1
        }

    def parse_requirement(self, input_file: str, output_file: str) -> RequirementParseResult:
        """解析需求文件"""
        # 读取需求文件
        requirement_data = self._read_requirement_file(input_file)

        # 提取实体
        entities = self._extract_entities(requirement_data.get('raw_content', ''))

        # 提取业务流程
        business_flows = self._extract_business_flows(requirement_data.get('raw_content', ''))

        # 计算复杂度
        complexity_score = self._calculate_complexity(entities, business_flows, requirement_data)

        # 计算置信度
        confidence_score = self._calculate_confidence(entities, business_flows)

        # 提取约束条件
        constraints = requirement_data.get('constraints', [])

        # 提取验收标准
        acceptance_criteria = requirement_data.get('acceptance_criteria', [])

        # 构建结果
        result = RequirementParseResult(
            requirement_id=requirement_data.get('requirement', {}).get('id', ''),
            entities=entities,
            business_flows=business_flows,
            complexity_score=complexity_score,
            confidence_score=confidence_score,
            constraints=constraints,
            acceptance_criteria=acceptance_criteria
        )

        # 保存结果
        self._save_parse_result(result, output_file)

        return result

    def _read_requirement_file(self, file_path: str) -> Dict[str, Any]:
        """读取需求文件"""
        path = Path(file_path)
        with open(path, 'r', encoding='utf-8') as f:
            if path.suffix.lower() in ['.yaml', '.yml']:
                return yaml.safe_load(f)
            elif path.suffix.lower() == '.json':
                return json.load(f)
            else:
                # 尝试作为YAML解析
                return yaml.safe_load(f)

    def _extract_entities(self, content: str) -> List[Entity]:
        """提取实体"""
        entities = []

        for entity_type, patterns in self.entity_patterns.items():
            for pattern in patterns:
                matches = re.finditer(pattern, content, re.IGNORECASE)
                for match in matches:
                    entity_name = match.group(1)

                    # 避免重复
                    if not any(e.name == entity_name and e.type == entity_type for e in entities):
                        entity = Entity(
                            type=entity_type,
                            name=entity_name,
                            confidence=0.9,
                            attributes={'position': match.start()}
                        )
                        entities.append(entity)

        return entities

    def _extract_business_flows(self, content: str) -> List[BusinessFlow]:
        """提取业务流程"""
        flows = []

        # 简化的流程提取逻辑
        flow_patterns = [
            r'(\w+流程)',
            r'(\w+过程)',
            r'(\w+步骤)',
        ]

        for pattern in flow_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                flow_name = match.group(1)

                # 模拟提取步骤
                steps = self._extract_flow_steps(content, flow_name)
                decision_points = self._extract_decision_points(content)

                if len(steps) > 1:
                    flow = BusinessFlow(
                        name=flow_name,
                        steps=steps,
                        decision_points=decision_points,
                        complexity=len(steps) * 0.5 + len(decision_points) * 0.3
                    )
                    flows.append(flow)

        # 如果没有找到明确的流程，创建一个默认流程
        if not flows:
            default_steps = self._extract_default_steps(content)
            if len(default_steps) > 1:
                flow = BusinessFlow(
                    name="主要业务流程",
                    steps=default_steps,
                    decision_points=self._extract_decision_points(content),
                    complexity=len(default_steps) * 0.5
                )
                flows.append(flow)

        return flows

    def _extract_flow_steps(self, content: str, flow_name: str) -> List[str]:
        """提取流程步骤"""
        # 简化的步骤提取
        step_patterns = [
            r'(\w+后|\w+时|\w+中)',
            r'(第一步|第二步|第三步|然后|接着|最后)',
        ]

        steps = []
        for pattern in step_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                steps.append(match.group(1))

        return steps[:5]  # 限制最多5个步骤

    def _extract_default_steps(self, content: str) -> List[str]:
        """提取默认步骤"""
        default_steps = []

        if '登录' in content:
            default_steps.append("用户登录")
        if '验证' in content:
            default_steps.append("身份验证")
        if '查询' in content or '查看' in content:
            default_steps.append("数据查询")
        if '创建' in content or '添加' in content:
            default_steps.append("创建记录")
        if '修改' in content or '更新' in content:
            default_steps.append("修改信息")
        if '删除' in content:
            default_steps.append("删除记录")

        return default_steps

    def _extract_decision_points(self, content: str) -> List[str]:
        """提取决策点"""
        decision_patterns = [
            r'(如果|当|在.*情况下)',
            r'(否则|另外|或者)',
            r'(验证.*失败|成功|错误)',
        ]

        decision_points = []
        for pattern in decision_patterns:
            matches = re.finditer(pattern, content)
            for match in matches:
                decision_points.append(match.group(1))

        return decision_points[:3]  # 限制最多3个决策点

    def _calculate_complexity(self, entities: List[Entity], flows: List[BusinessFlow],
                             requirement_data: Dict[str, Any]) -> float:
        """计算复杂度分数"""
        # 实体数量复杂度
        entities_complexity = min(len(entities) / 10, 1.0)

        # 流程数量复杂度
        flows_complexity = min(len(flows) / 5, 1.0)

        # 步骤复杂度
        steps_per_flow = sum(len(flow.steps) for flow in flows) / max(len(flows), 1)
        steps_complexity = min(steps_per_flow / 5, 1.0)

        # 决策点复杂度
        decision_points = sum(len(flow.decision_points) for flow in flows)
        decision_complexity = min(decision_points / 3, 1.0)

        # 约束条件复杂度
        constraints_count = len(requirement_data.get('constraints', []))
        constraints_complexity = min(constraints_count / 5, 1.0)

        # 计算加权复杂度
        complexity = (
            entities_complexity * self.complexity_weights['entities_count'] +
            flows_complexity * self.complexity_weights['flows_count'] +
            steps_complexity * self.complexity_weights['steps_per_flow'] +
            decision_complexity * self.complexity_weights['decision_points'] +
            constraints_complexity * self.complexity_weights['constraints_count']
        ) * 10

        return round(complexity, 1)

    def _calculate_confidence(self, entities: List[Entity], flows: List[BusinessFlow]) -> float:
        """计算置信度分数"""
        # 基于实体识别的置信度
        entity_confidence = sum(e.confidence for e in entities) / max(len(entities), 1)

        # 基于流程提取的置信度
        flow_confidence = 0.8 if flows else 0.6

        # 综合置信度
        overall_confidence = (entity_confidence + flow_confidence) / 2

        return round(overall_confidence, 2)

    def _save_parse_result(self, result: RequirementParseResult, output_file: str):
        """保存解析结果"""
        output_data = {
            'requirement_id': result.requirement_id,
            'entities': [
                {
                    'type': e.type,
                    'name': e.name,
                    'confidence': e.confidence,
                    'attributes': e.attributes or {}
                }
                for e in result.entities
            ],
            'business_flows': [
                {
                    'name': f.name,
                    'steps': f.steps,
                    'decision_points': f.decision_points,
                    'complexity': f.complexity
                }
                for f in result.business_flows
            ],
            'complexity_score': result.complexity_score,
            'confidence_score': result.confidence_score,
            'constraints': result.constraints,
            'acceptance_criteria': result.acceptance_criteria,
            'parse_summary': {
                'total_entities': len(result.entities),
                'total_flows': len(result.business_flows),
                'avg_steps_per_flow': sum(len(f.steps) for f in result.business_flows) / max(len(result.business_flows), 1),
                'total_decision_points': sum(len(f.decision_points) for f in result.business_flows)
            }
        }

        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, ensure_ascii=False, indent=2)

def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='需求智能解析器')
    parser.add_argument('--input', '-i', required=True, help='输入需求文件路径')
    parser.add_argument('--output', '-o', required=True, help='输出解析结果文件路径')

    args = parser.parse_args()

    # 创建解析器
    parser_instance = RequirementParser()

    try:
        # 解析需求
        result = parser_instance.parse_requirement(args.input, args.output)

        print(f"✅ 需求解析完成")
        print(f"   需求ID: {result.requirement_id}")
        print(f"   实体数量: {len(result.entities)}")
        print(f"   业务流程数: {len(result.business_flows)}")
        print(f"   复杂度分数: {result.complexity_score}")
        print(f"   置信度分数: {result.confidence_score}")
        print(f"   输出文件: {args.output}")

    except Exception as e:
        print(f"❌ 需求解析失败: {e}")
        exit(1)

if __name__ == '__main__':
    main()