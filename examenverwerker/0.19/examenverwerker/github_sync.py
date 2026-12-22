"""Automatische synchronisatie van examenbestanden en databaseback-ups naar GitHub.

De app blijft lokaal werken. Na bevestiging van metadata of afronding van een
workflowstap worden gewijzigde bestanden en een consistente SQLite-back-up op
de achtergrond in kleine GitHub-commits gesynchroniseerd. Het actieve SQLite-
bestand, tokens en absolute lokale bestandspaden worden nooit rechtstreeks geüpload.
"""
from __future__ import annotations

import base64
import gzip
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import logging
import os
import re
import shutil
import sqlite3
import threading
import time
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import zlib
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path, PurePosixPath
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
DEFAULT_REPOSITORY = "aadpors/biologie-in-ontwikkeling"
LEGACY_SYNC_BRANCH = "bouw/examenverwerker-0.19-voorzichtig"
DEFAULT_BRANCH = "main"
# Alle door de runtime gemaakte bestanden blijven buiten de Bioscope-site-root.
SYNC_DATA_DIR = "examenverwerker/0.19/synced-data"
# De Git Database API ontvangt create-blob-inhoud als Base64 in JSON.
# Base64 vergroot de payload met circa een derde. Houd daarom ieder afzonderlijk
# blobverzoek ruim onder de praktische API-payloadgrens; de bron wordt zo nodig
# verliesvrij in delen opgeslagen en bij herstel met SHA-256 gecontroleerd.
MAX_BLOB = 6 * 1024 * 1024
MAX_CHUNK_BYTES = 6 * 1024 * 1024
MAX_BATCH_FILES = 10
# GitHub-blobverzoeken zijn onafhankelijk; begrensde paralleliteit versnelt uploads.
MAX_PARALLEL_BLOBS = 4
MAX_PARALLEL_DOWNLOADS = 8
MAX_BATCH_BYTES = 8 * 1024 * 1024
MAX_REQUEST_ATTEMPTS = 5
REQUEST_TIMEOUT_SECONDS = 180
_lock = threading.Lock()
_file_write_lock = threading.RLock()
_thread: threading.Thread | None = None
_sync_requested_again = False


class GitHubSyncError(RuntimeError):
    """Een begrijpelijke fout uit de synchronisatie of GitHub API."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _database_is_empty(database_path: Path) -> bool:
    """Return True only for a valid application database with no user records.

    A fresh installation creates its SQLite tables before the user configures
    GitHub. That empty database is not an existing local exam library and may
    safely be replaced by the remote snapshot. Any unknown schema or SQLite
    error is treated as non-empty so recovery fails closed.
    """
    required_tables = {
        "exams", "documents", "publication_versions",
        "fragment_learning_feedback", "steps", "step_reopen_baselines",
    }
    try:
        connection = sqlite3.connect(database_path)
        try:
            present_tables = {
                row[0] for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            if not required_tables.issubset(present_tables):
                return False
            for table in sorted(required_tables):
                if connection.execute(
                    f"SELECT 1 FROM {table} LIMIT 1"
                ).fetchone():
                    return False
            return True
        finally:
            connection.close()
    except sqlite3.Error:
        return False


def _is_transient_github_error(error: Exception) -> bool:
    """Herken tijdelijke netwerk- en rate-limitfouten.

    Een tijdelijke storing mag een nieuwe computer niet laten uploaden voordat
    de remote gegevens zijn opgehaald. De herstelcontrole wordt daarom opnieuw
    geprobeerd; een inhoudelijk conflict of ongeldige configuratie blijft
    daarentegen een harde blokkade.
    """
    message = str(error).lower()
    return (
        "niet bereikbaar" in message
        or "rate limit" in message
        or bool(re.search(r"\bhttp (?:408|429|5\d\d)\b", message))
    )


def _read(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return default


def _write(path: Path, value: Any) -> None:
    """Schrijf atomisch met unieke tijdelijke bestanden en Windows-retry.

    Meerdere achtergrondtaken kunnen tegelijk de status bijwerken. Een vaste
    '.tmp'-naam liet die schrijvers elkaar overschrijven. Een uniek tijdelijk
    bestand voorkomt die botsing; de lock ordent updates binnen dit proces.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, indent=2) + "\n"
    temporary_name = None
    with _file_write_lock:
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                prefix=f".{path.name}.",
                suffix=".tmp",
                dir=path.parent,
                delete=False,
            ) as temporary:
                temporary_name = temporary.name
                temporary.write(payload)
                temporary.flush()
                os.fsync(temporary.fileno())

            # Windows kan een doelbestand tijdelijk vergrendelen (bijv.
            # door antivirus of indexering). Probeer de atomische vervanging
            # opnieuw; geef bij een blijvende blokkade de fout door.
            for attempt in range(6):
                try:
                    os.replace(temporary_name, path)
                    temporary_name = None
                    return
                except PermissionError:
                    if attempt >= 5:
                        raise
                    time.sleep((0.1, 0.25, 0.5, 1.0, 2.0)[attempt])
        finally:
            if temporary_name:
                try:
                    Path(temporary_name).unlink(missing_ok=True)
                except OSError:
                    LOGGER.warning("Tijdelijk statusbestand kon niet worden verwijderd: %s", temporary_name)


def _config(root: Path) -> dict[str, Any]:
    value = _read(root / CONFIG, {})
    if not isinstance(value, dict):
        value = {}
    value.setdefault("repository", DEFAULT_REPOSITORY)

    # Bestaande 1.0-installaties synchroniseerden naar de aparte gegevensbranch.
    # Verhuis alleen de bekende oude configuratie van deze repository naar main;
    # behoud token (in Windows Credential Manager), repository en overige instellingen.
    if (
        str(value.get("repository") or "") == DEFAULT_REPOSITORY
        and str(value.get("branch") or "").strip() == LEGACY_SYNC_BRANCH
    ):
        value["branch"] = DEFAULT_BRANCH
        _write(root / CONFIG, value)

        # Verhuis tegelijk de content-hashcheckpoint naar dezelfde bestemming.
        # De oude branchdata is als identieke subtree naar main overgezet; door
        # de checkpoint te behouden blijven pending uploads en conflictcontrole
        # intact en wordt niet onnodig de volledige databibliotheek opnieuw geüpload.
        state_path = root / STATE
        state = _read(state_path, {})
        if (
            isinstance(state, dict)
            and str(state.get("repository") or "") == DEFAULT_REPOSITORY
            and str(state.get("branch") or "").strip() == LEGACY_SYNC_BRANCH
        ):
            state["branch"] = DEFAULT_BRANCH
            _write(state_path, state)
    else:
        value.setdefault("branch", DEFAULT_BRANCH)
    return value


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


def save_configuration(root: Path, repository: str = DEFAULT_REPOSITORY, token: str = "", branch: str = DEFAULT_BRANCH) -> dict:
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
    try:
        stored_token = keyring.get_password(SERVICE_NAME, repository) or ""
    except Exception:
        stored_token = ""
    token = str(token or "").strip() or stored_token
    if not token:
        raise GitHubSyncError("Geen token gevonden in Windows Credential Manager. Voer hieronder een GitHub-token in.")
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
    repository = str(config.get("repository") or DEFAULT_REPOSITORY)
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
        # Herstelstatus is afzonderlijk zichtbaar; een blokkade mag niet
        # verdwijnen achter de gewone uploadvoortgang.
        "restore_checked": bool(status.get("restore_checked", False)),
        "restore_blocked": bool(status.get("restore_blocked", False)),
        "remote_data_status": str(status.get("remote_data_status") or "not_checked"),
        "remote_data_message": str(status.get("remote_data_message") or ""),
        "restore_phase": str(status.get("restore_phase") or ""),
        "retry_attempt": int(status.get("retry_attempt", 0) or 0),
        "retry_in_seconds": int(status.get("retry_in_seconds", 0) or 0),
    }


def _status(root: Path, **updates: Any) -> None:
    # Houd lezen, samenvoegen en schrijven in één kritieke sectie. Alleen
    # de atomische bestandsvervanging serialiseren zou nog steeds toestaan
    # dat twee gelijktijdige statusupdates elkaars velden verliezen.
    with _file_write_lock:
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



def _manifest_source_files(manifest: dict) -> dict[str, str]:
    """Maak de bronhashindex, inclusief logische bestanden die uit chunks bestaan."""
    result = {}
    for item in manifest.get("files", []):
        if not isinstance(item, dict):
            continue
        path = str(item.get("path") or "")
        if path.startswith(f"{SYNC_DATA_DIR}/exams/"):
            result[path] = str(item.get("source_sha256") or item.get("sha256") or "")
    for item in manifest.get("chunked_files", []):
        if not isinstance(item, dict):
            continue
        path = str(item.get("path") or "")
        if path.startswith(f"{SYNC_DATA_DIR}/exams/"):
            result[path] = str(item.get("source_sha256") or item.get("sha256") or "")
    return result


def _store_snapshot_file(
    files: dict[str, bytes],
    source_hashes: dict[str, str],
    chunked_files: list[dict],
    remote_path: str,
    data: bytes,
    source_sha256: str | None = None,
) -> None:
    """Voeg een bestand toe of splits het verliesvrij op in API-veilige delen."""
    original_hash = source_sha256 or _sha(data)
    if len(data) <= MAX_BLOB:
        files[remote_path] = data
        source_hashes[remote_path] = original_hash
        return

    chunk_size = min(MAX_CHUNK_BYTES, MAX_BLOB)
    chunks = []
    for index, offset in enumerate(range(0, len(data), chunk_size), start=1):
        chunk = data[offset:offset + chunk_size]
        chunk_path = f"{remote_path}.part{index:04d}"
        chunk_hash = _sha(chunk)
        files[chunk_path] = chunk
        source_hashes[chunk_path] = chunk_hash
        chunks.append({
            "path": chunk_path,
            "sha256": chunk_hash,
            "size_bytes": len(chunk),
        })
    chunked_files.append({
        "path": remote_path,
        "sha256": _sha(data),
        "source_sha256": original_hash,
        "size_bytes": len(data),
        "chunks": chunks,
    })


