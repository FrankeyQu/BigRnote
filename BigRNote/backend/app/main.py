"""
BigRNote FastAPI application entrypoint.
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    from app.agents.intelligent_scheduler import scheduler
    from app.ml.incremental_learner import IncrementalLearner
    from app.ml.lightgbm_trainer import ModelEnsemble
    from app.services.just_one_collector import JustOneCollector
    from app.services.scheduler import BackgroundTaskService, get_scheduler

    ensemble = ModelEnsemble(models_dir="models")
    ensemble.load_all()
    scheduler.set_model_ensemble(ensemble)

    learner = IncrementalLearner(model_path="models/global_model.pkl")
    learner.load_model()

    collector = JustOneCollector(settings.data_api_key, base_url=settings.data_api_url)

    app.state.learner = learner
    app.state.collector = collector
    app.state.bg_service = BackgroundTaskService(
        scheduler=get_scheduler(),
        collector=collector,
        learner=learner,
    )

    await get_scheduler().start()
    try:
        yield
    finally:
        await get_scheduler().stop()
        await collector.close()


def create_app() -> FastAPI:
    app = FastAPI(
        title="巨薯 BigRNote",
        version="2.0.0",
        description="数据驱动型内容分析平台",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from app.api import account, diagnose, diagnosis, report, trend

    for router in [diagnose.router, account.router, trend.router, diagnosis.router, report.router]:
        app.include_router(router, prefix="/api/v1")

    @app.get("/")
    async def root():
        return {
            "name": "巨薯 BigRNote",
            "version": "2.0.0",
            "description": "数据驱动型内容分析平台",
        }

    @app.get("/health")
    async def health_check():
        from app.ml.lightgbm_trainer import ModelEnsemble
        from app.services.scheduler import get_scheduler

        ensemble = ModelEnsemble(models_dir="models")
        summary = ensemble.get_summary()
        scheduler_stats = get_scheduler().get_stats()

        return {
            "status": "healthy",
            "version": "2.0.0",
            "models": summary,
            "scheduler": scheduler_stats,
        }

    @app.get("/api/v1/scheduler/stats")
    async def get_scheduler_stats():
        from app.services.scheduler import get_scheduler

        return get_scheduler().get_stats()

    @app.get("/api/v1/scheduler/tasks")
    async def get_scheduler_tasks():
        from app.services.scheduler import get_scheduler

        return get_scheduler().list_tasks()

    @app.get("/api/v1/scheduler/executions")
    async def get_scheduler_executions(limit: int = 50):
        from app.services.scheduler import get_scheduler

        return get_scheduler().get_executions(limit)

    @app.post("/api/v1/scheduler/tasks/{task_name}/run")
    async def run_task_now(task_name: str):
        from app.services.scheduler import get_scheduler

        success = await get_scheduler().run_task_now(task_name)
        if success:
            return {"status": "started", "task": task_name}
        return {"status": "failed", "task": task_name}

    @app.get("/api/v1/learner/stats")
    async def get_learner_stats():
        learner = getattr(app.state, "learner", None)
        if learner:
            return learner.get_stats()
        return {"error": "learner not initialized"}

    return app


app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
    )
