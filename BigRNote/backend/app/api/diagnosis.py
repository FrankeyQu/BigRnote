"""
Diagnosis API services and routes.
"""
from __future__ import annotations

import asyncio
import logging
import time
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field

from app.ml.cv_cover_analyzer import CoverVisionAnalyzer
from app.ml.features import FeatureExtractor
from app.ml.lightgbm_trainer import ModelEnsemble
from app.services.just_one_collector import JustOneCollector
from app.services.minimax_client import DiagnosisLLMAnalyzer

logger = logging.getLogger("bigrnote.diagnosis")

router = APIRouter()
_batch_tasks: Dict[str, Dict[str, Any]] = {}
_global_diagnosis_service: Optional["DiagnosisService"] = None


class NoteDiagnosisRequest(BaseModel):
    platform: str = Field("xiaohongshu", description="平台")
    note_id: Optional[str] = Field(None, description="笔记 ID")
    title: str = Field(..., description="笔记标题")
    content: Optional[str] = Field(None, description="笔记正文")
    cover_url: Optional[str] = Field(None, description="封面图片 URL")
    images: List[str] = Field(default_factory=list, description="图片列表")
    tags: List[str] = Field(default_factory=list, description="标签列表")
    category: str = Field("lifestyle", description="内容分类")
    analyze_cover: bool = Field(True, description="是否分析封面")


class AccountDiagnosisRequest(BaseModel):
    platform: str = Field("xiaohongshu", description="平台")
    user_id: str = Field(..., description="用户 ID")
    include_notes: bool = Field(True, description="是否包含笔记分析")


class DiagnosisResponse(BaseModel):
    request_id: str
    diagnosis_type: str
    final_score: float
    score_grade: str
    confidence: float

    api_features: Optional[Dict[str, Any]] = None
    title_analysis: Optional[Dict[str, Any]] = None
    content_analysis: Optional[Dict[str, Any]] = None
    tag_analysis: Optional[Dict[str, Any]] = None
    cover_analysis: Optional[Dict[str, Any]] = None
    account_analysis: Optional[Dict[str, Any]] = None

    model_a_score: float = 0.0
    model_b_score: float = 0.0
    radar_data: Dict[str, Any] = Field(default_factory=dict)
    issues: List[str] = Field(default_factory=list)
    suggestions: List[str] = Field(default_factory=list)
    optimization: Optional[Dict[str, Any]] = None
    processing_time_ms: int = 0
    tokens_used: int = 0


