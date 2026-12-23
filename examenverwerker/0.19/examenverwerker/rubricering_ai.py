"""Local AI engine for automatic Dutch biology exam curriculum mapping."""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from typing import Any

DEFAULT_ENDPOINT = "http://127.0.0.1:11434/v1/chat/completions"
DEFAULT_MODEL = "qwen3:8b"
AI_REVISION = "rubricering-ai-v6-verified-specification-index"
# Houd elke prompt ruim binnen het lokale Qwen3-contextvenster van 16k tokens.
BATCH_SIZE = 1


class RubriceringAIError(RuntimeError):
    """AI-provider ontbreekt, is onbereikbaar of gaf ongeldige rubricering."""


def ai_configuration() -> dict[str, str]:
    return {
        "endpoint": os.environ.get("EXAMENVERWERKER_AI_ENDPOINT", DEFAULT_ENDPOINT).strip(),
        "model": os.environ.get("EXAMENVERWERKER_AI_MODEL", DEFAULT_MODEL).strip(),
        "api_key": os.environ.get("EXAMENVERWERKER_AI_API_KEY", "").strip(),
    }


def ai_provider_available() -> bool:
    """Check that the configured AI provider can accept rubricering requests.

    For the default local Ollama provider, require both a live server and the
    selected model before scheduling an automatic library-wide recheck.
    Configured OpenAI-compatible remote endpoints are tested by the actual
    completion request, not by an assumed health route.
    """
    cfg = ai_configuration()
    if cfg["endpoint"] != DEFAULT_ENDPOINT:
        return True
    payload = _ensure_local_ollama_server(timeout_seconds=20.0)
    if payload is None:
        return False
    available = {
        str(item.get("name") or item.get("model") or "")
        for item in payload.get("models", [])
        if isinstance(item, dict)
    }
    selected = cfg["model"]
    return selected in available or any(name.startswith(selected + "-") for name in available)



_LOCAL_SERVER_START_LOCK = threading.Lock()


def _local_ollama_tags(timeout: float = 1.5) -> dict[str, Any] | None:
    """Lees de lokale modellenlijst; een niet-actieve server geeft None."""
    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/tags",
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
        return payload if isinstance(payload, dict) else None
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def _windows_ollama_start_commands() -> list[list[str]]:
    """Bepaal de officiële Windows-achtergrondstarter en een CLI-terugvalroute."""
    if sys.platform != "win32":
        return []

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    cli_candidates = [
        shutil.which("ollama.exe"),
        shutil.which("ollama"),
        os.path.join(local_app_data, "Programs", "Ollama", "ollama.exe") if local_app_data else "",
        os.path.join(program_files, "Ollama", "ollama.exe") if program_files else "",
    ]
    cli_path = next((path for path in cli_candidates if path and os.path.isfile(path)), None)

    app_candidates = []
    if cli_path:
        app_candidates.append(os.path.join(os.path.dirname(cli_path), "ollama app.exe"))
    if local_app_data:
        app_candidates.extend([
            os.path.join(local_app_data, "Programs", "Ollama", "ollama app.exe"),
            os.path.join(local_app_data, "Ollama", "ollama app.exe"),
        ])
    app_candidates.append(shutil.which("ollama app.exe") or "")
    app_path = next((path for path in app_candidates if path and os.path.isfile(path)), None)

    commands: list[list[str]] = []
    if app_path:
        # Dit is dezelfde achtergrondstart die de huidige Windows-CLI gebruikt.
        commands.append([app_path, "--hide", "--fast-startup"])
    if cli_path:
        # Oudere/standalone installaties hebben mogelijk geen desktopstarter.
        commands.append([cli_path, "serve"])
    return commands


