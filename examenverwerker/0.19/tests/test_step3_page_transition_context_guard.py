"""Regressietests voor vraagfragmenten die doorlopen naar een pagina met nieuwe context."""

import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from examenverwerker.question_fragments import normalise_stitched_selections


class Step3PageTransitionContextGuardTests(unittest.TestCase):
    def _normalise(self, context_question_numbers=None):
        """Context begint na de reeds herkende ondergrens van vraag 1."""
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

    def _normalise_with_overlapping_context(self, context_question_numbers):
        """Context op pagina 2 valt binnen de automatische uitsnede van vraag 1."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_path = Path(temporary_directory) / "stitched-overlap.png"
            image = Image.new("RGB", (100, 260), "white")
            draw = ImageDraw.Draw(image)
            draw.rectangle((10, 33, 90, 50), fill="black")  # Vraag 1 op pagina 1.
            draw.rectangle((10, 140, 90, 155), fill="black")  # Voortzetting vraag 1.
            draw.rectangle((10, 186, 90, 195), fill="black")  # Context vóór vraag 2.
            draw.rectangle((10, 223, 90, 235), fill="black")  # Vraag 2 op pagina 2.
            image.save(image_path)
            image.close()

            selections = [
                {
                    "id": "vraag-1",
                    "type": "vraag",
                    "top": 30,
                    "bottom": 200,
                    "question_numbers": [1],
                    "page_number": 1,
                    "page_top": 0,
                    "page_bottom": 200,
                },
                {
                    "id": "vraag-2",
                    "type": "vraag",
                    "top": 220,
                    "bottom": 250,
                    "question_numbers": [2],
                    "page_number": 2,
                    "page_top": 180,
                    "page_bottom": 250,
                },
                {
                    "id": "context-before-vraag-2",
                    "type": "context",
                    "top": 180,
                    "bottom": 200,
                    "question_numbers": context_question_numbers,
                    "page_number": 2,
                },
            ]

            return normalise_stitched_selections(
                selections,
                [[0, 29], [90, 139], [156, 179], [196, 222], [236, 259]],
                image_path,
                image_height=260,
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

    def test_context_inside_previous_question_is_split_at_its_first_safe_white_row(self):
        result = self._normalise_with_overlapping_context([2])
        question_1 = next(item for item in result if item.get("question_numbers") == [1])
        context = next(item for item in result if item.get("type") == "context")

        # De zichtbare voortzetting op pagina 2 wordt niet in het fragment van
        # pagina 1 opgenomen. De context op pagina 2 blijft een apart fragment.
        self.assertEqual(question_1["bottom"], 156)
        self.assertLessEqual(question_1["bottom"], question_1["page_bottom"])
        self.assertEqual(context["top"], 179)
        self.assertEqual(context["bottom"], 222)

    def test_shared_context_stays_separate_from_previous_question_fragment(self):
        result = self._normalise_with_overlapping_context([1, 2])
        question_1 = next(item for item in result if item.get("question_numbers") == [1])

        # Ook wanneer de context aan beide vragen is gekoppeld, hoort het
        # contextblok niet dubbel in het voorafgaande vraagfragment te staan.
        self.assertEqual(question_1["bottom"], 156)
        self.assertTrue(any(item.get("type") == "context" for item in result))

    def test_question_fragment_stops_at_its_source_page_without_context_evidence(self):
        result = self._normalise(context_question_numbers=None)
        question_1 = next(item for item in result if item.get("question_numbers") == [1])

        # Een vraagfragment mag niet doorlopen over de bronpaginagrens.
        # Niet-herkende inhoud op de volgende pagina blijft los beschikbaar
        # voor handmatige beoordeling.
        self.assertEqual(question_1["bottom"], 90)
        self.assertLessEqual(question_1["bottom"], question_1["page_bottom"])


if __name__ == "__main__":
    unittest.main()
