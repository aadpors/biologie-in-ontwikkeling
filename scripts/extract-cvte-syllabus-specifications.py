#!/usr/bin/env python3
"""Extract the candidate-action column from the official CE 2028 syllabi."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TAXONOMY = ROOT / "examenverwerker" / "0.19" / "rubricering-taxonomy.json"

SOURCES = {
    "havo": {
        "path": ROOT / "docs" / "bronnen" / "syllabus-biologie-havo-2028-versie-2.pdf",
        "sha256": "6660e9f1cefe3941e097ec9458b0a01d7a5ff90696c070c4f4bfd991667bb758",
        "source": "CvTE, Syllabus biologie havo 2028, versie 2 (april 2026)",
        "first_page": 16,
        "last_page": 27,
    },
    "vwo": {
        "path": ROOT / "docs" / "bronnen" / "syllabus-biologie-vwo-2028-versie-2.pdf",
        "sha256": "5690e08f6664eecc60f198bd6018eff05d63e00781fd1d4aeeae2540db63e41d",
        "source": "CvTE, Syllabus biologie vwo 2028, versie 2 (april 2026)",
        "first_page": 17,
        "last_page": 33,
    },
}


def extract_candidate_actions(pdf: Path, first_page: int, last_page: int, level: str) -> str:
    result = subprocess.run(
        [
            "pdftotext", "-layout", "-f", str(first_page), "-l", str(last_page),
            str(pdf), "-",
        ],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    output: list[str] = []
    in_table = False
    collect_endterm = False

    for raw_line in result.stdout.splitlines():
        line = raw_line.rstrip()
        stripped = line.strip()
        if not stripped:
            if collect_endterm:
                collect_endterm = False
            if in_table and output and output[-1] != "":
                output.append("")
            continue

        if (
            stripped.startswith(f"BIOLOGIE {level.upper()} |")
            or stripped == "Versie 2"
            or re.fullmatch(r"Pagina \d+ van \d+", stripped)
        ):
            continue

        if (
            re.match(r"^[MOP]\s+", stripped)
            or re.match(r"^[MOP]\d+\s+", stripped)
            or re.match(r"^[MOP]\d+\.\d+\s+", stripped)
        ):
            in_table = False
            collect_endterm = False
            output.append(stripped)
            continue

        if stripped == "Eindterm":
            in_table = False
            collect_endterm = True
            output.append(stripped)
            continue

        if collect_endterm:
            output.append(stripped)
            continue

        if stripped.startswith("Specificatie"):
            in_table = True
            output.append("Specificatie")
            continue

        if stripped.startswith("De kandidaat kan in een context:"):
            output.append("De kandidaat kan in een context:")
            continue

        if in_table:
            # Keep the left table column exactly as printed. Deelconcepten in
            # the right column already exist in the accompanying taxonomy.
            left_column = line[:56].rstrip()
            if left_column.strip():
                output.append(left_column.strip())

    compact: list[str] = []
    for value in output:
        if value == "" and (not compact or compact[-1] == ""):
            continue
        compact.append(value)

    return "\n".join(compact).strip() + "\n"


def main() -> None:
    data = json.loads(TAXONOMY.read_text(encoding="utf-8"))
    extracted: dict[str, dict[str, object]] = {}

    for level, source in SOURCES.items():
        pdf = source["path"]
        actual_sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if actual_sha != source["sha256"]:
            raise SystemExit(
                f"{level}: SHA-256 wijkt af; verwacht {source['sha256']}, "
                f"ontvangen {actual_sha}"
            )
        text = extract_candidate_actions(
            pdf, int(source["first_page"]), int(source["last_page"]), level
        )
        if "Specificatie" not in text or "De kandidaat kan in een context:" not in text:
            raise SystemExit(f"{level}: de CE-specificaties konden niet betrouwbaar worden geëxtraheerd.")
        extracted[level] = {
            "source": source["source"],
            "source_file": str(pdf.relative_to(ROOT)).replace("\\", "/"),
            "source_sha256": actual_sha,
            "pdf_pages": f"{source['first_page']}-{source['last_page']}",
            "printed_pages": f"{source['first_page']}-{source['last_page']}",
            "method": "pdftotext -layout; candidate-action (left) column, endterms and section headings",
            "content": text,
        }
        print(
            f"{level}: {len(text)} tekens kandidaat-specificaties uit "
            f"PDF-pagina's {source['first_page']}-{source['last_page']}"
        )

    guidance = data.setdefault("rubriceringGuidance2028", {})
    guidance["specificationTextByLevel"] = extracted
    guidance["specificationTextNote"] = (
        "Bevat de kandidaat-handeling uit de specificatietabellen en de eindtermtekst; "
        "de rechterkolom met deelconcepten staat in de CE-taxonomie. Bron: CvTE-syllabi "
        "biologie havo/vwo 2028, versie 2 (april 2026), met bronvermelding."
    )
    TAXONOMY.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
