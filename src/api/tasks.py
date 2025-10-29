"""
任务管理API路由
"""

from typing import List, Optional, Dict, Any
from datetime import date, datetime
from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from pydantic import BaseModel, Field
import asyncpg

from ..services.task_decomposition_service import TaskDecompositionService
from ..services.task_assignment_service import TaskAssignmentService, AssignmentDecisionType

router = APIRouter()

# Pydantic模型定义
class TaskDecompositionRequest(BaseModel):
    """任务分解请求"""
    requirement_id: str = Field(..., description="需求ID")
    requirement_title: str = Field(..., description="需求标题")
    requirement_description: str = Field(..., description="需求描述")
    complexity_score: float = Field(2.0, ge=1.0, le=5.0, description="复杂度评分")
    category: str = Field("general", description="需求分类")
    max_tasks: int = Field(8, ge=1, le=20, description="最大任务数")

class TaskSuggestionResponse(BaseModel):
    """任务建议响应"""
    title: str
    description: str
    estimate_hours: float
    skills_required: List[str]
    complexity_score: float
    risk_level: str
    priority: str
    deliverables: List[str]
    acceptance_criteria: List[str]
    confidence_score: float
    source: str

class TaskDecompositionResponse(BaseModel):
    """任务分解响应"""
    requirement_id: str
    tasks: List[TaskSuggestionResponse]
    total_estimate_hours: float
    confidence_score: float
    strategy_used: str
    template_match_score: float
    decomposition_metadata: Dict[str, Any]

class AssignmentSuggestionRequest(BaseModel):
    """分配建议请求"""
    task_id: int = Field(..., description="任务ID")
    max_candidates: int = Field(3, ge=1, le=10, description="最大候选人数")
    excluded_users: List[int] = Field(default_factory=list, description="排除的用户ID列表")

class AssignmentCandidateResponse(BaseModel):
    """分配候选人响应"""
    user_id: int
    username: str
    full_name: str
    skills: List[str]
    capacity_hours: float
    current_workload: float
    availability_percentage: float
    velocity: float
    quality_score: float
    overall_score: float
    score_breakdown: Dict[str, float]
    explanation: str

class AssignmentSuggestionResponse(BaseModel):
    """分配建议响应"""
    task_id: int
    task_title: str
    candidates: List[AssignmentCandidateResponse]
    recommended_candidate: Optional[AssignmentCandidateResponse]
    confidence_score: float
    reasoning: str
    algorithm_version: str
    generated_at: datetime

class AssignmentDecisionRequest(BaseModel):
    """分配决策请求"""
    task_id: int = Field(..., description="任务ID")
    selected_user_id: int = Field(..., description="选中的用户ID")
    decided_type: AssignmentDecisionType = Field(AssignmentDecisionType.MANUAL, description="决策类型")
    reason: str = Field("", description="分配原因")

class TaskItemResponse(BaseModel):
    """任务项响应"""
    id: int
    project_id: int
    req_id: int
    code: Optional[str]
    title: str
    description_md: str
    priority: str
    state: str
    estimate_hours: float
    spend_hours: float
    assignee_id: Optional[int]
    skills_required: List[str]
    sprint_id: Optional[int]
    created_at: datetime
    updated_at: datetime

class WorkloadOverviewResponse(BaseModel):
    """工作负载概览响应"""
    user_id: int
    username: str
    full_name: str
    capacity_hours: float
    assigned_hours: float
    utilization: float
    task_count: int
    high_priority_tasks: int
    overdue_tasks: int

# 依赖注入
async def get_db_pool():
    """获取数据库连接池"""
    # 这里应该从应用配置中获取数据库连接池
    # 暂时返回None，实际使用时需要配置
    pass

async def get_decomposition_service(
    db_pool: asyncpg.Pool = Depends(get_db_pool)
) -> TaskDecompositionService:
    """获取任务分解服务"""
    service = TaskDecompositionService(db_pool)
    await service.initialize()
    return service

async def get_assignment_service(
    db_pool: asyncpg.Pool = Depends(get_db_pool)
) -> TaskAssignmentService:
    """获取任务分配服务"""
    service = TaskAssignmentService(db_pool)
    await service.initialize()
    return service

