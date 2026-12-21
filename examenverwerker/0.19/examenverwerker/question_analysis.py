"""Voorstellen voor vraagtype, maximumscore en meerkeuzeopties.

Deze module haalt signalen uit de tekstlaag van de PDF-fragmenten, maar doet
geen definitieve inhoudelijke classificatie. De vraagafbeelding blijft in de
reviewinterface zichtbaar en de gebruiker moet iedere vraag expliciet
controleren. Bij onvoldoende aanwijzingen blijft een veld leeg/onbekend.
"""
from __future__ import annotations

import base64
import io
import re
from pathlib import Path
from statistics import median
from typing import Any

from PIL import Image

# Alleen opties aan het begin van een tekstregel tellen mee. Een letter A-F
# midden in lopende tekst mag niet als antwoordoptie worden geïnterpreteerd.
OPTION_LINE = re.compile(r"^\s*([A-F])\s*[.)]\s+(.+?)\s*$", re.IGNORECASE)
# Puntennotaties verschillen tussen examens. De regex vangt expliciete
# vermeldingen, maar gokt niet wanneer het examen geen puntenaantal toont.
POINT_PATTERNS = (
    re.compile(r"\b(?:maximaal|max\.?|maximumscore)\s*(\d{1,2})\s*(?:punt(?:en)?|p)?\b", re.IGNORECASE),
    re.compile(r"\b(\d{1,2})\s*(?:punt(?:en)?|p)\b", re.IGNORECASE),
)


def _normalise_lines(text: str) -> list[str]:
    """Normaliseer PDF-tekstregels zonder de zichtbare volgorde te wijzigen."""
    return [line.strip() for line in text.replace("\r", "\n").split("\n") if line.strip()]



# Detecteer ook ongemarkeerde, semantisch gepaarde alternatieven (zoals "wel een
# conclusie" versus "geen conclusie"). We zoeken in deze formulering naar het
# gedeelde kernbegrip, niet naar de volledige tekst die na de tweede optie
# toevallig nog in de vraagzin staat (bijvoorbeeld "kan zijn uit tabel 1").
# Zo worden antwoordopties niet vervuild door het vervolg van de opdracht.
BINARY_PAIR_PATTERNS = (
    re.compile(r"\bwel\s+(?:een\s+)?(?P<term>[\w-]+)\s+of\s+geen\s+(?P=term)\b", re.IGNORECASE),
    re.compile(r"\bgeen\s+(?:een\s+)?(?P<term>[\w-]+)\s+of\s+wel\s+(?P=term)\b", re.IGNORECASE),
    re.compile(r"\bja\s+(?:of\s+)?nee\b", re.IGNORECASE),
    re.compile(r"\b(?:juist\s+(?:of\s+)?onjuist|waar\s+(?:of\s+)?niet waar)\b", re.IGNORECASE),
)


def _is_repeated_binary_judgement(text: str) -> bool:
    """Herken opdrachten waarbij meerdere uitspraken apart beoordeeld worden.

    'Juist/onjuist' is hier de antwoordvorm per uitspraak, niet een keuze
    tussen twee antwoordopties voor de hele vraag. Nummering, een instructie
    om achter iedere uitspraak een oordeel te noteren en de binaire
    antwoordvorm moeten samen voorkomen.
    """
    compact = re.sub(r"\s+", " ", str(text).casefold()).strip()
    has_numbered_statements = bool(re.search(
        r"\b(?:nummers?|uitspraken?)\b.{0,100}\b(?:onder elkaar|genummerd|afzonderlijk|ieder|elke)\b",
        compact,
    ))
    has_per_statement_instruction = bool(re.search(
        r"\b(?:erachter|achter iedere uitspraak|per uitspraak|bij iedere uitspraak|achter elk nummer)\b",
        compact,
    ))
    has_binary_judgement = bool(re.search(
        r"\b(?:juist\s+(?:of|/)\s+onjuist|waar\s+(?:of|/)\s+niet waar)\b",
        compact,
    ))
    return has_numbered_statements and has_per_statement_instruction and has_binary_judgement


def _is_numbered_classification_instruction(text: str) -> bool:
    """Herken een instructie om genummerde kenmerken elk te classificeren.

    Deze vorm komt voor bij opdrachten waarbij leerlingen per nummer één
    antwoordcategorie moeten noteren. De categorieën zelf kunnen op een andere
    plaats in de zin staan of typografisch benadrukt zijn. De helper wordt ook
    gebruikt om lokale OCR te starten als de PDF-tekstlaag de categorieën mist.
    """
    compact = re.sub(r"\s+", " ", str(text or "").casefold()).strip()
    has_numbered_items = bool(re.search(
        r"\b(?:nummers?|per\s+(?:nummer|item|kenmerk)|"
        r"(?:elk|ieder)\s+(?:nummer|kenmerk|volume|gevolg|niveau))\b",
        compact,
    ))
    has_per_item_instruction = bool(re.search(
        r"\b(?:noteer|schrijf|vermeld|geef|zet)\b"
        r".{0,180}\b(?:erachter|achter|per\s+(?:nummer|item|kenmerk))\b",
        compact,
    ))
    return has_numbered_items and has_per_item_instruction


def detect_unlabelled_binary_options(text: str) -> list[dict[str, str]]:
    """Voorstel voor twee niet-lettergemarkeerde antwoordalternatieven.

    Het paar wordt als A/B gepresenteerd om het in de bestaande editor te
    kunnen corrigeren. Deze helper kent geen inhoudelijk juist antwoord toe.
    """
    if _is_repeated_binary_judgement(text):
        return []
    compact = re.sub(r"\s+", " ", text).strip()
    for pattern in BINARY_PAIR_PATTERNS[:2]:
        match = pattern.search(compact)
        if match:
            # Houd alleen het gemeenschappelijke kernbegrip over. Tekst die
            # na het tweede begrip volgt (zoals "kan zijn uit de resultaten")
            # hoort bij de opdracht, niet bij het antwoordalternatief.
            term = match.group("term").strip()
            if term:
                article = "een " if re.search(r"\bwel\s+een\s+" + re.escape(term), compact, re.IGNORECASE) else ""
                return [{"letter":"A", "text":"wel " + article + term}, {"letter":"B", "text":"geen " + term}]
    if BINARY_PAIR_PATTERNS[2].search(compact):
        return [{"letter":"A", "text":"ja"}, {"letter":"B", "text":"nee"}]
    if BINARY_PAIR_PATTERNS[3].search(compact):
        return [{"letter":"A", "text":"juist"}, {"letter":"B", "text":"onjuist"}]
    return []


def _detect_stacked_fraction_options(lines: list[str]) -> list[dict[str, str]]:
    """Herken meerkeuzeopties waarvan breuken verticaal zijn geëxtraheerd.

    In examen-PDF's staan teller en noemer vaak boven en onder een horizontale
    breukstreep. De PDF-tekstlaag levert dan bijvoorbeeld A, 1, 4, B, 1, 3
    als afzonderlijke regels. Behandel dit alleen als breukopties wanneer
    minimaal twee opeenvolgende labels vanaf A aanwezig zijn én ieder
    labelblok precies twee geldige teller/noemer-getallen bevat.
    """
    label_pattern = re.compile(r"^\s*([A-F])(?:[.)])?(?:\s+(\d{1,2}))?\s*$", re.IGNORECASE)
    labels: list[tuple[str, int, str | None]] = []
    for index, line in enumerate(lines):
        match = label_pattern.fullmatch(line)
        if match:
            labels.append((match.group(1).upper(), index, match.group(2)))

    if len(labels) < 2:
        return []
    expected = list("ABCDEF")[:len(labels)]
    if [item[0] for item in labels] != expected:
        return []

    options: list[dict[str, str]] = []
    for position, (letter, line_index, inline_numerator) in enumerate(labels):
        block_end = labels[position + 1][1] if position + 1 < len(labels) else len(lines)
        values = ([inline_numerator] if inline_numerator is not None else [])
        values.extend(
            line.strip() for line in lines[line_index + 1:block_end]
            if re.fullmatch(r"\d{1,2}", line.strip())
        )
        other_content = [
            line.strip() for line in lines[line_index + 1:block_end]
            if line.strip() and not re.fullmatch(r"\d{1,2}", line.strip())
        ]
        if other_content or len(values) != 2:
            return []
        try:
            numerator, denominator = (int(value) for value in values)
        except (TypeError, ValueError):
            return []
        if denominator <= 0 or numerator < 0 or numerator >= denominator:
            return []
        options.append({"letter": letter, "text": f"{numerator}/{denominator}"})
    return options


