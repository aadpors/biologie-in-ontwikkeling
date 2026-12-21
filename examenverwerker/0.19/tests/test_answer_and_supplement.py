"""Regressietests voor antwoordherkenning en veilige CV-aanvullingen."""
import tempfile
import unittest
from pathlib import Path

import fitz

from examenverwerker.answer_detection import (
    analyse_answers, answer_kind_for_question_type, detect_cv_answer,
    detect_cv_max_points, validate_answer_review, build_answer_review_feedback,
)
from examenverwerker.cv_supplement import (
    analyse_supplement, validate_supplement_review,
    build_supplement_fragment_feedback, detect_unconditional_score_overrides,
    score_override_covers_fragment,
)


class AnswerAndSupplementTests(unittest.TestCase):
    def test_answer_feedback_records_structure_without_copying_answer_text(self):
        automatic = [
            {"question_number": 1, "answer_kind": "open", "answer_text": "Automatisch antwoord",
             "confidence": "laag", "cv_max_points": 2, "opgaven_max_points": 2,
             "points_match": True, "expected_question_type": "open"},
            {"question_number": 2, "answer_kind": "meerkeuze", "answer_text": "A",
             "confidence": "middel", "cv_max_points": 1, "opgaven_max_points": 1,
             "points_match": True, "expected_question_type": "meerkeuze"},
        ]
        accepted = [
            {"question_number": 1, "answer_kind": "handmatig", "answer_text": "Docenttekst",
             "cv_max_points": 2, "opgaven_max_points": 2, "points_match": True, "reviewed": True},
            {"question_number": 2, "answer_kind": "meerkeuze", "answer_text": "B",
             "cv_max_points": 1, "opgaven_max_points": 1, "points_match": True, "reviewed": True},
        ]

        feedback = build_answer_review_feedback(automatic, accepted)

        self.assertEqual(feedback["summary"]["answer_kind_changes"], 1)
        self.assertEqual(feedback["summary"]["answer_text_changes"], 2)
        self.assertEqual(feedback["accepted"]["questions"]["1"]["answer_text_changed"], True)
        self.assertNotIn("Automatisch antwoord", str(feedback))
        self.assertNotIn("Docenttekst", str(feedback))
        self.assertNotIn('"A"', str(feedback))
        self.assertNotIn('"B"', str(feedback))

    def test_supplement_feedback_records_actions_without_source_content(self):
        feedback = build_supplement_fragment_feedback(
            [{
                "selection_id": "private-selection-1",
                "question_numbers": [4, 5],
                "text": "PRIVATE SUPPLEMENT TEXT",
                "segments": [{"filename": "private-image.png"}],
            }],
            [{
                "selection_id": "private-selection-1",
                "question_numbers": [4, 5],
                "action": "vervangen",
                "reviewed": True,
                "text": "PRIVATE TEACHER TEXT",
            }],
        )
        self.assertEqual(feedback["automatic"]["fragments"], [{"question_count": 2}])
        self.assertEqual(feedback["accepted"]["fragments"], [{
            "question_count": 2, "action": "vervangen", "reviewed": True,
        }])
        self.assertEqual(feedback["summary"]["action_counts"]["vervangen"], 1)
        self.assertNotIn("PRIVATE SUPPLEMENT TEXT", str(feedback))
        self.assertNotIn("PRIVATE TEACHER TEXT", str(feedback))
        self.assertNotIn("private-selection-1", str(feedback))
        self.assertNotIn("private-image.png", str(feedback))

    def test_supplement_feedback_skips_unmatched_fragment_sets(self):
        self.assertIsNone(build_supplement_fragment_feedback(
            [{"selection_id": "a", "question_numbers": [1]}],
            [{"selection_id": "b", "action": "negeren", "reviewed": True}],
        ))

    def test_checked_question_type_is_the_only_source_of_answer_form(self):
        fragments = {
            "questions": [
                {"question_number": 1, "extracted_text": "B 2"},
                {"question_number": 2, "extracted_text": "Uit het antwoord moet blijken dat de diffusieafstand toeneemt."},
                {"question_number": 3, "extracted_text": "A 1"},
            ]
        }
        analysis = {
            "questions": [
                {"question_number": 1, "question_type": "open"},
                {"question_number": 2, "question_type": "gesloten"},
                {"question_number": 3, "question_type": "onbekend"},
            ]
        }

        result = analyse_answers(fragments, analysis)
        by_number = {item["question_number"]: item for item in result["questions"]}

        self.assertEqual(by_number[1]["answer_kind"], "open")
        self.assertEqual(by_number[2]["answer_kind"], "gesloten")
        self.assertEqual(by_number[3]["answer_kind"], "handmatig")
        self.assertEqual(by_number[1]["expected_question_type"], "open")
        self.assertEqual(answer_kind_for_question_type("meerkeuze"), "meerkeuze")
        self.assertEqual(answer_kind_for_question_type(None), "handmatig")

    def test_multiple_choice_answer_requires_explicit_letter_and_score(self):
        result = detect_cv_answer("2\nB 2\n", 2)
        self.assertEqual(result["answer_kind"], "meerkeuze")
        self.assertEqual(result["answer_text"], "B")
        # De PDF-tekstextractie kan alle drie kolommen op één regel zetten.
        table_result = detect_cv_answer("2 B 2\n", 2)
        self.assertEqual(table_result["answer_kind"], "meerkeuze")
        self.assertEqual(table_result["answer_text"], "B")

    def test_f_answer_is_recognised_in_both_cv_layouts(self):
        # HAVO 2026 tijdvak 2, vragen 4 en 32 hebben antwoord F.
        # De detector moet daarom de volledige antwoordreeks A-F accepteren.
        for question_number in (4, 32):
            with self.subTest(question_number=question_number):
                line_result = detect_cv_answer("F 2\n", question_number)
                self.assertEqual(line_result["answer_kind"], "meerkeuze")
                self.assertEqual(line_result["answer_text"], "F")
                self.assertEqual(detect_cv_max_points("F 2\n", question_number), 2)

                table_result = detect_cv_answer(f"{question_number} F 2\n", question_number)
                self.assertEqual(table_result["answer_kind"], "meerkeuze")
                self.assertEqual(table_result["answer_text"], "F")
                self.assertEqual(detect_cv_max_points(f"{question_number} F 2\n", question_number), 2)

    def test_cv_maximum_score_is_recognised_when_label_and_value_are_split(self):
        self.assertEqual(detect_cv_max_points("Maximumscore 2", 1), 2)
        self.assertEqual(detect_cv_max_points("Maximumscore\n2", 1), 2)
        self.assertEqual(detect_cv_max_points("Maximum\nscore\n3", 1), 3)
        self.assertEqual(detect_cv_max_points("maximum score: 4", 1), 4)
        self.assertEqual(detect_cv_max_points("max. score 5", 1), 5)
        self.assertEqual(detect_cv_max_points("maxscore 6", 1), 6)
        self.assertEqual(detect_cv_max_points("Maximum\nscore\n7", 1), 7)
        self.assertEqual(detect_cv_max_points("Max.\nscore\n8", 1), 8)

    def test_closed_answer_list_is_recognised_in_order(self):
        result = detect_cv_answer("9 maximumscore 2\n1 onjuist\n2 juist\n3 juist\n")
        self.assertEqual(result["answer_kind"], "gesloten")
        self.assertEqual(result["answer_text"], "1. onjuist\n2. juist\n3. juist")

    def test_open_rubric_is_preserved_instead_of_reduced_to_a_guess(self):
        text = "1 maximumscore 2\nUit het antwoord moet blijken dat\n• de diffusieafstand toeneemt."
        result = detect_cv_answer(text)
        self.assertEqual(result["answer_kind"], "open")
        self.assertIn("diffusieafstand", result["answer_text"])

    def test_answer_review_requires_every_question(self):
        result = validate_answer_review({"questions":[
            {"question_number":1,"answer_kind":"meerkeuze","answer_text":"B","reviewed":True},
            {"question_number":2,"answer_kind":"gesloten","answer_text":"1. juist","reviewed":False},
        ]}, {1,2})
        self.assertFalse(result["reviewed_all_questions"])
        with self.assertRaisesRegex(ValueError, "Niet alle CV-vragen"):
            validate_answer_review({"questions":[
                {"question_number":1,"answer_kind":"meerkeuze","answer_text":"B","reviewed":True}
            ]}, {1,2})

    def test_unconditional_score_override_is_recognised_only_with_response_independent_wording(self):
        text = (
            "Bij vraag 5 moeten altijd 2 scorepunten worden toegekend, "
            "ongeacht of er wel of geen antwoord gegeven is."
        )
        result = detect_unconditional_score_overrides(text)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["question_number"], 5)
        self.assertEqual(result[0]["score_points"], 2)
        self.assertEqual(result[0]["award"], "always")
        self.assertEqual(result[0]["action"], "score_override")
        self.assertEqual(result[0]["confidence"], "explicit")

    def test_conditional_supplement_score_is_not_treated_as_unconditional_override(self):
        text = "Bij vraag 5 worden 2 scorepunten toegekend als de kandidaat het juiste antwoord geeft."
        self.assertEqual(detect_unconditional_score_overrides(text), [])

    def test_score_override_requires_explicit_supplement_review(self):
        override = {
            "question_number": 5, "action": "score_override",
            "score_points": 2, "award": "always",
            "evidence": "PRIVATE SCORE TEXT", "confidence": "explicit",
        }
        review = validate_supplement_review({"items": [{
            "page_number": 1, "action": "score_override",
            "question_numbers": [5], "score_overrides": [override],
            "reviewed": True,
        }]}, {1})
        self.assertTrue(review["reviewed_all_pages"])
        self.assertEqual(review["items"][0]["score_overrides"][0]["score_points"], 2)
        self.assertNotIn("PRIVATE SCORE TEXT", str(build_supplement_fragment_feedback(
            [{"selection_id": "id", "question_numbers": [5]}],
            [{"selection_id": "id", "action": "score_override", "reviewed": True}],
        )))

    def test_score_override_must_cover_every_question_in_its_fragment(self):
        override_5 = {
            "question_number": 5, "action": "score_override",
            "score_points": 2, "award": "always", "confidence": "explicit",
        }
        override_6 = {
            "question_number": 6, "action": "score_override",
            "score_points": 1, "award": "always", "confidence": "explicit",
        }
        self.assertTrue(score_override_covers_fragment([5], [override_5]))
        self.assertFalse(score_override_covers_fragment([5, 6], [override_5]))
        self.assertTrue(score_override_covers_fragment([5, 6], [override_5, override_6]))
        self.assertFalse(score_override_covers_fragment([5, 6], [override_5, override_5]))
        self.assertFalse(score_override_covers_fragment([5, True], [override_5]))

    def test_supplement_page_is_never_automatically_applied(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "supplement.pdf"
            pdf = fitz.open()
            page = pdf.new_page()
            page.insert_text((60, 80), "Aanvulling op het correctievoorschrift")
            page.insert_text((60, 110), "Vraag 22: in plaats van het eerdere antwoord geldt...")
            pdf.save(path)
            pdf.close()
            result = analyse_supplement(str(path))
        self.assertEqual(result["items"][0]["action"], "vervangen")
        self.assertEqual(result["items"][0]["question_numbers"], [22])
        # Een voorstel is pas een bewaarde docentbeslissing na expliciete review.
        review = validate_supplement_review({"items":[
            {"page_number":1,"action":"vervangen","question_numbers":[22],"reviewed":True}
        ]}, {1})
        self.assertTrue(review["reviewed_all_pages"])
        self.assertEqual(review["merge_policy"], "reviewed_decisions_only")

    def test_supplement_question_mapping_is_validated(self):
        with self.assertRaisesRegex(ValueError, "Ongeldige vraagkoppeling"):
            validate_supplement_review({"items":[
                {"page_number":1,"action":"vervangen","question_numbers":[0,61],"reviewed":True}
            ]}, {1})

    def test_supplement_page_text_is_split_per_question_reference(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "multi-question-supplement.pdf"
            pdf = fitz.open()
            page = pdf.new_page()
            page.insert_textbox((60, 60, 520, 760),
                "Aanvulling op het correctievoorschrift\nVraag 12: het antwoord wordt uitgebreid met een biologisch juiste toelichting.\nVraag 13: voor deze vraag geldt een andere beoordelingsregel.",
                fontsize=10)
            pdf.save(path)
            pdf.close()
            result = analyse_supplement(str(path))
        question_texts = result["items"][0]["question_texts"]
        self.assertIn("Vraag 12", question_texts["12"])
        self.assertNotIn("Vraag 13", question_texts["12"])
        self.assertIn("Vraag 13", question_texts["13"])

