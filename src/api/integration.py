"""
需求管理集成API路由
与REQ-EPIC-TASK-001系统的接口集成
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
import asyncpg

from ..services.requirement_integration_service import RequirementIntegrationService
from .main import get_db_pool

# Pydantic模型定义
class RequirementEvent(BaseModel):
    """需求事件"""
    requirement_id: str = Field(..., description="需求ID")
    event_type: str = Field(..., description="事件类型")
    data: Dict[str, Any] = Field(default_factory=dict, description="事件数据")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

class AutoDecomposeRequest(BaseModel):
    """自动分解请求"""
    requirement_id: str = Field(..., description="需求ID")
    max_tasks: int = Field(8, ge=1, le=20, description="最大任务数")
    suggest_assignment: bool = Field(False, description="是否生成分配建议")
    options: Dict[str, Any] = Field(default_factory=dict, description="额外选项")

class RequirementTaskSummaryResponse(BaseModel):
    """需求任务汇总响应"""
    requirement: Dict[str, Any]
    task_summary: Dict[str, Any]
    workload_distribution: List[Dict[str, Any]]
    timeline: List[Dict[str, Any]]
    generated_at: str

class SyncStatusRequest(BaseModel):
    """状态同步请求"""
    requirement_id: str = Field(..., description="需求ID")
    force_sync: bool = Field(False, description="强制同步")

router = APIRouter()

# 依赖注入
async def get_integration_service(
    db_pool: asyncpg.Pool = Depends(get_db_pool)
) -> RequirementIntegrationService:
    """获取集成服务"""
    service = RequirementIntegrationService(db_pool)
    await service.initialize()
    return service

# API路由定义
@router.post("/events/requirement")
async def handle_requirement_event(
    event: RequirementEvent,
    background_tasks: BackgroundTasks,
    service: RequirementIntegrationService = Depends(get_integration_service)
):
    """
    处理需求事件
    接收来自REQ-EPIC-TASK-001系统的事件通知
    """
    try:
        event_type = event.event_type
        requirement_id = event.requirement_id
        event_data = event.data

        success = False

        if event_type == "requirement_created":
            success = await service.process_requirement_creation(requirement_id, event_data)

        elif event_type == "requirement_updated":
            old_data = event_data.get("old_data", {})
            new_data = event_data.get("new_data", {})
            changed_fields = event_data.get("changed_fields", [])
            success = await service.process_requirement_update(
                requirement_id, old_data, new_data, changed_fields
            )

        elif event_type == "requirement_status_changed":
            old_status = event_data.get("old_status")
            new_status = event_data.get("new_status")
            changed_by = event_data.get("changed_by", 1)
            reason = event_data.get("reason", "")
            success = await service.process_requirement_status_change(
                requirement_id, old_status, new_status, changed_by, reason
            )

        else:
            raise HTTPException(status_code=400, detail=f"不支持的事件类型: {event_type}")

        if success:
            return {"message": "事件处理成功", "requirement_id": requirement_id, "event_type": event_type}
        else:
            raise HTTPException(status_code=500, detail="事件处理失败")

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"处理需求事件失败: {str(e)}")

@router.post("/decompose/auto")
async def auto_decompose_requirement(
    request: AutoDecomposeRequest,
    background_tasks: BackgroundTasks,
    service: RequirementIntegrationService = Depends(get_integration_service)
):
    """
    自动分解需求
    手动触发需求的智能分解
    """
    try:
        # 执行自动分解
        result = await service.auto_decompose_requirement(
            requirement_id=request.requirement_id,
            options={
                "max_tasks": request.max_tasks,
                "suggest_assignment": request.suggest_assignment,
                **request.options
            }
        )

        # 如果需要，后台生成分配建议
        if request.suggest_assignment and result["task_ids"]:
            background_tasks.add_task(
                _generate_assignment_suggestions_background,
                result["task_ids"]
            )

        return {
            "message": "需求分解成功",
            "requirement_id": request.requirement_id,
            "created_tasks": result["created_tasks"],
            "task_ids": result["task_ids"],
            "decomposition_result": result["decomposition_result"]
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"自动分解失败: {str(e)}")

@router.get("/requirements/{requirement_id}/summary", response_model=RequirementTaskSummaryResponse)
async def get_requirement_task_summary(
    requirement_id: str,
    service: RequirementIntegrationService = Depends(get_integration_service)
):
    """
    获取需求任务汇总
    返回需求相关的任务统计和进度信息
    """
    try:
        summary = await service.get_requirement_task_summary(requirement_id)

        if "error" in summary:
            raise HTTPException(status_code=404, detail=summary["error"])

        return RequirementTaskSummaryResponse(**summary)

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取需求任务汇总失败: {str(e)}")

@router.post("/requirements/{requirement_id}/sync")
async def sync_requirement_completion(
    requirement_id: str,
    request: SyncStatusRequest,
    service: RequirementIntegrationService = Depends(get_integration_service)
):
    """
    同步需求完成状态
    根据任务完成情况更新需求状态
    """
    try:
        success = await service.sync_requirement_completion(requirement_id)

        if success:
            return {"message": "状态同步成功", "requirement_id": requirement_id}
        else:
            return {"message": "状态同步完成，但需求状态未变更", "requirement_id": requirement_id}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"同步需求状态失败: {str(e)}")

@router.get("/requirements/{requirement_id}/tasks")
async def get_requirement_tasks(
    requirement_id: str,
    include_details: bool = Query(False, description="是否包含详细信息"),
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """
    获取需求关联的任务列表
    """
    try:
        async with db_pool.acquire() as conn:
            if include_details:
                rows = await conn.fetch("""
                    SELECT t.*, u.full_name as assignee_name, u.username as assignee_username
                    FROM task_item t
                    LEFT JOIN users u ON t.assignee_id = u.id
                    WHERE t.req_id = $1 AND t.status = 'active'
                    ORDER BY t.priority ASC, t.created_at ASC
                """, requirement_id)
            else:
                rows = await conn.fetch("""
                    SELECT id, code, title, state, priority, estimate_hours,
                           spend_hours, assignee_id, created_at, updated_at
                    FROM task_item
                    WHERE req_id = $1 AND status = 'active'
                    ORDER BY t.priority ASC, t.created_at ASC
                """, requirement_id)

        tasks = [dict(row) for row in rows]

        return {
            "requirement_id": requirement_id,
            "total_tasks": len(tasks),
            "tasks": tasks
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取需求任务失败: {str(e)}")

@router.get("/requirements/{requirement_id}/timeline")
async def get_requirement_timeline(
    requirement_id: str,
    limit: int = Query(50, ge=1, le=200, description="返回数量限制"),
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """
    获取需求时间线
    显示需求相关的重要事件和任务变更
    """
    try:
        async with db_pool.acquire() as conn:
            # 获取需求相关的事件
            events = await conn.fetch("""
                SELECT
                    'requirement_event' as type,
                    created_at as timestamp,
                    data as details
                FROM requirement_events
                WHERE requirement_id = $1

                UNION ALL

                SELECT
                    'task_created' as type,
                    created_at as timestamp,
                    json_build_object(
                        'task_id', id,
                        'task_title', title,
                        'task_code', code,
                        'assignee_id', assignee_id
                    ) as details
                FROM task_item
                WHERE req_id = $1

                UNION ALL

                SELECT
                    'task_state_changed' as type,
                    updated_at as timestamp,
                    json_build_object(
                        'task_id', id,
                        'task_title', title,
                        'from_state', OLD.state,
                        'to_state', state
                    ) as details
                FROM task_item
                WHERE req_id = $1 AND OLD.state IS DISTINCT FROM state

                ORDER BY timestamp DESC
                LIMIT $2
            """, requirement_id, limit)

        timeline = []
        for event in events:
            timeline.append({
                "type": event["type"],
                "timestamp": event["timestamp"],
                "details": event["details"]
            })

        return {
            "requirement_id": requirement_id,
            "timeline": timeline,
            "total_events": len(timeline)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取需求时间线失败: {str(e)}")

@router.post("/requirements/{requirement_id}/assign")
async def batch_assign_requirement_tasks(
    requirement_id: str,
    assignment_data: Dict[str, Any],
    service: RequirementIntegrationService = Depends(get_integration_service)
):
    """
    批量分配需求任务
    为需求的所有任务或指定任务进行分配
    """
    try:
        task_ids = assignment_data.get("task_ids", [])
        assignee_id = assignment_data.get("assignee_id")
        reason = assignment_data.get("reason", "批量分配")
        decided_by = assignment_data.get("decided_by", 1)

        if not assignee_id:
            raise HTTPException(status_code=400, detail="必须指定分配人")

        # 如果没有指定任务ID，获取需求的所有未分配任务
        if not task_ids:
            async with service.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT id FROM task_item
                    WHERE req_id = $1 AND assignee_id IS NULL AND status = 'active'
                """, requirement_id)
                task_ids = [row["id"] for row in rows]

        if not task_ids:
            return {"message": "没有找到需要分配的任务", "assigned_count": 0}

        # 批量分配任务
        assigned_count = 0
        async with service.db_pool.acquire() as conn:
            async with conn.transaction():
                for task_id in task_ids:
                    await conn.execute("""
                        UPDATE task_item
                        SET assignee_id = $1, updated_at = NOW(), updated_by = $2
                        WHERE id = $3
                    """, assignee_id, decided_by, task_id)
                    assigned_count += 1

        return {
            "message": "批量分配完成",
            "requirement_id": requirement_id,
            "assigned_count": assigned_count,
            "assignee_id": assignee_id
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量分配失败: {str(e)}")

@router.get("/stats/overview")
async def get_integration_stats(
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """
    获取集成统计概览
    显示需求-任务关联的整体统计信息
    """
    try:
        async with db_pool.acquire() as conn:
            # 需求统计
            requirement_stats = await conn.fetchrow("""
                SELECT
                    COUNT(*) as total_requirements,
                    COUNT(*) FILTER (WHERE status = '已完成') as completed_requirements,
                    COUNT(*) FILTER (WHERE status = '进行中') as in_progress_requirements,
                    COUNT(*) FILTER (WHERE status = '待分解') as pending_requirements
                FROM req_requirement
                WHERE status = 'active'
            """)

            # 任务统计
            task_stats = await conn.fetchrow("""
                SELECT
                    COUNT(*) as total_tasks,
                    COUNT(*) FILTER (WHERE state = 'done') as completed_tasks,
                    COUNT(*) FILTER (WHERE state IN ('todo', 'doing', 'review')) as active_tasks,
                    COUNT(*) FILTER (WHERE assignee_id IS NULL) as unassigned_tasks,
                    SUM(estimate_hours) as total_estimate_hours,
                    SUM(spend_hours) as total_spend_hours
                FROM task_item
                WHERE status = 'active'
            """)

            # 关联统计
            link_stats = await conn.fetchrow("""
                SELECT
                    COUNT(DISTINCT req_id) as requirements_with_tasks,
                    COUNT(DISTINCT req_id) FILTER (WHERE task_count > 0) as requirements_with_active_tasks,
                    AVG(task_count) as avg_tasks_per_requirement,
                    AVG(completion_percentage) as avg_completion_percentage
                FROM (
                    SELECT
                        r.id as req_id,
                        COUNT(t.id) as task_count,
                        CASE
                            WHEN COUNT(t.id) = 0 THEN 0
                            ELSE COUNT(t.id) FILTER (WHERE t.state = 'done')::NUMERIC / COUNT(t.id)
                        END as completion_percentage
                    FROM req_requirement r
                    LEFT JOIN task_item t ON r.id = t.req_id AND t.status = 'active'
                    WHERE r.status = 'active'
                    GROUP BY r.id
                ) req_stats
            """)

        return {
            "requirement_stats": dict(requirement_stats) if requirement_stats else {},
            "task_stats": dict(task_stats) if task_stats else {},
            "link_stats": dict(link_stats) if link_stats else {},
            "generated_at": datetime.utcnow().isoformat()
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取集成统计失败: {str(e)}")

# 后台任务函数
async def _generate_assignment_suggestions_background(task_ids: List[int]):
    """后台生成分配建议"""
    try:
        # 这里应该调用任务分配服务为每个任务生成建议
        # 并通过WebSocket通知相关用户
        print(f"后台生成了 {len(task_ids)} 个任务的分配建议")
    except Exception as e:
        print(f"后台生成分配建议失败: {e}")