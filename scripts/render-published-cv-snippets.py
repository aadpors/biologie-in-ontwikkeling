#!/usr/bin/env python3
"""Render official correction-scheme snippets for every published question.

Usage:
  python scripts/render-published-cv-snippets.py <synced-data-root> <dataset.json>

Files use the established cv-{level}{year}t{period}-open-{number}.jpg naming scheme.
"""
import json
import re
import sys
from pathlib import Path

import fitz


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "exam-snippets"
OUT.mkdir(parents=True, exist_ok=True)


def page_lines(page):
    lines = []
    for block in page.get_text("dict").get("blocks", []):
        for line in block.get("lines", []):
            spans = line.get("spans", [])
            text = " ".join(span.get("text", "") for span in spans).strip()
            if text:
                lines.append({
                    "text": text,
                    "x0": min(span["bbox"][0] for span in spans),
                    "y0": min(span["bbox"][1] for span in spans),
                    "x1": max(span["bbox"][2] for span in spans),
                    "y1": max(span["bbox"][3] for span in spans),
                    "size": max(span.get("size", 0) for span in spans),
                })
    return sorted(lines, key=lambda item: (round(item["y0"], 1), item["x0"]))


def heading_at(lines, index, number=None):
    line = lines[index]
    text = re.sub(r"\s+", " ", line["text"]).strip()
    combined = r"(?:maximumscore\b|[A-F](?:\s+\d\b)?(?=\s*$))"
    if number is not None:
        if re.match(rf"^{number}\s+{combined}", text, re.I):
            return True
        if text == str(number):
            return any(
                abs(other["y0"] - line["y0"]) < 14
                and re.match(rf"^{combined}", re.sub(r"\s+", " ", other["text"]).strip(), re.I)
                for other in lines if other is not line
            )
        return False
    if re.match(rf"^\d{{1,2}}\s+{combined}", text, re.I):
        return True
    if re.fullmatch(r"\d{1,2}", text):
        return any(
            abs(other["y0"] - line["y0"]) < 14
            and re.match(rf"^{combined}", re.sub(r"\s+", " ", other["text"]).strip(), re.I)
            for other in lines if other is not line
        )
    return False


def trimmed_bottom_y(pixmap, clip_top, scale=2.0, padding_points=10.0):
    """Find the PDF y-coordinate just below the last visible snippet content."""
    if pixmap.n < 3 or pixmap.width <= 0 or pixmap.height <= 0:
        return None

    samples = pixmap.samples
    row_size = pixmap.width * pixmap.n
    last_content_row = None
    for y in range(pixmap.height - 1, -1, -1):
        start = y * pixmap.stride
        row = samples[start:start + row_size]
        # The PDF is rendered with a white background. This tolerance catches
        # anti-aliased text and thin rules without treating plain white as ink.
        if min(row) < 250:
            last_content_row = y
            break

    if last_content_row is None:
        return None

    padding_pixels = int(round(padding_points * scale))
    target_height = min(
        pixmap.height,
        last_content_row + 1 + padding_pixels
    )
    return clip_top + target_height / scale


def render_trimmed_region(page, rect, output, scale=2.0):
    """Render a PDF region, then rerender it tightly below its last ink row.

    Rerendering through Page.get_pixmap avoids derived Pixmap constructors,
    which have shown instability across PyMuPDF versions.
    """
    matrix = fitz.Matrix(scale, scale)
    pixmap = page.get_pixmap(matrix=matrix, clip=rect, alpha=False)
    bottom = trimmed_bottom_y(pixmap, rect.y0, scale)
    if bottom is not None and bottom < rect.y1 - 0.5:
        tighter_rect = fitz.Rect(rect.x0, rect.y0, rect.x1, bottom)
        pixmap = page.get_pixmap(matrix=matrix, clip=tighter_rect, alpha=False)
    pixmap.save(output)
    return pixmap


def amendment_heading_number(line_text):
    """Return a question number only for a heading-like amendment reference."""
    text = re.sub(r"^aanvulling(?:\s+op\s+het\s+correctievoorschrift)?\s*:\s*", "", line_text.strip(), flags=re.I)
    match = re.match(
        r"^(?:op\s+pagina\s+\d+(?:\s+van\s+het\s+correctievoorschrift)?\s*,?\s*)?"
        r"(?:bij\s+)?vraag\s+(\d{1,2})\b",
        text,
        re.I
    )
    return int(match.group(1)) if match else None


