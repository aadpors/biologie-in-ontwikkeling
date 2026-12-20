from __future__ import annotations

import json
from pathlib import Path

import pytest

from examenverwerker.diagnostics import record_exam_diagnostic_event


class FakeStore:
    def get_exam(self, exam_id):
        return {
            "metadata": {"level": "vwo", "year": 2025, "period": 2, "private_note": "must not leak"},
            "steps": {"question_analysis": {"status": "pending"}, "answers": {"status": "complete"}},
            "documents": [{"filename": "private.pdf", "text": "must not leak"}],
        }


def test_record_event_writes_safe_log_and_workflow_snapshot(tmp_path: Path):
    event = record_exam_diagnostic_event(
        tmp_path, "0123456789abcdef01234567", method="POST",
        route_stage="answers", status_code=409, duration_seconds=0.125,
        app_version="0.21.17", store=FakeStore(),
    )
    exam_root = tmp_path / "exams" / "0123456789abcdef01234567" / "diagnostics"
    events = json.loads((exam_root / "events.json").read_text(encoding="utf-8"))
    snapshot = json.loads((exam_root / "diagnostics.json").read_text(encoding="utf-8"))

    assert events == [event]
    assert event["outcome"] == "error"
    assert event["duration_ms"] == 125
    assert snapshot["workflow"] == {"question_analysis": "pending", "answers": "complete"}
    payload = json.dumps(snapshot) + json.dumps(events)
    assert "private_note" not in payload
    assert "private.pdf" not in payload
    assert "must not leak" not in payload


def test_event_log_is_bounded_to_latest_500(tmp_path: Path):
    for index in range(505):
        record_exam_diagnostic_event(
            tmp_path, "0123456789abcdef01234567", method="POST",
            route_stage="answers", status_code=200, duration_seconds=0,
            app_version="0.21.17",
        )
    events = json.loads(
        (tmp_path / "exams" / "0123456789abcdef01234567" / "diagnostics" / "events.json")
        .read_text(encoding="utf-8")
    )
    assert len(events) == 500
    assert events[-1]["outcome"] == "success"


@pytest.mark.parametrize("exam_id", ["../outside", "abc", "0123456789abcdef0123456789x"])
def test_invalid_exam_id_is_rejected(tmp_path: Path, exam_id: str):
    with pytest.raises(ValueError):
        record_exam_diagnostic_event(
            tmp_path, exam_id, method="POST", route_stage="answers",
            status_code=500, duration_seconds=0, app_version="0.21.17",
        )
