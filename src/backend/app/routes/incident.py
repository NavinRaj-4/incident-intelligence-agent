"""Routes for creating, listing, viewing, updating, and investigating incidents."""

from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.config import settings
from app.models.schemas import (
    IncidentCreate,
    IncidentResponse,
    IncidentStatusUpdate,
    ReportResponse,
)
from app.routes.recommendations import save_recommendation_record
from app.services.ai_service import run_local_incident_agent
from app.services.database import db_manager

router = APIRouter(tags=["Incidents"])


@router.post("/incidents", response_model=IncidentResponse, status_code=status.HTTP_201_CREATED)
async def create_incident(payload: IncidentCreate) -> IncidentResponse:
    """Create a new incident entry in src/data/incidents.json and store logs in src/data/uploaded_logs/."""
    created = await db_manager.create_incident(payload.model_dump())
    return IncidentResponse(**created)


@router.get("/incidents", response_model=List[IncidentResponse])
async def list_incidents(
    incident_status: Optional[str] = Query(default=None, alias="status"),
    service: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
) -> List[IncidentResponse]:
    items = await db_manager.list_incidents(
        status=incident_status,
        service=service,
        priority=priority,
        search=search,
    )
    return [IncidentResponse(**item) for item in items]


@router.get("/incidents/{incident_id}", response_model=IncidentResponse)
async def get_incident(incident_id: str) -> IncidentResponse:
    incident = await db_manager.get_incident(incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )
    return IncidentResponse(**incident)


@router.patch("/incidents/{incident_id}/status", response_model=IncidentResponse)
async def update_incident_status(incident_id: str, payload: IncidentStatusUpdate) -> IncidentResponse:
    now = datetime.now(timezone.utc).isoformat()
    updated = await db_manager.update_incident(
        incident_id,
        {"status": payload.status},
        timeline_event={
            "time": now,
            "event": f"Status updated to {payload.status}.",
            "actor": "USER",
            "level": "SUCCESS" if payload.status.lower() == "resolved" else "INFO",
        },
    )
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )
    return IncidentResponse(**updated)


@router.delete("/incidents/{incident_id}")
async def delete_incident(incident_id: str) -> dict:
    deleted = await db_manager.delete_incident(incident_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )
    return {"deleted": True, "id": incident_id}


@router.post("/investigate/{incident_id}", response_model=ReportResponse)
async def investigate_incident(incident_id: str) -> ReportResponse:
    """Run the local LangGraph agent on the uploaded log file and save the report in src/data/reports/."""
    incident = await db_manager.get_incident(incident_id)
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )

    stored_name = incident.get("stored_log_filename")
    if not stored_name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No uploaded log file is linked to this incident. Upload a .csv, .json, .log, or .txt file first.",
        )

    log_file_path = settings.uploaded_logs_path / Path(stored_name).name
    if not log_file_path.exists() or not log_file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Uploaded log file not found in src/data/uploaded_logs/: {Path(stored_name).name}",
        )

    await db_manager.update_incident(
        incident["id"],
        {"status": "Investigating"},
        timeline_event={
            "time": datetime.now(timezone.utc).isoformat(),
            "event": f"Started local LangGraph agent on src/data/uploaded_logs/{log_file_path.name}.",
            "actor": "LANGGRAPH_AGENT",
            "level": "INFO",
        },
    )

    try:
        agent_result = await run_local_incident_agent(
            incident=incident,
            log_file_path=str(log_file_path),
        )
    except (FileNotFoundError, ValueError) as exc:
        await db_manager.update_incident(
            incident["id"],
            {"status": "Pending"},
            timeline_event={
                "time": datetime.now(timezone.utc).isoformat(),
                "event": f"Invalid log input for LangGraph agent: {exc}",
                "actor": "LANGGRAPH_AGENT",
                "level": "WARNING",
            },
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        await db_manager.update_incident(
            incident["id"],
            {"status": "Pending"},
            timeline_event={
                "time": datetime.now(timezone.utc).isoformat(),
                "event": f"Local LangGraph agent failed: {exc}",
                "actor": "LANGGRAPH_AGENT",
                "level": "CRITICAL",
            },
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"LangGraph agent execution failed: {exc}",
        ) from exc

    severity = agent_result.get("severity", "Info")
    next_status = "Critical" if severity.lower() == "critical" else "Investigated"
    approval_package = agent_result.pop("approval_package", None)

    report_doc = await db_manager.create_report(
        {
            "incident_id": incident["id"],
            "incident_code": incident.get("incident_code"),
            "incident_title": incident.get("title"),
            "service": incident.get("service"),
            "environment": incident.get("environment"),
            "status": next_status,
            **agent_result,
        }
    )

    # Persist Level 2 approval package & recommendations immediately when returned
    if approval_package is not None or agent_result.get("recommendations"):
        await save_recommendation_record(
            report_id=report_doc["id"],
            incident_id=incident["id"],
            recommendations=agent_result.get("recommendations") or [],
            approval_package=approval_package,
            source="langgraph-level2",
        )

    await db_manager.update_incident(
        incident["id"],
        {"status": next_status, "report_id": report_doc["id"]},
        timeline_event={
            "time": datetime.now(timezone.utc).isoformat(),
            "event": f"Saved report src/data/reports/{report_doc['file_name']} (severity={severity}, source={report_doc['ai_source']}).",
            "actor": "LANGGRAPH_AGENT",
            "level": "CRITICAL" if severity.lower() == "critical" else "SUCCESS",
        },
    )

    return ReportResponse(**report_doc)
