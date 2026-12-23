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



def _mastery_verb_patterns(masteries: dict[str, list[str]]) -> list[tuple[str, str, str]]:
    """Maak bronvaste patronen voor de werkwoorden die paragraaf 2.4 noemt."""
    patterns: list[tuple[str, str, str]] = []
    aliases = {
        "(Be)argumenteren": r"\b(?:be)?argumenteren\b",
        "Relaties/verbanden leggen": r"\b(?:relaties|verbanden)\s+leggen\b",
        "Voorstel doen": r"\b(?:een\s+)?voorstel\s+doen\b",
        "Hypothese opstellen": r"\b(?:een\s+)?hypothese\s+opstellen\b",
        "Conclusie trekken": r"\b(?:een\s+)?conclusie\s+trekken\b",
        "Keuze maken": r"\b(?:een\s+)?keuze\s+maken\b",
    }
    for level, verbs in masteries.items():
        for verb in verbs:
            pattern = aliases.get(verb, r"\b" + re.escape(verb) + r"\b")
            patterns.append((verb, str(level), pattern))
    return patterns


def build_specification_index(
    content: str,
    level: str,
    mastery_levels: dict[str, list[str]],
) -> dict[str, dict[str, object]]:
    """Indexeer alle CE-specificatierijen op hun exacte A- of M/O/P-code."""
    patterns = _mastery_verb_patterns(mastery_levels)
    level_rank = {"benoemen": 1, "verklaren": 2, "beargumenteren": 3}
    index: dict[str, dict[str, object]] = {}
    current_code: str | None = None
    current_title = ""
    current_kind = ""
    in_specification = False
    current_row: dict[str, object] | None = None

    def ensure_entry(code: str, title: str, kind: str) -> None:
        entry = index.setdefault(code, {
            "code": code,
            "title": title or code,
            "kind": kind,
            "rows": [],
        })
        if title and entry.get("title") == code:
            entry["title"] = title

    def finish_row() -> None:
        nonlocal current_row
        if current_row is None:
            return
        text = str(current_row.get("text") or "").strip()
        found: list[tuple[int, str, str]] = []
        for canonical, mastery_level, pattern in patterns:
            for match in re.finditer(pattern, text, flags=re.IGNORECASE):
                found.append((match.start(), canonical, mastery_level))
        found.sort(key=lambda item: item[0])
        verbs: list[str] = []
        verb_levels: list[str] = []
        for _, canonical, mastery_level in found:
            if canonical not in verbs:
                verbs.append(canonical)
                verb_levels.append(mastery_level)
        unique_levels = list(dict.fromkeys(verb_levels))
        highest = max(unique_levels, key=lambda value: level_rank.get(value, 0)) if unique_levels else None
        ambiguous = len(unique_levels) > 1
        current_row["text"] = text
        current_row["mastery_verbs"] = verbs
        current_row["mastery_level"] = highest or "niet_in_tabel"
        current_row["requires_human_review"] = not bool(verbs) or ambiguous
        current_row["human_review_reason"] = (
            "Het handelingswerkwoord in deze specificatierij staat niet in de tabel bij paragraaf 2.4."
            if not verbs else
            "Deze specificatierij bevat handelingswerkwoorden uit meerdere beheersingsniveaus."
            if ambiguous else ""
        )
        current_row["source_level"] = level
        current_row["specification_ref"] = (
            f"{current_code}, specificatie {current_row['number']}"
        )
        if not verbs:
            action = re.match(r"^([A-Za-zÀ-ÿ-]+)", text)
            current_row["unmapped_action"] = action.group(1).lower() if action else ""
        index[str(current_code)]["rows"].append(current_row)
        current_row = None

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        a_heading = re.match(r"^Subdomein\s+(A\d+)\.\s*(.*)$", line)
        if a_heading:
            finish_row()
            current_code = a_heading.group(1)
            current_title = a_heading.group(2).strip()
            current_kind = "domain_a"
            in_specification = False
            ensure_entry(current_code, current_title, current_kind)
            continue

        subdomain_heading = re.match(r"^([MOP])(\d+)(?:\.(\d+))?\s+(.+)$", line)
        if subdomain_heading:
            finish_row()
            major, major_number, minor_number, title_part = subdomain_heading.groups()
            current_code = f"{major}{major_number}.{minor_number}" if minor_number else None
            current_title = re.sub(r"\s*\([^)]*\)\s*$", "", title_part).strip()
            current_kind = "biology"
            in_specification = False
            if current_code:
                ensure_entry(current_code, current_title, current_kind)
            continue

        if line == "Eindterm":
            finish_row()
            in_specification = False
            continue

        if line == "Specificatie":
            finish_row()
            in_specification = current_code is not None
            continue

        if not in_specification or current_code is None:
            continue
        if line.startswith("De kandidaat kan") or line == "Deelconcepten":
            continue

        numbered = re.match(r"^(\d+)\s+(.+)$", line)
        if numbered:
            finish_row()
            current_row = {
                "number": int(numbered.group(1)),
                "text": numbered.group(2).strip(),
            }
            continue

        if current_row is not None:
            current_row["text"] = str(current_row.get("text") or "") + " " + line

    finish_row()
    return index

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
        extracted[level]["specification_index"] = build_specification_index(
            text,
            level,
            data.get("rubriceringGuidance2028", {}).get("masteryLevels", {}).get(level, {}),
        )
        active_terms = data.get("programmeFrameworks", {}).get(level, {}).get("current", {}).get("endterms", [])
        expected_concepts = {
            str(concept).split(" ", 1)[0]
            for term in active_terms
            if str(term.get("code", "")).startswith(("M", "O", "P"))
            for concept in term.get("concepts", [])
        }
        indexed_concepts = {
            code for code, entry in extracted[level]["specification_index"].items()
            if entry.get("kind") == "biology"
        }
        missing_concepts = sorted(expected_concepts - indexed_concepts)
        if missing_concepts:
            raise SystemExit(f"{level}: specificatie-index mist CE-deelconcepten: {missing_concepts}")
        empty_rows = sorted(
            code for code in expected_concepts
            if not extracted[level]["specification_index"].get(code, {}).get("rows")
        )
        if empty_rows:
            raise SystemExit(f"{level}: specifieke CE-deelconcepten hebben geen specificatierijen: {empty_rows}")
        print(
            f"{level}: {len(text)} tekens CE-eindtermen en kandidaat-specificaties uit "
            f"PDF-pagina's {source['first_page']}-{source['last_page']}"
        )

    guidance = data.setdefault("rubriceringGuidance2028", {})
    guidance["specificationTextByLevel"] = extracted
    guidance["specificationTextNote"] = (
        "Bevat de eindtermen en specificaties voor CE-vaardigheden A1-A9 en A11-A16 "
        "(A10 is uitsluitend SE), de kandidaat-handeling uit de M/O/P-specificatietabellen "
        "en een gestructureerde index met specificatienummer, letterlijke handeling en "
        "beheersingsniveau volgens paragraaf 2.4. Handelingswerkwoorden die niet in tabel 2.4 "
        "voorkomen worden expliciet gemarkeerd voor menselijke controle. De M/O/P-rechterkolom "
        "met deelconcepten staat in de CE-taxonomie. Bron: CvTE-syllabi biologie havo/vwo 2028, "
        "versie 2 (april 2026), met bronvermelding."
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
