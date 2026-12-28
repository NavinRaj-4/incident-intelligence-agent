import json
import os
import re
from typing import List
import pandas as pd


# Common header aliases mapped to the standard columns expected by our tools
COLUMN_ALIASES = {
    "timestamp": ["time", "ts", "datetime", "date", "created_at", "@timestamp", "event_time"],
    "service": ["app", "application", "component", "source", "source_service", "module", "logger", "service_name"],
    "level": ["severity", "lvl", "log_level", "loglevel", "priority", "status_level"],
    "message": ["msg", "log", "text", "body", "detail", "details", "description", "error", "error_message"],
}

# Regex helpers for plain-text .log / .txt parsing
_TIMESTAMP_RE = re.compile(
    r"(?P<ts>\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?|\d{2}:\d{2}:\d{2})"
)
_LEVEL_RE = re.compile(r"\b(CRITICAL|FATAL|ERROR|WARNING|WARN|INFO|DEBUG)\b", re.IGNORECASE)
_BRACKET_RE = re.compile(r"\[([A-Za-z0-9_.:/\-]+)\]")
_LEVEL_TOKENS = {"CRITICAL", "FATAL", "ERROR", "WARNING", "WARN", "INFO", "DEBUG"}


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


# --- Helpers for Nested JSON, Column Alias Mapping & Plain-Text Logs ---
def _extract_json_records(data) -> list:
    """Finds the list of log entries inside a JSON list or nested JSON object."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        # Check common wrapper keys first
        for key in ("logs", "records", "events", "entries", "data", "items", "results"):
            if key in data:
                found = _extract_json_records(data[key])
                if found:
                    return found
        # Otherwise, pick the first list of dicts found anywhere inside
        for value in data.values():
            if isinstance(value, list) and value and isinstance(value[0], dict):
                return value
        # Last resort: treat the single dict as a 1-row log entry
        return [data]
    return []


def _normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Lowercases headers and maps common log column aliases to standard names."""
    df.columns = [str(c).strip().lower() for c in df.columns]
    rename_map = {}
    existing = set(df.columns)

    for standard_name, aliases in COLUMN_ALIASES.items():
        if standard_name in existing:
            continue
        for alias in aliases:
            if alias in existing:
                rename_map[alias] = standard_name
                existing.add(standard_name)
                break

    if rename_map:
        df = df.rename(columns=rename_map)

    return df


def _parse_text_logs(log_file_path: str) -> pd.DataFrame:
    """Parse plain-text .log, .txt, or unstructured log files into a normalized DataFrame."""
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


# --- 2. Core Read-Only Loader (Supports messy CSV, JSON/nested JSON, JSONL, and plain text logs) ---
def load_logs(log_file_path: str) -> pd.DataFrame:
    """
    Read-only function that loads CSV, JSON (including nested lists), JSONL,
    or plain-text (.log/.txt) files into a normalized Pandas DataFrame and masks secrets.
    """
    if not os.path.exists(log_file_path):
        raise FileNotFoundError(f"Log file not found: {log_file_path}")

    ext = os.path.splitext(log_file_path)[1].lower()
    is_plain_text = ext not in {".csv", ".json", ".jsonl", ".ndjson"}

    if ext == ".csv":
        try:
            df = pd.read_csv(log_file_path)
        except pd.errors.ParserError:
            # Fallback: split each line only on the first N-1 commas
            # so any extra commas remain inside the last column (message)
            rows = []
            with open(log_file_path, "r", encoding="utf-8", errors="replace") as f:
                lines = [line.strip() for line in f if line.strip()]
            if not lines:
                raise ValueError("CSV file is empty.")
            header = [h.strip().lower() for h in lines[0].split(",")]
            num_splits = max(len(header) - 1, 1)
            for line in lines[1:]:
                parts = line.split(",", num_splits)
                if len(parts) == len(header):
                    rows.append(parts)
            df = pd.DataFrame(rows, columns=header)

    elif ext == ".json":
        with open(log_file_path, "r", encoding="utf-8", errors="replace") as f:
            raw_data = json.load(f)
        records = _extract_json_records(raw_data)
        df = pd.DataFrame(records)

    elif ext in {".jsonl", ".ndjson"}:
        df = pd.read_json(log_file_path, lines=True)

    else:
        # Fallback for .log, .txt, or any other plain-text log file
        df = _parse_text_logs(log_file_path)

    # Normalize column names and map common aliases
    df = _normalize_columns(df)

    # Ensure message column exists even if a file had unusual headers
    if "message" not in df.columns and len(df.columns) > 0:
        df["message"] = df.astype(str).agg(" | ".join, axis=1)

    # Mask secrets in the message column (plain-text rows are already masked)
    if "message" in df.columns and not is_plain_text:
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
    services = sorted(df["service"].astype(str).unique().tolist()) if "service" in df.columns else []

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
        df = df[df["service"].astype(str).str.lower() == service_name.strip().lower()]
    return _format_rows(df, max_rows=max_rows)
