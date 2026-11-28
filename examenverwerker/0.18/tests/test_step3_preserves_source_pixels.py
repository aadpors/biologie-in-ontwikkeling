"""Regressietests: stap 3 mag geen bronpixels inhoudelijk verwijderen.

De stitch-afbeelding is uitsluitend een werkvlak. De originele pagina's
moeten daarom pixel voor pixel herkenbaar blijven, ook in marges en bij
tekst die op meerdere pagina's terugkomt.
"""
import tempfile
import unittest
from pathlib import Path

import fitz
from PIL import Image, ImageChops

from examenverwerker.question_fragments import build_stitched_exam


class Step3PreservesSourcePixelsTests(unittest.TestCase):
    def test_full_page_pixels_are_preserved_without_automatic_masking_or_trimming(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source_pdf = root / "source.pdf"
            stitched_png = root / "stitched.png"
            scale = 1.25
            gap = 17

            # Maak twee pagina's met terugkerende kop-/voettekst én inhoud
            # dicht bij de onderrand. Oude maskers konden juist zulke tekst
            # wit maken; automatische trim kon de ondermarge inkorten.
            document = fitz.open()
            for page_number in range(2):
                page = document.new_page(width=595, height=842)
                page.insert_text((55, 45), "Terugkerende documentkop", fontsize=9)
                page.insert_text(
                    (55, 300),
                    f"Unieke inhoudelijke regel op pagina {page_number + 1}",
                    fontsize=12,
                )
                page.insert_text((55, 810), "Vraag 14 - tekst in de ondermarge", fontsize=9)
                page.draw_line((50, 820), (540, 820), color=(0, 0, 0), width=0.5)
            document.save(source_pdf)
            document.close()

            result = build_stitched_exam(
                source_pdf,
                stitched_png,
                render_scale=scale,
                page_gap=gap,
                start_page=0,
            )

            expected_page_heights = []
            with fitz.open(source_pdf) as source:
                with Image.open(stitched_png) as stitched:
                    stitched = stitched.convert("RGB")
                    for page_index, page in enumerate(source):
                        pixmap = page.get_pixmap(
                            matrix=fitz.Matrix(scale, scale),
                            alpha=False,
                            annots=True,
                        )
                        expected_page_heights.append(pixmap.height)
                        original_page = Image.frombytes(
                            "RGB", (pixmap.width, pixmap.height), pixmap.samples
                        )
                        top = result["pages"][page_index]["top"]
                        # Vergelijk de volledige bronpagina met het
                        # corresponderende gebied in de stitch-afbeelding.
                        actual = stitched.crop((
                            0, top, pixmap.width, top + pixmap.height
                        ))
                        self.assertIsNone(
                            ImageChops.difference(original_page, actual).getbbox(),
                            f"Bronpixels van pagina {page_index + 1} zijn gewijzigd.",
                        )
                        original_page.close()
                        actual.close()

            # De volledige hoogte moet behouden blijven; alleen de expliciete
            # tussenruimte tussen de twee pagina's wordt toegevoegd.
            self.assertEqual(
                result["height"],
                sum(expected_page_heights) + gap,
            )
            self.assertEqual(len(result["pages"]), 2)


if __name__ == "__main__":
    unittest.main()
