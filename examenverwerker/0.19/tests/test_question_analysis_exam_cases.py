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
    detect_visual_answer_options,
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

        self.assertEqual(
            options,
            [
                {"letter": "A", "text": "1/4"},
                {"letter": "B", "text": "1/3"},
                {"letter": "C", "text": "1/2"},
                {"letter": "D", "text": "2/3"},
                {"letter": "E", "text": "3/4"},
            ],
        )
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

    def test_which_image_question_uses_visual_options_as_a_reviewable_proposal(self):
        image_data = "data:image/png;base64,aGVsbG8="
        visual_candidates = [
            {"image_data": image_data, "source_index": 0, "bbox": [10, 10, 80, 80]}
            for _ in range(4)
        ]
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
            patch(
                "examenverwerker.question_analysis._ocr_image_text",
                return_value="",
            ),
            patch(
                "examenverwerker.question_analysis.detect_visual_answer_options",
                return_value=visual_candidates,
            ) as visual_detector,
        ):
            result = analyse_questions(fragment_result)

        question = result["questions"][0]
        self.assertEqual(question["question_type"], "meerkeuze")
        self.assertEqual(
            [(item["letter"], item["option_type"]) for item in question["options"]],
            [("A", "afbeelding"), ("B", "afbeelding"), ("C", "afbeelding"), ("D", "afbeelding")],
        )
        self.assertTrue(all(item["image_data"] == image_data for item in question["options"]))
        visual_detector.assert_called_once_with(["question-04.png"])
        self.assertIn("controleer de volgorde", question["type_reason"])

    def test_wel_niet_remains_a_closed_form_without_artificial_ab_options(self):
        text = "Geef bij elke uitspraak aan of deze wel of niet juist is."

        self.assertEqual(detect_closed_answer_options(text), [])
        self.assertEqual(detect_question_type(text, [])[0], "gesloten")


if __name__ == "__main__":
    unittest.main()
