"""Voorstellen voor antwoorden op basis van de gekoppelde CV-fragmenten.

Deze module maakt geen definitieve antwoordbeslissingen. Een correctievoorschrift
kan antwoorden in verschillende tabelindelingen presenteren; daarom herkennen
we alleen patronen die voldoende specifiek zijn en bewaren we de volledige
brontekst. Bij twijfel blijft het antwoordtype 'handmatig' en moet de docent
het fragment zelf beoordelen.
"""
from __future__ import annotations

import re
from typing import Any

# Hergebruik dezelfde lokale OCR-engine als de vraaganalyse. OCR wordt hier
# uitsluitend gestart wanneer de selecteerbare tekstlaag geen maximumscore
# oplevert; gewone CV-fragmenten blijven dus snel en tekstgebaseerd verwerkt.
from .question_analysis import _ocr_image_text

# Veel Cito-correctievoorschriften plaatsen het antwoord en de score naast
# elkaar. Deze patronen zijn bewust strikt: een losse letter midden in tekst
# is geen bewijs voor een meerkeuzeantwoord.
MC_LINE = re.compile(r"^\s*([A-F])\s+([012])\s*$", re.IGNORECASE)
MC_INLINE = re.compile(r"^\s*([A-F])\s{2,}([012])\s*$", re.IGNORECASE)
# Sommige PDF-tekstextracties voegen de vraagnummerkolom, antwoordkolom en
# scorekolom samen tot één regel, bijvoorbeeld "2 B 2". Binnen het fragment
# van vraag 2 is dat een eenduidig patroon; buiten dat fragment gebruiken we
# deze regex niet om te voorkomen dat een willekeurige tabelrij wordt gelezen.
MC_TABLE_LINE = re.compile(r"^\s*(\d{1,2})\s+([A-F])\s+([012])\s*$", re.IGNORECASE)
CLOSED_LINE = re.compile(r"^\s*(\d{1,2})\s+(juist|onjuist|wel|geen|niet|meer|minder|hoger|lager|ja|nee)\s*$", re.IGNORECASE)
MAX_SCORE = re.compile(r"(?:maximum\s*score|max\.?\s*score|maxscore|score\s*(?:maximum|max\.?))\s*[:：=–-]?\s*(\d{1,2})", re.IGNORECASE)


def _lines(text: str) -> list[str]:
    """Behoud de volgorde van de CV-tekst, maar negeer lege regels."""
    return [line.strip() for line in text.replace("\r", "\n").splitlines() if line.strip()]


def detect_cv_max_points(text: str, question_number: int | None = None) -> int | None:
    """Lees de expliciete maximumscore uit rubric of MC-scorekolom."""
    # PDF-tekstextractie plaatst het label en het puntengetal soms op
    # afzonderlijke regels of kolommen. Doorloop daarom eerst de volledige
    # tekst met whitespace-normalisatie; de reguliere expressie accepteert
    # zowel "maximumscore 2" als "maximum score\\n2".
    # Sommige OCR-/PDF-exportlagen serialiseren regeleinden letterlijk als
    # de twee tekens \\ en n (of r). Zet die representaties eerst om; daarna
    # kunnen dezelfde robuuste patronen zowel echte als ge-escapete regeleinden lezen.
    prepared_text = re.sub(r"\\[rn]", " ", text)
    normalized_text = re.sub(r"\s+", " ", prepared_text).strip()
    maximum = MAX_SCORE.search(normalized_text)
    if maximum:
        return int(maximum.group(1))

    lines = _lines(text)
    # Sommige CV-tabellen scheiden zelfs het woord "maximum" en "score".
    # Zoek in dat geval naar het label en lees uitsluitend het eerstvolgende
    # losse puntengetal uit de volgende regels. We gokken nooit op een
    # getal dat pas na een nieuw vraagnummer of een ander rubriclabel staat.
    for index, line in enumerate(lines):
        if re.search(r"(?:maximum\s*score|max\.?\s*score|maxscore|score\s*(?:maximum|max\.?))|maximum\s*$|max\.?\s*$", line, re.IGNORECASE):
            for following in lines[index + 1:index + 4]:
                if re.fullmatch(r"\d{1,2}", following):
                    value = int(following)
                    if 0 <= value <= 20:
                        return value
                if re.match(r"^\d{1,2}\.?\s+", following):
                    break

    for line in lines:
        match = MC_LINE.fullmatch(line) or MC_INLINE.fullmatch(line)
        if match:
            return int(match.group(2))
        table_match = MC_TABLE_LINE.fullmatch(line)
        if table_match and question_number is not None and int(table_match.group(1)) == question_number:
            return int(table_match.group(3))
    return None



