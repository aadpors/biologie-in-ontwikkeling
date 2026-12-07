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
        self.next_id = max(
            (int(record.get("feedback_id", 0)) for record in self.records),
            default=0,
        ) + 1

    @staticmethod
    def sha256(path: Path) -> str:
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def list_fragment_feedback(self, stage=None):
        records = self.records
        if stage is not None:
            records = [record for record in records if record.get("stage") == stage]
        return [dict(record) for record in records]

    def record_fragment_feedback(self, exam_id, stage, source_hash, automatic, accepted, summary):
        self.records.append({
            "exam_id": exam_id,
            "stage": stage,
            "source_hash": source_hash,
            "automatic": automatic,
            "accepted": accepted,
            "summary": summary,
            "feedback_id": self.next_id,
            "created_at": "2026-12-07 12:00:00",
        })
        self.next_id += 1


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
        stitched_dir.joinpath("exam-long.metadata.json").write_text(
            json.dumps(metadata), encoding="utf-8"
        )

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

    def test_unchanged_review_does_not_rebuild_visual_learning_index(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exam, image_hash = self.make_exam(root)
            store = FakeStore()

            def save_paired_review(
                exam_id, document_type, image_hash_arg, source_path,
                stitched_path, metadata, white_rows, baseline, selections,
                *, baseline_source, backfill_input_signature,
            ):
                store.record_fragment_feedback(
                    exam_id,
                    f"fragment_boundaries:{document_type}_stitched_pixels",
                    image_hash_arg,
                    {"examples": [{"question_number": 1}]},
                    {"examples": [{"question_number": 1, "start_offset": 0, "end_offset": 0}]},
                    {"backfill_input_signature": backfill_input_signature},
                )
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
                first = main_module._backfill_manual_fragment_learning([exam])
                self.assertEqual(first["paired_documents"], 1)
                self.assertEqual(first["unchanged_documents_skipped"], 0)
                self.assertEqual(first["feedback_records_added"], 1)
                record_review.assert_called_once()

                with patch.object(
                    main_module,
                    "_record_paired_stitched_review_feedback",
                    side_effect=AssertionError("unchanged review should be skipped"),
                ) as second_record:
                    second = main_module._backfill_manual_fragment_learning([exam])
                second_record.assert_not_called()

            self.assertEqual(second["exams_scanned"], 1)
            self.assertEqual(second["reviewed_documents_found"], 1)
            self.assertEqual(second["unchanged_documents_skipped"], 1)
            self.assertEqual(second["feedback_records_added"], 0)
            self.assertEqual(len(store.records), 1)
            self.assertTrue(store.records[0]["summary"]["backfill_input_signature"])

    def test_backfill_signature_change_causes_reprocessing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            exam, image_hash = self.make_exam(root)
            store = FakeStore()
            calls = []

            def save_paired_review(
                exam_id, document_type, image_hash_arg, source_path,
                stitched_path, metadata, white_rows, baseline, selections,
                *, baseline_source, backfill_input_signature,
            ):
                calls.append(backfill_input_signature)
                store.record_fragment_feedback(
                    exam_id,
                    f"fragment_boundaries:{document_type}_stitched_pixels",
                    image_hash_arg,
                    {"examples": [{"question_number": 1}]},
                    {"examples": [{"question_number": 1, "start_offset": 0, "end_offset": 0}]},
                    {"backfill_input_signature": backfill_input_signature},
                )
                return 1

            with (
                patch.object(main_module, "DATA", root),
                patch.object(main_module, "STORE", store),
                patch.object(
                    main_module,
                    "_record_paired_stitched_review_feedback",
                    side_effect=save_paired_review,
                ),
            ):
                first = main_module._backfill_manual_fragment_learning([exam])
                self.assertEqual(first["paired_documents"], 1)

                # A changed teacher-approved pixel boundary must invalidate the cache.
                exam["steps"]["opgaven_fragments"]["evidence"]["stitched_selections"][0]["bottom"] = 44
                second = main_module._backfill_manual_fragment_learning([exam])

            self.assertEqual(second["unchanged_documents_skipped"], 0)
            self.assertEqual(second["paired_documents"], 1)
            self.assertEqual(len(calls), 2)
            self.assertNotEqual(calls[0], calls[1])

    def test_backfill_marker_is_persisted_even_when_feedback_values_are_unchanged(self):
        previous = {
            "exam_id": "exam-1",
            "stage": "fragment_boundaries:opgaven_stitched_pixels",
            "source_hash": "image-hash",
            "automatic": {"examples": [{"question_number": 1}]},
            "accepted": {"examples": [{"question_number": 1, "start_offset": 0, "end_offset": 0}]},
            "summary": {},
            "feedback_id": 1,
            "created_at": "2026-12-07 10:00:00",
        }
        store = FakeStore([previous])
        automatic = previous["automatic"]
        accepted = previous["accepted"]

        with patch.object(main_module, "STORE", store):
            updated = main_module._record_learning_feedback_if_changed(
                "exam-1",
                "fragment_boundaries:opgaven_stitched_pixels",
                "image-hash",
                automatic,
                accepted,
                {"backfill_input_signature": "cache-signature-v1"},
            )
            self.assertTrue(updated)
            self.assertEqual(len(store.records), 2)

            repeated = main_module._record_learning_feedback_if_changed(
                "exam-1",
                "fragment_boundaries:opgaven_stitched_pixels",
                "image-hash",
                automatic,
                accepted,
                {"backfill_input_signature": "cache-signature-v1"},
            )
            self.assertFalse(repeated)
            self.assertEqual(len(store.records), 2)


if __name__ == "__main__":
    unittest.main()
