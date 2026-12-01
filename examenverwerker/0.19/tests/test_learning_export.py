"""Tests voor de reproduceerbare, pseudonieme leerdata-export."""
import unittest

from examenverwerker.learning_diagnostics import build_learning_export


class LearningExportTests(unittest.TestCase):
    def test_export_groups_records_by_stable_pseudonymous_exam_key(self):
        records = [
            {
                "exam_id": "local-exam-a",
                "stage": "question_starts:opgaven",
                "source_hash": "pdf-hash-a",
                "automatic": {"candidate_count": 2},
                "accepted": {"examples": [{"accepted": True, "features": {"form": "manual"}}]},
                "summary": {"reviewed_by_user": True},
            },
            {
                "exam_id": "local-exam-a",
                "stage": "fragment_boundaries:opgaven",
                "source_hash": "pdf-hash-b",
                "automatic": {},
                "accepted": {"examples": [{"start_offset": -2, "end_offset": 3}]},
                "summary": {},
            },
            {
                "exam_id": "local-exam-b",
                "stage": "question_starts:opgaven",
                "source_hash": "pdf-hash-c",
                "automatic": {},
                "accepted": {"examples": []},
                "summary": {},
            },
        ]

        first = build_learning_export(records)
        second = build_learning_export(records)

        self.assertEqual(first, second)
        self.assertEqual(first["schema_version"], "1.1")
        self.assertEqual(first["exam_count"], 2)
        self.assertEqual(first["records"][0]["exam_key"], first["records"][1]["exam_key"])
        self.assertNotEqual(first["records"][0]["exam_key"], first["records"][2]["exam_key"])
        self.assertEqual(first["records"][0]["source_sha256"], "pdf-hash-a")
        self.assertNotIn("exam_id", first["records"][0])
        self.assertIn("record_key", first["records"][0])
        self.assertTrue(first["policy"]["source_pdfs_excluded"])
