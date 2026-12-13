"""Regressietests voor lege of onvolledige RapidOCR-resultaten.

RapidOCR geeft bij een afbeelding zonder tekst soms een resultaatobject terug
waarvan `boxes` en `txts` allebei None zijn. Deze situatie moet als een lege
herkenningsuitkomst worden behandeld en mag geen HTTP 500 veroorzaken.
"""
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from examenverwerker.question_analysis import _ocr_image_text


class FakeOCREngine:
    """Kleine OCR-testdubbel die vooraf ingestelde resultaten teruggeeft."""

    def __init__(self, responses):
        self.responses = iter(responses)

    def __call__(self, image_path):
        return next(self.responses)


class EmptyOCRResultTests(unittest.TestCase):
    def _create_image_placeholders(self, directory: Path, count: int = 1):
        """Maak lege bestanden; de test-OCR-engine leest de afbeeldingsbytes niet."""
        paths = []
        for index in range(count):
            image_path = directory / f"fragment-{index}.png"
            image_path.write_bytes(b"test-placeholder")
            paths.append(image_path)
        return paths

    def test_none_response_is_treated_as_no_detected_text(self):
        with self.subTest("response is None"):
            import tempfile
            with tempfile.TemporaryDirectory() as temporary_directory:
                image_paths = self._create_image_placeholders(Path(temporary_directory))
                engine = FakeOCREngine([None])
                with patch(
                    "examenverwerker.question_analysis._get_ocr_engine",
                    return_value=engine,
                ):
                    self.assertEqual(_ocr_image_text(image_paths), "")

    def test_result_object_with_none_boxes_and_texts_is_safe(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_paths = self._create_image_placeholders(Path(temporary_directory))
            empty_result = SimpleNamespace(boxes=None, txts=None)
            engine = FakeOCREngine([empty_result])
            with patch(
                "examenverwerker.question_analysis._get_ocr_engine",
                return_value=engine,
            ):
                self.assertEqual(_ocr_image_text(image_paths), "")

    def test_empty_result_does_not_prevent_later_image_from_being_read(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_paths = self._create_image_placeholders(
                Path(temporary_directory), count=2
            )
            empty_result = SimpleNamespace(boxes=None, txts=None)
            valid_result = SimpleNamespace(
                boxes=[[[0, 0], [20, 0], [20, 10], [0, 10]]],
                txts=["B"],
            )
            engine = FakeOCREngine([empty_result, valid_result])
            with patch(
                "examenverwerker.question_analysis._get_ocr_engine",
                return_value=engine,
            ):
                self.assertEqual(_ocr_image_text(image_paths), "B")

    def test_legacy_tuple_with_no_detections_is_safe(self):
        import tempfile
        with tempfile.TemporaryDirectory() as temporary_directory:
            image_paths = self._create_image_placeholders(Path(temporary_directory))
            engine = FakeOCREngine([(None, 0.01)])
            with patch(
                "examenverwerker.question_analysis._get_ocr_engine",
                return_value=engine,
            ):
                self.assertEqual(_ocr_image_text(image_paths), "")


if __name__ == "__main__":
    unittest.main()
