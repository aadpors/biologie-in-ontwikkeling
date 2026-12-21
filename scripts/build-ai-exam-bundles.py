#!/usr/bin/env python3
"""Build privacy-safe AI source bundles from the already-published exam dataset.

Images remain in the pinned Examenverwerker source commit; only their SHA-256,
stable URL and ordering are copied into each question bundle.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import urlparse

MAX_IMAGES_PER_QUESTION = 8
QUESTION_ID = re.compile(r"^(havo|vwo)-20[0-9]{2}-t[0-9]{1,2}-q[0-9]{1,2}$")
IMAGE_URL = re.compile(
    r"^/aadpors/biologie-in-ontwikkeling/[a-f0-9]{40}/"
    r"examenverwerker/0\.19/synced-data/(.+)$",
    re.IGNORECASE,
)


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def source_asset_path(url: str, source_root: Path) -> Path:
    parsed = urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != "raw.githubusercontent.com":
        raise ValueError(f"Niet-toegestane examenbron-URL: {url}")
    match = IMAGE_URL.match(parsed.path)
    if not match:
        raise ValueError(f"Afbeelding hoort niet bij de vastgelegde Examenverwerker-bron: {url}")
    candidate = (source_root / match.group(1)).resolve()
    root = source_root.resolve()
    if root not in candidate.parents or not candidate.is_file():
        raise FileNotFoundError(f"Bronafbeelding ontbreekt in de gecontroleerde synchronisatie: {candidate}")
    return candidate


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def image_sources_for(question: dict, group: dict, source_root: Path) -> list[dict]:
    records = []
    number = int(question["number"])
    for fragment in sorted(group.get("fragments") or [], key=lambda item: int(item.get("order") or 0)):
        question_numbers = {int(value) for value in (fragment.get("questionNumbers") or [])}
        if number not in question_numbers:
            continue
        url = str(fragment.get("imageUrl") or "")
        if not url:
            continue
        path = source_asset_path(url, source_root)
        records.append({
            "kind": "context",
            "label": "Contextfragment pagina " + str(fragment.get("pageNumber") or "?"),
            "order": int(fragment.get("order") or 0),
            "url": url,
            "sha256": sha256_file(path),
        })

    for image in sorted(question.get("questionImages") or [], key=lambda item: str(item.get("kind") or "")):
        url = str(image.get("url") or "")
        if not url:
            continue
        path = source_asset_path(url, source_root)
        records.append({
            "kind": "question",
            "label": "Vraagfragment " + str(question["number"]),
            "order": 10_000,
            "url": url,
            "sha256": sha256_file(path),
        })

    unique = []
    seen = set()
    for item in records:
        if item["url"] in seen:
            continue
        seen.add(item["url"])
        unique.append(item)
    return unique


def question_is_complete(question: dict, context: dict, images: list[dict]) -> tuple[bool, str | None]:
    question_id = str(question.get("id") or "")
    if not QUESTION_ID.fullmatch(question_id):
        return False, "invalid_question_id"
    if not context:
        return False, "context_group_missing"
    if not str(question.get("answerText") or "").strip():
        return False, "official_answer_text_missing"
    if not isinstance(question.get("maxPoints"), int) or question["maxPoints"] < 1:
        return False, "maximum_score_missing"
    if not images or not any(image["kind"] == "context" for image in images):
        return False, "context_images_missing"
    if not any(image["kind"] == "question" for image in images):
        return False, "question_image_missing"
    if len(images) > MAX_IMAGES_PER_QUESTION:
        return False, "too_many_source_images"
    if question.get("interactionType") == "meerkeuze" and not (
        question.get("correctAnswerLetters") or question.get("correctAnswerLetter")
    ):
        return False, "multiple_choice_key_missing"
    if question.get("interactionType") == "gesloten":
        correct = question.get("closedAnswerCorrectOptions")
        score_map = question.get("closedAnswerScoreMap")
        if not isinstance(correct, list) or not correct or not isinstance(score_map, list):
            return False, "closed_answer_key_missing"
    if question.get("interactionType") not in {"open", "gesloten", "meerkeuze"}:
        return False, "unknown_interaction_type"
    if not isinstance(question.get("classification"), dict):
        return False, "classification_missing"
    return True, None


def build(dataset_path: Path, source_root: Path, output_root: Path) -> dict:
    dataset = load_json(dataset_path)
    if dataset.get("schemaVersion") != "1.0":
        raise ValueError("Onbekende versie van de BioScope-examendataset")
    source_commit = str((dataset.get("source") or {}).get("commit") or "")
    if not re.fullmatch(r"[a-f0-9]{40}", source_commit):
        raise ValueError("De examendataset heeft geen controleerbare broncommit")

    questions_by_group: dict[str, list[dict]] = {}
    groups = {item["id"]: item for item in dataset.get("contextGroups") or []}
    output_questions = output_root / "questions"
    output_questions.mkdir(parents=True, exist_ok=True)
    for existing in output_questions.glob("*.json"):
        existing.unlink()

    version_seed = str(dataset.get("dataVersion") or "") + ":" + source_commit
    bundle_version = "bioscope-ai-" + hashlib.sha256(version_seed.encode("utf-8")).hexdigest()[:16]
    manifest_questions = {}
    unavailable_reasons: dict[str, int] = {}
    available = 0

    for question in sorted(dataset.get("questions") or [], key=lambda row: row["id"]):
        question_id = str(question.get("id") or "")
        group = groups.get(question.get("contextGroupId"))
        try:
            images = image_sources_for(question, group or {}, source_root) if group else []
            complete, reason = question_is_complete(question, group or {}, images)
        except (OSError, ValueError, KeyError, TypeError):
            images, complete, reason = [], False, "source_image_unavailable"

        if not complete:
            unavailable_reasons[reason or "incomplete"] = unavailable_reasons.get(reason or "incomplete", 0) + 1
            manifest_questions[question_id] = {"available": False, "reason": reason}
            continue

        exam = next((item for item in dataset.get("exams") or [] if item.get("id") == question.get("examId")), {})
        classification = question.get("classification") or {}
        bundle = {
            "schemaVersion": 1,
            "bundleVersion": bundle_version,
            "complete": True,
            "questionId": question_id,
            "exam": {
                "level": question.get("level"),
                "year": question.get("year"),
                "period": question.get("period"),
                "title": exam.get("title"),
            },
            "context": {
                "id": group.get("id"),
                "title": group.get("title"),
                "description": group.get("description") or "",
                "questionNumbers": group.get("questionNumbers") or [],
                "fragments": [
                    {
                        "title": item.get("title"),
                        "pageNumber": item.get("pageNumber"),
                        "questionNumbers": item.get("questionNumbers") or [],
                        "order": item.get("order"),
                    }
                    for item in sorted(group.get("fragments") or [], key=lambda item: int(item.get("order") or 0))
                    if int(question["number"]) in {int(value) for value in (item.get("questionNumbers") or [])}
                ],
            },
            "question": {
                "number": question.get("number"),
                "interactionType": question.get("interactionType"),
                "questionType": question.get("questionType"),
                "answerKind": question.get("answerKind"),
                "maxPoints": question.get("maxPoints"),
                "classification": {
                    "status": classification.get("status"),
                    "theme": classification.get("theme"),
                    "concept": classification.get("concept"),
                    "end": classification.get("end"),
                },
            },
            "officialAssessment": {
                "answerText": question.get("answerText"),
                "correctAnswerLetter": question.get("correctAnswerLetter"),
                "correctAnswerLetters": question.get("correctAnswerLetters") or [],
                "closedAnswerForm": question.get("closedAnswerForm"),
                "closedAnswerCorrectOptions": question.get("closedAnswerCorrectOptions") or [],
                "closedAnswerScoreMap": question.get("closedAnswerScoreMap") or [],
                "cvMaxPoints": question.get("cvMaxPoints"),
                "scoreMatch": question.get("pointsMatch"),
            },
            "imageSources": images,
            "sources": [
                {"label": item["label"], "url": item["url"]}
                for item in images
            ],
        }
        serialized = (json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        if len(serialized) > 80_000:
            manifest_questions[question_id] = {"available": False, "reason": "bundle_too_large"}
            unavailable_reasons["bundle_too_large"] = unavailable_reasons.get("bundle_too_large", 0) + 1
            continue
        filename = question_id + ".json"
        bundle_path = output_questions / filename
        bundle_path.write_bytes(serialized)
        manifest_questions[question_id] = {
            "available": True,
            "bundlePath": "questions/" + filename,
            "bundleSha256": hashlib.sha256(serialized).hexdigest(),
            "imageCount": len(images),
        }
        available += 1

    output_root.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schemaVersion": 1,
        "bundleVersion": bundle_version,
        "datasetVersion": str(dataset.get("dataVersion") or ""),
        "sourceCommit": source_commit,
        "questionCount": len(manifest_questions),
        "availableQuestionCount": available,
        "unavailableQuestionCount": len(manifest_questions) - available,
        "questions": manifest_questions,
    }
    (output_root / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    summary = {
        "bundleVersion": bundle_version,
        "questionCount": len(manifest_questions),
        "availableQuestionCount": available,
        "unavailableQuestionCount": len(manifest_questions) - available,
        "unavailableReasons": unavailable_reasons,
    }
    (output_root / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("source_root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    summary = build(args.dataset, args.source_root, args.output)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
