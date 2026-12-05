"""Content-free visual descriptors for boundaries in stitched exam images.

The extractor compares the actual stitched pixels with PDF structure. It stores
only categorical layout signals; source text, question text and answer text are
never returned or persisted.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import fitz
from PIL import Image, ImageStat

from .question_fragments import _map_cv_source_row_to_cleaned


_HEADING_NUMBER = re.compile(
    r"^(?:(?:hoofdstuk|domein|paragraaf|thema)\s+)?"
    r"(?:\d+(?:\.\d+)*|[A-Z])(?:[.):\s-]+|$)",
    re.IGNORECASE,
)
_SIGNATURE_CLEAN = re.compile(r"[^a-z#]+")


def _signature(text: str) -> str:
    """Normalise a line for repeated-header/footer comparison without exporting it."""
    value = re.sub(r"\d+", "#", text.casefold())
    return _SIGNATURE_CLEAN.sub(" ", value).strip()


def _font_style(text: str, spans: list[dict[str, Any]], typical_size: float) -> str:
    sizes = [
        float(span.get("size") or 0)
        for span in spans
        if isinstance(span, dict) and float(span.get("size") or 0) > 0
    ]
    largest = max(sizes, default=typical_size)
    bold = any(
        "bold" in str(span.get("font") or "").casefold()
        or "semibold" in str(span.get("font") or "").casefold()
        or bool(int(span.get("flags") or 0) & 16)
        for span in spans if isinstance(span, dict)
    )
    letters = [char for char in text if char.isalpha()]
    uppercase = len(letters) >= 4 and sum(char.isupper() for char in letters) / len(letters) >= 0.85
    numbered = bool(_HEADING_NUMBER.match(text.strip()))
    large = largest >= max(1.0, typical_size * 1.22)
    if large and bold:
        return "large_bold"
    if large:
        return "large"
    if bold:
        return "bold"
    if uppercase:
        return "uppercase"
    if numbered:
        return "numbered"
    return "plain"


def _to_stitched_y(pdf_y: float, page_info: dict[str, Any], render_scale: float) -> float:
    crop = page_info.get("crop_pixels") or [0, 0, 0, 0]
    crop_top = float(crop[1]) if len(crop) > 1 else 0.0
    source_local_y = float(pdf_y) * render_scale - crop_top
    if page_info.get("cv_cleaned"):
        source_local_y = _map_cv_source_row_to_cleaned(
            page_info.get("row_map") or [], source_local_y
        )
    rendered_width = max(1.0, float(page_info.get("render_width") or 1))
    stitched_width = max(1.0, float(page_info.get("stitched_width") or rendered_width))
    return float(page_info.get("top") or 0) + source_local_y * (stitched_width / rendered_width)


def _density_band(image: Image.Image, y0: int, y1: int) -> str:
    """Estimate ink coverage in a narrow horizontal band using Pillow's histogram."""
    top = max(0, min(image.height, int(y0)))
    bottom = max(top, min(image.height, int(y1)))
    if bottom <= top:
        return "unknown"
    crop = image.crop((0, top, image.width, bottom)).convert("L")
    histogram = crop.histogram()
    total = max(1, crop.width * crop.height)
    crop.close()
    ink_ratio = sum(histogram[:245]) / total
    if ink_ratio < 0.015:
        return "low"
    if ink_ratio < 0.12:
        return "medium"
    return "high"


def _distance_band(distance: float | None, page_height: float) -> str:
    """Normaliseer afstanden op de bronpagina, niet op de renderresolutie."""
    if distance is None:
        return "none"
    ratio = max(0.0, float(distance)) / max(1.0, float(page_height))
    if ratio <= 0.008:
        return "touching"
    if ratio <= 0.025:
        return "near"
    if ratio <= 0.065:
        return "mid"
    return "far"


def _white_band(y: int, white_rows: list[Any]) -> str:
    nearest = None
    nearest_distance = None
    for row_range in white_rows:
        if not isinstance(row_range, (list, tuple)) or len(row_range) != 2:
            continue
        try:
            start, end = int(row_range[0]), int(row_range[1])
        except (TypeError, ValueError):
            continue
        distance = 0 if start <= y <= end else min(abs(y - start), abs(y - end))
        if nearest_distance is None or distance < nearest_distance:
            nearest = (start, end)
            nearest_distance = distance
    if nearest is None or nearest_distance is None or nearest_distance > 3:
        return "none"
    height = nearest[1] - nearest[0] + 1
    return "thin" if height <= 3 else "normal" if height <= 10 else "broad"


