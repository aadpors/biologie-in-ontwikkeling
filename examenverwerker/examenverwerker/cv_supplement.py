"""Voorbereiden van een veilige, controleerbare CV-aanvulling.

Iedere expliciete vraagverwijzing krijgt een eigen wijzigingsbesluit. Zo kan
één PDF-pagina met meerdere vragen verschillende acties bevatten zonder dat
een toevoeging per ongeluk ook als vervanging wordt behandeld.
"""
from __future__ import annotations

import re
from typing import Any

import fitz

QUESTION_REFERENCE = re.compile(r"\b(?:vraag|vragen)\s*(\d{1,2})\b", re.IGNORECASE)
REPLACE_SIGNALS = ("vervangt", "vervangen", "in plaats van", "komt te vervallen", "vervalt", "moet worden gelezen als")
ADD_SIGNALS = ("toevoegen", "toegevoegd", "extra", "aanvullend")


def _classify_action(text: str) -> tuple[str, str]:
    """Classificeer alleen expliciete wijzigingstaal; twijfel blijft handmatig."""
    lowered = text.casefold()
    replace = any(signal in lowered for signal in REPLACE_SIGNALS)
    add = any(signal in lowered for signal in ADD_SIGNALS)
    if replace and not add:
        return "vervangen", "Expliciete vervangingsformulering gevonden; controleer de reikwijdte."
    if add and not replace:
        return "toevoegen", "Aanvullende formulering gevonden; controleer de koppeling."
    return "handmatig", "Geen eenduidige toevoeging of vervanging herkend."


def analyse_supplement(pdf_path: str) -> dict[str, Any]:
    """Lees alle pagina's en maak per expliciete vraagverwijzing een voorstel."""
    items = []
    with fitz.open(pdf_path) as pdf:
        for page_index, page in enumerate(pdf):
            text = page.get_text("text").strip()
            if not text:
                items.append({
                    "page_index": page_index, "page_number": page_index + 1,
                    "question_numbers": [], "question_texts": {}, "segments": [],
                    "text": "", "action": "handmatig",
                    "reason": "Geen tekstlaag; visuele controle nodig.",
                    "reviewed": False,
                })
                continue

            references = list(QUESTION_REFERENCE.finditer(text))
            question_texts: dict[str, str] = {}
            for index, match in enumerate(references):
                number = int(match.group(1))
                end = references[index + 1].start() if index + 1 < len(references) else len(text)
                section = text[match.start():end].strip()
                key = str(number)
                question_texts[key] = (question_texts.get(key, "") + "\n\n" + section).strip()

            segments = []
            for number_text, section in question_texts.items():
                action, reason = _classify_action(section)
                segments.append({
                    "question_number": int(number_text), "text": section,
                    "action": action, "reason": reason, "reviewed": False,
                })

            actions = {segment["action"] for segment in segments}
            if not segments:
                page_action, page_reason = _classify_action(text)
            elif len(actions) == 1:
                page_action, page_reason = next(iter(actions)), segments[0]["reason"]
            else:
                page_action = "handmatig"
                page_reason = "Deze pagina bevat verschillende vraagwijzigingen; beoordeel iedere vraag afzonderlijk."
            items.append({
                "page_index": page_index, "page_number": page_index + 1,
                "question_numbers": sorted(int(number) for number in question_texts),
                "question_texts": question_texts, "segments": segments,
                "text": text, "action": page_action, "reason": page_reason,
                "reviewed": False,
            })
    return {"page_count": len(items), "items": items}


def validate_supplement_review(payload: dict[str, Any], expected_pages: set[int]) -> dict[str, Any]:
    """Valideer afzonderlijke beslissingen per vraag, met legacy-paginafallback."""
    items = payload.get("items")
    if not isinstance(items, list):
        raise ValueError("De controle van de aanvulling ontbreekt.")
    cleaned = []
    seen_pages: set[int] = set()
    allowed = {"toevoegen", "vervangen", "handmatig", "negeren"}

    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Een aanvulling-item heeft een ongeldig formaat.")
        page = item.get("page_number")
        if not isinstance(page, int) or page not in expected_pages or page in seen_pages:
            raise ValueError("Een paginanummer ontbreekt, is dubbel of hoort niet bij de aanvulling.")
        seen_pages.add(page)

        if "segments" in item:
            segments = item.get("segments")
            if not isinstance(segments, list):
                raise ValueError(f"Ongeldige vraagonderdelen op supplementpagina {page}.")
            cleaned_segments = []
            seen_questions: set[int] = set()
            for segment in segments:
                if not isinstance(segment, dict):
                    raise ValueError(f"Een wijzigingsonderdeel op pagina {page} heeft een ongeldig formaat.")
                number = segment.get("question_number")
                action = segment.get("action")
                if not isinstance(number, int) or not 1 <= number <= 60 or number in seen_questions:
                    raise ValueError(f"Ongeldige of dubbele vraagkoppeling op supplementpagina {page}.")
                if action not in allowed:
                    raise ValueError(f"Ongeldige verwerkingskeuze voor vraag {number} op pagina {page}.")
                seen_questions.add(number)
                cleaned_segments.append({
                    "question_number": number, "action": action,
                    "reviewed": bool(segment.get("reviewed")),
                })
            if not cleaned_segments:
                raise ValueError(f"Supplementpagina {page} heeft geen vraagverwijzing; gebruik de handmatige paginakoppeling.")
            page_reviewed = all(segment["reviewed"] for segment in cleaned_segments)
            cleaned.append({
                "page_number": page, "segments": cleaned_segments,
                "question_numbers": sorted(seen_questions), "action": "handmatig",
                "reviewed": page_reviewed,
            })
        else:
            # Compatibiliteit met reeds opgeslagen concepten en pagina's zonder
            # expliciete vraagverwijzing: de docent koppelt die handmatig.
            action = item.get("action")
            if action not in allowed:
                raise ValueError(f"Ongeldige verwerkingskeuze op pagina {page}.")
            question_numbers = item.get("question_numbers", [])
            if (not isinstance(question_numbers, list) or
                    any(not isinstance(number, int) or not 1 <= number <= 60 for number in question_numbers) or
                    len(set(question_numbers)) != len(question_numbers)):
                raise ValueError(f"Ongeldige vraagkoppeling op supplementpagina {page}.")
            if action in {"toevoegen", "vervangen"} and not question_numbers:
                raise ValueError(f"Koppel supplementpagina {page} aan ten minste één vraag.")
            cleaned.append({
                "page_number": page, "action": action,
                "question_numbers": sorted(question_numbers),
                "reviewed": bool(item.get("reviewed")),
            })

    if seen_pages != expected_pages:
        raise ValueError("Controleer iedere pagina van de aanvulling.")
    reviewed = sum(item["reviewed"] for item in cleaned)
    return {
        "items": cleaned, "reviewed_count": reviewed,
        "reviewed_all_pages": reviewed == len(cleaned),
        "merge_policy": "reviewed_decisions_only",
    }
