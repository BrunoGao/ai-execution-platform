"""
WebSocket API路由
"""

from typing import Optional
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
import logging

from ..services.websocket_service import get_websocket_service, connection_manager
from .main import get_db_pool

logger = logging.getLogger(__name__)
security = HTTPBearer()

router = APIRouter()

async def get_current_user_websocket(
    websocket: WebSocket,
    token: Optional[str] = Query(None)
) -> int:
    """WebSocket用户认证"""

    # 从查询参数获取token
    if not token:
        # 尝试从Authorization header获取
        auth_header = websocket.headers.get("authorization")
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header[7:]

    if not token:
        await websocket.close(code=4001, reason="未提供认证token")
        return None

    try:
        # 验证JWT token
        # 这里应该使用实际的JWT密钥和验证逻辑
        payload = jwt.decode(token, "your-secret-key", algorithms=["HS256"])
        user_id = payload.get("user_id")

        if not user_id:
            await websocket.close(code=4003, reason="无效的token")
            return None

        return int(user_id)

    except jwt.ExpiredSignatureError:
        await websocket.close(code=4002, reason="Token已过期")
        return None
    except jwt.InvalidTokenError:
        await websocket.close(code=4003, reason="无效的token")
        return None
    except Exception as e:
        logger.error(f"WebSocket认证失败: {e}")
        await websocket.close(code=4000, reason="认证失败")
        return None

@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    token: Optional[str] = Query(None),
    db_pool = Depends(get_db_pool)
):
    """WebSocket连接端点"""

    # 用户认证
    user_id = await get_current_user_websocket(websocket, token)
    if user_id is None:
        return

    # 获取WebSocket服务
    ws_service = get_websocket_service()
    if not ws_service:
        logger.error("WebSocket服务未初始化")
        await websocket.close(code=4000, reason="服务不可用")
        return

    try:
        # 处理连接
        await ws_service.handle_connection(websocket, user_id)

    except WebSocketDisconnect:
        logger.info(f"用户 {user_id} WebSocket连接断开")
    except Exception as e:
        logger.error(f"WebSocket连接处理失败: {e}")
        await websocket.close(code=4000, reason="连接错误")

@router.get("/ws/stats")
async def get_websocket_stats():
    """获取WebSocket连接统计"""
    stats = connection_manager.get_connection_stats()
    return {
        "status": "success",
        "data": stats
    }

# 临时测试端点 - 生产环境中应该移除
@router.get("/ws/notify/{user_id}")
async def test_notify_user(
    user_id: int,
    message: str = "测试消息"
):
    """测试向指定用户发送消息"""
    try:
        from datetime import datetime

        test_message = {
            "type": "test_notification",
            "message": message,
            "timestamp": datetime.utcnow().isoformat()
        }

        success = await connection_manager.send_personal_message(user_id, test_message)

        return {
            "status": "success" if success else "failed",
            "message": f"向用户 {user_id} 发送消息 {'成功' if success else '失败'}"
        }

    except Exception as e:
        logger.error(f"测试发送消息失败: {e}")
        return {
            "status": "error",
            "message": f"发送失败: {str(e)}"
        }