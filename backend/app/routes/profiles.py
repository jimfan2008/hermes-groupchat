from fastapi import APIRouter, HTTPException
from typing import List
from ..models import ProfileInfo
from ..services.profile_scanner import profile_scanner

router = APIRouter(prefix="/api/profiles", tags=["profiles"])


@router.get("/", response_model=List[ProfileInfo])
async def list_profiles():
    """获取所有可用的 Agent profiles"""
    try:
        profiles = await profile_scanner.get_all_profiles()
        return profiles
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to scan profiles: {str(e)}")


@router.get("/{profile_name}", response_model=ProfileInfo)
async def get_profile(profile_name: str):
    """获取单个 profile 详细信息"""
    try:
        profile = await profile_scanner.get_profile(profile_name)
        if not profile:
            raise HTTPException(status_code=404, detail=f"Profile '{profile_name}' not found")
        return profile
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get profile: {str(e)}")


@router.get("/{profile_name}/status")
async def get_profile_status(profile_name: str):
    """检查 profile 的 Gateway 运行状态"""
    try:
        status = await profile_scanner.get_profile_status(profile_name)
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get status: {str(e)}")