def render_amendment(pdf_path, question_number, output):
    """Render only the relevant amendment text, tightly cropped around its ink.

    A numbered amendment heading identifies the question-specific block. When a
    one-page supplement omits a question number (as some official supplements
    do), the one page is still cropped to its text bounds. Multi-page documents
    without a verifiable question heading fail closed instead of publishing an
    unrelated full page.
    """
    with fitz.open(pdf_path) as document:
        if not len(document):
            raise RuntimeError(f"Correction-scheme amendment is empty: {pdf_path}")

        selected = None
        for page_index, page in enumerate(document):
            lines = page_lines(page)
            heading_indices = [
                index for index, line in enumerate(lines)
                if amendment_heading_number(line["text"]) is not None
            ]
            targets = [
                index for index in heading_indices
                if amendment_heading_number(lines[index]["text"]) == int(question_number)
            ]
            if not targets:
                continue

            start_index = targets[0]
            start_y = max(0, lines[start_index]["y0"] - 8)
            next_heading_y = min(
                (
                    lines[index]["y0"]
                    for index in heading_indices
                    if lines[index]["y0"] > lines[start_index]["y0"] + 3
                    and amendment_heading_number(lines[index]["text"]) != int(question_number)
                ),
                default=page.rect.height - 12
            )
            end_y = min(page.rect.height - 4, next_heading_y - 5)
            segment = [
                line for line in lines
                if line["y0"] >= start_y and line["y0"] < end_y
            ]
            # Stop before the administrative closing text of official notices.
            footer_index = next((
                index for index, line in enumerate(segment)
                if re.match(
                    r"^(?:NB\b|Ik verzoek u\b|Namens het College\b|drs\.)",
                    re.sub(r"\s+", " ", line["text"]).strip(),
                    re.I
                )
            ), None)
            if footer_index is not None:
                segment = segment[:footer_index]
            if segment:
                selected = (page_index, page, segment, start_y, end_y)
                break

        if selected is None:
            if len(document) != 1:
                raise RuntimeError(
                    f"Could not isolate question {question_number} in multi-page amendment {pdf_path}; "
                    "refusing to publish an unrelated page."
                )
            page = document[0]
            lines = page_lines(page)
            footer_index = next((
                index for index, line in enumerate(lines)
                if re.match(
                    r"^(?:NB\b|Ik verzoek u\b|Namens het College\b|drs\\.)",
                    re.sub(r"\s+", " ", line["text"]).strip(),
                    re.I
                )
            ), None)
            if footer_index is not None:
                lines = lines[:footer_index]
            if not lines:
                raise RuntimeError(f"Correction-scheme amendment contains no readable question-specific text: {pdf_path}")
            selected = (
                0,
                page,
                lines,
                min(line["y0"] for line in lines) - 8,
                max(line["y1"] for line in lines) + 8
            )

        page_index, page, segment, top, bottom = selected
        x0 = max(0, min(line["x0"] for line in segment) - 12)
        x1 = min(page.rect.width, max(line["x1"] for line in segment) + 12)
        top = max(0, top)
        bottom = min(page.rect.height, max(top + 24, bottom))
        if x1 <= x0 or bottom <= top:
            raise RuntimeError(
                f"Invalid question-specific amendment crop for question {question_number}: {pdf_path}"
            )

        target = OUT / output
        pixmap = render_trimmed_region(page, fitz.Rect(x0, top, x1, bottom), target)
        if not target.is_file() or target.stat().st_size < 200:
            raise RuntimeError(f"Generated correction-scheme amendment is empty: {target}")
        print(
            f"Rendered amendment {output} from {pdf_path.name}, "
            f"page {page_index + 1}, question {question_number}, tight text crop"
        )


def render_question(pdf_path, number, output):
    with fitz.open(pdf_path) as document:
        for page_index, page in enumerate(document):
            lines = page_lines(page)
            matches = [
                index for index in range(len(lines))
                if heading_at(lines, index, number)
            ]
            if not matches:
                continue

            heading = lines[matches[0]]
            following = [
                line for index, line in enumerate(lines)
                if line["y0"] > heading["y0"] + 3 and heading_at(lines, index)
            ]
            next_topic = [
                line for line in lines
                if line["y0"] > heading["y0"] + 3
                and line["size"] >= 13.5
                and len(line["text"]) < 100
                and line["text"].strip() not in {"•", "●", "▪", "◦", "-", "–", "—"}
                and not re.fullmatch(r"\d{1,2}", line["text"].strip())
                and not re.match(r"^\d{1,2}\s+", line["text"])
                and not re.match(r"^(?:maximumscore|antwoord|scores)\b", line["text"], re.I)
            ]
            top = max(0, heading["y0"] - 8)
            boundaries = [line["y0"] for line in following + next_topic]
            bottom = min(
                page.rect.height - 80,
                min(boundaries, default=page.rect.height - 80) - 5
            )
            bottom = max(top + 35, bottom)

            target = OUT / output
            pixmap = render_trimmed_region(
                page, fitz.Rect(0, top, page.rect.width, bottom), target
            )
            # Compact answer models can legitimately produce small JPEGs after
            # blank space has been removed. The renderer has already confirmed
            # that the source pixmap has non-zero dimensions.
            if not target.is_file() or target.stat().st_size < 200:
                raise RuntimeError(f"Generated CV snippet is empty: {target}")
            print(
                f"Rendered {output} from {pdf_path.name}, "
                f"page {page_index + 1}, question {number}"
            )
            return

    raise RuntimeError(
        f"Could not locate question {number} in {pdf_path}; "
        "refusing to publish an incorrect snippet."
    )


