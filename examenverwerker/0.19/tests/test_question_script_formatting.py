"""Tests voor het behouden van subscript en superscript in PDF-tekst."""

import tempfile
import unittest
from pathlib import Path

import fitz

from examenverwerker.question_fragments import _scripted_pdf_text


class ScriptedPdfTextTests(unittest.TestCase):
    def test_subscript_and_superscript_are_preserved_in_extracted_text(self):
        """Formuletekens blijven typografisch herkenbaar voor optieherkenning."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "formulas.pdf"
            document = fitz.open()
            page = document.new_page(width=300, height=180)

            # De verhoogde 2 krijgt in de PDF een kleinere letter en een
            # hogere basislijn. PyMuPDF markeert deze span bovendien met de
            # expliciete superscript-fontflag.
            page.insert_text((50, 70), "CO", fontsize=12)
            page.insert_text((65, 66), "2", fontsize=8)

            # De verlaagde 2 heeft eveneens een kleiner corps, maar staat
            # juist iets lager dan de normale basislijn van dezelfde regel.
            page.insert_text((50, 120), "H", fontsize=12)
            page.insert_text((58, 122), "2", fontsize=8)
            document.save(source)
            document.close()

            with fitz.open(source) as pdf:
                extracted = _scripted_pdf_text(pdf[0], pdf[0].rect)

        self.assertIn("CO²", extracted)
        self.assertIn("H₂", extracted)


if __name__ == "__main__":
    unittest.main()
