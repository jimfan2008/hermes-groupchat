import json
import uuid
import asyncio
import logging
from datetime import datetime
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from ..models import Message, MeetingOutcome
from ..database.store import store
from ..services.coordinator import coordinator

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

router = APIRouter()


class ConnectionManager:
    """WebSocket 连接管理器"""

    def __init__(self):
        self.active_connections: Dict[str, WebSocket] = {}
        # group_id -> set of client_ids
        self.group_subscriptions: Dict[str, Set[str]] = {}

    async def connect(self, websocket: WebSocket, client_id: str):
        await websocket.accept()
        self.active_connections[client_id] = websocket

    def disconnect(self, client_id: str):
        if client_id in self.active_connections:
            del self.active_connections[client_id]

        # 从所有群组订阅中移除
        for group_id in self.group_subscriptions:
            self.group_subscriptions[group_id].discard(client_id)

    def subscribe_to_group(self, client_id: str, group_id: str):
        if group_id not in self.group_subscriptions:
            self.group_subscriptions[group_id] = set()
        self.group_subscriptions[group_id].add(client_id)

    def unsubscribe_from_group(self, client_id: str, group_id: str):
        if group_id in self.group_subscriptions:
            self.group_subscriptions[group_id].discard(client_id)

    async def send_to_client(self, client_id: str, message: dict):
        if client_id in self.active_connections:
            ws = self.active_connections[client_id]
            await ws.send_json(message)

    async def broadcast_to_group(self, group_id: str, message: dict):
        if group_id in self.group_subscriptions:
            for client_id in self.group_subscriptions[group_id]:
                await self.send_to_client(client_id, message)


