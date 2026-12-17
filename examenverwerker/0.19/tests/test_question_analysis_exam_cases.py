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


if __name__ == "__main__":
    unittest.main()
