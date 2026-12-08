"""Tests for automatic/manual stitched boundary comparison."""
from __future__ import annotations

import copy
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fitz
from PIL import Image

from examenverwerker.visual_boundary_audit import (
    _historical_feedback_baseline,
    build_visual_boundary_audit,
)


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

            original_exam = copy.deepcopy(exam)
            report = build_visual_boundary_audit(
                [original_exam], root, root / "learning-analysis",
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

            # The next analysis should re-use the complete audit and overlay
            # without opening the source PDF or rebuilding the visual index.
            with patch(
                "examenverwerker.visual_boundary_audit.build_stitched_visual_index",
                side_effect=AssertionError("unchanged document should use the visual cache"),
            ) as visual_index:
                cached_report = build_visual_boundary_audit(
                    [copy.deepcopy(original_exam)], root, root / "learning-analysis",
                    "20261203T120000000000Z",
                    previous_audit=report,
                )
            visual_index.assert_not_called()
            self.assertEqual(cached_report["image_count"], 1)
            self.assertEqual(cached_report["reused_image_count"], 1)
            self.assertEqual(cached_report["recomputed_image_count"], 0)
            cached_item = cached_report["items"][0]
            self.assertEqual(
                cached_item["analysis_input_signature"],
                item["analysis_input_signature"],
            )
            self.assertNotEqual(cached_item["overlay_filename"], item["overlay_filename"])
            self.assertTrue((root / "learning-analysis" / cached_item["overlay_filename"]).is_file())

            # A changed teacher boundary invalidates the cache for this image.
            changed_exam = copy.deepcopy(original_exam)
            changed_exam["steps"]["opgaven_fragments"]["evidence"]["stitched_selections"][0]["top"] = 120
            changed_report = build_visual_boundary_audit(
                [changed_exam], root, root / "learning-analysis",
                "20261203T130000000000Z",
                previous_audit=cached_report,
            )
            self.assertEqual(changed_report["reused_image_count"], 0)
            self.assertEqual(changed_report["recomputed_image_count"], 1)


    def test_historical_export_baseline_requires_exact_image_hash_and_final_boundary_match(self):
        manual = [
            {
                "id": "manual-q1", "type": "vraag", "top": 110, "bottom": 260,
                "question_numbers": [1],
            },
            {
                "id": "manual-q2", "type": "vraag", "top": 450, "bottom": 610,
                "question_numbers": [2],
            },
        ]
        records = [{
            "exam_key": "stable-exam-key",
            "stage": "fragment_boundaries:opgaven_stitched_pixels",
            "source_sha256": "source-pdf-hash",
            "revision": 99,
            "reviewed_at": "2026-12-01 12:00:00",
            "record_key": "latest-review",
            "automatic": {"examples": [
                {"question_number": 1, "top": 100, "bottom": 270},
                {"question_number": 2, "top": 300, "bottom": 400},
            ]},
            "accepted": {"examples": [
                {"question_number": 1, "start_offset": 10, "end_offset": -10},
                {"question_number": 2, "start_offset": 99, "end_offset": 0},
            ]},
        }, {
            # De bron-PDF is gelijk, maar dat bewijst niet dat de pixelcoördinaten
            # bij dezelfde gestitchte afbeelding horen. Deze nieuwere PDF-match
            # mag de exacte afbeeldingsmatch hieronder dus niet overschrijven.
            "exam_key": "stable-exam-key",
            "stage": "fragment_boundaries:opgaven_stitched_pixels",
            "source_sha256": "stitched-image-hash",
            "revision": 3,
            "reviewed_at": "2026-12-01 12:00:00",
            "record_key": "exact-image-review",
            "automatic": {"examples": [
                {"question_number": 1, "top": 100, "bottom": 270},
                {"question_number": 2, "top": 300, "bottom": 400},
            ]},
            "accepted": {"examples": [
                {"question_number": 1, "start_offset": 10, "end_offset": -10},
                {"question_number": 2, "start_offset": 99, "end_offset": 0},
            ]},
        }]

        baseline = _historical_feedback_baseline(
            "stable-exam-key", "local-id", "opgaven", "stitched-image-hash",
            records, manual, source_document_hash="source-pdf-hash",
        )

        self.assertEqual(len(baseline), 1)
        self.assertEqual(baseline[0]["question_numbers"], [1])
        self.assertEqual((baseline[0]["top"], baseline[0]["bottom"]), (100, 270))

    def test_pdf_hash_fallback_requires_explicit_source_hash_and_exact_offsets(self):
        manual = [
            {"type": "vraag", "top": 110, "bottom": 260, "question_numbers": [1]},
            {"type": "vraag", "top": 450, "bottom": 610, "question_numbers": [2]},
        ]
        records = [{
            "exam_key": "stable-exam-key",
            "stage": "fragment_boundaries:opgaven_stitched_pixels",
            "source_sha256": "source-pdf-hash",
            "revision": 99,
            "automatic": {"examples": [
                {"question_number": 1, "top": 100, "bottom": 270},
                {"question_number": 2, "top": 300, "bottom": 400},
            ]},
            "accepted": {"examples": [
                {"question_number": 1, "start_offset": 10, "end_offset": -10},
                {"question_number": 2, "start_offset": 150, "end_offset": 0},
            ]},
        }]

        # Zonder expliciet geverifieerde bron-PDF-hash mag een PDF-hash nooit
        # als bewijs voor pixelcoördinaten op de huidige stitch dienen.
        unverified = _historical_feedback_baseline(
            "stable-exam-key", "local-id", "opgaven", "stitched-image-hash",
            records, manual,
        )
        self.assertEqual(unverified, [])

        # Met de door de aanroeper onafhankelijk gecontroleerde PDF-hash
        # blijft elk fragment afzonderlijk onderworpen aan exacte reconstructie.
        verified = _historical_feedback_baseline(
            "stable-exam-key", "local-id", "opgaven", "stitched-image-hash",
            records, manual, source_document_hash="source-pdf-hash",
        )
        self.assertEqual(len(verified), 1)
        self.assertEqual(verified[0]["question_numbers"], [1])
        self.assertEqual((verified[0]["top"], verified[0]["bottom"]), (100, 270))

        wrong_source = _historical_feedback_baseline(
            "stable-exam-key", "local-id", "opgaven", "stitched-image-hash",
            records, manual, source_document_hash="different-pdf-hash",
        )
        self.assertEqual(wrong_source, [])

    def test_changed_stitched_image_without_original_baseline_uses_manual_only(self):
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
            page.insert_text((65, 130), "Context en eerste vraagregel")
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
                    "width": 600, "height": 800,
                    "pages": [{
                        "page_number": 1, "top": 0, "bottom": 800,
                        "source_width": 480, "source_height": 640,
                        "crop_pixels": [0, 0, 600, 800],
                        "render_width": 600, "stitched_width": 600,
                        "cv_cleaned": False, "row_map": [],
                    }],
                },
                "white_row_ranges": [[90, 100], [260, 270]],
            }, ensure_ascii=False), encoding="utf-8")

            document = {
                "filename": "opgaven.pdf",
                "relative_path": f"exams/{exam_id}/sources/opgaven.pdf",
                "sha256": source_hash,
                "metadata": {"document_type": "opgaven"},
            }
            exam = {
                "id": exam_id, "title": "testexamen",
                "created_at": "2026-12-03T10:00:00Z",
                "documents": [document],
                "metadata": {
                    "level": "vwo", "year": 2026, "period": 1,
                    "document_types": {"opgaven.pdf": "opgaven"},
                },
                "steps": {
                    "opgaven_starts": {
                        "evidence": {"candidates": [{
                            "question_number": 1, "accepted": True, "removed": False,
                            "page_number": 1, "y": 120,
                        }]},
                    },
                    "opgaven_fragments": {
                        "status": "complete",
                        "evidence": {
                            "stitched_selections": [{
                                "id": "manual-q1", "type": "vraag",
                                "top": 110, "bottom": 260,
                                "question_numbers": [1],
                            }],
                            "stitched_reviewed": True,
                            "stitched_image_sha256": "hash-of-the-previous-stitched-image",
                        },
                    },
                },
            }

            report = build_visual_boundary_audit(
                [exam], root, root / "learning-analysis",
                "20261203T120000000000Z",
            )

            item = report["items"][0]
            self.assertFalse(item["coordinate_match"])
            self.assertEqual(item["boundary_baseline_source"], "missing")
            self.assertEqual(item["automatic_fragment_count"], 0)
            self.assertEqual(item["comparison"]["matched_fragment_count"], 0)
            self.assertEqual(len(item["boundaries"]), 2)
            self.assertEqual(item["automatic_boundaries"], [])
            self.assertEqual(report["reconstructed_baseline_count"], 0)
            self.assertTrue(item["overlay_filename"])


if __name__ == "__main__":
    unittest.main()