def _ensure_local_ollama_server(timeout_seconds: float = 20.0) -> dict[str, Any] | None:
    """Start Ollama zo nodig op Windows en wacht tot de lokale API reageert."""
    payload = _local_ollama_tags()
    if payload is not None:
        return payload
    if sys.platform != "win32":
        return None

    with _LOCAL_SERVER_START_LOCK:
        # Een andere aanvraag kan de server al gestart hebben terwijl we wachtten.
        payload = _local_ollama_tags()
        if payload is not None:
            return payload

        commands = _windows_ollama_start_commands()
        if not commands:
            return None

        per_command_timeout = max(3.0, timeout_seconds / len(commands))
        for command in commands:
            try:
                subprocess.Popen(
                    command,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    close_fds=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except OSError:
                continue

            deadline = time.monotonic() + per_command_timeout
            while time.monotonic() < deadline:
                payload = _local_ollama_tags(timeout=1.5)
                if payload is not None:
                    return payload
                time.sleep(0.5)

        return _local_ollama_tags(timeout=1.5)

def _hash(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def rubricering_fingerprints(config, questions, answers, contexts=None):
    """Separate hashes ensure changes in source material or programmes trigger re-analysis."""
    return (
        _hash({"questions": questions, "answers": answers, "contexts": contexts or []}),
        _hash({"mode": config.get("mode"), "themes": config.get("themes", []),
               "current": config.get("current"), "future": config.get("future"),
               "revision": AI_REVISION, "provider": ai_configuration()["endpoint"],
               "model": ai_configuration()["model"]}),
    )


def _chat(messages):
    cfg = ai_configuration()
    endpoint = cfg["endpoint"]
    if not endpoint.startswith(("http://", "https://")):
        raise RubriceringAIError("De ingestelde AI-endpoint is geen geldige HTTP(S)-URL.")

    # De OpenAI-compatibiliteitslaag van Ollama ondersteunt geen instelling
    # van het contextvenster via options.num_ctx. Gebruik voor de lokale
    # standaardprovider daarom de native API, zodat lange contexten en CV's
    # niet ongemerkt op het standaardvenster van Ollama worden afgekapt.
    local_ollama = endpoint == DEFAULT_ENDPOINT
    request_endpoint = (
        "http://127.0.0.1:11434/api/chat" if local_ollama else endpoint
    )
    if local_ollama:
        payload = {
            "model": cfg["model"],
            "messages": messages,
            "stream": False,
            "format": "json",
            "think": True,
            "options": {
                "temperature": 0,
                "num_ctx": 16384,
                "num_predict": 5000,
            },
        }
    else:
        # Externe/custom endpoints blijven OpenAI-compatible. Ollama-specifieke
        # opties zoals num_ctx worden daar niet meegestuurd.
        payload = {
            "model": cfg["model"],
            "messages": messages,
            "temperature": 0,
            "stream": False,
            "max_tokens": 5000,
            "response_format": {"type": "json_object"},
        }
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if cfg["api_key"] and not local_ollama:
        headers["Authorization"] = "Bearer " + cfg["api_key"]
    request = urllib.request.Request(
        request_endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        try:
            response_context = urllib.request.urlopen(request, timeout=240)
        except (urllib.error.URLError, TimeoutError, OSError):
            # De lokale desktopapp kan na het starten van de Examenverwerker
            # zijn afgesloten. Herstart haar één keer via de Windows-starter.
            if not local_ollama or _ensure_local_ollama_server(timeout_seconds=20.0) is None:
                raise
            response_context = urllib.request.urlopen(request, timeout=240)
        with response_context as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:800]
        raise RubriceringAIError(f"AI-provider HTTP {exc.code}: {detail or exc.reason}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        if local_ollama:
            message = (
                "De lokale Ollama-server reageert niet, ook niet na een automatische herstart. "
                "Controleer Ollama en het model qwen3:8b."
            )
        else:
            message = f"De ingestelde AI-provider is niet bereikbaar: {exc}"
        raise RubriceringAIError(message) from exc
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RubriceringAIError("De AI-provider gaf geen geldige JSON-respons.") from exc

    try:
        if local_ollama:
            # Qwen3 kan zijn redeneerstappen apart in message.thinking plaatsen.
            # Alleen message.content bevat het JSON-antwoord voor de rubricering.
            content = result["message"]["content"]
        else:
            content = result["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        response_kind = "Ollama-chatrespons" if local_ollama else "chatcompletion"
        raise RubriceringAIError(
            f"De AI-provider gaf geen geldige {response_kind}-inhoud terug."
        ) from exc
    if isinstance(content, list):
        content = "".join(
            str(x.get("text", "")) for x in content if isinstance(x, dict)
        )
    if not isinstance(content, str) or not content.strip():
        raise RubriceringAIError("De AI-provider gaf een lege rubricering terug.")
    return content.strip()


def _parse(raw):
    value = raw.strip()
    fence = chr(96) * 3
    if value.startswith(fence):
        value = value.split("\n", 1)[-1]
        if value.endswith(fence):
            value = value[:-3]
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        start, end = value.find("{"), value.rfind("}")
        if start < 0 or end <= start:
            raise RubriceringAIError("De AI-rubricering bevat geen JSON-object.") from exc
        try:
            parsed = json.loads(value[start:end + 1])
        except json.JSONDecodeError as nested:
            raise RubriceringAIError("De AI-rubricering is geen geldige JSON.") from nested
    if not isinstance(parsed, dict):
        raise RubriceringAIError("De AI-rubricering heeft niet het verwachte objectformaat.")
    return parsed


def _catalogue(framework):
    output = []
    for term in framework.get("endterms", []):
        if not isinstance(term, dict):
            continue
        if term.get("id"):
            output.append({
                "id": str(term.get("id")), "label": str(term.get("label") or ""),
                "title": str(term.get("title") or ""),
                "subdomain_code": str(term.get("subdomain_code") or ""),
                "subdomain": str(term.get("subdomain") or ""),
            })
        else:
            output.append({
                "code": str(term.get("code") or ""), "label": str(term.get("label") or ""),
                "title": str(term.get("title") or ""),
                "official_codes": [str(x) for x in term.get("official_codes", [])],
                "concepts": [str(x) for x in term.get("concepts", [])],
                "suggestedTheme": str(term.get("suggestedTheme") or ""),
                "systemConcept": str(term.get("systemConcept") or ""),
            })
    return output


def _build_question(question, answer, context_map):
    number = int(question["question_number"])
    options = question.get("options")
    option_text = [
        {"letter": str(x.get("letter") or ""), "text": str(x.get("text") or "")}
        for x in options if isinstance(x, dict)
    ] if isinstance(options, list) else []
    return {
        "question_number": number,
        "question_type": str(question.get("question_type") or ""),
        "question_text": str(
            question.get("extracted_text") or question.get("question_text")
            or question.get("prompt") or question.get("text") or ""
        )[:7000],
        "context": context_map.get(number, []),
        "answer_and_marking_criteria": str(answer.get("answer_text") or "")[:5000],
        "answer_kind": str(answer.get("answer_kind") or ""),
        "options": option_text[:12],
        "maximum_score": question.get("max_points"),
        "cv_maximum_score": answer.get("cv_max_points"),
    }


def _contains_source_verb(candidate_action: str, mastery_verb: str) -> bool:
    phrase = str(mastery_verb or "").strip()
    if not phrase:
        return False
    return re.search(
        r"(?<!\w)" + re.escape(phrase) + r"(?!\w)",
        str(candidate_action or ""),
        flags=re.IGNORECASE,
    ) is not None


def _canonical_mastery_level_for_verb(mastery_verb: str, mastery_levels: dict[str, Any]) -> set[str]:
    value = str(mastery_verb or "").strip().casefold()
    aliases = {
        "verbanden leggen": "relaties/verbanden leggen",
        "relaties leggen": "relaties/verbanden leggen",
        "conclusies trekken": "conclusie trekken",
        "hypothesen opstellen": "hypothese opstellen",
        "keuzes maken": "keuze maken",
        "een voorstel doen": "voorstel doen",
    }
    canonical = aliases.get(value, value)
    matches = set()
    for level, verbs in (mastery_levels or {}).items():
        if isinstance(verbs, list) and canonical in {str(item).strip().casefold() for item in verbs}:
            matches.add(str(level))
    return matches


def _normalise_current(
    raw,
    framework,
    themes,
    number,
    *,
    require_specification=False,
    mastery_levels=None,
    specification_index=None,
):
    if not isinstance(raw, list):
        raise RubriceringAIError(f"Vraag {number}: actuele koppelingen ontbreken.")
    if len(raw) > 5:
        raise RubriceringAIError(f"Vraag {number}: de AI heeft meer dan vijf actuele eindtermen voorgesteld.")
    terms = {
        str(item.get("code")): item
        for item in framework.get("endterms", [])
        if isinstance(item, dict) and item.get("code")
    }
    index = specification_index if isinstance(specification_index, dict) else {}
    mop_index = index.get("mop", {}) if isinstance(index.get("mop"), dict) else {}
    domain_a_index = index.get("domain_a", {}) if isinstance(index.get("domain_a"), dict) else {}
    allowed_levels = mastery_levels if isinstance(mastery_levels, dict) else {}
    clean, seen = [], set()

    for item_index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise RubriceringAIError(
                f"Vraag {number}: actuele koppeling {item_index} heeft geen geldig objectformaat."
            )
        code = str(item.get("code") or "").strip()
        term = terms.get(code)
        if not term:
            raise RubriceringAIError(
                f"Vraag {number}: de AI gebruikte een onbekende actuele eindtermcode '{code}'."
            )
        if code in seen:
            raise RubriceringAIError(
                f"Vraag {number}: actuele eindtermcode '{code}' komt dubbel voor."
            )
        concept = str(item.get("concept") or "").strip()
        if concept not in set(term.get("concepts", [])):
            raise RubriceringAIError(
                f"Vraag {number}: concept '{concept}' hoort niet bij actuele eindterm '{code}'."
            )
        theme = str(item.get("theme") or "").strip()
        if theme not in set(themes):
            theme = str(term.get("suggestedTheme") or "")
        if theme not in set(themes):
            raise RubriceringAIError(
                f"Vraag {number}: actuele eindterm '{code}' heeft geen geldig thema."
            )
        reason = str(item.get("rationale") or "").strip()
        evidence = str(item.get("evidence") or "").strip()
        if len(reason) < 15:
            raise RubriceringAIError(
                f"Vraag {number}: actuele eindterm '{code}' mist inhoudelijke onderbouwing."
            )
        if len(evidence) < 3:
            raise RubriceringAIError(
                f"Vraag {number}: actuele eindterm '{code}' mist concreet vraagbewijs."
            )
        try:
            confidence = max(0.0, min(1.0, float(item.get("confidence", 0))))
        except (TypeError, ValueError):
            confidence = 0.0

        specification_ref = str(item.get("specification_ref") or "").strip()
        mastery_level = str(item.get("mastery_level") or "").strip()
        mastery_verb = str(item.get("mastery_verb") or "").strip()
        specification_candidate_action = ""
        specification_pdf_page = None
        manual_review_required = False
        manual_review_reasons: list[str] = []

        if require_specification:
            if not specification_index:
                raise RubriceringAIError(
                    "De gestructureerde CE 2028-specificatie-index ontbreekt; automatische rubricering is geblokkeerd."
                )

            if code.startswith("A"):
                domain_skill = domain_a_index.get(code)
                if not isinstance(domain_skill, dict):
                    raise RubriceringAIError(
                        f"Vraag {number}: domein-A-code '{code}' ontbreekt in de CE-specificatie-index."
                    )
                a_rows = domain_skill.get("specifications", [])
                if not isinstance(a_rows, list):
                    a_rows = []

                if a_rows:
                    match = re.fullmatch(r"A\d+,\s*specificatie\s+(\d+)", specification_ref, re.IGNORECASE)
                    if not match:
                        raise RubriceringAIError(
                            f"Vraag {number}: domein-A-koppeling '{code}' moet naar een exacte CE-specificatieregel verwijzen."
                        )
                    row_number = int(match.group(1))
                    source_row = next(
                        (row for row in a_rows if int(row.get("number", -1)) == row_number),
                        None,
                    )
                    if source_row is None:
                        excluded = domain_skill.get("excluded_se_specification_numbers", [])
                        suffix = " Deze regel is SE-only of bestaat niet in de CE-specificatie." if row_number in excluded else ""
                        raise RubriceringAIError(
                            f"Vraag {number}: {specification_ref} bestaat niet als CE-specificatieregel.{suffix}"
                        )
                    if mastery_level != "vaardigheid":
                        raise RubriceringAIError(
                            f"Vraag {number}: domein-A-koppeling '{specification_ref}' vereist mastery_level='vaardigheid'."
                        )
                    if not _contains_source_verb(source_row.get("candidate_action", ""), mastery_verb):
                        raise RubriceringAIError(
                            f"Vraag {number}: handelingswerkwoord '{mastery_verb}' staat niet in de officiële tekst van {specification_ref}."
                        )
                    specification_candidate_action = str(source_row.get("candidate_action") or "")
                    specification_pdf_page = source_row.get("pdf_page")
                else:
                    if specification_ref != code:
                        raise RubriceringAIError(
                            f"Vraag {number}: domein-A-koppeling '{code}' verwijst niet naar een bestaand, ongespecificeerd CE-skilldoel."
                        )
                    if mastery_level != "vaardigheid" or mastery_verb.casefold() != "n.v.t.":
                        raise RubriceringAIError(
                            f"Vraag {number}: domein-A-eindterm '{code}' vereist mastery_level='vaardigheid' en mastery_verb='n.v.t.'."
                        )
                    specification_candidate_action = str(domain_skill.get("endterm") or "")
                    specification_pdf_page = domain_skill.get("pdf_page")

                if domain_skill.get("manual_review_required"):
                    manual_review_required = True
                    manual_review_reasons.append(
                        str(domain_skill.get("manual_review_reason") or "De CvTE-bron bevat een inconsistentie bij deze domein-A-code.")
                    )

            else:
                concept_code = concept.split(" ", 1)[0]
                source_specification = mop_index.get(concept_code)
                if not isinstance(source_specification, dict):
                    raise RubriceringAIError(
                        f"Vraag {number}: specificatiecode '{concept_code}' ontbreekt in de CE 2028-index."
                    )
                match = re.fullmatch(
                    re.escape(concept_code) + r",\s*specificatie\s+(\d+)",
                    specification_ref,
                    re.IGNORECASE,
                )
                if not match:
                    raise RubriceringAIError(
                        f"Vraag {number}: verwijs naar een exacte rij, bijvoorbeeld '{concept_code}, specificatie 4'."
                    )
                row_number = int(match.group(1))
                source_row = next(
                    (
                        row for row in source_specification.get("specifications", [])
                        if int(row.get("number", -1)) == row_number
                    ),
                    None,
                )
                if source_row is None:
                    raise RubriceringAIError(
                        f"Vraag {number}: {specification_ref} bestaat niet in de CvTE-syllabus 2028."
                    )
                if mastery_level not in allowed_levels:
                    raise RubriceringAIError(
                        f"Vraag {number}: onbekend beheersingsniveau '{mastery_level}'."
                    )
                specification_candidate_action = str(source_row.get("candidate_action") or "")
                if not _contains_source_verb(specification_candidate_action, mastery_verb):
                    raise RubriceringAIError(
                        f"Vraag {number}: handelingswerkwoord '{mastery_verb}' staat niet in de officiële tekst van {specification_ref}."
                    )
                specification_pdf_page = source_row.get("pdf_page")
                levels_for_verb = _canonical_mastery_level_for_verb(mastery_verb, allowed_levels)
                if levels_for_verb and mastery_level not in levels_for_verb:
                    raise RubriceringAIError(
                        f"Vraag {number}: beheersingsniveau '{mastery_level}' past niet bij het handelingswerkwoord '{mastery_verb}'."
                    )
                if not levels_for_verb:
                    # Some exact syllabus verbs (for example "omschrijven") are
                    # not listed in the general level table. Keep the exact row
                    # but require human confirmation of the level.
                    manual_review_required = True
                    manual_review_reasons.append(
                        f"Het syllabuswerkwoord '{mastery_verb}' staat niet in de algemene tabel met beheersingswerkwoorden."
                    )

        clean.append({
            "code": code,
            "end": str(term.get("label") or ""),
            "concept": concept,
            "official_codes": [str(value) for value in term.get("official_codes", [])],
            "specification_ref": specification_ref,
            "specification_candidate_action": specification_candidate_action,
            "specification_pdf_page": specification_pdf_page,
            "mastery_level": mastery_level,
            "mastery_verb": mastery_verb,
            "manual_review_required": manual_review_required,
            "manual_review_reasons": manual_review_reasons,
            "theme": theme,
            "confidence": confidence,
            "rationale": reason[:1200],
            "evidence": evidence[:800],
        })
        seen.add(code)

    return clean



def _normalise_future(raw, framework, number):
    if not isinstance(raw, list):
        raise RubriceringAIError(f"Vraag {number}: toekomstige koppelingen ontbreken.")
    if len(raw) > 5:
        raise RubriceringAIError(f"Vraag {number}: de AI heeft meer dan vijf toekomstige eindtermen voorgesteld.")
    terms = {str(x.get("id")): x for x in framework.get("endterms", [])
             if isinstance(x, dict) and x.get("id")}
    clean, seen = [], set()
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise RubriceringAIError(
                f"Vraag {number}: toekomstige koppeling {index} heeft geen geldig objectformaat."
            )
        identifier = str(item.get("id") or "").strip()
        term = terms.get(identifier)
        if not term:
            raise RubriceringAIError(
                f"Vraag {number}: de AI gebruikte een onbekende toekomstige eindterm '{identifier}'."
            )
        if identifier in seen:
            raise RubriceringAIError(
                f"Vraag {number}: toekomstige eindterm '{identifier}' komt dubbel voor."
            )
        reason = str(item.get("rationale") or "").strip()
        evidence = str(item.get("evidence") or "").strip()
        if len(reason) < 15:
            raise RubriceringAIError(
                f"Vraag {number}: toekomstige eindterm '{identifier}' mist inhoudelijke onderbouwing."
            )
        if len(evidence) < 3:
            raise RubriceringAIError(
                f"Vraag {number}: toekomstige eindterm '{identifier}' mist concreet vraagbewijs."
            )
        try:
            confidence = max(0.0, min(1.0, float(item.get("confidence", 0))))
        except (TypeError, ValueError):
            confidence = 0.0
        clean.append({
            "endterm_id": identifier, "endterm_label": str(term.get("label") or ""),
            "subdomain_code": str(term.get("subdomain_code") or ""),
            "subdomain": str(term.get("subdomain") or ""), "confidence": confidence,
            "rationale": reason[:1200], "evidence": evidence[:800],
        })
        seen.add(identifier)
    return clean


def _compact_specification_index(index):
    """Keep only the exact row keys and candidate-action text needed by the model."""
    if not isinstance(index, dict):
        return {"mop": {}, "domain_a": {}}
    mop = {}
    for code, item in (index.get("mop") or {}).items():
        if not isinstance(item, dict):
            continue
        mop[str(code)] = [
            {
                "number": int(row["number"]),
                "candidate_action": str(row.get("candidate_action") or ""),
            }
            for row in item.get("specifications", [])
            if isinstance(row, dict) and row.get("number") is not None
        ]
    domain_a = {}
    for code, item in (index.get("domain_a") or {}).items():
        if not isinstance(item, dict):
            continue
        domain_a[str(code)] = {
            "endterm": str(item.get("endterm") or ""),
            "manual_review_required": item.get("manual_review_required") is True,
            "manual_review_reason": str(item.get("manual_review_reason") or ""),
            "specifications": [
                {
                    "number": int(row["number"]),
                    "candidate_action": str(row.get("candidate_action") or ""),
                }
                for row in item.get("specifications", [])
                if isinstance(row, dict) and row.get("number") is not None
            ],
        }
    return {"mop": mop, "domain_a": domain_a}



def _messages(batch, current, future, themes, guidance=None):
    guidance = guidance if isinstance(guidance, dict) else {}
    current_catalogue = _catalogue(current)
    required_question = {
        "question_number": 1,
        "current_matches": [{
            "code": "exact current M/O/P or A code",
            "concept": "exact listed sub-concept code and label",
            "specification_ref": "M2.1, specificatie 4; A6, specificatie 4 for a specified domain-A skill; A1 for an unnumbered domain-A skill",
            "mastery_level": "benoemen|verklaren|beargumenteren for M/O/P; vaardigheid for domain A",
            "mastery_verb": "exact verb in the indexed candidate-action row; n.v.t. only for an unnumbered domain-A skill",
            "theme": "allowed BioScope theme",
            "confidence": 0.9,
            "rationale": "content-based explanation",
            "evidence": "specific evidence from question, context or CV"
        }],
        "current_no_match_reason": "explain only when current_matches is empty",
        "overall_confidence": 0.9,
        "review_note": ""
    }
    common_rules = [
        "Analyseer de feitelijke leer- en denkhandeling; gebruik geen losse trefwoordmatch.",
        "Gebruik de vraag, relevante context, antwoordmodel, beoordelingscriteria en antwoordopties als één geheel.",
        "Selecteer alle rechtstreeks getoetste eindtermen (meestal 1-3, maximaal 5).",
        "Gebruik de gestructureerde curriculum_specification_index als doorslaggevende bron voor specificatiecodes en rijnummers. Een nummer dat niet in de index staat, mag nooit worden verzonnen.",
        "Bij iedere M/O/P-koppeling: verwijs naar de exacte rij, bijvoorbeeld 'M2.1, specificatie 4'; mastery_verb moet letterlijk in candidate_action van diezelfde rij voorkomen.",
        "Vul mastery_verb in met het werkwoord uit de specificatierij, niet met het examenwerkwoord uit de vraag. De twee kunnen verschillen.",
        "Bij domein A: als de index genummerde CE-specificaties bevat, verwijs naar bijvoorbeeld 'A6, specificatie 4' en neem het exacte werkwoord uit de rij over; gebruik mastery_level='vaardigheid'.",
        "Bij domein A zonder genummerde specificaties, zoals A1-A4, verwijs naar de A-code zelf en gebruik mastery_level='vaardigheid' en mastery_verb='n.v.t.'.",
        "Gebruik bij domein A uitsluitend de CE-regels die in de index staan. Grijze/cursieve regels die niet in de index staan, zijn SE-only en mogen niet als CE-bewijs dienen.",
        "Bij vwo A15/A16 vereist de index menselijke controle vanwege een broninconsistentie; markeer de koppeling daarom als handmatig te controleren.",
        "Laat slechts zijdelings genoemde begrippen en contextinformatie weg.",
        "Voer vóór het antwoord een kritische tweede controle van alle kandidaatkoppelingen uit.",
        "Controleer dat iedere resterende match echt door de leerling moet worden toegepast en dat geen rechtstreeks getoetste eindterm ontbreekt.",
        "Onderbouw iedere match met concrete aanwijzingen uit het bronmateriaal.",
        "Gebruik uitsluitend de opgegeven codes en deelconcepten; verzin geen eindtermen of conceptcodes.",
        "Als geen eindterm direct past, geef een inhoudelijke reden van minimaal 20 tekens.",
        "Beoordeel iedere aangeleverde vraag en geef alleen het JSON-object terug."
    ]
    if not future:
        user = {
            "task": "Rubriceer iedere vraag uitsluitend aan het huidige CvTE-examenprogramma biologie CE 2028.",
            "scope": "Huidig examenprogramma; syllabus 2028 versie 2; centraal examen.",
            "allowed_themes": themes,
            "context_areas": guidance.get("contextAreas", []),
            "mastery_levels_and_verbs": guidance.get("masteryLevels", {}),
            "curriculum_specification_source": {
                "source": guidance.get("specificationText", {}).get("source", ""),
                "source_file": guidance.get("specificationText", {}).get("source_file", ""),
                "source_sha256": guidance.get("specificationText", {}).get("source_sha256", ""),
                "pdf_pages": guidance.get("specificationText", {}).get("pdf_pages", ""),
            },
            "curriculum_specification_index": _compact_specification_index(
                guidance.get("specificationIndex", {})
            ),
            "classification_guidance": guidance.get("classificationRules", []),
            "current_programme": {
                "id": current.get("id"), "source": current.get("source"),
                "scope": current.get("scope", "CE"),
                "endterms": current_catalogue
            },
            "questions": batch,
            "required_json": {"questions": [required_question]},
            "rules": [
                *common_rules,
                "Het programma vanaf 2029 is buiten scope: gebruik het niet en maak er geen koppeling mee.",
                "Gebruik de M/O/P-nummering uit de syllabus als code; de meegeleverde official_codes zijn de ongewijzigde officiële B-F-code(s) en dienen als crosswalk.",
                "Koppel het meest specifieke deelconcept dat inhoudelijk door de leerling moet worden gehanteerd.",
                "De lijst met deelconcepten is een aanduiding van niveau en detail, geen verplichte of uitputtende woordenlijst; een nieuw contextbegrip kan passen als de specificatie dat inhoudelijk ondersteunt.",
                "Ken een contextgebied alleen toe als de inhoudelijke context dit ondersteunt; een contextvermelding alleen is geen inhoudelijke eindtermkoppeling.",
                "Koppel een domein-A-vaardigheid alleen als de vaardigheid daadwerkelijk wordt getoetst, niet automatisch omdat er een grafiek, tabel, afbeelding of databron staat.",
                "Gebruik alleen de op dit niveau voor het CE aangewezen subdomeinen. Koppel geen uitsluitend aan het SE toegewezen subdomein als CE-eindterm.",
                "Bepaal het beheersingsniveau met het handelingswerkwoord uit de specificatie. Verwissel dit niet met het examenwerkwoord in de vraag; de syllabus vermeldt expliciet dat die niet hetzelfde niveau hoeven aan te geven.",
                "De moeilijkheidsgraad volgt niet automatisch uit het beheersingsniveau; ook contextcomplexiteit telt mee.",
                "Bij twijfel, onvoldoende bronbewijs of een onderwerp buiten de CE-specificaties: forceer geen match en zet de vraag op controle."
            ]
        }
    else:
        user = {
            "task": "Rubriceer iedere vraag afzonderlijk aan beide programma's.",
            "allowed_themes": themes,
            "current_programme": {"id": current.get("id"), "source": current.get("source"),
                                  "endterms": current_catalogue},
            "future_programme": {"id": future.get("id"), "source": future.get("source"),
                                 "endterms": _catalogue(future)},
            "questions": batch,
            "required_json": {
                "questions": [{
                    **required_question,
                    "future_matches": [{
                        "id": "ET1", "confidence": 0.9,
                        "rationale": "content-based explanation", "evidence": "evidence from question or CV"
                    }],
                    "future_no_match_reason": "explain only when future_matches is empty"
                }]
            },
            "rules": [
                *common_rules,
                "Gebruik uitsluitend de opgegeven codes en ET1-ET45 IDs; verzin niets."
            ]
        }
    system = (
        "Je bent een expert in Nederlandse bovenbouwbiologie en curriculumconstructie. "
        "Voer zelfstandig inhoudelijke examenrubricering uit. Vergelijk wat de vraag werkelijk "
        "toetst met de volledige curriculumdoelen. Een contextvermelding alleen is geen match. "
        "Gebruik het correctievoorschrift en de beoordelingscriteria om de beoogde kennis en "
        "denkhandeling te bepalen. Maak eerst kandidaatkoppelingen en voer daarna een kritische "
        "zelfcontrole uit: schrap iedere koppeling die slechts zijdelings genoemd wordt, controleer "
        "of elke resterende koppeling echt door de leerling moet worden toegepast en of geen "
        "rechtstreeks getoetste eindterm ontbreekt. Wees precies, conservatief en volledig. "
        "Geef geldige JSON terug, zonder markdown."
    )
    return [{"role": "system", "content": system},
            {"role": "user", "content": json.dumps(user, ensure_ascii=False)}]


def rubricate_exam_questions(*, questions, answers, config, contexts=None):
    """Analyseer alle vragen en valideer iedere voorgestelde eindterm tegen de officiële taxonomie."""
    current, future = config["current"], config.get("future")
    themes = [str(x) for x in config.get("themes", [])]
    answer_by_number = {
        int(x["question_number"]): x for x in answers
        if isinstance(x, dict) and isinstance(x.get("question_number"), int)
    }
    context_map = {}
    for context in contexts or []:
        if not isinstance(context, dict):
            continue
        excerpt = "\n".join(str(context.get(k) or "").strip()
                            for k in ("title", "label", "text", "extracted_text") if context.get(k))
        if not excerpt:
            continue
        for number in context.get("question_numbers", []):
            if isinstance(number, int):
                context_map.setdefault(number, []).append(excerpt[:5000])
    payloads = [
        _build_question(x, answer_by_number.get(int(x["question_number"]), {}), context_map)
        for x in sorted(questions, key=lambda x: int(x.get("question_number", 0)))
        if isinstance(x, dict) and isinstance(x.get("question_number"), int)
    ]
    if not payloads:
        raise RubriceringAIError("Er zijn geen examenvragen beschikbaar om te rubriceren.")
    output = {}
    for start in range(0, len(payloads), BATCH_SIZE):
        batch = payloads[start:start + BATCH_SIZE]
        messages = _messages(batch, current, future, themes, config.get('guidance'))
        batch_output = {}
        last_validation_error = ""
        for attempt in range(2):
            # Provider-/netwerkfouten komen direct terug; alleen inhoudelijk
            # ongeldige modeluitvoer krijgt een automatische herstelpoging.
            raw = _chat(messages)
            try:
                parsed = _parse(raw)
                returned = parsed.get("questions")
                if not isinstance(returned, list):
                    raise RubriceringAIError("De AI heeft geen vragenlijst teruggegeven.")
                by_number = {}
                for item in returned:
                    if not isinstance(item, dict):
                        continue
                    try:
                        number = int(item.get("question_number"))
                    except (TypeError, ValueError):
                        continue
                    if number in by_number:
                        raise RubriceringAIError(f"De AI gaf vraag {number} dubbel terug.")
                    by_number[number] = item
                expected_batch = {item["question_number"] for item in batch}
                if set(by_number) != expected_batch:
                    missing = sorted(expected_batch - set(by_number))
                    extra = sorted(set(by_number) - expected_batch)
                    raise RubriceringAIError(
                        f"De AI-vragenlijst is niet volledig. Ontbrekend: {missing}; extra: {extra}."
                    )
                for source in batch:
                    number = source["question_number"]
                    model_item = by_number[number]
                    current_matches = _normalise_current(
                        model_item.get("current_matches"),
                        current,
                        themes,
                        number,
                        require_specification=not bool(future),
                        mastery_levels=(config.get("guidance") or {}).get("masteryLevels", {}),
                        specification_index=(config.get("guidance") or {}).get("specificationIndex", {}),
                    )
                    current_no_match_reason = ""
                    if not current_matches:
                        current_no_match_reason = str(
                            model_item.get("current_no_match_reason") or ""
                        ).strip()
                        if len(current_no_match_reason) < 20:
                            raise RubriceringAIError(
                                f"Vraag {number}: geen actuele match of onderbouwde reden voor geen directe match."
                            )
                    future_matches, no_match_reason = [], ""
                    future_assignment = None
                    if future:
                        future_matches = _normalise_future(model_item.get("future_matches"), future, number)
                        if not future_matches:
                            no_match_reason = str(model_item.get("future_no_match_reason") or "").strip()
                            if len(no_match_reason) < 20:
                                raise RubriceringAIError(
                                    f"Vraag {number}: geen toekomstige match of onderbouwde reden voor geen directe match."
                                )
                        future_assignment = {
                            "status": "mapped" if future_matches else "no_direct_match",
                            "matches": future_matches,
                            "endterm_id": future_matches[0]["endterm_id"] if future_matches else None,
                            "endterm_label": future_matches[0]["endterm_label"] if future_matches else None,
                            "subdomain_code": future_matches[0]["subdomain_code"] if future_matches else None,
                            "subdomain": future_matches[0]["subdomain"] if future_matches else None,
                            "reason": no_match_reason[:1000],
                            "source": future.get("id"), "reviewed": True,
                        }
                    try:
                        overall = max(0.0, min(1.0, float(model_item.get("overall_confidence", 0))))
                    except (TypeError, ValueError):
                        overall = 0.0
                    batch_output[number] = {
                        "question_number": number,
                        "theme": current_matches[0]["theme"] if current_matches else "",
                        "end": current_matches[0]["end"] if current_matches else "",
                        "concept": current_matches[0]["concept"] if current_matches else "",
                        "current_programme_matches": current_matches,
                        "current_programme": {
                            "status": "mapped" if current_matches else "no_direct_match",
                            "matches": current_matches,
                            "reason": current_no_match_reason[:1000],
                            "source": current.get("id"),
                            "reviewed": True,
                        },
                        "future_programme": future_assignment,
                        "overall_confidence": overall,
                        "review_note": str(model_item.get("review_note") or "")[:1200],
                        "source": "ai-rubricering", "reviewed": True,
                    }
                break
            except RubriceringAIError as exc:
                last_validation_error = str(exc)
                batch_output = {}
                if attempt == 1:
                    raise RubriceringAIError(
                        f"De AI-uitvoer bleef ongeldig na één automatische herstelpoging: {last_validation_error}"
                    ) from exc
                messages = [
                    *messages,
                    {"role": "assistant", "content": raw},
                    {
                        "role": "user",
                        "content": (
                            "Je vorige uitvoer kon niet worden gevalideerd: "
                            + last_validation_error
                            + " Herstel de JSON voor alle aangeleverde vragen. "
                              "Gebruik alleen bestaande eindtermcodes en IDs, geef iedere "
                              "vraag exact eenmaal terug en onderbouw iedere directe koppeling. "
                              "Geef uitsluitend het gecorrigeerde JSON-object terug."
                        ),
                    },
                ]
        if len(batch_output) != len(batch):
            raise RubriceringAIError(
                f"De AI heeft niet alle vragen in de batch gerubriceerd: {last_validation_error}"
            )
        output.update(batch_output)
    ordered = [output[n] for n in sorted(output)]
    expected = sorted(int(x["question_number"]) for x in questions
                      if isinstance(x, dict) and isinstance(x.get("question_number"), int))
    if [x["question_number"] for x in ordered] != expected:
        raise RubriceringAIError("De AI-uitvoer bevat niet precies één rubricering per examenvraag.")
    cfg = ai_configuration()
    return {
        "questions": ordered, "ai_provider": cfg["endpoint"].split("/v1/")[0],
        "ai_model": cfg["model"], "ai_revision": AI_REVISION,
        "reviewed_count": len(ordered), "reviewed_all_questions": True, "reviewed": True,
    }
