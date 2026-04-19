from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # MiniMax API
    minimax_api_key: str
    minimax_api_url: str = "https://api.minimax.chat/v1"
    
    # Database
    database_url: str
    redis_url: str = "redis://localhost:6379/0"
    
    # Third-party Data API
    data_api_provider: str = "xinbang"
    data_api_key: str
    data_api_url: str
    
    # App Config
    app_name: str = "ContentLens"
    app_version: str = "1.0.0"
    debug: bool = False
    secret_key: str
    
    # CORS
    cors_origins: list[str] = ["http://localhost:3000"]
    
    # Cache
    cache_ttl: int = 3600
    
    # Rate Limit
    rate_limit_per_minute: int = 60
    rate_limit_per_day: int = 1000
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    return Settings()
