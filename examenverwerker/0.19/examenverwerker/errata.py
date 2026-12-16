"""Voorzichtige uitlezing van errata bij examenopgaven.

De originele PDF blijft altijd ongewijzigd. Alleen expliciete, herkenbare
instructies worden voorgesteld; de docent bevestigt de vraaguitsluitingen
voordat de publicatie verder kan.
"""
from __future__ import annotations

import re
from pathlib import Path

import fitz


_ACTION_PATTERNS = (
    re.compile(r"\bmoet\s+(?:de\s+)?(?:vraag|opgave)\s*(\d{1,2})\s+worden\s+(?:overgeslagen|doorgestreept|geschrapt)\b", re.I),
    re.compile(r"\b(?:vraag|opgave)\s*(\d{1,2})\b.{0,100}\b(?:vervalt|vervallen|moet\s+worden\s+overgeslagen|overslaan|doorstrepen|doorgestreept|geschrapt)\b", re.I),
    re.compile(r"\b(?:vraag|opgave)\s*(\d{1,2})\b.{0,100}\b(?:niet\s+beantwoorden|niet\s+maken)\b", re.I),
    re.compile(r"\b(?:vervalt|vervallen|moet\s+worden\s+overgeslagen|doorstrepen|doorgestreept)\b.{0,100}\b(?:vraag|opgave)\s*(\d{1,2})\b", re.I),
)


def analyse_erratum_pdf(pdf_path: str | Path) -> dict:
    """Lees de tekstlaag en stel uitsluitend expliciete vraaguitsluitingen voor."""
    path = Path(pdf_path)
    with fitz.open(path) as document:
        pages = [page.get_text("text") or "" for page in document]
    text = "\n".join(pages).strip()
    normalized = re.sub(r"\s+", " ", text)
    directives = []
    seen = set()
    for pattern in _ACTION_PATTERNS:
        for match in pattern.finditer(normalized):
            number = int(match.group(1))
            if not 1 <= number <= 999 or number in seen:
                continue
            seen.add(number)
            start, end = max(0, match.start() - 55), min(len(normalized), match.end() + 55)
            directives.append({
                "question_number": number,
                "action": "uitsluiten",
                "evidence": normalized[start:end].strip(),
                "source": path.name,
                "confidence": "explicit",
            })
    return {
        "filename": path.name,
        "page_count": len(pages),
        "text": text,
        "text_available": bool(text),
        "directives": sorted(directives, key=lambda item: item["question_number"]),
        "suggested_excluded_question_numbers": sorted(seen),
        "needs_manual_review": not bool(directives),
    }
