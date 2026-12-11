"""Tests voor het handmatig te starten, privacybewuste analysepakket."""
from __future__ import annotations

import json
import unittest

from examenverwerker.learning_diagnostics import (
    _content_free_feedback_parts,
    build_manual_analysis_package,
    question_analysis_changed_paths,
    summarize_workflow_decisions,
)


class ManualAnalysisPackageTests(unittest.TestCase):
    def test_workflow_decisions_are_aggregated_without_exporting_text_or_ids(self):
        dataset = {
            "exams": [{
                "exam_key": "pseudonymous-exam-key",
                "title": "local exam title",
                "steps": {
                    "opgaven_analyse": {
                        "status": "complete",
                        "evidence": {
                            "automatic_questions": [{
                                "question_number": 1,
                                "question_type": "open",
                                "closed_answer_form": None,
                                "max_points": 2,
                                "options": [],
                            }],
                            "questions": [{
                                "question_number": 1,
                                "question_type": "meerkeuze",
                                "closed_answer_form": "private form label",
                                "max_points": 3,
                                "options": ["Question option text"],
                                "question_text": "Question text must not appear",
                            }],
                        },
                    },
                    "opgaven_starts": {
                        "status": "complete",
                        "evidence": {
                            "candidates": [
                                {"accepted": True, "text": "Question start text"},
                                {"accepted": False, "text": "Rejected question text"},
                            ],
                        },
                    },
                    "opgaven_fragments": {
                        "status": "complete",
                        "evidence": {
                            "boundary_overrides": [{"top": 10, "bottom": 20}],
                            "stitched_selections": [{"id": "local-row-id"}],
                        },
                    },
                    "antwoorden": {
                        "status": "complete",
                        "evidence": {
                            "questions": [{
                                "question_number": 1,
                                "answer_text": "Answer text must not appear",
                                "points_match": False,
                            }],
                        },
                    },
                    "relaties": {
                        "status": "complete",
                        "evidence": {
                            "score_mismatches": [{"question_number": 1}],
                            "unverified_scores": [],
                            "missing_cv": [2],
                            "extra_cv": [],
                        },
                    },
                    "snippets": {
                        "status": "complete",
                        "evidence": {
                            "contexts": [
                                {"reviewed": True, "title": "Private context title"},
                                {"reviewed": False, "title": "Another private title"},
                            ],
                            "confirmed_no_contexts": False,
                        },
                    },
                },
            }],
        }

        summary = summarize_workflow_decisions(dataset)
        rendered = json.dumps(summary, ensure_ascii=False)

        self.assertEqual(
            summary["question_analysis"]["field_change_counts"],
            {"question_type": 1, "max_points": 1, "options": 1, "closed_answer_form": 1},
        )
        self.assertEqual(summary["question_start_review"]["opgaven"]["accepted_count"], 1)
        self.assertEqual(summary["question_start_review"]["opgaven"]["rejected_count"], 1)
        self.assertEqual(summary["fragment_review"]["opgaven"]["boundary_override_count"], 1)
        self.assertEqual(summary["answer_review"]["points_mismatch_count"], 1)
        self.assertEqual(summary["relationship_review"]["score_mismatch_count"], 1)
        self.assertEqual(summary["context_review"]["unreviewed_context_count"], 1)
        self.assertNotIn("pseudonymous-exam-key", rendered)
        self.assertNotIn("Question text must not appear", rendered)
        self.assertNotIn("Answer text must not appear", rendered)
        self.assertNotIn("Question option text", rendered)
        self.assertNotIn("private form label", rendered)
        self.assertNotIn("Private context title", rendered)
        self.assertNotIn("local-row-id", rendered)

    def test_changed_paths_ignore_empty_option_type_metadata_but_keep_real_edits(self):
        automatic = {
            "questions": {
                "1": {
                    "question_type": "meerkeuze",
                    "max_points": 1,
                    "options": [{"letter": "A", "has_text": False, "has_image": False}],
                },
            },
        }
        accepted = {
            "questions": {
                "1": {
                    "question_type": "meerkeuze",
                    "max_points": 1,
                    "options": [{
                        "letter": "A",
                        "has_text": False,
                        "has_image": False,
                        "option_type": "tekst",
                    }],
                    "option_text_changed": False,
                },
            },
        }
        self.assertEqual(question_analysis_changed_paths(automatic, accepted), [])

        accepted["questions"]["1"]["option_text_changed"] = True
        self.assertEqual(
            question_analysis_changed_paths(automatic, accepted),
            ["questions.*.options"],
        )

    def test_old_empty_option_type_metadata_is_normalised_before_feedback_export(self):
        automatic = {
            "questions": {
                "1": {
                    "question_type": "meerkeuze",
                    "max_points": 1,
                    "options": [{"letter": "A", "has_text": False, "has_image": False}],
                },
            },
        }
        accepted = {
            "questions": {
                "1": {
                    "question_type": "meerkeuze",
                    "max_points": 1,
                    "options": [{
                        "letter": "A",
                        "has_text": False,
                        "has_image": False,
                        "option_type": "tekst",
                    }],
                    "option_text_changed": False,
                },
            },
        }
        safe_automatic, safe_accepted, summary = _content_free_feedback_parts(
            "question_analysis:opgaven",
            automatic,
            accepted,
            {},
        )
        self.assertEqual(
            safe_automatic["questions"]["1"]["options"],
            safe_accepted["questions"]["1"]["options"],
        )
        self.assertNotIn("option_type", safe_accepted["questions"]["1"]["options"][0])
        self.assertEqual(summary["option_text_corrections"], 0)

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
