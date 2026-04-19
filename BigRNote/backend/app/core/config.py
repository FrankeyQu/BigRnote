"""
配置文件
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # MiniMax API
    minimax_api_key: str
    minimax_api_url: str = "https://api.minimax.chat/v1"
    minimax_model: str = "MiniMax-Text-01"
    
    # 数据库
    database_url: str = "postgresql+asyncpg://postgres:password@localhost:5432/bigrnote"
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # 数据API
    data_api_key: str
    data_api_url: str
    data_api_provider: str = "default"
    
    # 应用配置
    app_name: str = "巨薯 BigRNote"
    app_version: str = "2.0.0"
    debug: bool = False
    
    # 模型配置
    models_dir: str = "models"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
