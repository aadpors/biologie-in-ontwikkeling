"""Regressietests voor gerichte vervangingen uit CV-aanvullingen."""
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw
import fitz

from examenverwerker import main
from examenverwerker.question_fragments import build_stitched_exam
from examenverwerker.cv_supplement import (
    compose_replaced_comment_image,
    extract_replacement_comments,
    last_comment_heading_line_index,
    replacement_comment_line_span,
    replace_cv_comment_block,
)


class CvSupplementReplacementTests(unittest.TestCase):
    def test_vwo_2021_question_22_replaces_only_comment(self):
        original = (
            "maximumscore 2\n"
            "de CRISPR-Cas-locus op de juiste plaats aanwijzen 1\n"
            "de rol van het DNA benoemen 1\n"
            "Opmerking\n"
            "Als de kandidaat bij (deel) 3 CRISPR(-Cas)-locus noteert, dit niet goed rekenen."
        )
        supplement = (
            "Op pagina 8, bij vraag 22 moet\n"
            "Opmerking\n"
            "Als de kandidaat bij (deel) 3 CRISPR(-Cas)-locus noteert, dit niet goed rekenen.\n"
            "vervangen worden door:\n"
            "Opmerkingen\n"
            "Als de kandidaat bij (deel) 3 CRISPR(-Cas)-locus noteert, dit niet goed rekenen.\n"
            "Als de kandidaat bij 1 en/of 3 CRISPR-DNA noteert, dit goed rekenen.\n"
            "en\n"
            "Op pagina 9, bij vraag 25 moet ..."
        )
        result = replace_cv_comment_block(original, supplement)
        self.assertIn("de CRISPR-Cas-locus op de juiste plaats aanwijzen 1", result)
        self.assertIn("de rol van het DNA benoemen 1", result)
        self.assertEqual(result.count("dit niet goed rekenen."), 1)
        self.assertIn("Als de kandidaat bij 1 en/of 3 CRISPR-DNA noteert, dit goed rekenen.", result)
        self.assertEqual(result.count("Opmerkingen"), 1)
        self.assertNotIn("Op pagina 8", result)
        self.assertNotIn("Op pagina 9", result)

    def test_vwo_2021_question_25_replaces_only_comment(self):
        original = (
            "maximumscore 2\n"
            "een juiste berekening van het solaninegehalte 1\n"
            "een passende conclusie 1\n"
            "Opmerking\n"
            "Als de kandidaat uitgaat van het niet goed wegsnijden van groene delen of van het door "
            "koken/bakken/frituren van de aardappels verminderen van het solaninegehalte, het "
            "tweede scorepunt niet toekennen."
        )
        supplement = (
            "Op pagina 9, bij vraag 25 moet\n"
            "Opmerking\n"
            "Als de kandidaat uitgaat van het niet goed wegsnijden van groene delen of van het door "
            "koken/bakken/frituren van de aardappels verminderen van het solaninegehalte, het "
            "tweede scorepunt niet toekennen.\n"
            "vervangen worden door:\n"
            "Opmerkingen\n"
            "Als de kandidaat uitgaat van het niet goed wegsnijden van groene delen of van het door "
            "koken/bakken/frituren van de aardappels verminderen van het solaninegehalte, het "
            "tweede scorepunt niet toekennen.\n"
            "Als de kandidaat een juiste berekening maakt van de hoeveelheid solanine in een "
            "bepaalde hoeveelheid aardappels, en een daarbij passende conclusie geeft, het "
            "tweede scorepunt toekennen.\n"
            "en\n"
            "Op pagina 10, bij vraag 29 moet ..."
        )
        result = replace_cv_comment_block(original, supplement)
        self.assertIn("een juiste berekening van het solaninegehalte 1", result)
        self.assertIn("een passende conclusie 1", result)
        self.assertIn("het tweede scorepunt toekennen.", result)
        self.assertEqual(result.count("het tweede scorepunt niet toekennen."), 1)
        self.assertNotIn("Op pagina 10", result)

    def test_vwo_2021_question_29_adds_third_comment_without_losing_rubric(self):
        original = (
            "maximumscore 2\n"
            "twee juiste kruisingstabellen 1\n"
            "een juiste aanduiding van de fenotypen 1\n"
            "Opmerkingen\n"
            "Aan twee juiste kruisingstabellen zonder aanduiding 1 punt toekennen.\n"
            "Een inhoudelijk juist antwoord zonder twee tabellen 1 punt toekennen."
        )
        supplement = (
            "Op pagina 10, bij vraag 29 moet\n"
            "Opmerkingen\n"
            "Aan twee juiste kruisingstabellen zonder aanduiding 1 punt toekennen.\n"
            "Een inhoudelijk juist antwoord zonder twee tabellen 1 punt toekennen.\n"
            "vervangen worden door:\n"
            "Opmerkingen\n"
            "Aan twee juiste kruisingstabellen zonder aanduiding 1 punt toekennen.\n"
            "Een inhoudelijk juist antwoord zonder twee tabellen 1 punt toekennen.\n"
            "Als de kandidaat op een andere manier duidelijk aangeeft welke genotypen kunnen zelfbestuiven, dit niet fout rekenen.\n"
            "NB\n"
            "a. Administratieve instructie."
        )
        result = replace_cv_comment_block(original, supplement)
        self.assertIn("twee juiste kruisingstabellen 1", result)
        self.assertIn("een juiste aanduiding van de fenotypen 1", result)
        self.assertIn("welke genotypen kunnen zelfbestuiven", result)
        self.assertNotIn("Administratieve instructie", result)
        self.assertEqual(result.count("Opmerkingen"), 1)

    def test_missing_original_comment_appends_replacement_without_overwriting_answer(self):
        original = "maximumscore 1\nHet juiste biologische antwoord noemen."
        supplement = (
            "Bij vraag 5 moet Opmerking vervangen worden door:\n"
            "Opmerkingen\n"
            "Een alternatieve formulering ook goed rekenen.\n"
            "NB\n"
            "Administratieve tekst."
        )
        result = replace_cv_comment_block(original, supplement)
        self.assertTrue(result.startswith(original))
        self.assertEqual(result.count("Opmerkingen"), 1)
        self.assertIn("Een alternatieve formulering ook goed rekenen.", result)
        self.assertNotIn("Administratieve tekst", result)

    def test_non_comment_replacement_does_not_get_misclassified(self):
        self.assertIsNone(extract_replacement_comments(
            "Bij vraag 5 moet antwoord A vervangen worden door antwoord B."
        ))
        self.assertIsNone(replace_cv_comment_block(
            "maximumscore 1\nA",
            "Bij vraag 5 moet antwoord A vervangen worden door antwoord B."
        ))


    def test_replacement_comment_line_span_excludes_old_text_and_trailing_instructions(self):
        lines = [
            "Bij vraag 22 moet",
            "Opmerking",
            "Oude opmerking die in het supplement wordt geciteerd.",
            "vervangen worden door:",
            "Opmerkingen",
            "De nieuwe opmerking blijft behouden.",
            "Ook deze nieuwe opmerking blijft behouden.",
            "en",
            "Bij vraag 25 moet ...",
        ]
        original_lines = [
            "maximumscore 1",
            "Het juiste antwoord noemen.",
            "Opmerking",
            "De oude opmerking.",
        ]
        self.assertEqual(last_comment_heading_line_index(original_lines), 2)
        self.assertEqual(replacement_comment_line_span(lines), (4, 6))

    def test_comment_heading_accepts_parenthesized_en_variant(self):
        self.assertEqual(last_comment_heading_line_index(["Opmerking(en)", "Nieuwe tekst"]), 0)
        supplement = (
            "Bij vraag 5 moet Opmerking(en) vervangen worden door:\n"
            "Opmerking(en)\n"
            "Alleen de nieuwe opmerkingen blijven staan.\n"
            "en"
        )
        self.assertIsNotNone(extract_replacement_comments(supplement))
        self.assertEqual(replacement_comment_line_span(supplement.splitlines()), (1, 2))

    def test_composed_image_keeps_cv_criteria_and_replaces_old_comment_pixels(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original_path = root / "original.png"
            supplement_path = root / "supplement.png"
            output_path = root / "effective.png"

            original = Image.new("RGB", (40, 100), "white")
            original_draw = ImageDraw.Draw(original)
            original_draw.rectangle((0, 0, 39, 39), fill="blue")
            original_draw.rectangle((0, 40, 39, 99), fill="red")
            original.save(original_path)
            original.close()

            supplement = Image.new("RGB", (40, 100), "white")
            supplement_draw = ImageDraw.Draw(supplement)
            supplement_draw.rectangle((0, 0, 39, 19), fill="yellow")
            supplement_draw.rectangle((0, 20, 39, 59), fill="green")
            supplement_draw.rectangle((0, 60, 39, 99), fill="orange")
            supplement.save(supplement_path)
            supplement.close()

            self.assertTrue(compose_replaced_comment_image(
                str(original_path), str(supplement_path),
                original_cut_y=40,
                replacement_start_y=20,
                replacement_end_y=60,
                output_path=str(output_path),
                gap=4,
            ))

            with Image.open(output_path) as merged:
                self.assertEqual(merged.getpixel((10, 10)), (0, 0, 255))
                self.assertEqual(merged.getpixel((10, 50)), (0, 128, 0))
                # De oude rode opmerking en het gele supplementvoorblad
                # zitten niet in de definitieve samengestelde uitsnede.
                self.assertNotIn((255, 0, 0), merged.getdata())
                self.assertNotIn((255, 255, 0), merged.getdata())

    def test_pdf_text_lines_map_to_exact_stitched_fragment_pixel_positions(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source_path = root / "source.pdf"
            stitched_path = root / "stitched.png"

            document = fitz.open()
            page = document.new_page(width=400, height=500)
            page.insert_text((50, 100), "Opmerking", fontsize=12)
            page.insert_text((50, 130), "De oude opmerking blijft in de bron.", fontsize=12)
            document.save(source_path)
            document.close()

            metadata = build_stitched_exam(
                source_path, stitched_path, render_scale=1.25, start_page=0
            )
            page_info = metadata["pages"][0]
            selection = {
                "top": page_info["top"],
                "bottom": page_info["bottom"],
            }
            lines = main._selection_pdf_text_lines(
                source_path, stitched_path, metadata, selection
            )

            heading = next(item for item in lines if item["text"] == "Opmerking")
            old_text = next(item for item in lines if "oude opmerking" in item["text"])
            self.assertLess(heading["image_top"], old_text["image_top"])
            self.assertGreater(heading["image_bottom"], heading["image_top"])
            self.assertLess(old_text["image_bottom"], page_info["bottom"] - page_info["top"])

    def test_composition_refuses_invalid_crop_boundaries(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original_path = root / "original.png"
            supplement_path = root / "supplement.png"
            output_path = root / "effective.png"
            Image.new("RGB", (20, 20), "white").save(original_path)
            Image.new("RGB", (20, 20), "white").save(supplement_path)
            self.assertFalse(compose_replaced_comment_image(
                str(original_path), str(supplement_path),
                original_cut_y=20, replacement_start_y=5,
                replacement_end_y=10, output_path=str(output_path),
            ))
            self.assertFalse(output_path.exists())


    def test_real_vwo_2021_tv1_question_22_replacement_image_composes(self):
        # Dit is het werkelijk door de gebruiker verwerkte examen. De CI-job
        # haalt de actuele, onveranderde synchronisatiesnapshot op in
        # synced-data; lokaal mag deze integratietest ontbreken en wordt hij
        # dan expliciet overgeslagen.
        root = Path(__file__).resolve().parents[1]
        data = root / "synced-data"
        exam_id = "f0a2f11e42b6c02f96bc"
        exam_root = data / "exams" / exam_id
        cv_source = exam_root / "sources" / "VW-1018-a-21-1-c.pdf"
        supplement_source = exam_root / "sources" / "VW-1018-a-21-1-c-A.pdf"
        cv_stitched = exam_root / "derived" / "correctievoorschrift_stitched" / "exam-long.png"
        supplement_stitched = exam_root / "derived" / "aanvulling_correctievoorschrift_stitched" / "exam-long.png"
        cv_metadata_path = cv_stitched.with_name("exam-long.metadata.json")
        supplement_metadata_path = supplement_stitched.with_name("exam-long.metadata.json")
        learning_path = data / "learning" / "examenverwerker-leerdataset.json"
        required = (
            cv_source, supplement_source, cv_stitched, supplement_stitched,
            cv_metadata_path, supplement_metadata_path, learning_path,
        )
        if not all(path.is_file() for path in required):
            self.skipTest("De VWO 2021 TV1 synchronisatiefixtures zijn lokaal niet aanwezig.")

        exam = next(
            item for item in json.loads(learning_path.read_text(encoding="utf-8"))["exams"]
            if item.get("exam_key") == exam_id
        )
        cv_selection = next(
            item for item in exam["steps"]["cv_fragments"]["evidence"]["stitched_selections"]
            if item.get("type") == "vraag" and 22 in item.get("question_numbers", [])
        )
        supplement_selection = next(
            item for item in exam["steps"]["supplement_fragments"]["evidence"]["stitched_selections"]
            if item.get("type") == "vraag" and 22 in item.get("question_numbers", [])
        )
        decision = next(
            item for item in exam["steps"]["cv_aanvulling"]["evidence"]["fragments"]
            if 22 in item.get("question_numbers", [])
        )
        self.assertEqual(decision["action"], "vervangen")
        self.assertTrue(decision["reviewed"])

        cv_metadata = json.loads(cv_metadata_path.read_text(encoding="utf-8"))["metadata"]
        supplement_metadata = json.loads(
            supplement_metadata_path.read_text(encoding="utf-8")
        )["metadata"]
        cv_lines = main._selection_pdf_text_lines(
            cv_source, cv_stitched, cv_metadata, cv_selection
        )
        supplement_lines = main._selection_pdf_text_lines(
            supplement_source, supplement_stitched, supplement_metadata,
            supplement_selection,
        )
        self.assertTrue(cv_lines)
        self.assertTrue(supplement_lines)

        old_heading = last_comment_heading_line_index(
            [item["text"] for item in cv_lines]
        )
        new_span = replacement_comment_line_span(
            [item["text"] for item in supplement_lines]
        )
        self.assertIsNotNone(old_heading)
        self.assertIsNotNone(new_span)

        old_cut_y = int(cv_lines[old_heading]["image_top"]) - 4
        new_start_y = int(supplement_lines[new_span[0]]["image_top"]) - 4
        new_end_y = int(supplement_lines[new_span[1]]["image_bottom"]) + 6
        original_directory = exam_root / "derived" / "correctievoorschrift_fragments"
        supplement_directory = exam_root / "derived" / "aanvulling_correctievoorschrift_fragments"
        original_candidates = sorted(original_directory.glob("selected-question-22-*.png"))
        supplement_candidates = sorted(supplement_directory.glob("selected-question-01-*.png"))

        # De sync-bundel kan oudere afgeleide PNG's bewaren. Selecteer daarom
        # uitsluitend de afbeelding waarvan de afmetingen exact overeenkomen
        # met de huidige, goedgekeurde fragmentgrens.
        cv_page_offsets = main._selection_image_page_offsets(
            cv_stitched, cv_metadata, cv_selection
        )
        supplement_page_offsets = main._selection_image_page_offsets(
            supplement_stitched, supplement_metadata, supplement_selection
        )
        cv_size = (
            int(cv_metadata["width"]),
            int(round(sum(item["height"] for item in cv_page_offsets.values()))),
        )
        supplement_size = (
            int(supplement_metadata["width"]),
            int(round(sum(item["height"] for item in supplement_page_offsets.values()))),
        )

        def matching_image(candidates, expected_size):
            matches = []
            for candidate in candidates:
                with Image.open(candidate) as image:
                    if image.size == expected_size:
                        matches.append(candidate)
            return matches

        original_images = matching_image(original_candidates, cv_size)
        supplement_images = matching_image(supplement_candidates, supplement_size)
        self.assertEqual(len(original_images), 1)
        self.assertEqual(len(supplement_images), 1)
        with Image.open(supplement_images[0]) as image:
            self.assertGreater(new_end_y, image.height)
            self.assertLessEqual(new_end_y - image.height, 8)
            self.assertLessEqual(-new_start_y, 8)

        with tempfile.TemporaryDirectory() as temporary:
            output_path = Path(temporary) / "effective-cv-vwo-2021-tv1-q22.png"
            self.assertTrue(compose_replaced_comment_image(
                str(original_images[0]), str(supplement_images[0]),
                old_cut_y, new_start_y, new_end_y, str(output_path),
            ))
            self.assertTrue(output_path.is_file())
            with (
                Image.open(output_path) as image,
                Image.open(original_images[0]) as original_image,
                Image.open(supplement_images[0]) as supplement_image,
            ):
                self.assertGreater(image.height, old_cut_y)
                self.assertEqual(image.width, max(
                    original_image.width, supplement_image.width,
                ))


    def test_replacement_crop_clips_only_small_pixel_margin_at_selection_edges(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original_path = root / "original.png"
            supplement_path = root / "supplement.png"
            output_path = root / "effective.png"

            original = Image.new("RGB", (40, 100), "white")
            ImageDraw.Draw(original).rectangle((0, 0, 39, 39), fill="blue")
            ImageDraw.Draw(original).rectangle((0, 40, 39, 99), fill="red")
            original.save(original_path)
            original.close()

            supplement = Image.new("RGB", (40, 100), "white")
            ImageDraw.Draw(supplement).rectangle((0, 0, 39, 19), fill="yellow")
            ImageDraw.Draw(supplement).rectangle((0, 20, 39, 99), fill="green")
            supplement.save(supplement_path)
            supplement.close()

            # De bronselectie eindigt precies bij de laatste pixel van het
            # nieuwe opmerkingenblok. De +6 px veiligheidsmarge valt daardoor
            # buiten de uitgesneden afbeelding en moet op de afbeeldingsrand
            # worden begrensd, niet de hele samenvoeging laten mislukken.
            self.assertTrue(compose_replaced_comment_image(
                str(original_path), str(supplement_path),
                original_cut_y=40,
                replacement_start_y=-4,
                replacement_end_y=106,
                output_path=str(output_path),
                gap=4,
            ))

            with Image.open(output_path) as merged:
                self.assertEqual(merged.size, (40, 144))
                self.assertEqual(merged.getpixel((10, 10)), (0, 0, 255))
                self.assertEqual(merged.getpixel((10, 50)), (0, 128, 0))
                self.assertNotIn((255, 0, 0), merged.getdata())
                self.assertNotIn((255, 255, 0), merged.getdata())

    def test_replacement_crop_does_not_hide_large_coordinate_errors(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            original_path = root / "original.png"
            supplement_path = root / "supplement.png"
            output_path = root / "effective.png"
            Image.new("RGB", (20, 40), "blue").save(original_path)
            Image.new("RGB", (20, 40), "green").save(supplement_path)

            self.assertFalse(compose_replaced_comment_image(
                str(original_path), str(supplement_path),
                original_cut_y=20,
                replacement_start_y=0,
                replacement_end_y=50,
                output_path=str(output_path),
            ))
            self.assertFalse(output_path.exists())



if __name__ == "__main__":
    unittest.main()