class DiagnosisService:
    def __init__(
        self,
        minimax_api_key: str,
        justone_api_key: str,
        justone_base_url: Optional[str] = None,
        model_ensemble: Optional[ModelEnsemble] = None,
    ):
        self.minimax = DiagnosisLLMAnalyzer(minimax_api_key)
        self.collector = JustOneCollector(justone_api_key, base_url=justone_base_url)
        self.cover_analyzer = CoverVisionAnalyzer()
        self.model_ensemble = model_ensemble
        self.feature_extractor = FeatureExtractor()
        self._tokens_used = 0

    async def close(self):
        await self.minimax.close()
        await self.collector.close()

    @staticmethod
    async def _empty_analysis() -> Dict[str, Any]:
        return {}

    @staticmethod
    def _grade(score: float) -> str:
        if score >= 90:
            return "S"
        if score >= 80:
            return "A"
        if score >= 70:
            return "B"
        if score >= 60:
            return "C"
        return "D"

    @staticmethod
    def _trim_unique(items: List[str], limit: int = 5) -> List[str]:
        result: List[str] = []
        seen = set()
        for item in items:
            if not item or item in seen:
                continue
            seen.add(item)
            result.append(item)
            if len(result) >= limit:
                break
        return result

    @staticmethod
    def _ensure_dict(value: Any) -> Dict[str, Any]:
        if isinstance(value, dict):
            return value
        return {}

    async def diagnose_note(self, request: NoteDiagnosisRequest) -> DiagnosisResponse:
        start_time = time.time()
        self._tokens_used = 0
        request_id = f"note_{int(time.time() * 1000)}"

        try:
            api_data: Dict[str, Any] = {}
            if request.note_id:
                note_data = await self.collector.collect_note_full_data(request.note_id)
                if note_data.get("success"):
                    api_data = note_data.get("data", {}).get("note_details", {}) or {}

            api_features = self.feature_extractor.extract_api_features(api_data)

            title_analysis, content_analysis, tag_analysis = await asyncio.gather(
                self.minimax.analyze_title(
                    title=request.title,
                    tags=request.tags,
                    content_summary=(request.content or "")[:200],
                ),
                self.minimax.analyze_content(
                    title=request.title,
                    content=request.content or "",
                    tags=request.tags,
                )
                if request.content
                else self._empty_analysis(),
                self.minimax.analyze_tags(
                    title=request.title,
                    content_summary=(request.content or "")[:200],
                    tags=request.tags,
                ),
            )
            title_analysis = self._ensure_dict(title_analysis)
            content_analysis = self._ensure_dict(content_analysis)
            tag_analysis = self._ensure_dict(tag_analysis)

            cover_analysis: Dict[str, Any] = {}
            if request.analyze_cover and request.cover_url:
                cover_cv_result = await self.cover_analyzer.analyze_from_url(request.cover_url)
                if cover_cv_result is not None:
                    cover_analysis = self._ensure_dict(cover_cv_result.to_dict())
                cover_analysis["llm_analysis"] = self._ensure_dict(
                    await self.minimax.understand_cover(image_url=request.cover_url)
                )

            model_a_score = 50.0
            if self.model_ensemble:
                features = self.feature_extractor.extract_text_features(
                    title=request.title,
                    content=request.content or "",
                    images=request.images,
                    tags=request.tags,
                )
                prediction = self._ensure_dict(
                    self.model_ensemble.predict(features, request.category)
                )
                model_a_score = prediction.get("score", 50.0)

            title_score = float(title_analysis.get("attraction_score", 70))
            content_score = float(content_analysis.get("readability", 70)) if content_analysis else 70.0
            tag_score = float(tag_analysis.get("match_score", 70))
            cover_score = (
                float(cover_analysis.get("quality_score", 0.7)) * 100
                if cover_analysis
                else 70.0
            )

            model_b_score = (
                title_score * 0.25
                + content_score * 0.35
                + tag_score * 0.15
                + cover_score * 0.25
            )
            final_score = model_a_score * 0.4 + model_b_score * 0.6

            issues: List[str] = []
            suggestions: List[str] = []
            for section in [title_analysis, content_analysis, tag_analysis, cover_analysis]:
                if not section:
                    continue
                issues.extend(section.get("issues", []))
                suggestions.extend(section.get("suggestions", []))

            optimization = None
            if issues:
                optimization = await self.minimax.generate_optimization(
                    title=request.title,
                    content=request.content or "",
                    diagnosis={
                        "title": title_analysis,
                        "content": content_analysis,
                        "tag": tag_analysis,
                        "cover": cover_analysis,
                    },
                )

            processing_time_ms = int((time.time() - start_time) * 1000)

            return DiagnosisResponse(
                request_id=request_id,
                diagnosis_type="note",
                final_score=round(final_score, 1),
                score_grade=self._grade(final_score),
                confidence=round(min(0.95, 0.5 + 0.1 * len([x for x in [title_analysis, content_analysis, cover_analysis] if x])), 2),
                api_features=api_features.__dict__,
                title_analysis=title_analysis,
                content_analysis=content_analysis,
                tag_analysis=tag_analysis,
                cover_analysis=cover_analysis,
                model_a_score=round(model_a_score, 1),
                model_b_score=round(model_b_score, 1),
                radar_data={
                    "title": title_score,
                    "content": content_score,
                    "tags": tag_score,
                    "cover": cover_score,
                    "overall": round(final_score, 1),
                },
                issues=self._trim_unique(issues),
                suggestions=self._trim_unique(suggestions),
                optimization=optimization,
                processing_time_ms=processing_time_ms,
                tokens_used=self._tokens_used,
            )
        except HTTPException:
            raise
        except Exception as exc:
            logger.exception("Note diagnosis failed")
            raise HTTPException(status_code=500, detail=str(exc))

    async def diagnose_account(self, request: AccountDiagnosisRequest) -> DiagnosisResponse:
        start_time = time.time()
        self._tokens_used = 0
        request_id = f"account_{int(time.time() * 1000)}"

        try:
            account_data = await self.collector.collect_account_full_data(request.user_id)
            if not account_data.get("success"):
                raise HTTPException(status_code=400, detail="获取账号数据失败")

            full_data = account_data.get("data", {}) or {}
            xhs_profile = full_data.get("xhs_profile", {}) or {}
            profile = full_data.get("pgy_profile", {}) or xhs_profile
            metrics = full_data.get("pgy_metrics", {}) or {}
            distribution = full_data.get("pgy_distribution") or {}
            content_tags = full_data.get("pgy_content_tags") or []
            resolved_user_id = full_data.get("resolved_user_id") or request.user_id
            recent_notes = (full_data.get("notes") or [])[:6]
            similar_creators = (full_data.get("similar_creators") or [])[:5]

            account_features = self.feature_extractor.extract_account_features(
                api_data={
                    **profile,
                    **metrics,
                    "follower_count": xhs_profile.get("fans_count", profile.get("follower_count", 0)),
                    "notes_count": xhs_profile.get("note_count", profile.get("notes_count", 0)),
                    "follower_growth_30d": (
                        metrics.get("follower_growth", {}).get("last_30d", 0)
                        if isinstance(metrics.get("follower_growth"), dict)
                        else 0
                    ),
                }
            )

            account_analysis = self._ensure_dict(
                await self.minimax.analyze_account(
                {
                    "follower_count": xhs_profile.get("fans_count", profile.get("follower_count", 0)),
                    "notes_count": xhs_profile.get("note_count", profile.get("notes_count", 0)),
                    "avg_engagement": metrics.get("interactionRate", metrics.get("avg_engagement", 0)),
                    "verified": xhs_profile.get("red_official_verified", profile.get("verified", False)),
                    "content_frequency": "稳定" if metrics.get("update_frequency") else "未知",
                    "fan_gender_ratio": distribution.get("gender", {}),
                    "fan_age_distribution": distribution.get("age", {}),
                    "fan_city_distribution": distribution.get("city", {}),
                    "fan_interests": content_tags,
                    "content_tags": content_tags,
                }
                )
            )

            note_scores: List[float] = []
            if request.include_notes:
                for note in (full_data.get("notes", []) or [])[:5]:
                    result = await self.diagnose_note(
                        NoteDiagnosisRequest(
                            platform=request.platform,
                            title=note.get("title", ""),
                            content=note.get("content", ""),
                            tags=note.get("tags", []),
                            cover_url=note.get("cover", {}).get("url")
                            if isinstance(note.get("cover"), dict)
                            else None,
                            category=note.get("category", "lifestyle"),
                        )
                    )
                    note_scores.append(result.final_score)

            avg_note_score = sum(note_scores) / len(note_scores) if note_scores else 50.0
            account_score = float(account_analysis.get("account_score", 70))
            content_quality = float(account_analysis.get("content_quality_score", 70))
            growth_potential = float(account_analysis.get("growth_potential_score", 70))

            final_score = (
                account_score * 0.3
                + content_quality * 0.3
                + avg_note_score * 0.2
                + growth_potential * 0.2
            )

            processing_time_ms = int((time.time() - start_time) * 1000)
            return DiagnosisResponse(
                request_id=request_id,
                diagnosis_type="account",
                final_score=round(final_score, 1),
                score_grade=self._grade(final_score),
                confidence=0.7,
                api_features={
                    "account_profile": {
                        "query": request.user_id,
                        "resolved_user_id": resolved_user_id,
                        "nickname": xhs_profile.get("name") or profile.get("nickname") or request.user_id,
                        "red_id": xhs_profile.get("red_id") or request.user_id,
                        "bio": xhs_profile.get("desc") or profile.get("bio") or "",
                        "avatar": xhs_profile.get("image") or profile.get("avatar") or "",
                        "verified": bool(
                            xhs_profile.get("red_official_verified")
                            or profile.get("verified")
                        ),
                        "follower_count": xhs_profile.get("fans_count", profile.get("follower_count", 0)),
                        "notes_count": xhs_profile.get("note_count", profile.get("notes_count", 0)),
                    },
                    "recent_notes": recent_notes,
                    "content_tags": content_tags,
                    "similar_creators": similar_creators,
                    "metrics_summary": {
                        "note_number": metrics.get("noteNumber", 0),
                        "video_note_number": metrics.get("videoNoteNumber", 0),
                        "interaction_rate": metrics.get("interactionRate", 0),
                        "read_median": metrics.get("readMedian", 0),
                    },
                },
                account_analysis=account_analysis,
                model_a_score=round(account_features.account_score, 1),
                model_b_score=round(final_score, 1),
                radar_data={
                    "account": account_score,
                    "content": content_quality,
                    "growth": growth_potential,
                    "engagement": float(metrics.get("interactionRate", metrics.get("avg_engagement", 50))),
                    "overall": round(final_score, 1),
                },
                issues=self._trim_unique(account_analysis.get("issues", [])),
                suggestions=self._trim_unique(account_analysis.get("suggestions", [])),
                processing_time_ms=processing_time_ms,
                tokens_used=self._tokens_used,
            )
        except HTTPException:
            raise
        except Exception as exc:
            logger.exception("Account diagnosis failed")
            raise HTTPException(status_code=500, detail=str(exc))