def main():
    if len(sys.argv) != 3:
        raise SystemExit(
            "Usage: python scripts/render-published-cv-snippets.py "
            "<synced-data-root> <dataset.json>"
        )

    source_root = Path(sys.argv[1]).resolve()
    dataset_path = Path(sys.argv[2]).resolve()
    dataset = json.loads(dataset_path.read_text(encoding="utf-8"))
    exams = {exam["examId"]: exam for exam in dataset["exams"]}

    suffix_by_type = {
        "open": "open",
        "meerkeuze": "mcq",
        "gesloten": "closed",
    }
    eligible = []
    for question in dataset["questions"]:
        interaction_type = question.get("interactionType")
        suffix = suffix_by_type.get(interaction_type)
        if suffix is None:
            raise RuntimeError(
                f"{question.get('id', 'unknown question')}: unsupported interaction type "
                f"for official answer-model snippet: {interaction_type!r}"
            )

        exam = exams.get(question["examId"])
        if not exam:
            raise RuntimeError(
                f"{question['id']}: published question has no exam metadata."
            )
        documents = exam.get("sourceDocuments", [])
        correction = next(
            (
                document for document in documents
                if document.get("type") == "correctievoorschrift"
            ),
            None
        )
        if not correction or not correction.get("filename") or not exam.get("examKey"):
            raise RuntimeError(
                f"{question['id']}: published question has no source correction scheme."
            )

        prefix = "ha" if question["level"] == "havo" else "vw"
        year = str(question["year"])[-2:]
        output = (
            f"cv-{prefix}{year}t{question['period']}-{suffix}-"
            f"{int(question['number'])}.jpg"
        )
        pdf_path = (
            source_root
            / "exams"
            / exam["examKey"]
            / "sources"
            / correction["filename"]
        )
        if not pdf_path.is_file():
            raise FileNotFoundError(
                f"{question['id']}: official correction scheme not found: {pdf_path}"
            )

        amendment_pdf = None
        if re.search(r"\baanvulling(?:\s*\([^)]*\))?\s*:", question.get("answerText", ""), re.I):
            amendment = next(
                (
                    document for document in documents
                    if document.get("type") == "aanvulling_correctievoorschrift"
                ),
                None
            )
            if not amendment or not amendment.get("filename"):
                raise RuntimeError(
                    f"{question['id']}: answer text mentions a correction-scheme amendment, "
                    "but its source PDF is missing."
                )
            amendment_pdf = (
                source_root
                / "exams"
                / exam["examKey"]
                / "sources"
                / amendment["filename"]
            )
            if not amendment_pdf.is_file():
                raise FileNotFoundError(
                    f"{question['id']}: correction-scheme amendment not found: {amendment_pdf}"
                )

        eligible.append((question, pdf_path, output, amendment_pdf))

    outputs = []
    for _, _, output, amendment_pdf in eligible:
        outputs.append(output)
        if amendment_pdf:
            outputs.append(output.removesuffix(".jpg") + "-amendment.jpg")
    if len(outputs) != len(set(outputs)):
        raise RuntimeError("Two published questions resolve to the same CV snippet filename.")

    for question, pdf_path, output, amendment_pdf in eligible:
        render_question(pdf_path, int(question["number"]), output)
        if amendment_pdf:
            amendment_output = output.removesuffix(".jpg") + "-amendment.jpg"
            render_amendment(amendment_pdf, int(question["number"]), amendment_output)

    missing = [output for output in outputs if not (OUT / output).is_file()]
    if missing:
        raise RuntimeError(
            f"CV snippet generation incomplete; missing: {missing[:20]}"
        )

    counts = {
        kind: sum(1 for question, _, _, _ in eligible if question.get("interactionType") == kind)
        for kind in suffix_by_type
    }
    count_text = ", ".join(f"{kind}: {count}" for kind, count in counts.items())
    print(
        f"Published answer-model snippets complete: {len(eligible)} questions "
        f"({count_text}); {len(missing)} missing."
    )


if __name__ == "__main__":
    main()
