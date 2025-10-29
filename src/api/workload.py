"""
工作负载管理API路由
"""

from typing import List, Optional
from datetime import date, datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
import asyncpg

from ..services.task_assignment_service import TaskAssignmentService

router = APIRouter()

# Pydantic模型定义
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

class WorkloadTrendResponse(BaseModel):
    """工作负载趋势响应"""
    week_start: date
    assigned_hours: float
    capacity_hours: float
    utilization: float
    task_count: int

class TeamWorkloadSummary(BaseModel):
    """团队工作负载汇总"""
    total_members: int
    active_members: int
    average_utilization: float
    overloaded_members: int
    underloaded_members: int
    total_tasks: int
    high_priority_tasks: int
    week_start: date

# 依赖注入
async def get_db_pool():
    """获取数据库连接池"""
    # 这里应该从应用配置中获取数据库连接池
    pass

async def get_assignment_service(
    db_pool: asyncpg.Pool = Depends(get_db_pool)
) -> TaskAssignmentService:
    """获取任务分配服务"""
    service = TaskAssignmentService(db_pool)
    await service.initialize()
    return service

# API路由定义
@router.get("/overview", response_model=List[WorkloadOverviewResponse])
async def get_workload_overview(
    week_start: Optional[date] = Query(None, description="周开始日期"),
    service: TaskAssignmentService = Depends(get_assignment_service)
):
    """
    获取团队工作负载概览

    返回团队成员当前的工作负载情况
    """
    try:
        if week_start is None:
            # 默认为本周
            today = date.today()
            week_start = today - timedelta(days=today.weekday())

        overview = await service.get_workload_overview(week_start)

        return [WorkloadOverviewResponse(**item) for item in overview]

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取工作负载概览失败: {str(e)}")

