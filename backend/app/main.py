from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .routes import profiles, groups, websocket
from .services.profile_scanner import profile_scanner
import logging

logger = logging.getLogger(__name__)

# 创建 FastAPI 应用
app = FastAPI(
    title="Hermes Group Chat API",
    description="Multi-agent group chat system for Hermes Agents",
    version="0.1.0"
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(profiles.router)
app.include_router(groups.router)
app.include_router(websocket.router)


@app.get("/")
async def root():
    return {
        "message": "Hermes Group Chat API",
        "version": "0.1.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    return {"status": "ok"}


@app.on_event("startup")
async def startup_event():
    """启动时扫描所有 agent 的运行状态"""
    logger.info("Starting agent status scan...")
    try:
        all_profiles = await profile_scanner.get_all_profiles()
        running_count = sum(1 for p in all_profiles if p.is_running)
        logger.info(f"Agent status scan complete: {running_count}/{len(all_profiles)} agents running")
    except Exception as e:
        logger.error(f"Error scanning agent status: {e}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.BACKEND_HOST,
        port=settings.BACKEND_PORT,
        reload=True
    )
