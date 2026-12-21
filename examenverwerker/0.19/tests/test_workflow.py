"""Integratietests voor de eerste samenhangende applicatieversie.

De tests gebruiken kleine PDF's die ter plekke worden gemaakt. Daarmee
controleren we echte PDF-import, metadataherkenning, blijvende opslag,
server-side stapbeveiliging en het ongeldig maken van afhankelijke stappen.
"""
import io
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import fitz
from fastapi.testclient import TestClient

from examenverwerker import main
from examenverwerker.storage import Store
from examenverwerker.domain import (invalidate_dependents, changed_question_start_numbers,
                                       changed_question_start_details)


class WorkflowApplicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        main.DATA = root
        main.STORE = Store(root)
        self.client = TestClient(main.app)

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def pdf_bytes(text="Biologie vwo 2026 tijdvak 2"):
        document = fitz.open()
        page = document.new_page()
        page.insert_text((72, 72), text)
        result = document.tobytes()
        document.close()
        return result

    def import_sample(self):
        response = self.client.post("/api/exams/import", files=[
            ("files", ("biologie-vwo-2026-tv2-o.pdf", self.pdf_bytes(), "application/pdf")),
            ("files", ("biologie-vwo-2026-tv2-c.pdf", self.pdf_bytes("Correctievoorschrift biologie vwo 2026"), "application/pdf")),
        ])
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_automatic_final_review_returns_count_from_saved_questions(self):
        """Stap 16 geeft een geslaagde respons met de echte save_final_review-shape."""
        exam_id = "a" * 24
        exam = {"steps": {"relaties": {"evidence": {"questions": []}}}}
        review_result = {
            "questions": [{"question_number": 1, "resolution_note": ""}]
        }
        # De echte save_final_review()-respons bevat reviewed_count en
        # questions, maar géén question_count. Dit was de KeyError uit 0.21.22.
        saved_review = {
            "ok": True,
            "questions": [{
                "question_number": 1,
                "reviewed": True,
                "resolution_note": "",
            }],
            "reviewed_count": 1,
            "reviewed_all_questions": True,
            "unverified_scores": [],
            "complete": True,
        }
        with (
            patch.object(main.STORE, "get_exam", return_value=exam),
            patch.object(main, "get_final_review", return_value=review_result),
            patch.object(main, "save_final_review", return_value=saved_review) as save_review,
            patch.object(main, "complete_step", return_value={"changed": True}) as complete,
        ):
            response = self.client.post(
                f"/api/exams/{exam_id}/final-review/automatic-complete"
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["question_count"], 1)
        self.assertTrue(response.json()["complete"])
        self.assertTrue(response.json()["workflow_changed"])
        save_review.assert_called_once_with(exam_id, {
            "questions": [{
                "question_number": 1,
                "reviewed": True,
                "resolution_note": "",
            }]
        })
        complete.assert_called_once_with(
            exam_id,
            "eindcontrole",
            {"reviewed": True, "reviewed_all_questions": True},
        )

    def test_late_identical_question_start_autosave_cannot_reopen_approved_step(self):
        """Een vertraagde identieke autosave mag een afgeronde stap niet terugzetten."""
        result = self.import_sample()
        exam_id = result["exam_id"]
        approved = {
            "candidates": [{"id":"candidate-1", "question_number":1, "accepted":True}],
            "document_sha256": "a" * 64,
            "reviewed_all_pages": True,
        }
        main.STORE.complete_step(exam_id, "opgaven_starts", approved)

        # Simuleer een autosave die vóór de afrondklik is gestart, maar pas
        # daarna bij de opslaglaag aankomt. De inhoudelijke review is identiek.
        saved_as_draft = main.STORE.save_step_draft_preserving_identical_complete(
            exam_id,
            "opgaven_starts",
            approved,
            identity_fields=("candidates", "document_sha256"),
        )
        self.assertFalse(saved_as_draft)
        self.assertEqual(
            main.STORE.get_exam(exam_id)["steps"]["opgaven_starts"]["status"],
            "complete",
        )

        # Een echte wijziging moet de goedkeuring juist wel intrekken.
        changed = {
            **approved,
            "candidates": [{"id":"candidate-1", "question_number":2, "accepted":True}],
        }
        saved_as_draft = main.STORE.save_step_draft_preserving_identical_complete(
            exam_id,
            "opgaven_starts",
            changed,
            identity_fields=("candidates", "document_sha256"),
        )
        self.assertTrue(saved_as_draft)
        self.assertEqual(
            main.STORE.get_exam(exam_id)["steps"]["opgaven_starts"]["status"],
            "pending",
        )

    def test_context_page_without_question_start_is_allowed_to_have_no_technical_anchor(self):
        """Een contextpagina zonder vraagstart blijft geldig en heeft een leeg anker."""
        candidates = [
            {"question_number": 1, "page_index": 1, "accepted": True, "pdf_bbox": [70, 100, 100, 120]},
            {"question_number": 2, "page_index": 3, "accepted": True, "pdf_bbox": [70, 100, 100, 120]},
        ]
        self.assertIsNone(main._context_page_anchor_question_number(candidates, 8))
        self.assertEqual(main._context_page_anchor_question_number(candidates, 2), 1)
        self.assertEqual(main._context_page_anchor_question_number(candidates, 4), 2)

    def test_stitched_exam_cache_avoids_rebuilding_unchanged_source(self):
        """Terugnavigeren naar stap 3 mag geen nieuwe render-/stitchronde starten."""
        document = fitz.open()
        document.new_page()  # Voorblad wordt standaard overgeslagen.
        page = document.new_page()
        page.insert_text((70, 100), "Vraag 1: beschrijf de cel.")
        root = Path(self.temp.name)
        pdf_path = root / "cache-source.pdf"
        document.save(pdf_path)
        document.close()

        output_path = root / "derived" / "exam-long.png"
        source_hash = main.STORE.sha256(pdf_path)
        first = main._load_or_build_stitched_exam(pdf_path, output_path, source_hash)
        self.assertTrue(output_path.is_file())
        self.assertTrue(output_path.with_suffix(".metadata.json").is_file())

        # De tweede aanroep moet de PNG en metadata uit de cache lezen. Als
        # de renderer toch wordt aangeroepen, faalt deze test direct.
        with patch.object(main, "build_stitched_exam", side_effect=AssertionError("onverwachte herbouw")):
            second = main._load_or_build_stitched_exam(pdf_path, output_path, source_hash)
        self.assertEqual(first["pages"], second["pages"])
        self.assertEqual(first["height"], second["height"])
        self.assertTrue(second["white_row_ranges"])

    def test_stitched_fragments_preserve_the_full_page_width(self):
        """Een lange fragmentafbeelding mag geen linker- of rechterkolom afsnijden."""
        document = fitz.open()
        page = document.new_page(width=600, height=800)
        page.insert_text((90, 110), "Vraag 1: beschrijf de functie van het celmembraan.")
        root = Path(self.temp.name)
        pdf_path = root / "full-width-source.pdf"
        document.save(pdf_path)
        document.close()

        output_path = root / "derived" / "full-width.png"
        main.build_stitched_exam(pdf_path, output_path, start_page=0)

        from PIL import Image
        with Image.open(output_path) as rendered:
            # 600 PDF-punten × 1,25 renderfactor = 750 pixels.
            # De volledige paginabreedte blijft behouden, ook als de inhoud
            # zelf slechts een smalle strook in het midden van de pagina beslaat.
            self.assertEqual(rendered.width, 750)

    def test_cv_stitched_image_stops_before_administrative_end_section(self):
        """De lange CV-werkstrook eindigt vóór de administratieve slotpagina."""
        document = fitz.open()
        model = document.new_page(width=600, height=800)
        model.insert_text((70, 100), "4 Beoordelingsmodel")
        model.insert_text((70, 140), "1 maximumscore 1")
        model.insert_text((70, 170), "B 1")
        administration = document.new_page(width=600, height=800)
        administration.insert_text((70, 60), "5 Aanleveren scores")
        root = Path(self.temp.name)
        pdf_path = root / "cv-with-administration.pdf"
        document.save(pdf_path)
        document.close()

        self.assertEqual(main._stitched_end_page(pdf_path, "correctievoorschrift"), 0)
        output_path = root / "derived" / "cv-long.png"
        metadata = main._load_or_build_stitched_exam(
            pdf_path, output_path, main.STORE.sha256(pdf_path),
            start_page=0, end_page=0,
        )
        self.assertEqual([page["page_number"] for page in metadata["pages"]], [1])

    def test_single_page_workbook_is_not_mistaken_for_a_cover_only_opgavenboekje(self):
        """Een uitwerkbijlage van één pagina bevat vaak direct de antwoorden."""
        opgaven = fitz.open()
        opgaven.new_page().insert_text((70, 100), "Omslag opgaven")
        opgaven.new_page().insert_text((70, 100), "1. Beschrijf de functie van het celmembraan.")
        opgaven_bytes = opgaven.tobytes()
        opgaven.close()

        # Deze uitwerkbijlage heeft bewust maar één pagina. Anders dan bij het
        # opgavenboekje mag de renderer de eerste pagina hier niet overslaan:
        # er is geen afzonderlijke omslagpagina verondersteld.
        workbook = fitz.open()
        workbook.new_page().insert_text((70, 100), "Vraag 1 — Noteer uw antwoord.")
        workbook_bytes = workbook.tobytes()
        workbook.close()

        imported = self.client.post("/api/exams/import", files=[
            ("files", ("biologie-vwo-2026-tv2-o.pdf", opgaven_bytes, "application/pdf")),
            ("files", ("biologie-vwo-2026-tv2-u.pdf", workbook_bytes, "application/pdf")),
        ])
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        confirmed = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{
                "biologie-vwo-2026-tv2-o.pdf":"opgaven",
                "biologie-vwo-2026-tv2-u.pdf":"uitwerkbijlage",
            },
        })
        self.assertEqual(confirmed.status_code, 200, confirmed.text)

        stitched = self.client.get(
            f"/api/exams/{exam_id}/stitched-document/uitwerkbijlage"
        )
        self.assertEqual(stitched.status_code, 200, stitched.text)
        self.assertEqual(len(stitched.json()["pages"]), 1)
        self.assertEqual(stitched.json()["pages"][0]["page_number"], 1)

    def test_cv_fragment_with_unapproved_question_number_is_reported_explicitly(self):
        """Een CV-selectie zonder goedgekeurde vraagstart mag niet stil verdwijnen."""
        cv = fitz.open()
        page = cv.new_page(width=600, height=800)
        page.insert_text((70, 80), "4 Beoordelingsmodel")
        page.insert_text((70, 130), "1 maximumscore 2")
        page.insert_text((90, 165), "Antwoord en beoordelingsregel.")
        cv_bytes = cv.tobytes()
        cv.close()

        imported = self.client.post("/api/exams/import", files=[
            ("files", ("biologie-vwo-2026-tv2-c.pdf", cv_bytes, "application/pdf")),
        ])
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        confirmed = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{"biologie-vwo-2026-tv2-c.pdf":"correctievoorschrift"},
        })
        self.assertEqual(confirmed.status_code, 200, confirmed.text)

        # Simuleer de eerder goedgekeurde CV-vraagstarts: alleen vraag 1 bestaat.
        main.STORE.complete_step(exam_id, "cv_starts", {
            "candidates":[{
                "id":"cv-q1", "question_number":1, "page_index":0,
                "pdf_bbox":[70.0, 130.0, 85.0, 145.0],
                "text":"1 maximumscore 2", "accepted":True, "removed":False,
            }],
            "document_sha256": imported.json()["documents"][0]["sha256"],
        })
        stitched = self.client.get(f"/api/exams/{exam_id}/stitched-document/correctievoorschrift")
        self.assertEqual(stitched.status_code, 200, stitched.text)
        white_ranges = stitched.json()["white_row_ranges"]
        self.assertTrue(white_ranges)
        top, bottom = white_ranges[0][0], white_ranges[-1][1]

        saved = self.client.post(
            f"/api/exams/{exam_id}/stitched-document/correctievoorschrift/review",
            json={"selections":[{
                "id":"cv-q28", "type":"vraag", "top":top, "bottom":bottom,
                "question_numbers":[28], "label":"Vraag 28",
            }], "reviewed":False},
        )
        self.assertEqual(saved.status_code, 200, saved.text)

        fragments = self.client.get(
            f"/api/exams/{exam_id}/document-question-fragments/correctievoorschrift"
        )
        self.assertEqual(fragments.status_code, 409)
        self.assertIn("vraag 28", fragments.json()["detail"])
        self.assertIn("stap 7", fragments.json()["detail"])

    def test_stitched_baseline_is_ignored_when_image_fingerprint_has_changed(self):
        old_baseline = [{
            "id": "q1", "type": "vraag", "top": 100, "bottom": 200,
            "question_numbers": [1],
        }]
        previous = {
            "stitched_selections": [{
                "id": "q1", "type": "vraag", "top": 110, "bottom": 210,
                "question_numbers": [1],
            }],
            "automatic_stitched_image_sha256": "old-image-sha",
            "automatic_stitched_selections": old_baseline,
            "detector_stitched_selections": old_baseline,
            "boundary_baseline_source": "captured_displayed_proposal",
        }
        stale_payload = {
            "automatic_stitched_selections": old_baseline,
            "detector_stitched_selections": old_baseline,
            "boundary_baseline_source": "captured_displayed_proposal",
            "boundary_baseline_image_sha256": "old-image-sha",
        }

        displayed, detector, source = main._boundary_baseline_from_request(
            stale_payload,
            previous,
            image_hash="new-image-sha",
            image_height=500,
            white_rows=[[90, 100], [190, 200], [200, 210], [210, 220]],
            allow_context=False,
        )

        self.assertEqual(displayed, [])
        self.assertEqual(detector, [])
        self.assertEqual(source, "manual_only")

    def test_empty_automatic_stitched_proposal_is_manual_only(self):
        displayed, detector, source = main._boundary_baseline_from_request(
            {
                "automatic_stitched_selections": [],
                "detector_stitched_selections": [],
                "boundary_baseline_source": "captured_displayed_proposal",
                "boundary_baseline_image_sha256": "same-image-sha",
            },
            {},
            image_hash="same-image-sha",
            image_height=300,
            white_rows=[[90, 100], [190, 200]],
            allow_context=False,
        )
        self.assertEqual(displayed, [])
        self.assertEqual(detector, [])
        self.assertEqual(source, "manual_only")

    def test_missing_auto_baseline_is_manual_only_even_without_prior_review(self):
        displayed, detector, source = main._boundary_baseline_from_request(
            {},
            {},
            image_hash="new-image-sha",
            image_height=300,
            white_rows=[[90, 100], [190, 200]],
            allow_context=False,
        )
        self.assertEqual(displayed, [])
        self.assertEqual(detector, [])
        self.assertEqual(source, "manual_only")

    def test_stitched_baseline_uses_captured_auto_positions_for_same_image(self):
        automatic = [{
            "id": "q1", "type": "vraag", "top": 100, "bottom": 200,
            "question_numbers": [1],
        }]
        result = main._boundary_baseline_from_request(
            {
                "automatic_stitched_selections": automatic,
                "detector_stitched_selections": automatic,
                "boundary_baseline_source": "captured_displayed_proposal",
                "boundary_baseline_image_sha256": "same-image-sha",
            },
            {},
            image_hash="same-image-sha",
            image_height=300,
            white_rows=[[90, 100], [190, 200]],
            allow_context=False,
        )
        self.assertEqual(result[0][0]["top"], 100)
        self.assertEqual(result[0][0]["bottom"], 200)
        self.assertEqual(result[2], "captured_displayed_proposal")

    def test_step_six_uses_stitched_workbook_selections_for_final_fragments(self):
        """Stap 6 gebruikt dezelfde doorlopende selectiewerkruimte als stap 3."""
        opgaven = fitz.open()
        cover = opgaven.new_page()
        cover.insert_text((70, 100), "Biologie vwo 2026")
        question_page = opgaven.new_page()
        question_page.insert_text((70, 100), "1. Beschrijf de functie van het celmembraan.")
        opgaven_bytes = opgaven.tobytes()
        opgaven.close()

        workbook = fitz.open()
        workbook.new_page().insert_text((70, 100), "Uitwerkbijlage biologie")
        workbook_page = workbook.new_page()
        workbook_page.insert_text((70, 100), "1. Noteer uw antwoord.")
        workbook_bytes = workbook.tobytes()
        workbook.close()

        imported = self.client.post("/api/exams/import", files=[
            ("files", ("biologie-vwo-2026-tv2-o.pdf", opgaven_bytes, "application/pdf")),
            ("files", ("biologie-vwo-2026-tv2-u.pdf", workbook_bytes, "application/pdf")),
        ])
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        confirmed = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{
                "biologie-vwo-2026-tv2-o.pdf":"opgaven",
                "biologie-vwo-2026-tv2-u.pdf":"uitwerkbijlage",
            },
        })
        self.assertEqual(confirmed.status_code, 200, confirmed.text)

        starts = self.client.get(
            f"/api/exams/{exam_id}/document-question-starts/uitwerkbijlage"
        )
        self.assertEqual(starts.status_code, 200, starts.text)
        candidates = starts.json()["candidates"]
        self.assertEqual([item["question_number"] for item in candidates], [1])
        saved_starts = self.client.post(
            f"/api/exams/{exam_id}/document-question-starts/uitwerkbijlage/review",
            json={"candidates":candidates},
        )
        self.assertEqual(saved_starts.status_code, 200, saved_starts.text)
        completed_starts = self.client.post(
            f"/api/exams/{exam_id}/steps/uitwerk_starts/complete",
            json={"reviewed":True, "reviewed_all_pages":True},
        )
        self.assertEqual(completed_starts.status_code, 200, completed_starts.text)

        stitched = self.client.get(
            f"/api/exams/{exam_id}/stitched-document/uitwerkbijlage"
        )
        self.assertEqual(stitched.status_code, 200, stitched.text)
        white_ranges = stitched.json()["white_row_ranges"]
        self.assertTrue(white_ranges)
        # Kies twee geldige witte rijen rond de tekststrook. De test gebruikt
        # uitsluitend servergerapporteerde grenzen, net als de browser.
        first = white_ranges[0]
        last = white_ranges[-1]
        top = first[0]
        bottom = last[1]
        self.assertGreater(bottom, top)

        displayed_baseline = stitched.json()["automatic_stitched_selections"]
        detector_baseline = stitched.json()["detector_stitched_selections"]
        self.assertEqual(len(displayed_baseline), 1)
        self.assertEqual(len(detector_baseline), 1)
        saved_selection = self.client.post(
            f"/api/exams/{exam_id}/stitched-document/uitwerkbijlage/review",
            json={
                "selections":[{
                    "id":"workbook-q1", "type":"vraag", "top":top, "bottom":bottom,
                    "question_numbers":[1], "label":"Vraag 1",
                }],
                "reviewed":True,
                "automatic_stitched_selections": displayed_baseline,
                "detector_stitched_selections": detector_baseline,
                "boundary_baseline_source": stitched.json()["boundary_baseline_source"],
                "boundary_baseline_image_sha256": stitched.json()["stitched_image_sha256"],
            },
        )
        self.assertEqual(saved_selection.status_code, 200, saved_selection.text)
        saved_evidence = main.STORE.get_exam(exam_id)["steps"]["uitwerk_fragments"]["evidence"]
        self.assertEqual(
            [
                (item["type"], item["top"], item["bottom"], item["question_numbers"])
                for item in saved_evidence["automatic_stitched_selections"]
            ],
            [
                (item["type"], item["top"], item["bottom"], item["question_numbers"])
                for item in displayed_baseline
            ],
        )
        self.assertEqual(
            [
                (item["type"], item["top"], item["bottom"], item["question_numbers"])
                for item in saved_evidence["detector_stitched_selections"]
            ],
            [
                (item["type"], item["top"], item["bottom"], item["question_numbers"])
                for item in detector_baseline
            ],
        )
        self.assertEqual(
            saved_evidence["automatic_stitched_image_sha256"],
            stitched.json()["stitched_image_sha256"],
        )
        boundary_feedback = main.STORE.list_fragment_feedback(
            "fragment_boundaries:uitwerkbijlage_stitched_pixels"
        )
        self.assertEqual(len(boundary_feedback), 1)
        self.assertEqual(
            len(boundary_feedback[0]["accepted"]["examples"]), 1
        )
        self.assertNotIn("label", str(boundary_feedback[0]["accepted"]))

        fragments = self.client.get(
            f"/api/exams/{exam_id}/document-question-fragments/uitwerkbijlage"
        )
        self.assertEqual(fragments.status_code, 200, fragments.text)
        self.assertEqual(fragments.json()["question_count"], 1)
        self.assertTrue(fragments.json()["questions"][0]["stitched"])
        self.assertEqual(fragments.json()["questions"][0]["question_number"], 1)

        # Simuleer dat dezelfde bron-PDF inmiddels een gewijzigde gestitchte
        # afbeelding heeft opgeleverd, terwijl de vorige automatische grenzen
        # alleen bij de oude afbeelding hoorden. De laatste docentselectie blijft
        # behouden, maar mag niet met opnieuw berekende grenzen worden vergeleken.
        stale_evidence = {
            **saved_evidence,
            "stitched_image_sha256": "stale-image-hash",
            "automatic_stitched_image_sha256": "stale-image-hash",
            "boundary_baseline_image_sha256": "stale-image-hash",
        }
        main.STORE.save_step_draft(exam_id, "uitwerk_fragments", stale_evidence)

        refreshed = self.client.get(
            f"/api/exams/{exam_id}/stitched-document/uitwerkbijlage"
        )
        self.assertEqual(refreshed.status_code, 200, refreshed.text)
        self.assertEqual(refreshed.json()["boundary_baseline_source"], "manual_only")
        self.assertEqual(refreshed.json()["automatic_stitched_selections"], [])
        self.assertTrue(refreshed.json()["selection_warning"])

        manual_payload = {
            "selections": refreshed.json()["selections"],
            "reviewed": True,
            "automatic_stitched_selections": [],
            "detector_stitched_selections": [],
            "boundary_baseline_source": "manual_only",
            "boundary_baseline_image_sha256": refreshed.json()["stitched_image_sha256"],
        }
        with patch.object(
            main,
            "_build_visual_stitched_detector_proposals",
            side_effect=AssertionError("Manual-only herstel mag de detector niet opnieuw draaien."),
        ):
            manual_saved = self.client.post(
                f"/api/exams/{exam_id}/stitched-document/uitwerkbijlage/review",
                json=manual_payload,
            )
        self.assertEqual(manual_saved.status_code, 200, manual_saved.text)
        manual_evidence = main.STORE.get_exam(exam_id)["steps"]["uitwerk_fragments"]["evidence"]
        self.assertEqual(manual_evidence["boundary_baseline_source"], "manual_only")
        self.assertEqual(manual_evidence["automatic_stitched_selections"], [])
        manual_feedback = main.STORE.list_fragment_feedback(
            "fragment_boundaries:uitwerkbijlage_stitched_pixels"
        )[-1]
        self.assertFalse(manual_feedback["automatic"]["baseline_available"])
        self.assertTrue(manual_feedback["summary"]["manual_only"])
        self.assertNotIn("start_offset", str(manual_feedback["accepted"]))
        self.assertNotIn("end_offset", str(manual_feedback["accepted"]))

    def test_legacy_automatic_context_link_is_repaired_without_changing_manual_links(self):
        """Heropenen van oude examens herstelt alleen de oude automatische koppeling."""
        selections = [
            {
                "id":"q38", "type":"vraag", "top":150, "bottom":190,
                "question_numbers":[38], "page_number":2, "label":"Vraag 38",
            },
            {
                "id":"q39", "type":"vraag", "top":200, "bottom":240,
                "question_numbers":[39], "page_number":2, "label":"Vraag 39",
            },
            {
                "id":"auto-context-between-37-38",
                "type":"context",
                "top":100,
                "bottom":150,
                "question_numbers":[37],
                "page_number":2,
                "label":"Automatisch contextvoorstel — inhoud na de voorafgaande vraag",
            },
            {
                "id":"manual-context-1",
                "type":"context",
                "top":250,
                "bottom":300,
                "question_numbers":[38, 39],
                "label":"Door docent gekoppelde context",
            },
        ]

        repaired = main._repair_automatic_context_links(selections)
        repaired_auto = next(item for item in repaired if item["id"] == "auto-context-between-37-38")
        repaired_manual = next(item for item in repaired if item["id"] == "manual-context-1")

        self.assertEqual(repaired_auto["question_numbers"], [38, 39])
        self.assertIn("bijbehorende vragen", repaired_auto["label"])
        # Handmatig gekozen koppelingen met meerdere vraagnummers blijven
        # ongewijzigd; de migratie mag geen inhoudelijke docentkeuze overschrijven.
        self.assertEqual(repaired_manual["question_numbers"], [38, 39])
        self.assertEqual(repaired_manual["label"], "Door docent gekoppelde context")

    def test_legacy_context_without_page_metadata_is_left_for_manual_review(self):
        # Een oud contextfragment zonder bronpagina mag niet langer globaal
        # aan de eerstvolgende vraagstarts worden gekoppeld.
        selections = [
            {
                "id":"q38", "type":"vraag", "top":150, "bottom":190,
                "question_numbers":[38], "label":"Vraag 38",
            },
            {
                "id":"q39", "type":"vraag", "top":200, "bottom":240,
                "question_numbers":[39], "label":"Vraag 39",
            },
            {
                "id":"auto-context-between-37-38",
                "type":"context", "top":100, "bottom":150,
                "question_numbers":[37],
                "label":"Automatisch contextvoorstel — inhoud na de voorafgaande vraag",
            },
        ]

        repaired = main._repair_automatic_context_links(selections)
        context = next(item for item in repaired if item["type"] == "context")

        self.assertEqual(context["question_numbers"], [])
        self.assertIn("bronpagina ontbreekt", context["label"])

    def test_exam_title_uses_the_common_base_for_every_document_suffix(self):
        # De titel mag niet afhangen van de volgorde waarin de gebruiker
        # opgaven, CV, uitwerkbijlage of aanvulling selecteert.
        for filename in (
            "biologie-vwo-2026-tv2-o.pdf",
            "biologie-vwo-2026-tv2-c.pdf",
            "biologie-vwo-2026-tv2-u.pdf",
            "biologie-vwo-2026-tv2-a.pdf",
            "biologie-vwo-2026-tv2-c-a.pdf",
            "biologie-vwo-2026-tv2-c-a-aanvulling.pdf",
        ):
            with self.subTest(filename=filename):
                self.assertEqual(
                    main._exam_title_from_filename(filename),
                    "biologie-vwo-2026-tv2",
                )

    def test_import_detects_document_suffix_and_persists_originals(self):
        result = self.import_sample()
        self.assertEqual(len(result["documents"]), 2)
        self.assertEqual(result["documents"][0]["metadata"]["document_type"], "opgaven")
        self.assertEqual(result["documents"][0]["metadata"]["level"], "vwo")
        self.assertEqual(result["documents"][0]["metadata"]["year"], 2026)
        self.assertEqual(result["documents"][0]["metadata"]["period"], 2)
        self.assertEqual(result["documents"][1]["metadata"]["document_type"], "correctievoorschrift")
        exam = self.client.get(f"/api/exams/{result['exam_id']}").json()
        self.assertEqual(exam["documents"][0]["page_count"], 1)
        self.assertEqual(len(exam["documents"][0]["sha256"]), 64)

    def test_metadata_draft_is_persisted_without_confirming_exam(self):
        result = self.import_sample()
        exam_id = result["exam_id"]
        response = self.client.post(f"/api/exams/{exam_id}/metadata/draft", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":None,
            "document_types":{"biologie-vwo-2026-tv2-o.pdf":"opgaven"}
        })
        self.assertEqual(response.status_code, 200, response.text)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertFalse(exam["confirmed"])
        self.assertEqual(exam["steps"]["metadata_draft"]["evidence"]["level"], "vwo")
        self.assertIsNone(exam["steps"]["metadata_draft"]["evidence"]["period"])

    def test_metadata_requires_all_fields_and_document_types(self):
        result = self.import_sample()
        exam_id = result["exam_id"]
        bad = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={"subject":"biologie"})
        self.assertEqual(bad.status_code, 422)
        good = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{"biologie-vwo-2026-tv2-o.pdf":"opgaven", "biologie-vwo-2026-tv2-c.pdf":"correctievoorschrift"}
        })
        self.assertEqual(good.status_code, 200, good.text)
        # Bevestigde metadata wordt vergeleken met de oorspronkelijke
        # automatische suggesties, één voorbeeld per bronbestand.
        metadata_feedback = main.STORE.list_fragment_feedback("metadata")
        self.assertEqual(len(metadata_feedback), 2)
        repeated = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{
                "biologie-vwo-2026-tv2-o.pdf":"opgaven",
                "biologie-vwo-2026-tv2-c.pdf":"correctievoorschrift",
            },
        })
        self.assertEqual(repeated.status_code, 200, repeated.text)
        self.assertEqual(len(main.STORE.list_fragment_feedback("metadata")), 2)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertTrue(exam["confirmed"])
        self.assertEqual(exam["steps"]["metadata"]["status"], "complete")

        # Na bevestiging moet de workflow de metadatafase overslaan en
        # direct de eerste inhoudelijke stap aanbieden. Dit controleert de
        # serverstatus waarop de browser zijn volgende scherm baseert.
        workflow = self.client.get("/api/workflow").json()
        completed = {
            key for key, step in exam["steps"].items()
            if step["status"] == "complete"
        }
        next_step = next(step for step in workflow if step["key"] not in completed)
        self.assertEqual(next_step["key"], "opgaven_starts")

    def test_step_cannot_skip_prerequisites_or_omit_evidence(self):
        result = self.import_sample()
        exam_id = result["exam_id"]
        blocked = self.client.post(f"/api/exams/{exam_id}/steps/opgaven_fragments/complete", json={"reviewed":True})
        self.assertEqual(blocked.status_code, 409)
        self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{"biologie-vwo-2026-tv2-o.pdf":"opgaven", "biologie-vwo-2026-tv2-c.pdf":"correctievoorschrift"}
        })
        missing_evidence = self.client.post(f"/api/exams/{exam_id}/steps/opgaven_starts/complete", json={})
        self.assertEqual(missing_evidence.status_code, 422)

    def test_reopening_metadata_marks_dependent_approvals_pending_and_preserves_evidence(self):
        """Metadatawijzigingen bewaren eerder werk, maar trekken goedkeuringen in."""
        result = self.import_sample()
        exam_id = result["exam_id"]
        self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{"biologie-vwo-2026-tv2-o.pdf":"opgaven", "biologie-vwo-2026-tv2-c.pdf":"correctievoorschrift"}
        })
        evidence = {"reviewed":True, "candidate_count":39, "custom_note":"behouden"}
        main.STORE.complete_step(exam_id, "opgaven_starts", evidence)
        response = self.client.post(f"/api/exams/{exam_id}/steps/metadata/invalidate")
        self.assertEqual(response.status_code, 200)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertEqual(exam["steps"]["metadata"]["status"], "pending")
        self.assertEqual(exam["steps"]["opgaven_starts"]["status"], "pending")
        self.assertEqual(exam["steps"]["opgaven_starts"]["evidence"], evidence)

    def test_reopening_metadata_preserves_dependents_until_values_change(self):
        """Alleen een gewijzigde metadata-bevestiging maakt vervolgstappen ongeldig."""
        exam_id = self.import_sample()["exam_id"]
        original = {
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{
                "biologie-vwo-2026-tv2-o.pdf":"opgaven",
                "biologie-vwo-2026-tv2-c.pdf":"correctievoorschrift",
            },
        }
        self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json=original)
        evidence = {"candidates":[{"question_number":1,"accepted":True}]}
        main.STORE.complete_step(exam_id, "opgaven_starts", evidence)

        reopened = self.client.post(f"/api/exams/{exam_id}/steps/metadata/reopen")
        self.assertEqual(reopened.status_code, 200, reopened.text)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertEqual(exam["steps"]["opgaven_starts"]["status"], "complete")

        unchanged = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json=original)
        self.assertEqual(unchanged.status_code, 200, unchanged.text)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertEqual(exam["steps"]["opgaven_starts"]["status"], "complete")

        self.client.post(f"/api/exams/{exam_id}/steps/metadata/reopen")
        revised = {**original, "period":1}
        changed = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json=revised)
        self.assertEqual(changed.status_code, 200, changed.text)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertEqual(exam["steps"]["opgaven_starts"]["status"], "pending")
        self.assertEqual(exam["steps"]["opgaven_starts"]["evidence"], evidence)

    def test_reopening_a_step_does_not_invalidate_downstream_when_unchanged(self):
        """Een identieke herbevestiging behoudt downstream-goedkeuringen."""
        exam_id = self.import_sample()["exam_id"]
        metadata = {
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{
                "biologie-vwo-2026-tv2-o.pdf":"opgaven",
                "biologie-vwo-2026-tv2-c.pdf":"correctievoorschrift",
            },
        }
        self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json=metadata)
        main.STORE.complete_step(exam_id, "cv_fragments", {"reviewed":True})
        approved = {"reviewed":True, "not_required":True}
        main.STORE.complete_step(exam_id, "cv_aanvulling", approved)
        downstream = {"questions":[{"question_number":1,"answer_text":"juist"}]}
        main.STORE.complete_step(exam_id, "antwoorden", downstream)

        reopened = self.client.post(f"/api/exams/{exam_id}/steps/cv_aanvulling/reopen")
        self.assertEqual(reopened.status_code, 200, reopened.text)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertEqual(exam["steps"]["antwoorden"]["status"], "complete")

        completed = self.client.post(
            f"/api/exams/{exam_id}/steps/cv_aanvulling/complete",
            json=approved,
        )
        self.assertEqual(completed.status_code, 200, completed.text)
        self.assertFalse(completed.json()["changed"])
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertEqual(exam["steps"]["antwoorden"]["status"], "complete")

    def test_reopening_metadata_invalidates_all_later_steps(self):
        self.assertIn("publicatie", invalidate_dependents("metadata"))
        self.assertIn("eindcontrole", invalidate_dependents("metadata"))

    def test_preview_returns_png_for_original_page(self):
        result = self.import_sample()
        doc = self.client.get(f"/api/exams/{result['exam_id']}").json()["documents"][0]
        response = self.client.get(f"/api/exams/{result['exam_id']}/documents/{doc['id']}/preview/0")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "image/png")
        self.assertTrue(response.content.startswith(b"\x89PNG"))

    def test_duplicate_exam_requires_confirmation_and_replaces_old_processing(self):
        """Een identieke PDF-verzameling mag alleen na bevestiging worden vervangen."""
        opgaven_pdf = self.pdf_bytes()
        cv_pdf = self.pdf_bytes("Correctievoorschrift biologie vwo 2026")
        original_files = [
            ("files", ("biologie-vwo-2026-tv2-o.pdf", opgaven_pdf, "application/pdf")),
            ("files", ("biologie-vwo-2026-tv2-c.pdf", cv_pdf, "application/pdf")),
        ]
        original_response = self.client.post("/api/exams/import", files=original_files)
        self.assertEqual(original_response.status_code, 200, original_response.text)
        original = original_response.json()

        # Zelfde bronbestanden, maar in omgekeerde uploadvolgorde.
        duplicate_files = [
            ("files", ("biologie-vwo-2026-tv2-c.pdf", cv_pdf, "application/pdf")),
            ("files", ("biologie-vwo-2026-tv2-o.pdf", opgaven_pdf, "application/pdf")),
        ]
        duplicate = self.client.post("/api/exams/import", files=duplicate_files)
        self.assertEqual(duplicate.status_code, 409)
        detail = duplicate.json()["detail"]
        self.assertEqual(detail["code"], "duplicate_exam")
        self.assertEqual(detail["exam_id"], original["exam_id"])

        # De bevestigde vervanging maakt een nieuw examen en verwijdert de
        # oude databasegegevens inclusief alle bijbehorende workflowstappen.
        replacement_files = [
            ("files", ("biologie-vwo-2026-tv2-c.pdf", cv_pdf, "application/pdf")),
            ("files", ("biologie-vwo-2026-tv2-o.pdf", opgaven_pdf, "application/pdf")),
        ]
        replacement = self.client.post(
            "/api/exams/import",
            data={"replace_exam_id": original["exam_id"]},
            files=replacement_files,
        )
        self.assertEqual(replacement.status_code, 200, replacement.text)
        self.assertNotEqual(replacement.json()["exam_id"], original["exam_id"])
        self.assertEqual(self.client.get(f"/api/exams/{original['exam_id']}").status_code, 404)
        self.assertEqual(self.client.get(f"/api/exams/{replacement.json()['exam_id']}").status_code, 200)

    def test_reopening_metadata_preserves_values_and_clears_confirmation(self):
        """Metadata opnieuw openen bewaart de oude invoer als bewerkbaar concept."""
        result = self.import_sample()
        exam_id = result["exam_id"]
        metadata = {
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{
                "biologie-vwo-2026-tv2-o.pdf":"opgaven",
                "biologie-vwo-2026-tv2-c.pdf":"correctievoorschrift"
            }
        }
        self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json=metadata)
        response = self.client.post(f"/api/exams/{exam_id}/steps/metadata/reopen")
        self.assertEqual(response.status_code, 200, response.text)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertFalse(exam["confirmed"])
        self.assertEqual(exam["steps"]["metadata_draft"]["evidence"], metadata)
        self.assertNotIn("metadata", exam["steps"])

    def test_relation_audit_does_not_require_per_question_checkboxes(self):
        """Normale koppelingen worden automatisch gecontroleerd; één afrondactie volstaat."""
        exam_id = self.import_sample()["exam_id"]
        self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{
                "biologie-vwo-2026-tv2-o.pdf":"opgaven",
                "biologie-vwo-2026-tv2-c.pdf":"correctievoorschrift",
            },
        })
        main.STORE.save_step_draft(exam_id, "opgaven_starts", {
            "candidates":[{"question_number":1,"accepted":True,"removed":False}]
        })
        main.STORE.save_step_draft(exam_id, "cv_starts", {
            "candidates":[{"question_number":1,"accepted":True,"removed":False}]
        })
        main.STORE.save_step_draft(exam_id, "uitwerk_starts", {"not_applicable":True})
        main.STORE.save_step_draft(exam_id, "opgaven_analyse", {
            "questions":[{"question_number":1,"max_points":2}]
        })
        self.assertEqual(
            self.client.get(f"/api/exams/{exam_id}/relations").json()["missing_answers"],
            [1],
        )
        main.STORE.save_step_draft(exam_id, "antwoorden", {
            "questions":[{"question_number":1,"cv_max_points":2}]
        })

        # De browser hoeft geen lijst met aangevinkte vragen meer te versturen.
        saved = self.client.post(f"/api/exams/{exam_id}/relations/review", json={})
        self.assertEqual(saved.status_code, 200, saved.text)
        evidence = saved.json()
        self.assertTrue(evidence["complete"])
        self.assertTrue(evidence["reviewed_all_questions"])
        self.assertEqual(evidence["reviewed_count"], 1)
        self.assertTrue(evidence["questions"][0]["reviewed"])

        # Alleen de echte voorgangers van stap 11 hoeven voor deze API-test
        # als afgerond te zijn vastgelegd.
        # Dit examen heeft geen uitwerkbijlage en geen CV-aanvulling. Alleen
        # de werkelijk aanwezige antwoordstap is daarom een vereiste voorganger.
        main.STORE.complete_step(exam_id, "antwoorden", {
            "questions":[{"question_number":1,"cv_max_points":2}]
        })
        completed = self.client.post(
            f"/api/exams/{exam_id}/steps/relaties/complete",
            json={"reviewed":True,"reviewed_all_questions":True},
        )
        self.assertEqual(completed.status_code, 200, completed.text)

    def test_relation_audit_requires_explanation_only_for_score_mismatches(self):
        """Een afwijkende maximumscore vraagt een toelichting, geen afvinklijst."""
        exam_id = self.import_sample()["exam_id"]
        main.STORE.save_step_draft(exam_id, "opgaven_starts", {
            "candidates":[{"question_number":1,"accepted":True,"removed":False}]
        })
        main.STORE.save_step_draft(exam_id, "cv_starts", {
            "candidates":[{"question_number":1,"accepted":True,"removed":False}]
        })
        main.STORE.save_step_draft(exam_id, "uitwerk_starts", {"not_applicable":True})
        main.STORE.save_step_draft(exam_id, "opgaven_analyse", {
            "questions":[{"question_number":1,"max_points":2}]
        })
        main.STORE.save_step_draft(exam_id, "antwoorden", {
            "questions":[{"question_number":1,"cv_max_points":3}]
        })
        self.assertEqual(self.client.get(f"/api/exams/{exam_id}/relations").json()["score_mismatches"][0]["question_number"], 1)

        # Zonder toelichting blijft alleen deze concrete afwijking openstaan.
        saved = self.client.post(f"/api/exams/{exam_id}/relations/review", json={})
        self.assertFalse(saved.json()["complete"])
        saved = self.client.post(
            f"/api/exams/{exam_id}/relations/review",
            json={"questions":[{"question_number":1,"note":"Het CV kent hier bewust een extra beoordelingspunt toe."}]},
        )
        self.assertTrue(saved.json()["complete"])
        self.assertEqual(saved.json()["unresolved_score_mismatches"], [])
        main.STORE.complete_step(exam_id, "antwoorden", {
            "questions":[{"question_number":1,"cv_max_points":3}]
        })
        completed = self.client.post(
            f"/api/exams/{exam_id}/steps/relaties/complete",
            json={"reviewed":True,"reviewed_all_questions":True},
        )
        self.assertEqual(completed.status_code, 200, completed.text)

    def test_non_pdf_upload_is_rejected(self):
        response = self.client.post("/api/exams/import", files=[("files", ("not-a-pdf.txt", b"hello", "text/plain"))])
        self.assertEqual(response.status_code, 400)


    def test_identical_late_autosave_does_not_reopen_completed_step(self):
        """Een vertraagde identieke autosave mag de workflowstatus niet terugzetten."""
        exam_id = self.import_sample()["exam_id"]
        approved = {
            "questions": [{"question_number": 1, "answer_text": "juist", "reviewed": True}],
            "reviewed_count": 1,
            "reviewed_all_questions": True,
        }
        main.STORE.complete_step(exam_id, "antwoorden", approved)

        # Een tweede request kan door netwerkvertraging ná de afrondactie
        # aankomen. Omdat de inhoud identiek is, blijft de goedkeuring staan.
        saved_as_draft = main.STORE.save_step_draft_preserving_identical_complete(
            exam_id, "antwoorden", approved, identity_fields=tuple(approved.keys())
        )
        self.assertFalse(saved_as_draft)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertEqual(exam["steps"]["antwoorden"]["status"], "complete")

        # Een echte inhoudelijke wijziging moet de oude goedkeuring juist wel
        # intrekken, zodat gewijzigde antwoorden opnieuw gecontroleerd worden.
        changed = {**approved, "questions": [
            {"question_number": 1, "answer_text": "gewijzigd", "reviewed": True}
        ]}
        saved_as_draft = main.STORE.save_step_draft_preserving_identical_complete(
            exam_id, "antwoorden", changed, identity_fields=tuple(changed.keys())
        )
        self.assertTrue(saved_as_draft)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertEqual(exam["steps"]["antwoorden"]["status"], "pending")


    def test_stitched_selection_fingerprint_rejects_stale_pixel_coordinates(self):
        """Pixelgrenzen mogen alleen bij exact dezelfde lange bronafbeelding worden hergebruikt."""
        image_path = Path(self.temp.name) / "exam-long.png"
        image_path.write_bytes(b"stitched-image-version-one")

        fingerprint = main._stitched_image_fingerprint(image_path)
        self.assertTrue(main._stitched_selection_matches_image(
            {"stitched_image_sha256": fingerprint}, image_path
        ))

        # Oude projectbestanden hebben geen fingerprint. Hun pixelcoördinaten
        # kunnen daarom niet betrouwbaar aan de huidige afbeelding worden gekoppeld.
        self.assertFalse(main._stitched_selection_matches_image({}, image_path))

        # Een wijziging in render-, crop- of stitchresultaat moet oude selecties
        # ongeldig maken voordat de definitieve snippets worden uitgesneden.
        image_path.write_bytes(b"stitched-image-version-two")
        self.assertFalse(main._stitched_selection_matches_image(
            {"stitched_image_sha256": fingerprint}, image_path
        ))


    def test_cv_supplement_has_its_own_question_start_and_fragment_stages(self):
        """De aanvulling wordt vóór antwoordherkenning als document verwerkt."""
        from examenverwerker.domain import STEP_BY_KEY

        self.assertEqual(
            main._fragment_step_keys("aanvulling_correctievoorschrift"),
            ("supplement_starts", "supplement_fragments"),
        )
        self.assertEqual(
            STEP_BY_KEY["supplement_starts"].requires,
            ("metadata", "cv_fragments"),
        )
        self.assertEqual(
            STEP_BY_KEY["supplement_fragments"].requires,
            ("supplement_starts",),
        )
        self.assertEqual(
            STEP_BY_KEY["cv_aanvulling"].requires,
            ("supplement_fragments",),
        )
        self.assertIn("cv_aanvulling", STEP_BY_KEY["antwoorden"].requires)

    def test_cv_supplement_document_type_uses_full_document_stitch(self):
        """De aanvulling gebruikt dezelfde paginabrede stitchbasis als CV-fragmenten."""
        document = fitz.open()
        page = document.new_page(width=600, height=800)
        page.insert_text((72, 100), "Aanvulling correctievoorschrift")
        root = Path(self.temp.name)
        pdf_path = root / "supplement.pdf"
        document.save(pdf_path)
        document.close()

        first_page, end_page, start_y = main._stitched_page_selection(
            pdf_path, "aanvulling_correctievoorschrift"
        )
        self.assertEqual(first_page, 0)
        self.assertIsNone(end_page)
        self.assertEqual(start_y, 0.0)

        fake_exam = {
            "documents": [{
                "filename": "supplement.pdf",
                "relative_path": str(pdf_path.relative_to(root)),
                "metadata": {"document_type": "aanvulling_correctievoorschrift"},
            }],
            "metadata": {"document_types": {"supplement.pdf": "aanvulling_correctievoorschrift"}},
        }
        self.assertEqual(
            main._document_for_type(fake_exam, "aanvulling_correctievoorschrift")["filename"],
            "supplement.pdf",
        )


    def test_optional_supplement_stages_are_skipped_without_a_supplement_pdf(self):
        """Een ontbrekende aanvulling blokkeert de workflow niet en krijgt bewijs."""
        exam_id = self.import_sample()["exam_id"]
        main.STORE.confirm_metadata(exam_id, {
            "subject": "biologie", "level": "vwo", "year": 2026, "period": 2,
            "document_types": {
                "biologie-vwo-2026-tv2-o.pdf": "opgaven",
                "biologie-vwo-2026-tv2-c.pdf": "correctievoorschrift",
            },
        })
        main.STORE.complete_step(exam_id, "metadata", {"reviewed": True})
        main.STORE.complete_step(exam_id, "cv_starts", {"reviewed": True})
        main.STORE.complete_step(exam_id, "cv_fragments", {"reviewed": True})

        response = self.client.post(f"/api/exams/{exam_id}/skip-optional-supplement")
        self.assertEqual(response.status_code, 200, response.text)
        steps = self.client.get(f"/api/exams/{exam_id}").json()["steps"]
        self.assertEqual(steps["supplement_starts"]["status"], "complete")
        self.assertEqual(steps["supplement_fragments"]["status"], "complete")
        self.assertEqual(steps["cv_aanvulling"]["status"], "complete")
        self.assertTrue(steps["supplement_starts"]["evidence"]["not_applicable"])
        self.assertTrue(steps["cv_aanvulling"]["evidence"]["not_required"])


    def test_cv_supplement_detects_explicit_vraag_headings(self):
        """Supplementen met 'Vraag 22:' gebruiken dezelfde visuele reviewlaag."""
        supplement_pdf = fitz.open()
        page = supplement_pdf.new_page()
        page.insert_text((60, 90), "Aanvulling op het correctievoorschrift")
        page.insert_text((60, 150), "Vraag 22: de eerdere beoordelingsregel wordt vervangen.")
        page.insert_text((60, 220), "Vraag 23: voeg een extra antwoordmogelijkheid toe.")
        supplement_bytes = supplement_pdf.tobytes()
        supplement_pdf.close()

        imported = self.client.post("/api/exams/import", files=[
            ("files", ("biologie-vwo-2026-tv2-o.pdf", self.pdf_bytes(), "application/pdf")),
            ("files", ("biologie-vwo-2026-tv2-c.pdf", self.pdf_bytes("Correctievoorschrift"), "application/pdf")),
            ("files", ("biologie-vwo-2026-tv2-a.pdf", supplement_bytes, "application/pdf")),
        ])
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        confirmed = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject": "biologie", "level": "vwo", "year": 2026, "period": 2,
            "document_types": {
                "biologie-vwo-2026-tv2-o.pdf": "opgaven",
                "biologie-vwo-2026-tv2-c.pdf": "correctievoorschrift",
                "biologie-vwo-2026-tv2-a.pdf": "aanvulling_correctievoorschrift",
            },
        })
        self.assertEqual(confirmed.status_code, 200, confirmed.text)
        starts = self.client.get(
            f"/api/exams/{exam_id}/document-question-starts/aanvulling_correctievoorschrift"
        )
        self.assertEqual(starts.status_code, 200, starts.text)
        self.assertEqual(
            [item["question_number"] for item in starts.json()["candidates"]],
            [22, 23],
        )


    def test_delete_unpublished_workspace_removes_database_and_all_exam_files(self):
        """Een verwijderactie ruimt alleen de gekozen niet-gepubliceerde werkruimte op."""
        imported = self.import_sample()
        exam_id = imported["exam_id"]
        exam_dir = main.DATA / "exams" / exam_id
        self.assertTrue(exam_dir.is_dir())
        self.assertIsNotNone(main.STORE.get_exam(exam_id))

        response = self.client.delete(f"/api/exams/{exam_id}")
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), {"ok": True, "deleted_exam_id": exam_id})
        self.assertIsNone(main.STORE.get_exam(exam_id))
        self.assertFalse(exam_dir.exists())
        self.assertEqual(self.client.get("/api/exams").json(), [])

    def test_delete_workspace_refuses_published_exam_without_changing_it(self):
        """Een gepubliceerde examenbibliotheekvermelding wordt beschermd."""
        imported = self.import_sample()
        exam_id = imported["exam_id"]
        exam_dir = main.DATA / "exams" / exam_id
        with main.STORE.connection() as db:
            db.execute("UPDATE exams SET published=1 WHERE id=?", (exam_id,))

        response = self.client.delete(f"/api/exams/{exam_id}")
        self.assertEqual(response.status_code, 409)
        self.assertIsNotNone(main.STORE.get_exam(exam_id))
        self.assertTrue(exam_dir.is_dir())

    def test_delete_workspace_rejects_unknown_or_malformed_id(self):
        """Ongeldige of onbekende ID's mogen geen bestandspaden beïnvloeden."""
        self.assertEqual(self.client.delete("/api/exams/../../outside").status_code, 404)
        self.assertEqual(self.client.delete("/api/exams/aaaaaaaaaaaa").status_code, 404)


    def test_stitched_opgaven_image_route_accepts_legacy_20_character_exam_id(self):
        """Bestaande examens met een 20-tekens-ID moeten hun stitchafbeelding kunnen herstellen."""
        exam_id = "04315bb45dd3ca224cf1"
        exam_dir = main.DATA / "exams" / exam_id / "sources"
        exam_dir.mkdir(parents=True)
        pdf_path = exam_dir / "opgaven.pdf"

        document = fitz.open()
        document.new_page()  # Voorblad
        page = document.new_page()
        page.insert_text((70, 100), "Vraag 1: beschrijf de functie van het celmembraan.")
        document.save(pdf_path)
        document.close()

        relative_path = str(pdf_path.relative_to(main.DATA)).replace("\\\\", "/")
        main.STORE.create_exam(exam_id, "VWO 2026 test", [{
            "filename": "opgaven.pdf",
            "relative_path": relative_path,
            "sha256": main.STORE.sha256(pdf_path),
            "metadata": {},
            "page_count": 2,
        }])
        main.STORE.confirm_metadata(exam_id, {
            "subject": "biologie",
            "level": "vwo",
            "year": 2026,
            "period": 2,
            "document_types": {"opgaven.pdf": "opgaven"},
        })

        response = self.client.get(
            f"/api/stitched-opgaven-images/{exam_id}/exam-long.png",
            params={"image": "dcd9377d577e01639fb1fe8f83499d7a4c091f1bc5b74c5112781e7042a35614"},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.content.startswith(b"\x89PNG\r\n\x1a\n"))


    def test_changed_question_start_numbers_lists_only_edited_candidates(self):
        approved = {
            "candidates": [
                {"id":"p1-q1","question_number":1,"accepted":True},
                {"id":"p2-q2","question_number":2,"accepted":True},
                {"id":"p3-q3","question_number":3,"accepted":True},
            ]
        }
        changed = {
            "candidates": [
                {"id":"p1-q1","question_number":1,"accepted":True},
                {"id":"p2-q2","question_number":7,"accepted":True},
                {"id":"p4-q4","question_number":4,"accepted":True},
            ]
        }
        self.assertEqual(changed_question_start_numbers(approved, changed), [2, 3, 4, 7])

    def test_changed_question_start_numbers_returns_empty_for_identical_evidence(self):
        review = {
            "candidates": [
                {"id":"p1-q1","question_number":1,"accepted":True},
                {"id":"p2-q2","question_number":2,"accepted":False},
            ]
        }
        self.assertEqual(changed_question_start_numbers(review, review), [])


    def test_changed_question_start_details_reports_question_page_and_change(self):
        approved = {
            "candidates": [
                {"id":"p1-q1","question_number":1,"page_index":0,"pdf_bbox":[10,10,20,20],"accepted":True},
                {"id":"p3-q2","question_number":2,"page_index":2,"pdf_bbox":[10,10,20,20],"accepted":True},
            ]
        }
        changed = {
            "candidates": [
                {"id":"p1-q1","question_number":1,"page_index":0,"pdf_bbox":[10,10,20,20],"accepted":True},
                {"id":"p3-q2","question_number":2,"page_index":3,"pdf_bbox":[10,40,20,50],"accepted":True},
            ]
        }
        self.assertEqual(
            changed_question_start_details(approved, changed),
            [{
                "question_number":2,
                "page_numbers":[3,4],
                "change":"positie gewijzigd",
            }],
        )

    def test_changed_question_start_details_identifies_additions_and_removals(self):
        approved = {
            "candidates":[
                {"id":"p1-q1","question_number":1,"page_index":0},
                {"id":"p2-q2","question_number":2,"page_index":1},
            ]
        }
        changed = {
            "candidates":[
                {"id":"p1-q1","question_number":1,"page_index":0},
                {"id":"p3-q3","question_number":3,"page_index":2},
            ]
        }
        details = changed_question_start_details(approved, changed)
        self.assertEqual(
            [(item["question_number"], item["change"], item["page_numbers"]) for item in details],
            [(2,"verwijderd",[2]),(3,"toegevoegd",[3])],
        )


if __name__ == "__main__":
    unittest.main()
