"""Local LangGraph Level 1 + Level 2 AI Agent integration service.

Imports and invokes:
- ``run_incident_agent(log_file_path)`` from ``src/agent/graph.py`` (Level 1 + Level 2)
- Level 2 nodes (``remediate_node``, ``risk_impact_node``, ``validation_rollback_node``,
  ``approval_package_node``) from ``src/agent/nodes.py`` to generate recommendations
  on demand for existing Level 1 reports without re-running Level 1.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv

# Ensure repository root (D:\incident-intelligence-agent) is importable
# regardless of whether uvicorn is started from src/backend or the repo root.
REPO_ROOT = Path(__file__).resolve().parents[4]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Explicitly load D:\incident-intelligence-agent\.env so GEMINI_API_KEY is always available
load_dotenv(REPO_ROOT / ".env")

from src.agent.graph import run_incident_agent  # noqa: E402
from src.agent.nodes import (  # noqa: E402
    approval_package_node,
    remediate_node,
    risk_impact_node,
    validation_rollback_node,
)

from app.config import settings  # noqa: E402

AGENT_SOURCE = "langgraph-local"
AGENT_ENTRY = "src/agent/graph.py (run_incident_agent)"
LEVEL2_SOURCE = "langgraph-level2"

_runtime_config: Dict[str, Any] = {
    "ai_agent_url": settings.AI_AGENT_URL,
    "enable_mock_fallback": False,
    "timeout_seconds": settings.AI_AGENT_TIMEOUT_SECONDS,
    "mode": AGENT_SOURCE,
    "entrypoint": AGENT_ENTRY,
}


def get_ai_config() -> Dict[str, Any]:
    return dict(_runtime_config)


def update_ai_config(
    ai_agent_url: str,
    enable_mock_fallback: bool,
    timeout_seconds: int,
) -> Dict[str, Any]:
    _runtime_config["ai_agent_url"] = ai_agent_url.strip()
    _runtime_config["enable_mock_fallback"] = bool(enable_mock_fallback)
    _runtime_config["timeout_seconds"] = int(timeout_seconds)
    return dict(_runtime_config)


async def check_ai_agent_health() -> Dict[str, Any]:
    return {
        "online": True,
        "status": "LOCAL_READY",
        "mode": AGENT_SOURCE,
        "endpoint": AGENT_ENTRY,
        "status_code": None,
    }


def _normalize_severity(raw_severity: Any) -> str:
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


def approval_package_to_recommendations(approval_package: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Convert a Level 2 ``ApprovalPackage`` into structured UI recommendation items."""
    if not isinstance(approval_package, dict):
        return []

    remediation = approval_package.get("remediation") or {}
    if not isinstance(remediation, dict):
        return []

    summary = str(remediation.get("summary") or "").strip()
    actions = [str(a) for a in (remediation.get("recommended_actions") or [])]
    priority = str(remediation.get("priority") or "medium").title()
    effort = str(remediation.get("estimated_effort") or "medium").title()

    items: List[Dict[str, Any]] = []
    if summary or actions:
        items.append(
            {
                "id": "REC-01",
                "title": summary or "Recommended Remediation Plan",
                "description": f"Priority: {priority} | Estimated Effort: {effort}",
                "steps": actions,
                "risk_level": priority,
                "estimated_impact": f"Effort: {effort}",
            }
        )

    return items


def _normalize_agent_report(raw: Dict[str, Any], incident: Dict[str, Any], log_file_path: str) -> Dict[str, Any]:
    """Map ``run_incident_agent()`` JSON output (Level 1 + Level 2) into the backend Report schema."""
    is_real = bool(raw.get("is_real_incident", True))
    failure_domain = str(raw.get("failure_classification") or "unknown").strip()
    classification = failure_domain.replace("_", " ").title()
    if not is_real:
        classification = f"False Alarm ({classification})"

    severity = _normalize_severity(raw.get("severity", "low"))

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

    causal_chain = [str(step) for step in (raw.get("causal_chain") or [])]

    approval_package = raw.get("approval_package")
    recommendations = approval_package_to_recommendations(approval_package)

    summary_lines = [
        f"INCIDENT REPORT - {raw.get('incident_id') or incident.get('incident_code') or incident.get('id')}",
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
        "recommendations": recommendations,
        "approval_package": approval_package,
        "ai_source": AGENT_SOURCE,
        "ai_endpoint": AGENT_ENTRY,
    }


