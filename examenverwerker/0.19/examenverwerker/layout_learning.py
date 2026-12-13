"""Layoutfamilies en partitionering voor onafhankelijke regressieanalyse.

Dit module analyseert uitsluitend reeds afgeleide, discrete layoutkenmerken.
PDF-tekst, beeldinhoud, namen en absolute pixelcoördinaten worden niet gebruikt.
Een exam-ID is de eenheid voor partitionering: vragen uit hetzelfde examen
mogen nooit verdeeld worden over training en test.
"""
from __future__ import annotations

from typing import Any

LAYOUT_KEYS = (
    "vertical_zone", "fragment_height_band", "page_shape",
    "top_whitespace_band", "bottom_whitespace_band",
)


def layout_signature(features: dict[str, Any]) -> str:
    """Maak een deterministische, inhoudsarme signature."""
    return "|".join(f"{key}={features.get(key, 'unknown')}" for key in LAYOUT_KEYS)


def group_layout_examples(examples: list[dict[str, Any]]) -> dict[str, Any]:
    """Groeperen op layoutsignature; behoud alleen exam-ID en aantallen."""
    families: dict[str, dict[str, Any]] = {}
    skipped = 0
    for example in examples:
        exam_id = example.get("exam_id")
        features = example.get("layout_features")
        # Een gedeeltelijke layoutbeschrijving is geen betrouwbare familie:
        # vul ontbrekende kenmerken niet stilzwijgend aan met "unknown".
        # Sla de observatie over totdat alle vijf kenmerken beschikbaar zijn.
        if (
            not exam_id
            or not isinstance(features, dict)
            or any(key not in features for key in LAYOUT_KEYS)
            or any(not isinstance(features.get(key), str) for key in LAYOUT_KEYS)
        ):
            skipped += 1
            continue
        signature = layout_signature(features)
        family = families.setdefault(signature, {"signature": signature, "exam_ids": set(), "examples": 0})
        family["exam_ids"].add(str(exam_id))
        family["examples"] += 1
    result = [{
        "signature": family["signature"], "exam_ids": sorted(family["exam_ids"]),
        "exam_count": len(family["exam_ids"]), "example_count": family["examples"],
    } for family in families.values()]
    result.sort(key=lambda item: (-item["exam_count"], item["signature"]))
    return {"families": result, "skipped_examples": skipped}


def validate_exam_partitions(assignments: list[dict[str, Any]]) -> dict[str, Any]:
    """Controleer dat examenidentiteiten uniek en volledig partitioneren."""
    allowed = {"train", "validation", "test"}
    seen: dict[str, str] = {}
    errors: list[str] = []
    for item in assignments:
        exam_id, partition = item.get("exam_id"), item.get("partition")
        if not exam_id:
            errors.append("missing_exam_id")
            continue
        exam_id = str(exam_id)
        if partition not in allowed:
            errors.append(f"invalid_partition:{exam_id}")
        if exam_id in seen:
            errors.append(f"duplicate_exam:{exam_id}")
        else:
            seen[exam_id] = str(partition)
    return {
        "valid": not errors, "exam_count": len(seen),
        "partition_counts": {name: sum(value == name for value in seen.values()) for name in sorted(allowed)},
        "errors": errors,
    }
