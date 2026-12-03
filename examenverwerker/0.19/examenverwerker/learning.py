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
from typing import Any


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


def _boundary_layout_key(features: dict[str, Any]) -> str:
    """Maak een stabiele sleutel van de lokale pagina-/fragmentindeling."""
    keys = (
        "vertical_zone", "fragment_height_band", "page_shape",
        "top_whitespace_band", "bottom_whitespace_band",
    )
    return "|".join(f"{key}={features.get(key, 'unknown')}" for key in keys)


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
) -> dict[str, Any] | None:
    """Vergelijk handmatig goedgekeurde vraaggrenzen met de ruwe voorstellen.

    Layoutkenmerken komen van het automatische voorstel, niet van de
    gecorrigeerde uitsnede. Daardoor blijft de geleerde correctie gekoppeld
    aan de layout waarvoor de detector het voorstel deed. De helper bewaart
    alleen vraagnummers, relatieve pixelverschillen en discrete layoutvelden;
    geen PDF-tekst, labels of afbeeldingen.
    """
    automatic_by_number: dict[int, dict[str, Any]] = {}
    for item in automatic_selections:
        if not isinstance(item, dict) or item.get("type") != "vraag":
            continue
        features = item.get("layout_features")
        if not isinstance(features, dict) or not features:
            features = stitched_boundary_layout_features(
                item, page_metadata, white_row_ranges
            )
        if not features:
            # Zonder bronpagina-layout is de correctie niet veilig aan een
            # vergelijkbare bladspiegel te koppelen; sla deze casus over.
            continue
        for raw_number in item.get("question_numbers", []):
            try:
                number = int(raw_number)
            except (TypeError, ValueError):
                continue
            automatic_by_number.setdefault(number, {
                "question_number": number,
                "top": round(float(item.get("top", 0)), 2),
                "bottom": round(float(item.get("bottom", 0)), 2),
                "layout_features": dict(features),
            })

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
            automatic_examples.append(dict(proposal))
            accepted_examples.append({
                "question_number": number,
                "start_offset": round(accepted_top - float(proposal["top"]), 2),
                "end_offset": round(accepted_bottom - float(proposal["bottom"]), 2),
                "layout_features": dict(proposal["layout_features"]),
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
        },
    }


