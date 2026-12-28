"""FastAPI entrypoint for the AI Incident Intelligence Platform backend.

All incident metadata, uploaded logs, and investigation reports are stored
dynamically in the ``data/`` directory. Zero static/seed data is used.
"""

import logging
import platform
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any, Dict, List

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.models.schemas import AIConfigUpdate
from app.routes import incident, recommendations, reports, upload
from app.services.ai_service import check_ai_agent_health, get_ai_config, update_ai_config
from app.services.database import db_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)

START_TIME = time.time()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await db_manager.connect()
    yield
    await db_manager.disconnect()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "File-backed API reading dynamically from data/incidents.json, "
        "data/uploaded_logs/, and data/reports/. Zero hardcoded or seed data."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(incident.router, prefix=settings.API_PREFIX)
app.include_router(upload.router, prefix=settings.API_PREFIX)
app.include_router(reports.router, prefix=settings.API_PREFIX)
app.include_router(recommendations.router, prefix=settings.API_PREFIX)


@app.get("/")
async def root() -> Dict[str, Any]:
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "ONLINE",
        "docs": "/docs",
    }


@app.get(f"{settings.API_PREFIX}/health")
async def health() -> Dict[str, Any]:
    return {
        "status": "ONLINE",
        "uptime_seconds": int(time.time() - START_TIME),
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get(f"{settings.API_PREFIX}/status")
async def system_status() -> Dict[str, Any]:
    storage_info = db_manager.status()
    ai_info = await check_ai_agent_health()
    return {
        "system": {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "status": "OPERATIONAL",
            "uptime_seconds": int(time.time() - START_TIME),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        },
        "server": {
            "status": "ONLINE",
            "host": settings.HOST,
            "port": settings.PORT,
            "python_version": platform.python_version(),
            "platform": platform.system(),
        },
        "database": storage_info,
        "ai_agent": ai_info,
        "config": get_ai_config(),
    }


@app.get(f"{settings.API_PREFIX}/config")
async def read_ai_config() -> Dict[str, Any]:
    return get_ai_config()


@app.post(f"{settings.API_PREFIX}/config")
async def save_ai_config(payload: AIConfigUpdate) -> Dict[str, Any]:
    updated = update_ai_config(
        ai_agent_url=payload.ai_agent_url,
        enable_mock_fallback=payload.enable_mock_fallback,
        timeout_seconds=payload.timeout_seconds,
    )
    return {"updated": True, "config": updated}


@app.get(f"{settings.API_PREFIX}/dashboard/stats")
async def dashboard_stats() -> Dict[str, Any]:
    """Compute every counter and chart dynamically from data/incidents.json & data/reports/."""
    incidents = await db_manager.list_incidents()
    all_reports = await db_manager.list_reports()

    total_incidents = len(incidents)
    reported_incident_ids = {r.get("incident_id") for r in all_reports if r.get("incident_id")}

    pending_count = sum(
        1
        for inc in incidents
        if (inc.get("status") or "").lower() == "pending" and inc.get("id") not in reported_incident_ids
    )
    investigated_count = len(all_reports)
    critical_count = sum(
        1 for rep in all_reports if (rep.get("severity") or "").lower() == "critical"
    )

    # Dynamic severity chart derived ONLY from stored reports in data/reports/
    severity_colors = {
        "Critical": "#FF3333",
        "Warning": "#FFD000",
        "Info": "#00D9FF",
        "Low": "#00FF66",
    }
    sev_tally: Dict[str, int] = {}
    for rep in all_reports:
        sev = (rep.get("severity") or "Info").strip().capitalize()
        sev_tally[sev] = sev_tally.get(sev, 0) + 1
    severity_chart = [
        {"name": name, "value": count, "fill": severity_colors.get(name, "#00FF66")}
        for name, count in sorted(sev_tally.items(), key=lambda item: -item[1])
    ]

    # Dynamic service breakdown derived ONLY from stored reports
    service_tally: Dict[str, int] = {}
    for rep in all_reports:
        svc = rep.get("service") or "Unspecified"
        service_tally[svc] = service_tally.get(svc, 0) + 1
    service_chart = [
        {"service": name, "count": count}
        for name, count in sorted(service_tally.items(), key=lambda item: -item[1])
    ]

    # Dynamic timeline chart (reports per day) derived ONLY from stored reports
    date_tally: Dict[str, int] = {}
    for rep in all_reports:
        day = (rep.get("created_at") or "")[:10]
        if day:
            date_tally[day] = date_tally.get(day, 0) + 1
    timeline_chart = [{"date": day, "reports": count} for day, count in sorted(date_tally.items())]

    storage_info = db_manager.status()
    ai_info = await check_ai_agent_health()

    return {
        "counts": {
            "total_incidents": total_incidents,
            "pending": pending_count,
            "investigated": investigated_count,
            "critical": critical_count,
        },
        "charts": {
            "by_severity": severity_chart,
            "by_service": service_chart,
            "by_date": timeline_chart,
        },
        "recent_incidents": incidents[:8],
        "recent_reports": all_reports[:8],
        "status": {
            "system": "OPERATIONAL",
            "server": "ONLINE",
            "database": storage_info,
            "ai_agent": ai_info,
        },
    }