def build_stitched_visual_index(
    pdf_path: str | Path,
    image_path: str | Path,
    page_metadata: list[dict[str, Any]],
    white_row_ranges: list[Any],
    *,
    render_scale: float = 1.25,
) -> dict[str, Any]:
    """Build a content-free index of headings, furniture, frames and rules.

    The index is built once per stitched image and can then answer many
    boundary queries without repeatedly reopening the source PDF.
    """
    image_file = Path(image_path)
    with Image.open(image_file) as source:
        image = source.convert("RGB")
    if not image.width or not image.height:
        image.close()
        raise ValueError("De gestitchte afbeelding heeft geen geldige afmetingen.")

    raw_pages: list[dict[str, Any]] = []
    signatures_by_zone: dict[tuple[str, str], set[int]] = defaultdict(set)
    with fitz.open(pdf_path) as pdf:
        for page_info in page_metadata:
            page_number = int(page_info.get("page_number") or 0)
            if not 1 <= page_number <= pdf.page_count:
                continue
            page = pdf[page_number - 1]
            text_lines: list[dict[str, Any]] = []
            font_sizes: list[float] = []
            raw_lines: list[dict[str, Any]] = []
            for block in page.get_text("dict").get("blocks", []):
                if block.get("type") != 0:
                    continue
                for line in block.get("lines", []):
                    spans = [span for span in line.get("spans", []) if isinstance(span, dict)]
                    text = " ".join(str(span.get("text") or "") for span in spans).strip()
                    bbox = line.get("bbox")
                    if not text or not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
                        continue
                    sizes = [
                        float(span.get("size") or 0) for span in spans
                        if float(span.get("size") or 0) > 0
                    ]
                    font_sizes.extend(sizes)
                    raw_lines.append({
                        "text": text,
                        "bbox": tuple(float(value) for value in bbox),
                        "spans": spans,
                        "signature": _signature(text),
                    })

            typical_size = sorted(font_sizes)[len(font_sizes) // 2] if font_sizes else 10.0
            page_height = max(1.0, float(page.rect.height))
            for line in raw_lines:
                x0, y0, x1, y1 = line["bbox"]
                relative_y = y0 / page_height
                zone = "header" if relative_y <= 0.14 else "footer" if relative_y >= 0.86 else "body"
                signature = line["signature"]
                if zone in {"header", "footer"} and len(signature.replace(" ", "")) >= 4:
                    signatures_by_zone[(zone, signature)].add(page_number)
                text_lines.append({
                    "top": _to_stitched_y(y0, page_info, render_scale),
                    "bottom": _to_stitched_y(y1, page_info, render_scale),
                    "width_ratio": max(0.0, min(1.0, (x1 - x0) / max(1.0, page.rect.width))),
                    "zone": zone,
                    "heading_style": _font_style(line["text"], line["spans"], typical_size),
                    "signature": signature,
                })

            horizontal_rules: list[dict[str, Any]] = []
            frame_edges: list[float] = []
            frame_spans: list[dict[str, float]] = []
            for drawing in page.get_drawings():
                rect = drawing.get("rect")
                if rect is not None:
                    width_ratio = float(rect.width) / max(1.0, float(page.rect.width))
                    height_ratio = float(rect.height) / max(1.0, page_height)
                    if width_ratio >= 0.18 and height_ratio <= 0.012:
                        horizontal_rules.append({
                            "y": _to_stitched_y(float(rect.y0 + rect.y1) / 2, page_info, render_scale),
                            "width_ratio": min(1.0, width_ratio),
                            "kind": "rule",
                        })
                    elif 0.20 <= width_ratio <= 0.96 and 0.015 <= height_ratio <= 0.90:
                        frame_top = _to_stitched_y(float(rect.y0), page_info, render_scale)
                        frame_bottom = _to_stitched_y(float(rect.y1), page_info, render_scale)
                        frame_edges.extend([frame_top, frame_bottom])
                        frame_spans.append({
                            "top": frame_top,
                            "bottom": frame_bottom,
                            "x0_ratio": max(0.0, min(1.0, float(rect.x0) / max(1.0, float(page.rect.width)))),
                            "x1_ratio": max(0.0, min(1.0, float(rect.x1) / max(1.0, float(page.rect.width)))),
                        })
                for item in drawing.get("items", []):
                    if not item:
                        continue
                    if item[0] == "l" and len(item) >= 3:
                        first, second = item[1], item[2]
                        dy = abs(float(first.y) - float(second.y))
                        dx = abs(float(first.x) - float(second.x))
                        if dy <= 2.0 and dx >= float(page.rect.width) * 0.15:
                            horizontal_rules.append({
                                "y": _to_stitched_y((float(first.y) + float(second.y)) / 2, page_info, render_scale),
                                "width_ratio": min(1.0, dx / max(1.0, float(page.rect.width))),
                                "kind": "rule",
                            })
            raw_pages.append({
                "page_number": page_number,
                "top": float(page_info.get("top") or 0),
                "bottom": float(page_info.get("bottom") or 0),
                "source_width": float(page_info.get("source_width") or page.rect.width),
                "source_height": float(page_info.get("source_height") or page.rect.height),
                "text_lines": text_lines,
                "horizontal_rules": horizontal_rules,
                "frame_edges": frame_edges,
                "frame_spans": frame_spans,
            })

    repeated_signatures = {
        (zone, signature)
        for (zone, signature), page_numbers in signatures_by_zone.items()
        if len(page_numbers) >= 2
    }
    for page in raw_pages:
        for line in page["text_lines"]:
            line["repeated_furniture"] = (
                line["zone"]
                if (line["zone"], line["signature"]) in repeated_signatures
                else "none"
            )
            # De ruwe tekst en signature zijn alleen nodig voor de interne
            # index; ze worden nooit opgenomen in de geretourneerde kenmerken.
            line.pop("signature", None)

    return {
        "width": image.width,
        "height": image.height,
        "pages": raw_pages,
        "white_row_ranges": [
            [int(item[0]), int(item[1])]
            for item in white_row_ranges
            if isinstance(item, (list, tuple)) and len(item) == 2
        ],
        "_image": image,
    }


def boundary_visual_features(
    visual_index: dict[str, Any],
    y: int | float,
    edge: str,
) -> dict[str, str]:
    """Describe the page structure immediately around one top or bottom edge."""
    if edge not in {"top", "bottom"}:
        raise ValueError("Een grenszijde moet 'top' of 'bottom' zijn.")
    position = int(round(float(y)))
    image: Image.Image = visual_index["_image"]
    pages = visual_index.get("pages") or []
    if not pages:
        return {}

    # Een grens op een paginaovergang hoort bij de nieuwe pagina voor
    # een bovenrand en bij de vorige pagina voor een onderrand. Dat voorkomt
    # dat een header/footer uit de verkeerde pagina de visuele kenmerken bepaalt.
    if edge == "top":
        page = next((
            item for item in pages
            if float(item["top"]) <= position < float(item["bottom"])
        ), None)
        if page is None and position == float(pages[-1]["bottom"]):
            page = pages[-1]
    else:
        page = next((
            item for item in pages
            if float(item["top"]) < position <= float(item["bottom"])
        ), None)
        if page is None and position == float(pages[0]["top"]):
            page = pages[0]
    if page is None:
        page = min(
            pages,
            key=lambda item: min(
                abs(position - float(item["top"])),
                abs(position - float(item["bottom"])),
            ),
        )

    page_height = max(1.0, float(page["bottom"]) - float(page["top"]))
    relative_y = max(0.0, min(1.0, (position - float(page["top"])) / page_height))
    shape = (
        "landscape" if page["source_width"] / max(1.0, page["source_height"]) > 1.15
        else "portrait" if page["source_width"] / max(1.0, page["source_height"]) < 0.85
        else "square"
    )
    page_zone = "upper" if relative_y < 0.33 else "middle" if relative_y < 0.67 else "lower"
    furniture_region = "header" if relative_y <= 0.14 else "footer" if relative_y >= 0.86 else "none"

    # Beschrijf ook de compositie van de volledige bronpagina binnen de lange
    # afbeelding. Zo leert de detector onderscheid maken tussen bijvoorbeeld
    # een pagina met één groot kader, meerdere kaders of veel losse tekstregels.
    def zone_for_y(value: float) -> str:
        relative = (float(value) - float(page["top"])) / page_height
        return "upper" if relative < 0.33 else "lower" if relative >= 0.67 else "middle"

    frame_zones = [
        zone_for_y((float(frame["top"]) + float(frame["bottom"])) / 2)
        for frame in page.get("frame_spans", [])
    ]
    if not frame_zones:
        page_frame_pattern = "none"
    elif len(frame_zones) > 1:
        page_frame_pattern = "multiple"
    else:
        page_frame_pattern = frame_zones[0]

    rule_zones = [
        zone_for_y(float(rule["y"]))
        for rule in page.get("horizontal_rules", [])
    ]
    page_rule_pattern = (
        "none" if not rule_zones else
        "multiple" if len(set(rule_zones)) > 1 or len(rule_zones) > 2 else
        rule_zones[0]
    )
    heading_positions = [
        (float(line["top"]) + float(line["bottom"])) / 2
        for line in page["text_lines"]
        if line.get("heading_style") != "plain"
    ]
    heading_zones = [zone_for_y(value) for value in heading_positions]
    page_heading_pattern = (
        "none" if not heading_zones else
        "multiple" if len(set(heading_zones)) > 1 or len(heading_zones) > 2 else
        heading_zones[0]
    )
    text_line_count = len(page["text_lines"])
    page_text_density = (
        "sparse" if text_line_count <= 10 else
        "medium" if text_line_count <= 28 else "dense"
    )
    line_midpoints = sorted(
        (float(line["top"]) + float(line["bottom"])) / 2
        for line in page["text_lines"]
    )
    line_gaps = [
        (second - first) / page_height
        for first, second in zip(line_midpoints, line_midpoints[1:])
        if second > first
    ]
    median_gap = sorted(line_gaps)[len(line_gaps) // 2] if line_gaps else None
    page_whitespace_rhythm = (
        "unknown" if median_gap is None else
        "compact" if median_gap < 0.018 else
        "spacious" if median_gap > 0.05 else "regular"
    )

    nearest_line = None
    line_distance = None
    nearest_structural_line = None
    structural_distance = None
    nearest_heading = None
    heading_distance = None
    for line in page["text_lines"]:
        midpoint = (float(line["top"]) + float(line["bottom"])) / 2
        distance = abs(position - midpoint)
        preferred_side = (
            midpoint >= position if edge == "top" else midpoint <= position
        )
        if distance <= 32 and (nearest_line is None or (
            (preferred_side and not nearest_line["preferred_side"])
            or (preferred_side == nearest_line["preferred_side"] and distance < line_distance)
        )):
            nearest_line = {**line, "preferred_side": preferred_side}
            line_distance = distance
        if distance <= 180 and (nearest_structural_line is None or distance < structural_distance):
            nearest_structural_line = {**line, "preferred_side": preferred_side}
            structural_distance = distance
        if line.get("heading_style") != "plain" and distance <= 180:
            if nearest_heading is None or distance < heading_distance:
                nearest_heading = {**line, "preferred_side": preferred_side}
                heading_distance = distance

    heading_style = "none"
    heading_side = "none"
    repeated_furniture = "none"
    if nearest_line is not None:
        style = nearest_line.get("heading_style", "plain")
        if style != "plain":
            heading_style = style
            # preferred_side betekent bij een bovengrens 'tekst eronder',
            # maar bij een ondergrens juist 'tekst erboven'. Vertaal daarom
            # terug naar de feitelijke positie van de kop ten opzichte van
            # de grens, onafhankelijk van de grensrichting.
            if edge == "top":
                heading_side = "below" if nearest_line["preferred_side"] else "above"
            else:
                heading_side = "above" if nearest_line["preferred_side"] else "below"
        repeated_furniture = nearest_line.get("repeated_furniture", "none")

    nearest_rule = min(
        page["horizontal_rules"],
        key=lambda rule: abs(position - float(rule["y"])),
        default=None,
    )
    rule_distance_px = abs(position - float(nearest_rule["y"])) if nearest_rule else None
    rule_type = "none"
    if nearest_rule and rule_distance_px <= 12:
        ratio = float(nearest_rule["width_ratio"])
        rule_type = "full" if ratio >= 0.75 else "wide" if ratio >= 0.40 else "short"
    frame_edge = any(
        abs(position - float(frame_y)) <= 12
        for frame_y in page["frame_edges"]
    )
    nearby_frame_edges = []
    for frame in page.get("frame_spans", []):
        distances = (
            abs(position - float(frame["top"])),
            abs(position - float(frame["bottom"])),
        )
        distance = min(distances)
        if distance <= 16:
            nearby_frame_edges.append((distance, frame))
    frame_position = "none"
    frame_span = "none"
    if nearby_frame_edges:
        _distance, frame = min(nearby_frame_edges, key=lambda item: item[0])
        x0 = float(frame["x0_ratio"])
        x1 = float(frame["x1_ratio"])
        span = max(0.0, x1 - x0)
        frame_span = "wide" if span >= 0.70 else "medium" if span >= 0.35 else "narrow"
        if x0 <= 0.05 and x1 >= 0.95:
            frame_position = "full"
        elif x0 <= 0.12 and x1 >= 0.88:
            frame_position = "inset"
        elif x0 <= 0.12:
            frame_position = "left"
        elif x1 >= 0.88:
            frame_position = "right"
        else:
            frame_position = "inner"

    white_band = _white_band(position, visual_index.get("white_row_ranges") or [])
    side_inner = (
        (position, position + 24) if edge == "top"
        else (position - 24, position)
    )
    side_outer = (
        (position - 24, position) if edge == "top"
        else (position, position + 24)
    )
    inner_density = _density_band(image, *side_inner)
    outer_density = _density_band(image, *side_outer)
    inner_wide = (
        (position, position + 72) if edge == "top"
        else (position - 72, position)
    )
    outer_wide = (
        (position - 72, position) if edge == "top"
        else (position, position + 72)
    )
    inner_density_wide = _density_band(image, *inner_wide)
    outer_density_wide = _density_band(image, *outer_wide)

    def nearest_side_distance(side: str) -> float | None:
        distances = []
        for line in page["text_lines"]:
            midpoint = (float(line["top"]) + float(line["bottom"])) / 2
            is_inner = midpoint >= position if edge == "top" else midpoint <= position
            if (side == "inner" and is_inner) or (side == "outer" and not is_inner):
                distances.append(abs(position - midpoint))
        return min(distances) if distances else None

    inner_text_distance = nearest_side_distance("inner")
    outer_text_distance = nearest_side_distance("outer")
    return {
        "page_shape": shape,
        "page_zone": page_zone,
        "page_furniture_region": furniture_region,
        "white_band": white_band,
        "horizontal_rule": rule_type,
        "frame_edge": "yes" if frame_edge else "no",
        "heading_style": heading_style,
        "heading_side": heading_side,
        "repeated_furniture": repeated_furniture,
        "inner_ink_density": inner_density,
        "outer_ink_density": outer_density,
        "inner_ink_density_wide": inner_density_wide,
        "outer_ink_density_wide": outer_density_wide,
        "frame_position": frame_position,
        "frame_span": frame_span,
        "rule_distance": _distance_band(rule_distance_px, page_height),
        "heading_distance": _distance_band(heading_distance, page_height),
        "inner_text_distance": _distance_band(inner_text_distance, page_height),
        "outer_text_distance": _distance_band(outer_text_distance, page_height),
        "structural_text_side": (
            "inner" if nearest_structural_line and nearest_structural_line["preferred_side"]
            else "outer" if nearest_structural_line else "none"
        ),
        "page_frame_pattern": page_frame_pattern,
        "page_rule_pattern": page_rule_pattern,
        "page_heading_pattern": page_heading_pattern,
        "page_text_density": page_text_density,
        "page_whitespace_rhythm": page_whitespace_rhythm,
    }


def stitched_selection_visual_features(
    visual_index: dict[str, Any],
    selection: dict[str, Any],
) -> dict[str, dict[str, str]]:
    """Return separate structural features for a selection's top and bottom edge."""
    return {
        "top": boundary_visual_features(visual_index, selection["top"], "top"),
        "bottom": boundary_visual_features(visual_index, selection["bottom"], "bottom"),
    }


def close_visual_index(visual_index: dict[str, Any]) -> None:
    image = visual_index.get("_image")
    if isinstance(image, Image.Image):
        image.close()
