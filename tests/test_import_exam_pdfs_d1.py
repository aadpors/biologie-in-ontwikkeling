import hashlib
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "import-exam-pdfs-d1.py"
SPEC = importlib.util.spec_from_file_location("import_exam_pdfs_d1", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

COMMIT = "af572c753057da60c3102a87dc7cceb444f14e02"
EXAM_KEY = "04315bb45dd3ca224cf1"


class ExamPdfImporterTests(unittest.TestCase):
    def test_normalize_text_preserves_lines_and_removes_noise(self):
        value = MODULE.normalize_text("Hartslag\u00a0en bloed  \r\n\r\n\r\n")
        self.assertEqual(value, "Hartslag en bloed")

    def test_source_url_must_match_repository_commit_and_exam_folder(self):
        url = (
            "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"
            + COMMIT
            + "/examenverwerker/0.19/synced-data/exams/"
            + EXAM_KEY
            + "/sources/HA-1018-a-21-1-o.pdf"
        )
        relative = MODULE.repo_relative_path(url, COMMIT, EXAM_KEY)
        self.assertEqual(relative.name, "HA-1018-a-21-1-o.pdf")
        with self.assertRaises(RuntimeError):
            MODULE.repo_relative_path(url.replace(COMMIT, "b" * 40), COMMIT, EXAM_KEY)
        with self.assertRaises(RuntimeError):
            MODULE.repo_relative_path(url.replace(EXAM_KEY, "a" * 20), COMMIT, EXAM_KEY)

    def test_chunked_pdf_is_reassembled_and_hash_checked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = (
                Path("examenverwerker/0.19/synced-data/exams")
                / EXAM_KEY / "sources"
            )
            (root / base).mkdir(parents=True)
            data1 = b"%PDF-1.7 first chunk "
            data2 = b"second chunk %%EOF"
            path1 = root / base / "paper.pdf.part0001"
            path2 = root / base / "paper.pdf.part0002"
            path1.write_bytes(data1)
            path2.write_bytes(data2)
            combined = data1 + data2
            document = {
                "filename": "paper.pdf",
                "sha256": hashlib.sha256(combined).hexdigest(),
                "sizeBytes": len(combined),
                "chunks": [
                    {
                        "url": "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"
                               + COMMIT + "/" + (base / "paper.pdf.part0001").as_posix(),
                        "sha256": hashlib.sha256(data1).hexdigest(),
                        "sizeBytes": len(data1)
                    },
                    {
                        "url": "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"
                               + COMMIT + "/" + (base / "paper.pdf.part0002").as_posix(),
                        "sha256": hashlib.sha256(data2).hexdigest(),
                        "sizeBytes": len(data2)
                    }
                ]
            }
            exam = {"examKey": EXAM_KEY}
            output, temporary = MODULE.resolve_pdf_document(document, exam, root, COMMIT)
            try:
                self.assertTrue(temporary)
                self.assertEqual(output.read_bytes(), combined)
            finally:
                output.unlink(missing_ok=True)

    def test_published_document_selection_excludes_correction_pdfs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = {
                "source": {
                    "repository": MODULE.REPOSITORY,
                    "branch": MODULE.EXPECTED_BRANCH,
                    "commit": COMMIT,
                    "publishedExamKeys": [EXAM_KEY]
                },
                "exams": [{
                    "examKey": EXAM_KEY, "level": "havo", "year": 2021, "period": 1,
                    "sourceDocuments": [
                        {"type": "opgaven", "filename": "paper.pdf",
                         "url": "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"
                              + COMMIT + "/examenverwerker/0.19/synced-data/exams/"
                              + EXAM_KEY + "/sources/paper.pdf"},
                        {"type": "correctievoorschrift", "filename": "answers.pdf",
                         "url": "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"
                              + COMMIT + "/examenverwerker/0.19/synced-data/exams/"
                              + EXAM_KEY + "/sources/answers.pdf"}
                    ]
                }]
            }
            path = root / "dataset.json"
            path.write_text(json.dumps(dataset), encoding="utf-8")
            metadata, selected = MODULE.load_published_documents(path, root)
            self.assertEqual(metadata["source_commit"], COMMIT)
            self.assertEqual(len(selected), 1)
            self.assertEqual(selected[0][1]["type"], "opgaven")


if __name__ == "__main__":
    unittest.main()
