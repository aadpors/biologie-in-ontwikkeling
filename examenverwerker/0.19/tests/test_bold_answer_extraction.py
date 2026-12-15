"""Tests voor het apart uitlezen van vetgedrukte PDF-antwoordcategorieën."""
import fitz

from examenverwerker.question_fragments import _scripted_pdf_bold_text


def test_only_bold_pdf_spans_are_returned_as_answer_category_candidates():
    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Gewone instructietekst", fontname="helv", fontsize=11)
    page.insert_text((72, 100), "stijgen", fontname="hebo", fontsize=11)
    page.insert_text((150, 100), "dalen", fontname="hebo", fontsize=11)

    try:
        bold_text = _scripted_pdf_bold_text(page, page.rect)
    finally:
        document.close()

    assert bold_text.splitlines() == ["stijgen", "dalen"]
    assert "Gewone instructietekst" not in bold_text