def build_boundary_learning_profile(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Leer grenscorrecties uit de laatste review per examen en documenttype.

    De offsets zijn pixels voor stitched-reviews en PDF-punten voor de oudere
    documentreviews. De stage houdt die coördinatenstelsels gescheiden. Een
    profiel wordt pas actief bij voldoende voorbeelden uit meerdere examens.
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
        starts = [
            float(item["start_offset"]) for item in examples
            if isinstance(item.get("start_offset"), (int, float))
        ]
        ends = [
            float(item["end_offset"]) for item in examples
            if isinstance(item.get("end_offset"), (int, float))
        ]
        exam_ids = {
            str(item["exam_id"]) for item in examples if item.get("exam_id")
        }

        # Per-layoutprofielen vereisen dezelfde spreiding over examens als het
        # algemene profiel. Meerdere vragen uit één examen vormen geen
        # onafhankelijke bevestigingen van een layoutpatroon.
        by_layout: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for example in examples:
            features = example.get("layout_features")
            if isinstance(features, dict) and features:
                by_layout[_boundary_layout_key(features)].append(example)

        layout_profiles = {}
        for layout_key, layout_examples in by_layout.items():
            layout_starts = [
                float(item["start_offset"]) for item in layout_examples
                if isinstance(item.get("start_offset"), (int, float))
            ]
            layout_ends = [
                float(item["end_offset"]) for item in layout_examples
                if isinstance(item.get("end_offset"), (int, float))
            ]
            layout_exam_ids = {
                str(item["exam_id"]) for item in layout_examples if item.get("exam_id")
            }
            layout_profiles[layout_key] = {
                "examples": len(layout_examples),
                "independent_exams": len(layout_exam_ids),
                "active": (
                    len(layout_examples) >= MIN_BOUNDARY_EXAMPLES
                    and len(layout_exam_ids) >= MIN_BOUNDARY_EXAMS
                ),
                "median_start_offset": _median(layout_starts),
                "median_end_offset": _median(layout_ends),
            }

        result[document_type] = {
            "examples": len(examples),
            "independent_exams": len(exam_ids),
            "active": (
                len(examples) >= MIN_BOUNDARY_EXAMPLES
                and len(exam_ids) >= MIN_BOUNDARY_EXAMS
            ),
            "median_start_offset": _median(starts),
            "median_end_offset": _median(ends),
            "layout_profiles": layout_profiles,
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
    """Pas geleerde pixelcorrecties veilig toe op nieuwe stitchvoorstellen.

    De moderne fragmentreview werkt uitsluitend met pixelrijen van de lange
    examenafbeelding. De feedback gebruikt daarom exact dezelfde eenheid.
    Er vindt geen impliciete omzetting van PDF-punten naar pixels plaats.

    De functie werkt in twee fasen:
    1. Bepaal de nieuwe bovenranden, maar laat die nooit over de oorspronkelijke
       onderrand van de vorige vraag schuiven.
    2. Bepaal de onderranden binnen de ruimte tot de nieuwe bovenrand van de
       volgende vraag.

    Iedere grens wordt op een volledige witte strook geplaatst. Als een
    correctie geen veilige fragmenthoogte oplevert, blijft het oorspronkelijke
    voorstel voor die vraag behouden. Contextfragmenten veranderen niet.
    """
    if not profile.get("active") or not selections or not white_row_ranges:
        return [dict(item) for item in selections]

    # Bovenranden van vraagfragmenten vallen op de onderste rij van een witte
    # strook; onderranden vallen op de bovenste rij van een witte strook.
    top_rows = sorted({int(end) for _start, end in white_row_ranges})
    bottom_rows = sorted({int(start) for start, _end in white_row_ranges})
    global_start_offset = float(profile.get("median_start_offset") or 0)
    global_end_offset = float(profile.get("median_end_offset") or 0)

    questions = sorted(
        (dict(item) for item in selections if item.get("type") == "vraag"),
        key=lambda item: (float(item.get("top", 0)), float(item.get("bottom", 0))),
    )
    if not questions:
        return [dict(item) for item in selections]

    # Fase 1: bovenranden bepalen. Een nieuwe vraag mag niet terugschuiven
    # over de oorspronkelijke onderrand van de voorgaande vraag.
    adjusted_tops: list[int] = []
    previous_original_bottom = 0
    for original in questions:
        original_top = int(round(float(original.get("top", 0))))
        original_bottom = int(round(float(original.get("bottom", image_height))))
        layout_features = original.get("layout_features", {})
        layout_key = _boundary_layout_key(layout_features) if isinstance(layout_features, dict) else ""
        layout_profile = profile.get("layout_profiles", {}).get(layout_key, {})
        if layout_features and not layout_profile.get("active"):
            # Moderne reviews bevatten expliciete kenmerken van de bladspiegel.
            # Als die exacte layoutfamilie nog niet in meerdere examens is
            # bevestigd, gebruiken we nadrukkelijk geen algemeen pixelgemiddelde.
            # Een verschoven grens uit een andere layout kan anders een heel
            # fragment verkeerd afsnijden. Laat deze vraag daarom ongewijzigd.
            adjusted_tops.append(original_top)
            previous_original_bottom = original_bottom
            continue
        if not layout_features:
            # Alleen oudere feedback zonder layoutkenmerken mag terugvallen op
            # het algemene profiel. Nieuwe feedback wordt per layout beoordeeld.
            layout_profile = profile
        layout_start = layout_profile.get("median_start_offset")
        start_offset = float(global_start_offset if layout_start is None else layout_start)
        target_top = original_top + start_offset
        lower_limit = max(0, previous_original_bottom)
        upper_limit = min(image_height - 1, original_bottom - minimum_fragment_height)
        valid_tops = [
            row for row in top_rows if lower_limit <= row <= upper_limit
        ]
        if valid_tops:
            new_top = min(valid_tops, key=lambda row: abs(row - target_top))
        else:
            # De bronselectie is al gevalideerd. Als de leerregel hier geen
            # veilige witte grens kan vinden, gebruik dan de originele grens.
            new_top = original_top
        adjusted_tops.append(int(new_top))
        previous_original_bottom = original_bottom

    # Fase 2: onderranden bepalen. De bovengrens is de aangepaste start van
    # de volgende vraag, niet de oude start. Zo kan een startcorrectie nooit
    # een overlap met het voorgaande vraagfragment veroorzaken.
    adjusted_questions: list[dict[str, Any]] = []
    for index, original in enumerate(questions):
        original_top = int(round(float(original.get("top", 0))))
        original_bottom = int(round(float(original.get("bottom", image_height))))
        new_top = adjusted_tops[index]
        next_top = (
            adjusted_tops[index + 1]
            if index + 1 < len(adjusted_tops) else image_height
        )
        layout_features = original.get("layout_features", {})
        layout_key = _boundary_layout_key(layout_features) if isinstance(layout_features, dict) else ""
        layout_profile = profile.get("layout_profiles", {}).get(layout_key, {})
        if layout_features and not layout_profile.get("active"):
            # Houd ook de onderrand ongemoeid wanneer de layoutfamilie nog
            # onvoldoende onafhankelijk bewijs heeft. De startfase heeft de
            # oorspronkelijke bovenrand al behouden; hier behouden we het
            # volledige oorspronkelijke fragment.
            adjusted_questions.append(original)
            continue
        if not layout_features:
            # Legacy-feedback heeft geen layoutkenmerken; alleen daarvoor is
            # het algemene profiel nog een bruikbare terugvaloptie.
            layout_profile = profile
        layout_start = layout_profile.get("median_start_offset")
        layout_end = layout_profile.get("median_end_offset")
        start_offset = float(global_start_offset if layout_start is None else layout_start)
        end_offset = float(global_end_offset if layout_end is None else layout_end)
        target_bottom = original_bottom + end_offset
        valid_bottoms = [
            row for row in bottom_rows
            if new_top + minimum_fragment_height <= row <= next_top
        ]
        if valid_bottoms:
            new_bottom = min(
                valid_bottoms, key=lambda row: abs(row - target_bottom)
            )
        else:
            # Geen veilige combinatie: behoud beide originele grenzen.
            new_top = original_top
            new_bottom = original_bottom

        # Extra defensieve controle op ongeldige hoogten en overlap. Dit vangt
        # ook afwijkende of oude feedbackrecords af die buiten de normale
        # bandbreedte van nieuwe examens vallen.
        if (
            new_bottom - new_top < minimum_fragment_height
            or (index + 1 < len(adjusted_tops) and new_bottom > adjusted_tops[index + 1])
        ):
            new_top = original_top
            new_bottom = original_bottom

        original.update({
            "top": int(new_top),
            "bottom": int(new_bottom),
            "learning_adjusted": bool(
                new_top != original_top or new_bottom != original_bottom
            ),
            "learning_offsets_pixels": {
                "start": round(start_offset, 2),
                "end": round(end_offset, 2),
            },
            "learning_layout_features": dict(original.get("layout_features", {})),
            "learning_examples": int(profile.get("examples", 0)),
        })
        adjusted_questions.append(original)

    # Contexten blijven exact gelijk; alleen vraaggrenzen worden geleerd.
    non_questions = [
        dict(item) for item in selections if item.get("type") != "vraag"
    ]
    return sorted(
        [*non_questions, *adjusted_questions],
        key=lambda item: (
            float(item.get("top", 0)),
            0 if item.get("type") == "context" else 1,
        ),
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
    """Pas geleerde pixelcorrecties toe op contextfragmenten.

    Contexten liggen in de visuele ruimte vóór de eerste bijbehorende vraag.
    Daarom worden hun grenzen begrensd door de onderrand van de voorgaande
    vraag en de bovenrand van de eerste gekoppelde vraag. De correctie kan
    nooit tekst van een vraag in de context opnemen of context over een
    vraagfragment heen schuiven.

    Alleen contextvoorstellen met een bestaand, exact vraagbereik worden
    aangepast. Bij een onveilige of te kleine uitsnede blijft de oorspronkelijke
    contextgrens behouden.
    """
    if not profile.get("active") or not selections or not white_row_ranges:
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
    adjusted: list[dict[str, Any]] = []

    for original in selections:
        item = dict(original)
        if item.get("type") != "context":
            adjusted.append(item)
            continue

        # Moderne contextselecties dragen dezelfde layoutkenmerken als
        # vraagfragmenten. Gebruik alleen een profiel dat voor deze exacte
        # bladspiegel uit meerdere onafhankelijke examens is bevestigd.
        # Een globale pixelcorrectie is voor een onbekende contextlayout
        # onveilig, omdat contexten sterk in hoogte en positie verschillen.
        layout_features = item.get("layout_features", {})
        layout_profile = (
            profile.get("layout_profiles", {}).get(_boundary_layout_key(layout_features), {})
            if isinstance(layout_features, dict) and layout_features else {}
        )
        if layout_features and not layout_profile.get("active"):
            adjusted.append(item)
            continue
        if not layout_features:
            # Alleen oudere feedback zonder layoutkenmerken mag het algemene
            # profiel gebruiken; nieuwe feedback wordt layout-specifiek.
            layout_profile = profile
        start_offset = float(layout_profile.get("median_start_offset") or 0)
        end_offset = float(layout_profile.get("median_end_offset") or 0)

        numbers = sorted({
            int(number) for number in item.get("question_numbers", [])
            if isinstance(number, int)
        })
        first_number = numbers[0] if numbers else None
        first_question = by_number.get(first_number) if first_number is not None else None
        if first_question is None:
            adjusted.append(item)
            continue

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
        target_top = original_top + start_offset
        target_bottom = original_bottom + end_offset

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

        new_top = min(valid_tops, key=lambda row: abs(row - target_top))
        new_bottom = min(valid_bottoms, key=lambda row: abs(row - target_bottom))
        if new_bottom - new_top < minimum_fragment_height:
            adjusted.append(item)
            continue

        item.update({
            "top": int(new_top),
            "bottom": int(new_bottom),
            "learning_adjusted": bool(
                new_top != original_top or new_bottom != original_bottom
            ),
            "learning_offsets_pixels": {
                "start": round(start_offset, 2),
                "end": round(end_offset, 2),
            },
            "learning_examples": int(profile.get("examples", 0)),
        })
        adjusted.append(item)

    return sorted(
        adjusted,
        key=lambda item: (
            float(item.get("top", 0)),
            0 if item.get("type") == "context" else 1,
        ),
    )
