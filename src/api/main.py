"""
FastAPI 主应用
"""

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import asyncpg
import logging
from contextlib import asynccontextmanager

from .tasks import router as tasks_router
from .workload import router as workload_router
from .websocket import router as websocket_router
from .integration import router as integration_router
from ..services.websocket_service import WebSocketService, set_websocket_service

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 全局变量
db_pool = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时执行
    logger.info("启动 AI 执行平台 API 服务...")

    # 初始化数据库连接池
    global db_pool
    try:
        db_pool = await asyncpg.create_pool(
            host="localhost",
            port=5432,
            database="ai_execution_platform",
            user="postgres",
            password="password",
            min_size=5,
            max_size=20,
            command_timeout=60
        )
        logger.info("数据库连接池初始化成功")

        # 执行数据库迁移（如果需要）
        await run_database_migrations()

        # 初始化WebSocket服务
        ws_service = WebSocketService(db_pool)
        set_websocket_service(ws_service)
        logger.info("WebSocket服务初始化成功")

    except Exception as e:
        logger.error(f"数据库连接失败: {e}")
        raise

    yield

    # 关闭时执行
    logger.info("关闭 API 服务...")
    if db_pool:
        await db_pool.close()
        logger.info("数据库连接池已关闭")

# 创建 FastAPI 应用
app = FastAPI(
    title="AI 执行平台 API",
    description="智能任务分解和分配系统",
    version="1.0.0",
    lifespan=lifespan
)

# CORS 中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:8080"],  # 前端地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 依赖注入：获取数据库连接池
async def get_db_pool() -> asyncpg.Pool:
    if db_pool is None:
        raise HTTPException(status_code=500, detail="数据库连接不可用")
    return db_pool

# 注册路由
app.include_router(tasks_router, prefix="/api/v1/tasks", tags=["tasks"])
app.include_router(workload_router, prefix="/api/v1/workload", tags=["workload"])
app.include_router(websocket_router, prefix="/api/v1/websocket", tags=["websocket"])
app.include_router(integration_router, prefix="/api/v1/integration", tags=["integration"])

# 健康检查
@app.get("/health")
async def health_check():
    """健康检查端点"""
    try:
        if db_pool:
            async with db_pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            return {"status": "healthy", "database": "connected"}
        else:
            return {"status": "unhealthy", "database": "disconnected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "error", "detail": str(e)}

@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "AI 执行平台 API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"全局异常: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "内部服务器错误", "type": type(exc).__name__}
    )

async def run_database_migrations():
    """运行数据库迁移"""
    try:
        migration_files = [
            "db/migrations/001_create_qa_schema.sql",
            "db/migrations/002_create_security_schema.sql",
            "db/migrations/003_create_task_schema.sql",
            "db/migrations/004_create_task_decompose_schema.sql"
        ]

        for migration_file in migration_files:
            try:
                async with db_pool.acquire() as conn:
                    with open(migration_file, 'r', encoding='utf-8') as f:
                        migration_sql = f.read()

                    await conn.execute(migration_sql)
                    logger.info(f"执行迁移文件成功: {migration_file}")

            except Exception as e:
                logger.warning(f"迁移文件 {migration_file} 执行失败（可能已存在）: {e}")

    except Exception as e:
        logger.error(f"数据库迁移失败: {e}")
        # 不抛出异常，允许应用继续启动

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )