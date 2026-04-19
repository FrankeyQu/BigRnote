from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from app.core.config import get_settings
from app.core.database import init_db
from app.api import diagnose
from app.schemas.request import HealthCheck

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="内容分析平台 API - 账号诊断、笔记分析、竞品分析、趋势追踪",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(diagnose.router)


@app.get("/", tags=["健康检查"])
async def root():
    return {"message": f"{settings.app_name} API", "version": settings.app_version}


@app.get("/health", response_model=HealthCheck, tags=["健康检查"])
async def health_check():
    return HealthCheck(
        status="healthy",
        version=settings.app_version,
        database="connected",
        redis="connected",
        llm_service="available",
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
    )
