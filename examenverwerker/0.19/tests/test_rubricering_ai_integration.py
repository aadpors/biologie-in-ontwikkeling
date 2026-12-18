"""Integration tests for automatic AI rubricering and programme rechecks."""

import copy
import unittest
from unittest.mock import patch

from examenverwerker import main


def config():
    return {
        "mode": "dual_programme",
        "themes": ["Regeling en homeostase"],
        "current": {
            "id": "havo-current",
            "source": "CvTE testprogramma",
            "endterms": [{
                "code": "M2",
                "label": "M2 · Stofwisseling van de cel",
                "title": "Stofwisseling van de cel",
                "concepts": ["M2.1 Homeostase"],
                "suggestedTheme": "Regeling en homeostase",
            }],
        },
        "future": {
            "id": "slo-havo-concept-v2",
            "source": "SLO concept v2",
            "endterms": [{
                "id": "ET9",
                "label": "ET9 · De leerling verklaart biologische regulatie.",
                "title": "De leerling verklaart biologische regulatie.",
                "subdomain_code": "D",
                "subdomain": "Regeling en homeostase",
            }],
        },
    }


def generated_result():
    current_match = {
        "code": "M2",
        "end": "M2 · Stofwisseling van de cel",
        "concept": "M2.1 Homeostase",
        "theme": "Regeling en homeostase",
        "confidence": 0.94,
        "rationale": "De leerling verklaart hoe de cel haar interne omstandigheden reguleert.",
        "evidence": "Leg uit hoe enzymactiviteit de homeostase beïnvloedt.",
    }
    future_match = {
        "endterm_id": "ET9",
        "endterm_label": "ET9 · De leerling verklaart biologische regulatie.",
        "subdomain_code": "D",
        "subdomain": "Regeling en homeostase",
        "confidence": 0.91,
        "rationale": "De vraag toetst rechtstreeks de regulatie van biologische processen.",
        "evidence": "enzymactiviteit de homeostase beïnvloedt",
    }
    return {
        "questions": [{
            "question_number": 1,
            "theme": current_match["theme"],
            "end": current_match["end"],
            "concept": current_match["concept"],
            "current_programme_matches": [current_match],
            "current_programme": {
                "status": "mapped",
                "matches": [current_match],
                "reason": "",
                "source": "havo-current",
                "reviewed": True,
            },
            "future_programme": {
                "status": "mapped",
                "matches": [future_match],
                "endterm_id": "ET9",
                "endterm_label": future_match["endterm_label"],
                "subdomain_code": "D",
                "subdomain": "Regeling en homeostase",
                "reason": "",
                "source": "slo-havo-concept-v2",
                "reviewed": True,
            },
            "overall_confidence": 0.92,
            "review_note": "",
            "source": "ai-rubricering",
            "reviewed": True,
        }],
        "ai_model": "test-model",
        "ai_revision": "test-revision",
        "reviewed_count": 1,
        "reviewed_all_questions": True,
        "reviewed": True,
    }


class MemoryStore:
    def __init__(self):
        self.exam = {
            "id": "exam-havo-2021-t1",
            "metadata": {"level": "havo", "year": 2021, "period": 1},
            "steps": {
                "opgaven_analyse": {
                    "status": "complete",
                    "evidence": {
                        "questions": [{
                            "question_number": 1,
                            "question_type": "open",
                            "extracted_text": "Leg uit hoe enzymactiviteit de homeostase beïnvloedt.",
                            "max_points": 2,
                        }]
                    },
                },
                "antwoorden": {
                    "status": "complete",
                    "evidence": {
                        "questions": [{
                            "question_number": 1,
                            "answer_text": "De enzymactiviteit beïnvloedt de regulatie van de cel.",
                            "answer_kind": "open",
                            "cv_max_points": 2,
                        }]
                    },
                },
                "relaties": {"status": "complete", "evidence": {"reviewed": True}},
            },
        }
        self.invalidated = []

    def get_exam(self, exam_id):
        return copy.deepcopy(self.exam) if exam_id == self.exam["id"] else None

    def save_step_draft(self, exam_id, step_key, evidence):
        assert exam_id == self.exam["id"]
        self.exam["steps"][step_key] = {
            "status": "draft",
            "evidence": copy.deepcopy(evidence),
        }

    def complete_step(self, exam_id, step_key, payload):
        assert exam_id == self.exam["id"]
        self.exam["steps"][step_key]["status"] = "complete"
        self.exam["steps"][step_key]["completion"] = copy.deepcopy(payload)

    def invalidate_steps(self, exam_id, step_keys):
        self.invalidated.append((exam_id, list(step_keys)))


class AutomaticRubriceringIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.store = MemoryStore()
        self.config = config()
        self.exam = self.store.get_exam(self.store.exam["id"])

    def _run(self, config_value=None):
        def complete(exam_id, step_key, payload):
            self.store.complete_step(exam_id, step_key, payload)

        with patch.object(main, "STORE", self.store), \
             patch.object(main, "_rubricering_contexts", return_value=[]), \
             patch.object(main, "complete_step", side_effect=complete):
            return main._ensure_ai_rubricering(
                self.store.exam["id"],
                self.exam,
                config_value or self.config,
            )

    def test_first_ai_run_completes_rubricering_without_question_by_question_review(self):
        with patch.object(
            main, "rubricate_exam_questions", return_value=generated_result()
        ) as rubricate:
            evidence = self._run()

        self.assertEqual(rubricate.call_count, 1)
        self.assertEqual(self.store.exam["steps"]["rubricering"]["status"], "complete")
        self.assertTrue(evidence["reviewed_all_questions"])
        self.assertEqual(evidence["source"], "ai-rubricering")
        self.assertEqual(evidence["questions"][0]["future_programme"]["matches"][0]["endterm_id"], "ET9")
        self.assertEqual(
            self.store.exam["steps"]["rubricering"]["completion"],
            {"reviewed": True, "ai_generated": True},
        )

    def test_unchanged_programme_and_source_reuse_existing_ai_result(self):
        with patch.object(
            main, "rubricate_exam_questions", return_value=generated_result()
        ) as rubricate:
            first = self._run()
            second = self._run()

        self.assertEqual(rubricate.call_count, 1)
        self.assertEqual(first["ai_input_fingerprint"], second["ai_input_fingerprint"])
        self.assertEqual(first["ai_taxonomy_fingerprint"], second["ai_taxonomy_fingerprint"])

    def test_programme_change_rechecks_questions_and_preserves_previous_assignment(self):
        changed = copy.deepcopy(self.config)
        changed["future"]["endterms"][0]["title"] += " Bijgewerkte formulering."

        with patch.object(
            main, "rubricate_exam_questions", return_value=generated_result()
        ) as rubricate:
            first = self._run()
            second = self._run(changed)

        self.assertEqual(rubricate.call_count, 2)
        self.assertNotEqual(first["ai_taxonomy_fingerprint"], second["ai_taxonomy_fingerprint"])
        previous = second["questions"][0].get("previous_assignment")
        self.assertIsNotNone(previous)
        self.assertEqual(previous["source"], "ai-rubricering")
        self.assertTrue(self.store.invalidated)

    def test_question_source_change_rechecks_and_preserves_previous_assignment(self):
        with patch.object(
            main, "rubricate_exam_questions", return_value=generated_result()
        ) as rubricate:
            first = self._run()
            self.store.exam["steps"]["opgaven_analyse"]["evidence"]["questions"][0]["extracted_text"] += (
                " Beschrijf ook de invloed van temperatuur."
            )
            second = self._run()

        self.assertEqual(rubricate.call_count, 2)
        self.assertNotEqual(first["ai_input_fingerprint"], second["ai_input_fingerprint"])
        self.assertEqual(
            second["questions"][0]["previous_assignment"]["question_number"],
            1,
        )


if __name__ == "__main__":
    unittest.main()
