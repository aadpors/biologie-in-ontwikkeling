"""Zelflerende detectie op basis van expliciete docentcorrecties.

Deze module gebruikt geen ondoorzichtig model en wijzigt geen brongegevens.
Iedere review levert gelabelde voorbeelden op. Op basis daarvan berekent
het systeem per detectiekenmerk hoe vaak een voorstel is geaccepteerd.
Pas na voldoende voorbeelden krijgt een kenmerk invloed op de rangschikking;
een menselijke correctie wordt dus niet op basis van één examen tot algemene
regel verheven.

De leerlaag ondersteunt zowel vraagstarts als fragmentgrenzen en contextgroepen.
Vraagstartfeedback rangschikt kandidaten; fragmentgrensfeedback kan voorlopige
posities aanpassen wanneer meerdere vergelijkbare bladspiegels zijn beoordeeld.
"""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Callable

from .stitched_visual_features import boundary_visual_features, stitched_selection_visual_features


MIN_EXAMPLES_PER_FEATURE = 5
# Een groot aantal vragen uit één examen is geen bewijs dat een patroon ook
# bij andere examens voorkomt. Vraagstartkenmerken moeten daarom naast het
# minimumaantal voorbeelden ook in minimaal drie onafhankelijke examens zijn
# beoordeeld.
MIN_INDEPENDENT_EXAMS_PER_FEATURE = 3
# Fragmentgrenzen worden per examen gegroepeerd. Een patroon krijgt pas invloed
# wanneer er minstens vijf correcties uit drie onafhankelijke examens zijn.
MIN_BOUNDARY_EXAMPLES = 5
MIN_BOUNDARY_EXAMS = 3
# Een nabijgelegen witte regel moet bij een overeenkomstige visuele familie
# aantoonbaar beter passen dan de bestaande grens. Kleine scoreverschillen
# zijn onvoldoende bewijs om een docentachtige grens te verplaatsen.
MIN_MANUAL_REFERENCE_SIMILARITY_GAIN = 0.06


