"""Routes reading and deleting investigation reports directly from data/reports/."""

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status

from app.models.schemas import ReportResponse
from app.services.database import db_manager

router = APIRouter(tags=["Reports"])


@router.get("/reports", response_model=List[ReportResponse])
async def list_reports(
    severity: Optional[str] = Query(default=None),
    service: Optional[str] = Query(default=None),
    report_status: Optional[str] = Query(default=None, alias="status"),
    date_from: Optional[str] = Query(default=None),
    date_to: Optional[str] = Query(default=None),
    search: Optional[str] = Query(default=None),
) -> List[ReportResponse]:
    items = await db_manager.list_reports(
        severity=severity,
        service=service,
        status=report_status,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    return [ReportResponse(**item) for item in items]


@router.get("/reports/{report_id}", response_model=ReportResponse)
async def get_report(report_id: str) -> ReportResponse:
    report = await db_manager.get_report(report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found in data/reports/.",
        )
    return ReportResponse(**report)


@router.delete("/reports/{report_id}")
async def delete_report(report_id: str) -> dict:
    existing = await db_manager.get_report(report_id)
    if not existing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' not found.",
        )

    deleted = await db_manager.delete_report(existing["id"])
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Report '{report_id}' could not be deleted.",
        )

    incident = await db_manager.get_incident(existing["incident_id"])
    if incident and incident.get("report_id") == existing["id"]:
        await db_manager.update_incident(incident["id"], {"report_id": None, "status": "Pending"})

    return {"deleted": True, "id": existing["id"]}
