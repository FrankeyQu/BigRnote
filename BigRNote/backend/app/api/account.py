"""
Account-related API routes.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.api.diagnosis import get_diagnosis_service

router = APIRouter()


class AccountStats(BaseModel):
    followers_count: int
    posts_count: int
    avg_likes: float
    avg_collects: float
    engagement_rate: float
    growth_rate: float


@router.get("/account/{platform}/{account_id}/stats", response_model=AccountStats)
async def get_account_stats(platform: str, account_id: str):
    service = get_diagnosis_service()
    account_data = await service.collector.collect_account_full_data(account_id)
    if not account_data.get("success"):
        raise HTTPException(status_code=400, detail="获取账号数据失败")

    full_data = account_data.get("data", {})
    profile = full_data.get("pgy_profile", {}) or {}
    summary = full_data.get("pgy_summary", {}) or {}
    metrics = full_data.get("pgy_metrics", {}) or {}
    notes = full_data.get("notes", []) or []

    likes = [note.get("likes_count", 0) for note in notes if isinstance(note, dict)]
    collects = [note.get("collects_count", 0) for note in notes if isinstance(note, dict)]

    return AccountStats(
        followers_count=profile.get("follower_count", summary.get("follower_count", 0)),
        posts_count=profile.get("notes_count", len(notes)),
        avg_likes=round(sum(likes) / max(1, len(likes)), 2),
        avg_collects=round(sum(collects) / max(1, len(collects)), 2),
        engagement_rate=float(metrics.get("avg_engagement", 0.0)),
        growth_rate=float(
            metrics.get("follower_growth", {}).get("last_30d", 0.0)
            if isinstance(metrics.get("follower_growth"), dict)
            else 0.0
        ),
    )
