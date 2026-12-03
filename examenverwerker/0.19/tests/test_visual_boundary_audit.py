"""Tests for automatic/manual stitched boundary comparison."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import fitz
from PIL import Image

from examenverwerker.visual_boundary_audit import build_visual_boundary_audit


class VisualBoundaryAuditTests(unittest.TestCase):
    def test_audit_compares_captured_baseline_with_last_manual_selection(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exam_id = "a1b2c3d4e5f6"
            exam_root = root / "exams" / exam_id
            source_dir = exam_root / "sources"
            stitched_dir = exam_root / "derived" / "opgaven_stitched"
            source_dir.mkdir(parents=True)
            stitched_dir.mkdir(parents=True)

            pdf = fitz.open()
            page = pdf.new_page(width=480, height=640)
            page.insert_text((55, 55), "DOMEIN B - TITEL", fontsize=18, fontname="hebo")
            page.draw_rect(fitz.Rect(45, 100, 430, 180), width=1.2)
            page.insert_text((65, 130), "Context en eerste vraagregel")
            page.insert_text((65, 755), "Biologie vwo 2026 1/1", fontsize=8)
            source_path = source_dir / "opgaven.pdf"
            pdf.save(source_path)
            pdf.close()
            source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()

            image_path = stitched_dir / "exam-long.png"
            image = Image.new("RGB", (600, 800), "white")
            image.save(image_path)
            image.close()
            image_hash = hashlib.sha256(image_path.read_bytes()).hexdigest()

            metadata_path = stitched_dir / "exam-long.metadata.json"
            metadata_path.write_text(json.dumps({
                "metadata": {
                    "width": 600,
                    "height": 800,
                    "pages": [{
                        "page_number": 1,
                        "top": 0,
                        "bottom": 800,
                        "source_width": 480,
                        "source_height": 640,
                        "crop_pixels": [0, 0, 600, 800],
                        "render_width": 600,
                        "stitched_width": 600,
                        "cv_cleaned": False,
                        "row_map": [],
                    }],
                },
                "white_row_ranges": [[90, 100], [110, 110], [260, 270], [280, 280]],
            }, ensure_ascii=False), encoding="utf-8")

            document = {
                "filename": "opgaven.pdf",
                "relative_path": f"exams/{exam_id}/sources/opgaven.pdf",
                "sha256": source_hash,
                "metadata": {"document_type": "opgaven"},
            }
            exam = {
                "id": exam_id,
                "title": "testexamen",
                "created_at": "2026-12-03T10:00:00Z",
                "documents": [document],
                "metadata": {
                    "level": "vwo",
                    "year": 2026,
                    "period": 1,
                    "document_types": {"opgaven.pdf": "opgaven"},
                },
                "steps": {
                    "opgaven_fragments": {
                        "status": "complete",
                        "evidence": {
                            "stitched_selections": [{
                                "id": "manual-q1", "type": "vraag",
                                "top": 110, "bottom": 260,
                                "question_numbers": [1],
                            }],
                            "stitched_reviewed": True,
                            "stitched_image_sha256": image_hash,
                            "automatic_stitched_image_sha256": image_hash,
                            "boundary_baseline_image_sha256": image_hash,
                            "boundary_baseline_source": "captured_displayed_proposal",
                            "automatic_stitched_selections": [{
                                "id": "auto-q1", "type": "vraag",
                                "top": 100, "bottom": 270,
                                "question_numbers": [1],
                            }],
                        },
                    },
                },
            }

            report = build_visual_boundary_audit(
                [exam], root, root / "learning-analysis",
                "20261203T110000000000Z",
            )

            self.assertEqual(report["image_count"], 1)
            self.assertEqual(report["captured_baseline_count"], 1)
            self.assertEqual(report["compared_image_count"], 1)
            item = report["items"][0]
            self.assertEqual(item["boundary_baseline_source"], "captured_displayed_proposal")
            self.assertEqual(item["comparison"]["matched_fragment_count"], 1)
            comparison = item["comparison"]["details"][0]
            self.assertEqual(comparison["top_delta_pixels"], 10)
            self.assertEqual(comparison["bottom_delta_pixels"], -10)
            self.assertEqual(len(item["automatic_boundaries"]), 2)
            self.assertEqual(len(item["boundaries"]), 2)
            self.assertTrue(item["overlay_filename"])
            overlay = root / "learning-analysis" / item["overlay_filename"]
            self.assertTrue(overlay.is_file())


if __name__ == "__main__":
    unittest.main()
