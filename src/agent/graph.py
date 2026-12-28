from langgraph.graph import StateGraph, END

from src.agent.state import AgentState
from src.agent.nodes import (
    detect_node,
    investigate_node,
    diagnose_node,
    remediate_node,
    risk_impact_node,
    validation_rollback_node,
    approval_package_node,
)


def _route_after_detection(state: AgentState) -> str:
    """Routes real incidents to investigation; stops false alarms immediately."""
    detection = state.get("detection", {})
    if detection.get("is_real_incident", False):
        return "investigate"
    return "false_alarm"


def _build_false_alarm_report(state: AgentState) -> dict:
    """Builds a clean Level 1 + Level 2 response when no real incident is detected."""
    detection = state.get("detection", {})
    return {
        "is_real_incident": False,
        "failure_classification": detection.get("failure_classification", "unknown"),
        "severity": detection.get("severity", "low"),
        "detection_reason": detection.get("detection_reason", "No anomalies detected."),
        "root_cause": "None (classified as false alarm / noise)",
        "causal_chain": [],
        "supporting_evidence": [],
        "confidence_score": 1.0,
        "confidence_justification": "Logs were filtered out as non-incident noise during Detection.",
        "investigation_timeline": [],
        "approval_package": None,
    }


def _build_graph():
    """Compiles the full Level 1 + Level 2 read-only LangGraph workflow."""
    workflow = StateGraph(AgentState)

    # Level 1 Nodes
    workflow.add_node("detect", detect_node)
    workflow.add_node("investigate", investigate_node)
    workflow.add_node("diagnose", diagnose_node)

    # Level 2 Nodes
    workflow.add_node("remediate", remediate_node)
    workflow.add_node("risk_impact", risk_impact_node)
    workflow.add_node("validation_rollback", validation_rollback_node)
    workflow.add_node("approval_package", approval_package_node)

    # Entry point
    workflow.set_entry_point("detect")

    # Conditional branch after Detection
    workflow.add_conditional_edges(
        "detect",
        _route_after_detection,
        {
            "investigate": "investigate",
            "false_alarm": END,
        },
    )

    # Level 1 sequential edges
    workflow.add_edge("investigate", "diagnose")

    # Level 2 sequential edges
    workflow.add_edge("diagnose", "remediate")
    workflow.add_edge("remediate", "risk_impact")
    workflow.add_edge("risk_impact", "validation_rollback")
    workflow.add_edge("validation_rollback", "approval_package")

    # Stop at human approval boundary (strictly read-only)
    workflow.add_edge("approval_package", END)

    return workflow.compile()


incident_graph = _build_graph()


def run_incident_agent(log_file_path: str) -> dict:
    """
    Single entry-point function for FastAPI / React and local testing.
    Returns the Level 1 IncidentReport with the Level 2 ApprovalPackage nested under
    'approval_package' (or None if classified as a false alarm).
    """
    result = incident_graph.invoke({"log_file_path": log_file_path})
    detection = result.get("detection", {})

    if not detection.get("is_real_incident", False):
        return _build_false_alarm_report(result)

    output = dict(result.get("final_report", {}))
    output["approval_package"] = result.get("approval_package")
    return output