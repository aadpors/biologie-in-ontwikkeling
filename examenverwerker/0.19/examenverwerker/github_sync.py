"""Automatische synchronisatie van examenbestanden en databaseback-ups naar GitHub.

De app blijft lokaal werken. Na bevestiging van metadata of afronding van een
workflowstap worden gewijzigde bestanden en een consistente SQLite-back-up op
de achtergrond in kleine GitHub-commits gesynchroniseerd. Het actieve SQLite-
bestand, tokens en absolute lokale bestandspaden worden nooit rechtstreeks geüpload.
"""
from __future__ import annotations

import base64
import gzip
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import logging
import re
import threading
import time
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

import fitz
from PIL import Image

from .learning_diagnostics import (
    _pseudonymous_exam_key,
    build_exam_learning_dataset,
    summarize_records,
    independent_exam_summary,
    build_regression_case_inventory,
    layout_family_summary,
    _remove_local_storage_details,
)

LOGGER = logging.getLogger("examenverwerker.github_sync")
SERVICE_NAME = "Examenverwerker GitHub Sync"
CONFIG = ".github-sync-config.json"
STATE = ".github-sync-state.json"
STATUS = ".github-sync-status.json"
# De standaardbestemming is de door de gebruiker aangewezen ontwikkelbranch.
# Een ontbrekende branch wordt nooit stilzwijgend vervangen door main.
DEFAULT_BRANCH = "bouw/examenverwerker-0.19-voorzichtig"
# Alle door de runtime gemaakte bestanden blijven buiten de Bioscope-site-root.
SYNC_DATA_DIR = "examenverwerker/0.19/synced-data"
# GitHub accepteert de blob-inhoud als Base64 in een JSON-verzoek.
# De bestandsgrootte blijft daarom begrensd; batches beperken daarnaast de
# omvang van iedere Git-tree/commit en maken hervatten na fouten mogelijk.
MAX_BLOB = 45 * 1024 * 1024
MAX_BATCH_FILES = 10
# GitHub-blobverzoeken zijn onafhankelijk; begrensde paralleliteit versnelt uploads.
MAX_PARALLEL_BLOBS = 4
MAX_BATCH_BYTES = 8 * 1024 * 1024
MAX_REQUEST_ATTEMPTS = 5
REQUEST_TIMEOUT_SECONDS = 180
_lock = threading.Lock()
_thread: threading.Thread | None = None
_sync_requested_again = False


