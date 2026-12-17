"""Regressietests voor erratumherkenning en vraaguitsluiting."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fitz
from fastapi.testclient import TestClient

from examenverwerker import main
from examenverwerker.storage import Store
from examenverwerker.errata import analyse_erratum_pdf
from examenverwerker.metadata import _filename_metadata


class ErratumTests(unittest.TestCase):
    def make_pdf(self, text):
        document = fitz.open()
        page = document.new_page()
        # Gebruik een tekstkader zodat lange officiële CvTE-zinnen volledig
        # in de test-PDF terechtkomen; insert_text op één regel kapt tekst af.
        overflow = page.insert_textbox(fitz.Rect(72, 72, 540, 760), text, fontsize=10)
        if overflow < 0:
            raise AssertionError("Testtekst past niet in de PDF-tekstbox.")
        directory = tempfile.TemporaryDirectory()
        path = Path(directory.name) / "erratum.pdf"
        document.save(path)
        document.close()
        self.addCleanup(directory.cleanup)
        return path

    def test_official_cvte_opgaven_erratum_filename(self):
        result = _filename_metadata("VW-1018-a-19-1-o-E")
        self.assertEqual(result["level"], "vwo")
        self.assertEqual(result["year"], 2019)
        self.assertEqual(result["period"], 1)
        self.assertEqual(result["document_type"], "erratum")

    def test_official_c_a2_filename_is_cv_supplement_not_opgaven_erratum(self):
        result = _filename_metadata("HA-1018-a-19-1-c-A2")
        self.assertEqual(result["level"], "havo")
        self.assertEqual(result["year"], 2019)
        self.assertEqual(result["period"], 1)
        self.assertEqual(result["document_type"], "aanvulling_correctievoorschrift")

    def test_explicit_skip_instruction_is_detected_and_cited(self):
        path = self.make_pdf(
            "Erratum vwo biologie 2019 tijdvak 1. "
            "Op pagina 13 moet vraag 22 worden overgeslagen. Streep deze vraag door."
        )
        result = analyse_erratum_pdf(path)
        self.assertEqual(result["suggested_excluded_question_numbers"], [22])
        self.assertEqual(result["directives"][0]["action"], "uitsluiten")
        self.assertIn("vraag 22", result["directives"][0]["evidence"].lower())
        self.assertFalse(result["needs_manual_review"])

    def test_ambiguous_or_unreadable_instruction_never_excludes_automatically(self):
        path = self.make_pdf("Erratum biologie. Controleer de toelichting.")
        result = analyse_erratum_pdf(path)
        self.assertEqual(result["suggested_excluded_question_numbers"], [])
        self.assertTrue(result["needs_manual_review"])




    def test_cvte_unconditional_score_override_is_detected_not_excluded(self):
        path = self.make_pdf(
            "Bij het centraal examen biologie havo 2019 tijdvak 1: "
            "bij vraag 5 moeten altijd 2 scorepunten worden toegekend, "
            "ongeacht of er wel of geen antwoord gegeven is, en ongeacht het gegeven antwoord."
        )
        result = analyse_erratum_pdf(path)
        self.assertEqual(result["suggested_excluded_question_numbers"], [])
        overrides = result["suggested_score_overrides"]
        self.assertEqual(len(overrides), 1)
        self.assertEqual(overrides[0]["question_number"], 5)
        self.assertEqual(overrides[0]["action"], "score_override")
        self.assertEqual(overrides[0]["score_points"], 2)
        self.assertEqual(overrides[0]["award"], "always")
        self.assertIn("ongeacht", overrides[0]["evidence"].lower())
        self.assertEqual(overrides[0]["source"], "erratum.pdf")
        self.assertEqual(overrides[0]["confidence"], "explicit")
        self.assertFalse(result["needs_manual_review"])


class ErratumWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.original_data = main.DATA
        self.original_store = main.STORE
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        main.DATA = self.root
        main.STORE = Store(self.root)
        # API-wijzigingen starten normaal een achtergrondsynchronisatie.
        # Deze tests gebruiken een tijdelijke database en mogen geen echte
        # synchronisatiedraad achterlaten voor andere tests.
        self.sync_patch = patch("examenverwerker.main.start_background_sync", return_value=False)
        self.sync_patch.start()
        self.client = TestClient(main.app)

    def tearDown(self):
        self.client.close()
        self.sync_patch.stop()
        main.DATA = self.original_data
        main.STORE = self.original_store
        self.temp.cleanup()

    @staticmethod
    def pdf_bytes(text):
        document = fitz.open()
        page = document.new_page()
        # Houd volledige testpassages in de PDF-tekstlaag; insert_text op één
        # regel kapt lange officiële CvTE-formuleringen aan de rechterrand af.
        overflow = page.insert_textbox(fitz.Rect(72, 72, 540, 760), text, fontsize=10)
        if overflow < 0:
            raise AssertionError("Testtekst past niet in de PDF-tekstbox.")
        result = document.tobytes()
        document.close()
        return result

    def test_import_analysis_and_confirmation_preserve_erratum_evidence(self):
        imported = self.client.post("/api/exams/import", files=[
            ("files", ("VW-1018-a-19-1-o.pdf", self.pdf_bytes("Vraag 22 en vraag 23"), "application/pdf")),
            ("files", ("VW-1018-a-19-1-o-E.pdf", self.pdf_bytes("Erratum. Op pagina 13 moet vraag 22 worden overgeslagen. Streep deze vraag door."), "application/pdf")),
        ])
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        self.assertEqual(len(imported.json()["documents"]), 2)

        confirmed = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject": "biologie", "level": "vwo", "year": 2019, "period": 1,
            "document_types": {
                "VW-1018-a-19-1-o.pdf": "opgaven",
                "VW-1018-a-19-1-o-E.pdf": "erratum",
            },
        })
        self.assertEqual(confirmed.status_code, 200, confirmed.text)

        # Simuleer dat de vraag- en contextselecties zijn afgerond.
        main.STORE.complete_step(exam_id, "opgaven_fragments", {
            "expected_question_numbers": [22, 23]
        })
        main.STORE.complete_step(exam_id, "snippets", {"reviewed": True})

        analysis = self.client.get(f"/api/exams/{exam_id}/erratum-analysis")
        self.assertEqual(analysis.status_code, 200, analysis.text)
        self.assertEqual(analysis.json()["suggested_excluded_question_numbers"], [22])

        completed = self.client.post(f"/api/exams/{exam_id}/steps/erratum/complete", json={
            "reviewed": True,
            "excluded_question_numbers": [22],
            "source_document_sha256": analysis.json()["sha256"],
        })
        self.assertEqual(completed.status_code, 200, completed.text)
        evidence = main.STORE.get_exam(exam_id)["steps"]["erratum"]["evidence"]
        self.assertEqual(evidence["excluded_question_numbers"], [22])

    def test_exam_detail_route_remains_mounted_after_feedback_helper(self):
        imported = self.client.post("/api/exams/import", files=[
            ("files", ("opgaven.pdf", self.pdf_bytes("Vraag 1"), "application/pdf")),
        ])
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        response = self.client.get(f"/api/exams/{exam_id}")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertIn("documents", response.json())
        self.assertIn("steps", response.json())

    def test_confirmed_score_override_is_not_recorded_as_detector_error(self):
        questions = [{
            "question_number": 5,
            "automatic_analysis": {
                "answer_kind": "meerkeuze",
                "answer_text": "B",
                "cv_max_points": 1,
                "opgaven_max_points": 1,
                "points_match": True,
                "confidence": "hoog",
            },
        }]
        overrides = {
            5: {
                "question_number": 5,
                "action": "score_override",
                "score_points": 2,
                "award": "always",
                "source": "HA-1018-a-19-1-c-A2.pdf",
                "confidence": "explicit",
            }
        }
        automatic = main._automatic_answer_feedback_questions(questions, overrides)
        self.assertEqual(automatic[0]["cv_max_points"], 2)
        self.assertEqual(automatic[0]["opgaven_max_points"], 1)
        self.assertTrue(automatic[0]["points_match"])
        self.assertEqual(
            automatic[0]["question_number"],
            5,
        )

    def test_cv_supplement_score_override_requires_explicit_review_and_completion(self):
        supplement_text = (
            "Tweede aanvulling op het correctievoorschrift 2019-1, biologie havo. "
            "Op pagina 5 van het correctievoorschrift, bij vraag 5 moeten altijd "
            "2 scorepunten worden toegekend, ongeacht of er wel of geen antwoord "
            "gegeven is, en ongeacht het gegeven antwoord."
        )
        imported = self.client.post("/api/exams/import", files=[
            ("files", ("HA-1018-a-19-1-o.pdf", self.pdf_bytes("Vraag 5"), "application/pdf")),
            ("files", ("HA-1018-a-19-1-c.pdf", self.pdf_bytes("Correctievoorschrift vraag 5"), "application/pdf")),
            ("files", ("HA-1018-a-19-1-c-A2.pdf", self.pdf_bytes(supplement_text), "application/pdf")),
        ])
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        confirmed = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject": "biologie", "level": "havo", "year": 2019, "period": 1,
            "document_types": {
                "HA-1018-a-19-1-o.pdf": "opgaven",
                "HA-1018-a-19-1-c.pdf": "correctievoorschrift",
                "HA-1018-a-19-1-c-A2.pdf": "aanvulling_correctievoorschrift",
            },
        })
        self.assertEqual(confirmed.status_code, 200, confirmed.text)
        exam = main.STORE.get_exam(exam_id)
        supplement = next(
            item for item in exam["documents"]
            if item["filename"] == "HA-1018-a-19-1-c-A2.pdf"
        )
        main.STORE.complete_step(exam_id, "opgaven_starts", {
            "candidates": [{"question_number": 5, "accepted": True, "removed": False}]
        })
        main.STORE.complete_step(exam_id, "opgaven_fragments", {
            "expected_question_numbers": [5]
        })
        main.STORE.complete_step(exam_id, "supplement_starts", {
            "candidates": [{"question_number": 5, "accepted": True, "removed": False}]
        })
        main.STORE.complete_step(exam_id, "supplement_fragments", {
            "expected_question_numbers": [5]
        })
        fragment = {
            "selection_id": "trusted-fragment-5",
            "question_number": 5,
            "extracted_text": supplement_text,
            "segments": [{"filename": "fragment-5.png", "url": "/fragment-5.png", "page_number": 1}],
        }
        with patch(
            "examenverwerker.main._load_document_fragments",
            return_value={"questions": [fragment]},
        ):
            proposal = self.client.get(f"/api/exams/{exam_id}/cv-supplement")
            self.assertEqual(proposal.status_code, 200, proposal.text)
            suggestions = proposal.json()["fragments"][0]["suggested_score_overrides"]
            self.assertEqual(suggestions[0]["question_number"], 5)
            self.assertEqual(suggestions[0]["score_points"], 2)

            saved = self.client.post(f"/api/exams/{exam_id}/cv-supplement/review", json={
                "fragments": [{
                    "selection_id": "trusted-fragment-5",
                    "action": "score_override",
                    "reviewed": True,
                }]
            })
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(saved.json()["fragments"][0]["score_overrides"][0]["score_points"], 2)

        # Een opgeslagen concept is nog geen actieve correctie.
        exam = main.STORE.get_exam(exam_id)
        self.assertEqual(main._confirmed_score_overrides(exam), {})

        # Pas na expliciete afronding van de volledige aanvulling wordt de
        # bevestigde regel onderdeel van de scorevergelijking.
        main.STORE.complete_step(exam_id, "cv_aanvulling", {
            "document_sha256": supplement["sha256"],
            "fragments": saved.json()["fragments"],
            "reviewed_all_fragments": True,
        })
        exam = main.STORE.get_exam(exam_id)
        active = main._confirmed_score_overrides(exam)
        self.assertEqual(active[5]["score_points"], 2)
        self.assertEqual(active[5]["source"], "HA-1018-a-19-1-c-A2.pdf")

        # Een officiële, bevestigde correctie is geen onopgelost verschil
        # dat de docent nog handmatig moet toelichten in stap 11 of de eindcontrole.
        main.STORE.complete_step(exam_id, "cv_starts", {
            "candidates": [{"question_number": 5, "accepted": True, "removed": False}]
        })
        main.STORE.complete_step(exam_id, "opgaven_analyse", {
            "questions": [{"question_number": 5, "question_type": "meerkeuze", "max_points": 1}]
        })
        main.STORE.complete_step(exam_id, "antwoorden", {
            "questions": [{
                "question_number": 5, "answer_kind": "meerkeuze",
                "answer_text": "B", "cv_max_points": 1,
                "opgaven_max_points": 1, "reviewed": True,
            }]
        })
        relations = main.get_relations(exam_id)
        question = next(item for item in relations["questions"] if item["question_number"] == 5)
        self.assertEqual(question["cv_max_points"], 2)
        self.assertEqual(question["score_override"]["score_points"], 2)
        self.assertTrue(question["points_match"])
        self.assertEqual(relations["score_mismatches"], [])
        self.assertEqual(relations["score_override_count"], 1)

    def test_server_rejects_excluding_a_question_not_in_the_opgaven_fragments(self):
        imported = self.client.post("/api/exams/import", files=[
            ("files", ("opgaven.pdf", self.pdf_bytes("Vraag 1"), "application/pdf")),
            ("files", ("erratum.pdf", self.pdf_bytes("Erratum: vraag 1 vervalt."), "application/pdf")),
        ])
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject": "biologie", "level": "vwo", "year": 2019, "period": 1,
            "document_types": {"opgaven.pdf": "opgaven", "erratum.pdf": "erratum"},
        })
        main.STORE.complete_step(exam_id, "opgaven_fragments", {"expected_question_numbers": [1]})
        main.STORE.complete_step(exam_id, "snippets", {"reviewed": True})
        exam = main.STORE.get_exam(exam_id)
        erratum_document = next(item for item in exam["documents"] if item["filename"] == "erratum.pdf")
        response = self.client.post(f"/api/exams/{exam_id}/steps/erratum/complete", json={
            "reviewed": True,
            "excluded_question_numbers": [2],
            "source_document_sha256": erratum_document["sha256"],
        })
        self.assertEqual(response.status_code, 422)



if __name__ == "__main__":
    unittest.main()
