"""
诊断API路由
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional
from app.agents.intelligent_scheduler import DiagnosisRequest, scheduler

router = APIRouter()


class DiagnoseRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    content: Optional[str] = Field(None, max_length=5000)
    images: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    category: str = Field("lifestyle")


class DiagnoseResponse(BaseModel):
    request_id: str
    final_score: float
    model_a_score: float
    confidence: float
    radar_data: dict
    recommendations: list[str]
    processing_time_ms: int


@router.post("/diagnose", response_model=DiagnoseResponse)
async def diagnose_note(request: DiagnoseRequest):
    """诊断笔记"""
    try:
        diag_request = DiagnosisRequest(
            note_id=f"req_{id(request)}",
            title=request.title,
            content=request.content or "",
            images=request.images,
            tags=request.tags,
            category=request.category
        )
        
        result = await scheduler.diagnose(diag_request)
        
        return DiagnoseResponse(
            request_id=result.request_id,
            final_score=result.final_score,
            model_a_score=result.model_a_score,
            confidence=result.confidence,
            radar_data=result.radar_data,
            recommendations=result.recommendations,
            processing_time_ms=result.processing_time_ms
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
