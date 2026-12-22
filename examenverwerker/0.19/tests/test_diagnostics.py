from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from examenverwerker.diagnostics import record_exam_diagnostic_event


class FakeStore:
    def get_exam(self, exam_id):
        return {
            "metadata": {"level": "vwo", "year": 2025, "period": 2, "private_note": "must not leak"},
            "steps": {"question_analysis": {"status": "pending"}, "answers": {"status": "complete"}},
            "documents": [{"filename": "private.pdf", "text": "must not leak"}],
        }


class DiagnosticTests(unittest.TestCase):
    def test_record_event_writes_safe_log_and_workflow_snapshot(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            tmp_path = Path(temp_dir)
            event = record_exam_diagnostic_event(
                tmp_path, "0123456789abcdef01234567", method="POST",
                route_stage="answers", status_code=409, duration_seconds=0.125,
                app_version="0.21.17", store=FakeStore(),
            )
            exam_root = tmp_path / "exams" / "0123456789abcdef01234567" / "diagnostics"
            events = json.loads((exam_root / "events.json").read_text(encoding="utf-8"))
            snapshot = json.loads((exam_root / "diagnostics.json").read_text(encoding="utf-8"))

            self.assertEqual(events, [event])
            self.assertEqual(event["outcome"], "error")
            self.assertEqual(event["duration_ms"], 125)
            self.assertEqual(snapshot["workflow"], {"question_analysis": "pending", "answers": "complete"})
            payload = json.dumps(snapshot) + json.dumps(events)
            self.assertNotIn("private_note", payload)
            self.assertNotIn("private.pdf", payload)
            self.assertNotIn("must not leak", payload)

    def test_event_log_is_bounded_to_latest_500(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            tmp_path = Path(temp_dir)
            for _ in range(505):
                record_exam_diagnostic_event(
                    tmp_path, "0123456789abcdef01234567", method="POST",
                    route_stage="answers", status_code=200, duration_seconds=0,
                    app_version="0.21.17",
                )
            events = json.loads(
                (tmp_path / "exams" / "0123456789abcdef01234567" / "diagnostics" / "events.json")
                .read_text(encoding="utf-8")
            )
            self.assertEqual(len(events), 500)
            self.assertEqual(events[-1]["outcome"], "success")

    def test_invalid_exam_ids_are_rejected(self):
        for exam_id in ["../outside", "abc", "0123456789abcdef0123456789x"]:
            with tempfile.TemporaryDirectory() as temp_dir:
                with self.assertRaises(ValueError):
                    record_exam_diagnostic_event(
                        Path(temp_dir), exam_id, method="POST", route_stage="answers",
                        status_code=500, duration_seconds=0, app_version="0.21.17",
                    )
