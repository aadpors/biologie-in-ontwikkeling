#!/usr/bin/env python3
"""Fail closed unless every published exam is represented in the full-text index."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def validate_bundle(bundle: dict[str, Any]) -> dict[str, int]:
    problems: list[str] = []
    source = bundle.get("source") or {}
    published_keys = {str(key) for key in (source.get("publishedExamKeys") or []) if str(key)}
    exams = bundle.get("exams") or []
    context_groups = bundle.get("contextGroups") or []
    questions = bundle.get("questions") or []

    if bundle.get("searchIndexVersion") != "1":
        problems.append("searchIndexVersion is not 1")
    if not str(bundle.get("dataVersion") or "").endswith("-search-v1"):
        problems.append("dataVersion does not identify the full-text search index")

    exam_keys = {str(item.get("examKey") or "") for item in exams}
    question_exam_keys = {str(item.get("examKey") or "") for item in questions}
    group_exam_keys = {str(item.get("examKey") or "") for item in context_groups}
    for label, keys in (
        ("exam records", exam_keys),
        ("question records", question_exam_keys),
        ("context groups", group_exam_keys),
    ):
        if keys != published_keys:
            missing = sorted(published_keys - keys)
            unexpected = sorted(keys - published_keys)
            problems.append(
                f"{label} do not cover the published exam inventory "
                f"(missing={missing}, unexpected={unexpected})"
            )

    question_ids = {str(item.get("id") or "") for item in questions}
    group_ids = {str(item.get("id") or "") for item in context_groups}
    if len(question_ids) != len(questions):
        problems.append("question IDs are missing or duplicated")
    if len(group_ids) != len(context_groups):
        problems.append("context-group IDs are missing or duplicated")

    for question in questions:
        question_id = str(question.get("id") or "<unknown question>")
        if not str(question.get("questionText") or "").strip():
            problems.append(f"{question_id}: selected question text is missing")
        if not str(question.get("answerText") or "").strip():
            problems.append(f"{question_id}: official CV answer text is missing")
        if not str(question.get("searchText") or "").strip():
            problems.append(f"{question_id}: full-text search field is missing or empty")
        group_id = str(question.get("contextGroupId") or "")
        if group_id not in group_ids:
            problems.append(f"{question_id}: linked context group {group_id!r} is missing")

    for group in context_groups:
        group_id = str(group.get("id") or "<unknown context group>")
        if not str(group.get("searchText") or "").strip():
            problems.append(f"{group_id}: full-text search field is missing or empty")
        if not group.get("standalone") and not str(group.get("contextText") or "").strip():
            problems.append(f"{group_id}: selected context text is missing")

    audit = ((bundle.get("audit") or {}).get("fullTextSearch") or {})
    totals = bundle.get("totals") or {}
    if audit.get("version") != "1":
        problems.append("fullTextSearch audit version is not 1")
    expected_audit_counts = {
        "questions": len(questions),
        "contextGroups": len(context_groups),
        "questionsWithoutExtractedQuestionText": 0,
    }
    for key, expected in expected_audit_counts.items():
        if audit.get(key) != expected:
            problems.append(f"fullTextSearch audit {key} is {audit.get(key)!r}; expected {expected}")
    allowed_empty_contexts = sum(
        1 for group in context_groups
        if group.get("standalone") and not str(group.get("contextText") or "").strip()
    )
    if audit.get("contextGroupsWithoutExtractedContextText") != allowed_empty_contexts:
        problems.append(
            "fullTextSearch audit contextGroupsWithoutExtractedContextText does not match "
            "the explicitly standalone context groups"
        )
    if totals.get("questionsWithSearchIndex") != len(questions):
        problems.append("totals.questionsWithSearchIndex does not cover every question")
    if totals.get("contextGroupsWithSearchIndex") != len(context_groups):
        problems.append("totals.contextGroupsWithSearchIndex does not cover every context group")

    # A published exam must have at least one indexed question. This catches a new
    # source exam that was added to the inventory but omitted from the normalized
    # question dataset before the indexer is run.
    for exam_key in sorted(published_keys):
        if not any(str(question.get("examKey") or "") == exam_key for question in questions):
            problems.append(f"{exam_key}: published exam has no indexed questions")

    if problems:
        raise ValueError("Full-text search index validation failed:\n- " + "\n- ".join(problems))

    return {
        "publishedExams": len(published_keys),
        "questionsIndexed": len(questions),
        "contextGroupsIndexed": len(context_groups),
        "standaloneGroupsWithoutContextText": allowed_empty_contexts,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="Published BioScope exercise JSON")
    args = parser.parse_args()
    bundle = json.loads(args.dataset.read_text(encoding="utf-8"))
    print(json.dumps(validate_bundle(bundle), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
