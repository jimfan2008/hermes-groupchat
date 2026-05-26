from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid


class ProfileInfo(BaseModel):
    """Agent Profile 信息"""
    name: str
    model_default: Optional[str] = None
    model_provider: Optional[str] = None
    gateway_port: Optional[int] = None
    api_key: Optional[str] = None
    personality: Optional[str] = None
    is_running: bool = False
    config_path: str


class Message(BaseModel):
    """聊天消息"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    group_id: str
    sender: str  # profile name 或 "user"
    role: str  # user | assistant | system
    content: str
    timestamp: datetime = Field(default_factory=datetime.now)
    is_streaming: bool = False
    metadata: Dict[str, Any] = {}


class Group(BaseModel):
    """群组"""
    id: str
    name: str
    description: str = ""
    members: List[str] = []  # profile names
    host_agent: Optional[str] = None
    mode: str = "discussion"  # discussion | meeting
    created_at: datetime = Field(default_factory=datetime.now)
    messages: List[Message] = []


class CreateGroupRequest(BaseModel):
    """创建群组请求"""
    name: str
    description: str = ""
    members: List[str] = []


class AddMemberRequest(BaseModel):
    """添加成员请求"""
    profile_name: str


class UpdateGroupRequest(BaseModel):
    """更新群组请求"""
    name: Optional[str] = None
    description: Optional[str] = None
    members: Optional[List[str]] = None
    host_agent: Optional[str] = None
    mode: Optional[str] = None


class SetHostRequest(BaseModel):
    """设置主持 agent 请求"""
    host_agent: str


class SendMessageRequest(BaseModel):
    """发送消息请求"""
    group_id: str
    content: str


class StartMeetingRequest(BaseModel):
    """开始会议请求"""
    group_id: str
    topic: str
    host_agent: str


class StopMeetingRequest(BaseModel):
    """停止会议请求"""
    group_id: str


class MeetingOutcome(BaseModel):
    """会议结果"""
    id: str
    group_id: str
    meeting_topic: str
    host_agent: str
    started_at: datetime
    ended_at: datetime
    minutes: str = ""
    decisions: List[Dict[str, str]] = []
    todos: List[Dict[str, str]] = []
    risks: List[Dict[str, str]] = []
    open_issues: List[Dict[str, str]] = []


class TaskItem(BaseModel):
    """待办任务"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    group_id: str
    meeting_id: Optional[str] = None
    assignee: str
    description: str
    deadline: Optional[str] = None
    status: str = "pending"  # pending | in_progress | completed | blocked
    created_at: datetime = Field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    result: str = ""
