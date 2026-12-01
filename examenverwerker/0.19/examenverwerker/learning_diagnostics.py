"""Pure helper functions for explainable feedback diagnostics."""
from typing import Any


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


def summarize_records(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize correction patterns by workflow stage; no training actions."""
    by_stage: dict[str, dict[str, Any]] = {}
    for record in records:
        stage = str(record.get("stage", "unknown"))
        bucket = by_stage.setdefault(stage, {"records": 0, "records_with_changes": 0, "changed_paths": {}})
        bucket["records"] += 1
        paths = changed_paths(record.get("automatic", {}), record.get("accepted", {}))
        if paths: bucket["records_with_changes"] += 1
        for path in paths: bucket["changed_paths"][path] = bucket["changed_paths"].get(path, 0) + 1
    for bucket in by_stage.values():
        bucket["changed_paths"] = dict(sorted(bucket["changed_paths"].items(), key=lambda item: (-item[1], item[0])))
    return {"schema_version":"1.0", "records_analyzed":len(records), "stages":by_stage,
            "interpretation":"frequentie van afwijkende structuurvelden; geen kwaliteits- of foutscore",
            "policy":{"no_detector_changes":True,"teacher_review_required":True}}