def _snapshot(root: Path, store: Any) -> tuple[dict[str, bytes], list[str]]:
    """Verzamel alle examens, originele PDF's, stitched beelden, snippets en leerdata.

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
    chunked_files: list[dict] = []
    register = []
    warnings: list[str] = []
    for exam in all_exams:
        local_id = str(exam.get("id") or "")
        key = _stable_exam_key(
            local_id, exam.get("documents", []),
            str(exam.get("title") or ""), str(exam.get("created_at") or ""),
        )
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
            # Grote bestanden worden verliesvrij in opeenvolgende delen
            # opgeslagen. Daarmee blijft ook een bron-PDF boven 45 MB volledig
            # herstelbaar; er wordt geen lokale bron vervangen door een JPEG.
            _store_snapshot_file(
                files, source_hashes, chunked_files, remote, raw, source_sha256
            )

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

    # Bewaar de drie meest recente handmatige analysepakketten en alle
    # bijbehorende visuele grensoverlays. De JSON-rapporten en afbeeldingen
    # vormen samen één reproduceerbare reviewset; oudere sets blijven in de
    # Git-geschiedenis beschikbaar als aanvullende rollbackmogelijkheid.
    analysis_root = root / "learning-analysis"
    if analysis_root.is_dir():
        recent_reports = sorted(
            analysis_root.glob("analysis-*.json"),
            key=lambda item: item.name,
            reverse=True,
        )[:3]
        retained_prefixes = {
            f"{report.stem}-boundary-"
            for report in recent_reports
        }
        analysis_assets = list(recent_reports)
        analysis_assets.extend(
            overlay
            for overlay in sorted(analysis_root.glob("analysis-*-boundary-*.png"))
            if any(overlay.name.startswith(prefix) for prefix in retained_prefixes)
        )
        for analysis_file in sorted(analysis_assets, key=lambda item: item.name):
            if not analysis_file.is_file():
                continue
            remote_path = f"{SYNC_DATA_DIR}/learning-analysis/{analysis_file.name}"
            _store_snapshot_file(
                files, source_hashes, chunked_files,
                remote_path, analysis_file.read_bytes(),
            )

    # Maak een consistente, volledige momentopname van SQLite via de
    # officiële backup-API. De actieve database zelf wordt nooit gekopieerd:
    # WAL-pagina's kunnen anders ontbreken. Gzip houdt de overdracht compact.
    # Het tijdelijke bestand staat buiten de gegevensmap en wordt na gebruik
    # verwijderd; er blijft dus geen tweede lokale database achter.
    with tempfile.TemporaryDirectory(prefix="examenverwerker-sync-") as temporary:
        database_file = Path(temporary) / "database-snapshot.sqlite3"
        store.backup_to(database_file)
        # Verwijder computergebonden exam-ID's en SQLite-rij-ID's uit de
        # remote kopie; de lokale database blijft volledig ongewijzigd.
        _normalise_database_file(database_file)
        database_bytes = database_file.read_bytes()

    compressed_database = gzip.compress(database_bytes, compresslevel=6, mtime=0)
    database_path = f"{SYNC_DATA_DIR}/database-snapshot.sqlite3.gz"
    _store_snapshot_file(
        files, source_hashes, chunked_files,
        database_path, compressed_database, _sha(compressed_database),
    )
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
    learning_dataset_path = f"{SYNC_DATA_DIR}/learning/examenverwerker-leerdataset.json"
    learning_dataset_bytes = json.dumps(
        dataset, ensure_ascii=False, indent=2
    ).encode("utf-8")
    # De bevestigde leerdataset kan tientallen MiB groot worden. Deze werd
    # eerder rechtstreeks aan files toegevoegd en passeerde daardoor de
    # algemene chunkhelper voor examendocumenten en databaseback-ups.
    # Gebruik dezelfde manifest-/SHA-256-chunkroute als voor alle grote
    # bestanden, zodat geen oversized Base64-blobverzoek naar GitHub gaat.
    _store_snapshot_file(
        files, source_hashes, chunked_files,
        learning_dataset_path, learning_dataset_bytes,
    )
    files[f"{SYNC_DATA_DIR}/learning/diagnostics.json"] = json.dumps(
        diagnostics, ensure_ascii=False, indent=2
    ).encode("utf-8")
    files[f"{SYNC_DATA_DIR}/README.md"] = (
        "# Examenverwerker — gesynchroniseerde data\n\n"
        "Deze repository bevat bron-PDF's, stitched afbeeldingen, snippets en "
        "workflow-evidence van alle imports, ook wanneer metadata of review nog "
        "niet is bevestigd. De gecontroleerde leerdataset en het centrale "
        "bronnenregister bevatten alleen bevestigde examens. De compacte, inhoudsvrije "
        "diagnostiek staat in learning/diagnostics.json. Daarnaast bevat deze map "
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
        "chunked_files": chunked_files,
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




def _remote_manifest(token: str, repository: str, branch: str):
    """Lees de remote synchronisatiemanifestatie vanaf de actuele branch-head.

    De Git Trees API levert alle paden in één request. Een afgekapt resultaat
    wordt geweigerd: een onvolledige bestandslijst mag nooit als volledige
    back-up worden behandeld.
    """
    head = _branch_head(token, repository, branch)
    commit = _request(token, "GET", f"/repos/{repository}/git/commits/{head}")
    tree_sha = str((commit.get("tree") or {}).get("sha") or "")
    if not tree_sha:
        raise GitHubSyncError("GitHub gaf geen geldige tree voor de actuele branch terug.")
    tree = _request(
        token, "GET", f"/repos/{repository}/git/trees/{tree_sha}?recursive=1"
    )
    if tree.get("truncated"):
        raise GitHubSyncError(
            "GitHub gaf een afgekapt gegevensoverzicht terug. "
            "Herstel en synchronisatie zijn uit voorzorg geblokkeerd."
        )
    entries = {
        str(item.get("path")): item
        for item in tree.get("tree", [])
        if isinstance(item, dict) and item.get("type") == "blob"
    }
    manifest_path = f"{SYNC_DATA_DIR}/sync-manifest.json"
    manifest_entry = entries.get(manifest_path)
    if not manifest_entry:
        return head, None, entries, None

    payload = _request(
        token, "GET",
        f"/repos/{repository}/git/blobs/{manifest_entry['sha']}",
    )
    if payload.get("encoding") != "base64" or not isinstance(payload.get("content"), str):
        raise GitHubSyncError("De remote synchronisatiemanifestatie is niet leesbaar.")
    try:
        manifest_bytes = base64.b64decode(payload["content"], validate=False)
        manifest = json.loads(manifest_bytes.decode("utf-8"))
    except (ValueError, UnicodeDecodeError, TypeError) as exc:
        raise GitHubSyncError("De remote synchronisatiemanifestatie is ongeldig.") from exc
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), list):
        raise GitHubSyncError("De remote synchronisatiemanifestatie mist de bestandenlijst.")
    return head, manifest, entries, manifest_bytes


def _download_blob(
    token: str, repository: str, entry: dict, ref: str | None = None
) -> bytes:
    """Download een blob; gebruik voor de publieke dataset de onveranderlijke raw-CDN."""
    sha = str(entry.get("sha") or "")
    if not sha:
        raise GitHubSyncError("Een remote bestand heeft geen Git-blobhash.")
    data = None
    if (
        repository.lower() == DEFAULT_REPOSITORY.lower()
        and ref and re.fullmatch(r"[0-9a-f]{40}", str(ref))
        and isinstance(entry.get("path"), str)
    ):
        encoded_path = urllib.parse.quote(str(entry["path"]), safe="/")
        url = "https://raw.githubusercontent.com/" + repository + "/" + str(ref) + "/" + encoded_path
        request = urllib.request.Request(url, headers={"User-Agent": "Examenverwerker-GitHub-Synchronisatie"})
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                data = response.read()
        except urllib.error.HTTPError as exc:
            if exc.code in {408, 429} or exc.code >= 500:
                raise GitHubSyncError(
                    "GitHub is tijdelijk niet bereikbaar tijdens raw-download "
                    + "(HTTP " + str(exc.code) + ") van '" + str(entry.get("path")) + "'."
                ) from exc
            raise GitHubSyncError(
                "GitHub raw gaf HTTP " + str(exc.code) + " voor '" + str(entry.get("path")) + "'."
            ) from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise GitHubSyncError(
                "GitHub is tijdelijk niet bereikbaar tijdens raw-download van '"
                + str(entry.get("path")) + "': " + str(exc)
            ) from exc
    if data is None:
        payload = _request(token, "GET", f"/repos/{repository}/git/blobs/{sha}")
        if payload.get("encoding") != "base64" or not isinstance(payload.get("content"), str):
            raise GitHubSyncError("GitHub gaf geen bruikbare bestandsinhoud terug.")
        try:
            data = base64.b64decode(payload["content"], validate=False)
        except (ValueError, TypeError) as exc:
            raise GitHubSyncError("Een remote bestand kon niet worden gedecodeerd.") from exc
    expected_size = entry.get("size")
    if expected_size is not None and len(data) != int(expected_size):
        raise GitHubSyncError("Een remote bestand heeft een onverwachte bestandsgrootte.")
    return data


def _download_manifest_file(
    token: str,
    repository: str,
    remote_path: str,
    tree_entries: dict[str, dict],
    manifest: dict,
    ref: str | None = None,
) -> bytes:
    """Download één bestand, zo nodig door gecontroleerde delen samen te voegen."""
    # De manifestatie is leidend. Een oude, niet meer gebruikte blob kan nog
    # in de Git-boom staan wanneer een bestand later in chunks is gesplitst.
    chunked = next(
        (
            item for item in manifest.get("chunked_files", [])
            if isinstance(item, dict) and item.get("path") == remote_path
        ),
        None,
    )
    if chunked:
        if not isinstance(chunked.get("chunks"), list):
            raise GitHubSyncError(f"De chunklijst van '{remote_path}' is ongeldig.")
        parts = []
        for chunk in chunked["chunks"]:
            chunk_path = str(chunk.get("path") or "")
            if (
                not chunk_path.startswith(f"{SYNC_DATA_DIR}/")
                or ".." in PurePosixPath(chunk_path).parts
            ):
                raise GitHubSyncError("Een chunk verwijst naar een onveilig remote pad.")
            entry = tree_entries.get(chunk_path)
            if not entry:
                raise GitHubSyncError(f"Een deel van '{remote_path}' ontbreekt op GitHub.")
            part = _download_blob(token, repository, entry, ref=ref)
            if _sha(part) != str(chunk.get("sha256") or ""):
                raise GitHubSyncError(f"De hash van een deel van '{remote_path}' klopt niet.")
            parts.append(part)
        data = b"".join(parts)
        if len(data) != int(chunked.get("size_bytes") or -1):
            raise GitHubSyncError(f"De samengestelde grootte van '{remote_path}' klopt niet.")
        if _sha(data) != str(chunked.get("sha256") or ""):
            raise GitHubSyncError(f"De samengestelde hash van '{remote_path}' klopt niet.")
        return data

    direct_entry = tree_entries.get(remote_path)
    if not direct_entry:
        raise GitHubSyncError(f"Het remote bestand '{remote_path}' ontbreekt.")
    return _download_blob(token, repository, direct_entry, ref=ref)


def _sqlite_snapshot(path: Path) -> bytes:
    """Maak een ruwe, consistente SQLite-kopie voor een lokale herstelbackup."""
    with tempfile.TemporaryDirectory(prefix="examenverwerker-check-") as temporary:
        destination = Path(temporary) / "database.sqlite3"
        source = sqlite3.connect(path)
        target = sqlite3.connect(destination)
        try:
            source.backup(target, pages=256, sleep=0.01)
            check = target.execute("PRAGMA integrity_check").fetchone()
            if not check or check[0] != "ok":
                raise GitHubSyncError("De lokale database faalt voor de integriteitscontrole.")
            target.commit()
        finally:
            target.close()
            source.close()
        return destination.read_bytes()


def _stable_exam_key(
    exam_id: str, documents: list[dict], title: str = "", created_at: str = ""
) -> str:
    """Bepaal een stabiele, niet-lokale examensleutel voor overdracht tussen pc's."""
    source_hashes = sorted({
        str(document.get("sha256"))
        for document in documents
        if document.get("sha256")
    })
    if source_hashes:
        return _pseudonymous_exam_key(exam_id, documents)
    # Een nog lege examenwerkruimte heeft geen bronhash. Titel en aanmaaktijd
    # zijn dan stabieler dan het computergebonden UUID dat lokaal is aangemaakt.
    identity = f"{title}\x1f{created_at}"
    if identity == "\x1f":
        identity = str(exam_id or "")
    return hashlib.sha256(
        ("examenverwerker-learning-v1:" + identity).encode("utf-8")
    ).hexdigest()[:20]


