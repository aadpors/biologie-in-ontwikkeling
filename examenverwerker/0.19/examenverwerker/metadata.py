"""Voorstellen voor documentmetadata.

De bestandsnaam is leidend voor het documenttype. De eerste PDF-pagina wordt
alleen gebruikt voor aanvullende metadata; de applicatie vraagt één keer om
bevestiging en bewaart daarna de bevestigde waarden bij het examen.
"""
from __future__ import annotations

import re
from pathlib import Path

import fitz


# Ondersteunde codes voor het documenttype. De korte codes worden niet alleen
# als laatste suffix gezocht: officiële examenbestanden kunnen nog een
# distributie- of broncode achter de documentcode hebben staan.
TYPE_CODES = {
    "o": "opgaven",
    "u": "uitwerkbijlage",
    "c": "correctievoorschrift",
    "a": "aanvulling_correctievoorschrift",
}

# De officiële bestandsnamen gebruiken soms een afkorting voor het niveau.
LEVEL_CODES = {
    "vw": "vwo",
    "vwo": "vwo",
    "ha": "havo",
    "havo": "havo",
    "vmbo-tl": "vmbo-tl",
    "vmbo-gl": "vmbo-gl",
    "vmbo-kb": "vmbo-kb",
    "vmbo-bb": "vmbo-bb",
}


def extract_first_page_text(pdf_path: str | Path) -> str:
    """Lees uitsluitend de eerste pagina als tekstuele metadata-bron."""
    with fitz.open(pdf_path) as document:
        return document[0].get_text("text") if document.page_count else ""


def _year_from_filename_token(token: str) -> int | None:
    """Zet een jaarcode van twee of vier cijfers om naar een volledig jaar.

    Vier cijfers worden letterlijk overgenomen. Twee cijfers worden volgens
    de gangbare examenbestandsconventie geïnterpreteerd: 00–39 als 2000–2039
    en 40–99 als 1940–1999. Viercijferige vakcodes zoals 1018 vallen hierdoor
    nadrukkelijk niet per ongeluk als jaartal uit de parser.
    """
    if not token.isdigit():
        return None

    if len(token) == 4 and token.startswith("20"):
        return int(token)

    if len(token) == 2:
        short_year = int(token)
        return 2000 + short_year if short_year <= 39 else 1900 + short_year

    return None


