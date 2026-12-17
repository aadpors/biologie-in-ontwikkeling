"""Voorzichtige uitlezing van errata bij examenopgaven.

De originele PDF blijft altijd ongewijzigd. Expliciete uitsluitingen en
scorecorrecties worden als brononderbouwde voorstellen getoond; de docent
bevestigt de verwerking.
"""
from __future__ import annotations

import re
from pathlib import Path

import fitz


_ACTION_PATTERNS = (
    re.compile(r"\\bmoet\\s+(?:de\\s+)?(?:vraag|opgave)\\s*(\\d{1,2})\\s+worden\\s+(?:overgeslagen|doorgestreept|geschrapt)\\b", re.I),
    re.compile(r"\\b(?:vraag|opgave)\\s*(\\d{1,2})\\b.{0,100}\\b(?:vervalt|vervallen|moet\\s+worden\\s+overgeslagen|overslaan|doorstrepen|doorgestreept|geschrapt)\\b", re.I),
    re.compile(r"\\b(?:vraag|opgave)\\s*(\\d{1,2})\\b.{0,100}\\b(?:niet\\s+beantwoorden|niet\\s+maken)\\b", re.I),
    re.compile(r"\\b(?:vervalt|vervallen|moet\\s+worden\\s+overgeslagen|doorstrepen|doorgestreept)\\b.{0,100}\\b(?:vraag|opgave)\\s*(\\d{1,2})\\b", re.I),
)

# Expliciete CvTE-instructie: vraag X krijgt altijd Y scorepunten,
# ongeacht of/hoe de kandidaat antwoordde. Dit is een scorecorrectie,
# geen uitsluiting van de vraag uit de oefenmodule.
_ALWAYS_SCORE_PATTERN = re.compile(
    r"\\b(?:bij\\s+)?vraag\\s*(\\d{1,2})\\s+moeten\\s+altijd\\s+(\\d{1,2})\\s+scorepunten?\\s+worden\\s+toegekend\\b",
    re.I,
)
_ALWAYS_SCORE_CONTEXT = re.compile(
    r"\\bongeacht\\s+(?:of\\s+er\\s+wel\\s+of\\s+geen\\s+antwoord\\s+gegeven\\s+is|het\\s+gegeven\\s+antwoord)\\b",
    re.I,
)


def analyse_erratum_pdf(pdf_path: str | Path) -> dict:
    """Lees de tekstlaag en stel expliciete uitsluitingen/scorecorrecties voor."""
    path = Path(pdf_path)
    with fitz.open(path) as document:
        pages = [page.get_text("text") or "" for page in document]
    text = "\\n".join(pages).strip()
    normalized = re.sub(r"\\s+", " ", text)
    directives = []
    excluded = set()
    seen_score_overrides = set()

    for pattern in _ACTION_PATTERNS:
        for match in pattern.finditer(normalized):
            number = int(match.group(1))
            if not 1 <= number <= 999 or number in excluded:
                continue
            excluded.add(number)
            start, end = max(0, match.start() - 55), min(len(normalized), match.end() + 55)
            directives.append({
                "question_number": number,
                "action": "uitsluiten",
                "evidence": normalized[start:end].strip(),
                "source": path.name,
                "confidence": "explicit",
            })

    for match in _ALWAYS_SCORE_PATTERN.finditer(normalized):
        number, points = int(match.group(1)), int(match.group(2))
        if not (1 <= number <= 999 and 0 <= points <= 99) or number in seen_score_overrides:
            continue
        context = normalized[match.start():min(len(normalized), match.end() + 180)]
        # Alleen vastleggen als de formulering ook het onvoorwaardelijke
        # karakter noemt; een gewone scoretoekenning is geen erratumregel.
        if not _ALWAYS_SCORE_CONTEXT.search(context):
            continue
        seen_score_overrides.add(number)
        start, end = max(0, match.start() - 55), min(len(normalized), match.end() + 180)
        directives.append({
            "question_number": number,
            "action": "score_override",
            "score_points": points,
            "award": "always",
            "evidence": normalized[start:end].strip(),
            "source": path.name,
            "confidence": "explicit",
        })

    return {
        "filename": path.name,
        "page_count": len(pages),
        "text": text,
        "text_available": bool(text),
        "directives": sorted(directives, key=lambda item: (item["question_number"], item["action"])),
        "suggested_excluded_question_numbers": sorted(excluded),
        "suggested_score_overrides": sorted(
            (item for item in directives if item["action"] == "score_override"),
            key=lambda item: item["question_number"],
        ),
        "needs_manual_review": not bool(directives),
    }
