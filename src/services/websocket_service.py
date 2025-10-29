#!/usr/bin/env python3
"""
WebSocket实时通信服务
支持任务状态变更、分配通知、工作负载更新等实时推送
"""

import json
import logging
import asyncio
from typing import Dict, List, Set, Any, Optional
from datetime import datetime
import uuid
from dataclasses import dataclass, asdict
from enum import Enum

import websockets
from fastapi import WebSocket, WebSocketDisconnect
from fastapi.websockets import WebSocketState
import asyncpg

logger = logging.getLogger(__name__)

class MessageType(Enum):
    """消息类型枚举"""
    TASK_UPDATED = "task_updated"
    TASK_ASSIGNED = "task_assigned"
    TASK_STATE_CHANGED = "task_state_changed"
    WORKLOAD_UPDATED = "workload_updated"
    ASSIGNMENT_SUGGESTION = "assignment_suggestion"
    SYSTEM_NOTIFICATION = "system_notification"
    PROJECT_UPDATE = "project_update"
    SPRINT_UPDATE = "sprint_update"

@dataclass
class WebSocketMessage:
    """WebSocket消息"""
    type: MessageType
    data: Dict[str, Any]
    timestamp: datetime
    id: str = None

    def __post_init__(self):
        if self.id is None:
            self.id = str(uuid.uuid4())

class ConnectionManager:
    """WebSocket连接管理器"""

    def __init__(self):
        # 存储活跃连接 {user_id: {connection_id: websocket}}
        self.active_connections: Dict[int, Dict[str, WebSocket]] = {}
        # 存储用户订阅的频道 {user_id: {channel_set}}
        self.user_subscriptions: Dict[int, Set[str]] = {}
        # 存储房间订阅 {room: {user_id: set}}
        self.room_subscriptions: Dict[str, Set[int]] = {}

    async def connect(self, websocket: WebSocket, user_id: int) -> str:
        """建立连接"""
        await websocket.accept()

        connection_id = str(uuid.uuid4())

        if user_id not in self.active_connections:
            self.active_connections[user_id] = {}
            self.user_subscriptions[user_id] = set()

        self.active_connections[user_id][connection_id] = websocket

        logger.info(f"用户 {user_id} 建立WebSocket连接: {connection_id}")

        # 发送连接成功消息
        await self.send_personal_message(user_id, {
            "type": "connection_established",
            "connection_id": connection_id,
            "user_id": user_id,
            "timestamp": datetime.utcnow().isoformat()
        })

        return connection_id

    def disconnect(self, user_id: int, connection_id: str):
        """断开连接"""
        if (user_id in self.active_connections and
            connection_id in self.active_connections[user_id]):

            del self.active_connections[user_id][connection_id]

            # 如果用户没有其他连接，清理用户数据
            if not self.active_connections[user_id]:
                del self.active_connections[user_id]
                if user_id in self.user_subscriptions:
                    del self.user_subscriptions[user_id]

                # 清理房间订阅
                for room, users in self.room_subscriptions.items():
                    users.discard(user_id)
                    if not users:
                        del self.room_subscriptions[room]

            logger.info(f"用户 {user_id} 断开WebSocket连接: {connection_id}")

    async def send_personal_message(self, user_id: int, message: Dict[str, Any]):
        """发送个人消息"""
        if user_id not in self.active_connections:
            return False

        disconnected_connections = []

        for connection_id, websocket in self.active_connections[user_id].items():
            try:
                if websocket.client_state == WebSocketState.CONNECTED:
                    await websocket.send_text(json.dumps(message, ensure_ascii=False, default=str))
                else:
                    disconnected_connections.append(connection_id)
            except Exception as e:
                logger.error(f"发送消息失败 (连接 {connection_id}): {e}")
                disconnected_connections.append(connection_id)

        # 清理断开的连接
        for connection_id in disconnected_connections:
            self.disconnect(user_id, connection_id)

        return len(disconnected_connections) == 0

    async def broadcast_to_room(self, room: str, message: Dict[str, Any]):
        """向房间广播消息"""
        if room not in self.room_subscriptions:
            return

        message_data = {
            **message,
            "room": room,
            "timestamp": datetime.utcnow().isoformat()
        }

        # 向房间内所有用户发送消息
        for user_id in self.room_subscriptions[room].copy():
            await self.send_personal_message(user_id, message_data)

    async def subscribe_to_room(self, user_id: int, room: str):
        """订阅房间"""
        if user_id not in self.user_subscriptions:
            return

        self.user_subscriptions[user_id].add(room)

        if room not in self.room_subscriptions:
            self.room_subscriptions[room] = set()

        self.room_subscriptions[room].add(user_id)

        logger.info(f"用户 {user_id} 订阅房间: {room}")

    async def unsubscribe_from_room(self, user_id: int, room: str):
        """取消订阅房间"""
        if user_id not in self.user_subscriptions:
            return

        self.user_subscriptions[user_id].discard(room)

        if room in self.room_subscriptions:
            self.room_subscriptions[room].discard(user_id)
            if not self.room_subscriptions[room]:
                del self.room_subscriptions[room]

        logger.info(f"用户 {user_id} 取消订阅房间: {room}")

    def get_user_rooms(self, user_id: int) -> Set[str]:
        """获取用户订阅的房间"""
        return self.user_subscriptions.get(user_id, set())

    def get_room_users(self, room: str) -> Set[int]:
        """获取房间内的用户"""
        return self.room_subscriptions.get(room, set())

