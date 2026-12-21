"""Genereren van visuele vraagfragmenten uit goedgekeurde vraagstarts.

De fragmenten worden altijd opnieuw uit het oorspronkelijke PDF-bestand
rendered. Een eerder gegenereerde PNG is dus nooit de bron voor een volgende
bewerking. Iedere vraag kan uit meerdere deelafbeeldingen bestaan wanneer de
vraag over een paginaovergang loopt. De grenzen zijn voorstellen en moeten
visueel worden gecontroleerd voordat de workflow verder mag.
"""
from __future__ import annotations

from functools import wraps
from pathlib import Path
import re
import threading
from typing import Any

import fitz
from PIL import Image, ImageChops, ImageDraw


def trim_bottom_whitespace(
    image: Image.Image,
    *,
    padding: int = 24,
    threshold: int = 250,
    minimum_trim: int = 24,
    background_tolerance: int = 18,
) -> tuple[Image.Image, int]:
    """Snijd alleen de lege ondermarge na de laatste zichtbare inhoud af.

    Examenpagina's kunnen een gekleurde achtergrond hebben die als grote
    afbeelding of als vlak nét binnen de PDF-paginahoeken is geplaatst. De
    vier uiterste hoekpixels zijn daardoor niet altijd representatief voor
    de achtergrond. We bepalen de dominante kleur daarom uit een verkleinde
    steekproef van de onderste 20 procent van de pagina. In dat gebied is de
    onbedrukte achtergrond normaal gesproken veruit in de meerderheid; kleine
    voetteksten en paginanummers veranderen die schatting niet.

    Vervolgens zoeken we de laatste pixel die voldoende afwijkt van die
    dominante achtergrondkleur. De bovenrand en alle interne witruimte
    blijven exact behouden. De parameter threshold blijft beschikbaar voor
    compatibiliteit met bestaande aanroepen; background_tolerance bepaalt
    hoe sterk een pixel van de geschatte achtergrond moet afwijken.

    De functie retourneert een nieuwe RGB-afbeelding en het aantal verwijderde
    pixelrijen. De aangeleverde afbeelding blijft eigendom van de aanroeper.
    """
    if image.width <= 0 or image.height <= 0:
        return image.copy(), 0

    rgb_image = image.convert("RGB")

    # Gebruik niet de vier hoekpixels: bij examen-PDF's kan het gekleurde
    # paginavlak enkele pixels binnen de witte PDF-rand beginnen. Een steekproef
    # uit de onderste 20% bevat vooral de achtergrond en doorgaans ook de
    # voettekst. Verkleinen houdt de histogramanalyse licht en snel.
    sample_height = max(1, round(image.height * 0.20))
    sample = rgb_image.crop(
        (0, image.height - sample_height, image.width, image.height)
    )
    sample.thumbnail((256, 128))
    quantized = sample.quantize(colors=16, method=Image.Quantize.MEDIANCUT)
    colour_counts = quantized.getcolors(maxcolors=16)
    if not colour_counts:
        sample.close()
        quantized.close()
        rgb_image.close()
        return image.copy(), 0

    # De meest voorkomende kleur in de onderste steekproef is de beste
    # benadering van de onbedrukte paginabodem, ook bij lichtblauwe pagina's.
    dominant_index = max(colour_counts, key=lambda item: item[0])[1]
    palette = quantized.getpalette()
    background = tuple(palette[dominant_index * 3:dominant_index * 3 + 3])
    sample.close()
    quantized.close()

    # Vergelijk alle pixels met de geschatte achtergrondkleur. Kleine
    # kleurverschillen door compressie en rastering tellen niet als inhoud.
    background_image = Image.new("RGB", image.size, background)
    difference = ImageChops.difference(rgb_image, background_image)
    grayscale = difference.convert("L")
    mask = Image.eval(
        grayscale,
        lambda value: 255 if value > background_tolerance else 0,
    )
    # Negeer een smalle buitenrand bij de bounding-box. Sommige PDF's
    # hebben een witte rand rondom een gekleurd paginavlak. Die rand loopt
    # helemaal door tot de onderkant, maar is geen inhoud en mag het inkorten
    # dus niet blokkeren. De marge is bewust klein (1% van de paginabreedte),
    # zodat normale tekst- en figuurmarges onaangetast blijven.
    edge_margin = min(
        max(2, round(image.width * 0.01)),
        max(0, (image.width - 1) // 2),
    )
    # Negeer ook een dunne horizontale buitenrand. Bij een gekleurde
    # achtergrond kan de PDF anders een witte onderrand van slechts één of
    # twee pixels achterlaten. Die rand loopt over de volle breedte en zou
    # anders ten onrechte als laatste zichtbare inhoud worden gezien.
    # Dezelfde kleine veiligheidsmarge wordt boven en onder toegepast; de
    # gevonden inhoudsgrens wordt hieronder weer naar bronpixelcoördinaten
    # teruggerekend. De marge is klein genoeg om normale tekst te behouden.
    inner_mask = mask.crop(
        (
            edge_margin,
            edge_margin,
            image.width - edge_margin,
            image.height - edge_margin,
        )
    )
    bounds = inner_mask.getbbox()

    inner_mask.close()
    mask.close()
    grayscale.close()
    difference.close()
    background_image.close()
    rgb_image.close()

    # Een volledig egale pagina heeft geen aantoonbare inhoudsgrens.
    if bounds is None:
        return image.copy(), 0

    # Alleen de onderkant wordt ingekort. De bovenrand en alle witruimte
    # tussen tekstblokken blijven op hun oorspronkelijke pixelpositie staan.
    # bounds is relatief aan de binnenste maskercrop. Tel de bovenste
    # veiligheidsmarge terug om de juiste rij in de oorspronkelijke pagina
    # te bepalen; de ondermarge wordt alleen genegeerd als buitenrand.
    last_content_row = bounds[3] + edge_margin
    new_bottom = min(image.height, last_content_row + padding)
    removed_rows = image.height - new_bottom

    # Een minieme besparing is niet zichtbaar nuttig en kan door afronding
    # ontstaan. Laat de originele afbeelding dan ongewijzigd.
    if removed_rows < minimum_trim:
        return image.copy(), 0

    return image.crop((0, 0, image.width, new_bottom)).convert("RGB"), removed_rows

def trim_top_whitespace(
    image: Image.Image,
    *,
    padding: int = 8,
    minimum_trim: int = 160,
    background_tolerance: int = 18,
) -> tuple[Image.Image, int]:
    """Snijd alleen de lege bovenmarge van een vervolgpagina af.

    De detectie gebruikt exact dezelfde achtergrondanalyse als de
    ondermargefunctie. Door de afbeelding tijdelijk verticaal om te draaien,
    voorkomen we twee verschillende algoritmen voor witte en lichtgekleurde
    examenpagina's. Alleen vervolgpagina's gebruiken deze functie; de
    bovenmarge van de eerste werkpagina blijft als documentbegin behouden.

    Een kleine padding boven de eerste zichtbare inhoud voorkomt dat letters,
    accenten of dunne lijnen door de uitsnede worden geraakt.
    """
    flipped = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    trimmed_flipped, removed_rows = trim_bottom_whitespace(
        flipped, padding=padding, minimum_trim=minimum_trim,
        background_tolerance=background_tolerance,
    )
    result = trimmed_flipped.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    flipped.close()
    trimmed_flipped.close()
    return result, removed_rows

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

def _scripted_pdf_bold_text(page: fitz.Page, clip: fitz.Rect) -> str:
    """Extract bold PDF spans only, as supplemental closed-answer evidence."""
    data = page.get_text("dict", clip=clip)
    lines = []
    for block in data.get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            spans = []
            for span in line.get("spans", []):
                value = str(span.get("text", "")).strip()
                if not value:
                    continue
                flags = int(span.get("flags", 0) or 0)
                font = str(span.get("font", "")).casefold()
                if (flags & 16) or any(token in font for token in ("bold", "demi", "semibold")):
                    spans.append((float(span.get("bbox", [0, 0, 0, 0])[0]), value))
            lines.extend(value for _x, value in sorted(spans))
    return "\n".join(lines).strip()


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

def clean_cv_stitched_selection(
    stitched_image: Image.Image,
    pdf: fitz.Document,
    page_metadata: list[dict[str, Any]],
    selection_top: int,
    selection_bottom: int,
    *,
    minimum_gap: int = 18,
    blank_band: int = 36,
) -> Image.Image:
    """Maak één opgeslagen CV-selectie schoon zonder de selectiecoördinaten te wijzigen.

    Stap 8 bewaart vraaggrenzen als pixels op de lange, oorspronkelijke
    CV-afbeelding. Die grenzen mogen niet worden verschoven door de afbeelding
    vooraf opnieuw op te bouwen. Daarom knippen we eerst exact de reeds
    goedgekeurde selectie uit. Daarna verwerken we de overlappende bronpagina's
    afzonderlijk: vaste koppen worden met de PDF-tekstlaag gevonden en grote
    witte stroken worden binnen de definitieve selectie ingekort.

    De functie wordt uitsluitend aangeroepen voor correctievoorschriften.
    De oorspronkelijke lange afbeelding en de opgeslagen selecties blijven
    ongewijzigd; alleen de nieuwe afgeleide vraag-PNG wordt opgeschoond.
    """
    pieces: list[Image.Image] = []
    try:
        for info in page_metadata:
            page_top = int(info.get("top", 0))
            page_bottom = int(info.get("bottom", 0))
            overlap_top = max(int(selection_top), page_top)
            overlap_bottom = min(int(selection_bottom), page_bottom)
            if overlap_bottom <= overlap_top:
                continue

            page_number = int(info["page_number"])
            if not 1 <= page_number <= pdf.page_count:
                continue
            page = pdf[page_number - 1]

            # De lange afbeelding kan pagina's met verschillende breedtes
            # rechts met wit aanvullen. De schaalfactor houdt rekening met
            # eventueel schalen naar de breedte van de volledige stitch.
            rendered_width = max(1.0, float(info.get("render_width", 1)))
            source_width = max(1.0, float(info.get("source_width", 1)))
            stitched_width = max(1.0, float(info.get("stitched_width", rendered_width)))
            resize_factor = stitched_width / rendered_width
            render_scale = rendered_width / source_width
            crop_origin_y = float(info.get("crop_pixels", [0, 0, 0, 0])[1])

            # Zet de exacte selectie-overlap terug naar de PDF-y-coördinaten.
            local_top = (overlap_top - page_top) / resize_factor + crop_origin_y
            local_bottom = (overlap_bottom - page_top) / resize_factor + crop_origin_y
            pdf_top = max(0.0, local_top / render_scale)
            pdf_bottom = min(page.rect.height, local_bottom / render_scale)
            if pdf_bottom <= pdf_top:
                continue
            clip = fitz.Rect(0, pdf_top, page.rect.width, pdf_bottom)

            # Neem uitsluitend het deel van deze bronpagina dat binnen de
            # goedgekeurde selectie valt. De volledige stitchbreedte blijft
            # behouden, inclusief eventueel rechts aangevulde witte ruimte.
            piece = stitched_image.crop(
                (0, overlap_top, stitched_image.width, overlap_bottom)
            )
            draw = ImageDraw.Draw(piece)

            # Verwijder de vaste kolomkop alleen wanneer alle drie de labels
            # op dezelfde PDF-regel voorkomen. De helper levert PDF-posities.
            for header_top, header_bottom in _cv_header_bands(page, clip):
                y0 = max(0, int((header_top - clip.y0) * render_scale * resize_factor) - 2)
                y1 = min(piece.height, int((header_bottom - clip.y0) * render_scale * resize_factor) + 2)
                if y1 > y0:
                    draw.rectangle((0, y0, piece.width, y1), fill="white")
            del draw

            # Verwijder alleen grote vrijwel lege verticale stroken. Een
            # beperkte hoeveelheid anti-aliasing of dunne kaderlijnen telt
            # niet als inhoud; korte witregels blijven behouden.
            gray = piece.convert("L")
            row_counts = []
            for y in range(gray.height):
                row = gray.crop((0, y, gray.width, y + 1))
                histogram = row.histogram()
                row.close()
                row_counts.append(sum(histogram[:246]))
            gray.close()

            row_limit = max(2, int(piece.width * 0.0015))
            blank_runs: list[tuple[int, int]] = []
            y = 0
            while y < len(row_counts):
                if row_counts[y] > row_limit:
                    y += 1
                    continue
                run_start = y
                last_blank = y
                occupied_rows = 0
                y += 1
                while y < len(row_counts):
                    if row_counts[y] <= row_limit:
                        last_blank = y
                        y += 1
                        continue
                    occupied_rows += 1
                    if occupied_rows > 2:
                        break
                    y += 1
                run_end = last_blank + 1
                if run_end - run_start >= blank_band:
                    blank_runs.append((run_start, run_end))
                y = max(y, run_end)

            if blank_runs:
                compacted_parts: list[Image.Image] = []
                cursor = 0
                for run_top, run_bottom in blank_runs:
                    keep_bottom = min(run_bottom, run_top + minimum_gap)
                    if run_top > cursor:
                        compacted_parts.append(piece.crop((0, cursor, piece.width, run_top)))
                    if keep_bottom > run_top:
                        compacted_parts.append(piece.crop((0, run_top, piece.width, keep_bottom)))
                    cursor = run_bottom
                if cursor < piece.height:
                    compacted_parts.append(piece.crop((0, cursor, piece.width, piece.height)))
                compacted = Image.new(
                    "RGB", (piece.width, sum(part.height for part in compacted_parts)), "white"
                )
                offset = 0
                for part in compacted_parts:
                    compacted.paste(part, (0, offset))
                    offset += part.height
                    part.close()
                piece.close()
                piece = compacted

            # Buitenmarges van het afzonderlijke paginadeel worden eveneens
            # verwijderd. Dit verandert alleen de uiteindelijke PNG, niet de
            # opgeslagen selectiegrenzen op de lange bronafbeelding.
            mask_source = piece.convert("L")
            mask = Image.eval(mask_source, lambda value: 255 if value < 252 else 0)
            bbox = mask.getbbox()
            mask.close()
            mask_source.close()
            if bbox is not None:
                _, first_row, _, last_row = bbox
                crop_top = max(0, first_row - 18)
                crop_bottom = min(piece.height, last_row + 18)
                if crop_top or crop_bottom < piece.height:
                    trimmed = piece.crop((0, crop_top, piece.width, crop_bottom))
                    piece.close()
                    piece = trimmed

            pieces.append(piece)

        if not pieces:
            return stitched_image.crop(
                (0, max(0, selection_top), stitched_image.width,
                 max(max(0, selection_top) + 1, min(stitched_image.height, selection_bottom)))
            )

        # Paginaovergangen blijven herkenbaar met een bescheiden tussenruimte.
        result_height = sum(piece.height for piece in pieces) + 24 * (len(pieces) - 1)
        result = Image.new("RGB", (stitched_image.width, result_height), "white")
        offset = 0
        for piece in pieces:
            result.paste(piece, (0, offset))
            offset += piece.height + 24
        return result
    finally:
        for piece in pieces:
            piece.close()



def _map_cv_source_row_to_cleaned(row_map: list[dict[str, float]], source_y: float) -> float:
    """Vertaal een y-positie in de oorspronkelijke render naar de CV-werkafbeelding.

    De CV-renderer verwijdert lange witte stroken. Daarom is de relatie tussen
    bronpixels en de nieuwe afbeelding niet langer één vaste schaalfactor.
    Deze expliciete segmentkaart voorkomt dat vraagstarts en fragmentgrenzen
    na het opschonen op de verkeerde regel terechtkomen.
    """
    if not row_map:
        return float(source_y)
    y = float(source_y)
    for segment in row_map:
        source_top = float(segment["source_top"])
        source_bottom = float(segment["source_bottom"])
        if source_top <= y <= source_bottom:
            return float(segment["output_top"]) + min(
                source_bottom - source_top, max(0.0, y - source_top)
            )
    # Een positie in een verwijderde witstrook wordt naar de dichtstbijzijnde
    # behouden rand verplaatst. De visuele review kan die grens daarna verfijnen.
    before = [item for item in row_map if float(item["source_bottom"]) < y]
    after = [item for item in row_map if float(item["source_top"]) > y]
    if before:
        last = before[-1]
        return float(last["output_bottom"])
    if after:
        return float(after[0]["output_top"])
    return 0.0


def _map_cv_cleaned_row_to_source(row_map: list[dict[str, float]], output_y: float) -> float:
    """Vertaal een y-positie in de opgeschoonde CV-afbeelding terug naar bronpixels."""
    if not row_map:
        return float(output_y)
    y = float(output_y)
    for segment in row_map:
        output_top = float(segment["output_top"])
        output_bottom = float(segment["output_bottom"])
        if output_top <= y <= output_bottom:
            return float(segment["source_top"]) + min(
                output_bottom - output_top, max(0.0, y - output_top)
            )
    if y <= float(row_map[0]["output_top"]):
        return float(row_map[0]["source_top"])
    return float(row_map[-1]["source_bottom"])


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

def _stitch_vertical(segment_paths: list[Path], output_path: Path, *, gap: int = 24) -> None:
    """Stitch CV-paginadelen verticaal tot één doorlopend vraagfragment."""
    images: list[Image.Image] = []
    try:
        for path in segment_paths:
            with Image.open(path) as source:
                images.append(source.convert("RGB"))
        if not images:
            raise ValueError("Er zijn geen CV-paginadelen om samen te voegen.")
        width = max(image.width for image in images)
        height = sum(image.height for image in images) + gap * (len(images) - 1)
        stitched = Image.new("RGB", (width, height), "white")
        y = 0
        for image in images:
            stitched.paste(image, (0, y))
            y += image.height + gap
        stitched.save(output_path, format="PNG", optimize=True)
    finally:
        for image in images:
            image.close()


def _repeated_footer_tops(
    pdf: fitz.Document,
    start_page: int,
    end_page: int,
    *,
    lower_fraction: float = 0.86,
) -> dict[int, float]:
    """Herken herhaalde documentvoetteksten en geef hun bovenrand per pagina.

    Een gewone pixelanalyse kan een grote lege ondermarge niet inkorten als
    onderaan de pagina nog een documentcode, paginateller of 'lees verder'
    staat. Die footer is technisch gezien niet-wit, maar hoort niet bij de
    vraaginhoud. Daarom zoeken we eerst naar tekstregels in de onderste 14%
    van de pagina die op ten minste twee pagina's terugkomen.

    Cijfers worden bij het vergelijken genormaliseerd. Daardoor tellen
    bijvoorbeeld '2 / 19' en '3 / 19' als dezelfde terugkerende paginateller.
    Alleen een herkende herhaling wordt verwijderd; unieke tekst onderaan een
    pagina blijft staan. De bron-PDF wordt uiteraard nooit gewijzigd.
    """
    lines_by_page: dict[int, list[tuple[str, float]]] = {}
    pages_by_signature: dict[str, set[int]] = {}

    for page_index in range(start_page, min(end_page + 1, len(pdf))):
        page = pdf[page_index]
        page_lines: list[tuple[str, float]] = []
        page_dict = page.get_text("dict")

        for block in page_dict.get("blocks", []):
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                bbox = line.get("bbox", [])
                if len(bbox) != 4 or float(bbox[1]) < page.rect.height * lower_fraction:
                    continue

                # Spans worden samengevoegd zodat een footer die door de
                # PDF-maker in meerdere tekstobjecten is verdeeld, toch als
                # één regel kan worden vergeleken.
                text = " ".join(
                    span.get("text", "") for span in line.get("spans", [])
                ).strip()
                if not text:
                    continue

                # Herhaling alleen is niet voldoende: een examen kan op
                # meerdere pagina's dezelfde instructie of vraagzin bevatten.
                # Eis daarom ook een herkenbaar footerkenmerk, zoals een
                # documentcode, paginateller, schoolnaam of 'lees verder'.
                # Zo blijft herhaalde inhoudelijke tekst in de ondermarge staan.
                footer_marker = re.search(
                    r"\b(lees\s+verder|calvijn|college|examen|pagina|tijdvak|havo|vwo)\b"
                    r"|\b\d+\s*/\s*\d+\b"
                    r"|[A-Z]{1,3}[- ]\d{3,}",
                    text,
                    re.IGNORECASE,
                )
                if not footer_marker:
                    continue

                # Normaliseer alleen cijfers en leestekens. Woorden blijven
                # intact, zodat alleen gelijksoortige footerregels worden
                # samengevoegd (bijvoorbeeld 2 / 19 en 3 / 19).
                signature = re.sub(r"[^a-z#]+", " ", re.sub(
                    r"\d+", "#", text.casefold()
                )).strip()
                if len(signature.replace(" ", "")) < 8:
                    continue

                page_lines.append((signature, float(bbox[1])))
                pages_by_signature.setdefault(signature, set()).add(page_index)

        lines_by_page[page_index] = page_lines

    repeated = {
        signature for signature, page_indices in pages_by_signature.items()
        if len(page_indices) >= 2
    }
    footer_tops: dict[int, float] = {}
    for page_index, page_lines in lines_by_page.items():
        positions = [
            y for signature, y in page_lines if signature in repeated
        ]
        if positions:
            # Als een footer uit meerdere regels bestaat, snijden we vanaf de
            # eerste herkende footerregel. De daaropvolgende pixeltrim haalt
            # vervolgens ook de lege ruimte tussen vraaginhoud en footer weg.
            footer_tops[page_index] = min(positions)

    return footer_tops


def build_stitched_exam(pdf_path: str | Path, output_path: str | Path, *,
                        render_scale: float = 1.25, page_gap: int = 0,
                        start_page: int = 1,
                        end_page: int | None = None,
                        start_y: float = 0.0,
                        clean_cv: bool = False) -> dict[str, Any]:
    """Rasteriseer de bronpagina's en voeg ze samen zonder inhoud weg te poetsen.

    Dit werkvlak wordt gebruikt vóór de visuele fragmentcontrole. Daarom
    blijft de PDF-pagina de bron van waarheid. Alle zichtbare inhoud, inclusief
    voetregels en paginanummers, blijft behouden. Alleen de lege ondermarge ná
    de laatste zichtbare pixel wordt per pagina ingekort. De bovenmarge en alle
    interne witruimte blijven intact; daardoor verdwijnen grote lege staarten
    tussen pagina's zonder dat tekst, tabellen of vraagonderdelen verschuiven.
    De automatische fragmentindeling gebruikt volledig egale rijen als veilige
    grensposities en kan lege vlakken overslaan zonder broninhoud te wijzigen.

    Alleen start_y vormt een expliciete uitsnede voor documenten zoals het
    correctievoorschrift, waar de gebruiker/workflow bewust pas bij het
    beoordelingsmodel wil beginnen. De offset wordt in crop_pixels bewaard.
    Alle overige pagina's worden op dezelfde render-schaal volledig behouden.
    Pagina's met verschillende breedtes worden rechts met wit aangevuld; ze
    worden niet geschaald, zodat tekst nooit kleiner of vervormd wordt.
    """
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    page_images: list[Image.Image] = []
    page_meta: list[dict[str, Any]] = []

    try:
        with fitz.open(pdf_path) as pdf:
            # end_page is inclusief; standaard wordt doorgerenderd tot de
            # laatste bronpagina. start_page blijft nulgebaseerd.
            last_page = (
                len(pdf) - 1
                if end_page is None
                else min(int(end_page), len(pdf) - 1)
            )
            if start_page < 0 or start_page > last_page:
                raise ValueError(
                    "De gekozen paginagrens bevat geen renderbare inhoudspagina's."
                )

            # Herken eerst terugkerende footerregels. Zulke regels staan
            # op vrijwel dezelfde positie op meerdere pagina's en zijn geen
            # onderdeel van de vraaginhoud. Door ze vóór de pixeltrim te
            # verwijderen, verdwijnt ook de grote lege strook erboven.
            repeated_footer_tops = _repeated_footer_tops(
                pdf, start_page, last_page
            )

            for page_index in range(start_page, last_page + 1):
                page = pdf[page_index]

                # Rasteriseer eerst de volledige originele pagina. Pas daarna
                # passen we uitsluitend een aantoonbaar herhaalde footer-crop
                # toe. Zo blijven de bronpixels boven de footergrens exact
                # behouden en worden vraagstartankers niet verplaatst.
                pixmap = page.get_pixmap(
                    matrix=fitz.Matrix(render_scale, render_scale),
                    alpha=False,
                    annots=True,
                )
                rendered = Image.frombytes(
                    "RGB",
                    (pixmap.width, pixmap.height),
                    pixmap.samples,
                )

                # De eerste pagina kan bij CV's bewust midden op de pagina
                # beginnen. Die expliciete startgrens wordt eerst toegepast.
                crop_origin_y = 0
                if page_index == start_page and start_y > 0:
                    crop_origin_y = max(
                        0,
                        min(rendered.height, round(float(start_y) * render_scale)),
                    )
                    cropped = rendered.crop(
                        (0, crop_origin_y, rendered.width, rendered.height)
                    )
                    rendered.close()
                    rendered = cropped

                # De CV-werkruimte kan daarnaast specifieke koppen en grote
                # interne witstroken opschonen. Die bewerking levert een
                # pixelkaart op waarmee tekst- en PDF-coördinaten herleidbaar
                # blijven. Voor opgaven en uitwerkbijlagen blijft die kaart leeg.
                row_map: list[dict[str, float]] = []
                removed_header_bands = 0
                removed_whitespace_pixels = 0
                if clean_cv:
                    clip_top = crop_origin_y / render_scale
                    page_clip = fitz.Rect(0, clip_top, page.rect.width, page.rect.height)
                    cleaned, row_map, removed_header_bands, removed_whitespace_pixels = (
                        _clean_cv_page_image(
                            rendered, page, page_clip, scale_y=render_scale
                        )
                    )
                    rendered.close()
                    rendered = cleaned

                # Verwijder een herkende terugkerende footer vóór de
                # pixeltrim. Een footer onderaan de PDF telt weliswaar als
                # niet-wit, maar is geen vraaginhoud; als we die laten staan,
                # blijft de volledige lege ruimte tussen antwoordoptie D en
                # de volgende pagina behouden.
                footer_top = repeated_footer_tops.get(page_index)
                footer_cropped = False
                if footer_top is not None:
                    footer_bottom = round(
                        float(footer_top) * render_scale - crop_origin_y
                    )
                    # Laat een kleine veiligheidsmarge boven de footer staan,
                    # zodat de laatste inhoudelijke regel nooit wordt geraakt.
                    footer_bottom -= round(3 * render_scale)
                    footer_bottom = min(rendered.height, footer_bottom)
                    # Als de expliciete startuitsnede al onder de footer
                    # begint, is er niets meer te verwijderen. Laat de pagina
                    # dan intact in plaats van haar tot één pixel te verkleinen.
                    if 0 < footer_bottom < rendered.height:
                        footer_image = rendered.crop(
                            (0, 0, rendered.width, footer_bottom)
                        )
                        rendered.close()
                        rendered = footer_image
                        footer_cropped = True

                # Bij vervolgpagina's verwijderen we ook de lege bovenmarge.
                # De eerste pagina behoudt haar oorspronkelijke bovenmarge,
                # zodat het werkbeeld een herkenbaar beginpunt houdt. De
                # crop-offset wordt bijgewerkt zodat stitchpixels later nog
                # correct naar de oorspronkelijke PDF-coördinaten verwijzen.
                trim_top = 0
                if page_index > start_page and not clean_cv:
                    top_trimmed, trim_top = trim_top_whitespace(
                        rendered, padding=8
                    )
                    if trim_top:
                        rendered.close()
                        rendered = top_trimmed
                        crop_origin_y += trim_top
                    else:
                        top_trimmed.close()

                # Snijd vervolgens de lege ondermarge af. Een kleine marge
                # onder de laatste zichtbare pixel voorkomt dat letters,
                # onderschriften of dunne lijnen worden geraakt.
                trimmed, trim_bottom = trim_bottom_whitespace(
                    rendered, padding=8
                )
                if trim_bottom:
                    rendered.close()
                    rendered = trimmed
                else:
                    trimmed.close()

                page_images.append(rendered)
                page_meta.append({
                    "page_number": page_index + 1,
                    "source_width": float(page.rect.width),
                    "source_height": float(page.rect.height),
                    # crop_pixels beschrijft het werkelijk behouden deel van de
                    # bronpagina in gerenderde pixels. Een ondercrop verandert
                    # alleen de laatste waarde, nooit de oorsprong.
                    "crop_pixels": [
                        0,
                        crop_origin_y,
                        pixmap.width,
                        crop_origin_y + rendered.height,
                    ],
                    "render_width": pixmap.width,
                    "render_height": rendered.height,
                    "footer_cropped": footer_cropped,
                    "whitespace_trim_top": trim_top,
                    "whitespace_trim_bottom": trim_bottom,
                    "row_map": row_map,
                    "cv_cleaned": bool(clean_cv),
                    "cv_header_bands_removed": removed_header_bands,
                    "cv_whitespace_pixels_removed": removed_whitespace_pixels,
                })

        if not page_images:
            raise ValueError("Er konden geen inhoudspagina's worden gerenderd.")

        # Alle pagina's zijn op dezelfde render_scale gemaakt. Een eventueel
        # afwijkende paginabreedte wordt daarom niet opgelost door de pagina
        # te verkleinen: we vullen alleen rechts aan met wit.
        target_width = max(image.width for image in page_images)
        total_height = sum(image.height for image in page_images)
        total_height += page_gap * (len(page_images) - 1)
        stitched = Image.new("RGB", (target_width, total_height), "white")

        y = 0
        for image, meta in zip(page_images, page_meta):
            stitched.paste(image, (0, y))
            meta["top"] = y
            meta["bottom"] = y + image.height
            meta["stitched_width"] = image.width
            meta["stitched_height"] = image.height
            y += image.height + page_gap

        stitched.save(destination, format="PNG", optimize=True)
        stitched.close()

        return {
            "filename": destination.name,
            "width": target_width,
            "height": total_height,
            "page_gap": page_gap,
            "pages": page_meta,
        }
    finally:
        # Sluit ook bij een fout alle tussenliggende PIL-afbeeldingen.
        for image in page_images:
            image.close()


def _looks_like_context_region(
    pdf: fitz.Document,
    page_metadata: list[dict[str, Any]],
    top: float,
    bottom: float,
    *,
    render_scale: float,
) -> bool:
    """Herken een context aan inhoudelijke tekst- of afbeeldingssignalen.

    Een willekeurige zichtbare tussenruimte is niet automatisch context: het
    kan ook het vervolg of slot van de voorafgaande vraag zijn. Daarom worden
    contexten alleen voorgesteld wanneer de strook expliciete verwijzingen
    naar gedeelde informatie bevat, een zelfstandig tekstblok vormt of een
    substantieel figuurblok met een tekstanker bevat. Bij twijfel blijft de
    inhoud bij de vraag en kan de docent haar handmatig als context markeren.
    """
    cues = re.compile(
        r"\b(?:gebruik de informatie|gebruik de gegevens|gebruik onderstaande|gebruik de tekst|"
        r"lees de tekst|bekijk de afbeelding|onderstaande afbeelding|"
        r"de volgende informatie|de volgende tekst|in de tekst hieronder|"
        r"bij de volgende vragen|voor de volgende vragen|"
        r"een onderzoek naar|bij dit onderzoek|de onderzoekers|"
        r"een experiment|de proefpersonen|in deze situatie|"
        r"de afbeelding hieronder|de tabel hieronder|context)\b",
        re.IGNORECASE,
    )
    for info in page_metadata:
        page_top = float(info.get("top", 0))
        page_bottom = float(info.get("bottom", 0))
        overlap_top = max(float(top), page_top)
        overlap_bottom = min(float(bottom), page_bottom)
        if overlap_bottom - overlap_top < 18:
            continue
        page_number = int(info["page_number"])
        if not 1 <= page_number <= pdf.page_count:
            continue
        page = pdf[page_number - 1]
        crop = info.get("crop_pixels", [0, 0, 0, 0])
        resize_factor = float(info.get("stitched_width", info.get("render_width", 1))) / max(
            1.0, float(info.get("render_width", 1))
        )
        # Zet de strook uit de lange afbeelding terug naar PDF-coördinaten.
        local_output_top = (overlap_top - page_top) / resize_factor
        local_output_bottom = (overlap_bottom - page_top) / resize_factor
        if info.get("cv_cleaned"):
            local_top = _map_cv_cleaned_row_to_source(
                info.get("row_map", []), local_output_top
            ) + float(crop[1])
            local_bottom = _map_cv_cleaned_row_to_source(
                info.get("row_map", []), local_output_bottom
            ) + float(crop[1])
        else:
            local_top = local_output_top + float(crop[1])
            local_bottom = local_output_bottom + float(crop[1])
        pdf_top = max(0.0, local_top / render_scale)
        pdf_bottom = min(page.rect.height, local_bottom / render_scale)
        if pdf_bottom <= pdf_top:
            continue
        clip = fitz.Rect(0, pdf_top, page.rect.width, pdf_bottom)

        # Omkaderde inhoudsblokken zijn altijd contexten. Herken de volledige
        # rechthoek op de PDF-tekenlaag; tekstherkenning is hiervoor niet nodig.
        # Omdat we alleen de kandidaatstrook onderzoeken, worden kaders binnen
        # een vraagfragment niet als afzonderlijke context geclassificeerd.
        for drawing in page.get_drawings():
            rect = drawing.get("rect")
            if not rect:
                continue
            frame = fitz.Rect(rect)
            if (
                frame.width >= page.rect.width * 0.15
                and frame.height >= 12
                and frame.y0 >= pdf_top - 3
                and frame.y1 <= pdf_bottom + 3
            ):
                return True

        text = page.get_text("text", clip=clip).strip()
        words = re.findall(r"\w+", text, flags=re.UNICODE)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if len(words) >= 6 and cues.search(text):
            return True
        sentence_count = len(re.findall(r"[.!?](?:\s|$)", text))
        if len(words) >= 8 and len(lines) >= 2 and sentence_count >= 2:
            return True
        # Een figuur kan zelfstandig context zijn; een klein icoon of
        # decoratief plaatje is daarvoor niet voldoende.
        for image_info in page.get_image_info():
            bbox = image_info.get("bbox")
            if not bbox:
                continue
            image_rect = fitz.Rect(bbox)
            overlaps = image_rect.y1 > pdf_top and image_rect.y0 < pdf_bottom
            if (overlaps and image_rect.width >= page.rect.width * 0.22
                    and image_rect.height >= 36 and len(words) >= 5):
                return True
    return False


def propose_stitched_question_selections(
    page_metadata: list[dict[str, Any]],
    accepted_starts: list[dict[str, Any]],
    *,
    render_scale: float = 1.25,
    image_height: int,
    pdf_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Maak vraagfragmentvoorstellen op de lange examenafbeelding.

    De goedgekeurde vraagstarts zijn het anker voor de automatische indeling.
    PDF-puntcoördinaten worden met de crop- en schaalmetadata omgerekend naar
    pixels op de stitched afbeelding. Iedere vraag loopt tot vlak vóór de
    volgende hoofdvraag, ook wanneer die op een volgende pagina begint.

    De voorstellen zijn nadrukkelijk niet definitief: de docent kan iedere
    grens verslepen, een fragment verwijderen of contexten handmatig toevoegen.
    """
    pages_by_number = {int(page["page_number"]): page for page in page_metadata}
    mapped: list[tuple[float, dict[str, Any]]] = []

    for start in accepted_starts:
        page_number = int(start["page_index"]) + 1
        page = pages_by_number.get(page_number)
        bbox = start.get("pdf_bbox")
        if not page or not isinstance(bbox, list) or len(bbox) != 4:
            continue

        # De crop-bovenrand is uitgedrukt in de oorspronkelijke renderpixels.
        # Na het croppen kan een pagina bovendien proportioneel zijn verkleind
        # of vergroot om alle pagina's op dezelfde stitchbreedte te krijgen.
        crop = page.get("crop_pixels", [0, 0, 0, 0])
        crop_top = float(crop[1])
        cropped_width = max(1.0, float(page.get("render_width", 1)))
        stitched_width = max(1.0, float(page.get("stitched_width", cropped_width)))
        resize_factor = stitched_width / cropped_width

        # crop_pixels bevat alleen de inhoudsbounding-box en dus niet de
        # volledige paginahoogte. De renderfactor moet daarom de schaal zijn
        # waarmee de PDF-pagina werkelijk is gerenderd, niet crop_height /
        # source_height (dat laatste verkleint de coördinaten onterecht).
        source_local_y = float(bbox[1]) * render_scale - crop_top
        local_y = _map_cv_source_row_to_cleaned(
            page.get("row_map", []), source_local_y
        ) if page.get("cv_cleaned") else source_local_y
        local_y *= resize_factor
        absolute_y = float(page["top"]) + local_y
        absolute_y = max(float(page["top"]), min(float(page["bottom"]) - 1, absolute_y))
        mapped.append((absolute_y, start))

    mapped.sort(key=lambda pair: pair[0])

    # Compatibiliteit voor oudere aanroepers en geometrische unit-tests die
    # geen bron-PDF meegeven. De productie-API levert altijd pdf_path aan en
    # gebruikt daardoor de nauwkeuriger witregel-/kadersegmentatie hieronder.
    if pdf_path is None:
        legacy: list[dict[str, Any]] = []
        for index, (start_y, start) in enumerate(mapped):
            has_next = index + 1 < len(mapped)
            next_y = mapped[index + 1][0] if has_next else float(image_height)
            top = max(0.0, start_y - 8.0)
            proposed_bottom = next_y - 4.0 if has_next else float(image_height)
            bottom = min(float(image_height), max(top + 12.0, proposed_bottom))
            if bottom > top:
                number = int(start["question_number"])
                legacy.append({
                    "id": f"auto-vraag-{number}-{index + 1}",
                    "type": "vraag", "top": round(top, 2), "bottom": round(bottom, 2),
                    "question_numbers": [number],
                    # Bewaar de PDF-pagina waarop de vraagstart staat. Deze
                    # metadata is essentieel: contexten mogen nooit aan een
                    # vraagstart op een andere pagina worden gekoppeld.
                    "page_number": int(start["page_index"]) + 1,
                    "label": "Automatisch voorstel — visueel controleren",
                    "source": "automatic",
                })
        return legacy

    # Verzamel de horizontale visuele scheidingen op de originele PDF-pagina's.
    # Een scheiding kan een duidelijke witregel tussen tekstregels zijn of de
    # boven-/onderrand van een breed kader. De coördinaten worden direct naar
    # dezelfde lange afbeelding vertaald als waarin de docent straks werkt.
    separators: list[float] = []
    page_limits: dict[int, tuple[float, float]] = {}
    if pdf_path is not None:
        with fitz.open(pdf_path) as pdf:
            for page_info in page_metadata:
                page_number = int(page_info["page_number"])
                if page_number < 1 or page_number > pdf.page_count:
                    continue
                page = pdf[page_number - 1]
                crop = page_info.get("crop_pixels", [0, 0, 0, 0])
                crop_top = float(crop[1])
                resize_factor = float(page_info.get("stitched_width", page_info["render_width"])) / max(
                    1.0, float(page_info["render_width"])
                )

                def to_stitch_y(pdf_y: float) -> float:
                    # De PDF is vóór het croppen op render_scale gerenderd.
                    # Gebruik dezelfde schaal bij het terugrekenen van alle
                    # witregel- en kadergrenzen naar de lange afbeelding.
                    source_local_y = pdf_y * render_scale - crop_top
                    local_y = _map_cv_source_row_to_cleaned(
                        page_info.get("row_map", []), source_local_y
                    ) if page_info.get("cv_cleaned") else source_local_y
                    return float(page_info["top"]) + local_y * resize_factor

                page_top = float(page_info["top"])
                page_bottom = float(page_info["bottom"])
                page_limits[page_number] = (page_top, page_bottom)

                # Witregels: vergelijk de verticale afstand tussen opeenvolgende
                # tekstregels met de normale regelhoogte op deze pagina.
                lines: list[tuple[float, float]] = []
                for block in page.get_text("dict").get("blocks", []):
                    if block.get("type") != 0:
                        continue
                    for line in block.get("lines", []):
                        line_text = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
                        bbox = line.get("bbox")
                        if line_text and bbox:
                            lines.append((float(bbox[1]), float(bbox[3])))
                lines.sort()
                if len(lines) >= 2:
                    heights = sorted(max(1.0, bottom - top) for top, bottom in lines)
                    typical_height = heights[len(heights) // 2]
                    for previous, following in zip(lines, lines[1:]):
                        gap = following[0] - previous[1]
                        # Een echte witregel is duidelijk groter dan de normale regelafstand.
                        # De oude grens van 0,85 regelhoogte markeerde ook gewone
                        # tekstregels en sneed daardoor vragen en contexten doormidden.
                        if gap >= max(14.0, typical_height * 1.6):
                            separators.append(to_stitch_y((previous[1] + following[0]) / 2.0))

                # Kadergrenzen: rechthoeken die een substantieel deel van de
                # tekstbreedte beslaan, leveren een duidelijke fragmentgrens.
                for drawing in page.get_drawings():
                    rect = drawing.get("rect")
                    if rect and rect.width >= page.rect.width * 0.22 and rect.height >= 8:
                        separators.extend([to_stitch_y(float(rect.y0)), to_stitch_y(float(rect.y1))])

    separators = sorted({
        round(max(0.0, min(float(image_height), value)), 2)
        for value in separators
    })

    # Ieder vraagfragment is het gebied tussen de dichtstbijzijnde visuele
    # scheiding boven en onder de vraagstart. Daardoor wordt niet automatisch
    # alles tot de volgende vraagstart in één groot vraagfragment opgenomen.
    question_selections: list[dict[str, Any]] = []
    for index, (start_y, start) in enumerate(mapped):
        number = int(start["question_number"])
        page_number = int(start["page_index"]) + 1
        page_top, page_bottom = page_limits.get(page_number, (0.0, float(image_height)))
        # De bovengrens hoort op dezelfde pagina te liggen als de vraagstart.
        # De ondergrens mag op een volgende pagina liggen: zo blijft een vraag
        # die over een paginaovergang doorloopt één doorlopend vraagfragment.
        # De vraagstart is het vaste beginanker. Voor de ondergrens zoeken
        # we de eerste duidelijke visuele scheiding vóór de volgende
        # hoofdvraag. De normalisatiestap controleert vervolgens of ná die
        # scheiding nog zichtbare inhoud staat: zo wordt een lege interne
        # witregel genegeerd, maar een werkelijk contextblok afgesplitst.
        next_start_y = mapped[index + 1][0] if index + 1 < len(mapped) else float(image_height)
        separators_before_next = [
            value for value in separators
            if start_y < value < next_start_y
        ]
        top_boundary = start_y - 8.0
        top = max(page_top, top_boundary)
        bottom_boundary = separators_before_next[0] if separators_before_next else next_start_y
        bottom = min(float(image_height), bottom_boundary)

        # De boven- en ondergrens vallen net buiten de witregel/kaderlijn.
        # De marge voorkomt dat antialiasing of de lijn zelf wordt afgesneden.
        top = max(page_top, top - 2.0)
        bottom = min(page_bottom, bottom + 2.0)
        if bottom - top < 12:
            # Bij een ongebruikelijke PDF-layout liever het vraagstartanker
            # behouden dan een onbruikbaar fragment met vrijwel nul hoogte.
            top = max(page_top, start_y - 8.0)
            bottom = min(float(image_height), start_y + 80.0)
        question_selections.append({
            "id": f"auto-vraag-{number}-{index + 1}",
            "type": "vraag",
            "top": round(top, 2),
            "bottom": round(bottom, 2),
            "question_numbers": [number],
            # De vraagstart is het anker voor contextkoppelingen. Bewaar
            # daarom de bronpagina, ook al staan de fragmentcoördinaten op
            # één lange, verticaal gestitchte afbeelding.
            "page_number": page_number,
            "page_top": round(page_top, 2),
            "page_bottom": round(page_bottom, 2),
            "label": "Automatisch voorstel — begrensd door witregel/kader",
            "source": "automatic_visual_boundaries",
        })

    # Contextfragmenten staan vóór de vragen waarop ze betrekking hebben.
    # Verzamel eerst alle zichtbare tussenruimtes; daarna kan ieder contextblok
    # worden gekoppeld aan de daaropvolgende vraaggroep tot het volgende blok.
    context_selections: list[dict[str, Any]] = []
    ordered_questions = sorted(question_selections, key=lambda item: item["top"])
    context_gaps: list[dict[str, Any]] = []

    # Onderzoek de bovenruimte van iedere PDF-pagina afzonderlijk.
    # Een context bovenaan pagina 4 hoort bij de eerste vraagstart op pagina 4,
    # niet automatisch bij de laatste vraag van pagina 3 of een latere vraag.
    questions_by_page: dict[int, list[dict[str, Any]]] = {}
    for question in ordered_questions:
        page_number = int(question.get("page_number", 0) or 0)
        if page_number:
            questions_by_page.setdefault(page_number, []).append(question)

    with fitz.open(pdf_path) as source_pdf:
        for page_number, page_questions in sorted(questions_by_page.items()):
            if page_number not in page_limits:
                continue
            first_question = page_questions[0]
            first_number = int(first_question["question_numbers"][0])
            leading_top = float(page_limits[page_number][0])
            first_start_y = next(
                (
                    position for position, start in mapped
                    if int(start["question_number"]) == first_number
                    and int(start["page_index"]) + 1 == page_number
                ),
                float(first_question["top"]),
            )
            # De vraagstart op deze pagina is het vaste anker. De ruimte
            # erboven kan alleen een context worden als de PDF zelf daarvoor
            # voldoende inhoudelijke aanwijzingen bevat.
            leading_bottom = max(
                float(first_question["top"]),
                first_start_y - 8.0,
            )
            leading_is_context = _looks_like_context_region(
                source_pdf, page_metadata, leading_top, leading_bottom,
                render_scale=render_scale,
            )
            if leading_bottom - leading_top >= 24 and leading_is_context:
                first_question["top"] = round(leading_bottom, 2)
                context_selections.append({
                    "id": f"auto-context-before-p{page_number}-q{first_number}",
                    "type": "context",
                    "top": round(leading_top, 2),
                    "bottom": round(leading_bottom, 2),
                    "question_numbers": [first_number],
                    "page_number": page_number,
                    "label": "Automatisch contextvoorstel — inhoud vóór de eerste vraag op deze pagina",
                    "source": "automatic_leading_context",
                })

    with fitz.open(pdf_path) as source_pdf:
        for question_index, question in enumerate(ordered_questions[:-1]):
            following = ordered_questions[question_index + 1]
            gap_top = float(question["bottom"])
            gap_bottom = float(following["top"])
            if gap_bottom - gap_top < 24:
                continue
            # Een contextkoppeling mag uitsluitend binnen één bronpagina
            # ontstaan. Een lege of inhoudelijke strook rond een paginaovergang
            # is geen bewijs dat de context bij de eerstvolgende vraag op de
            # volgende pagina hoort.
            previous_page = int(question.get("page_number", 0) or 0)
            following_page = int(following.get("page_number", 0) or 0)
            if not previous_page or previous_page != following_page:
                continue
            # Classificeer een tussenblok pas als context wanneer de oorspronkelijke
            # PDF concrete aanwijzingen voor gedeelde achtergrondinformatie bevat.
            # Anders blijft de inhoud bij de voorafgaande vraag horen.
            is_context = _looks_like_context_region(
                source_pdf, page_metadata, gap_top, gap_bottom,
                render_scale=render_scale,
            )
            if not is_context:
                continue
            context_gaps.append({
                "question_index": question_index,
                "top": round(gap_top, 2),
                "bottom": round(gap_bottom, 2),
                "previous_number": int(question["question_numbers"][0]),
                "following_number": int(following["question_numbers"][0]),
                "page_number": previous_page,
            })

    for gap_index, gap in enumerate(context_gaps):
        # Zoek alleen een volgende contextgrens op dezelfde PDF-pagina.
        # Een contextgroep kan dus nooit ongemerkt doorlopen naar vragen op
        # een volgende pagina.
        next_same_page_gap = next(
            (
                candidate["question_index"]
                for candidate in context_gaps[gap_index + 1:]
                if candidate["page_number"] == gap["page_number"]
            ),
            None,
        )
        group_end = (
            next_same_page_gap + 1
            if next_same_page_gap is not None
            else next(
                (
                    index for index in range(gap["question_index"] + 1, len(ordered_questions))
                    if int(ordered_questions[index].get("page_number", 0) or 0) != gap["page_number"]
                ),
                len(ordered_questions),
            )
        )
        group = [
            item for item in ordered_questions[gap["question_index"] + 1:group_end]
            if int(item.get("page_number", 0) or 0) == gap["page_number"]
        ]
        numbers = [int(item["question_numbers"][0]) for item in group]
        context_selections.append({
            "id": f"auto-context-between-{gap['previous_number']}-{gap['following_number']}",
            "type": "context",
            "top": gap["top"],
            "bottom": gap["bottom"],
            "question_numbers": numbers or [gap["following_number"]],
            "page_number": gap["page_number"],
            "label": "Automatisch contextvoorstel — inhoud vóór de bijbehorende vragen",
            "source": "automatic_inter_question_gap",
        })

    return sorted(
        [*question_selections, *context_selections],
        key=lambda item: (item["top"], 0 if item["type"] == "context" else 1),
    )

def normalise_stitched_selections(
    selections: list[dict[str, Any]],
    white_row_ranges: list[list[int]],
    image_path: str | Path,
    *,
    image_height: int,
    leading_top: float = 0.0,
    context_candidates_only: bool = False,
) -> list[dict[str, Any]]:
    """Maak automatische vraag/contextvoorstellen visueel sluitend.

    De oudere voorstelgenerator kon vraagfragmenten laten overlappen wanneer
    meerdere vragen op één pagina stonden. Ook maakte hij soms een context van
    alleen witruimte. Deze normalisatie gebruikt de goedgekeurde vraagstarts
    als vaste volgorde en de volledige witte beeldrijen als enige grenslijnen.

    De goedgekeurde vraagstarts bepalen de leesvolgorde; voorgestelde
    visuele scheidingen worden op volledige witte pixelrijen geplaatst. Een
    zichtbaar contextblok tussen twee vraagfragmenten blijft een zelfstandig
    fragment en wordt gekoppeld aan de daaropvolgende vragen tot aan het
    volgende contextblok. Daardoor komt de context niet in de afbeelding van
    de eerste vraag terecht en kan hij wel met meerdere vragen worden gedeeld.
    """
    if not selections:
        return []
    if not white_row_ranges:
        # Zonder ook maar één volledig witte beeldrij bestaat geen veilige
        # fragmentgrens. Stop daarom met een duidelijke fout in plaats van
        # stilzwijgend een tekstregel of willekeurige pixel als grens te kiezen.
        raise ValueError(
            "De examenafbeelding bevat geen volledig zuiver witte horizontale rij. "
            "De fragmentgrenzen kunnen daarom niet veilig automatisch worden bepaald."
        )

    def snap_before(y: float) -> int:
        """Kies de onderste rij van de dichtstbijzijnde witte strook vóór inhoud.

        De bovengrens van een fragment moet op de onderste volledig witte
        pixelrij vallen. Ligt het doelpunt midden in een witte strook, dan
        gebruiken we dus de onderkant van die strook en niet een willekeurige
        rij in het midden ervan. Ligt het doelpunt tussen stroken, dan nemen
        we de onderste rij van de dichtstbijzijnde strook erboven.
        """
        target = max(0, int(round(y)))
        preceding = [end for start, end in white_row_ranges if start <= target]
        if preceding:
            containing = [
                end for start, end in white_row_ranges
                if start <= target <= end
            ]
            return int(containing[0] if containing else max(preceding))
        # Aan het begin van de afbeelding kan het doelpunt vóór de eerste
        # bruikbare strook liggen. Gebruik dan de eerste veilige grensrij.
        return int(white_row_ranges[0][1])

    def snap_after(y: float) -> int:
        """Kies de bovenste rij van de dichtstbijzijnde witte strook na inhoud.

        De ondergrens van een fragment moet op de bovenste volledig witte
        pixelrij vallen. Daarmee blijft de volledige laatste inhoudsregel
        behouden, zonder de rest van de witte tussenruimte mee te nemen.
        """
        target = max(0, int(round(y)))
        following = [
            start for start, end in white_row_ranges
            if end >= target
        ]
        if following:
            containing = [
                start for start, end in white_row_ranges
                if start <= target <= end
            ]
            return int(containing[0] if containing else min(following))
        # Aan het einde van de afbeelding gebruiken we de bovenrand van de
        # laatste beschikbare witte strook als veilige terugvalgrens.
        return int(white_row_ranges[-1][0])

    # De afbeeldingsbron wordt één keer geopend; alle pixelcontroles gebeuren
    # op uitsneden daarvan en niet op opnieuw gerenderde PDF-pagina's.
    with Image.open(image_path) as source:
        image = source.convert("RGB")
        width, height = image.size

        def has_visible_content(top: float, bottom: float) -> bool:
            """True wanneer het gebied ten minste één niet-witte pixel bevat."""
            y0 = max(0, min(height, int(round(top))))
            y1 = max(y0, min(height, int(round(bottom))))
            if y1 <= y0:
                return False
            crop = image.crop((0, y0, width, y1))
            rgb_crop = crop.convert("RGB")
            # Ook een bijna-witte gekleurde pixel is beeldinhoud. Gebruik
            # daarom dezelfde exacte RGB-definitie als bij de grenscontrole
            # en niet grijswaarden, die subtiele kleurverschillen afronden.
            has_content = any(value != 255 for value in rgb_crop.tobytes())
            crop.close()
            rgb_crop.close()
            return has_content

        def first_content_boundary(top: int, bottom: int) -> int:
            """Sla een groot leeg vlak vóór de eerste zichtbare vraaginhoud over.

            Een herkende vraagstart kan door de lay-out of een ruime witmarge
            vóór de eerste zichtbare tekst/figuur liggen. Zoek daarom de eerste
            niet-witte rij binnen het voorstel en plaats de bovengrens op de
            laatste volledig witte rij ervoor. Een kleine afstand blijft
            ongemoeid: die kan normale witruimte rond een vraagnummer zijn.
            """
            y0 = max(0, min(height, int(top)))
            y1 = max(y0, min(height, int(bottom)))
            if y1 <= y0:
                return int(top)
            gray = image.crop((0, y0, width, y1)).convert("L")
            mask = Image.eval(gray, lambda value: 255 if value < 252 else 0)
            bbox = mask.getbbox()
            gray.close()
            mask.close()
            if not bbox:
                return int(top)

            first_content_y = y0 + bbox[1]
            # Een marge kleiner dan 12 pixels is geen betekenisvol leeg vlak.
            if first_content_y - y0 < 12:
                return int(top)
            previous_white = [
                end for start, end in white_row_ranges
                if y0 <= end < first_content_y
            ]
            return int(max(previous_white)) if previous_white else int(top)

        def last_content_boundary(top: int, bottom: int) -> int:
            """Plaats de ondergrens direct na de laatste niet-witte beeldrij.

            Zoek binnen het vraagbereik van onder naar boven naar de laatste
            zichtbare pixel. De grens wordt de eerste volledig witte rij
            erna. Zo blijft de laatste tekstregel behouden, maar verdwijnt
            overtollige witruimte onder het antwoordfragment.
            """
            y0 = max(0, min(height, int(top)))
            y1 = max(y0, min(height, int(bottom)))
            if y1 <= y0:
                return int(bottom)
            gray = image.crop((0, y0, width, y1)).convert("L")
            # Laat Pillow de pixelmaskering uitvoeren in plaats van per pixel
            # door Python te itereren; dit blijft efficiënt bij lange examens.
            mask = Image.eval(gray, lambda value: 255 if value < 252 else 0)
            bbox = mask.getbbox()
            gray.close()
            mask.close()
            if not bbox:
                return int(bottom)
            last_content_y = y0 + bbox[3] - 1
            next_white = next(
                (start for start, end in white_row_ranges if start > last_content_y),
                None,
            )
            return int(next_white if next_white is not None else last_content_y + 1)
        # Vraagfragmenten zijn de ankers. Sorteer ze op hun visuele positie,
        # zodat ook meerdere vragen op dezelfde pagina in leesvolgorde staan.
        questions = [
            {
                **item,
                # Eerst op een veilige witte rij uitlijnen; daarna kan een
                # grote lege bovenruimte tussen die grens en de eerste zichtbare
                # vraaginhoud worden overgeslagen. De vraagtekst zelf blijft
                # behouden doordat de grens vóór de eerste niet-witte beeldrij
                # wordt gelegd.
                "top": first_content_boundary(
                    snap_before(item["top"]),
                    snap_after(item["bottom"]),
                ),
                "bottom": snap_after(item["bottom"]),
            }
            for item in selections if item.get("type") == "vraag"
        ]
        questions.sort(key=lambda item: (item["top"], item["bottom"]))

        def page_boundary_cut(y: float) -> int:
            """Snij op de veilige witte rij aan de bronpaginagrens.

            Als de paginagrens midden in een witte strook valt, gebruik dan
            de bovenrand van die strook. Ligt de grens direct ná een strook,
            gebruik dan de onderrand daarvan. Zo kan een overlap tussen twee
            gestitchte pagina's nooit pixels van de volgende pagina meenemen.
            """
            target = max(0, int(round(y)))
            containing = [
                start for start, end in white_row_ranges
                if start <= target <= end
            ]
            if containing:
                return int(containing[0])
            preceding = [
                end for start, end in white_row_ranges
                if end < target
            ]
            return int(max(preceding)) if preceding else target

        cleaned_questions: list[dict[str, Any]] = []
        for index, question in enumerate(questions):
            next_question = questions[index + 1] if index + 1 < len(questions) else None
            next_top = next_question["top"] if next_question else None

            # Een vraagfragment blijft binnen de bronpagina waarop de vraagstart
            # staat. Neem zowel de expliciete ondergrens van die pagina als de
            # bovengrens van een volgende pagina mee: gestitchte pagina's kunnen
            # enkele pixels overlappen. Dit gebeurt vóór last_content_boundary,
            # zodat tekst of kaders van de volgende pagina niet als vraaginhoud
            # worden meegeteld.
            page_boundaries: list[float] = []
            current_page = int(question.get("page_number", 0) or 0)
            own_page_bottom = question.get("page_bottom")
            if (
                current_page
                and isinstance(own_page_bottom, (int, float))
                and not isinstance(own_page_bottom, bool)
                and float(own_page_bottom) > float(question["top"])
            ):
                page_boundaries.append(float(own_page_bottom))
            if next_question and current_page:
                next_page = int(next_question.get("page_number", 0) or 0)
                next_page_top = next_question.get("page_top")
                if (
                    next_page
                    and next_page != current_page
                    and isinstance(next_page_top, (int, float))
                    and not isinstance(next_page_top, bool)
                    and float(next_page_top) > float(question["top"])
                ):
                    page_boundaries.append(float(next_page_top))
            if page_boundaries:
                page_cut = page_boundary_cut(min(page_boundaries))
                question["bottom"] = min(int(question["bottom"]), page_cut)

            # Gebruik de voorgestelde ondergrens zodra deze na de
            # bovengrens en vóór de volgende vraag ligt. Ook wanneer er geen
            # contextinhoud achter staat, blijft de lijn op de eerste witte
            # rij na de vraag staan; een lege witte strook wordt niet in het
            # vraagfragment opgenomen.
            if next_top is not None:
                proposed_bottom = int(question["bottom"])
                if question["top"] < proposed_bottom < next_top:
                    question["bottom"] = proposed_bottom
                else:
                    # Een overlappende of onbruikbare voorstelgrens mag nooit
                    # over de volgende vraag heen lopen.
                    question["bottom"] = next_top
            else:
                # De laatste vraag eindigt op de bovenste rij van de laatste
                # volledig witte strook na de laatste inhoudsregel.
                question["bottom"] = snap_after(height - 1)

            # Scherp de automatische voorstelgrens aan tot de eerste volledig
            # witte rij na de laatste niet-witte pixel. De volledige breedte
            # wordt onderzocht, zodat ook figuren en rechterkolommen meetellen.
            question["bottom"] = min(
                int(question["bottom"]),
                last_content_boundary(int(question["top"]), int(question["bottom"])),
            )

            if question["bottom"] <= question["top"]:
                number = question.get("question_numbers", ["?"])[0]
                following_number = (
                    questions[index + 1].get("question_numbers", ["?"])[0]
                    if index + 1 < len(questions) else "het einde van het document"
                )
                raise ValueError(
                    f"Tussen vraag {number} en {following_number} is geen "
                    "volledig zuiver witte horizontale grensrij gevonden. "
                    "De fragmenten zijn niet veilig automatisch te scheiden."
                )
            if not has_visible_content(question["top"], question["bottom"]):
                # Een geaccepteerde vraagstart zonder zichtbare inhoud mag
                # niet ongemerkt uit de resultaten verdwijnen. Dat zou een
                # onvolledig examen kunnen opleveren zonder waarschuwing.
                number = question.get("question_numbers", ["?"])[0]
                raise ValueError(
                    f"Voor vraag {number} is in het voorgestelde fragment "
                    "geen zichtbare inhoud gevonden. Controleer de vraagstart."
                )
            cleaned_questions.append(question)

        if not cleaned_questions:
            return []

        # Contexten worden opnieuw opgebouwd uit de zichtbare ruimte tussen
        # de nu niet-overlappende vraagfragmenten. De oude contextvoorstellen
        # worden bewust niet hergebruikt: die konden lege witstroken bevatten.
        #
        # Een context staat vóór de vragen waarop hij betrekking heeft. Daarom
        # koppelen we een context aan de daaropvolgende vragen, tot aan het
        # volgende contextblok. Zo kan één context bijvoorbeeld bij vraag 38
        # én 39 horen, zonder dat de contextafbeelding onderdeel wordt van
        # vraag 38 zelf.
        contexts: list[dict[str, Any]] = []
        context_gaps: list[dict[str, Any]] = []
        # Wanneer de PDF-analyse contextkandidaten heeft aangeleverd, zijn die
        # kandidaten leidend. Zonder zo'n kandidaat wordt de ruimte aan de
        # vorige vraag toegevoegd in plaats van automatisch context te worden.
        proposed_contexts = [
            item for item in selections if item.get("type") == "context"
        ]

        for question_index, (previous, following) in enumerate(
            zip(cleaned_questions, cleaned_questions[1:])
        ):
            gap_top = int(previous["bottom"])
            gap_bottom = int(following["top"])
            gap_has_content = (
                gap_bottom - gap_top >= 12
                and has_visible_content(gap_top, gap_bottom)
            )
            # Ook tijdens de normalisatie blijven vraagstarts de ankers.
            # Ontbreekt de paginametadata (bijvoorbeeld bij een oud opgeslagen
            # voorstel), dan koppelen we niet automatisch: dat is veiliger dan
            # een context over een paginaovergang heen verkeerd toe te wijzen.
            previous_page = int(previous.get("page_number", 0) or 0)
            following_page = int(following.get("page_number", 0) or 0)
            if not previous_page or not following_page:
                if gap_has_content:
                    # Zonder bronpaginametadata blijft de conservatieve terugval
                    # behouden: voeg zichtbare tussenruimte toe aan de vorige vraag.
                    previous["bottom"] = gap_bottom
                continue
            if previous_page != following_page:
                # Een vraagfragment is altijd pagina-lokaal. Ook wanneer de
                # vraag inhoudelijk op de volgende PDF-pagina doorgaat, wordt
                # de uitsnede hier afgekapt op de exacte paginagrens. Een
                # vervolg op de volgende pagina wordt nooit in deze crop
                # opgenomen.
                page_bottom = previous.get("page_bottom")
                if isinstance(page_bottom, (int, float)) and not isinstance(page_bottom, bool):
                    previous["bottom"] = min(
                        int(previous["bottom"]), int(round(float(page_bottom)))
                    )
                continue
            if gap_bottom - gap_top < 12 or not gap_has_content:
                continue
            if context_candidates_only:
                has_candidate = any(
                    int(candidate.get("page_number", 0) or 0) == previous_page
                    and min(gap_bottom, float(candidate.get("bottom", 0)))
                    - max(gap_top, float(candidate.get("top", 0))) >= 12
                    for candidate in proposed_contexts
                    if isinstance(candidate, dict)
                    and isinstance(candidate.get("top"), (int, float))
                    and isinstance(candidate.get("bottom"), (int, float))
                )
                if not has_candidate:
                    # Behoud de vastgestelde visuele ondergrens van de vraag.
                    # Het automatisch opschuiven tot de volgende vraagstart
                    # maakte vraagfragmenten onnodig lang en nam soms een
                    # context- of tussenblok mee. Niet-herkende inhoud blijft
                    # zichtbaar op het werkblad en kan daar handmatig worden
                    # geselecteerd; zij wordt niet stilzwijgend aan de vraag
                    # vastgeplakt.
                    continue

            # Leg eerst alleen de fysieke positie van het contextblok vast.
            # De vraagkoppeling wordt pas bepaald nadat alle contextblokken
            # bekend zijn, zodat de volgende contextgrens de gedeelde groep
            # vragen betrouwbaar kan afbakenen.
            context_gaps.append({
                "question_index": question_index,
                "top": gap_top,
                "bottom": gap_bottom,
                "previous_number": int(previous["question_numbers"][0]),
                "following_number": int(following["question_numbers"][0]),
                "page_number": previous_page,
            })

        # Controleer de bovenruimte van iedere pagina afzonderlijk. Een
        # context op een nieuwe pagina wordt dus verankerd aan de eerste
        # vraagstart op díé pagina; de koppeling loopt nooit over een
        # paginagrens heen.
        questions_by_page: dict[int, list[dict[str, Any]]] = {}
        for question in cleaned_questions:
            page_number = int(question.get("page_number", 0) or 0)
            if page_number:
                questions_by_page.setdefault(page_number, []).append(question)

        for page_number, page_questions in sorted(questions_by_page.items()):
            first_question = page_questions[0]
            first_bottom = int(first_question["top"])
            page_top = int(first_question.get("page_top", 0) or 0)
            first_top = snap_before(page_top) if page_top else (
                snap_before(leading_top) if page_number == min(questions_by_page) else first_bottom
            )
            matching_candidates = [
                candidate for candidate in proposed_contexts
                if int(candidate.get("page_number", 0) or 0) == page_number
            ]
            leading_context_detected = (
                not context_candidates_only or any(
                    min(first_bottom, float(candidate.get("bottom", 0)))
                    - max(first_top, float(candidate.get("top", 0))) >= 12
                    for candidate in matching_candidates
                )
            )
            if (
                first_bottom - first_top >= 12
                and has_visible_content(first_top, first_bottom)
                and leading_context_detected
            ):
                # Deel de context alleen met latere vraagstarts op dezelfde
                # pagina en stop bij het eerstvolgende contextblok op die pagina.
                page_indices = [
                    index for index, item in enumerate(cleaned_questions)
                    if int(item.get("page_number", 0) or 0) == page_number
                ]
                first_index = page_indices[0]
                later_gaps = [
                    gap["question_index"] for gap in context_gaps
                    if gap["page_number"] == page_number
                    and gap["question_index"] >= first_index
                ]
                group_end = min(later_gaps) + 1 if later_gaps else page_indices[-1] + 1
                group_numbers = [
                    int(item["question_numbers"][0])
                    for item in cleaned_questions[first_index:group_end]
                    if int(item.get("page_number", 0) or 0) == page_number
                ]
                contexts.append({
                    "id": f"auto-context-before-p{page_number}-q{group_numbers[0]}",
                    "type": "context",
                    "top": first_top,
                    "bottom": first_bottom,
                    "question_numbers": group_numbers,
                    "page_number": page_number,
                    "label": "Automatisch contextvoorstel — inhoud vóór de eerste vraag op deze pagina",
                    "source": "automatic_leading_context",
                })
            elif first_bottom - first_top >= 12 and has_visible_content(first_top, first_bottom):
                # Geen betrouwbare contextkandidaat: behoud de inhoud bij de
                # eerste vraag op deze pagina in plaats van haar te verliezen.
                first_question["top"] = first_top

        # Een context tussen twee vragen hoort bij de daaropvolgende
        # vraagstarts op dezelfde pagina, tot aan een volgend contextblok op
        # diezelfde pagina. Een contextgroep kan nooit naar een volgende
        # pagina doorlopen.
        for gap_index, gap in enumerate(context_gaps):
            next_same_page_gap = next(
                (
                    candidate["question_index"]
                    for candidate in context_gaps[gap_index + 1:]
                    if candidate["page_number"] == gap["page_number"]
                ),
                None,
            )
            page_indices = [
                index for index, item in enumerate(cleaned_questions)
                if int(item.get("page_number", 0) or 0) == gap["page_number"]
            ]
            if not page_indices:
                continue
            page_end = page_indices[-1] + 1
            group_end = min(next_same_page_gap + 1, page_end) if next_same_page_gap is not None else page_end
            group = [
                item for item in cleaned_questions[gap["question_index"] + 1:group_end]
                if int(item.get("page_number", 0) or 0) == gap["page_number"]
            ]
            question_numbers = [
                int(item["question_numbers"][0]) for item in group
            ]
            if not question_numbers:
                # Geen vraagstart op dezelfde pagina betekent: niet koppelen.
                # De context blijft wel als zelfstandig fragment zichtbaar.
                question_numbers = []

            contexts.append({
                "id": f"auto-context-between-p{gap['page_number']}-{gap['previous_number']}-{gap['following_number']}",
                "type": "context",
                "top": gap["top"],
                "bottom": gap["bottom"],
                "question_numbers": question_numbers,
                "page_number": gap["page_number"],
                "label": "Automatisch contextvoorstel — inhoud vóór de bijbehorende vraag op dezelfde pagina",
                "source": "automatic_inter_question_gap",
            })

        return sorted(
            [*cleaned_questions, *contexts],
            key=lambda item: (item["top"], 0 if item["type"] == "context" else 1),
        )


def _first_visual_break(page: fitz.Page, start_y: float, end_limit: float) -> float | None:
    """Schat de eerste witregel of kadergrens na een vraagstart.

    De tekstregels leveren een witregelindicatie: een duidelijk grotere
    verticale afstand dan de normale regelafstand markeert het einde van een
    tekstblok. Daarnaast worden zichtbare rechthoekige kaders onderzocht.
    Dit is bewust een voorstel; de docent kan de blauwe grenslijn verslepen.
    """
    lines: list[tuple[float, float]] = []
    for block in page.get_text("dict").get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            text = "".join(span.get("text", "") for span in line.get("spans", [])).strip()
            bbox = line.get("bbox")
            if text and bbox and start_y <= float(bbox[1]) < end_limit:
                lines.append((float(bbox[1]), float(bbox[3])))
    lines.sort()
    blank_break = None
    if len(lines) >= 2:
        heights = [bottom - top for top, bottom in lines]
        typical_height = sorted(heights)[len(heights) // 2]
        for previous, following in zip(lines, lines[1:]):
            gap = following[0] - previous[1]
            # Kleine interlinie-variaties zijn geen witregel. Een duidelijke
            # extra regelhoogte is dat meestal wel.
            # Gebruik dezelfde conservatieve witregelgrens als de stitchsegmentatie.
            # Zo wordt een normale regelafstand niet als vraaggrens gezien.
            if gap >= max(14.0, typical_height * 1.6):
                blank_break = previous[1] + 2.0
                break
    frame_break = None
    for drawing in page.get_drawings():
        rect = drawing.get("rect")
        if not rect or rect.width < page.rect.width * 0.22 or rect.height < 8:
            continue
        if rect.y0 >= start_y and rect.y1 < end_limit:
            if frame_break is None or rect.y1 < frame_break:
                frame_break = float(rect.y1) + 2.0
    options = [value for value in (blank_break, frame_break) if value is not None]
    return min(options) if options else None


# De API voert synchrone endpoints in threadpoolthreads uit. Een GET van de
# snippetset en een gelijktijdige autosave kunnen daardoor dezelfde afgeleide
# map opnieuw opbouwen. Serialiseer alleen per uitvoermap: verschillende
# examens kunnen onafhankelijk blijven verwerken.
_FRAGMENT_GENERATION_LOCKS: dict[str, threading.Lock] = {}
_FRAGMENT_GENERATION_LOCKS_GUARD = threading.Lock()


def _serialize_fragment_generation_by_destination(function: Any) -> Any:
    """Voorkom gelijktijdig verwijderen en schrijven in dezelfde fragmentmap."""
    @wraps(function)
    def wrapped(*args: Any, **kwargs: Any) -> Any:
        if len(args) >= 3:
            output_dir = args[2]
        else:
            output_dir = kwargs["output_dir"]
        key = str(Path(output_dir).resolve())
        with _FRAGMENT_GENERATION_LOCKS_GUARD:
            lock = _FRAGMENT_GENERATION_LOCKS.setdefault(key, threading.Lock())
        with lock:
            return function(*args, **kwargs)

    return wrapped


@_serialize_fragment_generation_by_destination
def generate_question_fragments(
    pdf_path: str | Path,
    accepted_starts: list[dict[str, Any]],
    output_dir: str | Path,
    *,
    document_type: str = "opgaven",
    render_scale: float = 1.5,
    margin_points: float = 10.0,
    boundary_overrides: dict[int, dict[str, float]] | None = None,
) -> dict[str, Any]:
    """Maak per geaccepteerde hoofdvraag een reeks pagina-afbeeldingen.

    De eerste pagina begint bij de y-coördinaat van de vraagstart. De laatste
    pagina eindigt vlak vóór de volgende hoofdvraag. Tussenliggende pagina's
    worden volledig opgenomen. De horizontale breedte blijft de volledige
    pagina zodat afbeeldingen, kolommen en antwoordopties niet verloren gaan.
    """
    if not accepted_starts:
        raise ValueError("Er zijn geen goedgekeurde vraagstarts om fragmenten te maken.")

    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    starts = sorted(accepted_starts, key=lambda item: (item["page_index"], item["pdf_bbox"][1], item["pdf_bbox"][0]))
    proposals: list[dict[str, Any]] = []
    # Bewaarde grenzen worden per hoofdvraag opgezocht. Ze veranderen alleen
    # de afgeleide uitsnede; de bron-PDF en de goedgekeurde vraagstart blijven
    # ongewijzigd. Een ontbrekende override betekent: automatische grens.
    boundary_overrides = boundary_overrides or {}

    with fitz.open(pdf_path) as pdf:
        # De bron-PDF blijft leidend. We maskeren geen herhaalde kop- of
        # voetteksten, omdat daarin ook vraagcijfers, examencodes of
        # inhoudelijke annotaties kunnen staan.
        # Correctievoorschriften bevatten na het beoordelingsmodel vaak nog
        # administratieve instructies en bronvermeldingen. Die horen niet bij
        # het antwoord van de laatste examenvraag. Als zo'n afsluitende sectie
        # herkenbaar is, eindigt het laatste CV-fragment op de pagina ervoor.
        # Gebruik exact dezelfde herkenning als de API voor de vraagstarts.
        # Zo kan stap 8 geen andere paginagrens hanteren dan stap 7 en wordt
        # een verwijzing in de inhoudsopgave niet aangezien voor de echte
        # administratieve slotsectie.
        cv_last_content_page = (
            cv_content_end_page(pdf)
            if document_type == "correctievoorschrift"
            else pdf.page_count - 1
        )
        # Verwijder alleen oude gegenereerde PNG's in deze eigen werkmap.
        # Bronbestanden staan elders en worden nooit gewijzigd of verwijderd.
        for old_file in destination.glob("question-*.png"):
            # Een andere cleanup of externe bestandscontrole kan het bestand
            # sinds glob() al hebben verwijderd. Dat is geen workflowfout.
            old_file.unlink(missing_ok=True)

        for index, start in enumerate(starts):
            next_start = starts[index + 1] if index + 1 < len(starts) else None
            first_page = int(start["page_index"])
            last_page = int(next_start["page_index"]) if next_start else (
                cv_last_content_page
            )
            segments = []
            extracted_text_parts: list[str] = []
            bold_text_parts: list[str] = []

            # Een CV-vraagstart mag nooit buiten het afgebakende
            # beoordelingsmodel vallen. Als een start door een verouderde
            # review of een afwijkende slotsectie toch ná de laatste
            # inhoudspagina staat, stop dan met een gerichte validatiefout.
            # Zo bereikt een lege lijst nooit de afbeeldingsstitcher.
            if first_page > last_page:
                raise ValueError(
                    f"CV-vraag {start['question_number']} begint na de laatste "
                    "pagina van het beoordelingsmodel. Controleer de vraagstart "
                    "en de grens van de administratieve slotsectie."
                )

            for page_index in range(first_page, last_page + 1):
                page = pdf[page_index]
                page_rect = page.rect
                override = boundary_overrides.get(int(start["question_number"]), {})
                y0 = float(start["pdf_bbox"][1]) - margin_points if page_index == first_page else 0.0
                y1 = (float(next_start["pdf_bbox"][1]) - margin_points
                      if next_start and page_index == last_page else page_rect.height)
                # Neem de volledige ruimte tussen twee goedgekeurde
                # hoofdvraagstarts op. Een tweede automatische witregel- of
                # kaderheuristiek mag de vraag hier niet alsnog afkappen:
                # zulke witregels kunnen midden in een meerregelige vraag,
                # antwoordoptie of afbeelding voorkomen. Voor de opgaven is
                # de visueel gecontroleerde selectie uit stap 3 leidend; voor
                # andere documenten blijft de volgende goedgekeurde vraagstart
                # de veilige bovengrens. De docent kan die grens daarna zelf
                # verfijnen in de documentgerichte fragmentreview.
                if page_index == first_page and override.get("start_y") is not None:
                    y0 = float(override["start_y"])
                if page_index == last_page and override.get("end_y") is not None:
                    y1 = float(override["end_y"])
                # Bescherm tegen negatieve/lege uitsneden bij afwijkende PDF-layouts.
                y0 = max(0.0, min(y0, page_rect.height))
                y1 = max(y0 + 1.0, min(y1, page_rect.height))
                clip = fitz.Rect(0, y0, page_rect.width, y1)
                # De tekstlaag is uitsluitend een hulpmiddel voor voorstellen.
                # De reviewinterface toont altijd de bijbehorende PDF-afbeelding;
                # tekstherkenning alleen is nooit voldoende om goed te keuren.
                # Alleen bij de opgaven gebruiken we de aanvullende
                # herkenning van subscript en superscript voor antwoordopties.
                # Stap 8 (CV-fragmenten) blijft exact de bestaande, gewone
                # PDF-tekstextractie gebruiken; de CV-verwerking wordt hiermee
                # dus niet gewijzigd.
                if document_type == "opgaven":
                    page_text = _scripted_pdf_text(page, clip)
                else:
                    page_text = page.get_text("text", clip=clip).strip()
                if page_text:
                    extracted_text_parts.append(page_text)
                if document_type == "opgaven":
                    bold_page_text = _scripted_pdf_bold_text(page, clip)
                    if bold_page_text:
                        bold_text_parts.append(bold_page_text)
                pixmap = page.get_pixmap(matrix=fitz.Matrix(render_scale, render_scale),
                                          clip=clip, alpha=False, annots=True)
                filename = f"question-{index + 1:02d}-{start['question_number']:02d}-page-{page_index + 1:03d}.png"
                target = destination / filename
                pixmap.save(target)
                rendered_height = pixmap.height
                # Verwijder uitsluitend lege pixels aan de onderkant van een
                # automatisch bepaald fragment. De bovenrand blijft exact op
                # de goedgekeurde vraagstart staan: die kan bewust een kop,
                # contextregel of andere betekenisvolle inhoud bevatten.
                #
                # Een handmatig ingestelde eindgrens is expliciet door de
                # gebruiker gekozen en blijft daarom pixel-voor-pixel intact.
                # Automatische fragmenten worden wél opgeschoond, ook wanneer
                # de volgende vraag op dezelfde pagina begint. Zo verdwijnt
                # de grote lege strook die anders in vraag- en CV-fragmenten
                # terechtkomt, zonder interne witruimte aan te tasten.
                if override.get("end_y") is None:
                    with Image.open(target) as rendered_image:
                        trimmed_image, removed_bottom = trim_bottom_whitespace(
                            rendered_image
                        )
                    if removed_bottom:
                        trimmed_image.save(target, format="PNG", optimize=True)
                        # Vertaal alleen de verwijderde onderrijen terug naar
                        # PDF-punten. De startcoördinaat blijft ongewijzigd.
                        scale_y = pixmap.height / clip.height
                        clip = fitz.Rect(
                            clip.x0, clip.y0, clip.x1,
                            clip.y1 - removed_bottom / scale_y,
                        )
                    rendered_height = trimmed_image.height
                    trimmed_image.close()
                segments.append({
                    "page_index": page_index,
                    "page_number": page_index + 1,
                    "filename": filename,
                    "url": f"/api/question-fragment-images/{target.parent.parent.parent.name}/{document_type}/{filename}",
                    "pdf_clip": [round(clip.x0, 2), round(clip.y0, 2),
                                 round(clip.x1, 2), round(clip.y1, 2)],
                    # Bewaar de pixelhoogte vóór het stitchen. Die is nodig
                    # om sleepbewegingen op één samengestelde CV-afbeelding
                    # terug te rekenen naar de eerste en laatste PDF-pagina.
                    "render_height": rendered_height,
                })

            # Het correctievoorschrift wordt per vraag als één verticale
            # afbeelding samengesteld. De bronpaginadelen blijven als interne
            # afgeleiden bestaan voor herleidbaarheid en foutopsporing.
            if document_type == "correctievoorschrift":
                source_segments = list(segments)
                stitched_filename = f"question-{index + 1:02d}-{start['question_number']:02d}-stitched.png"
                stitched_path = destination / stitched_filename
                _stitch_vertical([destination / segment["filename"] for segment in source_segments], stitched_path)
                segments = [{
                    "page_index": first_page,
                    "page_number": first_page + 1,
                    "page_range": [first_page + 1, last_page + 1],
                    "filename": stitched_filename,
                    "url": f"/api/question-fragment-images/{destination.parent.parent.name}/{document_type}/{stitched_filename}",
                    "boundary_info": {
                        "start_clip": source_segments[0]["pdf_clip"],
                        "end_clip": source_segments[-1]["pdf_clip"],
                        "first_height": source_segments[0]["render_height"],
                        "last_height": source_segments[-1]["render_height"],
                        "total_height": sum(item["render_height"] for item in source_segments) + 24 * (len(source_segments) - 1),
                    },
                }]
            else:
                source_segments = list(segments)

            proposals.append({
                "question_number": int(start["question_number"]),
                "start_id": start["id"],
                "first_page": first_page + 1,
                "last_page": last_page + 1,
                "segments": segments,
                "source_segments": source_segments if document_type == "correctievoorschrift" else None,
                "stitched": document_type == "correctievoorschrift",
                "extracted_text": "\n".join(extracted_text_parts),
                "bold_text": "\n".join(bold_text_parts),
                "reviewed": False,
            })

    return {"question_count": len(proposals), "questions": proposals,
            "render_scale": render_scale, "margin_points": margin_points}
