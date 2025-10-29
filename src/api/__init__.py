"""
AI执行平台API模块
"""

from fastapi import APIRouter

# 创建主路由
api_router = APIRouter()

# 导入各模块路由
from .tasks import router as tasks_router
from .workload import router as workload_router

# 注册路由
api_router.include_router(tasks_router, prefix="/tasks", tags=["tasks"])
api_router.include_router(workload_router, prefix="/workload", tags=["workload"])