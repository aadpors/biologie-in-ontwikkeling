"""Tests voor de syllabusgestuurde rubricering en veilige publicatie."""

import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import fitz
from fastapi.testclient import TestClient

from examenverwerker import main
from examenverwerker.storage import Store
from examenverwerker.domain import STEP_BY_KEY, WORKFLOW


class RubriceringTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        main.DATA = self.root
        main.STORE = Store(self.root)
        self.client = TestClient(main.app)

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def pdf_bytes(text):
        document = fitz.open()
        page = document.new_page()
        page.insert_text((72, 72), text)
        result = document.tobytes()
        document.close()
        return result

    def import_exam(self, year=2027, level="vwo", period=1):
        imported = self.client.post("/api/exams/import", files=[
            ("files", (f"biologie-{level}-{year}-tv{period}-o.pdf",
                       self.pdf_bytes(f"Biologie {level} {year} tijdvak {period}"), "application/pdf")),
            ("files", (f"biologie-{level}-{year}-tv{period}-c.pdf",
                       self.pdf_bytes(f"Correctievoorschrift biologie {level} {year}"), "application/pdf")),
        ])
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        confirmed = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject": "biologie", "level": level, "year": year, "period": period,
            "document_types": {
                f"biologie-{level}-{year}-tv{period}-o.pdf": "opgaven",
                f"biologie-{level}-{year}-tv{period}-c.pdf": "correctievoorschrift",
            },
        })
        self.assertEqual(confirmed.status_code, 200, confirmed.text)
        return exam_id

    def prepare_rubric_prerequisites(self, exam_id, question_numbers=(1,)):
        questions = [
            {"question_number": number, "question_type": "open", "max_points": 2, "reviewed": True}
            for number in question_numbers
        ]
        main.STORE.complete_step(exam_id, "opgaven_analyse", {
            "questions": questions, "reviewed_all_questions": True, "reviewed": True,
        })
        main.STORE.complete_step(exam_id, "relaties", {
            "questions": [{"question_number": number, "reviewed": True} for number in question_numbers],
            "reviewed_all_questions": True, "reviewed": True,
        })

    def test_rubricering_is_between_relations_and_snippets(self):
        keys = [step.key for step in WORKFLOW]
        self.assertLess(keys.index("relaties"), keys.index("rubricering"))
        self.assertLess(keys.index("rubricering"), keys.index("snippets"))
        self.assertIn("rubricering", STEP_BY_KEY["snippets"].requires)
        self.assertIn("rubricering", STEP_BY_KEY["publicatie"].requires)

    def test_2027_havo_and_vwo_have_explicit_syllabus_taxonomies(self):
        for level in ("havo", "vwo"):
            response = self.client.get(f"/api/rubricering/taxonomy?level={level}&year=2027")
            self.assertEqual(response.status_code, 200, response.text)
            payload = response.json()
            self.assertTrue(payload["endterms"])
            self.assertIn("Biologische vaardigheden", payload["themes"])
            self.assertTrue(all(term.get("label") and term.get("concepts") for term in payload["endterms"]))


    def test_keyword_suggestion_is_prefilled_but_not_marked_as_reviewed(self):
        taxonomy = main._load_rubricering_taxonomy("vwo", 2027)
        all_themes = ["Stofwisseling en energie", "Biologische vaardigheden"]
        term = next(
            item for item in taxonomy["endterms"]
            if "homeostase" in item["label"].lower()
            or any("homeostase" in concept.lower() for concept in item["concepts"])
        )
        suggestion = main._suggest_rubricering_assignment(
            {"question_type": "open", "options": []},
            {"answer_text": "De stofwisseling van de cel wordt gereguleerd door homeostase."},
            taxonomy,
            all_themes,
        )
        self.assertEqual(suggestion["end"], term["label"])
        self.assertIn(suggestion["concept"], term["concepts"])
        self.assertIn(suggestion["theme"], all_themes)
        self.assertFalse(suggestion["reviewed"])
        self.assertEqual(suggestion["source"], "automatic-keyword-suggestion")

    def test_legacy_rubricering_is_compatible_with_every_versioned_taxonomy(self):
        base = Path(main.__file__).resolve().parent.parent
        records = json.loads((base / "rubricering-legacy-2023-2026.json").read_text(encoding="utf-8"))
        taxonomy_file = json.loads((base / "rubricering-taxonomy.json").read_text(encoding="utf-8"))
        self.assertEqual(len(records), 691)
        seen = set()
        for record in records:
            match = __import__("re").fullmatch(r"(ha|vw)(\d{2})t([12])-[^-]+-(\d+)", record["id"])
            self.assertIsNotNone(match, record["id"])
            level = "havo" if match.group(1) == "ha" else "vwo"
            year = 2000 + int(match.group(2))
            key = (level, year, int(match.group(3)), int(match.group(4)))
            self.assertNotIn(key, seen)
            seen.add(key)
            taxonomy = taxonomy_file["levels"][level][str(year)]
            term = next((item for item in taxonomy["endterms"] if item["label"] == record["end"]), None)
            self.assertIsNotNone(term, record["id"])
            self.assertIn(record["concept"], term["concepts"], record["id"])
            self.assertIn(record["theme"], taxonomy_file["themes"], record["id"])
        self.assertEqual(len(seen), 691)

    def test_ambiguous_homeostasis_keyword_does_not_create_a_false_positive(self):
        taxonomy = main._load_rubricering_taxonomy("vwo", 2027)
        suggestion = main._suggest_rubricering_assignment(
            {"question_type": "open", "options": []},
            {"answer_text": "Homeostase."},
            taxonomy,
            ["Stofwisseling en energie", "Regeling en homeostase"],
        )
        self.assertEqual(suggestion, {})

    def test_unknown_syllabus_year_is_not_guessed(self):
        response = self.client.get("/api/rubricering/taxonomy?level=vwo&year=2028")
        self.assertEqual(response.status_code, 404)

    def test_every_question_must_have_a_valid_theme_concept_and_endterm(self):
        exam_id = self.import_exam()
        self.prepare_rubric_prerequisites(exam_id)
        saved = self.client.post(f"/api/exams/{exam_id}/rubricering/review", json={
            "questions": [{
                "question_number": 1,
                "theme": "Stofwisseling en energie",
                "end": "M2 · Stofwisseling van de cel",
                "concept": "M2.1 Homeostase",
            }],
        })
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertTrue(saved.json()["complete"])
        completed = self.client.post(f"/api/exams/{exam_id}/steps/rubricering/complete", json={
            "reviewed": True, "reviewed_all_questions": True,
        })
        self.assertEqual(completed.status_code, 200, completed.text)
        self.assertEqual(
            main.STORE.get_exam(exam_id)["steps"]["rubricering"]["status"],
            "complete",
        )

    def test_invalid_concept_is_rejected(self):
        exam_id = self.import_exam()
        self.prepare_rubric_prerequisites(exam_id)
        response = self.client.post(f"/api/exams/{exam_id}/rubricering/review", json={
            "questions": [{
                "question_number": 1,
                "theme": "Stofwisseling en energie",
                "end": "M2 · Stofwisseling van de cel",
                "concept": "P4.4 Soortvorming",
            }],
        })
        self.assertEqual(response.status_code, 422)

    def test_first_remote_restore_reinitializes_store_for_migrations(self):
        with (
            patch.object(main, "save_github_sync_configuration"),
            patch.object(main, "restore_remote_data", return_value={"status": "restored", "restored": True}),
            patch.object(main, "get_github_sync_status", return_value={"remote_data_status": "restored"}),
            patch.object(main, "Store", wraps=Store) as store_factory,
        ):
            response = self.client.post("/api/sync/config", json={
                "repository": "aadpors/biologie-in-ontwikkeling",
                "token": "test-token",
                "branch": "bouw/examenverwerker-0.19-voorzichtig",
            })
        self.assertEqual(response.status_code, 200, response.text)
        store_factory.assert_called_once_with(self.root)

    def test_publishing_is_blocked_without_completed_rubricering(self):
        exam_id = self.import_exam()
        main.STORE.complete_step(exam_id, "eindcontrole", {
            "questions": [{"question_number": 1, "reviewed": True}],
            "reviewed_all_questions": True, "reviewed": True,
        })
        response = self.client.post(f"/api/exams/{exam_id}/publish")
        self.assertEqual(response.status_code, 409)
        self.assertIn("rubricering", response.text.lower())

    def test_legacy_rubricering_is_backfilled_for_existing_exam(self):
        exam_id = self.import_exam(year=2026, level="vwo", period=2)
        main.STORE.complete_step(exam_id, "opgaven_analyse", {
            "questions": [{"question_number": 1, "question_type": "open", "max_points": 2}],
            "reviewed_all_questions": True,
        })
        # De bestaande SQLite-database wordt bij de volgende Store-initialisatie
        # gemigreerd; er wordt alleen een exacte volledige match goedgekeurd.
        main.STORE = Store(self.root)
        exam = main.STORE.get_exam(exam_id)
        rubric = exam["steps"].get("rubricering", {})
        self.assertEqual(rubric.get("status"), "complete")
        assignment = rubric["evidence"]["questions"][0]
        self.assertEqual(assignment["question_number"], 1)
        self.assertEqual(assignment["end"], "M7 · Reproductie van het organisme")
        self.assertEqual(assignment["source"], "legacy-curated-rubric")


if __name__ == "__main__":
    unittest.main()
