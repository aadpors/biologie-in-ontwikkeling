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


    def test_complete_dataset_includes_reviewed_steps_and_keeps_unreviewed_exams_as_holdout(self):
        from examenverwerker.learning_diagnostics import build_exam_learning_dataset
        import json

        exams = [
            {
                "id": "local-reviewed-exam",
                "title": "Biologie vwo 2025 tijdvak 1",
                "metadata": {
                    "subject": "biologie", "level": "vwo", "year": 2025, "period": 1,
                    "document_types": {"vw-25-1-o.pdf": "opgaven"},
                },
                "documents": [{
                    "filename": "vw-25-1-o.pdf",
                    "relative_path": "exams/local/source.pdf",
                    "sha256": "source-hash-1",
                    "page_count": 24,
                    "metadata": {},
                }],
                "steps": {
                    "metadata": {"status": "complete", "evidence": {"confirmed": True}},
                    "opgaven_starts": {
                        "status": "complete",
                        "evidence": {
                            "candidates": [{"question_number": 1, "accepted": True}],
                            "exam_id": "local-reviewed-exam",
                            "relative_path": "C:/private/exam.pdf",
                        },
                    },
                    "antwoorden": {
                        "status": "pending",
                        "evidence": {"draft_answer": "niet definitief"},
                    },
                },
            },
            {
                "id": "local-unreviewed-exam",
                "title": "Biologie havo 2026 tijdvak 1",
                "metadata": {"niveau": "havo", "jaar": 2026},
                "documents": [],
                "steps": {},
            },
        ]
        feedback = [
            {
                "feedback_id": 10, "created_at": "2026-11-30 10:00:00",
                "exam_id": "local-reviewed-exam",
                "stage": "question_starts:opgaven",
                "source_hash": "source-hash-1",
                "automatic": {"candidate_count": 2},
                "accepted": {"examples": [{"accepted": True}]},
                "summary": {"reviewed_by_user": True},
            },
            {
                "feedback_id": 11, "created_at": "2026-11-30 10:05:00",
                "exam_id": "local-reviewed-exam",
                "stage": "question_starts:opgaven",
                "source_hash": "source-hash-1",
                "automatic": {"candidate_count": 2},
                "accepted": {"examples": [{"accepted": False}]},
                "summary": {"reviewed_by_user": True},
            },
        ]

        result = build_exam_learning_dataset(exams, feedback)
        reviewed = next(item for item in result["exams"] if item["title"].startswith("Biologie vwo"))
        holdout = next(item for item in result["exams"] if item["title"].startswith("Biologie havo"))

        self.assertEqual(result["schema_version"], "2.1")
        self.assertEqual(result["exam_count"], 2)
        self.assertEqual(result["reviewed_exam_count"], 1)
        self.assertEqual(result["holdout_candidate_count"], 1)
        self.assertTrue(reviewed["training_eligible"])
        self.assertFalse(reviewed["holdout_candidate"])
        self.assertEqual(reviewed["reviewed_steps"], ["opgaven_starts"])
        self.assertEqual(reviewed["documents"][0]["filename"], "vw-25-1-o.pdf")
        self.assertEqual(reviewed["documents"][0]["source_sha256"], "source-hash-1")
        self.assertEqual(reviewed["documents"][0]["metadata"]["document_type"], "opgaven")
        self.assertEqual(reviewed["documents"][0]["metadata"]["level"], "vwo")
        self.assertEqual(reviewed["documents"][0]["metadata"]["year"], 2025)
        self.assertEqual(reviewed["documents"][0]["metadata"]["period"], 1)
        self.assertEqual(reviewed["steps"]["opgaven_starts"]["evidence"]["candidates"][0]["question_number"], 1)
        self.assertNotIn("evidence", reviewed["steps"]["antwoorden"])
        self.assertTrue(holdout["holdout_candidate"])
        self.assertFalse(holdout["training_eligible"])
        self.assertEqual(result["feedback_record_count"], 2)
        self.assertEqual(result["feedback_records"][0]["exam_key"], reviewed["exam_key"])
        self.assertEqual([item["revision"] for item in result["feedback_records"]], [1, 2])
        self.assertEqual(
            [item["reviewed_at"] for item in result["feedback_records"]],
            ["2026-11-30 10:00:00", "2026-11-30 10:05:00"],
        )

        # Lokale database-ID's en absolute/relatieve opslagpaden mogen nergens
        # in de overdraagbare dataset terechtkomen.
        serialised = json.dumps(result, ensure_ascii=False)
        self.assertNotIn("local-reviewed-exam", serialised)
        self.assertNotIn("local-unreviewed-exam", serialised)
        self.assertNotIn("C:/private", serialised)
        self.assertNotIn("exams/local/source.pdf", serialised)
        self.assertIn("vw-25-1-o.pdf", serialised)

    def test_old_question_analysis_feedback_exports_only_option_change_flags(self):
        from examenverwerker.learning_diagnostics import build_exam_learning_dataset
        import json

        exams = [{
            "id": "local-exam-private-options",
            "title": "Biologie vwo 2026 tijdvak 1",
            "created_at": "2026-11-30T10:00:00",
            "metadata": {"subject": "biologie", "level": "vwo", "year": 2026, "period": 1},
            "documents": [],
            "steps": {},
        }]
        feedback = [{
            "exam_id": "local-exam-private-options",
            "stage": "question_analysis:opgaven",
            "source_hash": "source-hash",
            "automatic": {"questions": {
                "4": {"question_type": "meerkeuze", "max_points": 1,
                      "options": [{"letter": "A", "text": "PRIVATE AUTOMATIC OPTION TEXT"}]},
            }},
            "accepted": {"questions": {
                "4": {"question_type": "meerkeuze", "max_points": 1,
                      "options": [{"letter": "A", "text": "PRIVATE TEACHER OPTION TEXT"}],
                      "reviewed": True},
            }},
            "summary": {"option_corrections": 1},
        }]

        result = build_exam_learning_dataset(exams, feedback)
        exported = result["feedback_records"][0]
        accepted = exported["accepted"]["questions"]["4"]
        automatic = exported["automatic"]["questions"]["4"]
        serialised = json.dumps(result, ensure_ascii=False)

        self.assertTrue(accepted["option_text_changed"])
        self.assertTrue(accepted["options"][0]["has_text"])
        self.assertTrue(automatic["options"][0]["has_text"])
        self.assertNotIn("PRIVATE AUTOMATIC OPTION TEXT", serialised)
        self.assertNotIn("PRIVATE TEACHER OPTION TEXT", serialised)
        self.assertNotIn('"text"', serialised)

    def test_confirmed_document_type_overrides_stale_filename_suggestion(self):
        from examenverwerker.learning_diagnostics import build_exam_learning_dataset

        exam = {
            "id": "local-exam-with-supplement",
            "title": "Biologie vwo 2024 tijdvak 1",
            "metadata": {
                "subject": "biologie",
                "level": "vwo",
                "year": 2024,
                "period": 1,
                "document_types": {
                    "vw-1018-a-24-1-c-a.pdf": "aanvulling_correctievoorschrift",
                },
            },
            "documents": [{
                "filename": "vw-1018-a-24-1-c-a.pdf",
                "sha256": "supplement-source-hash",
                "page_count": 1,
                # Dit is de oorspronkelijke, onjuiste automatische suggestie.
                "metadata": {"document_type": "correctievoorschrift"},
            }],
            "steps": {},
        }

        result = build_exam_learning_dataset([exam], [])
        document = result["exams"][0]["documents"][0]

        # De docentbevestiging moet de geëxporteerde documentclassificatie bepalen.
        self.assertEqual(
            document["metadata"]["document_type"],
            "aanvulling_correctievoorschrift",
        )
        # De oorspronkelijke suggestie blijft beschikbaar voor diagnostiek.
        self.assertEqual(
            document["metadata"]["suggested_document_type"],
            "correctievoorschrift",
        )
