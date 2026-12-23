#!/usr/bin/env python3
"""Extract exact CE 2028 syllabus clauses and row-level specification indexes."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

import pdfplumber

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

MOP_HEADING_RE = re.compile(r"\b([MOP]\d+\.\d+)\b")
NUMBERED_ROW_RE = re.compile(r"^(\d+)\s+(.*)$", re.S)
A_HEADING_RE = re.compile(r"^Subdomein\s+(A\d+)\.\s*(.*?)$")


def clean_text(value: str | None) -> str:
    return " ".join((value or "").split())


def extract_candidate_actions(
    pdf: Path,
    first_page: int,
    last_page: int,
    level: str,
    *,
    include_domain_a: bool = True,
) -> str:
    """Extract source prose. The AI receives M/O/P prose plus a CE-only A index."""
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

        a_heading = A_HEADING_RE.match(stripped)
        if a_heading:
            code = int(a_heading.group(1)[1:])
            skip_se_only_a10 = code == 10
            active_column = "A"
            in_table = False
            collect_endterm = False
            if include_domain_a and not skip_se_only_a10:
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
            if include_domain_a or active_column == "MOP":
                output.append(stripped)
            continue

        if collect_endterm:
            if include_domain_a or active_column == "MOP":
                output.append(stripped)
            continue

        if stripped.startswith("Specificatie"):
            in_table = True
            if include_domain_a or active_column == "MOP":
                output.append("Specificatie")
            continue

        if (
            stripped.startswith("De kandidaat kan in een context:")
            or stripped == "De kandidaat kan:"
        ):
            if include_domain_a or active_column == "MOP":
                output.append(stripped)
            continue

        if in_table:
            if active_column == "A" and not include_domain_a:
                continue
            candidate_action = line.rstrip() if active_column == "A" else line[:56].rstrip()
            if candidate_action.strip():
                output.append(candidate_action.strip())

    compact: list[str] = []
    for value in output:
        if value == "" and (not compact or compact[-1] == ""):
            continue
        compact.append(value)

    return "\n".join(compact).strip() + "\n"


def extract_mop_index(
    pdf: Path,
    first_page: int,
    last_page: int,
    level: str,
    source: str,
    source_file: str,
    source_sha256: str,
) -> dict[str, object]:
    """Extract each M/O/P specification row from the PDF's left-hand table column."""
    index: dict[str, dict[str, object]] = {}
    current_code: str | None = None
    current_title = ""
    pending: dict[str, object] | None = None

    def flush_pending() -> None:
        nonlocal pending
        if pending is None:
            return
        if current_code is None:
            raise ValueError(f"{level}: specification row exists without an M/O/P code")
        action = clean_text(" ".join(pending["parts"]))
        if not action:
            raise ValueError(f"{level} {current_code}: empty specification {pending['number']}")
        entry = index[current_code]
        number = int(pending["number"])
        existing = next(
            (item for item in entry["specifications"] if item["number"] == number),
            None,
        )
        item = {
            "number": number,
            "candidate_action": action,
            "pdf_page": int(pending["pdf_page"]),
        }
        if existing and existing["candidate_action"] != action:
            raise ValueError(
                f"{level} {current_code}: conflicting duplicate specification {number}: "
                f"{existing['candidate_action']} / {action}"
            )
        if not existing:
            entry["specifications"].append(item)
        pending = None

    def set_current_code(code: str, title: str) -> None:
        nonlocal current_code, current_title
        if code != current_code:
            flush_pending()
        current_code = code
        if title:
            current_title = title
        entry = index.setdefault(
            code,
            {
                "code": code,
                "title": current_title,
                "type": "MOP",
                "pdf_pages": [],
                "specifications": [],
            },
        )
        if title:
            entry["title"] = title

    with pdfplumber.open(pdf) as document:
        for page_number in range(first_page, last_page + 1):
            page = document.pages[page_number - 1]
            page_text = page.extract_text() or ""
            heading_titles: dict[str, str] = {}
            for line in page_text.splitlines():
                match = re.match(r"^\s*([MOP]\d+\.\d+)\s+(.+?)\s*$", line)
                if match:
                    heading_titles[match.group(1)] = re.sub(
                        r"\s*\([^)]*\)\s*$", "", match.group(2)
                    ).strip()

            # A code cited in prose (for example "Zie ook M4.2") is not a
            # specification heading. Actual subdomain headings sit in the
            # left margin; the x-coordinate filter excludes in-line references.
            headings = sorted(
                [item for item in page.search(MOP_HEADING_RE) if item["x0"] < 100],
                key=lambda item: item["top"],
            )
            tables = sorted(page.find_tables(), key=lambda table: table.bbox[1])
            heading_index = 0

            for table in tables:
                rows = table.extract()
                if not rows:
                    continue
                header = " ".join(clean_text(cell) for cell in rows[0] if cell is not None)
                if "De kandidaat kan" not in header or "Deelconcepten" not in header:
                    continue

                table_top = table.bbox[1]
                while (
                    heading_index < len(headings)
                    and headings[heading_index]["top"] < table_top
                ):
                    code = headings[heading_index]["text"]
                    set_current_code(code, heading_titles.get(code, ""))
                    heading_index += 1

                if current_code is None:
                    raise ValueError(
                        f"{level}, PDF-pagina {page_number}: M/O/P-tabel zonder subdomeincode"
                    )

                entry = index[current_code]
                if page_number not in entry["pdf_pages"]:
                    entry["pdf_pages"].append(page_number)

                for row in rows[1:]:
                    raw_cell = row[0] if row and row[0] else ""
                    for raw_line in str(raw_cell).splitlines() or [""]:
                        cell = clean_text(raw_line)
                        if not cell:
                            continue
                        match = NUMBERED_ROW_RE.match(cell)
                        if match:
                            flush_pending()
                            pending = {
                                "number": int(match.group(1)),
                                "parts": [match.group(2)],
                                "pdf_page": page_number,
                            }
                        elif pending is not None:
                            pending["parts"].append(cell)

            while heading_index < len(headings):
                code = headings[heading_index]["text"]
                set_current_code(code, heading_titles.get(code, ""))
                heading_index += 1

    flush_pending()
    for code, entry in index.items():
        entry["pdf_pages"].sort()
        entry["specifications"].sort(key=lambda item: item["number"])
        numbers = [item["number"] for item in entry["specifications"]]
        if len(numbers) != len(set(numbers)):
            raise ValueError(f"{level} {code}: duplicate specification row numbers")

    total_rows = sum(len(item["specifications"]) for item in index.values())
    expected = {"havo": (29, 103), "vwo": (35, 167)}[level]
    if (len(index), total_rows) != expected:
        raise ValueError(
            f"{level}: expected {expected[0]} M/O/P codes and {expected[1]} rows, "
            f"found {len(index)} codes and {total_rows} rows"
        )
    for required in (["M2.1", "P4.4"] if level == "havo" else ["M1.1", "O9.1", "P2.1", "P4.4"]):
        if required not in index or not index[required]["specifications"]:
            raise ValueError(f"{level}: required specification index missing {required}")

    return {
        "source": source,
        "source_file": source_file,
        "source_sha256": source_sha256,
        "pdf_pages": f"{first_page}-{last_page}",
        "codes": index,
        "specification_count": total_rows,
    }