@router.get("/trends/{user_id}", response_model=List[WorkloadTrendResponse])
async def get_user_workload_trends(
    user_id: int,
    weeks: int = Query(12, ge=1, le=52, description="趋势周数"),
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """
    获取用户工作负载趋势

    返回指定用户过去几周的工作负载变化趋势
    """
    try:
        # 计算开始日期
        end_date = date.today() - timedelta(days=date.today().weekday())
        start_date = end_date - timedelta(weeks=weeks)

        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT
                    week_start,
                    assigned_hours,
                    capacity_hours,
                    utilization,
                    task_count
                FROM workload_snapshot
                WHERE user_id = $1
                AND week_start >= $2
                AND week_start <= $3
                ORDER BY week_start ASC
            """, user_id, start_date, end_date)

        trends = [
            WorkloadTrendResponse(**dict(row))
            for row in rows
        ]

        return trends

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取工作负载趋势失败: {str(e)}")

@router.get("/team/summary", response_model=TeamWorkloadSummary)
async def get_team_workload_summary(
    week_start: Optional[date] = Query(None, description="周开始日期"),
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """
    获取团队工作负载汇总

    返回团队整体的工作负载统计信息
    """
    try:
        if week_start is None:
            today = date.today()
            week_start = today - timedelta(days=today.weekday())

        async with db_pool.acquire() as conn:
            # 团队汇总统计
            summary = await conn.fetchrow("""
                SELECT
                    COUNT(*) as total_members,
                    COUNT(CASE WHEN ws.utilization > 0 THEN 1 END) as active_members,
                    AVG(ws.utilization) as average_utilization,
                    COUNT(CASE WHEN ws.utilization > 80 THEN 1 END) as overloaded_members,
                    COUNT(CASE WHEN ws.utilization < 50 THEN 1 END) as underloaded_members,
                    SUM(ws.task_count) as total_tasks,
                    SUM(ws.high_priority_tasks) as high_priority_tasks
                FROM workload_snapshot ws
                WHERE ws.week_start = $1
            """, week_start)

        return TeamWorkloadSummary(
            total_members=summary['total_members'],
            active_members=summary['active_members'],
            average_utilization=float(summary['average_utilization'] or 0),
            overloaded_members=summary['overloaded_members'],
            underloaded_members=summary['underloaded_members'],
            total_tasks=summary['total_tasks'],
            high_priority_tasks=summary['high_priority_tasks'],
            week_start=week_start
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取团队汇总失败: {str(e)}")

@router.get("/capacity/{user_id}")
async def get_user_capacity(
    user_id: int,
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """
    获取用户容量信息

    返回用户的容量配置和当前使用情况
    """
    try:
        async with db_pool.acquire() as conn:
            # 用户容量信息
            capacity = await conn.fetchrow("""
                SELECT
                    mp.user_id,
                    mp.capacity_hours_per_week,
                    mp.max_concurrent_tasks,
                    mp.current_workload_hours,
                    mp.availability_percentage,
                    mp.preferred_work_types,
                    u.username,
                    u.full_name
                FROM member_profile mp
                JOIN users u ON mp.user_id = u.id
                WHERE mp.user_id = $1
            """, user_id)

            if not capacity:
                raise HTTPException(status_code=404, detail="用户不存在")

            # 当前任务分布
            task_distribution = await conn.fetch("""
                SELECT
                    t.priority,
                    COUNT(*) as count,
                    SUM(t.estimate_hours) as total_hours
                FROM task_item t
                WHERE t.assignee_id = $1
                AND t.state IN ('todo', 'doing', 'review')
                AND t.status = 'active'
                GROUP BY t.priority
            """, user_id)

            # 技能分布
            skill_usage = await conn.fetch("""
                SELECT
                    skill,
                    COUNT(*) as task_count
                FROM (
                    SELECT unnest(skills_required) as skill
                    FROM task_item
                    WHERE assignee_id = $1
                    AND state IN ('todo', 'doing', 'review')
                    AND status = 'active'
                ) skills
                GROUP BY skill
                ORDER BY task_count DESC
                LIMIT 10
            """, user_id)

        return {
            "user_capacity": dict(capacity),
            "task_distribution": [dict(row) for row in task_distribution],
            "skill_usage": [dict(row) for row in skill_usage]
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取用户容量失败: {str(e)}")

@router.get("/predictions")
async def get_workload_predictions(
    weeks_ahead: int = Query(4, ge=1, le=12, description="预测周数"),
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """
    获取工作负载预测

    基于当前任务和历史趋势预测未来工作负载
    """
    try:
        # 获取当前进行中的任务和预计完成时间
        async with db_pool.acquire() as conn:
            ongoing_tasks = await conn.fetch("""
                SELECT
                    assignee_id,
                    SUM(estimate_hours) as remaining_hours,
                    COUNT(*) as task_count
                FROM task_item
                WHERE state IN ('todo', 'doing', 'review')
                AND status = 'active'
                AND assignee_id IS NOT NULL
                GROUP BY assignee_id
            """)

            user_capacities = await conn.fetch("""
                SELECT user_id, capacity_hours_per_week
                FROM member_profile
                WHERE availability_percentage > 0
            """)

        # 计算预测数据
        predictions = []
        for week_offset in range(1, weeks_ahead + 1):
            future_week_start = date.today() + timedelta(weeks=week_offset)
            future_week_start -= timedelta(days=future_week_start.weekday())

            week_prediction = {
                "week_start": future_week_start.isoformat(),
                "predictions": []
            }

            # 对每个用户进行预测
            for capacity in user_capacities:
                user_id = capacity['user_id']
                weekly_capacity = float(capacity['capacity_hours_per_week'])

                # 查找用户当前剩余工作
                user_workload = next(
                    (w for w in ongoing_tasks if w['assignee_id'] == user_id),
                    None
                )

                if user_workload:
                    # 简化的预测：假设剩余工作在接下来的几周内均匀分配
                    remaining_hours = float(user_workload['remaining_hours'])
                    predicted_hours = min(remaining_hours / max(week_offset, 1), weekly_capacity)
                    predicted_utilization = (predicted_hours / weekly_capacity) * 100
                else:
                    predicted_hours = 0.0
                    predicted_utilization = 0.0

                week_prediction["predictions"].append({
                    "user_id": user_id,
                    "predicted_hours": predicted_hours,
                    "predicted_utilization": predicted_utilization,
                    "weekly_capacity": weekly_capacity
                })

            predictions.append(week_prediction)

        return {"predictions": predictions}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取工作负载预测失败: {str(e)}")

@router.get("/balance/recommendations")
async def get_workload_balance_recommendations(
    db_pool: asyncpg.Pool = Depends(get_db_pool)
):
    """
    获取工作负载均衡建议

    分析当前负载分布并提供重新分配建议
    """
    try:
        async with db_pool.acquire() as conn:
            # 获取当前负载分布
            current_workload = await conn.fetch("""
                SELECT
                    mp.user_id,
                    u.username,
                    u.full_name,
                    mp.capacity_hours_per_week,
                    ws.assigned_hours,
                    ws.utilization,
                    ws.task_count
                FROM member_profile mp
                JOIN users u ON mp.user_id = u.id
                LEFT JOIN workload_snapshot ws ON
                    mp.user_id = ws.user_id AND
                    ws.week_start = date_trunc('week', CURRENT_DATE)
                WHERE mp.availability_percentage > 20
                ORDER BY ws.utilization DESC NULLS LAST
            """)

            # 识别负载不均的情况
            overloaded = []
            underloaded = []

            for item in current_workload:
                utilization = float(item['utilization'] or 0)
                if utilization > 85:  # 超载阈值
                    overloaded.append(dict(item))
                elif utilization < 60:  # 轻负载阈值
                    underloaded.append(dict(item))

            # 生成重新分配建议
            recommendations = []
            if overloaded and underloaded:
                for over in overloaded:
                    for under in underloaded:
                        # 计算可转移的工作量
                        over_utilization = float(over['utilization'])
                        under_utilization = float(under['utilization'] or 0)

                        if over_utilization > 85 and under_utilization < 60:
                            # 可以转移的工作量
                            transfer_hours = min(
                                (over_utilization - 80) * float(over['capacity_hours_per_week']) / 100,
                                (60 - under_utilization) * float(under['capacity_hours_per_week']) / 100
                            )

                            if transfer_hours > 2:  # 至少2小时的转移才有意义
                                recommendations.append({
                                    "from_user": {
                                        "user_id": over['user_id'],
                                        "username": over['username'],
                                        "full_name": over['full_name'],
                                        "current_utilization": over_utilization
                                    },
                                    "to_user": {
                                        "user_id": under['user_id'],
                                        "username": under['username'],
                                        "full_name": under['full_name'],
                                        "current_utilization": under_utilization
                                    },
                                    "recommended_transfer_hours": round(transfer_hours, 1),
                                    "priority": "high" if over_utilization > 95 else "medium"
                                })

            return {
                "analysis": {
                    "total_members": len(current_workload),
                    "overloaded_count": len(overloaded),
                    "underloaded_count": len(underloaded),
                    "balance_score": _calculate_balance_score(current_workload)
                },
                "recommendations": recommendations[:10]  # 返回前10个建议
            }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取负载均衡建议失败: {str(e)}")

def _calculate_balance_score(workload_data: List[dict]) -> float:
    """计算负载均衡分数"""
    if not workload_data:
        return 0.0

    utilizations = [float(item.get('utilization', 0)) for item in workload_data]
    avg_utilization = sum(utilizations) / len(utilizations)

    # 计算标准差
    variance = sum((u - avg_utilization) ** 2 for u in utilizations) / len(utilizations)
    std_dev = variance ** 0.5

    # 均衡分数：标准差越小，分数越高
    balance_score = max(0, 100 - std_dev * 2)
    return round(balance_score, 1)