def detect_options(text: str) -> list[dict[str, str]]:
    """Herken MC-labels of expliciete gesloten antwoordcategorieën.

    Meerkeuze-inhoud blijft in de originele vraagafbeelding. Bij echte
    opeenvolgende letteropties (zoals een tabel met A-F-combinaties) winnen
    de labels van een gesloten schaal die ook in de vraagtekst genoemd wordt.
    """
    normalised = str(text or "").replace("\r", "\n")
    lines = _normalise_lines(normalised)
    found: set[str] = set()
    for line in lines:
        match = re.fullmatch(r"\s*([A-Z])(?:[.)])?\s*", line, re.IGNORECASE)
        if match:
            found.add(match.group(1).upper())
        else:
            match = re.match(r"^\s*([A-Z])(?=\s+\S|[.):])", line, re.IGNORECASE)
            if match:
                found.add(match.group(1).upper())
    marker_pattern = re.compile(r"(?<![A-Za-z0-9])(?:\(([A-Z])\)|([A-Z])\s*[.):])", re.IGNORECASE)
    for match in marker_pattern.finditer(normalised):
        found.add((match.group(1) or match.group(2)).upper())
    labels = []
    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if letter not in found:
            break
        labels.append(letter)
    if len(labels) >= 2:
        return [{"letter": letter} for letter in labels]

    # Herken daarnaast expliciete, niet-lettergemarkeerde gesloten antwoordparen.
    return detect_closed_answer_options(normalised)



# De OCR-engine wordt pas geladen wanneer de PDF-tekstlaag onvoldoende
# informatie bevat. Zo blijft de normale route snel en worden onnodige
# modelinitialisaties tijdens het openen van stap 4 voorkomen.
_OCR_ENGINE = None
_OCR_INITIALISATION_ATTEMPTED = False


def _get_ocr_engine():
    """Initialiseer RapidOCR één keer en hergebruik de engine per proces."""
    global _OCR_ENGINE, _OCR_INITIALISATION_ATTEMPTED
    if _OCR_INITIALISATION_ATTEMPTED:
        return _OCR_ENGINE

    _OCR_INITIALISATION_ATTEMPTED = True
    try:
        # RapidOCR draait lokaal. Er worden geen vraagafbeeldingen naar een
        # externe dienst verstuurd; de OCR-modellen worden lokaal uitgevoerd.
        # De actuele RapidOCR-distributie bundelt de standaardmodellen. ONNX
        # Runtime voert de herkenning lokaal op de computer van de docent uit.
        from rapidocr import RapidOCR
        _OCR_ENGINE = RapidOCR()
    except Exception:
        # OCR is een aanvullende herkenningslaag. Een ontbrekende of niet
        # laadbare OCR-installatie mag de hele examenverwerking niet blokkeren.
        _OCR_ENGINE = None
    return _OCR_ENGINE


def _ocr_image_text(image_paths: list[str | Path]) -> str:
    """Lees de zichtbare tekst uit vraagfragmentafbeeldingen met lokale OCR.

    De PDF-tekstlaag kan antwoordopties missen wanneer letters en teksten in
    aparte kolommen, losse tekstblokken of als afbeelding zijn opgeslagen.
    Daarom wordt alleen wanneer de tekstlaag onvoldoende opties oplevert ook
    de daadwerkelijke vraagafbeelding gelezen. OCR blijft een voorstel: de
    docent ziet en beoordeelt altijd het oorspronkelijke fragment in stap 4.
    """
    engine = _get_ocr_engine()
    if engine is None:
        return ""

    recognised_lines: list[str] = []
    for image_path in image_paths:
        path = Path(image_path)
        if not path.is_file():
            continue
        try:
            response = engine(str(path))
        except Exception:
            # Een beschadigd of niet-ondersteund fragment mag andere vragen
            # niet verhinderen; ga door met de volgende afbeelding.
            continue

        # RapidOCR kan een resultaatobject teruggeven terwijl er geen
        # tekst op de afbeelding is gevonden. In dat geval zijn zowel
        # `boxes` als `txts` None. Dat is een geldige lege OCR-uitkomst,
        # geen reden om de verwerking van het volledige examen af te breken.
        if response is None:
            continue

        # De actuele RapidOCR-versie retourneert een object met aparte
        # arrays voor bounding boxes en herkende tekst. Ondersteun daarnaast
        # het oudere tupleformaat (resultaat, verwerkingstijd), zodat deze
        # helper ook met eerdere releases en testdubbels blijft werken.
        if hasattr(response, "boxes") and hasattr(response, "txts"):
            boxes = response.boxes
            texts = response.txts

            # RapidOCR gebruikt None wanneer er geen tekst is gedetecteerd.
            # Controleer beide arrays vóór zip(), want zip(None, None) geeft
            # een TypeError en zou anders de volledige API-aanvraag laten falen.
            if boxes is None or texts is None:
                continue

            try:
                detections = list(zip(boxes, texts))
            except TypeError:
                # Een onverwacht resultaat van de OCR-engine mag niet
                # verhinderen dat de overige afbeeldingen worden verwerkt.
                continue
        else:
            # Oudere versies geven een tuple terug waarvan het eerste
            # element de detecties bevat. Een lege of None-uitkomst betekent
            # simpelweg dat op deze afbeelding geen tekst is gevonden.
            detections = response[0] if isinstance(response, tuple) and response else response
            if detections is None:
                continue
            try:
                detections = list(detections)
            except TypeError:
                # Negeer een afwijkend OCR-resultaat en ga door met de
                # volgende afbeelding in plaats van een serverfout te geven.
                continue

        if not detections:
            continue

        entries: list[dict[str, float | str]] = []
        for detection in detections:
            if not isinstance(detection, (list, tuple)) or len(detection) < 2:
                continue
            box, detected_text = detection[0], str(detection[1]).strip()
            if not detected_text:
                continue
            try:
                points = box.tolist() if hasattr(box, "tolist") else box
                x_values = [float(point[0]) for point in points]
                y_values = [float(point[1]) for point in points]
            except (TypeError, ValueError, IndexError):
                # Bij een afwijkend OCR-resultaat behouden we de tekst, maar
                # gebruiken we de oorspronkelijke herkenningsvolgorde.
                entries.append({"x": float(len(entries)), "y": float(len(entries)),
                                "height": 1.0, "text": detected_text})
                continue
            entries.append({
                "x": min(x_values),
                "y": (min(y_values) + max(y_values)) / 2,
                "height": max(1.0, max(y_values) - min(y_values)),
                "text": detected_text,
            })

        if not entries:
            continue

        # Ordeneer OCR-fragmenten op visuele leesvolgorde. Antwoordletters en
        # antwoordteksten staan in sommige examens in aparte kolommen; door
        # eerst op regelhoogte en daarna op x-positie te sorteren, komen die
        # onderdelen weer op dezelfde tekstregel terecht.
        line_tolerance = max(5.0, median(float(item["height"]) for item in entries) * 0.65)
        entries.sort(key=lambda item: (float(item["y"]), float(item["x"])))
        lines: list[dict[str, Any]] = []
        for entry in entries:
            matching_line = next(
                (line for line in reversed(lines)
                 if abs(float(line["y"]) - float(entry["y"])) <= line_tolerance),
                None,
            )
            if matching_line is None:
                lines.append({"y": float(entry["y"]), "items": [entry]})
            else:
                matching_line["items"].append(entry)
                matching_line["y"] = sum(float(item["y"]) for item in matching_line["items"]) / len(matching_line["items"])

        for line in lines:
            line["items"].sort(key=lambda item: float(item["x"]))
            recognised_lines.append(" ".join(str(item["text"]) for item in line["items"]))

    return "\n".join(recognised_lines)

