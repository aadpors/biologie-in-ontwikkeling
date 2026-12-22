#!/usr/bin/env python3
"""Regression tests for question-specific official CV amendment crops."""
import importlib.util
import tempfile
import unittest
from pathlib import Path

import fitz


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "render-published-cv-snippets.py"
SPEC = importlib.util.spec_from_file_location("published_cv_renderer", MODULE_PATH)
renderer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(renderer)


class AmendmentCropTests(unittest.TestCase):
    def make_notice(self, path, include_second_question=False):
        document = fitz.open()
        page = document.new_page(width=595, height=842)
        page.insert_text((72, 60), "biologie vwo")
        page.insert_text((72, 92), "Centraal examen vwo - Correctievoorschrift")
        page.insert_text((72, 150), "Op pagina 10, bij vraag 30, moet antwoord B ook twee")
        page.insert_text((72, 170), "scorepunten krijgen naast antwoord D.")
        page.insert_text((72, 215), "Toelichting:")
        page.insert_text((72, 238), "Door de inleiding bij vraag 33 kan verwarring zijn ontstaan.")
        page.insert_text((72, 258), "Fenylalanine ontbreekt in het strenge dieet van PKU-patiënten.")
        if include_second_question:
            page.insert_text((72, 360), "Op pagina 11, bij vraag 32 moet een opmerking worden toegevoegd.")
            page.insert_text((72, 382), "Als de kandidaat kiest voor letter R, krijgt deze één scorepunt.")
        page.insert_text((72, 620), "Ik verzoek u dit bericht door te geven aan de correctoren.")
        page.insert_text((72, 650), "Namens het College voor Toetsen en Examens,")
        document.save(path)
        document.close()

    def test_crops_q30_with_explanation_but_without_letter_footer(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "amendment.pdf"
            self.make_notice(pdf)
            with fitz.open(pdf) as document:
                rect = renderer.amendment_region(document[0], 30)
                self.assertIsNotNone(rect)
                excerpt = document[0].get_textbox(rect)
                self.assertIn("vraag 30", excerpt)
                self.assertIn("Toelichting", excerpt)
                self.assertIn("Fenylalanine", excerpt)
                self.assertNotIn("Ik verzoek", excerpt)
                output = Path(tmp) / "q30-amendment.png"
                pixmap = renderer.render_trimmed_region(document[0], rect, output)
                self.assertTrue(output.is_file())
                self.assertLess(pixmap.height, 600,
                    "The rendered crop should trim empty space before the administrative footer.")

    def test_selects_the_correct_notice_when_multiple_questions_share_a_page(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "amendment.pdf"
            self.make_notice(pdf, include_second_question=True)
            with fitz.open(pdf) as document:
                page = document[0]
                q30 = renderer.amendment_region(page, 30)
                q32 = renderer.amendment_region(page, 32)
                self.assertIsNotNone(q30)
                self.assertIsNotNone(q32)
                self.assertIn("vraag 30", page.get_textbox(q30))
                self.assertNotIn("vraag 32", page.get_textbox(q30))
                self.assertIn("vraag 32", page.get_textbox(q32))
                self.assertNotIn("vraag 30", page.get_textbox(q32))

    def test_accepts_reference_to_the_correction_scheme_in_the_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "amendment.pdf"
            document = fitz.open()
            page = document.new_page(width=595, height=842)
            page.insert_text((72, 150), "Op pagina 9 van het correctievoorschrift, bij vraag 22 moet naast")
            page.insert_text((72, 170), "antwoord A ook voor antwoord B een scorepunt worden toegekend.")
            page.insert_text((72, 215), "Toelichting:")
            page.insert_text((72, 238), "Alternatief B is daarom ook een mogelijk goed antwoord.")
            page.insert_text((72, 620), "NB: dit bericht is alleen bestemd voor correctoren.")
            document.save(pdf)
            document.close()
            with fitz.open(pdf) as source:
                rect = renderer.amendment_region(source[0], 22)
                self.assertIsNotNone(rect)
                excerpt = source[0].get_textbox(rect)
                self.assertIn("vraag 22", excerpt)
                self.assertIn("Toelichting", excerpt)
                self.assertIn("mogelijk goed antwoord", excerpt)
                self.assertNotIn("NB:", excerpt)

    def test_unknown_question_has_no_full_page_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            pdf = Path(tmp) / "amendment.pdf"
            self.make_notice(pdf)
            with fitz.open(pdf) as document:
                self.assertIsNone(renderer.amendment_region(document[0], 99))


if __name__ == "__main__":
    unittest.main()