def _contains_absolute_local_path(value: Any) -> bool:
    """Detecteer absolute Windows-/Unix-paden voordat databasegegevens openbaar worden."""
    if isinstance(value, dict):
        return any(_contains_absolute_local_path(child) for child in value.values())
    if isinstance(value, (list, tuple)):
        return any(_contains_absolute_local_path(child) for child in value)
    if not isinstance(value, str):
        return False
    candidate = value.strip()
    return bool(
        candidate.startswith(("file://", "\\\\"))
        or re.match(r"^[A-Za-z]:[\\/]", candidate)
        or candidate.startswith("/")
    )


def _remap_embedded_exam_ids(
    value: Any,
    exam_ids: dict[str, str],
    document_ids: dict[int, int] | None = None,
    feedback_ids: dict[int, int] | None = None,
) -> Any:
    """Vervang lokale examen- en rij-ID's in opgeslagen JSON door stabiele sleutels."""
    document_ids = document_ids or {}
    feedback_ids = feedback_ids or {}
    if isinstance(value, dict):
        remapped = {}
        for key, child in value.items():
            new_key = exam_ids.get(str(key), str(key))
            if key in {"document_id", "documentId"}:
                try:
                    child = document_ids.get(int(child), child)
                except (TypeError, ValueError):
                    pass
            elif key in {"document_ids", "documentIds"} and isinstance(child, list):
                child = [
                    document_ids.get(int(item), item)
                    if str(item).isdigit() else item
                    for item in child
                ]
            elif key in {"feedback_id", "feedbackId"}:
                try:
                    child = feedback_ids.get(int(child), child)
                except (TypeError, ValueError):
                    pass
            remapped[new_key] = _remap_embedded_exam_ids(
                child, exam_ids, document_ids, feedback_ids
            )
        return remapped
    if isinstance(value, list):
        return [
            _remap_embedded_exam_ids(item, exam_ids, document_ids, feedback_ids)
            for item in value
        ]
    if isinstance(value, str):
        if value in exam_ids:
            return exam_ids[value]
        result = value
        for old_id, new_id in exam_ids.items():
            result = result.replace(f"exams/{old_id}/", f"exams/{new_id}/")
            result = result.replace(f"exams\\{old_id}\\", f"exams\\{new_id}\\")
        return result
    return value


def _strip_nonportable_payloads(value: Any) -> Any:
    """Verwijder tijdelijke browser-URL's en base64-previewdata uit de remote kopie."""
    if isinstance(value, dict):
        cleaned = {}
        for key, child in value.items():
            lowered = str(key).lower()
            if (
                lowered.endswith("_base64")
                or lowered in {
                    "image_data", "preview_data", "image_base64",
                    "preview_base64", "data_url", "blob_url", "object_url",
                }
            ):
                continue
            if (
                lowered in {"image_url", "preview_url", "file_url"}
                and isinstance(child, str)
                and child.startswith(("blob:", "file://", "data:"))
            ):
                continue
            cleaned[key] = _strip_nonportable_payloads(child)
        return cleaned
    if isinstance(value, list):
        return [_strip_nonportable_payloads(item) for item in value]
    if isinstance(value, str) and value.startswith(("blob:", "file://", "data:image/")):
        return None
    return value


