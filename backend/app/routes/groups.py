from fastapi import APIRouter, HTTPException
from typing import List
from ..models import Group, CreateGroupRequest, AddMemberRequest, UpdateGroupRequest, SetHostRequest
from ..database.store import store

router = APIRouter(prefix="/api/groups", tags=["groups"])


@router.get("/", response_model=List[Group])
async def list_groups():
    """获取所有群组"""
    try:
        groups = store.get_all_groups()
        return groups
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get groups: {str(e)}")


@router.post("/", response_model=Group)
async def create_group(request: CreateGroupRequest):
    """创建新群组"""
    try:
        group = store.create_group(
            name=request.name,
            description=request.description,
            members=request.members
        )
        return group
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to create group: {str(e)}")


@router.get("/{group_id}", response_model=Group)
async def get_group(group_id: str):
    """获取群组详情"""
    group = store.get_group(group_id)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.put("/{group_id}", response_model=Group)
async def update_group(group_id: str, request: UpdateGroupRequest):
    """更新群组信息"""
    # 只传递非 None 的字段
    update_data = request.model_dump(exclude_none=True)
    group = store.update_group(group_id, **update_data)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.delete("/{group_id}")
async def delete_group(group_id: str):
    """删除群组"""
    success = store.delete_group(group_id)
    if not success:
        raise HTTPException(status_code=404, detail="Group not found")
    return {"message": "Group deleted successfully"}


@router.post("/{group_id}/members", response_model=Group)
async def add_member(group_id: str, request: AddMemberRequest):
    """添加成员到群组"""
    group = store.add_member(group_id, request.profile_name)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.delete("/{group_id}/members/{profile_name}", response_model=Group)
async def remove_member(group_id: str, profile_name: str):
    """从群组移除成员"""
    group = store.remove_member(group_id, profile_name)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.post("/{group_id}/host", response_model=Group)
async def set_host_agent(group_id: str, request: SetHostRequest):
    """设置主持 agent"""
    group = store.update_group(group_id, host_agent=request.host_agent)
    if not group:
        raise HTTPException(status_code=404, detail="Group not found")
    return group


@router.get("/{group_id}/outcomes")
async def get_meeting_outcomes(group_id: str):
    """获取群组的会议结果"""
    from ..models import MeetingOutcome
    outcomes = store.get_meeting_outcomes(group_id)
    return outcomes


@router.get("/{group_id}/messages")
async def get_group_messages(group_id: str, limit: int = 200):
    """获取群组历史消息"""
    from ..models import Message
    messages = store.get_messages(group_id, limit=limit)
    return messages


@router.get("/{group_id}/tasks")
async def get_group_tasks(group_id: str):
    """获取群组的待办任务"""
    tasks = store.get_pending_tasks()
    # 过滤当前群组的任务
    return [t for t in tasks if t.group_id == group_id]


@router.put("/tasks/{task_id}/status")
async def update_task_status(task_id: str, status: str, result: str = ""):
    """更新任务状态"""
    store.update_task_status(task_id, status, result)
    return {"message": "Task status updated"}


@router.get("/tasks/pending")
async def get_pending_tasks(assignee: str = None):
    """获取待办任务，可按负责人筛选"""
    tasks = store.get_pending_tasks(assignee=assignee)
    return tasks
