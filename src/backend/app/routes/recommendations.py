"""Routes for error recommendations, Level 2 approval packages, and human decisions.

All recommendation records and reviewer decisions are persisted as JSON files
under ``src/data/recommendations/<report_id>.json``.
"""

from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, status

from app.config import settings
from app.models.schemas import (
    RecommendationDecisionRequest,
    RecommendationResponse,
    RecommendationSaveRequest,
)
from app.services.ai_service import run_level2_recommendation_agent
from app.services.database import db_manager

router = APIRouter(tags=["Recommendations"])

_rec_lock = asyncio.Lock()

DECISION_TO_INCIDENT_STATUS = {
    "accepted": "Resolved",
    "rejected": "Rejected",
    "more_investigation": "More Investigation",
}

DECISION_TO_APPROVAL_STATUS = {
    "accepted": "APPROVED",
    "rejected": "REJECTED",
    "more_investigation": "PENDING_HUMAN_APPROVAL",
}

DECISION_TO_LEVEL = {
    "accepted": "SUCCESS",
    "rejected": "CRITICAL",
    "more_investigation": "WARNING",
}


def _recommendations_dir() -> Path:
    path = settings.data_path / "recommendations"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _record_path(report_id: str) -> Path:
    safe = Path(report_id).stem
    return _recommendations_dir() / f"{safe}.json"


def _atomic_write(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
    tmp.replace(path)


def _read_record(report_id: str) -> Dict[str, Any]:
    path = _record_path(report_id)
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


async def save_recommendation_record(
    report_id: str,
    incident_id: Optional[str],
    recommendations: List[Any],
    approval_package: Optional[Dict[str, Any]] = None,
    source: str = "langgraph-level2",
) -> Dict[str, Any]:
    """Persist recommendations + optional Level 2 approval package to disk."""
    serialized_recs = [
        item.model_dump() if hasattr(item, "model_dump") else item
        for item in recommendations
    ]
    now = datetime.now(timezone.utc).isoformat()
    async with _rec_lock:
        existing = _read_record(report_id)
        existing.update(
            {
                "report_id": report_id,
                "incident_id": incident_id,
                "recommendations": serialized_recs,
                "approval_package": approval_package if approval_package is not None else existing.get("approval_package"),
                "source": source,
                "decision": existing.get("decision") or "pending",
                "decision_note": existing.get("decision_note") or "",
                "decision_history": existing.get("decision_history") or [],
                "updated_at": now,
            }
        )
        _atomic_write(_record_path(report_id), existing)
        return existing


async def _build_response(report: Dict[str, Any]) -> RecommendationResponse:
    rec_data = _read_record(report["id"])
    incident = await db_manager.get_incident(report.get("incident_id", ""))

    stored_recs = rec_data.get("recommendations")
    if stored_recs is None:
        stored_recs = report.get("recommendations") or []
    source = rec_data.get("source") or ("report" if stored_recs else "none")

    return RecommendationResponse(
        report_id=report["id"],
        incident_id=report.get("incident_id", ""),
        incident_code=report.get("incident_code") or (incident.get("incident_code") if incident else None),
        incident_title=report.get("incident_title") or (incident.get("title") if incident else None),
        log_filename=(incident.get("log_filename") if incident else None)
        or (incident.get("stored_log_filename") if incident else None),
        classification=str(report.get("classification") or "Unclassified"),
        severity=str(report.get("severity") or "Info"),
        root_cause=str(report.get("root_cause") or ""),
        confidence=float(report.get("confidence") or 0.0),
        recommendations=stored_recs,
        approval_package=rec_data.get("approval_package"),
        source=source,
        decision=rec_data.get("decision") or "pending",
        decision_note=rec_data.get("decision_note") or "",
        decision_history=rec_data.get("decision_history") or [],
        updated_at=rec_data.get("updated_at"),
        created_at=report.get("created_at") or datetime.now(timezone.utc).isoformat(),
    )


@router.get("/recommendations", response_model=List[RecommendationResponse])
async def list_recommendations() -> List[RecommendationResponse]:
    reports = await db_manager.list_reports()
    return [await _build_response(rep) for rep in reports]


@router.get("/recommendations/{report_id}", response_model=RecommendationResponse)
async def get_recommendation(report_id: str) -> RecommendationResponse:
    report = await db_manager.get_report(report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found in src/data/reports/.",
        )
    return await _build_response(report)


@router.post("/recommendations/{report_id}", response_model=RecommendationResponse)
async def save_recommendations(
    report_id: str,
    payload: RecommendationSaveRequest,
) -> RecommendationResponse:
    report = await db_manager.get_report(report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found in src/data/reports/.",
        )
    await save_recommendation_record(
        report_id=report["id"],
        incident_id=report.get("incident_id"),
        recommendations=payload.recommendations,
        source=payload.source,
    )
    return await _build_response(report)


@router.post("/recommendations/{report_id}/generate", response_model=RecommendationResponse)
async def generate_recommendations(report_id: str) -> RecommendationResponse:
    """Run the merged Level 2 LangGraph recommendation agent on an existing report."""
    report = await db_manager.get_report(report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found in src/data/reports/.",
        )

    try:
        result = await run_level2_recommendation_agent(report)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Level 2 recommendation agent failed: {exc}",
        ) from exc

    await save_recommendation_record(
        report_id=report["id"],
        incident_id=report.get("incident_id"),
        recommendations=result["recommendations"],
        approval_package=result["approval_package"],
        source=result["source"],
    )
    return await _build_response(report)


@router.post("/recommendations/{report_id}/decision", response_model=RecommendationResponse)
async def submit_recommendation_decision(
    report_id: str,
    payload: RecommendationDecisionRequest,
) -> RecommendationResponse:
    report = await db_manager.get_report(report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found in src/data/reports/.",
        )

    now = datetime.now(timezone.utc).isoformat()
    note = payload.note.strip()
    entry = {
        "decision": payload.decision,
        "note": note,
        "decided_at": now,
    }

    async with _rec_lock:
        existing = _read_record(report["id"])
        history = list(existing.get("decision_history") or [])
        history.insert(0, entry)

        approval_pkg = existing.get("approval_package")
        if isinstance(approval_pkg, dict):
            approval_pkg = dict(approval_pkg)
            approval_pkg["approval_status"] = DECISION_TO_APPROVAL_STATUS[payload.decision]
            approval_pkg["reviewer_notes"] = note or None

        existing.update(
            {
                "report_id": report["id"],
                "incident_id": report.get("incident_id"),
                "recommendations": existing.get("recommendations")
                if existing.get("recommendations") is not None
                else (report.get("recommendations") or []),
                "approval_package": approval_pkg,
                "source": existing.get("source") or "none",
                "decision": payload.decision,
                "decision_note": note,
                "decision_history": history,
                "updated_at": now,
            }
        )
        _atomic_write(_record_path(report["id"]), existing)

    next_status = DECISION_TO_INCIDENT_STATUS[payload.decision]
    readable = payload.decision.replace("_", " ").title()
    event_msg = f"Recommendation decision: {readable}."
    if note:
        event_msg += f" Note: {note}"
    if report.get("incident_id"):
        await db_manager.update_incident(
            report["incident_id"],
            {"status": next_status},
            timeline_event={
                "time": now,
                "event": event_msg,
                "actor": "REVIEWER",
                "level": DECISION_TO_LEVEL[payload.decision],
            },
        )

    return await _build_response(report)
