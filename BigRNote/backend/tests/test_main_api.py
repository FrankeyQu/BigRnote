import sys
import unittest
from contextlib import asynccontextmanager
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app import main


@asynccontextmanager
async def noop_lifespan(_app):
    yield


class DummyScheduler:
    def get_stats(self):
        return {"total_runs": 3, "successful_runs": 2}

    def list_tasks(self):
        return [{"name": "demo", "type": "custom", "enabled": True}]

    def get_executions(self, limit):
        return [{"task_name": "demo", "limit": limit}]

    async def run_task_now(self, task_name):
        return task_name == "demo"


class DummyEnsemble:
    def __init__(self, models_dir="models"):
        self.models_dir = models_dir

    def get_summary(self):
        return {"global_model": {"r2": 0.8, "rmse": 0.2}, "category_models": {}}


class DummyLearner:
    def get_stats(self):
        return {"model_version": "v1.2"}


class MainApiTests(unittest.TestCase):
    def setUp(self):
        with patch.object(main, "lifespan", noop_lifespan):
            self.app = main.create_app()

    def test_root_endpoint_returns_service_metadata(self):
        with TestClient(self.app) as client:
            response = client.get("/")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["name"], "巨薯 BigRNote")
        self.assertEqual(data["version"], "2.0.0")

    def test_health_endpoint_returns_scheduler_and_model_summary(self):
        with patch("app.ml.lightgbm_trainer.ModelEnsemble", DummyEnsemble):
            with patch("app.services.scheduler.get_scheduler", return_value=DummyScheduler()):
                with TestClient(self.app) as client:
                    response = client.get("/health")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "healthy")
        self.assertEqual(data["models"]["global_model"]["r2"], 0.8)
        self.assertEqual(data["scheduler"]["total_runs"], 3)

    def test_scheduler_endpoints_return_expected_payloads(self):
        scheduler = DummyScheduler()
        with patch("app.services.scheduler.get_scheduler", return_value=scheduler):
            with TestClient(self.app) as client:
                stats = client.get("/api/v1/scheduler/stats")
                tasks = client.get("/api/v1/scheduler/tasks")
                executions = client.get("/api/v1/scheduler/executions?limit=5")
                started = client.post("/api/v1/scheduler/tasks/demo/run")
                failed = client.post("/api/v1/scheduler/tasks/missing/run")

        self.assertEqual(stats.status_code, 200)
        self.assertEqual(tasks.status_code, 200)
        self.assertEqual(executions.status_code, 200)
        self.assertEqual(started.json()["status"], "started")
        self.assertEqual(failed.json()["status"], "failed")
        self.assertEqual(executions.json()[0]["limit"], 5)

    def test_learner_stats_endpoint_handles_initialized_and_missing_learner(self):
        with TestClient(self.app) as client:
            missing = client.get("/api/v1/learner/stats")

        self.assertEqual(missing.status_code, 200)
        self.assertEqual(missing.json()["error"], "learner not initialized")

        self.app.state.learner = DummyLearner()
        with TestClient(self.app) as client:
            ready = client.get("/api/v1/learner/stats")

        self.assertEqual(ready.status_code, 200)
        self.assertEqual(ready.json()["model_version"], "v1.2")


if __name__ == "__main__":
    unittest.main()
