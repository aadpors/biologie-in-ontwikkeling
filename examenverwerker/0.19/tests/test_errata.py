"""Regressietests voor erratumherkenning en vraaguitsluiting."""
import tempfile
import unittest
from pathlib import Path

import fitz

from examenverwerker.errata import analyse_erratum_pdf
from examenverwerker.metadata import _filename_metadata


class ErratumTests(unittest.TestCase):
    def make_pdf(self, text):
        document = fitz.open()
        page = document.new_page()
        page.insert_text((72, 72), text)
        directory = tempfile.TemporaryDirectory()
        path = Path(directory.name) / "erratum.pdf"
        document.save(path)
        document.close()
        self.addCleanup(directory.cleanup)
        return path

    def test_official_cvte_opgaven_erratum_filename(self):
        result = _filename_metadata("VW-1018-a-19-1-o-E")
        self.assertEqual(result["level"], "vwo")
        self.assertEqual(result["year"], 2019)
        self.assertEqual(result["period"], 1)
        self.assertEqual(result["document_type"], "erratum")

    def test_explicit_skip_instruction_is_detected_and_cited(self):
        path = self.make_pdf(
            "Erratum vwo biologie 2019 tijdvak 1. "
            "Pagina 13, vraag 22 moet worden doorgestreept."
        )
        result = analyse_erratum_pdf(path)
        self.assertEqual(result["suggested_excluded_question_numbers"], [22])
        self.assertEqual(result["directives"][0]["action"], "uitsluiten")
        self.assertIn("vraag 22", result["directives"][0]["evidence"].lower())
        self.assertFalse(result["needs_manual_review"])

    def test_ambiguous_or_unreadable_instruction_never_excludes_automatically(self):
        path = self.make_pdf("Erratum biologie. Controleer de toelichting.")
        result = analyse_erratum_pdf(path)
        self.assertEqual(result["suggested_excluded_question_numbers"], [])
        self.assertTrue(result["needs_manual_review"])


if __name__ == "__main__":
    unittest.main()