def _word_is_se_style(word: dict[str, object]) -> bool:
    """The syllabus prints SE-only A5-A9 clauses in grey italic type."""
    fontname = str(word.get("fontname") or "").casefold()
    if "italic" in fontname:
        return True
    colour = word.get("non_stroking_color")
    if isinstance(colour, tuple):
        return bool(colour and max(float(value) for value in colour) > 0.2)
    if isinstance(colour, (int, float)):
        return float(colour) > 0.2
    return False


def extract_domain_a_index(
    pdf: Path,
    first_page: int,
    last_page: int,
    level: str,
) -> dict[str, object]:
    """Extract only the black (CE-applicable) domain-A specification clauses.

    Grey/italic clauses in the syllabus are SE-only and deliberately excluded.
    Their row numbers are recorded separately so that the omission is auditable.
    """
    entries: dict[str, dict[str, object]] = {}
    current_code: str | None = None
    in_endterm = False
    in_specification = False
    pending: dict[str, object] | None = None
    endterm_lines: list[str] = []

    def store_endterm() -> None:
        if current_code and current_code in entries:
            entries[current_code]["endterm"] = clean_text(" ".join(endterm_lines))

    def flush_pending() -> None:
        nonlocal pending
        if pending is None or current_code is None:
            pending = None
            return
        number = int(pending["number"])
        entry = entries[current_code]
        if pending["ce"]:
            entry["specifications"].append(
                {
                    "number": number,
                    "candidate_action": clean_text(" ".join(pending["parts"])),
                    "pdf_page": int(pending["pdf_page"]),
                }
            )
        else:
            entry["excluded_se_specification_numbers"].append(number)
        pending = None

    def close_current() -> None:
        nonlocal in_endterm, in_specification, endterm_lines
        flush_pending()
        store_endterm()
        in_endterm = False
        in_specification = False
        endterm_lines = []

    with pdfplumber.open(pdf) as document:
        for page_number in range(first_page, last_page + 1):
            page = document.pages[page_number - 1]
            words = page.extract_words(
                extra_attrs=["fontname", "non_stroking_color"],
                use_text_flow=False,
            )
            lines: list[dict[str, object]] = []
            for word in sorted(words, key=lambda item: (item["top"], item["x0"])):
                if not lines or abs(float(lines[-1]["top"]) - float(word["top"])) > 1.3:
                    lines.append({"top": word["top"], "words": [word]})
                else:
                    lines[-1]["words"].append(word)

            for line in lines:
                line_words = sorted(line["words"], key=lambda item: item["x0"])
                line_text = clean_text(" ".join(item["text"] for item in line_words))
                if not line_text:
                    continue

                heading = A_HEADING_RE.match(line_text)
                if heading:
                    close_current()
                    current_code = heading.group(1)
                    if current_code == "A10":
                        current_code = None
                        continue
                    entries.setdefault(
                        current_code,
                        {
                            "code": current_code,
                            "title": heading.group(2).strip(),
                            "type": "domain_a_skill",
                            "pdf_page": page_number,
                            "endterm": "",
                            "specifications": [],
                            "excluded_se_specification_numbers": [],
                        },
                    )
                    continue

                # End the domain-A section when an M/O/P specification begins.
                if re.match(r"^[MOP]\d+\.\d+\b", line_text):
                    close_current()
                    current_code = None
                    continue

                if current_code is None:
                    continue

                if line_text.startswith("Eindterm"):
                    flush_pending()
                    in_endterm = True
                    in_specification = False
                    continue
                if line_text.startswith("Specificatie"):
                    store_endterm()
                    in_endterm = False
                    in_specification = True
                    continue

                if in_specification:
                    numbered = NUMBERED_ROW_RE.match(line_text)
                    grey = any(_word_is_se_style(word) for word in line_words)
                    if numbered:
                        flush_pending()
                        pending = {
                            "number": int(numbered.group(1)),
                            "parts": [numbered.group(2)],
                            "pdf_page": page_number,
                            "ce": not grey,
                        }
                    elif pending is not None:
                        pending["parts"].append(line_text)
                        pending["ce"] = bool(pending["ce"]) and not grey
                elif in_endterm:
                    # Endterm text is black in the source; it is retained as
                    # the short, official domain-A objective for this skill.
                    endterm_lines.append(line_text)

    close_current()

    for code, entry in entries.items():
        entry["specifications"].sort(key=lambda item: item["number"])
        entry["excluded_se_specification_numbers"] = sorted(
            set(entry["excluded_se_specification_numbers"])
        )
    if len(entries) != 15 or "A10" in entries:
        raise ValueError(
            f"{level}: expected exactly 15 CE-domain-A skills excluding A10, found {len(entries)}"
        )
    for required in ["A1", "A5", "A6", "A7", "A9", "A11", "A16"]:
        if required not in entries:
            raise ValueError(f"{level}: required domain-A entry missing {required}")
    if entries["A6"]["specifications"] == [] or entries["A7"]["specifications"] == []:
        raise ValueError(f"{level}: expected CE domain-A rows for A6/A7")
    if entries["A6"]["specifications"]:
        expected_a6 = [1, 4, 9]
        actual_a6 = [item["number"] for item in entries["A6"]["specifications"]]
        if actual_a6 != expected_a6:
            raise ValueError(f"{level}: A6 CE rows are {actual_a6}, expected {expected_a6}")
    if level == "vwo":
        entries["A15"]["manual_review_required"] = True
        entries["A16"]["manual_review_required"] = True
        entries["A15"]["manual_review_reason"] = (
            "The name of A15 differs between table 1.4 (page 8) and chapter 3 (page 16)."
        )
        entries["A16"]["manual_review_reason"] = (
            "The name of A16 differs between table 1.4 (page 8) and chapter 3 (page 16)."
        )

    return entries