# API路由定义
@router.post("/decompose", response_model=TaskDecompositionResponse)
async def decompose_requirement(
    request: TaskDecompositionRequest,
    service: TaskDecompositionService = Depends(get_decomposition_service)
):
    """
    智能分解需求为任务

    基于模板匹配、历史数据相似度和规则的混合式分解算法
    """
    try:
        result = await service.decompose_requirement(
            requirement_id=request.requirement_id,
            requirement_title=request.requirement_title,
            requirement_description=request.requirement_description,
            complexity_score=request.complexity_score,
            category=request.category,
            max_tasks=request.max_tasks
        )

        # 保存分解结果
        await service.save_decomposition_result(result)

        # 转换为响应格式
        task_responses = [
            TaskSuggestionResponse(**task.__dict__)
            for task in result.tasks
        ]

        return TaskDecompositionResponse(
            requirement_id=result.requirement_id,
            tasks=task_responses,
            total_estimate_hours=result.total_estimate_hours,
            confidence_score=result.confidence_score,
            strategy_used=result.strategy_used,
            template_match_score=result.template_match_score,
            decomposition_metadata=result.decomposition_metadata
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"任务分解失败: {str(e)}")

@router.post("/assign/suggest", response_model=AssignmentSuggestionResponse)
async def get_assignment_suggestions(
    request: AssignmentSuggestionRequest,
    service: TaskAssignmentService = Depends(get_assignment_service)
):
    """
    获取任务分配建议

    基于技能匹配、负载均衡、历史表现的复合评分算法
    """
    try:
        suggestion = await service.generate_assignment_suggestions(
            task_id=request.task_id,
            max_candidates=request.max_candidates,
            excluded_users=request.excluded_users
        )

        # 转换候选人响应
        candidate_responses = [
            AssignmentCandidateResponse(**candidate.__dict__)
            for candidate in suggestion.candidates
        ]

        recommended_response = None
        if suggestion.recommended_candidate:
            recommended_response = AssignmentCandidateResponse(
                **suggestion.recommended_candidate.__dict__
            )

        return AssignmentSuggestionResponse(
            task_id=suggestion.task_id,
            task_title=suggestion.task_title,
            candidates=candidate_responses,
            recommended_candidate=recommended_response,
            confidence_score=suggestion.confidence_score,
            reasoning=suggestion.reasoning,
            algorithm_version=suggestion.algorithm_version,
            generated_at=suggestion.generated_at
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成分配建议失败: {str(e)}")

@router.post("/assign/confirm")
async def confirm_assignment(
    request: AssignmentDecisionRequest,
    background_tasks: BackgroundTasks,
    service: TaskAssignmentService = Depends(get_assignment_service)
):
    """
    确认任务分配

    执行分配决策并记录审计信息
    """
    try:
        # 先获取分配建议以便记录候选人信息
        suggestion = await service.generate_assignment_suggestions(
            task_id=request.task_id,
            max_candidates=5
        )

        success = await service.make_assignment_decision(
            task_id=request.task_id,
            selected_user_id=request.selected_user_id,
            decided_by=1,  # 应该从认证信息中获取
            decided_type=request.decided_type,
            reason=request.reason,
            candidates_considered=suggestion.candidates
        )

        if not success:
            raise HTTPException(status_code=500, detail="分配决策执行失败")

        # 添加后台任务：发送通知、更新统计等
        background_tasks.add_task(
            _handle_assignment_notifications,
            request.task_id,
            request.selected_user_id
        )

        return {"message": "任务分配成功", "task_id": request.task_id}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"确认分配失败: {str(e)}")