def get_diagnosis_service() -> DiagnosisService:
    global _global_diagnosis_service
    if _global_diagnosis_service is None:
        from app.core.config import get_settings

        settings = get_settings()
        ensemble = ModelEnsemble(models_dir=settings.models_dir)
        ensemble.load_all()
        _global_diagnosis_service = DiagnosisService(
            minimax_api_key=settings.minimax_api_key,
            justone_api_key=settings.data_api_key,
            justone_base_url=settings.data_api_url,
            model_ensemble=ensemble,
        )
    return _global_diagnosis_service


@router.post("/diagnose/note", response_model=DiagnosisResponse)
async def diagnose_note(request: NoteDiagnosisRequest):
    service = get_diagnosis_service()
    return await service.diagnose_note(request)


@router.post("/diagnose/account", response_model=DiagnosisResponse)
async def diagnose_account(request: AccountDiagnosisRequest):
    service = get_diagnosis_service()
    return await service.diagnose_account(request)


@router.get("/diagnose/{task_id}")
async def get_diagnosis_status(task_id: str):
    task = _batch_tasks.get(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.post("/batch/diagnose")
async def batch_diagnose(
    requests: List[NoteDiagnosisRequest],
    background_tasks: BackgroundTasks,
):
    task_id = str(uuid.uuid4())
    _batch_tasks[task_id] = {
        "task_id": task_id,
        "status": "processing",
        "total": len(requests),
        "completed": 0,
        "progress": 0.0,
        "results": [],
        "error": None,
    }

    async def process_batch():
        service = get_diagnosis_service()
        task = _batch_tasks[task_id]
        try:
            for index, req in enumerate(requests, start=1):
                result = await service.diagnose_note(req)
                task["results"].append(result.model_dump())
                task["completed"] = index
                task["progress"] = round(index / max(1, task["total"]), 4)
            task["status"] = "completed"
        except Exception as exc:
            logger.error(f"批量诊断失败: {exc}")
            task["status"] = "failed"
            task["error"] = str(exc)

    background_tasks.add_task(process_batch)
    return {
        "task_id": task_id,
        "status": "processing",
        "total": len(requests),
    }


@router.get("/health/diagnosis")
async def diagnosis_health():
    try:
        get_diagnosis_service()
        return {
            "status": "healthy",
            "minimax": "connected",
            "justone": "connected",
            "cv": "available",
        }
    except Exception as exc:
        return {
            "status": "unhealthy",
            "error": str(exc),
        }
