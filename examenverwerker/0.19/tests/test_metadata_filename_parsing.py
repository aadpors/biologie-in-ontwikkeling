"""Regressietests voor metadataherkenning uit examenbestandsnamen.

De tests gebruiken geen echte PDF-bestanden: de eerste-pagina-extractie wordt
gemockt. Zo testen we precies de bestandsnaamparser zonder afhankelijk te zijn
van OCR, PDF-rendering of de inhoud van een specifiek examen.
"""
import unittest
from pathlib import Path
from unittest.mock import patch

from examenverwerker.metadata import _filename_metadata, suggest_metadata


class FilenameMetadataTests(unittest.TestCase):
    def test_official_vwo_2024_period_2_question_paper_name(self):
        result = _filename_metadata("vw-1018-a-24-2-o-spr")

        self.assertEqual(result["level"], "vwo")
        self.assertEqual(result["year"], 2024)
        self.assertEqual(result["period"], 2)
        self.assertEqual(result["document_type"], "opgaven")

    def test_document_code_is_not_required_to_be_the_last_filename_part(self):
        result = _filename_metadata("vw-1018-a-24-2-o-spr")

        # 'spr' staat achter de documentcode, maar verandert het type niet.
        self.assertEqual(result["document_type"], "opgaven")

    def test_four_digit_year_and_simple_filename_remain_supported(self):
        result = _filename_metadata("biologie-vwo-2024-2-o")

        self.assertEqual(result["level"], "vwo")
        self.assertEqual(result["year"], 2024)
        self.assertEqual(result["period"], 2)
        self.assertEqual(result["document_type"], "opgaven")

    def test_two_digit_years_are_expanded(self):
        self.assertEqual(_filename_metadata("ha-1018-a-24-1-c")["year"], 2024)
        self.assertEqual(_filename_metadata("ha-1018-a-19-1-c")["year"], 2019)

    def test_each_document_type_is_recognised_after_the_period(self):
        expected = {
            "o": "opgaven",
            "u": "uitwerkbijlage",
            "c": "correctievoorschrift",
            "a": "aanvulling_correctievoorschrift",
        }
        for code, document_type in expected.items():
            with self.subTest(code=code):
                result = _filename_metadata(f"vw-1018-a-24-2-{code}-spr")
                self.assertEqual(result["document_type"], document_type)

    def test_official_opgaven_erratum_suffix_is_recognised(self):
        result = _filename_metadata("VW-1018-a-19-1-o-E")

        self.assertEqual(result["level"], "vwo")
        self.assertEqual(result["year"], 2019)
        self.assertEqual(result["period"], 1)
        self.assertEqual(result["document_type"], "erratum")

    def test_official_cv_supplement_suffix_c_a_is_recognised(self):
        result = _filename_metadata("vw-1018-a-24-1-c-a")

        self.assertEqual(result["level"], "vwo")
        self.assertEqual(result["year"], 2024)
        self.assertEqual(result["period"], 1)
        self.assertEqual(
            result["document_type"],
            "aanvulling_correctievoorschrift",
        )

    def test_numbered_cv_supplement_suffix_c_a1_0_is_recognised(self):
        # De underscore in de versienaam wordt door de tokenizer gesplitst.
        # De samengestelde documentcode moet desondanks herkenbaar blijven.
        result = _filename_metadata("ha-1018-a-26-1-c-a1_0")

        self.assertEqual(result["level"], "havo")
        self.assertEqual(result["year"], 2026)
        self.assertEqual(result["period"], 1)
        self.assertEqual(
            result["document_type"],
            "aanvulling_correctievoorschrift",
        )

    @patch("examenverwerker.metadata.extract_first_page_text")
    def test_suggest_metadata_combines_filename_and_first_page(self, extract_text):
        extract_text.return_value = "Biologie\nVWO\nCentraal examen 2024\nTijdvak 2"
        result = suggest_metadata(Path("vw-1018-a-24-2-o-spr.pdf"))

        self.assertEqual(result["subject"], "biologie")
        self.assertEqual(result["level"], "vwo")
        self.assertEqual(result["year"], 2024)
        self.assertEqual(result["period"], 2)
        self.assertEqual(result["document_type"], "opgaven")
        self.assertTrue(result["needs_confirmation"])


if __name__ == "__main__":
    unittest.main()
