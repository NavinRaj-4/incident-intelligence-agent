import os
import json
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


def _get_llm():
    """Creates a Gemini client for factual, grounded reasoning."""
    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        max_retries=3,
        google_api_key=os.getenv("GEMINI_API_KEY"),
    )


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

    llm = _get_llm().with_structured_output(DetectionResult)
    result = llm.invoke([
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
    ])

    return {"detection": result.model_dump()}


def investigate_node(state: AgentState) -> dict:
    """
    Step 2: Traces the chronological causal chain and collects verbatim
    supporting evidence across services.
    """
    log_file_path = state["log_file_path"]
    error_lines = get_error_logs(log_file_path, max_rows=50)
    detection = state.get("detection", {})

    llm = _get_llm().with_structured_output(InvestigationResult)
    result = llm.invoke([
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
    ])

    return {"investigation": result.model_dump()}


def diagnose_node(state: AgentState) -> dict:
    """
    Step 3: Produces the final Level 1 Root Cause Analysis (IncidentReport).
    """
    detection = state.get("detection", {})
    investigation = state.get("investigation", {})
    incident_id = f"INC-{datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S')}"

    llm = _get_llm().with_structured_output(IncidentReport)
    result = llm.invoke([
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
    ])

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

    llm = _get_llm().with_structured_output(RemediationRecommendation)
    result = llm.invoke([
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
    ])

    return {"remediation": result.model_dump()}


def risk_impact_node(state: AgentState) -> dict:
    """
    Step 5 (Level 2): Analyzes potential risks created by the proposed fix
    and identifies affected services, downstream dependencies, and user impact.
    """
    report = state.get("final_report", {})
    remediation = state.get("remediation", {})

    llm = _get_llm().with_structured_output(RiskAndImpactResult)
    result = llm.invoke([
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
    ])

    return {"risk_impact": result.model_dump()}


def validation_rollback_node(state: AgentState) -> dict:
    """
    Step 6 (Level 2): Defines how an engineer verifies the fix worked
    and how to safely roll back if the fix fails or triggers regressions.
    """
    report = state.get("final_report", {})
    remediation = state.get("remediation", {})
    risk_impact = state.get("risk_impact", {})

    llm = _get_llm().with_structured_output(ValidationAndRollbackResult)
    result = llm.invoke([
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
    ])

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