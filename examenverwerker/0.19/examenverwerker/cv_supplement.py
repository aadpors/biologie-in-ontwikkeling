"""Voorbereiden van een veilige, controleerbare CV-aanvulling.

Een aanvulling wordt nooit automatisch over het oorspronkelijke CV heen
geplaatst. De module maakt per pagina een voorstel en vraagt de docent om
ieder wijzigingsonderdeel als toevoegen, vervangen of handmatig beoordelen
te classificeren. De bron-PDF en het oorspronkelijke correctievoorschrift
blijven altijd afzonderlijk bewaard.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import fitz
from PIL import Image

QUESTION_REFERENCE = re.compile(r"\b(?:vraag|vragen)\s*(\d{1,2})\b", re.IGNORECASE)
REPLACE_SIGNALS = ("vervangt", "vervangen", "in plaats van", "komt te vervallen", "vervalt", "moet worden gelezen als")
ADD_SIGNALS = ("toevoegen", "toegevoegd", "extra", "aanvullend")



_ALWAYS_SCORE_PATTERNS = (
    re.compile(
        r"\b(?:bij\s+)?vraag\s*(\d{1,2})\s+moeten\s+altijd\s+(\d{1,2})\s+scorepunten?\s+worden\s+toegekend\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:bij\s+)?vraag\s*(\d{1,2})\s*[:,-]?\s*altijd\s+(\d{1,2})\s+scorepunten?\s+toekennen\b",
        re.IGNORECASE,
    ),
)
_ALWAYS_SCORE_CONTEXT = re.compile(
    r"\bongeacht\s+(?:of\s+er\s+wel\s+of\s+geen\s+antwoord\s+gegeven\s+is|het\s+gegeven\s+antwoord)\b",
    re.IGNORECASE,
)


def detect_unconditional_score_overrides(text: str) -> list[dict[str, Any]]:
    """Herken uitsluitend expliciete regels die onafhankelijk van het antwoord gelden."""
    normalized = re.sub(r"\s+", " ", str(text or "")).strip()
    overrides = []
    seen: set[int] = set()
    for pattern in _ALWAYS_SCORE_PATTERNS:
        for match in pattern.finditer(normalized):
            number, points = int(match.group(1)), int(match.group(2))
            if not (1 <= number <= 60 and 0 <= points <= 20) or number in seen:
                continue
            context = normalized[match.start():min(len(normalized), match.end() + 220)]
            if not _ALWAYS_SCORE_CONTEXT.search(context):
                continue
            seen.add(number)
            start = max(0, match.start() - 50)
            end = min(len(normalized), match.end() + 220)
            overrides.append({
                "question_number": number,
                "action": "score_override",
                "score_points": points,
                "award": "always",
                "evidence": normalized[start:end].strip(),
                "confidence": "explicit",
            })
    return overrides

def score_override_covers_fragment(
    question_numbers: Any,
    score_overrides: Any,
) -> bool:
    """Een scorecorrectie mag alleen gelden voor exact de vragen in dat fragment."""
    if not isinstance(question_numbers, list) or not isinstance(score_overrides, list):
        return False
    if not question_numbers or not score_overrides:
        return False
    if any(not isinstance(number, int) or isinstance(number, bool) for number in question_numbers):
        return False
    override_numbers = [
        item.get("question_number")
        for item in score_overrides
        if isinstance(item, dict)
    ]
    if len(override_numbers) != len(score_overrides):
        return False
    if any(not isinstance(number, int) or isinstance(number, bool) for number in override_numbers):
        return False
    return (
        len(set(question_numbers)) == len(question_numbers)
        and len(set(override_numbers)) == len(override_numbers)
        and set(question_numbers) == set(override_numbers)
    )



_REPLACEMENT_INTRO = re.compile(
    r"\bvervangen\s+worden\s+door\s*:\s*",
    re.IGNORECASE,
)
_REPLACEMENT_END = re.compile(
    r"(?im)^\s*(?:en\s*$|NB\b.*$|(?:VW|HA)-\d{3,4}\S*\s*$|Namens het College\b.*$)"
)
_COMMENT_HEADING = re.compile(r"(?im)^\s*opmerking(?:en|\s*\(en\))?\s*:?\s*$")


def extract_replacement_comments(supplement_text: str) -> str | None:
    """Haal uitsluitend de nieuwe opmerkingen uit een CV-vervangingsinstructie."""
    text = str(supplement_text or "").replace("\r\n", "\n").replace("\r", "\n")
    intro = _REPLACEMENT_INTRO.search(text)
    if not intro:
        return None
    replacement = text[intro.end():]
    end = _REPLACEMENT_END.search(replacement)
    if end:
        replacement = replacement[:end.start()]
    replacement = replacement.strip()
    if not replacement or not _COMMENT_HEADING.search(replacement):
        return None
    return replacement


def replace_cv_comment_block(answer_text: str, supplement_text: str) -> str | None:
    """Vervang alleen de bestaande Opmerking(en), behoud de rest van het CV."""
    replacement = extract_replacement_comments(supplement_text)
    if replacement is None:
        return None
    original = str(answer_text or "").replace("\r\n", "\n").replace("\r", "\n").rstrip()
    headings = list(_COMMENT_HEADING.finditer(original))
    if headings:
        return original[:headings[-1].start()].rstrip() + "\n\n" + replacement
    return (original + "\n\n" + replacement).strip()

def last_comment_heading_line_index(lines: list[str]) -> int | None:
    """Geef de laatste zelfstandige Opmerking(en)-regel in een lijst PDF-regels."""
    matches = [
        index for index, line in enumerate(lines)
        if _COMMENT_HEADING.fullmatch(str(line or "").strip())
    ]
    return matches[-1] if matches else None


def replacement_comment_line_span(lines: list[str]) -> tuple[int, int] | None:
    """Vind de exacte regels van de nieuwe Opmerking(en) na een vervangingsinstructie.

    Het bereik begint bij de kop Opmerking(en) ná 'vervangen worden door'
    en stopt vóór een afsluitende 'en', NB of administratieve slotregel.
    De indices verwijzen naar de aangeleverde PDF-tekstregels.
    """
    text = "\n".join(str(line or "") for line in lines)
    intro = _REPLACEMENT_INTRO.search(text)
    if not intro:
        return None
    heading = _COMMENT_HEADING.search(text, intro.end())
    if not heading:
        return None
    end_match = _REPLACEMENT_END.search(text, heading.end())
    end_position = end_match.start() if end_match else len(text)
    if end_position <= heading.start():
        return None

    line_starts = [0]
    line_starts.extend(match.end() for match in re.finditer("\n", text))
    start_line = max(
        (index for index, start in enumerate(line_starts) if start <= heading.start()),
        default=0,
    )
    end_line = max(
        (index for index, start in enumerate(line_starts) if start < end_position),
        default=start_line,
    )
    while end_line > start_line and not str(lines[end_line] or "").strip():
        end_line -= 1
    return (start_line, end_line) if end_line >= start_line else None


def compose_replaced_comment_image(
    original_image_path: str,
    supplement_image_path: str,
    original_cut_y: int,
    replacement_start_y: int,
    replacement_end_y: int,
    output_path: str,
    *,
    gap: int = 16,
) -> bool:
    """Knip oude opmerkingen visueel weg en plak alleen de nieuwe opmerkingen terug.

    Beide bronafbeeldingen blijven ongewijzigd. De nieuwe afbeelding bevat
    het oorspronkelijke CV tot vlak vóór de oude Opmerking(en)-kop, gevolgd
    door het nieuwe opmerkingenblok uit de goedgekeurde aanvulling.
    """
    try:
        with Image.open(original_image_path) as source:
            original = source.convert("RGB")
        with Image.open(supplement_image_path) as source:
            supplement = source.convert("RGB")
    except (OSError, ValueError):
        return False

    try:
        cut = int(original_cut_y)
        start = int(replacement_start_y)
        end = int(replacement_end_y)
        if not (1 <= cut < original.height):
            return False

        # Tekstposities worden vanuit PDF-regels terugvertaald naar pixels.
        # De kleine veiligheidsmarges rond de eerste/laatste tekstregel mogen
        # daardoor enkele pixels buiten de al uitgesneden bronafbeelding vallen
        # (bijvoorbeeld wanneer de nieuwe opmerkingen tot aan de onderrand
        # doorlopen). Knip uitsluitend die marge af; grotere afwijkingen blijven
        # een harde fout zodat nooit een verkeerde passage wordt samengesteld.
        boundary_tolerance = 8
        if start < 0:
            if -start > boundary_tolerance:
                return False
            start = 0
        elif start >= supplement.height:
            if start - (supplement.height - 1) > boundary_tolerance:
                return False
            start = supplement.height - 1

        if end > supplement.height:
            if end - supplement.height > boundary_tolerance:
                return False
            end = supplement.height
        elif end < 1:
            if 1 - end > boundary_tolerance:
                return False
            end = 1

        if not (0 <= start < end <= supplement.height):
            return False
        prefix = original.crop((0, 0, original.width, cut))
        replacement = supplement.crop((0, start, supplement.width, end))
        if prefix.height < 1 or replacement.height < 1:
            prefix.close()
            replacement.close()
            return False

        width = max(prefix.width, replacement.width)
        output = Image.new(
            "RGB",
            (width, prefix.height + max(0, int(gap)) + replacement.height),
            "white",
        )
        output.paste(prefix, (0, 0))
        output.paste(replacement, (0, prefix.height + max(0, int(gap))))
        Path(output_path).parent.mkdir(parents=True, exist_ok=True)
        output.save(output_path, format="PNG", optimize=True)
        output.close()
        prefix.close()
        replacement.close()
        return True
    finally:
        original.close()
        supplement.close()


def analyse_supplement(pdf_path: str) -> dict[str, Any]:
    """Lees alle pagina's en maak controle-items zonder iets samen te voegen."""
    items = []
    with fitz.open(pdf_path) as pdf:
        for page_index, page in enumerate(pdf):
            text = page.get_text("text").strip()
            if not text:
                # Scans blijven zichtbaar als pagina-item, maar krijgen geen
                # automatisch voorstel. OCR mag later als afzonderlijke
                # herkenningslaag worden toegevoegd.
                items.append({"page_index": page_index, "page_number": page_index + 1,
                              "question_numbers": [], "text": "",
                              "action": "handmatig", "reason": "Geen tekstlaag; visuele controle nodig.",
                              "reviewed": False})
                continue
            references = list(QUESTION_REFERENCE.finditer(text))
            numbers = sorted({int(match.group(1)) for match in references})
            # Wanneer één supplementpagina meerdere vragen behandelt, wordt
            # de tekst vanaf iedere expliciete vraagverwijzing tot de volgende
            # verwijzing apart bewaard. Zo krijgt vraag 12 niet per ongeluk de
            # volledige tekst van de wijziging voor vraag 13 erbij.
            question_texts: dict[str, str] = {}
            for index, match in enumerate(references):
                number = int(match.group(1))
                end = references[index + 1].start() if index + 1 < len(references) else len(text)
                section = text[match.start():end].strip()
                question_texts[str(number)] = (question_texts.get(str(number), "") + "\n\n" + section).strip()
            lowered = text.casefold()
            replace = any(signal in lowered for signal in REPLACE_SIGNALS)
            add = any(signal in lowered for signal in ADD_SIGNALS)
            if replace and not add:
                action, reason = "vervangen", "De tekst bevat een expliciete vervangingsformulering; controleer de reikwijdte."
            elif add and not replace:
                action, reason = "toevoegen", "De tekst lijkt een aanvulling te beschrijven; controleer de koppeling."
            else:
                action, reason = "handmatig", "Geen eenduidige toevoeging of vervanging herkend."
            items.append({"page_index": page_index, "page_number": page_index + 1,
                          "question_numbers": numbers, "question_texts": question_texts, "text": text,
                          "action": action, "reason": reason, "reviewed": False})
    return {"page_count": len(items), "items": items}



