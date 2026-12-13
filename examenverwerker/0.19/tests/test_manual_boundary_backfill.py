"""Tests for importing completed manual fragment reviews into boundary learning."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from examenverwerker import main


class FakeStore:
    def list_fragment_feedback(self):
        return []

    @staticmethod
    def sha256(path):
        digest = hashlib.sha256()
        with Path(path).open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
        return digest.hexdigest()


class ManualBoundaryBackfillTests(unittest.TestCase):
    def _fixture(self, root, *, captured_baseline=False, stale=False):
        source = root / "sources" / "exam-o.pdf"
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(b"synthetic source file for mocked backfill test")

        stitched = root / "exams" / "exam-1" / "derived" / "opgaven_stitched"
        stitched.mkdir(parents=True)
        image_path = stitched / "exam-long.png"
        Image.new("RGB", (20, 20), "white").save(image_path, format="PNG")
        image_hash = FakeStore.sha256(image_path)
        source_hash = FakeStore.sha256(source)

        metadata = {
            "metadata": {
                "width": 20,
                "height": 20,
                "pages": [{
                    "page_number": 1,
                    "top": 0,
                    "bottom": 20,
                    "source_width": 20,
                    "source_height": 20,
                }],
            },
            "white_row_ranges": [[1, 2], [8, 9], [10, 11], [16, 17]],
        }
        (stitched / "exam-long.metadata.json").write_text(
            json.dumps(metadata), encoding="utf-8"
        )
        selections = [
            {
                "id": "q1", "type": "vraag", "top": 2, "bottom": 8,
                "question_numbers": [1], "page_number": 1,
            },
            {
                "id": "context1", "type": "context", "top": 10, "bottom": 16,
                "question_numbers": [1], "page_number": 1,
            },
        ]
        evidence = {
            "stitched_reviewed": True,
            "stitched_selections": selections,
            "stitched_image_sha256": "stale-image-hash" if stale else image_hash,
        }
        if captured_baseline:
            evidence.update({
                "boundary_baseline_source": "captured_displayed_proposal",
                "automatic_stitched_image_sha256": image_hash,
                "boundary_baseline_image_sha256": image_hash,
                "automatic_stitched_selections": selections,
            })
        exam = {
            "id": "exam-1",
            "metadata": {"document_types": {"exam-o.pdf": "opgaven"}},
            "documents": [{
                "filename": "exam-o.pdf",
                "relative_path": "sources/exam-o.pdf",
                "sha256": source_hash,
            }],
            "steps": {
                "opgaven_fragments": {
                    "status": "complete",
                    "evidence": evidence,
                },
            },
        }
        return exam, image_hash

    def test_baseline_must_cover_all_questions_but_not_manual_context_additions(self):
        selections = [
            {"type": "vraag", "question_numbers": [1]},
            {"type": "vraag", "question_numbers": [2]},
            {"type": "context", "question_numbers": [1, 2]},
        ]
        full = [
            {"type": "vraag", "question_numbers": [1]},
            {"type": "vraag", "question_numbers": [2]},
            {"type": "context", "question_numbers": [1, 2]},
        ]
        partial = [
            {"type": "vraag", "question_numbers": [1]},
            {"type": "context", "question_numbers": [1]},
        ]
        wrong_context_group = [
            {"type": "vraag", "question_numbers": [1]},
            {"type": "vraag", "question_numbers": [2]},
            {"type": "context", "question_numbers": [1]},
        ]
        self.assertTrue(main._boundary_baseline_covers_review(full, selections))
        self.assertFalse(main._boundary_baseline_covers_review(partial, selections))
        # Een docent kan contextgroepen handmatig toevoegen of samenvoegen.
        # Dat mag de volledig beschikbare automatische vraaggrenzen niet blokkeren.
        self.assertTrue(main._boundary_baseline_covers_review(wrong_context_group, selections))

    def test_review_without_valid_baseline_is_registered_as_manual_reference(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            exam, _image_hash = self._fixture(root)
            with (
                patch.object(main, "DATA", root),
                patch.object(main, "STORE", FakeStore()),
                patch.object(main, "_record_manual_only_stitched_feedback", return_value="key") as save_manual,
            ):
                result = main._backfill_manual_fragment_learning([exam])

            self.assertEqual(result["reviewed_documents_found"], 1)
            self.assertEqual(result["manual_reference_documents"], 1)
            self.assertEqual(result["paired_documents"], 0)
            save_manual.assert_called_once()
            self.assertEqual(save_manual.call_args.kwargs["selection_types"], {"vraag", "context"})

    def test_current_matching_baseline_is_registered_as_a_paired_review(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            exam, _image_hash = self._fixture(root, captured_baseline=True)
            with (
                patch.object(main, "DATA", root),
                patch.object(main, "STORE", FakeStore()),
                patch.object(main, "_record_paired_stitched_review_feedback", return_value=2) as save_paired,
                patch.object(main, "_record_manual_only_stitched_feedback") as save_manual,
            ):
                result = main._backfill_manual_fragment_learning([exam])

            self.assertEqual(result["paired_documents"], 1)
            self.assertEqual(result["manual_reference_documents"], 0)
            save_paired.assert_called_once()
            self.assertEqual(
                save_paired.call_args.kwargs["baseline_source"],
                "captured_displayed_proposal",
            )
            save_manual.assert_not_called()

    def test_verified_legacy_pdf_feedback_can_be_used_for_paired_backfill(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            exam, _image_hash = self._fixture(root)
            source_hash = exam["documents"][0]["sha256"]
            historical_baseline = [{
                "id": "historical-q1", "type": "vraag", "top": 1, "bottom": 9,
                "question_numbers": [1],
            }]
            with (
                patch.object(main, "DATA", root),
                patch.object(main, "STORE", FakeStore()),
                patch.object(main, "_historical_feedback_baseline", return_value=historical_baseline) as restore,
                patch.object(main, "_record_paired_stitched_review_feedback", return_value=1) as save_paired,
                patch.object(main, "_record_manual_only_stitched_feedback") as save_manual,
            ):
                result = main._backfill_manual_fragment_learning([exam])

            self.assertEqual(result["paired_documents"], 1)
            self.assertEqual(result["manual_reference_documents"], 0)
            restore.assert_called_once()
            self.assertEqual(restore.call_args.kwargs["source_document_hash"], source_hash)
            save_paired.assert_called_once()
            save_manual.assert_not_called()

    def test_paired_context_feedback_keeps_unmatched_manual_context_references(self):
        baseline = [{
            "id": "q1", "type": "vraag", "top": 100, "bottom": 200,
            "question_numbers": [1],
        }]
        selections = [
            {"id": "q1", "type": "vraag", "top": 105, "bottom": 195, "question_numbers": [1]},
            {"id": "context-a", "type": "context", "top": 210, "bottom": 300, "question_numbers": [1, 2]},
            {"id": "context-b", "type": "context", "top": 320, "bottom": 400, "question_numbers": [3, 4]},
        ]
        question_feedback = {
            "automatic": {"examples": [{"question_number": 1, "top": 100, "bottom": 200}]},
            "accepted": {"examples": [{"question_number": 1, "start_offset": 5, "end_offset": -5}]},
            "summary": {},
        }
        manual_context_feedback = {
            "automatic": {"baseline_available": False},
            "accepted": {"examples": [
                {"question_numbers": [1, 2], "accepted_start_layout_features": {"page_shape": "portrait"}},
                {"question_numbers": [3, 4], "accepted_end_layout_features": {"page_shape": "portrait"}},
            ]},
            "summary": {"manual_only": True},
        }
        with (
            patch.object(main, "build_stitched_visual_index", return_value="visual-index"),
            patch.object(main, "close_visual_index") as close_index,
            patch.object(main, "build_stitched_boundary_feedback", return_value=question_feedback),
            patch.object(main, "build_manual_boundary_reference_feedback", return_value=manual_context_feedback) as manual_refs,
            patch.object(main, "_record_learning_feedback_if_changed", side_effect=[True, True]) as save_feedback,
        ):
            added = main._record_paired_stitched_review_feedback(
                "exam-1", "opgaven", "image-hash",
                Path("source.pdf"), Path("exam-long.png"),
                {"pages": []}, [], baseline, selections,
                baseline_source="historical_review_feedback_verified",
            )

        self.assertEqual(added, 2)
        close_index.assert_called_once_with("visual-index")
        manual_refs.assert_called_once()
        self.assertEqual(len(manual_refs.call_args.args[0]), 2)
        context_call = next(
            call for call in save_feedback.call_args_list
            if call.args[1] == "fragment_boundaries:opgaven_stitched_context_pixels"
        )
        self.assertEqual(context_call.args[4]["examples"], manual_context_feedback["accepted"]["examples"])
        self.assertEqual(context_call.args[5]["manual_reference_count"], 2)
        self.assertEqual(context_call.args[5]["paired_boundary_count"], 0)

    def test_stale_saved_pixel_coordinates_are_never_backfilled(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            exam, _image_hash = self._fixture(root, stale=True)
            with (
                patch.object(main, "DATA", root),
                patch.object(main, "STORE", FakeStore()),
                patch.object(main, "_record_paired_stitched_review_feedback") as save_paired,
                patch.object(main, "_record_manual_only_stitched_feedback") as save_manual,
            ):
                result = main._backfill_manual_fragment_learning([exam])

            self.assertEqual(result["stale_coordinate_documents_skipped"], 1)
            self.assertEqual(result["reviewed_documents_found"], 0)
            save_paired.assert_not_called()
            save_manual.assert_not_called()


if __name__ == "__main__":
    unittest.main()