def _filename_metadata(stem: str) -> dict:
    """Herken de vaste onderdelen van examenbestandsnamen.

    Voorbeeld:
        vw-1018-a-24-2-o-spr
        │  │    │  │  │ │ └─ extra bron-/distributiecode (niet relevant)
        │  │    │  │  │ └─── documenttype: opgaven
        │  │    │  │  └───── tijdvak 2
        │  │    │  └──────── jaar 2024
        │  │    └─────────── aanvullende bestandsaanduiding
        │  └──────────────── vak-/examencode
        └─────────────────── niveau: vwo

    We zoeken de documentcode direct ná de tijdvakcode. Daardoor wordt de
    losse letter 'a' vóór het jaartal niet ten onrechte gezien als een
    aanvulling op het correctievoorschrift. De samengestelde suffix '-c-a'
    (eventueel met versienummer, zoals '-c-a1_0') wordt wel als aanvulling
    herkend en krijgt voorrang op de algemene code 'c'.
    """
    tokens = [part for part in re.split(r"[-_\s]+", stem.lower()) if part]
    result = {"level": "", "year": None, "period": None, "document_type": ""}

    if not tokens:
        return result

    # Niveau staat bij deze conventie vooraan. Ook volledig uitgeschreven
    # niveauaanduidingen blijven toegestaan voor handmatig benoemde bestanden.
    result["level"] = next((LEVEL_CODES[token] for token in tokens if token in LEVEL_CODES), "")

    # Zoek eerst een plausibel jaartal als afzonderlijk token. Een vakcode
    # zoals 1018 is vier cijfers lang maar begint niet met 20 en wordt dus
    # bewust overgeslagen.
    year_index = None
    for index, token in enumerate(tokens):
        year = _year_from_filename_token(token)
        if year is not None:
            result["year"] = year
            year_index = index
            break

    # In deze bestandsconventie staat het tijdvak direct achter het jaartal.
    # De documentcode staat vervolgens direct achter het tijdvak.
    if year_index is not None and year_index + 1 < len(tokens):
        period_token = tokens[year_index + 1]
        if period_token in {"1", "2", "3"}:
            result["period"] = int(period_token)

            if year_index + 2 < len(tokens):
                document_index = year_index + 2
                document_code = tokens[document_index]

                # Een aanvulling op het correctievoorschrift gebruikt in
                # officiële examenbestanden de samengestelde code '-c-a'.
                # Soms staat achter die 'a' nog een versienummer, bijvoorbeeld
                # '-c-a1_0'. De tokenizer splitst underscores in losse tokens;
                # daarom controleren we hier alleen het eerste suffix-token.
                # Deze specifiekere code gaat vóór de algemene code 'c'.
                is_cv_supplement = (
                    document_code == "c"
                    and document_index + 1 < len(tokens)
                    and re.fullmatch(r"a(?:\d+)?", tokens[document_index + 1])
                    is not None
                )
                # CvTE-errata bij het opgavenbestand gebruiken onder meer
                # de officiële suffix "-o-E" (bijv. VW-1018-a-19-1-o-E).
                is_erratum = (
                    document_code == "o"
                    and document_index + 1 < len(tokens)
                    and tokens[document_index + 1] == "e"
                )
                result["document_type"] = (
                    "erratum" if is_erratum else
                    "aanvulling_correctievoorschrift" if is_cv_supplement else
                    TYPE_CODES.get(document_code, "")
                )

    # Alternatieve, eenvoudigere namen zoals biologie-vwo-2024-2-o.pdf
    # kunnen hun documentcode op een andere positie hebben. Gebruik alleen
    # een eenduidige losse code als de positiegebonden herkenning niets vond.
    if not result["document_type"]:
        matching_codes = [
            TYPE_CODES[token] for token in tokens if token in TYPE_CODES
        ]
        if len(matching_codes) == 1:
            result["document_type"] = matching_codes[0]

    return result


def suggest_metadata(pdf_path: str | Path) -> dict:
    """Leid voorzichtig metadata af; onbekende waarden blijven leeg.

    De bestandsnaamconventie wordt eerst als geheel geïnterpreteerd. De eerste
    pagina vult ontbrekende informatie aan, maar overschrijft geen duidelijke
    bestandsnaammetadata. Onzekere velden blijven leeg zodat de docent ze
    tijdens de eenmalige importbevestiging kan controleren.
    """
    path = Path(pdf_path)
    filename_data = _filename_metadata(path.stem)
    first_page = extract_first_page_text(path)
    first_page_lower = first_page[:5000].lower()

    # Vaknaam wordt uit de eerste pagina gehaald. Het numerieke vak-/examennummer
    # in de bestandsnaam is niet voldoende om zelfstandig een vak te gokken.
    subject = (
        "biologie"
        if re.search(r"\bbiologie\b|\bbio\b", first_page_lower)
        else ""
    )

    # Niveau, jaar en tijdvak uit de eerste pagina dienen als terugvaloptie.
    level_match = re.search(
        r"\b(vwo|havo|vmbo[- ]?(?:tl|gl|kb|bb))\b", first_page_lower
    )
    year_match = re.search(r"\b(20\d{2})\b", first_page[:2500])
    period_match = re.search(
        r"(?:tijdvak|tv)\s*([123])", first_page_lower
    )

    return {
        "subject": subject,
        "level": filename_data["level"] or (
            level_match.group(1).replace(" ", "-") if level_match else ""
        ),
        "year": filename_data["year"] or (
            int(year_match.group(1)) if year_match else None
        ),
        "period": filename_data["period"] or (
            int(period_match.group(1)) if period_match else None
        ),
        "document_type": filename_data["document_type"],
        "needs_confirmation": True,
    }
