"""Tests voor contextvoorstellen en contextkoppelingen."""
import tempfile
import unittest
from pathlib import Path

import fitz

from examenverwerker.context_detection import generate_context_candidates, validate_context_review


class ContextDetectionTests(unittest.TestCase):
    def test_context_before_first_question_is_rendered_and_grouped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((60, 70), "Onderwerp over een biologisch proces", fontsize=14)
            page.insert_textbox((60, 100, 520, 260), "Wetenschappers onderzochten verschillende organismen en beschreven de omstandigheden waaronder dit proces plaatsvindt. De resultaten laten zien hoe de betrokken organismen reageren op veranderingen in hun leefomgeving en welke factoren daarbij een rol spelen.", fontsize=10)
            page.insert_text((60, 360), "Vraag 1 begint hier", fontsize=10)
            path = root / "context.pdf"
            doc.save(path)
            doc.close()
            result = generate_context_candidates(path,
                [{"question_number":1,"page_index":0,"pdf_bbox":[60,350,90,365]},
                 {"question_number":2,"page_index":0,"pdf_bbox":[60,500,90,515]}],
                root / "derived")
            self.assertEqual(result["context_count"], 1)
            context = result["contexts"][0]
            self.assertEqual(context["from_question"], 1)
            self.assertEqual(context["to_question"], 2)
            self.assertTrue((root / "derived" / context["filename"]).is_file())

    def test_continuation_without_heading_on_next_page_does_not_split_context(self):
        """Doorlopende tekst op pagina 2 hoort niet automatisch een nieuwe contextgroep."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = fitz.open()
            page1 = doc.new_page()
            page1.insert_text((60, 70), "Nieuwe context", fontsize=16)
            page1.insert_textbox((60, 100, 520, 260),
                "Dit is een uitgebreide introductie over een biologisch onderwerp. "
                "De tekst beschrijft de achtergrond en de belangrijkste gegevens. "
                "De context loopt door naar de volgende pagina.", fontsize=10)
            page1.insert_text((60, 360), "Vraag 1", fontsize=10)
            page2 = doc.new_page()
            page2.insert_textbox((60, 80, 520, 250),
                "Deze alinea is het vervolg van de context op de vorige pagina. "
                "Er staat geen nieuwe kop en de tekst hoort inhoudelijk bij hetzelfde onderwerp. "
                "Dit moet geen afzonderlijke contextgroep opleveren.", fontsize=10)
            page2.insert_text((60, 360), "Vraag 2", fontsize=10)
            path = root / "continued.pdf"
            doc.save(path)
            doc.close()
            result = generate_context_candidates(path,
                [{"question_number":1,"page_index":0,"pdf_bbox":[60,350,90,365]},
                 {"question_number":2,"page_index":1,"pdf_bbox":[60,350,90,365]}],
                root / "derived")
            self.assertEqual(result["context_count"], 1)
            self.assertEqual(result["contexts"][0]["from_question"], 1)
            self.assertEqual(result["contexts"][0]["to_question"], 2)

    def test_new_large_heading_on_following_page_starts_new_context(self):
        """Een duidelijke grotere kop op pagina 2 blijft een nieuw contextvoorstel."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = fitz.open()
            page1 = doc.new_page()
            page1.insert_text((60, 70), "Context één", fontsize=16)
            page1.insert_textbox((60, 100, 520, 260),
                "Een langere introductie met voldoende woorden om als context te worden herkend. "
                "Deze tekst hoort bij de eerste vraag.", fontsize=10)
            page1.insert_text((60, 360), "Vraag 1", fontsize=10)
            page2 = doc.new_page()
            page2.insert_text((60, 70), "Context twee", fontsize=18)
            page2.insert_textbox((60, 100, 520, 260),
                "Een tweede onderwerp met eigen achtergrondinformatie. "
                "Deze tekst is een zelfstandige context en hoort bij een andere vraag.", fontsize=10)
            page2.insert_text((60, 360), "Vraag 2", fontsize=10)
            path = root / "new-topic.pdf"
            doc.save(path)
            doc.close()
            result = generate_context_candidates(path,
                [{"question_number":1,"page_index":0,"pdf_bbox":[60,350,90,365]},
                 {"question_number":2,"page_index":1,"pdf_bbox":[60,350,90,365]}],
                root / "derived")
            self.assertEqual(result["context_count"], 2)
            self.assertEqual(result["contexts"][0]["to_question"], 1)
            self.assertEqual(result["contexts"][1]["from_question"], 2)


    def test_unbolded_same_size_standalone_heading_on_following_page_starts_new_context(self):
        """Een losstaande kop begint ook zonder vetdruk of groter lettertype een nieuwe context."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = fitz.open()
            page1 = doc.new_page()
            page1.insert_text((60, 70), "Context één", fontsize=10)
            page1.insert_textbox(
                (60, 100, 520, 260),
                "Een langere introductie met voldoende woorden om als context te worden herkend. "
                "Deze tekst hoort bij de eerste vraag en beschrijft het eerste onderwerp.",
                fontsize=10,
            )
            page1.insert_text((60, 360), "Vraag 1", fontsize=10)

            page2 = doc.new_page()
            page2.insert_text((60, 70), "Context twee", fontsize=10)
            page2.insert_textbox(
                (60, 100, 520, 260),
                "Een tweede onderwerp met eigen achtergrondinformatie. "
                "Deze tekst vormt een zelfstandige context en hoort bij een andere vraag.",
                fontsize=10,
            )
            page2.insert_text((60, 360), "Vraag 2", fontsize=10)

            path = root / "plain-heading.pdf"
            doc.save(path)
            doc.close()
            result = generate_context_candidates(
                path,
                [
                    {"question_number": 1, "page_index": 0, "pdf_bbox": [60, 350, 90, 365]},
                    {"question_number": 2, "page_index": 1, "pdf_bbox": [60, 350, 90, 365]},
                ],
                root / "derived",
            )
            self.assertEqual(result["context_count"], 2)
            self.assertEqual(
                [(item["from_question"], item["to_question"]) for item in result["contexts"]],
                [(1, 1), (2, 2)],
            )

    def test_running_exam_header_does_not_start_a_new_context_group(self):
        """Een paginakop met niveau/jaar wordt niet als inhoudelijke contexttitel gezien."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = fitz.open()
            page1 = doc.new_page()
            page1.insert_text((60, 70), "Context één", fontsize=10)
            page1.insert_textbox(
                (60, 100, 520, 260),
                "Een eerste context met voldoende inhoudelijke tekst. "
                "De tekst beschrijft het onderwerp en de bijbehorende biologische gegevens.",
                fontsize=10,
            )
            page1.insert_text((60, 360), "Vraag 1", fontsize=10)

            page2 = doc.new_page()
            page2.insert_text((60, 70), "Biologie vwo 2026", fontsize=10)
            page2.insert_textbox(
                (60, 100, 520, 260),
                "Deze alinea is een vervolg op de context van de vorige pagina. "
                "Er staat geen nieuwe contextkop en de inhoud hoort bij hetzelfde onderwerp.",
                fontsize=10,
            )
            page2.insert_text((60, 360), "Vraag 2", fontsize=10)

            path = root / "running-header.pdf"
            doc.save(path)
            doc.close()
            result = generate_context_candidates(
                path,
                [
                    {"question_number": 1, "page_index": 0, "pdf_bbox": [60, 350, 90, 365]},
                    {"question_number": 2, "page_index": 1, "pdf_bbox": [60, 350, 90, 365]},
                ],
                root / "derived",
            )
            self.assertEqual(result["context_count"], 1)
            self.assertEqual(result["contexts"][0]["to_question"], 2)

    def test_bold_same_size_heading_on_following_page_splits_context_group(self):
        """Een vetgedrukte kop begint een nieuwe context, ook bij gelijke puntgrootte."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = fitz.open()
            page1 = doc.new_page()
            page1.insert_text((60, 70), "Context één", fontsize=16)
            page1.insert_textbox(
                (60, 100, 520, 260),
                "Een langere introductie met voldoende woorden om als context te worden herkend. "
                "Deze tekst hoort bij de eerste vraag.",
                fontsize=10,
            )
            page1.insert_text((60, 360), "Vraag 1", fontsize=10)

            page2 = doc.new_page()
            # Deze kop gebruikt bewust hetzelfde letterformaat als de tekst.
            page2.insert_text((60, 70), "Context twee", fontsize=10, fontname="hebo")
            page2.insert_textbox(
                (60, 100, 520, 260),
                "Een tweede onderwerp met eigen achtergrondinformatie. "
                "Deze tekst is een zelfstandige context en hoort bij een andere vraag.",
                fontsize=10,
            )
            page2.insert_text((60, 360), "Vraag 2", fontsize=10)

            path = root / "bold-new-topic.pdf"
            doc.save(path)
            doc.close()

            result = generate_context_candidates(
                path,
                [
                    {"question_number": 1, "page_index": 0, "pdf_bbox": [60, 350, 90, 365]},
                    {"question_number": 2, "page_index": 1, "pdf_bbox": [60, 350, 90, 365]},
                ],
                root / "derived",
            )

            self.assertEqual(result["context_count"], 2)
            self.assertEqual(
                [(item["from_question"], item["to_question"]) for item in result["contexts"]],
                [(1, 1), (2, 2)],
            )


    def test_large_gap_and_small_previous_question_remnant_are_trimmed(self):
        """Een klein los restblok boven de context wordt niet meegeknipt."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((60, 65), "D neemt toe positief", fontsize=11)
            page.insert_text((60, 190), "VW-1018-a-26-1-o 2 / 19 lees verder", fontsize=8)
            page.insert_textbox((60, 520, 530, 700),
                "Om de trombocytopenie bij Rosie vast te stellen is het aantal "
                "bloedplaatjes in het bloed bepaald. Door toevoeging van een "
                "kleurstof aan een microscopisch preparaat van bloed worden "
                "bloedplaatjes zichtbaar als donkere vlekken.", fontsize=12)
            page.insert_text((60, 760), "Vraag 3", fontsize=10)
            path = root / "gap.pdf"
            doc.save(path)
            doc.close()
            result = generate_context_candidates(path,
                [{"question_number":3,"page_index":0,"pdf_bbox":[60,750,90,765]}],
                root / "derived")
            self.assertEqual(result["context_count"], 1)
            context = result["contexts"][0]
            self.assertNotIn("D neemt toe positief", context["extracted_text"])
            self.assertIn("trombocytopenie", context["extracted_text"])
            self.assertLess(context["pdf_clip"][1], 520)


    def test_footer_gap_trim_is_not_blocked_by_many_words_in_upper_blocks(self):
        """Los antwoordrest + footer wordt ook bij meer dan 12 woorden weggeknipt."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((60, 65), "D neemt toe en het antwoord is positief", fontsize=11)
            page.insert_text((60, 190), "VW-1018-a-26-1-o 2 / 19 lees verder", fontsize=8)
            page.insert_textbox((60, 520, 530, 700),
                "Om de trombocytopenie bij Rosie vast te stellen is het aantal "
                "bloedplaatjes in het bloed bepaald. Door toevoeging van een "
                "kleurstof aan een microscopisch preparaat van bloed worden "
                "bloedplaatjes zichtbaar als donkere vlekken.", fontsize=12)
            page.insert_text((60, 760), "Vraag 3", fontsize=10)
            path = root / "footer-gap.pdf"
            doc.save(path)
            doc.close()
            result = generate_context_candidates(path,
                [{"question_number":3,"page_index":0,"pdf_bbox":[60,750,90,765]}],
                root / "derived")
            self.assertEqual(result["context_count"], 1)
            context = result["contexts"][0]
            self.assertNotIn("D neemt toe", context["extracted_text"])
            self.assertNotIn("lees verder", context["extracted_text"])
            self.assertIn("trombocytopenie", context["extracted_text"])
            self.assertGreater(context["pdf_clip"][1], 450)

    def test_short_text_above_large_gap_is_preserved_without_footer_signal(self):
        """Korte echte tekst boven een witruimtezone mag niet blind verdwijnen."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = fitz.open()
            page = doc.new_page()
            page.insert_text((60, 65), "Korte relevante kop", fontsize=11)
            page.insert_textbox((60, 520, 530, 700),
                "De context beschrijft het biologisch onderzoek en de omstandigheden. "
                "Deze gegevens zijn relevant voor de volgende vraag en moeten "
                "zichtbaar blijven in de contextafbeelding.", fontsize=12)
            page.insert_text((60, 760), "Vraag 3", fontsize=10)
            path = root / "preserve.pdf"
            doc.save(path)
            doc.close()
            result = generate_context_candidates(path,
                [{"question_number":3,"page_index":0,"pdf_bbox":[60,750,90,765]}],
                root / "derived")
            self.assertEqual(result["context_count"], 1)
            context = result["contexts"][0]
            self.assertIn("Korte relevante kop", context["extracted_text"])
            self.assertEqual(context["pdf_clip"][1], 38.0)

    def test_context_ranges_start_after_each_context_and_stop_at_next_new_group(self):
        """Contextbereiken volgen overal de volgorde van fragmenten en vraagstarts.

        De voorbeelden beginnen na vraag 2, vraag 5 en vraag 12. Een
        vervolgfragment zonder nieuwe kop op de volgende pagina blijft bij
        dezelfde contextgroep horen.
        """
        from examenverwerker.context_detection import assign_context_group_question_numbers

        selections = [
            {"id":"context-before-q1","type":"context","top":0,"bottom":8,"question_numbers":[1]},
            {"id":"q1","type":"vraag","top":10,"bottom":20,"question_numbers":[1]},
            {"id":"q2","type":"vraag","top":30,"bottom":40,"question_numbers":[2]},
            {"id":"context-after-q2","type":"context","top":45,"bottom":50,"question_numbers":[2]},
            {"id":"q3","type":"vraag","top":55,"bottom":65,"question_numbers":[3]},
            {"id":"q4","type":"vraag","top":70,"bottom":80,"question_numbers":[4]},
            {"id":"q5","type":"vraag","top":90,"bottom":100,"question_numbers":[5]},
            {"id":"context-after-q5","type":"context","top":105,"bottom":110,"question_numbers":[5]},
            {"id":"q6","type":"vraag","top":115,"bottom":125,"question_numbers":[6]},
            {"id":"q7","type":"vraag","top":130,"bottom":140,"question_numbers":[7]},
            # Vervolg van dezelfde contextgroep op de volgende pagina.
            {"id":"context-after-q5-continuation","type":"context","top":150,"bottom":160,"question_numbers":[7]},
            {"id":"q12","type":"vraag","top":170,"bottom":180,"question_numbers":[12]},
            {"id":"context-after-q12","type":"context","top":185,"bottom":190,"question_numbers":[12]},
            {"id":"q13","type":"vraag","top":195,"bottom":205,"question_numbers":[13]},
            {"id":"q27","type":"vraag","top":300,"bottom":310,"question_numbers":[27]},
        ]
        result = assign_context_group_question_numbers(
            selections,
            new_context_group_ids={
                "context-after-q2", "context-after-q5", "context-after-q12"
            },
        )
        by_id = {item["id"]: item for item in result}

        self.assertEqual(by_id["context-before-q1"]["question_numbers"], [1, 2])
        self.assertEqual(by_id["context-after-q2"]["question_numbers"], [3, 4, 5])
        # Het eerste fragment is het anker en krijgt alle groepsvragen.
        self.assertEqual(by_id["context-after-q5"]["question_numbers"], [6, 7, 12])
        self.assertEqual(
            by_id["context-after-q5-continuation"]["question_numbers"],
            [12],
        )
        self.assertEqual(by_id["context-after-q12"]["question_numbers"], [13, 27])
        self.assertEqual(
            by_id["context-after-q5"]["context_group_question_numbers"],
            [6, 7, 12],
        )
        self.assertEqual(
            by_id["context-after-q5-continuation"]["context_group_question_numbers"],
            [6, 7, 12],
        )
        self.assertEqual(
            by_id["context-after-q5"]["context_group_id"],
            by_id["context-after-q5-continuation"]["context_group_id"],
        )

    def test_first_context_fragment_itself_gets_full_group_question_range(self):
        from examenverwerker.context_detection import assign_context_group_question_numbers

        selections = [
            {"id": "context-anchor", "type": "context", "top": 10, "bottom": 30,
             "question_numbers": [1]},
            {"id": "q1", "type": "vraag", "top": 35, "bottom": 55, "question_numbers": [1]},
            {"id": "context-continuation", "type": "context", "top": 70, "bottom": 90,
             "question_numbers": [2]},
            {"id": "q2", "type": "vraag", "top": 95, "bottom": 115, "question_numbers": [2]},
            {"id": "context-continuation-2", "type": "context", "top": 120, "bottom": 125,
             "question_numbers": [3]},
            {"id": "q3", "type": "vraag", "top": 130, "bottom": 150, "question_numbers": [3]},
            {"id": "context-next-group", "type": "context", "top": 170, "bottom": 190,
             "question_numbers": [3]},
        ]
        result = assign_context_group_question_numbers(
            selections, new_context_group_ids={"context-next-group"}
        )
        by_id = {item["id"]: item for item in result}
        self.assertEqual(by_id["context-anchor"]["question_numbers"], [1, 2, 3])
        self.assertEqual(by_id["context-continuation"]["question_numbers"], [2])
        self.assertEqual(by_id["context-continuation-2"]["question_numbers"], [3])
        self.assertEqual(by_id["context-anchor"]["context_group_question_numbers"], [1, 2, 3])

    def test_question_fragment_keeps_visual_stop_before_unclassified_gap(self):
        from PIL import Image, ImageDraw
        from examenverwerker.question_fragments import normalise_stitched_selections

        with tempfile.TemporaryDirectory() as tmp:
            image_path = Path(tmp) / "same-page.png"
            image = Image.new("RGB", (100, 200), "white")
            draw = ImageDraw.Draw(image)
            draw.rectangle((10, 10, 90, 50), fill="black")
            # Zichtbare inhoud in het tussenblok, maar geen expliciet
            # contextsignaal en geen omkadering.
            draw.rectangle((10, 65, 90, 90), fill="black")
            draw.rectangle((10, 120, 90, 180), fill="black")
            image.save(image_path)
            image.close()

            selections = [
                {"id": "q1", "type": "vraag", "top": 10, "bottom": 55,
                 "question_numbers": [1], "page_number": 1,
                 "page_top": 0, "page_bottom": 200,
                 "label": "Automatisch voorstel — begrensd door witregel/kader"},
                {"id": "q2", "type": "vraag", "top": 120, "bottom": 190,
                 "question_numbers": [2], "page_number": 1,
                 "page_top": 0, "page_bottom": 200},
            ]
            result = normalise_stitched_selections(
                selections,
                [[0, 9], [51, 59], [91, 110], [181, 199]],
                image_path,
                image_height=200,
                context_candidates_only=True,
            )
            first = next(item for item in result if item["id"] == "q1")
            self.assertLessEqual(first["bottom"], 59)

    def test_question_fragment_is_clipped_at_source_page_boundary(self):
        from PIL import Image, ImageDraw
        from examenverwerker.question_fragments import normalise_stitched_selections

        with tempfile.TemporaryDirectory() as tmp:
            image_path = Path(tmp) / "stitched.png"
            image = Image.new("RGB", (100, 200), "white")
            draw = ImageDraw.Draw(image)
            draw.rectangle((10, 10, 90, 99), fill="black")
            draw.rectangle((10, 120, 90, 180), fill="black")
            image.save(image_path)
            image.close()

            selections = [
                {"id": "q1", "type": "vraag", "top": 10, "bottom": 125,
                 "question_numbers": [1], "page_number": 1,
                 "page_top": 0, "page_bottom": 100},
                {"id": "q2", "type": "vraag", "top": 120, "bottom": 190,
                 "question_numbers": [2], "page_number": 2,
                 "page_top": 100, "page_bottom": 200},
            ]
            result = normalise_stitched_selections(
                selections,
                [[0, 9], [100, 119], [181, 199]],
                image_path,
                image_height=200,
                context_candidates_only=True,
            )
            first = next(item for item in result if item["id"] == "q1")
            self.assertLessEqual(first["bottom"], 100)
            self.assertEqual(first["page_number"], 1)

    def test_framed_region_is_always_recognised_as_context(self):
        from examenverwerker.question_fragments import _looks_like_context_region

        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "framed-context.pdf"
            doc = fitz.open()
            page = doc.new_page(width=600, height=800)
            page.draw_rect(fitz.Rect(30, 100, 570, 300), color=(0, 0, 0), width=1.2)
            doc.save(path)
            doc.close()
            with fitz.open(path) as pdf:
                metadata = [{
                    "page_number": 1, "top": 0, "bottom": 800,
                    "crop_pixels": [0, 0, 600, 800],
                    "render_width": 600, "stitched_width": 600,
                }]
                self.assertTrue(_looks_like_context_region(
                    pdf, metadata, 95, 305, render_scale=1.0
                ))

    def test_context_group_metadata_is_preserved_separately_from_fragment_range(self):
        from examenverwerker.context_detection import preserve_context_group_metadata

        selection = {
            "id": "context-fragment-2",
            "type": "context",
            "question_numbers": [4, 5],
            "context_group_id": "context-fragment-1",
            "context_group_question_numbers": [3, 4, 5, 6],
        }
        metadata = preserve_context_group_metadata(selection)
        self.assertEqual(metadata["context_group_id"], "context-fragment-1")
        self.assertEqual(metadata["context_group_question_numbers"], [3, 4, 5, 6])
        self.assertEqual(selection["question_numbers"], [4, 5],
                         "De lokale fragmentkoppeling mag niet worden overschreven door het groepsbereik")

    def test_first_context_fragment_publishes_full_group_range_and_continuations_stay_local(self):
        from examenverwerker.context_detection import context_question_numbers_for_publication

        anchor = {
            "id": "context-anchor",
            "type": "context",
            "top": 100,
            "bottom": 180,
            "question_numbers": [1, 2],
            "context_group_id": "group-a",
            "context_group_question_numbers": [1, 2, 3, 4],
        }
        continuation = {
            "id": "context-continuation",
            "type": "context",
            "top": 240,
            "bottom": 300,
            "question_numbers": [3, 4],
            "context_group_id": "group-a",
            "context_group_question_numbers": [1, 2, 3, 4],
        }
        contexts = [continuation, anchor]

        self.assertEqual(
            context_question_numbers_for_publication(anchor, contexts),
            [1, 2, 3, 4],
        )
        self.assertEqual(
            context_question_numbers_for_publication(continuation, contexts),
            [3, 4],
        )
        # Publicatiebereiken veranderen nooit de lokaal opgeslagen fragmentkoppelingen.
        self.assertEqual(anchor["question_numbers"], [1, 2])
        self.assertEqual(continuation["question_numbers"], [3, 4])

    def test_legacy_context_without_group_metadata_keeps_its_local_range(self):
        from examenverwerker.context_detection import context_question_numbers_for_publication

        context = {
            "id": "legacy-context",
            "type": "context",
            "top": 50,
            "bottom": 100,
            "question_numbers": [5, 6],
        }
        self.assertEqual(
            context_question_numbers_for_publication(context, [context]),
            [5, 6],
        )

    def test_legacy_group_reconstruction_can_add_metadata_without_changing_local_ranges(self):
        from examenverwerker.context_detection import assign_context_group_question_numbers

        selections = [
            {"id": "legacy-context-anchor", "type": "context", "top": 10, "bottom": 20,
             "question_numbers": [1]},
            {"id": "question-1", "type": "vraag", "top": 25, "bottom": 90,
             "question_numbers": [1]},
            {"id": "legacy-context-continuation", "type": "context", "top": 110, "bottom": 120,
             "question_numbers": [2]},
            {"id": "question-2", "type": "vraag", "top": 125, "bottom": 180,
             "question_numbers": [2]},
        ]

        enriched = assign_context_group_question_numbers(
            selections,
            new_context_group_ids=set(),
            target_context_ids=set(),
        )
        by_id = {item["id"]: item for item in enriched}

        self.assertEqual(by_id["legacy-context-anchor"]["question_numbers"], [1])
        self.assertEqual(by_id["legacy-context-continuation"]["question_numbers"], [2])
        self.assertEqual(
            by_id["legacy-context-anchor"]["context_group_question_numbers"],
            [1, 2],
        )
        self.assertEqual(
            by_id["legacy-context-continuation"]["context_group_question_numbers"],
            [1, 2],
        )
        self.assertEqual(
            by_id["legacy-context-anchor"]["context_group_id"],
            by_id["legacy-context-continuation"]["context_group_id"],
        )

    def test_invalid_context_group_metadata_is_not_saved(self):
        from examenverwerker.context_detection import preserve_context_group_metadata

        self.assertEqual(preserve_context_group_metadata({
            "context_group_id": "context-a",
            "context_group_question_numbers": [1, "2", 3],
        }), {})
        self.assertEqual(preserve_context_group_metadata({
            "context_group_id": "",
            "context_group_question_numbers": [1, 2],
        }), {})

    def test_context_review_requires_all_contexts_and_valid_question_range(self):
        payload = {"contexts":[{"id":"context-p1","from_question":1,"to_question":3,"reviewed":True}]}
        result = validate_context_review(payload, {"context-p1"}, {1,2,3,4})
        self.assertTrue(result["reviewed_all_contexts"])
        with self.assertRaisesRegex(ValueError, "niet-bestaand vraagnummer"):
            validate_context_review({"contexts":[{"id":"context-p1","from_question":1,"to_question":5,"reviewed":True}]},
                                    {"context-p1"}, {1,2,3,4})


    def test_context_group_links_following_questions_across_pages_until_next_title(self):
        from examenverwerker.context_detection import assign_context_group_question_numbers

        selections = [
            {"id":"context-1","type":"context","top":0,"bottom":10,"question_numbers":[1]},
            {"id":"question-1","type":"vraag","top":11,"bottom":30,"question_numbers":[1]},
            {"id":"question-2","type":"vraag","top":40,"bottom":60,"question_numbers":[2]},
            # Vervolg van dezelfde context op de volgende pagina; geen kop.
            {"id":"context-2","type":"context","top":70,"bottom":80,"question_numbers":[3]},
            {"id":"question-3","type":"vraag","top":81,"bottom":100,"question_numbers":[3]},
            # Deze context bevat een nieuwe typografische titel.
            {"id":"context-3","type":"context","top":110,"bottom":120,"question_numbers":[4]},
            {"id":"question-4","type":"vraag","top":121,"bottom":140,"question_numbers":[4]},
            {"id":"context-4","type":"context","top":150,"bottom":160,"question_numbers":[5]},
            {"id":"question-5","type":"vraag","top":161,"bottom":180,"question_numbers":[5]},
        ]
        result = assign_context_group_question_numbers(
            selections, new_context_group_ids={"context-3"}
        )
        by_id = {item["id"]: item for item in result}

        self.assertEqual(by_id["context-1"]["question_numbers"], [1, 2, 3])
        self.assertEqual(by_id["context-2"]["question_numbers"], [3])
        self.assertEqual(by_id["context-3"]["question_numbers"], [4, 5])
        self.assertEqual(by_id["context-4"]["question_numbers"], [5])
        self.assertEqual(by_id["context-1"]["context_group_question_numbers"], [1, 2, 3])
        self.assertEqual(by_id["context-2"]["context_group_question_numbers"], [1, 2, 3])
        self.assertEqual(by_id["context-3"]["context_group_question_numbers"], [4, 5])
        self.assertEqual(by_id["context-4"]["context_group_question_numbers"], [4, 5])
        self.assertEqual(by_id["context-1"]["context_group_id"], by_id["context-2"]["context_group_id"])
        self.assertEqual(by_id["context-3"]["context_group_id"], by_id["context-4"]["context_group_id"])
        # De associatiehelper mag nooit de zorgvuldig bepaalde uitsneden wijzigen.
        for original in selections:
            self.assertEqual(by_id[original["id"]]["top"], original["top"])
            self.assertEqual(by_id[original["id"]]["bottom"], original["bottom"])



    def test_targeted_context_group_update_preserves_manual_context_links(self):
        from examenverwerker.context_detection import assign_context_group_question_numbers

        selections = [
            {"id":"auto-context-between-1-2","type":"context","top":0,"bottom":10,"question_numbers":[1]},
            {"id":"question-1","type":"vraag","top":11,"bottom":20,"question_numbers":[1]},
            {"id":"question-2","type":"vraag","top":30,"bottom":40,"question_numbers":[2]},
            {"id":"manual-context-2","type":"context","top":50,"bottom":60,"question_numbers":[99]},
            {"id":"question-3","type":"vraag","top":61,"bottom":70,"question_numbers":[3]},
        ]
        result = assign_context_group_question_numbers(
            selections,
            new_context_group_ids={"manual-context-2"},
            target_context_ids={"auto-context-between-1-2"},
        )
        by_id = {item["id"]: item for item in result}
        self.assertEqual(by_id["auto-context-between-1-2"]["question_numbers"], [1, 2])
        self.assertEqual(by_id["manual-context-2"]["question_numbers"], [99])
        self.assertEqual(by_id["auto-context-between-1-2"]["top"], 0)
        self.assertEqual(by_id["auto-context-between-1-2"]["bottom"], 10)
