#!/usr/bin/env python3
"""Extract the candidate-action clauses from official CE 2028 syllabi."""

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
        "first_page": 11,
        "last_page": 27,
    },
    "vwo": {
        "path": ROOT / "docs" / "bronnen" / "syllabus-biologie-vwo-2028-versie-2.pdf",
        "sha256": "5690e08f6664eecc60f198bd6018eff05d63e00781fd1d4aeeae2540db63e41d",
        "source": "CvTE, Syllabus biologie vwo 2028, versie 2 (april 2026)",
        "first_page": 12,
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
    active_column = "MOP"
    skip_se_only_a10 = False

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

        a_heading = re.match(r"^Subdomein A(\d+)\.", stripped)
        if a_heading:
            code = int(a_heading.group(1))
            skip_se_only_a10 = code == 10
            active_column = "A"
            in_table = False
            collect_endterm = False
            if not skip_se_only_a10:
                output.append(stripped)
            continue

        if (
            re.match(r"^[MOP]\s+", stripped)
            or re.match(r"^[MOP]\d+\s+", stripped)
            or re.match(r"^[MOP]\d+\.\d+\s+", stripped)
        ):
            skip_se_only_a10 = False
            active_column = "MOP"
            in_table = False
            collect_endterm = False
            output.append(stripped)
            continue

        if skip_se_only_a10:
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

        if (
            stripped.startswith("De kandidaat kan in een context:")
            or stripped == "De kandidaat kan:"
        ):
            output.append(stripped)
            continue

        if in_table:
            # Domain A is full-width prose; M/O/P uses a two-column table.
            # The right-hand deelconcept column already exists in the taxonomy.
            candidate_action = line.rstrip() if active_column == "A" else line[:56].rstrip()
            if candidate_action.strip():
                output.append(candidate_action.strip())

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
        required_headings = (
            ["Subdomein A1.", "Subdomein A5.", "Subdomein A11.", "M2.1", "P4.4"]
            if level == "havo"
            else ["Subdomein A1.", "Subdomein A5.", "Subdomein A11.", "M1.1", "O9.1", "P4.4"]
        )
        if "Specificatie" not in text or "De kandidaat kan:" not in text:
            raise SystemExit(f"{level}: de CE-specificaties konden niet betrouwbaar worden geëxtraheerd.")
        if any(heading not in text for heading in required_headings):
            raise SystemExit(f"{level}: een verwachte CE-specificatie ontbreekt in het extract.")
        if "Subdomein A10." in text:
            raise SystemExit(f"{level}: uitsluitend-SE-subdomein A10 mag niet actief worden opgenomen.")

        extracted[level] = {
            "source": source["source"],
            "source_file": str(pdf.relative_to(ROOT)).replace("\\", "/"),
            "source_sha256": actual_sha,
            "pdf_pages": f"{source['first_page']}-{source['last_page']}",
            "printed_pages": f"{source['first_page']}-{source['last_page']}",
            "method": "pdftotext -layout; domain A endterms/specifications and M/O/P candidate-action (left) column",
            "content": text,
        }
        print(
            f"{level}: {len(text)} tekens CE-eindtermen en kandidaat-specificaties uit "
            f"PDF-pagina's {source['first_page']}-{source['last_page']}"
        )

    guidance = data.setdefault("rubriceringGuidance2028", {})
    guidance["specificationTextByLevel"] = extracted
    guidance["specificationTextNote"] = (
        "Bevat de eindtermen en specificaties voor CE-vaardigheden A1-A9 en A11-A16 "
        "(A10 is uitsluitend SE) en de kandidaat-handeling uit de M/O/P-specificatietabellen. "
        "De M/O/P-rechterkolom met deelconcepten staat in de CE-taxonomie. Bron: CvTE-syllabi "
        "biologie havo/vwo 2028, versie 2 (april 2026), met bronvermelding."
    )
    guidance["sourceInconsistencies"] = [
        "Havo: de kop bij P4.4 op pagina 27 verwijst naar F2.1, maar P4.1 heeft die verwijzing al. Bijlage 3 op pagina 34 bevestigt de officiële crosswalk P4 → F2. Behoud P4.4 als specificatiecode en F2 als officiële subdomeincode; leid geen officiële code F2.4 af.",
        "Vwo: tabel 1.4 op pagina 8 noemt A15 Contexten en A16 Kennisontwikkeling en -toepassing; hoofdstuk 3 op pagina 16 drukt A15 Kennisontwikkeling en -toepassing en A16 Contexten af. Beide codes staan als CE vermeld. Ken deze vaardigheidscodes niet automatisch toe; markeer een relevante A15/A16-koppeling voor menselijke controle."
    ]
    TAXONOMY.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
