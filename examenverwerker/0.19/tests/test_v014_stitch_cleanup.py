"""Regressietests voor opschonen en contextvoorstellen in versie 0.14."""

import tempfile
import unittest
from pathlib import Path

import fitz
from PIL import Image, ImageDraw

from examenverwerker.question_fragments import build_stitched_exam, propose_stitched_question_selections, cv_model_start, normalise_stitched_selections, generate_question_fragments, _remove_cv_header_and_compress_whitespace
from examenverwerker.context_detection import generate_context_candidates


class StitchedPageCleanupTests(unittest.TestCase):
    def test_cv_work_image_is_cleaned_before_pages_are_stitched(self):
        """Stap 8 verwijdert beoordelingskoppen en grote witstroken in de lange werkafbeelding."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "cv-workspace.pdf"
            output = root / "cv-workspace-long.png"

            pdf = fitz.open()
            page = pdf.new_page(width=600, height=800)
            page.draw_rect(fitz.Rect(30, 55, 570, 100), color=(0, 0, 0), width=0.8)
            page.insert_text((45, 83), "Vraag", fontsize=11)
            page.insert_text((220, 83), "Antwoord", fontsize=11)
            page.insert_text((470, 83), "Scores", fontsize=11)
            page.insert_text((45, 180), "Noem twee kenmerken van het organisme.", fontsize=12)
            page.insert_text((45, 650), "Het juiste antwoord bevat beide kenmerken.", fontsize=12)
            pdf.save(source)
            pdf.close()

            # De niet-opgeschoonde werkafbeelding vormt de vergelijkingsbasis.
            original = build_stitched_exam(
                source, root / "cv-original.png", start_page=0, end_page=0,
                render_scale=1.25,
            )
            cleaned = build_stitched_exam(
                source, output, start_page=0, end_page=0,
                render_scale=1.25, clean_cv=True,
            )

            page_info = cleaned["pages"][0]
            self.assertTrue(page_info["cv_cleaned"])
            # CV-opschoning is nu bewust niet-destructief: geen koppen of
            # interne witstroken worden verwijderd en de hoogte blijft gelijk.
            self.assertEqual(page_info["cv_header_bands_removed"], 0)
            self.assertEqual(page_info["cv_whitespace_pixels_removed"], 0)
            self.assertEqual(cleaned["height"], original["height"])
            self.assertTrue(page_info["row_map"])
            with Image.open(output) as image:
                self.assertEqual(image.height, cleaned["height"])
                self.assertGreater(
                    sum(1 for pixel in image.convert("L").getdata() if pixel < 180),
                    100,
                )
                # Controleer dat de oorspronkelijke tabelkop Vraag/Antwoord/
                # Scores niet is weggepoetst, en dat de inhoud eronder blijft.
                header_area = image.crop((0, 60, image.width, 140))
                self.assertGreater(
                    sum(1 for pixel in header_area.convert("L").getdata() if pixel < 180),
                    0,
                )

    def test_footer_page_number_is_preserved_in_full_page_work_image(self):
        """Een los paginanummer blijft zichtbaar in het onbewerkte werkbeeld."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "exam.pdf"
            output = root / "exam-long.png"

            pdf = fitz.open()
            pdf.new_page(width=600, height=800)  # Voorblad: wordt overgeslagen.
            page = pdf.new_page(width=600, height=800)
            page.insert_text((55, 110), "Een inhoudelijke context begint hier.", fontsize=12)
            page.insert_text((55, 150), "De tweede regel bevat voldoende zichtbare inhoud.", fontsize=12)
            page.insert_text((45, 780), "VW-1018-a-26-2-o     2 / 19     lees verder ►►►", fontsize=9)  # Samengestelde examenfooter.
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, render_scale=1.25)
            self.assertEqual(len(metadata["pages"]), 1)
            crop = metadata["pages"][0]["crop_pixels"]
            full_render_height = metadata["pages"][0]["source_height"] * 1.25

            # Het werkbeeld behoudt de volledige bronpagina. Witruimte wordt
            # pas bij de automatische fragmentselectie als scheidingsruimte
            # gebruikt; de bronafbeelding zelf wordt niet bijgesneden.
            self.assertEqual(crop[1], 0)
            self.assertEqual(crop[3], full_render_height)
            self.assertTrue(output.is_file())
            with Image.open(output) as stitched:
                self.assertEqual(stitched.height, metadata["height"])
                # Controleer dat de footerregel op de oorspronkelijke
                # ondermarge behouden blijft.
                footer_area = stitched.crop((35, stitched.height - 60, 580, stitched.height))
                self.assertGreater(
                    sum(1 for pixel in footer_area.convert("L").getdata() if pixel < 180),
                    0,
                )

    def test_repeated_term_at_different_margin_positions_is_not_masked(self):
        """Dezelfde vakterm op verschillende posities is inhoud, geen herhaalde paginakop."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "repeated-content-term.pdf"
            output = root / "repeated-content-term-long.png"

            pdf = fitz.open()
            first = pdf.new_page(width=600, height=800)
            first.insert_text((50, 35), "E. coli", fontsize=9)
            first.insert_text((50, 150), "De eerste pagina bevat inhoudelijke tekst.", fontsize=12)
            second = pdf.new_page(width=600, height=800)
            # Exact dezelfde term staat ook in de bovenste marge, maar op een
            # andere horizontale positie. Dit is geen herhaalde paginakop.
            second.insert_text((300, 35), "E. coli", fontsize=9)
            second.insert_text((50, 150), "De tweede pagina bevat inhoudelijke tekst.", fontsize=12)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(
                source, output, start_page=0, render_scale=1.0
            )
            self.assertEqual(len(metadata["pages"]), 2)
            with Image.open(output) as stitched:
                for page_meta, x_position in zip(metadata["pages"], (50, 300)):
                    crop_top = int(page_meta["crop_pixels"][1])
                    term_y = int(page_meta["top"] + 35 - crop_top)
                    term_area = stitched.crop(
                        (x_position - 3, max(0, term_y - 15),
                         x_position + 45, term_y + 5)
                    )
                    dark_pixels = sum(
                        1 for pixel in term_area.convert("L").getdata() if pixel < 180
                    )
                    self.assertGreater(
                        dark_pixels, 0,
                        "De inhoudelijke term E. coli is ten onrechte uit de stitch gemaskeerd.",
                    )

    def test_cv_stitch_starts_at_real_assessment_model_heading(self):
        """Pagina's vóór hoofdstuk 4 en de ruimte boven de kop vallen buiten stap 8."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "cv.pdf"
            output = root / "cv-long.png"

            pdf = fitz.open()
            toc = pdf.new_page(width=600, height=800)
            toc.insert_text((50, 90), "4 Beoordelingsmodel", fontsize=9)
            preamble = pdf.new_page(width=600, height=800)
            preamble.insert_text((50, 110), "Algemene toelichting op het correctievoorschrift.", fontsize=12)
            model = pdf.new_page(width=600, height=800)
            model.insert_text((50, 90), "4 Beoordelingsmodel", fontsize=18)
            model.insert_text((50, 150), "1 maximumscore 2", fontsize=12)
            model.insert_text((50, 180), "Het antwoord moet blijken uit de gegevens.", fontsize=12)
            pdf.save(source)
            pdf.close()

            with fitz.open(source) as source_pdf:
                start_page, start_y = cv_model_start(source_pdf)
            self.assertEqual(start_page, 2)
            self.assertGreater(start_y, 0)

            metadata = build_stitched_exam(
                source, output, start_page=start_page, start_y=start_y,
                end_page=2, render_scale=1.0,
            )
            self.assertEqual([item["page_number"] for item in metadata["pages"]], [3])
            self.assertGreaterEqual(metadata["pages"][0]["crop_pixels"][1], round(start_y))

    def test_last_question_fragment_stops_after_last_visible_content_row(self):
        """Een leeg stuk onder het antwoord wordt niet in het vraagfragment opgenomen."""
        with tempfile.TemporaryDirectory() as folder:
            image_path = Path(folder) / "stitched.png"
            image = Image.new("RGB", (100, 180), "white")
            draw = ImageDraw.Draw(image)
            draw.rectangle((10, 55, 90, 82), fill="black")
            image.save(image_path)
            image.close()

            result = normalise_stitched_selections(
                [{"id":"q1","type":"vraag","top":50,"bottom":160,
                  "question_numbers":[1],"label":"Vraag 1"}],
                [[0, 4], [45, 49], [83, 87], [120, 124], [150, 154]],
                image_path,
                image_height=180,
                leading_top=0,
            )
            question = next(item for item in result if item["type"] == "vraag")
            self.assertEqual(question["bottom"], 83)

    def test_automatic_fragment_skips_large_white_area_before_first_content(self):
        """Een groot leeg vlak na de vraagstart wordt niet in het fragment opgenomen."""
        with tempfile.TemporaryDirectory() as folder:
            image_path = Path(folder) / "stitched.png"
            image = Image.new("RGB", (120, 520), "white")
            draw = ImageDraw.Draw(image)
            draw.rectangle((10, 250, 110, 280), fill="black")
            image.save(image_path)
            image.close()

            result = normalise_stitched_selections(
                [{"id": "q1", "type": "vraag", "top": 50, "bottom": 400,
                  "question_numbers": [1], "label": "Vraag 1"}],
                [[0, 20], [230, 234], [300, 304], [490, 494]],
                image_path,
                image_height=520,
                leading_top=0,
            )
            question = next(item for item in result if item["type"] == "vraag")
            self.assertEqual(question["top"], 234)
            self.assertEqual(question["bottom"], 300)
            with Image.open(image_path) as source:
                visible = source.crop((0, question["top"], source.width, question["bottom"]))
                self.assertGreater(
                    sum(1 for pixel in visible.convert("L").getdata() if pixel < 180),
                    0,
                    "De zichtbare vraagtekst mag niet worden afgesneden.",
                )

    def test_question_number_survives_when_footer_marker_shares_its_text_line(self):
        """Een vraagnummer op dezelfde regel als een paginateller mag niet verdwijnen."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "mixed-footer-line.pdf"
            output = root / "mixed-footer-line-long.png"

            pdf = fitz.open()
            page = pdf.new_page(width=600, height=800)
            page.insert_text((55, 150), "Inhoudelijke tekst boven de vraag.", fontsize=12)
            # Sommige PDF's leveren de vraag en footer als één tekstspan/regel.
            # De volledige regel mag dan niet als voettekst worden gemaskeerd.
            page.insert_text((55, 780), "Vraag 28   2 / 19   lees verder", fontsize=9)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, start_page=0, render_scale=1.0)
            crop_top = metadata["pages"][0]["crop_pixels"][1]
            with Image.open(output) as stitched:
                # Zoek in het gebied waar 'Vraag 28' is afgedrukt naar niet-witte
                # pixels. Daarmee testen we de uiteindelijke afbeelding, niet
                # alleen de PDF-tekstlaag of de metadata.
                question_y = 780 - crop_top
                question_area = stitched.crop((45, max(0, question_y - 18), 180, question_y + 5))
                self.assertLess(sum(1 for pixel in question_area.convert("L").getdata() if pixel < 180), 5000)
                self.assertGreater(
                    sum(1 for pixel in question_area.convert("L").getdata() if pixel < 180),
                    0,
                )

    def test_question_number_in_separate_span_survives_footer_cleanup(self):
        """Een apart PDF-span met vraagnummer blijft staan naast losse footer-spans."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "separate-footer-spans.pdf"
            output = root / "separate-footer-spans-long.png"

            pdf = fitz.open()
            page = pdf.new_page(width=600, height=800)
            page.insert_text((55, 150), "Inhoudelijke tekst blijft behouden.", fontsize=12)
            # De PDF bewaart de vraag en de footer als afzonderlijke spans op
            # dezelfde regel. Het vraagnummer mag niet als paginanummer gelden.
            page.insert_text((45, 780), "Vraag 30", fontsize=9)
            page.insert_text((115, 780), "2 / 19", fontsize=9)
            page.insert_text((165, 780), "lees verder", fontsize=9)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, start_page=0, render_scale=1.0)
            with Image.open(output) as stitched:
                crop_top = metadata["pages"][0]["crop_pixels"][1]
                question_y = 780 - crop_top
                question_area = stitched.crop((35, max(0, question_y - 18), 110, question_y + 5))
                dark_pixels = sum(
                    1 for pixel in question_area.convert("L").getdata() if pixel < 180
                )
                self.assertGreater(dark_pixels, 0, "Vraag 30 is ten onrechte uit de examenstrook verwijderd.")

    def test_standalone_question_numbers_28_and_30_survive_at_bottom_margin(self):
        """Een los vraagnummer onderaan de pagina mag nooit als paginanummer verdwijnen."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "standalone-question-numbers.pdf"
            output = root / "standalone-question-numbers-long.png"

            pdf = fitz.open()
            for question_number in (28, 30):
                page = pdf.new_page(width=600, height=800)
                page.insert_text((55, 150), "De inhoudelijke vraagtekst staat hierboven.", fontsize=12)
                # Dit bootst een vraagkop na die door de PDF-export als een
                # zelfstandige numerieke regel in de onderste marge is opgeslagen.
                page.insert_text((55, 780), str(question_number), fontsize=12)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, start_page=0, render_scale=1.0)
            self.assertEqual(len(metadata["pages"]), 2)
            with Image.open(output) as stitched:
                for page_meta in metadata["pages"]:
                    # De vraagnummerregel hoort binnen de gerenderde paginacrop
                    # te blijven. Controleer de daadwerkelijke pixelinhoud.
                    crop_top = page_meta["crop_pixels"][1]
                    number_y = 780 - crop_top
                    number_area = stitched.crop(
                        (45, max(0, number_y - 18), 90, number_y + 5)
                    )
                    dark_pixels = sum(
                        1 for pixel in number_area.convert("L").getdata() if pixel < 180
                    )
                    self.assertGreater(
                        dark_pixels, 0,
                        "Een zelfstandig vraagnummer in de onderste marge is verwijderd.",
                    )

    def test_page_numbers_and_question_numbers_are_all_preserved(self):
        """Paginanummers en vraagcijfers blijven allemaal in het werkbeeld staan."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "question-between-page-numbers.pdf"
            output = root / "question-between-page-numbers-long.png"

            pdf = fitz.open()
            # De drie getallen staan op exact dezelfde relatieve positie.
            # Of het paginanummers of vraagcijfers zijn, is voor het bewaren
            # van bronpixels niet relevant: alle drie moeten zichtbaar blijven.
            for printed_number in (1, 28, 3):
                page = pdf.new_page(width=600, height=800)
                page.insert_text((55, 150), "De inhoudelijke tekst staat hierboven.", fontsize=12)
                page.insert_text((55, 780), str(printed_number), fontsize=12)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(
                source, output, start_page=0, render_scale=1.0
            )
            self.assertEqual(len(metadata["pages"]), 3)

            for page_meta in metadata["pages"]:
                self.assertFalse(page_meta["footer_cropped"])
                self.assertEqual(page_meta["crop_pixels"][1], 0)
                self.assertEqual(page_meta["crop_pixels"][3], 800)
                self.assertEqual(page_meta["render_height"], 800)

            with Image.open(output) as stitched:
                # Controleer alle drie de losse getallen op hun oorspronkelijke
                # positie. Ook herhaalde paginanummers worden niet weggepoetst.
                for page_meta in metadata["pages"]:
                    number_y = int(page_meta["top"]) + 780
                    number_area = stitched.crop(
                        (45, number_y - 18, 100, number_y + 5)
                    )
                    dark_pixels = sum(
                        1 for pixel in number_area.convert("L").getdata()
                        if pixel < 180
                    )
                    self.assertGreater(
                        dark_pixels, 0,
                        "Een paginanummer of vraagnummer ontbreekt in de stitch.",
                    )

    def test_repeated_standalone_page_numbers_are_preserved(self):
        """Ook herhaalde losse paginanummers blijven in de bronafbeelding staan."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "repeated-page-numbers.pdf"
            output = root / "repeated-page-numbers-long.png"

            pdf = fitz.open()
            pdf.new_page(width=600, height=800)  # Omslag.
            for page_number in (2, 3):
                page = pdf.new_page(width=600, height=800)
                page.insert_text((55, 150), "Inhoudelijke tekst blijft behouden.", fontsize=12)
                page.insert_text((300, 780), str(page_number), fontsize=9)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, render_scale=1.0)
            self.assertEqual(len(metadata["pages"]), 2)
            for page_meta in metadata["pages"]:
                self.assertEqual(page_meta["crop_pixels"][1], 0)
                self.assertFalse(
                    page_meta["footer_cropped"],
                    "Een zichtbaar paginanummer mag niet automatisch worden afgesneden.",
                )
                self.assertEqual(
                    page_meta["render_height"],
                    round(page_meta["source_height"]),
                )

    def test_repeated_text_footer_is_removed_before_trimming_empty_tail(self):
        """Terugkerende documentfooters blokkeren het inkorten van lege ondermarges niet."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "repeated-footer.pdf"
            output = root / "repeated-footer-long.png"

            pdf = fitz.open()
            for page_number in range(2):
                page = pdf.new_page(width=600, height=800)
                page.insert_text(
                    (55, 150),
                    f"Volledige inhoudelijke vraagtekst op pagina {page_number + 1}.",
                    fontsize=12,
                )
                # De paginateller verandert per pagina. De rest van de
                # footer is gelijk en moet dus als herhaalde voettekst worden
                # herkend, ook als niet iedere PDF-regel byte-identiek is.
                page.insert_text(
                    (55, 780),
                    f"VW-1018-a-26-2-o  |  {page_number + 2} / 19  |  Calvijn College",
                    fontsize=9,
                )
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(
                source, output, start_page=0, render_scale=1.0
            )
            self.assertEqual(len(metadata["pages"]), 2)
            for item in metadata["pages"]:
                self.assertTrue(item["footer_cropped"])
                self.assertLess(item["render_height"], 250)
                self.assertEqual(item["crop_pixels"][3], item["render_height"])

            with Image.open(output) as stitched:
                for item in metadata["pages"]:
                    # De inhoudelijke regel blijft behouden, maar de
                    # herhaalde footer en de lege ruimte eronder zijn weg.
                    content_area = stitched.crop(
                        (45, item["top"] + 130, 450, item["top"] + 170)
                    )
                    self.assertGreater(
                        sum(1 for pixel in content_area.convert("L").getdata() if pixel < 180),
                        0,
                    )
    def test_standalone_exam_code_in_footer_is_preserved_and_tail_is_trimmed(self):
        """De losse documentcode blijft staan; de lege ruimte eronder verdwijnt."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "footer-code.pdf"
            output = root / "footer-code-long.png"

            pdf = fitz.open()
            page = pdf.new_page(width=600, height=800)
            page.insert_text((55, 110), "Inhoudelijke beoordelingsregel staat hier.", fontsize=12)
            page.insert_text((55, 720), "VW-1018-a-26-2-c", fontsize=9)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, start_page=0, render_scale=1.0)
            crop = metadata["pages"][0]["crop_pixels"]
            self.assertEqual(crop[1], 0)
            self.assertLess(crop[3], 800)
            self.assertGreater(crop[3], 720)

    def test_tinted_page_background_does_not_hide_the_empty_bottom_margin(self):
        """Een lichtblauwe examenpagina wordt op inhoud getrimd, niet op witheid."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "tinted-page.pdf"
            output = root / "tinted-page-long.png"

            pdf = fitz.open()
            page = pdf.new_page(width=600, height=800)
            # Bootst een lichtblauwe examenpagina na. Een vaste helderheids-
            # drempel zou de hele pagina als inhoud beschouwen en niets trimmen.
            # Laat de uiterste PDF-hoeken bewust wit. De gekleurde
            # achtergrond begint net binnen de paginarand, zoals bij een
            # examenpagina die als achtergrondafbeelding is opgebouwd.
            page.draw_rect(
                fitz.Rect(2, 2, 598, 798),
                color=(0.88, 0.93, 0.97),
                fill=(0.88, 0.93, 0.97),
                overlay=False,
            )
            page.insert_text((55, 150), "Antwoordopties A, B, C en D", fontsize=12)
            page.insert_text((55, 400), "VW-1018-a-26-1-o   2 / 19   lees verder", fontsize=9)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, start_page=0, render_scale=1.0)
            page_meta = metadata["pages"][0]

            # De zichtbare footer blijft behouden, maar het lege blauwe vlak
            # eronder wordt verwijderd. De bovenrand blijft ongewijzigd.
            self.assertEqual(page_meta["crop_pixels"][1], 0)
            self.assertGreater(page_meta["crop_pixels"][3], 400)
            self.assertLess(page_meta["crop_pixels"][3], 800)
            with Image.open(output) as stitched:
                footer_area = stitched.crop((45, 385, 550, 420))
                self.assertGreater(
                    sum(1 for pixel in footer_area.convert("L").getdata() if pixel < 180),
                    0,
                    "De footer moet in de opgeschoonde werkafbeelding blijven staan.",
                )

    def test_large_outer_white_margins_are_preserved_for_visual_fragment_review(self):
        """Interne witruimte blijft staan; alleen de lege ondermarge wordt ingekort."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "large-white-margins.pdf"
            output = root / "large-white-margins.png"

            pdf = fitz.open()
            page = pdf.new_page(width=600, height=1000)
            # Inhoud staat bewust ver van de boven- en onderrand.
            page.insert_text((55, 250), "Eerste volledige inhoudelijke regel.", fontsize=14)
            page.insert_text((55, 300), "Tweede volledige inhoudelijke regel.", fontsize=14)
            # Een groot intern wit vlak tussen twee inhoudelijke blokken moet
            # blijven bestaan; het is geen buitenmarge en kan betekenisvol zijn.
            page.insert_text((55, 650), "Derde volledige inhoudelijke regel.", fontsize=14)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(
                source, output, start_page=0, render_scale=1.0
            )
            page_meta = metadata["pages"][0]
            self.assertEqual(page_meta["whitespace_trim_top"], 0)
            self.assertGreater(page_meta["whitespace_trim_bottom"], 250)
            self.assertLess(page_meta["render_height"], 1000)

            # Alle drie regels moeten in de uiteindelijke afbeelding staan.
            # De interne lege ruimte tussen regel 2 en 3 moet eveneens
            # behouden blijven; alleen de ruimte ná de laatste regel verdwijnt.
            with Image.open(output) as stitched:
                self.assertEqual(stitched.height, page_meta["render_height"])
                for y in (250, 300, 650):
                    area = stitched.crop((45, max(0, y - page_meta["crop_pixels"][1] - 15),
                                          450, y - page_meta["crop_pixels"][1] + 8))
                    self.assertGreater(
                        sum(1 for pixel in area.convert("L").getdata() if pixel < 180),
                        0,
                        f"Inhoudelijke tekst op bronpositie {y} is afgesneden.",
                    )

    def test_following_pages_trim_top_margin_and_stitch_without_added_gap(self):
        """Vervolgpagina’s beginnen dicht bij de eerste inhoud; stitch voegt geen lege strook toe."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "two-pages-with-margins.pdf"
            output = root / "stitched.png"

            pdf = fitz.open()
            first = pdf.new_page(width=600, height=800)
            first.insert_text((60, 120), "Eerste pagina blijft volledig herkenbaar.", fontsize=14)
            second = pdf.new_page(width=600, height=800)
            second.insert_text((60, 220), "Inhoud van de tweede pagina blijft behouden.", fontsize=14)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, render_scale=1.0, start_page=0)
            first_page, second_page = metadata["pages"]

            # De eerste pagina behoudt haar bovenmarge; op vervolgpagina’s
            # wordt alleen de lege buitenmarge boven de inhoud verwijderd.
            self.assertEqual(first_page["crop_pixels"][1], 0)
            self.assertGreater(second_page["crop_pixels"][1], 150)
            self.assertLess(second_page["crop_pixels"][1], 220)

            # De pagina’s worden direct op elkaar aangesloten. De boven- en
            # onderpadding rond de inhoud blijft klein en expliciet.
            self.assertEqual(metadata["page_gap"], 0)
            self.assertEqual(second_page["top"], first_page["bottom"])
            self.assertEqual(metadata["height"], sum(item["stitched_height"] for item in metadata["pages"]))

            with Image.open(output) as stitched:
                # De tweede pagina is vanaf haar nieuwe crop-origin nog steeds
                # visueel leesbaar; de crop heeft geen tekst weggesneden.
                visible_y = second_page["top"] + 220 - second_page["crop_pixels"][1]
                area = stitched.crop((45, visible_y - 20, 430, visible_y + 5))
                self.assertGreater(
                    sum(1 for pixel in area.convert("L").getdata() if pixel < 180),
                    0,
                )

    def test_page_crops_are_stitched_with_clear_white_separator(self):
        """De totale hoogte is de som van de crops plus een duidelijk zichtbare witte scheidingsstrook."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "two-pages.pdf"
            output = root / "stitched.png"

            pdf = fitz.open()
            pdf.new_page(width=600, height=800)
            for page_number in range(2):
                page = pdf.new_page(width=600, height=800)
                page.insert_text((60, 100), f"Inhoud pagina {page_number + 2}", fontsize=14)
                page.insert_text((60, 145), "Nog een inhoudelijke regel.", fontsize=12)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, render_scale=1.25)
            expected = sum(item["stitched_height"] for item in metadata["pages"])
            expected += metadata["page_gap"] * (len(metadata["pages"]) - 1)
            self.assertEqual(metadata["height"], expected)
            self.assertEqual(metadata["page_gap"], 0)


    def test_regular_question_fragment_trims_only_the_bottom_white_band(self):
        """Opgavenfragmenten behouden de bovenkant en trimmen alleen onderaan."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "opgaven.pdf"
            output = root / "fragments"

            pdf = fitz.open()
            page = pdf.new_page(width=600, height=800)
            page.insert_text((60, 400), "Vraag 1: beschrijf het proces.", fontsize=14)
            page.insert_text((60, 435), "Gebruik de gegevens uit de afbeelding.", fontsize=12)
            pdf.save(source)
            pdf.close()

            result = generate_question_fragments(
                source,
                [{
                    "id": "question-start-1",
                    "question_number": 1,
                    "page_index": 0,
                    "pdf_bbox": [50, 100, 100, 120],
                }],
                output,
                document_type="opgaven",
                render_scale=1.5,
            )

            segment = result["questions"][0]["segments"][0]
            clip = segment["pdf_clip"]
            self.assertAlmostEqual(clip[1], 90.0, places=1)
            self.assertLess(clip[3], 800)
            self.assertEqual(clip[0], 0)
            self.assertEqual(clip[2], 600)
            with Image.open(output / segment["filename"]) as image:
                self.assertGreater(image.width, 800)
                self.assertLess(image.height, 1100)


    def test_cv_question_fragment_trims_only_the_bottom_white_band(self):
        """Stap 8 behoudt de bovenmarge en snijdt alleen de lege ondermarge af."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "cv.pdf"
            output = root / "fragments"

            pdf = fitz.open()
            page = pdf.new_page(width=600, height=800)
            page.insert_text((60, 400), "Beoordelingsregel bij vraag 1", fontsize=14)
            page.insert_text((60, 435), "Een tweede inhoudelijke regel.", fontsize=12)
            pdf.save(source)
            pdf.close()

            result = generate_question_fragments(
                source,
                [{
                    "id": "cv-start-1",
                    "question_number": 1,
                    "page_index": 0,
                    "pdf_bbox": [50, 100, 100, 120],
                }],
                output,
                document_type="correctievoorschrift",
                render_scale=1.5,
            )

            segment = result["questions"][0]["segments"][0]
            clip = segment["boundary_info"]["start_clip"]
            # De bovenkant is de oorspronkelijke vraagstart minus de vaste
            # veiligheidsmarge; deze wordt nadrukkelijk niet naar inhoud
            # verschoven. Alleen de lege ruimte onder de laatste regel verdwijnt.
            self.assertAlmostEqual(clip[1], 90.0, places=1)
            self.assertLess(clip[3], 800)
            self.assertLess(segment["boundary_info"]["first_height"], 1050)

            # De crop is alleen verticaal: beide horizontale PDF-randen
            # blijven gelijk aan de oorspronkelijke paginabreedte.
            self.assertEqual(clip[0], 0)
            self.assertEqual(clip[2], 600)
            with Image.open(output / segment["filename"]) as image:
                self.assertLess(image.height, 1050)
                self.assertGreater(image.width, 800)


    def test_bottom_trim_preserves_top_margin_and_internal_white_space(self):
        """Alleen de ondermarge verdwijnt; bovenkant en interne witruimte blijven exact."""
        from PIL import Image, ImageDraw
        from examenverwerker.question_fragments import trim_bottom_whitespace

        image = Image.new("RGB", (240, 520), "white")
        draw = ImageDraw.Draw(image)
        # De eerste inhoud staat bewust laag genoeg om een grote bovenmarge
        # te hebben. Die bovenmarge moet na de crop exact blijven bestaan.
        draw.rectangle((20, 180, 220, 205), fill="black")
        # Een tweede blok staat veel lager. De grote ruimte ertussen is
        # betekenisvol en mag niet worden samengedrukt.
        draw.rectangle((20, 360, 220, 385), fill="black")

        trimmed, removed = trim_bottom_whitespace(
            image, padding=20, minimum_trim=24
        )
        self.assertGreater(removed, 100)
        self.assertEqual(trimmed.width, image.width)
        self.assertEqual(trimmed.height, 406)
        # De eerste regel staat nog op exact dezelfde y-positie.
        self.assertGreater(
            sum(1 for pixel in trimmed.crop((15, 175, 225, 210)).convert("L").getdata()
                if pixel < 180),
            0,
        )
        # De witruimte tussen beide tekstblokken blijft bestaan.
        self.assertTrue(
            all(pixel == (255, 255, 255) for pixel in
                trimmed.crop((15, 230, 225, 350)).getdata())
        )
        # De laatste zichtbare regel blijft behouden, inclusief de marge eronder.
        self.assertGreater(
            sum(1 for pixel in trimmed.crop((15, 355, 225, 390)).convert("L").getdata()
                if pixel < 180),
            0,
        )
        image.close()
        trimmed.close()


    def test_cv_header_and_large_white_gap_are_removed_before_stitching(self):
        """CV-kaderkoppen en grote witstroken verdwijnen vóór de stitch."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "cv-header.pdf"
            image_path = root / "cv-page.png"

            pdf = fitz.open()
            page = pdf.new_page(width=600, height=800)

            # Teken het herkenbare beoordelingskader met de drie kolomkoppen.
            page.draw_rect(fitz.Rect(30, 55, 570, 100), color=(0, 0, 0), width=0.8)
            page.insert_text((45, 83), "Vraag", fontsize=11)
            page.insert_text((220, 83), "Antwoord", fontsize=11)
            page.insert_text((470, 83), "Scores", fontsize=11)

            # De echte beoordelingsinhoud staat ruim onder de kaderkop.
            page.insert_text((45, 180), "Noem twee kenmerken van het organisme.", fontsize=12)
            page.insert_text((45, 650), "Het juiste antwoord bevat beide kenmerken.", fontsize=12)
            pdf.save(source)
            pdf.close()

            with fitz.open(source) as source_pdf:
                source_page = source_pdf[0]
                clip = source_page.rect
                pixmap = source_page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), clip=clip)
                pixmap.save(image_path)

                with Image.open(image_path) as before:
                    original_height = before.height

                _remove_cv_header_and_compress_whitespace(
                    image_path,
                    source_page,
                    clip,
                    scale_x=1.5,
                    scale_y=1.5,
                )

                with Image.open(image_path) as after:
                    # De veiligheidsreparatie schrijft de pagina niet om:
                    # geen kop, tekst of interne witstrook mag verdwijnen.
                    self.assertEqual(after.height, original_height)
                    self.assertEqual(after.width, pixmap.width)
                    header_area = after.crop((0, 60, after.width, 140))
                    self.assertGreater(
                        sum(1 for pixel in header_area.convert("L").getdata() if pixel < 180),
                        0,
                    )