def answer_kind_for_question_type(question_type: Any) -> str:
    """Gebruik het gecontroleerde vraagtype als enige bron voor de antwoordvorm."""
    value = str(question_type or "").strip().casefold()
    return value if value in {"meerkeuze", "gesloten", "open"} else "handmatig"

def detect_cv_answer(text: str, question_number: int | None = None) -> dict[str, Any]:
    """Herken alleen expliciete antwoordnotaties uit één CV-vraagfragment."""
    lines = _lines(text)
    if not lines:
        return {"answer_kind": "handmatig", "answer_text": "", "confidence": "laag",
                "reason": "Geen selecteerbare tekstlaag in het CV-fragment."}

    # In het correctievoorschrift kunnen vóór het antwoord een maximumscore,
    # titel of korte beoordelingsinstructie staan. We scannen alle regels, maar
    # bewaren alleen een kandidaat die exact aan de notatie voldoet.
    mc_candidates: list[str] = []
    for line in lines:
        match = MC_LINE.fullmatch(line) or MC_INLINE.fullmatch(line)
        if match:
            mc_candidates.append(match.group(1).upper())
            continue
        table_match = MC_TABLE_LINE.fullmatch(line)
        if table_match and question_number is not None and int(table_match.group(1)) == question_number:
            mc_candidates.append(table_match.group(2).upper())
    if len(set(mc_candidates)) == 1:
        return {"answer_kind": "meerkeuze", "answer_text": mc_candidates[0],
                "confidence": "middel", "reason": "Een losse antwoordletter A-F met scorekolom is gevonden."}
    if len(set(mc_candidates)) > 1:
        return {"answer_kind": "handmatig", "answer_text": "", "confidence": "laag",
                "reason": "Meerdere mogelijke antwoordletters gevonden; handmatige controle nodig."}

    closed: list[tuple[int, str]] = []
    for line in lines:
        match = CLOSED_LINE.fullmatch(line)
        if match:
            closed.append((int(match.group(1)), match.group(2).casefold()))
    if closed:
        # Gesloten antwoorden bestaan vaak uit genummerde uitspraken. Houd
        # alleen de volgorde en de labels vast; interpreteer geen scoretabellen.
        unique = {}
        for number, value in closed:
            unique.setdefault(number, value)
        answer = "\n".join(f"{number}. {value}" for number, value in sorted(unique.items()))
        return {"answer_kind": "gesloten", "answer_text": answer,
                "confidence": "middel", "reason": "Genummerde gesloten antwoorden (zoals juist/onjuist) herkend."}

    # Open antwoorden zijn meestal beoordelingscriteria, geen enkelvoudig
    # antwoord. De volledige CV-tekst wordt daarom aangeboden als rubrictekst.
    # De gebruiker moet bevestigen dat de volledige criteria zichtbaar zijn.
    content_lines = [line for line in lines if not MAX_SCORE.search(line)]
    return {"answer_kind": "open", "answer_text": "\n".join(content_lines),
            "confidence": "laag", "reason": "Geen eenduidig gesloten antwoordpatroon; CV-tekst als beoordelingsvoorstel."}


