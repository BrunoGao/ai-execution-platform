#!/usr/bin/env python3
"""
任务分解算法测试
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
import asyncpg

from src.services.task_decomposition_service import TaskDecompositionService, TaskSuggestion, DecompositionResult

@pytest.fixture
async def mock_db_pool():
    """模拟数据库连接池"""
    pool = AsyncMock()
    conn = AsyncMock()

    # 模拟模板查询结果
    conn.fetch.return_value = [
        {
            'id': 1,
            'name': 'Web API开发模板',
            'description': '用于Web API功能的标准分解模板',
            'category': 'backend',
            'subtask_templates': json.dumps([
                {
                    'title_template': 'API接口设计与开发',
                    'description_template': '设计RESTful API接口',
                    'estimate_hours': 8.0,
                    'skills_required': ['api_design:2', 'fastapi:2'],
                    'complexity_score': 2.0,
                    'risk_level': 'medium'
                }
            ]),
            'usage_count': 10,
            'success_rate': 0.85
        }
    ]

    pool.acquire.return_value.__aenter__.return_value = conn
    return pool

@pytest.fixture
async def decomposition_service(mock_db_pool):
    """任务分解服务实例"""
    service = TaskDecompositionService(mock_db_pool)
    await service.initialize()
    return service

@pytest.mark.asyncio
async def test_decompose_simple_requirement(decomposition_service):
    """测试简单需求分解"""
    result = await decomposition_service.decompose_requirement(
        requirement_id="REQ-001",
        requirement_title="用户登录功能",
        requirement_description="实现用户登录、注册和密码重置功能",
        complexity_score=2.0,
        category="backend",
        max_tasks=5
    )

    assert isinstance(result, DecompositionResult)
    assert result.requirement_id == "REQ-001"
    assert len(result.tasks) > 0
    assert result.total_estimate_hours > 0
    assert 0 <= result.confidence_score <= 1
    assert result.strategy_used in ["simple", "moderate", "complex", "very_complex"]

@pytest.mark.asyncio
async def test_decompose_complex_requirement(decomposition_service):
    """测试复杂需求分解"""
    result = await decomposition_service.decompose_requirement(
        requirement_id="REQ-002",
        requirement_title="完整的电商系统",
        requirement_description="包含商品管理、订单处理、支付集成、用户管理等完整的电商功能",
        complexity_score=4.5,
        category="ecommerce",
        max_tasks=10
    )

    assert isinstance(result, DecompositionResult)
    assert len(result.tasks) > len(decomposition_service.decompose_requirement(
        requirement_id="REQ-001",
        requirement_title="简单功能",
        requirement_description="简单描述",
        complexity_score=1.5,
        category="general",
        max_tasks=5
    ).await.tasks)  # 复杂需求应该产生更多任务

    assert result.strategy_used in ["complex", "very_complex"]

@pytest.mark.asyncio
async def test_template_matching(decomposition_service):
    """测试模板匹配"""
    # 测试匹配到模板的情况
    result = await decomposition_service._template_matching(
        title="用户管理API开发",
        description="开发用户相关的RESTful API接口",
        category="backend"
    )

    assert isinstance(result, list)
    if result:  # 如果找到匹配的模板
        assert isinstance(result[0], TaskSuggestion)
        assert result[0].source == "template"
        assert result[0].confidence_score > 0

@pytest.mark.asyncio
async def test_skill_parsing(decomposition_service):
    """测试技能解析"""
    skills = ['python:3', 'fastapi:2', 'sql:2', 'javascript:1']
    parsed = decomposition_service._parse_skills(skills)

    assert parsed == {
        'python': 3,
        'fastapi': 2,
        'sql': 2,
        'javascript': 1
    }

@pytest.mark.asyncio
async def test_task_deduplication(decomposition_service):
    """测试任务去重"""
    tasks = [
        TaskSuggestion(
            title="API开发",
            description="开发API接口",
            estimate_hours=8.0,
            skills_required=['python:2'],
            complexity_score=2.0,
            risk_level="medium",
            priority="P1",
            deliverables=[],
            acceptance_criteria=[],
            confidence_score=0.8,
            source="template"
        ),
        TaskSuggestion(
            title="API开发",  # 相同标题
            description="开发API接口",  # 相同描述
            estimate_hours=10.0,  # 不同工时
            skills_required=['python:2'],
            complexity_score=2.0,
            risk_level="medium",
            priority="P1",
            deliverables=[],
            acceptance_criteria=[],
            confidence_score=0.9,  # 更高置信度
            source="history"
        )
    ]

    deduplicated = await decomposition_service._deduplicate_tasks(tasks)

    # 应该只保留置信度更高的任务
    assert len(deduplicated) == 1
    assert deduplicated[0].confidence_score == 0.9
    assert deduplicated[0].estimate_hours == 10.0

@pytest.mark.asyncio
async def test_strategy_determination(decomposition_service):
    """测试分解策略确定"""
    assert decomposition_service._determine_strategy(1.0) == "simple"
    assert decomposition_service._determine_strategy(2.0) == "moderate"
    assert decomposition_service._determine_strategy(3.0) == "complex"
    assert decomposition_service._determine_strategy(4.0) == "very_complex"

@pytest.mark.asyncio
async def test_confidence_calculation(decomposition_service):
    """测试置信度计算"""
    candidates = [
        AssignmentCandidate(
            user_id=1,
            username="user1",
            full_name="User One",
            skills=['python:2'],
            capacity_hours=40.0,
            current_workload=20.0,
            availability_percentage=50.0,
            velocity=8.0,
            quality_score=0.9,
            overall_score=0.85,
            score_breakdown={'skill_match': 0.9, 'availability': 0.8},
            explanation="技能匹配度高"
        ),
        AssignmentCandidate(
            user_id=2,
            username="user2",
            full_name="User Two",
            skills=['python:1'],
            capacity_hours=40.0,
            current_workload=30.0,
            availability_percentage=25.0,
            velocity=6.0,
            quality_score=0.8,
            overall_score=0.65,
            score_breakdown={'skill_match': 0.6, 'availability': 0.4},
            explanation="技能匹配度中等"
        )
    ]

    confidence = decomposition_service._calculate_confidence(candidates)

    # 第一个候选人分数明显更高，置信度应该较高
    assert confidence >= 0.7
    assert confidence <= 1.0

@pytest.mark.asyncio
async def test_optimal_task_count_calculation(decomposition_service):
    """测试最优任务数量计算"""
    assert decomposition_service._calculate_optimal_task_count(1.0, 10) == 3
    assert decomposition_service._calculate_optimal_task_count(2.0, 10) == 5
    assert decomposition_service._calculate_optimal_task_count(3.0, 10) == 7
    assert decomposition_service._calculate_optimal_task_count(4.0, 10) == 10

@pytest.mark.asyncio
async def test_save_decomposition_result(decomposition_service, mock_db_pool):
    """测试保存分解结果"""
    result = DecompositionResult(
        requirement_id="REQ-001",
        tasks=[
            TaskSuggestion(
                title="测试任务",
                description="测试描述",
                estimate_hours=5.0,
                skills_required=['python:2'],
                complexity_score=2.0,
                risk_level="low",
                priority="P2",
                deliverables=[],
                acceptance_criteria=[],
                confidence_score=0.8,
                source="template"
            )
        ],
        total_estimate_hours=5.0,
        confidence_score=0.8,
        strategy_used="simple",
        template_match_score=1.0,
        decomposition_metadata={}
    )

    saved = await decomposition_service.save_decomposition_result(result)
    assert saved is True

@pytest.mark.asyncio
async def test_get_decomposition_templates(decomposition_service, mock_db_pool):
    """测试获取分解模板"""
    templates = await decomposition_service.get_decomposition_templates("backend")

    assert isinstance(templates, list)
    if templates:
        template = templates[0]
        assert 'name' in template
        assert 'description' in template
        assert 'category' in template
        assert 'subtask_templates' in template

@pytest.mark.asyncio
async def test_edge_cases(decomposition_service):
    """测试边界情况"""
    # 空需求描述
    result = await decomposition_service.decompose_requirement(
        requirement_id="REQ-EMPTY",
        requirement_title="",
        requirement_description="",
        complexity_score=1.0,
        category="general",
        max_tasks=5
    )

    assert isinstance(result, DecompositionResult)
    assert result.requirement_id == "REQ-EMPTY"

    # 极小的max_tasks
    result = await decomposition_service.decompose_requirement(
        requirement_id="REQ-MIN",
        requirement_title="最小任务测试",
        requirement_description="测试最小任务数量",
        complexity_score=2.0,
        category="general",
        max_tasks=1
    )

    assert len(result.tasks) <= 1

    # 极大的复杂度
    result = await decomposition_service.decompose_requirement(
        requirement_id="REQ-MAX",
        requirement_title="最大复杂度测试",
        requirement_description="测试最大复杂度",
        complexity_score=5.0,
        category="general",
        max_tasks=15
    )

    assert result.strategy_used == "very_complex"

if __name__ == "__main__":
    pytest.main([__file__, "-v"])