def _normalise_database_file(database_path: Path) -> None:
    """Maak een overdraagbare SQLite-kopie zonder lokale database- of exam-ID's.

    Examen-ID's worden vervangen door een stabiele hash van de bronbestanden.
    Document- en feedbackrij-ID's worden opnieuw genummerd. Relatieve
    bestandspaden worden naar de stabiele examensleutel omgezet. De actieve
    lokale database wordt nooit door deze functie geopend of gewijzigd.
    """
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        # De foreign keys worden tijdelijk uitgeschakeld omdat dezelfde
        # primaire sleutel in meerdere gerelateerde tabellen wordt vervangen.
        # Na de transactie controleren we alle relaties expliciet.
        connection.execute("PRAGMA foreign_keys = OFF")
        connection.execute("BEGIN IMMEDIATE")

        exams = connection.execute(
            "SELECT id, title, created_at, metadata_json FROM exams ORDER BY id"
        ).fetchall()
        document_rows = connection.execute(
            "SELECT id, exam_id, filename, relative_path, sha256, metadata_json, page_count "
            "FROM documents ORDER BY id"
        ).fetchall()
        documents_by_exam: dict[str, list[dict]] = {}
        for row in document_rows:
            documents_by_exam.setdefault(str(row["exam_id"]), []).append(dict(row))

        exam_ids: dict[str, str] = {}
        for exam in exams:
            old_id = str(exam["id"])
            new_id = _stable_exam_key(
                old_id, documents_by_exam.get(old_id, []),
                str(exam["title"] or ""), str(exam["created_at"] or ""),
            )
            if new_id in exam_ids.values():
                raise GitHubSyncError(
                    "Twee examenwerkruimtes hebben dezelfde stabiele bronidentiteit."
                )
            exam_ids[old_id] = new_id

        def remap_document_path(value: str, old_id: str, new_id: str) -> str:
            # Path.relative_to() gebruikt op Windows backslashes. Oudere
            # imports hebben die scheidingstekens letterlijk in SQLite
            # opgeslagen. Normaliseer uitsluitend het scheidingsteken vóór
            # de veiligheidscontrole; absolute paden, stationsletters en
            # traversal-segmenten blijven nadrukkelijk verboden.
            raw_path = str(value)
            if not raw_path or chr(0) in raw_path:
                raise GitHubSyncError(
                    "Een databasebestand bevat een onveilig of onverwacht relatief pad."
                )
            portable_path = raw_path.replace(chr(92), "/")
            relative = PurePosixPath(portable_path)
            if (
                portable_path.startswith("/")
                or relative.is_absolute()
                or ".." in relative.parts
                or ":" in portable_path
                or relative.as_posix() != portable_path
                or len(relative.parts) < 3
                or relative.parts[0] != "exams"
                or relative.parts[1] != old_id
            ):
                raise GitHubSyncError(
                    "Een databasebestand bevat een onveilig of onverwacht relatief pad."
                )
            return PurePosixPath("exams", new_id, *relative.parts[2:]).as_posix()

        # Voorkom dat een nieuwe stabiele sleutel tijdelijk botst met een
        # bestaande lokale sleutel: eerst alle oude sleutels naar tijdelijke IDs.
        temporary_ids = {
            old_id: f"__portable_exam_{index:08d}__"
            for index, old_id in enumerate(sorted(exam_ids), start=1)
        }
        related_tables = (
            "documents", "publication_versions", "fragment_learning_feedback",
            "steps", "step_reopen_baselines",
        )
        for old_id, temporary_id in temporary_ids.items():
            connection.execute("UPDATE exams SET id=? WHERE id=?", (temporary_id, old_id))
            for table in related_tables:
                connection.execute(
                    f"UPDATE {table} SET exam_id=? WHERE exam_id=?",
                    (temporary_id, old_id),
                )
            for row in documents_by_exam.get(old_id, []):
                new_path = remap_document_path(
                    str(row["relative_path"]), old_id, temporary_id
                )
                connection.execute(
                    "UPDATE documents SET relative_path=? WHERE id=?",
                    (new_path, row["id"]),
                )

        for old_id, temporary_id in temporary_ids.items():
            new_id = exam_ids[old_id]
            connection.execute("UPDATE exams SET id=? WHERE id=?", (new_id, temporary_id))
            for table in related_tables:
                connection.execute(
                    f"UPDATE {table} SET exam_id=? WHERE exam_id=?",
                    (new_id, temporary_id),
                )
            for row in documents_by_exam.get(old_id, []):
                temporary_path = remap_document_path(
                    str(row["relative_path"]), old_id, temporary_id
                )
                new_path = remap_document_path(
                    temporary_path, temporary_id, new_id
                )
                connection.execute(
                    "UPDATE documents SET relative_path=? WHERE id=?",
                    (new_path, row["id"]),
                )

        # Rij-ID's zijn uitsluitend lokaal betekenisvol. Ken ze daarom
        # reproduceerbaar toe op basis van de stabiele examenidentiteit en inhoud.
        sorted_documents = sorted(
            document_rows,
            key=lambda row: (
                exam_ids[str(row["exam_id"])],
                str(row["relative_path"]),
                str(row["sha256"]),
                str(row["filename"]),
            ),
        )
        document_id_map = {
            int(row["id"]): index
            for index, row in enumerate(sorted_documents, start=1)
        }
        connection.execute("UPDATE documents SET id=-id")
        for old_id, new_id in document_id_map.items():
            connection.execute(
                "UPDATE documents SET id=? WHERE id=?",
                (new_id, -old_id),
            )

        feedback_rows = connection.execute(
            "SELECT id, exam_id, created_at, stage, source_hash, automatic_json, "
            "accepted_json, correction_summary_json "
            "FROM fragment_learning_feedback ORDER BY id"
        ).fetchall()
        sorted_feedback = sorted(
            feedback_rows,
            key=lambda row: (
                str(row["exam_id"]),
                str(row["created_at"]),
                str(row["stage"]),
                str(row["source_hash"] or ""),
                str(row["automatic_json"]),
                str(row["accepted_json"]),
                str(row["correction_summary_json"]),
            ),
        )
        feedback_id_map = {
            int(row["id"]): index
            for index, row in enumerate(sorted_feedback, start=1)
        }
        connection.execute("UPDATE fragment_learning_feedback SET id=-id")
        for old_id, new_id in feedback_id_map.items():
            connection.execute(
                "UPDATE fragment_learning_feedback SET id=? WHERE id=?",
                (new_id, -old_id),
            )

        # Publicaties bevatten een tweede JSON-momentopname van examen-, document-
        # en workflowgegevens. Werk ook daarin de sleutels en document-ID's bij.
        publication_rows = connection.execute(
            "SELECT exam_id, version, snapshot_json FROM publication_versions"
        ).fetchall()
        for row in publication_rows:
            try:
                snapshot = json.loads(row["snapshot_json"])
            except (TypeError, ValueError) as exc:
                raise GitHubSyncError("Een opgeslagen publicatiemomentopname is ongeldig.") from exc
            exam_snapshot = snapshot.get("exam") or {}
            old_id = str(exam_snapshot.get("id") or "")
            if old_id in exam_ids:
                new_id = exam_ids[old_id]
                exam_snapshot["id"] = new_id
                for document in snapshot.get("documents", []):
                    document["exam_id"] = new_id
                    if document.get("id") is not None:
                        document["id"] = document_id_map.get(
                            int(document["id"]), document["id"]
                        )
                    document["relative_path"] = remap_document_path(
                        str(document.get("relative_path") or ""), old_id, new_id
                    )
                for step in snapshot.get("steps", []):
                    step["exam_id"] = new_id
            snapshot = _remap_embedded_exam_ids(
                snapshot, exam_ids, document_id_map, feedback_id_map
            )
            snapshot = _strip_nonportable_payloads(snapshot)
            if _contains_absolute_local_path(snapshot):
                raise GitHubSyncError(
                    "Een publicatiemomentopname bevat een absoluut lokaal bestandspad; "
                    "deze gegevens worden uit voorzorg niet geüpload."
                )
            connection.execute(
                "UPDATE publication_versions SET snapshot_json=? WHERE exam_id=? AND version=?",
                (json.dumps(snapshot, ensure_ascii=False), row["exam_id"], row["version"]),
            )

        # Controleer alle JSON-velden die naar GitHub gaan. Relatieve document-
        # paden zijn hierboven genormaliseerd; absolute computerpaden worden
        # nooit stilzwijgend meegestuurd.
        json_columns = (
            ("exams", "metadata_json"),
            ("documents", "metadata_json"),
            ("fragment_learning_feedback", "automatic_json"),
            ("fragment_learning_feedback", "accepted_json"),
            ("fragment_learning_feedback", "correction_summary_json"),
            ("steps", "evidence_json"),
            ("step_reopen_baselines", "evidence_json"),
        )
        for table, column in json_columns:
            # Geef rowid een expliciete alias. Bij INTEGER PRIMARY KEY kan
            # SQLite de naam 'rowid' anders als de primaire sleutelkolom tonen.
            rows = connection.execute(
                f"SELECT rowid AS _portable_rowid, {column} FROM {table}"
            ).fetchall()
            for row in rows:
                try:
                    value = json.loads(row[column])
                except (TypeError, ValueError) as exc:
                    raise GitHubSyncError(
                        f"De database bevat ongeldige JSON in {table}.{column}."
                    ) from exc
                value = _remap_embedded_exam_ids(
                    value, exam_ids, document_id_map, feedback_id_map
                )
                value = _strip_nonportable_payloads(value)
                if _contains_absolute_local_path(value):
                    raise GitHubSyncError(
                        "De database bevat een absoluut lokaal bestandspad. "
                        "De back-up is niet gepubliceerd om computergegevens te beschermen."
                    )
                connection.execute(
                    f"UPDATE {table} SET {column}=? WHERE rowid=?",
                    (json.dumps(value, ensure_ascii=False), row["_portable_rowid"]),
                )

        # AUTOINCREMENT mag na het hernummeren niet terugvallen op oude IDs.
        for table in ("documents", "fragment_learning_feedback"):
            maximum = connection.execute(
                f"SELECT COALESCE(MAX(id), 0) FROM {table}"
            ).fetchone()[0]
            connection.execute("DELETE FROM sqlite_sequence WHERE name=?", (table,))
            connection.execute(
                "INSERT INTO sqlite_sequence(name, seq) VALUES (?, ?)",
                (table, int(maximum)),
            )

        connection.execute("PRAGMA user_version = 1")
        connection.commit()
        connection.execute("PRAGMA foreign_keys = ON")
        violations = connection.execute("PRAGMA foreign_key_check").fetchall()
        check = connection.execute("PRAGMA integrity_check").fetchone()
        if violations or not check or check[0] != "ok":
            raise GitHubSyncError(
                "De overdraagbare database faalt voor de foreign-key- of integriteitscontrole."
            )
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _portable_sqlite_snapshot(path: Path) -> bytes:
    """Maak een genormaliseerde back-up zonder lokale database-ID's of paden."""
    with tempfile.TemporaryDirectory(prefix="examenverwerker-portable-") as temporary:
        destination = Path(temporary) / "database.sqlite3"
        source = sqlite3.connect(path)
        target = sqlite3.connect(destination)
        try:
            source.backup(target, pages=256, sleep=0.01)
            target.commit()
        finally:
            target.close()
            source.close()
        _normalise_database_file(destination)
        return destination.read_bytes()


def _database_exam_keys(database_path: Path) -> tuple[dict[str, str], list[dict]]:
    """Koppel stabiele remote examensleutels aan de IDs in de back-updatabase."""
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    try:
        exams = connection.execute(
            "SELECT id, title, created_at FROM exams ORDER BY id"
        ).fetchall()
        documents = connection.execute(
            "SELECT exam_id, filename, relative_path, sha256, metadata_json, page_count "
            "FROM documents ORDER BY exam_id, id"
        ).fetchall()
    finally:
        connection.close()

    by_exam: dict[str, list[dict]] = {}
    all_documents = []
    for row in documents:
        item = dict(row)
        by_exam.setdefault(str(row["exam_id"]), []).append(item)
        all_documents.append(item)

    mapping: dict[str, str] = {}
    for exam in exams:
        local_id = str(exam["id"])
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", local_id):
            raise GitHubSyncError("De database bevat een onveilige examensleutel.")
        key = _stable_exam_key(
            local_id, by_exam.get(local_id, []),
            str(exam["title"] or ""), str(exam["created_at"] or ""),
        )
        mapping[key] = local_id
    return mapping, all_documents


def _is_rebuildable_context_image(relative: PurePosixPath) -> bool:
    """Herken uitsluitend de opnieuw op te bouwen contextuitsneden uit stap 3.

    Deze PNG's worden na het opslaan van de fragmentselecties bij het openen
    van de contextweergave gegenereerd. Als zo'n bestand nog niet in een oudere
    remote manifestatie staat, is dat een nieuwe afgeleide cache en geen
    wijziging aan bronmateriaal of docentbeslissingen.
    """
    return (
        relative.parts[:2] == ("derived", "contexts")
        and len(relative.parts) == 3
        and bool(re.fullmatch(r"selected-context-\d{2,}\.png", relative.name))
    )


