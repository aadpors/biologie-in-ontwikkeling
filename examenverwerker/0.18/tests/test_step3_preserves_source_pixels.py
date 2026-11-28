"""Regressietests: stap 3 mag geen bronpixels inhoudelijk verwijderen.

De stitch-afbeelding is uitsluitend een werkvlak. De originele pagina's
moeten daarom pixel voor pixel herkenbaar blijven, ook in marges en bij
tekst die op meerdere pagina's terugkomt.
"""
import json
import tempfile
import unittest
from pathlib import Path

import fitz
from PIL import Image, ImageChops

from examenverwerker import main
from examenverwerker.question_fragments import build_stitched_exam, generate_question_fragments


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


    def test_question_fragment_keeps_the_entire_explicit_pdf_clip(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source_pdf = root / "questions.pdf"
            output_directory = root / "fragments"
            document = fitz.open()
            page = document.new_page(width=595, height=842)
            page.insert_text((55, 250), "Vraag 14 met volledige tekstregel", fontsize=12)
            page.insert_text((55, 500), "Vraag 15", fontsize=12)
            document.save(source_pdf)
            document.close()

            starts = [
                {
                    "id": "q14",
                    "question_number": 14,
                    "page_index": 0,
                    "pdf_bbox": [55, 240, 110, 255],
                },
                {
                    "id": "q15",
                    "question_number": 15,
                    "page_index": 0,
                    "pdf_bbox": [55, 490, 105, 505],
                },
            ]
            scale = 1.5
            result = generate_question_fragments(
                source_pdf,
                starts,
                output_directory,
                document_type="opgaven",
                render_scale=scale,
                margin_points=10,
            )

            # De eerste uitsnede loopt van y=230 tot y=480 PDF-punten.
            # De PNG moet exact de hoogte van die PDF-clip hebben; een
            # automatische pixeltrim mag geen pixels extra verwijderen.
            with fitz.open(source_pdf) as source:
                clip = fitz.Rect(0, 230, source[0].rect.width, 480)
                expected = source[0].get_pixmap(
                    matrix=fitz.Matrix(scale, scale),
                    clip=clip,
                    alpha=False,
                    annots=True,
                )
            first_fragment = output_directory / result["questions"][0]["segments"][0]["filename"]
            with Image.open(first_fragment) as fragment:
                self.assertEqual(fragment.size, (expected.width, expected.height))



    def test_old_render_cache_is_rebuilt_after_cache_version_bump(self):
        """Een oudere cache mag geen eerder gemaskeerde pagina blijven tonen."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source_pdf = root / "source.pdf"
            stitched_png = root / "stitched.png"

            # Pagina 1 is de omslag; pagina 2 bevat zichtbare exameninhoud.
            document = fitz.open()
            document.new_page(width=595, height=842)
            content_page = document.new_page(width=595, height=842)
            content_page.insert_text((55, 250), "Volledige tekst van vraag 14", fontsize=12)
            document.save(source_pdf)
            document.close()

            # Simuleer een bestaande versie-8-cache. De afbeelding is expres
            # volledig wit: dit stelt een oude, foutief opgeschoonde render voor.
            Image.new("RGB", (744, 1053), "white").save(stitched_png)
            cache_path = stitched_png.with_suffix(".metadata.json")
            cache_path.write_text(json.dumps({
                "cache_version": 8,
                "source_sha256": "source-hash",
                "start_page": 1,
                "end_page": None,
                "start_y": 0.0,
                "metadata": {"pages": []},
                "white_row_ranges": [[0, 1052]],
            }), encoding="utf-8")

            # De helper moet de oude cache afwijzen en de huidige bronpagina
            # opnieuw renderen, ook al is de PDF zelf niet gewijzigd.
            result = main._load_or_build_stitched_exam(
                source_pdf, stitched_png, "source-hash"
            )

            with Image.open(stitched_png) as rebuilt:
                self.assertGreater(
                    len(rebuilt.convert("RGB").getcolors(maxcolors=10_000_000) or []),
                    1,
                    "De oude witte cache is niet vervangen door de bronrender.",
                )
            saved_cache = json.loads(cache_path.read_text(encoding="utf-8"))
            self.assertEqual(saved_cache["cache_version"], 12)
            self.assertEqual(len(result["pages"]), 1)


if __name__ == "__main__":
    unittest.main()
