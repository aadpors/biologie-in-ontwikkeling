"""Regressietests afgeleid van docentfeedback op HAVO 2025 tijdvak 2.

De tests gebruiken alleen de door de docent bevestigde antwoordvormen:
- vraag 4: vier afbeeldingsopties bij de formulering 'Welke afbeelding ...';
- vraag 7: vijf breukopties waarvan teller en noemer als losse PDF-regels
  kunnen worden geëxtraheerd;
- vragen 32 en 36: wel/niet is een gesloten antwoordvorm, geen A/B-lijst.

De bronexamengegevens blijven ongewijzigd. Deze tests bewaken uitsluitend de
herkenningslogica; zij maken geen automatische docentbeslissingen.
"""
import unittest
from pathlib import Path
from unittest.mock import patch

from examenverwerker.question_analysis import (
    _should_run_option_ocr,
    analyse_questions,
    detect_closed_answer_options,
    detect_options,
    detect_question_type,
    detect_closed_answer_number_range,
    detect_visual_answer_options,
    validate_question_analysis,
)


class Havo2025Tijdvak2QuestionAnalysisTests(unittest.TestCase):
    def test_stacked_fraction_lines_become_complete_multiple_choice_options(self):
        extracted = """Wat is de kans dat haan II-5 homozygoot is?
A
1
4
B
1
3
C
1
2
D
2
3
E
3
4"""

        options = detect_options(extracted)

        self.assertEqual(options, [{"letter": letter} for letter in "ABCDE"])
        self.assertEqual(detect_question_type(extracted, options)[0], "meerkeuze")

    def test_standalone_a_to_e_labels_trigger_local_ocr_when_needed(self):
        extracted = """Wat is de kans dat haan II-5 homozygoot is?
A
B
C
D
E"""

        self.assertTrue(_should_run_option_ocr(extracted, []))

    def test_real_havo_2025_2_question_4_yields_four_visual_option_crops(self):
        app_root = Path(__file__).resolve().parents[1]
        image_path = (
            app_root
            / "synced-data"
            / "exams"
            / "6c725b2b6305bb4deb8d"
            / "derived"
            / "opgaven_fragments"
            / "selected-question-04-7d6558fca6e4.png"
        )
        self.assertTrue(image_path.is_file(), "De vastgelegde bronafbeelding van vraag 4 ontbreekt.")

        options = detect_visual_answer_options([image_path])

        self.assertEqual(len(options), 4, f"Gedetecteerde uitsneden: {[item.get('bbox') for item in options]}")
        self.assertTrue(all(item["image_data"].startswith("data:image/png;base64,") for item in options))

    def test_which_image_question_does_not_create_separate_option_crops(self):
        fragment_result = {
            "questions": [
                {
                    "question_number": 4,
                    "extracted_text": (
                        "Welke afbeelding geeft de aansluiting van de "
                        "hart-longmachine op de bloedsomloop juist weer?"
                    ),
                    "image_paths": ["question-04.png"],
                    "segments": [],
                }
            ]
        }

        with (
            patch("examenverwerker.question_analysis._ocr_image_text", return_value="") as ocr,
            patch("examenverwerker.question_analysis.detect_visual_answer_options") as visual_detector,
        ):
            result = analyse_questions(fragment_result)

        question = result["questions"][0]
        self.assertEqual(question["question_type"], "meerkeuze")
        self.assertEqual(question["options"], [])
        ocr.assert_called_once_with(["question-04.png"])
        visual_detector.assert_not_called()

    def test_wel_niet_remains_a_closed_form_without_artificial_ab_options(self):
        text = "Geef bij elke uitspraak aan of deze wel of niet juist is."

        self.assertEqual(detect_closed_answer_options(text), [])
        self.assertEqual(detect_question_type(text, [])[0], "gesloten")


    def test_closed_answer_number_range_detects_explicit_exam_number_span(self):
        text = (
            "Geef bij de nummers 1 t/m 4 aan of de uitspraak juist of onjuist is."
        )
        self.assertEqual(detect_closed_answer_number_range(text), "1-4")

    def test_closed_answer_number_range_detects_consecutive_numbered_parts(self):
        text = """Geef voor elk onderdeel het juiste antwoord.
1. stijgen
2. dalen
3. gelijk blijven"""
        self.assertEqual(detect_closed_answer_number_range(text), "1-3")

    def test_closed_answer_number_range_detects_single_explicit_part(self):
        self.assertEqual(
            detect_closed_answer_number_range("Noteer achter onderdeel 3: stijgen of dalen."),
            "3-3",
        )

    def test_closed_answer_number_range_ignores_question_and_figure_numbers(self):
        text = (
            "1p 12 Beschrijf de verschillen. Bekijk figuur 1 tot en met 4 "
            "en vergelijk deze met de resultaten uit 2021."
        )
        self.assertIsNone(detect_closed_answer_number_range(text))

    def test_closed_question_analysis_always_returns_a_number_range(self):
        explicit = analyse_questions({
            "questions": [{
                "question_number": 12,
                "extracted_text": (
                    "Geef bij de nummers 1 tot en met 4 aan of de uitspraak juist of onjuist is."
                ),
                "segments": [],
            }]
        })["questions"][0]
        self.assertEqual(explicit["question_type"], "gesloten")
        self.assertEqual(explicit["closed_answer_number_range"], "1-4")
        self.assertTrue(explicit["closed_answer_number_range_detected"])
        self.assertEqual(explicit["closed_answer_number_range_source"], "PDF-tekst")

        single = analyse_questions({
            "questions": [{
                "question_number": 13,
                "extracted_text": "Geef aan of de bewering juist of onjuist is.",
                "segments": [],
            }]
        })["questions"][0]
        self.assertEqual(single["question_type"], "gesloten")
        self.assertEqual(single["closed_answer_number_range"], "1-1")
        self.assertFalse(single["closed_answer_number_range_detected"])
        self.assertEqual(single["closed_answer_number_range_source"], "standaard 1-1")


    def test_closed_number_range_uses_local_ocr_when_pdf_text_has_no_numbering(self):
        ocr_text = (
            "Geef bij de nummers 1 tot en met 3 aan of de uitspraak juist of onjuist is."
        )
        with patch("examenverwerker.question_analysis._ocr_image_text", return_value=ocr_text) as ocr:
            result = analyse_questions({
                "questions": [{
                    "question_number": 14,
                    "extracted_text": "Geef aan of de uitspraak juist of onjuist is.",
                    "image_paths": ["vraag-14.png"],
                    "segments": [],
                }]
            })["questions"][0]
        self.assertEqual(result["closed_answer_number_range"], "1-3")
        self.assertTrue(result["closed_answer_number_range_detected"])
        self.assertEqual(result["closed_answer_number_range_source"], "lokale OCR")
        ocr.assert_called_once_with(["vraag-14.png"])

    def test_closed_question_range_is_mandatory_in_saved_review(self):
        question = {
            "question_number": 1,
            "question_type": "gesloten",
            "closed_answer_options": ["juist", "onjuist"],
            "reviewed": False,
        }
        with self.assertRaisesRegex(ValueError, "verplichte automatisch herkende nummerbereik"):
            validate_question_analysis({"questions": [question]}, {1})

        question["closed_answer_number_range"] = "1-1"
        result = validate_question_analysis({"questions": [question]}, {1})
        self.assertEqual(result["questions"][0]["closed_answer_number_range"], "1-1")

        question["closed_answer_number_range"] = "4-2"
        with self.assertRaisesRegex(ValueError, "Ongeldig nummerbereik"):
            validate_question_analysis({"questions": [question]}, {1})

if __name__ == "__main__":
    unittest.main()
