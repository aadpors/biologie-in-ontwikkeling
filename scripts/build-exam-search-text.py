#!/usr/bin/env python3
"""Build a full-text search index for published BioScope exam questions.

The text is extracted from the exact, teacher-approved Examenverwerker
stitched selections. No OCR is performed: the source PDF text layer is used,
so the search index does not silently introduce OCR errors.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any

import fitz


def clean_text(value: Any) -> str:
    """Normalise PDF text without losing meaningful words or line breaks."""
    text = unicodedata.normalize("NFKC", str(value or "")).replace("\u00ad", "")
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def search_text(*values: Any) -> str:
    """Create the case-normalised, whitespace-stable index stored in JSON."""
    parts = []
    for value in values:
        if isinstance(value, list):
            value = " ".join(
                str(item.get("text") or "") if isinstance(item, dict) else str(item or "")
                for item in value
            )
        elif isinstance(value, dict):
            value = " ".join(str(item or "") for item in value.values())
        text = clean_text(value)
        if text:
            parts.append(text.replace("\n", " "))
    return unicodedata.normalize("NFKC", " ".join(parts)).lower()


def map_cleaned_row_to_source(row_map: list[dict[str, Any]], output_y: float) -> float:
    """Map a row in a cleaned stitched image to its source render row."""
    if not row_map:
        return float(output_y)
    y = float(output_y)
    for segment in row_map:
        output_top = float(segment["output_top"])
        output_bottom = float(segment["output_bottom"])
        if output_top <= y <= output_bottom:
            return float(segment["source_top"]) + min(
                output_bottom - output_top, max(0.0, y - output_top)
            )
    if y <= float(row_map[0]["output_top"]):
        return float(row_map[0]["source_top"])
    return float(row_map[-1]["source_bottom"])


def extract_selection_text(
    pdf: fitz.Document,
    page_metadata: list[dict[str, Any]],
    top: float,
    bottom: float,
) -> str:
    """Extract text only from the selected vertical range of the stitched PDF."""
    if bottom <= top:
        return ""

    text_parts: list[str] = []
    for page_info in page_metadata:
        page_number = int(page_info["page_number"])
        if page_number < 1 or page_number > pdf.page_count:
            continue

        page_top = float(page_info["top"])
        page_bottom = float(page_info["bottom"])
        overlap_top = max(float(top), page_top)
        overlap_bottom = min(float(bottom), page_bottom)
        if overlap_bottom <= overlap_top:
            continue

        crop_pixels = page_info.get("crop_pixels", [0, 0, 0, 0])
        crop_top = float(crop_pixels[1])
        rendered_width = max(1.0, float(page_info.get("render_width", 1)))
        stitched_width = max(1.0, float(page_info.get("stitched_width", rendered_width)))
        source_width = max(1.0, float(page_info.get("source_width", 1)))
        resize_factor = stitched_width / rendered_width

        local_output_y0 = (overlap_top - page_top) / resize_factor
        local_output_y1 = (overlap_bottom - page_top) / resize_factor
        if page_info.get("cv_cleaned"):
            local_source_y0 = map_cleaned_row_to_source(
                page_info.get("row_map", []), local_output_y0
            )
            local_source_y1 = map_cleaned_row_to_source(
                page_info.get("row_map", []), local_output_y1
            )
        else:
            local_source_y0, local_source_y1 = local_output_y0, local_output_y1

        render_y0 = local_source_y0 + crop_top
        render_y1 = local_source_y1 + crop_top
        actual_render_scale = rendered_width / source_width
        if actual_render_scale <= 0:
            raise ValueError("Invalid source/render width in stitched page metadata")
        pdf_y0 = max(0.0, render_y0 / actual_render_scale)
        pdf_y1 = min(float(page_info["source_height"]), render_y1 / actual_render_scale)
        if pdf_y1 <= pdf_y0:
            continue

        page = pdf[page_number - 1]
        clip = fitz.Rect(0, pdf_y0, page.rect.width, pdf_y1)
        extracted = page.get_text("text", clip=clip, sort=True).strip()
        if extracted:
            text_parts.append(extracted)

    return clean_text("\n".join(text_parts))


def document_filename(exam: dict[str, Any], document_type: str) -> str:
    metadata = exam.get("metadata") or {}
    types = metadata.get("document_types") or {}
    for filename, kind in types.items():
        if str(kind).lower() == document_type:
            return str(filename)
    for document in exam.get("documents") or []:
        doc_metadata = document.get("metadata") or {}
        if str(doc_metadata.get("document_type") or "").lower() == document_type:
            return str(document.get("filename") or "")
    raise ValueError(
        f"{exam.get('exam_key')}: no source document registered for {document_type}"
    )


def source_pdf_path(source_root: Path, exam: dict[str, Any], filename: str) -> Path:
    exam_root = source_root / "exams" / str(exam["exam_key"])
    candidates = [
        exam_root / "sources" / filename,
        exam_root / filename,
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise FileNotFoundError(
        f"{exam.get('exam_key')}: source PDF not found for {filename}"
    )


def question_numbers(selection: dict[str, Any]) -> list[int]:
    raw = selection.get("question_numbers")
    if not isinstance(raw, list):
        raw = [selection.get("question_number")]
    values = []
    for value in raw:
        try:
            number = int(value)
        except (TypeError, ValueError):
            continue
        if number > 0 and number not in values:
            values.append(number)
    return values


def extract_question_texts_from_document(
    source_root: Path,
    exam: dict[str, Any],
    document_type: str,
    step_key: str,
) -> dict[int, str]:
    """Extract approved per-question text from an original CV or its addendum."""
    exam_key = str(exam["exam_key"])
    evidence = ((exam.get("steps") or {}).get(step_key) or {}).get("evidence") or {}
    selections = evidence.get("stitched_selections") or []
    if not selections:
        return {}

    try:
        filename = document_filename(exam, document_type)
    except ValueError:
        # Many exams do not have a separate correction-scheme addendum.
        return {}

    exam_root = source_root / "exams" / exam_key
    pdf_path = source_pdf_path(source_root, exam, filename)
    metadata_path = (
        exam_root / "derived" / (document_type + "_stitched") / "exam-long.metadata.json"
    )
    if not metadata_path.is_file():
        raise FileNotFoundError(
            f"{exam_key}: stitched metadata missing for {document_type}"
        )
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    pages = (metadata.get("metadata") or {}).get("pages") or []
    if not pages:
        raise ValueError(f"{exam_key}: stitched {document_type} metadata has no page map")

    text_by_number: dict[int, list[str]] = {}
    with fitz.open(pdf_path) as pdf:
        for selection in selections:
            if not isinstance(selection, dict):
                continue
            if str(selection.get("type") or "").lower() != "vraag":
                continue
            if selection.get("top") is None or selection.get("bottom") is None:
                continue
            extracted = extract_selection_text(
                pdf, pages, float(selection["top"]), float(selection["bottom"])
            )
            if not extracted:
                continue
            for number in question_numbers(selection):
                text_by_number.setdefault(number, []).append(extracted)

    return {
        number: clean_text("\\n".join(parts))
        for number, parts in text_by_number.items()
    }


def index_exam_text(
    source_root: Path,
    exam: dict[str, Any],
    context_groups: list[dict[str, Any]],
    questions: list[dict[str, Any]],
) -> dict[str, int]:
    exam_key = str(exam["exam_key"])
    exam_root = source_root / "exams" / exam_key
    metadata_path = exam_root / "derived" / "opgaven_stitched" / "exam-long.metadata.json"
    if not metadata_path.is_file():
        raise FileNotFoundError(f"{exam_key}: stitched opgaven metadata missing")
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    pages = (metadata.get("metadata") or {}).get("pages") or []
    if not pages:
        raise ValueError(f"{exam_key}: stitched opgaven metadata has no page map")

    filename = document_filename(exam, "opgaven")
    pdf_path = source_pdf_path(source_root, exam, filename)
    evidence = (
        (exam.get("steps") or {}).get("opgaven_fragments") or {}
    ).get("evidence") or {}
    selections = evidence.get("stitched_selections") or []
    if not selections:
        raise ValueError(f"{exam_key}: reviewed stitched selections are missing")

    selection_by_id: dict[str, dict[str, Any]] = {}
    question_parts: dict[int, list[str]] = {}
    for order, selection in enumerate(selections):
        if not isinstance(selection, dict):
            continue
        selection_id = str(selection.get("id") or "")
        if selection_id:
            selection_by_id[selection_id] = selection
        kind = str(selection.get("type") or "").lower()
        if kind != "vraag":
            continue
        extracted = ""
        if selection.get("top") is not None and selection.get("bottom") is not None:
            # Extraction is deferred until the PDF is open below.
            extracted = ""
        for number in question_numbers(selection):
            question_parts.setdefault(number, []).append((order, selection))

    with fitz.open(pdf_path) as pdf:
        extracted_by_selection_id: dict[str, str] = {}
        for selection_id, selection in selection_by_id.items():
            kind = str(selection.get("type") or "").lower()
            if kind not in {"vraag", "context"}:
                continue
            if selection.get("top") is None or selection.get("bottom") is None:
                continue
            extracted_by_selection_id[selection_id] = extract_selection_text(
                pdf, pages, float(selection["top"]), float(selection["bottom"])
            )

    question_text_by_number: dict[int, str] = {}
    for number, items in question_parts.items():
        ordered = []
        for order, selection in sorted(items, key=lambda pair: pair[0]):
            text = extracted_by_selection_id.get(str(selection.get("id") or ""), "")
            if text:
                ordered.append(text)
        question_text_by_number[number] = clean_text("\n".join(ordered))

    # Include the complete teacher-approved original CV fragment and any
    # separately reviewed addendum fragment. Keep answerText as well because an
    # addendum may replace only one comment block rather than the whole answer.
    cv_text_by_number = extract_question_texts_from_document(
        source_root, exam, "correctievoorschrift", "cv_fragments"
    )
    supplement_text_by_number = extract_question_texts_from_document(
        source_root, exam, "aanvulling_correctievoorschrift", "supplement_fragments"
    )

    groups_by_id = {str(group.get("id")): group for group in context_groups}
    context_text_by_group_id: dict[str, str] = {}
    for group_id, group in groups_by_id.items():
        fragments = group.get("fragments") or []
        ordered_context_parts = []
        for fragment in sorted(
            fragments,
            key=lambda item: int(item.get("order") or 0) if isinstance(item, dict) else 0,
        ):
            if not isinstance(fragment, dict):
                continue
            selection = selection_by_id.get(str(fragment.get("id") or ""))
            if not selection or str(selection.get("type") or "").lower() != "context":
                continue
            text = extracted_by_selection_id.get(str(fragment.get("id") or ""), "")
            if text:
                ordered_context_parts.append(text)
        context_text_by_group_id[group_id] = clean_text(
            "\n".join(ordered_context_parts)
        )

    question_count = 0
    question_text_count = 0
    answer_text_count = 0
    cv_text_count = 0
    supplement_text_count = 0
    for question in questions:
        if str(question.get("examKey") or "") != exam_key:
            continue
        number = int(question.get("number") or 0)
        extracted = question_text_by_number.get(number, "")
        cv_text = cv_text_by_number.get(number, "")
        supplement_text = supplement_text_by_number.get(number, "")
        question["questionText"] = extracted
        question["cvText"] = cv_text
        question["cvSupplementText"] = supplement_text
        classification = question.get("classification") or {}
        option_text = [
            option.get("text", "") if isinstance(option, dict) else str(option)
            for option in (question.get("options") or [])
        ]
        question["searchText"] = search_text(
            question.get("id"),
            question.get("number"),
            question.get("year"),
            question.get("period"),
            question.get("level"),
            extracted,
            question.get("answerText"),  # The per-question official CV answer text.
            cv_text,  # Full text from the approved original CV fragment.
            supplement_text,  # Text from an approved CV addendum fragment.
            question.get("closedAnswerForm"),
            option_text,
            classification.get("theme"),
            classification.get("concept"),
            classification.get("end"),
        )
        question_count += 1
        question_text_count += int(bool(extracted))
        answer_text_count += int(bool(str(question.get("answerText") or "").strip()))
        cv_text_count += int(bool(cv_text))
        supplement_text_count += int(bool(supplement_text))

    context_count = 0
    context_text_count = 0
    for group in context_groups:
        if str(group.get("examKey") or "") != exam_key:
            continue
        extracted = context_text_by_group_id.get(str(group.get("id") or ""), "")
        group["contextText"] = extracted
        group["searchText"] = search_text(
            group.get("title"),
            group.get("description"),
            group.get("level"),
            group.get("year"),
            group.get("period"),
            extracted,
        )
        context_count += 1
        context_text_count += int(bool(extracted))

    return {
        "questions": question_count,
        "questionsWithExtractedText": question_text_count,
        "questionsWithAnswerText": answer_text_count,
        "questionsWithExtractedCvText": cv_text_count,
        "questionsWithSupplementCvText": supplement_text_count,
        "contextGroups": context_count,
        "contextGroupsWithExtractedText": context_text_count,
    }


def build_search_index(source_root: Path, dataset_path: Path) -> dict[str, Any]:
    bundle = json.loads(dataset_path.read_text(encoding="utf-8"))
    context_groups = bundle.get("contextGroups") or []
    questions = bundle.get("questions") or []
    if not context_groups or not questions:
        raise ValueError("The published exercise dataset is empty")

    totals = {
        "questions": 0,
        "questionsWithExtractedText": 0,
        "questionsWithAnswerText": 0,
        "questionsWithExtractedCvText": 0,
        "questionsWithSupplementCvText": 0,
        "contextGroups": 0,
        "contextGroupsWithExtractedText": 0,
    }
    published_exams = {
        str(question.get("examKey") or "")
        for question in questions
    }
    exam_records = {
        str(exam.get("exam_key") or ""): exam
        for exam in (json.loads(
            (source_root / "learning" / "examenverwerker-leerdataset.json")
            .read_text(encoding="utf-8")
        ).get("exams") or [])
    }
    for exam_key in sorted(published_exams):
        exam = exam_records.get(exam_key)
        if not exam or (exam.get("steps") or {}).get("publicatie", {}).get("status") != "complete":
            raise ValueError(f"{exam_key}: published exam evidence not found in source export")
        stats = index_exam_text(source_root, exam, context_groups, questions)
        for key, value in stats.items():
            totals[key] += value

    for question in questions:
        if not isinstance(question.get("questionText"), str) or not question["questionText"].strip():
            raise ValueError(f"{question.get('id')}: no searchable text was extracted from the approved question fragment")
        if not str(question.get("answerText") or "").strip():
            raise ValueError(f"{question.get('id')}: official CV answer text is missing from the search index")
        if not isinstance(question.get("searchText"), str):
            raise ValueError(f"{question.get('id')}: searchText was not indexed")
    for group in context_groups:
        if not isinstance(group.get("contextText"), str):
            raise ValueError(f"{group.get('id')}: contextText was not indexed")
        if not group.get("standalone") and not str(group.get("contextText") or "").strip():
            raise ValueError(f"{group.get('id')}: context fragments exist but no searchable context text was extracted")
        if not isinstance(group.get("searchText"), str):
            raise ValueError(f"{group.get('id')}: searchText was not indexed")

    bundle["searchIndexVersion"] = "1"
    base_version = str(bundle.get("dataVersion") or "unknown")
    if not base_version.endswith("-search-v1"):
        bundle["dataVersion"] = base_version + "-search-v1"
    bundle.setdefault("audit", {})["fullTextSearch"] = {
        "version": "1",
        "source": "teacher-approved context, question, original CV and CV-addendum PDF selections plus official CV answer text",
        **totals,
        "questionsWithoutExtractedQuestionText": totals["questions"] - totals["questionsWithExtractedText"],
        "contextGroupsWithoutExtractedContextText": totals["contextGroups"] - totals["contextGroupsWithExtractedText"],
    }
    bundle.setdefault("totals", {})["questionsWithSearchIndex"] = totals["questions"]
    bundle["totals"]["contextGroupsWithSearchIndex"] = totals["contextGroups"]

    dataset_path.write_text(
        json.dumps(bundle, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return bundle["audit"]["fullTextSearch"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source_root", type=Path, help="Path to the restored Examenverwerker synced-data directory")
    parser.add_argument("dataset", type=Path, help="Published BioScope exercise JSON to enrich")
    args = parser.parse_args()
    stats = build_search_index(args.source_root.resolve(), args.dataset.resolve())
    print(json.dumps(stats, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as exc:
        print(f"Full-text exam search indexing failed: {exc}", file=sys.stderr)
        raise
