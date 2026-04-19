import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.api import diagnosis


class DummyDiagnosisService:
    async def diagnose_note(self, request):
        return diagnosis.DiagnosisResponse(
            request_id=f"note-{request.title}",
            diagnosis_type="note",
            final_score=88.0,
            score_grade="A",
            confidence=0.9,
            issues=["title issue"],
            suggestions=["improve title"],
            radar_data={"overall": 88.0},
        )


class DiagnosisApiTests(unittest.TestCase):
    def setUp(self):
        diagnosis._batch_tasks.clear()
        self.app = FastAPI()
        self.app.include_router(diagnosis.router, prefix="/api/v1")

    def test_note_endpoint_supports_title_only_requests(self):
        payload = {
            "title": "only title",
            "content": None,
            "tags": [],
            "images": [],
            "category": "lifestyle",
        }

        with patch.object(diagnosis, "get_diagnosis_service", return_value=DummyDiagnosisService()):
            with TestClient(self.app) as client:
                response = client.post("/api/v1/diagnose/note", json=payload)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["diagnosis_type"], "note")
        self.assertEqual(data["final_score"], 88.0)

    def test_batch_endpoint_persists_results_for_status_lookup(self):
        payload = [
            {
                "title": "note one",
                "content": "",
                "tags": [],
                "images": [],
                "category": "lifestyle",
            },
            {
                "title": "note two",
                "content": None,
                "tags": [],
                "images": [],
                "category": "tech",
            },
        ]

        with patch.object(diagnosis, "get_diagnosis_service", return_value=DummyDiagnosisService()):
            with TestClient(self.app) as client:
                response = client.post("/api/v1/batch/diagnose", json=payload)
                self.assertEqual(response.status_code, 200)

                task_id = response.json()["task_id"]
                status_response = client.get(f"/api/v1/diagnose/{task_id}")

        self.assertEqual(status_response.status_code, 200)
        data = status_response.json()
        self.assertEqual(data["status"], "completed")
        self.assertEqual(data["completed"], 2)
        self.assertEqual(len(data["results"]), 2)


if __name__ == "__main__":
    unittest.main()
