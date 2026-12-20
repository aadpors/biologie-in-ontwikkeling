"""Integratietests voor CV-voorbewerking, antwoorden en documentrelaties."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fitz
from fastapi.testclient import TestClient

from examenverwerker import main
from examenverwerker.storage import Store


class IntegratedReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        main.DATA = self.root
        main.STORE = Store(self.root)
        self.client = TestClient(main.app)

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def pdf(pages):
        doc = fitz.open()
        for lines in pages:
            page = doc.new_page()
            y = 80
            for line in lines:
                page.insert_text((60, y), line, fontsize=10)
                y += 28
        data = doc.tobytes()
        doc.close()
        return data

    def create_exam(self, opgaven_pages=None, supplement_pages=None):
        uploads = [
            ("files", ("vw-1018-a-26-2-o.pdf", self.pdf(opgaven_pages or [["1p 1 Kies het juiste antwoord.", "A. optie een", "B. optie twee"]]), "application/pdf")),
            ("files", ("vw-1018-a-26-2-u.pdf", self.pdf([["4", "invulschema"], ["27", "invulschema"]]), "application/pdf")),
            ("files", ("vw-1018-a-26-2-c.pdf", self.pdf([["1 Regels voor beoordeling", "2 Algemene regels"], ["4 Beoordelingsmodel", "1 maximumscore 1", "B 1"]]), "application/pdf")),
        ]
        # Alleen tests die expliciet een aanvulling simuleren voegen ook een -a PDF toe.
        # Hiermee weerspiegelt de documenttoewijzing de daadwerkelijke bronbestanden.
        if supplement_pages is not None:
            uploads.append(("files", ("vw-1018-a-26-2-a.pdf", self.pdf(supplement_pages), "application/pdf")))
        imported = self.client.post("/api/exams/import", files=uploads)
        self.assertEqual(imported.status_code, 200, imported.text)
        exam_id = imported.json()["exam_id"]
        confirmed = self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{
                "vw-1018-a-26-2-o.pdf":"opgaven",
                "vw-1018-a-26-2-u.pdf":"uitwerkbijlage",
                "vw-1018-a-26-2-c.pdf":"correctievoorschrift",
                **({"vw-1018-a-26-2-a.pdf":"aanvulling_correctievoorschrift"} if supplement_pages is not None else {}),
            }
        })
        self.assertEqual(confirmed.status_code, 200, confirmed.text)
        return exam_id

    def test_original_workbook_pdf_can_be_opened_from_its_document_id(self):
        """De eindcontrole kan de volledige, originele uitwerkbijlage openen."""
        exam_id = self.create_exam()
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        workbook = next(
            item for item in exam["documents"]
            if item["filename"].endswith("-u.pdf")
        )

        response = self.client.get(
            f"/api/exams/{exam_id}/documents/{workbook['id']}/file"
        )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertTrue(response.headers["content-type"].startswith("application/pdf"))
        self.assertTrue(response.content.startswith(b"%PDF-"))

    def test_supplement_snippets_are_matched_to_the_correct_question(self):
        """Eindcontrole koppelt de definitieve aanvulling aan de juiste vraag."""
        snippets = [
            {"selection_id":"s12","action":"toevoegen","question_numbers":[12],"urls":["/12.png"]},
            {"selection_id":"s13","action":"vervangen","question_numbers":[13],"urls":["/13.png"]},
        ]
        self.assertEqual(
            main._supplement_snippets_for_question(snippets, 13),
            [{"selection_id":"s13","action":"vervangen","urls":["/13.png"]}],
        )
        self.assertEqual(main._supplement_snippets_for_question(snippets, 14), [])

    def test_answer_stage_uses_composed_cv_image_for_reviewed_comment_replacement(self):
        exam_id = self.create_exam(supplement_pages=[[
            "Bij vraag 1 moet Opmerking vervangen worden door:",
            "Opmerkingen",
            "De nieuwe opmerking geldt voor vraag 1.",
            "en",
        ]])
        main.STORE.complete_step(exam_id, "cv_aanvulling", {
            "fragments":[{
                "selection_id":"supplement-selection-1",
                "action":"vervangen",
                "question_numbers":[1],
                "reviewed":True,
            }],
            "reviewed_all_fragments":True,
        })
        cv_fragments = {
            "questions":[{
                "question_number":1,
                "selection_id":"cv-selection-1",
                "extracted_text":"maximumscore 1\\nHet juiste antwoord noemen.\\nOpmerking\\nDe oude opmerking.",
                "segments":[{"filename":"original.png","url":"/original.png"}],
            }],
            "document":{"sha256":"cv-hash"},
        }
        supplement = {
            "fragments":[{
                "selection_id":"supplement-selection-1",
                "question_numbers":[1],
                "extracted_text":(
                    "Bij vraag 1 moet Opmerking vervangen worden door:\\n"
                    "Opmerkingen\\nDe nieuwe opmerking geldt voor vraag 1.\\nen"
                ),
                "segments":[{"filename":"supplement.png","url":"/supplement.png"}],
                "action":"vervangen",
                "reviewed":True,
            }]
        }
        def analyse_with_current_cv_images(fragments, _analysis):
            return {
                "questions":[{
                    "question_number":1,
                    "answer_text":"maximumscore 1\\nHet juiste antwoord noemen.\\nOpmerking\\nDe oude opmerking.",
                    "answer_kind":"open",
                    "confidence":"hoog",
                    "reason":"CV-tekst herkend.",
                    "cv_max_points":1,
                    "opgaven_max_points":1,
                    "points_match":True,
                    "reviewed":False,
                    "segments":fragments["questions"][0]["segments"],
                }],
                "document":{"sha256":"cv-hash"},
            }

        def compose(_exam_id, questions, _supplement_fragments):
            questions[0]["segments"] = [{
                "filename":"effective-cv.png",
                "url":"/effective-cv.png",
            }]
            return {1}, set()

        with (
            patch.object(main, "get_document_question_fragments", return_value=cv_fragments),
            patch.object(main, "get_question_analysis", return_value={"questions":[]}),
            patch.object(main, "get_cv_supplement", return_value=supplement),
            patch.object(main, "_apply_cv_comment_image_replacements", side_effect=compose),
            patch.object(main, "analyse_answers", side_effect=analyse_with_current_cv_images),
        ):
            response = self.client.get(f"/api/exams/{exam_id}/answers")

        self.assertEqual(response.status_code, 200, response.text)
        question = response.json()["questions"][0]
        self.assertEqual(question["segments"][0]["url"], "/effective-cv.png")
        self.assertIn("De nieuwe opmerking geldt voor vraag 1.", question["answer_text"])
        self.assertNotIn("De oude opmerking.", question["answer_text"])
        self.assertTrue(question["supplement_fragments"][0]["visually_replaced"])
        self.assertEqual(question["supplement_fragments"][0]["urls"], [])

    def test_answer_stage_keeps_original_and_supplement_images_when_safe_merge_fails(self):
        exam_id = self.create_exam(supplement_pages=[[
            "Bij vraag 1 moet Opmerking vervangen worden door:",
            "Opmerkingen",
            "De nieuwe opmerking geldt voor vraag 1.",
            "en",
        ]])
        main.STORE.complete_step(exam_id, "cv_aanvulling", {
            "fragments":[{
                "selection_id":"supplement-selection-1",
                "action":"vervangen",
                "question_numbers":[1],
                "reviewed":True,
            }],
            "reviewed_all_fragments":True,
        })
        cv_fragments = {
            "questions":[{
                "question_number":1,
                "selection_id":"cv-selection-1",
                "extracted_text":"maximumscore 1\\nOpmerking\\nDe oude opmerking.",
                "segments":[{"filename":"original.png","url":"/original.png"}],
            }],
            "document":{"sha256":"cv-hash"},
        }
        supplement = {
            "fragments":[{
                "selection_id":"supplement-selection-1",
                "question_numbers":[1],
                "extracted_text":(
                    "Bij vraag 1 moet Opmerking vervangen worden door:\\n"
                    "Opmerkingen\\nDe nieuwe opmerking geldt voor vraag 1.\\nen"
                ),
                "segments":[{"filename":"supplement.png","url":"/supplement.png"}],
                "action":"vervangen",
                "reviewed":True,
            }]
        }
        def analyse_with_original_cv_images(fragments, _analysis):
            return {
                "questions":[{
                    "question_number":1,
                    "answer_text":"maximumscore 1\\nOpmerking\\nDe oude opmerking.",
                    "answer_kind":"open",
                    "confidence":"hoog",
                    "reason":"CV-tekst herkend.",
                    "cv_max_points":1,
                    "opgaven_max_points":1,
                    "points_match":True,
                    "reviewed":False,
                    "segments":fragments["questions"][0]["segments"],
                }],
                "document":{"sha256":"cv-hash"},
            }
        with (
            patch.object(main, "get_document_question_fragments", return_value=cv_fragments),
            patch.object(main, "get_question_analysis", return_value={"questions":[]}),
            patch.object(main, "get_cv_supplement", return_value=supplement),
            patch.object(main, "_apply_cv_comment_image_replacements", return_value=(set(), {1})),
            patch.object(main, "analyse_answers", side_effect=analyse_with_original_cv_images),
        ):
            response = self.client.get(f"/api/exams/{exam_id}/answers")

        self.assertEqual(response.status_code, 200, response.text)
        question = response.json()["questions"][0]
        self.assertEqual(question["segments"][0]["url"], "/original.png")
        self.assertTrue(question["supplement_fragments"][0]["merge_failed"])
        self.assertEqual(question["supplement_fragments"][0]["urls"], ["/supplement.png"])

    def test_context_page_is_recalculated_from_edited_boundaries(self):
        """Een oud paginanummer mag na grensslepen de koppeling niet blokkeren."""
        pages = [
            {"page_number": 1, "top": 0, "bottom": 999},
            {"page_number": 2, "top": 1000, "bottom": 1999},
        ]

        # De browser kan nog het eerder opgeslagen paginanummer 1 meesturen.
        # De actuele selectie ligt volledig op pagina 2; die pagina moet winnen.
        self.assertEqual(main._page_containing_fragment(1100, 1500, pages), 2)

        # Een selectie die na het verslepen over twee pagina's loopt, mag niet
        # kunstmatig aan de oude pagina worden gekoppeld.
        self.assertIsNone(main._page_containing_fragment(900, 1100, pages))

    def test_context_group_title_uses_first_nonempty_pdf_text_line(self):
        """Een contextgroeptitel is letterlijk de eerste niet-lege tekstregel."""
        self.assertEqual(
            main._first_nonempty_text_line("\n  Opwinding door kattenkruid  \n\nDe volgende regel hoort bij de context."),
            "Opwinding door kattenkruid",
        )
        self.assertEqual(main._first_nonempty_text_line("\n \n"), "")

    def test_cv_detection_ignores_numbered_preamble_before_marking_model(self):
        exam_id = self.create_exam()
        result = self.client.get(f"/api/exams/{exam_id}/document-question-starts/correctievoorschrift")
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual([item["question_number"] for item in result.json()["candidates"]], [1])
        self.assertEqual(result.json()["pages"][0]["candidate_count"], 0)

    def test_question_start_review_response_reflects_pending_and_complete_database_state(self):
        """Een conceptreview wordt nooit als goedgekeurd gerapporteerd."""
        exam_id = self.create_exam()
        starts = self.client.get(
            f"/api/exams/{exam_id}/document-question-starts/correctievoorschrift"
        )
        self.assertEqual(starts.status_code, 200, starts.text)
        original_candidates = starts.json()["candidates"]
        self.assertTrue(original_candidates)

        # Eerste opslag: concept. De UI mag dit nog niet groen weergeven.
        draft = self.client.post(
            f"/api/exams/{exam_id}/document-question-starts/correctievoorschrift/review",
            json={"candidates": original_candidates},
        )
        self.assertEqual(draft.status_code, 200, draft.text)
        self.assertFalse(draft.json()["complete"])
        self.assertEqual(draft.json()["step_status"], "pending")
        self.assertEqual(
            self.client.get(f"/api/exams/{exam_id}").json()["steps"]["cv_starts"]["status"],
            "pending",
        )

        # Pas na expliciete goedkeuring wordt exact dezelfde selectie groen.
        approved_evidence = {
            **draft.json()["review"],
            "reviewed_all_pages": True,
        }
        main.STORE.complete_step(exam_id, "cv_starts", approved_evidence)
        unchanged = self.client.post(
            f"/api/exams/{exam_id}/document-question-starts/correctievoorschrift/review",
            json={"candidates": original_candidates},
        )
        self.assertEqual(unchanged.status_code, 200, unchanged.text)
        self.assertTrue(unchanged.json()["complete"])
        self.assertEqual(unchanged.json()["step_status"], "complete")
        self.assertEqual(
            self.client.get(f"/api/exams/{exam_id}").json()["steps"]["cv_starts"]["status"],
            "complete",
        )

        # Een echte correctie trekt de groene status direct weer in.
        changed_candidates = [
            {**item, "question_number": 2}
            for item in original_candidates
        ]
        changed = self.client.post(
            f"/api/exams/{exam_id}/document-question-starts/correctievoorschrift/review",
            json={"candidates": changed_candidates},
        )
        self.assertEqual(changed.status_code, 200, changed.text)
        self.assertFalse(changed.json()["complete"])
        self.assertEqual(changed.json()["step_status"], "pending")
        self.assertEqual(
            self.client.get(f"/api/exams/{exam_id}").json()["steps"]["cv_starts"]["status"],
            "pending",
        )

    def test_answer_endpoint_reads_cv_fragment_and_relations_allow_partial_workbook(self):
        exam_id = self.create_exam()
        for doc_type, step in [("opgaven", "opgaven_starts"), ("uitwerkbijlage", "uitwerk_starts"), ("correctievoorschrift", "cv_starts")]:
            starts = self.client.get(f"/api/exams/{exam_id}/document-question-starts/{doc_type}")
            self.assertEqual(starts.status_code, 200, starts.text)
            saved = self.client.post(f"/api/exams/{exam_id}/document-question-starts/{doc_type}/review", json={"candidates":starts.json()["candidates"]})
            self.assertEqual(saved.status_code, 200, saved.text)
            main.STORE.complete_step(exam_id, step, {"candidates":starts.json()["candidates"], "reviewed_all_pages":True,
                                                       "document_sha256":starts.json()["document"]["sha256"]})
        # CV-fragmentgeneratie en antwoordherkenning gebruiken de opgeslagen,
        # expliciet goedgekeurde vraagstart als bron.
        cv_fragments = self.client.get(f"/api/exams/{exam_id}/document-question-fragments/correctievoorschrift")
        self.assertEqual(cv_fragments.status_code, 200, cv_fragments.text)

        # Stap 4 gebruikt dezelfde goedgekeurde vraagstarts en moet daarom
        # ook via de volledige API-route een bruikbaar vraagfragment opleveren.
        # Deze controle voorkomt dat alleen de losse analysemodule slaagt,
        # terwijl de daadwerkelijke werkruimte bij het openen een serverfout geeft.
        question_analysis = self.client.get(f"/api/exams/{exam_id}/question-analysis")
        self.assertEqual(question_analysis.status_code, 200, question_analysis.text)
        self.assertEqual(question_analysis.json()["question_count"], 1)
        self.assertTrue(question_analysis.json()["questions"][0]["segments"])

        answers = self.client.get(f"/api/exams/{exam_id}/answers")
        self.assertEqual(answers.status_code, 200, answers.text)
        self.assertEqual(answers.json()["questions"][0]["answer_text"], "B")

        # Regressie: oudere opslag kan de optionele aanvullingsstap als
        # afgerond markeren terwijl het examen geen -a PDF bevat. De
        # antwoordenendpoint mag die stale status niet als bronbestand zien.
        main.STORE.complete_step(exam_id, "supplement_fragments", {
            "not_applicable": True, "reviewed": True, "not_required": True,
        })
        answers_after_stale_status = self.client.get(f"/api/exams/{exam_id}/answers")
        self.assertEqual(answers_after_stale_status.status_code, 200,
                        answers_after_stale_status.text)
        self.assertEqual(answers_after_stale_status.json()["questions"][0]["answer_text"], "B")

        relations = self.client.get(f"/api/exams/{exam_id}/relations")
        self.assertEqual(relations.status_code, 200, relations.text)
        # De uitwerkbijlage bevat alleen 4 en 27; afwezigheid van vraag 1 is
        # een normale situatie en mag geen ontbrekende CV-koppeling opleveren.
        self.assertEqual(relations.json()["missing_cv"], [])
        self.assertFalse(relations.json()["questions"][0]["has_uitwerkbijlage"])

    def test_stitched_fragment_review_can_open_step_four_question_analysis(self):
        """Test de volledige stap-3-opslag en de daaropvolgende stap-4-API."""
        exam_id = self.create_exam(opgaven_pages=[
            ["1p 1 Kies het juiste antwoord.", "A. optie een", "B. optie twee"],
            ["Aanvullende tekst op de volgende pagina."],
        ])
        starts = self.client.get(f"/api/exams/{exam_id}/document-question-starts/opgaven")
        self.assertEqual(starts.status_code, 200, starts.text)
        saved_starts = self.client.post(
            f"/api/exams/{exam_id}/document-question-starts/opgaven/review",
            json={"candidates": starts.json()["candidates"]},
        )
        self.assertEqual(saved_starts.status_code, 200, saved_starts.text)
        main.STORE.complete_step(exam_id, "opgaven_starts", {
            "candidates": starts.json()["candidates"], "reviewed_all_pages": True,
            "document_sha256": starts.json()["document"]["sha256"],
        })

        stitched = self.client.get(f"/api/exams/{exam_id}/stitched-opgaven")
        self.assertEqual(stitched.status_code, 200, stitched.text)
        metadata = stitched.json()
        self.assertTrue(metadata["white_row_ranges"])
        valid_row = metadata["white_row_ranges"][0][0]
        next_valid_row = next(
            (start for start, end in metadata["white_row_ranges"] if start > valid_row),
            None,
        )
        self.assertIsNotNone(next_valid_row)

        selections = [
            {"id": "q1", "type": "vraag", "top": valid_row, "bottom": next_valid_row,
             "question_numbers": [1], "label": "Vraag 1"},
        ]
        saved = self.client.post(
            f"/api/exams/{exam_id}/stitched-opgaven/review",
            json={"selections": selections, "reviewed": True},
        )
        self.assertEqual(saved.status_code, 200, saved.text)

        # De compatibele fragmentreview vult het bewijs dat de workflowstap
        # nodig heeft om stap 3 af te ronden; daarna wordt de echte stap-4-route
        # aangeroepen, precies zoals de browser dit doet.
        fragment_review = self.client.post(
            f"/api/exams/{exam_id}/document-question-fragments/opgaven/review",
            json={"reviewed_question_numbers": [1], "reviewed_all_questions": True,
                  "boundary_overrides": []},
        )
        self.assertEqual(fragment_review.status_code, 200, fragment_review.text)
        completed = self.client.post(
            f"/api/exams/{exam_id}/steps/opgaven_fragments/complete",
            json={"reviewed": True, "reviewed_all_questions": True,
                  "reviewed_question_numbers": [1]},
        )
        self.assertEqual(completed.status_code, 200, completed.text)

        step_four = self.client.get(f"/api/exams/{exam_id}/question-analysis")
        self.assertEqual(step_four.status_code, 200, step_four.text)
        self.assertEqual(step_four.json()["question_count"], 1)
        self.assertTrue(step_four.json()["questions"][0]["segments"])

        # Niet-witte pixels mogen ook via de API niet als grens worden opgeslagen.
        # Kies bewust een rij direct na een volledig witte band. Die rij
        # bevat de eerste zichtbare PDF-pixels en mag dus geen grens worden.
        invalid_row = metadata["white_row_ranges"][0][1] + 1
        self.assertFalse(any(start <= invalid_row <= end for start, end in metadata["white_row_ranges"]))
        invalid = self.client.post(
            f"/api/exams/{exam_id}/stitched-opgaven/review",
            json={"selections": [{"id":"bad","type":"vraag","top":invalid_row,
                                  "bottom":next_valid_row,"question_numbers":[1]}],
                  "reviewed": False},
        )
        self.assertEqual(invalid.status_code, 422)

    def test_context_can_be_linked_to_questions_starting_on_later_pages(self):
        """Technisch anker blijft op dezelfde pagina; inhoudelijke koppeling mag elders beginnen."""
        # De eerste PDF-pagina is de omslag en wordt bewust niet in de
        # opgavenstrook opgenomen. De twee vragen staan dus op bronpagina 2 en 3.
        exam_id = self.create_exam(opgaven_pages=[
            ["Biologie vwo 2026"],
            ["1p 1 Vraag één op de eerste opgavenpagina."],
            ["1p 2 Vraag twee op de tweede opgavenpagina."],
        ])
        starts = self.client.get(
            f"/api/exams/{exam_id}/document-question-starts/opgaven"
        )
        self.assertEqual(starts.status_code, 200, starts.text)
        candidates = starts.json()["candidates"]
        accepted = [
            item for item in candidates
            if item.get("accepted") and not item.get("removed")
        ]
        self.assertEqual(
            {item["question_number"] for item in accepted},
            {1, 2},
            "De test-PDF moet vraag 1 en 2 op afzonderlijke pagina's herkennen.",
        )
        saved_starts = self.client.post(
            f"/api/exams/{exam_id}/document-question-starts/opgaven/review",
            json={"candidates": candidates},
        )
        self.assertEqual(saved_starts.status_code, 200, saved_starts.text)
        main.STORE.complete_step(exam_id, "opgaven_starts", {
            "candidates": candidates,
            "reviewed_all_pages": True,
            "document_sha256": starts.json()["document"]["sha256"],
        })

        stitched = self.client.get(f"/api/exams/{exam_id}/stitched-opgaven")
        self.assertEqual(stitched.status_code, 200, stitched.text)
        metadata = stitched.json()
        page_one, page_two = metadata["pages"][:2]

        def two_white_boundaries(page):
            """Kies de eerste en laatste geldige witte pixelrij van een pagina.

            Sommige testpagina's bevatten maar één aaneengesloten witte band.
            De boven- en onderrand van diezelfde band zijn dan allebei geldige
            grenzen; er zijn niet per se twee afzonderlijke banden nodig.
            """
            matches = [
                (max(int(start), int(page["top"])), min(int(end), int(page["bottom"])))
                for start, end in metadata["white_row_ranges"]
                if end >= page["top"] and start <= page["bottom"]
            ]
            self.assertTrue(
                matches,
                f"Er zijn geen witte grensregels op pagina {page['page_number']}.",
            )
            top = matches[0][0]
            bottom = matches[-1][1]
            self.assertGreater(
                bottom, top,
                f"Er is onvoldoende verticale ruimte op pagina {page['page_number']}.",
            )
            return top, bottom

        context_top, context_bottom = two_white_boundaries(page_one)
        question_one_top, question_one_bottom = two_white_boundaries(page_one)
        question_two_top, question_two_bottom = two_white_boundaries(page_two)

        # Beide contextfragmenten staan fysiek op pagina 1. Ze mogen daarom
        # hetzelfde technische anker (vraagstart 1) gebruiken, ook al is de
        # inhoudelijke koppeling van het eerste fragment vraag 2 op pagina 2.
        selections = [
            {
                "id": "context-for-question-two",
                "type": "context",
                "top": context_top,
                "bottom": context_bottom,
                "question_numbers": [2],
            },
            {
                "id": "another-context-fragment-same-page",
                "type": "context",
                "top": context_top,
                "bottom": context_bottom,
                "question_numbers": [1],
            },
            {
                "id": "question-one",
                "type": "vraag",
                "top": question_one_top,
                "bottom": question_one_bottom,
                "question_numbers": [1],
            },
            {
                "id": "question-two",
                "type": "vraag",
                "top": question_two_top,
                "bottom": question_two_bottom,
                "question_numbers": [2],
            },
        ]
        saved = self.client.post(
            f"/api/exams/{exam_id}/stitched-opgaven/review",
            json={"selections": selections, "reviewed": True},
        )
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(saved.json()["selection_count"], 4)
        persisted = main.STORE.get_exam(exam_id)["steps"]["opgaven_fragments"]["evidence"]
        saved_context = next(
            item for item in persisted["stitched_selections"]
            if item["id"] == "context-for-question-two"
        )
        self.assertEqual(saved_context["question_numbers"], [2])
        self.assertEqual(saved_context["page_number"], page_one["page_number"])
        self.assertEqual(saved_context["page_anchor_question_number"], 1)

        # Het tweede contextfragment op dezelfde pagina gebruikt exact
        # hetzelfde technische anker, ondanks een andere inhoudelijke koppeling.
        second_context = next(
            item for item in persisted["stitched_selections"]
            if item["id"] == "another-context-fragment-same-page"
        )
        self.assertEqual(second_context["question_numbers"], [1])
        self.assertEqual(
            second_context["page_anchor_question_number"],
            saved_context["page_anchor_question_number"],
        )

    def test_stitched_opgaven_preserves_saved_boundaries_when_image_fingerprint_is_stale(self):
        """Een nieuwe stitchversie mag eerder handmatig werk niet vervangen."""
        exam_id = self.create_exam(opgaven_pages=[
            ["Voorblad van het examen."],
            ["1p 1 Kies het juiste antwoord.", "A. optie een", "B. optie twee"],
        ])
        starts = self.client.get(
            f"/api/exams/{exam_id}/document-question-starts/opgaven"
        )
        self.assertEqual(starts.status_code, 200, starts.text)
        main.STORE.complete_step(exam_id, "opgaven_starts", {
            "candidates": starts.json()["candidates"],
            "reviewed_all_pages": True,
            "document_sha256": starts.json()["document"]["sha256"],
        })

        first_open = self.client.get(f"/api/exams/{exam_id}/stitched-opgaven")
        self.assertEqual(first_open.status_code, 200, first_open.text)
        rows = first_open.json()["white_row_ranges"]
        first_top = rows[0][0]
        first_bottom = next(
            start for start, end in rows if start > first_top
        )
        original_selection = {
            "id": "manual-q1",
            "type": "vraag",
            "top": first_top,
            "bottom": first_bottom,
            "question_numbers": [1],
            "label": "Handmatig gecontroleerde vraag 1",
        }
        saved = self.client.post(
            f"/api/exams/{exam_id}/stitched-opgaven/review",
            json={"selections": [original_selection], "reviewed": False},
        )
        self.assertEqual(saved.status_code, 200, saved.text)

        # Simuleer een cachevernieuwing: de PDF is hetzelfde, maar de hash van
        # de afgeleide afbeelding verschilt. De fragmentdata zelf blijft staan.
        exam = main.STORE.get_exam(exam_id)
        evidence = exam["steps"]["opgaven_fragments"]["evidence"]
        evidence["stitched_image_sha256"] = "oude-afbeelding-hash"
        main.STORE.save_step_draft(exam_id, "opgaven_fragments", evidence)

        reopened = self.client.get(f"/api/exams/{exam_id}/stitched-opgaven")
        self.assertEqual(reopened.status_code, 200, reopened.text)
        self.assertIn("herstelvoorstel", reopened.json()["selection_warning"].lower())
        self.assertEqual(reopened.json()["segmentation_mode"], "saved")
        reopened_selection = reopened.json()["selections"][0]
        # De oorspronkelijke handmatige grenzen en labels blijven exact
        # behouden. De server vult nu daarnaast de bronpagina aan, zodat een
        # latere contextnormalisatie niet meer globaal over pagina's koppelt.
        for field in ("id", "type", "top", "bottom", "question_numbers", "label"):
            self.assertEqual(reopened_selection[field], original_selection[field])
        self.assertIsInstance(reopened_selection.get("page_number"), int)
        self.assertIn("page_top", reopened_selection)
        self.assertIn("page_bottom", reopened_selection)

        # Ook na het openen mag de server de oude grenzen niet stilzwijgend
        # vervangen door automatisch gegenereerde voorstellen.
        persisted = main.STORE.get_exam(exam_id)["steps"]["opgaven_fragments"]["evidence"]
        self.assertEqual(persisted["stitched_selections"], reopened.json()["selections"])
        self.assertEqual(persisted["stitched_image_sha256"], "oude-afbeelding-hash")

    def test_supplement_presence_uses_assignment_and_legacy_document_metadata(self):
        """Beide ondersteunde opslagvormen herkennen een aanwezige aanvulling."""
        exam = {
            "metadata": {"document_types": {"aanvulling.pdf": "aanvulling_correctievoorschrift"}},
            "documents": [{"filename": "aanvulling.pdf", "metadata": {}}],
        }
        self.assertTrue(main._has_document_type(exam, "aanvulling_correctievoorschrift"))

        # Oudere examens kunnen het documenttype alleen op documentniveau bewaren.
        legacy_exam = {
            "metadata": {"document_types": {}},
            "documents": [{
                "filename": "aanvulling.pdf",
                "metadata": {"document_type": "aanvulling_correctievoorschrift"},
            }],
        }
        self.assertTrue(main._has_document_type(legacy_exam, "aanvulling_correctievoorschrift"))
        self.assertFalse(main._has_document_type(legacy_exam, "uitwerkbijlage"))

    def test_no_supplement_requires_explicit_confirmation(self):
        exam_id = self.create_exam()
        result = self.client.get(f"/api/exams/{exam_id}/cv-supplement")
        self.assertTrue(result.json()["not_required"])
        # Simuleer de reeds afgeronde verplichte voorganger van de stap.
        main.STORE.complete_step(exam_id, "cv_fragments", {"reviewed_all_questions":True})
        blocked = self.client.post(f"/api/exams/{exam_id}/steps/cv_aanvulling/complete", json={"reviewed":True})
        self.assertEqual(blocked.status_code, 422)
        accepted = self.client.post(f"/api/exams/{exam_id}/steps/cv_aanvulling/complete", json={"reviewed":True,"not_required":True})
        self.assertEqual(accepted.status_code, 200, accepted.text)

    def complete_starts(self, exam_id):
        for doc_type, step in [("opgaven", "opgaven_starts"), ("uitwerkbijlage", "uitwerk_starts"), ("correctievoorschrift", "cv_starts")]:
            starts = self.client.get(f"/api/exams/{exam_id}/document-question-starts/{doc_type}")
            self.assertEqual(starts.status_code, 200, starts.text)
            self.client.post(f"/api/exams/{exam_id}/document-question-starts/{doc_type}/review", json={"candidates":starts.json()["candidates"]})
            main.STORE.complete_step(exam_id, step, {"candidates":starts.json()["candidates"], "reviewed_all_pages":True,
                                                       "document_sha256":starts.json()["document"]["sha256"]})

    def test_snippets_requires_explicit_confirmation_when_no_context_was_detected(self):
        exam_id = self.create_exam()
        self.complete_starts(exam_id)
        snippets = self.client.get(f"/api/exams/{exam_id}/snippets")
        self.assertEqual(snippets.status_code, 200, snippets.text)
        self.assertEqual(snippets.json()["context_count"], 0)
        numbers = [q["question_number"] for q in snippets.json()["opgaven"]["questions"]]
        payload = {"contexts":[], "reviewed_question_numbers":numbers,
                   "reviewed_uitwerk_numbers":[q["question_number"] for q in snippets.json()["uitwerkbijlage"]["questions"]],
                   "reviewed_cv_numbers":[q["question_number"] for q in snippets.json()["correctievoorschrift"]["questions"]]}
        blocked = self.client.post(f"/api/exams/{exam_id}/snippets/review", json=payload)
        self.assertEqual(blocked.status_code, 422)
        # Automatisch opslaan mag een onvolledige review bewaren; afronden
        # blijft geblokkeerd totdat de docent expliciet geen context bevestigt.
        draft = self.client.post(f"/api/exams/{exam_id}/snippets/review", json={**payload, "draft":True})
        self.assertEqual(draft.status_code, 200, draft.text)
        self.assertFalse(draft.json()["complete"])
        payload["confirmed_no_contexts"] = True
        accepted = self.client.post(f"/api/exams/{exam_id}/snippets/review", json=payload)
        self.assertEqual(accepted.status_code, 200, accepted.text)
        self.assertTrue(accepted.json()["complete"])

    def test_final_review_requires_explanation_for_score_mismatch_and_allows_publication(self):
        exam_id = self.create_exam()
        self.complete_starts(exam_id)
        # De review-API's brongegevens komen normaal uit de eerdere werkstappen.
        main.STORE.complete_step(exam_id, "opgaven_analyse", {"questions":[
            {"question_number":1,"question_type":"meerkeuze","max_points":1}
        ]})
        main.STORE.complete_step(exam_id, "antwoorden", {"questions":[
            {"question_number":1,"answer_kind":"meerkeuze","answer_text":"B","cv_max_points":2}
        ]})
        main.STORE.complete_step(exam_id, "relaties", {"questions":[
            {"question_number":1,"reviewed":True,"note":""}
        ]})
        taxonomy = main._load_rubricering_taxonomy("vwo", 2026)
        rubric_term = next(
            item for item in taxonomy["endterms"]
            if "Reproductie van het organisme" in item["label"]
        )
        dual_taxonomy = self.client.get(
            "/api/rubricering/taxonomy?level=vwo&year=2026"
        ).json()
        future_term = dual_taxonomy["future_programme"]["endterms"][0]
        rubric_review = self.client.post(f"/api/exams/{exam_id}/rubricering/review", json={
            "questions": [{
                "question_number": 1,
                "theme": rubric_term["suggestedTheme"],
                "concept": rubric_term["concepts"][0],
                "end": rubric_term["label"],
                "future_endterm_id": future_term["id"],
            }]
        })
        self.assertEqual(rubric_review.status_code, 200, rubric_review.text)
        rubric_complete = self.client.post(
            f"/api/exams/{exam_id}/steps/rubricering/complete",
            json={"reviewed": True, "reviewed_all_questions": True},
        )
        self.assertEqual(rubric_complete.status_code, 200, rubric_complete.text)
        main.STORE.complete_step(exam_id, "snippets", {"reviewed_all_questions":True,
            "reviewed_all_contexts":True,"reviewed_all_uitwerk":True,"reviewed_all_cv":True,
            "expected_question_numbers":[1],"contexts":[],"confirmed_no_contexts":True})
        review = self.client.get(f"/api/exams/{exam_id}/final-review")
        self.assertEqual(review.status_code, 200, review.text)
        self.assertFalse(review.json()["questions"][0]["points_match"])
        blocked = self.client.post(f"/api/exams/{exam_id}/final-review/review", json={"questions":[
            {"question_number":1,"reviewed":True,"resolution_note":""}
        ]})
        self.assertEqual(blocked.status_code, 422)
        draft = self.client.post(f"/api/exams/{exam_id}/final-review/review", json={
            "draft":True,"questions":[{"question_number":1,"reviewed":True,"resolution_note":""}]
        })
        self.assertEqual(draft.status_code, 200, draft.text)
        self.assertFalse(draft.json()["complete"])
        accepted = self.client.post(f"/api/exams/{exam_id}/final-review/review", json={"questions":[
            {"question_number":1,"reviewed":True,"resolution_note":"De CV-score is leidend; verschil handmatig gecontroleerd."}
        ]})
        self.assertEqual(accepted.status_code, 200, accepted.text)
        completed = self.client.post(f"/api/exams/{exam_id}/steps/eindcontrole/complete", json={"reviewed":True})
        self.assertEqual(completed.status_code, 200, completed.text)
        published = self.client.post(f"/api/exams/{exam_id}/publish")
        self.assertEqual(published.status_code, 200, published.text)
        listed = self.client.get("/api/exams").json()
        self.assertTrue(next(item for item in listed if item["id"] == exam_id)["published"])


    def test_relations_require_score_comparison_before_completion(self):
        exam_id = self.create_exam()
        self.complete_starts(exam_id)
        main.STORE.complete_step(exam_id, "opgaven_analyse", {"questions":[
            {"question_number":1,"question_type":"meerkeuze","max_points":1}
        ]})
        # Een ontbrekende CV-score mag niet worden behandeld als een
        # automatische overeenkomst of als een afgeronde integriteitscontrole.
        main.STORE.complete_step(exam_id, "antwoorden", {"questions":[
            {"question_number":1,"answer_kind":"meerkeuze","answer_text":"B",
             "cv_max_points":None,"opgaven_max_points":None}
        ]})

        relations = self.client.get(f"/api/exams/{exam_id}/relations")
        self.assertEqual(relations.status_code, 200, relations.text)
        self.assertEqual(
            [item["question_number"] for item in relations.json()["unverified_scores"]],
            [1],
        )

        saved = self.client.post(f"/api/exams/{exam_id}/relations/review", json={
            "questions":[{"question_number":1,"note":""}]
        })
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertFalse(saved.json()["complete"])

        # De conceptreview blijft onvolledig zolang de scorevergelijking ontbreekt.
        # De endpoint voor definitieve afronding wordt apart via de eindcontrole getest.

    def test_final_review_cannot_complete_when_score_comparison_is_missing(self):
        exam_id = self.create_exam()
        self.complete_starts(exam_id)
        main.STORE.complete_step(exam_id, "opgaven_analyse", {"questions":[
            {"question_number":1,"question_type":"meerkeuze","max_points":1}
        ]})
        main.STORE.complete_step(exam_id, "antwoorden", {"questions":[
            {"question_number":1,"answer_kind":"meerkeuze","answer_text":"B",
             "cv_max_points":None,"opgaven_max_points":None}
        ]})
        main.STORE.complete_step(exam_id, "relaties", {"questions":[
            {"question_number":1,"reviewed":True,"note":""}
        ]})
        main.STORE.complete_step(exam_id, "snippets", {"reviewed_all_questions":True,
            "reviewed_all_contexts":True,"reviewed_all_uitwerk":True,"reviewed_all_cv":True,
            "expected_question_numbers":[1],"contexts":[],"confirmed_no_contexts":True})

        review = self.client.get(f"/api/exams/{exam_id}/final-review")
        self.assertEqual(review.status_code, 200, review.text)
        self.assertIsNone(review.json()["questions"][0]["points_match"])
        self.assertEqual(review.json()["unverified_scores"], [1])

        saved = self.client.post(f"/api/exams/{exam_id}/final-review/review", json={
            "questions":[{"question_number":1,"reviewed":True,"resolution_note":""}]
        })
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertFalse(saved.json()["complete"])

        completed = self.client.post(
            f"/api/exams/{exam_id}/steps/eindcontrole/complete",
            json={"reviewed":True,"reviewed_all_questions":True},
        )
        self.assertEqual(completed.status_code, 422)
        self.assertIn("maximumscorevergelijking ontbreekt", completed.text.lower())


    def test_multiple_missing_cv_scores_reopen_answer_review(self):
        """Regressiecasus: twee ontbrekende CV-scores moeten beide stap 12 heropenen."""
        exam_id = self.create_exam()
        self.complete_starts(exam_id)
        # Laat de synthetische startdetectie exact dezelfde twee vraagnummers
        # aanbieden als de reële HAVO 2026-tijdvak-2-regressiecasus.
        reviewed_starts = [
            {"question_number":4,"accepted":True},
            {"question_number":32,"accepted":True},
        ]
        main.STORE.complete_step(exam_id, "opgaven_starts", {"candidates":reviewed_starts})
        main.STORE.complete_step(exam_id, "cv_starts", {"candidates":reviewed_starts})
        main.STORE.complete_step(exam_id, "opgaven_analyse", {"questions":[
            {"question_number":4,"question_type":"open","max_points":2},
            {"question_number":32,"question_type":"open","max_points":2},
        ]})
        main.STORE.complete_step(exam_id, "antwoorden", {"questions":[
            {"question_number":4,"answer_kind":"open","cv_max_points":None,"opgaven_max_points":2},
            {"question_number":32,"answer_kind":"open","cv_max_points":None,"opgaven_max_points":2},
        ]})

        relations = self.client.get(f"/api/exams/{exam_id}/relations")
        self.assertEqual(relations.status_code, 200, relations.text)
        self.assertEqual(
            [item["question_number"] for item in relations.json()["unverified_scores"]],
            [4, 32],
        )

        reopened = self.client.post(f"/api/exams/{exam_id}/steps/antwoorden/reopen")
        self.assertEqual(reopened.status_code, 200, reopened.text)
        self.assertEqual(reopened.json()["reopened"], "antwoorden")
        self.assertTrue(reopened.json()["deferred_invalidation"])


    def test_final_review_autosave_does_not_rebuild_snippet_images(self):
        """POST autosaves validate from stored evidence, not expensive snippet generation."""
        exam_id = self.create_exam()
        main.STORE.complete_step(exam_id, "opgaven_analyse", {"questions":[
            {"question_number":1,"question_type":"meerkeuze","max_points":1}
        ]})
        main.STORE.complete_step(exam_id, "antwoorden", {"questions":[
            {"question_number":1,"answer_kind":"meerkeuze","answer_text":"B","cv_max_points":1}
        ]})
        main.STORE.complete_step(exam_id, "snippets", {"expected_question_numbers":[1]})

        # If the POST route still calls get_final_review(), this test fails.
        with patch.object(main, "get_final_review", side_effect=AssertionError("snippet images rebuilt")):
            saved = self.client.post(f"/api/exams/{exam_id}/final-review/review", json={
                "draft":True,
                "questions":[{"question_number":1,"reviewed":True,"resolution_note":""}]
            })
            self.assertEqual(saved.status_code, 200, saved.text)
            self.assertTrue(saved.json()["complete"])
            completed = self.client.post(f"/api/exams/{exam_id}/steps/eindcontrole/complete", json={
                "reviewed":True,"reviewed_all_questions":True
            })
        self.assertEqual(completed.status_code, 200, completed.text)

    def test_optional_workbook_can_be_skipped_only_when_absent(self):
        opgaven = self.pdf([["1p 1 Geef een verklaring."]])
        cv = self.pdf([["4 Beoordelingsmodel", "1 maximumscore 1", "Het antwoord moet blijken uit..."]])
        imported = self.client.post("/api/exams/import", files=[
            ("files", ("vw-1018-a-26-2-o.pdf", opgaven, "application/pdf")),
            ("files", ("vw-1018-a-26-2-c.pdf", cv, "application/pdf")),
        ])
        exam_id = imported.json()["exam_id"]
        self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{"vw-1018-a-26-2-o.pdf":"opgaven","vw-1018-a-26-2-c.pdf":"correctievoorschrift"}
        })
        skipped = self.client.post(f"/api/exams/{exam_id}/skip-optional-workbook")
        self.assertEqual(skipped.status_code, 200, skipped.text)
        exam = self.client.get(f"/api/exams/{exam_id}").json()
        self.assertEqual(exam["steps"]["uitwerk_starts"]["evidence"]["not_applicable"], True)
        self.assertEqual(exam["steps"]["uitwerk_fragments"]["evidence"]["not_applicable"], True)

    def test_reviewed_supplement_replaces_answer_proposal_and_stays_visible(self):
        """Antwoordherkenning ontvangt alleen het gecontroleerde supplementfragment."""
        exam_id = self.create_exam(supplement_pages=[["Aanvulling op vraag 1."]])
        main.STORE.complete_step(exam_id, "supplement_starts", {"reviewed": True})
        main.STORE.complete_step(exam_id, "supplement_fragments", {"reviewed_all_questions": True})
        main.STORE.complete_step(exam_id, "cv_aanvulling", {
            "fragments": [{
                "selection_id": "supplement-fragment-1",
                "question_numbers": [1],
                "action": "vervangen",
                "reviewed": True,
            }],
            "reviewed_all_fragments": True,
        })

        # Isoleer de integratieregel: het CV levert het oorspronkelijke antwoord,
        # de aanvulling levert een eerder uitgesneden fragment met dezelfde vraag.
        base_answer = {
            "question_number": 1,
            "answer_kind": "meerkeuze",
            "expected_question_type": "meerkeuze",
            "answer_text": "A",
            "confidence": "hoog",
            "reason": "Oorspronkelijk CV-antwoord",
            "cv_max_points": 1,
            "opgaven_max_points": 1,
            "points_match": True,
        }
        supplement = {
            "fragments": [{
                "selection_id": "supplement-fragment-1",
                "question_numbers": [1],
                "extracted_text": "Vraag 1: in plaats van het eerdere antwoord geldt: B. maximumscore 2.",
                "segments": [{"url": "/api/question-fragment-images/example/aanvulling_correctievoorschrift/selected-question-01.png"}],
            }],
            "document": {"id": "supplement-document"},
        }
        with (
            patch.object(main, "get_document_question_fragments", side_effect=lambda _exam_id, kind: {
                "questions": ([{
                    "question_number": 1,
                    "selection_id": "supplement-fragment-1",
                    "extracted_text": supplement["fragments"][0]["extracted_text"],
                    "segments": supplement["fragments"][0]["segments"],
                }] if kind == "aanvulling_correctievoorschrift" else [])
            }),
            patch.object(main, "get_question_analysis", return_value={"questions": []}),
            patch.object(main, "analyse_answers", return_value={"questions": [dict(base_answer)]}),
            patch.object(main, "get_cv_supplement", return_value=supplement),
        ):
            answers = self.client.get(f"/api/exams/{exam_id}/answers")
            # Ook 'handmatig' en 'toevoegen' zijn beslissingen over de
            # verwerking van het aanvullende CV-fragment; zij wijzigen niet
            # het vraagtype of de antwoordvorm uit de oorspronkelijke bronnen.
            for action in ("handmatig", "toevoegen"):
                main.STORE.complete_step(exam_id, "cv_aanvulling", {
                    "fragments": [{
                        "selection_id": "supplement-fragment-1",
                        "question_numbers": [1],
                        "action": action,
                        "reviewed": True,
                    }],
                    "reviewed_all_fragments": True,
                })
                updated = self.client.get(f"/api/exams/{exam_id}/answers")
                self.assertEqual(updated.status_code, 200, updated.text)
                updated_question = updated.json()["questions"][0]
                self.assertEqual(updated_question["answer_kind"], "meerkeuze")
                self.assertEqual(updated_question["expected_question_type"], "meerkeuze")

        self.assertEqual(answers.status_code, 200, answers.text)
        question = answers.json()["questions"][0]
        # De aanvulling vervangt de CV-antwoordtekst, niet de antwoordvorm
        # of het vraagtype dat bij de oorspronkelijke opgave is vastgesteld.
        self.assertEqual(question["answer_kind"], "meerkeuze")
        self.assertEqual(question["expected_question_type"], "meerkeuze")
        self.assertIn("Vraag 1", question["answer_text"])
        self.assertEqual(question["cv_max_points"], 2)
        self.assertEqual(question["supplement_fragments"][0]["action"], "vervangen")
        self.assertTrue(question["supplement_fragments"][0]["urls"][0].endswith("selected-question-01.png"))

    def test_historical_havo_and_vwo_use_current_and_future_programmes(self):
        """Havo- en vwo-examens 2021/2022 krijgen beide curriculumkoppelingen."""
        expected_sources = {
            "havo": (
                "CvTE, Syllabus biologie havo 2027, versie 2",
                "https://www.slo.nl/publish/pages/22459/conceptexamenprogramma-biologie-havo-versie-2.pdf",
            ),
            "vwo": (
                "CvTE, Syllabus biologie vwo 2027, versie 2",
                "https://www.slo.nl/publish/pages/22463/conceptexamenprogramma-biologie-vwo-versie-2.pdf",
            ),
        }
        for level, (current_source, future_url) in expected_sources.items():
            for year in (2021, 2022):
                response = self.client.get(
                    f"/api/rubricering/taxonomy?level={level}&year={year}"
                )
                self.assertEqual(response.status_code, 200, response.text)
                data = response.json()
                self.assertEqual(data["rubricering_mode"], "dual_programme")
                self.assertEqual(data["level"], level)
                self.assertEqual(data["year"], year)
                self.assertIn(current_source, data["source"])
                self.assertIn("SLO", data["future_programme"]["source"])
                self.assertIn("versie 2", data["future_programme"]["source"])
                self.assertEqual(data["future_programme"]["source_url"], future_url)
                self.assertTrue(data["current_programme"]["endterms"])
                self.assertTrue(data["future_programme"]["endterms"])
                self.assertNotIn("2021-syllabus", data["source"])
                future_terms = data["future_programme"]["endterms"]
                self.assertEqual(len(future_terms), 45)
                self.assertEqual({item["id"] for item in future_terms},
                                 {f"ET{number}" for number in range(1, 46)})
                # De volledige SLO-lijst wordt gebruikt; SE/CE-toewijzing
                # wordt niet gebruikt om termen te filteren of te valideren.
                self.assertTrue(all("allocation" not in item for item in future_terms))
                self.assertIn("alle 45 eindtermen", data["future_programme"]["note"])

                future_term = next(item for item in future_terms if item["id"] == "ET32")
                assignment = {
                    "status": "mapped",
                    "source": data["future_programme"]["id"],
                    "endterm_id": future_term["id"],
                    "endterm_label": future_term["label"],
                    "subdomain_code": future_term["subdomain_code"],
                    "subdomain": future_term["subdomain"],
                    "reviewed": True,
                }
                # ET32 hoort bij E1 (SE in het raamwerk), maar is gewoon
                # beschikbaar en geldig als inhoudelijke curriculumkoppeling.
                self.assertIsNone(
                    main._future_programme_assignment_error(
                        assignment, data["future_programme"]
                    )
                )

        vwo = self.client.get("/api/rubricering/taxonomy?level=vwo&year=2021").json()
        future_codes = {item["subdomain_code"] for item in vwo["future_programme"]["endterms"]}
        self.assertTrue({"A", "B1", "B2", "B3", "B4", "B5", "B6", "B7",
                         "B8", "B9", "C", "D1", "D2", "E1", "E2", "F"}.issubset(future_codes))

        app_js = (
            Path(main.__file__).resolve().parents[1] / "static" / "app.js"
        ).read_text(encoding="utf-8")
        # De volledige curriculumtaxonomie wordt server-side getest.
        # De rubriceringsinterface zelf hoort niet meer in de lokale app:
        # rubricering vindt na GitHub-publicatie buiten deze workflow plaats.
        self.assertNotIn("rubricering", app_js.lower())
        self.assertNotIn("renderRubricStage", app_js)

    def test_cv_fragment_review_uses_the_same_stitched_pagewide_workspace(self):
        """Stap 8 gebruikt dezelfde lange, paginabrede selectie als stap 3 en 6."""
        exam_id = self.create_exam()

        starts = self.client.get(
            f"/api/exams/{exam_id}/document-question-starts/correctievoorschrift"
        )
        self.assertEqual(starts.status_code, 200, starts.text)
        self.assertEqual([item["question_number"] for item in starts.json()["candidates"]], [1])
        saved_starts = self.client.post(
            f"/api/exams/{exam_id}/document-question-starts/correctievoorschrift/review",
            json={"candidates": starts.json()["candidates"]},
        )
        self.assertEqual(saved_starts.status_code, 200, saved_starts.text)
        main.STORE.complete_step(exam_id, "cv_starts", {
            "candidates": starts.json()["candidates"],
            "reviewed_all_pages": True,
            "document_sha256": starts.json()["document"]["sha256"],
        })

        # Een eerder concept kan nog oude PDF-puntgrenzen bevatten.
        # De nieuwe doorlopende review moet die verouderde coördinaten wissen.
        main.STORE.save_step_draft(exam_id, "cv_fragments", {
            "boundary_overrides": [{"question_number": 1, "start_y": 900.0, "end_y": 950.0}]
        })

        stitched = self.client.get(
            f"/api/exams/{exam_id}/stitched-document/correctievoorschrift"
        )
        self.assertEqual(stitched.status_code, 200, stitched.text)
        self.assertGreater(stitched.json()["width"], 0)
        self.assertGreater(stitched.json()["height"], 0)
        self.assertIn("/correctievoorschrift/exam-long.png", stitched.json()["image_url"])
        proposals = stitched.json()["proposed_selections"]
        self.assertTrue(proposals, "Voor de goedgekeurde CV-vraagstart moet een fragmentvoorstel bestaan.")

        selection = dict(proposals[0])
        selection.update({
            "type": "vraag",
            "question_numbers": [1],
            "label": "Vraag 1",
        })
        saved = self.client.post(
            f"/api/exams/{exam_id}/stitched-document/correctievoorschrift/review",
            json={"selections": [selection], "reviewed": False},
        )
        self.assertEqual(saved.status_code, 200, saved.text)
        self.assertEqual(saved.json()["selection_count"], 1)
        saved_evidence = self.client.get(f"/api/exams/{exam_id}").json()["steps"]["cv_fragments"]["evidence"]
        self.assertEqual(saved_evidence["boundary_overrides"], [])

        fragments = self.client.get(
            f"/api/exams/{exam_id}/document-question-fragments/correctievoorschrift"
        )
        self.assertEqual(fragments.status_code, 200, fragments.text)
        self.assertEqual(fragments.json()["question_count"], 1)
        question = fragments.json()["questions"][0]
        self.assertTrue(question["stitched"])
        # De eerste PDF-pagina bevat alleen algemene regels. Stap 8 begint
        # bewust pas op de pagina met de echte kop Beoordelingsmodel.
        self.assertEqual(question["first_page"], 2)
        self.assertEqual(question["last_page"], 2)
        self.assertIn("correctievoorschrift", question["segments"][0]["url"])

    def test_cv_detector_excludes_numbered_closed_answer_items(self):
        opgaven = self.pdf([["1p 1 Geef een verklaring."]])
        cv = self.pdf([["4 Beoordelingsmodel", "1 maximumscore 1", "2 B 2", "3 maximumscore 2", "1 onjuist", "2 juist", "3 juist"]])
        imported = self.client.post("/api/exams/import", files=[
            ("files", ("vw-1018-a-26-2-o.pdf", opgaven, "application/pdf")),
            ("files", ("vw-1018-a-26-2-c.pdf", cv, "application/pdf")),
        ])
        exam_id = imported.json()["exam_id"]
        self.client.post(f"/api/exams/{exam_id}/metadata/confirm", json={
            "subject":"biologie", "level":"vwo", "year":2026, "period":2,
            "document_types":{"vw-1018-a-26-2-o.pdf":"opgaven","vw-1018-a-26-2-c.pdf":"correctievoorschrift"}
        })
        result = self.client.get(f"/api/exams/{exam_id}/document-question-starts/correctievoorschrift")
        self.assertEqual(result.status_code, 200, result.text)
        self.assertEqual([item["question_number"] for item in result.json()["candidates"]], [1,2,3])


    def test_closed_options_endpoint_returns_automatic_required_number_range(self):
        exam_id = self.create_exam()
        fragments = {
            "questions": [{
                "question_number": 1,
                "extracted_text": (
                    "Geef bij de nummers 1 tot en met 4 aan of de uitspraken juist of onjuist zijn."
                ),
                "segments": [],
            }]
        }
        with patch.object(main, "get_question_fragments", return_value=fragments):
            response = self.client.post(
                f"/api/exams/{exam_id}/question-analysis/closed-options",
                json={"question_number": 1},
            )

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["closed_answer_number_range"], "1-4")
        self.assertTrue(response.json()["closed_answer_number_range_detected"])
        self.assertEqual(response.json()["closed_answer_number_range_source"], "PDF-tekst")

    def test_context_group_titles_are_inherited_from_step_three(self):
        selections = [
            {"id":"later-part","type":"context","top":500,"bottom":600,
             "question_numbers":[2,3],"context_title":"Tussentitel op vervolgpagina"},
            {"id":"first-part","type":"context","top":100,"bottom":200,
             "question_numbers":[1,2],"context_title":"Rivierdonderpad in de Leidse grachten"},
            {"id":"other-group","type":"context","top":800,"bottom":900,
             "question_numbers":[4],"context_title":"Broedende kustvogels"},
        ]

        titles = main._context_group_titles_for_selections(selections)

        # Overlappende vraagnummers vormen één groep; het bovenste fragment
        # levert de titel, precies zoals het overzicht in stap 3.
        self.assertEqual(titles["first-part"], "Rivierdonderpad in de Leidse grachten")
        self.assertEqual(titles["later-part"], "Rivierdonderpad in de Leidse grachten")
        self.assertEqual(titles["other-group"], "Broedende kustvogels")

    def test_bold_equal_size_context_headings_keep_question_ranges_separate(self):
        """Stap 3 herkent een vetgedrukte nieuwe kop en voorkomt één globale vraagreeks."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_path = root / "context-groups.pdf"
            stitched_path = root / "context-groups.png"
            document = fitz.open()

            first_page = document.new_page()
            first_page.insert_text((60, 70), "Context één", fontsize=16)
            first_page.insert_textbox(
                (60, 100, 520, 260),
                "Een uitgebreide eerste context met voldoende doorlopende uitleg. "
                "De informatie hoort bij de eerste examenvraag en vormt een eigen onderwerp.",
                fontsize=10,
            )
            first_page.insert_text((60, 360), "Vraag 1", fontsize=10)

            second_page = document.new_page()
            second_page.insert_text(
                (60, 70), "Context twee", fontsize=10, fontname="hebo"
            )
            second_page.insert_textbox(
                (60, 100, 520, 260),
                "Een tweede zelfstandig onderwerp met achtergrondinformatie. "
                "Deze informatie hoort bij de tweede examenvraag en niet bij de eerste context.",
                fontsize=10,
            )
            second_page.insert_text((60, 360), "Vraag 2", fontsize=10)
            document.save(source_path)
            document.close()

            metadata = main.build_stitched_exam(
                source_path, stitched_path, start_page=0
            )
            page_by_number = {
                int(item["page_number"]): item
                for item in metadata["pages"]
            }

            def row(page_number, pdf_y):
                return round(main._pdf_y_to_stitched_row(
                    page_by_number[page_number], pdf_y
                ))

            selections = [
                {
                    "id": "context-1", "type": "context",
                    "top": row(1, 45), "bottom": row(1, 280),
                    "question_numbers": [1],
                },
                {
                    "id": "question-1", "type": "vraag",
                    "top": row(1, 350), "bottom": row(1, 390),
                    "question_numbers": [1],
                },
                {
                    "id": "context-2", "type": "context",
                    "top": row(2, 45), "bottom": row(2, 280),
                    "question_numbers": [2],
                },
                {
                    "id": "question-2", "type": "vraag",
                    "top": row(2, 350), "bottom": row(2, 390),
                    "question_numbers": [2],
                },
            ]

            with fitz.open(source_path) as source_pdf:
                new_groups = {
                    item["id"] for item in selections
                    if item["type"] == "context"
                    and main._stitched_context_selection_starts_new_group(
                        source_pdf, metadata["pages"], item
                    )
                }

            self.assertEqual(new_groups, {"context-1", "context-2"})
            linked = main.assign_context_group_question_numbers(
                selections, new_groups
            )
            by_id = {item["id"]: item for item in linked}
            self.assertEqual(by_id["context-1"]["question_numbers"], [1])
            self.assertEqual(by_id["context-2"]["question_numbers"], [2])

    def test_snippet_review_ignores_submitted_title_and_uses_step_three_title(self):
        exam_id = self.create_exam()
        canonical = {
            "contexts":[{"id":"context-1","title":"Titel vastgesteld in stap 3"}],
            "opgaven":{"questions":[{"question_number":1}],"document":{"sha256":"source-hash"}},
            "uitwerkbijlage":{"questions":[]},
            "correctievoorschrift":{"questions":[]},
            "automatic_contexts":[],
        }
        with patch.object(main, "get_snippets", return_value=canonical):
            response = self.client.post(f"/api/exams/{exam_id}/snippets/review", json={
                "contexts":[{"id":"context-1","title":"Onjuiste nieuwe titel",
                             "from_question":1,"to_question":1,"reviewed":True}],
                "reviewed_question_numbers":[1],
                "reviewed_uitwerk_numbers":[],
                "reviewed_cv_numbers":[],
                "draft":True,
            })

        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["contexts"][0]["title"], "Titel vastgesteld in stap 3")
