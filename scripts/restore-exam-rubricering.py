import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUBRICERING = ROOT / "scripts" / "exam-rubricering.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    rubric_records = load(RUBRICERING)
    rubric = {item["id"]: item for item in rubric_records}
    if len(rubric) != len(rubric_records):
        raise ValueError("Duplicate question IDs in exam-rubricering.json")

    all_ids = set()
    updated = 0
    for filename in ("exam-open.json", "exam-mcq.json"):
        path = ROOT / filename
        records = load(path)
        for record in records:
            question_id = record.get("id")
            if question_id in all_ids:
                raise ValueError(f"Duplicate question ID across inventories: {question_id}")
            all_ids.add(question_id)
            assignment = rubric.get(question_id)
            if assignment is None:
                raise ValueError(f"No curated syllabus assignment for {question_id}")
            for field in ("theme", "concept", "end"):
                value = assignment.get(field)
                if not value or value == "Nog te rubriceren":
                    raise ValueError(f"Invalid {field} assignment for {question_id}")
                record[field] = value
            updated += 1
        path.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # The legacy exam exports still contain 519 questions from 2024–2026.
    # The shared curated rubric also has separate 2023 module records and
    # historical VWO 2021 TV2 records, which are not part of that legacy set.
    legacy_2023_records = {
        question_id for question_id in set(rubric) - all_ids
        if re.fullmatch(r"(?:ha|vw)23t[12]-(?:open|mcq|closed)-\d+", question_id or "")
    }
    historical_vwo_2021_t2_records = {
        question_id for question_id in set(rubric) - all_ids
        if re.fullmatch(r"vw21t2-\d+", question_id or "")
    }
    missing = set(rubric) - all_ids
    unexpected = missing - legacy_2023_records - historical_vwo_2021_t2_records
    if unexpected:
        raise ValueError(
            f"Rubricering contains IDs absent from generated legacy inventory: {sorted(unexpected)}"
        )
    if missing != legacy_2023_records | historical_vwo_2021_t2_records:
        raise ValueError("Only separate 2023 and curated VWO 2021 TV2 records may be absent from the legacy export inventory.")
    if updated != 519 or len(all_ids) != 519:
        raise ValueError(f"Expected exactly 519 legacy questions, found {updated}")
    if len(legacy_2023_records) != 172:
        raise ValueError(
            f"Expected the 172 separate 2023 rubric records to be excluded from legacy exports, "
            f"found {len(legacy_2023_records)}"
        )
    if len(historical_vwo_2021_t2_records) != 39:
        raise ValueError(
            f"Expected 39 curated VWO 2021 TV2 rubric records outside the legacy inventory, "
            f"found {len(historical_vwo_2021_t2_records)}"
        )

    print(
        f"Restored curated theme, concept and syllabus end-term for all {updated} legacy questions; "
        f"kept {len(legacy_2023_records)} separate 2023 assignments and "
        f"{len(historical_vwo_2021_t2_records)} VWO 2021 TV2 assignments for the new exam module."
    )


if __name__ == "__main__":
    main()
