"""Prepareer een visueel, reproduceerbaar grenscontrolepakket voor menselijke review.

De module wijzigt nooit bestaande examenbestanden, opgeslagen grenzen of detectoren.
Zij vergelijkt per gestitchte afbeelding de beschikbare automatische nulmeting met
de laatst opgeslagen docentselectie en maakt een overlay met beide grenssets.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from statistics import median
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .learning import stitched_boundary_layout_features
from .stitched_visual_features import (
    boundary_visual_features,
    build_stitched_visual_index,
    close_visual_index,
)


_DOCUMENT_STEP_KEYS = {
    "opgaven": "opgaven_fragments",
    "uitwerkbijlage": "uitwerk_fragments",
    "correctievoorschrift": "cv_fragments",
    "aanvulling_correctievoorschrift": "supplement_fragments",
}
_ALLOWED_DOCUMENT_TYPES = frozenset(_DOCUMENT_STEP_KEYS)
_SAFE_LOCAL_ID = re.compile(r"^[A-Za-z0-9_-]{1,128}$")
_SAFE_ANALYSIS_STAMP = re.compile(r"^[0-9]{8}T[0-9]{12}Z$")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _visual_audit_input_signature(
    exam: dict[str, Any],
    document: dict[str, Any],
    document_type: str,
    image_hash: str,
    source_path: Path,
    metadata_path: Path,
    records: list[dict[str, Any]],
) -> str:
    """Maak een cache-identiteit van alle invoer die de visuele audit beïnvloedt.

    De hash bevat alleen de relevante examendocumenten, stitchmetadata,
    vastgelegde docentgrenzen, automatische nulmeting en grensfeedback.
    Een wijziging in één van deze onderdelen dwingt een nieuwe berekening af.
    """
    exam_id = str(exam.get("id") or "")
    step_key = _DOCUMENT_STEP_KEYS[document_type]
    evidence = (
        (exam.get("steps") or {}).get(step_key) or {}
    ).get("evidence") or {}
    relevant_stages = {
        f"fragment_boundaries:{document_type}_stitched_pixels",
    }
    if document_type == "opgaven":
        relevant_stages.add("fragment_boundaries:opgaven_stitched_context_pixels")

    relevant_feedback = []
    for record in records:
        if (
            str(record.get("exam_id") or "") != exam_id
            or str(record.get("stage") or "") not in relevant_stages
        ):
            continue
        relevant_feedback.append({
            "stage": record.get("stage"),
            "source_hash": record.get("source_hash"),
            "feedback_id": record.get("feedback_id", record.get("id")),
            "automatic": record.get("automatic"),
            "accepted": record.get("accepted"),
            "summary": record.get("summary"),
        })
    relevant_feedback.sort(key=lambda item: (
        str(item.get("stage") or ""),
        str(item.get("source_hash") or ""),
        str(item.get("feedback_id") or ""),
    ))

    def file_stat(path: Path) -> dict[str, int] | None:
        try:
            stat = path.stat()
        except OSError:
            return None
        return {"size": int(stat.st_size), "mtime_ns": int(stat.st_mtime_ns)}

    try:
        metadata_sha256 = _sha256_file(metadata_path) if metadata_path.is_file() else None
    except OSError:
        metadata_sha256 = None

    payload = {
        "cache_version": "visual-boundary-audit-v1",
        "exam_key": _stable_exam_key(exam),
        "document_type": document_type,
        "document_sha256": document.get("sha256"),
        "source_stat": file_stat(source_path),
        "image_sha256": image_hash,
        "metadata_stat": file_stat(metadata_path),
        "metadata_sha256": metadata_sha256,
        "metadata": {
            "level": (exam.get("metadata") or {}).get("level"),
            "year": (exam.get("metadata") or {}).get("year"),
            "period": (exam.get("metadata") or {}).get("period"),
        },
        "step_status": (
            (exam.get("steps") or {}).get(step_key) or {}
        ).get("status"),
        "evidence": {
            key: evidence.get(key)
            for key in (
                "stitched_reviewed",
                "stitched_selections",
                "stitched_image_sha256",
                "automatic_stitched_image_sha256",
                "boundary_baseline_image_sha256",
                "boundary_baseline_source",
                "automatic_stitched_selections",
                "boundary_overrides",
            )
        },
        "feedback": relevant_feedback,
    }
    canonical = json.dumps(
        payload, sort_keys=True, ensure_ascii=False,
        separators=(",", ":"), default=str,
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _stable_exam_key(exam: dict[str, Any]) -> str | None:
    source_hashes = sorted({
        str(document.get("sha256"))
        for document in (exam.get("documents") or [])
        if document.get("sha256")
    })
    if source_hashes:
        identity = "|".join(source_hashes)
    else:
        identity = f"{exam.get('title') or ''}\x1f{exam.get('created_at') or ''}"
        if identity == "\x1f":
            return None
    return hashlib.sha256(
        ("examenverwerker-learning-v1:" + identity).encode("utf-8")
    ).hexdigest()[:20]


def _page_matches(y: int, pages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    matches = []
    for page in pages:
        try:
            if float(page.get("top")) <= y <= float(page.get("bottom")):
                matches.append(page)
        except (TypeError, ValueError):
            continue
    return matches


def _is_white_boundary(y: int, white_rows: list[Any]) -> bool:
    return any(
        isinstance(row_range, (list, tuple))
        and len(row_range) == 2
        and _valid_white_range(row_range, y)
        for row_range in white_rows
    )


def _valid_white_range(row_range: Any, y: int) -> bool:
    try:
        return int(row_range[0]) <= y <= int(row_range[1])
    except (TypeError, ValueError):
        return False


def _draw_horizontal_boundary(
    draw: ImageDraw.ImageDraw,
    *,
    width: int,
    height: int,
    y: int,
    label: str,
    colour: tuple[int, int, int],
    dashed: bool,
    font: ImageFont.ImageFont,
) -> None:
    if dashed:
        for x in range(0, width, 18):
            draw.line((x, y, min(x + 9, width - 1), y), fill=colour, width=3)
    else:
        draw.line((0, y, width - 1, y), fill=colour, width=3)
    label_y = max(0, min(height - 16, y - 13))
    try:
        text_box = draw.textbbox((0, 0), label, font=font)
        label_width = text_box[2] - text_box[0]
    except AttributeError:
        label_width = max(30, len(label) * 7)
    draw.rectangle((3, label_y, label_width + 11, label_y + 15), fill=(255, 255, 255))
    draw.text((6, label_y + 1), label, fill=colour, font=font)


def _selection_key(selection: dict[str, Any]) -> tuple[str, tuple[int, ...]] | None:
    fragment_type = str(selection.get("type") or "")
    numbers = sorted({
        int(number) for number in (selection.get("question_numbers") or [])
        if isinstance(number, int) and not isinstance(number, bool)
    })
    if fragment_type not in {"vraag", "context"} or not numbers:
        return None
    # Vraagfragmenten worden per vraag vergeleken; contexten als volledige groep.
    if fragment_type == "vraag":
        if len(numbers) != 1:
            return None
        return fragment_type, (numbers[0],)
    return fragment_type, tuple(numbers)


def _selection_boundary_records(
    selection: dict[str, Any],
    *,
    pages: list[dict[str, Any]],
    white_rows: list[Any],
    coordinate_match: bool | None,
    boundary_kind: str,
    visual_index: dict[str, Any] | None,
) -> tuple[list[dict[str, Any]], list[tuple[int, str, tuple[int, int, int]]]]:
    try:
        top = int(selection["top"])
        bottom = int(selection["bottom"])
        if float(selection["top"]) != top or float(selection["bottom"]) != bottom:
            return [], []
    except (KeyError, TypeError, ValueError, OverflowError):
        return [], []

    fragment_type = str(selection.get("type") or "onbekend")
    numbers = sorted({
        int(number) for number in (selection.get("question_numbers") or [])
        if isinstance(number, int) and not isinstance(number, bool)
    })
    number_label = ",".join(str(number) for number in numbers) or "?"
    if boundary_kind == "automatic":
        prefix = "A"
        colours = {"top": (70, 70, 70), "bottom": (105, 105, 105)}
    else:
        prefix = "M"
        colours = (
            {"top": (0, 125, 190), "bottom": (220, 115, 0)}
            if fragment_type == "vraag"
            else {"top": (125, 65, 160), "bottom": (190, 45, 80)}
        )

    try:
        geometry = stitched_boundary_layout_features(selection, pages, white_rows)
    except (TypeError, ValueError, KeyError, IndexError):
        geometry = {}

    records = []
    drawing = []
    for edge, y in (("top", top), ("bottom", bottom)):
        matches = _page_matches(y, pages)
        page_numbers = sorted({
            int(page.get("page_number"))
            for page in matches
            if isinstance(page.get("page_number"), int)
        })
        try:
            edge_features = (
                boundary_visual_features(visual_index, y, edge)
                if visual_index is not None else {}
            )
        except (TypeError, ValueError, KeyError, IndexError):
            edge_features = {}
        records.append({
            "selection_id": str(selection.get("id") or ""),
            "fragment_type": fragment_type,
            "question_numbers": numbers,
            "edge": edge,
            "y": y,
            "page_numbers": page_numbers,
            "page_transition": len(page_numbers) > 1,
            "is_white_row": _is_white_boundary(y, white_rows),
            "coordinate_match": coordinate_match,
            "boundary_kind": boundary_kind,
            "layout_features": geometry,
            "edge_visual_features": edge_features,
            "decision": "baseline" if boundary_kind == "automatic" else "pending",
        })
        drawing.append((
            y,
            f"{prefix}{number_label} {edge}",
            colours[edge],
        ))
    return records, drawing


def _captured_baseline(
    evidence: dict[str, Any],
    image_hash: str,
    image_height: int,
) -> list[dict[str, Any]] | None:
    if (
        evidence.get("automatic_stitched_image_sha256") != image_hash
        or evidence.get("boundary_baseline_image_sha256", image_hash) != image_hash
    ):
        return None
    raw = evidence.get("automatic_stitched_selections")
    if not isinstance(raw, list):
        return None
    cleaned = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        try:
            top, bottom = int(item["top"]), int(item["bottom"])
            if float(item["top"]) != top or float(item["bottom"]) != bottom:
                continue
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not (0 <= top < bottom < image_height):
            continue
        numbers = sorted({
            int(number) for number in (item.get("question_numbers") or [])
            if isinstance(number, int) and not isinstance(number, bool)
        })
        if item.get("type") not in {"vraag", "context"} or not numbers:
            continue
        cleaned.append({
            "id": str(item.get("id") or ""),
            "type": item["type"],
            "top": top,
            "bottom": bottom,
            "question_numbers": numbers,
            "layout_features": item.get("layout_features") or {},
            "start_layout_features": item.get("start_layout_features") or {},
            "end_layout_features": item.get("end_layout_features") or {},
        })
    return cleaned


def _historical_feedback_baseline(
    exam_key: str,
    local_exam_id: str,
    document_type: str,
    image_hash: str,
    feedback_records: list[dict[str, Any]],
    manual_selections: list[dict[str, Any]],
    source_document_hash: str | None = None,
) -> list[dict[str, Any]]:
    """Herstel oude automatische grenzen die exact door de eindselectie worden bevestigd.

    De voorkeur gaat altijd uit naar records met de hash van de gestitchte
    afbeelding. Oudere exports gebruikten soms de bron-PDF-hash. Die is alleen
    bruikbaar wanneer de aanroeper óók heeft vastgesteld dat de huidige lange
    afbeelding exact dezelfde hash heeft als de opgeslagen docentselectie.
    In beide gevallen moeten de bewaarde offsets de actuele handmatige
    eindgrenzen exact reconstrueren; anders wordt het voorbeeld verworpen.
    """
    stages = [
        f"fragment_boundaries:{document_type}_stitched_pixels",
    ]
    if document_type == "opgaven":
        stages.append("fragment_boundaries:opgaven_stitched_context_pixels")

    latest_by_stage: dict[str, tuple[tuple[int, int, str, str], dict[str, Any]]] = {}
    for index, record in enumerate(feedback_records):
        if not isinstance(record, dict):
            continue
        record_exam_key = str(record.get("exam_key") or "")
        record_exam_id = str(record.get("exam_id") or "")
        if record_exam_key:
            if record_exam_key != exam_key:
                continue
        elif record_exam_id != local_exam_id:
            continue
        record_hash = str(record.get("source_sha256") or record.get("source_hash") or "")
        if not image_hash:
            continue
        if record_hash == image_hash:
            hash_match_priority = 2
        elif source_document_hash and record_hash == source_document_hash:
            # Deze fallback is alleen veilig omdat de aanroeper de actuele
            # stitchhash al tegen de opgeslagen evidence heeft geverifieerd.
            hash_match_priority = 1
        else:
            continue
        stage = str(record.get("stage") or "")
        if stage not in stages:
            continue
        try:
            revision = int(record.get("revision", record.get("feedback_id", record.get("id", index))) or index)
        except (TypeError, ValueError):
            revision = index
        rank = (
            hash_match_priority,
            revision,
            str(record.get("reviewed_at") or record.get("created_at") or ""),
            str(record.get("record_key") or ""),
        )
        if stage not in latest_by_stage or rank >= latest_by_stage[stage][0]:
            latest_by_stage[stage] = (rank, record)

    manual_by_key = {
        key: item
        for item in manual_selections
        if (key := _selection_key(item)) is not None
    }
    baseline_by_key: dict[tuple[str, tuple[int, ...]], dict[str, Any]] = {}

    for stage, (_, record) in latest_by_stage.items():
        is_context = stage.endswith("_context_pixels")
        accepted_by_key: dict[tuple[str, tuple[int, ...]], dict[str, Any]] = {}
        for example in (record.get("accepted") or {}).get("examples", []):
            if not isinstance(example, dict):
                continue
            if is_context:
                candidate = {
                    "type": "context",
                    "question_numbers": example.get("question_numbers") or [],
                }
            else:
                number = example.get("question_number")
                candidate = {
                    "type": "vraag",
                    "question_numbers": [number] if isinstance(number, int) and not isinstance(number, bool) else [],
                }
            key = _selection_key(candidate)
            if key is not None:
                accepted_by_key[key] = example

        for example in (record.get("automatic") or {}).get("examples", []):
            if not isinstance(example, dict):
                continue
            if is_context:
                candidate = {
                    "id": "",
                    "type": "context",
                    "question_numbers": example.get("question_numbers") or [],
                }
            else:
                number = example.get("question_number")
                candidate = {
                    "id": "",
                    "type": "vraag",
                    "question_numbers": [number] if isinstance(number, int) and not isinstance(number, bool) else [],
                }
            key = _selection_key(candidate)
            if key is None:
                continue
            accepted = accepted_by_key.get(key)
            manual = manual_by_key.get(key)
            if accepted is None or manual is None:
                continue
            try:
                automatic_top = int(example["top"])
                automatic_bottom = int(example["bottom"])
                top_offset = accepted["start_offset"]
                bottom_offset = accepted["end_offset"]
                if (
                    isinstance(top_offset, bool) or not isinstance(top_offset, (int, float))
                    or isinstance(bottom_offset, bool) or not isinstance(bottom_offset, (int, float))
                ):
                    continue
                if (
                    automatic_top + top_offset != int(manual["top"])
                    or automatic_bottom + bottom_offset != int(manual["bottom"])
                ):
                    continue
            except (KeyError, TypeError, ValueError, OverflowError):
                continue

            baseline_by_key[key] = {
                "id": f"historical-{key[0]}-{'-'.join(map(str, key[1]))}",
                "type": key[0],
                "top": automatic_top,
                "bottom": automatic_bottom,
                "question_numbers": list(key[1]),
                "layout_features": {},
                "start_layout_features": {},
                "end_layout_features": {},
            }

    baseline = list(baseline_by_key.values())
    baseline.sort(key=lambda item: (item["top"], item["bottom"], item["type"]))
    return baseline

def _selection_page_signature(
    selection: dict[str, Any],
    pages: list[dict[str, Any]],
) -> dict[str, list[int]] | None:
    """Return the source-page assignment of both edges, or None if unverifiable."""
    try:
        top = int(selection["top"])
        bottom = int(selection["bottom"])
        if float(selection["top"]) != top or float(selection["bottom"]) != bottom:
            return None
    except (KeyError, TypeError, ValueError, OverflowError):
        return None

    signature: dict[str, list[int]] = {}
    for edge, y in (("top", top), ("bottom", bottom)):
        page_numbers = sorted({
            int(page.get("page_number"))
            for page in _page_matches(y, pages)
            if isinstance(page.get("page_number"), int)
            and not isinstance(page.get("page_number"), bool)
        })
        if not page_numbers:
            return None
        signature[edge] = page_numbers
    return signature


def _compare_selections(
    automatic: list[dict[str, Any]],
    manual: list[dict[str, Any]],
    *,
    pages: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Pair exact fragment keys; when page metadata is supplied, require equal page assignments.

    A pair is not pixel-comparable when either boundary cannot be assigned
    to a source page or when the automatic and teacher boundaries belong to
    different source pages. This prevents a visually similar group on an
    adjacent page from being treated as a valid pixel-offset example.
    """
    automatic_by_key = {
        key: item
        for item in automatic
        if (key := _selection_key(item)) is not None
    }
    details = []
    page_mismatch_details = []
    start_offsets = []
    end_offsets = []
    page_mismatch_count = 0
    page_unverified_count = 0
    for item in manual:
        key = _selection_key(item)
        if key is None:
            continue
        baseline = automatic_by_key.get(key)
        if baseline is None:
            continue

        if pages is not None:
            automatic_pages = _selection_page_signature(baseline, pages)
            manual_pages = _selection_page_signature(item, pages)
            if automatic_pages is None or manual_pages is None:
                page_unverified_count += 1
                continue
            if automatic_pages != manual_pages:
                page_mismatch_count += 1
                page_mismatch_details.append({
                    "fragment_type": key[0],
                    "question_numbers": list(key[1]),
                    "automatic_pages": automatic_pages,
                    "manual_pages": manual_pages,
                })
                continue

        start = int(item["top"]) - int(baseline["top"])
        end = int(item["bottom"]) - int(baseline["bottom"])
        start_offsets.append(start)
        end_offsets.append(end)
        details.append({
            "fragment_type": key[0],
            "question_numbers": list(key[1]),
            "automatic_top": int(baseline["top"]),
            "manual_top": int(item["top"]),
            "top_delta_pixels": start,
            "automatic_bottom": int(baseline["bottom"]),
            "manual_bottom": int(item["bottom"]),
            "bottom_delta_pixels": end,
        })
    return {
        "automatic_fragment_count": len(automatic),
        "manual_fragment_count": len(manual),
        "matched_fragment_count": len(details),
        "unmatched_manual_fragment_count": max(0, len(manual) - len(details)),
        "page_match_mode": "checked" if pages is not None else "not_checked",
        "page_mismatch_fragment_count": page_mismatch_count,
        "page_unverified_fragment_count": page_unverified_count,
        "page_mismatch_details": page_mismatch_details,
        "median_top_delta_pixels": median(start_offsets) if start_offsets else None,
        "median_bottom_delta_pixels": median(end_offsets) if end_offsets else None,
        "details": details,
    }


