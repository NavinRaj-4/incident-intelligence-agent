from typing import Optional, TypedDict
from src.agent.schemas import (
    DetectionResult,
    InvestigationResult,
    IncidentReport,
)


class AgentState(TypedDict):
    # --- Input (provided by test_agent.py or FastAPI backend) ---
    log_file_path: str       # Path to the CSV/JSON log file in data/

    # --- Filled by Detection Node ---
    detection: Optional[DetectionResult]

    # --- Filled by Investigation Node ---
    investigation: Optional[InvestigationResult]

    # --- Filled by Diagnosis Node (Final Output sent to FastAPI/React) ---
    final_report: Optional[IncidentReport]