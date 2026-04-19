import uuid
import time
from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from app.schemas.request import (
    NoteDiagnosisRequest,
    AccountDiagnosisRequest,
    CompetitorAnalysisRequest,
    TrendAnalysisRequest,
    BatchDiagnosisRequest,
    OptimizationRequest,
    DiagnosisStatus,
    NoteDiagnosisResponse,
    AccountDiagnosisResponse,
    TrendAnalysisResponse,
    CompetitorAnalysisResponse,
    OptimizationResponse,
)
from app.services.analysis_engine import get_engine
from app.services.data_collector import get_collector

router = APIRouter(prefix="/api/v1", tags=["诊断服务"])


tasks = {}


@router.post("/diagnose/note", response_model=NoteDiagnosisResponse)
async def diagnose_note(request: NoteDiagnosisRequest):
    """
    诊断单条笔记
    """
    task_id = str(uuid.uuid4())
    start_time = time.time()
    
    try:
        engine = get_engine()
        
        title_analysis = await engine.analyze_title(
            title=request.title,
            category=request.category,
        )
        
        content_analysis = await engine.analyze_content(
            title=request.title,
            content=request.content or "",
            category=request.category,
        )
        
        tag_analysis = await engine.analyze_tags(
            tags=request.tags or [],
            category=request.category,
            platform=request.platform,
        )
        
        engagement_prediction = await engine.predict_engagement(
            title=request.title,
            content=request.content or "",
            category=request.category,
            platform=request.platform,
        )
        
        overall_score = (
            title_analysis["score"] * 0.25 +
            content_analysis["score"] * 0.35 +
            tag_analysis["score"] * 0.15 +
            engagement_prediction.get("predicted_likes", 100) / 10 * 0.25
        )
        
        if overall_score >= 90:
            grade = "S"
        elif overall_score >= 80:
            grade = "A"
        elif overall_score >= 70:
            grade = "B"
        elif overall_score >= 60:
            grade = "C"
        else:
            grade = "D"
        
        radar_data = {
            "title": title_analysis["score"],
            "content": content_analysis["score"],
            "tags": tag_analysis["score"],
            "engagement": min(engagement_prediction.get("predicted_likes", 100) / 10, 100),
            "overall": overall_score,
        }
        
        processing_time = int((time.time() - start_time) * 1000)
        total_tokens = (
            title_analysis.get("tokens_used", 0) +
            content_analysis.get("tokens_used", 0) +
            tag_analysis.get("tokens_used", 0) +
            engagement_prediction.get("tokens_used", 0)
        )
        
        issues = []
        if title_analysis["score"] < 70:
            issues.append("标题吸引力不足，建议使用更强有力的钩子")
        if content_analysis["readability"] < 70:
            issues.append("内容可读性有待提升，注意段落结构")
        if tag_analysis["score"] < 60:
            issues.append("标签策略需要优化，建议增加热门标签")
        
        suggestions = []
        if title_analysis["suggestions"]:
            suggestions.extend(title_analysis["suggestions"][:2])
        if content_analysis["suggestions"]:
            suggestions.extend(content_analysis["suggestions"][:2])
        if tag_analysis["recommended_tags"]:
            suggestions.append(f"推荐标签: {', '.join(tag_analysis['recommended_tags'][:5])}")
        
        return NoteDiagnosisResponse(
            task_id=task_id,
            overall_score=round(overall_score, 1),
            grade=grade,
            radar_data=radar_data,
            title_analysis=title_analysis,
            content_analysis=content_analysis,
            tag_analysis=tag_analysis,
            engagement_prediction=engagement_prediction,
            issues=issues,
            suggestions=suggestions,
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"诊断失败: {str(e)}")


@router.post("/diagnose/note/stream")
async def diagnose_note_stream(request: NoteDiagnosisRequest):
    """
    流式诊断笔记 - SSE实时推送进度
    """
    async def event_generator():
        engine = get_engine()
        
        yield f"data: {json.dumps({'status': 'started', 'progress': 0})}\n\n"
        
        yield f"data: {json.dumps({'status': 'analyzing_title', 'progress': 0.1})}\n\n"
        title_analysis = await engine.analyze_title(
            title=request.title,
            category=request.category,
        )
        yield f"data: {json.dumps({'status': 'title_done', 'progress': 0.3, 'data': title_analysis})}\n\n"
        
        yield f"data: {json.dumps({'status': 'analyzing_content', 'progress': 0.4})}\n\n"
        content_analysis = await engine.analyze_content(
            title=request.title,
            content=request.content or "",
            category=request.category,
        )
        yield f"data: {json.dumps({'status': 'content_done', 'progress': 0.6, 'data': content_analysis})}\n\n"
        
        yield f"data: {json.dumps({'status': 'analyzing_tags', 'progress': 0.7})}\n\n"
        tag_analysis = await engine.analyze_tags(
            tags=request.tags or [],
            category=request.category,
            platform=request.platform,
        )
        yield f"data: {json.dumps({'status': 'tags_done', 'progress': 0.85, 'data': tag_analysis})}\n\n"
        
        yield f"data: {json.dumps({'status': 'completed', 'progress': 1.0})}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
    )