def detect_closed_answer_number_range(text: str) -> str | None:
    """Herken het nummerbereik van de genummerde onderdelen van een gesloten vraag.

    Alleen expliciete verwijzingen naar onderdelen/nummers of een reeks
    afzonderlijk genummerde regels tellen als bewijs. Het nummer van de
    examenvraag, figuurnummers en jaartallen worden niet als antwoordbereik
    gebruikt. Als geen reeks aantoonbaar is, geeft de aanroeper 1-1 als
    verplichte standaardwaarde.
    """
    raw = str(text or "").replace("\u00a0", " ")
    if not raw.strip():
        return None

    range_pattern = re.compile(
        r"\b(?:de\s+)?(?:nummers?|onderdelen|stellingen|uitspraken|regels|"
        r"zinnen|items|kenmerken|vakken|plaatsen|invulvakken)\s*"
        r"(?:van\s*)?(\d{1,3})\s*"
        r"(?:t\s*/\s*m|tot\s+en\s+met|tot|[-–—])\s*"
        r"(\d{1,3})\b",
        re.IGNORECASE,
    )
    for match in range_pattern.finditer(raw):
        first, last = map(int, match.groups())
        if 1 <= first <= last <= 999:
            return f"{first}-{last}"

    # In veel examenopgaven worden de antwoordonderdelen expliciet als losse
    # nummers opgesomd, bijvoorbeeld: "Schrijf de nummers 1, 2 en 3 onder
    # elkaar." Deze lijst staat vaak op één PDF-tekstregel en wordt daardoor
    # niet gevonden door de bestaande herkenning van afzonderlijk genummerde
    # regels. Lees alleen een lijst die direct volgt op een expliciet woord
    # voor de antwoordonderdelen; willekeurige getallen, jaartallen en
    # figuurnummers tellen zo niet mee.
    explicit_item_list_pattern = re.compile(
        r"\b(?:de\s+)?(?:nummers?|onderdelen?|stellingen?|uitspraken?|regels?|"
        r"zinnen?|items?|kenmerken?|vakken?|plaatsen?|invulvakken?)\b"
        r"\s*(?:(?:zijn\s*:?\s*|:\s*))?"
        r"(?P<numbers>(?<!\d)\d{1,3}(?!\d)(?:(?:\s*[,;]\s*(?:(?:en|of)\s*)?|\s+(?:en|of)\s+)(?<!\d)\d{1,3}(?!\d))*)"
        r"(?!\s*(?:t\s*/\s*m|tot(?:\s+en\s+met)?|[-–—])|(?:\s*[,;]\s*(?:(?:en|of)\s*)?|\s+(?:en|of)\s+)\d)",
        re.IGNORECASE,
    )
    for match in explicit_item_list_pattern.finditer(raw):
        numbers = [
            int(value)
            for value in re.findall(r"\d{1,3}", match.group("numbers"))
        ]
        if not numbers or any(number < 1 or number > 999 for number in numbers):
            continue

        # PDF-extractie kan hetzelfde nummer tweemaal achter elkaar leveren
        # wanneer het uit losse tekstblokken komt. Verwijder uitsluitend
        # direct opeenvolgende duplicaten; een herhaalde nummering elders
        # maakt de reeks juist onzeker.
        unique_numbers: list[int] = []
        for number in numbers:
            if not unique_numbers or unique_numbers[-1] != number:
                unique_numbers.append(number)
        ordered_numbers = sorted(set(unique_numbers))
        if (
            len(ordered_numbers) == len(unique_numbers)
            and all(
                current == previous + 1
                for previous, current in zip(ordered_numbers, ordered_numbers[1:])
            )
        ):
            return f"{ordered_numbers[0]}-{ordered_numbers[-1]}"

    single_item_pattern = re.compile(
        r"\b(?:(?:bij|voor|achter)\s+(?:het\s+)?"
        r"(?:nummer|onderdeel|stelling|uitspraak|regel|zin|item|kenmerk|vak)\s+"
        r"|(?:het\s+)?(?:nummer|onderdeel|stelling|uitspraak|regel|zin|item|kenmerk|vak)\s+)"
        r"(\d{1,3})\b",
        re.IGNORECASE,
    )
    single_items = [
        int(match.group(1))
        for match in single_item_pattern.finditer(raw)
        if 1 <= int(match.group(1)) <= 999
    ]
    if single_items:
        # Een expliciet enkelvoudig onderdeel blijft een enkel nummer; meerdere
        # expliciete onderdeelverwijzingen vormen alleen een bereik als ze
        # aantoonbaar aaneengesloten zijn.
        unique = sorted(set(single_items))
        if len(unique) == 1:
            return f"{unique[0]}-{unique[0]}"
        if unique == list(range(unique[0], unique[-1] + 1)):
            return f"{unique[0]}-{unique[-1]}"

    numbered_lines: list[int] = []
    line_pattern = re.compile(
        r"^\s*(?:\((\d{1,3})\)|\[(\d{1,3})\]|"
        r"(\d{1,3})[.):])\s+\S"
    )
    for line in raw.splitlines():
        match = line_pattern.match(line)
        if match:
            number = next(int(value) for value in match.groups() if value is not None)
            if 1 <= number <= 999:
                numbered_lines.append(number)

    # De PDF-tekstlaag kan dezelfde regel meerdere keren leveren via losse
    # tekstblokken. Dedupliceer die eerst, maar behoud de leesvolgorde.
    unique_lines: list[int] = []
    for number in numbered_lines:
        if not unique_lines or unique_lines[-1] != number:
            unique_lines.append(number)
    for start_index, first in enumerate(unique_lines):
        sequence = [first]
        for number in unique_lines[start_index + 1:]:
            if number == sequence[-1] + 1:
                sequence.append(number)
            elif number > sequence[-1] + 1:
                break
        if len(sequence) >= 2:
            return f"{sequence[0]}-{sequence[-1]}"
    return None


def detect_closed_answer_form(text: str) -> str | None:
    """Benoem de concrete gesloten antwoordvorm die in de vraag wordt genoemd.

    Dit is aanvullende informatie naast het algemene vraagtype 'gesloten'.
    De functie doet geen uitspraak over welk antwoord inhoudelijk juist is;
    zij benoemt uitsluitend de antwoordcategorieën die de vraag zelf noemt.
    """
    lowered = re.sub(r"\s+", " ", text.casefold())
    detected_options = detect_closed_answer_options(lowered)
    if len(detected_options) >= 2:
        return " / ".join(option["text"] for option in detected_options)
    # Benoem ook semantisch gepaarde alternatieven met een gedeeld begrip,
    # zodat de interface niet alleen "gesloten" maar ook de vorm benoemt.
    shared_term_pair = re.search(
        r"\bwel\s+(?P<article>een\s+)?(?P<term>[\w-]+)\s+of\s+geen\s+(?P=term)\b"
        r"|\bgeen\s+(?P<term_alt>[\w-]+)\s+of\s+wel\s+(?P=term_alt)\b",
        lowered,
    )
    if shared_term_pair:
        term = shared_term_pair.group("term") or shared_term_pair.group("term_alt")
        article = shared_term_pair.group("article") or ""
        return f"wel {article}{term} / geen {term}"
    forms = (
        (r"juist\s*(?:/|of)\s*onjuist|waar\s*(?:/|of)\s*niet waar", "juist / onjuist"),
        (r"wel\s*(?:/|of)\s*niet", "wel / niet"),
        (r"wel\s*(?:/|of)\s*geen", "wel / geen"),
        (r"hoger\s*(?:,|/|of en)\s*gelijk\s*(?:,|/|of en)\s*lager|hoger,? gelijk(?: aan)?,? of lager", "hoger / gelijk / lager"),
        (r"lager\s*(?:,|/|of en)\s*gelijk\s*(?:,|/|of en)\s*hoger", "lager / gelijk / hoger"),
        (r"meer\s*(?:,|/|of en)\s*(?:evenveel|gelijk)\s*(?:,|/|of en)\s*minder", "meer / gelijk / minder"),
        (r"groter\s*(?:,|/|of en)\s*gelijk\s*(?:,|/|of en)\s*kleiner", "groter / gelijk / kleiner"),
        (r"toegenomen\s*(?:,|/|of en)\s*gelijk gebleven\s*(?:,|/|of en)\s*afgenomen", "toegenomen / gelijk gebleven / afgenomen"),
        (r"meer\s*(?:/|of)\s*minder", "meer / minder"),
        (r"ja\s*(?:/|of)\s*nee", "ja / nee"),
        (r"juist\s*(?:/|of)\s*onjuist", "juist / onjuist"),
    )
    for pattern, label in forms:
        if re.search(pattern, lowered):
            return label
    return None



