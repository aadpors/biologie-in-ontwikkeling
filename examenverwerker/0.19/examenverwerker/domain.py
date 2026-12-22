"""Domeinregels voor de examenworkflow.

Alle stappen staan hier op één centrale plek. De volgorde is afgeleid van de
functionele blauwdruk. Door afhankelijkheden expliciet te maken, kan een
wijziging in een eerdere fase nooit stilzwijgend een verouderde latere
goedkeuring laten staan.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class WorkflowStep:
    """Een stap in de vaste verwerkingsvolgorde.

    ``requires`` bevat de sleutels van stappen die eerst afgerond moeten zijn.
    De applicatie gebruikt deze informatie zowel voor de gebruikersinterface
    als voor server-side validatie; de browser kan de volgorde dus niet omzeilen.
    """

    key: str
    title: str
    description: str
    requires: tuple[str, ...] = ()


WORKFLOW: tuple[WorkflowStep, ...] = (
    WorkflowStep("metadata", "Import en documenteigenschappen", "Documenten groeperen en metadata eenmalig bevestigen."),
    WorkflowStep("opgaven_starts", "Vraagstarts opgaven", "Vraagstarts detecteren, toevoegen, verwijderen en verplaatsen.", ("metadata",)),
    WorkflowStep("opgaven_fragments", "Vraagfragmenten opgaven", "Fragmentgrenzen bepalen en visueel controleren.", ("opgaven_starts",)),
    WorkflowStep("erratum", "Erratum verwerken", "Lees errata na de vraag- en contextselecties en bevestig eventuele vervallen vragen.", ("opgaven_fragments",)),
    WorkflowStep("opgaven_analyse", "Vraagtype, punten en opties", "Vraagtype, maximumscore en antwoordopties controleren.", ("opgaven_fragments", "erratum")),
    WorkflowStep("uitwerk_starts", "Vraagstarts uitwerkbijlage", "De structuur van de uitwerkbijlage controleren.", ("metadata",)),
    WorkflowStep("uitwerk_fragments", "Fragmenten uitwerkbijlage", "Fragmenten maken en aan vragen koppelen.", ("uitwerk_starts",)),
    WorkflowStep("cv_starts", "Vraagstarts correctievoorschrift", "Vraagstarts in het correctievoorschrift controleren.", ("metadata",)),
    WorkflowStep("cv_fragments", "Correctievoorschrift verwerken", "Opschonen, uitsnijden en pagina's verticaal samenvoegen.", ("cv_starts",)),
    # De aanvulling is een volwaardig brondocument. Eerst worden de vraagstarts
    # gecontroleerd, daarna de uitsneden. Pas daarna beslist de docent per
    # fragment of het een aanvulling, vervanging of irrelevante passage is.
    WorkflowStep("supplement_starts", "Vraagstarts CV-aanvulling", "Vraagstarts in de aanvulling detecteren en visueel controleren.", ("metadata", "cv_fragments")),
    WorkflowStep("supplement_fragments", "Fragmenten CV-aanvulling", "De aanvulling uitsnijden tot vraagfragmenten en de grenzen controleren.", ("supplement_starts",)),
    WorkflowStep("cv_aanvulling", "Aanvulling samenvoegen", "Per gecontroleerd fragment aanvullen, vervangen of negeren.", ("supplement_fragments",)),
    WorkflowStep("antwoorden", "Antwoordvorm automatisch koppelen", "Neem de antwoordvorm over uit het gecontroleerde vraagtype en lees CV-scores op de achtergrond uit.", ("opgaven_analyse", "cv_fragments", "cv_aanvulling")),
    WorkflowStep("relaties", "Aanvullende controles", "Nummering, documentkoppelingen, maximumscores en volledigheid automatisch controleren; alleen afwijkingen vragen aandacht.", ("uitwerk_fragments", "cv_aanvulling", "antwoorden")),
    # Curriculumrubricering is verplaatst naar de externe BioScope-verwerkingsstap
    # ná publicatie. De legacy-evidence blijft leesbaar in bestaande dossiers.
    WorkflowStep("snippets", "Contexten en snippets automatisch verwerken", "Genereer de definitieve context- en vraagfragmenten op basis van de gecontroleerde koppelingen.", ("relaties",)),
    WorkflowStep("eindcontrole", "Integrale eindcontrole (handmatig)", "Controleer per vraag de gekoppelde bronnen en antwoordvorm en rond de stap handmatig af; scoreverschillen worden in de aanvullende controles afgehandeld.", ("snippets", "erratum")),
    WorkflowStep("publicatie", "Publiceren in examenbibliotheek", "Publiceer het volledig verwerkte examen; curriculumrubricering volgt buiten de lokale workflow.", ("eindcontrole",)),
)

STEP_BY_KEY = {step.key: step for step in WORKFLOW}
# Houd de oude stap alleen beschikbaar voor compatibiliteit met bestaande
# databases en oudere API-clients. Zij staat bewust niet in WORKFLOW en wordt
# dus niet meer in de werkruimte of als publicatievoorwaarde getoond.
STEP_BY_KEY["rubricering"] = WorkflowStep(
    "rubricering",
    "Curriculumrubricering (legacy)",
    "Historisch opgeslagen bewijs; nieuwe rubricering wordt na publicatie extern uitgevoerd.",
    ("relaties",),
)


def unmet_requirements(step_key: str, completed: Iterable[str]) -> list[str]:
    """Geef de nog niet afgeronde voorgangers van een workflowstap terug."""
    step = STEP_BY_KEY[step_key]
    done = set(completed)
    return [key for key in step.requires if key not in done]



def changed_question_start_numbers(
    approved_review: dict | None,
    current_review: dict | None,
) -> list[int]:
    """Geef vraagnummers terug van gewijzigde kandidaten in een heropende review.

    Kandidaten worden op hun stabiele ID vergeleken. Zowel oude als nieuwe
    vraagnummers worden gerapporteerd, zodat ook een hernummering zichtbaar is.
    """
    approved = approved_review if isinstance(approved_review, dict) else {}
    current = current_review if isinstance(current_review, dict) else {}
    old_items = approved.get("candidates", [])
    new_items = current.get("candidates", [])
    old_items = [item for item in old_items if isinstance(item, dict)]
    new_items = [item for item in new_items if isinstance(item, dict)]

    def keyed(items: list[dict]) -> dict[str, dict]:
        result = {}
        for index, item in enumerate(items):
            key = str(item.get("id") or f"__index_{index}")
            result[key] = item
        return result

    old_by_id = keyed(old_items)
    new_by_id = keyed(new_items)
    changed: set[int] = set()
    for candidate_id in old_by_id.keys() | new_by_id.keys():
        old_item = old_by_id.get(candidate_id)
        new_item = new_by_id.get(candidate_id)
        if old_item == new_item:
            continue
        for item in (old_item, new_item):
            if not item:
                continue
            try:
                number = int(item.get("question_number"))
            except (TypeError, ValueError):
                continue
            if 1 <= number <= 60:
                changed.add(number)
    return sorted(changed)



def changed_question_start_details(
    approved_review: dict | None,
    current_review: dict | None,
) -> list[dict]:
    """Beschrijf gewijzigde vraagstarts met vraagnummers, pagina's en wijzigingstype."""
    approved = approved_review if isinstance(approved_review, dict) else {}
    current = current_review if isinstance(current_review, dict) else {}

    def keyed(items: list) -> dict[str, dict]:
        result: dict[str, dict] = {}
        for index, item in enumerate(items):
            if isinstance(item, dict):
                key = str(item.get("id") or f"__index_{index}")
                result[key] = item
        return result

    old_by_id = keyed(approved.get("candidates", []))
    new_by_id = keyed(current.get("candidates", []))
    details: dict[tuple[int, str], dict] = {}
    for candidate_id in old_by_id.keys() | new_by_id.keys():
        old_item = old_by_id.get(candidate_id)
        new_item = new_by_id.get(candidate_id)
        if old_item == new_item:
            continue
        if old_item is None:
            change_label = "toegevoegd"
        elif new_item is None:
            change_label = "verwijderd"
        else:
            changed_fields = {
                field for field in ("question_number", "page_index", "pdf_bbox", "accepted", "removed")
                if old_item.get(field) != new_item.get(field)
            }
            labels = []
            if "question_number" in changed_fields:
                labels.append("vraagnummer gewijzigd")
            if changed_fields.intersection({"page_index", "pdf_bbox"}):
                labels.append("positie gewijzigd")
            if changed_fields.intersection({"accepted", "removed"}):
                labels.append("acceptatie gewijzigd")
            change_label = ", ".join(labels) or "reviewgegevens gewijzigd"

        for item in (old_item, new_item):
            if not item:
                continue
            try:
                number = int(item.get("question_number"))
            except (TypeError, ValueError):
                continue
            if not 1 <= number <= 60:
                continue
            try:
                page_number = int(item.get("page_index")) + 1
            except (TypeError, ValueError):
                page_number = None
            key = (number, change_label)
            row = details.setdefault(key, {
                "question_number": number,
                "page_numbers": [],
                "change": change_label,
            })
            if page_number is not None and page_number not in row["page_numbers"]:
                row["page_numbers"].append(page_number)

    return sorted(
        (
            {**item, "page_numbers": sorted(item["page_numbers"])}
            for item in details.values()
        ),
        key=lambda item: (item["question_number"], item["change"]),
    )


def invalidate_dependents(changed_key: str) -> list[str]:
    """Bepaal transitief welke stappen opnieuw gecontroleerd moeten worden.

    De gewijzigde stap zelf wordt niet opgenomen: die wordt opnieuw uitgevoerd.
    Een breadth-first traversal voorkomt dat een afhankelijke stap die via
    meerdere routes bereikbaar is dubbel wordt geretourneerd.
    """
    invalid = set()
    frontier = [changed_key]
    while frontier:
        current = frontier.pop(0)
        for step in WORKFLOW:
            if current in step.requires and step.key not in invalid:
                invalid.add(step.key)
                frontier.append(step.key)
    return [step.key for step in WORKFLOW if step.key in invalid]
