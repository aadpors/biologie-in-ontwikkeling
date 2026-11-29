"""Genereren van visuele vraagfragmenten uit goedgekeurde vraagstarts.

De fragmenten worden altijd opnieuw uit het oorspronkelijke PDF-bestand
rendered. Een eerder gegenereerde PNG is dus nooit de bron voor een volgende
bewerking. Iedere vraag kan uit meerdere deelafbeeldingen bestaan wanneer de
vraag over een paginaovergang loopt. De grenzen zijn voorstellen en moeten
visueel worden gecontroleerd voordat de workflow verder mag.
"""
from __future__ import annotations

from pathlib import Path
import re
from typing import Any

import fitz
from PIL import Image, ImageDraw


def cv_content_end_page(pdf: fitz.Document) -> int:
    """Bepaal de laatste inhoudspagina vóór de echte CV-slotsectie.

    Een inhoudsopgave kan de regel '5 Aanleveren scores' letterlijk noemen.
    De oude tekstzoekactie behandelde zo'n vermelding als het begin van de
    administratieve slotpagina en verwijderde daardoor alle vraagstarts uit
    het beoordelingsmodel. We accepteren de grens daarom alleen wanneer de
    volledige regel als zelfstandige kop in het bovenste deel van de pagina
    staat. De originele PDF blijft uiteraard ongewijzigd.
    """
    for page_index, page in enumerate(pdf):
        page_dict = page.get_text("dict")
        for block in page_dict.get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                # Maak de regel op dezelfde manier als de overige CV-koppen:
                # spans worden samengevoegd, waarna alleen de volledige kop
                # mag matchen. Een verwijzing met extra tekst telt niet mee.
                line_text = " ".join(
                    span.get("text", "") for span in line.get("spans", [])
                ).strip()
                bbox = line.get("bbox", [])
                if len(bbox) != 4:
                    continue
                heading_top = float(bbox[1])
                if (
                    heading_top <= page.rect.height * 0.20
                    and re.fullmatch(
                        r"5\s+aanleveren scores",
                        line_text,
                        re.IGNORECASE,
                    )
                ):
                    # De slotsectie begint op deze pagina; de laatste
                    # inhoudspagina is dus de voorgaande pagina.
                    return max(0, page_index - 1)
    # Sommige correctievoorschriften hebben geen afzonderlijke slotsectie.
    # In dat geval blijft het volledige document beschikbaar.
    return max(0, len(pdf) - 1)



def cv_model_start(pdf: fitz.Document) -> tuple[int, float]:
    """Vind de echte start van hoofdstuk 4, het beoordelingsmodel.

    De eerdere pagina's van een correctievoorschrift bevatten onder meer
    toelichting, correctieregels en soms een inhoudsopgave. Die horen niet in
    de fragmentwerkruimte van stap 8. Herken daarom de zelfstandige kop
    '4 Beoordelingsmodel' als volledige tekstregel in het bovenste kwart van
    de pagina. De functie retourneert de nulgebaseerde pagina-index en de
    verticale PDF-coördinaat van de kop.
    """
    candidates: list[tuple[float, int, float]] = []
    for page_index, page in enumerate(pdf):
        for block in page.get_text("dict").get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                text = " ".join(
                    span.get("text", "") for span in line.get("spans", [])
                ).strip()
                bbox = line.get("bbox", [])
                if len(bbox) != 4:
                    continue
                top = float(bbox[1])
                if (top <= page.rect.height * 0.25
                        and re.fullmatch(r"4\s+beoordelingsmodel", text, re.IGNORECASE)):
                    # Een inhoudsopgave kan dezelfde regel bevatten. De echte
                    # hoofdstukkop heeft doorgaans een grotere lettergrootte;
                    # bewaar daarom de maximale span-grootte als extra signaal.
                    font_size = max(
                        (float(span.get("size", 0)) for span in line.get("spans", [])),
                        default=0.0,
                    )
                    candidates.append((font_size, page_index, top))
    if candidates:
        # Kies de meest opvallende zelfstandige kop, niet de kleinere
        # verwijzing in de inhoudsopgave.
        _, page_index, top = max(candidates, key=lambda item: (item[0], item[1]))
        return page_index, top
    # Niet ieder correctievoorschrift gebruikt exact deze hoofdstuknummering.
    # Als de kop ontbreekt, laat de volledige PDF beschikbaar in plaats van
    # mogelijk inhoudelijke beoordelingsregels stilzwijgend weg te laten.
    return 0, 0.0



