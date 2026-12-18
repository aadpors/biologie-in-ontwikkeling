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

    def test_havo_2021_has_dual_current_and_from_2029_programmes(self):
        response = self.client.get("/api/rubricering/taxonomy?level=havo&year=2021")
        self.assertEqual(response.status_code, 200, response.text)
        payload = response.json()
        self.assertEqual(payload["rubricering_mode"], "dual_programme")
        self.assertEqual(payload["schemaVersion"], 2)
        self.assertEqual(payload["current_programme"]["id"], "havo-current-ce-2024")
        self.assertIn("CvTE", payload["current_programme"]["source"])
        self.assertEqual(payload["future_programme"]["id"], "slo-havo-concept-v2-2029")
        self.assertEqual(payload["future_programme"]["status"], "concept")
        self.assertIn("SLO", payload["future_programme"]["source"])
        future_terms = payload["future_programme"]["endterms"]
        self.assertEqual(len(future_terms), 45)
        self.assertEqual({term["id"] for term in future_terms},
                         {f"ET{number}" for number in range(1, 46)})
        self.assertTrue(all("allocation" not in term for term in future_terms))
        self.assertTrue(all(term["id"].startswith("ET") for term in future_terms))
        # Ook SE-onderdelen blijven gewoon beschikbaar als inhoudelijke
        # koppeling; de CE/SE-indeling beperkt de keuzelijst niet.
        self.assertTrue(any(term["subdomain_code"] == "E1" for term in future_terms))

    def _mock_ai_rubricering_result(self, level="havo"):
        config = main._load_rubricering_config(level, 2021)
        current_term = next(term for term in config["current"]["endterms"] if term["code"] == "M2")
        future_term = next(term for term in config["future"]["endterms"] if term["id"] == "ET8")
        current_match = {
            "code": current_term["code"],
            "end": current_term["label"],
            "concept": current_term["concepts"][0],
            "theme": current_term["suggestedTheme"],
            "confidence": 0.94,
            "rationale": "De vraag vraagt om uitleg van het biologische proces dat in deze eindterm staat.",
            "evidence": "De vraag vraagt om het proces uit te leggen.",
        }
        future_match = {
            "endterm_id": future_term["id"],
            "endterm_label": future_term["label"],
            "subdomain_code": future_term["subdomain_code"],
            "subdomain": future_term["subdomain"],
            "confidence": 0.91,
            "rationale": "De gevraagde kennis en denkhandeling vallen rechtstreeks onder deze toekomstige eindterm.",
            "evidence": "De opgave vraagt om een biologische verklaring.",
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
                "future_programme": {
                    "status": "mapped", "matches": [future_match],
                    "endterm_id": future_term["id"],
                    "endterm_label": future_term["label"],
                    "subdomain_code": future_term["subdomain_code"],
                    "subdomain": future_term["subdomain"],
                    "reason": "", "source": config["future"]["id"], "reviewed": True,
                },
                "overall_confidence": 0.92,
                "review_note": "",
                "source": "ai-rubricering",
                "reviewed": True,
            }],
            "ai_provider": "http://127.0.0.1:11434",
            "ai_model": "qwen3:8b",
            "ai_revision": "rubricering-ai-v3",
            "reviewed_count": 1,
            "reviewed_all_questions": True,
            "reviewed": True,
        }

    def test_ai_rubricering_automatically_maps_both_programmes(self):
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
            self.assertEqual(payload["rubricering_mode"], "dual_programme")
            self.assertTrue(payload["complete"])
            self.assertEqual(payload["source_type"], "ai-rubricering")
            self.assertEqual(payload["ai_model"], "qwen3:8b")
            self.assertEqual(len(payload["questions"][0]["current_programme_matches"]), 1)
            self.assertEqual(
                payload["questions"][0]["future_assignment"]["matches"][0]["endterm_id"],
                "ET8",
            )
            evidence = main.STORE.get_exam(exam_id)["steps"]["rubricering"]["evidence"]
            self.assertEqual(evidence["source"], "ai-rubricering")
            self.assertEqual(evidence["current_programme_id"], "havo-current-ce-2024")
            self.assertEqual(evidence["future_programme_id"], "slo-havo-concept-v2-2029")
            self.assertEqual(
                main.STORE.get_exam(exam_id)["steps"]["rubricering"]["status"], "complete"
            )

            # Dezelfde vraag- en programmafingerprints gebruiken de opgeslagen
            # AI-rubricering; de lokale modelserver wordt niet opnieuw aangeroepen.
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
            changed_config["future"]["endterms"][0]["title"] += " Nieuwe programmaversie."
            changed_config["future"]["source"] += " bijgewerkt"
            with patch.object(main, "_load_rubricering_config", return_value=changed_config):
                second = self.client.get(f"/api/exams/{exam_id}/rubricering")
            self.assertEqual(second.status_code, 200, second.text)
            self.assertEqual(ai.call_count, 2)
            evidence = main.STORE.get_exam(exam_id)["steps"]["rubricering"]["evidence"]
            self.assertTrue(evidence["questions"][0].get("previous_assignment"))
            self.assertTrue(evidence["ai_taxonomy_fingerprint"])

    def test_all_historical_havo_and_vwo_exams_use_current_and_future_programmes(self):
        for level in ("havo", "vwo"):
            for year in range(2021, 2028):
                config = main._load_rubricering_config(level, year)
                self.assertEqual(config["mode"], "dual_programme", f"{level} {year}")
                self.assertTrue(config["current"]["endterms"])
                self.assertEqual(len(config["future"]["endterms"]), 45)
                self.assertIn("SLO", config["future"]["source"])

    def test_havo_2021_allows_documented_no_direct_future_match(self):
        exam_id = self.import_exam(year=2021, level="havo")
        self.prepare_rubric_prerequisites(exam_id)
        taxonomy = self.client.get("/api/rubricering/taxonomy?level=havo&year=2021").json()
        current_term = next(term for term in taxonomy["endterms"] if term["code"] == "M2")
        payload = {
            "questions": [{
                "question_number": 1,
                "theme": "Stofwisseling en energie",
                "end": current_term["label"],
                "concept": current_term["concepts"][0],
                "future_endterm_id": "__no_direct_match__",
                "future_no_match_reason": "De historische opgave toetst een detail dat niet afzonderlijk terugkomt in een eindterm van het toekomstige programma.",
            }],
        }
        saved = self.client.post(f"/api/exams/{exam_id}/rubricering/review", json=payload)
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertTrue(saved.json()["complete"])
        future = main.STORE.get_exam(exam_id)["steps"]["rubricering"]["evidence"]["questions"][0]["future_programme"]
        self.assertEqual(future["status"], "no_direct_match")
        self.assertTrue(future["reason"])

    def test_havo_2021_no_direct_future_match_requires_a_reason(self):
        exam_id = self.import_exam(year=2021, level="havo")
        self.prepare_rubric_prerequisites(exam_id)
        taxonomy = self.client.get("/api/rubricering/taxonomy?level=havo&year=2021").json()
        current_term = next(term for term in taxonomy["endterms"] if term["code"] == "M2")
        saved = self.client.post(f"/api/exams/{exam_id}/rubricering/review", json={
            "questions": [{
                "question_number": 1,
                "theme": "Stofwisseling en energie",
                "end": current_term["label"],
                "concept": current_term["concepts"][0],
                "future_endterm_id": "__no_direct_match__",
                "future_no_match_reason": "",
            }],
        })
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertFalse(saved.json()["complete"])
        self.assertFalse(saved.json()["questions"][0]["reviewed"])

    def test_havo_2021_rejects_unknown_future_endterm(self):
        exam_id = self.import_exam(year=2021, level="havo")
        self.prepare_rubric_prerequisites(exam_id)
        taxonomy = self.client.get("/api/rubricering/taxonomy?level=havo&year=2021").json()
        current_term = next(term for term in taxonomy["endterms"] if term["code"] == "M2")
        response = self.client.post(f"/api/exams/{exam_id}/rubricering/review", json={
            "questions": [{
                "question_number": 1,
                "theme": "Stofwisseling en energie",
                "end": current_term["label"],
                "concept": current_term["concepts"][0],
                "future_endterm_id": "ET999",
            }],
        })
        self.assertEqual(response.status_code, 422)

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
            self.assertEqual(config["mode"], "dual_programme")
            self.assertEqual(len(config["future"]["endterms"]), 45)
            if exam_id == "havo-2021":
                raise RuntimeError("Simulated per-exam processing error")
            return {"source": "ai-rubricering"}

        with (
            patch.object(main, "STORE", CorpusStore()),
            patch.object(main, "_ensure_ai_rubricering", side_effect=ensure),
        ):
            main._recheck_rubricering_corpus()

        self.assertEqual(attempted, ["havo-2021", "vwo-2022"])

    def test_ai_rubricering_setup_script_is_downloadable(self):
        response = self.client.get("/api/rubricering/ai-setup")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("ollama", response.text.lower())
        self.assertIn("qwen3:8b", response.text.lower())
        self.assertIn("attachment;", response.headers.get("content-disposition", ""))

    def test_unknown_syllabus_year_is_not_guessed(self):
        response = self.client.get("/api/rubricering/taxonomy?level=vwo&year=2028")
        self.assertEqual(response.status_code, 404)

    def test_every_question_must_have_a_valid_theme_concept_and_endterm(self):
        exam_id = self.import_exam()
        self.prepare_rubric_prerequisites(exam_id)
        taxonomy = self.client.get("/api/rubricering/taxonomy?level=vwo&year=2027").json()
        future_term = next(
            term for term in taxonomy["future_programme"]["endterms"] if term["id"] == "ET8"
        )
        saved = self.client.post(f"/api/exams/{exam_id}/rubricering/review", json={
            "questions": [{
                "question_number": 1,
                "theme": "Stofwisseling en energie",
                "end": "M2 · Stofwisseling van de cel",
                "concept": "M2.1 Homeostase",
                "future_endterm_id": future_term["id"],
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