def latest_feedback_snapshots(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Kies per examen, taak en bronbestand de laatst opgeslagen review.

    De feedbacktabel blijft append-only voor historische analyse. Voor het
    actuele leerprofiel gebruiken we echter alleen de laatste momentopname:
    meerdere tussentijdse opslagen van dezelfde review mogen één examen niet
    kunstmatig zwaarder laten meetellen. De opslag levert de records op ID-
    volgorde; feedback_id is daarom de doorslaggevende sorteersleutel.
    """
    latest: dict[tuple[str, str, str], tuple[tuple[int, str], dict[str, Any]]] = {}
    ungrouped: list[dict[str, Any]] = []

    for index, record in enumerate(records):
        exam_id = record.get("exam_id")
        if not exam_id:
            # Zonder examenidentiteit kunnen we onafhankelijkheid niet bewijzen.
            # Behoud de casus voor diagnostiek, maar groepeer hem niet met andere.
            ungrouped.append(record)
            continue

        key = (
            str(exam_id),
            str(record.get("stage", "unknown")),
            str(record.get("source_hash") or ""),
        )
        try:
            feedback_id = int(record.get("feedback_id", record.get("id", index)) or index)
        except (TypeError, ValueError):
            feedback_id = index
        rank = (feedback_id, str(record.get("created_at") or ""))
        if key not in latest or rank >= latest[key][0]:
            latest[key] = (rank, record)

    selected = [item[1] for item in latest.values()] + ungrouped
    return sorted(
        selected,
        key=lambda record: (
            str(record.get("stage", "")),
            str(record.get("exam_id", "")),
            str(record.get("source_hash") or ""),
            int(record.get("feedback_id", record.get("id", 0)) or 0),
            str(record.get("created_at") or ""),
        ),
    )


def _band(value: float, width: float = 0.05) -> str:
    """Maak een stabiele band voor een genormaliseerde positie."""
    return _normalise_feature_value("x_band", round(float(value) / width) * width)


def _normalise_feature_value(feature: str, value: Any) -> str:
    """Normaliseer numerieke featurewaarden voor stabiele matches.

    Oude exports kunnen bijvoorbeeld '0.15000000000000002' bevatten door
    binaire drijvendekomma-afronding. De detector produceert voortaan dezelfde
    leesbare waarde als '0.15', zonder bestaande feedback te verliezen.
    """
    if feature == "x_band":
        try:
            return f"{float(value):.2f}".rstrip("0").rstrip(".")
        except (TypeError, ValueError):
            pass
    return str(value)


def question_start_features(candidate: dict[str, Any], page: dict[str, Any] | None = None) -> dict[str, str]:
    """Vertaal een kandidaat naar uitlegbare, layout-onafhankelijke kenmerken.

    Absolute pixelcoördinaten worden bewust niet opgeslagen: die zijn
    afhankelijk van paginaformaat en renderinstellingen. We gebruiken
    genormaliseerde posities en expliciete detectorwaarschuwingen.
    """
    bbox = candidate.get("pdf_bbox") or [0, 0, 0, 0]
    page_width = float((page or {}).get("width") or 1)
    page_height = float((page or {}).get("height") or 1)
    x = float(bbox[0]) / page_width
    y = float(bbox[1]) / page_height
    text = str(candidate.get("text", "")).strip()
    if candidate.get("source") == "manual":
        form = "manual"
    elif candidate.get("sequence_warning"):
        form = "sequence_warning"
    elif candidate.get("score_prefix"):
        form = "score_prefix"
    elif text and text.split()[0].rstrip(".)").isdigit() and len(text.split()) > 1:
        form = "number_with_text"
    else:
        form = "standalone_number"
    font_size = float(candidate.get("font_size") or 0)
    return {
        "form": form,
        "x_band": _band(x, 0.05),
        "y_zone": "top" if y < 0.12 else "bottom" if y > 0.82 else "body",
        "font_band": "small" if font_size < 9 else "normal" if font_size < 14 else "large",
        "duplicate": "yes" if candidate.get("duplicate_number") else "no",
    }


def build_learning_profile(examples: list[dict[str, Any]]) -> dict[str, Any]:
    """Bereken uitlegbare acceptatiepercentages met spreiding over examens.

    Alleen expliciet gelabelde voorbeelden tellen mee. Een featurewaarde wordt
    pas actief wanneer er voldoende voorbeelden én minimaal drie onafhankelijke
    examens zijn. Zo kan één groot examen de leerlaag niet alleen activeren.
    """
    totals: dict[tuple[str, str], list[Any]] = defaultdict(lambda: [0, 0, set()])
    independent_exam_ids: set[str] = set()

    for example in examples:
        label = example.get("accepted")
        features = example.get("features")
        if not isinstance(label, bool) or not isinstance(features, dict):
            continue
        exam_id = example.get("exam_id")
        if exam_id:
            independent_exam_ids.add(str(exam_id))
        for feature, value in features.items():
            bucket = totals[(str(feature), _normalise_feature_value(str(feature), value))]
            bucket[0] += 1
            bucket[1] += int(label)
            if exam_id:
                bucket[2].add(str(exam_id))

    learned = []
    for (feature, value), (count, accepted, exam_ids) in sorted(totals.items()):
        rate = accepted / count
        independent_count = len(exam_ids)
        learned.append({
            "feature": feature,
            "value": value,
            "examples": count,
            "accepted": accepted,
            "rejected": count - accepted,
            "independent_exams": independent_count,
            "acceptance_rate": round(rate, 3),
            "eligible": (
                count >= MIN_EXAMPLES_PER_FEATURE
                and independent_count >= MIN_INDEPENDENT_EXAMS_PER_FEATURE
            ),
        })
    return {
        "example_count": len(examples),
        "independent_exam_count": len(independent_exam_ids),
        "minimum_examples": MIN_EXAMPLES_PER_FEATURE,
        "minimum_independent_exams": MIN_INDEPENDENT_EXAMS_PER_FEATURE,
        "learned_features": learned,
        "active_feature_count": sum(item["eligible"] for item in learned),
    }


def learned_adjustment(features: dict[str, str], profile: dict[str, Any]) -> dict[str, Any]:
    """Geef een beperkte, uitlegbare correctie op basis van voldoende feedback.

    De correctie verandert nooit een kandidaat rechtstreeks in goedgekeurd of
    afgewezen. De detector kan de uitkomst uitsluitend gebruiken als extra
    rangschikkingssignaal; de bestaande sequentie- en visuele controles blijven
    ongewijzigd.
    """
    index = {
        (item["feature"], _normalise_feature_value(item["feature"], item["value"])): item
        for item in profile.get("learned_features", [])
        if item.get("eligible")
    }
    evidence = []
    scores = []
    for feature, value in features.items():
        item = index.get((feature, _normalise_feature_value(feature, value)))
        if item:
            evidence.append({
                "feature": feature,
                "value": value,
                "acceptance_rate": item["acceptance_rate"],
                "examples": item["examples"],
                "independent_exams": item.get("independent_exams", 0),
            })
            scores.append(float(item["acceptance_rate"]))
    if not scores:
        return {"score_adjustment": 0.0, "evidence": [], "learning_active": False}
    # Beperk de invloed tot maximaal +/- 0,15. Zo kan feedback helpen
    # rangschikken, maar nooit harde detectorregels overrulen.
    mean_rate = sum(scores) / len(scores)
    adjustment = max(-0.15, min(0.15, (mean_rate - 0.5) * 0.3))
    return {
        "score_adjustment": round(adjustment, 3),
        "evidence": evidence,
        "learning_active": True,
    }



def _median(values: list[float]) -> float | None:
    """Bereken een mediaan zonder externe numerieke afhankelijkheid."""
    if not values:
        return None
    ordered = sorted(float(value) for value in values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return round(ordered[middle], 2)
    return round((ordered[middle - 1] + ordered[middle]) / 2, 2)


def _exam_balanced_median(
    examples: list[dict[str, Any]],
    value_field: str,
) -> float | None:
    """Geef ieder onafhankelijk examen hetzelfde gewicht in een offsetmediaan.

    Eerst wordt per examen de mediaan van diens waarnemingen bepaald. Daarna
    wordt de mediaan van die examenmedianen genomen. Zo kan een examen met
    uitzonderlijk veel vragen een terugkerend patroon niet domineren.
    Voorbeelden zonder examenidentiteit tellen niet mee in deze berekening:
    hun onafhankelijkheid kan niet worden vastgesteld.
    """
    values_by_exam: dict[str, list[float]] = defaultdict(list)
    for example in examples:
        exam_id = example.get("exam_id")
        value = example.get(value_field)
        if (
            not exam_id
            or not isinstance(value, (int, float))
            or isinstance(value, bool)
        ):
            continue
        values_by_exam[str(exam_id)].append(float(value))

    exam_medians = [
        median
        for values in values_by_exam.values()
        if (median := _median(values)) is not None
    ]
    return _median(exam_medians)


def _boundary_layout_key(features: dict[str, Any]) -> str:
    """Maak een stabiele sleutel van de lokale pagina-/fragmentindeling."""
    keys = (
        "vertical_zone", "fragment_height_band", "page_shape",
        "top_whitespace_band", "bottom_whitespace_band",
    )
    return "|".join(f"{key}={features.get(key, 'unknown')}" for key in keys)




def _visual_edge_keys(features: dict[str, Any]) -> tuple[str, str]:
    """Maak strikte en bredere sleutels voor een automatische afbeeldingsgrens."""
    exact_fields = (
        "page_shape", "page_zone", "page_furniture_region", "page_frame_pattern",
        "page_rule_pattern", "page_heading_pattern", "page_text_density",
        "page_whitespace_rhythm", "white_band",
        "horizontal_rule", "rule_distance", "frame_edge", "frame_position",
        "frame_span", "heading_style", "heading_side", "heading_distance",
        "inner_text_distance", "outer_text_distance", "structural_text_side",
        "repeated_furniture", "inner_ink_density", "outer_ink_density",
        "inner_ink_density_wide", "outer_ink_density_wide",
    )
    core_fields = (
        "page_shape", "page_furniture_region", "white_band",
        "horizontal_rule", "frame_edge", "frame_position", "heading_style",
        "heading_distance", "repeated_furniture", "inner_text_distance",
        "outer_text_distance",
    )
    def key(level: str, fields: tuple[str, ...]) -> str:
        return level + "|" + "|".join(
            f"{field}={features.get(field, 'unknown')}" for field in fields
        )
    return key("exact", exact_fields), key("core", core_fields)


# Structurele kenmerken wegen zwaarder dan een pixelafstand of één lokaal detail.
_VISUAL_SIMILARITY_WEIGHTS = {
    "page_shape": 1.0,
    "page_zone": 0.5,
    "page_frame_pattern": 1.3,
    "page_rule_pattern": 1.1,
    "page_heading_pattern": 1.2,
    "page_text_density": 0.7,
    "page_whitespace_rhythm": 1.0,
    "page_furniture_region": 1.5,
    "white_band": 1.5,
    "horizontal_rule": 1.7,
    "rule_distance": 0.8,
    "frame_edge": 1.8,
    "frame_position": 1.8,
    "frame_span": 0.8,
    "heading_style": 1.3,
    "heading_side": 0.8,
    "heading_distance": 1.0,
    "inner_text_distance": 1.1,
    "outer_text_distance": 0.8,
    "structural_text_side": 0.8,
    "repeated_furniture": 1.7,
    "inner_ink_density": 0.5,
    "outer_ink_density": 0.5,
    "inner_ink_density_wide": 0.6,
    "outer_ink_density_wide": 0.6,
}


def _visual_feature_similarity(
    reference: dict[str, Any], candidate: dict[str, Any],
) -> tuple[float, float]:
    """Vergelijk twee randen op hun gedeelde structurele kenmerken."""
    shared = [
        key for key in _VISUAL_SIMILARITY_WEIGHTS
        if key in reference and key in candidate
    ]
    total_weight = sum(_VISUAL_SIMILARITY_WEIGHTS.values())
    shared_weight = sum(_VISUAL_SIMILARITY_WEIGHTS[key] for key in shared)
    if len(shared) < 6 or shared_weight <= 0:
        return 0.0, 0.0
    matched_weight = sum(
        _VISUAL_SIMILARITY_WEIGHTS[key]
        for key in shared if reference[key] == candidate[key]
    )
    return matched_weight / shared_weight, shared_weight / total_weight


def _similar_visual_profile(
    cases: list[dict[str, Any]] | None,
    features: dict[str, Any],
) -> dict[str, Any] | None:
    """Vind herhaalde, structureel vergelijkbare randen over meerdere examens."""
    if not isinstance(cases, list) or not cases:
        return None
    scored = []
    for case in cases:
        reference = case.get("features")
        if not isinstance(reference, dict):
            continue
        similarity, coverage = _visual_feature_similarity(reference, features)
        if similarity >= 0.72 and coverage >= 0.68:
            scored.append((similarity, case))
    if not scored:
        return None
    best = max(score for score, _case in scored)
    selected = [
        (score, case) for score, case in scored
        if score >= max(0.72, best - 0.08)
    ]
    exam_offsets: dict[str, list[float]] = defaultdict(list)
    for _score, case in selected:
        exam_id = case.get("exam_id")
        offset = case.get("offset")
        if exam_id and isinstance(offset, (int, float)) and not isinstance(offset, bool):
            exam_offsets[str(exam_id)].append(float(offset))
    if len(selected) < MIN_BOUNDARY_EXAMPLES or len(exam_offsets) < MIN_BOUNDARY_EXAMS:
        return None
    # Eerst per examen middelen/mediane waarden bepalen, daarna examens gelijk
    # wegen. Een examen met veel vragen krijgt zo niet automatisch meer invloed.
    per_exam = [_median(values) for values in exam_offsets.values()]
    offsets = [value for value in per_exam if value is not None]
    if not offsets:
        return None
    return {
        "active": True,
        "median_offset": _median(offsets),
        "examples": len(selected),
        "independent_exams": len(exam_offsets),
        "similarity": round(_median([score for score, _case in selected]) or 0.0, 3),
        "match_level": "similar_structure",
    }


def _visual_edge_profile(
    profile: dict[str, Any],
    edge: str,
    features: dict[str, Any] | None,
) -> dict[str, Any] | None:
    """Zoek exacte, kernachtige en daarna vergelijkbare structurele randfamilies."""
    if not isinstance(features, dict) or not features:
        return None
    profiles = (profile.get("visual_profiles") or {}).get(edge) or {}
    exact_key, core_key = _visual_edge_keys(features)
    for key in (exact_key, core_key):
        candidate = profiles.get(key)
        if candidate and candidate.get("active"):
            return candidate
    return _similar_visual_profile(
        (profile.get("visual_cases") or {}).get(edge), features
    )

def stitched_boundary_layout_features(
    selection: dict[str, Any],
    page_metadata: list[dict[str, Any]],
    white_row_ranges: list[list[int]],
) -> dict[str, str]:
    """Beschrijf de bladspiegel rond een fragmentgrens zonder pixelafmetingen vast te leggen.

    De kenmerken zijn relatief aan de bronpagina: verticale zone,
    fragmenthoogte, paginavorm en de breedte van de witte stroken bij beide
    grenzen. Daardoor kunnen correcties op vergelijkbare pagina-indelingen
    worden hergebruikt, ook wanneer een PDF op een andere resolutie wordt
    gerenderd.
    """
    top = float(selection.get("top", 0))
    bottom = float(selection.get("bottom", top))
    page = next((
        item for item in page_metadata
        if float(item.get("top", 0)) <= top <= float(item.get("bottom", 0))
    ), None)
    if page is None:
        return {}
    page_top = float(page.get("top", 0))
    page_height = max(1.0, float(page.get("bottom", page_top + 1)) - page_top)
    relative_top = max(0.0, min(1.0, (top - page_top) / page_height))
    relative_height = max(0.0, min(1.0, (bottom - top) / page_height))
    width = float(page.get("source_width") or page.get("stitched_width") or 1)
    source_height = float(page.get("source_height") or page_height)
    aspect = width / max(1.0, source_height)

    def whitespace_band(position: float) -> str:
        # De grens is op een witte rij gesnapt. De omvang van die strook is
        # een bruikbaar signaal voor de hoeveelheid witruimte in de bladspiegel.
        interval = min(
            white_row_ranges,
            key=lambda item: min(abs(position - float(item[0])), abs(position - float(item[1]))),
            default=None,
        )
        if interval is None:
            return "unknown"
        height = max(0.0, float(interval[1]) - float(interval[0]) + 1)
        return "thin" if height <= 3 else "normal" if height <= 10 else "broad"

    return {
        "vertical_zone": "upper" if relative_top < 0.33 else "middle" if relative_top < 0.67 else "lower",
        "fragment_height_band": "short" if relative_height < 0.18 else "medium" if relative_height < 0.42 else "long",
        "page_shape": "landscape" if aspect > 1.15 else "portrait" if aspect < 0.85 else "square",
        "top_whitespace_band": whitespace_band(top),
        "bottom_whitespace_band": whitespace_band(bottom),
    }



def build_stitched_boundary_feedback(
    automatic_selections: list[dict[str, Any]],
    accepted_selections: list[dict[str, Any]],
    page_metadata: list[dict[str, Any]],
    white_row_ranges: list[list[int]],
    visual_index: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Vergelijk automatische vraaggrenzen met de laatste docentgrenzen.

    De eigenschappen van de automatische rand verklaren waarom de detector
    daar uitkwam; de eigenschappen van de goedgekeurde rand beschrijven waar
    de docent de grens uiteindelijk heeft gelegd. Alleen geometrie en
    categorieën worden bewaard, nooit PDF-tekst of afbeeldingspixels.
    """
    automatic_by_number: dict[int, dict[str, Any]] = {}
    for item in automatic_selections:
        if not isinstance(item, dict) or item.get("type") != "vraag":
            continue
        geometry = item.get("layout_features")
        if not isinstance(geometry, dict) or not geometry:
            geometry = stitched_boundary_layout_features(item, page_metadata, white_row_ranges)
        visual = (
            stitched_selection_visual_features(visual_index, item)
            if visual_index is not None else {}
        )
        for raw_number in item.get("question_numbers", []):
            try:
                number = int(raw_number)
                top = float(item["top"])
                bottom = float(item["bottom"])
            except (TypeError, ValueError, KeyError):
                continue
            if number in automatic_by_number or not geometry:
                continue
            automatic_by_number[number] = {
                "question_number": number,
                "top": round(top, 2),
                "bottom": round(bottom, 2),
                "layout_features": dict(geometry),
                "start_layout_features": dict(visual.get("top") or {}),
                "end_layout_features": dict(visual.get("bottom") or {}),
            }

    automatic_examples: list[dict[str, Any]] = []
    accepted_examples: list[dict[str, Any]] = []
    seen_numbers: set[int] = set()
    for item in accepted_selections:
        if not isinstance(item, dict) or item.get("type") != "vraag":
            continue
        try:
            accepted_top = float(item["top"])
            accepted_bottom = float(item["bottom"])
        except (KeyError, TypeError, ValueError):
            continue
        for raw_number in item.get("question_numbers", []):
            try:
                number = int(raw_number)
            except (TypeError, ValueError):
                continue
            proposal = automatic_by_number.get(number)
            if proposal is None or number in seen_numbers:
                continue
            seen_numbers.add(number)
            accepted_visual = (
                {
                    "top": boundary_visual_features(visual_index, accepted_top, "top"),
                    "bottom": boundary_visual_features(visual_index, accepted_bottom, "bottom"),
                }
                if visual_index is not None else {}
            )
            automatic_examples.append(dict(proposal))
            accepted_examples.append({
                "question_number": number,
                "start_offset": round(accepted_top - float(proposal["top"]), 2),
                "end_offset": round(accepted_bottom - float(proposal["bottom"]), 2),
                "layout_features": dict(proposal["layout_features"]),
                "start_layout_features": dict(proposal["start_layout_features"]),
                "end_layout_features": dict(proposal["end_layout_features"]),
                "accepted_start_layout_features": dict(accepted_visual.get("top") or {}),
                "accepted_end_layout_features": dict(accepted_visual.get("bottom") or {}),
            })

    if not accepted_examples:
        return None
    return {
        "automatic": {"examples": automatic_examples},
        "accepted": {"examples": accepted_examples},
        "summary": {
            "reviewed_by_user": True,
            "reviewed_boundary_count": len(accepted_examples),
            "coordinate_system": "stitched_image_pixels",
            "visual_features_included": bool(visual_index is not None),
        },
    }



def build_manual_boundary_reference_feedback(
    accepted_selections: list[dict[str, Any]],
    page_metadata: list[dict[str, Any]],
    white_row_ranges: list[list[int]],
    *,
    selection_type: str | None = None,
    visual_index: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Leg uitsluitend de handmatige eindgrenzen vast als positieve visuele voorbeelden.

    Gebruik dit wanneer de gestitchte afbeelding is gewijzigd en er geen
    automatische nulmeting van diezelfde afbeelding bestaat. Er wordt dan
    nadrukkelijk geen offset of foutcorrectie afgeleid. Alleen kenmerken die
    zichtbaar zijn rond de definitieve boven- en onderrand worden bewaard.
    """
    if not isinstance(accepted_selections, list):
        return None
    examples = []
    for item in accepted_selections:
        if not isinstance(item, dict) or item.get("type") not in {"vraag", "context"}:
            continue
        if selection_type and item.get("type") != selection_type:
            continue
        try:
            top = float(item["top"])
            bottom = float(item["bottom"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (0 <= top < bottom):
            continue
        geometry = stitched_boundary_layout_features(
            item, page_metadata, white_row_ranges
        )
        visual = (
            stitched_selection_visual_features(visual_index, item)
            if visual_index is not None else {}
        )
        top_features = dict(visual.get("top") or {})
        bottom_features = dict(visual.get("bottom") or {})
        # Ook wanneer PDF-tekstextractie of tekenobjecten ontbreken, blijft
        # de handmatige eindgrens als geometrisch voorbeeld behouden.
        if not geometry and not top_features and not bottom_features:
            continue
        examples.append({
            "layout_features": geometry,
            "accepted_start_layout_features": top_features,
            "accepted_end_layout_features": bottom_features,
        })
    if not examples:
        return None
    return {
        "automatic": {"baseline_available": False},
        "accepted": {"examples": examples},
        "summary": {
            "reviewed_by_user": True,
            "manual_only": True,
            "baseline_source": "manual_only",
            "reviewed_boundary_count": len(examples) * 2,
            "reviewed_fragment_count": len(examples),
            "coordinate_system": "stitched_image_pixels",
            "visual_features_included": bool(visual_index is not None),
        },
    }


def _manual_reference_match(
    profiles: dict[str, Any],
    edge: str,
    features: dict[str, Any] | None,
) -> tuple[int, float]:
    """Return both reference specificity and strength of a visual-family match."""
    if not isinstance(features, dict) or not features:
        return 0, 0.0
    exact_key, core_key = _visual_edge_keys(features)
    edge_profiles = (profiles.get("manual_reference_profiles") or {}).get(edge) or {}
    exact = edge_profiles.get(exact_key)
    if exact and exact.get("active"):
        return 3, 1.0
    core = edge_profiles.get(core_key)
    if core and core.get("active"):
        return 2, 1.0
    cases = (profiles.get("manual_reference_cases") or {}).get(edge) or []
    scored = []
    for case in cases:
        reference = case.get("features")
        if not isinstance(reference, dict):
            continue
        similarity, coverage = _visual_feature_similarity(reference, features)
        if similarity >= 0.72 and coverage >= 0.68:
            scored.append((similarity, case))
    if scored:
        best = max(score for score, _case in scored)
        selected = [
            (score, case) for score, case in scored
            if score >= max(0.72, best - 0.08)
        ]
        exams = {str(case["exam_id"]) for _score, case in selected if case.get("exam_id")}
        if len(selected) >= MIN_BOUNDARY_EXAMPLES and len(exams) >= MIN_BOUNDARY_EXAMS:
            # Gebruik de mediaan van de best passende onafhankelijke voorbeelden.
            # Zo kan de aanroeper een sterker vergelijkbare nabije witte regel
            # onderscheiden van een grens die slechts net de drempel haalt.
            return 1, float(_median([score for score, _case in selected]) or 0.0)
    return 0, 0.0


def apply_stitched_manual_reference_learning(
    selections: list[dict[str, Any]],
    profiles_by_type: dict[str, dict[str, Any]],
    white_row_ranges: list[list[int]],
    image_height: int,
    feature_lookup: Callable[[int, str], dict[str, str]],
    page_metadata: list[dict[str, Any]] | None = None,
    *,
    search_radius: int = 40,
    minimum_fragment_height: int = 12,
) -> list[dict[str, Any]]:
    """Verplaats een nieuw voorstel alleen naar een nabijgelegen bekende goede rand.

    De positieve visuele voorbeelden zijn afkomstig van handmatige eindresultaten
    waarvoor geen automatische nulmeting bestond. Er wordt alleen gezocht op
    volledig witte rijen, binnen dezelfde bronpagina en binnen een kleine lokale
    straal. Bestaande, opgeslagen docentselecties worden nooit door deze helper
    verwerkt: de functie hoort uitsluitend bij de generator voor nieuwe voorstellen.
    """
    if not selections or not white_row_ranges:
        return [dict(item) for item in selections]

    page_metadata = page_metadata or []

    def page_for(position: int, edge: str) -> int | None:
        # Op een overgang tussen pagina's hoort een bovenrand bij de nieuwe
        # pagina en een onderrand bij de voorafgaande pagina.
        if edge == "top":
            matches = [
                page for page in page_metadata
                if float(page.get("top", 0)) <= position < float(page.get("bottom", 0))
            ]
            if not matches and page_metadata and position == float(page_metadata[-1].get("bottom", 0)):
                matches = [page_metadata[-1]]
        else:
            matches = [
                page for page in page_metadata
                if float(page.get("top", 0)) < position <= float(page.get("bottom", 0))
            ]
            if not matches and page_metadata and position == float(page_metadata[0].get("top", 0)):
                matches = [page_metadata[0]]
        if not matches:
            return None
        return int(matches[0].get("page_number") or 0) or None

    top_rows = sorted({int(end) for _start, end in white_row_ranges})
    bottom_rows = sorted({int(start) for start, _end in white_row_ranges})
    result = [dict(item) for item in selections]
    original_by_id = {
        str(item.get("id")): dict(item)
        for item in selections if isinstance(item, dict) and item.get("id") is not None
    }

    def best_local_row(
        current: int,
        edge: str,
        rows: list[int],
        profile: dict[str, Any],
        lower: int,
        upper: int,
    ) -> tuple[int, int]:
        manual_profiles = profile.get("manual_reference_profiles") or {}
        if not manual_profiles.get(edge):
            return current, 0
        current_page = page_for(current, edge)
        # Zonder betrouwbare paginaverankering is niet vast te stellen of een
        # nabijgelegen witte regel bij dezelfde pagina hoort. Behoud dan de
        # handmatige/automatische grens ongewijzigd.
        if current_page is None:
            return current, 0
        current_features = feature_lookup(current, edge)
        current_specificity, current_similarity = _manual_reference_match(
            profile, edge, current_features
        )
        choices = []
        for candidate in rows:
            if candidate < lower or candidate > upper or abs(candidate - current) > search_radius:
                continue
            if current_page is not None and page_for(candidate, edge) != current_page:
                continue
            features = feature_lookup(candidate, edge)
            specificity, similarity = _manual_reference_match(profile, edge, features)
            if specificity:
                choices.append((
                    specificity, similarity, -abs(candidate - current), candidate
                ))
        if not choices:
            return current, current_specificity
        specificity, similarity, _distance, chosen = max(choices)
        # Een kandidaat moet inhoudelijk beter passen dan de huidige grens.
        # Bij dezelfde brede vergelijkbare familie verlangen we een minimum-
        # verbetering; exact/core-overeenkomsten blijven specifieker dan een
        # vergelijkbare match en behouden hun bestaande voorrang.
        if current_specificity > specificity:
            return current, current_specificity
        if current_specificity == specificity:
            if (
                specificity >= 2
                or similarity < current_similarity + MIN_MANUAL_REFERENCE_SIMILARITY_GAIN
            ):
                return current, current_specificity
        return int(chosen), int(specificity)

    # Work question fragments as a sequence so a learned edge cannot create
    # overlap or invert a fragment. Context fragments are constrained locally
    # as well, but are never allowed to cross a source-page boundary.
    ordered_questions = sorted(
        (item for item in result if item.get("type") == "vraag"),
        key=lambda item: (float(item.get("top", 0)), float(item.get("bottom", 0))),
    )
    for index, item in enumerate(ordered_questions):
        profile = profiles_by_type.get("vraag") or {}
        old_top, old_bottom = int(item["top"]), int(item["bottom"])
        previous_bottom = int(ordered_questions[index - 1]["bottom"]) if index else 0
        next_top = int(ordered_questions[index + 1]["top"]) if index + 1 < len(ordered_questions) else image_height
        new_top, top_match = best_local_row(
            old_top, "top", top_rows, profile,
            previous_bottom, min(old_bottom - minimum_fragment_height, image_height - 1),
        )
        new_bottom, bottom_match = best_local_row(
            old_bottom, "bottom", bottom_rows, profile,
            new_top + minimum_fragment_height, next_top,
        )
        if new_bottom - new_top < minimum_fragment_height or new_bottom > next_top:
            new_top, new_bottom = old_top, old_bottom
        item["top"], item["bottom"] = new_top, new_bottom
        if new_top != old_top or new_bottom != old_bottom:
            item["manual_reference_adjusted"] = True
        item["manual_reference_support"] = {
            "top": top_match,
            "bottom": bottom_match,
        }

    # Context proposals use their own reference family and remain between the
    # neighbouring question fragments, if those are present.
    ordered_contexts = [item for item in result if item.get("type") == "context"]
    for item in ordered_contexts:
        profile = profiles_by_type.get("context") or {}
        old_top, old_bottom = int(item["top"]), int(item["bottom"])
        previous_questions = [
            question for question in ordered_questions
            if int(question["bottom"]) <= old_top
        ]
        next_questions = [
            question for question in ordered_questions
            if int(question["top"]) >= old_bottom
        ]
        lower = int(max(previous_questions, key=lambda x: x["bottom"])["bottom"]) if previous_questions else 0
        upper = int(min(next_questions, key=lambda x: x["top"])["top"]) if next_questions else image_height
        new_top, top_match = best_local_row(
            old_top, "top", top_rows, profile, lower, min(old_bottom - minimum_fragment_height, upper - minimum_fragment_height)
        )
        new_bottom, bottom_match = best_local_row(
            old_bottom, "bottom", bottom_rows, profile, new_top + minimum_fragment_height, upper
        )
        if new_bottom - new_top < minimum_fragment_height or new_top < lower or new_bottom > upper:
            new_top, new_bottom = old_top, old_bottom
        item["top"], item["bottom"] = new_top, new_bottom
        if new_top != old_top or new_bottom != old_bottom:
            item["manual_reference_adjusted"] = True
        item["manual_reference_support"] = {
            "top": top_match,
            "bottom": bottom_match,
        }

    # A final safeguard protects all question fragments from overlapping after
    # a series of locally selected white rows.
    for index in range(1, len(ordered_questions)):
        previous = ordered_questions[index - 1]
        current = ordered_questions[index]
        if float(previous["bottom"]) > float(current["top"]):
            original = original_by_id.get(str(current.get("id")))
            if original is not None:
                current["top"] = int(original["top"])
                current["bottom"] = int(original["bottom"])
            current.pop("manual_reference_adjusted", None)
            current.pop("manual_reference_support", None)
    return sorted(
        result,
        key=lambda item: (float(item.get("top", 0)), 0 if item.get("type") == "context" else 1),
    )


def build_boundary_learning_profile(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Leer grenscorrecties per documenttype, zijde en visuele paginavorm.

    Oudere feedback met alleen vijf geometrische kenmerken blijft bruikbaar.
    Nieuwe feedback wordt afzonderlijk per boven- en onderrand gegroepeerd op
    witte banden, kaders, lijnen, koppen en terugkerende header/footer-indeling.
    Een visuele regel wordt pas actief bij minimaal vijf grenzen uit drie
    onafhankelijke examens.
    """
    by_type: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for record in latest_feedback_snapshots(records):
        if not record.get("stage", "").startswith("fragment_boundaries:"):
            continue
        document_type = record["stage"].split(":", 1)[1]
        for example in record.get("accepted", {}).get("examples", []):
            if isinstance(example, dict):
                by_type[document_type].append({
                    **example,
                    "exam_id": record.get("exam_id"),
                })

    result = {}
    for document_type, examples in by_type.items():
        # Alleen voorbeelden met een echte automatische-versus-handmatige
        # vergelijking leveren offsets op. Handmatige eindresultaten zonder
        # nulmeting blijven uitsluitend visuele referenties.
        paired_examples = [
            item for item in examples
            if any(
                isinstance(item.get(field), (int, float))
                and not isinstance(item.get(field), bool)
                for field in ("start_offset", "end_offset")
            )
        ]
        paired_exam_ids = {
            str(item["exam_id"]) for item in paired_examples if item.get("exam_id")
        }

        # Legacy-groepen blijven uitsluitend als terugval beschikbaar wanneer
        # een documenttype nog geen visueel verrijkte feedback heeft. Een
        # layoutfamilie telt alleen de werkelijk beschikbare offsetmetingen.
        by_layout: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for example in paired_examples:
            features = example.get("layout_features")
            if isinstance(features, dict) and features:
                by_layout[_boundary_layout_key(features)].append(example)

        layout_profiles = {}
        for layout_key, layout_examples in by_layout.items():
            layout_exam_ids = {
                str(item["exam_id"]) for item in layout_examples if item.get("exam_id")
            }
            layout_start_offsets = [
                float(item["start_offset"]) for item in layout_examples
                if isinstance(item.get("start_offset"), (int, float))
                and not isinstance(item.get("start_offset"), bool)
            ]
            layout_end_offsets = [
                float(item["end_offset"]) for item in layout_examples
                if isinstance(item.get("end_offset"), (int, float))
                and not isinstance(item.get("end_offset"), bool)
            ]
            layout_profiles[layout_key] = {
                "examples": len(layout_examples),
                "independent_exams": len(layout_exam_ids),
                "active": (
                    len(layout_examples) >= MIN_BOUNDARY_EXAMPLES
                    and len(layout_exam_ids) >= MIN_BOUNDARY_EXAMS
                ),
                "median_start_offset": _exam_balanced_median(layout_examples, "start_offset"),
                "median_end_offset": _exam_balanced_median(layout_examples, "end_offset"),
                "offset_weighting": "median_of_exam_medians",
                "start_examples": len(layout_start_offsets),
                "end_examples": len(layout_end_offsets),
            }

        visual_examples: dict[str, list[dict[str, Any]]] = {"top": [], "bottom": []}
        visual_cases: dict[str, list[dict[str, Any]]] = {"top": [], "bottom": []}
        for example in paired_examples:
            exam_id = example.get("exam_id")
            for edge, feature_field, offset_field in (
                ("top", "start_layout_features", "start_offset"),
                ("bottom", "end_layout_features", "end_offset"),
            ):
                features = example.get(feature_field)
                offset = example.get(offset_field)
                if (
                    isinstance(features, dict) and features
                    and isinstance(offset, (int, float))
                    and not isinstance(offset, bool)
                ):
                    visual_examples[edge].append({
                        "features": features,
                        "offset": float(offset),
                        "exam_id": str(exam_id) if exam_id else None,
                    })
                    visual_cases[edge].append({
                        "features": dict(features),
                        "offset": float(offset),
                        "exam_id": str(exam_id) if exam_id else None,
                    })

        manual_reference_examples: dict[str, list[dict[str, Any]]] = {
            "top": [], "bottom": [],
        }
        manual_reference_cases: dict[str, list[dict[str, Any]]] = {
            "top": [], "bottom": [],
        }
        for example in examples:
            exam_id = example.get("exam_id")
            for edge, feature_field in (
                ("top", "accepted_start_layout_features"),
                ("bottom", "accepted_end_layout_features"),
            ):
                features = example.get(feature_field)
                if isinstance(features, dict) and features:
                    manual_reference_examples[edge].append({
                        "features": features,
                        "exam_id": str(exam_id) if exam_id else None,
                    })
                    manual_reference_cases[edge].append({
                        "features": dict(features),
                        "exam_id": str(exam_id) if exam_id else None,
                    })

        manual_reference_profiles: dict[str, dict[str, Any]] = {
            "top": {}, "bottom": {},
        }
        for edge, edge_examples in manual_reference_examples.items():
            groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for example in edge_examples:
                exact_key, core_key = _visual_edge_keys(example["features"])
                groups[exact_key].append(example)
                groups[core_key].append(example)
            for key, group in groups.items():
                independent = {
                    item["exam_id"] for item in group if item.get("exam_id")
                }
                manual_reference_profiles[edge][key] = {
                    "examples": len(group),
                    "independent_exams": len(independent),
                    "active": (
                        len(group) >= MIN_BOUNDARY_EXAMPLES
                        and len(independent) >= MIN_BOUNDARY_EXAMS
                    ),
                }

        visual_profiles: dict[str, dict[str, Any]] = {"top": {}, "bottom": {}}
        for edge, edge_examples in visual_examples.items():
            groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for example in edge_examples:
                exact_key, core_key = _visual_edge_keys(example["features"])
                # Exact en bredere kernfamilie worden apart geteld. De
                # toepassing kiest de meest specifieke familie die actief is.
                groups[exact_key].append(example)
                groups[core_key].append(example)
            for key, group in groups.items():
                independent = {
                    item["exam_id"] for item in group if item.get("exam_id")
                }
                visual_profiles[edge][key] = {
                    "examples": len(group),
                    "independent_exams": len(independent),
                    "active": (
                        len(group) >= MIN_BOUNDARY_EXAMPLES
                        and len(independent) >= MIN_BOUNDARY_EXAMS
                    ),
                    "median_offset": _exam_balanced_median(group, "offset"),
                    "offset_weighting": "median_of_exam_medians",
                }

        result[document_type] = {
            # Deze aantallen gaan uitsluitend over vergeleken automatische
            # en handmatige grenzen; handmatige referenties staan apart.
            "examples": len(paired_examples),
            "independent_exams": len(paired_exam_ids),
            "manual_reference_examples": sum(
                len(items) for items in manual_reference_examples.values()
            ),
            "active": (
                len(paired_examples) >= MIN_BOUNDARY_EXAMPLES
                and len(paired_exam_ids) >= MIN_BOUNDARY_EXAMS
            ),
            "median_start_offset": _exam_balanced_median(paired_examples, "start_offset"),
            "median_end_offset": _exam_balanced_median(paired_examples, "end_offset"),
            "offset_weighting": "median_of_exam_medians",
            "layout_profiles": layout_profiles,
            "visual_profiles": visual_profiles,
            "visual_cases": visual_cases,
            "manual_reference_profiles": manual_reference_profiles,
            "manual_reference_cases": manual_reference_cases,
        }
    return result



def build_context_range_feedback(
    automatic_contexts: list[dict[str, Any]],
    accepted_contexts: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Maak inhoudsvrije feedback over docentcorrecties op contextbereiken.

    Alleen de breedte van het voorgestelde/aanvaarde bereik en de relatieve
    begin-/eindverschuiving worden bewaard. Contexttitels, teksten, afbeeldings-
    paden, vraag-ID's en examenpagina's komen niet in de leerdataset.
    """
    if not isinstance(automatic_contexts, list) or not isinstance(accepted_contexts, list):
        return None
    automatic_by_id = {
        str(item.get("id")): item for item in automatic_contexts
        if isinstance(item, dict) and item.get("id") is not None
    }
    accepted_by_id = {
        str(item.get("id")): item for item in accepted_contexts
        if isinstance(item, dict) and item.get("id") is not None
    }
    if not automatic_by_id or set(automatic_by_id) != set(accepted_by_id):
        return None

    automatic_records = []
    accepted_records = []
    range_changes = []
    for context_id in sorted(automatic_by_id):
        before = automatic_by_id[context_id]
        after = accepted_by_id[context_id]
        values = (
            before.get("from_question"), before.get("to_question"),
            after.get("from_question"), after.get("to_question"),
        )
        if any(not isinstance(value, int) or isinstance(value, bool) for value in values):
            continue
        suggested_from, suggested_to, accepted_from, accepted_to = values
        if suggested_from > suggested_to or accepted_from > accepted_to:
            continue
        automatic_records.append({
            "suggested_range_size": suggested_to - suggested_from + 1,
        })
        accepted_records.append({
            "accepted_range_size": accepted_to - accepted_from + 1,
        })
        range_changes.append({
            "start_shift": accepted_from - suggested_from,
            "end_shift": accepted_to - suggested_to,
        })

    if not range_changes:
        return None
    return {
        "automatic": {"contexts": automatic_records},
        "accepted": {"contexts": accepted_records},
        "summary": {
            "context_range_changes": range_changes,
            "reviewed_by_user": True,
            "context_count": len(range_changes),
        },
    }


def build_context_learning_profile(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Leer contextbereikcorrecties uit onafhankelijke, laatste reviews."""
    changes = []
    exam_ids: set[str] = set()
    for record in latest_feedback_snapshots(records):
        if record.get("stage") != "fragment_review":
            continue
        exam_id = record.get("exam_id")
        if exam_id:
            exam_ids.add(str(exam_id))
        for item in record.get("summary", {}).get("context_range_changes", []):
            # Nieuwere privacyvriendelijke records slaan alleen relatieve
            # verschuivingen op. Oudere records met absolute vraagbereiken
            # blijven leesbaar voor backwards compatibility.
            if all(isinstance(item.get(key), int) and not isinstance(item.get(key), bool)
                   for key in ("start_shift", "end_shift")):
                changes.append({
                    "start_shift": item["start_shift"],
                    "end_shift": item["end_shift"],
                })
            elif all(isinstance(item.get(key), int) and not isinstance(item.get(key), bool)
                     for key in ("suggested_from", "suggested_to", "accepted_from", "accepted_to")):
                changes.append({
                    "start_shift": item["accepted_from"] - item["suggested_from"],
                    "end_shift": item["accepted_to"] - item["suggested_to"],
                })
    return {
        "examples": len(changes),
        "independent_exams": len(exam_ids),
        "active": (
            len(changes) >= MIN_EXAMPLES_PER_FEATURE
            and len(exam_ids) >= MIN_INDEPENDENT_EXAMS_PER_FEATURE
        ),
        "median_start_shift": _median([item["start_shift"] for item in changes]),
        "median_end_shift": _median([item["end_shift"] for item in changes]),
    }


def apply_context_range_learning(
    contexts: list[dict[str, Any]],
    profile: dict[str, Any],
    question_numbers: set[int],
) -> list[dict[str, Any]]:
    """Pas voldoende onderbouwde contextbereikcorrecties toe op nieuwe voorstellen.

    Alleen nog niet handmatig gecontroleerde voorstellen worden aangepast.
    De aanpassing blijft zichtbaar als metadata en de docent houdt de normale
    visuele review. Een opgeslagen contextbeslissing wordt later door de
    workflowlaag over dit voorstel heen gezet.
    """
    adjusted = []
    numbers = sorted(question_numbers)
    if not profile.get("active"):
        return [dict(item) for item in contexts]
    for original in contexts:
        item = dict(original)
        if item.get("reviewed"):
            adjusted.append(item)
            continue
        start = int(item.get("from_question", 0))
        end = int(item.get("to_question", start))
        proposed_start = start + int(profile.get("median_start_shift") or 0)
        proposed_end = end + int(profile.get("median_end_shift") or 0)
        # Beperk de grenzen tot bestaande vragen en voorkom een omgekeerd
        # bereik wanneer historische correcties op een klein examen landen.
        proposed_start = min(numbers, key=lambda number: abs(number - proposed_start)) if numbers else start
        proposed_end = min(numbers, key=lambda number: abs(number - proposed_end)) if numbers else end
        if proposed_start > proposed_end:
            proposed_start, proposed_end = start, end
        item["from_question"] = proposed_start
        item["to_question"] = proposed_end
        item["learning_adjusted"] = (proposed_start != start or proposed_end != end)
        item["learning_correction"] = {
            "start_shift": int(profile.get("median_start_shift") or 0),
            "end_shift": int(profile.get("median_end_shift") or 0),
            "examples": profile.get("examples", 0),
        }
        adjusted.append(item)
    return adjusted



def learned_boundary_overrides(
    accepted_starts: list[dict[str, Any]],
    page_heights: list[float],
    profile: dict[str, Any],
    *,
    margin_points: float = 10.0,
) -> dict[int, dict[str, float]]:
    """Maak voorlopige fragmentgrenzen uit geleerde offsets.

    Deze helper levert alleen voorstellen. De caller moet reeds opgeslagen
    docentoverrides erna samenvoegen, zodat expliciete correcties altijd winnen.
    """
    if not profile.get("active") or not accepted_starts or not page_heights:
        return {}
    ordered = sorted(
        accepted_starts,
        key=lambda item: (int(item["page_index"]), float(item["pdf_bbox"][1])),
    )
    result: dict[int, dict[str, float]] = {}
    start_offset = float(profile.get("median_start_offset") or 0)
    end_offset = float(profile.get("median_end_offset") or 0)
    for index, start in enumerate(ordered):
        next_start = ordered[index + 1] if index + 1 < len(ordered) else None
        first_page = int(start["page_index"])
        last_page = int(next_start["page_index"]) if next_start else len(page_heights) - 1
        if not 0 <= first_page < len(page_heights) or not 0 <= last_page < len(page_heights):
            continue
        default_end = (
            float(next_start["pdf_bbox"][1])
            if next_start and int(next_start["page_index"]) == last_page
            else float(page_heights[last_page])
        )
        end_y = default_end + end_offset
        if next_start and int(next_start["page_index"]) == last_page:
            end_y -= margin_points
        result[int(start["question_number"])] = {
            "start_y": float(start["pdf_bbox"][1]) + start_offset,
            "end_y": end_y,
        }
    return result


def apply_stitched_boundary_learning(
    selections: list[dict[str, Any]],
    profile: dict[str, Any],
    white_row_ranges: list[list[int]],
    image_height: int,
    *,
    minimum_fragment_height: int = 12,
) -> list[dict[str, Any]]:
    """Pas alleen onderbouwde randcorrecties toe en blijf binnen de witstroken.

    Top- en bottom-offsets worden onafhankelijk geleerd. Een visuele familie
    heeft voorrang; een geometrische legacy-familie wordt alleen gebruikt
    zolang voor dit documenttype nog geen visuele feedback beschikbaar is.
    """
    if not selections or not white_row_ranges:
        return [dict(item) for item in selections]

    top_rows = sorted({int(end) for _start, end in white_row_ranges})
    bottom_rows = sorted({int(start) for start, _end in white_row_ranges})
    visual_profiles = profile.get("visual_profiles") or {}
    has_visual_learning = bool(visual_profiles.get("top") or visual_profiles.get("bottom"))

    questions = sorted(
        (dict(item) for item in selections if item.get("type") == "vraag"),
        key=lambda item: (float(item.get("top", 0)), float(item.get("bottom", 0))),
    )
    if not questions:
        return [dict(item) for item in selections]

    def edge_offset(item: dict[str, Any], edge: str) -> tuple[float, bool, str]:
        features = item.get("start_layout_features" if edge == "top" else "end_layout_features")
        if isinstance(features, dict) and features:
            visual_profile = _visual_edge_profile(profile, edge, features)
            if visual_profile is not None:
                return float(visual_profile.get("median_offset") or 0), True, "visual"
            if has_visual_learning:
                return 0.0, False, "unconfirmed_visual_layout"

        geometry = item.get("layout_features", {})
        if isinstance(geometry, dict) and geometry:
            key = _boundary_layout_key(geometry)
            legacy = profile.get("layout_profiles", {}).get(key, {})
            field = "median_start_offset" if edge == "top" else "median_end_offset"
            # Handmatige-only reviews hebben geen offsets. Een ontbrekende
            # mediaan mag dus nooit als actieve nulcorrectie worden toegepast.
            if legacy.get("active") and not has_visual_learning and legacy.get(field) is not None:
                return float(legacy[field]), True, "legacy_layout"
            return 0.0, False, "unconfirmed_geometry"

        if profile.get("active") and not has_visual_learning:
            field = "median_start_offset" if edge == "top" else "median_end_offset"
            if profile.get(field) is not None:
                return float(profile[field]), True, "legacy_global"
        return 0.0, False, "no_matching_profile"

    adjusted_tops: list[int] = []
    top_learning: list[tuple[float, bool, str]] = []
    previous_original_bottom = 0
    for original in questions:
        original_top = int(round(float(original.get("top", 0))))
        original_bottom = int(round(float(original.get("bottom", image_height))))
        offset, active, source = edge_offset(original, "top")
        top_learning.append((offset, active, source))
        if not active:
            adjusted_tops.append(original_top)
            previous_original_bottom = original_bottom
            continue
        target_top = original_top + offset
        lower_limit = max(0, previous_original_bottom)
        upper_limit = min(image_height - 1, original_bottom - minimum_fragment_height)
        valid_tops = [row for row in top_rows if lower_limit <= row <= upper_limit]
        new_top = min(valid_tops, key=lambda row: abs(row - target_top)) if valid_tops else original_top
        adjusted_tops.append(int(new_top))
        previous_original_bottom = original_bottom

    adjusted_questions: list[dict[str, Any]] = []
    for index, original in enumerate(questions):
        original_top = int(round(float(original.get("top", 0))))
        original_bottom = int(round(float(original.get("bottom", image_height))))
        new_top = adjusted_tops[index]
        next_top = adjusted_tops[index + 1] if index + 1 < len(adjusted_tops) else image_height
        start_offset, start_active, start_source = top_learning[index]
        end_offset, end_active, end_source = edge_offset(original, "bottom")
        if not start_active and not end_active:
            # Geen voldoende onderbouwde familie: laat de hele selectie exact
            # staan en markeer haar niet als een door het leerproces gewijzigde grens.
            adjusted_questions.append(original)
            continue
        target_bottom = original_bottom + (end_offset if end_active else 0.0)
        valid_bottoms = [
            row for row in bottom_rows
            if new_top + minimum_fragment_height <= row <= next_top
        ]
        new_bottom = (
            min(valid_bottoms, key=lambda row: abs(row - target_bottom))
            if end_active and valid_bottoms else original_bottom
        )
        if (
            new_bottom - new_top < minimum_fragment_height
            or (index + 1 < len(adjusted_tops) and new_bottom > adjusted_tops[index + 1])
        ):
            new_top, new_bottom = original_top, original_bottom

        original.update({
            "top": int(new_top),
            "bottom": int(new_bottom),
            "learning_adjusted": bool(new_top != original_top or new_bottom != original_bottom),
            "learning_offsets_pixels": {
                "start": round(start_offset if start_active else 0.0, 2),
                "end": round(end_offset if end_active else 0.0, 2),
            },
            "learning_boundary_sources": {"top": start_source, "bottom": end_source},
            "learning_start_features": dict(original.get("start_layout_features") or {}),
            "learning_end_features": dict(original.get("end_layout_features") or {}),
            "learning_examples": int(profile.get("examples", 0)),
        })
        adjusted_questions.append(original)

    non_questions = [dict(item) for item in selections if item.get("type") != "vraag"]
    return sorted(
        [*non_questions, *adjusted_questions],
        key=lambda item: (float(item.get("top", 0)), 0 if item.get("type") == "context" else 1),
    )



def apply_stitched_context_learning(
    selections: list[dict[str, Any]],
    profile: dict[str, Any],
    white_row_ranges: list[list[int]],
    image_height: int,
    question_selections: list[dict[str, Any]],
    *,
    leading_top: int = 0,
    minimum_fragment_height: int = 12,
) -> list[dict[str, Any]]:
    """Leer contextgrenzen los van vraaggrenzen, binnen aangrenzende vragen."""
    if not selections or not white_row_ranges:
        return [dict(item) for item in selections]

    top_rows = sorted({int(end) for _start, end in white_row_ranges})
    bottom_rows = sorted({int(start) for start, _end in white_row_ranges})
    ordered_questions = sorted(
        (item for item in question_selections if item.get("type") == "vraag"),
        key=lambda item: float(item.get("top", 0)),
    )
    by_number = {
        int(number): item
        for item in ordered_questions
        for number in item.get("question_numbers", [])
    }
    visual_profiles = profile.get("visual_profiles") or {}
    has_visual_learning = bool(visual_profiles.get("top") or visual_profiles.get("bottom"))
    adjusted: list[dict[str, Any]] = []

    for original in selections:
        item = dict(original)
        if item.get("type") != "context":
            adjusted.append(item)
            continue

        numbers = sorted({
            int(number) for number in item.get("question_numbers", [])
            if isinstance(number, int) and not isinstance(number, bool)
        })
        first_question = by_number.get(numbers[0]) if numbers else None
        if first_question is None:
            adjusted.append(item)
            continue

        def edge_offset(edge: str) -> tuple[float, bool]:
            features = item.get("start_layout_features" if edge == "top" else "end_layout_features")
            if isinstance(features, dict) and features:
                matched = _visual_edge_profile(profile, edge, features)
                if matched is not None:
                    return float(matched.get("median_offset") or 0), True
                if has_visual_learning:
                    return 0.0, False

            geometry = item.get("layout_features", {})
            if isinstance(geometry, dict) and geometry:
                legacy = profile.get("layout_profiles", {}).get(_boundary_layout_key(geometry), {})
                field = "median_start_offset" if edge == "top" else "median_end_offset"
                if legacy.get("active") and not has_visual_learning and legacy.get(field) is not None:
                    return float(legacy[field]), True
                return 0.0, False

            if profile.get("active") and not has_visual_learning:
                field = "median_start_offset" if edge == "top" else "median_end_offset"
                if profile.get(field) is not None:
                    return float(profile[field]), True
            return 0.0, False

        first_top = int(round(float(first_question["top"])))
        previous_questions = [
            question for question in ordered_questions
            if float(question.get("top", 0)) < first_top
        ]
        lower_limit = (
            int(round(float(previous_questions[-1]["bottom"])))
            if previous_questions else int(leading_top)
        )
        upper_limit = first_top
        original_top = int(round(float(item.get("top", 0))))
        original_bottom = int(round(float(item.get("bottom", image_height))))
        start_offset, start_active = edge_offset("top")
        end_offset, end_active = edge_offset("bottom")
        if not start_active and not end_active:
            adjusted.append(item)
            continue

        target_top = original_top + (start_offset if start_active else 0.0)
        target_bottom = original_bottom + (end_offset if end_active else 0.0)
        valid_tops = [
            row for row in top_rows
            if lower_limit <= row <= upper_limit - minimum_fragment_height
        ]
        valid_bottoms = [
            row for row in bottom_rows
            if lower_limit + minimum_fragment_height <= row <= upper_limit
        ]
        if not valid_tops or not valid_bottoms:
            adjusted.append(item)
            continue

        new_top = min(valid_tops, key=lambda row: abs(row - target_top)) if start_active else original_top
        new_bottom = min(valid_bottoms, key=lambda row: abs(row - target_bottom)) if end_active else original_bottom
        if new_bottom - new_top < minimum_fragment_height:
            adjusted.append(item)
            continue

        item.update({
            "top": int(new_top),
            "bottom": int(new_bottom),
            "learning_adjusted": bool(new_top != original_top or new_bottom != original_bottom),
            "learning_offsets_pixels": {
                "start": round(start_offset if start_active else 0.0, 2),
                "end": round(end_offset if end_active else 0.0, 2),
            },
            "learning_examples": int(profile.get("examples", 0)),
        })
        adjusted.append(item)

    return sorted(
        adjusted,
        key=lambda item: (float(item.get("top", 0)), 0 if item.get("type") == "context" else 1),
    )


def restore_question_context_overlaps(
    selections: list[dict[str, Any]],
    detector_baseline: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Undo learned boundary moves that make question and context fragments overlap.

    Learning and manual-reference hints adjust question and context edges
    independently. Restore only participants in resulting conflicts to their
    original, normalised detector coordinates. Unrelated learned improvements
    remain intact. This is for new automatic proposals only, never saved
    teacher selections.
    """
    current = [dict(item) for item in selections]
    baseline: dict[str, dict[str, Any]] = {}

    def valid_bounds(item: dict[str, Any]) -> tuple[float, float]:
        top, bottom = item.get("top"), item.get("bottom")
        if (
            not isinstance(top, (int, float)) or isinstance(top, bool)
            or not isinstance(bottom, (int, float)) or isinstance(bottom, bool)
            or float(bottom) <= float(top)
        ):
            raise ValueError("Vraag-/contextfragment heeft ongeldige grenzen.")
        return float(top), float(bottom)

    def has_cross_type_overlap(items: list[dict[str, Any]]) -> bool:
        questions = [item for item in items if item.get("type") == "vraag"]
        contexts = [item for item in items if item.get("type") == "context"]
        for question in questions:
            q_top, q_bottom = valid_bounds(question)
            for context in contexts:
                c_top, c_bottom = valid_bounds(context)
                if min(q_bottom, c_bottom) > max(q_top, c_top):
                    return True
        return False

    for item in detector_baseline:
        if item.get("type") not in {"vraag", "context"}:
            continue
        identifier = item.get("id")
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("Automatisch fragment mist een stabiele selectie-id.")
        if identifier in baseline:
            raise ValueError(f"Dubbele selectie-id in automatische nulmeting: {identifier}.")
        valid_bounds(item)
        baseline[identifier] = item

    if has_cross_type_overlap(detector_baseline):
        raise ValueError(
            "De oorspronkelijke automatische vraag- en contextfragmenten overlappen; "
            "de nulmeting is niet veilig als herstelbasis."
        )

    current_ids: set[str] = set()
    for item in current:
        if item.get("type") not in {"vraag", "context"}:
            continue
        identifier = item.get("id")
        if not isinstance(identifier, str) or not identifier:
            raise ValueError("Automatisch fragment mist een stabiele selectie-id.")
        if identifier in current_ids:
            raise ValueError(f"Dubbele selectie-id in automatische voorstellen: {identifier}.")
        current_ids.add(identifier)
        valid_bounds(item)

    # Restore repeatedly: moving one fragment back can expose a second
    # conflict that was hidden by the first learned move.
    restored_ids: set[str] = set()
    while True:
        questions = [item for item in current if item.get("type") == "vraag"]
        contexts = [item for item in current if item.get("type") == "context"]
        conflicts: set[str] = set()
        for question in questions:
            q_top, q_bottom = valid_bounds(question)
            for context in contexts:
                c_top, c_bottom = valid_bounds(context)
                if min(q_bottom, c_bottom) > max(q_top, c_top):
                    conflicts.add(str(question["id"]))
                    conflicts.add(str(context["id"]))
        if not conflicts:
            break

        changed = False
        for item in current:
            identifier = str(item.get("id") or "")
            if identifier not in conflicts or identifier in restored_ids:
                continue
            original = baseline.get(identifier)
            if original is None:
                raise ValueError(
                    f"Overlapguard kan selectie {identifier} niet naar de nulmeting terugzetten."
                )
            if original.get("type") != item.get("type"):
                raise ValueError(f"Fragmenttype van selectie {identifier} wijkt af van de nulmeting.")
            original_top, original_bottom = valid_bounds(original)
            item["top"], item["bottom"] = original_top, original_bottom
            item["overlap_guard_reverted"] = True
            restored_ids.add(identifier)
            changed = True
        if not changed:
            raise ValueError(
                "Vraag- en contextfragmenten blijven overlappen na herstel naar de automatische nulmeting."
            )

    if has_cross_type_overlap(current):
        raise ValueError("De automatische voorstellen bevatten nog vraag/context-overlap.")

    return sorted(
        current,
        key=lambda item: (float(item.get("top", 0)), 0 if item.get("type") == "context" else 1),
    )
