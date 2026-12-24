from typing import List, Literal, Optional
from pydantic import BaseModel, Field


# --- Step 1 Output: Detection Agent ---
class DetectionResult(BaseModel):
    is_real_incident: bool = Field(
        description="True if this is a real system failure; False if it is transient noise or a false alarm."
    )
    failure_domain: Literal[
        "database", "api", "data_pipeline", "infrastructure", "unknown"
    ] = Field(
        description="Category of the failure. Use 'unknown' if it does not clearly fit."
    )
    severity: Literal["low", "medium", "high", "critical"] = Field(
        description="Impact severity based on the alert signal."
    )
    detection_reason: str = Field(
        description="Brief explanation of why this was flagged as a real incident or a false alarm."
    )


# --- Supporting Building Blocks for Investigation & Diagnosis ---
class TimelineEvent(BaseModel):
    timestamp: str = Field(
        description="Exact timestamp copied verbatim from the log line."
    )
    service: str = Field(
        description="Name of the service or component that emitted this log."
    )
    summary: str = Field(
        description="Short description of what happened at this exact moment."
    )


class EvidenceItem(BaseModel):
    timestamp: str = Field(
        description="Exact timestamp from the source log."
    )
    source_service: str = Field(
        description="Service or file where this evidence came from."
    )
    verbatim_log: str = Field(
        description="Exact, unaltered log message copied directly from tool output. Never paraphrase or invent."
    )


# --- Step 2 Output: Investigation Agent ---
class InvestigationResult(BaseModel):
    timeline: List[TimelineEvent] = Field(
        description="Chronological sequence of key events reconstructed from logs."
    )
    hypotheses: List[str] = Field(
        description="Possible explanations for the incident based on observed logs and dependencies."
    )
    collected_evidence: List[EvidenceItem] = Field(
        description="Exact verbatim log lines supporting the investigation."
    )


# --- Step 3 Output: Final Level 1 Incident Report (Diagnosis Agent) ---
class IncidentReport(BaseModel):
    incident_id: str = Field(
        description="Unique identifier for the incident (e.g., INC-2026-001)."
    )
    is_real_incident: bool = Field(
        description="Whether this was confirmed as a real incident."
    )
    failure_classification: str = Field(
        description="Failure domain classification (e.g., database, api, data_pipeline)."
    )
    severity: Literal["low", "medium", "high", "critical"] = Field(
        description="Overall severity level."
    )
    root_cause: str = Field(
        description="Clear, concise statement of the root cause. State 'Insufficient evidence' if unproven."
    )
    causal_chain: List[str] = Field(
        description="Ordered step-by-step chain from root cause to symptom (e.g., ['DB pool exhausted', 'API timeouts', 'HTTP 500 spike'])."
    )
    supporting_evidence: List[EvidenceItem] = Field(
        description="Verbatim log lines that directly prove the root cause."
    )
    confidence_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Confidence from 0.0 to 1.0 based strictly on evidence completeness (not guesswork)."
    )
    confidence_justification: str = Field(
        description="Why this specific confidence score was assigned (e.g., what evidence is present or missing)."
    )
    investigation_timeline: List[TimelineEvent] = Field(
        description="Chronological timeline of events leading up to and during the incident."
    )