def build_supplement_fragment_feedback(
    automatic_fragments: list[dict[str, Any]],
    accepted_fragments: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Maak inhoudsvrije feedback over docentbeslissingen bij CV-fragmenten.

    Alleen het aantal gekoppelde vragen, de gekozen actie en de reviewstatus
    worden bewaard. Selectie-ID's, paginanummers, fragmenttekst en afbeeldingen
    blijven buiten de leerdataset.
    """
    if not isinstance(automatic_fragments, list) or not isinstance(accepted_fragments, list):
        return None
    automatic_by_id = {
        str(item.get("selection_id")): item for item in automatic_fragments
        if isinstance(item, dict) and item.get("selection_id") is not None
    }
    accepted_by_id = {
        str(item.get("selection_id")): item for item in accepted_fragments
        if isinstance(item, dict) and item.get("selection_id") is not None
    }
    if not automatic_by_id or set(automatic_by_id) != set(accepted_by_id):
        return None
    allowed_actions = {"toevoegen", "vervangen", "handmatig", "negeren", "score_override"}
    automatic_records = []
    accepted_records = []
    action_counts = {action: 0 for action in sorted(allowed_actions)}
    for selection_id in sorted(automatic_by_id):
        before = automatic_by_id[selection_id]
        after = accepted_by_id[selection_id]
        numbers = before.get("question_numbers", [])
        action = after.get("action")
        if (
            not isinstance(numbers, list)
            or any(not isinstance(number, int) or isinstance(number, bool) for number in numbers)
            or action not in allowed_actions
        ):
            continue
        question_count = len(set(numbers))
        automatic_records.append({"question_count": question_count})
        accepted_records.append({
            "question_count": question_count,
            "action": action,
            "reviewed": bool(after.get("reviewed")),
        })
        action_counts[action] += 1
    if not accepted_records:
        return None
    return {
        "automatic": {"fragments": automatic_records},
        "accepted": {"fragments": accepted_records},
        "summary": {
            "reviewed_fragment_count": sum(item["reviewed"] for item in accepted_records),
            "fragment_count": len(accepted_records),
            "action_counts": action_counts,
            "reviewed_by_user": all(item["reviewed"] for item in accepted_records),
        },
    }


def validate_supplement_review(payload: dict[str, Any], expected_pages: set[int]) -> dict[str, Any]:
    """Bewaar expliciete keuzes per supplementpagina; nooit automatisch toepassen."""
    items = payload.get("items")
    if not isinstance(items, list):
        raise ValueError("De controle van de aanvulling ontbreekt.")
    cleaned = []
    seen = set()
    allowed = {"toevoegen", "vervangen", "handmatig", "negeren", "score_override"}
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Een aanvulling-item heeft een ongeldig formaat.")
        page = item.get("page_number")
        if not isinstance(page, int) or page not in expected_pages or page in seen:
            raise ValueError("Een paginanummer ontbreekt, is dubbel of hoort niet bij de aanvulling.")
        seen.add(page)
        action = item.get("action")
        if action not in allowed:
            raise ValueError(f"Ongeldige verwerkingskeuze op pagina {page}.")
        question_numbers = item.get("question_numbers", [])
        if (not isinstance(question_numbers, list) or
                any(not isinstance(number, int) or not 1 <= number <= 60 for number in question_numbers) or
                len(set(question_numbers)) != len(question_numbers)):
            raise ValueError(f"Ongeldige vraagkoppeling op supplementpagina {page}.")
        if action in {"toevoegen", "vervangen", "score_override"} and not question_numbers:
            raise ValueError(f"Koppel supplementpagina {page} aan ten minste één vraag.")
        score_overrides = []
        if action == "score_override":
            submitted_overrides = item.get("score_overrides", [])
            if not isinstance(submitted_overrides, list) or not submitted_overrides:
                raise ValueError(f"Op supplementpagina {page} is geen expliciete onvoorwaardelijke scorecorrectie herkend.")
            for override in submitted_overrides:
                if (
                    not isinstance(override, dict)
                    or override.get("action") != "score_override"
                    or override.get("award") != "always"
                    or override.get("confidence") != "explicit"
                    or override.get("question_number") not in question_numbers
                    or not isinstance(override.get("score_points"), int)
                    or isinstance(override.get("score_points"), bool)
                    or not 0 <= override.get("score_points") <= 20
                ):
                    raise ValueError(f"Ongeldige scorecorrectie op supplementpagina {page}.")
            if not score_override_covers_fragment(question_numbers, submitted_overrides):
                raise ValueError(
                    f"De scorecorrectie op pagina {page} moet precies alle aan dit fragment gekoppelde vragen dekken."
                )
            score_overrides = submitted_overrides
        cleaned.append({"page_number": page, "action": action,
                        "question_numbers": sorted(question_numbers),
                        "score_overrides": score_overrides,
                        "reviewed": bool(item.get("reviewed"))})
    if seen != expected_pages:
        raise ValueError("Controleer iedere pagina van de aanvulling.")
    reviewed = sum(item["reviewed"] for item in cleaned)
    return {"items": cleaned, "reviewed_count": reviewed,
            "reviewed_all_pages": reviewed == len(cleaned),
            "merge_policy": "reviewed_decisions_only"}
