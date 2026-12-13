"""Tests for content-free visual analysis of stitched fragment boundaries."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import fitz
from PIL import Image

from examenverwerker.stitched_visual_features import (
    build_stitched_visual_index,
    boundary_visual_features,
    close_visual_index,
    stitched_selection_visual_features,
)


class StitchedVisualFeatureTests(unittest.TestCase):
    def make_source(self, folder: Path):
        pdf = fitz.open()
        pages = []
        for number in (1, 2):
            page = pdf.new_page(width=600, height=800)
            page.insert_text((60, 60), "DOMEIN B - VERWERKING", fontsize=18, fontname="hebo")
            page.draw_rect(fitz.Rect(55, 120, 545, 210), width=1.2)
            page.insert_text((75, 145), "Vraagonderdeel in kader", fontsize=11)
            page.insert_text((60, 760), f"Biologie vwo 2026 {number}/2", fontsize=8)
            pages.append(page)
        pdf_path = folder / "source.pdf"
        pdf.save(pdf_path)
        pdf.close()
        source = fitz.open(pdf_path)
        stitched = Image.new("RGB", (750, 2000), "white")
        page_metadata = []
        for index, page in enumerate(source):
            pix = page.get_pixmap(matrix=fitz.Matrix(1.25, 1.25), alpha=False)
            image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
            stitched.paste(image, (0, index * 1000))
            page_metadata.append({
                "page_number": index + 1,
                "top": index * 1000,
                "bottom": index * 1000 + image.height,
                "source_width": 600,
                "source_height": 800,
                "crop_pixels": [0, 0, pix.width, pix.height],
                "render_width": pix.width,
                "stitched_width": pix.width,
                "cv_cleaned": False,
                "row_map": [],
            })
            image.close()
        image_path = folder / "stitched.png"
        stitched.save(image_path)
        stitched.close()
        source.close()
        return pdf_path, image_path, page_metadata

    def test_detects_title_frame_and_repeated_footer_without_exporting_text(self):
        with tempfile.TemporaryDirectory() as temp:
            pdf_path, image_path, pages = self.make_source(Path(temp))
            index = build_stitched_visual_index(
                pdf_path, image_path, pages,
                [[148, 151], [948, 951]],
                render_scale=1.25,
            )
            try:
                title = boundary_visual_features(index, 75, "top")
                frame = boundary_visual_features(index, 150, "top")
                footer = boundary_visual_features(index, 950, "bottom")
                self.assertIn(title["heading_style"], {"large", "large_bold", "bold"})
                self.assertEqual(frame["frame_edge"], "yes")
                self.assertEqual(frame["white_band"], "normal")
                self.assertEqual(frame["frame_position"], "inset")
                self.assertEqual(frame["frame_span"], "wide")
                self.assertEqual(frame["page_frame_pattern"], "upper")
                self.assertEqual(frame["page_heading_pattern"], "upper")
                self.assertIn(frame["page_text_density"], {"sparse", "medium", "dense"})
                self.assertIn(frame["page_whitespace_rhythm"], {"compact", "regular", "spacious", "unknown"})
                self.assertIn(frame["heading_distance"], {"near", "mid", "far"})
                self.assertIn(frame["inner_ink_density_wide"], {"low", "medium", "high"})
                self.assertEqual(footer["page_furniture_region"], "footer")
                self.assertEqual(footer["repeated_furniture"], "footer")
                rendered = str({
                    "title": title, "frame": frame, "footer": footer,
                    "index_pages": [
                        {k: v for k, v in page.items() if k != "text_lines"}
                        for page in index["pages"]
                    ],
                })
                self.assertNotIn("DOMEIN B", rendered)
                self.assertNotIn("Vraagonderdeel", rendered)
                self.assertNotIn("Biologie vwo", rendered)
            finally:
                close_visual_index(index)

    def test_boundary_at_page_join_uses_next_page_for_top_and_previous_for_bottom(self):
        image = Image.new("RGB", (200, 200), "white")
        visual_index = {
            "_image": image,
            "white_row_ranges": [[98, 102]],
            "pages": [
                {
                    "page_number": 1, "top": 0, "bottom": 100,
                    "source_width": 600, "source_height": 800,
                    "text_lines": [], "horizontal_rules": [], "frame_edges": [],
                },
                {
                    "page_number": 2, "top": 100, "bottom": 200,
                    "source_width": 1200, "source_height": 800,
                    "text_lines": [], "horizontal_rules": [], "frame_edges": [],
                },
            ],
        }
        try:
            top = boundary_visual_features(visual_index, 100, "top")
            bottom = boundary_visual_features(visual_index, 100, "bottom")
            self.assertEqual(top["page_shape"], "landscape")
            self.assertEqual(bottom["page_shape"], "portrait")
        finally:
            close_visual_index(visual_index)

    def test_heading_side_is_relative_to_the_boundary_for_both_edges(self):
        with tempfile.TemporaryDirectory() as temp:
            pdf_path, image_path, pages = self.make_source(Path(temp))
            index = build_stitched_visual_index(
                pdf_path, image_path, pages, [],
                render_scale=1.25,
            )
            try:
                # The heading sits below y=45 and above y=75 in the rendered
                # stitched page. The answer must describe its physical side,
                # not invert it merely because the boundary is a lower edge.
                top_with_heading_below = boundary_visual_features(index, 45, "top")
                bottom_with_heading_below = boundary_visual_features(index, 45, "bottom")
                top_with_heading_above = boundary_visual_features(index, 75, "top")
                bottom_with_heading_above = boundary_visual_features(index, 75, "bottom")

                self.assertEqual(top_with_heading_below["heading_side"], "below")
                self.assertEqual(bottom_with_heading_below["heading_side"], "below")
                self.assertEqual(top_with_heading_above["heading_side"], "above")
                self.assertEqual(bottom_with_heading_above["heading_side"], "above")
            finally:
                close_visual_index(index)

    def test_selection_features_keep_top_and_bottom_distinct(self):
        with tempfile.TemporaryDirectory() as temp:
            pdf_path, image_path, pages = self.make_source(Path(temp))
            index = build_stitched_visual_index(
                pdf_path, image_path, pages, [[148, 151], [948, 951]],
                render_scale=1.25,
            )
            try:
                features = stitched_selection_visual_features(
                    index, {"top": 150, "bottom": 950}
                )
                self.assertEqual(features["top"]["frame_edge"], "yes")
                self.assertEqual(features["bottom"]["page_furniture_region"], "footer")
                self.assertNotEqual(
                    features["top"]["page_furniture_region"],
                    features["bottom"]["page_furniture_region"],
                )
            finally:
                close_visual_index(index)


if __name__ == "__main__":
    unittest.main()
