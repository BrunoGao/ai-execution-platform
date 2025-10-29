#!/usr/bin/env python3
"""
需求智能解析器
将原始需求转换为结构化、可分析的格式
"""

import json
import re
import yaml
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EntityType(Enum):
    ACTOR = "actor"
    SYSTEM = "system"
    DATA = "data"
    ACTION = "action"
    CONDITION = "condition"

@dataclass
class Entity:
    type: EntityType
    name: str
    attributes: List[str]
    confidence: float

@dataclass
class BusinessFlow:
    name: str
    steps: List[str]
    decision_points: List[str]
    actors: List[str]
    systems: List[str]

@dataclass
class NonFunctionalRequirement:
    category: str
    requirement: str
    metric: str
    test_method: str

@dataclass
class ParsedRequirement:
    requirement_id: str
    parsed_at: str
    entities: List[Entity]
    business_flows: List[BusinessFlow]
    non_functional_requirements: List[NonFunctionalRequirement]
    technical_constraints: List[str]
    dependencies: List[str]
    complexity_score: float
    confidence_score: float

class RequirementParser:
    """智能需求解析器"""

    def __init__(self):
        self.domain_patterns = self._load_domain_patterns()
        self.complexity_weights = self._load_complexity_weights()

    def _load_domain_patterns(self) -> Dict[str, Any]:
        """加载领域识别模式"""
        return {
            "actors": [
                r"(用户|管理员|操作员|客户|访客)",
                r"(系统|管理员|审核员|开发者)",
                r"(第三方|外部系统|合作伙伴)"
            ],
            "actions": [
                r"(登录|注册|退出|验证)",
                r"(创建|编辑|删除|查看|搜索)",
                r"(审批|拒绝|提交|保存)",
                r"(导入|导出|下载|上传)"
            ],
            "systems": [
                r"(系统|平台|应用|服务)",
                r"(数据库|缓存|消息队列)",
                r"(API|接口|微服务)"
            ],
            "data": [
                r"(手机号|邮箱|密码|验证码)",
                r"(用户名|角色|权限)",
                r"(订单|商品|库存)"
            ],
            "security": [
                r"(安全|权限|认证|授权)",
                r"(加密|解密|签名|验证)",
                r"(防护|监控|审计|日志)"
            ],
            "performance": [
                r"(性能|响应时间|吞吐量)",
                r"(并发|延迟|超时|缓存)",
                r"(负载|压力|稳定性)"
            ]
        }

    def _load_complexity_weights(self) -> Dict[str, float]:
        """加载复杂度权重"""
        return {
            "entity_count": 0.1,
            "flow_steps": 0.2,
            "decision_points": 0.3,
            "nfr_count": 0.2,
            "constraint_count": 0.1,
            "dependency_count": 0.1
        }

    async def parse_requirement(self, raw_requirement: dict) -> ParsedRequirement:
        """解析原始需求"""
        logger.info(f"开始解析需求: {raw_requirement['requirement']['id']}")

        try:
            # 1. 提取核心业务实体
            entities = await self._extract_entities(raw_requirement['raw_content'])

            # 2. 识别业务流程
            flows = await self._identify_business_flows(raw_requirement['raw_content'])

            # 3. 提取非功能性需求
            nfrs = await self._extract_non_functional_requirements(raw_requirement['raw_content'])

            # 4. 识别技术约束
            constraints = await self._identify_technical_constraints(raw_requirement)

            # 5. 分析依赖关系
            dependencies = await self._analyze_dependencies(raw_requirement)

            # 6. 计算复杂度
            complexity_score = self._calculate_complexity(entities, flows, nfrs, constraints, dependencies)

            # 7. 计算置信度
            confidence_score = self._calculate_confidence(raw_requirement, entities, flows)

            return ParsedRequirement(
                requirement_id=raw_requirement['requirement']['id'],
                parsed_at=datetime.now().isoformat(),
                entities=entities,
                business_flows=flows,
                non_functional_requirements=nfrs,
                technical_constraints=constraints,
                dependencies=dependencies,
                complexity_score=complexity_score,
                confidence_score=confidence_score
            )

        except Exception as e:
            logger.error(f"解析需求失败: {str(e)}")
            raise

    async def _extract_entities(self, content: str) -> List[Entity]:
        """提取业务实体"""
        entities = []

        for entity_type, patterns in self.domain_patterns.items():
            if entity_type == "actors":
                enum_type = EntityType.ACTOR
            elif entity_type == "systems":
                enum_type = EntityType.SYSTEM
            elif entity_type == "data":
                enum_type = EntityType.DATA
            else:
                continue

            for pattern in patterns:
                matches = re.findall(pattern, content, re.IGNORECASE)
                for match in matches:
                    # 避免重复
                    if not any(e.name == match for e in entities):
                        entity = Entity(
                            type=enum_type,
                            name=match,
                            attributes=self._extract_entity_attributes(match, content),
                            confidence=self._calculate_entity_confidence(match, content)
                        )
                        entities.append(entity)

        return entities

    def _extract_entity_attributes(self, entity_name: str, content: str) -> List[str]:
        """提取实体属性"""
        attributes = []

        # 查找实体相关的属性描述
        pattern = rf"{entity_name}[：:]\s*([^。，；\n]+)"
        matches = re.findall(pattern, content)
        attributes.extend(matches)

        # 查找括号内的属性描述
        pattern = rf"{entity_name}([^。，；\n]*?)(?:\(|（)([^）\)]+)(?:\)|）)"
        matches = re.findall(pattern, content)
        for _, attr in matches:
            if attr.strip():
                attributes.append(attr.strip())

        return list(set(attributes))  # 去重

    def _calculate_entity_confidence(self, entity_name: str, content: str) -> float:
        """计算实体置信度"""
        # 基于出现频率和上下文计算置信度
        count = len(re.findall(re.escape(entity_name), content, re.IGNORECASE))
        base_confidence = min(count * 0.2, 1.0)

        # 如果在需求标题中，提高置信度
        if entity_name in content.split('\n')[0]:
            base_confidence = min(base_confidence + 0.3, 1.0)

        return base_confidence

    async def _identify_business_flows(self, content: str) -> List[BusinessFlow]:
        """识别业务流程"""
        flows = []

        # 识别流程关键词
        flow_patterns = [
            r"(?:流程|步骤|过程)[：:]\s*([^。\n]+)",
            r"(?:首先|然后|接着|最后|第一步|第二步)[：:，]\s*([^。\n]+)",
            r"用户(?:可以|需要|应该)[：:]?\s*([^。\n]+)"
        ]

        steps = []
        for pattern in flow_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            steps.extend(matches)

        if steps:
            # 提取决策点
            decision_points = self._extract_decision_points(content)

            # 提取参与者和系统
            actors = [e.name for e in (await self._extract_entities(content)) if e.type == EntityType.ACTOR]
            systems = [e.name for e in (await self._extract_entities(content)) if e.type == EntityType.SYSTEM]

            flow = BusinessFlow(
                name="主要业务流程",
                steps=steps,
                decision_points=decision_points,
                actors=actors,
                systems=systems
            )
            flows.append(flow)

        return flows

    def _extract_decision_points(self, content: str) -> List[str]:
        """提取决策点"""
        decision_patterns = [
            r"(?:如果|当|若)[：:]?\s*([^。，\n]+)",
            r"(?:判断|验证|检查)[：:]?\s*([^。，\n]+)",
            r"(?:成功|失败|错误|异常)[时]?\s*([^。，\n]+)"
        ]

        decision_points = []
        for pattern in decision_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            decision_points.extend(matches)

        return list(set(decision_points))

    async def _extract_non_functional_requirements(self, content: str) -> List[NonFunctionalRequirement]:
        """提取非功能性需求"""
        nfrs = []

        # 安全性需求
        security_patterns = [
            (r"(?:安全|保密|保护)[：:]?\s*([^。\n]+)", "security"),
            (r"(?:权限|认证|授权)[：:]?\s*([^。\n]+)", "security"),
            (r"(?:加密|解密|签名)[：:]?\s*([^。\n]+)", "security")
        ]

        # 性能需求
        performance_patterns = [
            (r"(?:性能|响应|速度)[：:]?\s*([^。\n]+)", "performance"),
            (r"(?:延迟|超时|并发)[：:]?\s*([^。\n]+)", "performance"),
            (r"(\d+)[秒|毫秒|分钟]", "performance")
        ]

        # 可用性需求
        usability_patterns = [
            (r"(?:易用|简单|方便)[：:]?\s*([^。\n]+)", "usability"),
            (r"(?:界面|交互|体验)[：:]?\s*([^。\n]+)", "usability"),
            (r"不超过(\d+)[步|次|点击]", "usability")
        ]

        all_patterns = security_patterns + performance_patterns + usability_patterns

        for pattern, category in all_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                nfr = NonFunctionalRequirement(
                    category=category,
                    requirement=match,
                    metric=self._extract_metric(match),
                    test_method=self._suggest_test_method(category, match)
                )
                nfrs.append(nfr)

        return nfrs

    def _extract_metric(self, requirement_text: str) -> str:
        """提取度量指标"""
        # 查找数字和单位
        metric_pattern = r"(\d+(?:\.\d+)?)(?:秒|毫秒|分钟|小时|%|次|个|步)"
        match = re.search(metric_pattern, requirement_text)
        if match:
            return match.group(0)

        # 查找比较词汇
        comparison_pattern = r"(?:超过|不超过|至少|最多|小于|大于)\s*(\d+(?:\.\d+)?)"
        match = re.search(comparison_pattern, requirement_text)
        if match:
            return match.group(0)

        return "定性要求"

    def _suggest_test_method(self, category: str, requirement: str) -> str:
        """建议测试方法"""
        test_methods = {
            "security": "security_test",
            "performance": "performance_test",
            "usability": "ux_test"
        }

        base_method = test_methods.get(category, "manual_test")

        # 如果包含具体数字，建议自动化测试
        if re.search(r"\d+", requirement):
            return f"automated_{base_method}"

        return base_method

    async def _identify_technical_constraints(self, raw_requirement: dict) -> List[str]:
        """识别技术约束"""
        constraints = []

        content = raw_requirement['raw_content']
        context = raw_requirement.get('context', {})

        # 从content中提取技术约束
        tech_patterns = [
            r"(?:必须|应该|需要)[：:]?\s*(?:使用|采用|支持|兼容)\s*([^。\n]+)",
            r"(?:技术|架构|平台)[：:]?\s*([^。\n]+)",
            r"(?:集成|对接|连接)[：:]?\s*([^。\n]+)"
        ]

        for pattern in tech_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            constraints.extend(matches)

        # 从context中提取约束
        if 'constraints' in context:
            constraints.extend(context['constraints'])

        return list(set(constraints))

    async def _analyze_dependencies(self, raw_requirement: dict) -> List[str]:
        """分析依赖关系"""
        dependencies = []

        context = raw_requirement.get('context', {})
        if 'dependencies' in context:
            dependencies.extend(context['dependencies'])

        # 从内容中识别隐式依赖
        content = raw_requirement['raw_content']
        dependency_patterns = [
            r"(?:依赖|基于|使用|调用)[：:]?\s*([^。\n]+)",
            r"(?:需要|要求|前提)[：:]?\s*([^。\n]+)"
        ]

        for pattern in dependency_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            dependencies.extend(matches)

        return list(set(dependencies))

    def _calculate_complexity(self,
                            entities: List[Entity],
                            flows: List[BusinessFlow],
                            nfrs: List[NonFunctionalRequirement],
                            constraints: List[str],
                            dependencies: List[str]) -> float:
        """计算需求复杂度"""
        weights = self.complexity_weights

        complexity = 0
        complexity += len(entities) * weights['entity_count']
        complexity += sum(len(flow.steps) for flow in flows) * weights['flow_steps']
        complexity += sum(len(flow.decision_points) for flow in flows) * weights['decision_points']
        complexity += len(nfrs) * weights['nfr_count']
        complexity += len(constraints) * weights['constraint_count']
        complexity += len(dependencies) * weights['dependency_count']

        # 归一化到0-10范围
        return min(complexity, 10.0)

    def _calculate_confidence(self,
                            raw_requirement: dict,
                            entities: List[Entity],
                            flows: List[BusinessFlow]) -> float:
        """计算解析置信度"""
        confidence_factors = []

        # 基于需求完整性的置信度
        required_fields = ['id', 'title', 'raw_content']
        completeness = sum(1 for field in required_fields if field in raw_requirement.get('requirement', {}))
        confidence_factors.append(completeness / len(required_fields))

        # 基于实体识别的置信度
        if entities:
            avg_entity_confidence = sum(e.confidence for e in entities) / len(entities)
            confidence_factors.append(avg_entity_confidence)
        else:
            confidence_factors.append(0.5)

        # 基于流程识别的置信度
        if flows:
            flow_confidence = min(len(flows[0].steps) / 5, 1.0)  # 假设5步为完整流程
            confidence_factors.append(flow_confidence)
        else:
            confidence_factors.append(0.3)

        # 基于内容长度的置信度
        content_length = len(raw_requirement.get('raw_content', ''))
        length_confidence = min(content_length / 500, 1.0)  # 假设500字符为详细需求
        confidence_factors.append(length_confidence)

        return sum(confidence_factors) / len(confidence_factors)

    def save_parsed_requirement(self, parsed_req: ParsedRequirement, output_path: str):
        """保存解析结果"""
        output_data = {
            "requirement_id": parsed_req.requirement_id,
            "parsed_at": parsed_req.parsed_at,
            "entities": [
                {
                    "type": entity.type.value,
                    "name": entity.name,
                    "attributes": entity.attributes,
                    "confidence": entity.confidence
                }
                for entity in parsed_req.entities
            ],
            "business_flows": [
                {
                    "name": flow.name,
                    "steps": flow.steps,
                    "decision_points": flow.decision_points,
                    "actors": flow.actors,
                    "systems": flow.systems
                }
                for flow in parsed_req.business_flows
            ],
            "non_functional_requirements": [
                {
                    "category": nfr.category,
                    "requirement": nfr.requirement,
                    "metric": nfr.metric,
                    "test_method": nfr.test_method
                }
                for nfr in parsed_req.non_functional_requirements
            ],
            "technical_constraints": parsed_req.technical_constraints,
            "dependencies": parsed_req.dependencies,
            "complexity_score": parsed_req.complexity_score,
            "confidence_score": parsed_req.confidence_score
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2, ensure_ascii=False)