def _check_local_files_against_baseline(
    root: Path, database_path: Path, source_hashes: dict[str, str]
) -> list[str]:
    """Zoek lokale bestanden die sinds de laatst bevestigde sync zijn gewijzigd."""
    exam_keys, _documents = _database_exam_keys(database_path)
    conflicts: list[str] = []
    allowed = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".json"}

    for key, local_id in exam_keys.items():
        exam_root = (root / "exams" / local_id).resolve()
        exams_root = (root / "exams").resolve()
        if exams_root not in exam_root.parents or not exam_root.is_dir():
            continue
        for local_file in exam_root.rglob("*"):
            if not local_file.is_file() or local_file.suffix.lower() not in allowed:
                continue
            # JSON-bestanden zijn opgeschoonde, afleidbare caches. De
            # inhoudelijke docentbeslissingen staan in SQLite. Een cache mag
            # daarom geen conflict blokkeren en wordt nooit over een bestaande
            # lokale cache heen geschreven.
            if local_file.suffix.lower() == ".json":
                continue
            if any(part.startswith(".") or part == "__pycache__" for part in local_file.parts):
                continue
            relative = local_file.relative_to(exam_root).as_posix()
            remote_relative = relative
            # Grote stitched PNG's worden op GitHub als JPEG bewaard, maar de
            # bronhash blijft die van de lokale PNG. Vergelijk daarom dezelfde
            # bron met de JPEG-vermelding uit het manifest.
            if local_file.name == "exam-long.png":
                jpeg_path = (
                    f"{SYNC_DATA_DIR}/exams/{key}/"
                    + relative[:-4] + ".jpg"
                )
                if jpeg_path in source_hashes:
                    remote_relative = relative[:-4] + ".jpg"
            remote_path = f"{SYNC_DATA_DIR}/exams/{key}/{remote_relative}"
            expected = source_hashes.get(remote_path)
            # Handmatig geselecteerde contextuitsneden zijn reproduceerbare
            # afgeleide bestanden. Ze kunnen lokaal ontstaan ná de laatste
            # sync-manifestatie. Een ontbrekende remote hash is voor precies
            # deze bestanden daarom geen conflict; de SQLite-evidence en de
            # bron-PDF blijven leidend. Zodra de PNG lokaal bestaat, neemt de
            # volgende snapshot hem gewoon mee.
            if not expected and _is_rebuildable_context_image(PurePosixPath(relative)):
                continue
            try:
                actual = _sha(local_file.read_bytes())
            except OSError:
                conflicts.append(relative)
                continue
            if not expected or actual != expected:
                conflicts.append(relative)
    return conflicts


