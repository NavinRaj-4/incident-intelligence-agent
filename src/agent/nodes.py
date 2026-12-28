import os
import json
import logging
import time
from datetime import datetime, timezone
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from src.agent.state import AgentState
from src.agent.schemas import (
    DetectionResult,
    InvestigationResult,
    IncidentReport,
    RemediationRecommendation,
    RiskAndImpactResult,
    ValidationAndRollbackResult,
    ApprovalPackage,
)
from src.agent.tools import get_log_summary, get_error_logs

load_dotenv()

logger = logging.getLogger(__name__)

# Ordered fallback chain verified against active Gemini Flash models
_DEFAULT_MODEL_CHAIN = [
    "gemini-3.5-flash-lite",
    "gemini-3.1-flash-lite",
    "gemini-3.5-flash",
]

_TRANSIENT_MARKERS = (
    "503",
    "unavailable",
    "high demand",
    "overloaded",
    "429",
    "resource_exhausted",
    "rate limit",
    "500",
    "internal",
    "504",
    "deadline_exceeded",
    "timed out",
    "timeout",
)

# Remember the last healthy model so sequential nodes stay fast during a spike
_last_working_model: str | None = None


def _get_model_chain() -> list[str]:
    """Build deduplicated model chain honoring optional GEMINI_MODEL / GEMINI_FALLBACK_MODELS env vars."""
    primary = (os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite").strip()
    extra_raw = os.getenv("GEMINI_FALLBACK_MODELS") or ""
    extras = [m.strip() for m in extra_raw.split(",") if m.strip()]

    ordered: list[str] = []
    if _last_working_model:
        ordered.append(_last_working_model)
    for name in [primary, *extras, *_DEFAULT_MODEL_CHAIN]:
        if name and name not in ordered:
            ordered.append(name)
    return ordered


def _is_transient_error(exc: Exception) -> bool:
    text = str(exc).lower()
    return any(marker in text for marker in _TRANSIENT_MARKERS)


def _get_llm(model_name: str) -> ChatGoogleGenerativeAI:
    """Creates a Gemini client with fast retry so failover happens promptly on 503 spikes."""
    return ChatGoogleGenerativeAI(
        model=model_name,
        max_retries=1,
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )


def _invoke_structured(schema, messages):
    """Invoke Gemini structured output with automatic multi-model fallback on 503/429 spikes."""
    global _last_working_model
    chain = _get_model_chain()
    last_exc: Exception | None = None

    for idx, model_name in enumerate(chain):
        try:
            llm = _get_llm(model_name).with_structured_output(schema)
            result = llm.invoke(messages)
            _last_working_model = model_name
            if idx > 0:
                logger.info("Gemini request succeeded using fallback model '%s'.", model_name)
            return result
        except Exception as exc:
            last_exc = exc
            if not _is_transient_error(exc):
                # Do not mask auth/schema/key errors by retrying other models
                raise
            if idx < len(chain) - 1:
                next_model = chain[idx + 1]
                logger.warning(
                    "Model '%s' hit transient error (%s). Switching to fallback '%s'...",
                    model_name,
                    str(exc)[:140],
                    next_model,
                )
                time.sleep(1.0)
            else:
                logger.error("All Gemini fallback models failed. Last error: %s", exc)

    if last_exc is not None:
        raise last_exc
    raise RuntimeError("No Gemini models configured.")


# ==========================================
# LEVEL 1 NODES (Detection, Investigation, Diagnosis)
# ==========================================

def detect_node(state: AgentState) -> dict:
    """
    Step 1: Inspects high-level log summary and error lines to decide whether
    this is a real incident or normal INFO-only noise (false alarm).
    """
    log_file_path = state["log_file_path"]
    summary = get_log_summary(log_file_path)
    error_lines = get_error_logs(log_file_path, max_rows=30)

    result = _invoke_structured(
        DetectionResult,
        [
            SystemMessage(
                content=(
                    "You are a read-only Level 1 Incident Detection Agent. "
                    "Analyze the log summary and error/warning lines to decide if a real incident occurred. "
                    "If all logs are routine INFO logs with no warnings, errors, or anomalies, set is_real_incident=False. "
                    "Never suggest remediation commands."
                )
            ),
            HumanMessage(
                content=(
                    f"Log Summary:\n{json.dumps(summary, indent=2)}\n\n"
                    f"Error & Warning Lines:\n" + ("\n".join(error_lines) if error_lines else "None")
                )
            ),
        ],
    )

    return {"detection": result.model_dump()}


def investigate_node(state: AgentState) -> dict:
    """
    Step 2: Traces the chronological causal chain and collects verbatim
    supporting evidence across services.
    """
    log_file_path = state["log_file_path"]
    error_lines = get_error_logs(log_file_path, max_rows=50)
    detection = state.get("detection", {})

    result = _invoke_structured(
        InvestigationResult,
        [
            SystemMessage(
                content=(
                    "You are a read-only Incident Investigation Agent. "
                    "Using ONLY the provided masked log lines, build the exact chronological causal chain "
                    "from the initial trigger to downstream symptoms, extract verbatim supporting evidence, "
                    "and create a concise investigation timeline. "
                    "Do not invent log lines or recommend fixes yet."
                )
            ),
            HumanMessage(
                content=(
                    f"Detection Context:\n{json.dumps(detection, indent=2)}\n\n"
                    f"Error & Warning Log Lines:\n" + "\n".join(error_lines)
                )
            ),
        ],
    )

    return {"investigation": result.model_dump()}


def diagnose_node(state: AgentState) -> dict:
    """
    Step 3: Produces the final Level 1 Root Cause Analysis (IncidentReport).
    """
    detection = state.get("detection", {})
    investigation = state.get("investigation", {})
    incident_id = f"INC-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"

    result = _invoke_structured(
        IncidentReport,
        [
            SystemMessage(
                content=(
                    "You are a read-only Root Cause Diagnosis Agent. "
                    "Synthesize the detection and investigation findings into a clear, factual IncidentReport. "
                    "Use the exact incident_id provided, keep supporting_evidence verbatim from the investigation, "
                    "and assign a grounded confidence_score between 0.0 and 1.0 with a brief justification. "
                    "Do NOT include remediation commands or edits."
                )
            ),
            HumanMessage(
                content=(
                    f"Incident ID: {incident_id}\n\n"
                    f"Detection:\n{json.dumps(detection, indent=2)}\n\n"
                    f"Investigation:\n{json.dumps(investigation, indent=2)}"
                )
            ),
        ],
    )

    report = result.model_dump()
    report["incident_id"] = incident_id
    return {"final_report": report}


# ==========================================
# LEVEL 2 NODES (Remediation, Risk & Impact, Validation & Rollback, Approval)
# ==========================================

def remediate_node(state: AgentState) -> dict:
    """
    Step 4 (Level 2): Recommends safe, human-executable remediation steps
    grounded in the Level 1 root cause. Strictly read-only.
    """
    report = state.get("final_report", {})

    result = _invoke_structured(
        RemediationRecommendation,
        [
            SystemMessage(
                content=(
                    "You are a read-only Incident Remediation Recommendation Agent. "
                    "Based on the Level 1 root cause and supporting evidence, propose appropriate, "
                    "safe remediation actions that a human engineer can review and execute manually. "
                    "Never execute changes or assume automatic execution."
                )
            ),
            HumanMessage(
                content=f"Level 1 Incident Report:\n{json.dumps(report, indent=2)}"
            ),
        ],
    )

    return {"remediation": result.model_dump()}


def risk_impact_node(state: AgentState) -> dict:
    """
    Step 5 (Level 2): Analyzes potential risks created by the proposed fix
    and identifies affected services, downstream dependencies, and user impact.
    """
    report = state.get("final_report", {})
    remediation = state.get("remediation", {})

    result = _invoke_structured(
        RiskAndImpactResult,
        [
            SystemMessage(
                content=(
                    "You are a read-only Risk and Impact Analysis Agent. "
                    "Evaluate the proposed remediation for possible side effects or operational risks, "
                    "list all affected services and downstream dependencies grounded in the incident report, "
                    "and summarize the impact on end users or business workflows."
                )
            ),
            HumanMessage(
                content=(
                    f"Level 1 Incident Report:\n{json.dumps(report, indent=2)}\n\n"
                    f"Proposed Remediation:\n{json.dumps(remediation, indent=2)}"
                )
            ),
        ],
    )

    return {"risk_impact": result.model_dump()}


def validation_rollback_node(state: AgentState) -> dict:
    """
    Step 6 (Level 2): Defines how an engineer verifies the fix worked
    and how to safely roll back if the fix fails or triggers regressions.
    """
    report = state.get("final_report", {})
    remediation = state.get("remediation", {})
    risk_impact = state.get("risk_impact", {})

    result = _invoke_structured(
        ValidationAndRollbackResult,
        [
            SystemMessage(
                content=(
                    "You are a read-only Validation and Rollback Planning Agent. "
                    "Provide concrete, read-only validation steps and clear success criteria to confirm "
                    "the recommended fix resolved the root cause, along with step-by-step rollback instructions "
                    "and clear rollback triggers in case the fix fails."
                )
            ),
            HumanMessage(
                content=(
                    f"Level 1 Incident Report:\n{json.dumps(report, indent=2)}\n\n"
                    f"Proposed Remediation:\n{json.dumps(remediation, indent=2)}\n\n"
                    f"Risk & Impact Analysis:\n{json.dumps(risk_impact, indent=2)}"
                )
            ),
        ],
    )

    return {"validation_rollback": result.model_dump()}


def approval_package_node(state: AgentState) -> dict:
    """
    Step 7 (Level 2): Assembles the final Human-in-the-Loop Approval Package.
    No LLM call needed—pure deterministic assembly enforcing read-only mode.
    """
    report = state.get("final_report", {})
    remediation = state.get("remediation", {})
    risk_impact = state.get("risk_impact", {})
    validation_rollback = state.get("validation_rollback", {})

    package = ApprovalPackage(
        incident_id=report.get("incident_id", "INC-UNKNOWN"),
        approval_status="PENDING_HUMAN_APPROVAL",
        execution_mode="READ_ONLY_RECOMMENDATION_ONLY",
        diagnosis_summary=report.get("root_cause", ""),
        remediation=RemediationRecommendation(**remediation),
        risk_and_impact=RiskAndImpactResult(**risk_impact),
        validation_and_rollback=ValidationAndRollbackResult(**validation_rollback),
        reviewer_notes=None,
    )

    return {"approval_package": package.model_dump()}