async def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description="需求智能解析器")
    parser.add_argument("--input", required=True, help="原始需求文件路径")
    parser.add_argument("--output", required=True, help="解析结果输出路径")

    args = parser.parse_args()

    try:
        # 加载原始需求
        with open(args.input, 'r', encoding='utf-8') as f:
            raw_requirement = yaml.safe_load(f)

        # 创建解析器
        parser_instance = RequirementParser()

        # 解析需求
        parsed_req = await parser_instance.parse_requirement(raw_requirement)

        # 保存结果
        parser_instance.save_parsed_requirement(parsed_req, args.output)

        print(f"✅ 需求解析完成")
        print(f"   需求ID: {parsed_req.requirement_id}")
        print(f"   复杂度: {parsed_req.complexity_score:.1f}/10")
        print(f"   置信度: {parsed_req.confidence_score:.1%}")
        print(f"   业务实体: {len(parsed_req.entities)}个")
        print(f"   业务流程: {len(parsed_req.business_flows)}个")
        print(f"   非功能需求: {len(parsed_req.non_functional_requirements)}个")
        print(f"   输出文件: {args.output}")

    except Exception as e:
        print(f"❌ 解析失败: {str(e)}")
        return 1

    return 0

if __name__ == "__main__":
    exit(asyncio.run(main()))