@router.post("/diagnose/account", response_model=AccountDiagnosisResponse)
async def diagnose_account(request: AccountDiagnosisRequest):
    """
    诊断账号
    """
    task_id = str(uuid.uuid4())
    
    try:
        engine = get_engine()
        collector = get_collector()
        
        account_info = await collector.get_account_info(
            platform=request.platform,
            account_id=request.account_id,
        )
        
        result = await engine.analyze_account(
            platform=request.platform,
            account_id=request.account_id,
        )
        
        return AccountDiagnosisResponse(
            task_id=task_id,
            overview={
                "account_score": result.get("account_score", 70),
                "content_quality_score": result.get("content_quality_score", 70),
                "growth_potential_score": result.get("growth_potential_score", 70),
                "engagement_rate": account_info.get("engagement_rate", 0),
                "followers_count": account_info.get("followers_count", 0),
                "posts_count": account_info.get("posts_count", 0),
                "avg_likes_per_post": account_info.get("avg_likes", 0),
            },
            fan_analysis=result.get("fan_analysis", {}),
            content_pattern=result.get("content_pattern", {}),
            content_analysis=result.get("content_analysis", {}),
            posting_strategy=result.get("posting_strategy", {}),
            recommendations=result.get("recommendations", []),
            action_plan=result.get("action_plan", []),
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"账号诊断失败: {str(e)}")


@router.post("/diagnose/trends", response_model=TrendAnalysisResponse)
async def analyze_trends(request: TrendAnalysisRequest):
    """
    趋势分析
    """
    task_id = str(uuid.uuid4())
    
    try:
        engine = get_engine()
        
        result = await engine.analyze_trends(
            platform=request.platform,
            category=request.category,
            time_range=request.time_range,
        )
        
        return TrendAnalysisResponse(
            task_id=task_id,
            time_range=request.time_range,
            hot_topics=result.get("hot_topics", []),
            emerging_trends=result.get("emerging_trends", []),
            best_posting_times=result.get("best_posting_times", []),
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"趋势分析失败: {str(e)}")


@router.post("/diagnose/competitor", response_model=CompetitorAnalysisResponse)
async def analyze_competitor(request: CompetitorAnalysisRequest):
    """
    竞品分析
    """
    task_id = str(uuid.uuid4())
    
    try:
        engine = get_engine()
        collector = get_collector()
        
        my_account_info = await collector.get_account_info(
            platform=request.platform,
            account_id=request.my_account_id,
        )
        my_analysis = await engine.analyze_account(
            platform=request.platform,
            account_id=request.my_account_id,
        )
        
        competitors = []
        for competitor_id in request.competitor_account_ids:
            competitor_info = await collector.get_account_info(
                platform=request.platform,
                account_id=competitor_id,
            )
            competitor_analysis = await engine.analyze_account(
                platform=request.platform,
                account_id=competitor_id,
            )
            
            score_diff = my_analysis.get("account_score", 70) - competitor_analysis.get("account_score", 70)
            
            competitors.append({
                "account_name": competitor_info.get("nickname", competitor_id),
                "overall_score": competitor_analysis.get("account_score", 70),
                "score_diff": score_diff,
                "strengths": competitor_analysis.get("recommendations", [])[:3],
                "weaknesses": [],
                "content_gap": [],
            })
        
        return CompetitorAnalysisResponse(
            task_id=task_id,
            my_account={
                "name": my_account_info.get("nickname", request.my_account_id),
                "score": my_analysis.get("account_score", 70),
            },
            competitors=competitors,
            overall_recommendations=my_analysis.get("recommendations", [])[:5],
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"竞品分析失败: {str(e)}")


@router.post("/optimize", response_model=OptimizationResponse)
async def optimize_content(request: OptimizationRequest):
    """
    内容优化
    """
    task_id = str(uuid.uuid4())
    
    try:
        engine = get_engine()
        
        result = await engine.generate_optimization(
            title=request.original_title,
            content=request.original_content or "",
            optimization_type=request.optimization_type,
            num_variants=request.num_variants,
        )
        
        return OptimizationResponse(
            task_id=task_id,
            original=request.original_title,
            variants=result.get("variants", []),
            best_option=result.get("best_option", request.original_title),
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"优化失败: {str(e)}")


@router.post("/batch/diagnose")
async def batch_diagnose(request: BatchDiagnosisRequest, background_tasks: BackgroundTasks):
    """
    批量诊断
    """
    task_id = str(uuid.uuid4())
    
    tasks[task_id] = {
        "status": "pending",
        "progress": 0,
        "total": len(request.notes),
        "completed": 0,
    }
    
    async def process_batch():
        engine = get_engine()
        results = []
        
        for i, note in enumerate(request.notes):
            title_analysis = await engine.analyze_title(
                title=note.title,
                category=note.category,
            )
            content_analysis = await engine.analyze_content(
                title=note.title,
                content=note.content or "",
                category=note.category,
            )
            tag_analysis = await engine.analyze_tags(
                tags=note.tags or [],
                category=note.category,
                platform=note.platform,
            )
            
            overall_score = (
                title_analysis["score"] * 0.3 +
                content_analysis["score"] * 0.4 +
                tag_analysis["score"] * 0.3
            )
            
            results.append({
                "title": note.title,
                "overall_score": overall_score,
                "title_score": title_analysis["score"],
                "content_score": content_analysis["score"],
                "tag_score": tag_analysis["score"],
            })
            
            tasks[task_id]["completed"] = i + 1
            tasks[task_id]["progress"] = (i + 1) / len(request.notes)
        
        tasks[task_id]["status"] = "completed"
        tasks[task_id]["results"] = results
    
    background_tasks.add_task(process_batch)
    
    return {"task_id": task_id, "status": "processing"}


@router.get("/task/{task_id}", response_model=DiagnosisStatus)
async def get_task_status(task_id: str):
    """
    获取任务状态
    """
    if task_id not in tasks:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task = tasks[task_id]
    return DiagnosisStatus(
        task_id=task_id,
        status=task["status"],
        progress=task.get("progress", 0),
    )


import json
