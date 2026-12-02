"""Prepareer een visueel, reproduceerbaar grenscontrolepakket voor menselijke review.

De module wijzigt nooit bestaande examenbestanden, opgeslagen grenzen of detectoren.
Zij maakt alleen afgeleide overlay-afbeeldingen en een privacybewuste inventaris.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from .learning import stitched_boundary_layout_features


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
    """Bereken de hash in blokken zodat ook grote lange afbeeldingen beheersbaar blijven."""
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _stable_exam_key(exam: dict[str, Any]) -> str | None:
    """Maak dezelfde stabiele, bronhash-gebaseerde sleutel als de leerdata-export."""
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
    """Koppel een pixelrij aan de pagina('s) waarvan de stitched-band haar bevat."""
    matches = []
    for page in pages:
        try:
            top = float(page.get("top"))
            bottom = float(page.get("bottom"))
            if top <= y <= bottom:
                matches.append(page)
        except (TypeError, ValueError):
            continue
    return matches


def _is_white_boundary(y: int, white_rows: list[Any]) -> bool:
    """Controleer of de opgeslagen grens op een bekende volledig witte rij ligt."""
    for row_range in white_rows:
        if not isinstance(row_range, (list, tuple)) or len(row_range) != 2:
            continue
        try:
            if int(row_range[0]) <= y <= int(row_range[1]):
                return True
        except (TypeError, ValueError):
            continue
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
    """Teken een grenslijn en een klein label zonder de bronafbeelding te wijzigen."""
    if dashed:
        # Een gestippelde lijn waarschuwt dat de opgeslagen pixelcoördinaten
        # niet meer overeenkomen met de huidige afbeelding.
        for x in range(0, width, 18):
            draw.line((x, y, min(x + 9, width - 1), y), fill=colour, width=3)
    else:
        draw.line((0, y, width - 1, y), fill=colour, width=3)

    label_y = max(0, min(height - 16, y - 13))
    try:
        text_box = draw.textbbox((0, 0), label, font=font)
        label_width = text_box[2] - text_box[0]
    except AttributeError:  # Pillow-versies zonder textbbox
        label_width = max(30, len(label) * 7)
    draw.rectangle((3, label_y, label_width + 11, label_y + 15), fill=(255, 255, 255))
    draw.text((6, label_y + 1), label, fill=colour, font=font)


def _selection_boundaries(
    selection: dict[str, Any],
    *,
    pages: list[dict[str, Any]],
    white_rows: list[Any],
    layout_features: dict[str, Any],
    coordinate_match: bool | None,
) -> tuple[list[dict[str, Any]], list[tuple[int, str, tuple[int, int, int]]]]:
    """Zet een opgeslagen selectie om in twee expliciete, nog te beoordelen grenzen."""
    try:
        top = int(selection["top"])
        bottom = int(selection["bottom"])
        if float(selection["top"]) != top or float(selection["bottom"]) != bottom:
            return [], []
    except (KeyError, TypeError, ValueError, OverflowError):
        return [], []

    fragment_type = str(selection.get("type") or "onbekend")
    numbers = sorted({
        int(number)
        for number in (selection.get("question_numbers") or [])
        if isinstance(number, int) and not isinstance(number, bool)
    })
    question_label = ",".join(str(number) for number in numbers) or "?"
    prefix = "C" if fragment_type == "context" else "V"
    base_label = f"{prefix}{question_label}"
    colours = (
        {"top": (0, 125, 190), "bottom": (220, 115, 0)}
        if fragment_type == "vraag"
        else {"top": (125, 65, 160), "bottom": (190, 45, 80)}
    )

    records: list[dict[str, Any]] = []
    drawing: list[tuple[int, str, tuple[int, int, int]]] = []
    for edge, y in (("top", top), ("bottom", bottom)):
        matches = _page_matches(y, pages)
        page_numbers = sorted({
            int(page.get("page_number"))
            for page in matches
            if isinstance(page.get("page_number"), int)
        })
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
            "layout_features": layout_features,
            "decision": "pending",
        })
        drawing.append((y, f"{base_label} {edge}", colours[edge]))
    return records, drawing