def build_visual_boundary_audit(
    exams: list[dict[str, Any]],
    data_root: Path,
    analysis_root: Path,
    analysis_stamp: str,
    feedback_records: list[dict[str, Any]] | None = None,
    previous_audit: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Vergelijk per stitched afbeelding de automatische baseline en de laatste docentgrenzen.

    Voorrang: exacte, met de afbeelding opgeslagen nulmeting; daarna historische
    feedback waarvan de bewaarde correctie-offsets de huidige handmatige
    eindgrenzen exact bevestigen. Er wordt nooit achteraf een automatische
    nulmeting met de huidige detector gereconstrueerd.
    """
    if not _SAFE_ANALYSIS_STAMP.fullmatch(analysis_stamp):
        raise ValueError("De analysetijdstempel heeft een ongeldig formaat.")

    data_root = Path(data_root).resolve()
    analysis_root = Path(analysis_root).resolve()
    analysis_root.mkdir(parents=True, exist_ok=True)
    records = feedback_records or []
    previous_items = {
        (str(item.get("exam_key") or ""), str(item.get("document_type") or "")): item
        for item in ((previous_audit or {}).get("items") or [])
        if isinstance(item, dict)
    }

    items: list[dict[str, Any]] = []
    missing_images: list[dict[str, Any]] = []
    total_boundaries = 0
    overlay_count = 0
    reused_image_count = 0
    stale_image_count = 0
    unverified_coordinate_image_count = 0
    reviewed_image_count = 0
    captured_baseline_count = 0
    historical_baseline_count = 0
    reconstructed_baseline_count = 0
    compared_image_count = 0
    page_mismatch_fragment_count = 0
    page_unverified_fragment_count = 0
    all_start_offsets: list[int] = []
    all_end_offsets: list[int] = []

    for exam in exams:
        local_id = str(exam.get("id") or "")
        if not _SAFE_LOCAL_ID.fullmatch(local_id):
            continue
        exam_root = (data_root / "exams" / local_id).resolve()
        exams_root = (data_root / "exams").resolve()
        if exams_root not in exam_root.parents or not exam_root.is_dir():
            continue
        exam_key = _stable_exam_key(exam)
        if not exam_key:
            continue

        metadata = exam.get("metadata") or {}
        document_types = metadata.get("document_types") or {}
        seen_types: set[str] = set()

        for document in (exam.get("documents") or []):
            filename = str(document.get("filename") or "")
            document_type = document_types.get(filename) or (
                (document.get("metadata") or {}).get("document_type")
            )
            if document_type not in _ALLOWED_DOCUMENT_TYPES or document_type in seen_types:
                continue
            seen_types.add(document_type)

            relative_image = Path("derived") / f"{document_type}_stitched" / "exam-long.png"
            image_path = (exam_root / relative_image).resolve()
            if exam_root not in image_path.parents:
                continue
            if not image_path.is_file():
                missing_images.append({
                    "exam_key": exam_key,
                    "document_type": document_type,
                    "status": "missing_image",
                })
                continue

            source_relative = str(document.get("relative_path") or "")
            source_path = (data_root / source_relative).resolve()
            source_available = (
                bool(source_relative)
                and exam_root in source_path.parents
                and source_path.is_file()
            )
            metadata_path = image_path.with_name("exam-long.metadata.json")
            stitched_metadata: dict[str, Any] = {}
            metadata_available = False
            if metadata_path.is_file():
                try:
                    parsed = json.loads(metadata_path.read_text(encoding="utf-8"))
                    if isinstance(parsed, dict):
                        stitched_metadata = parsed
                        metadata_available = True
                except (OSError, UnicodeDecodeError, ValueError, TypeError):
                    metadata_available = False

            nested_metadata = stitched_metadata.get("metadata") or {}
            pages = nested_metadata.get("pages") or []
            white_rows = stitched_metadata.get("white_row_ranges") or []
            try:
                image_hash = _sha256_file(image_path)
            except OSError:
                missing_images.append({
                    "exam_key": exam_key,
                    "document_type": document_type,
                    "status": "image_unreadable",
                })
                continue

            step_key = _DOCUMENT_STEP_KEYS[document_type]
            step = (exam.get("steps") or {}).get(step_key) or {}
            evidence = step.get("evidence") or {}
            # Werk uitsluitend op kopieën: de visuele annotaties hieronder
            # horen bij dit rapport en mogen de workflow-evidence van de
            # aangeroepen examenrecords niet in-place wijzigen.
            manual_selections = [
                dict(item) for item in (evidence.get("stitched_selections") or [])
                if isinstance(item, dict)
            ]
            stored_image_hash = str(evidence.get("stitched_image_sha256") or "")
            coordinate_match: bool | None = (
                image_hash == stored_image_hash if stored_image_hash else None
            )
            input_signature = _visual_audit_input_signature(
                exam, document, document_type, image_hash,
                source_path, metadata_path, records,
            )

            # Hergebruik de vorige visuele uitkomst wanneer alle relevante
            # invoer gelijk is. Ook de overlay wordt naar de nieuwe rapport-
            # tijdstempel gekopieerd, zodat elk bewaard rapport zelfstandig
            # zijn visuele bewijsstukken behoudt.
            cached_item = previous_items.get((exam_key, document_type))
            cache_reusable = (
                isinstance(cached_item, dict)
                and cached_item.get("analysis_input_signature") == input_signature
            )
            cached_overlay_name = str(
                cached_item.get("overlay_filename") or ""
            ) if cache_reusable else ""
            if cache_reusable and cached_overlay_name:
                old_overlay = (analysis_root / cached_overlay_name).resolve()
                if (
                    old_overlay.parent != analysis_root
                    or not old_overlay.is_file()
                ):
                    cache_reusable = False

            if cache_reusable:
                reused_item = dict(cached_item)
                reused_item["analysis_input_signature"] = input_signature
                if cached_overlay_name:
                    new_overlay_name = (
                        f"analysis-{analysis_stamp}-boundary-{exam_key}-{document_type}.png"
                    )
                    new_overlay = analysis_root / new_overlay_name
                    try:
                        shutil.copyfile(old_overlay, new_overlay)
                    except OSError:
                        cache_reusable = False
                    else:
                        reused_item["overlay_filename"] = new_overlay_name
                        reused_item["overlay_sha256"] = (
                            reused_item.get("overlay_sha256")
                            or _sha256_file(new_overlay)
                        )

            if cache_reusable:
                reused_image_count += 1
                items.append(reused_item)
                total_boundaries += len(reused_item.get("boundaries") or [])
                if reused_item.get("overlay_filename"):
                    overlay_count += 1
                if reused_item.get("coordinate_match") is False:
                    stale_image_count += 1
                elif (
                    reused_item.get("coordinate_match") is None
                    and int(reused_item.get("manual_fragment_count") or 0) > 0
                ):
                    unverified_coordinate_image_count += 1
                if (
                    reused_item.get("review_status") == "reviewed"
                    and reused_item.get("coordinate_match") is True
                    and reused_item.get("metadata_dimensions_match") is True
                ):
                    reviewed_image_count += 1
                baseline = reused_item.get("boundary_baseline_source")
                if baseline == "captured_displayed_proposal":
                    captured_baseline_count += 1
                elif baseline == "historical_review_feedback_verified":
                    historical_baseline_count += 1
                elif baseline == "reconstructed_current_detector":
                    reconstructed_baseline_count += 1
                comparison = reused_item.get("comparison") or {}
                if int(comparison.get("matched_fragment_count") or 0) > 0:
                    compared_image_count += 1
                page_mismatch_fragment_count += int(
                    comparison.get("page_mismatch_fragment_count") or 0
                )
                page_unverified_fragment_count += int(
                    comparison.get("page_unverified_fragment_count") or 0
                )
                for detail in comparison.get("details") or []:
                    if not isinstance(detail, dict):
                        continue
                    if isinstance(detail.get("top_delta_pixels"), (int, float)):
                        all_start_offsets.append(detail["top_delta_pixels"])
                    if isinstance(detail.get("bottom_delta_pixels"), (int, float)):
                        all_end_offsets.append(detail["bottom_delta_pixels"])
                continue

            if coordinate_match is False:
                stale_image_count += 1
            elif coordinate_match is None and manual_selections:
                unverified_coordinate_image_count += 1

            review_complete = (
                step.get("status") == "complete"
                and evidence.get("stitched_reviewed") is True
            )
            image_width = 0
            image_height = 0
            metadata_dimensions_match = False
            pages_for_review: list[dict[str, Any]] = []
            white_rows_for_review: list[Any] = []
            manual_boundaries: list[dict[str, Any]] = []
            automatic_boundaries: list[dict[str, Any]] = []
            manual_drawing: list[tuple[int, str, tuple[int, int, int]]] = []
            automatic_drawing: list[tuple[int, str, tuple[int, int, int]]] = []
            visual_index = None
            baseline_source = "missing"
            automatic_selections: list[dict[str, Any]] = []
            comparison: dict[str, Any] = _compare_selections([], manual_selections)
            overlay_filename = None
            overlay_hash = None

            image = None
            try:
                with Image.open(image_path) as source:
                    image_width, image_height = source.size
                    image = source.convert("RGB")
                try:
                    metadata_dimensions_match = (
                        int(nested_metadata.get("width")) == image_width
                        and int(nested_metadata.get("height")) == image_height
                    )
                except (TypeError, ValueError):
                    metadata_dimensions_match = False
                pages_for_review = pages if metadata_dimensions_match else []
                white_rows_for_review = white_rows if metadata_dimensions_match else []
                if review_complete and coordinate_match is True and metadata_dimensions_match:
                    reviewed_image_count += 1
                manual_selections = [
                    item for item in manual_selections
                    if isinstance(item.get("top"), (int, float))
                    and isinstance(item.get("bottom"), (int, float))
                    and 0 <= float(item["top"]) < float(item["bottom"]) < image_height
                    and float(item["top"]).is_integer()
                    and float(item["bottom"]).is_integer()
                ]

                if metadata_dimensions_match and source_available:
                    try:
                        visual_index = build_stitched_visual_index(
                            source_path, image_path, pages_for_review,
                            white_rows_for_review, render_scale=1.25,
                        )
                    except (OSError, ValueError, RuntimeError):
                        visual_index = None

                if (
                    evidence.get("automatic_stitched_image_sha256") == image_hash
                    and evidence.get("boundary_baseline_image_sha256", image_hash) == image_hash
                    and isinstance(evidence.get("automatic_stitched_selections"), list)
                ):
                    automatic_selections = [
                        dict(item) for item in evidence["automatic_stitched_selections"]
                        if isinstance(item, dict)
                    ]
                    baseline_source = str(
                        evidence.get("boundary_baseline_source") or "captured_displayed_proposal"
                    )
                    captured_baseline_count += 1
                elif coordinate_match is True:
                    source_document_hash = ""
                    if source_available:
                        try:
                            candidate_source_hash = _sha256_file(source_path)
                        except OSError:
                            candidate_source_hash = ""
                        if candidate_source_hash == str(document.get("sha256") or ""):
                            source_document_hash = candidate_source_hash
                    automatic_selections = _historical_feedback_baseline(
                        exam_key,
                        local_id,
                        document_type,
                        image_hash,
                        records,
                        manual_selections,
                        source_document_hash=source_document_hash,
                    )
                    if automatic_selections:
                        baseline_source = "historical_review_feedback_verified"
                        historical_baseline_count += 1

                # Bereken voor beide grenssets dezelfde visuele kenmerken op
                # exact de huidige afbeelding. Deze metadata bevat uitsluitend
                # categorieën; geen PDF-tekst wordt geëxporteerd.
                for selection in [*automatic_selections, *manual_selections]:
                    if not isinstance(selection, dict):
                        continue
                    if pages_for_review:
                        try:
                            selection["layout_features"] = stitched_boundary_layout_features(
                                selection, pages_for_review, white_rows_for_review
                            )
                        except (TypeError, ValueError, KeyError, IndexError):
                            selection["layout_features"] = {}
                    if visual_index is not None:
                        try:
                            selection["start_layout_features"] = boundary_visual_features(
                                visual_index, selection["top"], "top"
                            )
                            selection["end_layout_features"] = boundary_visual_features(
                                visual_index, selection["bottom"], "bottom"
                            )
                        except (TypeError, ValueError, KeyError, IndexError):
                            selection["start_layout_features"] = {}
                            selection["end_layout_features"] = {}

                automatic_selections = [
                    item for item in automatic_selections
                    if isinstance(item, dict)
                    and isinstance(item.get("top"), (int, float))
                    and isinstance(item.get("bottom"), (int, float))
                    and 0 <= float(item["top"]) < float(item["bottom"]) < image_height
                    and float(item["top"]).is_integer()
                    and float(item["bottom"]).is_integer()
                ]
                comparison = _compare_selections(automatic_selections, manual_selections, pages=pages_for_review)
                page_mismatch_fragment_count += comparison["page_mismatch_fragment_count"]
                page_unverified_fragment_count += comparison["page_unverified_fragment_count"]
                all_start_offsets.extend(
                    item["top_delta_pixels"] for item in comparison["details"]
                )
                all_end_offsets.extend(
                    item["bottom_delta_pixels"] for item in comparison["details"]
                )
                if comparison["matched_fragment_count"]:
                    compared_image_count += 1

                for selection in automatic_selections:
                    records_for_edge, lines = _selection_boundary_records(
                        selection,
                        pages=pages_for_review,
                        white_rows=white_rows_for_review,
                        coordinate_match=True if baseline_source != "reconstructed_current_detector" else None,
                        boundary_kind="automatic",
                        visual_index=visual_index,
                    )
                    automatic_boundaries.extend(records_for_edge)
                    automatic_drawing.extend(lines)

                comparison_index = {
                    (item["fragment_type"], tuple(item["question_numbers"])): item
                    for item in comparison["details"]
                }
                for selection in manual_selections:
                    records_for_edge, lines = _selection_boundary_records(
                        selection,
                        pages=pages_for_review,
                        white_rows=white_rows_for_review,
                        coordinate_match=coordinate_match,
                        boundary_kind="manual",
                        visual_index=visual_index,
                    )
                    key = _selection_key(selection)
                    paired = comparison_index.get(key) if key else None
                    if paired:
                        for boundary in records_for_edge:
                            is_top = boundary["edge"] == "top"
                            boundary["automatic_y"] = (
                                paired["automatic_top"] if is_top else paired["automatic_bottom"]
                            )
                            boundary["delta_pixels"] = (
                                paired["top_delta_pixels"] if is_top else paired["bottom_delta_pixels"]
                            )
                            boundary["baseline_source"] = baseline_source
                    manual_boundaries.extend(records_for_edge)
                    manual_drawing.extend(lines)

                overlay_count_for_image = bool(automatic_drawing or manual_drawing)
                if overlay_count_for_image:
                    overlay_filename = (
                        f"analysis-{analysis_stamp}-boundary-{exam_key}-{document_type}.png"
                    )
                    overlay_path = analysis_root / overlay_filename
                    font = ImageFont.load_default()
                    painter = ImageDraw.Draw(image)
                    for y, label, colour in automatic_drawing:
                        _draw_horizontal_boundary(
                            painter, width=image_width, height=image_height, y=y,
                            label=label, colour=colour, dashed=True, font=font,
                        )
                    for y, label, colour in manual_drawing:
                        _draw_horizontal_boundary(
                            painter, width=image_width, height=image_height, y=y,
                            label=label, colour=colour, dashed=coordinate_match is not True,
                            font=font,
                        )
                    temporary_path = overlay_path.with_name(overlay_path.name + ".tmp")
                    try:
                        image.save(temporary_path, format="PNG", optimize=True)
                        temporary_path.replace(overlay_path)
                    finally:
                        temporary_path.unlink(missing_ok=True)
                    overlay_hash = _sha256_file(overlay_path)
                    overlay_count += 1
            except (OSError, ValueError, RuntimeError):
                image_width = 0
                image_height = 0
                overlay_filename = None
                overlay_hash = None
            finally:
                if visual_index is not None:
                    close_visual_index(visual_index)

            total_boundaries += len(manual_boundaries)
            if coordinate_match is False:
                review_status = "stale_coordinates"
            elif coordinate_match is None and manual_selections:
                review_status = "coordinates_unverified"
            elif not metadata_available:
                review_status = "metadata_unavailable"
            elif not metadata_dimensions_match:
                review_status = "metadata_image_mismatch"
            elif not manual_selections:
                review_status = "no_saved_boundaries"
            elif review_complete:
                review_status = "reviewed"
            else:
                review_status = "draft"

            items.append({
                "exam_key": exam_key,
                "level": metadata.get("level"),
                "year": metadata.get("year"),
                "period": metadata.get("period"),
                "document_type": document_type,
                "image_path": (
                    f"exams/{exam_key}/derived/{document_type}_stitched/exam-long.png"
                ),
                "image_sha256": image_hash,
                "image_width": image_width,
                "image_height": image_height,
                "metadata_available": metadata_available,
                "metadata_dimensions_match": metadata_dimensions_match,
                "page_count": len(pages_for_review),
                "review_status": review_status,
                "coordinate_match": coordinate_match,
                "boundary_baseline_source": baseline_source,
                "automatic_fragment_count": len(automatic_selections),
                "manual_fragment_count": len(manual_selections),
                "comparison": comparison,
                "automatic_boundaries": automatic_boundaries,
                "boundaries": manual_boundaries,
                "overlay_filename": overlay_filename,
                "overlay_sha256": overlay_hash,
                "analysis_input_signature": input_signature,
            })
            if image is not None:
                image.close()

    return {
        "schema_version": "1.1",
        "purpose": "comparison_of_automatic_and_latest_teacher_stitched_boundaries",
        "image_count": len(items),
        "overlay_count": overlay_count,
        "reused_image_count": reused_image_count,
        "recomputed_image_count": max(0, len(items) - reused_image_count),
        "boundary_count": total_boundaries,
        "compared_image_count": compared_image_count,
        "page_mismatch_fragment_count": page_mismatch_fragment_count,
        "page_unverified_fragment_count": page_unverified_fragment_count,
        "captured_baseline_count": captured_baseline_count,
        "historical_baseline_count": historical_baseline_count,
        "reconstructed_baseline_count": reconstructed_baseline_count,
        "median_top_delta_pixels": median(all_start_offsets) if all_start_offsets else None,
        "median_bottom_delta_pixels": median(all_end_offsets) if all_end_offsets else None,
        "stale_coordinate_image_count": stale_image_count,
        "unverified_coordinate_image_count": unverified_coordinate_image_count,
        "reviewed_image_count": reviewed_image_count,
        "missing_image_count": len(missing_images),
        "items": items,
        "missing_images": missing_images,
        "review_instructions": {
            "decision_values": ["te_hoog", "te_laag", "correct"],
            "top_boundary": {
                "te_hoog": "De lijn staat boven het begin van de benodigde inhoud en neemt onnodige witruimte mee.",
                "te_laag": "De lijn snijdt in de eerste benodigde tekst, afbeelding of andere inhoud af.",
            },
            "bottom_boundary": {
                "te_hoog": "De lijn snijdt de laatste benodigde tekst, afbeelding of andere inhoud af.",
                "te_laag": "De lijn staat onder het einde van de benodigde inhoud en neemt onnodige witruimte mee.",
            },
            "layout_rule": (
                "Vergelijk eerst de bovenrand met bovenranden en de onderrand met onderranden. "
                "Gebruik de visuele kenmerken van witstroken, kaders, lijnen, koppen en "
                "herhaalde headers/footers om vergelijkbare grenssituaties te groeperen."
            ),
            "minimum_evidence_per_layout": {
                "corrections": 5,
                "independent_exams": 3,
            },
            "automatic_detector_changes": False,
            "teacher_decisions_are_authoritative": True,
        },
        "policy": {
            "local_exam_ids_excluded": True,
            "absolute_local_paths_excluded": True,
            "source_filenames_excluded": True,
            "question_and_answer_text_excluded": True,
            "source_images_are_never_modified": True,
            "stored_boundaries_are_never_modified": True,
            "automatic_detector_changes": False,
            "human_review_required": True,
        },
    }