# Veel biologische antwoordopties bevatten formules met verhoogde of verlaagde
# tekens (bijvoorbeeld CO₂, H₂O, ¹⁴C of x²). De gewone PDF-tekstextractie
# verliest die typografische positie. Zet de meest voorkomende tekens daarom
# om naar hun Unicode-subscript-/superscriptvorm voordat de tekst aan de
# antwoordoptieherkenning wordt aangeboden. Unicode blijft ook in een gewoon
# invoerveld bewerkbaar en vraagt geen HTML-opmaak in de gebruikersinterface.
_SUPERSCRIPT_TRANSLATION = str.maketrans({
    "0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴",
    "5": "⁵", "6": "⁶", "7": "⁷", "8": "⁸", "9": "⁹",
    "+": "⁺", "-": "⁻", "−": "⁻", "=": "⁼",
    "(": "⁽", ")": "⁾", "n": "ⁿ", "i": "ⁱ",
})
_SUBSCRIPT_TRANSLATION = str.maketrans({
    "0": "₀", "1": "₁", "2": "₂", "3": "₃", "4": "₄",
    "5": "₅", "6": "₆", "7": "₇", "8": "₈", "9": "₉",
    "+": "₊", "-": "₋", "−": "₋", "=": "₌",
    "(": "₍", ")": "₎", "a": "ₐ", "e": "ₑ", "h": "ₕ",
    "i": "ᵢ", "j": "ⱼ", "k": "ₖ", "l": "ₗ", "m": "ₘ",
    "n": "ₙ", "o": "ₒ", "p": "ₚ", "r": "ᵣ", "s": "ₛ",
    "t": "ₜ", "u": "ᵤ", "v": "ᵥ", "x": "ₓ",
})


