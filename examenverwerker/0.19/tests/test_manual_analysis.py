"""Tests voor het handmatig te starten, privacybewuste analysepakket."""
from __future__ import annotations

import json
import unittest

from examenverwerker.learning_diagnostics import build_manual_analysis_package


class ManualAnalysisPackageTests(unittest.TestCase):
    def test_package_contains_review_patterns_but_no_local_or_exam_content(self):
        records = [
            {
                "exam_id": "local-exam-id-must-not-leak",
                "stage": "opgaven_starts",
                "source_hash": "source-hash-a",
                "created_at": "2026-12-02T10:00:00Z",
                "automatic": {
                    "examples": [{
                        "start_offset": 12,
                        "layout_features": {"left_aligned": True, "has_border": False},
                    }],
                },
                "accepted": {
                    "examples": [{
                        "start_offset": 18,
                        "accepted": True,
                        "features": {
                            "form": "question",
                            "x_band": "left",
                            "y_zone": "upper",
                            "font_band": "normal",
                            "duplicate": False,
                        },
                        "layout_features": {
                            "vertical_zone": "upper",
                            "page_shape": "portrait",
                            "top_whitespace_band": "broad",
                        },
                        "question_text": "Vraagtekst die niet mag worden geëxporteerd",
                        "answer_text": "Antwoordtekst die niet mag worden geëxporteerd",
                    }],
                },
                "summary": {"reviewed_by_user": True},
            },
            {
                "exam_id": "another-local-exam-id",
                "stage": "opgaven_starts",
                "source_hash": "source-hash-b",
                "created_at": "2026-12-02T10:01:00Z",
                "automatic": {"examples": [{"start_offset": 10}]},
                "accepted": {"examples": [{"start_offset": 15}]},
                "summary": {"reviewed_by_user": True},
            },
        ]

        package = build_manual_analysis_package(
            records,
            app_version="0.19.16",
            generated_at="2026-12-02T12:00:00Z",
        )
        rendered = json.dumps(package, ensure_ascii=False)

        self.assertEqual(package["reviewed_feedback_record_count"], 2)
        self.assertEqual(package["app_version"], "0.19.16")
        self.assertEqual(package["independent_evidence"]["stages"]["opgaven_starts"]["independent_exams"], 2)
        self.assertTrue(package["policy"]["local_exam_ids_excluded"])
        self.assertTrue(package["policy"]["question_and_answer_text_excluded"])
        self.assertFalse(package["policy"]["automatic_code_changes"])
        self.assertFalse(package["policy"]["automatic_detector_changes"])
        self.assertNotIn("local-exam-id-must-not-leak", rendered)
        self.assertNotIn("another-local-exam-id", rendered)
        self.assertNotIn("Vraagtekst die niet mag worden geëxporteerd", rendered)
        self.assertNotIn("Antwoordtekst die niet mag worden geëxporteerd", rendered)


if __name__ == "__main__":
    unittest.main()
