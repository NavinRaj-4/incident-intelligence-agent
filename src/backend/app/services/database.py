"""File-backed persistence layer reading and writing directly to ``data/``.

Directory layout (single source of truth — NO hardcoded/seed data):
- ``data/incidents.json``   -> Incident metadata list
- ``data/uploaded_logs/``   -> Uploaded & pasted raw log files
- ``data/reports/``         -> One JSON file per investigation report
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from app.config import settings

logger = logging.getLogger(__name__)


def _sanitize_filename(name: str) -> str:
    """Restrict filenames to safe characters preventing path traversal."""
    base = Path(name or "incident.log").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
    return cleaned or "incident.log"


def _atomic_write_json(path: Path, payload: Any) -> None:
    """Atomically write JSON to disk to prevent partial/corrupted files."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
    tmp_path.replace(path)


class FileDataStore:
    """Async-safe repository backed by ``data/`` directory files."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self.data_dir: Path = settings.data_path
        self.logs_dir: Path = settings.uploaded_logs_path
        self.reports_dir: Path = settings.reports_path
        self.incidents_file: Path = settings.incidents_file_path
        self.ready: bool = False

    async def connect(self) -> None:
        """Ensure required ``data/`` subdirectories and ``incidents.json`` exist."""
        async with self._lock:
            self.data_dir.mkdir(parents=True, exist_ok=True)
            self.logs_dir.mkdir(parents=True, exist_ok=True)
            self.reports_dir.mkdir(parents=True, exist_ok=True)
            if not self.incidents_file.exists():
                _atomic_write_json(self.incidents_file, [])
            self.ready = True
        logger.info("FileDataStore initialized at %s", self.data_dir)

    async def disconnect(self) -> None:
        self.ready = False

    def status(self) -> Dict[str, Any]:
        """Return live storage paths and file counts."""
        report_files = list(self.reports_dir.glob("*.json")) if self.reports_dir.exists() else []
        log_files = [p for p in self.logs_dir.iterdir() if p.is_file()] if self.logs_dir.exists() else []
        return {
            "connected": self.ready,
            "mode": "file-system",
            "status": "ONLINE" if self.ready else "OFFLINE",
            "data_dir": str(self.data_dir),
            "incidents_file": str(self.incidents_file),
            "reports_dir": str(self.reports_dir),
            "uploaded_logs_dir": str(self.logs_dir),
            "report_file_count": len(report_files),
            "log_file_count": len(log_files),
        }

    # -------------------- Internal helpers --------------------

    def _read_incidents_sync(self) -> List[Dict[str, Any]]:
        if not self.incidents_file.exists():
            return []
        try:
            with self.incidents_file.open("r", encoding="utf-8") as handle:
                data = json.load(handle)
                return data if isinstance(data, list) else []
        except Exception as exc:
            logger.error("Failed reading %s: %s", self.incidents_file, exc)
            return []

    def _write_incidents_sync(self, items: List[Dict[str, Any]]) -> None:
        _atomic_write_json(self.incidents_file, items)

    def _read_report_file_sync(self, path: Path) -> Optional[Dict[str, Any]]:
        try:
            with path.open("r", encoding="utf-8") as handle:
                raw = json.load(handle)
            if not isinstance(raw, dict):
                return None
            # Ensure every report file has a stable id and normalized keys even if dropped manually
            raw.setdefault("id", path.stem)
            raw.setdefault("incident_id", raw.get("incident_id") or path.stem)
            raw.setdefault("classification", "Unclassified")
            raw.setdefault("severity", "Info")
            raw.setdefault("root_cause", "")
            raw.setdefault("confidence", 0.0)
            raw.setdefault("evidence", [])
            raw.setdefault("timeline", [])
            raw.setdefault("causal_chain", [])
            raw.setdefault("report_text", raw.get("report") or "")
            raw.setdefault("created_at", datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc).isoformat())
            raw["file_name"] = path.name
            return raw
        except Exception as exc:
            logger.warning("Skipping unreadable report file %s: %s", path.name, exc)
            return None

    # -------------------- Log File Storage --------------------

    async def save_log_file(self, filename: str, content_bytes: bytes) -> Dict[str, Any]:
        """Persist an uploaded log file into ``data/uploaded_logs/``."""
        safe_name = _sanitize_filename(filename)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        stored_name = f"{stamp}_{uuid4().hex[:6]}_{safe_name}"
        target = self.logs_dir / stored_name

        async with self._lock:
            self.logs_dir.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content_bytes)

        try:
            text = content_bytes.decode("utf-8")
        except UnicodeDecodeError:
            text = content_bytes.decode("latin-1", errors="replace")

        lines = text.splitlines()
        return {
            "filename": safe_name,
            "stored_filename": stored_name,
            "stored_path": str(target),
            "size_bytes": len(content_bytes),
            "line_count": len(lines),
            "extension": Path(safe_name).suffix.lower(),
            "content": text,
            "preview": "\n".join(lines[:20]),
        }

    async def read_log_text(self, stored_filename: Optional[str]) -> str:
        """Read stored log file content from ``data/uploaded_logs/`` safely."""
        if not stored_filename:
            return ""
        safe = Path(stored_filename).name
        target = self.logs_dir / safe
        if not target.exists() or not target.is_file():
            return ""
        raw = target.read_bytes()
        try:
            return raw.decode("utf-8")
        except UnicodeDecodeError:
            return raw.decode("latin-1", errors="replace")

    async def list_log_files(self) -> List[Dict[str, Any]]:
        """List all log files present in ``data/uploaded_logs/``."""
        if not self.logs_dir.exists():
            return []
        files = []
        for path in sorted(self.logs_dir.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if path.is_file():
                stat = path.stat()
                files.append({
                    "filename": path.name,
                    "size_bytes": stat.st_size,
                    "modified_at": datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
                })
        return files

    # -------------------- Incident CRUD (data/incidents.json) --------------------

    async def create_incident(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Persist a new incident entry in ``data/incidents.json`` and save raw logs to disk."""
        incident_id = f"inc-{uuid4().hex[:10]}"
        now = datetime.now(timezone.utc).isoformat()
        year = datetime.now(timezone.utc).year

        log_text = data.get("uploaded_log", "") or ""
        stored_log_filename = data.get("stored_log_filename")
        original_filename = data.get("log_filename")

        # Always store log text in data/uploaded_logs/ if provided directly as raw text
        if log_text and not stored_log_filename:
            save_name = original_filename or f"{incident_id}.log"
            saved = await self.save_log_file(save_name, log_text.encode("utf-8"))
            stored_log_filename = saved["stored_filename"]
            original_filename = saved["filename"]
        elif stored_log_filename and not log_text:
            log_text = await self.read_log_text(stored_log_filename)

        async with self._lock:
            items = self._read_incidents_sync()
            next_num = len(items) + 1
            existing_codes = {item.get("incident_code") for item in items}
            while f"INC-{year}-{next_num:04d}" in existing_codes:
                next_num += 1
            code = f"INC-{year}-{next_num:04d}"

            line_count = len(log_text.splitlines()) if log_text else 0
            timeline = [
                {
                    "time": now,
                    "event": f"Incident created for {data['service']} ({data.get('environment', 'Production')}).",
                    "actor": "USER",
                    "level": "INFO",
                }
            ]
            if stored_log_filename:
                timeline.append(
                    {
                        "time": now,
                        "event": f"Log saved to data/uploaded_logs/{stored_log_filename} ({line_count} lines).",
                        "actor": "STORAGE",
                        "level": "INFO",
                    }
                )

            doc: Dict[str, Any] = {
                "id": incident_id,
                "incident_code": code,
                "title": data["title"],
                "service": data["service"],
                "environment": data.get("environment", "Production"),
                "priority": data.get("priority", "High"),
                "description": data.get("description", ""),
                "log_filename": original_filename,
                "stored_log_filename": stored_log_filename,
                "log_line_count": line_count,
                "uploaded_log": log_text,
                "status": "Pending",
                "report_id": None,
                "timeline": timeline,
                "created_at": now,
                "updated_at": now,
            }
            items.insert(0, doc)
            self._write_incidents_sync(items)
            return doc

    async def list_incidents(
        self,
        status: Optional[str] = None,
        service: Optional[str] = None,
        priority: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Return all incidents from ``data/incidents.json``, newest first."""
        items = self._read_incidents_sync()
        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)

        if status and status.lower() != "all":
            items = [i for i in items if i.get("status", "").lower() == status.lower()]
        if service and service.lower() != "all":
            items = [i for i in items if i.get("service", "").lower() == service.lower()]
        if priority and priority.lower() != "all":
            items = [i for i in items if i.get("priority", "").lower() == priority.lower()]
        if search:
            q = search.lower().strip()
            items = [
                i
                for i in items
                if q in i.get("title", "").lower()
                or q in i.get("service", "").lower()
                or q in i.get("incident_code", "").lower()
                or q in i.get("description", "").lower()
            ]
        return items

    async def get_incident(self, incident_id: str) -> Optional[Dict[str, Any]]:
        """Find an incident by ``id`` or ``incident_code`` and hydrate latest log from disk."""
        items = self._read_incidents_sync()
        found = next(
            (i for i in items if i.get("id") == incident_id or i.get("incident_code") == incident_id),
            None,
        )
        if not found:
            return None
        doc = dict(found)
        if doc.get("stored_log_filename") and not doc.get("uploaded_log"):
            doc["uploaded_log"] = await self.read_log_text(doc["stored_log_filename"])
        return doc

    async def update_incident(
        self,
        incident_id: str,
        updates: Dict[str, Any],
        timeline_event: Optional[Dict[str, str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Update an incident in ``data/incidents.json``."""
        now = datetime.now(timezone.utc).isoformat()
        async with self._lock:
            items = self._read_incidents_sync()
            for idx, item in enumerate(items):
                if item.get("id") == incident_id or item.get("incident_code") == incident_id:
                    updated = dict(item)
                    updated.update(updates)
                    updated["updated_at"] = now
                    if timeline_event:
                        timeline = list(updated.get("timeline", []))
                        timeline.append(timeline_event)
                        updated["timeline"] = timeline
                    items[idx] = updated
                    self._write_incidents_sync(items)
                    return updated
        return None

    async def delete_incident(self, incident_id: str) -> bool:
        """Remove an incident record from ``data/incidents.json`` (and its stored log if present)."""
        async with self._lock:
            items = self._read_incidents_sync()
            target = next(
                (i for i in items if i.get("id") == incident_id or i.get("incident_code") == incident_id),
                None,
            )
            if not target:
                return False
            remaining = [i for i in items if i.get("id") != target.get("id")]
            self._write_incidents_sync(remaining)

        stored_log = target.get("stored_log_filename")
        if stored_log:
            log_path = self.logs_dir / Path(stored_log).name
            if log_path.exists() and log_path.is_file():
                try:
                    log_path.unlink()
                except Exception as exc:
                    logger.warning("Could not delete log file %s: %s", log_path, exc)
        return True

    # -------------------- Report CRUD (data/reports/*.json) --------------------

    async def create_report(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Save an investigation report as ``data/reports/<report_id>.json``."""
        report_id = f"rep-{uuid4().hex[:10]}"
        now = datetime.now(timezone.utc).isoformat()
        doc: Dict[str, Any] = {
            "id": report_id,
            "incident_id": data["incident_id"],
            "incident_code": data.get("incident_code"),
            "incident_title": data.get("incident_title"),
            "service": data.get("service"),
            "environment": data.get("environment"),
            "status": data.get("status", "Investigated"),
            "classification": data["classification"],
            "severity": data["severity"],
            "root_cause": data["root_cause"],
            "confidence": float(data["confidence"]),
            "evidence": data.get("evidence", []),
            "timeline": data.get("timeline", []),
            "causal_chain": data.get("causal_chain", []),
            "dependency_graph": data.get("dependency_graph"),
            "report_text": data.get("report_text", ""),
            "recommendations": data.get("recommendations", []),
            "ai_source": data.get("ai_source", "placeholder"),
            "ai_endpoint": data.get("ai_endpoint"),
            "file_name": f"{report_id}.json",
            "created_at": now,
        }
        report_file = self.reports_dir / f"{report_id}.json"
        async with self._lock:
            _atomic_write_json(report_file, doc)
        return doc

    async def list_reports(
        self,
        severity: Optional[str] = None,
        service: Optional[str] = None,
        status: Optional[str] = None,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        search: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Read every ``.json`` report directly from ``data/reports/``."""
        if not self.reports_dir.exists():
            return []

        items: List[Dict[str, Any]] = []
        for path in self.reports_dir.glob("*.json"):
            parsed = self._read_report_file_sync(path)
            if parsed:
                items.append(parsed)

        items.sort(key=lambda x: x.get("created_at", ""), reverse=True)

        if severity and severity.lower() != "all":
            items = [r for r in items if (r.get("severity") or "").lower() == severity.lower()]
        if service and service.lower() != "all":
            items = [r for r in items if (r.get("service") or "").lower() == service.lower()]
        if status and status.lower() != "all":
            items = [r for r in items if (r.get("status") or "").lower() == status.lower()]
        if date_from:
            items = [r for r in items if (r.get("created_at") or "")[:10] >= date_from]
        if date_to:
            items = [r for r in items if (r.get("created_at") or "")[:10] <= date_to]
        if search:
            q = search.lower().strip()
            items = [
                r
                for r in items
                if q in (r.get("classification") or "").lower()
                or q in (r.get("root_cause") or "").lower()
                or q in (r.get("incident_title") or "").lower()
                or q in (r.get("incident_code") or "").lower()
                or q in (r.get("service") or "").lower()
                or q in (r.get("file_name") or "").lower()
            ]
        return items

    async def get_report(self, identifier: str) -> Optional[Dict[str, Any]]:
        """Fetch a report by ``id``, filename stem, or linked ``incident_id``."""
        reports = await self.list_reports()
        match = next(
            (r for r in reports if r.get("id") == identifier or r.get("file_name") == identifier),
            None,
        )
        if match:
            return match
        by_incident = [r for r in reports if r.get("incident_id") == identifier]
        return by_incident[0] if by_incident else None

    async def delete_report(self, report_id: str) -> bool:
        """Delete a report JSON file from ``data/reports/``."""
        existing = await self.get_report(report_id)
        if not existing:
            return False
        file_name = existing.get("file_name") or f"{existing['id']}.json"
        target = self.reports_dir / Path(file_name).name
        async with self._lock:
            if target.exists() and target.is_file():
                target.unlink()
                return True
        return False


# Singleton file-backed data store
db_manager = FileDataStore()
