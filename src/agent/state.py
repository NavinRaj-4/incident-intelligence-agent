from typing import Optional
from typing_extensions import TypedDict


class AgentState(TypedDict, total=False):
    # --- Input ---
    log_file_path: str

    # --- Level 1 Outputs ---
    detection: Optional[dict]
    investigation: Optional[dict]
    final_report: Optional[dict]

    # --- Level 2 Outputs ---
    remediation: Optional[dict]
    risk_impact: Optional[dict]
    validation_rollback: Optional[dict]
    approval_package: Optional[dict]