def analyse_answers(cv_fragments: dict[str, Any], question_analysis: dict[str, Any] | None = None) -> dict[str, Any]:
    """Koppel per vraag een voorzichtig antwoordvoorstel aan het CV-fragment."""
    expected_types = {item["question_number"]: item.get("question_type")
                      for item in (question_analysis or {}).get("questions", [])}
    results = []
    for fragment in cv_fragments.get("questions", []):
        number = int(fragment["question_number"])
        detected = detect_cv_answer(fragment.get("extracted_text", ""), number)
        expected = expected_types.get(number)
        # De antwoordvorm wordt niet opnieuw uit het CV afgeleid. Stap 5 heeft
        # het vraagtype al gecontroleerd; dat bepaalt hier de antwoordvorm.
        detected = {
            **detected,
            "answer_kind": answer_kind_for_question_type(expected),
            "reason": (
                "Antwoordvorm overgenomen uit het in stap 5 gecontroleerde vraagtype."
                if answer_kind_for_question_type(expected) != "handmatig"
                else "Vraagtype ontbreekt nog in de gecontroleerde vraaganalyse."
            ),
        }
        cv_text = fragment.get("extracted_text", "")
        cv_max_points = detect_cv_max_points(cv_text, number)
        score_reason = (
            "Maximumscore gevonden in de selecteerbare CV-tekstlaag."
            if cv_max_points is not None else
            "Geen maximumscore gevonden in de selecteerbare CV-tekstlaag."
        )
        # Sommige correctievoorschriften zijn (deels) als afbeelding opgeslagen.
        # De visuele fragmentuitsnede is dan wel beschikbaar, maar de PDF levert
        # geen tekst op. Start daarom alleen voor een nog ontbrekende score OCR
        # op precies het goedgekeurde CV-fragment. De docent blijft de score
        # controleren; OCR is uitsluitend een aanvullend voorstel.
        if cv_max_points is None and fragment.get("image_paths"):
            ocr_text = _ocr_image_text(fragment["image_paths"])
            if ocr_text:
                cv_max_points = detect_cv_max_points(ocr_text, number)
                if cv_max_points is not None:
                    score_reason = "Maximumscore aanvullend herkend vanuit de CV-fragmentafbeelding via lokale OCR."
        opgaven_question = next((item for item in (question_analysis or {}).get("questions", [])
                                 if item.get("question_number") == number), {})
        opgaven_points = opgaven_question.get("max_points")
        results.append({
            "question_number": number,
            "cv_max_points": cv_max_points,
            "points_reason": score_reason,
            "opgaven_max_points": opgaven_points,
            "points_match": (cv_max_points == opgaven_points) if cv_max_points is not None and opgaven_points is not None else None,
            "answer_kind": detected["answer_kind"],
            "answer_text": detected["answer_text"],
            "confidence": detected["confidence"],
            "reason": detected["reason"],
            "expected_question_type": expected,
            "segments": fragment.get("segments", []),
            "reviewed": False,
        })
    return {"question_count": len(results), "questions": results,
            "document": cv_fragments.get("document")}



