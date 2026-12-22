#!/usr/bin/env python3
"""Regression tests for tight, question-specific correction-supplement crops."""
import importlib.util
import tempfile
from pathlib import Path

import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "render-published-cv-snippets.py"
SPEC = importlib.util.spec_from_file_location("published_cv_snippets", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


def create_pdf(path, page_count=1):
    document = fitz.open()
    for _ in range(page_count):
        document.new_page(width=600, height=800)
    document.save(path)
    document.close()


def image_size(path):
    with Image.open(path) as image:
        return image.size


def test_numbered_amendment_isolated_from_next_question(output_dir):
    source = output_dir / "multiple-amendments.pdf"
    create_pdf(source)
    with fitz.open(source) as document:
        page = document[0]
        page.insert_text((60, 145), "Op pagina 10, bij vraag 30, correctie", fontsize=12)
        page.insert_text((60, 172), "Voor vraag 30 wordt antwoord B ook goed gerekend.", fontsize=12)
        page.insert_text((60, 430), "Op pagina 12, bij vraag 31, correctie", fontsize=12)
        page.insert_text((60, 457), "Voor vraag 31 wordt antwoord C ook goed gerekend.", fontsize=12)
        document.save(source, incremental=True, encryption=fitz.PDF_ENCRYPT_KEEP)

    MODULE.OUT = output_dir / "rendered"
    MODULE.OUT.mkdir(parents=True, exist_ok=True)
    target = "question-30-amendment.jpg"
    MODULE.render_amendment(source, 30, target)
    width, height = image_size(MODULE.OUT / target)
    assert width < 400, f"Amendment crop should not span the full page width: {width}"
    assert height < 130, f"Question 30 crop must stop before question 31: {height}"


def test_single_page_without_question_reference_is_cropped_to_text_bounds(output_dir):
    source = output_dir / "one-page-unlabelled-amendment.pdf"
    create_pdf(source)
    with fitz.open(source) as document:
        document[0].insert_text((85, 250), "Aanvulling: Opmerking bij het correctievoorschrift", fontsize=12)
        document[0].insert_text((85, 275), "Voor deze vraag wordt een alternatief antwoord geaccepteerd.", fontsize=12)
        document.save(source, incremental=True, encryption=fitz.PDF_ENCRYPT_KEEP)

    MODULE.OUT = output_dir / "rendered"
    MODULE.OUT.mkdir(parents=True, exist_ok=True)
    target = "single-page-amendment.jpg"
    MODULE.render_amendment(source, 39, target)
    width, height = image_size(MODULE.OUT / target)
    assert width < 450, f"Single-page fallback should crop around text, not full page: {width}"
    assert height < 100, f"Single-page fallback should remove empty page area: {height}"


def test_multi_page_document_without_question_anchor_fails_closed(output_dir):
    source = output_dir / "ambiguous-multi-page-amendment.pdf"
    create_pdf(source, page_count=2)
    with fitz.open(source) as document:
        for index, page in enumerate(document):
            page.insert_text((60, 150), f"Algemene aanvulling {index + 1}", fontsize=12)
        document.save(source, incremental=True, encryption=fitz.PDF_ENCRYPT_KEEP)

    MODULE.OUT = output_dir / "rendered"
    MODULE.OUT.mkdir(parents=True, exist_ok=True)
    try:
        MODULE.render_amendment(source, 32, "must-not-be-published.jpg")
    except RuntimeError as error:
        assert "multi-page amendment" in str(error)
    else:
        raise AssertionError("Ambiguous multi-page amendment must fail closed.")


def main():
    with tempfile.TemporaryDirectory(prefix="bioscope-amendment-test-") as directory:
        output_dir = Path(directory)
        test_numbered_amendment_isolated_from_next_question(output_dir)
        test_single_page_without_question_reference_is_cropped_to_text_bounds(output_dir)
        test_multi_page_document_without_question_anchor_fails_closed(output_dir)
    print("Published correction-supplement crop tests: PASS")


if __name__ == "__main__":
    main()