def restore_remote_data(root: Path) -> dict:
    """Herstel de laatst bevestigde remote database en examenbestanden vóór Store-start.

    Automatisch herstel is uitsluitend toegestaan wanneer er geen lokale
    database bestaat of wanneer de lokale database aantoonbaar gelijk is aan
    de laatst bevestigde synchronisatiebasis. Bij lokale wijzigingen, ontbrekende
    vergelijkingsgegevens of twijfel wordt niets overschreven en wordt verdere
    upload geblokkeerd totdat de situatie veilig kan worden beoordeeld.
    """
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    config = _config(root)
    repository_value = str(config.get("repository") or "")
    branch = str(config.get("branch") or DEFAULT_BRANCH)
    if not repository_value or branch != DEFAULT_BRANCH:
        _status(root, restore_checked=False, restore_blocked=False)
        return {"status": "not_configured", "restored": False}

    _status(
        root, running=True, last_status="restoring", restore_phase="remote_manifest",
        restore_checked=False, restore_blocked=False,
        remote_data_status="checking", remote_data_message="",
        last_message="GitHub-verbinding controleren en gegevenslijst ophalen.",
        completed_files=0, total_files=0, uploaded_bytes=0, total_bytes=0,
        progress_percent=0, current_file="",
    )
    try:
        repository = _repo_name(repository_value)
        token = _token(repository)
        head, manifest, tree_entries, manifest_bytes = _remote_manifest(
            token, repository, branch
        )
        if manifest is None:
            _status(
                root, restore_checked=True, restore_blocked=False,
                remote_data_status="no_remote_snapshot",
                remote_data_message="Er is nog geen remote gegevensmomentopname; de eerste synchronisatie maakt die aan.",
            )
            return {"status": "no_remote_snapshot", "restored": False}

        database_info = manifest.get("database_snapshot") or {}
        database_path = str(database_info.get("path") or "")
        local_database = root / "examenverwerker.sqlite3"
        if not database_path:
            # Een bestaande computer met de oorspronkelijke SQLite-database
            # mag de eerste complete momentopname publiceren. Een lege tweede
            # computer mag dit oude bestandsarchief nadrukkelijk niet vervangen.
            if (
                not local_database.is_file()
                or _database_is_empty(local_database)
            ):
                raise GitHubSyncError(
                    "GitHub bevat nog een oude bestandsback-up zonder database. "
                    "Een lege installatie mag deze niet vervangen. Start eerst de "
                    "computer waarop de oorspronkelijke examenbibliotheek staat en "
                    "laat die de eerste complete databaseback-up publiceren."
                )
            _status(
                root, restore_checked=True, restore_blocked=False,
                remote_data_status="legacy_remote_snapshot",
                remote_data_message="De remote bestanden zijn ouder dan de databaseback-upfunctie. De bestaande computer maakt bij de volgende synchronisatie een complete momentopname.",
            )
            return {"status": "legacy_remote_snapshot", "restored": False}
        if database_path != f"{SYNC_DATA_DIR}/database-snapshot.sqlite3.gz":
            raise GitHubSyncError("De remote databaseback-up verwijst naar een onverwacht pad.")
        state = _read(root / STATE, {})
        # Een checkpoint hoort bij precies deze repository en branch. Een
        # oude basis van een andere bestemming mag nooit herstelbeslissingen sturen.
        if (
            state.get("repository") != repository
            or state.get("branch") != branch
        ):
            state = {}
        baseline_hash = str(state.get("database_sha256") or "")
        remote_hash = str(database_info.get("sha256") or "")
        manifest_path = f"{SYNC_DATA_DIR}/sync-manifest.json"
        baseline_manifest_hash = str((state.get("files") or {}).get(manifest_path) or "")
        remote_manifest_hash = _sha(manifest_bytes) if manifest_bytes else ""
        if (
            not remote_hash
            or database_info.get("format") != "sqlite3+gzip"
            or int(database_info.get("schema_version") or 0) != 1
        ):
            raise GitHubSyncError("De remote databaseback-up mist een geldige hash of indeling.")

        local_hash = None
        if local_database.is_file():
            local_hash = _sha(_portable_sqlite_snapshot(local_database))
            remote_source_hashes = _manifest_source_files(manifest)

            if local_hash == remote_hash:
                # Herstel kan bij een stroomstoring al de database hebben
                # vervangen maar nog niet de lokale statefile hebben bijgewerkt.
                # Herken die toestand en voltooi het herstel idempotent.
                changed_files = _check_local_files_against_baseline(
                    root, local_database, remote_source_hashes
                )
                if changed_files:
                    raise GitHubSyncError(
                        "De lokale database is al gelijk aan GitHub, maar enkele "
                        "bestanden wijken af. Herstel is geblokkeerd; controleer eerst: "
                        + ", ".join(changed_files[:5])
                    )
                if (
                    baseline_hash == remote_hash
                    and baseline_manifest_hash == remote_manifest_hash
                ):
                    _status(
                        root, restore_checked=True, restore_blocked=False,
                        remote_data_status="up_to_date",
                        remote_data_message="De lokale database is gelijk aan de nieuwste remote momentopname.",
                    )
                    return {"status": "up_to_date", "restored": False}
            elif not baseline_hash:
                # De applicatie kan al een lege tabellenstructuur hebben
                # aangemaakt voordat de gebruiker GitHub instelt. Dat is geen
                # lokale examenbibliotheek; de remote snapshot mag die lege
                # database veilig vervangen. Een database met één of meer
                # gebruikersrecords blijft zonder vergelijkingsbasis geblokkeerd.
                if not _database_is_empty(local_database):
                    raise GitHubSyncError(
                        "Er staat al een lokale database met gegevens, maar deze "
                        "computer heeft geen bekende synchronisatiebasis. Automatisch "
                        "herstellen is daarom geblokkeerd."
                    )
            elif local_hash != baseline_hash:
                if (
                    remote_hash == baseline_hash
                    and remote_manifest_hash == baseline_manifest_hash
                ):
                    # De lokale database is verder dan de laatste bevestigde
                    # remote versie, maar GitHub is zelf niet veranderd. Dit is
                    # een normale pending upload of een hervatting na een crash.
                    _status(
                        root, restore_checked=True, restore_blocked=False,
                        remote_data_status="local_pending_upload",
                        remote_data_message="Lokale wijzigingen wachten op synchronisatie. De remote basis is ongewijzigd; de upload wordt veilig hervat.",
                    )
                    return {"status": "local_pending_upload", "restored": False}
                raise GitHubSyncError(
                    "De lokale database bevat wijzigingen en de remote bestanden "
                    "zijn ook veranderd. Herstel is geblokkeerd; er wordt niets overschreven."
                )
            elif remote_hash != baseline_hash:
                source_hashes = state.get("source_files") or {}
                if not source_hashes:
                    raise GitHubSyncError(
                        "De database lijkt lokaal ongewijzigd, maar er ontbreekt een "
                        "bestandsvergelijking. Herstel is uit voorzorg geblokkeerd."
                    )
                changed_files = _check_local_files_against_baseline(
                    root, local_database, source_hashes
                )
                if changed_files:
                    raise GitHubSyncError(
                        "Lokale examenbestanden wijken af van de laatst bevestigde "
                        "synchronisatie. Herstel is geblokkeerd; controleer eerst: "
                        + ", ".join(changed_files[:5])
                    )
            else:
                _status(
                    root, restore_checked=True, restore_blocked=False,
                    remote_data_status="up_to_date",
                    remote_data_message="De lokale database is gelijk aan de nieuwste remote momentopname.",
                )
                return {"status": "up_to_date", "restored": False}

        compressed = _download_manifest_file(
            token, repository, database_path, tree_entries, manifest, ref=head
        )
        if _sha(compressed) != str(database_info.get("compressed_sha256") or ""):
            raise GitHubSyncError("De hash van de gecomprimeerde databaseback-up klopt niet.")
        if len(compressed) != int(database_info.get("compressed_size_bytes") or -1):
            raise GitHubSyncError("De grootte van de gecomprimeerde databaseback-up klopt niet.")
        try:
            raw_database = gzip.decompress(compressed)
        except (OSError, EOFError, zlib.error) as exc:
            raise GitHubSyncError("De remote databaseback-up is geen geldige gzip-inhoud.") from exc
        if _sha(raw_database) != remote_hash:
            raise GitHubSyncError("De hash van de uitgepakte databaseback-up klopt niet.")
        if len(raw_database) != int(database_info.get("size_bytes") or -1):
            raise GitHubSyncError("De grootte van de uitgepakte databaseback-up klopt niet.")

        with tempfile.TemporaryDirectory(
            prefix="examenverwerker-restore-", dir=root
        ) as temporary:
            staging = Path(temporary)
            staged_database = staging / "database.sqlite3"
            staged_database.write_bytes(raw_database)

            connection = sqlite3.connect(staged_database)
            try:
                check = connection.execute("PRAGMA integrity_check").fetchone()
                schema_version = connection.execute("PRAGMA user_version").fetchone()[0]
                if schema_version != 1:
                    raise GitHubSyncError("De remote database heeft een niet-ondersteunde schema-versie.")
                if not check or check[0] != "ok":
                    raise GitHubSyncError("De remote database faalt voor de integriteitscontrole.")
                required_tables = {
                    "exams", "documents", "publication_versions",
                    "fragment_learning_feedback", "steps", "step_reopen_baselines",
                }
                present_tables = {
                    row[0] for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type='table'"
                    ).fetchall()
                }
                if not required_tables.issubset(present_tables):
                    raise GitHubSyncError("De remote database heeft een onbekend of onvolledig schema.")
            finally:
                connection.close()

            exam_mapping, documents = _database_exam_keys(staged_database)
            remote_file_entries = [
                item for item in manifest.get("files", [])
                if isinstance(item, dict)
                and str(item.get("path", "")).startswith(f"{SYNC_DATA_DIR}/exams/")
            ]
            analysis_file_entries = [
                item for item in manifest.get("files", [])
                if isinstance(item, dict)
                and str(item.get("path", "")).startswith(f"{SYNC_DATA_DIR}/learning-analysis/")
            ]
            restore_total_files = 1 + len(remote_file_entries) + len(analysis_file_entries) + len(manifest.get("chunked_files", []))
            restore_total_bytes = int(database_info.get("compressed_size_bytes") or 0) + sum(
                int(item.get("size_bytes") or 0)
                for item in remote_file_entries + analysis_file_entries
            )
            restore_completed_files = 1
            restore_transferred_bytes = len(compressed)
            _status(
                root, running=True, last_status="restoring", restore_phase="exam_files",
                total_files=restore_total_files, completed_files=1,
                remaining_files=max(0, restore_total_files - 1),
                total_bytes=restore_total_bytes, uploaded_bytes=restore_transferred_bytes,
                progress_percent=round(100 / max(1, restore_total_files)),
                current_file=database_path,
                last_message=(str(len(remote_file_entries)) + " examenbestanden en "
                    + str(len(analysis_file_entries)) + " leerbestanden gevonden; herstel gestart."),
            )
            staged_files: list[tuple[Path, Path, str | None]] = []
            exam_download_tasks: list[dict] = []

            def report_restore_progress(phase: str, current_file: str, byte_count: int = 0) -> None:
                nonlocal restore_completed_files, restore_transferred_bytes
                restore_completed_files += 1
                restore_transferred_bytes += max(0, int(byte_count))
                _status(
                    root, running=True, last_status="restoring", restore_phase=phase,
                    completed_files=restore_completed_files,
                    remaining_files=max(0, restore_total_files - restore_completed_files),
                    total_files=restore_total_files, total_bytes=restore_total_bytes,
                    uploaded_bytes=restore_transferred_bytes,
                    progress_percent=round(100 * restore_completed_files / max(1, restore_total_files)),
                    current_file=current_file,
                    last_message=(str(restore_completed_files) + " van " + str(restore_total_files) + " bestanden hersteld."),
                )
            for item in remote_file_entries:
                remote_path = str(item.get("path") or "")
                remote_parts = PurePosixPath(remote_path).parts
                if len(remote_parts) < 6 or remote_parts[:4] != (
                    *PurePosixPath(SYNC_DATA_DIR).parts, "exams"
                ):
                    continue
                exam_key = remote_parts[4]
                local_id = exam_mapping.get(exam_key)
                if not local_id:
                    raise GitHubSyncError(
                        "Een remote examenbestand verwijst naar een onbekende examensleutel."
                    )
                relative_parts = remote_parts[5:]
                relative = PurePosixPath(*relative_parts)
                if (relative.is_absolute() or ".." in relative.parts
                        or "\\" in str(relative) or ":" in str(relative)):
                    raise GitHubSyncError("Een remote bestand bevat een onveilig relatief pad.")
                if relative.suffix.lower() not in {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".json"}:
                    report_restore_progress("exam_files", remote_path)
                    continue

                target = root / "exams" / local_id / Path(*relative.parts)
                source_hash = str(item.get("source_sha256") or item.get("sha256") or "")
                if relative.name == "exam-long.jpg":
                    # De upload kan een PNG naar JPEG hebben omgezet vanwege
                    # GitHub's bloblimiet. Herstel de lokale bestandsnaam en
                    # pixelafmetingen zodat bestaande workflowpaden blijven werken.
                    target = target.with_suffix(".png")
                if target.is_file():
                    if source_hash and _sha(target.read_bytes()) == source_hash:
                        report_restore_progress("exam_files", remote_path)
                        continue
                    if target.suffix.lower() == ".json":
                        # JSON-caches worden bij export opgeschoond. Bewaar een
                        # bestaande lokale cache als die lokaal afwijkt; de
                        # database blijft de gezaghebbende workflowopslag.
                        report_restore_progress("exam_files", remote_path)
                        continue
                    raise GitHubSyncError(
                        f"Het lokale bestand '{relative.as_posix()}' bestaat al met andere inhoud."
                    )

                blob_entry = tree_entries.get(remote_path)
                if not blob_entry:
                    raise GitHubSyncError(f"Het remote bestand '{relative.as_posix()}' ontbreekt in Git.")
                staged_path = staging / "files" / local_id / Path(*relative.parts)
                exam_download_tasks.append({
                    "remote_path": remote_path,
                    "entry": blob_entry,
                    "expected_sha256": str(item.get("sha256") or ""),
                    "target": target,
                    "source_hash": source_hash,
                    "staged_path": staged_path,
                    "convert_exam_long": relative.name == "exam-long.jpg",
                })

            # De ruwe GitHub-CDN kan veel bestanden tegelijk leveren. Houd het
            # aantal verbindingen begrensd en verwerk resultaten zodra ze klaar
            # zijn; zo blijft het geheugengebruik beperkt en blijft voortgang actueel.
            _status(
                root, running=True, last_status="restoring", restore_phase="exam_files",
                last_message=(str(len(exam_download_tasks)) + " examenbestanden worden parallel opgehaald."),
            )
            with ThreadPoolExecutor(max_workers=MAX_PARALLEL_DOWNLOADS) as executor:
                futures = {
                    executor.submit(_download_blob, token, repository, task["entry"], head): task
                    for task in exam_download_tasks
                }
                for future in as_completed(futures):
                    task = futures[future]
                    data = future.result()
                    if _sha(data) != task["expected_sha256"]:
                        raise GitHubSyncError(
                            "De inhoudshash van '" + task["remote_path"] + "' klopt niet."
                        )
                    if task["convert_exam_long"]:
                        try:
                            with Image.open(BytesIO(data)) as image:
                                converted = BytesIO()
                                image.convert("RGB").save(converted, format="PNG")
                                data = converted.getvalue()
                        except Exception as exc:
                            raise GitHubSyncError("Een gesynchroniseerde stitched afbeelding kon niet worden hersteld.") from exc
                    staged_path = task["staged_path"]
                    staged_path.parent.mkdir(parents=True, exist_ok=True)
                    staged_path.write_bytes(data)
                    staged_files.append((staged_path, task["target"], task["source_hash"]))
                    report_restore_progress("exam_files", task["remote_path"], len(data))

            # Reconstructeer ook de oorspronkelijke bestanden die tijdens
            # upload in delen zijn opgeslagen. Elk deel en het samengestelde
            # bestand worden vóór installatie op hash en grootte gecontroleerd.
            for item in manifest.get("chunked_files", []):
                if not isinstance(item, dict):
                    continue
                remote_path = str(item.get("path") or "")
                if not remote_path.startswith(f"{SYNC_DATA_DIR}/exams/"):
                    continue
                remote_parts = PurePosixPath(remote_path).parts
                if len(remote_parts) < 6 or remote_parts[:4] != (
                    *PurePosixPath(SYNC_DATA_DIR).parts, "exams"
                ):
                    raise GitHubSyncError("Een opgesplitst examenbestand heeft een onveilig pad.")
                exam_key = remote_parts[4]
                local_id = exam_mapping.get(exam_key)
                if not local_id:
                    raise GitHubSyncError(
                        "Een opgesplitst bestand verwijst naar een onbekende examensleutel."
                    )
                relative = PurePosixPath(*remote_parts[5:])
                if (
                    relative.is_absolute() or ".." in relative.parts
                    or "\\" in str(relative) or ":" in str(relative)
                    or relative.suffix.lower() not in {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".json"}
                ):
                    raise GitHubSyncError("Een opgesplitst examenbestand bevat een onveilig relatief pad.")
                target = root / "exams" / local_id / Path(*relative.parts)
                source_hash = str(item.get("source_sha256") or item.get("sha256") or "")
                if target.is_file():
                    if source_hash and _sha(target.read_bytes()) == source_hash:
                        report_restore_progress("chunked_files", remote_path)
                        continue
                    if target.suffix.lower() == ".json":
                        report_restore_progress("chunked_files", remote_path)
                        continue
                    raise GitHubSyncError(
                        f"Het lokale bestand '{relative.as_posix()}' bestaat al met andere inhoud."
                    )
                data = _download_manifest_file(
                    token, repository, remote_path, tree_entries, manifest, ref=head
                )
                if _sha(data) != str(item.get("sha256") or ""):
                    raise GitHubSyncError(
                        f"De samengestelde hash van '{relative.as_posix()}' klopt niet."
                    )
                staged_path = staging / "files" / local_id / Path(*relative.parts)
                staged_path.parent.mkdir(parents=True, exist_ok=True)
                staged_path.write_bytes(data)
                staged_files.append((staged_path, target, source_hash))
                report_restore_progress("chunked_files", remote_path, len(data))

            # Herstel daarnaast handmatige analysepakketten. Deze bestanden
            # hebben een unieke tijdstempelnaam en worden nooit stilzwijgend
            # door een ander rapport met dezelfde naam vervangen.
            for item in manifest.get("files", []):
                if not isinstance(item, dict):
                    continue
                remote_path = str(item.get("path") or "")
                prefix = f"{SYNC_DATA_DIR}/learning-analysis/"
                if not remote_path.startswith(prefix):
                    continue
                parts = PurePosixPath(remote_path).parts
                expected_prefix = (*PurePosixPath(SYNC_DATA_DIR).parts, "learning-analysis")
                if len(parts) != len(expected_prefix) + 1 or parts[:-1] != expected_prefix:
                    raise GitHubSyncError("Een analysebestand bevat een onveilig remote pad.")
                filename = parts[-1]
                valid_report_name = bool(
                    re.fullmatch(r"analysis-[0-9]{8}T[0-9]{12}Z\.json", filename)
                )
                valid_overlay_name = bool(
                    re.fullmatch(
                        r"analysis-[0-9]{8}T[0-9]{12}Z-boundary-[a-f0-9]{20}-"
                        r"(?:opgaven|uitwerkbijlage|correctievoorschrift|aanvulling_correctievoorschrift)\.png",
                        filename,
                    )
                )
                if not (valid_report_name or valid_overlay_name):
                    raise GitHubSyncError("Een analysebestand heeft een onverwachte bestandsnaam.")
                target = root / "learning-analysis" / filename
                source_hash = str(item.get("source_sha256") or item.get("sha256") or "")
                if target.is_file():
                    if _sha(target.read_bytes()) == source_hash:
                        report_restore_progress("learning_analysis", remote_path)
                        continue
                    raise GitHubSyncError(
                        f"Het lokale analysebestand '{filename}' bestaat al met andere inhoud."
                    )
                blob_entry = tree_entries.get(remote_path)
                if not blob_entry:
                    raise GitHubSyncError(f"Het analysebestand '{filename}' ontbreekt in Git.")
                data = _download_blob(token, repository, blob_entry, ref=head)
                if _sha(data) != str(item.get("sha256") or ""):
                    raise GitHubSyncError(f"De inhoudshash van '{filename}' klopt niet.")
                staged_path = staging / "learning-analysis" / filename
                staged_path.parent.mkdir(parents=True, exist_ok=True)
                staged_path.write_bytes(data)
                staged_files.append((staged_path, target, source_hash))
                report_restore_progress("learning_analysis", remote_path, len(data))

            # Controleer eerst of iedere in de database geregistreerde bron-PDF
            # na herstel beschikbaar is en exact overeenkomt met de bronhash.
            for document in documents:
                relative = PurePosixPath(str(document.get("relative_path") or ""))
                if relative.is_absolute() or ".." in relative.parts or "\\" in str(relative):
                    raise GitHubSyncError("De database bevat een onveilig documentpad.")
                local_target = root / Path(*relative.parts)
                staged_match = next(
                    (staged for staged, target, _hash_value in staged_files
                     if target == local_target),
                    None,
                )
                if staged_match and _sha(staged_match.read_bytes()) == str(document.get("sha256") or ""):
                    continue
                if local_target.is_file() and _sha(local_target.read_bytes()) == str(document.get("sha256") or ""):
                    continue
                raise GitHubSyncError(
                    f"De bron-PDF '{document.get('filename')}' ontbreekt of heeft een afwijkende hash."
                )

            # Bewaar vóór vervanging een consistente lokale terugvalkopie.
            if local_database.is_file():
                backup_dir = root / ".sync-restore-backups"
                backup_dir.mkdir(parents=True, exist_ok=True)
                backup_path = backup_dir / (
                    "examenverwerker-" + datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S") + ".sqlite3"
                )
                backup_bytes = _sqlite_snapshot(local_database)
                backup_path.write_bytes(backup_bytes)
                backups = sorted(backup_dir.glob("examenverwerker-*.sqlite3"))
                for obsolete in backups[:-3]:
                    obsolete.unlink(missing_ok=True)

            # Schrijf uitsluitend ontbrekende bestanden; bestaande bestanden
            # zijn hierboven gecontroleerd en worden nooit stilzwijgend vervangen.
            for staged_path, target, _source_hash in staged_files:
                target.parent.mkdir(parents=True, exist_ok=True)
                staged_path.replace(target)
            staged_database.replace(local_database)

        remote_files = {
            str(item["path"]): str(item["sha256"])
            for item in manifest.get("files", [])
            if isinstance(item, dict) and item.get("path") and item.get("sha256")
        }
        remote_files[f"{SYNC_DATA_DIR}/sync-manifest.json"] = _sha(manifest_bytes)
        source_files = _manifest_source_files(manifest)
        _write(root / STATE, {
            "repository": repository,
            "branch": branch,
            "last_commit": head,
            "files": remote_files,
            "source_files": source_files,
            "database_sha256": remote_hash,
            "database_snapshot_sha256": str(database_info.get("compressed_sha256") or ""),
        })
        _status(
            root, running=False, restore_checked=True, restore_blocked=False,
            restore_phase="complete", last_status="success",
            total_files=restore_total_files, completed_files=restore_total_files,
            remaining_files=0, total_bytes=restore_total_bytes,
            uploaded_bytes=restore_transferred_bytes, progress_percent=100,
            remote_data_status="restored",
            remote_data_message=(
                "De nieuwste remote examenbibliotheek, database en tussentijdse "
                "voortgang zijn veilig hersteld."
            ),
        )
        return {"status": "restored", "restored": True, "exam_count": len(exam_mapping)}

    except Exception as exc:
        message = str(exc)
        transient = _is_transient_github_error(exc)
        # Ook bij een tijdelijke netwerkstoring blijft herstel verplicht. De
        # achtergrondtaak mag niet alvast een lege of verouderde database
        # publiceren; zij probeert eerst de remote herstelcontrole opnieuw.
        status_message = (
            "GitHub is tijdelijk niet bereikbaar. Er wordt niets overschreven; "
            "de herstelcontrole wordt automatisch opnieuw geprobeerd. "
            + message
            if transient else message
        )
        _status(
            root, running=False, restore_checked=True, restore_blocked=True,
            restore_phase="error",
            remote_data_status="unavailable" if transient else "blocked",
            remote_data_message=status_message,
            last_status="retrying" if transient else "restore_blocked",
            last_message=status_message,
        )
        LOGGER.exception("Remote gegevensherstel kon niet worden afgerond.")
        return {
            "status": "unavailable" if transient else "blocked",
            "restored": False,
            "message": status_message,
        }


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
    # Laat nooit een ongesplitst bestand als Base64-blob naar GitHub gaan.
    # Dit vangnet voorkomt een herhaling van HTTP 422 als een toekomstige
    # snapshotroute per ongeluk _store_snapshot_file overslaat.
    oversized = [
        (path, len(data))
        for path, data in batch.items()
        if len(data) > MAX_BLOB
    ]
    if oversized:
        path, size = max(oversized, key=lambda item: item[1])
        raise GitHubSyncError(
            f"Intern synchronisatiefout: '{path}' ({size:,} bytes) overschrijdt "
            f"de veilige blobgrens van {MAX_BLOB:,} bytes en is niet in delen "
            "opgeslagen. Er is niets naar GitHub geüpload; herstel de snapshotroute."
        )

    head = _branch_head(token, repository, branch)
    commit_info = _request(token, "GET", f"/repos/{repository}/git/commits/{head}")
    # Iedere blob kan onafhankelijk worden aangemaakt. Upload daarom met
    # een begrensde threadpool; executor.map bewaart de invoervolgorde zodat
    # de uiteindelijke Git-tree reproduceerbaar blijft. Bij een fout wordt
    # de batch niet gecommit en kan de volgende synchronisatie veilig hervatten.
    def upload_blob(item: tuple[str, bytes]) -> tuple[str, str]:
        path, data = item
        try:
            blob = _request(token, "POST", f"/repos/{repository}/git/blobs", {
                "content": base64.b64encode(data).decode("ascii"),
                "encoding": "base64",
            })
        except GitHubSyncError as exc:
            # Noem het concrete bestand en de onbewerkte grootte. Daardoor is
            # een toekomstige API-payloadgrens direct te herleiden zonder
            # requestinhoud, examenmateriaal of tokens in de log te zetten.
            raise GitHubSyncError(
                f"Upload van '{path}' ({len(data):,} bytes) is mislukt: {exc}"
            ) from exc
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
    # Een onopgelost herstelconflict blokkeert uploads. Anders zou een oude
    # lokale database een nieuwere remote momentopname kunnen overschrijven.
    restore_status = _read(root / STATUS, {})
    if restore_status.get("restore_blocked"):
        raise GitHubSyncError(
            "Synchronisatie geblokkeerd wegens een onopgelost gegevensconflict: "
            + str(restore_status.get("remote_data_message") or "controleer de synchronisatiestatus")
        )
    config = _config(root)
    repository = _repo_name(config.get("repository", ""))
    branch = str(config.get("branch") or DEFAULT_BRANCH)
    if branch != DEFAULT_BRANCH:
        raise GitHubSyncError(
            f"Synchronisatie geblokkeerd: alleen branch '{DEFAULT_BRANCH}' is toegestaan. "
            "Open de synchronisatie-instellingen en sla de verbinding opnieuw op."
        )
    token = _token(repository)
    state = _read(root / STATE, {})
    if not isinstance(state, dict) or state.get("repository") != repository or state.get("branch") != branch:
        state = {"repository": repository, "branch": branch, "files": {}}

    # Controleer vlak vóór iedere upload of een andere computer sinds de
    # laatst bevestigde basis nieuwe gegevens heeft gepubliceerd. De app kan
    # immers open blijven staan terwijl elders wordt doorgewerkt.
    baseline_hash = str(state.get("database_sha256") or "")
    if baseline_hash:
        _remote_head, remote_manifest, _remote_tree, remote_manifest_bytes = _remote_manifest(
            token, repository, branch
        )
        remote_database = (remote_manifest or {}).get("database_snapshot") or {}
        remote_hash = str(remote_database.get("sha256") or "")
        manifest_path = f"{SYNC_DATA_DIR}/sync-manifest.json"
        baseline_manifest_hash = str((state.get("files") or {}).get(manifest_path) or "")
        remote_manifest_hash = _sha(remote_manifest_bytes) if remote_manifest_bytes else ""
        if (
            not remote_hash
            or remote_hash != baseline_hash
            or not baseline_manifest_hash
            or remote_manifest_hash != baseline_manifest_hash
        ):
            local_database = Path(getattr(store, "db_path", root / "examenverwerker.sqlite3"))
            local_hash = (
                _sha(_portable_sqlite_snapshot(local_database))
                if local_database.is_file() else ""
            )
            if local_hash == baseline_hash and remote_hash == baseline_hash:
                message = (
                    "GitHub bevat nieuwe bestanden sinds de laatste synchronisatie. "
                    "De upload is gestopt; sluit de app volledig af en start opnieuw "
                    "om de remote bestanden veilig op te halen."
                )
            elif local_hash == remote_hash and remote_hash:
                message = (
                    "De database op deze computer is al gelijk aan GitHub, maar de "
                    "remote bestandslijst is gewijzigd. Sluit de app volledig af en "
                    "start opnieuw om de ontbrekende bestanden op te halen."
                )
            else:
                message = (
                    "Deze computer en GitHub bevatten beide wijzigingen sinds de "
                    "laatste gezamenlijke synchronisatie. Er is niets overschreven; "
                    "de gegevens moeten eerst afzonderlijk worden veiliggesteld en vergeleken."
                )
            _status(
                root, restore_checked=True, restore_blocked=True,
                remote_data_status="conflict",
                remote_data_message=message,
                last_status="restore_blocked",
                last_message=message,
            )
            raise GitHubSyncError(message)

    files, warnings = _snapshot(root, store)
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
    manifest_path = f"{SYNC_DATA_DIR}/sync-manifest.json"
    # Publiceer het manifest pas nadat alle bijbehorende blobs zijn bevestigd.
    # Het manifest is het commitpunt van de complete gegevensmomentopname.
    manifest_batches = [batch for batch in batches if manifest_path in batch]
    if manifest_batches:
        batches = [batch for batch in batches if manifest_path not in batch] + manifest_batches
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
            # Bewaar de vorige volledig bevestigde basis tot de nieuwe
            # manifestatie met alle bestanden remote is bevestigd.
            "database_sha256": state.get("database_sha256"),
            "database_snapshot_sha256": state.get("database_snapshot_sha256"),
            "source_files": state.get("source_files", {}),
        }
        # De database-revisie wordt pas als herstelbasis vastgelegd wanneer
        # ook de manifestatie met de hashes van alle bijbehorende bestanden
        # remote is bevestigd. Zo kan een crash halverwege geen vals 'compleet'
        # synchronisatiecheckpoint achterlaten.
        manifest_path = f"{SYNC_DATA_DIR}/sync-manifest.json"
        if manifest_path in batch:
            try:
                committed_manifest = json.loads(files[manifest_path].decode("utf-8"))
                database_metadata = committed_manifest.get("database_snapshot") or {}
                if database_metadata.get("sha256"):
                    state["database_sha256"] = database_metadata["sha256"]
                    state["database_snapshot_sha256"] = database_metadata.get("compressed_sha256")
                    state["source_files"] = _manifest_source_files(committed_manifest)
            except (UnicodeDecodeError, ValueError, TypeError):
                # De volledige eindcontrole hieronder weigert een ongeldige
                # manifestatie; een ongeldige tussenstand wordt niet vertrouwd.
                pass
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
        state_payload["source_files"] = _manifest_source_files(sync_manifest)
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


