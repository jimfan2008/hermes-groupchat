from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""

    # Backend Configuration
    BACKEND_HOST: str = "0.0.0.0"
    BACKEND_PORT: int = 19000

    # Database Configuration
    DATABASE_PATH: str = "data/groupchat.db"

    # WSL Configuration
    WSL_DISTRO_NAME: str = "Ubuntu-24.04"
    HERMES_PROFILES_PATH: str = "/home/jim/.hermes/profiles"

    # Agent Gateway Configuration
    AGENT_TIMEOUT: int = 60
    MAX_CONCURRENT_AGENTS: int = 5

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
