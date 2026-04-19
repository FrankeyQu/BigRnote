import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.api import account, trend


class DummyCollector:
    async def collect_account_full_data(self, account_id):
        return {
            "success": True,
            "data": {
                "pgy_profile": {"follower_count": 1200, "notes_count": 3},
                "pgy_summary": {"follower_count": 1000},
                "pgy_metrics": {
                    "avg_engagement": 0.42,
                    "follower_growth": {"last_30d": 0.08},
                },
                "notes": [
                    {"likes_count": 100, "collects_count": 30},
                    {"likes_count": 80, "collects_count": 20},
                ],
            },
        }

    async def get_xhs_keyword_suggestions(self, category):
        return [
            {
                "keyword": f"{category}-topic",
                "heat_score": 91.5,
                "growth_rate": 0.27,
                "related_tags": ["tag-a", "tag-b"],
            },
            "ignored",
        ]


class DummyService:
    def __init__(self):
        self.collector = DummyCollector()


class AccountTrendApiTests(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(account.router, prefix="/api/v1")
        self.app.include_router(trend.router, prefix="/api/v1")

    def test_account_stats_endpoint_returns_aggregated_metrics(self):
        with patch.object(account, "get_diagnosis_service", return_value=DummyService()):
            with TestClient(self.app) as client:
                response = client.get("/api/v1/account/xiaohongshu/demo-account/stats")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["followers_count"], 1200)
        self.assertEqual(data["posts_count"], 3)
        self.assertEqual(data["avg_likes"], 90.0)
        self.assertEqual(data["avg_collects"], 25.0)
        self.assertEqual(data["growth_rate"], 0.08)

    def test_trend_endpoint_normalizes_keyword_suggestions(self):
        with patch.object(trend, "get_diagnosis_service", return_value=DummyService()):
            with TestClient(self.app) as client:
                response = client.get("/api/v1/trends/beauty")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["category"], "beauty")
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["topics"][0]["topic"], "beauty-topic")
        self.assertEqual(data["topics"][0]["heat_score"], 91.5)


if __name__ == "__main__":
    unittest.main()