def _detect_classification_answer_options(text: str) -> list[dict[str, str]]:
    """Herken twee expliciete categorieën bij een genummerde indeelopdracht.

    Sommige gesloten biologievragen vragen niet om A/B of juist/onjuist,
    maar om kenmerken achter een nummer in een van twee categorieën in te
    delen. Een categorie kan uit een bijvoeglijk naamwoord plus een gedeeld
    zelfstandig naamwoord bestaan, zoals 'geslachtelijke voortplanting' en
    'ongeslachtelijke voortplanting'. Alleen de expliciete instructie om de
    categorie achter een nummer te noteren, in combinatie met 'bij ... hoort',
    wordt als gesloten antwoordvorm behandeld.
    """
    compact = re.sub(r"\s+", " ", text.casefold()).strip()
    instruction = re.search(
        r"\b(?:noteer|schrijf|vermeld|geef|zet)\b"
        r".{0,140}\b(?:erachter|achter|aan|per\s+(?:nummer|item|kenmerk))\b",
        compact,
        re.IGNORECASE,
    )
    if not instruction:
        return []

    # Drie antwoordcategorieën kunnen grammaticaal over één zin verdeeld
    # staan. In de longinhoud-opdracht worden volumes bijvoorbeeld groter,
    # kleiner of gelijk gebleven. Herken dit alleen bij een genummerde
    # opdracht die expliciet vraagt het oordeel achter ieder nummer te noteren.
    if _is_numbered_classification_instruction(compact):
        direction_change = re.search(r"\b(?:laten\s+)?stijgen\b.{0,120}\b(?:laten\s+)?dalen\b", compact, re.IGNORECASE)
        if direction_change:
            return [{"letter": "A", "text": "stijgen"}, {"letter": "B", "text": "dalen"}]

        volume_change = re.search(
            r"\bgroter\b.{0,180}\bkleiner\b.{0,220}"
            r"\bgelijk\b\s+(?:is\s+)?gebleven\b",
            compact,
            re.IGNORECASE,
        )
        if volume_change:
            return [
                {"letter": "A", "text": "groter"},
                {"letter": "B", "text": "kleiner"},
                {"letter": "C", "text": "gelijk gebleven"},
            ]

        # PDF-tekstextractie kan een samengesteld label als
        # "molecuul-, cel-, orgaan- of organisme-niveau" opleveren.
        # De prefixen delen dan één achtervoegsel. Herstel ieder volledig
        # label; de vier niveaus worden geen willekeurige losse woorden.
        shared_suffix_patterns = (
            re.compile(
                r"\b(?P<chain>[\w]+-\s*(?:,\s*[\w]+-\s*){1,4}"
                r"(?:of|en)\s+[\w]+)\s*-\s*(?P<suffix>[\w]+)\b",
                re.IGNORECASE,
            ),
            re.compile(
                r"\b(?P<chain>[\w]+-\s*(?:of|en)\s+[\w]+)"
                r"\s*-\s*(?P<suffix>[\w]+)\b",
                re.IGNORECASE,
            ),
        )
        for pattern in shared_suffix_patterns:
            match = pattern.search(compact)
            if not match:
                continue
            parts = re.split(r"\s*,\s*|\s+(?:of|en)\s+", match.group("chain"))
            labels = [
                f"{part.strip().rstrip('-')}-{match.group('suffix')}"
                for part in parts
                if part.strip().rstrip("- ")
            ]
            if 2 <= len(labels) <= 6:
                return [
                    {"letter": chr(65 + index), "text": label}
                    for index, label in enumerate(labels)
                ]

    relation = r"(?:hoort|horen|past|passen|behoort|behoren|thuishoort|thuishoren)"
    shared_head = re.search(
        rf"\b(?:bij|tot)\s+(?:de|het|een)?\s*(?!de\b|het\b|een\b)(?P<first>[\w-]+)"
        rf"\s+of\s+(?:(?:bij|tot)\s+)?(?:de|het|een)?\s*(?!de\b|het\b|een\b)"
        rf"(?P<second>[\w-]+)\s+(?P<shared>[\w-]+)\s+{relation}\b",
        compact,
        re.IGNORECASE,
    )
    if shared_head:
        first = f"{shared_head.group('first')} {shared_head.group('shared')}"
        second = f"{shared_head.group('second')} {shared_head.group('shared')}"
        return [
            {"letter": "A", "text": first},
            {"letter": "B", "text": second},
        ]

    direct_pair = re.search(
        rf"\b(?:bij|tot)\s+(?:de|het|een)?\s*(?!de\b|het\b|een\b)(?P<first>[\w-]+)"
        rf"\s+of\s+(?:(?:bij|tot)\s+)?(?:de|het|een)?\s*(?!de\b|het\b|een\b)"
        rf"(?P<second>[\w-]+)\s+{relation}\b",
        compact,
        re.IGNORECASE,
    )
    if direct_pair:
        return [
            {"letter": "A", "text": direct_pair.group("first")},
            {"letter": "B", "text": direct_pair.group("second")},
        ]
    return []


def detect_closed_answer_options(text: str) -> list[dict[str, str]]:
    """Herken de antwoordalternatieven van een gesloten vraag.

    De functie levert uitsluitend kandidaat-alternatieven op; zij bepaalt niet
    welk alternatief juist is. De lijst is bewust niet beperkt tot twee opties.
    Eerst worden veelvoorkomende antwoordschalen herkend. Daarna volgt een
    generieke herkenning van paren in de vorm 'wel [begrip] / geen [begrip]'.
    De docent blijft verantwoordelijk voor de visuele controle.
    """
    if _is_repeated_binary_judgement(text):
        return []
    compact = re.sub(r"\s+", " ", text.casefold()).strip()
    # "Wel / niet" is een gesloten antwoordvorm, geen A/B-keuzelijst.
    # Het label blijft via detect_closed_answer_form() beschikbaar; lege
    # optiekaarten zouden hier alleen een kunstmatige letterindeling tonen.
    if re.search(r"\bwel\s*(?:/|,?\s+of\s+)\s*niet\b", compact, re.IGNORECASE):
        return []
    # Bewaar het woord dat daadwerkelijk in de vraag staat. "Evenveel" en
    # "gelijk" zijn inhoudelijk verwant, maar het zijn verschillende
    # formuleringen; de docent moet het oorspronkelijke alternatief terugzien.
    # De vraag kan de drie termen met komma's, schuine strepen of "of" scheiden.
    more_middle_less = re.search(
        r"\bmeer\s*(?:,|/)\s*(?P<middle>evenveel|gelijk)(?:\s+aan)?"
        r"\s*(?:,|/|\s+of\s+)\s*minder"
        r"|\bmeer\s+(?P<middle_alt>evenveel|gelijk)(?:\s+aan)?\s+of\s+minder",
        compact,
        re.IGNORECASE,
    )
    if more_middle_less:
        middle = more_middle_less.group("middle") or more_middle_less.group("middle_alt")
        return [
            {"letter": "A", "text": "meer"},
            {"letter": "B", "text": middle},
            {"letter": "C", "text": "minder"},
        ]

    known_forms = (
        (("juist", "onjuist"), r"juist\s*(?:/|,?\s+of\s+)\s*onjuist"),
        (("waar", "niet waar"), r"waar\s*(?:/|,?\s+of\s+)\s*niet waar"),
        (("ja", "nee"), r"ja\s*(?:/|,?\s+of\s+)\s*nee"),
        (("wel", "geen"), r"wel\s*(?:/|,?\s+of\s+)\s*geen"),
        (("hoger", "gelijk", "lager"), r"hoger\s*(?:,|/)\s*gelijk(?:\s+aan)?\s*(?:,|/|\s+of\s+)\s*lager|hoger\s*,?\s*gelijk(?:\s+aan)?,?\s+of\s+lager"),
        (("lager", "gelijk", "hoger"), r"lager\s*(?:,|/)\s*gelijk(?:\s+aan)?\s*(?:,|/|\s+of\s+)\s*hoger"),
        (("groter", "gelijk", "kleiner"), r"groter\s*(?:,|/)\s*gelijk(?:\s+aan)?\s*(?:,|/|\s+of\s+)\s*kleiner"),
        (("toegenomen", "gelijk gebleven", "afgenomen"), r"toegenomen\s*(?:,|/)\s*gelijk gebleven\s*(?:,|/|\s+of\s+)\s*afgenomen"),
        (("neemt toe", "blijft gelijk", "neemt af"), r"neemt toe\s*(?:,|/)\s*blijft gelijk\s*(?:,|/|\s+of\s+)\s*neemt af"),
        (("sneller", "even snel", "langzamer"), r"sneller\s*(?:,|/)\s*even snel\s*(?:,|/|\s+of\s+)\s*langzamer"),
        (("aanwezig", "afwezig"), r"aanwezig\s*(?:/|,?\s+of\s+)\s*afwezig"),
        (("positief", "negatief"), r"positief\s*(?:/|,?\s+of\s+)\s*negatief"),
        (("periode a", "periode b"), r"\bperiode\s+a\b.{0,100}\bperiode\s+b\b"),
        (("aangeboren", "verworven"), r"\baangeboren\b.{0,120}\bverworven\b"),
        (("stimulering (+)", "remming (−)"), r"\bstimulering\s*\(\s*\+\s*\).{0,100}\bremming\s*\(\s*[−–-]\s*\)"),
    )
    for labels, pattern in known_forms:
        if re.search(pattern, compact, re.IGNORECASE):
            return [{"letter": chr(65 + index), "text": label}
                    for index, label in enumerate(labels)]

    # Herken ook een genummerde indeelopdracht met twee categorieën die
    # hetzelfde zelfstandig naamwoord delen, zoals geslachtelijke of
    # ongeslachtelijke voortplanting. Dit zijn antwoordcategorieën, geen
    # willekeurige twee woorden uit een beschrijvende vraag.
    classification_options = _detect_classification_answer_options(compact)
    if classification_options:
        return classification_options

    # Een veelgebruikte vorm heeft een gedeeld kernbegrip: 'wel een conclusie
    # of geen conclusie'. Bewaar de volledige formulering van beide kanten.
    pair_patterns = (
        re.compile(r"\bwel\s+(?:een\s+)?(?P<term>[\w-]+)\s+of\s+geen\s+(?P=term)\b", re.IGNORECASE),
        re.compile(r"\bgeen\s+(?:een\s+)?(?P<term>[\w-]+)\s+of\s+wel\s+(?P=term)\b", re.IGNORECASE),
    )
    for pattern in pair_patterns:
        match = pattern.search(compact)
        if match:
            term = match.group("term").strip()
            article = "een " if re.search(r"\bwel\s+een\s+" + re.escape(term), compact, re.IGNORECASE) else ""
            return [{"letter": "A", "text": "wel " + article + term},
                    {"letter": "B", "text": "geen " + term}]

    # Ook een los geschreven paar of schaal met schuine strepen wordt herkend.
    # De woordenlijst voorkomt dat willekeurige zinsdelen door een schuine
    # streep als antwoordopties worden geïnterpreteerd.
    terms = r"(?:juist|onjuist|waar|niet waar|ja|nee|wel|niet|geen|meer|minder|evenveel|gelijk|hoger|lager|groter|kleiner|aanwezig|afwezig|positief|negatief)"
    slash = re.search(rf"(?<!\w)({terms})(?:\s*/\s*({terms})){{1,4}}(?!\w)", compact, re.IGNORECASE)
    if slash:
        labels = [part.strip() for part in slash.group(0).split("/")]
        return [{"letter": chr(65 + index), "text": label}
                for index, label in enumerate(labels[:6])]
    return []