def _run_level2_pipeline_sync(level1_report: Dict[str, Any]) -> Dict[str, Any]:
    """Run only Level 2 nodes on an existing Level 1 report dict."""
    state: Dict[str, Any] = {"final_report": level1_report}
    state.update(remediate_node(state))
    state.update(risk_impact_node(state))
    state.update(validation_rollback_node(state))
    state.update(approval_package_node(state))
    return state["approval_package"]


def _report_doc_to_level1(report_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Reconstruct the Level 1 ``IncidentReport`` dict shape expected by Level 2 nodes."""
    raw_conf = float(report_doc.get("confidence") or 0.0)
    conf_score = round(raw_conf / 100.0, 3) if raw_conf > 1.0 else raw_conf

    evidence = []
    for ev in report_doc.get("evidence") or []:
        if isinstance(ev, dict):
            evidence.append(
                {
                    "timestamp": str(ev.get("timestamp") or "N/A"),
                    "source_service": str(ev.get("source") or "log"),
                    "verbatim_log": str(ev.get("snippet") or ""),
                }
            )
        else:
            evidence.append(
                {
                    "timestamp": "N/A",
                    "source_service": "log",
                    "verbatim_log": str(ev),
                }
            )

    timeline = []
    for step in report_doc.get("timeline") or []:
        if isinstance(step, dict):
            timeline.append(
                {
                    "timestamp": str(step.get("time") or "N/A"),
                    "service": str(step.get("phase") or "EVENT"),
                    "summary": str(step.get("event") or ""),
                }
            )
        else:
            timeline.append({"timestamp": "N/A", "service": "EVENT", "summary": str(step)})

    sev = str(report_doc.get("severity") or "low").lower()
    if sev not in {"low", "medium", "high", "critical"}:
        sev = "medium" if sev == "warning" else "low"

    cls_key = str(report_doc.get("classification") or "unknown").lower().replace(" ", "_")
    if "false_alarm" in cls_key:
        is_real = False
    else:
        is_real = True

    return {
        "incident_id": report_doc.get("incident_code") or report_doc.get("incident_id") or report_doc.get("id"),
        "is_real_incident": is_real,
        "failure_classification": cls_key if cls_key in {"database", "api", "data_pipeline", "infrastructure", "unknown"} else "unknown",
        "severity": sev,
        "root_cause": str(report_doc.get("root_cause") or ""),
        "causal_chain": [str(s) for s in (report_doc.get("causal_chain") or [])],
        "supporting_evidence": evidence,
        "confidence_score": min(max(conf_score, 0.0), 1.0),
        "confidence_justification": str(report_doc.get("report_text") or ""),
        "investigation_timeline": timeline,
    }


async def run_local_incident_agent(incident: Dict[str, Any], log_file_path: str) -> Dict[str, Any]:
    """Execute the full Level 1 + Level 2 LangGraph pipeline off the event loop."""
    raw_report = await asyncio.to_thread(run_incident_agent, log_file_path)
    return _normalize_agent_report(raw_report, incident, log_file_path)


async def run_level2_recommendation_agent(report_doc: Dict[str, Any]) -> Dict[str, Any]:
    """Execute only the Level 2 recommendation/approval nodes for an existing report."""
    level1_dict = _report_doc_to_level1(report_doc)
    approval_package = await asyncio.to_thread(_run_level2_pipeline_sync, level1_dict)
    recommendations = approval_package_to_recommendations(approval_package)
    return {
        "approval_package": approval_package,
        "recommendations": recommendations,
        "source": LEVEL2_SOURCE,
    }