@router.get("/list", response_model=List[TaskItemResponse])
async def get_tasks(
    project_id: Optional[int] = Query(None, description="项目ID"),
    state: Optional[str] = Query(None, description="任务状态"),
    assignee_id: Optional[int] = Query(None, description="分配人ID"),
    priority: Optional[str] = Query(None, description="优先级"),
    limit: int = Query(50, ge=1, le=200, description="返回数量限制"),
    offset: int = Query(0, ge=0, description="偏移量"),
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """
    获取任务列表

    支持多种过滤条件和分页
    """
    try:
        # 构建查询条件
        conditions = ["t.status = 'active'"]
        params = []
        param_count = 0

        if project_id:
            param_count += 1
            conditions.append(f"t.project_id = ${param_count}")
            params.append(project_id)

        if state:
            param_count += 1
            conditions.append(f"t.state = ${param_count}")
            params.append(state)

        if assignee_id:
            param_count += 1
            conditions.append(f"t.assignee_id = ${param_count}")
            params.append(assignee_id)

        if priority:
            param_count += 1
            conditions.append(f"t.priority = ${param_count}")
            params.append(priority)

        where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""

        query = f"""
            SELECT
                t.id, t.project_id, t.req_id, t.code, t.title, t.description_md,
                t.priority, t.state, t.estimate_hours, t.spend_hours,
                t.assignee_id, t.skills_required, t.sprint_id,
                t.created_at, t.updated_at
            FROM task_item t
            {where_clause}
            ORDER BY t.priority ASC, t.created_at DESC
            LIMIT ${param_count + 1} OFFSET ${param_count + 2}
        """

        params.extend([limit, offset])

        async with db_pool.acquire() as conn:
            rows = await conn.fetch(query, *params)

        tasks = [
            TaskItemResponse(**dict(row))
            for row in rows
        ]

        return tasks

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取任务列表失败: {str(e)}")

@router.get("/{task_id}", response_model=TaskItemResponse)
async def get_task(
    task_id: int,
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """获取单个任务详情"""
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT
                    t.id, t.project_id, t.req_id, t.code, t.title, t.description_md,
                    t.priority, t.state, t.estimate_hours, t.spend_hours,
                    t.assignee_id, t.skills_required, t.sprint_id,
                    t.created_at, t.updated_at
                FROM task_item t
                WHERE t.id = $1 AND t.status = 'active'
            """, task_id)

        if not row:
            raise HTTPException(status_code=404, detail="任务不存在")

        return TaskItemResponse(**dict(row))

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取任务详情失败: {str(e)}")

@router.get("/{task_id}/audit")
async def get_task_audit_history(
    task_id: int,
    limit: int = Query(20, ge=1, le=100, description="返回数量限制"),
    service: TaskAssignmentService = Depends(get_assignment_service)
):
    """获取任务分配审计历史"""
    try:
        history = await service.get_assignment_history(
            task_id=task_id,
            limit=limit
        )

        return {"task_id": task_id, "history": history}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取审计历史失败: {str(e)}")

@router.put("/{task_id}")
async def update_task(
    task_id: int,
    task_update: Dict[str, Any],
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """更新任务信息"""
    try:
        # 检查任务是否存在
        async with db_pool.acquire() as conn:
            existing = await conn.fetchval(
                "SELECT id FROM task_item WHERE id = $1 AND status = 'active'",
                task_id
            )

            if not existing:
                raise HTTPException(status_code=404, detail="任务不存在")

            # 构建更新字段
            update_fields = []
            params = []
            param_count = 0

            allowed_fields = [
                'title', 'description_md', 'priority', 'state',
                'estimate_hours', 'assignee_id', 'skills_required',
                'sprint_id', 'start_date', 'due_date'
            ]

            for field, value in task_update.items():
                if field in allowed_fields:
                    param_count += 1
                    update_fields.append(f"{field} = ${param_count}")
                    params.append(value)

            if not update_fields:
                raise HTTPException(status_code=400, detail="没有有效的更新字段")

            # 添加版本更新条件
            param_count += 1
            update_fields.append(f"updated_at = NOW()")
            params.append(task_id)

            query = f"""
                UPDATE task_item
                SET {', '.join(update_fields)}
                WHERE id = ${param_count + 1}
                RETURNING id
            """

            params.append(task_id)

            result = await conn.fetchval(query, *params)

            if not result:
                raise HTTPException(status_code=500, detail="更新失败")

        return {"message": "任务更新成功", "task_id": task_id}

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新任务失败: {str(e)}")

@router.post("/{task_id}/transition")
async def transition_task_state(
    task_id: int,
    transition: Dict[str, Any],
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """任务状态流转"""
    try:
        from_state = transition.get('from_state')
        to_state = transition.get('to_state')
        reason = transition.get('reason', '')

        if not from_state or not to_state:
            raise HTTPException(status_code=400, detail="必须指定源状态和目标状态")

        async with db_pool.acquire() as conn:
            # 检查当前状态
            current_state = await conn.fetchval(
                "SELECT state FROM task_item WHERE id = $1 AND status = 'active'",
                task_id
            )

            if not current_state:
                raise HTTPException(status_code=404, detail="任务不存在")

            if current_state != from_state:
                raise HTTPException(
                    status_code=400,
                    detail=f"任务当前状态为 {current_state}，不是 {from_state}"
                )

            # 验证状态流转规则
            # 这里应该调用状态机服务进行验证
            # 暂时简化处理

            # 执行状态更新
            await conn.execute("""
                UPDATE task_item
                SET state = $1, updated_at = NOW()
                WHERE id = $2
            """, to_state, task_id)

            # 记录状态变更日志
            await conn.execute("""
                INSERT INTO task_state_history
                (task_id, from_state, to_state, reason, changed_by, changed_at)
                VALUES ($1, $2, $3, $4, 1, NOW())
            """, task_id, from_state, to_state, reason)

        return {
            "message": "状态流转成功",
            "task_id": task_id,
            "from_state": from_state,
            "to_state": to_state
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"状态流转失败: {str(e)}")

# 后台任务函数
async def _handle_assignment_notifications(task_id: int, assignee_id: int):
    """处理分配通知"""
    try:
        # 这里应该集成通知服务
        # 发送邮件、WebSocket消息、Slack通知等
        print(f"任务 {task_id} 已分配给用户 {assignee_id}")
    except Exception as e:
        print(f"发送分配通知失败: {e}")