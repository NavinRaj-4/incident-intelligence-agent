import os
import re
from typing import List, Optional
import pandas as pd


# --- 1. Security Helper: Mask secrets & sensitive data ---
def mask_secrets(text: str) -> str:
    """
    Replaces sensitive patterns (passwords, API keys, tokens, emails)
    with [REDACTED] before sending log text to the LLM.
    """
    if not isinstance(text, str):
        return str(text)

    # Mask key=value secrets like password=..., api_key=..., token=...
    text = re.sub(
        r"(?i)(password|passwd|pwd|api_key|apikey|token|secret)\s*[:=]\s*['\"]?[^\s,'\");]+['\"]?",
        r"\1=[REDACTED]",
        text,
    )
    # Mask Bearer tokens
    text = re.sub(r"(?i)(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", r"\1[REDACTED]", text)
    # Mask email addresses
    text = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[REDACTED_EMAIL]", text)
    return text


# --- 2. Helper: Parse plain-text .log / .txt lines into structured rows ---
_TIMESTAMP_RE = re.compile(
    r"(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?|\d{2}:\d{2}:\d{2})"
)
_LEVEL_RE = re.compile(r"\b(CRITICAL|FATAL|ERROR|WARNING|WARN|INFO|DEBUG)\b", re.IGNORECASE)
_BRACKET_RE = re.compile(r"\[([A-Za-z0-9_.:/\-]+)\]")
_LEVEL_TOKENS = {"CRITICAL", "FATAL", "ERROR", "WARNING", "WARN", "INFO", "DEBUG"}


def _parse_text_logs(log_file_path: str) -> pd.DataFrame:
    """Parse plain-text .log or .txt files into a normalized DataFrame."""
    try:
        with open(log_file_path, "r", encoding="utf-8") as handle:
            lines = handle.readlines()
    except UnicodeDecodeError:
        with open(log_file_path, "r", encoding="latin-1", errors="replace") as handle:
            lines = handle.readlines()

    rows = []
    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        ts_match = _TIMESTAMP_RE.search(line)
        lvl_match = _LEVEL_RE.search(line)

        service = "unknown"
        for candidate in _BRACKET_RE.findall(line):
            if candidate.upper() not in _LEVEL_TOKENS and not _TIMESTAMP_RE.fullmatch(candidate):
                service = candidate
                break

        rows.append({
            "timestamp": ts_match.group("ts") if ts_match else "N/A",
            "service": service,
            "level": lvl_match.group(1).upper() if lvl_match else "INFO",
            "message": mask_secrets(line),
        })

    return pd.DataFrame(rows, columns=["timestamp", "service", "level", "message"])


# --- 3. Core Read-Only Loader (Supports CSV, JSON, LOG, and TXT) ---
def load_logs(log_file_path: str) -> pd.DataFrame:
    """
    Read-only function that loads a CSV, JSON, LOG, or TXT log file into a Pandas DataFrame
    and applies secret masking to the message column.
    """
    if not os.path.exists(log_file_path):
        raise FileNotFoundError(f"Log file not found: {log_file_path}")

    lower_path = log_file_path.lower()
    if lower_path.endswith(".csv"):
        df = pd.read_csv(log_file_path)
    elif lower_path.endswith(".json"):
        df = pd.read_json(log_file_path)
    elif lower_path.endswith((".log", ".txt")):
        df = _parse_text_logs(log_file_path)
    else:
        raise ValueError("Unsupported log format. Please provide a .csv, .json, .log, or .txt file.")

    # Normalize column names to lowercase so slightly different files still work
    df.columns = [c.strip().lower() for c in df.columns]

    # Mask secrets in the message column if present (plain-text rows are already masked)
    if "message" in df.columns and not lower_path.endswith((".log", ".txt")):
        df["message"] = df["message"].astype(str).apply(mask_secrets)

    # Sort chronologically if a timestamp column exists (skip if all timestamps are N/A)
    if "timestamp" in df.columns and (df["timestamp"] != "N/A").any():
        df = df.sort_values(by="timestamp").reset_index(drop=True)

    return df


# --- 3. Helper: Format DataFrame rows into clean text lines for Gemini ---
def _format_rows(df: pd.DataFrame, max_rows: int = 50) -> List[str]:
    """Converts DataFrame rows into verbatim string lines."""
    lines = []
    for _, row in df.head(max_rows).iterrows():
        ts = row.get("timestamp", "N/A")
        svc = row.get("service", "unknown")
        lvl = row.get("level", "INFO")
        msg = row.get("message", "")
        lines.append(f"[{ts}] [{svc}] [{lvl}] {msg}")
    return lines


# --- 4. Read-Only Tool: High-Level Log Summary ---
def get_log_summary(log_file_path: str) -> dict:
    """
    Returns basic stats about the log file so the Detection agent
    can quickly distinguish normal noise from a real incident.
    """
    df = load_logs(log_file_path)
    level_counts = df["level"].str.upper().value_counts().to_dict() if "level" in df.columns else {}
    services = sorted(df["service"].unique().tolist()) if "service" in df.columns else []

    return {
        "total_logs": len(df),
        "services": services,
        "level_counts": level_counts,
        "start_time": str(df["timestamp"].min()) if "timestamp" in df.columns and len(df) > 0 else "N/A",
        "end_time": str(df["timestamp"].max()) if "timestamp" in df.columns and len(df) > 0 else "N/A",
    }


# --- 5. Read-Only Tool: Error & Warning Logs ---
def get_error_logs(log_file_path: str, max_rows: int = 50) -> List[str]:
    """
    Returns only WARNING, ERROR, and CRITICAL log lines in chronological order.
    """
    df = load_logs(log_file_path)
    if "level" in df.columns:
        mask = df["level"].str.upper().isin(["WARNING", "WARN", "ERROR", "CRITICAL", "FATAL"])
        df = df[mask]
    return _format_rows(df, max_rows=max_rows)


# --- 6. Read-Only Tool: Filter by Service ---
def get_logs_by_service(log_file_path: str, service_name: str, max_rows: int = 50) -> List[str]:
    """
    Returns masked logs belonging to a specific service name.
    """
    df = load_logs(log_file_path)
    if "service" in df.columns:
        df = df[df["service"].str.lower() == service_name.strip().lower()]
    return _format_rows(df, max_rows=max_rows)