def _scripted_pdf_text(page: fitz.Page, clip: fitz.Rect) -> str:
    """Haal PDF-tekst op met behoud van herkenbare sub-/superscriptnotatie.

    De PDF-tekstlaag levert de tekstspans en hun typografische kenmerken.
    Superscript wordt primair herkend via de expliciete PyMuPDF-fontflag.
    Subscript (en superscript dat geen flag heeft) wordt aanvullend herkend
    aan een kleinere lettergrootte en de verticale positie ten opzichte van
    de gewone tekst op dezelfde regel. Alleen tekens met een bestaande
    Unicode-scriptvorm worden omgezet; alle overige tekens blijven intact.
    """
    text_dict = page.get_text("dict", clip=clip)
    output_lines: list[str] = []

    for block in text_dict.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            spans = [
                span for span in line.get("spans", [])
                if str(span.get("text", ""))
            ]
            if not spans:
                continue

            # Bepaal de normale lettergrootte en basislijn van deze regel.
            # Door alleen niet-kleine spans te gebruiken, beïnvloedt een
            # reeds verhoogd/verlaagd teken de referentie niet.
            sizes = sorted(float(span.get("size", 0) or 0) for span in spans)
            normal_size = sizes[len(sizes) // 2] if sizes else 0.0
            normal_spans = [
                span for span in spans
                if float(span.get("size", 0) or 0) >= normal_size * 0.85
            ]
            baselines = sorted(
                float(span.get("origin", [0, span.get("bbox", [0, 0, 0, 0])[3]])[1])
                for span in normal_spans
            )
            normal_baseline = (
                baselines[len(baselines) // 2] if baselines else None
            )

            parts: list[str] = []
            previous_right: float | None = None
            for span in spans:
                value = str(span.get("text", ""))
                bbox = span.get("bbox", [0, 0, 0, 0])
                left = float(bbox[0]) if len(bbox) == 4 else None
                right = float(bbox[2]) if len(bbox) == 4 else None
                size = float(span.get("size", normal_size) or normal_size)
                origin = span.get("origin", [0, bbox[3] if len(bbox) == 4 else 0])
                baseline = float(origin[1]) if len(origin) > 1 else None
                flags = int(span.get("flags", 0) or 0)

                # Een echte horizontale afstand tussen twee tekstspans is
                # een woordspatie. Een sub-/superscriptspan sluit meestal
                # direct aan op de voorafgaande formule en krijgt dus geen
                # kunstmatige spatie.
                if (parts and previous_right is not None and left is not None
                        and left - previous_right > max(1.0, size * 0.28)
                        and not parts[-1].endswith((" ", "\t"))):
                    parts.append(" ")

                is_small = normal_size > 0 and size < normal_size * 0.82
                vertical_delta = (
                    baseline - normal_baseline
                    if baseline is not None and normal_baseline is not None
                    else 0.0
                )
                is_superscript = bool(flags & 1) or (
                    is_small and vertical_delta < -max(0.5, normal_size * 0.04)
                )
                is_subscript = (
                    not is_superscript and is_small
                    and vertical_delta > max(0.5, normal_size * 0.04)
                )
                if is_superscript:
                    value = value.translate(_SUPERSCRIPT_TRANSLATION)
                elif is_subscript:
                    value = value.translate(_SUBSCRIPT_TRANSLATION)

                parts.append(value)
                if right is not None:
                    previous_right = right

            output_lines.append("".join(parts).rstrip())

    # Als de PDF geen tekstblokken met spans oplevert, behoud dan de
    # standaardextractie als terugval in plaats van de vraagtekst te verliezen.
    return "\n".join(output_lines).strip() or page.get_text("text", clip=clip).strip()

def _trim_whitespace(image_path: Path, *, padding: int = 18) -> tuple[int, int]:
    """Snijd verticale witte marges van één CV-paginauitsnede af.

    De bestaande PDF-clip bepaalt eerst welk deel van de vraag bij deze pagina
    hoort. Deze aanvullende pixelcontrole verwijdert vervolgens uitsluitend
    de witte stroken boven en onder de zichtbare inhoud van die uitsnede.
    De volledige paginabreedte blijft behouden, zodat kolommen, figuren en
    bijschriften niet kunnen verdwijnen.

    De functie retourneert hoeveel pixels boven en onder zijn verwijderd.
    Stap 8 gebruikt die offsets om ook de opgeslagen PDF-coördinaten en de
    sleepgrenzen van het samengestelde CV-fragment correct te houden.
    """
    with Image.open(image_path) as source:
        image = source.convert("RGB")
        # Een pixel telt als inhoud zodra de grijswaarde duidelijk afwijkt
        # van wit. De grens 252 behoudt ook lichte tekst, dunne lijnen en
        # anti-aliasing, maar negeert de witte achtergrond.
        grayscale = image.convert("L")
        mask = Image.eval(grayscale, lambda value: 255 if value < 252 else 0)
        bbox = mask.getbbox()
        mask.close()
        grayscale.close()

        # Een volledig witte uitsnede heeft geen betrouwbare inhoudsgrens.
        # Laat die daarom ongewijzigd en rapporteer geen crop-offsets.
        if bbox is None:
            image.close()
            return 0, 0

        _, top, _, bottom = bbox
        top = max(0, top - padding)
        bottom = min(image.height, bottom + padding)
        removed_bottom = image.height - bottom

        # Alleen de verticale witmarges verdwijnen. De linker- en rechterrand
        # blijven exact gelijk aan de oorspronkelijke PDF-paginabreedte.
        if top or removed_bottom:
            image.crop((0, top, image.width, bottom)).save(
                image_path, format="PNG", optimize=True
            )
        image.close()
        return top, removed_bottom




def _trim_vertical_whitespace(
    image: Image.Image,
    *,
    padding: int = 24,
    threshold: int = 250,
) -> tuple[Image.Image, int, int]:
    """Snijd uitsluitend grote witte boven- en ondermarges van een pagina af.

    De horizontale paginabreedte blijft volledig intact. We zoeken in de
    gerenderde afbeelding naar de eerste en laatste rij met zichtbare pixels.
    De drempel ligt bewust dicht bij wit, zodat ook lichtgrijze letters,
    dunne lijnen en anti-aliasing als inhoud tellen. Vervolgens bewaren we
    rondom de gevonden inhoud een ruime pixelmarge.

    Dit is nadrukkelijk géén inhoudelijke segmentatie: er wordt geen enkele
    strook midden in de pagina verwijderd. Een grote witruimte tussen twee
    tekstblokken blijft dus bestaan. Alleen de lege ruimte vóór de eerste
    zichtbare pixel en ná de laatste zichtbare pixel wordt weggehaald.
    De geretourneerde offsets maken de nieuwe uitsnede herleidbaar naar de
    oorspronkelijke rendercoördinaten.
    """
    if image.width <= 0 or image.height <= 0:
        return image, 0, 0

    # Maak een tijdelijk zwart-witmasker. Een pixel die donkerder is dan
    # threshold telt als zichtbaar; vrijwel witte achtergrondpixels niet.
    # getbbox() levert vervolgens de kleinste rechthoek die alle zichtbare
    # pixels omvat. Omdat we alleen de y-coördinaten gebruiken, blijven
    # linker- en rechterkolommen en de volledige paginabreedte behouden.
    grayscale = image.convert("L")
    mask = Image.eval(
        grayscale,
        lambda value: 255 if value < threshold else 0,
    )
    bbox = mask.getbbox()
    mask.close()
    grayscale.close()

    # Een volledig witte pagina heeft geen betrouwbare inhoudsgrens.
    # Laat die daarom ongewijzigd staan in plaats van een lege afbeelding
    # te produceren.
    if bbox is None:
        return image, 0, 0

    _, first_content_row, _, last_content_row = bbox
    top = max(0, first_content_row - padding)
    bottom = min(image.height, last_content_row + padding)

    # Croppen heeft alleen zin wanneer er daadwerkelijk witruimte verdwijnt.
    # Bij inhoud tot aan beide paginaranden blijft de afbeelding identiek.
    if top == 0 and bottom == image.height:
        return image, 0, 0

    trimmed = image.crop((0, top, image.width, bottom))
    image.close()
    return trimmed, top, image.height - bottom


def _repeated_marginal_boxes(pdf: fitz.Document) -> list[list[list[float]]]:
    """Vind herhaalde marge-elementen zonder losse vraagnummers te wissen.

    Een los getal in de boven- of ondermarge is niet automatisch een
    paginanummer: examen-PDF's kunnen daar ook een vraagnummer plaatsen.
    Daarom verwijderen we numerieke spans alleen als ze op vrijwel exact
    dezelfde relatieve positie én in een doorlopende paginanummerreeks staan.
    Een afwijkend vraagnummer op die positie blijft behouden. Niet-numerieke
    korte kop- en voetteksten worden alleen verwijderd als dezelfde tekst op
    ten minste twee pagina's voorkomt.
    """
    # Een tekstspan is pas een herhaalde kop-/voettekst als hij op meerdere
    # pagina's op vrijwel dezelfde horizontale én verticale positie staat.
    # Alleen herhaling van de woorden is onvoldoende: inhoudelijke termen
    # (zoals een soortnaam of onderwerp) kunnen op meerdere pagina's in de
    # bovenste marge voorkomen zonder dat ze een paginakop vormen.
    text_occurrences: dict[tuple[str, tuple[float, float]], set[int]] = {}
    # Bewaar bij losse getallen óók de waarde en de bronpaginapositie.
    # Alleen dezelfde plaats op meerdere pagina's is onvoldoende bewijs:
    # een vraagnummer kan toevallig op de plaats van een paginanummer staan.
    numeric_positions: dict[
        tuple[float, float], list[tuple[int, int, list[float]]]
    ] = {}
    spans_by_page: list[
        list[tuple[str, list[float], tuple[float, float] | None]]
    ] = [[] for _ in pdf]
    page_number_pattern = re.compile(r"^\d{1,3}$")

    for page_index, page in enumerate(pdf):
        page_width = float(page.rect.width) or 1.0
        page_height = float(page.rect.height) or 1.0
        for block in page.get_text("dict").get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                line_spans = [
                    span for span in line.get("spans", [])
                    if str(span.get("text", "")).strip()
                ]
                for span in line_spans:
                    text = " ".join(str(span.get("text", "")).split())
                    bbox = span.get("bbox", [])
                    if not text or len(bbox) != 4:
                        continue
                    coordinates = [float(value) for value in bbox]
                    in_margin = (
                        coordinates[1] <= page_height * 0.06
                        or coordinates[3] >= page_height * 0.88
                    )
                    if not in_margin:
                        continue

                    if page_number_pattern.fullmatch(text):
                        # De relatieve positie vangt kleine verschillen in
                        # fontmetrics en paginagrootte op. De waarde blijft
                        # apart bewaard om een echte paginatellerrij te kunnen
                        # onderscheiden van een vraagnummer op diezelfde plek.
                        center_x = ((coordinates[0] + coordinates[2]) / 2) / page_width
                        center_y = ((coordinates[1] + coordinates[3]) / 2) / page_height
                        position = (round(center_x, 1), round(center_y, 2))
                        spans_by_page[page_index].append((text, coordinates, position))
                        numeric_positions.setdefault(position, []).append(
                            (page_index, int(text), coordinates)
                        )
                        continue

                    key = text.casefold()
                    # Een gemengde span zoals 'Vraag 30 2 / 19' bevat
                    # inhoudelijke tekst en mag nooit als geheel verdwijnen.
                    if (
                        len(key) <= 48
                        and not re.search(r"\b(?:vraag|opgave|antwoord)\s*\d+", key)
                    ):
                        center_x = ((coordinates[0] + coordinates[2]) / 2) / page_width
                        center_y = ((coordinates[1] + coordinates[3]) / 2) / page_height
                        # Kleine relatieve afronding laat font-/renderafwijkingen
                        # toe, maar houdt dezelfde term op verschillende plekken
                        # uit elkaar.
                        position = (round(center_x, 2), round(center_y, 2))
                        spans_by_page[page_index].append((key, coordinates, position))
                        text_occurrences.setdefault((key, position), set()).add(page_index)

    repeated_text = {
        signature for signature, pages in text_occurrences.items() if len(pages) >= 2
    }

    # Een echt paginanummer loopt mee met de bronpaginavolgorde: het verschil
    # tussen het afgedrukte nummer en de nulgebaseerde PDF-pagina-index blijft
    # gelijk (bijvoorbeeld PDF-pagina 1 -> nummer 1, pagina 2 -> nummer 2).
    # We markeren alleen de concrete getallen die zo'n reeks ondersteunen.
    # Een afwijkend getal op dezelfde plek, zoals een vraagnummer 28, blijft
    # daardoor staan en bepaalt ook de ondergrens van de paginacrop.
    repeated_numeric_entries: set[tuple[int, tuple[float, float], int]] = set()
    for position, occurrences in numeric_positions.items():
        offsets: dict[int, set[int]] = {}
        for page_index, number, _coordinates in occurrences:
            offsets.setdefault(number - page_index, set()).add(page_index)
        valid_offsets = {
            offset for offset, pages in offsets.items() if len(pages) >= 2
        }
        for page_index, number, _coordinates in occurrences:
            if number - page_index in valid_offsets:
                repeated_numeric_entries.add((page_index, position, number))

    result: list[list[list[float]]] = []
    for page_index, page_spans in enumerate(spans_by_page):
        page_boxes = []
        for key, coordinates, position in page_spans:
            # Converteer alleen spans die daadwerkelijk een los getal zijn.
            # Een inline conditional in de samengestelde expressie kan anders
            # int(key) alsnog uitvoeren voor tekst zoals "E. coli".
            is_repeated_page_number = False
            if position is not None and page_number_pattern.fullmatch(key):
                is_repeated_page_number = (
                    (page_index, position, int(key)) in repeated_numeric_entries
                )
            if is_repeated_page_number or (
                position is not None and (key, position) in repeated_text
            ):
                page_boxes.append(coordinates)
        result.append(page_boxes)
    return result


def _repeated_footer_top(
    page: fitz.Page,
    repeated_boxes: list[list[float]],
    *,
    margin_fraction: float = 0.75,
    safety_padding: float = 8.0,
) -> float | None:
    """Bepaal een veilige ondergrens vóór aantoonbaar herhaalde footers.

    Alleen tekstvakken die op meerdere bronpagina's op vrijwel dezelfde
    relatieve positie zijn aangetroffen, komen in repeated_boxes terecht.
    Deze functie beperkt die selectie verder tot de onderste 25 procent van
    de pagina. De bovenkant van het hoogste herkende footerelement vormt de
    cropgrens. Een kleine veiligheidsmarge houdt de ruimte direct boven de
    footer intact.

    Belangrijk: er wordt niet gezocht naar 'witruimte' of naar een willekeurige
    horizontale lijn. Daardoor kan een inhoudelijke tekstregel onderaan een
    pagina niet zelfstandig als footer worden aangemerkt.
    """
    footer_boxes = [
        box for box in repeated_boxes
        if len(box) == 4 and float(box[1]) >= page.rect.height * margin_fraction
    ]
    if not footer_boxes:
        return None

    # De bovenste positie van alle herkende footerelementen is bepalend.
    # Door de veiligheidsmarge blijft ook een eventuele dunne scheidingslijn
    # boven de footer behouden.
    footer_top = min(float(box[1]) for box in footer_boxes)
    crop_bottom = max(0.0, footer_top - safety_padding)

    # Een crop die vrijwel de hele pagina zou verwijderen is nooit veilig.
    if crop_bottom < page.rect.height * 0.50:
        return None
    return crop_bottom


def _mask_marginal_boxes(image_path: Path, boxes: list[list[float]], clip: fitz.Rect,
                         scale_x: float, scale_y: float) -> None:
    """Bedek uitsluitend herhaalde kop-/voettekst buiten de vraaginhoud."""
    if not boxes:
        return
    with Image.open(image_path) as source:
        image = source.convert("RGB")
        draw = ImageDraw.Draw(image)
        for x0, y0, x1, y1 in boxes:
            # De box wordt naar de lokale renderuitsnede teruggerekend.
            # Regels buiten de vraagclip vallen vanzelf buiten de afbeelding.
            left = max(0, int((x0 - clip.x0) * scale_x) - 2)
            top = max(0, int((y0 - clip.y0) * scale_y) - 2)
            right = min(image.width, int((x1 - clip.x0) * scale_x) + 2)
            bottom = min(image.height, int((y1 - clip.y0) * scale_y) + 2)
            if left < right and top < bottom:
                draw.rectangle((left, top, right, bottom), fill="white")
        image.save(image_path, format="PNG", optimize=True)


def _cv_header_bands(page: fitz.Page, clip: fitz.Rect) -> list[tuple[float, float]]:
    """Herken de vaste tabelkop 'Vraag / Antwoord / Scores' op een CV-pagina.

    De drie kolomlabels moeten op dezelfde horizontale regel staan. Daarmee
    voorkomen we dat een inhoudelijke vermelding van bijvoorbeeld het woord
    'antwoord' zelfstandig wordt verwijderd. De gevonden regel wordt over de
    volledige paginabreedte weggehaald, inclusief de omliggende kaderlijnen.
    """
    labels: dict[str, list[fitz.Rect]] = {
        "vraag": [], "antwoord": [], "scores": [],
    }
    for block in page.get_text("dict").get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            for span in line.get("spans", []):
                # PDF's slaan de drie kolomkoppen soms als één tekstspan op
                # en soms als drie afzonderlijke spans. Splits daarom de
                # spaninhoud in woorden, maar behoud de bijbehorende bbox.
                words = re.findall(r"[a-z]+", str(span.get("text", "")).casefold())
                rect = fitz.Rect(span.get("bbox", (0, 0, 0, 0)))
                if rect.intersects(clip):
                    for word in set(words):
                        if word in labels:
                            labels[word].append(rect)

    # De labels horen bij één tabelkop als hun verticale middenposities dicht
    # bij elkaar liggen. Een tolerantie van 12 PDF-punten laat kleine
    # verschillen in letterhoogte toe, maar koppelt geen losse tekstregels.
    candidates: list[tuple[float, float]] = []
    for vraag in labels["vraag"]:
        for antwoord in labels["antwoord"]:
            for scores in labels["scores"]:
                centers = [
                    (vraag.y0 + vraag.y1) / 2,
                    (antwoord.y0 + antwoord.y1) / 2,
                    (scores.y0 + scores.y1) / 2,
                ]
                if max(centers) - min(centers) <= 12:
                    top = min(vraag.y0, antwoord.y0, scores.y0) - 9
                    bottom = max(vraag.y1, antwoord.y1, scores.y1) + 9

                    # Wanneer de kolomkop in een getekend beoordelingskader
                    # staat, verwijder dan het volledige kader en niet alleen
                    # de tekstregel. Kies het kleinste brede rechthoek dat alle
                    # drie labels omsluit; zo blijven omliggende beoordelings-
                    # tabellen en de inhoudelijke antwoordregels behouden.
                    label_left = min(vraag.x0, antwoord.x0, scores.x0)
                    label_right = max(vraag.x1, antwoord.x1, scores.x1)
                    enclosing_frames = []
                    for drawing in page.get_drawings():
                        rect = drawing.get("rect")
                        if not rect:
                            continue
                        if (rect.width >= page.rect.width * 0.50
                                and 18 <= rect.height <= 120
                                and rect.x0 <= label_left - 2
                                and rect.x1 >= label_right + 2
                                and rect.y0 <= top + 9
                                and rect.y1 >= bottom - 9
                                and rect.y0 >= clip.y0 - 2
                                and rect.y1 <= clip.y1 + 2):
                            enclosing_frames.append(rect)
                    if enclosing_frames:
                        frame = min(enclosing_frames, key=lambda item: item.height)
                        top, bottom = float(frame.y0), float(frame.y1)

                    top = max(clip.y0, top)
                    bottom = min(clip.y1, bottom)
                    if bottom > top:
                        candidates.append((top, bottom))

    # Meerdere detecties van dezelfde kopregel worden samengevoegd.
    merged: list[tuple[float, float]] = []
    for top, bottom in sorted(candidates):
        if merged and top <= merged[-1][1] + 2:
            merged[-1] = (merged[-1][0], max(merged[-1][1], bottom))
        else:
            merged.append((top, bottom))
    return merged


def _remove_cv_header_and_compress_whitespace(
    image_path: Path,
    page: fitz.Page,
    clip: fitz.Rect,
    *,
    scale_x: float,
    scale_y: float,
    minimum_gap: int = 18,
    blank_band: int = 36,
) -> tuple[int, int]:
    """Veilige compatibiliteitsfunctie: behoud de CV-render volledig intact.

    De eerdere versie maskeerde kaderkoppen, trimde marges en comprimeerde
    interne witstroken. Die pixelbewerkingen kunnen echte tekst (zoals
    vraagnummers, kleine letters of 'E. coli') beschadigen en vereisen een
    complexe terugvertaling naar PDF-coördinaten. Daarom is deze functie nu
    bewust een no-op: de originele PNG blijft volledig behouden en er wordt
    geen offset aan de PDF-clip toegevoegd.
    """
    # De argumenten en functienaam blijven behouden zodat bestaande callers
    # niet aangepast hoeven te worden. We openen of herschrijven de afbeelding
    # nadrukkelijk niet: de originele render is de bron van waarheid.
    return 0, 0

def _clean_cv_page_image(
    source_image: Image.Image,
    page: fitz.Page,
    clip: fitz.Rect,
    *,
    scale_y: float,
    minimum_gap: int = 18,
    blank_band: int = 36,
) -> tuple[Image.Image, list[dict[str, float]], int, int]:
    """Behoud de CV-pagina volledig; gebruik een identieke y-coördinatenkaart.

    Deze veilige variant doet geen tekstmaskering, marge-trimming of
    witruimtecompressie. Daardoor kunnen selecties niet verschuiven en kan
    een detectieheuristiek geen vraagnummers, letters, formules of termen
    (bijvoorbeeld 'E. coli') uit het werkbeeld verwijderen.

    De row_map is één-op-één: elke bronrij correspondeert met dezelfde
    outputrij. De mapping blijft aanwezig voor bestaande code die deze
    metadata verwacht, maar er vindt geen pixeltransformatie plaats.
    """
    image = source_image.convert("RGB")
    row_map = [{
        "source_top": 0.0,
        "source_bottom": float(image.height),
        "output_top": 0.0,
        "output_bottom": float(image.height),
    }]
    return image, row_map, 0, 0


