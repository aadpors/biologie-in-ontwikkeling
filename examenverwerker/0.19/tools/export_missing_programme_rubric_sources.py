"""Export source evidence for published exams lacking dual-programme rubric records.

This is a temporary, read-only audit helper. It never writes to the source dataset
or changes the published website. It exports searchable PDF text plus page images
to a CI artifact so the missing mappings can be reviewed question by question.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

import fitz
from PIL import Image
from io import BytesIO


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def page_text(pdf: fitz.Document) -> list[dict[str, Any]]:
    return [
        {"page": index + 1, "text": page.get_text("text", sort=True).strip()}
        for index, page in enumerate(pdf)
    ]


def export_exam(exam: dict[str, Any], source_root: Path, output: Path) -> dict[str, Any]:
    key = str(exam.get("exam_key") or "")
    exam_root = source_root / "exams" / key
    if not key or not exam_root.is_dir():
        raise RuntimeError(f"Missing source folder for exam key {key!r}")

    steps = exam.get("steps") or {}
    starts = (steps.get("opgaven_starts") or {}).get("evidence") or {}
    question_pages = {}
    for candidate in starts.get("candidates") or []:
        if candidate.get("accepted") and candidate.get("question_number") is not None:
            question_pages[str(candidate["question_number"])] = int(candidate.get("page_index", 0)) + 1

    analysis = (steps.get("opgaven_analyse") or {}).get("evidence") or {}
    analysis_by_number = {
        str(item.get("question_number")): item
        for item in (analysis.get("questions") or [])
    }
    answers = (steps.get("antwoorden") or {}).get("evidence") or {}
    answers_by_number = {
        str(item.get("question_number")): item
        for item in (answers.get("questions") or [])
    }
    contexts = (steps.get("snippets") or {}).get("evidence") or {}
    context_groups = contexts.get("contexts") or []

    documents = []
    for doc in exam.get("documents") or []:
        filename = str(doc.get("filename") or "")
        if not filename.lower().endswith(".pdf"):
            continue
        path = exam_root / "sources" / filename
        if not path.is_file():
            raise RuntimeError(f"Missing PDF source: {path}")
        actual_sha = sha256(path)
        expected_sha = str(doc.get("source_sha256") or "")
        if expected_sha and actual_sha != expected_sha:
            raise RuntimeError(f"SHA-256 mismatch for {filename}")

        doc_type = (doc.get("metadata") or {}).get("document_type")
        if not doc_type:
            doc_type = (
                "correctievoorschrift"
                if "-c" in filename.lower()
                else "uitwerkbijlage"
                if "-u" in filename.lower()
                else "opgaven"
            )

        pages = []
        with fitz.open(path) as pdf:
            extracted = page_text(pdf)
            for page_index, page in enumerate(pdf):
                # Page images from the actual source exam are included for visual
                # verification of diagrams, tables, graphs, and question layouts.
                if doc_type == "opgaven":
                    pix = page.get_pixmap(matrix=fitz.Matrix(1.7, 1.7), alpha=False)
                    image = Image.open(BytesIO(pix.tobytes("png"))).convert("RGB")
                    image_name = f"{key}-{doc_type}-page-{page_index + 1:02d}.jpg"
                    image_path = output / "pages" / image_name
                    image_path.parent.mkdir(parents=True, exist_ok=True)
                    image.save(image_path, format="JPEG", quality=78, optimize=True)
                    image_ref = f"pages/{image_name}"
                else:
                    image_ref = None
                pages.append({
                    **extracted[page_index],
                    "image": image_ref,
                })

        documents.append({
            "filename": filename,
            "document_type": doc_type,
            "sha256": actual_sha,
            "page_count": len(pages),
            "pages": pages,
        })

    question_numbers = sorted(
        {int(value) for value in (answers_by_number.keys() | analysis_by_number.keys()) if value.isdigit()}
    )
    questions = []
    for number in question_numbers:
        item = analysis_by_number.get(str(number)) or {}
        answer = answers_by_number.get(str(number)) or {}
        questions.append({
            "question_number": number,
            "page": question_pages.get(str(number)),
            "question_type": item.get("question_type"),
            "max_points": item.get("max_points"),
            "answer_kind": answer.get("answer_kind"),
            "answer_model": answer.get("answer_text"),
        })

    meta = exam.get("metadata") or {}
    return {
        "exam_key": key,
        "exam_id": f"{meta.get('level', 'unknown')}-{meta.get('year', 'unknown')}-t{meta.get('period', 'unknown')}",
        "level": meta.get("level"),
        "year": meta.get("year"),
        "period": meta.get("period"),
        "question_count": len(questions),
        "question_pages_from_reviewed_starts": question_pages,
        "context_groups": context_groups,
        "questions": questions,
        "documents": documents,
        "workflow_statuses": {
            name: (value or {}).get("status")
            for name, value in steps.items()
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--programme-rubric", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    dataset = json.loads(args.dataset.read_text(encoding="utf-8"))
    rubric = json.loads(args.programme_rubric.read_text(encoding="utf-8"))
    listed = {str(item.get("exam_key")) for item in rubric.get("exams", [])}
    published = [
        exam for exam in dataset.get("exams", [])
        if (exam.get("steps") or {}).get("publicatie", {}).get("status") == "complete"
        and (exam.get("steps") or {}).get("publicatie", {}).get("evidence", {}).get("published") is True
    ]
    missing = [exam for exam in published if str(exam.get("exam_key")) not in listed]
    args.output.mkdir(parents=True, exist_ok=True)

    exported = []
    for exam in sorted(missing, key=lambda x: (
        (x.get("metadata") or {}).get("year", 0),
        (x.get("metadata") or {}).get("level", ""),
        (x.get("metadata") or {}).get("period", 0),
    )):
        exported.append(export_exam(exam, args.source_root, args.output))

    report = {
        "status": "exported",
        "published_exam_count": len(published),
        "rubric_exam_count": len(listed),
        "missing_rubric_exam_count": len(missing),
        "exams": exported,
    }
    (args.output / "source-evidence.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    summary = [
        "# Ontbrekende dual-programmarubriceringen",
        "",
        f"Gepubliceerd in leerdata: {len(published)}",
        f"Reeds opgenomen in programmarubricering: {len(listed)}",
        f"Ontbrekend: {len(missing)}",
        "",
    ]
    for exam in exported:
        summary.append(
            f"- **{exam['exam_id']}** ({exam['question_count']} vragen) — "
            f"{', '.join(doc['filename'] for doc in exam['documents'])}"
        )
    (args.output / "README.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    print(json.dumps({
        "published_exam_count": len(published),
        "rubric_exam_count": len(listed),
        "missing": [
            {"exam_key": e["exam_key"], "exam_id": e["exam_id"], "question_count": e["question_count"]}
            for e in exported
        ],
        "output": str(args.output),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