def detect_question_type(text: str, options: list[dict[str, str]]) -> tuple[str, str]:
    """Bepaal een voorzichtig typevoorstel plus een leesbare reden."""
    # Normaliseer spaties rond schuine strepen. PDF-tekstextractie zet
    # bijvoorbeeld "juist / onjuist" vaak met spaties uiteen; zonder deze
    # normalisatie kan de optieherkenning A/B het vraagtype naar meerkeuze
    # trekken, terwijl de inhoud een gesloten juist/onjuist-vraag is.
    lowered = re.sub(r"\s*/\s*", "/", text.casefold())
    lowered = re.sub(r"\s+", " ", lowered)
    closed_signals = (
        ("juist of onjuist", "juist/onjuist"),
        ("juist/onjuist", "juist/onjuist"),
        ("wel of niet", "wel/niet"),
        ("wel/niet", "wel/niet"),
        ("meer of minder", "meer/minder"),
        ("meer/minder", "meer/minder"),
        ("hoger, gelijk of lager", "hoger/gelijk/lager"),
        ("hoger / gelijk / lager", "hoger/gelijk/lager"),
        ("hoger of lager", "hoger/lager"),
        ("hoger/lager", "hoger/lager"),
        ("meer, evenveel of minder", "meer/gelijk/minder"),
        ("meer, gelijk of minder", "meer/gelijk/minder"),
        ("groter, gelijk of kleiner", "groter/gelijk/kleiner"),
        ("waar of niet waar", "waar/niet waar"),
        ("ja of nee", "ja/nee"),
        ("ja/nee", "ja/nee"),
    )
    # Een volledige reeks letterlabels (A-B, A-D, A-F, ...) duidt op
    # een meerkeuzevraag, ook wanneer de vraagstam daarnaast een gesloten
    # schaal noemt (bijvoorbeeld een tabel met aangeboren/verworven keuzes).
    # Gesloten antwoordcategorieën bevatten tekst en vallen dus niet onder
    # deze voorrang.
    if len(options) >= 2 and all(not str(option.get("text") or "").strip() for option in options):
        return "meerkeuze", "Er is een aaneengesloten reeks antwoordlabels gevonden; de antwoordinhoud blijft in de bronafbeelding."

    for phrase, label in closed_signals:
        if phrase in lowered:
            return "gesloten", f"De tekst bevat de gesloten antwoordvorm {label}."

    # Een gesloten antwoordpaar met een gedeeld kernbegrip (bijvoorbeeld
    # "wel een conclusie of geen conclusie") wordt door detect_options ook
    # als twee kandidaten A/B teruggegeven. Dat zijn geen meerkeuzeopties:
    # herken deze semantische antwoordvorm vóór de algemene regel die twee
    # opties als meerkeuze classificeert.
    binary_closed_pair = re.search(
        r"\bwel\s+(?:een\s+)?(?P<term>[\w-]+)\s+of\s+geen\s+(?P=term)\b"
        r"|\bgeen\s+(?:een\s+)?(?P<term_alt>[\w-]+)\s+of\s+wel\s+(?P=term_alt)\b",
        lowered,
        re.IGNORECASE,
    )
    if binary_closed_pair:
        return "gesloten", "De tekst bevat een expliciet wel/geen-paar met hetzelfde kernbegrip."

    closed_options = detect_closed_answer_options(text)
    if len(closed_options) >= 2:
        labels = " / ".join(option["text"] for option in closed_options)
        return "gesloten", f"De tekst bevat gesloten antwoordalternatieven: {labels}."

    # Een vraag kan expliciet meerkeuze zijn zonder dat de antwoordopties als
    # losse tekstregels zijn geëxtraheerd. De vraagformulering is dan genoeg
    # voor een voorstel; het ontbreken van opties verhindert de classificatie niet.
    multiple_choice_signals = (
        "kies het juiste antwoord", "kies de juiste optie",
        "welke afbeelding", "welke grafiek", "welke tekening",
        "welk schema", "welk diagram",
        "welke van de volgende", "welke van onderstaande",
        "welke uitspraak is juist", "welke uitspraak is onjuist",
        "welke bewering is juist", "welke bewering is onjuist",
        "welke combinatie is juist", "welke combinatie is correct",
        "welke volgorde is juist", "wat is de juiste volgorde",
        "wat is het juiste antwoord", "welk antwoord is juist",
        "welke optie is juist", "welke letter hoort",
    )
    if len(options) >= 2 or any(signal in lowered for signal in multiple_choice_signals):
        reason = ("Er is een aaneengesloten reeks van minimaal twee antwoordopties gevonden."
                  if len(options) >= 2 else
                  "De vraagformulering wijst op een meerkeuzevraag; opties hoeven niet herkend te zijn.")
        return "meerkeuze", reason
    if options:
        return "onbekend", "Er zijn enkele optieachtige regels gevonden, maar geen volledige herkenbare set."
    return "open", "Geen herkenbare meerkeuzeopties of gesloten antwoordvorm gevonden; controleer de afbeelding."


def detect_max_points(text: str) -> tuple[int | None, str]:
    """Lees een expliciet puntenaantal als voorstel; leid het niet af uit tekst."""
    for pattern in POINT_PATTERNS:
        matches = [int(match.group(1)) for match in pattern.finditer(text)]
        # Alleen één eenduidige scorewaarde wordt voorgesteld. Meerdere
        # verschillende getallen kunnen bij subvragen horen en blijven leeg.
        unique = sorted(set(matches))
        if len(unique) == 1 and 0 <= unique[0] <= 20:
            return unique[0], "Expliciete puntenvermelding in het vraagfragment."
        if len(unique) > 1:
            return None, "Meerdere mogelijke puntenaantallen gevonden; handmatige controle nodig."
    return None, "Geen eenduidige puntenvermelding in het vraagfragment gevonden."


def _should_run_option_ocr(text: str, options: list[dict[str, str]]) -> bool:
    """Bepaal of OCR waarschijnlijk extra antwoordopties kan opleveren.

    Een herkende reeks van minimaal twee opeenvolgende opties hoeft niet
    opnieuw door OCR. Bij een onvolledige PDF-tekstlaag is OCR wel zinvol
    wanneer er antwoordlabels of een expliciete meerkeuzeformulering staan.
    Een volledig lege tekstlaag kan wijzen op een gescand fragment en krijgt
    daarom eveneens een OCR-poging.
    """
    if len(options) >= 2:
        return False
    if not text.strip():
        return True

    # Bij genummerde classificatievragen staan de categorieën soms vetgedrukt
    # of als afzonderlijke PDF-spans. Als de tekstlaag ze niet heeft opgeleverd,
    # laat lokale OCR de zichtbare categorieën alsnog aanvullen.
    if not options and _is_numbered_classification_instruction(text):
        return True

    # Labels zonder leesteken komen voor in officiële examens (bijvoorbeeld
    # "A 9" en "B 19"). Ook een los label op een eigen regel is een aanwijzing.
    option_lines = _normalise_lines(text)
    standalone_labels = []
    for line in option_lines:
        match = re.fullmatch(r"\s*([A-Z])(?:[.)])?\s*", line, re.IGNORECASE)
        if match:
            standalone_labels.append(match.group(1).upper())
    has_standalone_option_sequence = (
        len(standalone_labels) >= 2
        and standalone_labels == list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")[:len(standalone_labels)]
    )
    has_option_label = bool(
        re.search(r"(?m)^\s*[A-Z](?:[.) :]\s*|\s+\S)", text, re.IGNORECASE)
        or has_standalone_option_sequence
    )
    has_multiple_choice_wording = any(
        phrase in text.casefold()
        for phrase in (
            "kies het juiste antwoord", "kies de juiste optie",
            "welke afbeelding", "welke grafiek", "welke tekening",
            "welk schema", "welk diagram",
            "welke van de volgende", "welke van onderstaande",
            "welke uitspraak is juist", "welke uitspraak is onjuist",
            "welke bewering is juist", "welke bewering is onjuist",
            "welke combinatie is juist", "welke combinatie is correct",
            "wat is het juiste antwoord", "welk antwoord is juist",
            "welke optie is juist",
        )
    )
    # De formulering kan een tussenzin bevatten, zoals "Welke uitspraak
    # over fotosynthese is juist?". Herken daarom ook de combinatie van
    # vraagwoord + onderwerp + beoordelingswoord; een exacte vaste frase
    # zou deze veelvoorkomende meerkeuzevraag missen.
    has_flexible_statement_wording = bool(re.search(
        r"\bwelke\s+uitspraak\b.*\b(?:is\s+)?(?:juist|onjuist|correct)\b",
        text,
        re.IGNORECASE | re.DOTALL,
    ))
    return has_option_label or has_multiple_choice_wording or has_flexible_statement_wording



