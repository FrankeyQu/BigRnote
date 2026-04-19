"""
Report export API.
"""
from __future__ import annotations

import io
import json
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

router = APIRouter()


@dataclass
class DiagnosisReport:
    diagnosis_type: str
    final_score: float
    score_grade: str
    confidence: float
    title_analysis: Optional[Dict[str, Any]] = None
    content_analysis: Optional[Dict[str, Any]] = None
    tag_analysis: Optional[Dict[str, Any]] = None
    cover_analysis: Optional[Dict[str, Any]] = None
    account_analysis: Optional[Dict[str, Any]] = None
    model_a_score: float = 0.0
    model_b_score: float = 0.0
    radar_data: Optional[Dict[str, Any]] = None
    issues: Optional[List[str]] = None
    suggestions: Optional[List[str]] = None
    optimization: Optional[Dict[str, Any]] = None
    processing_time_ms: int = 0
    request_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        for key in [
            "title_analysis",
            "content_analysis",
            "tag_analysis",
            "cover_analysis",
            "account_analysis",
            "radar_data",
            "optimization",
        ]:
            data[key] = data[key] or {}
        for key in ["issues", "suggestions"]:
            data[key] = data[key] or []
        return data


def _build_placeholder_report(request_id: str) -> DiagnosisReport:
    return DiagnosisReport(
        request_id=request_id,
        diagnosis_type="note",
        final_score=0.0,
        score_grade="N/A",
        confidence=0.0,
        radar_data={"overall": 0.0},
        issues=[],
        suggestions=[],
    )


def generate_text_report(report: DiagnosisReport) -> str:
    lines = [
        "=" * 60,
        "BigRNote Content Diagnosis Report",
        "=" * 60,
        "",
        f"Report ID: {report.request_id}",
        f"Diagnosis Type: {report.diagnosis_type}",
        f"Generated At: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "-" * 60,
        "Summary",
        "-" * 60,
        f"Final Score: {report.final_score}/100",
        f"Grade: {report.score_grade}",
        f"Confidence: {report.confidence * 100:.1f}%",
        f"Model A: {report.model_a_score}",
        f"Model B: {report.model_b_score}",
        "",
    ]

    if report.radar_data:
        lines.extend(["-" * 60, "Radar Data", "-" * 60])
        for key, value in report.radar_data.items():
            lines.append(f"{key}: {value}")
        lines.append("")

    if report.issues:
        lines.extend(["-" * 60, "Issues", "-" * 60])
        lines.extend(f"{index}. {issue}" for index, issue in enumerate(report.issues, start=1))
        lines.append("")

    if report.suggestions:
        lines.extend(["-" * 60, "Suggestions", "-" * 60])
        lines.extend(
            f"{index}. {suggestion}" for index, suggestion in enumerate(report.suggestions, start=1)
        )
        lines.append("")

    lines.extend(["=" * 60, "BigRNote", "=" * 60])
    return "\n".join(lines)


def generate_excel_report(report: DiagnosisReport) -> bytes:
    output = io.BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_data = {
            "field": [
                "request_id",
                "diagnosis_type",
                "final_score",
                "score_grade",
                "confidence",
                "model_a_score",
                "model_b_score",
                "processing_time_ms",
            ],
            "value": [
                report.request_id,
                report.diagnosis_type,
                report.final_score,
                report.score_grade,
                report.confidence,
                report.model_a_score,
                report.model_b_score,
                report.processing_time_ms,
            ],
        }
        pd.DataFrame(summary_data).to_excel(writer, sheet_name="summary", index=False)

        if report.radar_data:
            pd.DataFrame(
                [{"metric": key, "score": value} for key, value in report.radar_data.items()]
            ).to_excel(writer, sheet_name="radar", index=False)

        if report.issues:
            pd.DataFrame({"issue": report.issues}).to_excel(writer, sheet_name="issues", index=False)

        if report.suggestions:
            pd.DataFrame({"suggestion": report.suggestions}).to_excel(
                writer,
                sheet_name="suggestions",
                index=False,
            )

    output.seek(0)
    return output.getvalue()


@router.get("/report/{request_id}/export")
async def export_report(request_id: str, format: str = "json"):
    report = _build_placeholder_report(request_id)

    if format == "json":
        payload = json.dumps(report.to_dict(), ensure_ascii=False).encode("utf-8")
        return StreamingResponse(
            io.BytesIO(payload),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=report_{request_id}.json"},
        )

    if format == "text":
        content = generate_text_report(report).encode("utf-8")
        return StreamingResponse(
            io.BytesIO(content),
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": f"attachment; filename=report_{request_id}.txt"},
        )

    if format == "excel":
        content = generate_excel_report(report)
        return StreamingResponse(
            io.BytesIO(content),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f"attachment; filename=report_{request_id}.xlsx"},
        )

    raise HTTPException(status_code=400, detail=f"Unsupported format: {format}")


@router.post("/report/generate")
async def generate_report_from_diagnosis(diagnosis_result: Dict[str, Any]):
    try:
        report = DiagnosisReport(
            request_id=diagnosis_result.get("request_id", ""),
            diagnosis_type=diagnosis_result.get("diagnosis_type", "note"),
            final_score=diagnosis_result.get("final_score", 0.0),
            score_grade=diagnosis_result.get("score_grade", "N/A"),
            confidence=diagnosis_result.get("confidence", 0.0),
            title_analysis=diagnosis_result.get("title_analysis"),
            content_analysis=diagnosis_result.get("content_analysis"),
            tag_analysis=diagnosis_result.get("tag_analysis"),
            cover_analysis=diagnosis_result.get("cover_analysis"),
            account_analysis=diagnosis_result.get("account_analysis"),
            model_a_score=diagnosis_result.get("model_a_score", 0.0),
            model_b_score=diagnosis_result.get("model_b_score", 0.0),
            radar_data=diagnosis_result.get("radar_data"),
            issues=diagnosis_result.get("issues"),
            suggestions=diagnosis_result.get("suggestions"),
            optimization=diagnosis_result.get("optimization"),
            processing_time_ms=diagnosis_result.get("processing_time_ms", 0),
        )
        return {
            "status": "success",
            "report_id": report.request_id,
            "formats": ["json", "text", "excel"],
            "download_urls": {
                "json": f"/api/v1/report/{report.request_id}/export?format=json",
                "text": f"/api/v1/report/{report.request_id}/export?format=text",
                "excel": f"/api/v1/report/{report.request_id}/export?format=excel",
            },
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/report/template")
async def get_report_template():
    return {
        "template_version": "1.0",
        "fields": {
            "required": ["title", "content"],
            "optional": ["cover_url", "tags", "category"],
            "output": {
                "basic": ["final_score", "score_grade", "confidence"],
                "analysis": ["title_analysis", "content_analysis", "tag_analysis"],
                "detailed": ["radar_data", "issues", "suggestions"],
                "advanced": ["optimization", "prediction"],
            },
        },
        "formats": ["json", "text", "excel"],
        "radar_dimensions": ["title", "content", "tags", "cover", "overall"],
    }