def _background(root: Path, store: Any, restore_first: bool = False) -> None:
    """Herstel zo nodig eerst de remote basis en synchroniseer daarna op de achtergrond.

    De lokale database is duurzaam opgeslagen. Daarom hoeft een offline wijziging
    niet in een aparte tijdelijke kopie te worden bijgehouden: iedere poging bouwt
    opnieuw een complete, consistente snapshot. Bij afsluiten blijft de database
    staan en wordt bij de volgende start opnieuw gecontroleerd.
    """
    global _thread, _sync_requested_again
    attempt = 0
    retry_delays = (30, 60, 120, 240, 480, 900)

    while True:
        try:
            # Als de eerste controle bij het opstarten door een netwerkstoring
            # mislukte, haal dan eerst de remote database en bestanden opnieuw
            # op. Pas na geslaagd herstel mag synchronisatie uploaden. Dit
            # voorkomt dat een lege tweede computer de remote back-up vervangt.
            startup_status = _read(root / STATUS, {})
            if restore_first or (
                startup_status.get("restore_blocked")
                and startup_status.get("remote_data_status") == "unavailable"
            ):
                # Bij een nieuwe applicatiestart is een herstelcontrole altijd
                # verplicht, ook als het statusbestand nog een eerdere geslaagde
                # controle vermeldt. Een mislukte tijdelijke controle blijft
                # geblokkeerd en wordt via de bestaande retrylus opnieuw geprobeerd.
                restore_first = False
                restore_result = restore_remote_data(root)
                if restore_result.get("restored"):
                    # Store initialiseert schema-migraties. De database kan zojuist
                    # zijn vervangen door de remote snapshot; initialiseer daarom
                    # opnieuw vóór synchronisatie. Store opent verbindingen per
                    # bewerking, dus bestaande requestreferenties blijven bruikbaar.
                    store = store.__class__(root)
                refreshed_status = _read(root / STATUS, {})
                if refreshed_status.get("restore_blocked"):
                    raise GitHubSyncError(
                        refreshed_status.get("remote_data_message")
                        or "Remote gegevensherstel is nog niet beschikbaar."
                    )

            synchronise(root, store)
            attempt = 0

            # Als er tijdens de upload nieuwe wijzigingen zijn opgeslagen,
            # voer dan meteen één extra ronde uit voordat de thread stopt.
            with _lock:
                if _sync_requested_again:
                    _sync_requested_again = False
                    _status(
                        root,
                        running=True,
                        last_status="running",
                        last_message="De nieuwste wijzigingen worden in een vervolgronde gesynchroniseerd.",
                    )
                    continue
                _thread = None
                return

        except Exception as exc:
            LOGGER.exception("Automatische GitHub-synchronisatie is mislukt.")
            current_status = _read(root / STATUS, {})
            if (
                current_status.get("restore_blocked")
                and current_status.get("remote_data_status") != "unavailable"
            ):
                # Een inhoudelijk conflict of ongeldige configuratie vraagt om
                # beoordeling. Alleen een tijdelijke netwerkstoring krijgt
                # automatisch een nieuwe herstelpoging.
                _status(
                    root, running=False, last_status="error",
                    last_message=str(exc),
                )
                with _lock:
                    _thread = None
                    _sync_requested_again = False
                return

            attempt += 1
            delay = retry_delays[min(attempt - 1, len(retry_delays) - 1)]
            _status(
                root,
                running=True,
                last_status="retrying",
                retry_attempt=attempt,
                retry_in_seconds=delay,
                last_message=(
                    f"Synchronisatie is niet gelukt. Automatische nieuwe poging "
                    f"over {delay} seconden. Lokale gegevens blijven bewaard. "
                    f"Details: {exc}"
                ),
            )

            # Een nieuwe gebruikershandeling tijdens de wachttijd maakt de
            # geplande retry directer; de volledige snapshot bevat alle wijzigingen.
            with _lock:
                if _sync_requested_again:
                    _sync_requested_again = False
                    continue
            time.sleep(delay)
            with _lock:
                if _sync_requested_again:
                    _sync_requested_again = False


def start_background_sync(
    root: Path, store: Any, *, restore_first: bool = False
) -> bool:
    """Start synchronisatie; optioneel wordt eerst verplicht remote herstel uitgevoerd."""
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
            args=(root, store, restore_first),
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
