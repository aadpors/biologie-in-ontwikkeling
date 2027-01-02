import importlib.util
import tempfile
import unittest
from pathlib import Path

import fitz

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "build-exam-search-text.py"
SPEC = importlib.util.spec_from_file_location("build_exam_search_text", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


class FullTextSearchExtractionTests(unittest.TestCase):
    def make_pdf(self, directory: Path) -> Path:
        path = directory / "selection-test.pdf"
        document = fitz.open()
        first = document.new_page(width=200, height=200)
        first.insert_text((20, 45), "CONTEXTTEST ecologie")
        first.insert_text((20, 145), "QUESTIONTEST glucose")
        second = document.new_page(width=200, height=200)
        second.insert_text((20, 45), "NEXT_PAGE enzymen")
        document.save(path)
        document.close()
        return path

    def page_map(self, page_number: int, top: int) -> dict:
        return {
            "page_number": page_number,
            "source_width": 200,
            "source_height": 200,
            "render_width": 200,
            "stitched_width": 200,
            "crop_pixels": [0, 0, 200, 200],
            "top": top,
            "bottom": top + 200,
            "cv_cleaned": False,
            "row_map": [],
        }

    def test_extracts_only_the_approved_vertical_selection(self):
        with tempfile.TemporaryDirectory() as temporary:
            pdf_path = self.make_pdf(Path(temporary))
            with fitz.open(pdf_path) as document:
                text = MODULE.extract_selection_text(
                    document, [self.page_map(1, 0)], 90, 180
                )
            self.assertIn("QUESTIONTEST", text)
            self.assertNotIn("CONTEXTTEST", text)

    def test_selection_can_span_two_stitched_source_pages(self):
        with tempfile.TemporaryDirectory() as temporary:
            pdf_path = self.make_pdf(Path(temporary))
            with fitz.open(pdf_path) as document:
                text = MODULE.extract_selection_text(
                    document,
                    [self.page_map(1, 0), self.page_map(2, 200)],
                    130,
                    250,
                )
            self.assertIn("QUESTIONTEST", text)
            self.assertIn("NEXT_PAGE", text)
            self.assertNotIn("CONTEXTTEST", text)

    def test_extracts_approved_original_cv_and_amendment_fragments_by_question(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            exam_key = "exam-search-test"
            exam_root = root / "exams" / exam_key
            source_dir = exam_root / "sources"
            metadata_dir = exam_root / "derived" / "correctievoorschrift_stitched"
            source_dir.mkdir(parents=True)
            metadata_dir.mkdir(parents=True)

            pdf_path = source_dir / "cv-test.pdf"
            document = fitz.open()
            page = document.new_page(width=200, height=200)
            page.insert_text((20, 45), "Preamble not part of question")
            page.insert_text((20, 125), "APPROVED-CV-TEXT mutation protein")
            document.save(pdf_path)
            document.close()

            (metadata_dir / "exam-long.metadata.json").write_text(
                __import__("json").dumps({
                    "metadata": {"pages": [self.page_map(1, 0)]}
                }),
                encoding="utf-8",
            )
            exam = {
                "exam_key": exam_key,
                "metadata": {"document_types": {"cv-test.pdf": "correctievoorschrift"}},
                "steps": {
                    "cv_fragments": {
                        "evidence": {
                            "stitched_selections": [{
                                "id": "cv-q1",
                                "type": "vraag",
                                "top": 80,
                                "bottom": 160,
                                "question_numbers": [1],
                            }]
                        }
                    }
                },
            }
            extracted = MODULE.extract_question_texts_from_document(
                root, exam, "correctievoorschrift", "cv_fragments"
            )
            self.assertIn(1, extracted)
            self.assertIn("APPROVED-CV-TEXT", extracted[1])
            self.assertNotIn("Preamble", extracted[1])

    def test_missing_addendum_evidence_returns_empty_index(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = MODULE.extract_question_texts_from_document(
                Path(temporary),
                {"exam_key": "exam-search-test", "steps": {}},
                "aanvulling_correctievoorschrift",
                "supplement_fragments",
            )
            self.assertEqual(result, {})

    def test_search_text_includes_question_cv_and_options(self):
        value = MODULE.search_text(
            "De vraag over glucose",
            "volledige CV-uitleg",
            "complete approved CV fragment",
            "CV amendment comment",
            ["optie insuline", "optie glucagon"],
        )
        self.assertIn("glucose", value)
        self.assertIn("cv-uitleg", value)
        self.assertIn("approved cv fragment", value)
        self.assertIn("amendment comment", value)
        self.assertIn("insuline", value)

    def test_cleaned_row_map_is_translated_back_to_source(self):
        row_map = [
            {"source_top": 20, "source_bottom": 120, "output_top": 0, "output_bottom": 100},
            {"source_top": 160, "source_bottom": 260, "output_top": 100, "output_bottom": 200},
        ]
        self.assertEqual(MODULE.map_cleaned_row_to_source(row_map, 45), 65)
        self.assertEqual(MODULE.map_cleaned_row_to_source(row_map, 150), 210)


if __name__ == "__main__":
    unittest.main()
