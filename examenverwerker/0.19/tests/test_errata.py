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
        page.insert_text((72, 72), text)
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
