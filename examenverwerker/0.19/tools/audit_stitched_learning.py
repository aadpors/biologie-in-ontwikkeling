#!/usr/bin/env python3
"""Aggregate privacy-safe audit of teacher-reviewed stitched fragment boundaries.

The report contains distributions and medians only. It never writes exam IDs,
titles, question text, source paths, raw pixel coordinates, or image content.
"""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import sqlite3
import statistics
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


FEATURES = (
    "page_shape",
    "page_zone",
    "page_furniture_region",
    "white_band",
    "horizontal_rule",
    "frame_edge",
    "heading_style",
    "heading_side",
    "repeated_furniture",
    "inner_ink_density",
    "outer_ink_density",
    "inner_ink_density_wide",
    "outer_ink_density_wide",
    "frame_position",
    "frame_span",
    "rule_distance",
    "heading_distance",
    "inner_text_distance",
    "outer_text_distance",
    "structural_text_side",
    "page_frame_pattern",
    "page_rule_pattern",
    "page_heading_pattern",
    "page_text_density",
    "page_whitespace_rhythm",
)


def safe_json(value: Any) -> dict[str, Any]:
    try:
        result = json.loads(value or "{}")
    except (TypeError, ValueError, json.JSONDecodeError):
        return {}
    return result if isinstance(result, dict) else {}


def distribution(values: list[float]) -> dict[str, Any]:
    values = [float(value) for value in values if isinstance(value, (int, float)) and not isinstance(value, bool)]
    if not values:
        return {"count": 0}
    ordered = sorted(values)

    def percentile(fraction: float) -> float:
        position = (len(ordered) - 1) * fraction
        low = int(position)
        high = min(len(ordered) - 1, low + 1)
        weight = position - low
        return round(ordered[low] * (1 - weight) + ordered[high] * weight, 2)

    return {
        "count": len(ordered),
        "median": round(statistics.median(ordered), 2),
        "p10": percentile(0.10),
        "p25": percentile(0.25),
        "p75": percentile(0.75),
        "p90": percentile(0.90),
        "minimum": round(ordered[0], 2),
        "maximum": round(ordered[-1], 2),
        "negative": sum(value < 0 for value in ordered),
        "zero": sum(value == 0 for value in ordered),
        "positive": sum(value > 0 for value in ordered),
    }