manager = ConnectionManager()


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 端点"""
    client_id = str(uuid.uuid4())
    await manager.connect(websocket, client_id)

    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            # 处理不同类型的消息
            msg_type = message.get("type")

            if msg_type == "subscribe":
                # 订阅群组
                group_id = message.get("group_id")
                if group_id:
                    manager.subscribe_to_group(client_id, group_id)
                    await manager.send_to_client(client_id, {
                        "type": "subscribed",
                        "group_id": group_id
                    })

            elif msg_type == "unsubscribe":
                # 取消订阅群组
                group_id = message.get("group_id")
                if group_id:
                    manager.unsubscribe_from_group(client_id, group_id)

            elif msg_type == "send_message":
                # 发送消息到群组
                group_id = message.get("group_id")
                content = message.get("content")

                if group_id and content:
                    await handle_send_message(group_id, content, client_id)

            elif msg_type == "start_meeting":
                # 开始会议 (作为后台任务运行，不阻塞WebSocket接收)
                group_id = message.get("group_id")
                topic = message.get("topic")
                host_agent = message.get("host_agent")
                meeting_type = message.get("meeting_type", "tech_solution")
                duration_minutes = message.get("duration_minutes", 45)
                pre_materials = message.get("pre_materials")
                rules = message.get("rules")

                if group_id and topic and host_agent:
                    logger.info(f"Received start_meeting: group={group_id}, topic={topic}")
                    asyncio.create_task(
                        handle_start_meeting(
                            group_id,
                            topic,
                            host_agent,
                            client_id,
                            meeting_type=meeting_type,
                            duration_minutes=duration_minutes,
                            pre_materials=pre_materials,
                            rules=rules
                        )
                    )
                    logger.info("Meeting task created successfully")

            elif msg_type == "stop_meeting":
                # 停止会议
                group_id = message.get("group_id")
                if group_id:
                    await handle_stop_meeting(group_id, client_id)

            elif msg_type == "meeting_intervention":
                # 用户在会议中与主持人互动
                group_id = message.get("group_id")
                content = message.get("content")
                if group_id and content:
                    asyncio.create_task(
                        handle_meeting_intervention(group_id, content, client_id)
                    )

    except WebSocketDisconnect:
        manager.disconnect(client_id)
    except Exception as e:
        logger.error(f"WebSocket error for client {client_id}: {e}", exc_info=True)
        manager.disconnect(client_id)


async def handle_send_message(group_id: str, content: str, sender_id: str):
    """处理发送消息"""
    group = store.get_group(group_id)
    if not group:
        await manager.send_to_client(sender_id, {
            "type": "error",
            "message": "Group not found"
        })
        return

    # 保存用户消息
    user_message = Message(
        id=str(uuid.uuid4()),
        group_id=group_id,
        sender="user",
        role="user",
        content=content
    )
    store.add_message(group_id, user_message)

    # 广播用户消息
    await manager.broadcast_to_group(group_id, {
        "type": "message_new",
        "message": {
            "id": user_message.id,
            "group_id": user_message.group_id,
            "sender": user_message.sender,
            "role": user_message.role,
            "content": user_message.content,
            "timestamp": user_message.timestamp.isoformat(),
            "is_streaming": False
        }
    })

    # 如果没有成员，直接返回
    if not group.members:
        return

    # 如果正在会议中，不自动触发agent响应
    if group.mode == "meeting":
        return

    # 提取 @ 提及的 agent
    mentioned_agents = []
    import re
    mention_pattern = r'@(\w+)'
    mentions = re.findall(mention_pattern, content)
    for mention in mentions:
        if mention in group.members:
            mentioned_agents.append(mention)

    # 确定要发送的 agent 列表
    target_agents = mentioned_agents if mentioned_agents else group.members
    if not target_agents:
        return

    # 获取对话历史（最近10条）
    history = []
    for msg in store.get_messages(group_id, limit=10):
        history.append({"role": msg.role, "content": msg.content})

    # 自主讨论模式：发送给目标 agents
    asyncio.create_task(dispatch_to_agents(group_id, target_agents, content, history))


async def handle_meeting_intervention(group_id: str, content: str, sender_id: str):
    """处理用户在会议中的干预（建议、指令、议程修改等）"""
    group = store.get_group(group_id)
    if not group or group.mode != "meeting":
        await manager.send_to_client(sender_id, {
            "type": "error",
            "message": "No active meeting in this group"
        })
        return

    # 保存用户消息
    user_message = Message(
        id=str(uuid.uuid4()),
        group_id=group_id,
        sender="user",
        role="user",
        content=content
    )
    store.add_message(group_id, user_message)

    # 广播用户消息
    await manager.broadcast_to_group(group_id, {
        "type": "message_new",
        "message": {
            "id": user_message.id,
            "group_id": user_message.group_id,
            "sender": user_message.sender,
            "role": user_message.role,
            "content": user_message.content,
            "timestamp": user_message.timestamp.isoformat(),
            "is_streaming": False
        }
    })

    # 处理干预
    meeting = coordinator.get_meeting_state(group_id)
    if not meeting or not meeting.is_active:
        return

    logger.info(f"Processing meeting intervention in group {group_id}: {content[:50]}...")

    current_speaker = None
    current_message_id = None

    def progress_callback(profile_name: str, status: str):
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(
                manager.broadcast_to_group(group_id, {
                    "type": "agent_status",
                    "group_id": group_id,
                    "profile_name": profile_name,
                    "status": status
                })
            )
        except Exception as e:
            logger.warning(f"progress_callback error: {e}")

    try:
        async for result in coordinator.handle_intervention(
            group_id, content, progress_callback
        ):
            event = result.get("event", "")
            profile = result.get("profile", "")
            result_content = result.get("content", "")
            data = result.get("data", "")

            if event == "speaking":
                # 主持人发言 - 流式内容
                if profile != current_speaker:
                    if current_message_id and current_speaker:
                        await manager.broadcast_to_group(group_id, {
                            "type": "message_complete",
                            "group_id": group_id,
                            "message_id": current_message_id,
                            "profile_name": current_speaker
                        })

                    current_speaker = profile
                    current_message_id = str(uuid.uuid4())
                    await manager.broadcast_to_group(group_id, {
                        "type": "message_start",
                        "group_id": group_id,
                        "message_id": current_message_id,
                        "profile_name": profile
                    })

                await manager.broadcast_to_group(group_id, {
                    "type": "message_chunk",
                    "group_id": group_id,
                    "message_id": current_message_id,
                    "profile_name": profile,
                    "content": result_content
                })

            elif event == "agenda_updated":
                # 议程已更新
                await manager.broadcast_to_group(group_id, {
                    "type": "meeting_agenda",
                    "group_id": group_id,
                    "agenda": json.loads(data) if data else []
                })

        # 完成最后一条消息
        if current_message_id and current_speaker:
            await manager.broadcast_to_group(group_id, {
                "type": "message_complete",
                "group_id": group_id,
                "message_id": current_message_id,
                "profile_name": current_speaker
            })

    except Exception as e:
        logger.error(f"Meeting intervention error in group {group_id}: {e}", exc_info=True)
        await manager.broadcast_to_group(group_id, {
            "type": "agent_error",
            "group_id": group_id,
            "profile_name": meeting.host_agent,
            "error": str(e)
        })


async def dispatch_to_agents(
    group_id: str,
    profile_names: list,
    message: str,
    history: list
):
    """分发消息给 agents"""

    def progress_callback(profile_name: str, status: str):
        """进度回调"""
        try:
            asyncio.create_task(
                manager.broadcast_to_group(group_id, {
                    "type": "agent_status",
                    "profile_name": profile_name,
                    "status": status
                })
            )
        except Exception as e:
            logger.warning(f"progress_callback error: {e}")

    # 跟踪每个agent的完整响应（用于保存到数据库）
    agent_responses: Dict[str, str] = {}  # profile_name -> accumulated content
    current_speaker = None
    current_message_id = None

    # 使用协调器广播
    async for result in coordinator.discussion_mode(
        profile_names, message, history, progress_callback
    ):
        if "error" in result:
            await manager.broadcast_to_group(group_id, {
                "type": "agent_error",
                "profile_name": result["profile"],
                "error": result["error"]
            })
        else:
            profile = result["profile"]
            content = result.get("content", "")

            # 跟踪发言切换
            if profile != current_speaker:
                # 保存上一位发言者的完整消息
                if current_speaker and current_speaker in agent_responses and agent_responses[current_speaker]:
                    _save_agent_message(group_id, current_speaker, agent_responses[current_speaker])

                # 发送消息开始事件
                current_speaker = profile
                current_message_id = str(uuid.uuid4())
                await manager.broadcast_to_group(group_id, {
                    "type": "message_start",
                    "group_id": group_id,
                    "message_id": current_message_id,
                    "profile_name": profile
                })

                # 初始化响应累积
                if profile not in agent_responses:
                    agent_responses[profile] = ""
                else:
                    agent_responses[profile] = ""

            # 累加内容
            agent_responses[profile] += content

            # 流式内容片段（带 message_id）
            await manager.broadcast_to_group(group_id, {
                "type": "message_chunk",
                "group_id": group_id,
                "message_id": current_message_id,
                "profile_name": profile,
                "content": content
            })

    # 保存最后一位发言者的消息
    if current_speaker and current_speaker in agent_responses and agent_responses[current_speaker]:
        _save_agent_message(group_id, current_speaker, agent_responses[current_speaker])

    # 通知所有 agent 完成
    for profile_name in profile_names:
        if profile_name not in agent_responses or not agent_responses.get(profile_name):
            # 没有发言的agent也需要标记为idle
            pass

        await manager.broadcast_to_group(group_id, {
            "type": "agent_status",
            "profile_name": profile_name,
            "status": "idle"
        })


def _save_agent_message(group_id: str, profile_name: str, content: str):
    """保存 agent 的完整发言到数据库"""
    if not content.strip():
        return
    try:
        msg = Message(
            id=str(uuid.uuid4()),
            group_id=group_id,
            sender=profile_name,
            role="assistant",
            content=content,
            metadata={"type": "discussion_response"}
        )
        store.add_message(group_id, msg)
    except Exception as e:
        logger.error(f"Error saving agent message for {profile_name}: {e}")


async def handle_start_meeting(
    group_id: str,
    topic: str,
    host_agent: str,
    sender_id: str,
    meeting_type: str = "tech_solution",
    duration_minutes: int = 45,
    pre_materials: str | None = None,
    rules: list[str] | None = None
):
    """处理开始会议"""
    logger.info(f"Starting meeting: group={group_id}, topic={topic}, host={host_agent}")
    group = store.get_group(group_id)
    if not group:
        await manager.send_to_client(sender_id, {
            "type": "error",
            "message": "Group not found"
        })
        return

    # 验证主持人是否在群组成员中
    if host_agent not in group.members:
        await manager.send_to_client(sender_id, {
            "type": "error",
            "message": f"Host agent '{host_agent}' is not a member of this group"
        })
        return

    # 验证群组至少有成员
    if len(group.members) < 1:
        await manager.send_to_client(sender_id, {
            "type": "error",
            "message": "Group has no members"
        })
        return

    # 更新群组状态
    store.update_group(group_id, mode="meeting", host_agent=host_agent)

    # 广播会议开始
    await manager.broadcast_to_group(group_id, {
        "type": "meeting_started",
        "group_id": group_id,
        "topic": topic,
        "host_agent": host_agent,
        "participants": group.members,
        "meeting_type": meeting_type,
        "duration_minutes": duration_minutes
    })

    # 添加系统消息
    system_msg = Message(
        id=str(uuid.uuid4()),
        group_id=group_id,
        sender="system",
        role="system",
        content=f"会议开始 | 议题：{topic} | 主持人：{host_agent}",
        metadata={"type": "meeting_start", "topic": topic, "host_agent": host_agent}
    )
    store.add_message(group_id, system_msg)
    await manager.broadcast_to_group(group_id, {
        "type": "message_new",
        "message": {
            "id": system_msg.id,
            "group_id": system_msg.group_id,
            "sender": system_msg.sender,
            "role": system_msg.role,
            "content": system_msg.content,
            "timestamp": system_msg.timestamp.isoformat(),
            "is_streaming": False,
            "metadata": system_msg.metadata
        }
    })

    def progress_callback(profile_name: str, status: str):
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(
                manager.broadcast_to_group(group_id, {
                    "type": "agent_status",
                    "group_id": group_id,
                    "profile_name": profile_name,
                    "status": status
                })
            )
        except Exception as e:
            logger.warning(f"progress_callback error: {e}")

    # 当前正在发言的agent的消息ID（用于追踪流式消息）
    current_message_id = None
    current_speaker = None
    meeting_start_time = datetime.now()

    try:
        async for result in coordinator.meeting_mode(
            group_id,
            group.members,
            host_agent,
            topic,
            meeting_type=meeting_type,
            duration_minutes=duration_minutes,
            pre_materials=pre_materials,
            rules=rules,
            progress_callback=progress_callback
        ):
            event = result.get("event", "")
            profile = result.get("profile", "")
            content = result.get("content", "")
            data = result.get("data", "")

            if event == "phase":
                # 会议阶段变化
                await manager.broadcast_to_group(group_id, {
                    "type": "meeting_phase",
                    "group_id": group_id,
                    "phase": data,
                    "description": content
                })

            elif event == "agenda_ready":
                # 议程已确定
                await manager.broadcast_to_group(group_id, {
                    "type": "meeting_agenda",
                    "group_id": group_id,
                    "agenda": json.loads(data) if data else []
                })

            elif event == "agenda_item_start":
                # 开始讨论新议题
                await manager.broadcast_to_group(group_id, {
                    "type": "meeting_agenda_item",
                    "group_id": group_id,
                    "data": json.loads(data) if data else {},
                    "description": content
                })

            elif event == "grant_speak":
                # 主持人允许某agent发言
                await manager.broadcast_to_group(group_id, {
                    "type": "meeting_grant_speak",
                    "group_id": group_id,
                    "speaker": data,
                    "description": content
                })

            elif event == "speaking":
                # agent正在发言 - 流式内容
                if profile != current_speaker:
                    # 切换发言人 - 结束上一个消息
                    if current_message_id and current_speaker:
                        await manager.broadcast_to_group(group_id, {
                            "type": "message_complete",
                            "group_id": group_id,
                            "message_id": current_message_id,
                            "profile_name": current_speaker
                        })

                    # 创建新的消息
                    current_speaker = profile
                    current_message_id = str(uuid.uuid4())
                    await manager.broadcast_to_group(group_id, {
                        "type": "message_start",
                        "group_id": group_id,
                        "message_id": current_message_id,
                        "profile_name": profile
                    })

                # 发送流式内容
                await manager.broadcast_to_group(group_id, {
                    "type": "message_chunk",
                    "group_id": group_id,
                    "message_id": current_message_id,
                    "profile_name": profile,
                    "content": content
                })

            elif event == "meeting_complete":
                # 会议结束 - 结束最后一条消息
                if current_message_id and current_speaker:
                    await manager.broadcast_to_group(group_id, {
                        "type": "message_complete",
                        "group_id": group_id,
                        "message_id": current_message_id,
                        "profile_name": current_speaker
                    })

                # 发送会议记录
                await manager.broadcast_to_group(group_id, {
                    "type": "meeting_minutes",
                    "group_id": group_id,
                    "minutes": data
                })

        # 会议正常结束
        # 结束最后一个消息（如果还未结束）
        if current_message_id and current_speaker:
            await manager.broadcast_to_group(group_id, {
                "type": "message_complete",
                "group_id": group_id,
                "message_id": current_message_id,
                "profile_name": current_speaker
            })

        # 保存会议记录消息
        meeting_state = coordinator.get_meeting_state(group_id)
        if meeting_state and meeting_state.meeting_minutes:
            minutes_msg = Message(
                id=str(uuid.uuid4()),
                group_id=group_id,
                sender=host_agent,
                role="assistant",
                content=meeting_state.meeting_minutes,
                metadata={"type": "meeting_minutes"}
            )
            store.add_message(group_id, minutes_msg)

        # 保存所有会议发言到数据库
        if meeting_state:
            for entry in meeting_state.conversation_history[:-1]:  # 最后一条已保存为会议记录
                msg = Message(
                    id=str(uuid.uuid4()),
                    group_id=group_id,
                    sender=entry["speaker"],
                    role=entry["role"],
                    content=entry["content"],
                    metadata={"type": "meeting_speech"}
                )
                store.add_message(group_id, msg)

            # 保存会议结果（决议、待办、风险、遗留问题）到结构化数据表
            if meeting_state.decisions or meeting_state.todos or meeting_state.risks or meeting_state.open_issues:
                outcome = MeetingOutcome(
                    id=str(uuid.uuid4()),
                    group_id=group_id,
                    meeting_topic=topic,
                    host_agent=host_agent,
                    started_at=meeting_start_time,
                    ended_at=datetime.now(),
                    minutes=meeting_state.meeting_minutes,
                    decisions=meeting_state.decisions,
                    todos=meeting_state.todos,
                    risks=meeting_state.risks,
                    open_issues=meeting_state.open_issues
                )
                store.save_meeting_outcome(outcome)
                logger.info(f"Saved meeting outcome for group {group_id}: {len(meeting_state.todos)} todos, {len(meeting_state.decisions)} decisions")

                # 为每个待办创建 TaskItem 并分派给对应 agent
                for todo in meeting_state.todos:
                    assignee = todo.get("assignee", "")
                    description = todo.get("description", "")
                    deadline = todo.get("deadline", "")
                    if assignee and description:
                        task = store.create_task(
                            group_id=group_id,
                            assignee=assignee,
                            description=description,
                            deadline=deadline,
                            meeting_id=outcome.id
                        )
                        logger.info(f"Created task {task.id} for {assignee}: {description}")

                        # 广播任务创建事件
                        asyncio.create_task(
                            manager.broadcast_to_group(group_id, {
                                "type": "task_created",
                                "group_id": group_id,
                                "task": {
                                    "id": task.id,
                                    "assignee": task.assignee,
                                    "description": task.description,
                                    "deadline": task.deadline,
                                    "status": task.status,
                                    "created_at": task.created_at.isoformat()
                                }
                            })
                        )

                # 广播会议结果事件
                asyncio.create_task(
                    manager.broadcast_to_group(group_id, {
                        "type": "meeting_outcome_saved",
                        "group_id": group_id,
                        "meeting_outcome": {
                            "id": outcome.id,
                            "meeting_topic": outcome.meeting_topic,
                            "decisions": outcome.decisions,
                            "todos": outcome.todos,
                            "risks": outcome.risks,
                            "open_issues": outcome.open_issues
                        }
                    })
                )

        # 添加结束系统消息
        end_msg = Message(
            id=str(uuid.uuid4()),
            group_id=group_id,
            sender="system",
            role="system",
            content="会议结束",
            metadata={"type": "meeting_end"}
        )
        store.add_message(group_id, end_msg)
        await manager.broadcast_to_group(group_id, {
            "type": "message_new",
            "message": {
                "id": end_msg.id,
                "group_id": end_msg.group_id,
                "sender": end_msg.sender,
                "role": end_msg.role,
                "content": end_msg.content,
                "timestamp": end_msg.timestamp.isoformat(),
                "is_streaming": False,
                "metadata": end_msg.metadata
            }
        })

        # 更新群组状态回讨论模式
        store.update_group(group_id, mode="discussion", host_agent=None)

        await manager.broadcast_to_group(group_id, {
            "type": "meeting_stopped",
            "group_id": group_id
        })

        # 分派会议待办任务给对应 agents
        if meeting_state and meeting_state.todos:
            todo_list_text = "\n".join([
                f"- {t.get('description', '')} (责任人: {t.get('assignee', '')}, 截止: {t.get('deadline', '无')})"
                for t in meeting_state.todos
            ])
            task_announcement = (
                f"会议「{topic}」已结束，以下是会议决策中安排的待办任务，请各成员认领并执行：\n\n"
                f"{todo_list_text}\n\n"
                f"请各负责人确认任务并开始执行。"
            )

            task_msg = Message(
                id=str(uuid.uuid4()),
                group_id=group_id,
                sender="system",
                role="system",
                content=task_announcement,
                metadata={"type": "task_dispatch"}
            )
            store.add_message(group_id, task_msg)

            await manager.broadcast_to_group(group_id, {
                "type": "message_new",
                "message": {
                    "id": task_msg.id,
                    "group_id": task_msg.group_id,
                    "sender": task_msg.sender,
                    "role": task_msg.role,
                    "content": task_msg.content,
                    "timestamp": task_msg.timestamp.isoformat(),
                    "is_streaming": False,
                    "metadata": task_msg.metadata
                }
            })

            # 触发 agents 讨论任务分配
            history = []
            for msg in store.get_messages(group_id, limit=10):
                history.append({"role": msg.role, "content": msg.content})

            asyncio.create_task(
                dispatch_to_agents(group_id, group.members, task_announcement, history)
            )

    except Exception as e:
        logger.error(f"Meeting error in group {group_id}: {e}", exc_info=True)
        await manager.broadcast_to_group(group_id, {
            "type": "agent_error",
            "group_id": group_id,
            "profile_name": host_agent,
            "error": str(e)
        })
        # 恢复讨论模式
        store.update_group(group_id, mode="discussion", host_agent=None)
        await manager.broadcast_to_group(group_id, {
            "type": "meeting_stopped",
            "group_id": group_id
        })


async def handle_stop_meeting(group_id: str, sender_id: str):
    """处理停止会议"""
    group = store.get_group(group_id)
    if not group:
        await manager.send_to_client(sender_id, {
            "type": "error",
            "message": "Group not found"
        })
        return

    # 取消正在进行的会议
    coordinator.cancel_meeting(group_id)

    # 更新群组状态
    store.update_group(group_id, mode="discussion", host_agent=None)

    # 添加系统消息
    end_msg = Message(
        id=str(uuid.uuid4()),
        group_id=group_id,
        sender="system",
        role="system",
        content="会议已被手动结束",
        metadata={"type": "meeting_cancelled"}
    )
    store.add_message(group_id, end_msg)
    await manager.broadcast_to_group(group_id, {
        "type": "message_new",
        "message": {
            "id": end_msg.id,
            "group_id": end_msg.group_id,
            "sender": end_msg.sender,
            "role": end_msg.role,
            "content": end_msg.content,
            "timestamp": end_msg.timestamp.isoformat(),
            "is_streaming": False,
            "metadata": end_msg.metadata
        }
    })

    # 广播会议结束
    await manager.broadcast_to_group(group_id, {
        "type": "meeting_stopped",
        "group_id": group_id
    })
