"""Privacybewuste, per-examen diagnostiek voor review- en API-problemen.

De bestanden worden in de examenmap opgeslagen en vallen daarmee onder de
bestaande incrementele GitHub-synchronisatie. Geen PDF-inhoud, antwoorden,
tokens, request-body's of absolute lokale paden worden vastgelegd.
"""
from __future__ import annotations

import json
import re
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

MAX_EVENTS = 500


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n",
            prefix=f".{path.name}.", suffix=".tmp",
            dir=path.parent, delete=False,
        ) as stream:
            temporary = Path(stream.name)
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and temporary.exists():
            temporary.unlink(missing_ok=True)


def record_exam_diagnostic_event(
    data_root: Path,
    exam_id: str,
    *,
    method: str,
    route_stage: str,
    status_code: int,
    duration_seconds: float,
    app_version: str,
    store: Any = None,
) -> dict[str, Any]:
    """Append a bounded event and atomically refresh a sanitized exam snapshot."""
    if not re.fullmatch(r"[a-fA-F0-9]{12,32}", str(exam_id)):
        raise ValueError("Ongeldig examen-ID voor diagnostiek.")
    if method not in {"POST", "PUT", "PATCH", "DELETE"}:
        raise ValueError("Alleen muterende verzoeken worden gelogd.")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", str(route_stage)):
        route_stage = "other"

    exam_root = (Path(data_root).resolve() / "exams" / str(exam_id)).resolve()
    exams_root = (Path(data_root).resolve() / "exams").resolve()
    if exams_root not in exam_root.parents:
        raise ValueError("Diagnostiekpad valt buiten de examenmap.")

    event = {
        "timestamp_utc": _utc_now(),
        "app_version": str(app_version)[:32],
        "method": method,
        "stage": route_stage,
        "http_status": int(status_code),
        "duration_ms": max(0, round(float(duration_seconds) * 1000)),
        "outcome": "success" if int(status_code) < 400 else "error",
    }
    diagnostics_dir = exam_root / "diagnostics"
    events_path = diagnostics_dir / "events.json"
    try:
        events = json.loads(events_path.read_text(encoding="utf-8"))
        if not isinstance(events, list):
            events = []
    except (OSError, UnicodeDecodeError, ValueError, TypeError):
        events = []
    events.append(event)
    events = events[-MAX_EVENTS:]
    _atomic_json(events_path, events)

    snapshot: dict[str, Any] = {
        "schema_version": 1,
        "exam_id": str(exam_id),
        "app_version": str(app_version)[:32],
        "updated_at_utc": event["timestamp_utc"],
        "event_count_retained": len(events),
        "latest_event": event,
        "error_count_retained": sum(item.get("outcome") == "error" for item in events),
    }
    if store is not None:
        try:
            exam = store.get_exam(str(exam_id))
            if isinstance(exam, dict):
                metadata = exam.get("metadata") or {}
                snapshot["exam"] = {
                    "level": metadata.get("level"),
                    "year": metadata.get("year"),
                    "period": metadata.get("period"),
                }
                snapshot["workflow"] = {
                    str(key): str((value or {}).get("status", "unknown"))
                    for key, value in (exam.get("steps") or {}).items()
                    if isinstance(value, dict)
                }
        except Exception:
            snapshot["workflow_snapshot_error"] = "workflow status unavailable"
    _atomic_json(diagnostics_dir / "diagnostics.json", snapshot)
    return event