class GitHubSyncError(RuntimeError):
    """Een begrijpelijke fout uit de synchronisatie of GitHub API."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return default


def _write(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)


def _config(root: Path) -> dict[str, Any]:
    value = _read(root / CONFIG, {})
    return value if isinstance(value, dict) else {}


def _secure_keyring(keyring: Any) -> bool:
    try:
        return float(getattr(keyring.get_keyring(), "priority", 0)) >= 1
    except Exception:
        return False


def _token(repository: str) -> str:
    try:
        import keyring
    except ImportError as exc:
        raise GitHubSyncError("De beveiligde Windows-sleutelkluis ontbreekt.") from exc
    if not _secure_keyring(keyring):
        raise GitHubSyncError("Windows Credential Manager is niet beschikbaar; token niet opgeslagen.")
    try:
        value = keyring.get_password(SERVICE_NAME, repository)
    except Exception as exc:
        raise GitHubSyncError("Het GitHub-token kon niet uit Windows Credential Manager worden gelezen.") from exc
    if not value:
        raise GitHubSyncError("Er is nog geen GitHub-token opgeslagen.")
    return value


def _request(token: str, method: str, endpoint: str, payload: dict | None = None) -> dict:
    """Voer één GitHub API-verzoek uit met begrensde retries bij tijdelijke fouten.

    Een 502/503/504 is vaak tijdelijk. In plaats van de hele synchronisatie
    direct af te breken, proberen we hetzelfde verzoek opnieuw met oplopende
    wachttijden. Een PATCH naar dezelfde commit is veilig opnieuw uit te voeren.
    Definitieve fouten (bijvoorbeeld 401, 403 zonder rate-limit, 404 en 409)
    worden direct als begrijpelijke fout teruggegeven.
    """
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        "https://api.github.com" + endpoint, data=body, method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": "Bearer " + token,
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "Examenverwerker-GitHub-Synchronisatie",
            **({"Content-Type": "application/json"} if body is not None else {}),
        },
    )

    for attempt in range(1, MAX_REQUEST_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                raw = response.read()
                return json.loads(raw.decode("utf-8")) if raw else {}
        except urllib.error.HTTPError as exc:
            try:
                raw_error = exc.read().decode("utf-8")
                detail = json.loads(raw_error).get("message", "")
            except Exception:
                detail = ""

            # GitHub gebruikt 403 ook voor rate limiting. Alleen in dat
            # herkenbare geval behandelen we de fout als tijdelijk.
            headers = exc.headers or {}
            rate_limited = (
                exc.code == 403
                and (
                    headers.get("X-RateLimit-Remaining") == "0"
                    or headers.get("Retry-After") is not None
                )
            )
            retryable = exc.code in (408, 429, 500, 502, 503, 504) or rate_limited
            if retryable and attempt < MAX_REQUEST_ATTEMPTS:
                wait_seconds = None
                retry_after = headers.get("Retry-After")
                reset_at = headers.get("X-RateLimit-Reset")
                try:
                    if retry_after is not None:
                        wait_seconds = float(retry_after)
                    elif rate_limited and reset_at is not None:
                        wait_seconds = float(reset_at) - time.time()
                except (TypeError, ValueError):
                    wait_seconds = None
                if wait_seconds is None:
                    wait_seconds = min(2 ** attempt, 30)
                wait_seconds = max(1.0, min(float(wait_seconds), 60.0))
                LOGGER.warning(
                    "Tijdelijke GitHub-fout HTTP %s bij %s %s; poging %s/%s over %.1f seconden.",
                    exc.code, method, endpoint, attempt, MAX_REQUEST_ATTEMPTS, wait_seconds,
                )
                time.sleep(wait_seconds)
                continue

            if exc.code in (401, 403):
                message = "GitHub weigert toegang. Controleer het token en de Contents-rechten (read/write)."
            elif exc.code == 404:
                message = "Repository of branch niet gevonden. Controleer naam en toegangsrechten."
            elif exc.code == 409:
                message = "De GitHub-branch is ondertussen gewijzigd. Probeer opnieuw."
            else:
                message = f"GitHub gaf HTTP {exc.code} terug."
            retry_note = (
                f" Na {attempt} pogingen."
                if retryable and attempt >= MAX_REQUEST_ATTEMPTS else ""
            )
            raise GitHubSyncError(message + retry_note + ((" " + detail) if detail else "")) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt < MAX_REQUEST_ATTEMPTS:
                wait_seconds = min(2 ** attempt, 30)
                LOGGER.warning(
                    "GitHub-netwerkverzoek %s %s mislukte; poging %s/%s over %s seconden: %s",
                    method, endpoint, attempt, MAX_REQUEST_ATTEMPTS, wait_seconds, exc,
                )
                time.sleep(wait_seconds)
                continue
            raise GitHubSyncError(
                f"GitHub is na {attempt} pogingen niet bereikbaar. De gegevens blijven lokaal bewaard."
            ) from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GitHubSyncError("GitHub stuurde een ongeldig API-antwoord terug.") from exc

    raise GitHubSyncError("Het GitHub-verzoek is onverwacht afgebroken.")


def _repo_name(value: str) -> str:
    value = str(value or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value):
        raise GitHubSyncError("Vul de repository in als eigenaar/repository.")
    return value


def save_configuration(root: Path, repository: str, token: str, branch: str = DEFAULT_BRANCH) -> dict:
    """Test de verbinding en sla het geheim uitsluitend in de OS-kluis op."""
    repository = _repo_name(repository)
    branch = str(branch or DEFAULT_BRANCH).strip()
    if not re.fullmatch(r"[A-Za-z0-9._/-]{1,120}", branch) or branch.startswith("/"):
        raise GitHubSyncError("De branchnaam is ongeldig.")
    # Deze ontwikkel- en beoordelingsronde is bewust aan één branch gebonden.
    # Voorkom dat een oude lokale configuratie of een handmatige wijziging
    # gegevens naar main of een andere tak stuurt.
    if branch != DEFAULT_BRANCH:
        raise GitHubSyncError(
            f"Voor deze synchronisatie is uitsluitend branch '{DEFAULT_BRANCH}' toegestaan."
        )
    try:
        import keyring
    except ImportError as exc:
        raise GitHubSyncError("De beveiligde sleutelkluis is niet geïnstalleerd.") from exc
    if not _secure_keyring(keyring):
        raise GitHubSyncError("Windows Credential Manager is niet beschikbaar; token niet opgeslagen.")
    token = str(token or "").strip() or keyring.get_password(SERVICE_NAME, repository) or ""
    if not token:
        raise GitHubSyncError("Vul een GitHub-token in om de verbinding te testen.")
    info = _request(token, "GET", "/repos/" + repository)
    if not (info.get("permissions") or {}).get("push", False):
        raise GitHubSyncError("Het GitHub-account heeft geen schrijfrechten op deze repository.")

    # Controleer de exacte branch vóórdat token en configuratie worden opgeslagen.
    # Zonder deze controle kon een typefout later een nieuwe branch vanaf main
    # laten aanmaken, waardoor de synchronisatie ongemerkt op de verkeerde
    # ontwikkeltak terechtkwam.
    encoded_branch = urllib.parse.quote(branch, safe="")
    try:
        _request(token, "GET", f"/repos/{repository}/git/ref/heads/{encoded_branch}")
    except GitHubSyncError as exc:
        if "niet gevonden" not in str(exc):
            raise
        raise GitHubSyncError(
            f"De branch '{branch}' bestaat niet in {repository}. "
            "Controleer de branchnaam; er wordt geen branch vanaf main aangemaakt."
        ) from exc

    try:
        keyring.set_password(SERVICE_NAME, repository, token)
    except Exception as exc:
        raise GitHubSyncError("Het GitHub-token kon niet veilig in Windows Credential Manager worden opgeslagen.") from exc
    _write(root / CONFIG, {
        "repository": repository, "branch": branch, "configured_at": _now(),
        "repository_visibility": info.get("visibility", "unknown"),
    })
    return get_status(root)


def get_status(root: Path) -> dict:
    """Lees de synchronisatiestatus, inclusief herstelbare voortgangsgegevens."""
    config = _config(root)
    status = _read(root / STATUS, {})
    # Een geforceerd afgesloten programma kan een oude status 'running'
    # achterlaten. Bij een nieuwe start bestaat de vorige thread niet meer;
    # markeer die synchronisatie dan als onderbroken. De reeds gecommitte
    # batches zijn in STATE vastgelegd en worden bij hervatten overgeslagen.
    if status.get("running"):
        active_thread = _thread is not None and _thread.is_alive()
        if not active_thread:
            status.update({
                "running": False,
                "last_status": "interrupted",
                "last_message": (
                    "De synchronisatie is onderbroken. Start opnieuw; reeds "
                    "gesynchroniseerde batches worden overgeslagen."
                ),
            })
            _write(root / STATUS, status)
    repository = str(config.get("repository") or "")
    stored_branch = str(config.get("branch") or DEFAULT_BRANCH)
    branch_is_allowed = stored_branch == DEFAULT_BRANCH
    available = False
    if repository:
        try:
            import keyring
            available = bool(_secure_keyring(keyring) and keyring.get_password(SERVICE_NAME, repository))
        except Exception:
            available = False
    return {
        "configured": bool(repository and available and branch_is_allowed),
        "repository": repository,
        # Toon de toegestane branch zodat een oude configuratie die nog main
        # bevat via het instellingenvenster veilig kan worden bijgewerkt.
        "branch": DEFAULT_BRANCH,
        "visibility": config.get("repository_visibility", "unknown"),
        "running": bool(status.get("running", False)),
        "last_status": status.get("last_status", "not_started"),
        "last_message": status.get("last_message", ""),
        "last_sync_at": status.get("last_sync_at"),
        "last_commit": status.get("last_commit"),
        "files_uploaded": int(status.get("files_uploaded", 0) or 0),
        "bytes_uploaded": int(status.get("bytes_uploaded", 0) or 0),
        "warnings": status.get("warnings", []),
        "total_files": int(status.get("total_files", 0) or 0),
        "completed_files": int(status.get("completed_files", 0) or 0),
        "remaining_files": int(status.get("remaining_files", 0) or 0),
        "total_bytes": int(status.get("total_bytes", 0) or 0),
        "uploaded_bytes": int(status.get("uploaded_bytes", 0) or 0),
        "progress_percent": int(status.get("progress_percent", 0) or 0),
        "current_file": str(status.get("current_file") or ""),
        "batch_number": int(status.get("batch_number", 0) or 0),
        "total_batches": int(status.get("total_batches", 0) or 0),
    }


def _status(root: Path, **updates: Any) -> None:
    current = _read(root / STATUS, {})
    current.update(updates)
    current["updated_at"] = _now()
    _write(root / STATUS, current)


def _attribution(path: Path, document: dict) -> dict:
    """Lees auteursveld en instantievermeldingen; leid geen auteurschap af uit een logo."""
    result = {
        "filename": document.get("filename") or path.name,
        "source_sha256": document.get("sha256"),
        "page_count": document.get("page_count"),
        "author": None,
        "author_source": None,
        "organisations_mentioned": [],
        "pdf_title": None,
        "pdf_creator": None,
        "pdf_producer": None,
        "source_url": None,
        "attribution_status": "controle_nodig",
    }
    try:
        with fitz.open(path) as pdf:
            info = pdf.metadata or {}
            result["pdf_title"] = info.get("title") or None
            result["pdf_creator"] = info.get("creator") or None
            result["pdf_producer"] = info.get("producer") or None
            author = str(info.get("author") or "").strip()
            first_pages = "\n".join(pdf[i].get_text("text") for i in range(min(3, pdf.page_count)))
    except Exception as exc:
        # Bewaar alleen het fouttype; een foutmelding kan een lokaal
        # absoluut bestandspad bevatten en hoort niet in GitHub thuis.
        result["attribution_error"] = type(exc).__name__
        return result
    candidate_url = (document.get("metadata") or {}).get("source_url")
    if isinstance(candidate_url, str) and candidate_url.startswith(("https://", "http://")):
        result["source_url"] = candidate_url
    if author:
        result["author"] = author
        result["author_source"] = "PDF-metadata (author)"
        result["attribution_status"] = "auteur_vermeld"
    for label, pattern in (
        ("College voor Toetsen en Examens", r"College\s+voor\s+Toetsen\s+en\s+Examens"),
        ("CvTE", r"\bCvTE\b"), ("Cito", r"\bCito\b"),
        ("Stichting Cito", r"Stichting\s+Cito"),
    ):
        if re.search(pattern, first_pages, re.IGNORECASE) and label not in result["organisations_mentioned"]:
            result["organisations_mentioned"].append(label)
    if not author and result["organisations_mentioned"]:
        result["author_source"] = "Geen expliciet auteursveld; instantie aangetroffen op eerste pagina's"
        result["attribution_status"] = "instantie_vermeld_auteur_niet_bevestigd"
    return result


def _source_markdown(title: str, key: str, sources: list[dict]) -> str:
    lines = [
        f"# Bronvermelding — {title}", "",
        f"Examenidentificatie: {key}", "",
        "Automatisch samengesteld uit PDF-metadata en de eerste drie pagina's. Een vermelding",
        "van CvTE of Cito is niet automatisch bewijs van de juridische auteursrol.", "",
    ]
    for item in sources:
        lines.extend([
            f"## {item['filename']}", "",
            f"- Auteur volgens PDF-metadata: {item.get('author') or 'Niet expliciet vermeld'}",
            f"- Herkomst auteursvermelding: {item.get('author_source') or 'Niet vastgesteld'}",
            f"- Genoemde instanties: {', '.join(item.get('organisations_mentioned') or []) or 'Geen herkend'}",
            f"- Titel PDF: {item.get('pdf_title') or 'Niet vermeld'}",
            f"- Pagina's: {item.get('page_count') or 'Onbekend'}",
            f"- SHA-256: {item.get('source_sha256') or 'Onbekend'}",
            f"- Bron-URL: {item.get('source_url') or 'Niet vastgelegd'}",
            f"- Status: {item.get('attribution_status')}", "",
        ])
    return "\n".join(lines).rstrip() + "\n"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _snapshot(root: Path, store: Any) -> tuple[dict[str, bytes], list[str]]:
    """Verzamel bevestigde examens, originele PDF's, stitched beelden, snippets en leerdata.

    De synchronisatiemanifestatie bewaart twee hashes wanneer een bestand
    tijdens het uploaden wordt omgezet. De sha256 controleert dan de bytes
    die werkelijk op GitHub staan; source_sha256 blijft verwijzen naar
    het oorspronkelijke lokale bestand. Daardoor kan een PNG die wegens de
    GitHub-limiet als JPEG is geüpload nog steeds met de lokale workflow-
    evidence worden vergeleken.
    """
    # Neem alle imports mee in de gegevensback-up, ook wanneer metadata of
    # fragmentreview nog niet is bevestigd. Juist onafgerond werk moet op een
    # tweede computer hervatbaar blijven. De leerexport en bronregisters blijven
    # daarentegen beperkt tot bevestigde examens.
    all_exams = [
        exam for row in store.list_exams()
        if (exam := store.get_exam(row["id"])) is not None
    ]
    exams = [exam for exam in all_exams if bool(exam.get("confirmed"))]
    # De volledige dataset bevat de afgeronde workflow-evidence. De aanvullende
    # diagnostiek is bewust inhoudsvrij: aantallen, discrete detectorfeatures,
    # onafhankelijke examendekking en layoutfamilies. Daardoor kan een reviewer
    # snel zien waar bewijs ontbreekt zonder eerst alle casusbestanden te openen.
    feedback_records = store.list_fragment_feedback()
    dataset = build_exam_learning_dataset(exams, feedback_records)
    completed_step_counts: dict[str, int] = {}
    for exported_exam in dataset.get("exams", []):
        for step_key, step in (exported_exam.get("steps") or {}).items():
            if step.get("status") == "complete":
                completed_step_counts[step_key] = completed_step_counts.get(step_key, 0) + 1
    diagnostics = {
        "schema_version": "1.0",
        "dataset": {
            "exam_count": dataset.get("exam_count", 0),
            "reviewed_exam_count": dataset.get("reviewed_exam_count", 0),
            "holdout_candidate_count": dataset.get("holdout_candidate_count", 0),
            "feedback_record_count": dataset.get("feedback_record_count", 0),
            "completed_step_exam_counts": dict(sorted(completed_step_counts.items())),
        },
        "feedback_summary": summarize_records(feedback_records),
        "independent_exam_summary": independent_exam_summary(feedback_records),
        "regression_case_inventory": build_regression_case_inventory(feedback_records),
        "layout_family_summary": layout_family_summary(feedback_records),
        "policy": {
            "contains_question_or_answer_text": False,
            "contains_local_paths_or_ids": False,
            "contains_pseudonymous_regression_features": True,
            "no_automatic_detector_changes": True,
            "teacher_review_required": True,
        },
    }
    files: dict[str, bytes] = {}
    # Houd de hash van de lokale bron apart van de hash van het uploadbestand.
    # Meestal zijn ze gelijk; bij een PNG-naar-JPEG-conversie verschillen ze.
    source_hashes: dict[str, str] = {}
    register = []
    warnings: list[str] = []
    for exam in all_exams:
        local_id = str(exam.get("id") or "")
        key = _pseudonymous_exam_key(local_id, exam.get("documents", []))
        if not key:
            warnings.append(f"{exam.get('title')}: geen stabiele examenidentiteit; overgeslagen.")
            continue
        exam_root = (root / "exams" / local_id).resolve()
        exams_root = (root / "exams").resolve()
        if exams_root not in exam_root.parents or not exam_root.is_dir():
            warnings.append(f"{exam.get('title')}: lokale examenmap ontbreekt.")
            continue

        sources = []
        for doc in exam.get("documents", []):
            path = (root / str(doc.get("relative_path") or "")).resolve()
            sources.append(_attribution(path, doc) if path.is_file() else {
                "filename": doc.get("filename"), "source_sha256": doc.get("sha256"),
                "attribution_status": "bronbestand_ontbreekt", "author": None,
                "organisations_mentioned": [],
            })
        entry = {
            "exam_key": key, "title": str(exam.get("title") or ""),
            "metadata": exam.get("metadata") or {}, "sources": sources,
        }
        if exam.get("confirmed"):
            register.append(entry)

        for local_file in sorted(exam_root.rglob("*")):
            if not local_file.is_file():
                continue
            if any(part.startswith(".") or part == "__pycache__" for part in local_file.parts):
                continue
            # Synchroniseer alleen reproduceerbare bron-/beeldbestanden en
            # gestructureerde JSON-evidence. Losse TXT-bestanden kunnen
            # willekeurige lokale notities of logs bevatten en zijn niet nodig:
            # tekstuele review-evidence staat al in de gecontroleerde dataset.
            if local_file.suffix.lower() not in {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".json"}:
                continue
            try:
                raw = local_file.read_bytes()
                relative = local_file.relative_to(exam_root).as_posix()
                # Leg de bronhash vast vóór eventuele normalisatie. De lokale
                # bron wordt nooit aangepast; het manifest bewaart zowel de
                # hash van het origineel als die van de gesynchroniseerde bytes.
                source_sha256 = _sha(raw)
                if local_file.suffix.lower() == ".json":
                    # JSON-caches kunnen lokale paden, tijdelijke afbeeldings-
                    # URL's of base64-previewdata bevatten. Verwijder die velden
                    # recursief voordat het bestand naar de openbare repository
                    # gaat. Ongeldige JSON wordt uit voorzorg niet geüpload.
                    try:
                        parsed = json.loads(raw.decode("utf-8"))
                        sanitised = _remove_local_storage_details(parsed)
                        raw = json.dumps(
                            sanitised, ensure_ascii=False, indent=2
                        ).encode("utf-8")
                    except (UnicodeDecodeError, ValueError, TypeError):
                        warnings.append(
                            f"{local_file.name}: JSON kon niet veilig worden gelezen en is overgeslagen."
                        )
                        continue
            except OSError as exc:
                # OSError-teksten kunnen een absoluut lokaal pad bevatten.
                # Bewaar daarom alleen de bestandsnaam en foutklasse in GitHub.
                warnings.append(
                    f"{local_file.name}: bestand kon niet worden gelezen "
                    f"({type(exc).__name__})."
                )
                continue
            remote = f"{SYNC_DATA_DIR}/exams/{key}/{relative}"
            # Zeer grote stitched PNG's krijgen een JPEG-kopie met dezelfde pixelafmetingen.
            if len(raw) > MAX_BLOB and local_file.name == "exam-long.png":
                try:
                    with Image.open(BytesIO(raw)) as image:
                        converted = BytesIO()
                        image.convert("RGB").save(converted, format="JPEG", quality=92, optimize=True)
                        raw = converted.getvalue()
                    remote = remote[:-4] + ".jpg"
                    warnings.append(f"{relative}: als JPEG-kopie gesynchroniseerd om binnen de GitHub-bestandslimiet te blijven.")
                except Exception as exc:
                    warnings.append(f"{relative}: JPEG-conversie mislukt ({exc}).")
                    continue
            if len(raw) > MAX_BLOB:
                warnings.append(f"{relative}: groter dan 45 MB en niet gesynchroniseerd.")
                continue
            files[remote] = raw
            source_hashes[remote] = source_sha256

        source_markdown_path = f"{SYNC_DATA_DIR}/exams/{key}/BRONVERMELDING.md"
        source_markdown = _source_markdown(
            str(exam.get("title") or "Examen"), key, sources
        ).encode("utf-8")
        files[source_markdown_path] = source_markdown
        source_hashes[source_markdown_path] = _sha(source_markdown)

        attribution_path = f"{SYNC_DATA_DIR}/exams/{key}/bronvermelding.json"
        attribution_json = json.dumps(entry, ensure_ascii=False, indent=2).encode("utf-8")
        files[attribution_path] = attribution_json
        source_hashes[attribution_path] = _sha(attribution_json)

    # Maak een consistente, volledige momentopname van SQLite via de
    # officiële backup-API. De actieve database zelf wordt nooit gekopieerd:
    # WAL-pagina's kunnen anders ontbreken. Gzip houdt de overdracht compact.
    # Het tijdelijke bestand staat buiten de gegevensmap en wordt na gebruik
    # verwijderd; er blijft dus geen tweede lokale database achter.
    with tempfile.TemporaryDirectory(prefix="examenverwerker-sync-") as temporary:
        database_file = Path(temporary) / "database-snapshot.sqlite3"
        store.backup_to(database_file)
        database_bytes = database_file.read_bytes()

    compressed_database = gzip.compress(database_bytes, compresslevel=6, mtime=0)
    if len(compressed_database) > MAX_BLOB:
        raise GitHubSyncError(
            "De gecomprimeerde databaseback-up is groter dan 45 MB. "
            "Er is niets als volledig gesynchroniseerd gemarkeerd; "
            "de database moet eerst veilig in kleinere delen worden opgeslagen."
        )
    database_path = f"{SYNC_DATA_DIR}/database-snapshot.sqlite3.gz"
    files[database_path] = compressed_database
    database_snapshot = {
        "format": "sqlite3+gzip",
        "schema_version": 1,
        "path": database_path,
        "sha256": _sha(database_bytes),
        "compressed_sha256": _sha(compressed_database),
        "size_bytes": len(database_bytes),
        "compressed_size_bytes": len(compressed_database),
    }

    register_data = {
        "schema_version": "1.0",
        "exam_count": len(register), "exams": register,
        "policy": {
            "pdf_author_metadata_is_primary": True,
            "organisation_mentions_are_not_automatically_legal_authorship": True,
            "unknown_authors_are_flagged": True,
        },
    }
    files[f"{SYNC_DATA_DIR}/bronnenregister.json"] = json.dumps(register_data, ensure_ascii=False, indent=2).encode("utf-8")
    files[f"{SYNC_DATA_DIR}/BRONVERMELDINGEN.md"] = (
        "# Bronvermeldingen\n\nPer examen staat een afzonderlijk bestand BRONVERMELDING.md. "
        "Het centrale register vermeldt de auteur volgens de PDF-metadata en instanties "
        "die op de eerste pagina's zijn aangetroffen.\n\n"
        + "\n".join(f"- {item['exam_key']} — {item['title']}" for item in register) + "\n"
    ).encode("utf-8")
    files[f"{SYNC_DATA_DIR}/learning/examenverwerker-leerdataset.json"] = json.dumps(
        dataset, ensure_ascii=False, indent=2
    ).encode("utf-8")
    files[f"{SYNC_DATA_DIR}/learning/diagnostics.json"] = json.dumps(
        diagnostics, ensure_ascii=False, indent=2
    ).encode("utf-8")
    files[f"{SYNC_DATA_DIR}/README.md"] = (
        "# Examenverwerker — gesynchroniseerde data\n\n"
        "Deze repository bevat bevestigde bron-PDF's, stitched afbeeldingen, snippets, "
        "workflow-evidence en gecontroleerde leerdata. De compacte, inhoudsvrije "
        "diagnostiek staat in learning/diagnostics.json. De bronvermeldingen staan in "
        "bronnenregister.json en BRONVERMELDINGEN.md. Daarnaast bevat deze map "
        "een gecomprimeerde, consistente SQLite-momentopname met examenmetadata, "
        "workflowvoortgang, tussentijdse correcties, publicaties en leerfeedback. "
        "Ook nog niet bevestigde imports worden voor herstel meegenomen. Tokens, "
        "configuratie en absolute lokale bestandspaden worden niet opgenomen. "
        "JSON-caches worden vóór upload opgeschoond; losse TXT-bestanden worden "
        "uitgesloten.\n\n"
        "LET OP: deze repository kan openbaar zijn en bevat examenmateriaal en "
        "mogelijk geëxtraheerde exameninhoud. Synchroniseer dit alleen als delen "
        "van het materiaal is toegestaan; voeg nooit leerlinggegevens of "
        "persoonsgegevens toe.\n"
    ).encode("utf-8")
    manifest = {
        "schema_version": "1.0",
        "file_count": len(files),
        "files": [
            {
                "path": path,
                # Hash van de bytes die GitHub daadwerkelijk ontvangt.
                "sha256": _sha(data),
                # Hash van het lokale origineel; bij gewone bestanden gelijk
                # aan sha256, bij geconverteerde PNG's de oorspronkelijke PNG-hash.
                "source_sha256": source_hashes.get(path, _sha(data)),
                "size_bytes": len(data),
            }
            for path, data in sorted(files.items())
        ],
        "learning_dataset_schema": dataset.get("schema_version"),
        # Deze metadata maakt de databaseback-up controleerbaar en later
        # herstelbaar zonder ooit het actieve SQLite-bestand te uploaden.
        "database_snapshot": database_snapshot,
    }
    files[f"{SYNC_DATA_DIR}/sync-manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    return files, warnings


def _branch_head(token: str, repository: str, branch: str) -> str:
    """Lees uitsluitend de expliciet geconfigureerde branch.

    Een ontbrekende branch is een configuratiefout. Automatisch terugvallen op
    de repository-defaultbranch of een branch vanaf main creëren is onveilig:
    dat kan code- en praktijkdata op een andere ontwikkeltak laten belanden.
    """
    encoded = urllib.parse.quote(branch, safe="")
    try:
        ref = _request(token, "GET", f"/repos/{repository}/git/ref/heads/{encoded}")
    except GitHubSyncError as exc:
        if "niet gevonden" not in str(exc):
            raise
        raise GitHubSyncError(
            f"De ingestelde branch '{branch}' bestaat niet in {repository}. "
            "De synchronisatie is afgebroken; er wordt geen branch vanaf main aangemaakt "
            "en er is niets naar een andere branch geschreven."
        ) from exc
    return str(ref["object"]["sha"])


def _make_batches(files: dict[str, bytes]) -> list[dict[str, bytes]]:
    """Verdeel gewijzigde bestanden in kleine, deterministische uploadbatches.

    De bytegrens geldt voor de onbewerkte inhoud. Een individueel bestand dat
    groter is dan de batchgrens krijgt een eigen batch; het wordt nooit samen
    met andere blobs in één grote commit geplaatst.
    """
    batches: list[dict[str, bytes]] = []
    current: dict[str, bytes] = {}
    current_bytes = 0
    for path, data in sorted(files.items()):
        size = len(data)
        if current and (
            len(current) >= MAX_BATCH_FILES
            or current_bytes + size > MAX_BATCH_BYTES
        ):
            batches.append(current)
            current = {}
            current_bytes = 0
        current[path] = data
        current_bytes += size
    if current:
        batches.append(current)
    return batches


def _commit_batch(
    token: str,
    repository: str,
    branch: str,
    batch: dict[str, bytes],
    batch_number: int,
    total_batches: int,
) -> str:
    """Maak één kleine commit voor een batch en geef de commit-hash terug.

    De actuele branch-head wordt per batch opnieuw opgehaald. Daardoor bouwen
    vervolgbatches op de laatst aangemaakte commit en worden externe updates
    niet bewust overschreven.
    """
    head = _branch_head(token, repository, branch)
    commit_info = _request(token, "GET", f"/repos/{repository}/git/commits/{head}")
    # Iedere blob kan onafhankelijk worden aangemaakt. Upload daarom met
    # een begrensde threadpool; executor.map bewaart de invoervolgorde zodat
    # de uiteindelijke Git-tree reproduceerbaar blijft. Bij een fout wordt
    # de batch niet gecommit en kan de volgende synchronisatie veilig hervatten.
    def upload_blob(item: tuple[str, bytes]) -> tuple[str, str]:
        path, data = item
        blob = _request(token, "POST", f"/repos/{repository}/git/blobs", {
            "content": base64.b64encode(data).decode("ascii"),
            "encoding": "base64",
        })
        return path, str(blob["sha"])

    entries = []
    with ThreadPoolExecutor(max_workers=MAX_PARALLEL_BLOBS) as executor:
        for path, blob_sha in executor.map(upload_blob, sorted(batch.items())):
            entries.append({
                "path": path, "mode": "100644", "type": "blob", "sha": blob_sha,
            })

    tree = _request(token, "POST", f"/repos/{repository}/git/trees", {
        "base_tree": commit_info["tree"]["sha"],
        "tree": entries,
    })
    commit = _request(token, "POST", f"/repos/{repository}/git/commits", {
        "message": (
            f"Synchroniseer examenbestanden (batch {batch_number}/{total_batches}) "
            + _now()
        ),
        "tree": tree["sha"],
        "parents": [head],
    })
    try:
        _request(token, "PATCH", f"/repos/{repository}/git/refs/heads/{urllib.parse.quote(branch, safe='')}", {
            "sha": commit["sha"], "force": False,
        })
    except GitHubSyncError:
        # Een gateway kan een 502 teruggeven nadat GitHub de branch-update
        # al heeft uitgevoerd. Controleer de actuele head voordat we de batch
        # als mislukt markeren; zo voorkomen we een onnodige dubbele commit.
        try:
            actual_head = _branch_head(token, repository, branch)
        except Exception:
            raise
        if actual_head != str(commit["sha"]):
            raise
    return str(commit["sha"])


def synchronise(root: Path, store: Any) -> dict:
    """Upload wijzigingen in kleine commits en leg elke geslaagde batch vast.

    De lokale SQLite-database blijft de bron van waarheid. Na iedere batch
    wordt de hashstaat atomisch opgeslagen. Als de app of verbinding daarna
    uitvalt, bevat STATE dus al de bestanden van de afgeronde batches en
    worden die bij de volgende synchronisatie niet opnieuw geüpload.
    """
    config = _config(root)
    repository = _repo_name(config.get("repository", ""))
    branch = str(config.get("branch") or DEFAULT_BRANCH)
    if branch != DEFAULT_BRANCH:
        raise GitHubSyncError(
            f"Synchronisatie geblokkeerd: alleen branch '{DEFAULT_BRANCH}' is toegestaan. "
            "Open de synchronisatie-instellingen en sla de verbinding opnieuw op."
        )
    token = _token(repository)
    files, warnings = _snapshot(root, store)
    state = _read(root / STATE, {})
    if not isinstance(state, dict) or state.get("repository") != repository or state.get("branch") != branch:
        state = {"repository": repository, "branch": branch, "files": {}}
    previous = state.get("files") or {}
    changed = {
        path: data for path, data in files.items()
        if previous.get(path) != _sha(data)
    }

    if not changed:
        result = {
            "running": False,
            "last_status": "up_to_date",
            "last_message": "GitHub bevat al de meest recente bevestigde gegevens.",
            "last_sync_at": _now(),
            "files_uploaded": 0,
            "bytes_uploaded": 0,
            "warnings": warnings,
            "total_files": 0,
            "completed_files": 0,
            "remaining_files": 0,
            "total_bytes": 0,
            "uploaded_bytes": 0,
            "progress_percent": 100,
            "current_file": "",
            "batch_number": 0,
            "total_batches": 0,
        }
        _status(root, **result)
        return result

    batches = _make_batches(changed)
    total_files = len(changed)
    total_bytes = sum(len(data) for data in changed.values())
    uploaded_files = 0
    uploaded_bytes = 0
    committed_hashes = dict(previous)

    # De voortgang wordt vóór de eerste netwerkactie opgeslagen. Ook wanneer
    # de eerste blob mislukt, ziet de gebruiker daardoor aantallen en status.
    _status(
        root,
        running=True,
        last_status="running",
        last_message=f"{total_files} gewijzigde bestanden verdeeld over {len(batches)} batches.",
        files_uploaded=0,
        bytes_uploaded=0,
        total_files=total_files,
        completed_files=0,
        remaining_files=total_files,
        total_bytes=total_bytes,
        uploaded_bytes=0,
        progress_percent=0,
        current_file=next(iter(sorted(changed))),
        batch_number=0,
        total_batches=len(batches),
        warnings=warnings,
    )

    last_commit = state.get("last_commit")
    for batch_number, batch in enumerate(batches, start=1):
        first_path = next(iter(sorted(batch)))
        _status(
            root,
            running=True,
            last_status="running",
            last_message=(
                f"Batch {batch_number} van {len(batches)}: "
                f"{len(batch)} bestanden worden geüpload."
            ),
            completed_files=uploaded_files,
            remaining_files=total_files - uploaded_files,
            uploaded_bytes=uploaded_bytes,
            progress_percent=round(100 * uploaded_bytes / max(1, total_bytes)),
            current_file=first_path,
            batch_number=batch_number,
            total_batches=len(batches),
        )

        last_commit = _commit_batch(
            token, repository, branch, batch, batch_number, len(batches)
        )

        # Schrijf na iedere geslaagde commit een atomische checkpoint. Een
        # crash vóór deze write kan hoogstens één batch opnieuw laten uploaden.
        for path, data in batch.items():
            committed_hashes[path] = _sha(data)
        state = {
            "repository": repository,
            "branch": branch,
            "last_commit": last_commit,
            "files": committed_hashes,
        }
        _write(root / STATE, state)

        batch_bytes = sum(len(data) for data in batch.values())
        uploaded_files += len(batch)
        uploaded_bytes += batch_bytes
        _status(
            root,
            running=True,
            last_status="running",
            last_message=(
                f"Batch {batch_number} van {len(batches)} afgerond; "
                f"{uploaded_files} van {total_files} bestanden gesynchroniseerd."
            ),
            last_commit=last_commit,
            files_uploaded=uploaded_files,
            bytes_uploaded=uploaded_bytes,
            completed_files=uploaded_files,
            remaining_files=total_files - uploaded_files,
            uploaded_bytes=uploaded_bytes,
            progress_percent=round(100 * uploaded_bytes / max(1, total_bytes)),
            current_file="",
            batch_number=batch_number,
            total_batches=len(batches),
        )

    # De complete snapshot is nu bevestigd. Bewaar ook hashes van bestanden
    # die al vóór deze implementatie op GitHub stonden, zodat de lokale
    # checkpoint na de migratie weer een volledige inventaris bevat.
    # Leg de hash van de database-inhoud apart vast. Een latere computer kan
    # daarmee vaststellen of de lokale database nog gelijk is aan de laatst
    # bevestigde remote basis voordat een herstelactie wordt toegestaan.
    database_metadata = {}
    try:
        sync_manifest = json.loads(
            files[f"{SYNC_DATA_DIR}/sync-manifest.json"].decode("utf-8")
        )
        database_metadata = sync_manifest.get("database_snapshot") or {}
    except (KeyError, UnicodeDecodeError, ValueError, TypeError):
        # Testdoubles en oudere snapshots kunnen nog geen database-manifest
        # bevatten. In dat geval wordt geen herstelbasis verzonnen.
        database_metadata = {}

    state_payload = {
        "repository": repository,
        "branch": branch,
        "last_commit": last_commit,
        "files": {path: _sha(data) for path, data in files.items()},
    }
    if database_metadata.get("sha256"):
        state_payload["database_sha256"] = database_metadata["sha256"]
        state_payload["database_snapshot_sha256"] = database_metadata.get(
            "compressed_sha256"
        )
    _write(root / STATE, state_payload)
    result = {
        "running": False,
        "last_status": "success",
        "last_message": (
            f"{uploaded_files} bestanden in {len(batches)} batches gesynchroniseerd "
            f"naar {repository}/{branch}."
        ),
        "last_sync_at": _now(),
        "last_commit": last_commit,
        "files_uploaded": uploaded_files,
        "bytes_uploaded": uploaded_bytes,
        "warnings": warnings,
        "total_files": total_files,
        "completed_files": total_files,
        "remaining_files": 0,
        "total_bytes": total_bytes,
        "uploaded_bytes": total_bytes,
        "progress_percent": 100,
        "current_file": "",
        "batch_number": len(batches),
        "total_batches": len(batches),
    }
    _status(root, **result)
    return result


def _background(root: Path, store: Any) -> None:
    global _thread, _sync_requested_again
    try:
        synchronise(root, store)
    except Exception as exc:
        LOGGER.exception("Automatische GitHub-synchronisatie is mislukt.")
        _status(root, running=False, last_status="error", last_message=str(exc), warnings=[])
    finally:
        # Als tijdens de upload nog een stap is afgerond, voer dan één
        # vervolgronde uit. Zo kan een drukke werksessie geen nieuwe evidence
        # missen doordat de vorige upload nog bezig was.
        with _lock:
            if _sync_requested_again:
                _sync_requested_again = False
                _status(
                    root,
                    running=True,
                    last_status="running",
                    last_message="De nieuwste wijzigingen worden in een vervolgronde gesynchroniseerd.",
                )
                _thread = threading.Thread(
                    target=_background,
                    args=(root, store),
                    name="examenverwerker-github-sync",
                    daemon=True,
                )
                _thread.start()
            else:
                _thread = None


def start_background_sync(root: Path, store: Any) -> bool:
    """Start of plan maximaal één vervolgronde; zonder configuratie blijft alles lokaal."""
    global _thread, _sync_requested_again
    if not _config(root).get("repository"):
        return False
    with _lock:
        if _thread and _thread.is_alive():
            _sync_requested_again = True
            _status(
                root,
                running=True,
                last_status="running",
                last_message="Er loopt een synchronisatie; de nieuwste wijzigingen zijn voor de volgende ronde ingepland.",
            )
            return False
        _status(
            root, running=True, last_status="running",
            last_message="Synchronisatie wordt voorbereid.",
            total_files=0, completed_files=0, remaining_files=0,
            total_bytes=0, uploaded_bytes=0, progress_percent=0,
            current_file="", batch_number=0, total_batches=0,
        )
        _thread = threading.Thread(
            target=_background,
            args=(root, store),
            name="examenverwerker-github-sync",
            daemon=True,
        )
        _thread.start()
    return True


def run_now(root: Path, store: Any) -> dict:
    if not _config(root).get("repository"):
        raise GitHubSyncError("Stel eerst de GitHub-repository en token in.")
    started = start_background_sync(root, store)
    return {
        "started": started,
        "message": "Synchronisatie gestart." if started else "Er loopt al een synchronisatie.",
        "status": get_status(root),
    }
