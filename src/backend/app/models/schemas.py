"""Pydantic schemas for incidents, reports, uploads, and AI integration config."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class IncidentTimelineEvent(BaseModel):
    time: str
    event: str
    actor: str = "SYSTEM"
    level: str = "INFO"


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    service: str = Field(..., min_length=2, max_length=100)
    environment: str = Field(default="Production")
    priority: str = Field(default="High")
    description: str = Field(default="", max_length=3000)
    uploaded_log: str = Field(default="")
    log_filename: Optional[str] = Field(default=None)
    stored_log_filename: Optional[str] = Field(default=None)


class IncidentStatusUpdate(BaseModel):
    status: str = Field(..., min_length=2, max_length=50)


class IncidentResponse(BaseModel):
    id: str
    incident_code: str
    title: str
    service: str
    environment: str
    priority: str
    description: str = ""
    log_filename: Optional[str] = None
    stored_log_filename: Optional[str] = None
    log_line_count: int = 0
    uploaded_log: str = ""
    status: str = "Pending"
    report_id: Optional[str] = None
    timeline: List[IncidentTimelineEvent] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)
    updated_at: Optional[str] = None


class EvidenceItem(BaseModel):
    id: str = "EV-01"
    source: str = "log"
    timestamp: Optional[str] = None
    snippet: str = ""
    relevance: str = "INFO"


class InvestigationTimelineStep(BaseModel):
    time: str
    phase: str = "ANALYSIS"
    event: str
    level: str = "INFO"


class CausalChainNode(BaseModel):
    step: int
    node: str
    detail: str
    impact: str = "INFO"


class DependencyNode(BaseModel):
    id: str
    label: str
    type: str = "service"
    status: str = "healthy"


class DependencyEdge(BaseModel):
    source: str
    target: str
    label: str = "calls"


class DependencyGraph(BaseModel):
    nodes: List[DependencyNode] = Field(default_factory=list)
    edges: List[DependencyEdge] = Field(default_factory=list)


class RecommendationItem(BaseModel):
    id: str = "REC-01"
    title: str
    description: str = ""
    steps: List[str] = Field(default_factory=list)
    risk_level: Optional[str] = None
    estimated_impact: Optional[str] = None


class ReportResponse(BaseModel):
    id: str
    incident_id: str
    incident_code: Optional[str] = None
    incident_title: Optional[str] = None
    service: Optional[str] = None
    environment: Optional[str] = None
    status: str = "Investigated"
    classification: str
    severity: str
    root_cause: str
    confidence: float = Field(default=0.0, ge=0.0, le=100.0)
    evidence: List[Union[EvidenceItem, str, Dict[str, Any]]] = Field(default_factory=list)
    timeline: List[Union[InvestigationTimelineStep, str, Dict[str, Any]]] = Field(default_factory=list)
    causal_chain: List[Union[CausalChainNode, str, Dict[str, Any]]] = Field(default_factory=list)
    dependency_graph: Optional[DependencyGraph] = None
    report_text: str = ""
    ai_source: str = "placeholder"
    ai_endpoint: Optional[str] = None
    file_name: Optional[str] = None
    recommendations: List[Union[RecommendationItem, str, Dict[str, Any]]] = Field(default_factory=list)
    created_at: str = Field(default_factory=utc_now_iso)


class UploadLogResponse(BaseModel):
    filename: str
    stored_filename: str
    stored_path: str
    size_bytes: int
    line_count: int
    extension: str
    content: str
    preview: str
    uploaded_at: str = Field(default_factory=utc_now_iso)


class AIConfigUpdate(BaseModel):
    ai_agent_url: str = Field(..., min_length=7, max_length=500)
    enable_mock_fallback: bool = True
    timeout_seconds: int = Field(default=15, ge=2, le=120)


class RecommendationDecisionEntry(BaseModel):
    decision: str
    note: str = ""
    decided_at: str = Field(default_factory=utc_now_iso)


class RecommendationDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(accepted|rejected|more_investigation)$")
    note: str = Field(default="", max_length=1000)


class RecommendationSaveRequest(BaseModel):
    recommendations: List[Union[RecommendationItem, str, Dict[str, Any]]] = Field(default_factory=list)
    source: str = Field(default="recommendation-agent", max_length=100)


class RecommendationResponse(BaseModel):
    report_id: str
    incident_id: str
    incident_code: Optional[str] = None
    incident_title: Optional[str] = None
    log_filename: Optional[str] = None
    classification: str = "Unclassified"
    severity: str = "Info"
    root_cause: str = ""
    confidence: float = 0.0
    recommendations: List[Union[RecommendationItem, str, Dict[str, Any]]] = Field(default_factory=list)
    approval_package: Optional[Dict[str, Any]] = None
    source: str = "none"
    decision: str = "pending"
    decision_note: str = ""
    decision_history: List[RecommendationDecisionEntry] = Field(default_factory=list)
    updated_at: Optional[str] = None
    created_at: str = Field(default_factory=utc_now_iso)