def build_visual_boundary_audit(
    exams: list[dict[str, Any]],
    data_root: Path,
    analysis_root: Path,
    analysis_stamp: str,
) -> dict[str, Any]:
    """Maak overlays en een auditinventaris van alle aanwezige stitched examenafbeeldingen.

    Alleen reeds opgeslagen selecties worden getekend. Automatische voorstellen
    worden niet als docentbeslissingen gepresenteerd. Bij een afwijkende
    afbeeldingshash worden lijnen gestippeld en als verouderde coördinaten
    gemarkeerd; zij worden nooit stilzwijgend opnieuw uitgelijnd.
    """
    if not _SAFE_ANALYSIS_STAMP.fullmatch(analysis_stamp):
        raise ValueError("De analysetijdstempel heeft een ongeldig formaat.")

    data_root = Path(data_root).resolve()
    analysis_root = Path(analysis_root).resolve()
    analysis_root.mkdir(parents=True, exist_ok=True)

    items: list[dict[str, Any]] = []
    missing_images: list[dict[str, Any]] = []
    total_boundaries = 0
    overlay_count = 0
    stale_image_count = 0
    unverified_coordinate_image_count = 0
    reviewed_image_count = 0

    for exam in exams:
        local_id = str(exam.get("id") or "")
        if not _SAFE_LOCAL_ID.fullmatch(local_id):
            # Een onbekende lokale sleutel mag nooit als padcomponent worden gebruikt.
            continue
        exam_root = (data_root / "exams" / local_id).resolve()
        if data_root / "exams" not in exam_root.parents or not exam_root.is_dir():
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

            relative_image = (
                Path("derived") / f"{document_type}_stitched" / "exam-long.png"
            )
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
            selections = evidence.get("stitched_selections") or []
            selections = [
                selection for selection in selections
                if isinstance(selection, dict)
            ]
            stored_image_hash = str(evidence.get("stitched_image_sha256") or "")
            coordinate_match: bool | None = (
                image_hash == stored_image_hash if stored_image_hash else None
            )
            if coordinate_match is False:
                stale_image_count += 1
            elif coordinate_match is None and selections:
                # Zonder opgeslagen afbeeldingshash is niet te bewijzen dat de
                # pixelcoördinaten nog bij deze render horen. Teken ze daarom
                # gestippeld en behandel ze niet als gevalideerde grenzen.
                unverified_coordinate_image_count += 1

            review_complete = (
                step.get("status") == "complete"
                and evidence.get("stitched_reviewed") is True
            )
            boundaries: list[dict[str, Any]] = []
            drawing: list[tuple[int, str, tuple[int, int, int]]] = []
            image_width = 0
            image_height = 0
            metadata_dimensions_match = False
            pages_for_review: list[dict[str, Any]] = []
            white_rows_for_review: list[Any] = []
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
                # Paginageometrie en witte rijen zijn alleen betrouwbaar als
                # de metadata aantoonbaar bij exact deze afbeeldingsafmetingen hoort.
                pages_for_review = pages if metadata_dimensions_match else []
                white_rows_for_review = white_rows if metadata_dimensions_match else []
                if review_complete and coordinate_match is True and metadata_dimensions_match:
                    reviewed_image_count += 1

                for selection in selections:
                    try:
                        top = int(selection["top"])
                        bottom = int(selection["bottom"])
                        if not (0 <= top < bottom < image_height):
                            continue
                    except (KeyError, TypeError, ValueError, OverflowError):
                        continue
                    try:
                        layout_features = stitched_boundary_layout_features(
                            selection, pages_for_review, white_rows_for_review
                        )
                    except (TypeError, ValueError, KeyError, IndexError):
                        layout_features = {}
                    records, lines = _selection_boundaries(
                        selection,
                        pages=pages_for_review,
                        white_rows=white_rows_for_review,
                        layout_features=layout_features,
                        coordinate_match=coordinate_match,
                    )
                    boundaries.extend(records)
                    drawing.extend(lines)

                overlay_filename = None
                overlay_hash = None
                if drawing:
                    overlay_filename = (
                        f"analysis-{analysis_stamp}-boundary-{exam_key}-{document_type}.png"
                    )
                    overlay_path = analysis_root / overlay_filename
                    font = ImageFont.load_default()
                    painter = ImageDraw.Draw(image)
                    for y, label, colour in drawing:
                        _draw_horizontal_boundary(
                            painter,
                            width=image_width,
                            height=image_height,
                            y=y,
                            label=label,
                            colour=colour,
                            dashed=coordinate_match is not True,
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

            total_boundaries += len(boundaries)
            if coordinate_match is False:
                review_status = "stale_coordinates"
            elif coordinate_match is None and selections:
                review_status = "coordinates_unverified"
            elif not metadata_available:
                review_status = "metadata_unavailable"
            elif not metadata_dimensions_match:
                review_status = "metadata_image_mismatch"
            elif not selections:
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
                "overlay_filename": overlay_filename,
                "overlay_sha256": overlay_hash,
                "boundaries": boundaries,
            })

    return {
        "schema_version": "1.0",
        "purpose": "human_visual_review_of_saved_stitched_fragment_boundaries",
        "image_count": len(items),
        "overlay_count": overlay_count,
        "boundary_count": total_boundaries,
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
                "te_laag": "De lijn snijdt in de eerste benodigde tekst, afbeelding of andere inhoud.",
            },
            "bottom_boundary": {
                "te_hoog": "De lijn snijdt de laatste benodigde tekst, afbeelding of andere inhoud af.",
                "te_laag": "De lijn staat onder het einde van de benodigde inhoud en neemt onnodige witruimte mee.",
            },
            "layout_rule": "Vergelijk alleen grenzen binnen vergelijkbare documenttypen en bladspiegels; beoordeel iedere PDF-pagina afzonderlijk.",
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
