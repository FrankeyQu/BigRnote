import json
import sys
import unittest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.api import report


class ReportApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(report.router, prefix="/api/v1")

    def test_generate_report_returns_download_urls(self):
        payload = {
            "request_id": "demo-report",
            "diagnosis_type": "note",
            "final_score": 92.5,
            "score_grade": "A",
            "confidence": 0.88,
        }

        with TestClient(self.app) as client:
            response = client.post("/api/v1/report/generate", json=payload)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "success")
        self.assertEqual(data["report_id"], "demo-report")
        self.assertIn("json", data["download_urls"])

    def test_export_report_json_returns_serialized_report(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/report/demo-report/export?format=json")

        self.assertEqual(response.status_code, 200)
        data = json.loads(response.text)
        self.assertEqual(data["request_id"], "demo-report")
        self.assertEqual(data["diagnosis_type"], "note")

    def test_export_report_text_returns_plain_text_body(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/report/demo-report/export?format=text")

        self.assertEqual(response.status_code, 200)
        self.assertIn("BigRNote Content Diagnosis Report", response.text)

    def test_export_report_excel_returns_xlsx_stream(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/report/demo-report/export?format=excel")

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            response.headers["content-type"],
        )
        self.assertGreater(len(response.content), 0)

    def test_export_report_rejects_unknown_format(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/report/demo-report/export?format=pdf")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Unsupported format: pdf")


if __name__ == "__main__":
    unittest.main()
