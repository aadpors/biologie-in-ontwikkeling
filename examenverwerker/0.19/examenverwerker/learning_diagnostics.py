"""Pure helper functions for explainable feedback diagnostics."""
import hashlib
import json
import math
from statistics import median
from typing import Any

from .learning import latest_feedback_snapshots


def changed_paths(automatic: Any, accepted: Any, prefix: str = "") -> list[str]:
    """Return changed structural keys, treating list values as atomic.

    This intentionally avoids exposing individual exam content or analyzing
    question text and image payloads. The output is a set of field-path labels.
    """
    if isinstance(automatic, dict) and isinstance(accepted, dict):
        paths: list[str] = []
        for key in sorted(set(automatic) | set(accepted)):
            child = f"{prefix}.{key}" if prefix else str(key)
            if key not in automatic or key not in accepted:
                paths.append(child)
            else:
                paths.extend(changed_paths(automatic[key], accepted[key], child))
        return paths
    return [] if automatic == accepted else [prefix or "value"]


def question_analysis_changed_paths(
    automatic: dict[str, Any],
    accepted: dict[str, Any],
) -> list[str]:
    """Vergelijk vraaganalyse per veld, zonder vraagnummer in de uitkomst."""
    automatic_questions = automatic.get("questions", {})
    accepted_questions = accepted.get("questions", {})
    if not isinstance(automatic_questions, dict) or not isinstance(accepted_questions, dict):
        return []
    changed = set()
    for number in set(automatic_questions) | set(accepted_questions):
        before = automatic_questions.get(number, {})
        after = accepted_questions.get(number, {})
        if not isinstance(before, dict) or not isinstance(after, dict):
            changed.add("questions.*")
            continue
        for field in ("question_type", "max_points", "closed_answer_form_present"):
            if before.get(field) != after.get(field):
                changed.add(f"questions.*.{field}")
        if (
            _question_options_changed(before.get("options"), after.get("options"))
            or after.get("option_text_changed") is True
        ):
            changed.add("questions.*.options")
        if after.get("closed_answer_form_changed") is True:
            changed.add("questions.*.closed_answer_form")
    return sorted(changed)


def summarize_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize corrections from the latest review per exam, stage and source.

    The append-only history remains available and is reported separately.
    Repeated autosaves from one review must not inflate correction frequencies.
    """
    latest = latest_feedback_snapshots(records)
    historical_by_stage: dict[str, int] = {}
    for record in records:
        stage = str(record.get("stage", "unknown"))
        historical_by_stage[stage] = historical_by_stage.get(stage, 0) + 1

    by_stage: dict[str, dict[str, Any]] = {}
    for record in latest:
        stage = str(record.get("stage", "unknown"))
        bucket = by_stage.setdefault(stage, {
            "records": 0, "historical_records": historical_by_stage.get(stage, 0),
            "records_with_changes": 0, "changed_paths": {},
        })
        bucket["records"] += 1
        if stage.startswith("question_analysis:"):
            paths = question_analysis_changed_paths(
                record.get("automatic", {}), record.get("accepted", {})
            )
        else:
            paths = changed_paths(record.get("automatic", {}), record.get("accepted", {}))
        if paths:
            bucket["records_with_changes"] += 1
        for path in paths:
            bucket["changed_paths"][path] = bucket["changed_paths"].get(path, 0) + 1

    for bucket in by_stage.values():
        bucket["changed_paths"] = dict(sorted(
            bucket["changed_paths"].items(),
            key=lambda item: (-item[1], item[0]),
        ))
    return {
        "schema_version": "1.1",
        "records_analyzed": len(records),
        "latest_reviews_analyzed": len(latest),
        "stages": by_stage,
        "interpretation": (
            "Correctiefrequenties gebruiken de laatst opgeslagen review per examen, "
            "stap en bronbestand. De historische autosaves blijven apart geteld."
        ),
        "policy": {"no_detector_changes": True, "teacher_review_required": True},
    }


def independent_exam_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Report historical and effective feedback volume by workflow stage.

    Only the latest snapshot per exam/stage/source contributes to observations.
    The append-only row count is retained for auditability, but repeated saves
    do not masquerade as independent reviewed examples.
    """
    latest = latest_feedback_snapshots(records)
    historical: dict[str, dict[str, int]] = {}
    for record in records:
        stage = str(record.get("stage", "unknown"))
        bucket = historical.setdefault(stage, {"records": 0, "observations": 0})
        bucket["records"] += 1
        accepted = record.get("accepted", {})
        if isinstance(accepted, dict) and isinstance(accepted.get("examples"), list):
            bucket["observations"] += len(accepted["examples"])
        elif isinstance(accepted, dict) and isinstance(accepted.get("questions"), dict):
            bucket["observations"] += len(accepted["questions"])

    stages: dict[str, dict[str, Any]] = {}
    missing_exam_id = 0
    for record in latest:
        stage = str(record.get("stage", "unknown"))
        bucket = stages.setdefault(stage, {
            "latest_review_records": 0, "observations": 0, "exam_ids": set(),
        })
        bucket["latest_review_records"] += 1
        accepted = record.get("accepted", {})
        if isinstance(accepted, dict) and isinstance(accepted.get("examples"), list):
            bucket["observations"] += len(accepted["examples"])
        elif isinstance(accepted, dict) and isinstance(accepted.get("questions"), dict):
            bucket["observations"] += len(accepted["questions"])
        exam_id = record.get("exam_id")
        if exam_id:
            bucket["exam_ids"].add(str(exam_id))
        else:
            missing_exam_id += 1

    result = {}
    for stage, bucket in stages.items():
        historical_bucket = historical.get(stage, {})
        result[stage] = {
            "feedback_records": historical_bucket.get("records", 0),
            "historical_observations": historical_bucket.get("observations", 0),
            "latest_review_records": bucket["latest_review_records"],
            "observations": bucket["observations"],
            "independent_exams": len(bucket["exam_ids"]),
        }
    return {
        "stages": dict(sorted(result.items())),
        "historical_feedback_records": len(records),
        "latest_review_records": len(latest),
        "records_without_exam_id": missing_exam_id,
        "interpretation": (
            "Observaties gebruiken de laatste review per examen, stap en bronbestand. "
            "Aantal examens is een indicatie van spreiding, geen bewijs voor generaliseerbaarheid."
        ),
        "policy": {"no_detector_changes": True, "teacher_review_required": True},
    }


