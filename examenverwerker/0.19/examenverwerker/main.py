"""HTTP-laag en samenhangende gebruikersflow van de Examenverwerker.

De browser praat uitsluitend met deze API. Daardoor gelden dezelfde
validatieregels voor handelingen vanuit de interface en voor directe API-
aanroepen. De volgende ontwikkeliteraties kunnen de inhoud van afzonderlijke
workflowstappen uitbreiden zonder de examenbibliotheek of opslag te vervangen.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import re
import shutil
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock, Thread
from typing import Any

import fitz
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, FileResponse, Response
from fastapi.staticfiles import StaticFiles
from PIL import Image

from .domain import (WORKFLOW, STEP_BY_KEY, unmet_requirements, invalidate_dependents,
                     changed_question_start_numbers, changed_question_start_details)
from .metadata import suggest_metadata
from .errata import analyse_erratum_pdf
from .question_detection import detect_question_starts, validate_review
from .question_fragments import (generate_question_fragments, build_stitched_exam,
                                  _map_cv_cleaned_row_to_source, _map_cv_source_row_to_cleaned,
                                  propose_stitched_question_selections, normalise_stitched_selections,
                                  cv_content_end_page, cv_model_start,
                                  trim_bottom_whitespace, _scripted_pdf_bold_text)
from .question_analysis import (analyse_questions, detect_closed_answer_form,
                                detect_closed_answer_number_range, detect_closed_answer_options,
                                _ocr_image_text, validate_question_analysis,
                                build_question_analysis_feedback)
from .answer_detection import (analyse_answers, answer_kind_for_question_type,
                               detect_cv_max_points, validate_answer_review,
                               build_answer_review_feedback)
from .cv_supplement import (
    analyse_supplement, validate_supplement_review,
    build_supplement_fragment_feedback, detect_unconditional_score_overrides,
    score_override_covers_fragment, replace_cv_comment_block,
    extract_replacement_comments, last_comment_heading_line_index,
    replacement_comment_line_span, compose_replaced_comment_image,
)
from .context_detection import (generate_context_candidates, validate_context_review,
                                 _page_starts_new_context, assign_context_group_question_numbers,
                                 preserve_context_group_metadata,
                                 context_question_numbers_for_publication)
from .storage import Store, resolve_shared_data_root
from .visual_boundary_audit import (
    build_visual_boundary_audit,
    _historical_feedback_baseline,
    _stable_exam_key,
    _visual_audit_input_signature,
)
from .stitched_visual_features import (
    build_stitched_visual_index, boundary_visual_features,
    stitched_selection_visual_features, close_visual_index,
)
from . import __version__
from .diagnostics import record_exam_diagnostic_event
from .browser_sessions import browser_sessions
from .learning import (question_start_features, build_learning_profile, learned_adjustment,
                       latest_feedback_snapshots,
                       build_boundary_learning_profile, build_context_learning_profile,
                       apply_context_range_learning, learned_boundary_overrides,
                       apply_stitched_boundary_learning,
                       apply_stitched_context_learning, stitched_boundary_layout_features,
                       build_stitched_boundary_feedback, build_manual_boundary_reference_feedback,
                       apply_stitched_manual_reference_learning, build_context_range_feedback,
                       restore_question_context_overlaps)
from .github_sync import (DEFAULT_BRANCH, GitHubSyncError,
                          get_status as get_github_sync_status,
                          restore_remote_data,
                          save_configuration as save_github_sync_configuration,
                          run_now as run_github_sync_now,
                          start_background_sync)
from .rubricering_ai import (
    RubriceringAIError, ai_configuration,
    rubricate_exam_questions, rubricering_fingerprints,
)

ROOT = Path(__file__).resolve().parent.parent
RUBRICERING_TAXONOMY_PATH = ROOT / "rubricering-taxonomy.json"


def _load_rubricering_config(level: str, year: int) -> dict[str, Any] | None:
    """Laad het actuele en toekomstige examenprogramma voor havo en vwo.

    Historische examenopgaven 2021–2027 worden onafhankelijk van hun
    oorspronkelijke syllabus vergeleken met de actuele CvTE-basis en het
    SLO-conceptprogramma versie 2. SE/CE-allocatie wordt niet als filter gebruikt.
    """
    try:
        data = json.loads(RUBRICERING_TAXONOMY_PATH.read_text(encoding="utf-8"))
        year_number = int(year)
    except (OSError, json.JSONDecodeError, TypeError, ValueError):
        return None
    level_key = str(level).lower()
    # Voor alle historische havo- en vwo-examens wordt dezelfde inhoudelijke
    # vergelijking uitgevoerd: het actuele CvTE-programma én het toekomstige
    # SLO-conceptprogramma. Jaargebonden historische syllabi zijn geen doel
    # voor de nieuwe curriculumrubricering.
    if level_key in {"havo", "vwo"} and 2021 <= year_number <= 2027:
        frameworks = data.get("programmeFrameworks", {}).get(level_key, {})
        current = frameworks.get("current")
        future = frameworks.get("from2029")
        if current and current.get("endterms") and future and future.get("endterms"):
            return {
                "mode": "dual_programme",
                "themes": data.get("themes", []),
                "current": current,
                "future": future,
            }
    year_taxonomy = data.get("levels", {}).get(level_key, {}).get(str(year_number))
    if year_taxonomy:
        return {
            "mode": "year_specific",
            "themes": data.get("themes", []),
            "current": year_taxonomy,
            "future": None,
        }
    return None


def _load_rubricering_taxonomy(level: str, year: int) -> dict[str, Any] | None:
    """Compatibiliteitshelper voor de bestaande jaargebonden rubricering."""
    config = _load_rubricering_config(level, year)
    return config.get("current") if config else None


def _suggest_rubricering_assignment(
    analysis_item: dict[str, Any],
    answer_item: dict[str, Any],
    taxonomy: dict[str, Any],
    themes: list[str],
) -> dict[str, Any]:
    """Doe een voorzichtige trefwoordsuggestie; dit is nooit een docentbevestiging."""
    source_parts = [
        answer_item.get("answer_text", ""),
        analysis_item.get("question_text", ""),
        analysis_item.get("prompt", ""),
        analysis_item.get("text", ""),
        analysis_item.get("ocr_text", ""),
    ]
    options = analysis_item.get("options", [])
    if isinstance(options, list):
        source_parts.extend(
            item.get("text", "") for item in options if isinstance(item, dict)
        )
    source_text = " ".join(str(part or "") for part in source_parts).lower()
    source_tokens = set(re.findall(r"[a-z0-9]{4,}", source_text))
    stopwords = {
        "de", "het", "een", "van", "voor", "door", "naar", "met", "bij",
        "dat", "wat", "waar", "welke", "wordt", "zijn", "heeft", "heeft",
        "kan", "kunnen", "moet", "worden", "hier", "daar", "deze", "dit",
        "juist", "onjuist", "antwoord", "noem", "geef", "beschrijf",
        "verklaar", "leg", "uit", "per", "punt", "punten", "voorbeeld",
        "voorbeelden", "kenmerk", "kenmerken", "organisme", "organismen",
    }
    source_tokens -= stopwords
    if not source_tokens:
        return {}

    ranked = []
    for endterm in taxonomy.get("endterms", []):
        phrases = [
            str(endterm.get("title", "")),
            str(endterm.get("label", "")),
            *(str(item) for item in endterm.get("concepts", [])),
        ]
        candidate_tokens = set()
        phrase_hits = []
        for phrase in phrases:
            normalized = phrase.lower().strip()
            tokens = set(re.findall(r"[a-z0-9]{4,}", normalized)) - stopwords
            candidate_tokens.update(tokens)
            if len(normalized) >= 6 and normalized in source_text:
                phrase_hits.append(normalized)
        overlap = source_tokens & candidate_tokens
        score = len(overlap) * 2 + len(phrase_hits) * 5
        if score:
            ranked.append((score, endterm, sorted(overlap), phrase_hits))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked:
        return {}
    best_score, best, matched, phrase_hits = ranked[0]
    second_score = ranked[1][0] if len(ranked) > 1 else 0
    if best_score < 2 or (best_score == second_score):
        return {}

    concepts = [str(item) for item in best.get("concepts", [])]
    concept_scores = []
    for concept in concepts:
        tokens = set(re.findall(r"[a-z0-9]{4,}", concept.lower())) - stopwords
        phrase_match = concept.lower() in source_text if len(concept) >= 6 else False
        concept_scores.append((len(tokens & source_tokens) * 2 + (5 if phrase_match else 0), concept))
    concept_scores.sort(reverse=True)
    if not concept_scores or concept_scores[0][0] == 0:
        if len(concepts) != 1:
            return {}
        selected_concept = concepts[0]
    else:
        if len(concept_scores) > 1 and concept_scores[0][0] == concept_scores[1][0]:
            return {}
        selected_concept = concept_scores[0][1]

    suggested_theme = str(best.get("suggestedTheme", "")).strip()
    if suggested_theme not in set(themes):
        return {}
    return {
        "theme": suggested_theme,
        "concept": selected_concept,
        "end": str(best.get("label", "")),
        "source": "automatic-keyword-suggestion",
        "reviewed": False,
        "confidence": "high" if best_score >= 5 and best_score - second_score >= 2 else "indicative",
        "reason": "Herkenbare inhoudstermen: " + ", ".join(matched[:5]),
    }


def _rubricering_assignment_error(assignment: dict[str, Any], taxonomy: dict[str, Any]) -> str | None:
    current = assignment.get("current_programme")
    if isinstance(current, dict) and current.get("status") == "no_direct_match":
        reason = str(current.get("reason", "")).strip()
        if len(reason) < 20:
            return "Onderbouw waarom de vraag geen directe koppeling aan het actuele examenprogramma heeft."
        if len(reason) > 1000:
            return "De motivering bij geen directe koppeling is te lang."
        return None
    themes = set(taxonomy.get("themes", []))
    endterms = {item.get("label"): item for item in taxonomy.get("endterms", [])}
    theme = str(assignment.get("theme", "")).strip()
    end = str(assignment.get("end", "")).strip()
    concept = str(assignment.get("concept", "")).strip()
    if theme not in themes:
        return "Kies een geldig thema."
    endterm = endterms.get(end)
    if not endterm:
        return "Kies een geldige eindterm uit de syllabus."
    if concept not in set(endterm.get("concepts", [])):
        return "Kies een deelconcept dat bij de geselecteerde eindterm hoort."
    return None


def _future_programme_assignment_error(
    assignment: dict[str, Any] | None, framework: dict[str, Any]
) -> str | None:
    """Controleer een docentbevestigde koppeling aan het SLO-conceptprogramma."""
    if not isinstance(assignment, dict) or assignment.get("reviewed") is not True:
        return "Er ontbreekt een automatisch beoordeelde koppeling aan het nieuwe examenprogramma."
    status = assignment.get("status")
    if assignment.get("source") != framework.get("id"):
        return "De bron van de koppeling aan het nieuwe programma klopt niet."
    if status == "no_direct_match":
        reason = str(assignment.get("reason", "")).strip()
        if len(reason) < 20:
            return "De AI-motivering voor geen directe koppeling aan het nieuwe programma is onvolledig."
        if len(reason) > 1000:
            return "De toelichting bij geen directe koppeling is te lang."
        return None
    if status != "mapped":
        return "Kies een eindterm uit het nieuwe examenprogramma of onderbouw dat er geen directe koppeling is."
    terms = {
        str(item.get("id")): item for item in framework.get("endterms", [])
        if isinstance(item, dict) and item.get("id")
    }
    # Meerdere inhoudelijk relevante eindtermen zijn toegestaan. De oude
    # enkelvoudige velden blijven als compatibiliteitsanker aanwezig.
    raw_matches = assignment.get("matches")
    has_multi_matches = isinstance(raw_matches, list) and bool(raw_matches)
    matches = raw_matches if has_multi_matches else [assignment]
    if len(matches) > 5:
        return "Er zijn meer dan vijf toekomstige eindtermen aan één vraag gekoppeld."
    seen = set()
    for match in matches:
        if not isinstance(match, dict):
            return "Een toekomstige eindtermkoppeling heeft een ongeldig formaat."
        identifier = str(match.get("endterm_id") or assignment.get("endterm_id") or "")
        term = terms.get(identifier)
        if not term or identifier in seen:
            return "Een gekozen eindterm uit het nieuwe programma ontbreekt of komt dubbel voor."
        seen.add(identifier)
        for field in ("subdomain_code", "subdomain"):
            if str(match.get(field, "")) != str(term.get(field, "")):
                return "De opgeslagen nieuwe-programmakoppeling wijkt af van de SLO-bron."
        if has_multi_matches:
            if len(str(match.get("rationale") or "").strip()) < 15:
                return "Een AI-koppeling aan het nieuwe programma mist de inhoudelijke onderbouwing."
            if len(str(match.get("evidence") or "").strip()) < 3:
                return "Een AI-koppeling aan het nieuwe programma mist concreet vraagbewijs."
    return None


def _current_programme_matches_error(
    assignment: dict[str, Any], taxonomy: dict[str, Any]
) -> str | None:
    programme = assignment.get("current_programme")
    is_ai_assignment = assignment.get("source") == "ai-rubricering"
    if is_ai_assignment:
        if not isinstance(programme, dict) or programme.get("reviewed") is not True:
            return "De automatische koppeling aan het actuele programma ontbreekt."
        if programme.get("source") != taxonomy.get("id"):
            return "De actuele programmakoppeling hoort niet bij de gebruikte taxonomieversie."
        if programme.get("status") not in {"mapped", "no_direct_match"}:
            return "De actuele AI-rubricering heeft geen geldige inhoudelijke status."
    if isinstance(programme, dict) and programme.get("status") == "no_direct_match":
        reason = str(programme.get("reason") or "").strip()
        if len(reason) < 20 or len(reason) > 1000:
            return "Een geen-directe-koppeling aan het actuele programma mist een geldige motivering."
        return None
    matches = assignment.get("current_programme_matches")
    if not isinstance(matches, list) or not matches:
        if is_ai_assignment:
            return "De automatische koppeling aan het actuele programma bevat geen eindtermen."
        return None  # legacy enkelvoudige rubriceringen blijven geldig
    if len(matches) > 5:
        return "Er zijn meer dan vijf actuele eindtermen aan één vraag gekoppeld."
    terms = {
        str(item.get("code")): item for item in taxonomy.get("endterms", [])
        if isinstance(item, dict) and item.get("code")
    }
    seen = set()
    themes = set(taxonomy.get("themes", []))
    for match in matches:
        if not isinstance(match, dict):
            return "Een actuele eindtermkoppeling heeft een ongeldig formaat."
        code = str(match.get("code") or "")
        term = terms.get(code)
        if not term or code in seen:
            return "Een actuele eindterm ontbreekt of komt dubbel voor."
        seen.add(code)
        if match.get("concept") not in set(term.get("concepts", [])):
            return "Een gekozen concept hoort niet bij de actuele eindterm."
        if match.get("theme") not in themes:
            return "Een actuele eindterm heeft geen geldig Bioscope-thema."
        if len(str(match.get("rationale") or "").strip()) < 15:
            return "Een AI-koppeling aan het actuele programma mist inhoudelijke onderbouwing."
        if len(str(match.get("evidence") or "").strip()) < 3:
            return "Een AI-koppeling aan het actuele programma mist concreet vraagbewijs."
    return None


# De opslag staat buiten de versie-map. Bij de eerste start van 0.17 wordt
# een bestaande 0.13-opslag automatisch gekopieerd als er nog geen gedeelde
# gegevensmap bestaat. Daardoor blijven eerder geïmporteerde examens behouden.
_data_override = __import__("os").environ.get("EXAMENVERWERKER_DATA")
DATA = Path(_data_override).resolve() if _data_override else resolve_shared_data_root(ROOT)

# Remote herstel wordt pas na het starten van de HTTP-server op de
# achtergrond uitgevoerd. Zo blijft de lokale interface bereikbaar wanneer
# GitHub traag of tijdelijk onbereikbaar is. De synchronisatiewerker herstelt
# eerst de remote basis en mag pas daarna uploaden.
STORE = Store(DATA)
app = FastAPI(title="Examenverwerker", version=__version__)

# Serialiseer herstel van ontbrekende afgeleide fragment-PNG's.
_fragment_image_rebuild_lock = Lock()

# Houd langlopende workflowverzoeken zichtbaar in het lokale serverlog.
# Dit meet geen inhoud en verandert de verwerking niet; het maakt wel duidelijk
# of stap 4, een CV-stap of de eindcontrole de wachttijd veroorzaakt.
_performance_logger = logging.getLogger("examenverwerker.performance")
# Uvicorn gebruikt standaard geen INFO-niveau voor applicatieloggers; stel het
# expliciet in zodat de gemeten doorlooptijden ook in de lokale console staan.
_performance_logger.setLevel(logging.INFO)


def _record_learning_feedback_if_changed(
    exam_id: str,
    stage: str,
    source_hash: str,
    automatic: dict[str, Any],
    accepted: dict[str, Any],
    summary: dict[str, Any],
) -> bool:
    """Append alleen een nieuwe inhoudelijke reviewrevisie, niet elke autosave."""
    latest = latest_feedback_snapshots(STORE.list_fragment_feedback(stage))
    previous = next((
        record for record in latest
        if str(record.get("exam_id") or "") == str(exam_id)
        and record.get("source_hash") == source_hash
    ), None)
    if (
        previous
        and previous.get("automatic") == automatic
        and previous.get("accepted") == accepted
    ):
        return False
    STORE.record_fragment_feedback(
        exam_id, stage, source_hash, automatic, accepted, summary
    )
    return True



# Alleen deze vaste categorieën mogen in een automatische grensnulmeting worden
# teruggestuurd en opgeslagen. Tekst, labels, broncoördinaten en afbeeldingsdata
# horen niet in het leerprofiel.
_VISUAL_BOUNDARY_VALUES = {
    "page_shape": {"portrait", "landscape", "square"},
    "page_zone": {"upper", "middle", "lower"},
    "page_furniture_region": {"header", "footer", "none"},
    "white_band": {"none", "thin", "normal", "broad"},
    "horizontal_rule": {"none", "short", "wide", "full"},
    "frame_edge": {"yes", "no"},
    "heading_style": {"none", "plain", "large", "bold", "large_bold", "uppercase", "numbered"},
    "heading_side": {"none", "above", "below"},
    "repeated_furniture": {"none", "header", "footer"},
    "inner_ink_density": {"unknown", "low", "medium", "high"},
    "outer_ink_density": {"unknown", "low", "medium", "high"},
    "inner_ink_density_wide": {"unknown", "low", "medium", "high"},
    "outer_ink_density_wide": {"unknown", "low", "medium", "high"},
    "frame_position": {"none", "full", "inset", "left", "right", "inner"},
    "frame_span": {"none", "wide", "medium", "narrow"},
    "rule_distance": {"none", "touching", "near", "mid", "far"},
    "heading_distance": {"none", "touching", "near", "mid", "far"},
    "inner_text_distance": {"none", "touching", "near", "mid", "far"},
    "outer_text_distance": {"none", "touching", "near", "mid", "far"},
    "structural_text_side": {"none", "inner", "outer"},
    "page_frame_pattern": {"none", "upper", "middle", "lower", "multiple"},
    "page_rule_pattern": {"none", "upper", "middle", "lower", "multiple"},
    "page_heading_pattern": {"none", "upper", "middle", "lower", "multiple"},
    "page_text_density": {"sparse", "medium", "dense"},
    "page_whitespace_rhythm": {"unknown", "compact", "regular", "spacious"},
}
_GEOMETRY_BOUNDARY_VALUES = {
    "vertical_zone": {"upper", "middle", "lower"},
    "fragment_height_band": {"short", "medium", "long"},
    "page_shape": {"portrait", "landscape", "square"},
    "top_whitespace_band": {"thin", "normal", "broad", "unknown"},
    "bottom_whitespace_band": {"thin", "normal", "broad", "unknown"},
}


def _clean_boundary_feature_map(value: Any, allowed: dict[str, set[str]]) -> dict[str, str]:
    if not isinstance(value, dict):
        return {}
    return {
        key: item
        for key, choices in allowed.items()
        if isinstance((item := value.get(key)), str) and item in choices
    }


def _attach_stitched_visual_features(
    selections: list[dict[str, Any]],
    visual_index: dict[str, Any],
    page_metadata: list[dict[str, Any]],
    white_rows: list[Any],
) -> list[dict[str, Any]]:
    """Annotate raw proposals with independent top- and bottom-edge features."""
    for selection in selections:
        if selection.get("type") not in {"vraag", "context"}:
            continue
        geometry = stitched_boundary_layout_features(
            selection, page_metadata, white_rows
        )
        visual = stitched_selection_visual_features(visual_index, selection)
        selection["layout_features"] = geometry
        selection["start_layout_features"] = visual.get("top", {})
        selection["end_layout_features"] = visual.get("bottom", {})
    return selections


def _clean_stitched_boundary_baseline(
    value: Any,
    *,
    image_height: int,
    white_rows: list[Any],
    allow_context: bool,
) -> list[dict[str, Any]]:
    """Valideer en verklein een nulmeting die de browser terugstuurt."""
    if not isinstance(value, list) or len(value) > 160:
        return []
    cleaned = []
    for index, item in enumerate(value):
        if not isinstance(item, dict):
            continue
        kind = item.get("type")
        if kind not in ({"vraag", "context"} if allow_context else {"vraag"}):
            continue
        try:
            raw_top, raw_bottom = float(item["top"]), float(item["bottom"])
            if not math.isfinite(raw_top) or not math.isfinite(raw_bottom):
                continue
            top, bottom = int(raw_top), int(raw_bottom)
            if raw_top != top or raw_bottom != bottom:
                continue
        except (KeyError, TypeError, ValueError, OverflowError):
            continue
        if not (0 <= top < bottom < image_height):
            continue
        if not _is_white_boundary(top, white_rows) or not _is_white_boundary(bottom, white_rows):
            continue
        raw_numbers = item.get("question_numbers")
        if not isinstance(raw_numbers, list):
            continue
        numbers = sorted({
            number for number in raw_numbers
            if isinstance(number, int) and not isinstance(number, bool) and 1 <= number <= 60
        })
        if kind == "vraag" and not numbers:
            continue
        cleaned.append({
            "id": str(item.get("id") or f"baseline-{index + 1}")[:128],
            "type": kind,
            "top": top,
            "bottom": bottom,
            "question_numbers": numbers,
            "page_number": (
                int(item["page_number"])
                if isinstance(item.get("page_number"), int) and not isinstance(item.get("page_number"), bool)
                else None
            ),
            "layout_features": _clean_boundary_feature_map(
                item.get("layout_features"), _GEOMETRY_BOUNDARY_VALUES
            ),
            "start_layout_features": _clean_boundary_feature_map(
                item.get("start_layout_features"), _VISUAL_BOUNDARY_VALUES
            ),
            "end_layout_features": _clean_boundary_feature_map(
                item.get("end_layout_features"), _VISUAL_BOUNDARY_VALUES
            ),
        })
    return cleaned


def _boundary_baseline_from_request(
    payload: dict[str, Any],
    previous_evidence: dict[str, Any],
    *,
    image_hash: str,
    image_height: int,
    white_rows: list[Any],
    allow_context: bool,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], str]:
    """Kies alleen een automatische nulmeting die bij exact deze stitchafbeelding hoort."""
    same_image = (
        previous_evidence.get("automatic_stitched_image_sha256") == image_hash
    )
    payload_image_hash = payload.get("boundary_baseline_image_sha256")
    payload_matches_image = payload_image_hash == image_hash
    source = payload.get("boundary_baseline_source")

    if source == "reset":
        return [], [], "reset"
    if source == "manual_only":
        return [], [], "manual_only"
    if (
        source == "reconstructed_current_detector"
        and previous_evidence.get("stitched_selections")
    ):
        return [], [], "manual_only"

    # Een client kan nog een oude nulmeting meesturen nadat de stitchafbeelding
    # intussen is vernieuwd. Coördinaten uit die versie zijn nooit vergelijkbaar.
    if not payload_matches_image and not same_image:
        # Zonder een bij deze afbeelding horende, daadwerkelijk getoonde
        # automatische nulmeting is er geen geldige vergelijking. Ook bij een
        # eerste handmatige review reconstrueren we die nulmeting niet achteraf.
        return [], [], "manual_only"

    displayed_raw = (
        payload.get("automatic_stitched_selections")
        if payload_matches_image else None
    )
    detector_raw = (
        payload.get("detector_stitched_selections")
        if payload_matches_image else None
    )
    if not isinstance(displayed_raw, list) and same_image:
        displayed_raw = previous_evidence.get("automatic_stitched_selections")
    if not isinstance(detector_raw, list) and same_image:
        detector_raw = previous_evidence.get("detector_stitched_selections")

    allowed_sources = {
        "captured_displayed_proposal", "reconstructed_current_detector",
    }
    if not isinstance(source, str) or source not in allowed_sources:
        source = previous_evidence.get("boundary_baseline_source")
    if source not in allowed_sources:
        source = "captured_displayed_proposal" if payload_matches_image else "manual_only"
    if (
        source == "reconstructed_current_detector"
        and previous_evidence.get("stitched_selections")
    ):
        return [], [], "manual_only"

    displayed = _clean_stitched_boundary_baseline(
        displayed_raw, image_height=image_height, white_rows=white_rows,
        allow_context=allow_context,
    )
    detector = _clean_stitched_boundary_baseline(
        detector_raw, image_height=image_height, white_rows=white_rows,
        allow_context=allow_context,
    )

    # Zonder oorspronkelijke automatische grens is er niets zinnigs te
    # vergelijken. Een herberekende detectoruitkomst is geen vervanging van de
    # voorstellen die de docent destijds daadwerkelijk heeft aangepast.
    if not displayed:
        # Een lege voorstellenlijst is geen automatische grensbasis. Bewaar
        # uitsluitend de handmatige eindselectie als visueel referentievoorbeeld.
        return [], [], "manual_only"
    return displayed, detector, source



def _apply_manual_reference_to_new_proposals(
    source_path: Path,
    stitched_path: Path,
    metadata: dict[str, Any],
    document_type: str,
    selections: list[dict[str, Any]],
    white_rows: list[Any],
) -> list[dict[str, Any]]:
    """Gebruik eerdere handmatige eindgrenzen als visuele referentie voor nieuwe voorstellen."""
    if not selections:
        return selections
    all_profiles = build_boundary_learning_profile(STORE.list_fragment_feedback())
    profiles_by_type = {
        "vraag": all_profiles.get(f"{document_type}_stitched_pixels", {}),
    }
    if document_type == "opgaven":
        profiles_by_type["context"] = all_profiles.get(
            "opgaven_stitched_context_pixels", {}
        )
    if not any(
        profile.get("manual_reference_profiles")
        for profile in profiles_by_type.values()
    ):
        return selections

    visual_index = None
    try:
        visual_index = build_stitched_visual_index(
            source_path, stitched_path, metadata.get("pages", []), white_rows,
            render_scale=1.25,
        )
        return apply_stitched_manual_reference_learning(
            selections,
            profiles_by_type,
            white_rows,
            int(metadata["height"]),
            lambda y, edge: boundary_visual_features(visual_index, y, edge),
            metadata.get("pages", []),
        )
    except (OSError, ValueError, RuntimeError, fitz.FileDataError):
        # Zonder betrouwbare visuele index gebruiken we geen referentiecorrectie.
        return selections
    finally:
        if visual_index is not None:
            close_visual_index(visual_index)


def _record_manual_only_stitched_feedback(
    exam_id: str,
    document_type: str,
    image_hash: str,
    source_path: Path,
    stitched_path: Path,
    metadata: dict[str, Any],
    white_rows: list[Any],
    final_selections: list[dict[str, Any]],
    *,
    selection_types: set[str] | None = None,
) -> str:
    """Leg alleen de visuele eigenschappen van de laatste handmatige grenzen vast."""
    visual_index = None
    try:
        try:
            visual_index = build_stitched_visual_index(
                source_path, stitched_path, metadata.get("pages", []), white_rows,
                render_scale=1.25,
            )
        except (OSError, ValueError, RuntimeError, fitz.FileDataError):
            visual_index = None

        selections_by_kind = {
            "vraag": [
                item for item in final_selections
                if item.get("type") == "vraag"
                and (selection_types is None or "vraag" in selection_types)
            ],
            "context": [
                item for item in final_selections
                if item.get("type") == "context"
                and (selection_types is None or "context" in selection_types)
            ],
        }
        stages = {
            "vraag": f"fragment_boundaries:{document_type}_stitched_pixels",
            "context": "fragment_boundaries:opgaven_stitched_context_pixels",
        }
        for kind, selected in selections_by_kind.items():
            if kind == "context" and document_type != "opgaven":
                continue
            feedback = build_manual_boundary_reference_feedback(
                selected, metadata.get("pages", []), white_rows,
                selection_type=kind, visual_index=visual_index,
            )
            if feedback:
                _record_learning_feedback_if_changed(
                    exam_id, stages[kind], image_hash,
                    feedback["automatic"], feedback["accepted"], feedback["summary"],
                )
    finally:
        if visual_index is not None:
            close_visual_index(visual_index)

    return hashlib.sha256(json.dumps(
        {
            "image": image_hash,
            "baseline_source": "manual_only",
            "selections": final_selections,
        },
        sort_keys=True, ensure_ascii=False, separators=(",", ":"),
    ).encode("utf-8")).hexdigest()


def _boundary_baseline_covers_review(
    baseline: list[dict[str, Any]],
    selections: list[dict[str, Any]],
) -> bool:
    """Controleer dat de automatische nulmeting alle huidige eindselecties afdekt."""
    expected_questions = {
        int(number)
        for item in selections if item.get("type") == "vraag"
        for number in item.get("question_numbers", [])
        if isinstance(number, int) and not isinstance(number, bool)
    }
    available_questions = {
        int(number)
        for item in baseline if item.get("type") == "vraag"
        for number in item.get("question_numbers", [])
        if isinstance(number, int) and not isinstance(number, bool)
    }
    if expected_questions:
        # Contexten kunnen handmatig zijn toegevoegd, samengevoegd of anders
        # gegroepeerd dan het oorspronkelijke automatische voorstel. Dat mag
        # geldige vraaggrenzen niet blokkeren: contextfeedback wordt hieronder
        # alleen per exact overeenkomende groep gekoppeld.
        return expected_questions.issubset(available_questions)

    expected_contexts = {
        tuple(sorted({
            int(number) for number in item.get("question_numbers", [])
            if isinstance(number, int) and not isinstance(number, bool)
        }))
        for item in selections if item.get("type") == "context"
    }
    available_contexts = {
        tuple(sorted({
            int(number) for number in item.get("question_numbers", [])
            if isinstance(number, int) and not isinstance(number, bool)
        }))
        for item in baseline if item.get("type") == "context"
    }
    return bool(expected_contexts) and expected_contexts.issubset(available_contexts)


def _record_paired_stitched_review_feedback(
    exam_id: str,
    document_type: str,
    image_hash: str,
    source_path: Path,
    stitched_path: Path,
    metadata: dict[str, Any],
    white_rows: list[Any],
    baseline: list[dict[str, Any]],
    selections: list[dict[str, Any]],
    *,
    baseline_source: str,
) -> int:
    """Sla geldige automatische-versus-handmatige vergelijkingen per randsoort op."""
    visual_index = build_stitched_visual_index(
        source_path, stitched_path, metadata.get("pages", []), white_rows,
        render_scale=1.25,
    )
    added = 0
    try:
        question_feedback = build_stitched_boundary_feedback(
            baseline, selections, metadata.get("pages", []), white_rows,
            visual_index=visual_index,
        )
        if question_feedback:
            question_feedback["summary"]["baseline_source"] = baseline_source
            if _record_learning_feedback_if_changed(
                exam_id,
                f"fragment_boundaries:{document_type}_stitched_pixels",
                image_hash,
                question_feedback["automatic"],
                question_feedback["accepted"],
                question_feedback["summary"],
            ):
                added += 1

        # Contexten van het opgavendocument hebben een eigen leerprofiel.
        # Vergelijk ze als volledige groep; vraagfragmenten blijven per vraag.
        if document_type == "opgaven":
            automatic_by_group = {
                tuple(sorted(int(number) for number in item.get("question_numbers", []))): item
                for item in baseline if item.get("type") == "context"
            }
            automatic_context_examples = []
            accepted_context_examples = []
            matched_context_groups = set()
            unmatched_context_selections = []
            for accepted_item in selections:
                if accepted_item.get("type") != "context":
                    continue
                group = tuple(sorted(
                    int(number) for number in accepted_item.get("question_numbers", [])
                ))
                proposal = automatic_by_group.get(group)
                if proposal is None:
                    unmatched_context_selections.append(accepted_item)
                    continue
                matched_context_groups.add(group)
                auto_top = int(proposal["top"])
                auto_bottom = int(proposal["bottom"])
                accepted_top = int(accepted_item["top"])
                accepted_bottom = int(accepted_item["bottom"])
                automatic_context_examples.append({
                    "question_numbers": list(group),
                    "top": auto_top,
                    "bottom": auto_bottom,
                    "start_layout_features": boundary_visual_features(
                        visual_index, auto_top, "top"
                    ),
                    "end_layout_features": boundary_visual_features(
                        visual_index, auto_bottom, "bottom"
                    ),
                })
                accepted_context_examples.append({
                    "question_numbers": list(group),
                    "start_offset": round(accepted_top - auto_top, 2),
                    "end_offset": round(accepted_bottom - auto_bottom, 2),
                    "start_layout_features": boundary_visual_features(
                        visual_index, auto_top, "top"
                    ),
                    "end_layout_features": boundary_visual_features(
                        visual_index, auto_bottom, "bottom"
                    ),
                    "accepted_start_layout_features": boundary_visual_features(
                        visual_index, accepted_top, "top"
                    ),
                    "accepted_end_layout_features": boundary_visual_features(
                        visual_index, accepted_bottom, "bottom"
                    ),
                })
            # Handmatig toegevoegde of samengevoegde contextgroepen hebben
            # geen betrouwbare automatische offset. Bewaar hun visuele
            # eindgrenzen wel als referentie naast de gepaarde contexten.
            if unmatched_context_selections:
                manual_context_feedback = build_manual_boundary_reference_feedback(
                    unmatched_context_selections,
                    metadata.get("pages", []),
                    white_rows,
                    selection_type="context",
                    visual_index=visual_index,
                )
                if manual_context_feedback:
                    accepted_context_examples.extend(
                        manual_context_feedback["accepted"].get("examples", [])
                    )

            if accepted_context_examples and _record_learning_feedback_if_changed(
                exam_id,
                "fragment_boundaries:opgaven_stitched_context_pixels",
                image_hash,
                {"examples": automatic_context_examples},
                {"examples": accepted_context_examples},
                {
                    "reviewed_by_user": True,
                    "reviewed_boundary_count": len(accepted_context_examples),
                    "paired_boundary_count": len(automatic_context_examples),
                    "manual_reference_count": len(unmatched_context_selections),
                    "coordinate_system": "stitched_image_pixels",
                    "fragment_type": "context",
                    "baseline_source": baseline_source,
                },
            ):
                added += 1
    finally:
        close_visual_index(visual_index)
    return added


def _backfill_manual_fragment_learning(
    exams: list[dict[str, Any]],
    *,
    previous_audit: dict[str, Any] | None = None,
) -> dict[str, int]:
    """Neem bestaande goedgekeurde fragmentreviews op in het leerprofiel.

    Een automatische nulmeting wordt alleen gebruikt wanneer zij aantoonbaar
    bij dezelfde gestitchte afbeelding hoort én alle huidige docentselecties
    afdekt. Anders worden uitsluitend de definitieve handmatige grenzen als
    positieve visuele referenties opgeslagen. Verouderde offsets worden zo
    niet opnieuw als juiste detectorcorrecties aangeleerd.
    """
    totals = {
        "exams_scanned": len(exams),
        "reviewed_documents_found": 0,
        "paired_documents": 0,
        "manual_reference_documents": 0,
        "feedback_records_added": 0,
        "unchanged_documents_skipped": 0,
        "stale_coordinate_documents_skipped": 0,
        "missing_source_or_image_skipped": 0,
        "missing_metadata_skipped": 0,
    }
    records = STORE.list_fragment_feedback()
    previous_items = {
        (str(item.get("exam_key") or ""), str(item.get("document_type") or "")): item
        for item in ((previous_audit or {}).get("items") or [])
        if isinstance(item, dict)
    }
    document_steps = (
        ("opgaven", "opgaven_fragments"),
        ("uitwerkbijlage", "uitwerk_fragments"),
        ("correctievoorschrift", "cv_fragments"),
        ("aanvulling_correctievoorschrift", "supplement_fragments"),
    )

    for exam in exams:
        exam_id = str(exam.get("id") or "")
        if not exam_id:
            continue
        document_types = (exam.get("metadata") or {}).get("document_types") or {}
        for document_type, step_key in document_steps:
            step = (exam.get("steps") or {}).get(step_key) or {}
            evidence = step.get("evidence") or {}
            selections = evidence.get("stitched_selections")
            if (
                step.get("status") != "complete"
                or evidence.get("stitched_reviewed") is not True
                or not isinstance(selections, list)
                or not selections
            ):
                continue

            matching_documents = [
                document for document in (exam.get("documents") or [])
                if document_types.get(document.get("filename")) == document_type
            ]
            if len(matching_documents) != 1:
                continue
            document = matching_documents[0]
            source_path = DATA / str(document.get("relative_path") or "")
            stitched_path = (
                DATA / "exams" / exam_id / "derived"
                / f"{document_type}_stitched" / "exam-long.png"
            )
            if (
                not source_path.is_file()
                or not stitched_path.is_file()
                or STORE.sha256(source_path) != str(document.get("sha256") or "")
            ):
                totals["missing_source_or_image_skipped"] += 1
                continue

            try:
                image_hash = STORE.sha256(stitched_path)
            except OSError:
                totals["missing_source_or_image_skipped"] += 1
                continue
            if (
                not evidence.get("stitched_image_sha256")
                or evidence.get("stitched_image_sha256") != image_hash
            ):
                # Pixelgrenzen van een andere stitch zijn niet veilig te hergebruiken.
                totals["stale_coordinate_documents_skipped"] += 1
                continue

            metadata_path = stitched_path.with_name("exam-long.metadata.json")
            try:
                stored_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
                metadata = stored_metadata.get("metadata") or {}
                white_rows = stored_metadata.get("white_row_ranges") or []
                pages = metadata.get("pages") or []
                with Image.open(stitched_path) as image:
                    dimensions_match = (
                        int(metadata.get("width", -1)) == image.width
                        and int(metadata.get("height", -1)) == image.height
                    )
                if not pages or not dimensions_match:
                    raise ValueError("Stitchmetadata en afbeelding komen niet overeen.")
            except (OSError, UnicodeDecodeError, ValueError, TypeError, KeyError):
                totals["missing_metadata_skipped"] += 1
                continue

            selections = (
                _repair_automatic_context_links(selections)
                if document_type == "opgaven"
                else [dict(item) for item in selections if isinstance(item, dict)]
            )
            if not selections:
                continue
            totals["reviewed_documents_found"] += 1

            # De vorige volledige analyse bevat dezelfde invoerhandtekening
            # als de huidige PDF, stitch, metadata, docentgrenzen en feedback.
            # Dan is de backfill al uitgevoerd en hoeft de visual-index niet
            # nogmaals te worden opgebouwd.
            exam_key = _stable_exam_key(exam)
            cached_item = previous_items.get((str(exam_key or ""), document_type))
            current_signature = _visual_audit_input_signature(
                exam, document, document_type, image_hash,
                source_path, metadata_path, records,
            )
            if (
                cached_item
                and cached_item.get("analysis_input_signature") == current_signature
            ):
                totals["unchanged_documents_skipped"] += 1
                continue

            selection_types = {
                str(item.get("type"))
                for item in selections
                if item.get("type") in {"vraag", "context"}
            }

            # Gebruik alleen de op deze exacte afbeelding vastgelegde baseline.
            baseline: list[dict[str, Any]] = []
            baseline_source = "manual_only"
            if (
                evidence.get("boundary_baseline_source") == "captured_displayed_proposal"
                and evidence.get("automatic_stitched_image_sha256") == image_hash
                and evidence.get("boundary_baseline_image_sha256") == image_hash
                and isinstance(evidence.get("automatic_stitched_selections"), list)
            ):
                with Image.open(stitched_path) as image:
                    image_height = image.height
                baseline = _clean_stitched_boundary_baseline(
                    evidence.get("automatic_stitched_selections"),
                    image_height=image_height,
                    white_rows=white_rows,
                    allow_context=document_type == "opgaven",
                )
                baseline_source = "captured_displayed_proposal"

            if not baseline:
                # Een oude automatische nulmeting mag alleen terugkomen wanneer
                # de opgeslagen offsets de huidige handmatige eindgrenzen exact
                # reconstrueren op dezelfde afbeeldingshash.
                baseline = _historical_feedback_baseline(
                    "",
                    exam_id,
                    document_type,
                    image_hash,
                    records,
                    selections,
                    source_document_hash=str(document.get("sha256") or ""),
                )
                baseline_source = "historical_review_feedback_verified"

            with Image.open(stitched_path) as image:
                image_height = image.height
            paired_saved = False
            if baseline and _boundary_baseline_covers_review(baseline, selections):
                try:
                    added = _record_paired_stitched_review_feedback(
                        exam_id, document_type, image_hash, source_path,
                        stitched_path, metadata, white_rows, baseline, selections,
                        baseline_source=baseline_source,
                    )
                    totals["feedback_records_added"] += added
                    totals["paired_documents"] += 1
                    records = STORE.list_fragment_feedback()
                    paired_saved = True
                except (OSError, ValueError, RuntimeError, fitz.FileDataError):
                    # Als de visuele nulmeting niet verwerkt kan worden, blijft
                    # de definitieve handmatige selectie nog steeds bruikbaar
                    # als positieve referentie. Onvolledige offsets worden niet
                    # als geldige vergelijking geregistreerd.
                    paired_saved = False

            if not paired_saved:
                if selection_types:
                    before = len(records)
                    _record_manual_only_stitched_feedback(
                        exam_id, document_type, image_hash,
                        source_path, stitched_path, metadata, white_rows,
                        selections, selection_types=selection_types,
                    )
                    updated_records = STORE.list_fragment_feedback()
                    totals["feedback_records_added"] += max(
                        0, len(updated_records) - before
                    )
                    records = updated_records
                totals["manual_reference_documents"] += 1

    return totals


def _build_visual_stitched_detector_proposals(
    source_path: Path,
    stitched_path: Path,
    metadata: dict[str, Any],
    document_type: str,
    accepted_starts: list[dict[str, Any]],
    white_rows: list[Any],
    *,
    include_context: bool,
) -> list[dict[str, Any]]:
    """Maak ruwe detectorvoorstellen en koppel iedere rand aan de bronbladspiegel."""
    proposals = propose_stitched_question_selections(
        metadata.get("pages", []),
        accepted_starts,
        render_scale=1.25,
        image_height=int(metadata["height"]),
        pdf_path=source_path,
    )
    if not include_context:
        proposals = [item for item in proposals if item.get("type") == "vraag"]
    if proposals:
        proposals = normalise_stitched_selections(
            proposals,
            white_rows,
            stitched_path,
            image_height=int(metadata["height"]),
            leading_top=min(
                (float(page["top"]) for page in metadata.get("pages", [])),
                default=0.0,
            ),
            context_candidates_only=True,
        )
        visual_index = None
        try:
            visual_index = build_stitched_visual_index(
                source_path, stitched_path, metadata.get("pages", []), white_rows,
                render_scale=1.25,
            )
            _attach_stitched_visual_features(
                proposals, visual_index, metadata.get("pages", []), white_rows
            )
        except (OSError, ValueError, RuntimeError, fitz.FileDataError):
            # Een misvormde PDF-tekenlaag mag een handmatige fragmentreview
            # niet blokkeren. De geometrische kenmerken blijven beschikbaar.
            for item in proposals:
                item["layout_features"] = stitched_boundary_layout_features(
                    item, metadata.get("pages", []), white_rows
                )
        finally:
            if visual_index is not None:
                close_visual_index(visual_index)
    return proposals


@app.on_event("startup")
def synchronise_pending_changes_on_startup():
    """Herstel eerst remote gegevens en synchroniseer daarna op de achtergrond."""
    try:
        # De worker start direct, maar voert het netwerkherstel buiten de
        # server-startprocedure uit. restore_first voorkomt dat een lege of
        # verouderde installatie vóór herstel naar GitHub kan uploaden.
        if get_github_sync_status(DATA).get("configured"):
            start_background_sync(DATA, STORE, restore_first=True)
    except Exception:
        _performance_logger.exception(
            "Automatische herstelcontrole bij opstarten kon niet worden gestart."
        )


@app.middleware("http")
async def log_api_request_duration(request: Request, call_next):
    """Registreer duur en uitzonderingen van API-verzoeken voor diagnose."""
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        elapsed = time.perf_counter() - started
        _performance_logger.exception(
            "API-verzoek mislukte: %s %s na %.3f seconden",
            request.method, request.url.path, elapsed,
        )
        raise
    elapsed = time.perf_counter() - started
    if request.url.path.startswith("/api/") and elapsed >= 0.15:
        _performance_logger.info(
            "Lang API-verzoek: %s %s duur=%.3fs status=%s",
            request.method, request.url.path, elapsed, response.status_code,
        )

    # Leg mutaties én mislukte reviewopslag per examen vast. Alleen route,
    # stapstatus, HTTP-resultaat en timing worden bewaard; geen PDF-tekst,
    # antwoorden, tokens of absolute paden. Het JSON-log wordt meegenomen
    # in de bestaande examensynchronisatie.
    path = request.url.path
    persisted_exam_change = (
        request.method in {"POST", "PUT", "PATCH", "DELETE"}
        and path.startswith("/api/exams/")
    )
    diagnostic_saved = False
    if persisted_exam_change and request.method != "DELETE":
        match = re.match(r"^/api/exams/([a-fA-F0-9]{12,32})(?:/([^/]+))?", path)
        if match:
            try:
                record_exam_diagnostic_event(
                    DATA, match.group(1), method=request.method,
                    route_stage=match.group(2) or "exam",
                    status_code=response.status_code,
                    duration_seconds=elapsed,
                    app_version=__version__,
                    store=STORE,
                )
                diagnostic_saved = True
            except Exception:
                _performance_logger.exception(
                    "Diagnostische examenlog kon niet worden opgeslagen."
                )

    # Ook een mislukte opslag wordt als diagnose gesynchroniseerd; de lokale
    # examenhandeling zelf wordt nooit teruggedraaid door een syncfout.
    if persisted_exam_change and (response.status_code < 400 or diagnostic_saved):
        try:
            start_background_sync(DATA, STORE)
        except Exception:
            _performance_logger.exception(
                "Automatische GitHub-synchronisatie van examenbewijs/log kon niet starten."
            )
    return response

app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


def _exam_title_from_filename(filename: str) -> str:
    """Leid een stabiele examenaam af, ongeacht welk document eerst is gekozen.

    De browser groepeert documenten met dezelfde bestandsbasis. De server
    gebruikt dezelfde suffixregels voor de titel, zodat een correctievoorschrift
    of CV-aanvulling als eerste upload nooit een afwijkende examenaam oplevert.
    """
    stem = Path(filename).stem.strip()
    # Een combinatie als "-c-a-aanvulling" hoort bij dezelfde examenbasis
    # als het opgavenbestand met "-o".
    stem = re.sub(r"-c-a[\w.-]*$", "", stem, flags=re.IGNORECASE)
    # Bij officiële examenbestanden staat de documentcode direct na het
    # jaartal en tijdvak. Een broncode zoals "-spr" mag daarna nog volgen.
    # Veranker de herkenning aan jaar + tijdvak, zodat de losse "-a-" vóór
    # het jaartal niet wordt aangezien voor de documentcode.
    official_suffix = re.match(
        r"^(.*-(?:20\d{2}|\d{2})-(?:[123]|tv[123]))-(?:o|u|c|a)(?:-[\w.-]*)?$",
        stem,
        flags=re.IGNORECASE,
    )
    if official_suffix:
        stem = official_suffix.group(1)
    else:
        # Eenvoudige bestandsnamen met een documentcode als laatste suffix.
        stem = re.sub(r"-(?:o|u|c|a)$", "", stem, flags=re.IGNORECASE)
    return stem.replace("_", " ").strip() or "Nieuw examen"


def _has_document_type(exam: dict[str, Any], document_type: str) -> bool:
    """Controleer documentaanwezigheid op basis van beide opgeslagen bronnen.

    De documenttoewijzing in exam.metadata.document_types is leidend voor
    nieuw geïmporteerde examens. Oudere examens kunnen het type echter alleen
    in document.metadata.document_type hebben opgeslagen. Door beide bronnen
    op één plek te raadplegen voorkomen we dat optionele documenten in de ene
    workflowroute wel en in een andere route niet worden herkend.
    """
    assigned_types = exam.get("metadata", {}).get("document_types", {})
    for document in exam.get("documents", []):
        filename = document.get("filename")
        if (filename and assigned_types.get(filename) == document_type) or (
            document.get("metadata", {}).get("document_type") == document_type
        ):
            return True
    return False

def _context_page_anchor_question_number(
    candidates: list[dict[str, Any]], page_number: int
) -> int | None:
    """Geef een optioneel technisch anker voor een contextfragment terug.

    Een contextpagina kan geen eigen vraagstart bevatten. Dat is normaal bij
    examenboekjes waarin een afbeelding, tekst of casus op een aparte pagina
    staat. De fysieke PDF-pagina verankert dan de uitsnede; de inhoudelijke
    koppeling met één of meer vragen blijft apart in question_numbers staan.
    """
    same_page_starts = sorted(
        (
            candidate for candidate in candidates
            if candidate.get("accepted")
            and not candidate.get("removed")
            and int(candidate.get("page_index", -1)) + 1 == int(page_number)
        ),
        key=lambda candidate: (
            float(candidate.get("pdf_bbox", [0, 0])[1]),
            int(candidate.get("question_number", 0)),
        ),
    )
    return (
        int(same_page_starts[0]["question_number"])
        if same_page_starts else None
    )


def _page_containing_fragment(
    top: float, bottom: float, page_metadata: list[dict[str, Any]]
) -> int | None:
    """Bepaal de bronpagina opnieuw aan de hand van de actuele fragmentgrenzen.

    Een eerder meegestuurd page_number kan verouderd zijn nadat een docent
    een fragmentgrens heeft versleept. Voor contextfragmenten is daarom de
    geometrie van de huidige selectie leidend. Alleen wanneer de volledige
    uitsnede binnen precies één PDF-pagina valt, geven we een paginanummer
    terug. Bij een fragment over een paginagrens blijft de uitkomst None.
    """
    containing_pages = [
        page for page in page_metadata
        if float(top) >= float(page.get("top", 0))
        and float(bottom) <= float(page.get("bottom", 0))
    ]
    if len(containing_pages) != 1:
        return None
    return int(containing_pages[0]["page_number"])


def _load_or_build_stitched_exam(
    source_path: Path,
    output_path: Path,
    source_sha256: str,
    *,
    start_page: int = 1,
    end_page: int | None = None,
    start_y: float = 0.0,
    clean_cv: bool = False,
) -> dict[str, Any]:
    """Herbruik de lange examenafbeelding met de juiste paginaselectie.

    Het opgavenboekje begint normaal gesproken op PDF-pagina 2, omdat de
    eerste pagina de omslag/instructies bevat. Een uitwerkbijlage en een
    correctievoorschrift beginnen op pagina 1. start_page én end_page zijn
    onderdeel van de cache-identiteit: een afbeelding met een andere
    paginaselectie mag nooit voor deze workflowstap worden hergebruikt.
    De optionele end_page sluit bij CV's de administratieve slotsectie uit.

    De bronhash voorkomt daarnaast dat een oude afbeelding wordt hergebruikt
    wanneer een examenbestand daadwerkelijk is vervangen.
    Het cacheversienummer wordt ook verhoogd wanneer de renderlogica verandert.
    De nieuwe versie bewaart de volledige bronpagina, inclusief herhaalde
    voetteksten en paginanummers. Een oudere cache kan die pixels al missen;
    daarom wordt zo'n afbeelding opnieuw vanuit de originele PDF opgebouwd.
    """
    cache_path = output_path.with_suffix(".metadata.json")
    if output_path.is_file() and cache_path.is_file():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if (cached.get("source_sha256") == source_sha256
                    and cached.get("cache_version") == (19 if clean_cv else 18)
                    and cached.get("clean_cv", False) == bool(clean_cv)
                    and cached.get("start_page") == start_page
                    and cached.get("end_page") == end_page
                    and cached.get("start_y") == start_y
                    and isinstance(cached.get("metadata"), dict)
                    and isinstance(cached.get("white_row_ranges"), list)):
                metadata = dict(cached["metadata"])
                metadata["white_row_ranges"] = cached["white_row_ranges"]
                return metadata
        except (OSError, ValueError, TypeError):
            # Een beschadigde of verouderde cache wordt veilig opnieuw opgebouwd.
            pass

    # Bewaar bij de eenmalige overgang van de oude CV-renderer de vorige
    # paginametadata. Daarmee kunnen eerder opgeslagen docentgrenzen via de
    # bron-PDF naar de nieuwe, opgeschoonde coördinaten worden omgerekend.
    if clean_cv and cache_path.is_file():
        legacy_path = output_path.with_suffix(".legacy-metadata.json")
        if not legacy_path.is_file():
            try:
                legacy = json.loads(cache_path.read_text(encoding="utf-8"))
                if (legacy.get("source_sha256") == source_sha256
                        and legacy.get("start_page") == start_page
                        and legacy.get("end_page") == end_page
                        and legacy.get("start_y") == start_y
                        and isinstance(legacy.get("metadata"), dict)
                        and isinstance(legacy["metadata"].get("pages"), list)):
                    legacy_path.write_text(
                        json.dumps(legacy["metadata"], ensure_ascii=False),
                        encoding="utf-8",
                    )
            except (OSError, ValueError, TypeError):
                # Zonder geldige oude metadata blijven de opgeslagen grenzen
                # beschikbaar als herstelvoorstel; er wordt niets verwijderd.
                pass

    # Geef de paginakeuze expliciet door aan de renderer. Zonder dit argument
    # zou ook een uitwerkbijlage standaard de eerste pagina overslaan.
    metadata = build_stitched_exam(
        source_path, output_path, start_page=start_page, end_page=end_page,
        start_y=start_y, clean_cv=clean_cv,
    )
    white_rows = _white_row_ranges(output_path)
    cache_payload = {
        "cache_version": 19 if clean_cv else 18,
        "clean_cv": bool(clean_cv),
        "source_sha256": source_sha256,
        "start_page": start_page,
        "end_page": end_page,
        "start_y": start_y,
        "metadata": metadata,
        "white_row_ranges": white_rows,
    }
    cache_path.write_text(
        json.dumps(cache_payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    metadata["white_row_ranges"] = white_rows
    return metadata


def _stitched_end_page(source_path: Path, document_type: str) -> int | None:
    """Bepaal de laatste pagina die in een lange documentstrook thuishoort.

    Bij een correctievoorschrift hoort de administratieve slotsectie niet bij
    de vraagfragmenten. Gebruik daarom exact dezelfde herkenning als de
    vraagstartdetectie en de fragmentgenerator. Voor andere documenttypen
    blijft de volledige PDF beschikbaar.
    """
    if document_type != "correctievoorschrift":
        return None
    with fitz.open(source_path) as pdf:
        return cv_content_end_page(pdf)


def _stitched_page_selection(source_path: Path, document_type: str) -> tuple[int, int | None, float]:
    """Bepaal de eerste en laatste pagina voor de lange documentafbeelding.

    Voor het CV begint de werkruimte bij de kop '4 Beoordelingsmodel' en
    eindigt zij vóór de administratieve slotsectie. De eerste pagina wordt
    zo nodig ook bovenaan de kop bijgesneden. De uitwerkbijlage begint op
    pagina 1 en gebruikt geen extra verticale startuitsnede.
    """
    if document_type == "correctievoorschrift":
        with fitz.open(source_path) as pdf:
            first_page, first_y = cv_model_start(pdf)
            last_page = cv_content_end_page(pdf)
        return first_page, last_page, first_y
    return 0, None, 0.0


def _stitched_image_fingerprint(image_path: Path) -> str:
    """Return the content hash of the exact long image used for pixel selections.

    Fragment selections are stored as pixel coordinates, not PDF coordinates.
    If rendering or cropping changes, those coordinates can silently point to
    different content. Persisting this fingerprint lets the workflow detect
    that situation and ask for a new visual check instead of producing shifted
    snippets that look plausible but refer to the wrong source region.
    """
    if not image_path.is_file():
        raise HTTPException(409, "De lange examenafbeelding ontbreekt. Open de fragmentcontrole opnieuw.")
    return STORE.sha256(image_path)


def _stitched_selection_matches_image(evidence: dict, image_path: Path) -> bool:
    """Check whether saved pixel selections belong to the current stitched PNG.

    Older project files do not contain a fingerprint. They are deliberately
    treated as stale: without proof of the coordinate system, reusing their
    pixel positions could silently crop the wrong part of the PDF.
    """
    saved_fingerprint = evidence.get("stitched_image_sha256")
    return bool(saved_fingerprint) and saved_fingerprint == _stitched_image_fingerprint(image_path)


def _remap_cv_selection_y(
    old_y: float,
    old_pages: list[dict[str, Any]],
    new_pages: list[dict[str, Any]],
) -> float:
    """Zet een oude CV-selectiegrens om naar de opgeschoonde werkafbeelding.

    Oude docentselecties zijn pixels in de vorige lange afbeelding. Door het
    verwijderen van kopkaders en grote witstroken verandert de y-positie.
    Met de oude en nieuwe paginametadata rekenen we de grens via de PDF-
    coördinaten om, zodat bestaand werk behouden blijft.
    """
    new_by_number = {int(item["page_number"]): item for item in new_pages}
    old_page = next(
        (item for item in old_pages
         if float(item["top"]) <= float(old_y) <= float(item["bottom"])),
        None,
    )
    if old_page is None:
        # Een grens in de scheidingsstrook tussen twee pagina's blijft in de
        # overeenkomstige nieuwe scheidingsstrook op dezelfde relatieve plek.
        before = [item for item in old_pages if float(item["bottom"]) < float(old_y)]
        after = [item for item in old_pages if float(item["top"]) > float(old_y)]
        if before and after:
            old_before = before[-1]
            old_after = after[0]
            new_before = new_by_number.get(int(old_before["page_number"]))
            new_after = new_by_number.get(int(old_after["page_number"]))
            if new_before and new_after:
                old_gap = max(1.0, float(old_after["top"]) - float(old_before["bottom"]))
                new_gap = max(1.0, float(new_after["top"]) - float(new_before["bottom"]))
                ratio = (float(old_y) - float(old_before["bottom"])) / old_gap
                return float(new_before["bottom"]) + ratio * new_gap
        if before:
            page = new_by_number.get(int(before[-1]["page_number"]))
            if page:
                return float(page["bottom"])
        if after:
            page = new_by_number.get(int(after[0]["page_number"]))
            if page:
                return float(page["top"])
        return float(old_y)

    new_page = new_by_number.get(int(old_page["page_number"]))
    if not new_page:
        return float(old_y)

    old_crop = old_page.get("crop_pixels", [0, 0, 0, 0])
    old_render_width = max(1.0, float(old_page.get("render_width", 1)))
    old_source_width = max(1.0, float(old_page.get("source_width", 1)))
    old_resize = float(old_page.get("stitched_width", old_render_width)) / old_render_width
    old_local = (float(old_y) - float(old_page["top"])) / max(0.0001, old_resize)
    pdf_y = (old_local + float(old_crop[1])) / (old_render_width / old_source_width)

    new_crop = new_page.get("crop_pixels", [0, 0, 0, 0])
    new_render_width = max(1.0, float(new_page.get("render_width", 1)))
    new_source_width = max(1.0, float(new_page.get("source_width", 1)))
    new_resize = float(new_page.get("stitched_width", new_render_width)) / new_render_width
    new_source_local = pdf_y * (new_render_width / new_source_width) - float(new_crop[1])
    new_local = (
        _map_cv_source_row_to_cleaned(new_page.get("row_map", []), new_source_local)
        if new_page.get("cv_cleaned") else new_source_local
    )
    mapped = float(new_page["top"]) + new_local * new_resize
    return max(float(new_page["top"]), min(float(new_page["bottom"]), mapped))


def _remap_cv_stitched_selections(
    selections: list[dict[str, Any]],
    old_metadata: dict[str, Any],
    new_metadata: dict[str, Any],
) -> list[dict[str, Any]]:
    """Behoud bestaande vraagselecties na het opschonen van de CV-werkafbeelding."""
    old_pages = old_metadata.get("pages", [])
    new_pages = new_metadata.get("pages", [])
    if not old_pages or not new_pages:
        return [dict(item) for item in selections]
    remapped = []
    for item in selections:
        updated = dict(item)
        old_top = float(item.get("top", 0))
        old_bottom = float(item.get("bottom", old_top + 1))
        new_top = _remap_cv_selection_y(old_top, old_pages, new_pages)
        new_bottom = _remap_cv_selection_y(old_bottom, old_pages, new_pages)
        updated["top"] = int(round(new_top))
        updated["bottom"] = max(updated["top"] + 1, int(round(new_bottom)))
        remapped.append(updated)
    return remapped


def _safe_filename(filename: str) -> str:
    """Normaliseer een uploadnaam zodat deze nooit een pad kan schrijven."""
    name = Path(filename or "document.pdf").name
    name = re.sub(r"[^\w.() -]", "_", name, flags=re.UNICODE).strip(" .")
    if not name.lower().endswith(".pdf"):
        raise HTTPException(400, f"Alleen PDF-bestanden zijn toegestaan: {name}")
    return name or "document.pdf"


@app.get("/", response_class=HTMLResponse)
def home():
    # De startpagina bevat de versieverwijzingen naar app.js en app.css.
    # Geef de browser expliciet opdracht deze HTML niet uit een oude cache
    # te hergebruiken; zo hoort de zichtbare versie bij de gestarte server.
    html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    # De zichtbare versie en cache-busting van browserbestanden komen uit
    # hetzelfde pakketversienummer als de Python-app. Zo kan een release
    # niet ongemerkt een oude versieaanduiding in de interface achterlaten.
    html = html.replace("__APP_VERSION__", __version__)
    return HTMLResponse(
        content=html,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate, max-age=0",
            "Pragma": "no-cache",
        },
    )


def _browser_session_client_id(payload: Any) -> str:
    """Valideer een UUID die uitsluitend deze browsertab identificeert."""
    if not isinstance(payload, dict):
        raise HTTPException(400, "Ongeldige browser-sessie.")
    try:
        return str(uuid.UUID(str(payload.get("client_id") or "")))
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(400, "Ongeldige browser-sessie-ID.") from exc


@app.post("/api/runtime/browser-session/connect")
async def connect_browser_session(request: Request):
    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(400, "Ongeldig browser-sessiebericht.") from exc
    client_id = _browser_session_client_id(payload)
    return {"connected": browser_sessions.connect(client_id)}


@app.post("/api/runtime/browser-session/heartbeat")
async def heartbeat_browser_session(request: Request):
    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(400, "Ongeldig browser-sessiebericht.") from exc
    client_id = _browser_session_client_id(payload)
    return {"connected": browser_sessions.heartbeat(client_id)}


@app.post("/api/runtime/browser-session/disconnect")
async def disconnect_browser_session(request: Request):
    try:
        payload = await request.json()
    except Exception as exc:
        raise HTTPException(400, "Ongeldig browser-sessiebericht.") from exc
    client_id = _browser_session_client_id(payload)
    return {"disconnected": browser_sessions.disconnect(client_id),
            "active_sessions": browser_sessions.active_count}


@app.get("/api/exams")
def list_exams():
    # De examenbibliotheek blijft volledig onafhankelijk van een lokale AI-engine.
    # Nieuwe curriculumrubricering wordt na expliciete publicatie extern uitgevoerd.
    return STORE.list_exams()


@app.post("/api/exams/import")
async def import_exam(files: list[UploadFile] = File(...),
                      replace_exam_id: str | None = Form(None)):
    """Importeer één of meer PDF's als één nieuw examenproject.

    De bestanden worden byte-voor-byte opgeslagen. We leiden alleen
    metadata-voorstellen af; er wordt niets definitief bevestigd tijdens
    import. Een import met een ongeldige PDF wordt volledig teruggedraaid.
    """
    if not files:
        raise HTTPException(400, "Selecteer ten minste één PDF-bestand.")
    exam_id = uuid.uuid4().hex[:12]
    exam_dir = DATA / "exams" / exam_id / "sources"
    exam_dir.mkdir(parents=True, exist_ok=False)
    docs = []
    try:
        for upload in files:
            filename = _safe_filename(upload.filename or "document.pdf")
            target = exam_dir / filename
            if target.exists():
                raise HTTPException(400, f"Bestandsnaam komt dubbel voor: {filename}")
            with target.open("wb") as output:
                shutil.copyfileobj(upload.file, output)
            # PyMuPDF valideert dat het bestand werkelijk als PDF te openen is.
            try:
                with fitz.open(target) as pdf:
                    page_count = pdf.page_count
                    if page_count < 1:
                        raise ValueError("PDF bevat geen pagina's")
            except Exception as exc:
                raise HTTPException(400, f"{filename} is geen leesbare PDF: {exc}") from exc
            relative = target.relative_to(DATA).as_posix()
            docs.append({
                "filename": filename,
                "relative_path": relative,
                "sha256": STORE.sha256(target),
                "metadata": suggest_metadata(target),
                "page_count": page_count,
            })
        # Voorkom dubbele examens op basis van de inhoud van alle PDF's.
        # De controle vindt plaats nadat alle uploads geldig zijn bevonden,
        # maar vóórdat de nieuwe import in de bibliotheek wordt aangemaakt.
        matching_exam = STORE.find_exam_by_document_hashes(
            [document["sha256"] for document in docs]
        )
        if matching_exam and replace_exam_id != matching_exam["id"]:
            raise HTTPException(409, {
                "code": "duplicate_exam",
                "exam_id": matching_exam["id"],
                "title": matching_exam["title"],
                "message": "Dit examen is al geïmporteerd en verwerkt."
            })
        if replace_exam_id and (
            not matching_exam or replace_exam_id != matching_exam["id"]
        ):
            raise HTTPException(409, {
                "code": "replacement_mismatch",
                "message": "De bestaande import is intussen gewijzigd. Herhaal de importcontrole."
            })

        # De examenaam wordt afgeleid van de bestandsbasis, niet van het
        # laatst gekozen documenttype. De gebruiker mag dus ook eerst het CV
        # of de aanvulling selecteren zonder een afwijkende titel te krijgen.
        title = _exam_title_from_filename(docs[0]["filename"])
        STORE.create_exam(exam_id, title, docs)

        # Verwijder de oude import pas nadat de nieuwe database-import
        # succesvol is aangemaakt. Bij een fout blijft het bestaande examen
        # en alle eerdere verwerking dus intact.
        if matching_exam and replace_exam_id == matching_exam["id"]:
            old_exam_dir = DATA / "exams" / matching_exam["id"]
            STORE.delete_exam(matching_exam["id"])
            shutil.rmtree(old_exam_dir, ignore_errors=True)
    except Exception:
        shutil.rmtree(exam_dir.parent, ignore_errors=True)
        raise
    return {"exam_id": exam_id, "title": title, "documents": docs}



@app.get("/api/exams/{exam_id}/erratum-analysis")
def get_erratum_analysis(exam_id: str):
    """Lees het erratum na de vraag- en contextselecties, zonder de bron te wijzigen."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    matches = [
        document for document in exam.get("documents", [])
        if exam.get("metadata", {}).get("document_types", {}).get(document["filename"]) == "erratum"
    ]
    if len(matches) != 1:
        raise HTTPException(422, "Er moet precies één erratumdocument zijn toegewezen.")
    document = matches[0]
    source = DATA / document["relative_path"]
    if not source.is_file() or STORE.sha256(source) != document["sha256"]:
        raise HTTPException(409, "Het erratumbronbestand ontbreekt of is gewijzigd.")
    result = analyse_erratum_pdf(source)
    expected = set(
        exam.get("steps", {}).get("opgaven_fragments", {}).get("evidence", {}).get("expected_question_numbers", [])
    )
    result["known_question_numbers"] = sorted(n for n in expected if isinstance(n, int))
    result["unknown_detected_question_numbers"] = [
        n for n in result["suggested_excluded_question_numbers"] if n not in expected
    ]
    result["document_id"] = document["id"]
    result["sha256"] = document["sha256"]
    result["unknown_score_override_question_numbers"] = [
        item["question_number"] for item in result.get("suggested_score_overrides", [])
        if item.get("question_number") not in expected
    ]
    return result


def _confirmed_score_overrides(exam: dict[str, Any]) -> dict[int, dict[str, Any]]:
    """Geef alleen expliciet bevestigde scorecorrecties uit gehashte bronbestanden terug."""
    expected = {
        number for number in exam.get("steps", {}).get("opgaven_fragments", {})
        .get("evidence", {}).get("expected_question_numbers", [])
        if isinstance(number, int) and not isinstance(number, bool)
    }
    confirmed: dict[int, dict[str, Any]] = {}

    def add_override(item: Any, source_name: str, allowed_numbers: set[int]) -> None:
        if not isinstance(item, dict):
            return
        number = item.get("question_number")
        points = item.get("score_points")
        if (
            item.get("action") != "score_override"
            or item.get("award") != "always"
            or item.get("confidence") != "explicit"
            or not isinstance(number, int) or isinstance(number, bool)
            or number not in expected or number not in allowed_numbers
            or not isinstance(points, int) or isinstance(points, bool)
            or not 0 <= points <= 20
        ):
            return
        confirmed[number] = {
            "question_number": number,
            "action": "score_override",
            "score_points": points,
            "award": "always",
            "evidence": str(item.get("evidence", ""))[:2000],
            "source": source_name,
            "confidence": "explicit",
        }

    # Opgaven-erratum (-o-E): de expliciete selectie is per brondocument
    # opgeslagen en wordt alleen geldig zolang de bronhash overeenkomt.
    erratum_step = exam.get("steps", {}).get("erratum", {})
    if erratum_step.get("status") == "complete":
        erratum_evidence = erratum_step.get("evidence", {})
        erratum_documents = [
            document for document in exam.get("documents", [])
            if exam.get("metadata", {}).get("document_types", {}).get(document.get("filename")) == "erratum"
            or document.get("metadata", {}).get("document_type") == "erratum"
        ]
        if len(erratum_documents) == 1:
            document = erratum_documents[0]
            source = DATA / document.get("relative_path", "")
            if (
                erratum_evidence.get("source_document_sha256") == document.get("sha256")
                and source.is_file()
                and STORE.sha256(source) == document.get("sha256")
            ):
                for item in erratum_evidence.get("score_overrides", []):
                    add_override(item, document["filename"], expected)

    # CV-aanvulling (-c-A2): een scorecorrectie wordt pas actief als de
    # docent het specifieke fragment expliciet als scorecorrectie heeft
    # beoordeeld en de volledige CV-aanvullingsstap is afgerond.
    supplement_step = exam.get("steps", {}).get("cv_aanvulling", {})
    if supplement_step.get("status") == "complete":
        supplement_evidence = supplement_step.get("evidence", {})
        supplement_documents = [
            document for document in exam.get("documents", [])
            if exam.get("metadata", {}).get("document_types", {}).get(document.get("filename")) == "aanvulling_correctievoorschrift"
            or document.get("metadata", {}).get("document_type") == "aanvulling_correctievoorschrift"
        ]
        if len(supplement_documents) == 1:
            document = supplement_documents[0]
            source = DATA / document.get("relative_path", "")
            if (
                supplement_evidence.get("document_sha256") == document.get("sha256")
                and source.is_file()
                and STORE.sha256(source) == document.get("sha256")
            ):
                for fragment in supplement_evidence.get("fragments", []):
                    if (
                        not isinstance(fragment, dict)
                        or fragment.get("action") != "score_override"
                        or not fragment.get("reviewed")
                        or not score_override_covers_fragment(
                            fragment.get("question_numbers", []),
                            fragment.get("score_overrides", []),
                        )
                    ):
                        continue
                    fragment_numbers = {
                        number for number in fragment.get("question_numbers", [])
                        if isinstance(number, int) and not isinstance(number, bool)
                    }
                    for item in fragment.get("score_overrides", []):
                        add_override(item, document["filename"], fragment_numbers)

    return confirmed

def _automatic_answer_feedback_questions(
    questions: list[dict[str, Any]],
    score_overrides: dict[int, dict[str, Any]],
) -> list[dict[str, Any]]:
    """Maak detector-feedbackbaselines zonder bevestigde externe scorecorrecties als detectorfout."""
    automatic_questions = []
    for item in questions:
        automatic = {
            "question_number": item["question_number"],
            **item.get("automatic_analysis", {}),
        }
        override = score_overrides.get(item["question_number"])
        if override:
            automatic["cv_max_points"] = override["score_points"]
            # Een bevestigde officiële correctieregel is de geldende
            # beoordelingsgrondslag, geen fout van de automatische detector.
            automatic["points_match"] = True
        automatic_questions.append(automatic)
    return automatic_questions


@app.get("/api/exams/{exam_id}")
def get_exam(exam_id: str):
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    return exam


@app.get("/api/exams/{exam_id}/documents/{document_id}/preview/{page_number}")
def preview_page(exam_id: str, document_id: int, page_number: int):
    """Render een originele PDF-pagina voor visuele beoordeling.

    De bron-PDF wordt niet aangepast. De renderer retourneert PNG-bytes met
    een vaste schaalfactor; latere selectietools zullen de bijbehorende
    geometrie expliciet meesturen om schermpixels terug te rekenen.
    """
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    document = next((d for d in exam["documents"] if d["id"] == document_id), None)
    if not document:
        raise HTTPException(404, "Document niet gevonden.")
    path = DATA / document["relative_path"]
    with fitz.open(path) as pdf:
        if page_number < 0 or page_number >= pdf.page_count:
            raise HTTPException(404, "Paginanummer buiten bereik.")
        pix = pdf[page_number].get_pixmap(matrix=fitz.Matrix(1.35, 1.35), alpha=False)
        return Response(pix.tobytes("png"), media_type="image/png", headers={"Cache-Control": "no-store"})


@app.get("/api/exams/{exam_id}/documents/{document_id}/file")
def original_document_file(exam_id: str, document_id: int):
    """Serveer het ongewijzigde bron-PDF uit de juiste examenwerkruimte.

    De volledige uitwerkbijlage moet vanuit de eindcontrole te openen en te
    printen zijn. De route gebruikt uitsluitend een document-ID dat werkelijk
    bij het opgegeven examen hoort; een pad uit de browser wordt nooit vertrouwd.
    """
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    document = next(
        (item for item in exam.get("documents", [])
         if int(item.get("id", -1)) == int(document_id)),
        None,
    )
    if not document:
        raise HTTPException(404, "Document niet gevonden bij dit examen.")

    source_path = (DATA / document["relative_path"]).resolve()
    exams_root = (DATA / "exams").resolve()
    if exams_root not in source_path.parents:
        raise HTTPException(400, "Bronbestand valt buiten de examenopslag.")
    if not source_path.is_file():
        raise HTTPException(404, "Bron-PDF niet gevonden.")
    if STORE.sha256(source_path) != document["sha256"]:
        raise HTTPException(409, "Het bronbestand is gewijzigd sinds import.")

    return FileResponse(
        source_path,
        media_type="application/pdf",
        filename=document["filename"],
        content_disposition_type="inline",
        headers={"Cache-Control": "no-store"},
    )


def _document_for_type(exam: dict, document_type: str):
    """Vind precies één bevestigd document van het gevraagde type."""
    if document_type not in {"opgaven", "uitwerkbijlage", "correctievoorschrift", "aanvulling_correctievoorschrift"}:
        raise HTTPException(404, "Dit documenttype heeft geen vraagstartreview.")
    matches = [doc for doc in exam["documents"]
               if exam["metadata"].get("document_types", {}).get(doc["filename"]) == document_type]
    if len(matches) != 1:
        label = {"opgaven":"opgavendocument", "uitwerkbijlage":"uitwerkbijlage",
                 "correctievoorschrift":"correctievoorschrift", "aanvulling_correctievoorschrift":"aanvulling correctievoorschrift"}[document_type]
        raise HTTPException(422, f"Er moet precies één {label} zijn toegewezen.")
    return matches[0]



def _load_document_question_starts(exam_id: str, document_type: str):
    """Deel de detectie- en herstelroute voor alle drie documentsoorten."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    if not exam["confirmed"]:
        raise HTTPException(409, "Bevestig eerst de documenteigenschappen.")
    document = _document_for_type(exam, document_type)
    path = DATA / document["relative_path"]
    if STORE.sha256(path) != document["sha256"]:
        raise HTTPException(409, "Het bronbestand is gewijzigd sinds import.")
    try:
        result = detect_question_starts(str(path), enforce_sequence=(document_type != "correctievoorschrift"), allow_lowercase_text=(document_type == "correctievoorschrift"))
        if document_type == "aanvulling_correctievoorschrift":
            # Aanvullingen gebruiken vaak expliciete koppen als "Vraag 22:" in
            # plaats van het kale nummer dat de generieke examendetector zoekt.
            # Voeg die regels als kandidaten toe met dezelfde coördinaten en
            # previewstructuur, zodat de bestaande visuele review herbruikbaar is.
            with fitz.open(path) as supplement_pdf:
                for page_index, source_page in enumerate(supplement_pdf):
                    page_result = result["pages"][page_index]

                    def add_supplement_candidate(
                        number: int, text: str, bbox: list[float], font_size: float = 0.0
                    ) -> None:
                        if not 1 <= number <= 60 or len(bbox) != 4:
                            return
                        x0, y0, x1, y1 = map(float, bbox)
                        if not (0 <= x0 < x1 and 0 <= y0 < y1):
                            return
                        # Dezelfde kop kan zowel als PDF-regel als via losse
                        # woorden worden aangetroffen. Bewaar die maar één keer.
                        if any(
                            item["question_number"] == number
                            and item["page_index"] == page_index
                            and abs(float(item["pdf_bbox"][1]) - y0) < 5
                            for item in result["candidates"]
                        ):
                            return
                        candidate = {
                            "id": f"p{page_index + 1}-supp-q{number}-{len(page_result['candidates']) + 1}",
                            "question_number": number,
                            "page_index": page_index,
                            "text": text,
                            "pdf_bbox": [round(x0, 2), round(y0, 2), round(x1, 2), round(y1, 2)],
                            "preview_bbox": [
                                round(x0 * page_result["scale_x"], 2),
                                round(y0 * page_result["scale_y"], 2),
                                round(x1 * page_result["scale_x"], 2),
                                round(y1 * page_result["scale_y"], 2),
                            ],
                            "font_size": float(font_size or 0.0),
                            "accepted": True,
                            "source": "automatic",
                        }
                        result["candidates"].append(candidate)
                        page_result["candidates"].append(candidate)

                    page_dict = source_page.get_text("dict")
                    # Eerste route: de volledige kop staat op één PDF-tekstregel.
                    for block in page_dict.get("blocks", []):
                        if block.get("type") != 0:
                            continue
                        for line in block.get("lines", []):
                            spans = line.get("spans", [])
                            line_text = " ".join(span.get("text", "") for span in spans).strip()
                            match = re.match(
                                r"^vraag\s+(?P<number>\d{1,2})\s*[:.)]?\s*(?P<rest>.*)$",
                                line_text,
                                re.IGNORECASE,
                            )
                            if not match:
                                continue
                            number = int(match.group("number"))
                            bbox = line.get("bbox", [])
                            font_size = max(
                                (float(span.get("size", 0)) for span in spans),
                                default=0.0,
                            )
                            add_supplement_candidate(number, line_text, bbox, font_size)

                    # Tweede route: sommige PDF-exporters bewaren 'Vraag' en
                    # '30:' als losse tekstblokken. Koppel alleen woorden die
                    # rechts van 'Vraag' op vrijwel dezelfde basislijn staan;
                    # een getal elders op de pagina wordt zo geen vraagstart.
                    positioned_words = []
                    for word in source_page.get_text("words"):
                        if len(word) >= 5 and str(word[4]).strip():
                            positioned_words.append({
                                "text": str(word[4]).strip(),
                                "bbox": [float(value) for value in word[:4]],
                            })
                    for label in positioned_words:
                        label_match = re.fullmatch(r"vraag[:.]?", label["text"], re.IGNORECASE)
                        fused_match = re.fullmatch(
                            r"vraag\s*(?P<number>\d{1,2})[:.)]?",
                            label["text"],
                            re.IGNORECASE,
                        )
                        if fused_match:
                            number = int(fused_match.group("number"))
                            add_supplement_candidate(
                                number, f"Vraag {number}:", label["bbox"]
                            )
                            continue
                        if not label_match:
                            continue
                        _, ly0, lx1, ly1 = label["bbox"]
                        label_center = (ly0 + ly1) / 2
                        nearby_numbers = []
                        for number_word in positioned_words:
                            number_match = re.fullmatch(
                                r"(?P<number>\d{1,2})[:.)]?",
                                number_word["text"],
                            )
                            if not number_match:
                                continue
                            nx0, ny0, nx1, ny1 = number_word["bbox"]
                            vertical_tolerance = max(6.0, min(ly1 - ly0, ny1 - ny0) * 0.65)
                            horizontal_gap = nx0 - lx1
                            center_distance = abs((ny0 + ny1) / 2 - label_center)
                            if -4.0 <= horizontal_gap <= 100.0 and center_distance <= vertical_tolerance:
                                nearby_numbers.append((
                                    center_distance + max(0.0, horizontal_gap) * 0.05,
                                    int(number_match.group("number")),
                                    number_word,
                                ))
                        if nearby_numbers:
                            _, number, number_word = min(nearby_numbers, key=lambda item: item[0])
                            add_supplement_candidate(
                                number,
                                f"Vraag {number}:",
                                number_word["bbox"],
                            )
                result["candidates"].sort(key=lambda item: (item["page_index"], item["pdf_bbox"][1]))
                result["candidate_count"] = len(result["candidates"])
                for page_result in result["pages"]:
                    page_result["candidate_count"] = len(page_result["candidates"])
        if document_type == "correctievoorschrift":
            # Het CV bevat vóór het beoordelingsmodel genummerde juridische
            # voorschriften. Die nummers zijn geen examenvragen. Start daarom
            # de detectie pas op de pagina waarop het beoordelingsmodel begint.
            model_heading = None
            with fitz.open(path) as cv_pdf:
                model_pages = []
                for index, page in enumerate(cv_pdf):
                    page_dict = page.get_text("dict")
                    heading_y = None
                    for block in page_dict.get("blocks", []):
                        if block.get("type") != 0:
                            continue
                        for line in block.get("lines", []):
                            line_text = " ".join(span.get("text", "") for span in line.get("spans", []))
                            # Het woord "beoordelingsmodel" komt ook in
                            # de juridische toelichting vóór het echte model
                            # voor. Herken uitsluitend de zelfstandige kop,
                            # eventueel voorafgegaan door het hoofdstuknummer.
                            if re.fullmatch(
                                r"\s*(?:\d{1,2}\s+)?beoordelingsmodel\s*",
                                line_text,
                                re.IGNORECASE,
                            ):
                                heading_y = float(line.get("bbox", [0, 0, 0, 0])[1])
                                # Een inhoudsopgave kan dezelfde zelfstandige
                                # kop bevatten. De echte sectiekop staat boven
                                # aan de pagina; vermeldingen lager op de
                                # pagina zijn geen start van het model.
                                if heading_y <= page.rect.height * 0.25:
                                    break
                                heading_y = None
                        if heading_y is not None:
                            break
                    if heading_y is not None:
                        model_pages.append(index)
                        if model_heading is None:
                            model_heading = (index, heading_y)
            if model_pages:
                first_model_page = model_pages[0]
                # Een CV bevat binnen open antwoorden vaak genummerde
                # subonderdelen, bijvoorbeeld "1 onjuist / 2 juist". Die
                # lijken syntactisch op hoofdvraagstarts. In het beoordelings-
                # model zijn hoofdvragen echter herkenbaar aan "maximumscore"
                # of aan de MC-regel met antwoordletter en score. Een los
                # nummer wordt alleen behouden als de eerstvolgende regel
                # zo'n beoordelingsmodelregel bevat.
                cv_valid_candidates = []
                with fitz.open(path) as cv_pdf:
                    for candidate in result["candidates"]:
                        page_index = candidate["page_index"]
                        if page_index < first_model_page:
                            continue
                        if page_index == first_model_page and candidate["pdf_bbox"][1] <= model_heading[1] + 4.0:
                            continue
                        candidate_text = candidate["text"].strip()
                        direct = re.match(r"^\d{1,2}\.?\s+maximumscore\b", candidate_text, re.IGNORECASE)
                        direct_mc = re.match(r"^\d{1,2}\.?\s+[A-F]\s+\d{1,2}\s*$", candidate_text, re.IGNORECASE)
                        if direct or direct_mc:
                            cv_valid_candidates.append(candidate)
                            continue
                        if re.fullmatch(r"\d{1,2}\.?", candidate_text):
                            # Een CV is vaak als tabel opgebouwd. De vraagkolom
                            # staat links, terwijl "maximumscore" of het MC-
                            # antwoord in een andere tekstkolom staat. De PDF-
                            # extractor geeft die kolommen niet altijd in
                            # leesvolgorde terug. Zoek daarom op PDF-coördinaten
                            # rond de vraagstart, niet uitsluitend in de vijf
                            # volgende geëxtraheerde tekstregels.
                            positioned_lines = []
                            for block in cv_pdf[page_index].get_text("dict").get("blocks", []):
                                if block.get("type") != 0:
                                    continue
                                for line in block.get("lines", []):
                                    line_text = " ".join(
                                        span.get("text", "") for span in line.get("spans", [])
                                    ).strip()
                                    bbox = line.get("bbox", [])
                                    if line_text and len(bbox) == 4:
                                        positioned_lines.append({
                                            "text": line_text,
                                            "left": float(bbox[0]),
                                            "top": float(bbox[1]),
                                            "right": float(bbox[2]),
                                            "bottom": float(bbox[3]),
                                        })

                            candidate_top = float(candidate["pdf_bbox"][1])
                            candidate_bottom = float(candidate["pdf_bbox"][3])
                            candidate_left = float(candidate["pdf_bbox"][0])

                            # Open-vraagbeoordelingen kunnen tientallen regels
                            # onder het vraagnummer staan. Een vaste marge van
                            # 48 PDF-punten kapt zulke beoordelingsblokken af.
                            # Bepaal daarom de ondergrens aan de hand van de
                            # eerstvolgende kandidaat op dezelfde vraagnummer-
                            # kolom. Genummerde subonderdelen staan doorgaans
                            # ingesprongen en begrenzen het hoofdvraagblok dus
                            # niet. Als er geen volgende hoofdvraagstart op deze
                            # pagina staat, loopt het zoekgebied tot de paginavoet.
                            later_column_starts = [
                                float(other["pdf_bbox"][1])
                                for other in result["candidates"]
                                if other is not candidate
                                and other["page_index"] == page_index
                                and float(other["pdf_bbox"][1]) > candidate_top
                                and abs(float(other["pdf_bbox"][0]) - candidate_left) <= 12.0
                            ]
                            search_bottom = min(
                                later_column_starts,
                                default=float(cv_pdf[page_index].rect.height),
                            ) - 2.0
                            # Een kandidaat kan nooit voorbij het einde van
                            # zijn pagina zoeken; een zeer dicht volgend nummer
                            # krijgt bovendien geen negatief zoekvenster.
                            search_bottom = max(candidate_bottom, search_bottom)

                            nearby_lines = [
                                item["text"] for item in positioned_lines
                                if item["bottom"] >= candidate_top - 8
                                and item["top"] <= search_bottom
                                and not (
                                    abs(item["left"] - float(candidate["pdf_bbox"][0])) < 0.5
                                    and abs(item["top"] - candidate_top) < 0.5
                                )
                            ]
                            has_maximumscore = any(
                                re.search(r"\bmaximumscore\s+\d+", line, re.IGNORECASE)
                                for line in nearby_lines
                            )
                            has_inline_mc_answer = any(
                                re.fullmatch(r"[A-F][.)]?\s+[012]", line, re.IGNORECASE)
                                for line in nearby_lines
                            )
                            # In sommige tabellen zijn antwoordletter en score
                            # afzonderlijke regels. Vergelijk regels op hun
                            # positie, zodat een andere tekstkolom of afwijkende
                            # PDF-leesvolgorde de herkenning niet verhindert.
                            nearby_positioned = [
                                item for item in positioned_lines
                                if item["bottom"] >= candidate_top - 8
                                and item["top"] <= search_bottom
                                and not (
                                    abs(item["left"] - float(candidate["pdf_bbox"][0])) < 0.5
                                    and abs(item["top"] - candidate_top) < 0.5
                                )
                            ]
                            has_split_mc_answer = any(
                                re.fullmatch(r"[A-F][.)]?", item["text"], re.IGNORECASE)
                                and any(
                                    re.fullmatch(r"[012]", other["text"])
                                    and abs(other["top"] - item["top"]) <= 24
                                    for other in nearby_positioned
                                )
                                for item in nearby_positioned
                            )
                            if has_maximumscore or has_inline_mc_answer or has_split_mc_answer:
                                cv_valid_candidates.append(candidate)
                # Sluit kandidaten uit administratieve slotpagina's. De
                # fragmentgenerator kapt het CV vóór "5 Aanleveren scores"
                # af; een vraagstart ná die grens zou anders een leeg
                # fragment opleveren en later een interne stitchfout geven.
                # Open de PDF opnieuw voor de slotsectiecontrole. De
                # eerdere contextmanager is bewust al gesloten nadat de
                # vraagregels zijn gelezen; een gesloten PyMuPDF-document mag
                # niet worden hergebruikt voor paginatoegang.
                with fitz.open(path) as cv_end_pdf:
                    cv_content_end_page_index = cv_content_end_page(cv_end_pdf)
                cv_valid_candidates = [
                    candidate for candidate in cv_valid_candidates
                    if candidate["page_index"] <= cv_content_end_page_index
                ]
                # Pas de oplopende nummerreeks pas toe nadat de CV-inleiding
                # en genummerde antwoordonderdelen zijn uitgesloten.
                ordered_cv = sorted(cv_valid_candidates, key=lambda item: (item["page_index"], item["pdf_bbox"][1]))
                result["candidates"] = []
                last_question_number = 0
                for candidate in ordered_cv:
                    if candidate["question_number"] > last_question_number:
                        result["candidates"].append(candidate)
                        last_question_number = candidate["question_number"]
                counts: dict[int, int] = {}
                for item in result["candidates"]:
                    counts[item["question_number"]] = counts.get(item["question_number"], 0) + 1
                for item in result["candidates"]:
                    item["duplicate_number"] = counts[item["question_number"]] > 1
                for page in result["pages"]:
                    if page["page_index"] < first_model_page:
                        page["candidates"] = []
                    else:
                        valid_ids = {item["id"] for item in result["candidates"]}
                        page["candidates"] = [item for item in page["candidates"]
                                              if item["id"] in valid_ids and
                                              (item["page_index"] > first_model_page or
                                               item["pdf_bbox"][1] > (model_heading[1] + 4.0))]
                    page["candidate_count"] = len(page["candidates"])
                result["candidate_count"] = len(result["candidates"])
    except Exception as exc:
        raise HTTPException(422, f"Vraagstarts konden niet worden herkend: {exc}") from exc
    if document_type == "correctievoorschrift":
        # Pas de CV-slotgrens ook ná het herstellen van eerder opgeslagen
        # handmatige kandidaten toe. Anders kan een oude handmatige start op
        # een administratieve pagina opnieuw een leeg CV-fragment veroorzaken.
        with fitz.open(path) as cv_end_pdf:
            cv_content_end_page_index = cv_content_end_page(cv_end_pdf)
        result["candidates"] = [
            item for item in result["candidates"]
            if item["page_index"] <= cv_content_end_page_index
        ]
        valid_candidate_ids = {item["id"] for item in result["candidates"]}
        for page in result["pages"]:
            page["candidates"] = [
                item for item in page["candidates"]
                if item["id"] in valid_candidate_ids
            ]
            page["candidate_count"] = len(page["candidates"])
        result["candidate_count"] = sum(
            not item.get("removed", False) for item in result["candidates"]
        )
    result["document"] = {"id": document["id"], "filename": document["filename"],
                          "sha256": document["sha256"]}
    step_key = {"opgaven":"opgaven_starts", "uitwerkbijlage":"uitwerk_starts",
                "correctievoorschrift":"cv_starts", "aanvulling_correctievoorschrift":"supplement_starts"}[document_type]
    previous = exam["steps"].get(step_key, {}).get("evidence", {})
    if previous.get("candidates"):
        # Hergebruik menselijke beslissingen zolang de bronhash gelijk blijft.
        # De opgeslagen pagina/coördinaten zijn leidend: een docent kan een
        # start immers naar een andere pagina of positie hebben verplaatst.
        decisions = {item["id"]: item for item in previous["candidates"]}
        automatic_ids = {item["id"] for item in result["candidates"]}
        for candidate in result["candidates"]:
            if candidate["id"] in decisions:
                saved = decisions[candidate["id"]]
                candidate.update({k: saved[k] for k in
                                  ("accepted", "question_number", "page_index", "pdf_bbox") if k in saved})
                candidate["removed"] = bool(saved.get("removed", False))
        for saved in previous["candidates"]:
            if saved.get("source") == "manual" and saved["id"] not in automatic_ids:
                manual = dict(saved)
                manual["text"] = manual.get("text") or "Handmatig toegevoegde vraagstart"
                result["candidates"].append(manual)
        # Herbouw paginalijsten zodat verplaatste en verwijderde kandidaten
        # ook na opnieuw openen op de juiste manier zichtbaar blijven.
        for page in result["pages"]:
            page["candidates"] = []
        for candidate in result["candidates"]:
            page = result["pages"][candidate["page_index"]]
            x0, y0, x1, y1 = candidate["pdf_bbox"]
            candidate["preview_bbox"] = [round(x0 * page["scale_x"], 2),
                                         round(y0 * page["scale_y"], 2),
                                         round(x1 * page["scale_x"], 2),
                                         round(y1 * page["scale_y"], 2)]
            if not candidate.get("removed"):
                page["candidates"].append(candidate)
        for page in result["pages"]:
            page["candidate_count"] = len(page["candidates"])
        result["candidate_count"] = sum(not item.get("removed") for item in result["candidates"])
    # Pas uitsluitend een uitlegbare rangschikkingshint toe op basis van
    # eerdere, expliciet afgeronde reviews van hetzelfde documenttype.
    # De bestaande acceptatiebeslissing, nummerreeksfilter en visuele review
    # blijven volledig intact; leren kan dus geen kandidaat stilzwijgend
    # goedkeuren of verwijderen.
    training_examples = []
    # Gebruik per examen en bron-PDF alleen de laatste review. De append-only
    # historie blijft behouden, maar tussentijdse opslagen mogen het profiel
    # niet zwaarder laten leunen op één examen.
    training_records = latest_feedback_snapshots(
        STORE.list_fragment_feedback(f"question_starts:{document_type}")
    )
    for record in training_records:
        for example in record["accepted"].get("examples", []):
            training_examples.append({
                **example,
                "exam_id": record.get("exam_id"),
            })
    learning_profile = build_learning_profile(training_examples)
    for candidate in result["candidates"]:
        page = result["pages"][candidate["page_index"]]
        features = question_start_features(candidate, page)
        adjustment = learned_adjustment(features, learning_profile)
        candidate["learning_score_adjustment"] = adjustment["score_adjustment"]
        candidate["learning_evidence"] = adjustment["evidence"]
        candidate["learning_active"] = adjustment["learning_active"]
        # Een opvallende reviewhint vereist sterker bewijs dan alleen het
        # minimum om een rangschikkingshint te berekenen: ten minste tien
        # voorbeelden uit vijf onafhankelijke examens. De checkbox en
        # automatische acceptatie blijven volledig onaangeraakt.
        strong_negative = [
            item for item in adjustment["evidence"]
            if int(item.get("examples", 0)) >= 10
            and int(item.get("independent_exams", 0)) >= 5
            and float(item.get("acceptance_rate", 0.5)) <= 0.10
        ]
        strong_positive = [
            item for item in adjustment["evidence"]
            if int(item.get("examples", 0)) >= 10
            and int(item.get("independent_exams", 0)) >= 5
            and float(item.get("acceptance_rate", 0.5)) >= 0.90
        ]
        candidate["learning_suspect"] = bool(strong_negative)
        strong_evidence = strong_negative or strong_positive
        if strong_negative:
            candidate["learning_review_hint"] = "Vergelijkbare kandidaten werden vaak afgewezen"
        elif strong_positive:
            candidate["learning_review_hint"] = "Vergelijkbare kandidaten werden vaak geaccepteerd"
        else:
            candidate["learning_review_hint"] = None
        candidate["learning_examples"] = min(
            (int(item.get("examples", 0)) for item in strong_evidence),
            default=0,
        )
        candidate["learning_exams"] = min(
            (int(item.get("independent_exams", 0)) for item in strong_evidence),
            default=0,
        )

    result["learning_profile"] = {
        "examples": learning_profile["example_count"],
        "independent_exams": learning_profile["independent_exam_count"],
        "active_features": learning_profile["active_feature_count"],
        "minimum_examples_per_feature": learning_profile["minimum_examples"],
        "minimum_independent_exams_per_feature": learning_profile["minimum_independent_exams"],
    }
    result["document_type"] = document_type
    result["step_key"] = step_key
    return result


def _save_document_question_start_review(exam_id: str, document_type: str, payload: dict):
    """Valideer en bewaar correcties voor een opgaven-, uitwerk- of CV-PDF."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    if not exam["confirmed"]:
        raise HTTPException(409, "Bevestig eerst de documenteigenschappen.")
    document = _document_for_type(exam, document_type)
    source_path = DATA / document["relative_path"]
    if STORE.sha256(source_path) != document["sha256"]:
        raise HTTPException(409, "Het bronbestand is gewijzigd sinds import.")
    with fitz.open(source_path) as source_pdf:
        page_sizes = [(page.rect.width, page.rect.height) for page in source_pdf]
    try:
        review = validate_review(payload, document["page_count"], page_sizes)
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    review["document_sha256"] = document["sha256"]
    review["detector_version"] = "0.18"
    step_key = {"opgaven":"opgaven_starts", "uitwerkbijlage":"uitwerk_starts",
                "correctievoorschrift":"cv_starts",
                "aanvulling_correctievoorschrift":"supplement_starts"}[document_type]

    # Een autosave kan pas aankomen nadat de gebruiker de stap al heeft
    # goedgekeurd. De opslaglaag vergelijkt de inhoud daarom binnen één
    # SQLite-schrijftransactie. Zo kan een identieke late autosave de status
    # 'complete' niet terugzetten naar 'pending'; echte wijzigingen doen dat
    # nadrukkelijk wel en vragen opnieuw om visuele goedkeuring.
    saved_as_draft = STORE.save_step_draft_preserving_identical_complete(
        exam_id,
        step_key,
        review,
        identity_fields=("candidates", "document_sha256"),
    )
    same_approved_candidates = not saved_as_draft

    return {"ok": True, "review": review,
            "complete": bool(same_approved_candidates),
            "step_status": "complete" if same_approved_candidates else "pending",
            "message": ("Bestaande goedkeuring behouden; er zijn geen inhoudelijke wijzigingen."
                        if same_approved_candidates else
                        "Review als concept opgeslagen. De stap is nog niet afgerond; controleer alle pagina's opnieuw en keur de vraagstarts expliciet goed.")}


@app.get("/api/exams/{exam_id}/question-starts")
def get_question_starts(exam_id: str):
    """Compatibele route voor de vraagstarts van het opgavendocument."""
    return _load_document_question_starts(exam_id, "opgaven")


@app.post("/api/exams/{exam_id}/question-starts/review")
def save_question_start_review(exam_id: str, payload: dict):
    """Compatibele reviewroute voor de vraagstarts van het opgavendocument."""
    return _save_document_question_start_review(exam_id, "opgaven", payload)


@app.get("/api/exams/{exam_id}/document-question-starts/{document_type}")
def get_document_question_starts(exam_id: str, document_type: str):
    """Vraagstarts detecteren in opgaven, uitwerkbijlage of CV."""
    return _load_document_question_starts(exam_id, document_type)


@app.post("/api/exams/{exam_id}/document-question-starts/{document_type}/review")
def save_document_question_start_review(exam_id: str, document_type: str, payload: dict):
    """Menselijke vraagstartcorrecties voor de gekozen documentsoort bewaren."""
    return _save_document_question_start_review(exam_id, document_type, payload)


def _white_row_ranges(image_path: str | Path) -> list[list[int]]:
    """Geef intervallen terug van volledig zuiver witte horizontale beeldrijen.

    Een grensrij is alleen geldig als iedere pixel van links tot rechts exact
    RGB(255, 255, 255) is. Er wordt bewust niet naar grijswaarden omgerekend:
    daardoor kan een zeer lichte grijze of gekleurde pixel nooit onbedoeld
    als witte grens worden geaccepteerd. Intervallen houden de API-respons
    compact, ook bij lange examenafbeeldingen.
    """
    with Image.open(image_path) as source:
        rgb = source.convert("RGB")
        width, height = rgb.size
        raw = rgb.tobytes()
        bytes_per_row = width * 3

    ranges: list[list[int]] = []
    range_start: int | None = None
    for y in range(height):
        # In RGB zijn drie bytes per pixel nodig. Een zuiver witte rij bevat
        # uitsluitend de bytewaarde 255, dus precies 3 * breedte bytes.
        row = raw[y * bytes_per_row:(y + 1) * bytes_per_row]
        is_fully_white = row.count(255) == bytes_per_row
        if is_fully_white and range_start is None:
            range_start = y
        elif not is_fully_white and range_start is not None:
            ranges.append([range_start, y - 1])
            range_start = None
    if range_start is not None:
        ranges.append([range_start, height - 1])
    return ranges


def _extract_stitched_selection_text(
    pdf_path: str | Path,
    page_metadata: list[dict[str, Any]],
    top: float,
    bottom: float,
    *,
    render_scale: float = 1.25,
    bold_only: bool = False,
) -> str:
    """Haal de tekst op uit exact het geselecteerde gebied van de stitchafbeelding.

    De vraagafbeelding is leidend voor de grenzen. Voor de automatische
    type-/puntenvoorstellen halen we daarnaast de selecteerbare PDF-tekst op
    uit precies hetzelfde verticale bereik. De coördinaten worden teruggezet
    via de crop-, render- en stitchmetadata; zo wordt niet per ongeluk de tekst
    van de volledige pagina of van de volgende vraag meegenomen.
    """
    if bottom <= top:
        return ""

    text_parts: list[str] = []
    with fitz.open(pdf_path) as pdf:
        for page_info in page_metadata:
            page_number = int(page_info["page_number"])
            if page_number < 1 or page_number > pdf.page_count:
                continue

            # Alleen het overlappende deel van deze bronpagina wordt uitgelezen.
            page_top = float(page_info["top"])
            page_bottom = float(page_info["bottom"])
            overlap_top = max(float(top), page_top)
            overlap_bottom = min(float(bottom), page_bottom)
            if overlap_bottom <= overlap_top:
                continue

            # De lange afbeelding is per pagina eerst gecropt en daarna
            # eventueel proportioneel geschaald naar de gemeenschappelijke
            # stitchbreedte. Draai beide stappen in omgekeerde volgorde terug.
            crop_pixels = page_info.get("crop_pixels", [0, 0, 0, 0])
            crop_top = float(crop_pixels[1])
            rendered_width = max(1.0, float(page_info.get("render_width", 1)))
            stitched_width = max(1.0, float(page_info.get("stitched_width", rendered_width)))
            source_width = max(1.0, float(page_info.get("source_width", 1)))
            resize_factor = stitched_width / rendered_width

            local_output_y0 = (overlap_top - page_top) / resize_factor
            local_output_y1 = (overlap_bottom - page_top) / resize_factor
            if page_info.get("cv_cleaned"):
                # De CV-werkafbeelding is vóór het stitchen ingekort. Zet de
                # geselecteerde pixels eerst terug via de segmentkaart naar
                # de oorspronkelijke render; pas daarna naar PDF-punten.
                local_source_y0 = _map_cv_cleaned_row_to_source(
                    page_info.get("row_map", []), local_output_y0
                )
                local_source_y1 = _map_cv_cleaned_row_to_source(
                    page_info.get("row_map", []), local_output_y1
                )
            else:
                local_source_y0, local_source_y1 = local_output_y0, local_output_y1
            render_y0 = local_source_y0 + crop_top
            render_y1 = local_source_y1 + crop_top

            # Gebruik de feitelijke renderfactor uit de paginametadata, in
            # plaats van een vaste 1.25. Dat is belangrijk bij PDF's met
            # afwijkende paginagrootte, rendererinstellingen of toekomstige
            # wijzigingen aan de stitch. render_width/source_width is de
            # schaal van de oorspronkelijke pagina naar renderpixels; crop- en
            # stitch-resizing worden hierboven al in omgekeerde volgorde
            # teruggedraaid. De parameter render_scale blijft als fallback
            # voor oude metadata die geen bronbreedte bevatten.
            actual_render_scale = rendered_width / source_width
            if actual_render_scale <= 0:
                actual_render_scale = render_scale
            pdf_y0 = max(0.0, render_y0 / actual_render_scale)
            pdf_y1 = min(float(page_info["source_height"]), render_y1 / actual_render_scale)
            if pdf_y1 <= pdf_y0:
                continue

            page = pdf[page_number - 1]
            clip = fitz.Rect(0, pdf_y0, page.rect.width, pdf_y1)
            extracted = (_scripted_pdf_bold_text(page, clip) if bold_only else page.get_text("text", clip=clip, sort=True)).strip()
            if extracted:
                text_parts.append(extracted)

    return "\n".join(text_parts)


def _first_nonempty_text_line(text: str) -> str:
    """Geef de eerste zichtbare tekstregel terug voor de titel van een contextgroep.

    De volgorde uit de PDF-tekstextractie blijft leidend. Lege regels en regels
    met uitsluitend witruimte worden overgeslagen; de inhoud wordt niet
    herschreven of inhoudelijk samengevat.
    """
    return next((line.strip() for line in str(text or "").splitlines() if line.strip()), "")


def _context_title_for_selection(
    pdf_path: str | Path,
    page_metadata: list[dict[str, Any]],
    selection: dict[str, Any],
) -> str:
    """Leid de contexttitel af uit de eerste tekstregel binnen het fragment."""
    extracted = _extract_stitched_selection_text(
        pdf_path, page_metadata,
        float(selection.get("top", 0)),
        float(selection.get("bottom", 0)),
    )
    generic_header = re.compile(
        r"(?:(?:biologie\s+)?(?:havo|vwo)\s+\d{4}(?:\s+.*)?|"
        r"(?:havo|vwo)\s+biologie\s+\d{4}(?:\s+.*)?|"
        r"tijdvak\s+[123](?:\s+.*)?|vraag\s+\d{1,2}(?:\s+.*)?|"
        r"opgave\s+\d{1,2}(?:\s+.*)?|lees\s+verder(?:\s+.*)?)",
        re.IGNORECASE,
    )
    for line in str(extracted or "").splitlines():
        title = line.strip()
        if not title or generic_header.fullmatch(title):
            continue
        return title
    return ""


def _context_group_titles_for_selections(contexts: list[dict[str, Any]]) -> dict[str, str]:
    """Bepaal titels op basis van expliciete groepen; gebruik overlap alleen als legacy-terugval.

    Nieuwe dossiers bewaren context_group_id al in stap 3. Twee verschillende
    groepen mogen daarom niet meer samenvallen alleen omdat hun vraagnummers
    overlappen. Oudere dossiers zonder die metadata blijven compatibel via de
    vroegere overlapmethode.
    """
    ordered = sorted(
        (item for item in contexts if item.get("type") == "context"),
        key=lambda item: (float(item.get("top", 0)), float(item.get("bottom", 0))),
    )
    fallback = "Titel niet beschikbaar in de PDF-tekstlaag"
    titles: dict[str, str] = {}

    explicit_groups: dict[str, list[dict[str, Any]]] = {}
    legacy_items: list[dict[str, Any]] = []
    for item in ordered:
        group_id = str(item.get("context_group_id") or "").strip()
        if group_id:
            explicit_groups.setdefault(group_id, []).append(item)
        else:
            legacy_items.append(item)

    def assign_title(parts: list[dict[str, Any]]) -> None:
        parts.sort(key=lambda item: (float(item.get("top", 0)), float(item.get("bottom", 0))))
        title = next(
            (
                str(item.get("context_title") or "").strip()
                for item in parts
                if str(item.get("context_title") or "").strip()
            ),
            fallback,
        )
        for item in parts:
            identifier = str(item.get("id") or "")
            if identifier:
                titles[identifier] = title

    # Expliciete IDs zijn de bron van waarheid voor alle nieuwe fragmenten.
    for parts in explicit_groups.values():
        assign_title(parts)

    # Legacy-dossiers hebben nog geen groeps-ID; behoud daarvoor de oude
    # overlapkoppeling, maar vergelijk ze uitsluitend onderling.
    if legacy_items:
        parents = list(range(len(legacy_items)))

        def find_root(index: int) -> int:
            while parents[index] != index:
                parents[index] = parents[parents[index]]
                index = parents[index]
            return index

        def numbers(selection: dict[str, Any]) -> set[int]:
            result: set[int] = set()
            for value in selection.get("question_numbers", []):
                try:
                    number = int(value)
                except (TypeError, ValueError):
                    continue
                if 1 <= number <= 60:
                    result.add(number)
            return result

        number_sets = [numbers(item) for item in legacy_items]
        for left in range(len(legacy_items)):
            for right in range(left + 1, len(legacy_items)):
                if not number_sets[left].intersection(number_sets[right]):
                    continue
                root_left, root_right = find_root(left), find_root(right)
                if root_left != root_right:
                    parents[root_right] = root_left

        groups: dict[int, list[dict[str, Any]]] = {}
        for index, item in enumerate(legacy_items):
            groups.setdefault(find_root(index), []).append(item)
        for parts in groups.values():
            assign_title(parts)

    return titles

def _nearest_white_row(y: float, ranges: list[list[int]]) -> int:
    """Rond een voorgestelde grens af op de dichtstbijzijnde volledig witte rij."""
    if not ranges:
        raise ValueError("In de lange afbeelding is geen volledig witte horizontale rij gevonden.")
    target = max(0.0, float(y))
    nearest = min(
        (max(start, min(end, round(target))) for start, end in ranges),
        key=lambda candidate: abs(candidate - target),
    )
    return int(nearest)


def _is_white_boundary(y: float, ranges: list[list[int]]) -> bool:
    """Controleer of een opgeslagen integergrens op een volledig witte rij ligt.

    Afronden is hier niet toegestaan: een coördinaat van bijvoorbeeld 12,4 px
    is niet dezelfde grens als de witte pixelrij 12. De browser stuurt
    integerpixelrijen; de server dwingt diezelfde afspraak af.
    """
    try:
        value = float(y)
    except (TypeError, ValueError):
        return False
    if not value.is_integer():
        return False
    row = int(value)
    return any(start <= row <= end for start, end in ranges)


def _fragment_step_keys(document_type: str) -> tuple[str, str]:
    """Koppel documentsoort aan de start- en fragmentreviewstap."""
    mapping = {
        "opgaven": ("opgaven_starts", "opgaven_fragments"),
        "uitwerkbijlage": ("uitwerk_starts", "uitwerk_fragments"),
        "correctievoorschrift": ("cv_starts", "cv_fragments"),
        "aanvulling_correctievoorschrift": ("supplement_starts", "supplement_fragments"),
    }
    if document_type not in mapping:
        raise HTTPException(404, "Dit documenttype heeft geen fragmentreview.")
    return mapping[document_type]


def _load_document_fragments(exam_id: str, document_type: str):
    """Genereer of herbouw de fragmentvoorstellen voor een documentsoort."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    starts_step_key, fragments_step_key = _fragment_step_keys(document_type)
    starts_step = exam["steps"].get(starts_step_key, {})
    if starts_step.get("status") != "complete":
        # Oude browserversies konden een afgeronde stap door een bezoek zonder
        # inhoudelijke wijziging terugzetten naar pending. Herstel uitsluitend
        # wanneer de oorspronkelijke goedgekeurde evidence nog exact gelijk is.
        if STORE.restore_step_if_unchanged(exam_id, starts_step_key):
            exam = STORE.get_exam(exam_id)
            starts_step = exam["steps"].get(starts_step_key, {})

    if starts_step.get("status") != "complete":
        status = starts_step.get("status", "ontbreekt")
        step_title = STEP_BY_KEY.get(starts_step_key)
        display_title = step_title.title if step_title else starts_step_key
        baseline = STORE.get_step_reopen_baseline(exam_id, starts_step_key)
        changed_details = (
            changed_question_start_details(baseline, starts_step.get("evidence", {}))
            if baseline is not None else []
        )
        changed_numbers = (
            sorted({item["question_number"] for item in changed_details})
            if baseline is not None else []
        )
        if baseline is not None and not changed_numbers:
            changed_numbers = changed_question_start_numbers(
                baseline, starts_step.get("evidence", {})
            )
        document_label = {
            "opgaven": "opgavenboekje",
            "uitwerkbijlage": "uitwerkbijlage",
            "correctievoorschrift": "correctievoorschrift",
            "aanvulling_correctievoorschrift": "CV-aanvulling",
        }.get(document_type, document_type)
        message = (
            f"De stap '{display_title}' voor het {document_label} is niet afgerond "
            f"(interne status: {status}; stapcode: {starts_step_key}). "
            "Daarom kan de bijbehorende fragmentcontrole en de antwoordencontrole niet doorgaan."
        )
        if changed_details:
            descriptions = []
            for item in changed_details:
                page_text = (
                    "pagina " + "/".join(str(page) for page in item["page_numbers"])
                    if item["page_numbers"] else "paginapositie onbekend"
                )
                descriptions.append(
                    f"vraag {item['question_number']} ({page_text}; {item['change']})"
                )
            message += " Controleer opnieuw: " + "; ".join(descriptions) + "."
        elif baseline is None:
            message += (
                " Er is geen goedgekeurde vergelijkingsmomentopname beschikbaar; "
                "de app kan daardoor niet betrouwbaar vaststellen welke vraagstarts zijn gewijzigd."
            )
        else:
            message += " De opgeslagen selectie wijkt af van de laatst goedgekeurde selectie."
        message += (
            f" Open '{display_title}' en controleer de bestaande selectie. "
            "De werkruimte wordt opnieuw ingelezen zodat de actuele status zichtbaar wordt."
        )
        raise HTTPException(409, detail={
            "message": message,
            "step_key": starts_step_key,
            "step_title": display_title,
            "document_type": document_type,
            "status": status,
            "changed_question_numbers": changed_numbers,
            "changed_question_starts": changed_details,
        })
    document = _document_for_type(exam, document_type)
    source_path = DATA / document["relative_path"]
    if STORE.sha256(source_path) != document["sha256"]:
        raise HTTPException(409, "Het bronbestand is gewijzigd sinds import.")
    accepted = [item for item in starts_step["evidence"].get("candidates", []) if item.get("accepted") and not item.get("removed")]
    output_dir = DATA / "exams" / exam_id / "derived" / f"{document_type}_fragments"
    previous = exam["steps"].get(fragments_step_key, {}).get("evidence", {})
    boundary_overrides = {int(item["question_number"]): item
                          for item in previous.get("boundary_overrides", [])}
    # Geleerde grensoffsets worden alleen als voorlopig voorstel gebruikt.
    # Een handmatig opgeslagen override wordt daarna samengevoegd en wint dus
    # altijd van het leerprofiel.
    if accepted:
        boundary_profile = build_boundary_learning_profile(
            STORE.list_fragment_feedback()
        ).get(document_type, {})
        if boundary_profile.get("active"):
            with fitz.open(source_path) as learning_pdf:
                page_heights = [float(page.rect.height) for page in learning_pdf]
                if document_type == "correctievoorschrift":
                    # Gebruik dezelfde inhoudsgrens als de fragmentgenerator:
                    # de administratieve slotpagina mag geen leergrens worden.
                    page_heights = page_heights[:cv_content_end_page(learning_pdf) + 1]
            learned = learned_boundary_overrides(
                accepted, page_heights, boundary_profile
            )
            for number, override in learned.items():
                boundary_overrides.setdefault(number, override)
    try:
        proposals = generate_question_fragments(source_path, accepted, output_dir,
                                                document_type=document_type,
                                                boundary_overrides=boundary_overrides)
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    # Voor opgaven zijn de handmatig geselecteerde fragmenten op de lange
    # examenstrook leidend. Zo gebruikt de analyse exact dezelfde grenzen als
    # de docent in stap 3 heeft vastgesteld; de oude automatische voorstellen
    # blijven alleen als terugval beschikbaar voor oudere examendossiers.
    if document_type in {"opgaven", "uitwerkbijlage", "correctievoorschrift", "aanvulling_correctievoorschrift"} and previous.get("stitched_selections"):
        # Zowel de opgaven als de uitwerkbijlage gebruiken nu de visueel
        # goedgekeurde lange afbeelding als bron voor definitieve vraag-PNG's.
        # De selectiecoördinaten zijn daardoor exact gelijk aan de grenzen die
        # de docent in de interactieve fragmentreview heeft gecontroleerd.
        stitched_dir = DATA / "exams" / exam_id / "derived" / f"{document_type}_stitched"
        stitched_path = stitched_dir / "exam-long.png"
        # Bouw de metadata opnieuw op naast de afbeelding. Die metadata is
        # nodig om de geselecteerde pixelstrook terug te rekenen naar de
        # exacte bronpagina's en PDF-tekstcoördinaten.
        # Opgaven slaan de omslag over; uitwerkbijlagen en CV's beginnen
        # op pagina 1. De cache gebruikt dezelfde paginakeuze als de review.
        stitched_metadata = _load_or_build_stitched_exam(
            source_path, stitched_path, document["sha256"],
            start_page=1 if document_type == "opgaven" else _stitched_page_selection(source_path, document_type)[0],
            end_page=_stitched_page_selection(source_path, document_type)[1],
            start_y=_stitched_page_selection(source_path, document_type)[2],
            clean_cv=document_type == "correctievoorschrift",
        )
        if (document_type == "correctievoorschrift"
                and not _stitched_selection_matches_image(previous, stitched_path)):
            legacy_path = stitched_path.with_suffix(".legacy-metadata.json")
            if legacy_path.is_file():
                try:
                    legacy_metadata = json.loads(legacy_path.read_text(encoding="utf-8"))
                    previous = dict(previous)
                    previous["stitched_selections"] = _remap_cv_stitched_selections(
                        previous.get("stitched_selections", []),
                        legacy_metadata,
                        stitched_metadata,
                    )
                    previous["stitched_image_sha256"] = _stitched_image_fingerprint(stitched_path)
                except (OSError, ValueError, TypeError, KeyError):
                    # Bij onvolledige oude metadata volgt de bestaande veilige
                    # herstelmelding; nooit stilzwijgend grenzen weggooien.
                    pass
        if not _stitched_selection_matches_image(previous, stitched_path):
            step_label = {
                "opgaven": "stap 3 (Vraagfragmenten opgaven)",
                "uitwerkbijlage": "stap 6 (Fragmenten uitwerkbijlage)",
                "correctievoorschrift": "stap 8 (Correctievoorschrift verwerken)",
                "aanvulling_correctievoorschrift": "stap 10 (Fragmenten CV-aanvulling)",
            }[document_type]
            raise HTTPException(
                409,
                f"De opgeslagen fragmentgrenzen horen bij een oudere versie van de lange afbeelding. "
                f"Heropen {step_label}, controleer de grenzen opnieuw en sla ze op. "
                "Het examen hoeft niet opnieuw geïmporteerd te worden."
            )
        stitched_questions = [item for item in previous["stitched_selections"] if item.get("type") == "vraag"]
        stitched_contexts = [item for item in previous["stitched_selections"] if item.get("type") == "context"]
        question_map = {int(item["question_number"]): item for item in accepted}
        rebuilt_questions = []
        with Image.open(stitched_path) as stitched_image:
            # De lange CV-werkafbeelding is inmiddels al vóór het stitchen
            # opgeschoond. Gebruik daarom exact de goedgekeurde pixelgrenzen
            # op die schone afbeelding; een tweede crop-/compressieronde zou
            # de nieuwe coördinatenkaart juist weer ongeldig maken.
            for selection_index, selection in enumerate(stitched_questions, 1):
                top = max(0, min(stitched_image.height, int(selection["top"])))
                bottom = max(top + 1, min(stitched_image.height, int(selection["bottom"])))
                # Bouw het definitieve fragment per bronpagina op. Daardoor
                # kan de lege ruimte onderaan iedere pagina verdwijnen, ook
                # wanneer één vraag over meerdere pagina's loopt. De pagina's
                # blijven afzonderlijke stukken: interne witruimte binnen een
                # pagina wordt nooit samengedrukt of verwijderd.
                page_pieces: list[Image.Image] = []
                for page_info in stitched_metadata.get("pages", []):
                    page_top = int(page_info["top"])
                    page_bottom = int(page_info["bottom"])
                    overlap_top = max(top, page_top)
                    overlap_bottom = min(bottom, page_bottom)
                    if overlap_bottom <= overlap_top:
                        continue

                    source_piece = stitched_image.crop(
                        (0, overlap_top, stitched_image.width, overlap_bottom)
                    )
                    if overlap_bottom >= page_bottom:
                        # Alleen een selectie die tot de echte pagina-onderrand
                        # doorloopt, kan overtollige paginawitruimte bevatten.
                        trimmed_piece, _removed_bottom = trim_bottom_whitespace(
                            source_piece
                        )
                    else:
                        # Een selectie die vóór de pagina-onderrand stopt,
                        # eindigt bij een vraaggrens. De ruimte tot die grens
                        # kan betekenisvol zijn en blijft daarom onaangeroerd.
                        trimmed_piece = source_piece.copy()
                    source_piece.close()
                    page_pieces.append(trimmed_piece)

                # Oudere examendossiers kunnen onvolledige paginametadata
                # hebben. In dat uitzonderlijke geval blijft de oorspronkelijke
                # selectie beschikbaar; we verzinnen dan geen paginagrenzen.
                if not page_pieces:
                    page_pieces.append(
                        stitched_image.crop(
                            (0, top, stitched_image.width, bottom)
                        )
                    )

                # Paginastukken sluiten direct op elkaar aan; de lege ondermarges
                # zijn al veilig verwijderd. Geen kunstmatige strook ertussen.
                fragment_height = sum(piece.height for piece in page_pieces)
                crop = Image.new(
                    "RGB",
                    (stitched_image.width, fragment_height),
                    "white",
                )
                offset_y = 0
                for piece in page_pieces:
                    crop.paste(piece, (0, offset_y))
                    offset_y += piece.height
                    piece.close()

                # De inhoudshash maakt de PNG-url uniek bij elke gewijzigde
                # uitsnede, zodat stap 4 niet een oude browsercache toont.
                crop_digest = hashlib.sha256(crop.tobytes()).hexdigest()[:12]
                filename = f"selected-question-{selection_index:02d}-{crop_digest}.png"
                crop.save(output_dir / filename, format="PNG", optimize=True)
                crop.close()
                url = f"/api/question-fragment-images/{exam_id}/{document_type}/{filename}"
                # Een selectie kan alleen een definitief vraagfragment opleveren
                # wanneer het nummer ook voorkomt in de goedgekeurde vraagstarts.
                # Sla een ontbrekende koppeling niet stilzwijgend over: dan lijkt
                # de CV-verwerking compleet terwijl bijvoorbeeld vraag 28 of 30
                # volledig uit de fragmenten verdwenen is.
                for number in selection.get("question_numbers", []):
                    normalised_number = int(number)
                    start = question_map.get(normalised_number)
                    if not start:
                        raise HTTPException(
                            409,
                            f"CV-fragment gekoppeld aan vraag {normalised_number}, "
                            "maar voor dit nummer bestaat geen goedgekeurde vraagstart. "
                            "Heropen stap 7 (Vraagstarts correctievoorschrift), "
                            "controleer de detectie en sla de goedgekeurde vraagstarts opnieuw op."
                        )
                    rebuilt_questions.append({
                        "question_number": int(number), "start_id": start["id"],
                        "first_page": next(
                            (page["page_number"] for page in stitched_metadata["pages"]
                             if float(page["top"]) <= top < float(page["bottom"])),
                            start["page_index"] + 1,
                        ),
                        "last_page": next(
                            (page["page_number"] for page in reversed(stitched_metadata["pages"])
                             if float(page["top"]) < bottom and float(page["bottom"]) > top),
                            start["page_index"] + 1,
                        ),
                        "segments": [{"page_number": start["page_index"] + 1, "filename": filename, "url": url}],
                        "source_segments": None, "stitched": True,
                        # Analyseer uitsluitend de tekst binnen de goedgekeurde
                        # visuele selectie. De segmentkaart vertaalt deze
                        # opgeschoonde pixels terug naar de juiste PDF-regels.
                        "extracted_text": _extract_stitched_selection_text(
                            source_path, stitched_metadata["pages"], top, bottom
                        ),
                        "bold_text": _extract_stitched_selection_text(
                            source_path, stitched_metadata["pages"], top, bottom, bold_only=True
                        ),
                        "reviewed": True,
                        "selection_id": selection.get("id"),
                    })
        if rebuilt_questions:
            proposals["questions"] = sorted(rebuilt_questions, key=lambda item: item["question_number"])
            proposals["question_count"] = len(proposals["questions"])
        if document_type == "opgaven":
            proposals["selected_contexts"] = stitched_contexts
    proposals["document"] = {"id": document["id"], "filename": document["filename"],
                             "sha256": document["sha256"]}
    proposals["document_type"] = document_type
    proposals["step_key"] = fragments_step_key
    raw_reviewed_numbers = previous.get("reviewed_question_numbers", [])
    # Oudere 0.17-builds konden hier per ongeluk een integer (het aantal
    # gecontroleerde vragen) opslaan. Dat getal is geen lijst met vraag-ID's;
    # behandel zulke records veilig als nog niet individueel gecontroleerd.
    reviewed_numbers = set(raw_reviewed_numbers) if isinstance(raw_reviewed_numbers, list) else set()
    for question in proposals["questions"]:
        question["reviewed"] = question["question_number"] in reviewed_numbers
    # Geef het fragmentenscherm de historische grenscorrecties mee. Deze
    # worden nog niet automatisch op een bestaande selectie toegepast; ze
    # zijn een uitlegbare referentie voor de volgende voorstelgeneratie.
    boundary_profiles = build_boundary_learning_profile(STORE.list_fragment_feedback())
    proposals["learning_boundary_profile"] = boundary_profiles.get(document_type, {
        "examples": 0, "active": False,
        "median_start_offset": None, "median_end_offset": None,
    })
    return proposals


def _save_document_fragment_review(exam_id: str, document_type: str, payload: dict):
    """Valideer en bewaar de fragmentcontrole van een documentsoort."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    starts_step_key, fragments_step_key = _fragment_step_keys(document_type)
    starts_step = exam["steps"].get(starts_step_key, {})
    if starts_step.get("status") != "complete":
        raise HTTPException(409, "Vraagstarts zijn nog niet goedgekeurd.")
    expected = {item["question_number"] for item in starts_step["evidence"].get("candidates", [])
                if item.get("accepted") and not item.get("removed")}
    reviewed = payload.get("reviewed_question_numbers")
    if not isinstance(reviewed, list) or any(not isinstance(number, int) for number in reviewed):
        raise HTTPException(422, "De lijst met gecontroleerde vraagnummers is ongeldig.")
    if not isinstance(reviewed, list):
        raise HTTPException(422, "De lijst met gecontroleerde vraagnummers moet een lijst zijn.")
    reviewed_set = set(reviewed)
    if not reviewed_set.issubset(expected):
        raise HTTPException(422, "Er is een vraagnummer aangeleverd dat niet bij de goedgekeurde starts hoort.")
    # Grenzen zijn in PDF-punten uitgedrukt. Valideer ze tegen de echte
    # eerste en laatste pagina van iedere vraag voordat ze als override worden
    # opgeslagen. Dit voorkomt lege uitsneden of uitsneden buiten de pagina.
    boundaries = payload.get("boundary_overrides", [])
    if not isinstance(boundaries, list):
        raise HTTPException(422, "De lijst met aangepaste fragmentgrenzen is ongeldig.")
    starts_by_number = {item["question_number"]: item for item in starts_step["evidence"].get("candidates", [])
                        if item.get("accepted") and not item.get("removed")}
    source_path = DATA / _document_for_type(exam, document_type)["relative_path"]
    with fitz.open(source_path) as source_pdf:
        page_sizes = [(page.rect.width, page.rect.height) for page in source_pdf]
        cv_content_end_page_index = (
            cv_content_end_page(source_pdf)
            if document_type == "correctievoorschrift"
            else len(page_sizes) - 1
        )
    ordered_starts = sorted(starts_by_number.values(),
                            key=lambda value: (value["page_index"], value["pdf_bbox"][1]))
    clean_boundaries = []
    seen_boundaries = set()
    for item in boundaries:
        if not isinstance(item, dict):
            raise HTTPException(422, "Een fragmentgrens heeft een ongeldig formaat.")
        number = item.get("question_number")
        if not isinstance(number, int) or number not in expected or number in seen_boundaries:
            raise HTTPException(422, "Een fragmentgrens hoort niet bij een unieke goedgekeurde vraag.")
        seen_boundaries.add(number)
        start = starts_by_number[number]
        index = ordered_starts.index(start)
        next_start = ordered_starts[index + 1] if index + 1 < len(ordered_starts) else None
        first_page = start["page_index"]
        last_page = next_start["page_index"] if next_start else (
            cv_content_end_page_index
        )
        start_y = float(item.get("start_y"))
        end_y = float(item.get("end_y"))
        first_height = page_sizes[first_page][1]
        last_height = page_sizes[last_page][1]
        if not (0 <= start_y < first_height and 0 < end_y <= last_height):
            raise HTTPException(422, f"Fragmentgrenzen vallen buiten de pagina bij vraag {number}.")
        if first_page == last_page and start_y >= end_y:
            raise HTTPException(422, f"De boven- en ondergrens kruisen elkaar bij vraag {number}.")
        clean_boundaries.append({"question_number": number, "start_y": start_y, "end_y": end_y})
    # Bewaar aanvullende stitchselecties wanneer de compatibele grensreview
    # de bestaande workflowvelden bijwerkt. Zonder deze merge zouden de
    # context-/vraagselecties verdwijnen zodra de stap wordt goedgekeurd.
    previous_evidence = exam["steps"].get(fragments_step_key, {}).get("evidence", {})
    evidence = {**previous_evidence,
                "reviewed_question_numbers": sorted(reviewed_set),
                "expected_question_numbers": sorted(expected),
                "reviewed_all_questions": bool(payload.get("reviewed_all_questions")),
                "boundary_overrides": clean_boundaries,
                "document_sha256": starts_step["evidence"].get("document_sha256")}
    # Een autosave die na de afrondactie aankomt, mag een identieke goedkeuring
    # niet terugzetten naar 'pending'. Bij een echte inhoudelijke wijziging
    # wordt de bestaande goedkeuring juist wel ingetrokken.
    STORE.save_step_draft_preserving_identical_complete(
        exam_id, fragments_step_key, evidence, identity_fields=tuple(evidence.keys())
    )
    return {"ok": True, "reviewed_count": len(reviewed_set), "expected_count": len(expected),
            "complete": evidence["reviewed_all_questions"] and reviewed_set == expected}


@app.get("/api/exams/{exam_id}/question-fragments")
def get_question_fragments(exam_id: str):
    """Compatibele fragmentroute voor het opgavendocument."""
    return _load_document_fragments(exam_id, "opgaven")


@app.post("/api/exams/{exam_id}/question-fragments/review")
def save_question_fragment_review(exam_id: str, payload: dict):
    """Compatibele reviewroute voor vraagfragmenten van de opgaven."""
    return _save_document_fragment_review(exam_id, "opgaven", payload)



def _stitched_context_selection_starts_new_group(
    pdf: fitz.Document,
    page_metadata: list[dict[str, Any]],
    selection: dict[str, Any],
) -> bool:
    """Herken een nieuwe contextgroeptitel in de bronpagina van een stitchfragment.

    De coördinaten worden op exact dezelfde manier terugvertaald als bij
    tekstextractie uit de lange afbeelding. Dit is alleen een inhoudelijk
    groepsanker; de opgeslagen pixelgrenzen worden hier nooit aangepast.
    """
    top = float(selection.get("top", 0))
    bottom = float(selection.get("bottom", 0))
    page_info = next(
        (
            item for item in page_metadata
            if min(bottom, float(item.get("bottom", 0)))
            > max(top, float(item.get("top", 0)))
        ),
        None,
    )
    if page_info is None:
        return False

    page_number = int(page_info.get("page_number", 0) or 0)
    if not 1 <= page_number <= pdf.page_count:
        return False
    overlap_top = max(top, float(page_info["top"]))
    overlap_bottom = min(bottom, float(page_info["bottom"]))
    if overlap_bottom <= overlap_top:
        return False

    rendered_width = max(1.0, float(page_info.get("render_width", 1)))
    stitched_width = max(1.0, float(page_info.get("stitched_width", rendered_width)))
    resize_factor = stitched_width / rendered_width
    local_y0 = (overlap_top - float(page_info["top"])) / resize_factor
    local_y1 = (overlap_bottom - float(page_info["top"])) / resize_factor
    crop_pixels = page_info.get("crop_pixels", [0, 0, 0, 0])
    crop_top = float(crop_pixels[1])
    render_y0 = local_y0 + crop_top
    render_y1 = local_y1 + crop_top
    source_width = max(1.0, float(page_info.get("source_width", 1)))
    actual_render_scale = rendered_width / source_width
    source_height = float(page_info.get("source_height", 0))
    pdf_y0 = max(0.0, render_y0 / actual_render_scale)
    pdf_y1 = min(source_height, render_y1 / actual_render_scale)
    if pdf_y1 <= pdf_y0:
        return False

    page = pdf[page_number - 1]
    clip = fitz.Rect(0, pdf_y0, page.rect.width, pdf_y1)
    extracted = page.get_text("text", clip=clip, sort=True).strip()
    return _page_starts_new_context(page, clip, extracted)


def _repair_automatic_context_links(selections: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Herstel oude automatische contextkoppelingen bij het laden van stap 3.

    Een eerdere versie koppelde contexten zonder rekening te houden met de
    bronpagina aan de voorafgaande of eerstvolgende vraag. Herstel oude
    automatische koppelingen daarom uitsluitend wanneer zowel de context als
    de vraagfragmenten een expliciete, gelijke paginaverankering hebben.
    Ontbreekt die metadata, maak de koppeling dan leeg zodat de docent haar
    handmatig kan controleren. Handmatige koppelingen blijven ongemoeid.
    """
    repaired = [dict(item) for item in selections]
    question_items = sorted(
        (item for item in repaired if item.get("type") == "vraag"),
        key=lambda item: float(item.get("top", 0)),
    )
    automatic_contexts = sorted(
        (
            item for item in repaired
            if item.get("type") == "context"
            and str(item.get("label", "")).startswith("Automatisch contextvoorstel")
            and (
                re.fullmatch(r"auto-context-between-\d+-\d+", str(item.get("id", "")))
                or re.fullmatch(r"auto-context-before-\d+", str(item.get("id", "")))
            )
        ),
        key=lambda item: float(item.get("top", 0)),
    )

    for index, context in enumerate(automatic_contexts):
        label = str(context.get("label", ""))
        current_numbers = context.get("question_numbers", [])
        identifier = str(context.get("id", ""))
        between = re.fullmatch(r"auto-context-between-(\d+)-(\d+)", identifier)
        leading = re.fullmatch(r"auto-context-before-(\d+)", identifier)

        # Alleen de bekende oude standaardlabels en enkelvoudige oude
        # koppelingen worden gemigreerd. Een docent die de vraagkoppeling
        # handmatig heeft uitgebreid, behoudt die keuze.
        legacy_link = False
        if between:
            previous_number, following_number = map(int, between.groups())
            legacy_link = (
                current_numbers in ([previous_number], [following_number])
                and label in {
                    "Automatisch contextvoorstel — ruimte tussen vraagfragmenten",
                    "Automatisch contextvoorstel — inhoud na de voorafgaande vraag",
                }
            )
        elif leading:
            first_number = int(leading.group(1))
            legacy_link = (
                current_numbers == [first_number]
                and label in {
                    "Automatisch contextvoorstel — zichtbare inhoud vóór de eerste vraag",
                    "Automatisch contextvoorstel — inhoud vóór de eerste vraag",
                }
            )

        if not legacy_link:
            continue

        context_page = int(context.get("page_number", 0) or 0)
        if not context_page:
            # Oude pixelcoördinaten bevatten geen betrouwbare bronpagina.
            # Een globale volgende-vraagkoppeling kan daardoor precies de
            # fout veroorzaken die bij contexten op een paginaovergang moet
            # worden voorkomen. Laat deze koppeling daarom expliciet ter
            # controle aan de docent over.
            context["question_numbers"] = []
            context["label"] = (
                "Automatisch contextvoorstel — controleer de koppeling "
                "(bronpagina ontbreekt in oude gegevens)"
            )
            continue

        # De volgende automatische context op dezelfde pagina markeert het
        # einde van deze contextgroep. Vraagstarts op andere pagina's tellen
        # nooit mee, ook niet wanneer hun y-coördinaat later in de stitch staat.
        next_context_top = min(
            (
                float(candidate.get("top", float("inf")))
                for candidate in automatic_contexts[index + 1:]
                if int(candidate.get("page_number", 0) or 0) == context_page
            ),
            default=float("inf"),
        )
        context_bottom = float(context.get("bottom", context.get("top", 0)))
        group_numbers = sorted({
            int(number)
            for question in question_items
            if int(question.get("page_number", 0) or 0) == context_page
            and context_bottom <= float(question.get("top", 0)) < next_context_top
            for number in question.get("question_numbers", [])
        })

        if group_numbers:
            context["question_numbers"] = group_numbers
            context["label"] = (
                "Automatisch contextvoorstel — inhoud vóór de bijbehorende vragen op dezelfde pagina"
            )
        else:
            context["question_numbers"] = []
            context["label"] = (
                "Automatisch contextvoorstel — controleer de koppeling "
                "(geen vraagstart op dezelfde pagina gevonden)"
            )

    return repaired


@app.get("/api/exams/{exam_id}/stitched-opgaven")
def get_stitched_opgaven(exam_id: str):
    """Lever de lange examenafbeelding en de onveranderde automatische nulmeting."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    document = _document_for_type(exam, "opgaven")
    source = DATA / document["relative_path"]
    if STORE.sha256(source) != document["sha256"]:
        raise HTTPException(409, "Het bronbestand is gewijzigd sinds import.")
    output_dir = DATA / "exams" / exam_id / "derived" / "opgaven_stitched"
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "exam-long.png"
    try:
        metadata = _load_or_build_stitched_exam(source, target, document["sha256"])
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(422, f"De lange examenafbeelding kon niet worden opgebouwd: {exc}") from exc

    previous = exam["steps"].get("opgaven_fragments", {}).get("evidence", {})
    saved_selections = _repair_automatic_context_links(previous.get("stitched_selections", []))
    current_image_fingerprint = _stitched_image_fingerprint(target)
    selection_warning = None
    if saved_selections and not _stitched_selection_matches_image(previous, target):
        selection_warning = (
            "Je eerder opgeslagen fragmentgrenzen zijn behouden als herstelvoorstel. "
            "Door de vernieuwde uitsnedes kunnen sommige grenzen verticaal verschoven "
            "zijn. Controleer alle fragmenten op de afbeelding en klik op ‘Nu opslaan’ "
            "voordat je de controle goedkeurt."
        )

    white_rows = metadata.get("white_row_ranges") or _white_row_ranges(target)
    starts_evidence = exam["steps"].get("opgaven_starts", {}).get("evidence", {})
    accepted_starts = [
        item for item in starts_evidence.get("candidates", [])
        if item.get("accepted") and not item.get("removed")
    ]
    baseline_matches = (
        previous.get("automatic_stitched_image_sha256") == current_image_fingerprint
        and isinstance(previous.get("automatic_stitched_selections"), list)
        and bool(previous.get("automatic_stitched_selections"))
    )

    detector_baseline: list[dict[str, Any]] = []
    displayed_baseline: list[dict[str, Any]] = []
    baseline_source = "reconstructed_current_detector"
    proposed_for_screen: list[dict[str, Any]] = []

    if baseline_matches:
        detector_baseline = _clean_stitched_boundary_baseline(
            previous.get("detector_stitched_selections"),
            image_height=int(metadata["height"]), white_rows=white_rows,
            allow_context=True,
        )
        displayed_baseline = _clean_stitched_boundary_baseline(
            previous.get("automatic_stitched_selections"),
            image_height=int(metadata["height"]), white_rows=white_rows,
            allow_context=True,
        )
        baseline_source = str(previous.get("boundary_baseline_source") or "captured_displayed_proposal")
    elif saved_selections:
        # De huidige stitch is niet dezelfde afbeelding als de opgeslagen
        # automatische nulmeting. Gebruik geen nieuw berekende detectorgrens
        # als vervanging: de docent moet de bewaarde eindselecties beoordelen.
        baseline_source = "manual_only"
    else:
        detector_baseline = _build_visual_stitched_detector_proposals(
            source, target, metadata, "opgaven", accepted_starts, white_rows,
            include_context=True,
        )
        proposed_for_screen = [dict(item) for item in detector_baseline]
        profile_records = STORE.list_fragment_feedback()
        profiles = build_boundary_learning_profile(profile_records)
        question_profile = profiles.get("opgaven_stitched_pixels", {})
        context_profile = profiles.get("opgaven_stitched_context_pixels", {})
        displayed_baseline = apply_stitched_boundary_learning(
            proposed_for_screen, question_profile, white_rows, int(metadata["height"])
        )
        displayed_baseline = apply_stitched_context_learning(
            displayed_baseline,
            context_profile,
            white_rows,
            int(metadata["height"]),
            [item for item in displayed_baseline if item.get("type") == "vraag"],
            leading_top=int(round(min(
                (float(page["top"]) for page in metadata.get("pages", [])),
                default=0.0,
            ))),
        )
        displayed_baseline = _apply_manual_reference_to_new_proposals(
            source, target, metadata, "opgaven", displayed_baseline, white_rows
        )
        # Grensleren en contextleren verschuiven hun eigen fragmenttype
        # onafhankelijk. Herstel uitsluitend deelnemers aan een hierdoor
        # ontstane overlap naar de oorspronkelijke, overlapvrije detectie.
        # Opgeslagen docentselecties lopen nooit door deze helper.
        displayed_baseline = restore_question_context_overlaps(
            displayed_baseline, detector_baseline
        )
        baseline_source = "captured_displayed_proposal"

    for selection in [*saved_selections, *displayed_baseline]:
        if selection.get("type") == "context":
            selection["context_title"] = _context_title_for_selection(
                source, metadata.get("pages", []), selection
            )

    # Bepaal contextgroepgrenzen aan de hand van echte koppen in de
    # oorspronkelijke PDF. Een vervolgfragment zonder nieuwe kop erft de
    # vraagreeks van de eerste context, ook wanneer het op een volgende
    # pagina staat. Alleen de vraagkoppelingen veranderen; top/bottom blijven
    # exact de door de detector of docent vastgelegde pixelgrenzen.
    if saved_selections or displayed_baseline:
        with fitz.open(source) as source_pdf:
            if saved_selections:
                # Migreer alleen opgeslagen automatische koppelingen die nog
                # overeenkomen met de getoonde automatische nulmeting. Zo
                # blijven eventuele handmatige vraagkoppelingen leidend.
                raw_saved_by_id = {
                    str(item.get("id") or ""): item
                    for item in previous.get("stitched_selections", [])
                    if item.get("type") == "context"
                }
                automatic_by_id = {
                    str(item.get("id") or ""): item
                    for item in previous.get("automatic_stitched_selections", [])
                    if item.get("type") == "context"
                }
                automatic_ids = set()
                for item in saved_selections:
                    identifier = str(item.get("id") or "")
                    if item.get("type") != "context" or not (
                        re.fullmatch(r"auto-context-between-\d+-\d+", identifier)
                        or re.fullmatch(r"auto-context-before-\d+", identifier)
                    ):
                        continue
                    raw_saved = raw_saved_by_id.get(identifier, {})
                    if not str(raw_saved.get("label", "")).startswith(
                        "Automatisch contextvoorstel"
                    ):
                        continue
                    baseline_item = automatic_by_id.get(identifier)
                    if baseline_item is not None:
                        # Vergelijk met de nulmeting die de gebruiker destijds
                        # daadwerkelijk zag, niet met nieuwe detectorgrenzen.
                        if list(raw_saved.get("question_numbers", [])) == list(
                            baseline_item.get("question_numbers", [])
                        ):
                            automatic_ids.add(identifier)
                    elif item.get("label") == (
                        "Automatisch contextvoorstel — inhoud vóór de "
                        "bijbehorende vragen op dezelfde pagina"
                    ):
                        # Oude dossiers zonder nulmeting: _repair_automatic_context_links
                        # heeft dit label alleen gezet als het oude standaard-
                        # koppelpatroon exact herkend en gemigreerd is.
                        automatic_ids.add(identifier)

                if automatic_ids:
                    saved_new_context_group_ids = {
                        str(item.get("id") or "")
                        for item in saved_selections
                        if item.get("type") == "context"
                        and _stitched_context_selection_starts_new_group(
                            source_pdf, metadata.get("pages", []), item
                        )
                    }
                    saved_selections = assign_context_group_question_numbers(
                        saved_selections,
                        saved_new_context_group_ids,
                        target_context_ids=automatic_ids,
                    )

            if displayed_baseline:
                new_context_group_ids = {
                    str(item.get("id") or "")
                    for item in displayed_baseline
                    if item.get("type") == "context"
                    and _stitched_context_selection_starts_new_group(
                        source_pdf, metadata.get("pages", []), item
                    )
                }
                displayed_baseline = assign_context_group_question_numbers(
                    displayed_baseline, new_context_group_ids
                )

    if not saved_selections:
        proposed_for_screen = [dict(item) for item in displayed_baseline]

    metadata.update({
        "image_url": f"/api/stitched-opgaven-images/{exam_id}/exam-long.png",
        "document_sha256": document["sha256"],
        "stitched_image_sha256": current_image_fingerprint,
        "selection_warning": selection_warning,
        "selections": saved_selections,
        "proposed_selections": proposed_for_screen,
        "automatic_stitched_selections": displayed_baseline,
        "detector_stitched_selections": detector_baseline,
        "boundary_baseline_source": baseline_source,
        "boundary_baseline_image_sha256": current_image_fingerprint,
        "white_row_ranges": white_rows,
        "segmentation_mode": "saved" if saved_selections else "automatic_proposal",
    })
    return metadata


@app.get("/api/exams/{exam_id}/stitched-document/{document_type}")
def get_stitched_document(exam_id: str, document_type: str):
    """Lever de doorlopende afbeelding en de automatische grensnulmeting."""
    if document_type not in {"uitwerkbijlage", "correctievoorschrift", "aanvulling_correctievoorschrift"}:
        raise HTTPException(404, "Deze doorlopende fragmentreview is niet beschikbaar voor dit documenttype.")
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    document = _document_for_type(exam, document_type)
    source = DATA / document["relative_path"]
    if STORE.sha256(source) != document["sha256"]:
        raise HTTPException(409, "Het bronbestand is gewijzigd sinds import.")

    output_dir = DATA / "exams" / exam_id / "derived" / f"{document_type}_stitched"
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "exam-long.png"
    try:
        start_page, end_page, start_y = _stitched_page_selection(source, document_type)
        metadata = _load_or_build_stitched_exam(
            source, target, document["sha256"], start_page=start_page,
            end_page=end_page, start_y=start_y,
            clean_cv=document_type == "correctievoorschrift",
        )
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(422, f"De lange documentafbeelding kon niet worden opgebouwd: {exc}") from exc

    starts_step_key, fragments_step_key = _fragment_step_keys(document_type)
    previous = exam["steps"].get(fragments_step_key, {}).get("evidence", {})
    saved = previous.get("stitched_selections", [])
    current_image_fingerprint = _stitched_image_fingerprint(target)
    selection_warning = None
    if (document_type == "correctievoorschrift" and saved
            and not _stitched_selection_matches_image(previous, target)):
        legacy_path = target.with_suffix(".legacy-metadata.json")
        if legacy_path.is_file():
            try:
                legacy_metadata = json.loads(legacy_path.read_text(encoding="utf-8"))
                saved = _remap_cv_stitched_selections(saved, legacy_metadata, metadata)
                selection_warning = (
                    "De eerder opgeslagen CV-fragmentgrenzen zijn omgerekend naar de "
                    "opgeschoonde afbeelding. Controleer ze visueel."
                )
            except (OSError, UnicodeDecodeError, ValueError, TypeError, KeyError):
                pass
    if saved and not _stitched_selection_matches_image(previous, target) and not selection_warning:
        selection_warning = (
            "Je eerder opgeslagen fragmentgrenzen zijn behouden als herstelvoorstel. "
            "Door de vernieuwde uitsnedes kunnen sommige grenzen verticaal verschoven "
            "zijn. Controleer alle fragmenten op de afbeelding en klik op ‘Nu opslaan’ "
            "voordat je de controle goedkeurt."
        )

    starts = exam["steps"].get(starts_step_key, {}).get("evidence", {})
    accepted_starts = [
        item for item in starts.get("candidates", [])
        if item.get("accepted") and not item.get("removed")
    ]
    white_rows = metadata.get("white_row_ranges") or _white_row_ranges(target)
    baseline_matches = (
        previous.get("automatic_stitched_image_sha256") == current_image_fingerprint
        and isinstance(previous.get("automatic_stitched_selections"), list)
        and bool(previous.get("automatic_stitched_selections"))
    )
    detector_baseline: list[dict[str, Any]] = []
    displayed_baseline: list[dict[str, Any]] = []
    proposed_for_screen: list[dict[str, Any]] = []
    profile = build_boundary_learning_profile(STORE.list_fragment_feedback()).get(
        f"{document_type}_stitched_pixels", {}
    )
    baseline_source = "reconstructed_current_detector"

    if baseline_matches:
        detector_baseline = _clean_stitched_boundary_baseline(
            previous.get("detector_stitched_selections"),
            image_height=int(metadata["height"]), white_rows=white_rows,
            allow_context=False,
        )
        displayed_baseline = _clean_stitched_boundary_baseline(
            previous.get("automatic_stitched_selections"),
            image_height=int(metadata["height"]), white_rows=white_rows,
            allow_context=False,
        )
        baseline_source = str(previous.get("boundary_baseline_source") or "captured_displayed_proposal")
    elif saved:
        # Bij een gewijzigde stitch of een ontbrekende historische nulmeting
        # beschouwen we uitsluitend de laatste handmatige eindselecties.
        baseline_source = "manual_only"
    else:
        detector_baseline = _build_visual_stitched_detector_proposals(
            source, target, metadata, document_type, accepted_starts, white_rows,
            include_context=False,
        )
        proposed_for_screen = [dict(item) for item in detector_baseline]
        displayed_baseline = apply_stitched_boundary_learning(
            proposed_for_screen, profile, white_rows, int(metadata["height"])
        )
        displayed_baseline = _apply_manual_reference_to_new_proposals(
            source, target, metadata, document_type, displayed_baseline, white_rows
        )
        baseline_source = "captured_displayed_proposal"

    if not saved:
        proposed_for_screen = [dict(item) for item in displayed_baseline]

    metadata.update({
        "image_url": f"/api/stitched-document-images/{exam_id}/{document_type}/exam-long.png",
        "document_sha256": document["sha256"],
        "stitched_image_sha256": current_image_fingerprint,
        "selection_warning": selection_warning,
        "selections": saved,
        "proposed_selections": proposed_for_screen,
        "automatic_stitched_selections": displayed_baseline,
        "detector_stitched_selections": detector_baseline,
        "boundary_baseline_source": baseline_source,
        "boundary_baseline_image_sha256": current_image_fingerprint,
        "white_row_ranges": white_rows,
        "learning_boundary_profile": {
            "active": bool(profile.get("active")) if not baseline_matches else False,
            "examples": int(profile.get("examples", 0)) if not baseline_matches else 0,
            "independent_exams": int(profile.get("independent_exams", 0)) if not baseline_matches else 0,
            "visual_profile_families": sum(
                1 for edge in (profile.get("visual_profiles") or {}).values()
                for item in edge.values() if item.get("active")
            ) if not baseline_matches else 0,
        },
        "segmentation_mode": "saved" if saved else "automatic_proposal",
    })
    return metadata


@app.get("/api/stitched-document-images/{exam_id}/{document_type}/{filename}")
def stitched_document_image(exam_id: str, document_type: str, filename: str):
    """Serveer de afgeleide lange afbeelding voor de geselecteerde documentsoort."""
    # De CV-aanvulling gebruikt dezelfde lange, gerenderde afbeelding als
    # de uitwerkbijlage en het reguliere CV. Deze route-whitelist moet dus
    # ook het supplement toelaten; anders wordt de afbeelding wel opgebouwd
    # en in de reviewdata opgenomen, maar kan de browser haar niet ophalen.
    if document_type not in {"uitwerkbijlage", "correctievoorschrift", "aanvulling_correctievoorschrift"} or filename != "exam-long.png":
        raise HTTPException(404, "Afbeelding niet gevonden.")
    if not re.fullmatch(r"[a-f0-9]{12,32}", exam_id) or not STORE.get_exam(exam_id):
        raise HTTPException(404, "Examen niet gevonden.")
    path = DATA / "exams" / exam_id / "derived" / f"{document_type}_stitched" / filename
    if not path.is_file():
        raise HTTPException(404, "Afbeelding niet gevonden.")
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.post("/api/exams/{exam_id}/stitched-document/{document_type}/review")
def save_stitched_document_review(exam_id: str, document_type: str, payload: dict):
    """Bewaar vraagfragmenten van de doorlopende uitwerkbijlage of het CV."""
    if document_type not in {"uitwerkbijlage", "correctievoorschrift", "aanvulling_correctievoorschrift"}:
        raise HTTPException(404, "Deze fragmentreview is niet beschikbaar voor dit documenttype.")
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    starts_step_key, fragments_step_key = _fragment_step_keys(document_type)
    starts = exam["steps"].get(starts_step_key, {})
    if starts.get("status") != "complete":
        raise HTTPException(409, "Rond eerst de vraagstartcontrole van dit document af.")
    selections = payload.get("selections")
    if not isinstance(selections, list):
        raise HTTPException(422, "De fragmentselecties ontbreken.")

    document = _document_for_type(exam, document_type)
    source_path = DATA / document["relative_path"]
    if STORE.sha256(source_path) != document["sha256"]:
        raise HTTPException(409, "Het bronbestand is gewijzigd sinds import.")
    stitched_path = DATA / "exams" / exam_id / "derived" / f"{document_type}_stitched" / "exam-long.png"
    start_page, end_page, start_y = _stitched_page_selection(source_path, document_type)
    try:
        stitched_metadata = _load_or_build_stitched_exam(
            source_path, stitched_path, document["sha256"],
            start_page=start_page, end_page=end_page, start_y=start_y,
            clean_cv=document_type == "correctievoorschrift",
        )
    except (ValueError, RuntimeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    with Image.open(stitched_path) as image:
        stitched_height = image.height
    white_rows = stitched_metadata.get("white_row_ranges") or _white_row_ranges(stitched_path)
    current_image_fingerprint = _stitched_image_fingerprint(stitched_path)
    previous_evidence = exam["steps"].get(fragments_step_key, {}).get("evidence", {})

    automatic_baseline, detector_baseline, baseline_source = _boundary_baseline_from_request(
        payload, previous_evidence,
        image_hash=current_image_fingerprint,
        image_height=stitched_height,
        white_rows=white_rows,
        allow_context=False,
    )
    if not automatic_baseline and baseline_source not in {"reset", "manual_only"}:
        accepted_starts = [
            item for item in starts.get("evidence", {}).get("candidates", [])
            if item.get("accepted") and not item.get("removed")
        ]
        detector_baseline = _build_visual_stitched_detector_proposals(
            source_path, stitched_path, stitched_metadata, document_type,
            accepted_starts, white_rows, include_context=False,
        )
        proposed = [dict(item) for item in detector_baseline]
        profile = build_boundary_learning_profile(
            STORE.list_fragment_feedback()
        ).get(f"{document_type}_stitched_pixels", {})
        automatic_baseline = apply_stitched_boundary_learning(
            proposed, profile, white_rows, stitched_height
        )
        baseline_source = (
            "manual_only" if previous_evidence.get("stitched_selections")
            else "captured_displayed_proposal"
        )
    if not automatic_baseline and baseline_source != "reset":
        baseline_source = "manual_only"

    clean = []
    for index, item in enumerate(selections):
        if not isinstance(item, dict):
            raise HTTPException(422, "Een fragmentselectie heeft een ongeldig formaat.")
        top, bottom = item.get("top"), item.get("bottom")
        numbers = item.get("question_numbers")
        if (item.get("type") != "vraag"
                or not isinstance(top, (int, float)) or not isinstance(bottom, (int, float))
                or not float(top).is_integer() or not float(bottom).is_integer()
                or top < 0 or bottom <= top or bottom >= stitched_height):
            raise HTTPException(422, "Een vraagfragment moet een geldige selectie met gehele pixelgrenzen binnen de lange afbeelding zijn.")
        if not _is_white_boundary(top, white_rows) or not _is_white_boundary(bottom, white_rows):
            raise HTTPException(422, "Plaats beide fragmentgrenzen op een volledig witte horizontale regel over de volledige paginabreedte.")
        if (not isinstance(numbers, list) or not numbers
                or any(not isinstance(number, int) or not 1 <= number <= 60 for number in numbers)):
            raise HTTPException(422, "Koppel ieder vraagfragment aan minimaal één geldig vraagnummer.")
        clean.append({
            "id": str(item.get("id") or f"fragment-{index + 1}"),
            "type": "vraag", "top": int(top), "bottom": int(bottom),
            "question_numbers": sorted(set(numbers)),
            "label": str(item.get("label") or "")[:160],
        })

    if payload.get("reviewed"):
        expected = {
            item["question_number"] for item in starts["evidence"].get("candidates", [])
            if item.get("accepted") and not item.get("removed")
        }
        covered = {number for item in clean for number in item["question_numbers"]}
        missing = sorted(expected - covered)
        if missing:
            raise HTTPException(422, "Selecteer nog vraagfragmenten voor vraag: " +
                                ", ".join(map(str, missing)))

    evidence = {
        **previous_evidence,
        "stitched_selections": clean,
        "stitched_reviewed": bool(payload.get("reviewed")),
        # De weergegeven automatische selectie en de ruwe detectoruitkomst
        # blijven apart bewaard voor reproduceerbare effectmeting.
        "automatic_stitched_selections": automatic_baseline,
        "detector_stitched_selections": detector_baseline,
        "boundary_baseline_source": baseline_source,
        "automatic_stitched_image_sha256": current_image_fingerprint,
        "boundary_baseline_image_sha256": current_image_fingerprint,
        "boundary_overrides": [],
        "document_sha256": starts.get("evidence", {}).get("document_sha256"),
        "stitched_image_sha256": current_image_fingerprint,
    }
    if payload.get("reviewed") and baseline_source == "captured_displayed_proposal":
        visual_index = None
        try:
            visual_index = build_stitched_visual_index(
                source_path, stitched_path,
                stitched_metadata.get("pages", []), white_rows,
                render_scale=1.25,
            )
            feedback = build_stitched_boundary_feedback(
                automatic_baseline, clean,
                stitched_metadata.get("pages", []), white_rows,
                visual_index=visual_index,
            )
        except (OSError, ValueError, RuntimeError, fitz.FileDataError):
            feedback = build_stitched_boundary_feedback(
                automatic_baseline, clean,
                stitched_metadata.get("pages", []), white_rows,
            )
        finally:
            if visual_index is not None:
                close_visual_index(visual_index)
        if feedback:
            feedback["summary"]["baseline_source"] = baseline_source
            feedback_key = hashlib.sha256(json.dumps(
                {
                    "image": current_image_fingerprint,
                    "baseline_source": baseline_source,
                    "automatic": feedback["automatic"],
                    "accepted": feedback["accepted"],
                },
                sort_keys=True, ensure_ascii=False, separators=(",", ":"),
            ).encode("utf-8")).hexdigest()
            if previous_evidence.get("stitched_learning_feedback_key") != feedback_key:
                _record_learning_feedback_if_changed(
                    exam_id,
                    f"fragment_boundaries:{document_type}_stitched_pixels",
                    current_image_fingerprint,
                    feedback["automatic"],
                    feedback["accepted"],
                    feedback["summary"],
                )
                evidence["stitched_learning_feedback_key"] = feedback_key
    elif payload.get("reviewed") and baseline_source == "manual_only":
        feedback_key = _record_manual_only_stitched_feedback(
            exam_id, document_type, current_image_fingerprint,
            source_path, stitched_path, stitched_metadata, white_rows, clean,
        )
        evidence["stitched_learning_feedback_key"] = feedback_key
    saved_as_draft = STORE.save_step_draft_preserving_identical_complete(
        exam_id, fragments_step_key, evidence,
        identity_fields=("stitched_selections", "document_sha256", "stitched_image_sha256"),
    )
    return {"ok": True, "selection_count": len(clean),
            "reviewed": evidence["stitched_reviewed"],
            "complete": not saved_as_draft}


@app.get("/api/stitched-opgaven-images/{exam_id}/{filename}")
def stitched_opgaven_image(exam_id: str, filename: str):
    """Serveer uitsluitend de gegenereerde lange afbeelding van dit examen."""
    if filename != "exam-long.png" or not re.fullmatch(r"[a-f0-9]{12,32}", exam_id):
        raise HTTPException(404, "Afbeelding niet gevonden.")
    if not STORE.get_exam(exam_id):
        raise HTTPException(404, "Examen niet gevonden.")
    path = DATA / "exams" / exam_id / "derived" / "opgaven_stitched" / filename
    if not path.is_file():
        # Afgeleide afbeeldingen kunnen ontbreken na herstel van de databank,
        # een schone installatie of lokale opschoning. Bouw uitsluitend deze
        # cache opnieuw op vanuit het onveranderde bron-PDF; raak reviews niet aan.
        try:
            exam = STORE.get_exam(exam_id)
            if not exam:
                raise HTTPException(404, "Examen niet gevonden.")
            document = _document_for_type(exam, "opgaven")
            source = DATA / document["relative_path"]
            if not source.is_file() or STORE.sha256(source) != document["sha256"]:
                raise HTTPException(404, "Bronbestand voor de examenafbeelding ontbreekt of is gewijzigd.")
            path.parent.mkdir(parents=True, exist_ok=True)
            _load_or_build_stitched_exam(source, path, document["sha256"])
        except HTTPException:
            raise
        except (OSError, ValueError, RuntimeError, KeyError) as exc:
            raise HTTPException(422, f"De examenafbeelding kon niet opnieuw worden opgebouwd: {exc}") from exc
    if not path.is_file():
        raise HTTPException(404, "Afbeelding niet gevonden.")
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "no-store"})


@app.post("/api/exams/{exam_id}/stitched-opgaven/review")
def save_stitched_opgaven_review(exam_id: str, payload: dict):
    """Bewaar docentselecties als context- of vraagfragmenten op het stitchwerkvlak."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    starts = exam["steps"].get("opgaven_starts", {})
    if starts.get("status") != "complete":
        raise HTTPException(409, "Rond eerst de vraagstartcontrole af.")
    selections = payload.get("selections")
    if not isinstance(selections, list):
        raise HTTPException(422, "De fragmentselecties ontbreken.")
    # Valideer de grenzen tegen de werkelijk gegenereerde afbeelding; zo kan
    # een foutieve of verouderde browsercoördinaat nooit buiten de bron vallen.
    stitched_path = DATA / "exams" / exam_id / "derived" / "opgaven_stitched" / "exam-long.png"
    document = _document_for_type(exam, "opgaven")
    source_path = DATA / document["relative_path"]
    # Laad ook de stitchmetadata wanneer de PNG al bestaat. De metadata bevat
    # de omzetting van pixelgrenzen naar PDF-gebieden die nodig is om de
    # actuele contexttitel betrouwbaar uit de bron te kunnen uitlezen.
    stitched_metadata = _load_or_build_stitched_exam(
        source_path, stitched_path, document["sha256"]
    )
    with Image.open(stitched_path) as stitched_image:
        stitched_height = stitched_image.height
    # De server herhaalt de pixelcontrole. Zo kunnen verouderde browsers of
    # handmatig aangepaste API-verzoeken nooit een grens op tekstpixels opslaan.
    white_rows = stitched_metadata.get("white_row_ranges") or _white_row_ranges(stitched_path)
    current_image_fingerprint = _stitched_image_fingerprint(stitched_path)
    previous_evidence = exam["steps"].get("opgaven_fragments", {}).get("evidence", {})
    automatic_baseline, detector_baseline, baseline_source = _boundary_baseline_from_request(
        payload, previous_evidence,
        image_hash=current_image_fingerprint,
        image_height=stitched_height,
        white_rows=white_rows,
        allow_context=True,
    )
    if not automatic_baseline and baseline_source not in {"reset", "manual_only"}:
        accepted_starts = [
            item for item in starts.get("evidence", {}).get("candidates", [])
            if item.get("accepted") and not item.get("removed")
        ]
        detector_baseline = _build_visual_stitched_detector_proposals(
            source_path, stitched_path, stitched_metadata, "opgaven",
            accepted_starts, white_rows, include_context=True,
        )
        profile_records = STORE.list_fragment_feedback()
        question_profile = build_boundary_learning_profile(profile_records).get(
            "opgaven_stitched_pixels", {}
        )
        context_profile = build_boundary_learning_profile(profile_records).get(
            "opgaven_stitched_context_pixels", {}
        )
        automatic_baseline = apply_stitched_boundary_learning(
            [dict(item) for item in detector_baseline],
            question_profile, white_rows, stitched_height
        )
        automatic_baseline = apply_stitched_context_learning(
            automatic_baseline, context_profile, white_rows,
            stitched_height,
            [item for item in automatic_baseline if item.get("type") == "vraag"],
            leading_top=int(round(min(
                (float(page["top"]) for page in stitched_metadata.get("pages", [])),
                default=0.0,
            ))),
        )
        baseline_source = (
            "manual_only" if previous_evidence.get("stitched_selections")
            else "captured_displayed_proposal"
        )
    if not automatic_baseline and baseline_source != "reset":
        baseline_source = "manual_only"
    clean = []
    for index, item in enumerate(selections):
        if not isinstance(item, dict):
            raise HTTPException(422, "Een fragmentselectie heeft een ongeldig formaat.")
        kind = item.get("type")
        top, bottom = item.get("top"), item.get("bottom")
        numbers = item.get("question_numbers")
        if (kind not in {"context", "vraag"}
                or not isinstance(top, (int, float)) or not isinstance(bottom, (int, float))
                or not float(top).is_integer() or not float(bottom).is_integer()
                or top < 0 or bottom <= top or bottom >= stitched_height):
            raise HTTPException(422, "Een fragmenttype of fragmentgrens is ongeldig. Gebruik gehele pixelrijen binnen de lange afbeelding.")
        if not _is_white_boundary(top, white_rows) or not _is_white_boundary(bottom, white_rows):
            raise HTTPException(422, "Plaats beide fragmentgrenzen op een volledig witte horizontale regel van links tot rechts.")
        if (
            not isinstance(numbers, list)
            or any(not isinstance(n, int) or not 1 <= n <= 60 for n in numbers)
            or (kind == "vraag" and not numbers)
            or (kind == "context" and payload.get("reviewed") and not numbers)
        ):
            raise HTTPException(
                422,
                "Koppel ieder vraagfragment en iedere definitief goedgekeurde context aan minimaal één geldig vraagnummer.",
            )

        # Bewaar de PDF-pagina waarop het fragment thuishoort. De lange
        # afbeelding heeft globale y-coördinaten, maar de contextrelatie moet
        # altijd worden bepaald aan de hand van de oorspronkelijke pagina.
        page_metadata = stitched_metadata.get("pages", [])
        valid_page_numbers = {
            int(page.get("page_number", 0))
            for page in page_metadata
            if int(page.get("page_number", 0)) > 0
        }
        page_number = item.get("page_number")
        if not isinstance(page_number, int) or page_number not in valid_page_numbers:
            page_number = None

        if kind == "vraag" and page_number is None:
            # Bij een vraagfragment kunnen de goedgekeurde vraagstarts de
            # bronpagina vaststellen, ook wanneer de docent de uitsnede heeft
            # versleept of de oude selectie nog geen paginametadata bevat.
            candidate_pages = {
                int(candidate.get("page_index", -1)) + 1
                for candidate in starts.get("evidence", {}).get("candidates", [])
                if candidate.get("accepted")
                and not candidate.get("removed")
                and int(candidate.get("question_number", -1)) in numbers
                and int(candidate.get("page_index", -1)) >= 0
            }
            if len(candidate_pages) == 1:
                page_number = candidate_pages.pop()

        if kind == "context":
            # Contextgrenzen kunnen handmatig worden versleept. Negeer daarom
            # een eventueel meegestuurd oud page_number en leid de pagina
            # altijd opnieuw af uit de actuele boven- en ondergrens.
            page_number = _page_containing_fragment(top, bottom, page_metadata)
        elif page_number is None:
            # Voor andere fragmenttypen blijft de bestaande terugval gelden:
            # alleen een selectie die volledig binnen één pagina valt, kan
            # zonder expliciete paginametadata automatisch worden geplaatst.
            page_number = _page_containing_fragment(top, bottom, page_metadata)

        page_info = next(
            (
                page for page in page_metadata
                if int(page.get("page_number", 0)) == page_number
            ),
            None,
        )
        if kind == "context" and page_info is not None:
            if (
                float(top) < float(page_info.get("top", 0))
                or float(bottom) > float(page_info.get("bottom", 0))
            ):
                # Geen enkel contextfragment mag als paginagebonden worden
                # opgeslagen wanneer het de fysieke paginagrens overschrijdt.
                page_number = None
                page_info = None

        # De fysieke pagina is voldoende om de contextgrenzen technisch
        # te plaatsen. Een vraagstart op diezelfde pagina is niet vereist:
        # een pagina kan uitsluitend context bevatten die bij een vraag op
        # een andere pagina hoort. Het technische anker is daarom optioneel.
        # De inhoudelijke relatie blijft uitsluitend in question_numbers staan.
        page_anchor_question_number = None
        if kind == "context":
            if page_number is None or page_info is None:
                raise HTTPException(
                    422,
                    "Dit contextfragment moet volledig op één PDF-pagina staan "
                    "om de fragmentgrenzen technisch te kunnen verankeren.",
                )
            page_anchor_question_number = _context_page_anchor_question_number(
                starts.get("evidence", {}).get("candidates", []), page_number
            )

        clean_item = {
            "id": str(item.get("id") or f"fragment-{index+1}"),
            "type": kind,
            "top": round(float(top), 2),
            "bottom": round(float(bottom), 2),
            "question_numbers": sorted(set(numbers)),
            "page_number": page_number,
            "page_anchor_question_number": page_anchor_question_number,
            "label": str(item.get("label") or "")[:160],
        }
        if kind == "context":
            clean_item.update(preserve_context_group_metadata(item))
        if kind == "vraag" and page_info is not None:
            clean_item["page_top"] = round(float(page_info["top"]), 2)
            clean_item["page_bottom"] = round(float(page_info["bottom"]), 2)
        clean.append(clean_item)
    if payload.get("reviewed"):
        expected_numbers = {item["question_number"] for item in starts["evidence"].get("candidates", [])
                            if item.get("accepted") and not item.get("removed")}
        covered_numbers = {number for item in clean if item["type"] == "vraag"
                           for number in item["question_numbers"]}
        missing_numbers = sorted(expected_numbers - covered_numbers)
        if missing_numbers:
            raise HTTPException(422, "Selecteer nog vraagfragmenten voor: " + ", ".join(map(str, missing_numbers)))
    evidence = {
        **previous_evidence,
        "stitched_selections": clean,
        "stitched_reviewed": bool(payload.get("reviewed")),
        "automatic_stitched_selections": automatic_baseline,
        "detector_stitched_selections": detector_baseline,
        "boundary_baseline_source": baseline_source,
        "automatic_stitched_image_sha256": current_image_fingerprint,
        "boundary_baseline_image_sha256": current_image_fingerprint,
        "document_sha256": starts.get("evidence", {}).get("document_sha256"),
        "stitched_image_sha256": current_image_fingerprint,
    }

    # Vergelijk de laatste zichtbare automatische plaatsing met de nu
    # goedgekeurde grenzen. De ruwe detectorbaseline blijft apart voor diagnose.
    if payload.get("reviewed") and baseline_source == "captured_displayed_proposal":
        visual_index = None
        try:
            visual_index = build_stitched_visual_index(
                source_path, stitched_path,
                stitched_metadata.get("pages", []), white_rows,
                render_scale=1.25,
            )
            question_feedback = build_stitched_boundary_feedback(
                automatic_baseline, clean,
                stitched_metadata.get("pages", []), white_rows,
                visual_index=visual_index,
            )
            context_by_group = {
                tuple(sorted(int(number) for number in item.get("question_numbers", []))): item
                for item in automatic_baseline if item.get("type") == "context"
            }
            automatic_context_examples = []
            accepted_context_examples = []
            for accepted_item in clean:
                if accepted_item.get("type") != "context":
                    continue
                group = tuple(sorted(int(number) for number in accepted_item.get("question_numbers", [])))
                proposal = context_by_group.get(group)
                if proposal is None:
                    continue
                auto_top = int(proposal["top"])
                auto_bottom = int(proposal["bottom"])
                accepted_top = int(accepted_item["top"])
                accepted_bottom = int(accepted_item["bottom"])
                automatic_context_examples.append({
                    "question_numbers": list(group),
                    "top": auto_top,
                    "bottom": auto_bottom,
                    "start_layout_features": boundary_visual_features(visual_index, auto_top, "top"),
                    "end_layout_features": boundary_visual_features(visual_index, auto_bottom, "bottom"),
                })
                accepted_context_examples.append({
                    "question_numbers": list(group),
                    "start_offset": round(accepted_top - auto_top, 2),
                    "end_offset": round(accepted_bottom - auto_bottom, 2),
                    "start_layout_features": boundary_visual_features(visual_index, auto_top, "top"),
                    "end_layout_features": boundary_visual_features(visual_index, auto_bottom, "bottom"),
                    "accepted_start_layout_features": boundary_visual_features(visual_index, accepted_top, "top"),
                    "accepted_end_layout_features": boundary_visual_features(visual_index, accepted_bottom, "bottom"),
                })
        except (OSError, ValueError, RuntimeError, fitz.FileDataError):
            question_feedback = build_stitched_boundary_feedback(
                automatic_baseline, clean,
                stitched_metadata.get("pages", []), white_rows,
            )
            automatic_context_examples = []
            accepted_context_examples = []
        finally:
            if visual_index is not None:
                close_visual_index(visual_index)

        feedback_key = hashlib.sha256(json.dumps(
            {
                "image": current_image_fingerprint,
                "baseline_source": baseline_source,
                "automatic": automatic_baseline,
                "selections": clean,
            },
            sort_keys=True, ensure_ascii=False, separators=(",", ":"),
        ).encode("utf-8")).hexdigest()
        if previous_evidence.get("stitched_learning_feedback_key") != feedback_key:
            if question_feedback:
                question_feedback["summary"]["baseline_source"] = baseline_source
                _record_learning_feedback_if_changed(
                    exam_id,
                    "fragment_boundaries:opgaven_stitched_pixels",
                    current_image_fingerprint,
                    question_feedback["automatic"],
                    question_feedback["accepted"],
                    question_feedback["summary"],
                )
            if accepted_context_examples:
                _record_learning_feedback_if_changed(
                    exam_id,
                    "fragment_boundaries:opgaven_stitched_context_pixels",
                    current_image_fingerprint,
                    {"examples": automatic_context_examples},
                    {"examples": accepted_context_examples},
                    {
                        "reviewed_by_user": True,
                        "reviewed_boundary_count": len(accepted_context_examples),
                        "coordinate_system": "stitched_image_pixels",
                        "fragment_type": "context",
                        "baseline_source": baseline_source,
                    },
                )
            evidence["stitched_learning_feedback_key"] = feedback_key
    elif payload.get("reviewed") and baseline_source == "manual_only":
        feedback_key = _record_manual_only_stitched_feedback(
            exam_id, "opgaven", current_image_fingerprint,
            source_path, stitched_path, stitched_metadata, white_rows, clean,
        )
        evidence["stitched_learning_feedback_key"] = feedback_key

    # Ook voor de fragmentreview kan een autosave vanaf pagehide of
    # visibilitychange pas na de afrondactie aankomen. Een identieke
    # momentopname mag de complete stap niet terugzetten naar pending; een
    # daadwerkelijk gewijzigde selectie moet de goedkeuring juist intrekken.
    saved_as_draft = STORE.save_step_draft_preserving_identical_complete(
        exam_id,
        "opgaven_fragments",
        evidence,
        identity_fields=("stitched_selections", "document_sha256", "stitched_image_sha256"),
    )
    # Geef de titels terug bij iedere opslag. Wanneer de docent een
    # fragmentgrens verplaatst, wordt de titel dus opnieuw bepaald op basis
    # van de tekst die nu werkelijk binnen de uitsnede valt.
    context_titles = {
        item["id"]: _context_title_for_selection(
            source_path, stitched_metadata.get("pages", []), item
        )
        for item in clean if item["type"] == "context"
    }
    return {"ok": True, "selection_count": len(clean),
            "reviewed": evidence["stitched_reviewed"],
            "complete": not saved_as_draft,
            "context_titles": context_titles}


@app.get("/api/exams/{exam_id}/document-question-fragments/{document_type}")
def get_document_question_fragments(exam_id: str, document_type: str):
    """Vraagfragmenten genereren voor opgaven, uitwerkbijlage of CV."""
    return _load_document_fragments(exam_id, document_type)


@app.post("/api/exams/{exam_id}/document-question-fragments/{document_type}/review")
def save_document_question_fragment_review(exam_id: str, document_type: str, payload: dict):
    """Visuele controle van fragmenten voor de gekozen documentsoort opslaan."""
    return _save_document_fragment_review(exam_id, document_type, payload)


@app.get("/api/question-fragment-images/{exam_id}/{document_type}/{filename}")
def question_fragment_image(exam_id: str, document_type: str, filename: str):
    """Serveer alleen PNG-bestanden uit de juiste afgeleide fragmentwerkmap."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+\.png", filename):
        raise HTTPException(400, "Ongeldige bestandsnaam.")
    if document_type not in {"opgaven", "uitwerkbijlage", "correctievoorschrift", "aanvulling_correctievoorschrift"}:
        raise HTTPException(404, "Documenttype niet gevonden.")
    if not re.fullmatch(r"[a-f0-9]{12,32}", exam_id) or not STORE.get_exam(exam_id):
        raise HTTPException(404, "Examen niet gevonden.")
    path = DATA / "exams" / exam_id / "derived" / f"{document_type}_fragments" / filename
    if not path.is_file():
        # Afgeleide PNG's kunnen ontbreken na herstel/synchronisatie of een
        # onderbroken lokale sessie, terwijl de goedgekeurde bronselecties nog
        # wel bestaan. Herbouw daarom één keer vanuit de opgeslagen gegevens.
        # De lock voorkomt dat tientallen gelijktijdige <img>-requests dezelfde
        # volledige fragmentset parallel opnieuw gaan genereren.
        with _fragment_image_rebuild_lock:
            if not path.is_file():
                logging.getLogger(__name__).warning(
                    "Ontbrekende vraagfragmentafbeelding; herstel gestart: %s", path
                )
                _load_document_fragments(exam_id, document_type)
        if not path.is_file():
            raise HTTPException(
                404,
                "Fragmentafbeelding ontbreekt ook na herstel. Heropen de fragmentstap; "
                "de opgeslagen grenzen en bron-PDF zijn niet gewijzigd."
            )
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "no-store"})


def _merge_saved_question_analysis(question: dict[str, Any], saved: dict[str, Any]) -> None:
    """Behoud docentcorrecties zonder nieuwe automatische herkenning te blokkeren.

    Een eerdere versie bewaarde ook onvoltooide automatische voorstellen als
    concept. Als die oude voorstellen bij het heropenen blind werden teruggezet,
    kon een later verbeterde OCR-herkenning nooit zichtbaar worden. Definitief
    beoordeelde vragen blijven volledig leidend; bij open concepten vullen we
    ontbrekende gegevens aan met de actuele herkenning en behouden we bestaande
    handmatige antwoordteksten per letter.
    """
    if saved.get("reviewed"):
        saved_type = saved.get("question_type")
        detected_type = question.get("question_type")
        if saved_type != "onbekend" or detected_type == "onbekend":
            # Een expliciet vastgesteld vraagtype is een docentbeslissing en
            # blijft leidend. 'Onbekend' is echter geen vraagtypekeuze: het is
            # een voorlopig detectieresultaat. Als de actuele analyse inmiddels
            # wel een type herkent, mag een oude goedgekeurde onbekend-markering
            # die herkenning niet blijven blokkeren.
            question.update({
                key: saved[key]
                for key in (
                    "question_type", "closed_answer_form", "closed_answer_options",
                    "closed_answer_number_range", "closed_answer_options_reviewed",
                    "max_points", "options",
                    "options_reviewed", "reviewed"
                )
                if key in saved
            })
            if question.get("question_type") == "gesloten":
                values = question.get("closed_answer_options")
                if not isinstance(values, list):
                    values = [
                        option.get("text", "").strip()
                        for option in saved.get("options", [])
                        if isinstance(option, dict) and isinstance(option.get("text"), str)
                        and option.get("text", "").strip()
                    ]
                question["closed_answer_options"] = [str(value or "").strip() for value in values]
                question["closed_answer_number_range"] = (
                    str(saved.get("closed_answer_number_range") or "").strip()
                    or str(question.get("closed_answer_number_range") or "").strip()
                    or "1-1"
                )
                question["closed_answer_number_range_detected"] = bool(
                    saved.get(
                        "closed_answer_number_range_detected",
                        question.get("closed_answer_number_range_detected", False),
                    )
                )
                question["closed_answer_options_reviewed"] = bool(
                    saved.get("closed_answer_options_reviewed", saved.get("options_reviewed", False))
                )
                question["options_reviewed"] = False
                question["options"] = []
                if not question.get("closed_answer_form"):
                    question["closed_answer_form"] = " / ".join(
                        value for value in question["closed_answer_options"] if value
                    ) or None
            return

        # De opgeslagen review noemde het vraagtype expliciet 'onbekend',
        # terwijl de huidige analyse nu een herkenbaar type oplevert. Gebruik
        # de actuele type-/optiedetectie en behoud alleen niet-typegebonden
        # docentgegevens, zoals een eerder handmatig ingevuld maximum.
        saved = {
            key: value for key, value in saved.items()
            if key not in {
                "question_type", "closed_answer_form", "closed_answer_options",
                "closed_answer_number_range", "closed_answer_options_reviewed",
                "options", "options_reviewed",
                "reviewed",
            }
        }

    saved_type = saved.get("question_type")
    detected_type = question.get("question_type")
    if saved_type:
        # Een oud concept met type 'onbekend' is geen typekeuze en mag
        # geen actuele herkenning blokkeren, ook niet wanneer de detector nu
        # 'open' oplevert. Een expliciet gekozen meerkeuze-/gesloten type blijft
        # wel leidend; een oud open voorstel blijft alleen staan als de actuele
        # detectie niet duidelijk meerkeuze of gesloten is.
        if saved_type in {"meerkeuze", "gesloten"} or (
            saved_type != "onbekend" and detected_type not in {"meerkeuze", "gesloten"}
        ):
            question["question_type"] = saved_type

    # Een handmatig ingevulde score blijft behouden. Een leeg oud veld wordt
    # aangevuld met de actuele PDF-/OCR-herkenning.
    if saved.get("max_points") is not None:
        question["max_points"] = saved["max_points"]
    if saved_type == "gesloten" and isinstance(saved.get("closed_answer_form"), str):
        question["closed_answer_form"] = saved["closed_answer_form"]

    # Meerkeuze-opties blijven lettergebonden. Gesloten antwoordwaarden zijn
    # gewone tekst en worden apart opgeslagen, zonder interne A/B-aanduidingen.
    if saved_type == "gesloten":
        question["closed_answer_number_range"] = (
            str(saved.get("closed_answer_number_range") or "").strip()
            or str(question.get("closed_answer_number_range") or "").strip()
            or "1-1"
        )
        question["closed_answer_number_range_detected"] = bool(
            saved.get(
                "closed_answer_number_range_detected",
                question.get("closed_answer_number_range_detected", False),
            )
        )
        closed_values_reviewed = saved.get(
            "closed_answer_options_reviewed", saved.get("options_reviewed", False)
        )
        if closed_values_reviewed:
            values = saved.get("closed_answer_options")
            if not isinstance(values, list):
                values = [
                    option.get("text", "").strip()
                    for option in saved.get("options", [])
                    if isinstance(option, dict) and isinstance(option.get("text"), str)
                    and option.get("text", "").strip()
                ]
            question["closed_answer_options"] = [str(value or "").strip() for value in values]
            question["closed_answer_options_reviewed"] = True
        else:
            # Bij een oud concept of een typecorrectie kan de actuele analyse
            # de vraag anders hebben getypeerd. Haal de categorieën daarom eerst
            # uit de huidige detectie en gebruik opgeslagen tekst als terugval.
            current_values = question.get("closed_answer_options")
            if not isinstance(current_values, list) or not current_values:
                current_values = [
                    option.get("text", "").strip()
                    for option in question.get("options", [])
                    if isinstance(option, dict) and isinstance(option.get("text"), str)
                    and option.get("text", "").strip()
                ]
            saved_values = saved.get("closed_answer_options")
            if not isinstance(saved_values, list) or not saved_values:
                saved_values = [
                    option.get("text", "").strip()
                    for option in saved.get("options", [])
                    if isinstance(option, dict) and isinstance(option.get("text"), str)
                    and option.get("text", "").strip()
                ]
            question["closed_answer_options"] = current_values or saved_values or []
            if not question["closed_answer_options"] and saved.get("closed_answer_form"):
                question["closed_answer_options"] = [
                    value.strip()
                    for value in re.split(r"\s*/\s*|\s+of\s+",
                                          str(saved["closed_answer_form"]), flags=re.IGNORECASE)
                    if value.strip()
                ]
            question["closed_answer_options_reviewed"] = False
        question["options_reviewed"] = False
        question["options"] = []
        if not question.get("closed_answer_form"):
            question["closed_answer_form"] = " / ".join(
                value for value in question.get("closed_answer_options", []) if value
            ) or None
    else:
        if saved.get("options_reviewed"):
            # Zodra de docent de meerkeuzelijst zelf heeft aangepast, is die
            # lijst expliciet leidend; een verwijderde optie mag niet terugkeren.
            question["options"] = saved.get("options", [])
            question["options_reviewed"] = True
        else:
            # Zolang de docent de meerkeuzelijst niet heeft aangepast, vullen
            # we actuele herkenning aan met beelduitsneden uit de vorige review.
            current_options = {
                item.get("letter"): item
                for item in question.get("options", [])
                if item.get("letter")
            }
            saved_options = {
                item.get("letter"): item
                for item in saved.get("options", [])
                if item.get("letter") and (
                    saved_type == "meerkeuze"
                    or item.get("text", "").strip()
                    or item.get("image_data")
                )
            }
            if saved_options or current_options:
                question["options"] = [
                    saved_options.get(letter) or current_options[letter]
                    for letter in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
                    if letter in saved_options or letter in current_options
                ]
            question["options_reviewed"] = False

    # Een concept blijft een concept totdat de docent de vraag expliciet
    # heeft gecontroleerd; alleen de voorstellen worden hier bijgewerkt.
    question["reviewed"] = False


@app.get("/api/exams/{exam_id}/question-analysis")
def get_question_analysis(exam_id: str):
    """Maak type-, punten- en antwoordoptievoorstellen per vraag."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    fragments = get_question_fragments(exam_id)

    # Koppel ieder vraagfragment aan het werkelijk gegenereerde PNG-bestand.
    # Stap 4 kan daardoor, wanneer de selecteerbare PDF-tekstlaag tekortschiet,
    # de zichtbare vraag inclusief antwoordopties lokaal met OCR uitlezen.
    # De bestandspaden blijven intern: analyse_questions neemt ze niet op in
    # de API-respons en de browser ontvangt alleen de herkende voorstellen.
    fragment_image_dir = DATA / "exams" / exam_id / "derived" / "opgaven_fragments"
    for question in fragments.get("questions", []):
        question["image_paths"] = [
            str(fragment_image_dir / segment["filename"])
            for segment in question.get("segments", [])
            if segment.get("filename") and (fragment_image_dir / segment["filename"]).is_file()
        ]

    result = analyse_questions(fragments)
    result["document"] = fragments["document"]
    previous = exam["steps"].get("opgaven_analyse", {}).get("evidence", {})
    saved_questions = {item["question_number"]: item for item in previous.get("questions", [])}
    saved_automatic = {
        item["question_number"]: item
        for item in previous.get("automatic_questions", [])
        if isinstance(item, dict) and isinstance(item.get("question_number"), int)
    }
    for question in result["questions"]:
        number = question["question_number"]
        # Leg de automatische herkenning vast zoals die bij het openen van de
        # review aan de docent werd getoond. Bewaar een eerdere baseline als
        # de review al als concept is opgeslagen; zo verandert de vergelijking
        # niet ongemerkt wanneer de detector later wordt aangepast.
        # Verplaats gesloten categorieën vóór de baseline-opslag naar een
        # eigen tekstlijst. Alleen echte meerkeuzeopties blijven onder options.
        if question.get("question_type") == "gesloten":
            question["closed_answer_options"] = [
                str(option.get("text") or "").strip()
                for option in question.get("options", [])
                if isinstance(option, dict) and str(option.get("text") or "").strip()
            ]
            question["options"] = []
        current_automatic = {
            "question_number": number,
            "question_type": question.get("question_type"),
            "closed_answer_form": question.get("closed_answer_form"),
            "closed_answer_options": question.get("closed_answer_options", []),
            "closed_answer_number_range": question.get("closed_answer_number_range"),
            "closed_answer_number_range_detected": question.get("closed_answer_number_range_detected", False),
            "max_points": question.get("max_points"),
            "options": [
                {
                    "letter": option.get("letter"),
                    "text": option.get("text", ""),
                    "option_type": option.get("option_type"),
                }
                for option in question.get("options", [])
                if isinstance(option, dict)
            ],
        }
        question["automatic_analysis"] = saved_automatic.get(number, current_automatic)
        saved = saved_questions.get(number)
        if saved:
            _merge_saved_question_analysis(question, saved)

        # Een docent kan het vraagtype eerder handmatig op 'gesloten' hebben
        # gezet. Herstel dan ook de concrete antwoordvorm bij het heropenen,
        # zelfs wanneer die in een oudere review nog niet werd opgeslagen.
        if question.get("question_type") == "gesloten":
            if not question.get("closed_answer_form"):
                closed_form = detect_closed_answer_form(question.get("extracted_text", ""))
                if not closed_form and question.get("image_paths"):
                    ocr_text = _ocr_image_text(question["image_paths"])
                    if ocr_text:
                        closed_form = detect_closed_answer_form(ocr_text)
                question["closed_answer_form"] = closed_form
            if not question.get("closed_answer_number_range"):
                question["closed_answer_number_range"] = "1-1"
                question["closed_answer_number_range_detected"] = False
                question["closed_answer_number_range_source"] = "standaard 1-1"
    return result



@app.post("/api/exams/{exam_id}/question-analysis/closed-options")
def redetect_closed_question_options(exam_id: str, payload: dict):
    """Herken gesloten antwoordalternatieven opnieuw na een typewijziging.

    Deze route wordt alleen aangeroepen wanneer de docent het vraagtype
    expliciet op 'gesloten' zet. De server gebruikt de goedgekeurde
    vraagfragmenten en vult zo nodig de tekstlaag aan met lokale OCR.
    """
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    number = payload.get("question_number")
    if not isinstance(number, int):
        raise HTTPException(422, "Een geldig vraagnummer is vereist.")
    fragments = get_question_fragments(exam_id)
    question = next((item for item in fragments.get("questions", [])
                     if item.get("question_number") == number), None)
    if question is None:
        raise HTTPException(404, "Vraagfragment niet gevonden.")
    text = question.get("extracted_text", "")
    options = detect_closed_answer_options(text)
    closed_form = detect_closed_answer_form(text)
    closed_number_range = detect_closed_answer_number_range(text)
    ocr_used = False
    if not options or not closed_form or not closed_number_range:
        image_dir = DATA / "exams" / exam_id / "derived" / "opgaven_fragments"
        image_paths = [
            str(image_dir / segment["filename"])
            for segment in question.get("segments", [])
            if segment.get("filename") and (image_dir / segment["filename"]).is_file()
        ]
        if image_paths:
            ocr_text = _ocr_image_text(image_paths)
            if ocr_text:
                if not options:
                    options = detect_closed_answer_options(ocr_text)
                if not closed_form:
                    closed_form = detect_closed_answer_form(ocr_text)
                if not closed_number_range:
                    closed_number_range = detect_closed_answer_number_range(ocr_text)
                ocr_used = True
    closed_values = [
        str(option.get("text") or "").strip()
        for option in options
        if isinstance(option, dict) and str(option.get("text") or "").strip()
    ]
    if not closed_values and closed_form:
        closed_values = [
            value.strip() for value in re.split(r"\s*/\s*|\s+of\s+", closed_form, flags=re.IGNORECASE)
            if value.strip()
        ]
    return {
        "question_number": number,
        "closed_answer_options": closed_values,
        "detected": len(closed_values) >= 2,
        "closed_answer_form": closed_form,
        "form_detected": bool(closed_form),
        "closed_answer_number_range": closed_number_range or "1-1",
        "closed_answer_number_range_detected": bool(closed_number_range),
        "closed_answer_number_range_source": (
            "lokale OCR" if ocr_used and closed_number_range
            else "PDF-tekst" if closed_number_range
            else "standaard 1-1"
        ),
        "source": "lokale OCR" if ocr_used else "PDF-tekst",
        "message": ("Antwoordalternatieven voorgesteld; controleer ze aan de hand van de vraagafbeelding."
                    if options else
                    "Geen afzonderlijke alternatieven gevonden; controleer de antwoordvorm en voeg zo nodig opties handmatig toe.")
    }


@app.post("/api/exams/{exam_id}/question-analysis/review")
def save_question_analysis_review(exam_id: str, payload: dict):
    """Bewaar type-/puntenvoorstellen en docentcorrecties als concept."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    fragments = get_question_fragments(exam_id)
    expected = {item["question_number"] for item in fragments["questions"]}
    try:
        review = validate_question_analysis(payload, expected)
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    review["document_sha256"] = fragments["document"]["sha256"]

    # De automatische baseline wordt apart bewaard van de docentuitkomst.
    # Alleen als voor alle vragen een baseline uit de getoonde review aanwezig
    # is, ontstaat een vergelijkbaar leerrecord. Onvolledige oude clients blijven
    # gewoon bruikbaar, maar leveren geen onbetrouwbare trainingslabels.
    feedback = build_question_analysis_feedback(payload, review)
    if feedback:
        review["automatic_questions"] = [
            {"question_number": int(number), **values}
            for number, values in feedback["automatic"]["questions"].items()
        ]

    # Bewaar conceptwijzigingen, maar laat een identieke late autosave een
    # reeds afgeronde stap niet onbedoeld terugzetten naar 'pending'. De
    # automatische baseline is geen docentbeslissing en maakt een verder
    # identieke review dus niet opnieuw onvolledig.
    STORE.save_step_draft_preserving_identical_complete(
        exam_id,
        "opgaven_analyse",
        review,
        identity_fields=(
            "questions", "document_sha256", "reviewed_count", "reviewed_all_questions"
        ),
    )
    if feedback and review["reviewed_all_questions"]:
        _record_learning_feedback_if_changed(
            exam_id,
            "question_analysis:opgaven",
            fragments["document"]["sha256"],
            feedback["automatic"],
            feedback["accepted"],
            feedback["summary"],
        )
    return {"ok": True, **review, "complete": review["reviewed_all_questions"]}



@app.get("/api/exams/{exam_id}/cv-supplement")
def get_cv_supplement(exam_id: str):
    """Toon een eventuele aanvulling afzonderlijk van het oorspronkelijke CV."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    documents = [doc for doc in exam["documents"]
                 if (exam["metadata"].get("document_types", {}).get(doc["filename"]) == "aanvulling_correctievoorschrift"
                     or doc.get("metadata", {}).get("document_type") == "aanvulling_correctievoorschrift")]
    if not documents:
        return {"not_required": True, "items": [], "page_count": 0}
    if len(documents) != 1:
        raise HTTPException(422, "Er moet precies één aanvulling op het correctievoorschrift zijn toegewezen.")
    document = documents[0]
    path = DATA / document["relative_path"]
    if STORE.sha256(path) != document["sha256"]:
        raise HTTPException(409, "De PDF-aanvulling is gewijzigd sinds import.")
    result = analyse_supplement(str(path))
    result["document"] = {"id": document["id"], "filename": document["filename"],
                           "sha256": document["sha256"]}
    previous = exam["steps"].get("cv_aanvulling", {}).get("evidence", {})
    saved = {item["page_number"]: item for item in previous.get("items", [])}
    for item in result["items"]:
        if item["page_number"] in saved:
            item.update({k: saved[item["page_number"]][k] for k in ("action", "question_numbers", "reviewed") if k in saved[item["page_number"]]})
    # De pagina-analyse blijft beschikbaar als broninformatie, maar de
    # inhoudelijke beoordeling gebruikt uitsluitend de goedgekeurde uitsneden.
    if exam["steps"].get("supplement_starts", {}).get("status") == "complete":
        raw_fragments = _load_document_fragments(exam_id, "aanvulling_correctievoorschrift")["questions"]
        # Eén visuele uitsnede kan bij meerdere vraagnummers horen. Toon die
        # uitsnede één keer in stap 9 en bewaar alle gekoppelde nummers samen.
        grouped = {}
        for fragment in raw_fragments:
            key = fragment.get("selection_id")
            if key not in grouped:
                grouped[key] = {**fragment, "question_numbers": [], "segments": list(fragment.get("segments", []))}
            grouped[key]["question_numbers"].append(fragment["question_number"])
        result["fragments"] = list(grouped.values())
        decisions = previous.get("fragments", [])
        by_id = {item.get("selection_id"): item for item in decisions}
        for fragment in result["fragments"]:
            fragment["question_numbers"] = sorted(set(fragment["question_numbers"]))
            # Herken de correctieregel uitsluitend binnen het goedgekeurde
            # vraagfragment. Een regel op dezelfde pagina voor een andere
            # vraag mag nooit aan deze vraag worden gekoppeld.
            candidates = detect_unconditional_score_overrides(
                fragment.get("extracted_text", "")
            )
            valid_numbers = set(fragment["question_numbers"])
            fragment["suggested_score_overrides"] = [
                item for item in candidates if item["question_number"] in valid_numbers
            ]
            fragment["score_override_eligible"] = score_override_covers_fragment(
                fragment["question_numbers"], fragment["suggested_score_overrides"]
            )
            decision = by_id.get(fragment.get("selection_id"), {})
            fragment.update({
                key: decision[key]
                for key in ("action", "reviewed", "score_overrides")
                if key in decision
            })
    else:
        result["fragments"] = []
    return result


@app.post("/api/exams/{exam_id}/cv-supplement/review")
def save_cv_supplement_review(exam_id: str, payload: dict):
    """Bewaar keuzes per supplementpagina; voeg niets stilzwijgend samen."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    result = get_cv_supplement(exam_id)
    if result.get("not_required"):
        raise HTTPException(409, "Dit examen heeft geen aanvulling op het correctievoorschrift.")
    # Elke beslissing hoort bij een werkelijk gegenereerd, visueel gecontroleerd
    # vraagfragment. Pagina's als geheel worden niet langer in stap 10 ingevoerd.
    expected_fragments = result.get("fragments", [])
    submitted = payload.get("fragments")
    if not isinstance(submitted, list):
        raise HTTPException(422, "De beoordeelde CV-aanvullingsfragmenten ontbreken.")
    expected_by_id = {item.get("selection_id"): item for item in expected_fragments}
    # Een supplementfragment mag alleen worden gekoppeld aan een vraag die
    # daadwerkelijk in het opgavendocument is goedgekeurd. Zo voorkomen we
    # dat een tikfout later als een ontbrekend antwoord wordt geïnterpreteerd.
    opgaven_numbers = {
        item["question_number"]
        for item in exam["steps"].get("opgaven_starts", {}).get("evidence", {}).get("candidates", [])
        if item.get("accepted") and not item.get("removed")
    }
    clean = []
    for item in submitted:
        if not isinstance(item, dict) or item.get("selection_id") not in expected_by_id:
            raise HTTPException(422, "Een beslissing verwijst naar een onbekend aanvullingsfragment.")
        source = expected_by_id[item["selection_id"]]
        action = item.get("action")
        if action not in {"toevoegen", "vervangen", "handmatig", "negeren", "score_override"}:
            raise HTTPException(422, "Kies per fragment een geldige verwerkingsactie.")
        numbers = source.get("question_numbers", [])
        unknown_numbers = set(numbers) - opgaven_numbers
        if unknown_numbers:
            raise HTTPException(422, "CV-aanvullingsfragment verwijst naar onbekende examenvragen: " + str(sorted(unknown_numbers)))
        score_overrides = []
        if action == "score_override":
            # De browser stuurt alleen de gekozen actie. De scorebedragen en
            # vraagkoppeling worden opnieuw uit de gehashte bronuitsnede gelezen.
            candidates = source.get("suggested_score_overrides", [])
            score_overrides = [
                candidate for candidate in candidates
                if candidate.get("question_number") in numbers
                and candidate.get("question_number") in opgaven_numbers
                and candidate.get("award") == "always"
                and candidate.get("confidence") == "explicit"
                and isinstance(candidate.get("score_points"), int)
                and not isinstance(candidate.get("score_points"), bool)
                and 0 <= candidate.get("score_points") <= 20
            ]
            if not score_override_covers_fragment(numbers, score_overrides):
                raise HTTPException(
                    422,
                    "De onvoorwaardelijke scorecorrectie moet precies alle aan dit fragment gekoppelde vragen dekken. "
                    "Splits het fragment waar nodig en controleer de vraagkoppeling opnieuw.",
                )
        clean.append({
            "selection_id": item["selection_id"],
            "question_numbers": numbers,
            "action": action,
            "score_overrides": score_overrides,
            "reviewed": bool(item.get("reviewed")),
        })
    if len(clean) != len(expected_by_id) or {item["selection_id"] for item in clean} != set(expected_by_id):
        raise HTTPException(422, "Beoordeel ieder aanvullingsfragment precies één keer.")
    review = {
        "document_sha256": result["document"]["sha256"],
        "fragments": clean,
        "reviewed_count": sum(1 for item in clean if item["reviewed"]),
        "fragment_count": len(clean),
        "reviewed_all_fragments": bool(clean) and all(item["reviewed"] for item in clean),
    }
    STORE.save_step_draft_preserving_identical_complete(
        exam_id, "cv_aanvulling", review, identity_fields=tuple(review.keys())
    )
    if review["reviewed_all_fragments"]:
        feedback = build_supplement_fragment_feedback(expected_fragments, clean)
        if feedback:
            _record_learning_feedback_if_changed(
                exam_id, "cv_supplement", result["document"]["sha256"],
                feedback["automatic"], feedback["accepted"], feedback["summary"],
            )
    return {"ok": True, **review, "complete": review["reviewed_all_fragments"]}


@app.get("/api/exams/{exam_id}/answers")
def get_answers(exam_id: str):
    """Maak antwoordvoorstellen vanuit het CV, naast de volledige CV-afbeelding."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    cv_fragments = get_document_question_fragments(exam_id, "correctievoorschrift")
    # Koppel de exacte, visueel goedgekeurde CV-fragmentafbeeldingen aan de
    # analyse. De antwoordherkenning gebruikt de PDF-tekstlaag als eerste bron
    # en schakelt alleen voor ontbrekende maximumscores over op lokale OCR.
    # Daardoor worden geen volledige pagina's of niet-goedgekeurde fragmenten
    # naar de OCR-engine gestuurd.
    cv_image_dir = DATA / "exams" / exam_id / "derived" / "correctievoorschrift_fragments"
    for fragment in cv_fragments.get("questions", []):
        fragment["image_paths"] = [
            str(cv_image_dir / segment["filename"])
            for segment in fragment.get("segments", [])
            if segment.get("filename") and (cv_image_dir / segment["filename"]).is_file()
        ]
    analysis = get_question_analysis(exam_id)
    # Alleen fragmenten die in stap 12 expliciet zijn beoordeeld, worden
    # betrokken. Zonder goedgekeurde aanvulling gebruiken we uitsluitend het
    # oorspronkelijke CV-fragment.
    has_supplement_document = any(
        exam["metadata"].get("document_types", {}).get(doc["filename"]) == "aanvulling_correctievoorschrift"
        or doc.get("metadata", {}).get("document_type") == "aanvulling_correctievoorschrift"
        for doc in exam["documents"]
    )
    supplement_data = (
        get_cv_supplement(exam_id)
        if has_supplement_document
        and exam["steps"].get("cv_aanvulling", {}).get("status") == "complete"
        else {"fragments": []}
    )
    supplement_fragments = supplement_data.get("fragments", [])
    visually_replaced_numbers, failed_replacement_numbers = (
        _apply_cv_comment_image_replacements(
            exam_id, cv_fragments.get("questions", []), supplement_fragments
        )
    )
    # De antwoordherkenning krijgt dezelfde samengestelde CV-afbeelding als
    # stap 15 en de integrale eindcontrole. image_paths voor eventuele OCR
    # blijven naar de oorspronkelijke bronuitsnede wijzen.
    result = analyse_answers(cv_fragments, analysis)
    supplement_evidence = exam["steps"].get("cv_aanvulling", {}).get("evidence", {})
    supplement_decisions = {
        item["selection_id"]: item
        for item in supplement_evidence.get("fragments", [])
    }
    for question in result["questions"]:
        matched_fragments = []
        for fragment in supplement_fragments:
            if question["question_number"] not in fragment.get("question_numbers", [fragment.get("question_number")]):
                continue
            decision = supplement_decisions.get(fragment.get("selection_id"), {})
            action = decision.get("action")
            if not decision.get("reviewed") or action == "negeren":
                continue
            fragment_text = fragment.get("extracted_text", "")
            visually_replaced = (
                action == "vervangen"
                and question["question_number"] in visually_replaced_numbers
            )
            merge_failed = (
                action == "vervangen"
                and question["question_number"] in failed_replacement_numbers
            )
            image_urls = (
                []
                if visually_replaced
                else [segment["url"] for segment in fragment.get("segments", []) if segment.get("url")]
            )
            matched_fragments.append({
                "selection_id": fragment.get("selection_id"),
                "action": action,
                "text": fragment_text,
                "urls": image_urls,
                "visually_replaced": visually_replaced,
                "merge_failed": merge_failed,
            })
            if action == "vervangen":
                comment_replacement = replace_cv_comment_block(
                    question.get("answer_text", ""), fragment_text
                )
                if comment_replacement is not None:
                    # Deze aanvulling vervangt alleen de opmerkingen. De
                    # antwoordcriteria en scorepunten uit het oorspronkelijke
                    # correctievoorschrift blijven volledig behouden.
                    question["answer_text"] = comment_replacement
                    question["reason"] = (
                        "De opmerkingen zijn vervangen volgens de CV-aanvulling; "
                        "de overige beoordelingscriteria zijn behouden."
                    )
                else:
                    # Voor andere, expliciete volledige vervangingen blijft
                    # het bestaande gedrag gelden.
                    question["answer_text"] = fragment_text
                    replacement_score = detect_cv_max_points(fragment_text, question["question_number"])
                    if replacement_score is not None:
                        question["cv_max_points"] = replacement_score
                        question["points_match"] = (replacement_score == question.get("opgaven_max_points")) if question.get("opgaven_max_points") is not None else None
                    # De gekozen supplementactie bepaalt alleen hoe de
                    # antwoordtekst wordt verwerkt. Zij verandert nooit het
                    # antwoord-/vraagtype dat uit de oorspronkelijke opgave en
                    # het correctievoorschrift is afgeleid.
                    question["confidence"] = "laag"
                    question["reason"] = "De aanvulling is als volledige tekstvervanging gemarkeerd; controleer de vervangende tekst."
            elif action in {"toevoegen", "handmatig"}:
                question["answer_text"] = (question["answer_text"] + "\n\nAanvulling: " + fragment_text).strip()
                if action == "handmatig":
                    # 'Handmatig' is de verwerkingskeuze voor de aanvulling,
                    # niet een nieuw vraagtype of antwoordformaat.
                    question["confidence"] = "laag"
            elif action == "score_override":
                # De supplementtekst wordt als bron getoond, maar blijft een
                # score-instructie en wordt niet tot antwoordtekst vermengd.
                matched_fragments[-1]["score_overrides"] = decision.get("score_overrides", [])
        question["supplement_fragments"] = matched_fragments

    # Bewaar de automatische baseline die de docent nu werkelijk ziet, vóórdat
    # eerder opgeslagen handmatige antwoorden in de weergave worden hersteld.
    # De baseline blijft in de API-respons beschikbaar, maar wordt niet in de
    # definitieve antwoordreview of leerdataset als antwoordtekst gekopieerd.
    for question in result["questions"]:
        question["automatic_analysis"] = {
            "answer_kind": question.get("answer_kind"),
            "answer_text": question.get("answer_text", ""),
            "confidence": question.get("confidence"),
            "cv_max_points": question.get("cv_max_points"),
            "opgaven_max_points": question.get("opgaven_max_points"),
            "points_match": question.get("points_match"),
            "expected_question_type": question.get("expected_question_type"),
        }

    previous = exam["steps"].get("antwoorden", {}).get("evidence", {})
    saved = {item["question_number"]: item for item in previous.get("questions", [])}
    for question in result["questions"]:
        if question["question_number"] in saved:
            # Oudere opgeslagen antwoordreviews bevatten nog niet altijd het
            # veld supplement_fragments. Gebruik daarom alleen aanwezige velden
            # en behoud de actuele (automatisch samengestelde) waarde als een
            # veld in de opgeslagen review ontbreekt. Dit voorkomt een KeyError
            # bij het openen van stap 12 na een upgrade.
            saved_question = saved[question["question_number"]]
            # De vorige vervangingsroute kon een volledige instructie uit de
            # CV-aanvulling als antwoordtekst opslaan. Als dat oude resultaat
            # wordt aangetroffen bij een expliciete opmerkingenvervanging,
            # herstel dan de oorspronkelijke CV-antwoordtekst uit de actuele
            # bronanalyse in plaats van die instructie opnieuw te bewaren.
            stale_full_replacement = (
                isinstance(saved_question.get("answer_text"), str)
                and "vervangen worden door" in saved_question["answer_text"].casefold()
                and any(
                    item.get("action") == "vervangen"
                    and replace_cv_comment_block(
                        question.get("answer_text", ""), item.get("text", "")
                    ) is not None
                    for item in question.get("supplement_fragments", [])
                )
            )
            # De antwoordvorm en maximumscores komen vanaf deze versie altijd
            # opnieuw uit stap 5 en de actuele CV-bron. Oude reviewvelden mogen
            # deze gecontroleerde brongegevens niet langer overschrijven.
            # Behoud alleen eventuele oudere antwoordtekst, totdat alle oude
            # dossiers zijn gemigreerd; die tekst wordt niet aan de gebruiker
            # getoond als OCR-uitvoer.
            for key in ("answer_text", "reviewed"):
                if key == "answer_text" and stale_full_replacement:
                    continue
                saved_value = saved_question.get(key)
                if saved_value is not None:
                    question[key] = saved_value

    # Een opgeslagen antwoordreview mag de inhoud van de huidige, expliciet
    # goedgekeurde CV-aanvulling niet ongedaan maken. Pas de aanvulling daarom
    # na herstel van oude antwoorden opnieuw toe. Vervangingsinstructies die
    # alleen opmerkingen wijzigen, behouden ook handmatige wijzigingen in de
    # overige antwoordcriteria.
    for question in result["questions"]:
        answer_text = str(question.get("answer_text", "") or "")
        for supplement in question.get("supplement_fragments", []):
            action = supplement.get("action")
            fragment_text = str(supplement.get("text", "") or "").strip()
            if not fragment_text or action == "score_override":
                continue
            if action == "vervangen":
                comment_replacement = replace_cv_comment_block(answer_text, fragment_text)
                if comment_replacement is not None:
                    answer_text = comment_replacement
                    question["reason"] = (
                        "De opmerkingen zijn vervangen volgens de CV-aanvulling; "
                        "de overige beoordelingscriteria zijn behouden."
                    )
                else:
                    answer_text = fragment_text
                    # De supplementactie bepaalt alleen welke CV-tekst wordt
                    # gebruikt. Zij mag de antwoordvorm niet wijzigen.
                    question["confidence"] = "laag"
                    question["reason"] = (
                        "De aanvulling is als volledige vervanging gemarkeerd; "
                        "controleer de vervangende tekst."
                    )
            elif action in {"toevoegen", "handmatig"}:
                if fragment_text not in answer_text:
                    answer_text = (answer_text + "\n\nAanvulling: " + fragment_text).strip()
                if action == "handmatig":
                    # 'Handmatig' is alleen de supplementverwerkingsactie.
                    question["confidence"] = "laag"
        question["answer_text"] = answer_text

    # De bevestigde scorecorrectieregel heeft voorrang op een oude opgeslagen CV-score:
    # de aangewezen vraag krijgt altijd het voorgeschreven aantal scorepunten.
    confirmed_score_overrides = _confirmed_score_overrides(exam)
    for question in result["questions"]:
        override = confirmed_score_overrides.get(question["question_number"])
        if not override:
            continue
        question["cv_max_points"] = override["score_points"]
        opgaven_points = question.get("opgaven_max_points")
        # De correctie is een bevestigde officiële beoordelingsregel die
        # de oorspronkelijke puntentoekenning vervangt. Dit is dus geen
        # onopgelost verschil tussen twee onvolledige bronherkenningen.
        question["points_match"] = True
        question["points_reason"] = (
            f"Officiële scorecorrectie: altijd {override['score_points']} scorepunten toekennen, "
            "ongeacht het antwoord."
        )
        question["score_override"] = override
    return result


@app.post("/api/exams/{exam_id}/answers/review")
def save_answers_review(exam_id: str, payload: dict):
    """Sla handmatig gecontroleerde antwoorden op als conceptbewijs."""
    result = get_answers(exam_id)
    expected = {item["question_number"] for item in result["questions"]}
    # Supplementpagina's worden door de server gekoppeld aan de goedgekeurde
    # pagina-/vraagbeslissingen. Neem die herkomstinformatie niet over uit een
    # browserpayload die de gebruiker zelf kan aanpassen.
    # De browserinterface bewerkt alleen antwoordvorm en antwoordtekst.
    # Maximumscores zijn server-side herkend en horen daarom niet afhankelijk
    # te zijn van verborgen browservelden. Vul ze hier vanuit de actuele
    # analyse aan voordat de review wordt gevalideerd en opgeslagen.
    detected_by_number = {
        item["question_number"]: item for item in result["questions"]
    }
    payload = {**payload, "questions": [
        {
            **item,
            # Bewaar een expliciete niet-lege score uit een oudere review
            # (bijvoorbeeld een docentcorrectie); anders geldt de actuele
            # herkenning uit het CV en de opgave als bron.
            "cv_max_points": (
                item.get("cv_max_points")
                if item.get("cv_max_points") is not None
                else detected_by_number.get(item.get("question_number"), {}).get("cv_max_points")
            ),
            "opgaven_max_points": (
                item.get("opgaven_max_points")
                if item.get("opgaven_max_points") is not None
                else detected_by_number.get(item.get("question_number"), {}).get("opgaven_max_points")
            ),
            "supplement_pages": detected_by_number.get(item.get("question_number"), {}).get("supplement_pages", []),
        }
        for item in payload.get("questions", []) if isinstance(item, dict)
    ]}
    try:
        review = validate_answer_review(payload, expected)
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    # Ook oudere browserclients of aangepaste requests kunnen de erratumscore
    # niet overschrijven: de server houdt de bevestigde scorecorrectie leidend.
    confirmed_score_overrides = _confirmed_score_overrides(STORE.get_exam(exam_id))
    for item in review["questions"]:
        override = confirmed_score_overrides.get(item["question_number"])
        if override:
            item["cv_max_points"] = override["score_points"]
            item["points_match"] = True
            # Bewaar de bevestigde herkomst bij de uiteindelijke antwoordreview.
            # De publicatiebouwer gebruikt dit om ook de oefenscore te corrigeren.
            item["score_override"] = override
    review["cv_sha256"] = result.get("document", {}).get("sha256")
    # Antwoordvelden worden automatisch opgeslagen. Als een al gestarte
    # autosave pas na de afrondactie aankomt, mag identieke inhoud de status
    # 'complete' niet terugzetten naar 'pending'.
    STORE.save_step_draft_preserving_identical_complete(
        exam_id, "antwoorden", review, identity_fields=tuple(review.keys())
    )
    if review["reviewed_all_questions"]:
        score_overrides = _confirmed_score_overrides(STORE.get_exam(exam_id))
        automatic_questions = _automatic_answer_feedback_questions(
            result["questions"], score_overrides
        )
        feedback = build_answer_review_feedback(
            automatic_questions, review["questions"]
        )
        if feedback:
            _record_learning_feedback_if_changed(
                exam_id,
                "answer_analysis:correctievoorschrift",
                result.get("document", {}).get("sha256") or "",
                feedback["automatic"],
                feedback["accepted"],
                feedback["summary"],
            )
    return {"ok": True, **review, "complete": review["reviewed_all_questions"]}


@app.post("/api/exams/{exam_id}/answers/automatic-complete")
def complete_answers_automatically(exam_id: str):
    """Bewaar CV-antwoordgegevens zonder een afzonderlijke handmatige OCR-review."""
    result = get_answers(exam_id)
    expected = {item["question_number"] for item in result.get("questions", [])}
    if not expected:
        raise HTTPException(422, "Er zijn geen gekoppelde CV-vraagfragmenten beschikbaar.")

    questions = []
    for item in result["questions"]:
        questions.append({
            "question_number": item["question_number"],
            "answer_kind": answer_kind_for_question_type(item.get("expected_question_type")),
            # Deze brongegevens blijven intern beschikbaar voor de latere
            # rubricering. De OCR-tekst wordt niet in de interface getoond.
            "answer_text": str(item.get("answer_text", "") or ""),
            "cv_max_points": item.get("cv_max_points"),
            "opgaven_max_points": item.get("opgaven_max_points"),
            "supplement_pages": item.get("supplement_pages", []),
            "reviewed": True,
        })

    try:
        review = validate_answer_review({"questions": questions}, expected)
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc

    confirmed_score_overrides = _confirmed_score_overrides(STORE.get_exam(exam_id))
    for item in review["questions"]:
        override = confirmed_score_overrides.get(item["question_number"])
        if override:
            item["cv_max_points"] = override["score_points"]
            item["points_match"] = True
            item["score_override"] = override

    review["cv_sha256"] = result.get("document", {}).get("sha256")
    STORE.save_step_draft_preserving_identical_complete(
        exam_id, "antwoorden", review, identity_fields=tuple(review.keys())
    )
    completed = complete_step(
        exam_id, "antwoorden",
        {"reviewed": True, "reviewed_all_questions": True},
    )
    return {
        "ok": True,
        "complete": True,
        "question_count": len(review["questions"]),
        "score_count_available": sum(
            1 for item in review["questions"] if item.get("cv_max_points") is not None
        ),
        "workflow_changed": bool(completed.get("changed")),
    }


@app.get("/api/rubricering/taxonomy")
def get_rubricering_taxonomy(level: str, year: int):
    """Geef de juiste rubriceringsbasis terug, inclusief beide programma's waar nodig."""
    config = _load_rubricering_config(level, year)
    if not config:
        raise HTTPException(
            404,
            f"Er is nog geen gecontroleerde biologie-taxonomie voor {level} {year}.",
        )
    payload = {
        "schemaVersion": 2,
        "rubricering_mode": config["mode"],
        "level": level.lower(),
        "year": year,
        "themes": config["themes"],
        "endterms": config["current"].get("endterms", []),
        "source": config["current"].get("source"),
        "source_url": config["current"].get("source_url", config["current"].get("url")),
        "current_programme": config["current"],
    }
    if config["future"]:
        payload["future_programme"] = config["future"]
    return payload


_rubricering_ai_lock = Lock()
_rubricering_corpus_lock = Lock()
_rubricering_corpus_started = False


def _rubricering_contexts(exam: dict[str, Any]) -> list[dict[str, Any]]:
    """Haal volledige contextteksten op uit de opgeslagen contextfragmenten."""
    evidence = exam.get("steps", {}).get("opgaven_fragments", {}).get("evidence", {})
    selections = [
        item for item in evidence.get("stitched_selections", [])
        if isinstance(item, dict) and item.get("type") == "context"
    ]
    if not selections:
        snippets = exam.get("steps", {}).get("snippets", {}).get("evidence", {})
        return [
            item for item in snippets.get("contexts", [])
            if isinstance(item, dict)
        ]
    document = _document_for_type(exam, "opgaven")
    source = DATA / document["relative_path"]
    if not source.is_file() or STORE.sha256(source) != document.get("sha256"):
        raise RubriceringAIError("De opgavenbron kon niet veilig voor contextanalyse worden gelezen.")
    stitched_path = DATA / "exams" / str(exam["id"]) / "derived" / "opgaven_stitched" / "exam-long.png"
    metadata = _load_or_build_stitched_exam(source, stitched_path, document["sha256"])
    page_metadata = metadata.get("pages", [])
    contexts = []
    for selection in selections:
        extracted = _extract_stitched_selection_text(
            source, page_metadata,
            float(selection.get("top", 0)),
            float(selection.get("bottom", 0)),
        ).strip()
        numbers = [
            number for number in selection.get("question_numbers", [])
            if isinstance(number, int)
        ]
        if not extracted or not numbers:
            continue
        contexts.append({
            "title": _first_nonempty_text_line(extracted),
            "text": extracted[:12000],
            "question_numbers": numbers,
        })
    return contexts


def _ensure_ai_rubricering(exam_id: str, exam: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    """Maak of actualiseer de AI-rubricering zodra bron of examenprogramma wijzigt."""
    with _rubricering_ai_lock:
        current_exam = STORE.get_exam(exam_id)
        if not current_exam:
            raise HTTPException(404, "Examen niet gevonden.")
        steps = current_exam.get("steps", {})
        analysis_step = steps.get("opgaven_analyse", {})
        if analysis_step.get("status") != "complete":
            raise HTTPException(409, "Rond eerst de automatische vraaganalyse af.")
        if steps.get("relaties", {}).get("status") != "complete":
            raise HTTPException(409, "Rond eerst de document- en vraagkoppelingen af.")
        analysis = analysis_step.get("evidence", {}).get("questions", [])
        answers = steps.get("antwoorden", {}).get("evidence", {}).get("questions", [])
        if not analysis:
            raise HTTPException(409, "Er zijn nog geen geanalyseerde examenvragen beschikbaar.")
        contexts = _rubricering_contexts(current_exam)
        input_fingerprint, taxonomy_fingerprint = rubricering_fingerprints(
            config, analysis, answers, contexts
        )
        previous_step = steps.get("rubricering", {})
        previous_evidence = previous_step.get("evidence", {})
        if (
            previous_step.get("status") == "complete"
            and previous_evidence.get("source") == "ai-rubricering"
            and previous_evidence.get("ai_input_fingerprint") == input_fingerprint
            and previous_evidence.get("ai_taxonomy_fingerprint") == taxonomy_fingerprint
        ):
            return previous_evidence

        try:
            generated = rubricate_exam_questions(
                questions=analysis, answers=answers, config=config, contexts=contexts
            )
        except RubriceringAIError:
            raise
        except Exception as exc:
            raise RubriceringAIError(f"De AI-rubricering is onverwacht afgebroken: {exc}") from exc

        expected = {
            int(item["question_number"]) for item in analysis
            if isinstance(item, dict) and isinstance(item.get("question_number"), int)
        }
        generated_questions = generated.get("questions", [])
        if (
            not isinstance(generated_questions, list)
            or {item.get("question_number") for item in generated_questions if isinstance(item, dict)} != expected
            or len(generated_questions) != len(expected)
        ):
            raise RubriceringAIError("De AI-rubricering bevat niet precies één resultaat per examenvraag.")

        taxonomy = config["current"]
        validation_taxonomy = {**taxonomy, "themes": config["themes"]}
        old_by_number = {
            item.get("question_number"): item
            for item in previous_evidence.get("questions", [])
            if isinstance(item, dict)
        }
        for item in generated_questions:
            current_error = _rubricering_assignment_error(item, validation_taxonomy)
            if current_error:
                raise RubriceringAIError(
                    f"Vraag {item.get('question_number')}: {current_error}"
                )
            multi_error = _current_programme_matches_error(item, validation_taxonomy)
            if multi_error:
                raise RubriceringAIError(
                    f"Vraag {item.get('question_number')}: {multi_error}"
                )
            if config.get("future"):
                future_error = _future_programme_assignment_error(
                    item.get("future_programme"), config["future"]
                )
                if future_error:
                    raise RubriceringAIError(
                        f"Vraag {item.get('question_number')}: {future_error}"
                    )
            old = old_by_number.get(item.get("question_number"))
            if old:
                # Bewaar één vorige rubriceringsversie zonder recursieve
                # historie-opbouw bij iedere volgende herbeoordeling.
                item["previous_assignment"] = {
                    key: value for key, value in old.items()
                    if key != "previous_assignment"
                }

        metadata = current_exam.get("metadata", {})
        evidence = {
            **generated,
            "questions": sorted(generated_questions, key=lambda x: x["question_number"]),
            "reviewed_count": len(expected),
            "reviewed_all_questions": True,
            "reviewed": True,
            "taxonomy_year": metadata.get("year"),
            "taxonomy_level": metadata.get("level"),
            "taxonomy_source": taxonomy.get("source"),
            "rubricering_mode": config["mode"],
            "current_programme_id": taxonomy.get("id"),
            "future_programme_id": config["future"].get("id") if config.get("future") else None,
            "future_programme_source": config["future"].get("source") if config.get("future") else None,
            "ai_input_fingerprint": input_fingerprint,
            "ai_taxonomy_fingerprint": taxonomy_fingerprint,
            "ai_revision": generated.get("ai_revision"),
            "source": "ai-rubricering",
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        changed_previous = (
            previous_step.get("status") == "complete"
            and (
                previous_evidence.get("ai_input_fingerprint") != input_fingerprint
                or previous_evidence.get("ai_taxonomy_fingerprint") != taxonomy_fingerprint
                or previous_evidence.get("source") != "ai-rubricering"
            )
        )
        STORE.save_step_draft(exam_id, "rubricering", evidence)
        # Gebruik dezelfde servervalidatie als een normale workflowafronding;
        # de AI levert het bewijs, de docent hoeft geen koppelingen aan te vinken.
        complete_step(exam_id, "rubricering", {"reviewed": True, "ai_generated": True})
        if changed_previous:
            STORE.invalidate_steps(exam_id, invalidate_dependents("rubricering"))
        return STORE.get_exam(exam_id)["steps"]["rubricering"]["evidence"]


def _recheck_rubricering_corpus(exclude_exam_id: str | None = None) -> None:
    """Herbeoordeel alle reeds geanalyseerde havo/vwo-examens in de lokale bibliotheek."""
    logger = logging.getLogger("examenverwerker.rubricering")
    for row in STORE.list_exams():
        exam_id = str(row.get("id") or "")
        if not exam_id or exam_id == exclude_exam_id:
            continue
        exam = STORE.get_exam(exam_id)
        if not exam:
            continue
        metadata = exam.get("metadata", {})
        level = str(metadata.get("level") or "").lower()
        try:
            year = int(metadata.get("year") or 0)
        except (TypeError, ValueError):
            continue
        if level not in {"havo", "vwo"} or not 2021 <= year <= 2027:
            continue
        if exam.get("steps", {}).get("opgaven_analyse", {}).get("status") != "complete":
            continue
        if exam.get("steps", {}).get("relaties", {}).get("status") != "complete":
            continue
        config = _load_rubricering_config(level, year)
        if not config:
            continue
        try:
            _ensure_ai_rubricering(exam_id, exam, config)
            logger.info("AI-rubricering afgerond voor %s %s (%s).", level, year, exam_id)
        except Exception as exc:
            logger.warning("AI-herbeoordeling voor examen %s niet uitgevoerd: %s", exam_id, exc)
            # Een ontbrekende lokale modelserver treft alle volgende examens
            # op dezelfde manier; stop dan in plaats van de log te overspoelen.
            if isinstance(exc, RubriceringAIError) and "niet bereikbaar" in str(exc).lower():
                return


def _run_rubricering_corpus_recheck(exclude_exam_id: str) -> None:
    global _rubricering_corpus_started
    try:
        _recheck_rubricering_corpus(exclude_exam_id)
    finally:
        # Een volgende sessie kan een nieuwe scan starten. Dit herstelt ook
        # dossiers die tijdens een eerdere scan nog niet volledig verwerkt waren.
        with _rubricering_corpus_lock:
            _rubricering_corpus_started = False


def _schedule_rubricering_corpus_recheck(exclude_exam_id: str) -> None:
    global _rubricering_corpus_started
    with _rubricering_corpus_lock:
        if _rubricering_corpus_started:
            return
        _rubricering_corpus_started = True
    Thread(
        target=_run_rubricering_corpus_recheck,
        args=(exclude_exam_id,),
        name="examenverwerker-ai-rubricering",
        daemon=True,
    ).start()


@app.get("/api/rubricering/ai-setup")
def download_rubricering_ai_setup():
    """Bied het eenmalige lokale AI-installatiescript aan."""
    script = ROOT / "setup-ai-rubricering.ps1"
    if not script.is_file():
        raise HTTPException(404, "Het lokale AI-installatiescript ontbreekt in deze installatie.")
    return FileResponse(
        script,
        media_type="text/plain",
        filename="setup-ai-rubricering.ps1",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/api/rubricering/ai-status")
def get_rubricering_ai_status():
    cfg = ai_configuration()
    return {
        "provider": cfg["endpoint"].split("/v1/")[0],
        "model": cfg["model"],
        "local_default": cfg["endpoint"] == "http://127.0.0.1:11434/v1/chat/completions",
        "setup_script": "/api/rubricering/ai-setup",
        "corpus_recheck_running": _rubricering_corpus_started,
    }


@app.get("/api/exams/{exam_id}/rubricering")
def get_rubricering(exam_id: str):
    """Genereer en actualiseer de curriculumkoppelingen volledig automatisch met AI."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    metadata = exam.get("metadata", {})
    config = _load_rubricering_config(metadata.get("level", ""), metadata.get("year", 0))
    if not config:
        raise HTTPException(
            409,
            f"Voor {metadata.get('level')} {metadata.get('year')} ontbreekt een curriculumbron.",
        )
    try:
        evidence = _ensure_ai_rubricering(exam_id, exam, config)
    except RubriceringAIError as exc:
        raise HTTPException(503, str(exc)) from exc

    _schedule_rubricering_corpus_recheck(exclude_exam_id=exam_id)
    analysis = exam["steps"].get("opgaven_analyse", {}).get("evidence", {}).get("questions", [])
    answers = exam["steps"].get("antwoorden", {}).get("evidence", {}).get("questions", [])
    saved_by_number = {
        item.get("question_number"): item
        for item in evidence.get("questions", []) if isinstance(item, dict)
    }
    answer_by_number = {item.get("question_number"): item for item in answers}
    questions = []
    for item in sorted(analysis, key=lambda row: int(row.get("question_number", 0))):
        number = item.get("question_number")
        answer = answer_by_number.get(number, {})
        assignment = saved_by_number.get(number, {})
        option_rows = item.get("options")
        option_excerpt = "\n".join(
            f"{option.get('letter', '')}. {option.get('text', '')}"
            for option in option_rows if isinstance(option, dict)
        ) if isinstance(option_rows, list) else ""
        questions.append({
            "question_number": number,
            "question_type": item.get("question_type", "onbekend"),
            "max_points": item.get("max_points"),
            "question_excerpt": str(item.get("extracted_text") or item.get("question_text") or "")[:1200],
            "answer_excerpt": str(answer.get("answer_text", ""))[:900],
            "option_excerpt": option_excerpt[:500],
            "assignment": assignment,
            "current_programme_matches": assignment.get("current_programme_matches", []),
            "future_assignment": assignment.get("future_programme", {}),
        })
    return {
        "level": metadata.get("level"),
        "year": metadata.get("year"),
        "period": metadata.get("period"),
        "rubricering_mode": config["mode"],
        "themes": config["themes"],
        "endterms": config["current"].get("endterms", []),
        "source": config["current"].get("source"),
        "source_url": config["current"].get("source_url", config["current"].get("url")),
        "current_programme": config["current"],
        "future_programme": config.get("future"),
        "questions": questions,
        "reviewed_all_questions": True,
        "complete": True,
        "source_type": evidence.get("source"),
        "ai_model": evidence.get("ai_model"),
        "ai_revision": evidence.get("ai_revision"),
        "generated_at": evidence.get("generated_at"),
        "reviewed_count": evidence.get("reviewed_count"),
    }


@app.post("/api/exams/{exam_id}/rubricering/review")
def save_rubricering_review(exam_id: str, payload: dict):
    """Sla de huidige en toekomstige rubricering op als controleerbaar concept."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    metadata = exam.get("metadata", {})
    config = _load_rubricering_config(metadata.get("level", ""), metadata.get("year", 0))
    if not config:
        raise HTTPException(409, "Voor dit niveau en examenjaar ontbreekt een gevalideerde rubriceringsbasis.")
    taxonomy = config["current"]
    future_framework = config["future"]
    expected = {
        int(item["question_number"])
        for item in exam["steps"].get("opgaven_analyse", {}).get("evidence", {}).get("questions", [])
        if isinstance(item, dict) and isinstance(item.get("question_number"), int)
    }
    submitted = payload.get("questions")
    if not isinstance(submitted, list) or not expected:
        raise HTTPException(422, "De vraaglijst voor de rubricering ontbreekt.")
    validation_taxonomy = {**taxonomy, "themes": config["themes"]}
    future_terms = {
        item.get("id"): item for item in (future_framework or {}).get("endterms", [])
    }
    cleaned = []
    seen = set()
    for item in submitted:
        if not isinstance(item, dict):
            raise HTTPException(422, "Een rubricering heeft een ongeldig formaat.")
        try:
            number = int(item.get("question_number"))
        except (TypeError, ValueError):
            raise HTTPException(422, "Een vraagnummer bij de rubricering is ongeldig.")
        if number not in expected or number in seen:
            raise HTTPException(422, f"Vraag {number} ontbreekt in de opgave of komt dubbel voor.")
        seen.add(number)
        assignment = {
            "question_number": number,
            "theme": str(item.get("theme", "")).strip(),
            "concept": str(item.get("concept", "")).strip(),
            "end": str(item.get("end", "")).strip(),
            "source": "docent-review",
            "reviewed": False,
        }
        current_error = _rubricering_assignment_error(assignment, validation_taxonomy)
        if all((assignment["theme"], assignment["concept"], assignment["end"])) and current_error:
            raise HTTPException(422, f"Vraag {number}: {current_error}")

        if future_framework:
            future_id = str(item.get("future_endterm_id", "")).strip()
            no_match_reason = str(item.get("future_no_match_reason", "")).strip()
            future_assignment = None
            if future_id == "__no_direct_match__":
                future_assignment = {
                    "status": "no_direct_match",
                    "reason": no_match_reason,
                    "source": future_framework["id"],
                    "reviewed": bool(no_match_reason),
                }
            elif future_id:
                term = future_terms.get(future_id)
                if not term:
                    raise HTTPException(422, f"Vraag {number}: onbekende eindterm voor het nieuwe examenprogramma.")
                future_assignment = {
                    "status": "mapped",
                    "endterm_id": term["id"],
                    "endterm_label": term["label"],
                    "subdomain_code": term["subdomain_code"],
                    "subdomain": term["subdomain"],
                    "source": future_framework["id"],
                    "reviewed": True,
                }
            else:
                future_assignment = {
                    "status": "pending",
                    "source": future_framework["id"],
                    "reviewed": False,
                }
            assignment["future_programme"] = future_assignment
            future_error = _future_programme_assignment_error(future_assignment, future_framework)
        else:
            future_error = None

        assignment["reviewed"] = current_error is None and future_error is None
        cleaned.append(assignment)

    if seen != expected:
        missing = sorted(expected - seen)
        raise HTTPException(422, "De rubricering moet alle vragen bevatten. Nog ontbrekend: " + ", ".join(map(str, missing)))
    complete = all(item["reviewed"] for item in cleaned)
    evidence = {
        "questions": sorted(cleaned, key=lambda item: item["question_number"]),
        "reviewed_count": sum(1 for item in cleaned if item["reviewed"]),
        "reviewed_all_questions": complete,
        "reviewed": complete,
        "taxonomy_year": metadata.get("year"),
        "taxonomy_level": metadata.get("level"),
        "taxonomy_source": taxonomy.get("source"),
        "rubricering_mode": config["mode"],
        "current_programme_id": taxonomy.get("id"),
        "future_programme_id": future_framework.get("id") if future_framework else None,
        "future_programme_source": future_framework.get("source") if future_framework else None,
        "source": "docent-review",
    }
    STORE.save_step_draft_preserving_identical_complete(
        exam_id, "rubricering", evidence,
        identity_fields=(
            "questions", "reviewed_all_questions", "taxonomy_year",
            "taxonomy_level", "rubricering_mode", "current_programme_id",
            "future_programme_id",
        ),
    )
    return {"ok": True, **evidence, "complete": complete}


@app.get("/api/exams/{exam_id}/relations")
def get_relations(exam_id: str):
    """Maak een controlelijst voor de koppeling van vragen tussen documenten."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    def numbers(step_key: str) -> set[int]:
        evidence = exam["steps"].get(step_key, {}).get("evidence", {})
        if step_key.endswith("_starts"):
            return {item["question_number"] for item in evidence.get("candidates", [])
                    if item.get("accepted") and not item.get("removed")}
        return {item["question_number"] for item in evidence.get("questions", [])}
    opgaven = numbers("opgaven_starts")
    cv = numbers("cv_starts")
    uitwerk = numbers("uitwerk_starts")
    analysis = exam["steps"].get("opgaven_analyse", {}).get("evidence", {}).get("questions", [])
    answer_evidence = exam["steps"].get("antwoorden", {}).get("evidence", {}).get("questions", [])
    cv_scores = {item["question_number"]: item for item in answer_evidence}
    confirmed_score_overrides = _confirmed_score_overrides(exam)
    saved = {item["question_number"]: item for item in
             exam["steps"].get("relaties", {}).get("evidence", {}).get("questions", [])}
    questions = []
    for number in sorted(opgaven):
        question_analysis = next((item for item in analysis if item["question_number"] == number), {})
        override = confirmed_score_overrides.get(number)
        cv_score = (
            override["score_points"] if override
            else cv_scores.get(number, {}).get("cv_max_points")
        )
        opgaven_score = question_analysis.get("max_points")
        questions.append({"question_number": number, "has_opgaven": True,
                          "has_cv": number in cv, "has_uitwerkbijlage": number in uitwerk,
                          "max_points": opgaven_score, "cv_max_points": cv_score,
                          # Een expliciet bevestigde CV-A2- of erratumregel is
                          # leidend boven de oorspronkelijke maximumscore.
                          "points_match": (
                              True if override else
                              ((cv_score == opgaven_score) if cv_score is not None and opgaven_score is not None else None)
                          ),
                          "score_override": override,
                          "reviewed": saved.get(number, {}).get("reviewed", False)})
    score_mismatches = [
        {"question_number": item["question_number"],
         "opgaven_max_points": item["max_points"],
         "cv_max_points": item["cv_max_points"]}
        for item in questions if item["points_match"] is False
    ]
    # Een ontbrekende score is geen scoreovereenkomst. Houd deze vragen apart
    # van echte verschillen, zodat een lege waarde niet stilzwijgend als
    # 'geen afwijking' wordt behandeld.
    unverified_scores = [
        {"question_number": item["question_number"],
         "opgaven_max_points": item["max_points"],
         "cv_max_points": item["cv_max_points"]}
        for item in questions if item["points_match"] is None
    ]
    answer_numbers = set(cv_scores)
    # De vraaganalyse en antwoordherkenning leveren ook onzekerheden op die
    # eerder al inhoudelijk zijn goedgekeurd. Toon ze hier nogmaals als
    # aandachtspunt, zodat de integriteitscontrole niets stilzwijgend verbergt.
    uncertain_analysis = sorted(
        item["question_number"] for item in analysis
        if item.get("question_type") == "onbekend" or item.get("max_points") is None
    )
    # De antwoordvorm komt voortaan rechtstreeks uit stap 5. Ontbrekende
    # CV-antwoordtekst is geen aparte reviewtaak; de scorecontrole hieronder
    # blijft wel verplicht wanneer de maximumscore niet kon worden gelezen.
    uncertain_answers = []
    return {"question_count": len(questions), "questions": questions,
            "score_override_count": sum(1 for item in questions if item.get("score_override")),
            "missing_cv": sorted(opgaven - cv), "extra_cv": sorted(cv - opgaven),
            "missing_answers": sorted((opgaven & cv) - answer_numbers),
            "extra_answers": sorted(answer_numbers - opgaven),
            "score_mismatches": score_mismatches,
            "unverified_scores": unverified_scores,
            "uncertain_analysis": uncertain_analysis,
            "uncertain_answers": uncertain_answers,
            "uitwerk_questions": sorted(uitwerk)}


@app.post("/api/exams/{exam_id}/relations/review")
def save_relations_review(exam_id: str, payload: dict):
    """Bewaar alleen inhoudelijke uitzonderingen; normale koppelingen zijn automatisch akkoord.

    De vraagnummerkoppeling tussen de documenten is deterministisch. Daarom
    hoeft de docent niet iedere normale vraag afzonderlijk af te vinken.
    De lijst met vragen blijft wel als controlebewijs bestaan. Alleen een
    afwijking kan een toelichting krijgen en blijft zichtbaar in stap 11.
    """
    result = get_relations(exam_id)
    exam = STORE.get_exam(exam_id)
    previous = exam["steps"].get("relaties", {}).get("evidence", {})
    previous_by_number = {
        item["question_number"]: item for item in previous.get("questions", [])
    }
    submitted = payload.get("questions", [])
    if not isinstance(submitted, list):
        raise HTTPException(422, "De uitzonderingen bij de vraagkoppelingen hebben een ongeldig formaat.")
    submitted_by_number = {}
    for item in submitted:
        number = item.get("question_number") if isinstance(item, dict) else None
        if not isinstance(number, int) or number not in {q["question_number"] for q in result["questions"]}:
            raise HTTPException(422, "Een vraagnummer bij de koppelingen is ongeldig.")
        submitted_by_number[number] = item

    # Alle gewone vraagkoppelingen worden automatisch als gecontroleerd
    # geregistreerd. Handmatige toelichtingen blijven behouden, ook wanneer
    # de gebruiker alleen de knop 'opslaan' gebruikt.
    cleaned = []
    for question in result["questions"]:
        number = question["question_number"]
        item = submitted_by_number.get(number, previous_by_number.get(number, {}))
        cleaned.append({
            "question_number": number,
            "reviewed": True,
            "note": str(item.get("note", ""))[:1000],
        })

    evidence = {
        "questions": cleaned,
        "reviewed_count": len(cleaned),
        "reviewed_all_questions": bool(cleaned),
        "missing_cv": result["missing_cv"],
        "extra_cv": result["extra_cv"],
        "score_mismatches": result["score_mismatches"],
        "unverified_scores": result["unverified_scores"],
    }
    # Ook toelichtingen worden automatisch opgeslagen. Behoud een afgeronde
    # status wanneer een vertraagde autosave exact hetzelfde bewijs bevat.
    STORE.save_step_draft_preserving_identical_complete(
        exam_id, "relaties", evidence, identity_fields=tuple(evidence.keys())
    )
    unresolved_scores = [
        item["question_number"] for item in result["score_mismatches"]
        if not next((row["note"].strip() for row in cleaned
                     if row["question_number"] == item["question_number"]), "")
    ]
    return {
        "ok": True, **evidence,
        "unresolved_score_mismatches": unresolved_scores,
        "unverified_scores": result["unverified_scores"],
        "complete": (
            not result["missing_cv"] and not result["extra_cv"]
            and not result["missing_answers"] and not result["extra_answers"]
            and not unresolved_scores and not result["unverified_scores"]
        ),
    }




@app.post("/api/exams/{exam_id}/skip-optional-workbook")
def skip_optional_workbook(exam_id: str):
    """Rond de twee uitwerkbijlagestappen af wanneer dit examen geen bijlage heeft."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    has_uitwerk = any(
        exam["metadata"].get("document_types", {}).get(doc["filename"]) == "uitwerkbijlage" or
        doc.get("metadata", {}).get("document_type") == "uitwerkbijlage"
        for doc in exam["documents"]
    )
    if has_uitwerk:
        raise HTTPException(409, "Er is wel een uitwerkbijlage toegewezen; verwerk die normaal.")
    if not exam["confirmed"]:
        raise HTTPException(409, "Bevestig eerst de documenteigenschappen.")
    completed = [key for key, value in exam["steps"].items() if value["status"] == "complete"]
    missing = unmet_requirements("uitwerk_starts", completed)
    if missing:
        raise HTTPException(409, {"message":"Eerdere stappen zijn nog niet afgerond.","missing":missing})
    changed_keys = []
    if STORE.complete_step(
        exam_id, "uitwerk_starts",
        {"not_applicable": True, "reviewed": True},
    ):
        changed_keys.append("uitwerk_starts")
    if STORE.complete_step(
        exam_id, "uitwerk_fragments",
        {"not_applicable": True, "reviewed": True},
    ):
        changed_keys.append("uitwerk_fragments")
    if changed_keys:
        dependents = {
            dependent
            for key in changed_keys
            for dependent in invalidate_dependents(key)
        }
        STORE.invalidate_steps(
            exam_id,
            [step.key for step in WORKFLOW if step.key in dependents],
        )
    return {"ok": True, "not_applicable": True}


@app.post("/api/exams/{exam_id}/skip-optional-supplement")
def skip_optional_supplement(exam_id: str):
    """Markeer de aanvullingsverwerking als niet van toepassing als er geen PDF is."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    has_supplement = any(
        exam["metadata"].get("document_types", {}).get(doc["filename"]) == "aanvulling_correctievoorschrift"
        or doc.get("metadata", {}).get("document_type") == "aanvulling_correctievoorschrift"
        for doc in exam["documents"]
    )
    if has_supplement:
        raise HTTPException(409, "Er is wel een CV-aanvulling toegewezen; verwerk die normaal.")
    if not exam["confirmed"]:
        raise HTTPException(409, "Bevestig eerst de documenteigenschappen.")
    completed = [key for key, value in exam["steps"].items() if value["status"] == "complete"]
    missing = unmet_requirements("supplement_starts", completed)
    if missing:
        raise HTTPException(409, {"message": "Eerdere stappen zijn nog niet afgerond.", "missing": missing})
    changed = []
    # Zonder aanvullings-PDF zijn niet alleen de twee documentstappen
    # overbodig, maar ook de inhoudelijke samenvoegstap. Rond alle drie
    # expliciet af als 'niet van toepassing'. Daardoor kan de workflow direct
    # doorgaan naar antwoordherkenning en hoeft de docent geen lege stap te
    # openen of handmatig te bevestigen.
    for key in ("supplement_starts", "supplement_fragments", "cv_aanvulling"):
        if STORE.complete_step(
            exam_id,
            key,
            {"not_applicable": True, "reviewed": True, "not_required": True},
        ):
            changed.append(key)
    return {"ok": True, "not_applicable": True, "completed": changed}


@app.get("/api/exams/{exam_id}/snippets")
def get_snippets(exam_id: str):
    """Maak de definitieve snippetset en contextvoorstellen voor eindcontrole."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    starts = exam["steps"].get("opgaven_starts", {}).get("evidence", {}).get("candidates", [])
    accepted = [item for item in starts if item.get("accepted") and not item.get("removed")]
    opgaven_doc = _document_for_type(exam, "opgaven")
    source = DATA / opgaven_doc["relative_path"]
    if STORE.sha256(source) != opgaven_doc["sha256"]:
        raise HTTPException(409, "Het opgavendocument is gewijzigd sinds import.")
    output = DATA / "exams" / exam_id / "derived" / "contexts"
    # Wanneer de docent de contexten al op de lange examenstrook heeft
    # geselecteerd, zijn de tekstgebaseerde voorstellen niet nodig. Sla de
    # kostbare PDF-rendering dan volledig over.
    fragment_evidence = exam["steps"].get("opgaven_fragments", {}).get("evidence", {})
    # Houd alle opgeslagen fragmenten als bron. Legacy-contexten zonder
    # context_group_id krijgen hieronder in-memory dezelfde groepsmetadata
    # als wanneer stap 3 opnieuw wordt geopend; de database en pixelgrenzen
    # worden hiervoor niet aangepast.
    stitched_selections = [
        dict(item) for item in fragment_evidence.get("stitched_selections", [])
        if isinstance(item, dict)
    ]
    selected_contexts = [
        item for item in stitched_selections
        if item.get("type") == "context"
    ]
    context_group_titles: dict[str, str] = {}
    if selected_contexts:
        contexts = {"context_count": 0, "contexts": []}
    else:
        # Eindcontrole kan meerdere keren worden geopend of ververst. De
        # automatische contextbeelden zijn bij dezelfde bron-PDF en dezelfde
        # goedgekeurde vraagstarts identiek. Cache daarom de voorstellen én
        # de bijbehorende PNG's; dit voorkomt onnodige PDF-renders en voorkomt
        # dat een tweede GET de afbeeldingen verwijdert terwijl de browser ze
        # nog aan het laden is.
        cache_identity = {
            "document_sha256": opgaven_doc["sha256"],
            "accepted_starts": [
                {
                    "question_number": int(item["question_number"]),
                    "page_index": int(item["page_index"]),
                    "pdf_bbox": [round(float(value), 3) for value in item.get("pdf_bbox", [])],
                }
                for item in accepted
            ],
        }
        cache_fingerprint = hashlib.sha256(json.dumps(
            cache_identity, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")).hexdigest()
        cache_path = output / "context-candidates-cache.json"
        contexts = None
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            cached_result = cached.get("result", {})
            cached_items = cached_result.get("contexts", [])
            images_exist = all(
                (output / str(item.get("filename", ""))).is_file()
                for item in cached_items
            )
            if cached.get("fingerprint") == cache_fingerprint and images_exist:
                contexts = cached_result
        except (OSError, ValueError, TypeError, AttributeError):
            # Een ontbrekende of onleesbare cache is geen fout in de workflow;
            # de voorstellen worden dan opnieuw uit de ongewijzigde PDF gemaakt.
            contexts = None
        if contexts is None:
            contexts = generate_context_candidates(source, accepted, output)
            output.mkdir(parents=True, exist_ok=True)
            temporary_cache = cache_path.with_suffix(".tmp")
            temporary_cache.write_text(json.dumps({
                "fingerprint": cache_fingerprint,
                "result": contexts,
            }, ensure_ascii=False), encoding="utf-8")
            temporary_cache.replace(cache_path)
    if selected_contexts:
        stitched_path = DATA / "exams" / exam_id / "derived" / "opgaven_stitched" / "exam-long.png"
        stitched_metadata = _load_or_build_stitched_exam(
            source, stitched_path, opgaven_doc["sha256"]
        )
        # Reconstructeer bij publicatie ontbrekende groepsmetadata van oudere
        # dossiers met dezelfde PDF-kopdetectie als stap 3. target_context_ids
        # is bewust leeg: lokale, handmatige vraagkoppelingen blijven exact
        # behouden; alleen context_group_id en het volledige groepsbereik
        # worden opnieuw afgeleid. Dit wijzigt geen pixelgrenzen of opslagdata.
        with fitz.open(source) as source_pdf:
            new_context_group_ids = {
                str(item.get("id") or "")
                for item in selected_contexts
                if _stitched_context_selection_starts_new_group(
                    source_pdf, stitched_metadata.get("pages", []), item
                )
            }
            annotated_selections = assign_context_group_question_numbers(
                stitched_selections,
                new_context_group_ids,
                target_context_ids=set(),
            )
        selected_contexts = [
            item for item in annotated_selections
            if item.get("type") == "context"
        ]
        # Stap 3 bepaalt de contextgroeptitel aan de hand van de eerste
        # tekstregel van het bovenste contextdeel. Leid dezelfde titels hier
        # opnieuw af uit dezelfde PDF en opgeslagen pixelgrenzen; stap 15 vraagt
        # de titel dus niet opnieuw en kan hem ook niet overschrijven.
        for selection in selected_contexts:
            selection["context_title"] = _context_title_for_selection(
                source, stitched_metadata.get("pages", []), selection
            )
        context_group_titles = _context_group_titles_for_selections(selected_contexts)
        if not _stitched_selection_matches_image(fragment_evidence, stitched_path):
            raise HTTPException(
                409,
                "De opgeslagen fragmentgrenzen horen bij een oudere versie van de lange examenafbeelding. "
                "Heropen stap 3 (Vraagfragmenten opgaven), controleer de grenzen opnieuw en sla ze op. "
                "Het examen hoeft niet opnieuw geïmporteerd te worden."
            )
        selected_output = DATA / "exams" / exam_id / "derived" / "contexts"
        selected_output.mkdir(parents=True, exist_ok=True)
        selected_items = []
        with Image.open(stitched_path) as stitched_image:
            for index, selection in enumerate(selected_contexts, 1):
                top = max(0, min(stitched_image.height, int(selection["top"])))
                bottom = max(top + 1, min(stitched_image.height, int(selection["bottom"])))
                crop = stitched_image.crop((0, top, stitched_image.width, bottom))
                filename = f"selected-context-{index:02d}.png"
                crop.save(selected_output / filename, format="PNG", optimize=True)
                crop.close()
                # Het eerste contextfragment is het anker voor de hele groep.
                # Vervolgfragmenten houden hun eigen lokale vraagbereik.
                numbers = context_question_numbers_for_publication(
                    selection, selected_contexts
                )
                if not numbers:
                    raise HTTPException(
                        422,
                        f"Contextfragment '{selection.get('label') or selection.get('id')}' "
                        "heeft geen geldige vraagkoppeling. Herstel de koppeling in stap 3."
                    )
                source_page = next((page["page_number"] for page in stitched_metadata["pages"]
                                    if page["top"] <= top <= page["bottom"]), 0)
                selected_items.append({
                    "id": selection.get("id", f"selected-context-{index}"),
                    "title": context_group_titles.get(
                        str(selection.get("id") or ""),
                        selection.get("context_title") or "Titel niet beschikbaar in de PDF-tekstlaag",
                    ),
                    "page_number": source_page, "from_question": min(numbers), "to_question": max(numbers),
                    "suggested_from_question": min(numbers), "label": selection.get("label") or "Handmatig geselecteerde context",
                    "url": f"/api/context-images/{exam_id}/{filename}", "text": "", "reviewed": False,
                })
        contexts = {"context_count": len(selected_items), "contexts": selected_items}
    else:
        # Legacy contextvoorstellen hebben geen contextselectie uit stap 3.
        # Gebruik daar de inhoudelijke eerste tekstregel als vaste titel, niet
        # het technische label van het automatische voorstel.
        for context in contexts.get("contexts", []):
            title = (
                str(context.get("title") or "").strip()
                or _first_nonempty_text_line(context.get("extracted_text") or context.get("text"))
            )
            context["title"] = title or "Titel niet beschikbaar in de PDF-tekstlaag"
    previous = exam["steps"].get("snippets", {}).get("evidence", {})
    # Pas correcties uit eerdere contextreviews alleen toe op nieuwe,
    # tekstgebaseerde voorstellen. Handmatig op de stitch geselecteerde
    # contexten en eerder opgeslagen docentbeslissingen blijven onaangeroerd.
    if not selected_contexts:
        context_learning = build_context_learning_profile(STORE.list_fragment_feedback())
        contexts["contexts"] = apply_context_range_learning(
            contexts["contexts"], context_learning,
            {int(item["question_number"]) for item in accepted},
        )
    # Bewaar de voorstellen zoals de docent ze zag, vóór eerder opgeslagen
    # handmatige bereiken in de zichtbare review worden teruggezet.
    # Handmatig op de lange pagina geselecteerde contexten uit stap 3 hebben
    # geen afzonderlijke automatische context-range baseline in deze stap.
    automatic_contexts = [] if selected_contexts else [
        {
            "id": item.get("id"),
            "from_question": item.get("from_question"),
            "to_question": item.get("to_question"),
        }
        for item in contexts["contexts"]
    ]
    saved = {item["id"]: item for item in previous.get("contexts", [])}
    for context in contexts["contexts"]:
        if context["id"] in saved:
            context.update({k: saved[context["id"]][k] for k in ("from_question", "to_question", "reviewed") if k in saved[context["id"]]})
    opgaven = _load_document_fragments(exam_id, "opgaven")
    reviewed_questions = set(previous.get("reviewed_question_numbers", []))
    for question in opgaven["questions"]:
        question["reviewed"] = question["question_number"] in reviewed_questions
    has_uitwerk = any(exam["metadata"].get("document_types", {}).get(doc["filename"]) == "uitwerkbijlage"
                      for doc in exam["documents"])
    uitwerk = (_load_document_fragments(exam_id, "uitwerkbijlage") if has_uitwerk
               else {"question_count": 0, "questions": [], "document": None})
    cv = _load_document_fragments(exam_id, "correctievoorschrift")

    # Definitieve aanvullingssnippets komen uitsluitend uit de goedgekeurde
    # fragmentselecties. Een pagina als geheel wordt nooit meer als snippet
    # opgenomen: de crop is dezelfde gecontroleerde uitsnede als in stap 9/10.
    supplement_snippets = []
    supplement_document = None
    merged_numbers: set[int] = set()
    merge_failed_numbers: set[int] = set()
    has_supplement = any(
        exam["metadata"].get("document_types", {}).get(doc["filename"]) == "aanvulling_correctievoorschrift"
        or doc.get("metadata", {}).get("document_type") == "aanvulling_correctievoorschrift"
        for doc in exam["documents"]
    )
    if has_supplement:
        supplement = get_cv_supplement(exam_id)
        supplement_document = supplement.get("document")
        merged_numbers, merge_failed_numbers = _apply_cv_comment_image_replacements(
            exam_id, cv["questions"], supplement.get("fragments", [])
        )
        decisions = {
            item["selection_id"]: item
            for item in exam["steps"].get("cv_aanvulling", {}).get("evidence", {}).get("fragments", [])
        }
        for fragment in supplement.get("fragments", []):
            decision = decisions.get(fragment.get("selection_id"), {})
            if not decision.get("reviewed") or decision.get("action") == "negeren":
                continue
            action = decision["action"]
            numbers = [
                int(number) for number in fragment.get("question_numbers", [])
                if isinstance(number, int)
            ]
            # Bij een geslaagde visuele vervanging zit de nieuwe opmerkingen-
            # uitsnede al in het definitieve CV-fragment. Toon die niet nogmaals
            # als los aanvullingsfragment. Mislukte/ondubbelzinnige gevallen
            # blijven juist zichtbaar als aparte bron ter controle.
            remaining_numbers = [
                number for number in numbers
                if not (action == "vervangen" and number in merged_numbers)
            ]
            if not remaining_numbers:
                continue
            supplement_snippets.append({
                "selection_id": fragment.get("selection_id"),
                "action": action,
                "question_numbers": remaining_numbers,
                "urls": [segment["url"] for segment in fragment.get("segments", []) if segment.get("url")],
                "merge_failed": (
                    action == "vervangen"
                    and any(number in merge_failed_numbers for number in remaining_numbers)
                ),
            })

    reviewed_uitwerk = set(previous.get("reviewed_uitwerk_numbers", []))
    reviewed_cv = set(previous.get("reviewed_cv_numbers", []))
    for question in uitwerk["questions"]:
        question["reviewed"] = question["question_number"] in reviewed_uitwerk
    for question in cv["questions"]:
        question["reviewed"] = question["question_number"] in reviewed_cv
    return {"contexts": contexts["contexts"], "context_count": contexts["context_count"],
            "automatic_contexts": automatic_contexts,
            "opgaven": opgaven, "uitwerkbijlage": uitwerk, "correctievoorschrift": cv,
            "cv_aanvulling": {
                "snippets": supplement_snippets,
                "visually_merged_question_numbers": sorted(merged_numbers),
                "merge_failed_question_numbers": sorted(merge_failed_numbers),
            },
            "cv_aanvulling_document": supplement_document,
            "question_count": opgaven["question_count"]}


def _record_snippet_learning_feedback(
    exam_id: str,
    evidence: dict[str, Any],
    automatic_contexts: list[dict[str, Any]],
) -> bool:
    """Sla de contextreview inhoudsvrij op zodra de hele snippetstap is bevestigd."""
    if not (
        evidence.get("reviewed_all_questions")
        and evidence.get("reviewed_all_contexts")
        and evidence.get("reviewed_all_uitwerk")
        and evidence.get("reviewed_all_cv")
    ):
        return False
    source_hash = str(evidence.get("document_sha256") or "")
    if not source_hash:
        return False
    feedback = build_context_range_feedback(
        automatic_contexts, evidence.get("contexts", [])
    )
    if not feedback:
        return False
    return _record_learning_feedback_if_changed(
        exam_id, "fragment_review", source_hash,
        feedback["automatic"], feedback["accepted"], feedback["summary"],
    )


@app.post("/api/exams/{exam_id}/snippets/review")
def save_snippets_review(exam_id: str, payload: dict):
    """Bewaar contextbereiken en de visuele controle van alle vraagfragmenten."""
    result = get_snippets(exam_id)
    expected_questions = {item["question_number"] for item in result["opgaven"]["questions"]}
    reviewed_questions = payload.get("reviewed_question_numbers")
    if not isinstance(reviewed_questions, list) or any(not isinstance(n, int) for n in reviewed_questions):
        raise HTTPException(422, "De gecontroleerde vraagfragmenten ontbreken.")
    reviewed_set = set(reviewed_questions)
    if len(reviewed_set) != len(reviewed_questions):
        raise HTTPException(422, "Een vraagfragment is dubbel aangevinkt.")
    if not reviewed_set.issubset(expected_questions):
        raise HTTPException(422, "Een gecontroleerd vraagnummer hoort niet bij dit examen.")
    expected_uitwerk = {item["question_number"] for item in result["uitwerkbijlage"]["questions"]}
    expected_cv = {item["question_number"] for item in result["correctievoorschrift"]["questions"]}
    reviewed_uitwerk = payload.get("reviewed_uitwerk_numbers", [])
    reviewed_cv = payload.get("reviewed_cv_numbers", [])
    if (not isinstance(reviewed_uitwerk, list) or any(not isinstance(n, int) for n in reviewed_uitwerk) or
            len(set(reviewed_uitwerk)) != len(reviewed_uitwerk) or
            not set(reviewed_uitwerk).issubset(expected_uitwerk)):
        raise HTTPException(422, "De gecontroleerde uitwerkbijlagefragmenten zijn ongeldig.")
    if (not isinstance(reviewed_cv, list) or any(not isinstance(n, int) for n in reviewed_cv) or
            len(set(reviewed_cv)) != len(reviewed_cv) or
            not set(reviewed_cv).issubset(expected_cv)):
        raise HTTPException(422, "De gecontroleerde CV-fragmenten zijn ongeldig.")
    # Handmatige opslag zonder contexten vereist expliciete bevestiging.
    # Alleen de automatische conceptopslag mag deze keuze nog open laten.
    if (not result["contexts"] and not payload.get("confirmed_no_contexts")
            and not payload.get("draft")):
        raise HTTPException(422, "Er zijn geen contextvoorstellen. Bevestig na visuele controle dat er geen afzonderlijke contexten gekoppeld hoeven te worden.")
    try:
        context_review = validate_context_review(
            {"contexts": payload.get("contexts", [])},
            {item["id"] for item in result["contexts"]}, expected_questions)
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    # De titel is brondata uit stap 3, nooit invoer uit de snippetreview.
    canonical_titles = {
        str(item["id"]): str(item.get("title") or "").strip()
        for item in result["contexts"]
    }
    for context in context_review["contexts"]:
        context["title"] = canonical_titles.get(str(context["id"]), "")
    evidence = {**context_review,
                "confirmed_no_contexts": bool(payload.get("confirmed_no_contexts")),
                "reviewed_question_numbers": sorted(reviewed_set),
                "expected_question_numbers": sorted(expected_questions),
                "reviewed_all_questions": reviewed_set == expected_questions,
                "reviewed_uitwerk_numbers": sorted(set(reviewed_uitwerk)),
                "expected_uitwerk_numbers": sorted(expected_uitwerk),
                "reviewed_all_uitwerk": set(reviewed_uitwerk) == expected_uitwerk,
                "reviewed_cv_numbers": sorted(set(reviewed_cv)),
                "expected_cv_numbers": sorted(expected_cv),
                "reviewed_all_cv": set(reviewed_cv) == expected_cv,
                "document_sha256": result["opgaven"]["document"]["sha256"]}
    # De snippetset kan groot zijn en wordt automatisch opgeslagen. Een
    # identieke late request mag de afgeronde stap niet opnieuw openen.
    STORE.save_step_draft_preserving_identical_complete(
        exam_id, "snippets", evidence, identity_fields=tuple(evidence.keys())
    )
    # Een niet-conceptreview wordt direct vastgelegd. De afzonderlijke
    # afrondactie roept dezelfde idempotente helper aan voor het geval de laatste
    # browsersave nog als concept was verzonden.
    if not payload.get("draft"):
        _record_snippet_learning_feedback(
            exam_id, evidence, result.get("automatic_contexts", [])
        )
    return {"ok": True, **evidence,
            "complete": (evidence["reviewed_all_questions"] and evidence["reviewed_all_contexts"]
                         and evidence["reviewed_all_uitwerk"] and evidence["reviewed_all_cv"]
                         and (bool(result["contexts"]) or evidence["confirmed_no_contexts"]))}




@app.get("/api/exams/{exam_id}/learning-profile")
def get_learning_profile(exam_id: str):
    """Toon transparant wat de detectie uit eerdere reviews heeft geleerd."""
    if not STORE.get_exam(exam_id):
        raise HTTPException(404, "Examen niet gevonden.")
    all_feedback = latest_feedback_snapshots(STORE.list_fragment_feedback())
    examples = []
    for record in all_feedback:
        if not record["stage"].startswith("question_starts:"):
            continue
        for example in record["accepted"].get("examples", []):
            examples.append({
                **example,
                "exam_id": record.get("exam_id"),
            })
    profile = build_learning_profile(examples)
    boundary_profile = build_boundary_learning_profile(all_feedback)
    context_profile = build_context_learning_profile(all_feedback)
    return {
        **profile,
        "fragment_boundaries": boundary_profile,
        "context_groups": context_profile,
        "learning_policy": {
            "automatic_approval": False,
            "minimum_examples_per_feature": profile["minimum_examples"],
            "minimum_independent_exams_per_feature": profile["minimum_independent_exams"],
            "description": (
                "Vraagstartfeedback beïnvloedt uitsluitend de rangschikking van "
                "detectievoorstellen en vereist minimaal vijf voorbeelden uit drie "
                "onafhankelijke examens per kenmerk. Fragmentgrensfeedback kan "
                "voorlopige grenzen aanpassen na minimaal vijf correcties uit drie "
                "onafhankelijke examens. Geen enkele vraagstart of fragmentgrens wordt "
                "automatisch definitief goedgekeurd; opgeslagen docentbeslissingen "
                "blijven altijd leidend."
            ),
        },
    }


@app.get("/api/exams/{exam_id}/fragment-learning-status")
def fragment_learning_status(exam_id: str):
    """Expose counts of approved examples, not raw learner data."""
    if not STORE.get_exam(exam_id):
        raise HTTPException(404, "Examen niet gevonden.")
    records = latest_feedback_snapshots(STORE.list_fragment_feedback())
    question_examples = sum(
        len(record["accepted"].get("examples", []))
        for record in records if record["stage"].startswith("question_starts:")
    )
    boundary_examples = sum(
        len(record["accepted"].get("examples", []))
        for record in records if record["stage"].startswith("fragment_boundaries:")
    )
    context_examples = sum(
        len(record["summary"].get("context_range_changes", []))
        for record in records if record["stage"] == "fragment_review"
    )
    return {
        "examples": question_examples + boundary_examples + context_examples,
        "question_start_examples": question_examples,
        "fragment_boundary_examples": boundary_examples,
        "context_group_examples": context_examples,
        "learning_active": bool(question_examples or boundary_examples or context_examples),
        "automatic_approval": False,
        "message": (
            "Gecontroleerde correcties worden gebruikt om nieuwe detectievoorstellen "
            "te verbeteren. Een detectie wordt nooit automatisch goedgekeurd."
        ),
    }


def _pdf_y_to_stitched_row(page_info: dict[str, Any], pdf_y: float) -> float:
    """Map een bron-PDF-y-coördinaat naar de gebruikte lange afbeelding."""
    render_width = max(1.0, float(page_info.get("render_width", 1)))
    source_width = max(1.0, float(page_info.get("source_width", 1)))
    crop = page_info.get("crop_pixels", [0, 0, 0, 0])
    source_row = float(pdf_y) * (render_width / source_width) - float(crop[1])
    if page_info.get("cv_cleaned"):
        source_row = _map_cv_source_row_to_cleaned(
            page_info.get("row_map", []), source_row
        )
    resize = float(page_info.get("stitched_width", render_width)) / render_width
    return float(page_info.get("top", 0)) + float(source_row) * resize


def _selection_image_page_offsets(
    stitched_path: Path,
    metadata: dict[str, Any],
    selection: dict[str, Any],
) -> dict[int, dict[str, float]]:
    """Reproduceer exact de paginapositie binnen één opgeslagen vraaguitsnede."""
    selection_top = max(0, int(selection.get("top", 0)))
    selection_bottom = max(selection_top + 1, int(selection.get("bottom", selection_top + 1)))
    offsets: dict[int, dict[str, float]] = {}
    cursor = 0
    with Image.open(stitched_path) as stitched:
        for info in metadata.get("pages", []):
            page_top = int(info.get("top", 0))
            page_bottom = int(info.get("bottom", 0))
            overlap_top = max(selection_top, page_top)
            overlap_bottom = min(selection_bottom, page_bottom)
            if overlap_bottom <= overlap_top:
                continue
            piece = stitched.crop((0, overlap_top, stitched.width, overlap_bottom))
            if overlap_bottom >= page_bottom:
                trimmed, _removed = trim_bottom_whitespace(piece)
                piece.close()
                piece_height = trimmed.height
                trimmed.close()
            else:
                piece_height = piece.height
                piece.close()
            if piece_height <= 0:
                continue
            offsets[int(info["page_number"])] = {
                "offset": float(cursor),
                "overlap_top": float(overlap_top),
                "overlap_bottom": float(overlap_bottom),
                "height": float(piece_height),
            }
            cursor += piece_height
    return offsets


def _selection_pdf_text_lines(
    source_path: Path,
    stitched_path: Path,
    metadata: dict[str, Any],
    selection: dict[str, Any],
) -> list[dict[str, Any]]:
    """Lees tekstregels met hun exacte y-positie in de definitieve vraaguitsnede."""
    offsets = _selection_image_page_offsets(stitched_path, metadata, selection)
    if not offsets:
        return []
    selection_top = float(selection.get("top", 0))
    selection_bottom = float(selection.get("bottom", 0))
    result: list[dict[str, Any]] = []
    with fitz.open(source_path) as pdf:
        for info in metadata.get("pages", []):
            page_number = int(info["page_number"])
            page_offset = offsets.get(page_number)
            if not page_offset or not 1 <= page_number <= pdf.page_count:
                continue
            page = pdf[page_number - 1]
            for block in page.get_text("dict").get("blocks", []):
                for line in block.get("lines", []):
                    spans = line.get("spans", [])
                    line_text = "".join(
                        str(span.get("text", "")) for span in spans
                    ).strip()
                    bbox = line.get("bbox")
                    if not line_text or not bbox or len(bbox) != 4:
                        continue
                    stitched_top = _pdf_y_to_stitched_row(info, float(bbox[1]))
                    stitched_bottom = _pdf_y_to_stitched_row(info, float(bbox[3]))
                    if stitched_bottom < selection_top or stitched_top > selection_bottom:
                        continue
                    image_top = (
                        float(page_offset["offset"])
                        + stitched_top - float(page_offset["overlap_top"])
                    )
                    image_bottom = (
                        float(page_offset["offset"])
                        + stitched_bottom - float(page_offset["overlap_top"])
                    )
                    lower = float(page_offset["offset"])
                    upper = lower + float(page_offset["height"])
                    image_top = max(lower, min(upper, image_top))
                    image_bottom = max(lower, min(upper, image_bottom))
                    if image_bottom <= image_top:
                        continue
                    result.append({
                        "text": line_text,
                        "page_number": page_number,
                        "image_top": round(image_top),
                        "image_bottom": round(image_bottom),
                    })
    result.sort(key=lambda item: (item["image_top"], item["page_number"]))
    return result


def _apply_cv_comment_image_replacements(
    exam_id: str,
    cv_questions: list[dict[str, Any]],
    supplement_fragments: list[dict[str, Any]],
) -> tuple[set[int], set[int]]:
    """Maak voor expliciete commentaarvervangingen één definitieve CV-afbeelding.

    De bron-PDF's en originele fragment-PNG's blijven ongewijzigd. De nieuwe
    PNG bestaat uit het oorspronkelijke CV vóór de Opmerking(en)-kop, gevolgd
    door het nieuwe opmerkingenblok uit de aanvulling. Alleen als beide
    tekstposities exact uit de goedgekeurde pixelselecties zijn af te leiden,
    wordt de samengestelde afbeelding gebruikt.
    """
    replacement_fragments = [
        item for item in supplement_fragments
        if item.get("reviewed") and item.get("action") == "vervangen"
    ]
    attempted = {
        int(number)
        for fragment in replacement_fragments
        if extract_replacement_comments(fragment.get("extracted_text", "")) is not None
        for number in fragment.get("question_numbers", [])
        if isinstance(number, int) and not isinstance(number, bool)
    }
    if not attempted:
        return set(), set()

    exam = STORE.get_exam(exam_id)
    if not exam:
        return set(), attempted
    try:
        cv_document = _document_for_type(exam, "correctievoorschrift")
        supplement_document = _document_for_type(exam, "aanvulling_correctievoorschrift")
    except HTTPException:
        return set(), attempted

    cv_source = DATA / cv_document["relative_path"]
    supplement_source = DATA / supplement_document["relative_path"]
    if (
        not cv_source.is_file()
        or not supplement_source.is_file()
        or STORE.sha256(cv_source) != cv_document["sha256"]
        or STORE.sha256(supplement_source) != supplement_document["sha256"]
    ):
        return set(), attempted

    cv_evidence = exam.get("steps", {}).get("cv_fragments", {}).get("evidence", {})
    supplement_evidence = exam.get("steps", {}).get("supplement_fragments", {}).get("evidence", {})
    cv_selections = {
        str(item.get("id")): item
        for item in cv_evidence.get("stitched_selections", [])
        if item.get("type") == "vraag"
    }
    supplement_selections = {
        str(item.get("id")): item
        for item in supplement_evidence.get("stitched_selections", [])
        if item.get("type") == "vraag"
    }
    if not cv_selections or not supplement_selections:
        return set(), attempted

    cv_stitched = DATA / "exams" / exam_id / "derived" / "correctievoorschrift_stitched" / "exam-long.png"
    supplement_stitched = DATA / "exams" / exam_id / "derived" / "aanvulling_correctievoorschrift_stitched" / "exam-long.png"
    cv_start, cv_end, cv_start_y = _stitched_page_selection(cv_source, "correctievoorschrift")
    supplement_start, supplement_end, supplement_start_y = _stitched_page_selection(
        supplement_source, "aanvulling_correctievoorschrift"
    )
    try:
        cv_metadata = _load_or_build_stitched_exam(
            cv_source, cv_stitched, cv_document["sha256"],
            start_page=cv_start, end_page=cv_end, start_y=cv_start_y, clean_cv=True,
        )
        supplement_metadata = _load_or_build_stitched_exam(
            supplement_source, supplement_stitched, supplement_document["sha256"],
            start_page=supplement_start, end_page=supplement_end,
            start_y=supplement_start_y, clean_cv=False,
        )
    except (OSError, ValueError, RuntimeError, fitz.FileDataError):
        return set(), attempted

    cv_by_number = {
        int(item.get("question_number")): item
        for item in cv_questions
        if isinstance(item.get("question_number"), int)
    }
    cv_image_dir = DATA / "exams" / exam_id / "derived" / "correctievoorschrift_fragments"
    supplement_image_dir = DATA / "exams" / exam_id / "derived" / "aanvulling_correctievoorschrift_fragments"
    merged: set[int] = set()

    for fragment in replacement_fragments:
        supplement_id = str(fragment.get("selection_id") or "")
        supplement_selection = supplement_selections.get(supplement_id)
        supplement_segments = fragment.get("segments", [])
        supplement_text = str(fragment.get("extracted_text") or "")
        if (
            not supplement_selection
            or len(supplement_segments) != 1
            or not extract_replacement_comments(supplement_text)
        ):
            continue
        supplement_filename = str(supplement_segments[0].get("filename") or "")
        supplement_image_path = supplement_image_dir / supplement_filename
        if not supplement_filename or not supplement_image_path.is_file():
            continue
        supplement_lines = _selection_pdf_text_lines(
            supplement_source, supplement_stitched, supplement_metadata,
            supplement_selection,
        )
        replacement_span = replacement_comment_line_span(
            [item["text"] for item in supplement_lines]
        )
        if replacement_span is None:
            continue
        new_start_y = int(supplement_lines[replacement_span[0]]["image_top"]) - 4
        new_end_y = int(supplement_lines[replacement_span[1]]["image_bottom"]) + 6

        for raw_number in fragment.get("question_numbers", []):
            if not isinstance(raw_number, int) or raw_number in merged:
                continue
            question = cv_by_number.get(raw_number)
            if not question or not replace_cv_comment_block(
                question.get("extracted_text", ""), supplement_text
            ):
                continue
            cv_selection = cv_selections.get(str(question.get("selection_id") or ""))
            cv_segments = question.get("segments", [])
            if not cv_selection or len(cv_segments) != 1:
                continue
            original_filename = str(cv_segments[0].get("filename") or "")
            original_image_path = cv_image_dir / original_filename
            if not original_filename or not original_image_path.is_file():
                continue
            original_lines = _selection_pdf_text_lines(
                cv_source, cv_stitched, cv_metadata, cv_selection
            )
            old_heading_index = last_comment_heading_line_index(
                [item["text"] for item in original_lines]
            )
            if old_heading_index is None:
                continue
            old_cut_y = int(original_lines[old_heading_index]["image_top"]) - 4

            digest_payload = {
                "question": raw_number,
                "cv_sha256": cv_document["sha256"],
                "supplement_sha256": supplement_document["sha256"],
                "cv_selection": question.get("selection_id"),
                "supplement_selection": supplement_id,
                "old_cut_y": old_cut_y,
                "new_start_y": new_start_y,
                "new_end_y": new_end_y,
            }
            digest = hashlib.sha256(json.dumps(
                digest_payload, sort_keys=True, separators=(",", ":")
            ).encode("utf-8")).hexdigest()[:16]
            output_filename = f"effective-cv-{raw_number:02d}-{digest}.png"
            output_path = cv_image_dir / output_filename
            if not output_path.is_file():
                composed = compose_replaced_comment_image(
                    str(original_image_path), str(supplement_image_path),
                    old_cut_y, new_start_y, new_end_y, str(output_path),
                )
                if not composed:
                    continue
            question["segments"] = [{
                "page_number": cv_segments[0].get("page_number"),
                "filename": output_filename,
                "url": f"/api/question-fragment-images/{exam_id}/correctievoorschrift/{output_filename}",
            }]
            question["replacement_image_composed"] = True
            merged.add(raw_number)

    return merged, attempted - merged


def _supplement_snippets_for_question(snippets: list[dict[str, Any]], question_number: int) -> list[dict[str, Any]]:
    """Koppel uitsluitend goedgekeurde CV-aanvullingssnippets aan één vraag.

    De snippetset uit stap 12 is de bron van waarheid voor de definitieve
    uitsneden. Antwoordherkenning bewaart daarnaast tekstuele fragmentgegevens,
    maar die hebben een andere datastructuur en mogen niet als afbeeldingen
    in de integrale eindcontrole worden verondersteld.
    """
    matched = []
    for snippet in snippets:
        numbers = snippet.get("question_numbers", [])
        if question_number not in numbers:
            continue
        matched.append({
            "selection_id": snippet.get("selection_id"),
            "action": snippet.get("action", "handmatig"),
            "urls": list(snippet.get("urls", [])),
        })
    return matched


@app.get("/api/exams/{exam_id}/final-review")
def get_final_review(exam_id: str):
    """Toon per vraag de volledige set gekoppelde bronnen en controlepunten."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    snippets = get_snippets(exam_id)
    analysis = exam["steps"].get("opgaven_analyse", {}).get("evidence", {}).get("questions", [])
    answers = exam["steps"].get("antwoorden", {}).get("evidence", {}).get("questions", [])
    relations = exam["steps"].get("relaties", {}).get("evidence", {}).get("questions", [])
    previous = exam["steps"].get("eindcontrole", {}).get("evidence", {}).get("questions", [])
    analysis_by = {item["question_number"]: item for item in analysis}
    answers_by = {item["question_number"]: item for item in answers}
    relations_by = {item["question_number"]: item for item in relations}
    previous_by = {item["question_number"]: item for item in previous}
    confirmed_score_overrides = _confirmed_score_overrides(exam)
    questions = []
    for question in snippets["opgaven"]["questions"]:
        number = question["question_number"]
        answer = answers_by.get(number, {})
        relation = relations_by.get(number, {})
        points = analysis_by.get(number, {}).get("max_points")
        score_override = confirmed_score_overrides.get(number)
        cv_points = (
            score_override["score_points"] if score_override
            else answer.get("cv_max_points")
        )
        questions.append({
            "question_number": number,
            "context": [item for item in snippets["contexts"]
                        if item["from_question"] <= number <= item["to_question"]],
            "opgaven": question.get("segments", []),
            "uitwerkbijlage": next((item.get("segments", []) for item in snippets["uitwerkbijlage"]["questions"]
                                    if item["question_number"] == number), []),
            "correctievoorschrift": next((item.get("segments", []) for item in snippets["correctievoorschrift"]["questions"]
                                          if item["question_number"] == number), []),
            "question_type": analysis_by.get(number, {}).get("question_type", "onbekend"),
            "options": analysis_by.get(number, {}).get("options", []),
            "max_points": points, "cv_max_points": cv_points,
            "points_match": (
                True if score_override else
                ((points == cv_points) if points is not None and cv_points is not None else None)
            ),
            "score_override": score_override,
            "points_reason": (
                f"Officiële scorecorrectie: altijd {score_override['score_points']} scorepunten toekennen."
                if score_override else answer.get("points_reason", "")
            ),
            "answer_kind": answer_kind_for_question_type(
                analysis_by.get(number, {}).get("question_type")
            ),
            # De definitieve afbeeldingen komen uit de beoordeelde snippetset.
            # Zo sluiten eindcontrole en publicatie exact aan op stap 12.
            "cv_aanvulling": _supplement_snippets_for_question(
                snippets.get("cv_aanvulling", {}).get("snippets", []), number
            ),
            "relation_note": relation.get("note", ""),
            "reviewed": previous_by.get(number, {}).get("reviewed", False),
            "resolution_note": previous_by.get(number, {}).get("resolution_note", ""),
        })
    workbook_documents = [
        document for document in exam.get("documents", [])
        if (
            exam.get("metadata", {}).get("document_types", {}).get(document["filename"]) == "uitwerkbijlage"
            or document.get("metadata", {}).get("document_type") == "uitwerkbijlage"
        )
    ]
    workbook_document = None
    if len(workbook_documents) == 1:
        document = workbook_documents[0]
        workbook_document = {
            "filename": document["filename"],
            "url": f"/api/exams/{exam_id}/documents/{document['id']}/file",
        }

    unverified_scores = [
        item["question_number"] for item in questions
        if item["points_match"] is None
    ]
    return {
        "question_count": len(questions),
        "questions": questions,
        "unverified_scores": unverified_scores,
        "uitwerkbijlage_document": workbook_document,
    }


@app.post("/api/exams/{exam_id}/final-review/review")
def save_final_review(exam_id: str, payload: dict):
    """Bewaar de integrale controle; scoreverschillen vragen een toelichting."""
    # Autosaves from the final-review screen must be cheap. Calling
    # get_final_review() here used to rebuild every context/question/CV image
    # on each POST, making ordinary note edits and navigation unnecessarily
    # slow. Validate against the already-persisted snippet review and the
    # lightweight score evidence instead.
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    snippet_evidence = exam["steps"].get("snippets", {}).get("evidence", {})
    expected_values = snippet_evidence.get("expected_question_numbers")
    if not isinstance(expected_values, list) or not expected_values:
        expected_values = exam["steps"].get("opgaven_fragments", {}).get("evidence", {}).get("expected_question_numbers", [])
    if not isinstance(expected_values, list) or not expected_values:
        previous_review = exam["steps"].get("eindcontrole", {}).get("evidence", {}).get("questions", [])
        expected_values = [item.get("question_number") for item in previous_review if isinstance(item, dict)]
    expected = {number for number in expected_values if isinstance(number, int) and number > 0}
    if not expected:
        raise HTTPException(409, "De vraaglijst voor de integrale eindcontrole ontbreekt. Rond eerst de snippetcontrole af.")

    analysis = exam["steps"].get("opgaven_analyse", {}).get("evidence", {}).get("questions", [])
    answers = exam["steps"].get("antwoorden", {}).get("evidence", {}).get("questions", [])
    analysis_by = {item.get("question_number"): item for item in analysis if isinstance(item, dict)}
    answers_by = {item.get("question_number"): item for item in answers if isinstance(item, dict)}
    confirmed_score_overrides = _confirmed_score_overrides(exam)
    mismatched_numbers = set()
    for number in expected:
        points = analysis_by.get(number, {}).get("max_points")
        override = confirmed_score_overrides.get(number)
        cv_points = (
            override["score_points"] if override
            else answers_by.get(number, {}).get("cv_max_points")
        )
        if (
            not override
            and points is not None
            and cv_points is not None
            and points != cv_points
        ):
            mismatched_numbers.add(number)

    questions = payload.get("questions")
    if not isinstance(questions, list):
        raise HTTPException(422, "De integrale vraagcontrole ontbreekt.")
    seen = set()
    cleaned = []
    for item in questions:
        number = item.get("question_number") if isinstance(item, dict) else None
        if not isinstance(number, int) or number not in expected or number in seen:
            raise HTTPException(422, "Een vraagnummer in de eindcontrole is ongeldig of dubbel.")
        seen.add(number)
        note = str(item.get("resolution_note", ""))[:2000]
        # Een lege toelichting is alleen toegestaan bij een automatische
        # conceptopslag. Een handmatige opslag of afronding moet de afwijking
        # inhoudelijk toelichten. De afwijking wordt uit de bewaarde score-
        # gegevens afgeleid; er hoeft geen afbeelding opnieuw te worden gebouwd.
        if number in mismatched_numbers and not note.strip() and not payload.get("draft"):
            raise HTTPException(422, f"Leg het verschil tussen de opgave- en CV-score bij vraag {number} vast.")
        cleaned.append({"question_number": number, "reviewed": bool(item.get("reviewed")),
                        "resolution_note": note})
    if seen != expected:
        raise HTTPException(422, "Controleer alle vragen in de integrale eindcontrole.")
    reviewed = sum(item["reviewed"] for item in cleaned)
    evidence = {"questions": cleaned, "reviewed_count": reviewed,
                "reviewed_all_questions": reviewed == len(cleaned)}
    # Voorkom dat een identieke autosave die na het afronden arriveert de
    # eindcontrole weer op 'pending' zet. Gewijzigde vraagnotities of inhoud
    # trekken de goedkeuring nog steeds in.
    STORE.save_step_draft_preserving_identical_complete(
        exam_id, "eindcontrole", evidence, identity_fields=tuple(evidence.keys())
    )
    unresolved = any(
        number in mismatched_numbers and
        not next(item for item in cleaned if item["question_number"] == number)["resolution_note"].strip()
        for number in expected
    )
    unverified_scores = sorted(
        number for number in expected
        if analysis_by.get(number, {}).get("max_points") is None
        or (
            confirmed_score_overrides.get(number, {}).get("score_points")
            if number in confirmed_score_overrides
            else answers_by.get(number, {}).get("cv_max_points")
        ) is None
    )
    return {"ok": True, **evidence,
            "unverified_scores": unverified_scores,
            "complete": evidence["reviewed_all_questions"] and not unresolved and not unverified_scores}


@app.post("/api/exams/{exam_id}/final-review/automatic-complete")
def complete_final_review_automatically(exam_id: str):
    """Rond de integrale broncontrole automatisch af met uitzonderingen uit stap 14."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")

    result = get_final_review(exam_id)
    relations = exam.get("steps", {}).get("relaties", {}).get("evidence", {}).get("questions", [])
    relations_by_number = {
        item.get("question_number"): item
        for item in relations if isinstance(item, dict)
    }
    questions = []
    for item in result.get("questions", []):
        number = item["question_number"]
        relation_note = str(relations_by_number.get(number, {}).get("note", "") or "").strip()
        prior_note = str(item.get("resolution_note", "") or "").strip()
        questions.append({
            "question_number": number,
            "reviewed": True,
            "resolution_note": relation_note or prior_note,
        })

    saved = save_final_review(exam_id, {"questions": questions})
    if not saved.get("complete"):
        missing = saved.get("unverified_scores", [])
        if missing:
            raise HTTPException(
                422,
                "De maximumscorevergelijking ontbreekt nog bij vraag/vraagvragen: "
                + ", ".join(map(str, missing))
                + ". Herstel de CV-fragmenten en voer de automatische scoreherkenning opnieuw uit."
            )
        raise HTTPException(422, "De automatische eindcontrole kon niet volledig worden afgerond.")

    # save_final_review() returns the persisted question list and
    # reviewed_count; it does not expose a separate question_count field.
    # Derive the response count from the saved evidence, falling back to the
    # validated payload for compatibility with older/custom storage adapters.
    saved_questions = saved.get("questions")
    question_count = (
        len(saved_questions)
        if isinstance(saved_questions, list)
        else len(questions)
    )

    completed = complete_step(
        exam_id, "eindcontrole",
        {"reviewed": True, "reviewed_all_questions": True},
    )
    return {
        "ok": True,
        "complete": True,
        "question_count": question_count,
        "workflow_changed": bool(completed.get("changed")),
    }


def _rebuild_selected_context_image(exam_id: str, filename: str) -> Path | None:
    """Bouw een ontbrekende contextcrop opnieuw op uit goedgekeurde fragmentgrenzen.

    Alleen de automatisch genummerde context-PNG's uit stap 3 komen hiervoor
    in aanmerking. De opgeslagen selectie moet aantoonbaar bij de huidige
    stitched afbeelding horen; bij verouderde grenzen wordt niets gegokt.
    """
    match = re.fullmatch(r"selected-context-(\d{2,})\.png", filename)
    if not match:
        return None
    exam = STORE.get_exam(exam_id)
    if not exam:
        return None
    fragment_evidence = exam.get("steps", {}).get("opgaven_fragments", {}).get("evidence", {})
    selections = [
        item for item in fragment_evidence.get("stitched_selections", [])
        if isinstance(item, dict) and item.get("type") == "context"
    ]
    selection_index = int(match.group(1)) - 1
    if selection_index < 0 or selection_index >= len(selections):
        return None
    selection = selections[selection_index]

    opgaven_doc = _document_for_type(exam, "opgaven")
    source = (DATA / str(opgaven_doc.get("relative_path") or "")).resolve()
    data_root = DATA.resolve()
    if data_root not in source.parents or not source.is_file():
        raise HTTPException(409, "Het oorspronkelijke opgavendocument ontbreekt; de contextafbeelding kan niet worden hersteld.")
    if STORE.sha256(source) != str(opgaven_doc.get("sha256") or ""):
        raise HTTPException(409, "Het oorspronkelijke opgavendocument is gewijzigd; de contextafbeelding wordt niet opnieuw opgebouwd.")

    stitched_path = DATA / "exams" / exam_id / "derived" / "opgaven_stitched" / "exam-long.png"
    try:
        _load_or_build_stitched_exam(source, stitched_path, opgaven_doc["sha256"])
    except (OSError, ValueError, RuntimeError) as exc:
        raise HTTPException(409, f"De lange examenafbeelding kon niet worden hersteld: {exc}") from exc
    if not _stitched_selection_matches_image(fragment_evidence, stitched_path):
        raise HTTPException(
            409,
            "De opgeslagen contextgrenzen horen bij een oudere versie van de lange examenafbeelding. "
            "Controleer de fragmentgrenzen opnieuw in stap 3 en sla ze op."
        )

    try:
        top = int(selection["top"])
        bottom = int(selection["bottom"])
    except (KeyError, TypeError, ValueError) as exc:
        raise HTTPException(409, "De opgeslagen contextgrenzen zijn onvolledig; de afbeelding kan niet worden hersteld.") from exc

    target = DATA / "exams" / exam_id / "derived" / "contexts" / filename
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(f".{target.stem}.{uuid.uuid4().hex}.tmp")
    try:
        with Image.open(stitched_path) as stitched_image:
            top = max(0, min(stitched_image.height, top))
            bottom = max(top + 1, min(stitched_image.height, bottom))
            crop = stitched_image.crop((0, top, stitched_image.width, bottom))
            try:
                crop.save(temporary, format="PNG", optimize=True)
            finally:
                crop.close()
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return target


@app.get("/api/context-images/{exam_id}/{filename}")
def context_image(exam_id: str, filename: str):
    """Serveer context-PNG's en herstel een ontbrekende selectie uit opgeslagen bewijs."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+\.png", filename):
        raise HTTPException(400, "Ongeldige bestandsnaam.")
    if not re.fullmatch(r"[a-f0-9]{12,32}", exam_id) or not STORE.get_exam(exam_id):
        raise HTTPException(404, "Examen niet gevonden.")
    path = DATA / "exams" / exam_id / "derived" / "contexts" / filename
    if not path.is_file():
        _rebuild_selected_context_image(exam_id, filename)
    if not path.is_file():
        raise HTTPException(404, "Contextafbeelding niet gevonden.")
    return FileResponse(path, media_type="image/png", headers={"Cache-Control":"no-store"})



@app.delete("/api/exams/{exam_id}")
def delete_exam_workspace(exam_id: str):
    """Verwijder één volledige, niet-gepubliceerde examenwerkruimte.

    De database verwijdert via foreign-key-cascades ook documenten,
    workflowstappen, publicatiehistorie en opgeslagen leerfeedback.
    Daarna wordt uitsluitend de map met exact hetzelfde gevalideerde
    examen-ID opgeruimd. Gepubliceerde examens zijn bewust beschermd.
    """
    if not re.fullmatch(r"[a-f0-9]{12}", exam_id):
        raise HTTPException(404, "Examen niet gevonden.")

    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    if exam.get("published"):
        raise HTTPException(409, "Een gepubliceerd examen kan niet vanuit de bibliotheek worden verwijderd.")

    # Bewaar het verwachte pad en controleer de canonieke locatie vóór
    # verwijdering. Een ID uit een API-aanroep mag nooit buiten DATA/exams
    # kunnen wijzen, ook niet wanneer de database onverwachte gegevens bevat.
    exams_root = (DATA / "exams").resolve()
    exam_dir = (exams_root / exam_id).resolve()
    if exam_dir.parent != exams_root:
        raise HTTPException(400, "Ongeldige examenwerkmap.")

    # Eerst de relationele gegevens verwijderen. De Store gebruikt één
    # SQLite-transactie en ON DELETE CASCADE voor alle afhankelijke records.
    STORE.delete_exam(exam_id)

    # De werkmap bevat zowel bron-PDF's als afgeleide afbeeldingen en caches.
    # Bestaat de map niet (bijvoorbeeld bij een onvolledige oude import), dan
    # is dat geen reden om de bibliotheekverwijdering ongedaan te maken.
    try:
        shutil.rmtree(exam_dir, ignore_errors=False)
    except FileNotFoundError:
        pass
    except OSError as error:
        # De databaseverwijzing is al weg; meld expliciet dat alleen de
        # resterende bestanden handmatig moeten worden opgeruimd.
        raise HTTPException(
            500,
            "Werkruimte uit de bibliotheek verwijderd, maar de bestandenmap kon niet volledig worden opgeruimd."
        ) from error

    return {"ok": True, "deleted_exam_id": exam_id}


@app.delete("/api/exams/{exam_id}/documents/{document_id}")
def remove_imported_document(exam_id: str, document_id: int):
    """Remove a source PDF from phase 1; never permit unsafe workflow mutation."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    if exam.get("confirmed"):
        raise HTTPException(409, "Open eerst de documentmetadata opnieuw voordat u een bronbestand verwijdert.")
    if len(exam.get("documents", [])) <= 1:
        raise HTTPException(409, "Het laatste bronbestand kan niet worden verwijderd.")
    try:
        relative_path = STORE.remove_document(exam_id, document_id)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    source_path = (DATA / relative_path).resolve()
    exams_root = (DATA / "exams").resolve()
    # Resolve and validate the DB path before deleting, to prevent path traversal.
    if exams_root not in source_path.parents:
        raise HTTPException(500, "Bronpad valt buiten de examenopslag.")
    try:
        source_path.unlink(missing_ok=True)
    except OSError as error:
        raise HTTPException(500, "Documentrij verwijderd, maar bronbestand kon niet worden opgeruimd.") from error
    return {"ok": True, "removed_document_id": document_id}

@app.post("/api/exams/{exam_id}/metadata/draft")
def save_metadata_draft(exam_id: str, payload: dict):
    """Bewaar onvolledige metadata als concept zonder het examen te bevestigen.

    De docent kan de metadata in meerdere sessies invullen. Een leeg of nog
    onvolledig veld is daarom toegestaan; definitieve validatie gebeurt pas
    bij de afzonderlijke bevestigingsactie.
    """
    if not STORE.get_exam(exam_id):
        raise HTTPException(404, "Examen niet gevonden.")
    if not isinstance(payload, dict):
        raise HTTPException(422, "De metadata-invoer heeft een ongeldig formaat.")
    STORE.save_step_draft(exam_id, "metadata_draft", payload)
    return {"ok": True, "saved": True}


@app.post("/api/exams/{exam_id}/metadata/confirm")
def confirm_metadata(exam_id: str, payload: dict):
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    required = ("subject", "level", "year", "period")
    missing = [field for field in required if payload.get(field) in (None, "")]
    if missing:
        raise HTTPException(422, "Vul de verplichte metadata in: " + ", ".join(missing))
    # Documenttypen worden per bestand bevestigd; de app voorkomt dat een
    # suffixherkenning ongemerkt wordt overschreven of vergeten.
    types = payload.get("document_types", {})
    for doc in exam["documents"]:
        if doc["filename"] not in types or not types[doc["filename"]]:
            raise HTTPException(422, f"Bevestig het documenttype van {doc['filename']}.")
    metadata = {**{k: payload[k] for k in required}, "document_types": types}

    # De oorspronkelijke importmetadata bevat de automatische bestandsnaam-
    # suggesties. Vergelijk die één keer per bron-PDF met de bevestigde keuze;
    # namen en documentinhoud worden niet als leerdata opgeslagen.
    metadata_feedback = []
    for doc in exam.get("documents", []):
        suggested = doc.get("metadata", {}) or {}
        automatic = {
            "subject": suggested.get("subject"),
            "level": suggested.get("level"),
            "year": suggested.get("year"),
            "period": suggested.get("period"),
            "document_type": suggested.get("document_type"),
        }
        accepted = {
            "subject": metadata["subject"],
            "level": metadata["level"],
            "year": metadata["year"],
            "period": metadata["period"],
            "document_type": types[doc["filename"]],
        }
        changed_fields = [
            field for field in automatic
            if automatic.get(field) not in (None, "")
            and automatic.get(field) != accepted.get(field)
        ]
        metadata_feedback.append((
            str(doc.get("sha256") or ""),
            automatic,
            accepted,
            {"changed_fields": changed_fields, "reviewed_by_user": True},
        ))

    metadata_changed = STORE.confirm_metadata(exam_id, metadata)
    for source_hash, automatic, accepted, summary in metadata_feedback:
        if source_hash:
            _record_learning_feedback_if_changed(
                exam_id, "metadata", source_hash, automatic, accepted, summary
            )
    # Alleen een daadwerkelijke wijziging maakt de vervolggoedkeuringen
    # ongeldig. Het opnieuw openen en ongewijzigd bevestigen van metadata
    # laat eerder gecontroleerde stappen dus intact.
    if metadata_changed:
        STORE.invalidate_steps(exam_id, invalidate_dependents("metadata"))
    # Het concept is niet meer nodig zodra de definitieve metadata is bevestigd.
    STORE.invalidate_steps(exam_id, ["metadata_draft"])
    return {"ok": True, "metadata": metadata}


@app.post("/api/exams/{exam_id}/steps/{step_key}/complete")
def complete_step(exam_id: str, step_key: str, payload: dict):
    """Sla een stap pas op als alle voorgangers afgerond zijn en bewijs bestaat."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    if step_key not in STEP_BY_KEY:
        raise HTTPException(404, "Onbekende workflowstap.")
    if step_key == "publicatie":
        raise HTTPException(409, "Gebruik de afzonderlijke publicatieactie nadat de eindcontrole is afgerond.")
    completed = [key for key, value in exam["steps"].items() if value["status"] == "complete"]
    missing = unmet_requirements(step_key, completed)
    # Errata zijn optioneel. Wanneer er geen erratum-PDF is toegewezen, mag
    # de server de nieuwe stap als niet van toepassing behandelen; zodra er
    # wel een erratum is, blijft de bevestiging een harde voorwaarde.
    if not _has_document_type(exam, "erratum"):
        missing = [key for key in missing if key != "erratum"]
    # Zonder aanvullingsdocument zijn de twee documentverwerkingsstappen
    # expliciet niet van toepassing. De overige afhankelijkheden blijven gelden.
    if step_key == "cv_aanvulling":
        has_supplement_document = _has_document_type(exam, "aanvulling_correctievoorschrift")
        if not has_supplement_document:
            missing = [key for key in missing if key not in {"supplement_starts", "supplement_fragments"}]
    if step_key == "relaties":
        # Een document dat niet is geïmporteerd, kan geen openstaande
        # verwerkingsstap opleveren. Dit blijft ook gelden voor oudere examens
        # die vóór de automatische 'niet van toepassing'-afhandeling zijn
        # aangemaakt.
        document_types = exam["metadata"].get("document_types", {})
        has_workbook = (
            any(value == "uitwerkbijlage" for value in document_types.values()) or
            any(doc.get("metadata", {}).get("document_type") == "uitwerkbijlage"
                for doc in exam["documents"])
        )
        has_supplement = _has_document_type(exam, "aanvulling_correctievoorschrift")
        if not has_workbook:
            missing = [key for key in missing if key != "uitwerk_fragments"]
        if not has_supplement:
            missing = [key for key in missing if key != "cv_aanvulling"]
    if missing:
        raise HTTPException(409, {"message": "Eerdere stappen zijn nog niet afgerond.", "missing": missing})
    if not payload or not payload.get("reviewed"):
        raise HTTPException(422, "Een stap kan alleen worden afgerond met expliciet controlebewijs.")
    previous = exam["steps"].get(step_key, {}).get("evidence", {})
    if step_key in {"opgaven_starts", "uitwerk_starts", "cv_starts", "supplement_starts"}:
        if not payload.get("reviewed_all_pages") or not previous.get("candidates"):
            raise HTTPException(422, "Controleer alle pagina's en sla de vraagstarts eerst op.")
        accepted_numbers = [item["question_number"] for item in previous["candidates"]
                            if item.get("accepted") and not item.get("removed")]
        if not accepted_numbers:
            raise HTTPException(422, "Er moet ten minste één vraagstart zijn goedgekeurd.")
        if len(accepted_numbers) != len(set(accepted_numbers)):
            duplicates = sorted(number for number in set(accepted_numbers)
                                if accepted_numbers.count(number) > 1)
            raise HTTPException(422, "Los eerst de dubbele hoofdvraagstarts op: " + str(duplicates))
    # De vraaganalyse wordt als complete set opgeslagen. De docent bevestigt
    # de set met de afrondactie; reviewed=True wordt intern voor alle vragen
    # vastgelegd zodat geen administratieve vinkjes per vraag nodig zijn.
    if step_key == "opgaven_analyse":
        questions = previous.get("questions", [])
        if (not previous.get("reviewed_all_questions") or not questions
                or any(not item.get("reviewed") for item in questions)):
            raise HTTPException(422, "Controleer vraagtype, punten en antwoordopties voor iedere vraag.")
    # De visuele fragmentset wordt als één geheel goedgekeurd. De browser zet
    # de interne reviewed-markeringen bij de expliciete afrondactie; de gebruiker
    # hoeft niet ieder fragment afzonderlijk af te vinken.
    if step_key in {"opgaven_fragments", "uitwerk_fragments", "cv_fragments", "supplement_fragments"}:
        expected = set(previous.get("expected_question_numbers", []))
        reviewed_numbers = set(previous.get("reviewed_question_numbers", []))
        if (not previous.get("reviewed_all_questions") or not expected
                or reviewed_numbers != expected):
            raise HTTPException(422, "Controleer eerst alle vraagfragmenten en sla die controle op.")
    if step_key == "cv_aanvulling":
        # Een ontbrekende aanvulling is een geldige, expliciete uitkomst; een
        # aanwezige aanvulling moet per pagina zijn beoordeeld.
        has_supplement = _has_document_type(exam, "aanvulling_correctievoorschrift")
        if has_supplement and (not previous.get("reviewed_all_fragments") or
                               not previous.get("fragments")):
            raise HTTPException(422, "Beoordeel ieder fragment van de CV-aanvulling.")
        if not has_supplement and not payload.get("not_required"):
            raise HTTPException(422, "Bevestig dat er geen CV-aanvulling bij dit examen hoort.")
    if step_key == "antwoorden":
        questions = previous.get("questions", [])
        if not previous.get("reviewed_all_questions") or not questions:
            raise HTTPException(422, "Sla de complete antwoordset op voordat je doorgaat.")
    if step_key == "relaties":
        questions = previous.get("questions", [])
        if not previous.get("reviewed_all_questions") or not questions:
            raise HTTPException(422, "Voer eerst de automatische document- en vraagkoppelingen uit.")
        if previous.get("missing_cv"):
            raise HTTPException(422, "Er ontbreken correctievoorschriftvragen: " + str(previous["missing_cv"]))
        if previous.get("extra_cv"):
            raise HTTPException(422, "Er zijn CV-vragen zonder overeenkomstige opgave: " + str(previous["extra_cv"]))
        if previous.get("missing_answers"):
            raise HTTPException(422, "Er ontbreken antwoordrecords bij vraag/vraagvragen: " + str(previous["missing_answers"]))
        if previous.get("extra_answers"):
            raise HTTPException(422, "Er zijn antwoordrecords zonder overeenkomstige opgave: " + str(previous["extra_answers"]))
        # Bereken deze controle opnieuw uit de actuele bronstappen. Een oude
        # opgeslagen relatiesnapshot mag ontbrekende puntenscores niet verbergen.
        current_relations = get_relations(exam_id)
        if current_relations.get("unverified_scores"):
            numbers = [str(item["question_number"]) for item in current_relations["unverified_scores"]]
            raise HTTPException(
                422,
                "De maximumscorevergelijking ontbreekt nog bij vraag/vraagvragen: "
                + ", ".join(numbers)
                + ". Controleer de CV-fragmenten en laat de automatische CV-scoreherkenning opnieuw uitvoeren."
            )
        # Een scoreverschil is geen automatische fout: het kan bijvoorbeeld
        # ontstaan door een gewijzigde beoordelingsregel. Wel moet stap 11
        # vastleggen waarom de twee maximumscores bewust niet gelijk zijn.
        notes_by_number = {
            item["question_number"]: str(item.get("note", "")).strip()
            for item in questions
        }
        mismatches = previous.get("score_mismatches", [])
        unresolved = [
            str(item["question_number"]) for item in mismatches
            if not notes_by_number.get(item["question_number"])
        ]
        if unresolved:
            raise HTTPException(
                422,
                "Licht de afwijkende maximumscore toe bij vraag/vraagvragen: " + ", ".join(unresolved)
            )
    if step_key == "rubricering":
        questions = previous.get("questions", [])
        analysis = exam["steps"].get("opgaven_analyse", {}).get("evidence", {}).get("questions", [])
        expected = {
            int(item["question_number"]) for item in analysis
            if isinstance(item, dict) and isinstance(item.get("question_number"), int)
        }
        numbers = [
            item.get("question_number") for item in questions
            if isinstance(item, dict)
        ]
        if (not previous.get("reviewed_all_questions") or not expected
                or len(numbers) != len(expected) or set(numbers) != expected
                or any(not item.get("reviewed") for item in questions)):
            raise HTTPException(422, "Controleer bij iedere vraag de huidige én, waar vereist, toekomstige programmakoppeling.")
        metadata = exam.get("metadata", {})
        config = _load_rubricering_config(metadata.get("level", ""), metadata.get("year", 0))
        if not config:
            raise HTTPException(422, "De gecontroleerde rubriceringsbasis voor dit examenjaar ontbreekt.")
        if previous.get("rubricering_mode") != config["mode"]:
            raise HTTPException(409, "De rubriceringsbasis is gewijzigd; controleer de koppelingen opnieuw.")
        taxonomy = config["current"]
        validation_taxonomy = {**taxonomy, "themes": config["themes"]}
        for item in questions:
            error = _rubricering_assignment_error(item, validation_taxonomy)
            if error:
                raise HTTPException(422, f"Vraag {item.get('question_number')}: {error}")
            error = _current_programme_matches_error(item, validation_taxonomy)
            if error:
                raise HTTPException(422, f"Vraag {item.get('question_number')}: {error}")
        if config["future"]:
            if previous.get("future_programme_id") != config["future"].get("id"):
                raise HTTPException(409, "De bron van het nieuwe examenprogramma is gewijzigd; controleer de koppelingen opnieuw.")
            for item in questions:
                error = _future_programme_assignment_error(
                    item.get("future_programme"), config["future"]
                )
                if error:
                    raise HTTPException(422, f"Vraag {item.get('question_number')}: {error}")
    if step_key == "erratum":
        numbers = payload.get("excluded_question_numbers", [])
        expected = set(
            exam.get("steps", {}).get("opgaven_fragments", {}).get("evidence", {}).get("expected_question_numbers", [])
        )
        erratum_documents = [
            document for document in exam.get("documents", [])
            if exam.get("metadata", {}).get("document_types", {}).get(document["filename"]) == "erratum"
        ]
        if payload.get("not_required") is True:
            if erratum_documents:
                raise HTTPException(422, "Er is wel een erratum geüpload; verwerk dat document eerst.")
            if numbers:
                raise HTTPException(422, "Zonder erratum kunnen geen vragen worden uitgesloten.")
            payload["directives"] = []
            payload["score_overrides"] = []
        else:
            if len(erratum_documents) != 1:
                raise HTTPException(422, "Er moet precies één erratumdocument zijn toegewezen.")
            erratum_path = DATA / erratum_documents[0]["relative_path"]
            if (not erratum_path.is_file()
                    or STORE.sha256(erratum_path) != erratum_documents[0].get("sha256")
                    or payload.get("source_document_sha256") != erratum_documents[0].get("sha256")):
                raise HTTPException(409, "De bevestiging hoort niet bij het actuele erratumbronbestand.")
            # Herlees de bron op de server. Directive-payloads van de browser
            # worden nooit vertrouwd voor scorecorrecties of uitsluitingen.
            parsed_erratum = analyse_erratum_pdf(erratum_path)
            payload["directives"] = [
                item for item in parsed_erratum.get("directives", [])
                if item.get("question_number") in expected
            ]
            payload["score_overrides"] = [
                item for item in parsed_erratum.get("suggested_score_overrides", [])
                if item.get("question_number") in expected
                and item.get("award") == "always"
                and item.get("confidence") == "explicit"
                and isinstance(item.get("score_points"), int)
                and not isinstance(item.get("score_points"), bool)
                and 0 <= item.get("score_points") <= 20
            ]
            payload["source_filename"] = erratum_documents[0]["filename"]
        if (not isinstance(numbers, list)
                or any(not isinstance(number, int) or isinstance(number, bool) for number in numbers)
                or len(numbers) != len(set(numbers))
                or not set(numbers).issubset(expected)):
            raise HTTPException(422, "De uitgesloten vraagnummers moeten unieke, bestaande vragen uit het opgavenbestand zijn.")
        if not payload.get("reviewed"):
            raise HTTPException(422, "Bevestig de verwerking van het erratum.")
    if step_key == "snippets":
        if (not previous.get("reviewed_all_questions") or not previous.get("reviewed_all_contexts")
                or not previous.get("reviewed_all_uitwerk") or not previous.get("reviewed_all_cv")
                or not previous.get("expected_question_numbers")
                or (not previous.get("contexts") and not previous.get("confirmed_no_contexts"))):
            raise HTTPException(422, "Controleer alle vraag- en contextsnippets voordat je doorgaat.")
        # De browser kan de laatste autosave als concept verzenden en daarna
        # uitsluitend deze afrondactie uitvoeren. Leg de volledige bevestiging
        # daarom ook hier vast; identieke registraties worden samengevoegd.
        snippets_result = get_snippets(exam_id)
        _record_snippet_learning_feedback(
            exam_id, previous, snippets_result.get("automatic_contexts", [])
        )
    if step_key == "eindcontrole":
        questions = previous.get("questions", [])
        if not previous.get("reviewed_all_questions") or not questions or any(not item.get("reviewed") for item in questions):
            raise HTTPException(422, "Controleer alle vragen in de integrale eindcontrole.")
        # Conceptopslag mag een nog ontbrekende toelichting bewaren; definitief
        # afronden mag niet zolang een scoreverschil onverklaard blijft.
        # Gebruik de opgeslagen score-evidence: ook deze laatste knop hoeft
        # geen context-/vraag-/CV-afbeeldingen opnieuw te genereren.
        analysis = exam["steps"].get("opgaven_analyse", {}).get("evidence", {}).get("questions", [])
        answers = exam["steps"].get("antwoorden", {}).get("evidence", {}).get("questions", [])
        analysis_by = {item.get("question_number"): item for item in analysis if isinstance(item, dict)}
        answers_by = {item.get("question_number"): item for item in answers if isinstance(item, dict)}
        confirmed_score_overrides = _confirmed_score_overrides(exam)
        mismatched = {
            number for number in analysis_by.keys() & answers_by.keys()
            if analysis_by[number].get("max_points") is not None
            and (
                confirmed_score_overrides.get(number, {}).get("score_points")
                if number in confirmed_score_overrides
                else answers_by[number].get("cv_max_points")
            ) is not None
            and number not in confirmed_score_overrides
            and analysis_by[number].get("max_points") != answers_by[number].get("cv_max_points")
        }
        # De vraaglijst komt hier uit de opgeslagen eindcontrole; de lokale
        # variabele 'expected' wordt alleen in de snippetstap gebruikt.
        expected_question_numbers = {
            item["question_number"] for item in questions
            if isinstance(item, dict) and isinstance(item.get("question_number"), int)
        }
        unverified = sorted(
            number for number in expected_question_numbers
            if analysis_by.get(number, {}).get("max_points") is None
            or (
                confirmed_score_overrides.get(number, {}).get("score_points")
                if number in confirmed_score_overrides
                else answers_by.get(number, {}).get("cv_max_points")
            ) is None
        )
        if unverified:
            raise HTTPException(
                422,
                "De maximumscorevergelijking ontbreekt nog bij vraag/vraagvragen: "
                + ", ".join(map(str, unverified))
                + ". Herstel zo nodig de CV-fragmenten en voer de automatische CV-scoreherkenning opnieuw uit."
            )
        unresolved = [item["question_number"] for item in questions
                      if item["question_number"] in mismatched and not item.get("resolution_note", "").strip()]
        if unresolved:
            raise HTTPException(422, "Leg het scoreverschil nog toe bij vraag/vraagvragen: " + ", ".join(map(str, unresolved)))
    # Vergelijk de definitieve review met de goedgekeurde nulmeting die
    # bij het heropenen is opgeslagen. Alleen een echte inhoudelijke wijziging
    # maakt afhankelijke stappen opnieuw controleplichtig.
    # Vraagstartreviews worden pas als leervoorbeeld vastgelegd wanneer de
    # docent de volledige detectiestap expliciet afrondt. Autosaves leveren
    # dus geen dubbele of onvolledige trainingsvoorbeelden op.
    if step_key in {"opgaven_starts", "uitwerk_starts", "cv_starts", "supplement_starts"}:
        prior_status = exam["steps"].get(step_key, {}).get("status")
        reviewed_evidence = {**previous, **payload}
        if prior_status != "complete" and reviewed_evidence.get("reviewed"):
            document_type = {
                "opgaven_starts": "opgaven",
                "uitwerk_starts": "uitwerkbijlage",
                "cv_starts": "correctievoorschrift",
                "supplement_starts": "aanvulling_correctievoorschrift",
            }[step_key]
            document = _document_for_type(exam, document_type)
            source_path = DATA / document["relative_path"]
            with fitz.open(source_path) as reviewed_pdf:
                page_sizes = [
                    {"width": page.rect.width, "height": page.rect.height}
                    for page in reviewed_pdf
                ]
            examples = []
            for candidate in reviewed_evidence.get("candidates", []):
                page_index = int(candidate.get("page_index", -1))
                if not 0 <= page_index < len(page_sizes):
                    continue
                examples.append({
                    "accepted": bool(candidate.get("accepted")),
                    "features": question_start_features(candidate, page_sizes[page_index]),
                    "question_number": candidate.get("question_number"),
                    "source": candidate.get("source", "automatic"),
                })
            STORE.record_detection_examples(
                exam_id, f"question_starts:{document_type}",
                document["sha256"], examples,
            )

    # Bewaar ook handmatig gecorrigeerde fragmentgrenzen als numerieke
    # leervoorbeelden. De offset wordt berekend ten opzichte van de
    # oorspronkelijke vraagstart en de volgende vraag/pagina-eindgrens.
    # Alleen een expliciet afgeronde fragmentreview telt mee.
    if step_key in {"opgaven_fragments", "uitwerk_fragments", "cv_fragments"}:
        prior_status = exam["steps"].get(step_key, {}).get("status")
        fragment_evidence = {**previous, **payload}
        overrides = fragment_evidence.get("boundary_overrides", [])
        if prior_status != "complete" and fragment_evidence.get("reviewed_all_questions") and overrides:
            document_type = {
                "opgaven_fragments": "opgaven",
                "uitwerk_fragments": "uitwerkbijlage",
                "cv_fragments": "correctievoorschrift",
            }[step_key]
            document = _document_for_type(exam, document_type)
            starts_key = {
                "opgaven": "opgaven_starts",
                "uitwerkbijlage": "uitwerk_starts",
                "correctievoorschrift": "cv_starts",
            }[document_type]
            starts_evidence = exam["steps"].get(starts_key, {}).get("evidence", {})
            starts = sorted(
                [item for item in starts_evidence.get("candidates", [])
                 if item.get("accepted") and not item.get("removed")],
                key=lambda item: (item["page_index"], item["pdf_bbox"][1]),
            )
            start_by_number = {int(item["question_number"]): item for item in starts}
            source_path = DATA / document["relative_path"]
            with fitz.open(source_path) as boundary_pdf:
                page_heights = [float(page.rect.height) for page in boundary_pdf]
            boundary_examples = []
            for override in overrides:
                start = start_by_number.get(int(override["question_number"]))
                if not start:
                    continue
                start_index = starts.index(start)
                next_start = starts[start_index + 1] if start_index + 1 < len(starts) else None
                last_page = next_start["page_index"] if next_start else len(page_heights) - 1
                default_end = (
                    float(next_start["pdf_bbox"][1])
                    if next_start and next_start["page_index"] == last_page
                    else page_heights[last_page]
                )
                boundary_examples.append({
                    "question_number": int(override["question_number"]),
                    "start_offset": round(float(override["start_y"]) - float(start["pdf_bbox"][1]), 2),
                    "end_offset": round(float(override["end_y"]) - default_end, 2),
                })
            STORE.record_fragment_feedback(
                exam_id, f"fragment_boundaries:{document_type}", document["sha256"],
                {"automatic_boundary_reference": "question_start_and_next_question"},
                {"examples": boundary_examples},
                {"reviewed_boundary_count": len(boundary_examples), "reviewed_by_user": True},
            )

    changed = STORE.complete_step(exam_id, step_key, {**previous, **payload})
    if changed:
        STORE.invalidate_steps(exam_id, invalidate_dependents(step_key))
    return {"ok": True, "step": step_key, "changed": changed}


@app.post("/api/exams/{exam_id}/steps/{step_key}/reopen")
def reopen_step(exam_id: str, step_key: str):
    """Heropen een stap en vergelijk pas na afronding met de oude goedkeuring.

    Dit is de herstelroute wanneer een docent bijvoorbeeld een vraagstart wil
    verplaatsen. De huidige stap wordt een bewerkbaar concept; de bestaande
    vervolggoedkeuringen blijven voorlopig staan. Bij de nieuwe afronding
    vergelijkt de opslag de inhoud met de goedgekeurde nulmeting. Alleen bij
    een echte wijziging worden afhankelijke stappen opnieuw controleplichtig.
    """
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    if step_key not in STEP_BY_KEY:
        raise HTTPException(404, "Onbekende workflowstap.")
    if step_key == "publicatie":
        raise HTTPException(409, "Een gepubliceerde versie kan niet als verwerkingsstap worden heropend.")
    evidence = exam["steps"].get(step_key, {}).get("evidence", {})
    if step_key == "metadata":
        # Metadata heeft daarnaast een bevestigingsvlag op de examenrij.
        # De goedgekeurde metadata wordt als nulmeting bewaard; vervolgstappen
        # blijven geldig totdat de nieuwe metadata werkelijk anders blijkt.
        STORE.reopen_metadata(exam_id, exam.get("metadata", {}))
    else:
        # Bewaar zowel de conceptinvoer als de goedgekeurde nulmeting.
        # Pas bij opnieuw afronden vergelijken we beide versies en invalidëren
        # we uitsluitend de stappen die van een echte wijziging afhangen.
        STORE.reopen_step(exam_id, step_key, evidence)
    return {
        "ok": True,
        "reopened": step_key,
        "invalidated": [],
        "deferred_invalidation": True,
    }


@app.post("/api/exams/{exam_id}/steps/{step_key}/invalidate")
def invalidate_step(exam_id: str, step_key: str):
    """Maak een stap en haar afhankelijkheden expliciet opnieuw controleplichtig.

    In tegenstelling tot de normale heropenroute is dit een directe
    invalidatieactie. Eerder reviewbewijs blijft wel bewaard als concept.
    """
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    if step_key not in STEP_BY_KEY:
        raise HTTPException(404, "Onbekende workflowstap.")
    dependents = invalidate_dependents(step_key)
    STORE.invalidate_steps(exam_id, [step_key, *dependents])
    return {"ok": True, "invalidated": [step_key, *dependents]}



@app.post("/api/exams/{exam_id}/publish")
def publish_exam(exam_id: str):
    """Publiceer alleen wanneer de integrale eindcontrole volledig is afgerond."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    if exam["steps"].get("eindcontrole", {}).get("status") != "complete":
        raise HTTPException(409, "Rond eerst de integrale eindcontrole volledig af.")
    completed = [key for key, value in exam["steps"].items() if value["status"] == "complete"]
    missing = unmet_requirements("publicatie", completed)
    if missing:
        raise HTTPException(409, {"message":"Eerdere stappen zijn nog niet afgerond.","missing":missing})
    STORE.publish_exam(exam_id)
    return {"ok": True, "published": True}




@app.get("/api/exams/{exam_id}/publication-versions")
def get_publication_versions(exam_id: str):
    """Toon de bewaarde publicatieversies als read-only historie."""
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    versions = STORE.publication_versions(exam_id)
    return [{"version": item["version"], "published_at": item["published_at"]}
            for item in versions]


@app.post("/api/exams/{exam_id}/reopen-published")
def reopen_published_exam(exam_id: str):
    """Open een gepubliceerd examen opnieuw als gecontroleerde bewerkingsversie.

    De laatst gepubliceerde snapshot blijft in publication_versions staan.
    De inhoudelijke workflow-evidence wordt behouden, maar snippets, eindcontrole
    en publicatie worden opnieuw gecontroleerd. De docent kan daarna via de
    bestaande werkruimte de gewenste upstream stap opnieuw openen.
    """
    exam = STORE.get_exam(exam_id)
    if not exam:
        raise HTTPException(404, "Examen niet gevonden.")
    if not exam.get("published"):
        raise HTTPException(409, "Dit examen is niet momenteel gepubliceerd.")
    STORE.invalidate_steps(exam_id, ["snippets", "eindcontrole", "publicatie"])
    return {"ok": True, "reopened": True,
            "message": "Examen opnieuw geopend. De eerdere publicatie blijft bewaard."}


@app.get("/api/workflow")
def workflow():
    return [{"key": s.key, "title": s.title, "description": s.description, "requires": list(s.requires)} for s in WORKFLOW]


# ---------------------------------------------------------------------------
# Centrale leerbank: inspecteerbare samenvatting en export van reviewvoorbeelden
# ---------------------------------------------------------------------------
@app.get("/api/sync/status")
def github_sync_status():
    """Toon de synchronisatie-instellingen en de laatste uitvoer, nooit het token."""
    return get_github_sync_status(DATA)


@app.post("/api/sync/config")
def configure_github_sync(payload: dict):
    """Test de repository en sla het PAT uitsluitend in Windows Credential Manager op."""
    global STORE
    try:
        # Een nieuwe installatie kan de lokale lege SQLite-tabellen al hebben
        # aangemaakt voordat GitHub wordt ingesteld. Haal daarom na het opslaan
        # van de verbinding eerst de remote toestand op; start nooit blind een
        # upload vanaf een computer die nog geen synchronisatiebasis heeft.
        save_github_sync_configuration(
            DATA,
            payload.get("repository", "aadpors/biologie-in-ontwikkeling"),
            payload.get("token", ""),
            payload.get("branch", DEFAULT_BRANCH),
        )
        restore_result = restore_remote_data(DATA)
        if restore_result.get("restored"):
            # De eerste configuratie kan de lege database die Store bij
            # appstart heeft aangemaakt vervangen door een oudere remote
            # momentopname. Initialiseer Store opnieuw zodat schema- en
            # rubriceringsmigraties direct op die herstelde database lopen.
            STORE = Store(DATA)
        sync_status = get_github_sync_status(DATA)
        if sync_status.get("remote_data_status") == "unavailable":
            # De achtergrondtaak probeert eerst het herstel opnieuw. Zolang dat
            # niet lukt, blijft synchronise() door restore_blocked geblokkeerd.
            start_background_sync(DATA, STORE)
        return sync_status
    except GitHubSyncError as exc:
        raise HTTPException(422, str(exc)) from exc


@app.post("/api/sync/run")
def start_github_sync():
    """Vraag direct een synchronisatie aan; het uploadproces loopt op de achtergrond."""
    try:
        return run_github_sync_now(DATA, STORE)
    except GitHubSyncError as exc:
        raise HTTPException(409, str(exc)) from exc


# De oude export-API blijft beschikbaar voor compatibiliteit en regressietests.
# De gebruikersknop is verwijderd: de synchronisatie gebruikt deze helper
# rechtstreeks en draait automatisch na een bevestigde workflowstap.
@app.get("/api/learning/overview")
def learning_overview():
    records = STORE.list_fragment_feedback()
    stages: dict[str, dict[str, int]] = {}
    for record in records:
        stage = str(record.get("stage", "unknown"))
        bucket = stages.setdefault(stage, {"records": 0, "examples": 0})
        bucket["records"] += 1
        examples = record.get("accepted", {}).get("examples", [])
        if isinstance(examples, list):
            bucket["examples"] += len(examples)
    return {
        "schema_version": "1.0",
        "feedback_records": len(records),
        "stages": stages,
        "policy": {
            "teacher_decisions_remain_authoritative": True,
            "automatic_approval": False,
            "training_from_unreviewed_data": False,
        },
    }


@app.get("/api/learning/export")
def export_learning_data():
    from .learning_diagnostics import build_exam_learning_dataset
    exams = [
        exam for row in STORE.list_exams()
        if (exam := STORE.get_exam(row["id"])) is not None
    ]
    return build_exam_learning_dataset(exams, STORE.list_fragment_feedback())


@app.post("/api/learning/analyse")
def create_manual_learning_analysis():
    """Maak op expliciet verzoek een privacybewust analysepakket voor menselijke review."""
    from .learning_diagnostics import (
        build_exam_learning_dataset,
        build_manual_analysis_package,
        summarize_workflow_decisions,
    )

    exams = [
        exam for row in STORE.list_exams()
        if (exam := STORE.get_exam(row["id"])) is not None
    ]
    analysis_dir = DATA / "learning-analysis"
    analysis_dir.mkdir(parents=True, exist_ok=True)

    # Laad het vorige rapport vóór de backfill. De cache bevat voor elk
    # document de exacte invoerhandtekening van de voltooide visuele analyse.
    previous_visual_audit = None
    previous_reports = sorted(
        analysis_dir.glob("analysis-*.json"),
        key=lambda item: item.name,
        reverse=True,
    )
    if previous_reports:
        try:
            previous_package = json.loads(
                previous_reports[0].read_text(encoding="utf-8")
            )
            previous_visual_audit = previous_package.get("visual_boundary_audit")
        except (OSError, UnicodeDecodeError, ValueError, TypeError):
            logging.getLogger("examenverwerker.learning").warning(
                "Vorige visuele analysecache kon niet worden gelezen; alle afbeeldingen worden opnieuw gecontroleerd."
            )

    boundary_feedback_backfill = _backfill_manual_fragment_learning(
        exams, previous_audit=previous_visual_audit
    )
    records = STORE.list_fragment_feedback()
    dataset = build_exam_learning_dataset(exams, records)
    completed_step_counts: dict[str, int] = {}
    for exam in dataset.get("exams", []):
        for step_key, step in (exam.get("steps") or {}).items():
            if step.get("status") == "complete":
                completed_step_counts[step_key] = (
                    completed_step_counts.get(step_key, 0) + 1
                )
    workflow_step_coverage = {
        "exam_count": dataset.get("exam_count", 0),
        "reviewed_exam_count": dataset.get("reviewed_exam_count", 0),
        "holdout_candidate_count": dataset.get("holdout_candidate_count", 0),
        "completed_step_exam_counts": dict(sorted(completed_step_counts.items())),
    }
    workflow_decision_patterns = summarize_workflow_decisions(dataset)
    # Gebruik één tijdstempel voor het rapport en alle bijbehorende overlaybestanden.
    # Daardoor kan synchronisatie precies de assets van de drie bewaarde rapporten meenemen.
    generated_now = datetime.now(timezone.utc)
    analysis_stamp = generated_now.strftime("%Y%m%dT%H%M%S%fZ")
    generated_at = generated_now.isoformat()

    package = build_manual_analysis_package(
        records,
        app_version=__version__,
        generated_at=generated_at,
        workflow_step_coverage=workflow_step_coverage,
        workflow_decision_patterns=workflow_decision_patterns,
    )

    # Maak voor iedere aanwezige lange examenafbeelding een inventaris van de
    # opgeslagen docentgrenzen en, waar grenzen bestaan, een visuele overlay.
    # De helper leest alleen bestaande gegevens; bronafbeeldingen, SQLite-
    # evidence en detectorinstellingen blijven onaangeroerd.
    visual_audit = build_visual_boundary_audit(
        exams, DATA, analysis_dir, analysis_stamp,
        feedback_records=records,
        previous_audit=previous_visual_audit,
    )
    package["visual_boundary_audit"] = visual_audit

    # Bewaar analyses apart van de actieve SQLite-database. Schrijf eerst een
    # tijdelijk bestand en vervang daarna atomisch, zodat een afgebroken proces
    # nooit een half JSON-bestand als geldige analyse achterlaat.
    filename = f"analysis-{analysis_stamp}.json"
    destination = analysis_dir / filename
    temporary = analysis_dir / (filename + ".tmp")
    temporary.write_text(
        json.dumps(package, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(destination)

    # Houd de drie meest recente rapporten én hun overlayafbeeldingen lokaal.
    # Zo blijven de bijbehorende visuele bewijsstukken samen beschikbaar.
    analyses = sorted(
        analysis_dir.glob("analysis-*.json"),
        key=lambda item: item.name,
        reverse=True,
    )
    retained_analyses = analyses[:3]
    retained_stamps = {
        item.stem.removeprefix("analysis-")
        for item in retained_analyses
    }
    for obsolete in analyses[3:]:
        obsolete.unlink(missing_ok=True)
    for overlay in analysis_dir.glob("analysis-*-boundary-*.png"):
        match = re.match(r"^analysis-([0-9]{8}T[0-9]{12}Z)-boundary-", overlay.name)
        if match and match.group(1) not in retained_stamps:
            overlay.unlink(missing_ok=True)

    sync_started = False
    sync_queued = False
    sync_error = None
    if get_github_sync_status(DATA).get("configured"):
        try:
            # De synchronisatie draait in een achtergrondthread. Wanneer er
            # al een upload loopt, plant start_background_sync automatisch een
            # vervolgronde in; maak dat onderscheid expliciet voor de UI.
            sync_started = start_background_sync(DATA, STORE)
            sync_queued = not sync_started
        except Exception as exc:
            sync_error = str(exc)
            logging.getLogger("examenverwerker.learning").exception(
                "Het analysepakket is lokaal opgeslagen, maar synchronisatie kon niet starten."
            )

    return {
        "status": "created",
        "filename": filename,
        "download_url": "/api/learning/analysis/latest",
        "feedback_records": len(records),
        "boundary_feedback_backfill": boundary_feedback_backfill,
        "regression_case_count": package["regression_cases"].get("case_count", 0),
        "visual_image_count": visual_audit.get("image_count", 0),
        "visual_overlay_count": visual_audit.get("overlay_count", 0),
        "visual_reused_image_count": visual_audit.get("reused_image_count", 0),
        "visual_recomputed_image_count": visual_audit.get("recomputed_image_count", 0),
        "visual_boundary_count": visual_audit.get("boundary_count", 0),
        "visual_compared_image_count": visual_audit.get("compared_image_count", 0),
        "visual_captured_baseline_count": visual_audit.get("captured_baseline_count", 0),
        "visual_historical_baseline_count": visual_audit.get("historical_baseline_count", 0),
        "visual_reconstructed_baseline_count": visual_audit.get("reconstructed_baseline_count", 0),
        "visual_stale_image_count": visual_audit.get("stale_coordinate_image_count", 0),
        "visual_unverified_coordinate_image_count": visual_audit.get("unverified_coordinate_image_count", 0),
        "visual_missing_image_count": visual_audit.get("missing_image_count", 0),
        "sync_started": sync_started,
        "sync_queued": sync_queued,
        "sync_scheduled": sync_started or sync_queued,
        "sync_error": sync_error,
        "policy": package["policy"],
    }


@app.get("/api/learning/analysis/latest")
def download_latest_learning_analysis():
    """Download het meest recente handmatig gemaakte analysepakket."""
    analysis_dir = DATA / "learning-analysis"
    analyses = sorted(
        analysis_dir.glob("analysis-*.json"),
        key=lambda item: item.name,
        reverse=True,
    ) if analysis_dir.is_dir() else []
    if not analyses:
        raise HTTPException(404, "Er is nog geen analysepakket aangemaakt.")
    return FileResponse(
        analyses[0],
        media_type="application/json",
        filename=analyses[0].name,
    )


@app.get("/api/learning/diagnostics")
def learning_diagnostics():
    """Read-only endpoint exposing correction patterns and exam coverage.

    Exam IDs are used only internally to count independent exams. They are
    reduced to counts before the response is returned; no identifiers leave
    the local application through this diagnostics endpoint.
    """
    from .learning_diagnostics import (
        build_regression_case_inventory,
        independent_exam_summary,
        layout_family_summary,
        visual_boundary_family_summary,
        summarize_records,
    )

    records = STORE.list_fragment_feedback()
    report = summarize_records(records)
    report["independent_evidence"] = independent_exam_summary(records)
    report["regression_cases"] = build_regression_case_inventory(records)
    report["layout_families"] = layout_family_summary(records)
    report["visual_boundary_families"] = visual_boundary_family_summary(records)
    return report