def latest_snapshots(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    latest: dict[tuple[str, str, str], dict[str, Any]] = {}
    ungrouped = []
    for row in rows:
        exam_id = str(row.get("exam_id") or "")
        if not exam_id:
            ungrouped.append(row)
            continue
        key = (exam_id, str(row.get("stage") or ""), str(row.get("source_hash") or ""))
        if key not in latest or int(row.get("id") or 0) >= int(latest[key].get("id") or 0):
            latest[key] = row
    return list(latest.values()) + ungrouped


def feature_distribution(examples: list[dict[str, Any]], field: str) -> dict[str, Any]:
    counts: dict[str, Counter[str]] = {feature: Counter() for feature in FEATURES}
    included = 0
    for example in examples:
        features = example.get(field)
        if not isinstance(features, dict) or not features:
            continue
        included += 1
        for feature in FEATURES:
            value = features.get(feature)
            if value not in (None, ""):
                counts[feature][str(value)] += 1
    return {
        "examples_with_features": included,
        "features": {
            name: dict(sorted(counter.items(), key=lambda item: (-item[1], item[0])))
            for name, counter in counts.items() if counter
        },
    }


def top_feature_combinations(examples: list[dict[str, Any]], field: str, limit: int = 12) -> list[dict[str, Any]]:
    selected = (
        "page_shape", "page_furniture_region", "white_band", "horizontal_rule",
        "frame_edge", "heading_style", "heading_side", "structural_text_side",
        "inner_ink_density", "outer_ink_density",
    )
    counts: Counter[tuple[str, ...]] = Counter()
    for example in examples:
        features = example.get(field)
        if not isinstance(features, dict) or not features:
            continue
        values = tuple(str(features.get(key, "unknown")) for key in selected)
        counts[values] += 1
    return [
        {"features": dict(zip(selected, values)), "count": count}
        for values, count in counts.most_common(limit)
    ]


def inspect_boundary_stages(records: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    target_stages = {
        "question_fragments": "fragment_boundaries:opgaven_stitched_pixels",
        "context_fragments": "fragment_boundaries:opgaven_stitched_context_pixels",
    }
    for role, stage in target_stages.items():
        snapshots = [record for record in records if record["stage"] == stage]
        example_count = 0
        manual_only_records = 0
        edge_data = {
            "top": {"offsets": [], "examples": []},
            "bottom": {"offsets": [], "examples": []},
        }
        for record in snapshots:
            automatic = record["automatic"]
            accepted = record["accepted"]
            examples = accepted.get("examples", []) if isinstance(accepted, dict) else []
            if not isinstance(examples, list):
                continue
            if (automatic.get("baseline_available") is False
                    or record["summary"].get("manual_only")):
                manual_only_records += 1
            for example in examples:
                if not isinstance(example, dict):
                    continue
                example_count += 1
                for edge, offset_key, feature_key in (
                    ("top", "start_offset", "accepted_start_layout_features"),
                    ("bottom", "end_offset", "accepted_end_layout_features"),
                ):
                    offset = example.get(offset_key)
                    if isinstance(offset, (int, float)) and not isinstance(offset, bool):
                        edge_data[edge]["offsets"].append(float(offset))
                    edge_data[edge]["examples"].append(example)

        result[role] = {
            "latest_review_snapshots": len(snapshots),
            "independent_exams": len({record["exam_id"] for record in snapshots if record.get("exam_id")}),
            "accepted_fragments_or_boundaries": example_count,
            "manual_only_snapshots": manual_only_records,
            "edges": {},
        }
        for edge, fields in edge_data.items():
            feature_key = "accepted_start_layout_features" if edge == "top" else "accepted_end_layout_features"
            examples = fields["examples"]
            result[role]["edges"][edge] = {
                "accepted_boundary_offsets_pixels": distribution(fields["offsets"]),
                "accepted_boundary_visual_features": feature_distribution(examples, feature_key),
                "common_visual_combinations": top_feature_combinations(examples, feature_key),
            }
    return result


def inspect_context_ranges(records: list[dict[str, Any]]) -> dict[str, Any]:
    snapshots = [record for record in records if record["stage"] == "fragment_review"]
    starts: list[float] = []
    ends: list[float] = []
    widths_before: list[float] = []
    widths_after: list[float] = []
    for record in snapshots:
        changes = record["summary"].get("context_range_changes", [])
        for change in changes if isinstance(changes, list) else []:
            if not isinstance(change, dict):
                continue
            if isinstance(change.get("start_shift"), (int, float)):
                starts.append(float(change["start_shift"]))
            if isinstance(change.get("end_shift"), (int, float)):
                ends.append(float(change["end_shift"]))
        automatic = record["automatic"].get("contexts", [])
        accepted = record["accepted"].get("contexts", [])
        for item in automatic if isinstance(automatic, list) else []:
            if isinstance(item, dict) and isinstance(item.get("suggested_range_size"), int):
                widths_before.append(float(item["suggested_range_size"]))
        for item in accepted if isinstance(accepted, list) else []:
            if isinstance(item, dict) and isinstance(item.get("accepted_range_size"), int):
                widths_after.append(float(item["accepted_range_size"]))
    return {
        "latest_review_snapshots": len(snapshots),
        "independent_exams": len({record["exam_id"] for record in snapshots if record.get("exam_id")}),
        "start_shift_questions": distribution(starts),
        "end_shift_questions": distribution(ends),
        "suggested_range_size": distribution(widths_before),
        "accepted_range_size": distribution(widths_after),
    }


def inspect_current_fragment_groups(connection: sqlite3.Connection) -> dict[str, Any]:
    rows = connection.execute(
        """
        SELECT s.evidence_json
        FROM steps AS s
        WHERE s.step_key = 'opgaven_fragments'
        """
    ).fetchall()
    group_sizes: list[float] = []
    anchor_local_sizes: list[float] = []
    group_full_sizes: list[float] = []
    group_anchor_shortfalls = 0
    groups_with_nonoverlap = 0
    nonoverlapping_adjacent_pairs = 0
    adjacent_pairs_total = 0
    total_groups = 0
    explicit_context_fragments = 0
    legacy_context_fragments = 0
    context_fragments = 0
    question_fragments = 0
    groups_with_explicit_metadata = 0
    multi_fragment_groups = 0
    for row in rows:
        evidence = safe_json(row[0])
        selections = evidence.get("stitched_selections", [])
        if not isinstance(selections, list):
            continue
        questions = [item for item in selections if isinstance(item, dict) and item.get("type") == "vraag"]
        contexts = [item for item in selections if isinstance(item, dict) and item.get("type") == "context"]
        question_fragments += len(questions)
        context_fragments += len(contexts)
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for item in contexts:
            group_id = str(item.get("context_group_id") or "").strip()
            if group_id:
                explicit_context_fragments += 1
                grouped[group_id].append(item)
            else:
                legacy_context_fragments += 1
        for members in grouped.values():
            members.sort(key=lambda item: (
                float(item.get("top", 0)), float(item.get("bottom", 0)), str(item.get("id") or "")
            ))
            anchor = members[0]
            local = anchor.get("question_numbers", [])
            group_numbers = anchor.get("context_group_question_numbers", [])
            local_valid = sorted({n for n in local if isinstance(n, int) and not isinstance(n, bool)})
            full_valid = sorted({n for n in group_numbers if isinstance(n, int) and not isinstance(n, bool)})
            total_groups += 1
            if len(members) > 1:
                multi_fragment_groups += 1
            group_sizes.append(float(len(members)))
            anchor_local_sizes.append(float(len(local_valid)))
            if full_valid:
                groups_with_explicit_metadata += 1
                group_full_sizes.append(float(len(full_valid)))
                if set(full_valid) - set(local_valid):
                    group_anchor_shortfalls += 1

            has_nonoverlap = False
            for previous, following in zip(members, members[1:]):
                adjacent_pairs_total += 1
                previous_numbers = {
                    n for n in previous.get("question_numbers", [])
                    if isinstance(n, int) and not isinstance(n, bool)
                }
                following_numbers = {
                    n for n in following.get("question_numbers", [])
                    if isinstance(n, int) and not isinstance(n, bool)
                }
                if previous_numbers and following_numbers and not (previous_numbers & following_numbers):
                    nonoverlapping_adjacent_pairs += 1
                    has_nonoverlap = True
            if has_nonoverlap:
                groups_with_nonoverlap += 1

    return {
        "exam_steps_with_fragment_evidence": len(rows),
        "saved_question_fragments": question_fragments,
        "saved_context_fragments": context_fragments,
        "explicit_context_fragments": explicit_context_fragments,
        "legacy_context_fragments_without_group_id": legacy_context_fragments,
        "explicit_context_groups": total_groups,
        "multi_fragment_context_groups": multi_fragment_groups,
        "groups_with_non_overlapping_adjacent_fragment_question_ranges": groups_with_nonoverlap,
        "non_overlapping_adjacent_fragment_pairs": nonoverlapping_adjacent_pairs,
        "adjacent_fragment_pairs_checked": adjacent_pairs_total,
        "groups_with_full_range_metadata": groups_with_explicit_metadata,
        "groups_where_anchor_local_range_is_shorter_than_full_group": group_anchor_shortfalls,
        "context_fragments_per_group": distribution(group_sizes),
        "anchor_local_question_count": distribution(anchor_local_sizes),
        "full_group_question_count": distribution(group_full_sizes),
    }


def build_report(snapshot: Path) -> dict[str, Any]:
    with tempfile.NamedTemporaryFile(prefix="bioscope-learning-", suffix=".sqlite3") as temp:
        with gzip.open(snapshot, "rb") as source, open(temp.name, "wb") as target:
            shutil.copyfileobj(source, target)
        connection = sqlite3.connect(temp.name)
        connection.row_factory = sqlite3.Row
        try:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            exam_count = int(connection.execute("SELECT COUNT(*) FROM exams").fetchone()[0])
            rows = connection.execute(
                """
                SELECT id, exam_id, stage, source_hash, created_at,
                       automatic_json, accepted_json, correction_summary_json
                FROM fragment_learning_feedback
                ORDER BY id
                """
            ).fetchall()
            records = []
            for row in rows:
                records.append({
                    "id": int(row["id"]),
                    "exam_id": str(row["exam_id"]),
                    "stage": str(row["stage"]),
                    "source_hash": str(row["source_hash"] or ""),
                    "created_at": str(row["created_at"] or ""),
                    "automatic": safe_json(row["automatic_json"]),
                    "accepted": safe_json(row["accepted_json"]),
                    "summary": safe_json(row["correction_summary_json"]),
                })
            snapshots = latest_snapshots(records)
            stages: dict[str, dict[str, int]] = {}
            for stage in sorted({record["stage"] for record in snapshots}):
                subset = [record for record in snapshots if record["stage"] == stage]
                stages[stage] = {
                    "latest_snapshots": len(subset),
                    "independent_exams": len({record["exam_id"] for record in subset if record["exam_id"]}),
                    "accepted_examples": sum(
                        len(record["accepted"].get("examples", []))
                        for record in subset
                        if isinstance(record["accepted"].get("examples", []), list)
                    ),
                }
            profile_summary = {}
            try:
                import sys
                package_root = Path(__file__).resolve().parents[1]
                if str(package_root) not in sys.path:
                    sys.path.insert(0, str(package_root))
                from examenverwerker.learning import build_boundary_learning_profile
                profiles = build_boundary_learning_profile(snapshots)
                for name, profile in profiles.items():
                    manual = profile.get("manual_reference_profiles", {})
                    visual = profile.get("visual_profiles", {})
                    profile_summary[name] = {
                        "paired_examples": profile.get("examples", 0),
                        "independent_exams": profile.get("independent_exams", 0),
                        "manual_reference_examples": profile.get("manual_reference_examples", 0),
                        "offset_profile_active": bool(profile.get("active")),
                        "manual_top_active_families": sum(1 for item in manual.get("top", {}).values() if item.get("active")),
                        "manual_bottom_active_families": sum(1 for item in manual.get("bottom", {}).values() if item.get("active")),
                        "paired_top_active_families": sum(1 for item in visual.get("top", {}).values() if item.get("active")),
                        "paired_bottom_active_families": sum(1 for item in visual.get("bottom", {}).values() if item.get("active")),
                    }
            except Exception as error:  # Keep the raw audit useful if an optional profile import fails.
                profile_summary = {"profile_build_error": type(error).__name__}
            return {
                "schema_version": 1,
                "database_integrity": integrity,
                "exam_count": exam_count,
                "feedback_rows_total": len(records),
                "latest_feedback_snapshots": len(snapshots),
                "stage_summary": stages,
                "stitched_question_and_context_boundaries": inspect_boundary_stages(snapshots),
                "context_question_range_corrections": inspect_context_ranges(snapshots),
                "currently_saved_stitched_groups": inspect_current_fragment_groups(connection),
                "learned_profile_summary": profile_summary,
                "interpretation": {
                    "question_bottom_offset": "Negatief betekent dat de docent de vraagondergrens hoger (eerder) legde dan het automatische voorstel; positief betekent later/lager.",
                    "context_question_range_start_shift": "Negatief betekent dat de docent de context vanaf een lager vraagnummer liet beginnen; positief vanaf een hoger nummer.",
                    "context_question_range_end_shift": "Negatief betekent dat de docent de context bij een lager eindvraagnummer liet stoppen; positief bij een hoger nummer.",
                    "privacy": "Alleen geaggregeerde aantallen, verdelingen en visuele categorieën; geen examennamen, identifiers, vraagteksten, coördinaten of afbeeldingsdata.",
                },
            }
        finally:
            connection.close()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", type=Path, default=Path("synced-data/database-snapshot.sqlite3.gz"))
    parser.add_argument("--output", type=Path, default=Path("stitched-learning-audit.json"))
    args = parser.parse_args()
    if not args.database.is_file():
        raise SystemExit(f"Database snapshot not found: {args.database}")
    report = build_report(args.database)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "exam_count": report["exam_count"],
        "feedback_rows_total": report["feedback_rows_total"],
        "latest_feedback_snapshots": report["latest_feedback_snapshots"],
        "stage_summary": report["stage_summary"],
        "question_context_boundary_roles": list(report["stitched_question_and_context_boundaries"]),
        "current_context_groups": report["currently_saved_stitched_groups"],
        "output": str(args.output),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
