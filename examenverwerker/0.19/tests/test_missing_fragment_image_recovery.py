"""Gerichte regressietest voor ontbrekende stap-4-fragmentafbeeldingen."""
import tempfile
import unittest
from pathlib import Path

from PIL import Image
from unittest.mock import patch

from examenverwerker import main as app_main


class MissingFragmentImageRecoveryTests(unittest.TestCase):
    def test_missing_selected_question_image_is_rebuilt_from_saved_fragments(self):
        exam_id = "04315bb45dd3ca224cf1"
        document_type = "opgaven"
        filename = "selected-question-01-eef7c8f09c3f.png"

        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            image_path = (
                data_root / "exams" / exam_id / "derived"
                / f"{document_type}_fragments" / filename
            )

            def rebuild_fragments(requested_exam_id, requested_document_type):
                # De echte generator gebruikt de bestaande PDF en opgeslagen
                # goedgekeurde selecties. Deze test doublet alleen de uitvoer.
                self.assertEqual(requested_exam_id, exam_id)
                self.assertEqual(requested_document_type, document_type)
                image_path.parent.mkdir(parents=True, exist_ok=True)
                image_path.write_bytes(b"rebuilt-png")

            with (
                patch.object(app_main, "DATA", data_root),
                patch.object(app_main.STORE, "get_exam", return_value={"id": exam_id}),
                patch.object(app_main, "_load_document_fragments", side_effect=rebuild_fragments) as rebuild,
            ):
                response = app_main.question_fragment_image(
                    exam_id, document_type, filename
                )

            self.assertEqual(rebuild.call_count, 1)
            self.assertEqual(Path(response.path), image_path)
            self.assertEqual(image_path.read_bytes(), b"rebuilt-png")

    def test_existing_selected_question_image_is_served_without_rebuilding(self):
        exam_id = "04315bb45dd3ca224cf1"
        document_type = "opgaven"
        filename = "selected-question-01-eef7c8f09c3f.png"

        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            image_path = (
                data_root / "exams" / exam_id / "derived"
                / f"{document_type}_fragments" / filename
            )
            image_path.parent.mkdir(parents=True)
            image_path.write_bytes(b"existing-png")

            with (
                patch.object(app_main, "DATA", data_root),
                patch.object(app_main.STORE, "get_exam", return_value={"id": exam_id}),
                patch.object(app_main, "_load_document_fragments") as rebuild,
            ):
                response = app_main.question_fragment_image(
                    exam_id, document_type, filename
                )

            rebuild.assert_not_called()
            self.assertEqual(Path(response.path), image_path)
            self.assertEqual(image_path.read_bytes(), b"existing-png")


    def test_missing_selected_context_image_is_rebuilt_from_saved_selection(self):
        exam_id = "04315bb45dd3ca224cf1"
        filename = "selected-context-01.png"

        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            exam_root = data_root / "exams" / exam_id
            source_path = exam_root / "sources" / "opgaven.pdf"
            source_path.parent.mkdir(parents=True)
            source_path.write_bytes(b"unchanged-source-pdf")

            stitched_path = exam_root / "derived" / "opgaven_stitched" / "exam-long.png"
            stitched_path.parent.mkdir(parents=True)
            Image.new("RGB", (40, 60), "white").save(stitched_path)

            document = {
                "relative_path": source_path.relative_to(data_root).as_posix(),
                "sha256": app_main.STORE.sha256(source_path),
            }
            exam = {
                "id": exam_id,
                "steps": {
                    "opgaven_fragments": {
                        "evidence": {
                            "stitched_selections": [{
                                "type": "context",
                                "top": 10,
                                "bottom": 35,
                                "question_numbers": [1, 2],
                            }],
                            "stitched_image_sha256": "verified-fingerprint",
                        }
                    }
                },
            }

            with (
                patch.object(app_main, "DATA", data_root),
                patch.object(app_main.STORE, "get_exam", return_value=exam),
                patch.object(app_main, "_document_for_type", return_value=document),
                patch.object(
                    app_main, "_load_or_build_stitched_exam",
                    return_value={"pages": [{"page_number": 1, "top": 0, "bottom": 60}]},
                ) as rebuild_stitch,
                patch.object(app_main, "_stitched_selection_matches_image", return_value=True),
            ):
                response = app_main.context_image(exam_id, filename)

            image_path = exam_root / "derived" / "contexts" / filename
            self.assertEqual(Path(response.path), image_path)
            self.assertTrue(image_path.is_file())
            with Image.open(image_path) as recovered:
                self.assertEqual(recovered.size, (40, 25))
            rebuild_stitch.assert_called_once()

    def test_existing_selected_context_image_is_served_without_rebuilding(self):
        exam_id = "04315bb45dd3ca224cf1"
        filename = "selected-context-01.png"

        with tempfile.TemporaryDirectory() as temporary:
            data_root = Path(temporary)
            image_path = (
                data_root / "exams" / exam_id / "derived"
                / "contexts" / filename
            )
            image_path.parent.mkdir(parents=True)
            image_path.write_bytes(b"existing-png")

            with (
                patch.object(app_main, "DATA", data_root),
                patch.object(app_main.STORE, "get_exam", return_value={"id": exam_id}),
                patch.object(app_main, "_rebuild_selected_context_image") as rebuild,
            ):
                response = app_main.context_image(exam_id, filename)

            rebuild.assert_not_called()
            self.assertEqual(Path(response.path), image_path)
            self.assertEqual(image_path.read_bytes(), b"existing-png")


if __name__ == "__main__":
    unittest.main()
