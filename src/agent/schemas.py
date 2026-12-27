from typing import List, Literal, Optional
from pydantic import BaseModel, Field


# ==========================================
# LEVEL 1 SCHEMAS (Detection, Investigation, Diagnosis)
# ==========================================

class EvidenceItem(BaseModel):
    timestamp: str = Field(description="Exact timestamp from the log line")
    source_service: str = Field(description="Service name from the log line")
    verbatim_log: str = Field(description="Exact masked log line quoted verbatim")


class TimelineEvent(BaseModel):
    timestamp: str = Field(description="Exact timestamp of the event")
    service: str = Field(description="Service involved in the event")
    summary: str = Field(description="Brief factual summary of what happened")


class DetectionResult(BaseModel):
    is_real_incident: bool = Field(
        description="True if logs indicate a real incident/degradation; False for normal INFO noise"
    )
    failure_classification: Literal["database", "api", "data_pipeline", "infrastructure", "unknown"] = Field(
        default="unknown",
        description="High-level category of the detected incident",
    )
    severity: Literal["low", "medium", "high", "critical"] = Field(
        default="low",
        description="Severity of the incident based on log errors",
    )
    detection_reason: str = Field(
        description="Short factual explanation of why this was flagged as an incident or false alarm"
    )


class InvestigationResult(BaseModel):
    causal_chain: List[str] = Field(
        default_factory=list,
        description="Ordered step-by-step chain from initial trigger to downstream symptoms",
    )
    supporting_evidence: List[EvidenceItem] = Field(
        default_factory=list,
        description="Verbatim log lines supporting the causal chain",
    )
    investigation_timeline: List[TimelineEvent] = Field(
        default_factory=list,
        description="Chronological timeline of key events across services",
    )


class IncidentReport(BaseModel):
    incident_id: str = Field(description="Unique incident ID, e.g., INC-20261222-164509")
    is_real_incident: bool = Field(description="Whether a real incident was detected")
    failure_classification: Literal["database", "api", "data_pipeline", "infrastructure", "unknown"] = Field(
        description="Category of failure"
    )
    severity: Literal["low", "medium", "high", "critical"] = Field(description="Severity level")
    root_cause: str = Field(description="Concise, evidence-backed root cause statement")
    causal_chain: List[str] = Field(default_factory=list)
    supporting_evidence: List[EvidenceItem] = Field(default_factory=list)
    confidence_score: float = Field(ge=0.0, le=1.0, description="Confidence between 0.0 and 1.0")
    confidence_justification: str = Field(description="Why this confidence score was assigned")
    investigation_timeline: List[TimelineEvent] = Field(default_factory=list)


# ==========================================
# LEVEL 2 SCHEMAS (Remediation, Risk, Impact, Validation, Rollback & Approval)
# ==========================================

class RemediationRecommendation(BaseModel):
    summary: str = Field(
        description="One-sentence summary of the recommended fix for the root cause"
    )
    recommended_actions: List[str] = Field(
        description="Concrete, read-only step-by-step actions an engineer can review and perform manually (no auto-execution)"
    )
    priority: Literal["low", "medium", "high", "immediate"] = Field(
        description="Urgency of applying the recommended fix"
    )
    estimated_effort: Literal["low", "medium", "high"] = Field(
        description="Rough engineering effort required to carry out the fix"
    )


class RiskItem(BaseModel):
    risk_description: str = Field(
        description="Specific potential downside or side effect of applying the recommended fix"
    )
    severity: Literal["low", "medium", "high"] = Field(
        description="Potential severity if this risk occurs"
    )
    mitigation_hint: str = Field(
        description="How an engineer can minimize or watch out for this risk"
    )


class RiskAndImpactResult(BaseModel):
    risks: List[RiskItem] = Field(
        description="Possible risks created by the proposed remediation"
    )
    affected_services: List[str] = Field(
        description="Services directly affected by the incident or the proposed change"
    )
    downstream_dependencies: List[str] = Field(
        default_factory=list,
        description="Other applications, dashboards, or components that depend on the affected services",
    )
    user_impact_summary: str = Field(
        description="Plain-English summary of how end users or business workflows are impacted"
    )


class ValidationAndRollbackResult(BaseModel):
    validation_steps: List[str] = Field(
        description="Read-only checks or tests to confirm the fix resolved the root cause"
    )
    success_criteria: str = Field(
        description="Measurable condition confirming the system has recovered"
    )
    rollback_steps: List[str] = Field(
        description="Steps to safely restore the previous configuration/state if the fix fails"
    )
    rollback_triggers: str = Field(
        description="Signals or thresholds indicating the engineer should trigger a rollback"
    )


class ApprovalPackage(BaseModel):
    incident_id: str = Field(description="Matches the Level 1 incident_id")
    approval_status: Literal["PENDING_HUMAN_APPROVAL", "APPROVED", "REJECTED"] = Field(
        default="PENDING_HUMAN_APPROVAL",
        description="Current human-in-the-loop approval state",
    )
    execution_mode: Literal["READ_ONLY_RECOMMENDATION_ONLY"] = Field(
        default="READ_ONLY_RECOMMENDATION_ONLY",
        description="Guarantees the agent never executes infrastructure changes automatically",
    )
    diagnosis_summary: str = Field(description="Short recap of the Level 1 root cause")
    remediation: RemediationRecommendation
    risk_and_impact: RiskAndImpactResult
    validation_and_rollback: ValidationAndRollbackResult
    reviewer_notes: Optional[str] = Field(
        default=None,
        description="Optional comment captured when an engineer approves or rejects via the UI",
    )