class WebSocketService:
    """WebSocket服务"""

    def __init__(self, db_pool: asyncpg.Pool):
        self.db_pool = db_pool
        self.connection_manager = ConnectionManager()

    async def handle_connection(self, websocket: WebSocket, user_id: int):
        """处理WebSocket连接"""
        connection_id = await self.connection_manager.connect(websocket, user_id)

        try:
            # 用户自动订阅相关房间
            await self._auto_subscribe_user_rooms(user_id)

            # 消息处理循环
            while True:
                try:
                    # 接收客户端消息
                    data = await websocket.receive_text()
                    await self._handle_client_message(user_id, data)

                except WebSocketDisconnect:
                    break
                except Exception as e:
                    logger.error(f"处理WebSocket消息失败 (用户 {user_id}): {e}")
                    break

        finally:
            self.connection_manager.disconnect(user_id, connection_id)

    async def _auto_subscribe_user_rooms(self, user_id: int):
        """自动订阅用户相关房间"""
        try:
            async with self.db_pool.acquire() as conn:
                # 获取用户参与的项目
                projects = await conn.fetch("""
                    SELECT DISTINCT project_id FROM project_members
                    WHERE user_id = $1
                """, user_id)

                # 订阅项目房间
                for project in projects:
                    await self.connection_manager.subscribe_to_room(
                        user_id, f"project_{project['project_id']}"
                    )

                # 获取用户当前活跃的冲刺
                sprints = await conn.fetch("""
                    SELECT DISTINCT sprint_id FROM task_item
                    WHERE assignee_id = $1 AND state IN ('todo', 'doing', 'review')
                """, user_id)

                # 订阅冲刺房间
                for sprint in sprints:
                    await self.connection_manager.subscribe_to_room(
                        user_id, f"sprint_{sprint['sprint_id']}"
                    )

                # 订阅个人房间
                await self.connection_manager.subscribe_to_room(user_id, f"user_{user_id}")

        except Exception as e:
            logger.error(f"自动订阅房间失败 (用户 {user_id}): {e}")

    async def _handle_client_message(self, user_id: int, message_data: str):
        """处理客户端消息"""
        try:
            message = json.loads(message_data)
            message_type = message.get('type')

            if message_type == 'subscribe':
                # 订阅房间
                room = message.get('room')
                if room:
                    await self.connection_manager.subscribe_to_room(user_id, room)

            elif message_type == 'unsubscribe':
                # 取消订阅房间
                room = message.get('room')
                if room:
                    await self.connection_manager.unsubscribe_from_room(user_id, room)

            elif message_type == 'ping':
                # 心跳响应
                await self.connection_manager.send_personal_message(user_id, {
                    "type": "pong",
                    "timestamp": datetime.utcnow().isoformat()
                })

            else:
                logger.warning(f"未知消息类型: {message_type}")

        except json.JSONDecodeError:
            logger.error(f"无效的JSON消息: {message_data}")
        except Exception as e:
            logger.error(f"处理客户端消息失败: {e}")

    async def notify_task_updated(self, task_id: int, changes: Dict[str, Any]):
        """通知任务更新"""
        try:
            # 获取任务详情
            async with self.db_pool.acquire() as conn:
                task = await conn.fetchrow("""
                    SELECT t.*, r.project_id, p.name as project_name
                    FROM task_item t
                    JOIN req_requirement r ON t.req_id = r.id
                    JOIN projects p ON r.project_id = p.id
                    WHERE t.id = $1
                """, task_id)

                if not task:
                    return

                task_dict = dict(task)
                project_id = task_dict['project_id']

            message = WebSocketMessage(
                type=MessageType.TASK_UPDATED,
                data={
                    "task": task_dict,
                    "changes": changes,
                    "updated_by": changes.get('updated_by'),
                    "project_id": project_id
                },
                timestamp=datetime.utcnow()
            )

            # 发送给相关用户
            await self._notify_task_related_users(task_dict, asdict(message))

        except Exception as e:
            logger.error(f"通知任务更新失败: {e}")

    async def notify_task_assigned(self, task_id: int, assignee_id: int, assigned_by: int):
        """通知任务分配"""
        try:
            # 获取任务详情
            async with self.db_pool.acquire() as conn:
                task = await conn.fetchrow("""
                    SELECT t.*, r.project_id, u1.username as assignee_name,
                           u2.username as assigned_by_name
                    FROM task_item t
                    JOIN req_requirement r ON t.req_id = r.id
                    JOIN users u1 ON t.assignee_id = u1.id
                    JOIN users u2 ON $2 = u2.id
                    WHERE t.id = $1
                """, task_id, assigned_by)

                if not task:
                    return

                task_dict = dict(task)

            message = WebSocketMessage(
                type=MessageType.TASK_ASSIGNED,
                data={
                    "task": task_dict,
                    "assignee_id": assignee_id,
                    "assigned_by": assigned_by,
                    "assignee_name": task_dict.get('assignee_name'),
                    "assigned_by_name": task_dict.get('assigned_by_name'),
                    "project_id": task_dict['project_id']
                },
                timestamp=datetime.utcnow()
            )

            # 发送给被分配人、分配人和项目相关成员
            target_users = {assignee_id, assigned_by}
            await self._notify_project_members(task_dict['project_id'], target_users, asdict(message))

        except Exception as e:
            logger.error(f"通知任务分配失败: {e}")

    async def notify_task_state_changed(self, task_id: int, from_state: str, to_state: str, changed_by: int):
        """通知任务状态变更"""
        try:
            # 获取任务详情
            async with self.db_pool.acquire() as conn:
                task = await conn.fetchrow("""
                    SELECT t.*, r.project_id, u.username as changed_by_name
                    FROM task_item t
                    JOIN req_requirement r ON t.req_id = r.id
                    JOIN users u ON $4 = u.id
                    WHERE t.id = $1
                """, task_id, from_state, to_state, changed_by)

                if not task:
                    return

                task_dict = dict(task)

            message = WebSocketMessage(
                type=MessageType.TASK_STATE_CHANGED,
                data={
                    "task": task_dict,
                    "from_state": from_state,
                    "to_state": to_state,
                    "changed_by": changed_by,
                    "changed_by_name": task_dict.get('changed_by_name'),
                    "project_id": task_dict['project_id']
                },
                timestamp=datetime.utcnow()
            )

            # 发送给项目相关成员
            await self._notify_project_members(task_dict['project_id'], set(), asdict(message))

        except Exception as e:
            logger.error(f"通知任务状态变更失败: {e}")

    async def notify_workload_updated(self, user_ids: List[int], week_start: date):
        """通知工作负载更新"""
        try:
            # 获取工作负载数据
            async with self.db_pool.acquire() as conn:
                workload_data = []
                for user_id in user_ids:
                    data = await conn.fetchrow("""
                        SELECT * FROM workload_snapshot
                        WHERE user_id = $1 AND week_start = $2
                    """, user_id, week_start)

                    if data:
                        workload_data.append(dict(data))

            if not workload_data:
                return

            message = WebSocketMessage(
                type=MessageType.WORKLOAD_UPDATED,
                data={
                    "workload_data": workload_data,
                    "week_start": week_start.isoformat()
                },
                timestamp=datetime.utcnow()
            )

            # 发送给指定用户和管理员
            for user_id in user_ids:
                await self.connection_manager.send_personal_message(user_id, asdict(message))

            # 发送给项目经理
            await self._notify_project_managers(asdict(message))

        except Exception as e:
            logger.error(f"通知工作负载更新失败: {e}")

    async def notify_assignment_suggestion(self, task_id: int, suggestion_data: Dict[str, Any]):
        """通知分配建议"""
        try:
            # 获取任务项目经理
            async with self.db_pool.acquire() as conn:
                project_id = await conn.fetchval("""
                    SELECT r.project_id FROM task_item t
                    JOIN req_requirement r ON t.req_id = r.id
                    WHERE t.id = $1
                """, task_id)

                if not project_id:
                    return

                # 获取项目经理
                pm_ids = await conn.fetch("""
                    SELECT user_id FROM project_members
                    WHERE project_id = $1 AND roles @> ARRAY['pm']
                """, project_id)

            message = WebSocketMessage(
                type=MessageType.ASSIGNMENT_SUGGESTION,
                data={
                    "task_id": task_id,
                    "suggestion": suggestion_data,
                    "project_id": project_id
                },
                timestamp=datetime.utcnow()
            )

            # 发送给项目经理
            for pm in pm_ids:
                await self.connection_manager.send_personal_message(pm['user_id'], asdict(message))

        except Exception as e:
            logger.error(f"通知分配建议失败: {e}")

    async def notify_system_message(self, message: str, level: str = "info", target_users: List[int] = None):
        """发送系统通知"""
        try:
            message_obj = WebSocketMessage(
                type=MessageType.SYSTEM_NOTIFICATION,
                data={
                    "message": message,
                    "level": level,
                    "target_users": target_users
                },
                timestamp=datetime.utcnow()
            )

            if target_users:
                # 发送给指定用户
                for user_id in target_users:
                    await self.connection_manager.send_personal_message(user_id, asdict(message_obj))
            else:
                # 广播给所有用户
                for user_id in self.connection_manager.active_connections.keys():
                    await self.connection_manager.send_personal_message(user_id, asdict(message_obj))

        except Exception as e:
            logger.error(f"发送系统通知失败: {e}")

    async def _notify_task_related_users(self, task: Dict[str, Any], message: Dict[str, Any]):
        """通知任务相关用户"""
        try:
            target_users = set()

            # 任务分配人
            if task.get('assignee_id'):
                target_users.add(task['assignee_id'])

            # 任务创建者
            if task.get('created_by'):
                target_users.add(task['created_by'])

            # 任务报告人
            if task.get('reporter_id'):
                target_users.add(task['reporter_id'])

            # 项目成员
            await self._notify_project_members(task['project_id'], target_users, message)

        except Exception as e:
            logger.error(f"通知任务相关用户失败: {e}")

    async def _notify_project_members(self, project_id: int, additional_users: Set[int], message: Dict[str, Any]):
        """通知项目成员"""
        try:
            # 向项目房间广播
            await self.connection_manager.broadcast_to_room(f"project_{project_id}", message)

            # 发送给额外用户
            for user_id in additional_users:
                await self.connection_manager.send_personal_message(user_id, message)

        except Exception as e:
            logger.error(f"通知项目成员失败: {e}")

    async def _notify_project_managers(self, message: Dict[str, Any]):
        """通知项目经理"""
        try:
            # 这里可以实现对所有项目经理的广播
            # 或者向特定的管理员房间发送
            await self.connection_manager.broadcast_to_room("managers", message)

        except Exception as e:
            logger.error(f"通知项目经理失败: {e}")

    def get_connection_stats(self) -> Dict[str, Any]:
        """获取连接统计信息"""
        total_connections = sum(
            len(connections) for connections in self.active_connections.values()
        )

        total_users = len(self.active_connections)
        total_rooms = len(self.room_subscriptions)

        return {
            "total_users": total_users,
            "total_connections": total_connections,
            "total_rooms": total_rooms,
            "room_details": {
                room: len(users) for room, users in self.room_subscriptions.items()
            }
        }

# 全局连接管理器实例
connection_manager = ConnectionManager()
websocket_service = None

def get_websocket_service() -> WebSocketService:
    """获取WebSocket服务实例"""
    global websocket_service
    return websocket_service

def set_websocket_service(service: WebSocketService):
    """设置WebSocket服务实例"""
    global websocket_service
    websocket_service = service