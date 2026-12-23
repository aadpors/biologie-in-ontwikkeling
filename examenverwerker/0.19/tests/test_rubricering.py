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

    def test_opening_exam_library_does_not_start_local_ai_rubricering(self):
        # De lokale bibliotheek is niet langer verantwoordelijk voor
        # curriculumrubricering. Het openen ervan mag dus geen modelcontrole
        # of corpusbrede AI-herbeoordeling starten.
        with patch.object(main, "_schedule_rubricering_corpus_recheck") as schedule:
            response = self.client.get("/api/exams")
        self.assertEqual(response.status_code, 200, response.text)
        schedule.assert_not_called()

    def test_curriculum_rubricering_is_not_a_local_workflow_step(self):
        keys = [step.key for step in WORKFLOW]
        self.assertNotIn("rubricering", keys)
        self.assertLess(keys.index("relaties"), keys.index("snippets"))
        self.assertNotIn("rubricering", STEP_BY_KEY["snippets"].requires)
        self.assertNotIn("rubricering", STEP_BY_KEY["publicatie"].requires)
        self.assertIn("eindcontrole", STEP_BY_KEY["publicatie"].requires)
        # De legacy-sleutel blijft alleen bestaan om oude databases en API-
        # clients zonder dataverlies te kunnen uitlezen.
        self.assertIn("rubricering", STEP_BY_KEY)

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

    def test_2028_havo_and_vwo_have_explicit_current_ce_taxonomies(self):
        expected = {
            "havo": ("havo-current-ce-2028", 25),
            "vwo": ("vwo-current-ce-2028", 29),
        }
        for level, (framework_id, count) in expected.items():
            response = self.client.get(f"/api/rubricering/taxonomy?level={level}&year=2028")
            self.assertEqual(response.status_code, 200, response.text)
            payload = response.json()
            self.assertEqual(payload["rubricering_mode"], "current_only")
            self.assertEqual(payload["current_programme"]["id"], framework_id)
            self.assertIn("2028", payload["current_programme"]["source"])
            self.assertEqual(payload["current_programme"]["scope"], "CE")
            self.assertIsNone(payload.get("future_programme"))
            self.assertEqual(len(payload["endterms"]), count)
            self.assertTrue(payload["rubricering_guidance"]["contextAreas"])
            self.assertTrue(payload["rubricering_guidance"]["masteryLevels"])
            self.assertIn("classificationRules", payload["rubricering_guidance"])
            self.assertEqual(payload["rubricering_guidance"]["level"], level)
            specification_index = payload["rubricering_guidance"]["specificationIndex"]
            self.assertIn("A1", specification_index)
            self.assertNotIn("A10", specification_index)
            self.assertEqual(
                specification_index["M2.1"]["rows"][3]["mastery_level"] if level == "havo"
                else specification_index["M1.1"]["rows"][0]["mastery_level"],
                "benoemen",
            )
            if level == "havo":
                self.assertEqual(
                    specification_index["P4.1"]["rows"][0]["mastery_level"],
                    "niet_in_tabel",
                )
                self.assertTrue(specification_index["P4.1"]["rows"][0]["requires_human_review"])
            specification_text = payload["rubricering_guidance"]["specificationText"]["content"]
            self.assertGreater(len(specification_text), 15000 if level == "havo" else 20000)
            self.assertIn("Subdomein A1.", specification_text)
            self.assertNotIn("Subdomein A10.", specification_text)
            if level == "havo":
                self.assertIn("M2.1", specification_text)
            else:
                self.assertIn("M1.1", specification_text)
                self.assertIn("O9.1", specification_text)
                self.assertTrue(any("A15" in item and "A16" in item for item in payload["rubricering_guidance"]["sourceInconsistencies"]))
        self.assertEqual(
            "Afleiden" in payload["rubricering_guidance"]["masteryLevels"]["verklaren"],
            level == "vwo",
        )
        havo_terms = {
            term["code"]: term for term in
            self.client.get("/api/rubricering/taxonomy?level=havo&year=2028").json()["endterms"]
        }
        vwo_terms = {
            term["code"]: term for term in
            self.client.get("/api/rubricering/taxonomy?level=vwo&year=2028").json()["endterms"]
        }
        self.assertEqual(havo_terms["M2"]["official_codes"], ["B2"])
        self.assertEqual(havo_terms["M7"]["official_codes"], ["E4"])
        self.assertEqual(vwo_terms["M4"]["official_codes"], ["D1", "D2"])
        self.assertEqual(vwo_terms["M7"]["official_codes"], ["E3.2"])
        self.assertEqual(vwo_terms["O9"]["official_codes"], ["E3.1"])

    def _mock_ai_rubricering_result(self, level="havo"):
        config = main._load_rubricering_config(level, 2021)
        current_term = next(term for term in config["current"]["endterms"] if term["code"] == "M2")
        current_match = {
            "code": current_term["code"],
            "end": current_term["label"],
            "concept": current_term["concepts"][0],
            "official_codes": current_term.get("official_codes", []),
            "specification_ref": "M2.1, specificatie 4",
            "mastery_level": "benoemen",
            "mastery_verb": "Herkennen",
            "mastery_verbs": ["Herkennen"],
            "requires_human_review": False,
            "human_review_reason": "",
            "theme": current_term["suggestedTheme"],
            "confidence": 0.94,
            "rationale": "De vraag vraagt om uitleg van het biologische proces dat in deze eindterm staat.",
            "evidence": "De vraag vraagt om het proces uit te leggen.",
        }
        return {
            "questions": [{
                "question_number": 1,
                "theme": current_match["theme"],
                "end": current_match["end"],
                "concept": current_match["concept"],
                "current_programme_matches": [current_match],
                "current_programme": {
                    "status": "mapped", "matches": [current_match], "reason": "",
                    "source": config["current"]["id"], "reviewed": True,
                },
                "overall_confidence": 0.92,
                "review_note": "",
                "source": "ai-rubricering",
                "reviewed": True,
            }],
            "ai_provider": "http://127.0.0.1:11434",
            "ai_model": "qwen3:8b",
            "ai_revision": "rubricering-ai-v6-validated-specification-index-ce-2028",
            "reviewed_count": 1,
            "reviewed_all_questions": True,
            "reviewed": True,
        }

    def test_ai_rubricering_automatically_maps_current_programme_only(self):
        exam_id = self.import_exam(year=2021, level="havo")
        self.prepare_rubric_prerequisites(exam_id)
        generated = self._mock_ai_rubricering_result()
        with (
            patch.object(main, "rubricate_exam_questions", return_value=generated) as ai,
            patch.object(main, "_schedule_rubricering_corpus_recheck"),
        ):
            rubric = self.client.get(f"/api/exams/{exam_id}/rubricering")
            self.assertEqual(rubric.status_code, 200, rubric.text)
            payload = rubric.json()
            self.assertEqual(payload["rubricering_mode"], "current_only")
            self.assertTrue(payload["complete"])
            self.assertEqual(payload["source_type"], "ai-rubricering")
            self.assertEqual(payload["ai_model"], "qwen3:8b")
            self.assertEqual(len(payload["questions"][0]["current_programme_matches"]), 1)
            self.assertIsNone(payload["future_programme"])
            self.assertEqual(payload["questions"][0]["future_assignment"], {})
            evidence = main.STORE.get_exam(exam_id)["steps"]["rubricering"]["evidence"]
            self.assertEqual(evidence["source"], "ai-rubricering")
            self.assertEqual(evidence["current_programme_id"], "havo-current-ce-2028")
            self.assertIsNone(evidence["future_programme_id"])
            self.assertEqual(
                evidence["questions"][0]["current_programme_matches"][0]["official_codes"],
                ["B2"],
            )
            second = self.client.get(f"/api/exams/{exam_id}/rubricering")
            self.assertEqual(second.status_code, 200, second.text)
            self.assertEqual(ai.call_count, 1)

    def test_programme_change_automatically_rechecks_saved_ai_rubricering(self):
        exam_id = self.import_exam(year=2021, level="havo")
        self.prepare_rubric_prerequisites(exam_id)
        generated = self._mock_ai_rubricering_result()
        with (
            patch.object(main, "rubricate_exam_questions", return_value=generated) as ai,
            patch.object(main, "_schedule_rubricering_corpus_recheck"),
        ):
            first = self.client.get(f"/api/exams/{exam_id}/rubricering")
            self.assertEqual(first.status_code, 200, first.text)
            changed_config = main._load_rubricering_config("havo", 2021)
            changed_config["current"]["endterms"][0]["title"] += " Nieuwe syllabusversie."
            changed_config["current"]["source"] += " bijgewerkt"
            with patch.object(main, "_load_rubricering_config", return_value=changed_config):
                second = self.client.get(f"/api/exams/{exam_id}/rubricering")
            self.assertEqual(second.status_code, 200, second.text)
            self.assertEqual(ai.call_count, 2)
            evidence = main.STORE.get_exam(exam_id)["steps"]["rubricering"]["evidence"]
            self.assertTrue(evidence["questions"][0].get("previous_assignment"))
            self.assertTrue(evidence["ai_taxonomy_fingerprint"])

    def test_historical_havo_and_vwo_exams_use_current_2028_programme_only(self):
        expected = {
            "havo": "havo-current-ce-2028",
            "vwo": "vwo-current-ce-2028",
        }
        for level, framework_id in expected.items():
            for year in range(2021, 2029):
                config = main._load_rubricering_config(level, year)
                self.assertEqual(config["mode"], "current_only", f"{level} {year}")
                self.assertEqual(config["current"]["id"], framework_id)
                self.assertIsNone(config["future"])
                self.assertIn("2028", config["current"]["source"])

    def test_manual_rubricering_does_not_require_future_programme(self):
        exam_id = self.import_exam(year=2021, level="havo")
        self.prepare_rubric_prerequisites(exam_id)
        taxonomy = self.client.get("/api/rubricering/taxonomy?level=havo&year=2021").json()
        current_term = next(term for term in taxonomy["endterms"] if term["code"] == "M2")
        saved = self.client.post(f"/api/exams/{exam_id}/rubricering/review", json={
            "questions": [{
                "question_number": 1,
                "theme": current_term["suggestedTheme"],
                "end": current_term["label"],
                "concept": current_term["concepts"][0],
            }],
        })
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertTrue(saved.json()["complete"])
        stored = main.STORE.get_exam(exam_id)["steps"]["rubricering"]["evidence"]
        self.assertNotIn("future_programme", stored["questions"][0])
        self.assertIsNone(stored["future_programme_id"])

    def test_corpus_recheck_scans_historical_havo_and_vwo_and_continues_after_one_exam_error(self):
        def exam(exam_id, level, year, analysis="complete", relations="complete"):
            return {
                "id": exam_id,
                "metadata": {"level": level, "year": year},
                "steps": {
                    "opgaven_analyse": {"status": analysis, "evidence": {"questions": [{"question_number": 1}]}},
                    "relaties": {"status": relations, "evidence": {"questions": [{"question_number": 1}]}},
                },
            }

        exams = {
            "havo-2021": exam("havo-2021", "havo", 2021),
            "vwo-2022": exam("vwo-2022", "vwo", 2022),
            "havo-2020": exam("havo-2020", "havo", 2020),
            "havo-2028": exam("havo-2028", "havo", 2028),
            "vmbo-2026": exam("vmbo-2026", "vmbo", 2026),
            "havo-incomplete-analysis": exam("havo-incomplete-analysis", "havo", 2023, analysis="draft"),
            "vwo-incomplete-relations": exam("vwo-incomplete-relations", "vwo", 2024, relations="draft"),
        }

        class CorpusStore:
            def list_exams(self):
                return [{"id": exam_id} for exam_id in exams]

            def get_exam(self, exam_id):
                return exams.get(exam_id)

        attempted = []

        def ensure(exam_id, current_exam, config):
            attempted.append(exam_id)
            self.assertEqual(config["mode"], "current_only")
            self.assertIsNone(config["future"])
            if exam_id == "havo-2021":
                raise RuntimeError("Simulated per-exam processing error")
            return {"source": "ai-rubricering"}

        with (
            patch.object(main, "STORE", CorpusStore()),
            patch.object(main, "_ensure_ai_rubricering", side_effect=ensure),
        ):
            main._recheck_rubricering_corpus()

        self.assertEqual(attempted, ["havo-2021", "vwo-2022", "havo-2028"])

    def test_ai_rubricering_setup_script_is_downloadable(self):
        response = self.client.get("/api/rubricering/ai-setup")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("ollama", response.text.lower())
        self.assertIn("qwen3:8b", response.text.lower())
        self.assertIn("attachment;", response.headers.get("content-disposition", ""))

    def test_unknown_syllabus_year_is_not_guessed(self):
        response = self.client.get("/api/rubricering/taxonomy?level=vwo&year=2029")
        self.assertEqual(response.status_code, 404)

    def test_every_question_must_have_a_valid_theme_concept_and_endterm(self):
        exam_id = self.import_exam()
        self.prepare_rubric_prerequisites(exam_id)
        taxonomy = self.client.get("/api/rubricering/taxonomy?level=vwo&year=2027").json()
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
                "branch": "data/examenverwerker-sync",
            })
        self.assertEqual(response.status_code, 200, response.text)
        store_factory.assert_called_once_with(self.root)

    def test_publishing_is_allowed_without_local_rubricering_after_final_review(self):
        exam_id = self.import_exam()
        main.STORE.complete_step(exam_id, "eindcontrole", {
            "questions": [{"question_number": 1, "reviewed": True}],
            "reviewed_all_questions": True, "reviewed": True,
        })
        # De lokale workflow vereist nog steeds een volledige eindcontrole,
        # maar wacht niet op AI-curriculumkoppelingen die ná publicatie worden
        # aangebracht door de externe BioScope-verwerkingsstap.
        response = self.client.post(f"/api/exams/{exam_id}/publish")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.json()["published"])
        published = main.STORE.get_exam(exam_id)
        self.assertTrue(published["published"])
        self.assertNotIn("rubricering", [step.key for step in WORKFLOW])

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
