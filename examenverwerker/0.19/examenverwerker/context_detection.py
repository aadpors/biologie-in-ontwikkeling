"""Voorstellen voor contextfragmenten die bij meerdere examenvragen horen.

Contexten staan doorgaans vóór de eerste vraag van een nieuw onderwerp. Deze
module zoekt daarom per pagina naar inhoud boven de eerste hoofdvraag. Dat is
slechts een voorstel: de docent controleert de afbeelding en past het bereik
van de contextgroep aan. Een context wordt nooit stilzwijgend aan vragen
gekoppeld zonder expliciete review.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any
import statistics
import re

import fitz

from .question_fragments import _trim_whitespace

def _page_starts_new_context(page: fitz.Page, clip: fitz.Rect, extracted: str) -> bool:
    """Bepaal of de eerste regel van een contextfragment een nieuwe contextkop is.

    Een kop valt niet altijd op door een groter lettertype. In verschillende
    CE-PDF's staat de kop vetgedrukt in exact dezelfde puntgrootte als de
    lopende tekst. Daarom beoordelen we naast de grootte ook de typografie van
    de eerste regel ten opzichte van de overige tekst in het fragment.
    """
    lines = [line.strip() for line in extracted.splitlines() if line.strip()]
    if not lines or len(lines[0]) > 100:
        return False

    text_lines: list[dict[str, Any]] = []
    data = page.get_text("dict", clip=clip)
    for block in data.get("blocks", []):
        for line in block.get("lines", []):
            spans = [
                span for span in line.get("spans", [])
                if str(span.get("text", "")).strip()
            ]
            line_text = "".join(str(span.get("text", "")) for span in spans).strip()
            if not line_text:
                continue
            sizes = [
                float(span.get("size", 0))
                for span in spans
                if float(span.get("size", 0)) > 0
            ]
            if not sizes:
                continue
            total_chars = sum(len(str(span.get("text", ""))) for span in spans)
            bold_chars = 0
            for span in spans:
                span_text = str(span.get("text", ""))
                font_name = str(span.get("font", "")).casefold()
                try:
                    flags = int(span.get("flags", 0))
                except (TypeError, ValueError):
                    flags = 0
                if flags & 16 or "bold" in font_name or "demi" in font_name:
                    bold_chars += len(span_text)
            bbox = line.get("bbox") or [0, 0, 0, 0]
            text_lines.append({
                "text": line_text,
                "top": float(bbox[1]),
                "left": float(bbox[0]),
                "sizes": sizes,
                "bold_chars": bold_chars,
                "total_chars": total_chars,
            })

    text_lines.sort(key=lambda item: (item["top"], item["left"]))
    if not text_lines:
        return False

    first = text_lines[0]
    body_lines = text_lines[1:]
    body_sizes = [
        size
        for line in body_lines
        for size in line["sizes"]
    ]
    first_size = statistics.median(first["sizes"])
    if body_sizes:
        body_size = statistics.median(body_sizes)
        size_signal = first_size >= body_size * 1.25
    else:
        size_signal = False

    first_bold_ratio = (
        first["bold_chars"] / first["total_chars"]
        if first["total_chars"] else 0.0
    )
    body_total_chars = sum(line["total_chars"] for line in body_lines)
    body_bold_chars = sum(line["bold_chars"] for line in body_lines)
    body_bold_ratio = (
        body_bold_chars / body_total_chars
        if body_total_chars else 0.0
    )
    # Een losse, volledig vetgedrukte eerste regel is ook een kop wanneer
    # de puntgrootte gelijk is aan die van de gewone tekst. De eis dat de
    # overige contexttekst overwegend niet vet is voorkomt dat een fragment
    # met uitsluitend vetgedrukte antwoordlabels als nieuwe context geldt.
    bold_signal = first_bold_ratio >= 0.8 and body_bold_ratio < 0.5
    return size_signal or bold_signal



def _trim_context_leading_noise(page: fitz.Page, clip: fitz.Rect, extracted: str) -> tuple[fitz.Rect, str]:
    """Verwijder alleen een aantoonbaar los bovenste restblok uit een contextvoorstel.

    Op vervolgpagina's kan boven de echte context nog een klein restant van
    de vorige vraag staan (bijvoorbeeld één antwoordoptie en een paginavoet).
    De gewone buitenmarge-trim kan zo'n intern leeg gebied niet verwijderen.
    Deze helper zoekt daarom tekstblokken met een grote verticale tussenruimte.

    De ingreep is bewust streng: alleen wanneer het bovenste tekstdeel weinig
    woorden bevat, het onderste deel voldoende tekst bevat en de lege ruimte
    uitzonderlijk groot is, verschuift de clip naar het onderste deel. Bij
    twijfel blijft de originele uitsnede volledig behouden. Dit is geen
    inhoudelijke OCR-segmentatie; afbeeldingen/figuren blijven beschermd
    doordat we alleen op expliciete tekstblokposities beslissen.
    """
    blocks = []
    for block in page.get_text("dict", clip=clip).get("blocks", []):
        if block.get("type") != 0:
            continue
        text = " ".join(span.get("text", "") for line in block.get("lines", [])
                        for span in line.get("spans", [])).strip()
        bbox = block.get("bbox")
        if text and bbox and len(bbox) == 4:
            blocks.append((float(bbox[1]), float(bbox[3]), text))
    blocks.sort(key=lambda item: item[0])
    if len(blocks) < 2:
        return clip, extracted

    # Alleen een duidelijk verticale scheiding tussen tekstblokken kan een
    # kandidaat zijn; gewone regelafstand of een alinea-afstand is te klein.
    gaps = [(blocks[i + 1][0] - blocks[i][1], i) for i in range(len(blocks) - 1)]
    gap, split_index = max(gaps, default=(0.0, -1))
    if gap < max(90.0, clip.height * 0.18):
        return clip, extracted

    upper_text = " ".join(item[2] for item in blocks[:split_index + 1])
    lower_text = " ".join(item[2] for item in blocks[split_index + 1:])
    lower_words = len(lower_text.split())
    if lower_words < 8:
        return clip, extracted

    # Het oude maximum van 12 woorden voor alle tekst boven de grote gap
    # bleek te streng: een losse antwoordregel plus examencode, paginanummer
    # en "lees verder" kunnen samen meer woorden vormen. Herken de footer
    # expliciet, maar laat de totale woordtelling van het bovenblok los.
    footer_pattern = re.compile(
        r"(?:lees\s+verder|\b\\d+\s*/\s*\\d+\b|"
        r"\b(?:vw|vwo|havo)[-\w]*\b)", re.IGNORECASE
    )
    footer_signals = any(
        footer_pattern.search(block[2]) for block in blocks[:split_index + 1]
    )
    if not footer_signals:
        return clip, extracted

    # Bij een grote gap ná een footer start het contextfragment onder die
    # footer. Dit blijft een voorstel dat later visueel wordt gecontroleerd.
    new_top = max(clip.y0, blocks[split_index + 1][0] - 8.0)
    if new_top >= clip.y1 - 1:
        return clip, extracted
    adjusted = fitz.Rect(clip.x0, new_top, clip.x1, clip.y1)
    adjusted_text = page.get_text("text", clip=adjusted).strip()
    if len(adjusted_text.split()) < 8:
        return clip, extracted
    return adjusted, adjusted_text


def generate_context_candidates(
    pdf_path: str | Path,
    accepted_starts: list[dict[str, Any]],
    output_dir: str | Path,
    *,
    render_scale: float = 1.5,
    top_margin: float = 38.0,
    question_margin: float = 12.0,
) -> dict[str, Any]:
    """Maak contextvoorstellen boven de eerste vraagstart op iedere pagina.

    De werkwijze is bewust conservatief: alleen pagina's met voldoende
    selecteerbare tekst boven een goedgekeurde vraagstart leveren een voorstel
    op. Afbeeldingen blijven behouden doordat de uitsnede uit de originele
    PDF-pagina wordt gerenderd, niet uit de tekstlaag wordt opgebouwd.
    """
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    for old in destination.glob("context-*.png"):
        old.unlink()

    starts_by_page: dict[int, list[dict[str, Any]]] = {}
    for start in accepted_starts:
        starts_by_page.setdefault(int(start["page_index"]), []).append(start)
    candidates = []
    previous_context_page: int | None = None
    with fitz.open(pdf_path) as pdf:
        for page_index, starts in sorted(starts_by_page.items()):
            page = pdf[page_index]
            first_start = min(starts, key=lambda item: (item["pdf_bbox"][1], item["pdf_bbox"][0]))
            # Een contextvoorstel begint onder de vaste documentkop en eindigt
            # net boven het vraagnummer. Daardoor wordt het nummer niet dubbel
            # opgenomen in zowel context als vraagfragment.
            y0 = min(top_margin, page.rect.height - 1)
            y1 = max(y0 + 1, min(page.rect.height, float(first_start["pdf_bbox"][1]) - question_margin))
            clip = fitz.Rect(0, y0, page.rect.width, y1)
            extracted = page.get_text("text", clip=clip).strip()
            # Op vervolgpagina's kan een los restje van een vorige vraag boven
            # de echte context staan. Verwijder dat uitsluitend bij een zeer
            # grote aantoonbare tekstblokafstand en een klein bovenblok.
            clip, extracted = _trim_context_leading_noise(page, clip, extracted)
            words = [word for word in extracted.split() if word.strip()]
            # Een paar losse kopregels of een paginanummer zijn geen context.
            # Een context kan uit een korte introductie bestaan. Acht woorden
            # is daarom voldoende voor een voorstel, maar niet voor automatische
            # goedkeuring. De docent controleert de uitsnede altijd visueel.
            if len(words) < 8:
                continue

            # Als een context op de vorige pagina al is voorgesteld en deze
            # pagina direct aansluit, voorkom dan een tweede contextgroep voor
            # gewone doorlopende tekst. Een duidelijke typografische kop mag
            # wél een nieuwe context starten. Zo blijft de eerdere groep
            # gekoppeld aan vragen die op deze vervolgpagina staan.
            if (previous_context_page is not None
                    and page_index == previous_context_page + 1
                    and not _page_starts_new_context(page, clip, extracted)):
                continue

            pixmap = page.get_pixmap(matrix=fitz.Matrix(render_scale, render_scale),
                                     clip=clip, alpha=False, annots=True)
            filename = f"context-page-{page_index + 1:03d}.png"
            target = destination / filename
            pixmap.save(target)
            _trim_whitespace(target, padding=22)
            first_line = next((line.strip() for line in extracted.splitlines() if line.strip()), "Context")
            candidates.append({
                "id": f"context-p{page_index + 1}",
                "page_index": page_index,
                "page_number": page_index + 1,
                "suggested_from_question": int(first_start["question_number"]),
                "from_question": int(first_start["question_number"]),
                "to_question": None,
                "label": first_line[:120],
                "extracted_text": extracted,
                "filename": filename,
                "url": f"/api/context-images/{target.parent.parent.parent.name}/{filename}",
                "pdf_clip": [round(clip.x0, 2), round(clip.y0, 2), round(clip.x1, 2), round(clip.y1, 2)],
                "reviewed": False,
            })
            previous_context_page = page_index

    # Een context loopt als voorstel door tot de vraag vóór het volgende
    # contextbegin. Dit is een startpunt voor menselijke correctie, geen
    # definitieve semantische koppeling.
    candidates.sort(key=lambda item: item["from_question"])
    for index, item in enumerate(candidates):
        if index + 1 < len(candidates):
            item["to_question"] = candidates[index + 1]["from_question"] - 1
        else:
            item["to_question"] = max((int(start["question_number"]) for start in accepted_starts), default=item["from_question"])
        item["to_question"] = max(item["from_question"], item["to_question"])
    return {"context_count": len(candidates), "contexts": candidates,
            "question_count": len({int(item["question_number"]) for item in accepted_starts})}



def assign_context_group_question_numbers(
    selections: list[dict[str, Any]],
    new_context_group_ids: set[str] | None = None,
    target_context_ids: set[str] | None = None,
) -> list[dict[str, Any]]:
    """Koppel elk contextfragment aan de vragen die er direct op volgen.

    Contextfragmenten binnen dezelfde contextgroep delen een groeps-ID en
    groepsbereik, maar krijgen ieder hun eigen vraagbereik. Zo blijft de
    volledige contextgroep beschikbaar voor de publicatie, terwijl een
    afzonderlijk fragment niet ten onrechte aan alle groepsvragen wordt
    gekoppeld. Fragmentgrenzen blijven ongewijzigd.
    """
    new_context_group_ids = new_context_group_ids or set()
    result = [dict(item) for item in selections]
    contexts = sorted(
        (item for item in result if item.get("type") == "context"),
        key=lambda item: (float(item.get("top", 0)), float(item.get("bottom", 0))),
    )
    questions = sorted(
        (item for item in result if item.get("type") == "vraag"),
        key=lambda item: (float(item.get("top", 0)), float(item.get("bottom", 0))),
    )
    if not contexts or not questions:
        return result

    group_starts = [
        index for index, item in enumerate(contexts)
        if index == 0 or str(item.get("id") or "") in new_context_group_ids
    ]
    for group_index, start_index in enumerate(group_starts):
        end_index = (
            group_starts[group_index + 1]
            if group_index + 1 < len(group_starts)
            else len(contexts)
        )
        anchor = contexts[start_index]
        next_title_top = (
            float(contexts[end_index].get("top", float("inf")))
            if end_index < len(contexts)
            else float("inf")
        )
        group_numbers = sorted({
            int(number)
            for question in questions
            if float(question.get("top", 0)) >= float(anchor.get("bottom", 0))
            and float(question.get("top", 0)) < next_title_top
            for number in question.get("question_numbers", [])
            if isinstance(number, int) and not isinstance(number, bool)
        })
        group_id = str(anchor.get("id") or f"context-group-{group_index + 1}")
        for context_index in range(start_index, end_index):
            context = contexts[context_index]
            next_fragment_top = (
                float(contexts[context_index + 1].get("top", float("inf")))
                if context_index + 1 < end_index
                else next_title_top
            )
            fragment_numbers = sorted({
                int(number)
                for question in questions
                if float(question.get("top", 0)) >= float(context.get("bottom", 0))
                and float(question.get("top", 0)) < next_fragment_top
                for number in question.get("question_numbers", [])
                if isinstance(number, int) and not isinstance(number, bool)
            })
            context["context_group_id"] = group_id
            context["context_group_question_numbers"] = group_numbers.copy()
            if (
                target_context_ids is None
                or str(context.get("id") or "") in target_context_ids
            ):
                if fragment_numbers:
                    context["question_numbers"] = fragment_numbers
                # Geen geometrisch bereik gevonden: laat de expliciet opgeslagen
                # koppeling intact, maar koppel niet automatisch alle groepsvragen.
    return result


def preserve_context_group_metadata(selection: dict[str, Any]) -> dict[str, Any]:
    """Bewaar expliciete contextgroepmetadata naast het lokale fragmentbereik."""
    group_id = str(selection.get("context_group_id") or "").strip()
    group_numbers = selection.get("context_group_question_numbers")
    if not group_id or len(group_id) > 160:
        return {}
    if (
        not isinstance(group_numbers, list)
        or not group_numbers
        or any(
            not isinstance(number, int) or isinstance(number, bool) or not 1 <= number <= 60
            for number in group_numbers
        )
    ):
        return {}
    return {
        "context_group_id": group_id,
        "context_group_question_numbers": sorted(set(group_numbers)),
    }


def validate_context_review(payload: dict[str, Any], expected_ids: set[str], question_numbers: set[int]) -> dict[str, Any]:
    """Controleer unieke, sluitende contextbereiken en expliciete review."""
    contexts = payload.get("contexts")
    if not isinstance(contexts, list):
        raise ValueError("De contextcontrole ontbreekt.")
    cleaned = []
    seen = set()
    for item in contexts:
        if not isinstance(item, dict):
            raise ValueError("Een contextgroep heeft een ongeldig formaat.")
        context_id = item.get("id")
        start = item.get("from_question")
        end = item.get("to_question")
        if context_id not in expected_ids or context_id in seen:
            raise ValueError("Een contextgroep ontbreekt of is dubbel.")
        if not isinstance(start, int) or not isinstance(end, int) or start > end:
            raise ValueError(f"Ongeldig vraagbereik voor context {context_id}.")
        if not set(range(start, end + 1)).issubset(question_numbers):
            raise ValueError(f"Context {context_id} verwijst naar een niet-bestaand vraagnummer.")
        seen.add(context_id)
        # De API vult de titel na deze bereikcontrole in vanuit de
        # automatisch vastgestelde contextgroeptitel uit stap 3.
        title = str(item.get("title", "")).strip()
        cleaned.append({"id": context_id, "title": title,
                        "from_question": start, "to_question": end,
                        "reviewed": bool(item.get("reviewed"))})
    if seen != expected_ids:
        raise ValueError("Controleer alle voorgestelde contexten.")
    reviewed = sum(item["reviewed"] for item in cleaned)
    return {"contexts": cleaned, "reviewed_count": reviewed,
            "reviewed_all_contexts": reviewed == len(cleaned)}