def _projection_runs(active: list[bool], max_gap: int) -> list[tuple[int, int]]:
    """Groepeer actieve rijen/kolommen zolang de tussenruimte klein blijft."""
    runs: list[tuple[int, int]] = []
    start: int | None = None
    last: int | None = None
    for index, value in enumerate(active):
        if value:
            if start is None:
                start = index
            elif last is not None and index - last > max_gap + 1:
                runs.append((start, last + 1))
                start = index
            last = index
    if start is not None and last is not None:
        runs.append((start, last + 1))
    return runs


def detect_visual_answer_options(image_paths: list[str | Path]) -> list[dict[str, Any]]:
    """Stel afzonderlijke beeldopties voor vanuit de vraagfragmenten."""
    page_candidates: list[list[dict[str, Any]]] = []
    for source_index, image_path in enumerate(image_paths):
        try:
            with Image.open(image_path) as source:
                image = source.convert("RGB")
        except (OSError, ValueError):
            continue
        width, height = image.size
        if width < 160 or height < 100:
            continue
        gray = image.convert("L")
        pixels = gray.load()

        # Het bovenste deel van een vraagfragment bevat meestal de vraagtekst;
        # het onderste deel de antwoordfiguren. De marge is bewust ruim zodat
        # een figuur die direct onder de vraagzin staat niet wordt afgesneden.
        scan_top = round(height * 0.12)
        scan_bottom = round(height * 0.84)
        row_minimum = max(1, round(width * 0.001))
        active_rows = [
            sum(1 for x in range(width) if pixels[x, y] < 245) >= row_minimum
            for y in range(scan_top, scan_bottom)
        ]
        y_runs = [
            (start + scan_top, finish + scan_top)
            for start, finish in _projection_runs(active_rows, max_gap=5)
        ]
        candidates: list[dict[str, Any]] = []
        for y0, y1 in y_runs:
            band_height = y1 - y0
            if band_height < max(24, round(height * 0.035)) or band_height > height * 0.35:
                continue
            # Een enkele donkere pixel in de tussenruimte mag twee
            # naast elkaar staande antwoordfiguren niet tot één uitsnede
            # verbinden. Vereis daarom meerdere verticale inktpixels en
            # gebruik een kleinere horizontale overbruggingsafstand.
            # Een brede vraagzin kan direct boven de eerste rij
            # antwoordfiguren liggen en de projectie over de tussenruimte
            # verbinden. Gebruik bij hoge banden een iets lager gelegen
            # meetstrook voor de x-projectie; de uiteindelijke uitsnede houdt
            # wel de volledige oorspronkelijke band inclusief labels.
            projection_top = y0
            if band_height > height * 0.15:
                projection_top = min(y1 - 1, y0 + min(12, round(band_height * 0.10)))
            projection_height = max(1, y1 - projection_top)
            column_minimum = max(2, round(projection_height * 0.02))
            active_columns = [
                sum(1 for y in range(projection_top, y1) if pixels[x, y] < 245) >= column_minimum
                for x in range(width)
            ]
            for x0, x1 in _projection_runs(active_columns, max_gap=12):
                region_width = x1 - x0
                region_height = y1 - y0
                if region_width < max(45, round(width * 0.08)):
                    continue
                if region_width > width * 0.75:
                    continue
                if region_height < max(25, round(height * 0.035)):
                    continue
                # Twee of meer regels vraagtekst kunnen samen een brede,
                # lage projectieregio vormen. Dat is geen afzonderlijke
                # afbeeldingsoptie. Horizontale grafieken blijven mogelijk,
                # maar gewone tekstblokken worden hiermee uitgesloten.
                if region_width / max(1, region_height) > 8.0:
                    continue
                if region_width * region_height < width * height * 0.0015:
                    continue
                region = image.crop((x0, y0, x1, y1))
                mask = region.convert("L").point(lambda value: 255 if value < 245 else 0)
                bounds = mask.getbbox()
                if not bounds:
                    continue
                left, top, right, bottom = bounds
                padding = 5
                left = max(0, x0 + left - padding)
                top = max(0, y0 + top - padding)
                right = min(width, x0 + right + padding)
                bottom = min(height, y0 + bottom + padding)
                crop = image.crop((left, top, right, bottom))
                if max(crop.size) > 1200:
                    scale = 1200 / max(crop.size)
                    crop = crop.resize(
                        (max(1, round(crop.width * scale)),
                         max(1, round(crop.height * scale))),
                        Image.Resampling.LANCZOS,
                    )
                output = io.BytesIO()
                crop.save(output, format="PNG", optimize=True)
                encoded = base64.b64encode(output.getvalue()).decode("ascii")
                image_data = "data:image/png;base64," + encoded
                if len(image_data) > 2_000_000:
                    continue
                candidates.append({
                    "image_data": image_data,
                    "source_index": source_index,
                    "bbox": [left, top, right, bottom],
                })

        # Een projectie kan twee naast elkaar liggende antwoordfiguren als
        # één brede regio zien wanneer de bovenste rand door vraagtekst is
        # verbonden. Als er daarnaast minstens twee vergelijkbare, smallere
        # figuren zijn, splits dan uitsluitend die duidelijke breedte-uitbijter
        # op het diepste verticale witdal. Een gewone brede grafiek heeft geen
        # vergelijkbaar diep witdal en blijft één optie.
        if len(candidates) >= 3:
            typical_width = median(
                item["bbox"][2] - item["bbox"][0] for item in candidates
            )
            refined: list[dict[str, Any]] = []
            for candidate in candidates:
                left, top, right, bottom = candidate["bbox"]
                region_width = right - left
                region_height = bottom - top
                if region_width <= typical_width * 2.2:
                    refined.append(candidate)
                    continue

                projection_top = top + min(12, round(region_height * 0.10))
                x_start = left + round(region_width * 0.30)
                x_end = left + round(region_width * 0.70)
                column_counts = [
                    sum(
                        1 for y in range(projection_top, bottom)
                        if pixels[x, y] < 245
                    )
                    for x in range(x_start, x_end)
                ]
                if not column_counts:
                    refined.append(candidate)
                    continue
                valley_index = min(range(len(column_counts)), key=column_counts.__getitem__)
                valley_count = column_counts[valley_index]
                if valley_count > max(2, round(median(column_counts) * 0.45)):
                    refined.append(candidate)
                    continue
                split_x = x_start + valley_index
                minimum_width = max(45, round(width * 0.08))
                if split_x - left < minimum_width or right - split_x < minimum_width:
                    refined.append(candidate)
                    continue

                for crop_box in ((left, top, split_x, bottom), (split_x, top, right, bottom)):
                    region = image.crop(crop_box)
                    bounds = region.convert("L").point(
                        lambda value: 255 if value < 245 else 0
                    ).getbbox()
                    if not bounds:
                        continue
                    crop_left, crop_top, crop_right, crop_bottom = bounds
                    padding = 5
                    crop_left = max(0, crop_box[0] + crop_left - padding)
                    crop_top = max(0, crop_box[1] + crop_top - padding)
                    crop_right = min(width, crop_box[0] + crop_right + padding)
                    crop_bottom = min(height, crop_box[1] + crop_bottom + padding)
                    crop = image.crop((crop_left, crop_top, crop_right, crop_bottom))
                    if max(crop.size) > 1200:
                        scale = 1200 / max(crop.size)
                        crop = crop.resize(
                            (max(1, round(crop.width * scale)),
                             max(1, round(crop.height * scale))),
                            Image.Resampling.LANCZOS,
                        )
                    output = io.BytesIO()
                    crop.save(output, format="PNG", optimize=True)
                    encoded = base64.b64encode(output.getvalue()).decode("ascii")
                    image_data = "data:image/png;base64," + encoded
                    if len(image_data) > 2_000_000:
                        continue
                    refined.append({
                        "image_data": image_data,
                        "source_index": source_index,
                        "bbox": [crop_left, crop_top, crop_right, crop_bottom],
                    })
            candidates = refined
        page_candidates.append(candidates)

    if not page_candidates:
        return []
    best = max(page_candidates, key=len)
    if not 2 <= len(best) <= 6:
        return []
    return best


def _detect_bold_classification_options(text: str, bold_text: str) -> list[dict[str, str]]:
    """Extract short, separated bold categories as a cautious supplementary signal."""
    stopwords = {"noteer", "schrijf", "vermeld", "geef", "zet", "nummers", "nummer", "onder", "elkaar", "erachter", "betreffende", "bijbehorende", "proces", "processen", "kenmerk", "kenmerken", "de", "het", "een", "of", "en", "bij", "per", "zal", "laten", "wordt", "zijn", "is"}
    candidates = []
    for line in _normalise_lines(str(bold_text or "")):
        pieces = re.split(r"\s*(?:/|;|\||•)\s*|\s+of\s+", line, flags=re.IGNORECASE)
        for piece in pieces:
            value = re.sub(r"^[\W\d_]+|[\W\d_]+$", "", piece).strip()
            if 2 <= len(value) <= 60 and len(value.split()) <= 6 and value.casefold() not in stopwords:
                if value.casefold() not in {item.casefold() for item in candidates}:
                    candidates.append(value)
    if not 2 <= len(candidates) <= 6:
        return []
    return [{"letter": chr(65 + i), "text": value} for i, value in enumerate(candidates)]