def build_regression_case_inventory(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Build content-free, reproducible cases from reviewed feature examples.

    Only discrete detector features, manually adjusted boundary offsets and
    structured question-analysis outcomes are retained. Question text, answer
    text, option text, page numbers, question numbers, filenames, PDF
    coordinates and exam IDs are deliberately excluded.

    A stable digest groups identical cases. Exam identities are used only in
    memory to count independent coverage; they are never returned to the UI.
    """
    records = latest_feedback_snapshots(records)
    grouped: dict[str, dict[str, Any]] = {}
    skipped = 0
    missing_exam_id = 0

    # These are the only numeric values that describe a relative correction.
    # Absolute question/page positions are intentionally not part of a case.
    offset_keys = ("start_offset", "end_offset")

    for record in records:
        exam_id = record.get("exam_id")
        if not exam_id:
            missing_exam_id += 1

        stage = str(record.get("stage", "unknown"))
        accepted_data = record.get("accepted", {})
        if not isinstance(accepted_data, dict):
            skipped += 1
            continue

        # CV-aanvullingsbeslissingen zijn categorieën, geen tekstreviews.
        # Gebruik alleen het aantal gekoppelde vragen, de gekozen actie en
        # de reviewstatus; nooit fragment-ID's, paginanummers of broninhoud.
        if stage == "cv_supplement":
            automatic_fragments = record.get("automatic", {}).get("fragments", [])
            accepted_fragments = accepted_data.get("fragments", [])
            if not isinstance(automatic_fragments, list) or not isinstance(accepted_fragments, list):
                skipped += 1
                continue
            if len(automatic_fragments) != len(accepted_fragments):
                skipped += 1
                continue
            for before, after in zip(automatic_fragments, accepted_fragments):
                if not isinstance(before, dict) or not isinstance(after, dict):
                    skipped += 1
                    continue
                action = after.get("action")
                if action not in {"toevoegen", "vervangen", "handmatig", "negeren"}:
                    skipped += 1
                    continue
                question_count = before.get("question_count")
                if not isinstance(question_count, int) or isinstance(question_count, bool):
                    question_count = 0
                case = {
                    "stage": stage,
                    "features": {"question_count": question_count},
                    "outcome": {
                        "action": action,
                        "reviewed": bool(after.get("reviewed")),
                    },
                    "changed_fields": ["action"],
                }
                canonical = json.dumps(
                    case, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                )
                case_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
                bucket = grouped.setdefault(case_id, {
                    **case, "observation_count": 0, "exam_ids": set(),
                })
                bucket["observation_count"] += 1
                if exam_id:
                    bucket["exam_ids"].add(str(exam_id))
            continue

        # Contextbereikfeedback bewaart alleen bereiklengtes en relatieve
        # verschuivingen. De vraagnummers, context-ID's, titels en teksten
        # worden niet als regressiecasus geëxporteerd.
        if stage == "fragment_review":
            automatic_contexts = record.get("automatic", {}).get("contexts", [])
            accepted_contexts = accepted_data.get("contexts", [])
            changes = record.get("summary", {}).get("context_range_changes", [])
            if not all(isinstance(value, list) for value in (
                automatic_contexts, accepted_contexts, changes
            )):
                skipped += 1
                continue
            for index, change in enumerate(changes):
                if not isinstance(change, dict):
                    skipped += 1
                    continue
                start_shift = change.get("start_shift")
                end_shift = change.get("end_shift")
                if not all(isinstance(value, int) and not isinstance(value, bool)
                           for value in (start_shift, end_shift)):
                    # Oudere append-only feedback bewaarde nog absolute
                    # vraagbereiken. Zet die om naar dezelfde relatieve vorm
                    # zonder de absolute nummers in de regressiecasus op te nemen.
                    old_values = (
                        change.get("suggested_from"), change.get("suggested_to"),
                        change.get("accepted_from"), change.get("accepted_to"),
                    )
                    if all(isinstance(value, int) and not isinstance(value, bool)
                           for value in old_values):
                        suggested_from, suggested_to, accepted_from, accepted_to = old_values
                        start_shift = accepted_from - suggested_from
                        end_shift = accepted_to - suggested_to
                    else:
                        skipped += 1
                        continue
                before = automatic_contexts[index] if index < len(automatic_contexts) else {}
                after = accepted_contexts[index] if index < len(accepted_contexts) else {}
                features = {
                    "suggested_range_size": before.get("suggested_range_size")
                    if isinstance(before, dict) else None,
                    "accepted_range_size": after.get("accepted_range_size")
                    if isinstance(after, dict) else None,
                }
                features = {
                    key: value for key, value in features.items()
                    if isinstance(value, int) and not isinstance(value, bool)
                }
                outcome = {
                    "start_shift": start_shift,
                    "end_shift": end_shift,
                }
                changed_fields = []
                if start_shift:
                    changed_fields.append("range_start")
                if end_shift:
                    changed_fields.append("range_end")
                case = {
                    "stage": stage,
                    "features": features,
                    "outcome": outcome,
                    "changed_fields": changed_fields,
                }
                canonical = json.dumps(
                    case, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                )
                case_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
                bucket = grouped.setdefault(case_id, {
                    **case, "observation_count": 0, "exam_ids": set(),
                })
                bucket["observation_count"] += 1
                if exam_id:
                    bucket["exam_ids"].add(str(exam_id))
            continue

        # Antwoordanalysefeedback heeft evenmin een binaire accepted-vlag.
        # De velden zijn vooraf gecompacteerd; antwoordtekst is nooit aanwezig,
        # alleen een boolean die aangeeft of de docent de tekst heeft gewijzigd.
        if stage.startswith("answer_analysis:"):
            automatic_data = record.get("automatic", {})
            automatic_questions = (
                automatic_data.get("questions", {}) if isinstance(automatic_data, dict) else {}
            )
            accepted_questions = accepted_data.get("questions", {})
            if not isinstance(automatic_questions, dict) or not isinstance(accepted_questions, dict):
                skipped += 1
                continue
            safe_fields = (
                "answer_kind", "confidence", "cv_max_points",
                "opgaven_max_points", "points_match", "expected_question_type",
            )
            for number in sorted(set(automatic_questions) & set(accepted_questions), key=str):
                automatic = automatic_questions[number]
                accepted = accepted_questions[number]
                if not isinstance(automatic, dict) or not isinstance(accepted, dict):
                    skipped += 1
                    continue
                features = {
                    f"automatic_{field}": automatic.get(field)
                    for field in safe_fields
                    if automatic.get(field) is not None
                    and isinstance(automatic.get(field), (str, int, float, bool))
                }
                outcome = {
                    field: accepted.get(field)
                    for field in (*safe_fields[:-1], "answer_text_changed")
                    if accepted.get(field) is not None
                    and isinstance(accepted.get(field), (str, int, float, bool))
                }
                changed_fields = [
                    field for field in ("answer_kind", "cv_max_points", "opgaven_max_points", "points_match")
                    if automatic.get(field) != accepted.get(field)
                ]
                if accepted.get("answer_text_changed") is True:
                    changed_fields.append("answer_text")
                case = {
                    "stage": stage,
                    "features": features,
                    "outcome": outcome,
                    "changed_fields": sorted(changed_fields),
                }
                canonical = json.dumps(
                    case, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                )
                case_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
                bucket = grouped.setdefault(case_id, {
                    **case, "observation_count": 0, "exam_ids": set(),
                })
                bucket["observation_count"] += 1
                if exam_id:
                    bucket["exam_ids"].add(str(exam_id))
            continue

        # Metadata bevat één beoordeling per bronbestand. Alleen een vaste
        # lijst metadata-attributen is toegestaan; bestandsnamen en inhoud
        # worden uit de regressiecasus gehouden.
        if stage == "metadata":
            allowed_metadata = ("subject", "level", "year", "period", "document_type")
            features = {
                f"suggested_{field}": record.get("automatic", {}).get(field)
                for field in allowed_metadata
                if isinstance(record.get("automatic"), dict)
                and record["automatic"].get(field) not in (None, "")
            }
            outcome = {
                field: record.get("accepted", {}).get(field)
                for field in allowed_metadata
                if isinstance(record.get("accepted"), dict)
                and record["accepted"].get(field) not in (None, "")
            }
            changed_fields = [
                field for field in allowed_metadata
                if field in record.get("automatic", {})
                and record["automatic"].get(field) not in (None, "")
                and record["automatic"].get(field) != record.get("accepted", {}).get(field)
            ]
            case = {
                "stage": stage,
                "features": features,
                "outcome": outcome,
                "changed_fields": changed_fields,
            }
            canonical = json.dumps(
                case, sort_keys=True, separators=(",", ":"), ensure_ascii=False
            )
            case_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
            bucket = grouped.setdefault(case_id, {
                **case, "observation_count": 0, "exam_ids": set(),
            })
            bucket["observation_count"] += 1
            if exam_id:
                bucket["exam_ids"].add(str(exam_id))
            continue

        # Vraagtype-/punten-/optiefeedback heeft geen binaire accepted-vlag.
        # Bouw hiervoor een apart, inhoudsvrij geval per vraag: alleen de
        # automatische kenmerken, de definitieve structuur en gewijzigde
        # velden blijven over. Vraag- en antwoordteksten worden nooit gelezen.
        if stage.startswith("question_analysis:"):
            automatic_data = record.get("automatic", {})
            automatic_questions = (
                automatic_data.get("questions", {}) if isinstance(automatic_data, dict) else {}
            )
            accepted_questions = accepted_data.get("questions", {})
            if not isinstance(automatic_questions, dict) or not isinstance(accepted_questions, dict):
                skipped += 1
                continue

            for number in sorted(set(automatic_questions) & set(accepted_questions), key=str):
                automatic = automatic_questions[number]
                accepted = accepted_questions[number]
                if not isinstance(automatic, dict) or not isinstance(accepted, dict):
                    skipped += 1
                    continue

                allowed_types = {"meerkeuze", "gesloten", "open", "onbekend"}
                automatic_type = automatic.get("question_type")
                accepted_type = accepted.get("question_type")
                automatic_type = (
                    automatic_type if isinstance(automatic_type, str) and automatic_type in allowed_types
                    else "onbekend"
                )
                accepted_type = (
                    accepted_type if isinstance(accepted_type, str) and accepted_type in allowed_types
                    else "onbekend"
                )

                def option_signature(value: Any) -> tuple[int, str, int]:
                    options = value if isinstance(value, list) else []
                    valid = [item for item in options if isinstance(item, dict)]
                    letters = "".join(sorted(
                        item["letter"] for item in valid
                        if isinstance(item.get("letter"), str) and item["letter"] in "ABCDEF"
                    ))
                    image_count = sum(bool(item.get("has_image")) for item in valid)
                    return len(valid), letters, image_count

                auto_option_count, auto_letters, auto_images = option_signature(automatic.get("options"))
                accepted_option_count, accepted_letters, accepted_images = option_signature(accepted.get("options"))
                auto_points = automatic.get("max_points")
                accepted_points = accepted.get("max_points")
                if not isinstance(auto_points, int) or isinstance(auto_points, bool):
                    auto_points = None
                if not isinstance(accepted_points, int) or isinstance(accepted_points, bool):
                    accepted_points = None

                features = {
                    "automatic_question_type": automatic_type,
                    "automatic_max_points": auto_points,
                    "automatic_option_count": auto_option_count,
                    "automatic_option_letters": auto_letters,
                    "automatic_image_option_count": auto_images,
                }
                outcome = {
                    "question_type": accepted_type,
                    "max_points": accepted_points,
                    "option_count": accepted_option_count,
                    "option_letters": accepted_letters,
                    "image_option_count": accepted_images,
                }
                option_text_changed = bool(accepted.get("option_text_changed"))
                changed_fields = []
                if automatic_type != accepted_type:
                    changed_fields.append("question_type")
                if auto_points != accepted_points:
                    changed_fields.append("max_points")
                if (auto_option_count, auto_letters, auto_images) != (
                    accepted_option_count, accepted_letters, accepted_images
                ):
                    changed_fields.append("options")
                if option_text_changed:
                    changed_fields.append("option_text")

                case = {
                    "stage": stage,
                    "features": features,
                    "outcome": {
                        "question_type": accepted_type,
                        "max_points": accepted_points,
                        "option_count": accepted_option_count,
                        "option_letters": accepted_letters,
                        "image_option_count": accepted_images,
                        "option_text_changed": option_text_changed,
                    },
                    "changed_fields": changed_fields,
                }
                canonical = json.dumps(
                    case, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                )
                case_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
                bucket = grouped.setdefault(case_id, {
                    **case,
                    "observation_count": 0,
                    "exam_ids": set(),
                })
                bucket["observation_count"] += 1
                if exam_id:
                    bucket["exam_ids"].add(str(exam_id))
            continue

        # Gestitchte grensfeedback wordt per zijde apart vastgelegd. De
        # automatische randkenmerken beschrijven de situatie waarin de
        # detector zijn grens plaatste; de geaccepteerde randkenmerken tonen
        # waar de docent die grens uiteindelijk neerzette. Geen absolute
        # pixelposities, tekst, vraagnummers of documentnamen worden geëxporteerd.
        if stage.startswith("fragment_boundaries:"):
            allowed_geometry = {
                "vertical_zone": {"upper", "middle", "lower"},
                "fragment_height_band": {"short", "medium", "long", "unknown"},
                "page_shape": {"portrait", "landscape", "square", "unknown"},
                "top_whitespace_band": {"thin", "normal", "broad", "unknown"},
                "bottom_whitespace_band": {"thin", "normal", "broad", "unknown"},
            }
            allowed_visual = {
                "page_shape": {"portrait", "landscape", "square"},
                "page_zone": {"upper", "middle", "lower"},
                "page_furniture_region": {"header", "footer", "none"},
                "white_band": {"none", "thin", "normal", "broad"},
                "horizontal_rule": {"none", "short", "wide", "full"},
                "frame_edge": {"yes", "no"},
                "heading_style": {"none", "plain", "large", "bold", "large_bold", "uppercase", "numbered"},
                "heading_side": {"none", "above", "below"},
                "repeated_furniture": {"none", "header", "footer"},
                "inner_ink_density": {"unknown", "low", "medium", "high"},
                "outer_ink_density": {"unknown", "low", "medium", "high"},
            }

            def safe_category_map(value: Any, vocabulary: dict[str, set[str]]) -> dict[str, str]:
                if not isinstance(value, dict):
                    return {}
                return {
                    key: item for key, allowed_values in vocabulary.items()
                    if isinstance((item := value.get(key)), str) and item in allowed_values
                }

            for example in accepted_data.get("examples", []):
                if not isinstance(example, dict):
                    skipped += 1
                    continue
                offsets = {
                    "start_offset": example.get("start_offset"),
                    "end_offset": example.get("end_offset"),
                }
                offsets = {
                    key: round(float(value), 2)
                    for key, value in offsets.items()
                    if isinstance(value, (int, float))
                    and not isinstance(value, bool)
                    and not (isinstance(value, float) and not math.isfinite(value))
                }
                if not offsets:
                    # Bij een gewijzigde stitch zonder historische automatische
                    # nulmeting bewaren we alleen de definitieve handmatige rand.
                    # Dit is een positieve visuele referentie, geen offsetcasus.
                    raw_geometry = safe_category_map(
                        example.get("layout_features"), allowed_geometry
                    )
                    for edge, accepted_field in (
                        ("top", "accepted_start_layout_features"),
                        ("bottom", "accepted_end_layout_features"),
                    ):
                        accepted_visual = safe_category_map(
                            example.get(accepted_field), allowed_visual
                        )
                        if not accepted_visual and not raw_geometry:
                            continue
                        features = {}
                        if raw_geometry:
                            features["layout"] = raw_geometry
                        if accepted_visual:
                            features["accepted_visual"] = accepted_visual
                        case = {
                            "stage": stage,
                            "edge": edge,
                            "features": features,
                            "baseline_available": False,
                            "manual_only_reference": True,
                        }
                        canonical = json.dumps(
                            case, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                        )
                        case_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
                        bucket = grouped.setdefault(case_id, {
                            **case, "observation_count": 0, "exam_ids": set(),
                        })
                        bucket["observation_count"] += 1
                        if exam_id:
                            bucket["exam_ids"].add(str(exam_id))
                    continue

                # Legacy records zonder edge features blijven als één case
                # bestaan; zo verliezen oude feedbackvoorbeelden hun waarde.
                has_visual_edges = any(
                    isinstance(example.get(field), dict) and example.get(field)
                    for field in (
                        "start_layout_features", "end_layout_features",
                        "accepted_start_layout_features", "accepted_end_layout_features",
                    )
                )
                if not has_visual_edges and isinstance(example.get("accepted"), bool):
                    layout = safe_category_map(example.get("layout_features"), allowed_geometry)
                    features = {"layout": layout} if layout else {}
                    case = {
                        "stage": stage,
                        "accepted": bool(example["accepted"]),
                        "features": features,
                        "offsets": offsets,
                    }
                    canonical = json.dumps(
                        case, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                    )
                    case_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
                    bucket = grouped.setdefault(case_id, {
                        **case, "observation_count": 0, "exam_ids": set(),
                    })
                    bucket["observation_count"] += 1
                    if exam_id:
                        bucket["exam_ids"].add(str(exam_id))
                    continue

                raw_geometry = safe_category_map(
                    example.get("layout_features"), allowed_geometry
                )
                for edge, offset_key, automatic_field, accepted_field in (
                    ("top", "start_offset", "start_layout_features", "accepted_start_layout_features"),
                    ("bottom", "end_offset", "end_layout_features", "accepted_end_layout_features"),
                ):
                    if offset_key not in offsets:
                        continue
                    automatic_visual = safe_category_map(
                        example.get(automatic_field), allowed_visual
                    )
                    accepted_visual = safe_category_map(
                        example.get(accepted_field), allowed_visual
                    )
                    features = {}
                    if raw_geometry:
                        features["layout"] = raw_geometry
                    if automatic_visual:
                        features["automatic_visual"] = automatic_visual
                    if accepted_visual:
                        features["accepted_visual"] = accepted_visual
                    case = {
                        "stage": stage,
                        "edge": edge,
                        "features": features,
                        "offset_pixels": offsets[offset_key],
                        "changed": bool(offsets[offset_key]),
                    }
                    canonical = json.dumps(
                        case, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                    )
                    case_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
                    bucket = grouped.setdefault(case_id, {
                        **case, "observation_count": 0, "exam_ids": set(),
                    })
                    bucket["observation_count"] += 1
                    if exam_id:
                        bucket["exam_ids"].add(str(exam_id))
            continue

        examples = accepted_data.get("examples", [])
        if not isinstance(examples, list):
            skipped += 1
            continue

        for example in examples:
            if not isinstance(example, dict) or not isinstance(example.get("accepted"), bool):
                skipped += 1
                continue

            safe_features: dict[str, Any] = {}
            raw_features = example.get("features")
            if isinstance(raw_features, dict):
                # Alleen de vijf bekende, discrete vraagstartkenmerken zijn
                # toegestaan. Een blacklist zou een nieuw tekstveld kunnen
                # doorlaten wanneer later een feature wordt toegevoegd.
                allowed_features = {
                    "form", "x_band", "y_zone", "font_band", "duplicate",
                }
                for key in sorted(allowed_features):
                    value = raw_features.get(key)
                    if isinstance(value, (str, bool, int, float)) and not (
                        isinstance(value, float) and not math.isfinite(value)
                    ):
                        safe_features[key] = value

            # Layout features are a separate, fixed vocabulary. Ignore any
            # unexpected keys rather than accidentally exporting source data.
            layout = example.get("layout_features")
            if isinstance(layout, dict):
                allowed_layout = {
                    "vertical_zone": {"upper", "middle", "lower", "unknown"},
                    "fragment_height_band": {"short", "medium", "long", "unknown"},
                    "page_shape": {"portrait", "landscape", "square", "unknown"},
                    "top_whitespace_band": {"thin", "normal", "broad", "unknown"},
                    "bottom_whitespace_band": {"thin", "normal", "broad", "unknown"},
                }
                safe_layout = {
                    key: layout[key]
                    for key, allowed_values in allowed_layout.items()
                    if key in layout and isinstance(layout[key], str) and layout[key] in allowed_values
                }
                if safe_layout:
                    safe_features["layout"] = safe_layout

            safe_offsets = {}
            for key in offset_keys:
                value = example.get(key)
                if isinstance(value, (int, float)) and not (
                    isinstance(value, float) and not math.isfinite(value)
                ):
                    safe_offsets[key] = value

            if not safe_features and not safe_offsets:
                skipped += 1
                continue

            case = {
                "stage": stage,
                "accepted": example["accepted"],
                "features": safe_features,
                "offsets": safe_offsets,
            }
            canonical = json.dumps(case, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            case_id = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]
            bucket = grouped.setdefault(case_id, {
                **case,
                "observation_count": 0,
                "exam_ids": set(),
            })
            bucket["observation_count"] += 1
            if exam_id:
                bucket["exam_ids"].add(str(exam_id))

    cases = []
    for case_id, bucket in grouped.items():
        cases.append({
            "case_id": f"case-{case_id}",
            "stage": bucket["stage"],
            **({"accepted": bucket["accepted"]} if "accepted" in bucket else {}),
            "features": bucket.get("features", {}),
            "offsets": bucket.get("offsets", {}),
            **({"edge": bucket["edge"]} if "edge" in bucket else {}),
            **({"offset_pixels": bucket["offset_pixels"], "changed": bucket["changed"]}
               if "offset_pixels" in bucket else {}),
            **({"baseline_available": bucket["baseline_available"],
                "manual_only_reference": bucket["manual_only_reference"]}
               if "manual_only_reference" in bucket else {}),
            **({"outcome": bucket["outcome"], "changed_fields": bucket["changed_fields"]}
               if "outcome" in bucket else {}),
            "observation_count": bucket["observation_count"],
            "independent_exam_count": len(bucket["exam_ids"]),
        })
    cases.sort(key=lambda item: (item["stage"], item["case_id"]))

    return {
        "schema_version": "1.0",
        "cases": cases,
        "case_count": len(cases),
        "skipped_examples": skipped,
        "records_without_exam_id": missing_exam_id,
        "policy": {
            "content_free": True,
            "exam_ids_excluded": True,
            "human_review_required": True,
            "automatic_detector_changes": False,
        },
    }



def layout_family_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize layout families without returning exam identifiers.

    The grouping helper internally uses exam IDs to prevent multiple examples
    from one exam being mistaken for independent evidence. The public result
    contains only family signatures and aggregate counts.
    """
    from .layout_learning import group_layout_examples

    records = latest_feedback_snapshots(records)
    examples = []
    for record in records:
        accepted = record.get("accepted", {})
        reviewed_examples = accepted.get("examples", []) if isinstance(accepted, dict) else []
        if not isinstance(reviewed_examples, list):
            continue
        for example in reviewed_examples:
            if isinstance(example, dict) and isinstance(example.get("layout_features"), dict):
                examples.append({
                    "exam_id": record.get("exam_id"),
                    "layout_features": example["layout_features"],
                })

    grouped = group_layout_examples(examples)
    families = [{
        "signature": family["signature"],
        "independent_exam_count": family["exam_count"],
        "example_count": family["example_count"],
    } for family in grouped["families"]]
    return {
        "families": families,
        "family_count": len(families),
        "skipped_examples": grouped["skipped_examples"],
        "policy": {
            "exam_ids_excluded": True,
            "incomplete_layouts_excluded": True,
            "no_detector_changes": True,
        },
    }



def visual_boundary_family_summary(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Groepeer automatische vergelijkingen en handmatige referenties per randzijde."""
    allowed_visual = {
        "page_shape": {"portrait", "landscape", "square"},
        "page_zone": {"upper", "middle", "lower"},
        "page_furniture_region": {"header", "footer", "none"},
        "white_band": {"none", "thin", "normal", "broad"},
        "horizontal_rule": {"none", "short", "wide", "full"},
        "frame_edge": {"yes", "no"},
        "heading_style": {"none", "plain", "large", "bold", "large_bold", "uppercase", "numbered"},
        "heading_side": {"none", "above", "below"},
        "repeated_furniture": {"none", "header", "footer"},
        "inner_ink_density": {"unknown", "low", "medium", "high"},
        "outer_ink_density": {"unknown", "low", "medium", "high"},
    }
    groups: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    skipped = 0

    def safe_features(raw: Any) -> dict[str, str]:
        if not isinstance(raw, dict):
            return {}
        return {
            key: value for key, allowed_values in allowed_visual.items()
            if isinstance((value := raw.get(key)), str) and value in allowed_values
        }

    for record in latest_feedback_snapshots(records):
        stage = str(record.get("stage", "unknown"))
        if not stage.startswith("fragment_boundaries:"):
            continue
        document_type = stage.split(":", 1)[1]
        examples = (record.get("accepted") or {}).get("examples", [])
        if not isinstance(examples, list):
            continue
        manual_only = bool((record.get("summary") or {}).get("manual_only"))

        for example in examples:
            if not isinstance(example, dict):
                skipped += 1
                continue
            for edge, automatic_field, accepted_field, offset_field in (
                ("top", "start_layout_features", "accepted_start_layout_features", "start_offset"),
                ("bottom", "end_layout_features", "accepted_end_layout_features", "end_offset"),
            ):
                automatic = safe_features(example.get(automatic_field))
                accepted = safe_features(example.get(accepted_field))
                offset = example.get(offset_field)

                if manual_only:
                    # Zonder automatische nulmeting is dit uitsluitend een
                    # positieve referentie van de definitieve handmatige rand.
                    features = accepted
                    mode = "manual_reference"
                    if not features:
                        skipped += 1
                        continue
                else:
                    # Voor vergelijkingsvoorbeelden zijn automatische en
                    # geaccepteerde kenmerken samen nodig om de correctie te
                    # verklaren. Oude records zonder visuele data worden apart
                    # door de geometrische regressie-inventaris afgehandeld.
                    features = automatic or accepted
                    mode = "automatic_comparison"
                    if not features or not isinstance(offset, (int, float)) or isinstance(offset, bool):
                        continue
                    if isinstance(offset, float) and not math.isfinite(offset):
                        continue

                signature = json.dumps(
                    features, sort_keys=True, separators=(",", ":"), ensure_ascii=False
                )
                key = (document_type, edge, mode, signature)
                bucket = groups.setdefault(key, {
                    "features": features,
                    "offsets": [],
                    "exam_ids": set(),
                    "reference_examples": 0,
                })
                if mode == "automatic_comparison":
                    bucket["offsets"].append(float(offset))
                else:
                    bucket["reference_examples"] += 1
                exam_id = record.get("exam_id")
                if exam_id:
                    bucket["exam_ids"].add(str(exam_id))

    families = []
    for (document_type, edge, mode, _signature), bucket in groups.items():
        offset_count = len(bucket["offsets"])
        reference_count = bucket["reference_examples"]
        exam_count = len(bucket["exam_ids"])
        example_count = offset_count if mode == "automatic_comparison" else reference_count
        families.append({
            "document_type": document_type,
            "edge": edge,
            "features": bucket["features"],
            "evidence_type": mode,
            "example_count": example_count,
            "independent_exam_count": exam_count,
            "median_offset_pixels": (
                round(float(median(bucket["offsets"])), 2)
                if bucket["offsets"] else None
            ),
            "active_for_learning": example_count >= 5 and exam_count >= 3,
        })
    families.sort(
        key=lambda item: (
            item["document_type"], item["edge"], item["evidence_type"],
            -item["independent_exam_count"], -item["example_count"],
        )
    )
    return {
        "families": families,
        "family_count": len(families),
        "eligible_family_count": sum(item["active_for_learning"] for item in families),
        "automatic_comparison_family_count": sum(
            item["evidence_type"] == "automatic_comparison" for item in families
        ),
        "manual_reference_family_count": sum(
            item["evidence_type"] == "manual_reference" for item in families
        ),
        "skipped_examples": skipped,
        "minimum_examples": 5,
        "minimum_independent_exams": 3,
        "policy": {
            "automatic_and_accepted_edge_features_separated": True,
            "document_types_separated": True,
            "top_and_bottom_separated": True,
            "manual_only_never_mixed_with_offsets": True,
            "exam_ids_excluded": True,
            "question_and_answer_text_excluded": True,
            "no_detector_changes": True,
        },
    }


def build_learning_export(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Maak een reproduceerbare export met pseudonieme examen- en record-ID's.

    De lokale SQLite-ID's worden nooit geëxporteerd. Een vaste hash maakt het
    wel mogelijk om correcties van hetzelfde examen bij elkaar te houden en
    om examens als geheel in train-, validatie- of testsets in te delen.
    Bron-PDF's en lokale bestandspaden worden niet opgenomen.
    """
    exported_records = []
    for record in records:
        exam_id = str(record.get("exam_id") or "")
        exam_key = (
            hashlib.sha256(
                ("examenverwerker-learning-v1:" + exam_id).encode("utf-8")
            ).hexdigest()[:20]
            if exam_id else None
        )
        stage = str(record.get("stage", "unknown"))
        automatic_safe, accepted_safe, summary_safe = _content_free_feedback_parts(
            stage, record.get("automatic", {}), record.get("accepted", {}),
            record.get("summary", {}),
        )
        item = {
            "exam_key": exam_key,
            "stage": stage,
            "source_sha256": record.get("source_hash"),
            "automatic": automatic_safe,
            "accepted": accepted_safe,
            "summary": summary_safe,
        }
        canonical = json.dumps(
            item, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
        item["record_key"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20]
        exported_records.append(item)

    return {
        "schema_version": "1.1",
        "export_type": "review_feedback",
        "records": exported_records,
        "exam_count": len({item["exam_key"] for item in exported_records if item["exam_key"]}),
        "policy": {
            "local_exam_ids_excluded": True,
            "stable_pseudonymous_exam_keys": True,
            "source_pdfs_excluded": True,
            "local_file_paths_excluded": True,
            "record_keys_deterministic": True,
            "review_only": True,
            "no_automatic_approval": True,
        },
    }



# Velden die verwijzen naar de lokale computer of naar tijdelijke browserbeelden.
# De export bewaart de inhoudelijke beslissingen, maar mag geen paden naar de
# OneDrive-map, SQLite-database of tijdelijke afbeeldingsbestanden bevatten.
_LOCAL_ONLY_EXPORT_FIELDS = {
    "exam_id",
    "document_id",
    "relative_path",
    "absolute_path",
    "local_path",
    "file_path",
    "source_path",
    "storage_path",
    "working_directory",
    "original_filename",
    "image_base64",
    "image_data",
    "data_url",
    "preview_image",
    "thumbnail",
}


def _remove_local_storage_details(value: Any) -> Any:
    """Verwijder lokale opslagverwijzingen uit geneste exportgegevens.

    De helper loopt recursief door dictionaries en lijsten. Alle inhoudelijke
    waarden, waaronder detectiekandidaten, coördinaten, vraagtypen, punten en
    docentcorrecties, blijven behouden. Alleen technische verwijzingen naar
    de lokale installatie en tijdelijke afbeeldingspayloads worden weggelaten.
    """
    if isinstance(value, dict):
        cleaned = {}
        for key, child in value.items():
            normalised_key = str(key).lower()
            # Bestandspaden komen onder meerdere namen voor in verschillende
            # workflowstappen. Verwijder ook varianten als stitched_image_path,
            # temporary_path en image_file_path, niet alleen vaste veldnamen.
            if (
                normalised_key in _LOCAL_ONLY_EXPORT_FIELDS
                or normalised_key == "path"
                or normalised_key == "filename"
                or normalised_key.endswith("_path")
                or normalised_key.endswith("_file_path")
                or normalised_key in {"file_url", "image_url", "url", "src"}
                or normalised_key.endswith("_url")
            ):
                continue
            cleaned[str(key)] = _remove_local_storage_details(child)
        return cleaned
    if isinstance(value, list):
        return [_remove_local_storage_details(item) for item in value]
    if isinstance(value, tuple):
        return [_remove_local_storage_details(item) for item in value]
    return value



def _content_free_feedback_parts(
    stage: str,
    automatic: Any,
    accepted: Any,
    summary: Any,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    """Maak feedbackexport veilig voor oude vraaganalyse-optieteksten.

    Oudere versies bewaarden de letterlijke antwoordoptietekst. Nieuwe
    feedback bewaart alleen letter, optie-/beeldtype en een boolean die
    aangeeft of de docent de tekst heeft gewijzigd. Bestaande historische
    records worden bij iedere export op dezelfde manier opgeschoond.
    """
    automatic_clean = _remove_local_storage_details(automatic or {})
    accepted_clean = _remove_local_storage_details(accepted or {})
    summary_clean = _remove_local_storage_details(summary or {})
    if not str(stage).startswith("question_analysis:"):
        return automatic_clean, accepted_clean, summary_clean
    if not isinstance(automatic, dict) or not isinstance(accepted, dict):
        return automatic_clean, accepted_clean, summary_clean

    automatic_questions_raw = automatic.get("questions", {})
    accepted_questions_raw = accepted.get("questions", {})
    if not isinstance(automatic_questions_raw, dict) or not isinstance(accepted_questions_raw, dict):
        return automatic_clean, accepted_clean, summary_clean

    def compact_options(options: Any) -> list[dict[str, Any]]:
        if not isinstance(options, list):
            return []
        result = []
        for option in options:
            if not isinstance(option, dict):
                continue
            text_value = option.get("text", "")
            option_type = option.get("option_type")
            has_text = (
                bool(text_value.strip()) if isinstance(text_value, str)
                else bool(option.get("has_text"))
            ) or option_type == "combinatie"
            has_image = (
                bool(option.get("image_data"))
                or bool(option.get("has_image"))
                or option_type in {"afbeelding", "combinatie"}
            )
            effective_type = (
                "combinatie" if has_text and has_image
                else "afbeelding" if has_image
                else "tekst" if has_text
                else None
            )
            result.append({
                "letter": str(option.get("letter") or ""),
                "has_text": has_text,
                "has_image": has_image,
                **({"option_type": effective_type} if effective_type else {}),
            })
        return result

    safe_automatic: dict[str, Any] = {}
    safe_accepted: dict[str, Any] = {}
    text_corrections = 0
    closed_form_corrections = 0
    for raw_number in sorted(
        set(automatic_questions_raw) | set(accepted_questions_raw), key=str
    ):
        before = automatic_questions_raw.get(raw_number, {})
        after = accepted_questions_raw.get(raw_number, {})
        if not isinstance(before, dict) or not isinstance(after, dict):
            continue
        before_options = before.get("options", [])
        after_options = after.get("options", [])

        def option_text_values(options: Any) -> list[str]:
            if not isinstance(options, list):
                return []
            return [
                item.get("text", "").strip()
                for item in options
                if isinstance(item, dict) and isinstance(item.get("text", ""), str)
            ]

        text_changed = after.get("option_text_changed")
        if not isinstance(text_changed, bool):
            text_changed = option_text_values(before_options) != option_text_values(after_options)
        text_corrections += int(text_changed)
        before_form_present = bool(before.get("closed_answer_form_present"))
        after_form_present = bool(after.get("closed_answer_form_present"))
        form_changed = after.get("closed_answer_form_changed")
        if not isinstance(form_changed, bool):
            form_changed = before_form_present != after_form_present
        closed_form_corrections += int(form_changed)

        safe_before = {
            field: before[field]
            for field in ("question_type", "max_points")
            if field in before and isinstance(before[field], (str, int, float, bool, type(None)))
        }
        safe_before["closed_answer_form_present"] = before_form_present
        safe_after = {
            field: after[field]
            for field in ("question_type", "max_points", "options_reviewed", "reviewed")
            if field in after and isinstance(after[field], (str, int, float, bool, type(None)))
        }
        safe_after["closed_answer_form_present"] = after_form_present
        safe_after["closed_answer_form_changed"] = form_changed
        safe_before["options"] = compact_options(before_options)
        safe_after["options"] = compact_options(after_options)
        safe_after["option_text_changed"] = text_changed
        key = str(raw_number)
        safe_automatic[key] = safe_before
        safe_accepted[key] = safe_after

    automatic_clean = {**automatic_clean, "questions": safe_automatic}
    accepted_clean = {**accepted_clean, "questions": safe_accepted}
    summary_clean = dict(summary_clean)
    summary_clean["option_text_corrections"] = text_corrections
    summary_clean["closed_answer_form_corrections"] = closed_form_corrections
    return automatic_clean, accepted_clean, summary_clean


def _pseudonymous_exam_key(exam_id: Any, documents: list[dict[str, Any]] | None = None) -> str | None:
    """Maak een vaste examensleutel op basis van de bronbestanden.

    De combinatie van SHA-256-hashes blijft gelijk wanneer hetzelfde examen
    opnieuw wordt geïmporteerd op een andere computer of in een nieuwe lokale
    database. Alleen bij ontbrekende bronhashes valt de helper terug op de
    lokale examenidentiteit.
    """
    source_hashes = sorted({
        str(document.get("sha256"))
        for document in (documents or [])
        if document.get("sha256")
    })
    identity = "|".join(source_hashes) if source_hashes else str(exam_id or "")
    if not identity:
        return None
    return hashlib.sha256(
        ("examenverwerker-learning-v1:" + identity).encode("utf-8")
    ).hexdigest()[:20]


def _stable_learning_exam_key(exam: dict[str, Any]) -> str | None:
    """Gebruik dezelfde stabiele identiteit voor imports zonder bron-PDF."""
    exam_id = str(exam.get("id") or "")
    documents = exam.get("documents", []) or []
    source_hashes = sorted({
        str(document.get("sha256"))
        for document in documents
        if document.get("sha256")
    })
    if source_hashes:
        return _pseudonymous_exam_key(exam_id, documents)
    identity = f"{exam.get('title') or ''}\x1f{exam.get('created_at') or ''}"
    if identity == "\x1f":
        identity = exam_id
    if not identity:
        return None
    return hashlib.sha256(
        ("examenverwerker-learning-v1:" + identity).encode("utf-8")
    ).hexdigest()[:20]


def build_exam_learning_dataset(
    exams: list[dict[str, Any]],
    feedback_records: list[dict[str, Any]],
) -> dict[str, Any]:
    """Bouw een complete, pseudonieme leerexport uit examen- en stapgegevens.

    De oudere export bevatte alleen de append-only feedbacktabel. Daardoor
    ontbraken stappen waarin vraagtypen, punten, antwoordopties, document-
    koppelingen en andere docentbeslissingen in de workflow-evidence staan.
    Deze dataset neemt daarom ook alle afgeronde stappen mee.

    Niet-afgeronde stappen worden bewust niet als leervoorbeeld geëxporteerd:
    hun conceptgegevens kunnen nog onvolledig zijn. De examenvermelding blijft
    wel bestaan, zodat onbewerkte examens als onafhankelijke validatiekandidaten
    herkenbaar blijven en niet ongemerkt bij de trainingsvoorbeelden belanden.
    """
    exported_exams = []
    exam_keys: dict[str, str] = {}

    for exam in exams:
        local_exam_id = exam.get("id")
        exam_key = _stable_learning_exam_key(exam)
        if not exam_key:
            # Zonder stabiele lokale sleutel kunnen we feedback en documenten
            # niet betrouwbaar aan hetzelfde examen koppelen.
            continue
        exam_keys[str(local_exam_id)] = exam_key

        # Bestandsnamen blijven staan zodat bron-PDF's in de GitHub-map
        # 'examens' aan de juiste verwerkingsresultaten gekoppeld kunnen worden.
        # Absolute en relatieve lokale paden worden nadrukkelijk niet opgenomen.
        documents = []
        exam_metadata = exam.get("metadata", {}) or {}
        # De examenmetadata bevat de definitieve documenttoewijzing. Sommige
        # oudere imports hebben het documenttype alleen daar vastgelegd en
        # lieten document.metadata.document_type leeg. Normaliseer dat hier,
        # zodat de leerdata per documentsoort betrouwbaar te filteren is.
        document_types = exam_metadata.get("document_types", {}) or {}
        for document in exam.get("documents", []):
            filename = str(document.get("filename") or "")
            document_metadata = dict(document.get("metadata", {}) or {})
            confirmed_document_type = document_types.get(filename)
            if confirmed_document_type:
                # De importmetadata bevat de automatische bestandsnaamsuggestie;
                # exam.metadata.document_types bevat de expliciet bevestigde
                # keuze van de docent en is daarom altijd leidend voor de export.
                # Bewaar een afwijkende suggestie apart, zodat de foutbron
                # diagnostisch zichtbaar blijft zonder de bevestigde classificatie
                # als onjuist te exporteren.
                suggested_document_type = document_metadata.get("document_type")
                if (
                    suggested_document_type
                    and suggested_document_type != confirmed_document_type
                ):
                    document_metadata["suggested_document_type"] = suggested_document_type
                document_metadata["document_type"] = confirmed_document_type
            # Niveau, jaar en tijdvak zijn examenbrede eigenschappen. Vul
            # ontbrekende documentvelden aan, maar overschrijf nooit een
            # expliciete documentwaarde.
            for field in ("subject", "level", "year", "period"):
                if document_metadata.get(field) in (None, "") and exam_metadata.get(field) is not None:
                    document_metadata[field] = exam_metadata[field]
            documents.append({
                "filename": filename,
                "source_sha256": document.get("sha256"),
                "page_count": document.get("page_count"),
                "metadata": _remove_local_storage_details(document_metadata),
            })
        documents.sort(key=lambda item: (item["filename"].lower(), item["source_sha256"] or ""))

        # Alleen expliciet afgeronde stappen leveren geaccepteerde labels op.
        # De metadata-bevestiging telt niet als inhoudelijke examenreview.
        exported_steps = {}
        reviewed_step_keys = []
        for step_key, step in sorted(exam.get("steps", {}).items()):
            status = str(step.get("status", "pending"))
            exported_step = {"status": status}
            if status == "complete":
                evidence = _remove_local_storage_details(step.get("evidence", {}))
                exported_step["evidence"] = evidence
                if step_key not in {"metadata", "metadata_draft"}:
                    reviewed_step_keys.append(step_key)
            exported_steps[str(step_key)] = exported_step

        exported_exams.append({
            "exam_key": exam_key,
            "title": str(exam.get("title") or ""),
            "metadata": _remove_local_storage_details(exam.get("metadata", {})),
            "documents": documents,
            "steps": exported_steps,
            "reviewed_step_count": len(reviewed_step_keys),
            "reviewed_steps": reviewed_step_keys,
            "training_eligible": bool(reviewed_step_keys),
            "holdout_candidate": not bool(reviewed_step_keys),
        })

    # Bewaar ook de append-only correcties als afzonderlijke records. Deze
    # tabel bevat bijvoorbeeld expliciete grenscorrecties en gelabelde
    # vraagstartvoorbeelden die niet altijd volledig in stap-evidence staan.
    exported_feedback = []
    revisions: dict[tuple[str, str, str], int] = {}
    for record in feedback_records:
        exam_key = exam_keys.get(str(record.get("exam_id") or ""))
        if not exam_key:
            continue
        stage = str(record.get("stage", "unknown"))
        source_sha256 = record.get("source_hash")
        revision_key = (exam_key, stage, str(source_sha256 or ""))
        revisions[revision_key] = revisions.get(revision_key, 0) + 1

        automatic_safe, accepted_safe, summary_safe = _content_free_feedback_parts(
            stage, record.get("automatic", {}), record.get("accepted", {}),
            record.get("summary", {}),
        )
        item = {
            "exam_key": exam_key,
            "stage": stage,
            "source_sha256": source_sha256,
            "automatic": automatic_safe,
            "accepted": accepted_safe,
            "summary": summary_safe,
        }
        # De recordhash blijft inhoudelijk bepaald. Tijd en revisienummer zijn
        # aanvullende historievelden en veranderen de casusidentiteit niet.
        canonical = json.dumps(
            item, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        )
        item["record_key"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:20]
        item["reviewed_at"] = record.get("created_at")
        item["revision"] = revisions[revision_key]
        exported_feedback.append(item)

    exported_exams.sort(key=lambda item: item["exam_key"])
    exported_feedback.sort(key=lambda item: (
        item["exam_key"], item["stage"], item.get("source_sha256") or "",
        item["revision"], item["record_key"],
    ))

    reviewed_count = sum(item["training_eligible"] for item in exported_exams)
    holdout_count = sum(item["holdout_candidate"] for item in exported_exams)
    return {
        "schema_version": "2.1",
        "export_type": "exam_learning_dataset",
        "exam_count": len(exported_exams),
        "reviewed_exam_count": reviewed_count,
        "holdout_candidate_count": holdout_count,
        "feedback_record_count": len(exported_feedback),
        "exams": exported_exams,
        "feedback_records": exported_feedback,
        "policy": {
            "local_exam_ids_excluded": True,
            "local_document_ids_excluded": True,
            "local_file_paths_excluded": True,
            "source_filenames_retained_for_pdf_matching": True,
            "source_sha256_retained_for_integrity_checks": True,
            "only_completed_steps_used_as_reviewed_examples": True,
            "unreviewed_exams_marked_as_holdout_candidates": True,
            "no_automatic_detector_changes": True,
            "feedback_revision_order_preserved": True,
            "feedback_review_timestamps_included": True,
        },
    }


def _question_option_signature(options: Any) -> list[dict[str, Any]]:
    """Normaliseer opties op inhoud, niet op achteraf toegevoegde type-labels."""
    if not isinstance(options, list):
        return []
    signature: list[dict[str, Any]] = []
    for index, option in enumerate(options):
        if not isinstance(option, dict):
            if isinstance(option, str):
                has_text, has_image = bool(option.strip()), False
            else:
                continue
            letter = str(index)
        else:
            option_type = option.get("option_type")
            text_value = option.get("text", "")
            has_text = (
                bool(text_value.strip()) if isinstance(text_value, str)
                else bool(option.get("has_text"))
            ) or option_type == "combinatie"
            has_image = (
                bool(option.get("image_data"))
                or bool(option.get("has_image"))
                or option_type in {"afbeelding", "combinatie"}
            )
            letter = str(option.get("letter") or index)
        effective_type = (
            "combinatie" if has_text and has_image
            else "afbeelding" if has_image
            else "tekst" if has_text
            else None
        )
        signature.append({
            "letter": letter,
            "has_text": has_text,
            "has_image": has_image,
            **({"option_type": effective_type} if effective_type else {}),
        })
    return signature


def _question_options_changed(before: Any, after: Any) -> bool:
    """Vergelijk optie-inhoud intern; exporteer nooit de teksten zelf."""
    if _question_option_signature(before) != _question_option_signature(after):
        return True

    def text_values(options: Any) -> list[str]:
        if not isinstance(options, list):
            return []
        values = []
        for option in options:
            if isinstance(option, dict):
                value = option.get("text", "")
                values.append(value.strip() if isinstance(value, str) else "")
            elif isinstance(option, str):
                values.append(option.strip())
        return values

    return text_values(before) != text_values(after)


def summarize_workflow_decisions(dataset: dict[str, Any]) -> dict[str, Any]:
    """Vat afgeronde docentbeslissingen samen zonder exameninhoud te exporteren.

    Alleen aantallen en veldnamen worden gerapporteerd. Vraagteksten,
    antwoordteksten, antwoordopties, examennummers, bestandsnamen en lokale
    identificatoren worden uitsluitend intern vergeleken en nooit opgenomen.
    """
    result: dict[str, Any] = {
        "question_analysis": {
            "exam_count": 0,
            "question_count": 0,
            "field_change_counts": {
                "question_type": 0,
                "max_points": 0,
                "options": 0,
                "closed_answer_form": 0,
            },
        },
        "question_start_review": {
            "opgaven": {"exam_count": 0, "candidate_count": 0, "accepted_count": 0, "rejected_count": 0},
            "correctievoorschrift": {"exam_count": 0, "candidate_count": 0, "accepted_count": 0, "rejected_count": 0},
        },
        "fragment_review": {
            "opgaven": {"exam_count": 0, "boundary_override_count": 0, "stitched_selection_count": 0},
            "correctievoorschrift": {"exam_count": 0, "boundary_override_count": 0, "stitched_selection_count": 0},
        },
        "answer_review": {"exam_count": 0, "question_count": 0, "points_mismatch_count": 0},
        "relationship_review": {
            "exam_count": 0,
            "score_mismatch_count": 0,
            "unverified_score_count": 0,
            "missing_cv_count": 0,
            "extra_cv_count": 0,
        },
        "context_review": {
            "exam_count": 0,
            "context_count": 0,
            "reviewed_context_count": 0,
            "unreviewed_context_count": 0,
            "confirmed_no_contexts_exam_count": 0,
        },
    }

    def list_count(evidence: dict[str, Any], key: str) -> int:
        value = evidence.get(key)
        return len(value) if isinstance(value, list) else 0

    for exam in dataset.get("exams", []):
        steps = exam.get("steps") or {}

        question_step = steps.get("opgaven_analyse") or {}
        if question_step.get("status") == "complete":
            evidence = question_step.get("evidence") or {}
            automatic = {
                item.get("question_number"): item
                for item in (evidence.get("automatic_questions") or [])
                if isinstance(item, dict)
            }
            accepted = [
                item for item in (evidence.get("questions") or [])
                if isinstance(item, dict)
            ]
            if accepted:
                result["question_analysis"]["exam_count"] += 1
            for item in accepted:
                number = item.get("question_number")
                original = automatic.get(number)
                if original is None:
                    continue
                result["question_analysis"]["question_count"] += 1
                for field in ("question_type", "max_points", "options", "closed_answer_form"):
                    field_changed = (
                        _question_options_changed(original.get(field), item.get(field))
                        if field == "options"
                        else original.get(field) != item.get(field)
                    )
                    if field_changed:
                        result["question_analysis"]["field_change_counts"][field] += 1

        for step_key, label in (
            ("opgaven_starts", "opgaven"),
            ("cv_starts", "correctievoorschrift"),
        ):
            step = steps.get(step_key) or {}
            if step.get("status") != "complete":
                continue
            evidence = step.get("evidence") or {}
            candidates = [
                item for item in (evidence.get("candidates") or [])
                if isinstance(item, dict)
            ]
            summary = result["question_start_review"][label]
            summary["exam_count"] += 1
            summary["candidate_count"] += len(candidates)
            summary["accepted_count"] += sum(item.get("accepted") is True for item in candidates)
            summary["rejected_count"] += sum(item.get("accepted") is False for item in candidates)

        for step_key, label in (
            ("opgaven_fragments", "opgaven"),
            ("cv_fragments", "correctievoorschrift"),
        ):
            step = steps.get(step_key) or {}
            if step.get("status") != "complete":
                continue
            evidence = step.get("evidence") or {}
            summary = result["fragment_review"][label]
            summary["exam_count"] += 1
            summary["boundary_override_count"] += list_count(evidence, "boundary_overrides")
            summary["stitched_selection_count"] += list_count(evidence, "stitched_selections")

        answer_step = steps.get("antwoorden") or {}
        if answer_step.get("status") == "complete":
            evidence = answer_step.get("evidence") or {}
            questions = [
                item for item in evidence.get("questions", [])
                if isinstance(item, dict)
            ]
            result["answer_review"]["exam_count"] += 1
            result["answer_review"]["question_count"] += len(questions)
            result["answer_review"]["points_mismatch_count"] += sum(
                item.get("points_match") is False for item in questions
            )

        relationship_step = steps.get("relaties") or {}
        if relationship_step.get("status") == "complete":
            evidence = relationship_step.get("evidence") or {}
            summary = result["relationship_review"]
            summary["exam_count"] += 1
            summary["score_mismatch_count"] += list_count(evidence, "score_mismatches")
            summary["unverified_score_count"] += list_count(evidence, "unverified_scores")
            summary["missing_cv_count"] += list_count(evidence, "missing_cv")
            summary["extra_cv_count"] += list_count(evidence, "extra_cv")

        snippet_step = steps.get("snippets") or {}
        if snippet_step.get("status") == "complete":
            evidence = snippet_step.get("evidence") or {}
            contexts = [
                item for item in (evidence.get("contexts") or [])
                if isinstance(item, dict)
            ]
            summary = result["context_review"]
            summary["exam_count"] += 1
            summary["context_count"] += len(contexts)
            summary["reviewed_context_count"] += sum(item.get("reviewed") is True for item in contexts)
            summary["unreviewed_context_count"] += sum(item.get("reviewed") is False for item in contexts)
            if evidence.get("confirmed_no_contexts") is True:
                summary["confirmed_no_contexts_exam_count"] += 1

    return result


def build_manual_analysis_package(
    records: list[dict[str, Any]],
    *,
    app_version: str,
    generated_at: str,
    workflow_step_coverage: dict[str, Any] | None = None,
    workflow_decision_patterns: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Maak een privacybewust, reproduceerbaar pakket voor menselijke programma-analyse.

    Het pakket bevat alleen geaggregeerde patronen en inhoudsvrije regressie-
    kenmerken. Lokale IDs, bestandsnamen, absolute paden, vraagteksten en
    antwoordteksten worden niet geëxporteerd. De uitkomst is bewijsmateriaal
    voor beoordeling, geen opdracht om detectoren automatisch aan te passen.
    """
    return {
        "schema_version": "1.0",
        "export_type": "manual_program_improvement_analysis",
        "generated_at": generated_at,
        "app_version": app_version,
        "reviewed_feedback_record_count": len(records),
        "workflow_step_coverage": workflow_step_coverage or {
            "exam_count": 0,
            "completed_step_exam_counts": {},
        },
        "workflow_decision_patterns": workflow_decision_patterns or {},
        "correction_patterns": summarize_records(records),
        "independent_evidence": independent_exam_summary(records),
        "regression_cases": build_regression_case_inventory(records),
        "layout_families": layout_family_summary(records),
        "visual_boundary_families": visual_boundary_family_summary(records),
        "review_questions": [
            "Welke automatische voorstellen worden het vaakst door docenten aangepast?",
            "Welke correctiepatronen komen terug in meerdere onafhankelijke examens?",
            "Welke lay-outfamilies leveren relatief veel foutieve detecties op?",
            "Welke regressietests ontbreken om deze fouten reproduceerbaar af te vangen?",
            "Is de dekking per verwerkingsstap groot genoeg om een wijziging te onderbouwen?",
        ],
        "policy": {
            "local_exam_ids_excluded": True,
            "local_database_row_ids_excluded": True,
            "absolute_local_paths_excluded": True,
            "source_filenames_excluded": True,
            "question_and_answer_text_excluded": True,
            "teacher_decisions_remain_authoritative": True,
            "automatic_code_changes": False,
            "automatic_detector_changes": False,
            "human_review_required": True,
        },
    }