def main() -> None:
    data = json.loads(TAXONOMY.read_text(encoding="utf-8"))
    extracted: dict[str, dict[str, object]] = {}
    structured_index: dict[str, dict[str, object]] = {}

    for level, source in SOURCES.items():
        pdf = source["path"]
        actual_sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if actual_sha != source["sha256"]:
            raise SystemExit(
                f"{level}: SHA-256 wijkt af; verwacht {source['sha256']}, "
                f"ontvangen {actual_sha}"
            )
        full_text = extract_candidate_actions(
            pdf, int(source["first_page"]), int(source["last_page"]), level,
            include_domain_a=True,
        )
        mop_text = extract_candidate_actions(
            pdf, int(source["first_page"]), int(source["last_page"]), level,
            include_domain_a=False,
        )
        required_headings = (
            ["Subdomein A1.", "Subdomein A5.", "Subdomein A11.", "M2.1", "P4.4"]
            if level == "havo"
            else ["Subdomein A1.", "Subdomein A5.", "Subdomein A11.", "M1.1", "O9.1", "P4.4"]
        )
        if "Specificatie" not in full_text or "De kandidaat kan:" not in full_text:
            raise SystemExit(f"{level}: the syllabus specification text could not be extracted.")
        if any(heading not in full_text for heading in required_headings):
            raise SystemExit(f"{level}: a required CE syllabus heading is missing.")
        if "Subdomein A10." in full_text:
            raise SystemExit(f"{level}: SE-only subdomain A10 must not be included.")

        relative_source = str(pdf.relative_to(ROOT)).replace("\\", "/")
        extracted[level] = {
            "source": source["source"],
            "source_file": relative_source,
            "source_sha256": actual_sha,
            "pdf_pages": f"{source['first_page']}-{source['last_page']}",
            "printed_pages": f"{source['first_page']}-{source['last_page']}",
            "method": "pdftotext -layout; source-faithful domain A prose and M/O/P candidate-action (left) column",
            "content": full_text,
            "mop_content": mop_text,
        }

        mop_index = extract_mop_index(
            pdf, int(source["first_page"]), int(source["last_page"]), level,
            source["source"], relative_source, actual_sha,
        )
        domain_a_index = extract_domain_a_index(
            pdf, int(source["first_page"]), int(source["last_page"]), level
        )
        structured_index[level] = {
            "source": source["source"],
            "source_file": relative_source,
            "source_sha256": actual_sha,
            "pdf_pages": f"{source['first_page']}-{source['last_page']}",
            "mop": mop_index["codes"],
            "domain_a": domain_a_index,
            "counts": {
                "mop_codes": len(mop_index["codes"]),
                "mop_specifications": mop_index["specification_count"],
                "domain_a_skills": len(domain_a_index),
                "domain_a_ce_specifications": sum(
                    len(item["specifications"]) for item in domain_a_index.values()
                ),
            },
        }
        print(
            f"{level}: {len(full_text)} tekens brontekst, "
            f"{mop_index['specification_count']} M/O/P-specificatierijen en "
            f"{structured_index[level]['counts']['domain_a_ce_specifications']} CE-domein-A-rijen"
        )

    guidance = data.setdefault("rubriceringGuidance2028", {})
    guidance["specificationTextByLevel"] = extracted
    guidance["specificationIndexByLevel"] = structured_index
    guidance["specificationTextNote"] = (
        "De brontekst bevat de syllabusformuleringen. Voor AI-rubricering is de gestructureerde "
        "specificatie-index leidend: M/O/P verwijst naar exact genummerde tabelrijen; domein A "
        "bevat uitsluitend zwarte CE-specificatieregels. Grijze/cursieve SE-regels zijn uitgesloten. "
        "A10 is volledig uitgesloten omdat het uitsluitend SE is."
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