def analyse_questions(fragment_result: dict[str, Any]) -> dict[str, Any]:
    """Maak per vraag een bewerkbaar voorstel, gekoppeld aan de afbeelding."""
    questions = []
    for question in fragment_result.get("questions", []):
        text = question.get("extracted_text", "")
        options = detect_options(text)
        ocr_text = ""

        # De PDF-tekstlaag is de snelste en doorgaans nauwkeurigste bron.
        # OCR op ieder vraagfragment maakte stap 4 onnodig traag: ook gewone
        # open vragen werden telkens door het OCR-model gehaald. We starten
        # OCR daarom alleen als de tekstlaag geen bruikbare optie oplevert én
        # er een concrete aanwijzing is voor meerkeuze (een antwoordlabel of
        # bekende meerkeuzeformulering), of wanneer de tekstlaag leeg is.
        # Een herkende reeks met twee of meer opties hoeft niet opnieuw door
        # OCR; het aantal opties alleen is geen reden voor een tweede bron.
        if _should_run_option_ocr(text, options) and question.get("image_paths"):
            ocr_text = _ocr_image_text(question["image_paths"])
            ocr_options = detect_options(ocr_text)
            if len(ocr_options) > len(options):
                options = ocr_options

        # Combineer beide bronnen uitsluitend voor de typeherkenning. De
        # originele PDF-tekst blijft apart bewaard en wordt niet overschreven
        # door mogelijke OCR-fouten.
        bold_text = str(question.get("bold_text") or "")
        analysis_text = "\n".join(part for part in (text, ocr_text, bold_text) if part)
        bold_categories = _detect_bold_classification_options(text, bold_text)
        question_type, type_reason = detect_question_type(analysis_text, options)
        if question_type in {"open", "onbekend"} and _is_numbered_classification_instruction(text) and bold_categories and not options:
            question_type = "gesloten"
            type_reason = "Genummerde opdracht met vetgedrukte antwoordcategorieën."
        if question_type == "gesloten":
            # Gesloten antwoordcategorieën zijn inhoudelijke categorieën, niet
            # de letterlabels die de algemene MC-detectie uit de PDF-tekst haalt.
            # Gebruik expliciete categorieën eerst; behoud bestaande opties alleen
            # als er geen gesloten antwoordvorm uit tekst/bold bewijs volgt.
            closed_options = detect_closed_answer_options(analysis_text) or bold_categories
            if closed_options:
                options = closed_options

        if ocr_text and len(options) >= 2:
            type_reason += " De antwoordopties zijn aanvullend herkend vanuit de vraagafbeelding."
        closed_answer_form = detect_closed_answer_form(analysis_text) if question_type == "gesloten" else None

        # Iedere gesloten vraag krijgt automatisch een nummerbereik. Gebruik
        # eerst expliciet bewijs uit de PDF-tekstlaag. Alleen als dat ontbreekt,
        # leest de bestaande lokale OCR ook de zichtbare nummering uit de
        # vraagafbeelding. Bij een enkel antwoordonderdeel of ontbrekende
        # nummering geldt 1-1 als verplichte standaard, nooit een leeg veld.
        closed_answer_number_range = None
        closed_answer_number_range_detected = False
        closed_answer_number_range_source = None
        if question_type == "gesloten":
            closed_answer_number_range = detect_closed_answer_number_range(analysis_text)
            if closed_answer_number_range:
                closed_answer_number_range_detected = True
                closed_answer_number_range_source = "PDF-tekst"
            else:
                range_ocr_text = ocr_text
                if not range_ocr_text and question.get("image_paths"):
                    range_ocr_text = _ocr_image_text(question["image_paths"])
                if range_ocr_text:
                    closed_answer_number_range = detect_closed_answer_number_range(range_ocr_text)
                    if closed_answer_number_range:
                        closed_answer_number_range_detected = True
                        closed_answer_number_range_source = "lokale OCR"
            if not closed_answer_number_range:
                closed_answer_number_range = "1-1"
                closed_answer_number_range_source = "standaard 1-1"

        max_points, points_reason = detect_max_points(text)
        if max_points is None and ocr_text:
            ocr_points, ocr_reason = detect_max_points(ocr_text)
            if ocr_points is not None:
                max_points, points_reason = ocr_points, ocr_reason + " (herkend vanuit de vraagafbeelding via OCR.)"
        questions.append({
            "question_number": question["question_number"],
            "question_type": question_type,
            "closed_answer_form": closed_answer_form,
            "closed_answer_number_range": closed_answer_number_range,
            "closed_answer_number_range_detected": closed_answer_number_range_detected,
            "closed_answer_number_range_source": closed_answer_number_range_source,
            "max_points": max_points,
            "options": options,
            "type_reason": type_reason,
            "points_reason": points_reason,
            "extracted_text": text,
            "segments": question["segments"],
            "reviewed": False,
        })
    return {"question_count": len(questions), "questions": questions}


def validate_question_analysis(payload: dict[str, Any], expected_numbers: set[int]) -> dict[str, Any]:
    """Valideer meerkeuzelabels en gesloten antwoordwaarden als aparte gegevens."""
    questions = payload.get("questions")
    if not isinstance(questions, list):
        raise ValueError("De gecontroleerde vragen ontbreken.")
    cleaned: list[dict[str, Any]] = []
    seen: set[int] = set()
    allowed_types = {"meerkeuze", "gesloten", "open", "onbekend"}
    for item in questions:
        if not isinstance(item, dict):
            raise ValueError("Een vraaganalyse heeft een ongeldig formaat.")
        number = item.get("question_number")
        if not isinstance(number, int) or number not in expected_numbers or number in seen:
            raise ValueError("Een vraagnummer ontbreekt, is dubbel of hoort niet bij dit examen.")
        seen.add(number)
        question_type = item.get("question_type")
        if question_type not in allowed_types:
            raise ValueError(f"Ongeldig vraagtype bij vraag {number}.")
        points = item.get("max_points")
        if points is not None and (not isinstance(points, int) or not 0 <= points <= 20):
            raise ValueError(f"Ongeldig maximumaantal punten bij vraag {number}.")

        raw_options = item.get("options", [])
        if not isinstance(raw_options, list) or len(raw_options) > 26:
            raise ValueError(f"Ongeldige of dubbel genummerde antwoordlabels bij vraag {number}.")
        cleaned_options: list[dict[str, Any]] = []
        option_letters: set[str] = set()
        if question_type == "meerkeuze":
            for option in raw_options:
                if not isinstance(option, dict) or option.get("letter") not in list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"):
                    raise ValueError(f"Ongeldige antwoordoptie bij vraag {number}.")
                letter = option["letter"]
                if letter in option_letters:
                    raise ValueError(f"Dubbele antwoordletter {letter} bij vraag {number}.")
                option_letters.add(letter)
                # Legacy-MC payloads kunnen nog losse tekst-/beeldinhoud bevatten.
                # Die inhoud wordt nooit opgeslagen of gebruikt; alleen het label
                # telt. Behoud uitsluitend de bestaande harde groottelimiet.
                image_data = option.get("image_data")
                if isinstance(image_data, str) and len(image_data) > 2_000_000:
                    raise ValueError(f"De afbeelding van optie {letter} bij vraag {number} is ongeldig of te groot.")
                # Meerkeuze bewaart bewust alleen de opeenvolgende labels.
                cleaned_options.append({"letter": letter})
            if cleaned_options:
                letters = [option["letter"] for option in cleaned_options]
                if letters != list("ABCDEFGHIJKLMNOPQRSTUVWXYZ")[:len(letters)]:
                    raise ValueError(f"Meerkeuzevraag {number} moet opeenvolgende labels vanaf A hebben.")

        closed_values: list[str] = []
        if question_type == "gesloten":
            supplied_values = item.get("closed_answer_options")
            if supplied_values is None:
                # Compatibiliteit met bestaande concepten uit 0.21.1:
                # oude gesloten opties hadden een letter en een tekstveld.
                supplied_values = [
                    option.get("text", "")
                    for option in raw_options
                    if isinstance(option, dict) and isinstance(option.get("text", ""), str)
                    and option.get("text", "").strip()
                ]
            if not supplied_values:
                # Ook oudere reviews die alleen het samengevoegde antwoordvormlabel
                # bewaarden, worden veilig teruggezet als losse tekstwaarden.
                legacy_form = item.get("closed_answer_form")
                if isinstance(legacy_form, str) and legacy_form.strip():
                    supplied_values = [
                        value.strip()
                        for value in re.split(r"\s*/\s*|\s+of\s+", legacy_form, flags=re.IGNORECASE)
                        if value.strip()
                    ]
            if not isinstance(supplied_values, list) or len(supplied_values) > 26:
                raise ValueError(f"Ongeldige gesloten antwoordwaarden bij vraag {number}.")
            for value in supplied_values:
                if not isinstance(value, str):
                    raise ValueError(f"Een gesloten antwoordwaarde bij vraag {number} is geen tekst.")
                value = value.strip()
                if len(value) > 120:
                    raise ValueError(f"Een gesloten antwoordwaarde bij vraag {number} is te lang.")
                closed_values.append(value)

        closed_answer_number_range = None
        if question_type == "gesloten":
            raw_number_range = item.get("closed_answer_number_range")
            if not isinstance(raw_number_range, str) or not raw_number_range.strip():
                raise ValueError(
                    f"Gesloten vraag {number} mist het verplichte automatisch herkende nummerbereik."
                )
            raw_number_range = raw_number_range.strip()
            range_match = re.fullmatch(
                r"(\d{1,3})\s*[-–—]\s*(\d{1,3})",
                raw_number_range,
            )
            if not range_match:
                raise ValueError(
                    f"Ongeldig nummerbereik bij gesloten vraag {number}; "
                    "gebruik bijvoorbeeld 1-4."
                )
            first_number, last_number = map(int, range_match.groups())
            if first_number < 1 or last_number < first_number or last_number > 999:
                raise ValueError(
                    f"Ongeldig nummerbereik bij gesloten vraag {number}; "
                    "het bereik moet oplopen van 1 t/m 999."
                )
            closed_answer_number_range = f"{first_number}-{last_number}"

        closed_answer_form = item.get("closed_answer_form")
        if closed_answer_form is not None:
            if not isinstance(closed_answer_form, str):
                raise ValueError(f"Ongeldige gesloten antwoordvorm bij vraag {number}.")
            closed_answer_form = closed_answer_form.strip()
            if len(closed_answer_form) > 720:
                raise ValueError(f"De gesloten antwoordvorm bij vraag {number} is te lang.")
        if question_type == "gesloten":
            if closed_values:
                closed_answer_form = " / ".join(value for value in closed_values if value) or None
            elif not closed_answer_form:
                closed_answer_form = None
        else:
            closed_answer_form = None
            closed_values = []

        reviewed = bool(item.get("reviewed"))
        if reviewed and question_type == "meerkeuze" and len(cleaned_options) < 2:
            raise ValueError(f"Meerkeuzevraag {number} heeft minder dan twee vastgelegde antwoordopties.")
        if reviewed and question_type == "gesloten" and (
            len(closed_values) < 2 or any(not value for value in closed_values)
        ):
            raise ValueError(f"Gesloten vraag {number} heeft minder dan twee volledig ingevulde antwoordwaarden.")
        cleaned.append({
            "question_number": number,
            "question_type": question_type,
            "closed_answer_form": closed_answer_form,
            "closed_answer_options": closed_values,
            "closed_answer_number_range": closed_answer_number_range,
            "closed_answer_number_range_detected": bool(
                item.get("closed_answer_number_range_detected", False)
            ) if question_type == "gesloten" else False,
            "closed_answer_options_reviewed": bool(
                item.get("closed_answer_options_reviewed",
                         item.get("options_reviewed", False))
            ) if question_type == "gesloten" else False,
            "max_points": points,
            "options": cleaned_options,
            "options_reviewed": bool(item.get("options_reviewed")) if question_type == "meerkeuze" else False,
            "reviewed": reviewed,
        })
    if seen != expected_numbers:
        missing = sorted(expected_numbers - seen)
        raise ValueError(f"Niet alle vragen zijn opgenomen in de controle: {missing}.")
    reviewed_count = sum(item["reviewed"] for item in cleaned)
    return {
        "questions": cleaned,
        "reviewed_count": reviewed_count,
        "reviewed_all_questions": reviewed_count == len(cleaned),
    }


