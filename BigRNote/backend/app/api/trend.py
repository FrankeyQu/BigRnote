"""
Trend-related API routes.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.diagnosis import get_diagnosis_service

router = APIRouter()


class TrendingTopic(BaseModel):
    topic: str
    heat_score: float
    growth_rate: float
    related_tags: list[str]


@router.get("/trends/{category}")
async def get_trending_topics(category: Optional[str] = None):
    service = get_diagnosis_service()
    topics = await service.collector.get_xhs_keyword_suggestions(category or "")

    normalized = []
    for item in topics:
        if not isinstance(item, dict):
            continue
        normalized.append(
            TrendingTopic(
                topic=item.get("keyword", item.get("topic", "")),
                heat_score=float(item.get("heat_score", item.get("score", 0.0))),
                growth_rate=float(item.get("growth_rate", 0.0)),
                related_tags=item.get("related_tags", []),
            ).model_dump()
        )

    return {
        "category": category,
        "count": len(normalized),
        "topics": normalized,
    }
