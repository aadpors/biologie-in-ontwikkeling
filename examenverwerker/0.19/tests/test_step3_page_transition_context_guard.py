"""Regressietests voor vraagfragmenten die doorlopen naar een pagina met nieuwe context."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from examenverwerker.question_fragments import normalise_stitched_selections


class Step3PageTransitionContextGuardTests(unittest.TestCase):
    def _normalise(self, context_question_numbers=None):
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_path = Path(temporary_directory) / "stitched.png"
            image = Image.new("RGB", (100, 240), "white")
            draw = ImageDraw.Draw(image)
            draw.rectangle((10, 33, 90, 50), fill="black")  # Vraag 1 op pagina 1.
            draw.rectangle((10, 130, 90, 145), fill="black")  # Context bovenaan pagina 2.
            draw.rectangle((10, 165, 90, 180), fill="black")  # Vraag 2 op pagina 2.
            image.save(image_path)
            image.close()

            selections = [
                {
                    "id": "vraag-1",
                    "type": "vraag",
                    "top": 30,
                    "bottom": 100,
                    "question_numbers": [1],
                    "page_number": 1,
                    "page_top": 0,
                    "page_bottom": 100,
                },
                {
                    "id": "vraag-2",
                    "type": "vraag",
                    "top": 160,
                    "bottom": 220,
                    "question_numbers": [2],
                    "page_number": 2,
                    "page_top": 120,
                    "page_bottom": 220,
                },
            ]
            if context_question_numbers is not None:
                selections.append({
                    "id": "context-before-vraag-2",
                    "type": "context",
                    "top": 120,
                    "bottom": 159,
                    "question_numbers": context_question_numbers,
                    "page_number": 2,
                })

            return normalise_stitched_selections(
                selections,
                [[0, 29], [90, 119], [150, 159], [200, 239]],
                image_path,
                image_height=240,
                leading_top=0,
                context_candidates_only=True,
            )

    def test_separate_context_for_next_page_is_not_absorbed_by_previous_question(self):
        result = self._normalise(context_question_numbers=[2])
        question_1 = next(item for item in result if item.get("question_numbers") == [1])
        context = next(item for item in result if item.get("type") == "context")

        self.assertEqual(question_1["bottom"], 90)
        self.assertEqual(context["question_numbers"], [2])
        self.assertEqual(context["top"], 119)
        self.assertEqual(context["bottom"], 159)

    def test_shared_context_does_not_trigger_the_page_transition_guard(self):
        result = self._normalise(context_question_numbers=[1, 2])
        question_1 = next(item for item in result if item.get("question_numbers") == [1])

        # De context is ook aan de voorafgaande vraag gekoppeld. De bestaande
        # mogelijkheid om die vraag over de paginaovergang door te laten lopen
        # moet daarom behouden blijven.
        self.assertEqual(question_1["bottom"], 159)

    def test_page_spanning_question_without_separate_context_stays_intact(self):
        result = self._normalise(context_question_numbers=None)
        question_1 = next(item for item in result if item.get("question_numbers") == [1])

        # Alleen een paginawissel is geen bewijs dat een vraag daar eindigt.
        self.assertEqual(question_1["bottom"], 159)


if __name__ == "__main__":
    unittest.main()
