"""Tests for incremental, hash-guarded manual fragment learning backfills."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from examenverwerker import main as main_module


class FakeStore:
    def __init__(self, records=None):
        self.records = list(records or [])

    @staticmethod
    def sha256(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def list_fragment_feedback(self, stage=None):
        records = self.records
        if stage is not None:
            records = [record for record in records if record.get("stage") == stage]
        return [dict(record) for record in records]


class ManualFragmentBackfillTests(unittest.TestCase):
    def make_exam(self, root: Path):
        exam_id = "a1b2c3d4e5f6"
        exam_root = root / "exams" / exam_id
        source_dir = exam_root / "sources"
        stitched_dir = exam_root / "derived" / "opgaven_stitched"
        source_dir.mkdir(parents=True)
        stitched_dir.mkdir(parents=True)

        source_path = source_dir / "opgaven.pdf"
        source_path.write_bytes(b"test source pdf bytes")
        source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()

        stitched_path = stitched_dir / "exam-long.png"
        image = Image.new("RGB", (40, 50), "white")
        image.save(stitched_path)
        image.close()
        image_hash = hashlib.sha256(stitched_path.read_bytes()).hexdigest()

        metadata = {
            "metadata": {
                "width": 40,
                "height": 50,
                "pages": [{
                    "page_number": 1,
                    "top": 0,
                    "bottom": 50,
                    "source_width": 40,
                    "source_height": 50,
                    "crop_pixels": [0, 0, 40, 50],
                    "render_width": 40,
                    "stitched_width": 40,
                    "cv_cleaned": False,
                    "row_map": [],
                }],
            },
            "white_row_ranges": [[5, 5], [45, 45]],
        }
        metadata_path = stitched_dir / "exam-long.metadata.json"
        metadata_path.write_text(json.dumps(metadata), encoding="utf-8")

        selection = {
            "id": "manual-q1",
            "type": "vraag",
            "top": 5,
            "bottom": 45,
            "question_numbers": [1],
        }
        exam = {
            "id": exam_id,
            "title": "test-examen",
            "created_at": "2026-12-07T10:00:00Z",
            "metadata": {
                "subject": "biologie",
                "level": "havo",
                "year": 2026,
                "period": 1,
                "document_types": {"opgaven.pdf": "opgaven"},
            },
            "documents": [{
                "filename": "opgaven.pdf",
                "relative_path": f"exams/{exam_id}/sources/opgaven.pdf",
                "sha256": source_hash,
                "metadata": {"document_type": "opgaven"},
            }],
            "steps": {
                "opgaven_fragments": {
                    "status": "complete",
                    "evidence": {
                        "stitched_reviewed": True,
                        "stitched_image_sha256": image_hash,
                        "boundary_baseline_source": "captured_displayed_proposal",
                        "automatic_stitched_image_sha256": image_hash,
                        "boundary_baseline_image_sha256": image_hash,
                        "automatic_stitched_selections": [{
                            **selection,
                            "id": "automatic-q1",
                        }],
                        "stitched_selections": [selection],
                    },
                },
            },
        }
        return exam, image_hash

    def make_previous_audit(self, root: Path, exam, image_hash, records=None):
        document = exam["documents"][0]
        source_path = root / document["relative_path"]
        metadata_path = (
            root / "exams" / exam["id"] / "derived"
            / "opgaven_stitched" / "exam-long.metadata.json"
        )
        signature = main_module._visual_audit_input_signature(
            exam, document, "opgaven", image_hash,
            source_path, metadata_path, list(records or []),
        )
        return {
            "items": [{
                "exam_key": main_module._stable_exam_key(exam),
                "document_type": "opgaven",
                "analysis_input_signature": signature,
            }]
        }

    def test_unchanged_review_reuses_previous_analysis_without_visual_index(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exam, image_hash = self.make_exam(root)
            store = FakeStore()
            previous_audit = self.make_previous_audit(root, exam, image_hash)

            with (
                patch.object(main_module, "DATA", root),
                patch.object(main_module, "STORE", store),
                patch.object(
                    main_module,
                    "_record_paired_stitched_review_feedback",
                    side_effect=AssertionError("unchanged review should be skipped"),
                ) as record_review,
            ):
                result = main_module._backfill_manual_fragment_learning(
                    [exam], previous_audit=previous_audit
                )

            record_review.assert_not_called()
            self.assertEqual(result["exams_scanned"], 1)
            self.assertEqual(result["reviewed_documents_found"], 1)
            self.assertEqual(result["unchanged_documents_skipped"], 1)
            self.assertEqual(result["feedback_records_added"], 0)
            self.assertEqual(store.records, [])

    def test_changed_teacher_boundary_invalidates_previous_audit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exam, image_hash = self.make_exam(root)
            store = FakeStore()
            previous_audit = self.make_previous_audit(root, exam, image_hash)
            exam["steps"]["opgaven_fragments"]["evidence"]["stitched_selections"][0]["bottom"] = 44

            def save_paired_review(*args, **kwargs):
                return 1

            with (
                patch.object(main_module, "DATA", root),
                patch.object(main_module, "STORE", store),
                patch.object(
                    main_module,
                    "_record_paired_stitched_review_feedback",
                    side_effect=save_paired_review,
                ) as record_review,
            ):
                result = main_module._backfill_manual_fragment_learning(
                    [exam], previous_audit=previous_audit
                )

            record_review.assert_called_once()
            self.assertEqual(result["unchanged_documents_skipped"], 0)
            self.assertEqual(result["paired_documents"], 1)

    def test_new_feedback_invalidates_previous_audit(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exam, image_hash = self.make_exam(root)
            previous_audit = self.make_previous_audit(root, exam, image_hash)
            store = FakeStore([{
                "exam_id": exam["id"],
                "stage": "fragment_boundaries:opgaven_stitched_pixels",
                "source_hash": image_hash,
                "automatic": {"examples": [{"question_number": 1, "top": 5, "bottom": 45}]},
                "accepted": {"examples": [{"question_number": 1, "start_offset": 0, "end_offset": 0}]},
                "summary": {"teacher_reviewed": True},
                "feedback_id": 1,
            }])

            with (
                patch.object(main_module, "DATA", root),
                patch.object(main_module, "STORE", store),
                patch.object(
                    main_module,
                    "_record_paired_stitched_review_feedback",
                    return_value=1,
                ) as record_review,
            ):
                result = main_module._backfill_manual_fragment_learning(
                    [exam], previous_audit=previous_audit
                )

            record_review.assert_called_once()
            self.assertEqual(result["unchanged_documents_skipped"], 0)
            self.assertEqual(result["paired_documents"], 1)


if __name__ == "__main__":
    unittest.main()
