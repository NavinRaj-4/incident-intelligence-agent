from typing import Literal
from langgraph.graph import StateGraph, START, END

from src.agent.state import AgentState
from src.agent.nodes import detect_node, investigate_node, diagnose_node


def route_after_detection(state: AgentState) -> Literal["investigate", "__end__"]:
    """
    If Detection confirms a real incident, proceed to Investigation.
    If it is a false alarm/noise, stop immediately to save API calls.
    """
    detection = state.get("detection")
    if detection and detection.is_real_incident:
        return "investigate"
    return END


def build_incident_graph():
    """Builds and compiles the Level 1 Read-Only Incident Intelligence Graph."""
    builder = StateGraph(AgentState)

    # 1. Register the 3 agent nodes
    builder.add_node("detect", detect_node)
    builder.add_node("investigate", investigate_node)
    builder.add_node("diagnose", diagnose_node)

    # 2. Wire the flow
    builder.add_edge(START, "detect")
    builder.add_conditional_edges(
        "detect",
        route_after_detection,
        {
            "investigate": "investigate",
            END: END,
        },
    )
    builder.add_edge("investigate", "diagnose")
    builder.add_edge("diagnose", END)

    return builder.compile()


# Compile once when imported
incident_graph = build_incident_graph()


def run_incident_agent(log_file_path: str) -> dict:
    """
    SINGLE ENTRY-POINT CONTRACT FOR FASTAPI BACKEND.
    Takes only the path to a CSV/JSON log file.
    Returns a clean JSON-ready dictionary matching the Level 1 report format.
    """
    result = incident_graph.invoke({
        "log_file_path": log_file_path,
        "detection": None,
        "investigation": None,
        "final_report": None,
    })

    # If real incident: return the full IncidentReport dictionary
    if result.get("final_report") is not None:
        return result["final_report"].model_dump()

    # If false alarm: return a clean, predictable JSON summary
    detection = result.get("detection")
    return {
        "is_real_incident": False,
        "failure_classification": detection.failure_domain if detection else "unknown",
        "severity": detection.severity if detection else "low",
        "detection_reason": detection.detection_reason if detection else "No real incident detected.",
        "root_cause": "None (classified as false alarm / noise)",
        "causal_chain": [],
        "supporting_evidence": [],
        "confidence_score": 1.0,
        "confidence_justification": "Logs were filtered out as non-incident noise during Detection.",
        "investigation_timeline": [],
    }