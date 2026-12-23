"""Local LangGraph AI Agent integration service.

Imports and invokes ``run_incident_agent(log_file_path)`` from
``src/agent/graph.py`` and normalizes its output into the backend's
``ReportResponse`` schema stored inside ``src/data/reports/``.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any, Dict, List

from dotenv import load_dotenv

# Ensure repository root (D:\incident-intelligence-agent) is importable
# regardless of whether uvicorn is started from src/backend or the repo root.
REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Explicitly load D:\incident-intelligence-agent\.env so GEMINI_API_KEY is always available
load_dotenv(REPO_ROOT / ".env")

from src.agent.graph import run_incident_agent  # noqa: E402

from app.config import settings  # noqa: E402

AGENT_SOURCE = "langgraph-local"
AGENT_ENTRY = "src/agent/graph.py::run_incident_agent"

_runtime_config: Dict[str, Any] = {
    "ai_agent_url": settings.AI_AGENT_URL,
    "enable_mock_fallback": False,
    "timeout_seconds": settings.AI_AGENT_TIMEOUT_SECONDS,
    "mode": AGENT_SOURCE,
    "entrypoint": AGENT_ENTRY,
}


def get_ai_config() -> Dict[str, Any]:
    """Return current agent integration metadata."""
    return dict(_runtime_config)


def update_ai_config(
    ai_agent_url: str,
    enable_mock_fallback: bool,
    timeout_seconds: int,
) -> Dict[str, Any]:
    """Keep config endpoint compatible while local LangGraph agent is active."""
    _runtime_config["ai_agent_url"] = ai_agent_url.strip()
    _runtime_config["enable_mock_fallback"] = bool(enable_mock_fallback)
    _runtime_config["timeout_seconds"] = int(timeout_seconds)
    return dict(_runtime_config)


async def check_ai_agent_health() -> Dict[str, Any]:
    """Report local LangGraph agent readiness without calling an external HTTP URL."""
    return {
        "online": True,
        "status": "LOCAL_READY",
        "mode": AGENT_SOURCE,
        "endpoint": AGENT_ENTRY,
        "status_code": None,
    }


def _normalize_severity(raw_severity: Any) -> str:
    """Normalize agent severity strings (low/medium/high/critical) for UI badges."""
    text = str(raw_severity or "low").strip().lower()
    mapping = {
        "critical": "Critical",
        "high": "High",
        "medium": "Medium",
        "low": "Low",
        "warning": "Warning",
        "info": "Info",
    }
    return mapping.get(text, text.capitalize() if text else "Low")


def _normalize_agent_report(raw: Dict[str, Any], incident: Dict[str, Any], log_file_path: str) -> Dict[str, Any]:
    """Map ``run_incident_agent()`` JSON output into the backend Report schema."""
    is_real = bool(raw.get("is_real_incident", True))
    failure_domain = str(raw.get("failure_classification") or "unknown").strip()
    classification = failure_domain.replace("_", " ").title()
    if not is_real:
        classification = f"False Alarm ({classification})"

    severity = _normalize_severity(raw.get("severity", "low"))

    # Convert agent confidence_score (0.0..1.0) to percentage (0.0..100.0)
    raw_conf = raw.get("confidence_score", 0.0)
    try:
        confidence = float(raw_conf)
        if 0.0 <= confidence <= 1.0:
            confidence = round(confidence * 100.0, 1)
    except (TypeError, ValueError):
        confidence = 0.0
    confidence = min(max(confidence, 0.0), 100.0)

    root_cause = str(raw.get("root_cause") or "Insufficient evidence")
    justification = str(raw.get("confidence_justification") or "").strip()
    detection_reason = str(raw.get("detection_reason") or "").strip()

    # Map supporting_evidence -> evidence
    evidence: List[Dict[str, Any]] = []
    for idx, item in enumerate(raw.get("supporting_evidence") or [], start=1):
        if isinstance(item, dict):
            evidence.append(
                {
                    "id": f"EV-{idx:02d}",
                    "source": str(item.get("source_service") or "log"),
                    "timestamp": item.get("timestamp"),
                    "snippet": str(item.get("verbatim_log") or ""),
                    "relevance": "HIGH" if is_real else "INFO",
                }
            )
        else:
            evidence.append(
                {
                    "id": f"EV-{idx:02d}",
                    "source": "log",
                    "timestamp": None,
                    "snippet": str(item),
                    "relevance": "HIGH" if is_real else "INFO",
                }
            )

    # Map investigation_timeline -> timeline
    timeline: List[Dict[str, str]] = []
    for item in raw.get("investigation_timeline") or []:
        if isinstance(item, dict):
            timeline.append(
                {
                    "time": str(item.get("timestamp") or ""),
                    "phase": str(item.get("service") or "EVENT"),
                    "event": str(item.get("summary") or ""),
                    "level": "CRITICAL" if severity == "Critical" else "INFO",
                }
            )
        else:
            timeline.append(
                {
                    "time": "",
                    "phase": "EVENT",
                    "event": str(item),
                    "level": "INFO",
                }
            )

    # Causal chain stays ordered list of strings from diagnosis agent
    causal_chain = [str(step) for step in (raw.get("causal_chain") or [])]

    summary_lines = [
        f"INCIDENT REPORT :: {raw.get('incident_id') or incident.get('incident_code') or incident.get('id')}",
        "=" * 48,
        f"Title           : {incident.get('title', 'N/A')}",
        f"Service         : {incident.get('service', 'N/A')} ({incident.get('environment', 'N/A')})",
        f"Real Incident   : {'YES' if is_real else 'NO (False Alarm / Noise)'}",
        f"Classification  : {classification}",
        f"Severity        : {severity.upper()}",
        f"Confidence      : {confidence:.1f}%",
        f"Log File        : {Path(log_file_path).name}",
        f"Agent Source    : {AGENT_ENTRY}",
        "",
        "ROOT CAUSE",
        "----------",
        root_cause,
    ]
    if detection_reason:
        summary_lines.extend(["", "DETECTION REASON", "----------------", detection_reason])
    if justification:
        summary_lines.extend(["", "CONFIDENCE JUSTIFICATION", "------------------------", justification])

    return {
        "classification": classification,
        "severity": severity,
        "root_cause": root_cause,
        "confidence": confidence,
        "evidence": evidence,
        "timeline": timeline,
        "causal_chain": causal_chain,
        "dependency_graph": None,
        "report_text": "\n".join(summary_lines),
        "recommendations": [],
        "ai_source": AGENT_SOURCE,
        "ai_endpoint": AGENT_ENTRY,
    }


async def run_local_incident_agent(incident: Dict[str, Any], log_file_path: str) -> Dict[str, Any]:
    """Execute the local LangGraph ``run_incident_agent`` off the async event loop."""
    raw_report = await asyncio.to_thread(run_incident_agent, log_file_path)
    return _normalize_agent_report(raw_report, incident, log_file_path)