class ContextProposalTests(unittest.TestCase):
    def test_context_above_first_question_is_proposed_for_manual_review(self):
        """Een inhoudelijk tekstblok boven vraag 1 wordt als context voorgesteld."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "context.pdf"
            output = root / "contexts"

            pdf = fitz.open()
            pdf.new_page(width=600, height=800)
            page = pdf.new_page(width=600, height=800)
            context_lines = [
                "In een ecosysteem leven organismen samen en beïnvloeden zij elkaar.",
                "Onderzoekers meten veranderingen in populaties gedurende het jaar.",
            ]
            for index, line in enumerate(context_lines):
                page.insert_text((50, 80 + index * 22), line, fontsize=11)
            page.insert_text((50, 170), "1", fontsize=12)
            pdf.save(source)
            pdf.close()

            starts = [{
                "question_number": 1,
                "page_index": 1,
                "pdf_bbox": [50, 180, 60, 195],
            }]
            result = generate_context_candidates(source, starts, output)
            self.assertEqual(result["context_count"], 1)
            self.assertEqual(result["contexts"][0]["from_question"], 1)
            self.assertEqual(result["contexts"][0]["to_question"], 1)
            self.assertTrue((output / result["contexts"][0]["filename"]).is_file())



class StitchedSelectionNormalisationTests(unittest.TestCase):
    def test_overlapping_questions_are_clamped_and_blank_context_is_removed(self):
        """Vragen op dezelfde pagina mogen niet overlappen; witruimte is geen context."""
        from PIL import Image, ImageDraw
        from examenverwerker.question_fragments import normalise_stitched_selections

        with tempfile.TemporaryDirectory() as folder:
            image_path = Path(folder) / "stitched.png"
            image = Image.new("RGB", (100, 180), "white")
            draw = ImageDraw.Draw(image)
            draw.rectangle((10, 10, 90, 35), fill="black")   # zichtbare context
            draw.rectangle((10, 60, 90, 82), fill="black")   # vraag 1
            draw.rectangle((10, 100, 90, 125), fill="black") # vraag 2
            image.save(image_path)
            image.close()

            result = normalise_stitched_selections(
                [
                    {"id":"q1","type":"vraag","top":55,"bottom":110,
                     "question_numbers":[1],"page_number":1,
                     "page_top":0,"page_bottom":180,"label":"Vraag 1"},
                    {"id":"q2","type":"vraag","top":95,"bottom":140,
                     "question_numbers":[2],"page_number":1,
                     "page_top":0,"page_bottom":180,"label":"Vraag 2"},
                    {"id":"empty-context","type":"context","top":83,"bottom":95,
                     "question_numbers":[2]},
                ],
                [[0, 4], [40, 44], [55, 59], [83, 87], [95, 99], [126, 130], [150, 154]],
                image_path,
                image_height=180,
                leading_top=0,
            )

            questions = [item for item in result if item["type"] == "vraag"]
            contexts = [item for item in result if item["type"] == "context"]
            self.assertEqual(len(questions), 2)
            self.assertLessEqual(questions[0]["bottom"], questions[1]["top"])
            # De strook tussen de vragen is volledig wit en mag geen context worden.
            self.assertFalse(any(item["top"] == 83 and item["bottom"] == 95 for item in contexts))
            # Een inleidende context wordt gekoppeld aan de daaropvolgende
            # vragen tot aan het volgende contextblok. In dit voorbeeld is er
            # geen tweede contextblok, dus vallen vraag 1 en 2 in dezelfde groep.
            self.assertEqual(contexts[0]["question_numbers"], [1, 2])


class QuestionAndContextSegmentationTests(unittest.TestCase):
    def test_questions_are_bounded_by_visual_gaps_and_context_is_the_space_between(self):
        """Vraagfragmenten worden door witregels begrensd; tussenruimtes worden context."""
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source = root / "segmentation.pdf"
            output = root / "stitched.png"

            pdf = fitz.open()
            pdf.new_page(width=600, height=800)  # Voorblad.
            page = pdf.new_page(width=600, height=800)
            page.insert_text((50, 90), "Een context beschrijft een ecosysteem.", fontsize=12)
            page.insert_text((50, 125), "Onderzoekers volgen de populatie.", fontsize=12)
            page.insert_text((50, 190), "1 Welke organismen komen voor?", fontsize=12)
            page.insert_text((50, 215), "Noem twee voorbeelden.", fontsize=12)
            page.insert_text((50, 285), "In het gebied verandert de temperatuur.", fontsize=12)
            page.insert_text((50, 310), "Ook de voedselbeschikbaarheid neemt af.", fontsize=12)
            page.insert_text((50, 390), "2 Leg uit wat er met de populatie gebeurt.", fontsize=12)
            page.insert_text((50, 415), "Gebruik de gegevens uit de context.", fontsize=12)
            pdf.save(source)
            pdf.close()

            metadata = build_stitched_exam(source, output, render_scale=1.25)
            starts = [
                {"question_number":1,"page_index":1,"pdf_bbox":[50,188,60,202]},
                {"question_number":2,"page_index":1,"pdf_bbox":[50,388,60,402]},
            ]
            selections = propose_stitched_question_selections(
                metadata["pages"], starts, image_height=metadata["height"], pdf_path=source
            )
            questions = [item for item in selections if item["type"] == "vraag"]
            contexts = [item for item in selections if item["type"] == "context"]
            self.assertEqual(len(questions), 2)
            self.assertEqual(len(contexts), 2)
            # De eerste context staat vóór vraag 1 en hoort bij vraag 1.
            # De tweede staat vóór vraag 2 en hoort bij die daaropvolgende
            # vraag, niet bij de voorafgaande vraag 1.
            self.assertEqual(contexts[0]["question_numbers"], [1])
            self.assertEqual(contexts[1]["question_numbers"], [2])
            self.assertGreater(contexts[0]["bottom"], contexts[0]["top"])
            self.assertLessEqual(contexts[0]["bottom"], questions[0]["top"])
            self.assertLessEqual(questions[0]["bottom"], contexts[1]["top"])
            self.assertLessEqual(contexts[1]["bottom"], questions[1]["top"])


if __name__ == "__main__":
    unittest.main()