def build_question_analysis_feedback(
    payload: dict[str, Any],
    review: dict[str, Any],
) -> dict[str, Any] | None:
    """Leg automatische voorstellen en docentuitkomsten naast elkaar vast.

    De automatische baseline komt mee vanuit de vraaganalyse die de docent
    daadwerkelijk zag. Daardoor hoeft de detector niet achteraf opnieuw te
    worden uitgevoerd; een latere algoritmeversie kan de oorspronkelijke
    voorstelwaarden niet stilzwijgend vervangen. Afbeeldingsdata zelf wordt
    niet in deze feedbacktabel gekopieerd: alleen het bestaan van een
    afbeeldingsoptie telt als kenmerk.

    Vraagnummering wordt als dictionarysleutel bewaard. Daardoor kan de
    diagnostiek verschillen op veldniveau tonen zonder vraagtekst of
    antwoordteksten te hoeven uitlezen.
    """
    submitted_questions = payload.get("questions")
    reviewed_questions = review.get("questions")
    if not isinstance(submitted_questions, list) or not isinstance(reviewed_questions, list):
        return None

    accepted_by_number = {
        item.get("question_number"): item
        for item in reviewed_questions
        if isinstance(item, dict)
    }
    automatic_questions: dict[str, dict[str, Any]] = {}
    accepted_questions: dict[str, dict[str, Any]] = {}
    question_type_corrections = 0
    point_corrections = 0
    option_corrections = 0
    closed_answer_form_corrections = 0

    def option_texts(options: Any) -> list[str]:
        """Lees optie-inhoud alleen tijdelijk om een wijzigingsvlag te bepalen."""
        if not isinstance(options, list):
            return []
        return [
            item.get("text", "").strip()
            for item in options
            if isinstance(item, dict) and isinstance(item.get("text", ""), str)
        ]

    def compact_options(options: Any) -> list[dict[str, Any]]:
        """Bewaar alleen structuur en aanwezigheid; nooit de antwoordtekst zelf."""
        if not isinstance(options, list):
            return []
        compact = []
        for option in options:
            if not isinstance(option, dict):
                continue
            option_type = option.get("option_type")
            has_text = (
                bool(isinstance(option.get("text"), str) and option["text"].strip())
                or bool(option.get("has_text"))
                or option_type == "combinatie"
            )
            has_image = (
                bool(option.get("image_data"))
                or bool(option.get("has_image"))
                or option_type in {"afbeelding", "combinatie"}
            )
            # Normaliseer het type op basis van daadwerkelijke inhoud. Een oud
            # leeg optieobject dat alleen achteraf het label 'tekst' kreeg,
            # is geen inhoudelijke docentcorrectie.
            effective_type = (
                "combinatie" if has_text and has_image
                else "afbeelding" if has_image
                else "tekst" if has_text
                else None
            )
            compact.append({
                "letter": str(option.get("letter") or ""),
                "has_text": has_text,
                "has_image": has_image,
                **({"option_type": effective_type} if effective_type else {}),
            })
        return compact

    for submitted in submitted_questions:
        if not isinstance(submitted, dict):
            return None
        number = submitted.get("question_number")
        automatic = submitted.get("automatic_analysis")
        accepted = accepted_by_number.get(number)
        if not isinstance(automatic, dict) or not isinstance(accepted, dict):
            # Zonder een bij de getoonde review horend automatisch voorstel
            # ontstaat geen betrouwbare voor/na-vergelijking.
            return None

        automatic_type = automatic.get("question_type")
        automatic_points = automatic.get("max_points")
        automatic_options = compact_options(automatic.get("options"))
        accepted_type = accepted.get("question_type")
        accepted_points = accepted.get("max_points")
        accepted_options = compact_options(accepted.get("options"))
        automatic_form = automatic.get("closed_answer_form")
        accepted_form = accepted.get("closed_answer_form")
        closed_form_changed = automatic_form != accepted_form
        closed_answer_form_corrections += int(closed_form_changed)
        option_text_changed = (
            option_texts(automatic.get("options")) != option_texts(accepted.get("options"))
        )

        question_type_corrections += int(automatic_type != accepted_type)
        point_corrections += int(automatic_points != accepted_points)
        option_corrections += int(
            automatic_options != accepted_options or option_text_changed
        )

        key = str(number)
        automatic_questions[key] = {
            "question_type": automatic_type,
            "max_points": automatic_points,
            "options": automatic_options,
            "closed_answer_form_present": bool(
                isinstance(automatic_form, str) and automatic_form.strip()
            ),
        }
        accepted_questions[key] = {
            "question_type": accepted_type,
            "max_points": accepted_points,
            "options": accepted_options,
            "closed_answer_form_present": bool(
                isinstance(accepted_form, str) and accepted_form.strip()
            ),
            "closed_answer_form_changed": closed_form_changed,
            "option_text_changed": option_text_changed,
            "options_reviewed": bool(accepted.get("options_reviewed")),
            "reviewed": bool(accepted.get("reviewed")),
        }

    if len(automatic_questions) != len(reviewed_questions):
        return None

    return {
        "automatic": {"questions": automatic_questions},
        "accepted": {"questions": accepted_questions},
        "summary": {
            "reviewed_by_user": bool(review.get("reviewed_all_questions")),
            "reviewed_all_questions": bool(review.get("reviewed_all_questions")),
            "question_count": len(accepted_questions),
            "question_type_corrections": question_type_corrections,
            "point_corrections": point_corrections,
            "option_corrections": option_corrections,
            "closed_answer_form_corrections": closed_answer_form_corrections,
            "option_text_corrections": sum(
                bool(item.get("option_text_changed"))
                for item in accepted_questions.values()
            ),
        },
    }