def build_answer_review_feedback(
    automatic_questions: list[dict[str, Any]],
    accepted_questions: list[dict[str, Any]],
) -> dict[str, Any] | None:
    """Maak inhoudsvrije voor/na-feedback voor de antwoordherkenning.

    Antwoordteksten worden bewust niet in de leerdataset gekopieerd. Alleen
    antwoordtype, zekerheid, maximumscores, scorevergelijking en de vraag of
    de docent de antwoordtekst heeft aangepast worden vastgelegd.
    """
    if not isinstance(automatic_questions, list) or not isinstance(accepted_questions, list):
        return None
    automatic_by_number = {
        item.get("question_number"): item
        for item in automatic_questions if isinstance(item, dict)
    }
    accepted_by_number = {
        item.get("question_number"): item
        for item in accepted_questions if isinstance(item, dict)
    }
    if not automatic_by_number or set(automatic_by_number) != set(accepted_by_number):
        return None

    automatic_records: dict[str, dict[str, Any]] = {}
    accepted_records: dict[str, dict[str, Any]] = {}
    kind_changes = 0
    cv_score_changes = 0
    opgaven_score_changes = 0
    answer_text_changes = 0

    for number in sorted(automatic_by_number):
        before = automatic_by_number[number]
        after = accepted_by_number[number]
        before_text = before.get("answer_text")
        after_text = after.get("answer_text")
        text_changed = (
            isinstance(before_text, str) and isinstance(after_text, str)
            and before_text != after_text
        )
        before_kind = before.get("answer_kind")
        after_kind = after.get("answer_kind")
        before_cv_points = before.get("cv_max_points")
        after_cv_points = after.get("cv_max_points")
        before_opgaven_points = before.get("opgaven_max_points")
        after_opgaven_points = after.get("opgaven_max_points")
        before_match = before.get("points_match")
        after_match = after.get("points_match")

        kind_changes += int(before_kind != after_kind)
        cv_score_changes += int(before_cv_points != after_cv_points)
        opgaven_score_changes += int(before_opgaven_points != after_opgaven_points)
        answer_text_changes += int(text_changed)

        key = str(number)
        automatic_records[key] = {
            "answer_kind": before_kind,
            "confidence": before.get("confidence"),
            "cv_max_points": before_cv_points,
            "opgaven_max_points": before_opgaven_points,
            "points_match": before_match,
            "expected_question_type": before.get("expected_question_type"),
        }
        accepted_records[key] = {
            "answer_kind": after_kind,
            "cv_max_points": after_cv_points,
            "opgaven_max_points": after_opgaven_points,
            "points_match": after_match,
            "answer_text_changed": text_changed,
            "reviewed": bool(after.get("reviewed")),
        }

    return {
        "automatic": {"questions": automatic_records},
        "accepted": {"questions": accepted_records},
        "summary": {
            "question_count": len(accepted_records),
            "answer_kind_changes": kind_changes,
            "cv_score_changes": cv_score_changes,
            "opgaven_score_changes": opgaven_score_changes,
            "answer_text_changes": answer_text_changes,
            "reviewed_by_user": all(
                bool(item.get("reviewed")) for item in accepted_questions
                if isinstance(item, dict)
            ),
        },
    }


def validate_answer_review(payload: dict[str, Any], expected_numbers: set[int]) -> dict[str, Any]:
    """Valideer dat ieder CV-antwoord afzonderlijk is beoordeeld."""
    questions = payload.get("questions")
    if not isinstance(questions, list):
        raise ValueError("De antwoordcontrole ontbreekt.")
    cleaned = []
    seen: set[int] = set()
    allowed = {"meerkeuze", "gesloten", "open", "handmatig"}
    for item in questions:
        if not isinstance(item, dict):
            raise ValueError("Een antwoord heeft een ongeldig formaat.")
        number = item.get("question_number")
        if not isinstance(number, int) or number not in expected_numbers or number in seen:
            raise ValueError("Een vraagnummer ontbreekt, is dubbel of hoort niet bij het examen.")
        seen.add(number)
        kind = item.get("answer_kind")
        answer = item.get("answer_text")
        if kind not in allowed or not isinstance(answer, str) or len(answer) > 30000:
            raise ValueError(f"Ongeldig antwoord bij vraag {number}.")
        cv_points = item.get("cv_max_points")
        opgaven_points = item.get("opgaven_max_points")
        if cv_points is not None and (not isinstance(cv_points, int) or not 0 <= cv_points <= 20):
            raise ValueError(f"Ongeldige CV-score bij vraag {number}.")
        if opgaven_points is not None and (not isinstance(opgaven_points, int) or not 0 <= opgaven_points <= 20):
            raise ValueError(f"Ongeldige opgavenscore bij vraag {number}.")
        supplement_pages = item.get("supplement_pages", [])
        if not isinstance(supplement_pages, list) or len(supplement_pages) > 20:
            raise ValueError(f"Ongeldige CV-aanvulling bij vraag {number}.")
        cleaned.append({"question_number": number, "answer_kind": kind,
                        "answer_text": answer, "cv_max_points": cv_points,
                        "opgaven_max_points": opgaven_points,
                        "supplement_pages": supplement_pages,
                        "points_match": (cv_points == opgaven_points) if cv_points is not None and opgaven_points is not None else None,
                        "reviewed": bool(item.get("reviewed"))})
    if seen != expected_numbers:
        raise ValueError(f"Niet alle CV-vragen zijn opgenomen: {sorted(expected_numbers - seen)}.")
    reviewed_count = sum(item["reviewed"] for item in cleaned)
    return {"questions": cleaned, "reviewed_count": reviewed_count,
            "reviewed_all_questions": reviewed_count == len(cleaned)}
