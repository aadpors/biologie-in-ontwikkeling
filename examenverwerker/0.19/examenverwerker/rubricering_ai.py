"""Local AI engine for automatic Dutch biology exam curriculum mapping."""
from __future__ import annotations

import hashlib
import json
import os
import urllib.error
import urllib.request
from typing import Any

DEFAULT_ENDPOINT = "http://127.0.0.1:11434/v1/chat/completions"
DEFAULT_MODEL = "qwen3:8b"
AI_REVISION = "rubricering-ai-v3"
# Houd elke prompt ruim binnen het lokale Qwen3-contextvenster van 16k tokens.
BATCH_SIZE = 2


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
    request = urllib.request.Request(
        "http://127.0.0.1:11434/api/tags",
        headers={"Accept": "application/json"},
        method="GET",
    )
    try:
        with urllib.request.urlopen(request, timeout=1.5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, UnicodeDecodeError):
        return False
    available = {
        str(item.get("name") or item.get("model") or "")
        for item in payload.get("models", [])
        if isinstance(item, dict)
    }
    selected = cfg["model"]
    return selected in available or any(name.startswith(selected + "-") for name in available)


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
        with urllib.request.urlopen(request, timeout=240) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:800]
        raise RubriceringAIError(f"AI-provider HTTP {exc.code}: {detail or exc.reason}") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        if local_ollama:
            message = (
                "De lokale Ollama-server is niet bereikbaar. Start Ollama en "
                "controleer of het model qwen3:8b is geïnstalleerd."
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


def _normalise_current(raw, framework, themes, number):
    if not isinstance(raw, list):
        raise RubriceringAIError(f"Vraag {number}: actuele koppelingen ontbreken.")
    if len(raw) > 5:
        raise RubriceringAIError(f"Vraag {number}: de AI heeft meer dan vijf actuele eindtermen voorgesteld.")
    terms = {str(x.get("code")): x for x in framework.get("endterms", [])
             if isinstance(x, dict) and x.get("code")}
    clean, seen = [], set()
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise RubriceringAIError(
                f"Vraag {number}: actuele koppeling {index} heeft geen geldig objectformaat."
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
        clean.append({
            "code": code, "end": str(term.get("label") or ""), "concept": concept,
            "theme": theme, "confidence": confidence,
            "rationale": reason[:1200], "evidence": evidence[:800],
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

def _messages(batch, current, future, themes):
    user = {
        "task": "Rubriceer iedere vraag afzonderlijk aan beide programma's.",
        "allowed_themes": themes,
        "current_programme": {"id": current.get("id"), "source": current.get("source"),
                              "endterms": _catalogue(current)},
        "future_programme": ({"id": future.get("id"), "source": future.get("source"),
                              "endterms": _catalogue(future)} if future else None),
        "questions": batch,
        "required_json": {
            "questions": [{
                "question_number": 1,
                "current_matches": [{
                    "code": "exact current code", "concept": "exact concept",
                    "theme": "allowed theme", "confidence": 0.9,
                    "rationale": "content-based explanation", "evidence": "evidence from question or CV"
                }],
                "current_no_match_reason": "explain only when current_matches is empty",
                "future_matches": [{
                    "id": "ET1", "confidence": 0.9,
                    "rationale": "content-based explanation", "evidence": "evidence from question or CV"
                }],
                "future_no_match_reason": "explain only when future_matches is empty",
                "overall_confidence": 0.9, "review_note": ""
            }]
        },
        "rules": [
            "Analyseer de feitelijke leer- en denkhandeling; gebruik geen losse trefwoordmatch.",
            "Gebruik de vraag, context, antwoordmodel, beoordelingscriteria en opties als één geheel.",
            "Selecteer alle rechtstreeks getoetste eindtermen (meestal 1-3, maximaal 5).",
            "Laat slechts zijdelings genoemde begrippen weg.",
            "Voer vóór het antwoord een kritische tweede controle van alle kandidaatkoppelingen uit.",
            "Controleer dat iedere resterende match echt door de leerling moet worden toegepast en dat geen direct getoetste eindterm ontbreekt.",
            "Onderbouw iedere match met een concrete aanwijzing uit het bronmateriaal.",
            "Gebruik uitsluitend de opgegeven codes en ET1-ET45 IDs; verzin niets.",
            "Als geen eindterm in een programma direct past, geef een inhoudelijke reden van minimaal 20 tekens.",
            "Beoordeel iedere aangeleverde vraag en geef alleen het JSON-object terug."
        ]
    }
    system = (
        "Je bent een expert in Nederlandse bovenbouwbiologie en curriculumconstructie. "
        "Voer zelfstandig inhoudelijke examenrubricering uit. Vergelijk wat de vraag werkelijk "
        "toetst met de volledige curriculumdoelen. Een contextvermelding alleen is geen match. "
        "Gebruik de correctiecriteria om de beoogde kennis en denkvaardigheid te bepalen. "
        "Maak eerst kandidaatkoppelingen en voer daarna een kritische zelfcontrole uit: "
        "schrap iedere koppeling die slechts zijdelings genoemd wordt, controleer of elke "
        "resterende koppeling echt door de leerling moet worden toegepast en controleer of "
        "geen rechtstreeks getoetste eindterm ontbreekt. Wees precies, conservatief en volledig. "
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
        messages = _messages(batch, current, future, themes)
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
                        model_item.get("current_matches"), current, themes, number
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
