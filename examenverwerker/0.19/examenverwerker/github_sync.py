"""Automatische synchronisatie van gecontroleerde examenbestanden naar GitHub.

De app blijft lokaal werken. Na bevestiging van metadata of afronding van een
workflowstap wordt op de achtergrond een atomische GitHub-commit gemaakt.
Het SQLite-bestand, tokens en lokale bestandspaden worden nooit geüpload.
"""
from __future__ import annotations

import base64
import hashlib
import json
import logging
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

import fitz
from PIL import Image

from .learning_diagnostics import _pseudonymous_exam_key, build_exam_learning_dataset

LOGGER = logging.getLogger("examenverwerker.github_sync")
SERVICE_NAME = "Examenverwerker GitHub Sync"
CONFIG = ".github-sync-config.json"
STATE = ".github-sync-state.json"
STATUS = ".github-sync-status.json"
MAX_BLOB = 45 * 1024 * 1024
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
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except urllib.error.HTTPError as exc:
        try:
            detail = json.loads(exc.read().decode("utf-8")).get("message", "")
        except Exception:
            detail = ""
        if exc.code in (401, 403):
            message = "GitHub weigert toegang. Controleer het token en de Contents-rechten (read/write)."
        elif exc.code == 404:
            message = "Repository of branch niet gevonden. Controleer naam en toegangsrechten."
        elif exc.code == 409:
            message = "De GitHub-branch is ondertussen gewijzigd. Probeer opnieuw."
        else:
            message = f"GitHub gaf HTTP {exc.code} terug."
        raise GitHubSyncError(message + ((" " + detail) if detail else "")) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise GitHubSyncError("GitHub is niet bereikbaar. De gegevens blijven lokaal bewaard.") from exc
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise GitHubSyncError("GitHub stuurde een ongeldig API-antwoord terug.") from exc


def _repo_name(value: str) -> str:
    value = str(value or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", value):
        raise GitHubSyncError("Vul de repository in als eigenaar/repository.")
    return value


def save_configuration(root: Path, repository: str, token: str, branch: str = "main") -> dict:
    """Test de verbinding en sla het geheim uitsluitend in de OS-kluis op."""
    repository = _repo_name(repository)
    branch = str(branch or "main").strip()
    if not re.fullmatch(r"[A-Za-z0-9._/-]{1,120}", branch) or branch.startswith("/"):
        raise GitHubSyncError("De branchnaam is ongeldig.")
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
    config = _config(root)
    status = _read(root / STATUS, {})
    # Een geforceerd afgesloten programma kan een oude status 'running'
    # achterlaten. Bij een nieuwe start bestaat de vorige thread niet meer;
    # markeer die synchronisatie dan als onderbroken en laat opnieuw starten.
    if status.get("running"):
        active_thread = _thread is not None and _thread.is_alive()
        if not active_thread:
            status.update({
                "running": False,
                "last_status": "interrupted",
                "last_message": "De vorige synchronisatie is onderbroken. Start opnieuw om de laatste wijzigingen te verzenden.",
            })
            _write(root / STATUS, status)
    repository = str(config.get("repository") or "")
    available = False
    if repository:
        try:
            import keyring
            available = bool(_secure_keyring(keyring) and keyring.get_password(SERVICE_NAME, repository))
        except Exception:
            available = False
    return {
        "configured": bool(repository and available),
        "repository": repository,
        "branch": config.get("branch", "main"),
        "visibility": config.get("repository_visibility", "unknown"),
        "running": bool(status.get("running", False)),
        "last_status": status.get("last_status", "not_started"),
        "last_message": status.get("last_message", ""),
        "last_sync_at": status.get("last_sync_at"),
        "last_commit": status.get("last_commit"),
        "files_uploaded": int(status.get("files_uploaded", 0) or 0),
        "bytes_uploaded": int(status.get("bytes_uploaded", 0) or 0),
        "warnings": status.get("warnings", []),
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
    """Verzamel bevestigde examens, originele PDF's, stitched beelden, snippets en leerdata."""
    exams = [
        exam for row in store.list_exams()
        if (exam := store.get_exam(row["id"])) is not None and bool(exam.get("confirmed"))
    ]
    dataset = build_exam_learning_dataset(exams, store.list_fragment_feedback())
    files: dict[str, bytes] = {}
    register = []
    warnings: list[str] = []
    for exam in exams:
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
        register.append(entry)

        for local_file in sorted(exam_root.rglob("*")):
            if not local_file.is_file():
                continue
            if any(part.startswith(".") or part == "__pycache__" for part in local_file.parts):
                continue
            if local_file.suffix.lower() not in {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".json", ".txt"}:
                continue
            try:
                raw = local_file.read_bytes()
                relative = local_file.relative_to(exam_root).as_posix()
            except OSError as exc:
                warnings.append(f"{local_file.name}: bestand kon niet worden gelezen ({exc}).")
                continue
            remote = f"exams/{key}/{relative}"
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

        files[f"exams/{key}/BRONVERMELDING.md"] = _source_markdown(
            str(exam.get("title") or "Examen"), key, sources
        ).encode("utf-8")
        files[f"exams/{key}/bronvermelding.json"] = json.dumps(
            entry, ensure_ascii=False, indent=2
        ).encode("utf-8")

    register_data = {
        "schema_version": "1.0",
        "exam_count": len(register), "exams": register,
        "policy": {
            "pdf_author_metadata_is_primary": True,
            "organisation_mentions_are_not_automatically_legal_authorship": True,
            "unknown_authors_are_flagged": True,
        },
    }
    files["bronnenregister.json"] = json.dumps(register_data, ensure_ascii=False, indent=2).encode("utf-8")
    files["BRONVERMELDINGEN.md"] = (
        "# Bronvermeldingen\n\nPer examen staat een afzonderlijk bestand BRONVERMELDING.md. "
        "Het centrale register vermeldt de auteur volgens de PDF-metadata en instanties "
        "die op de eerste pagina's zijn aangetroffen.\n\n"
        + "\n".join(f"- {item['exam_key']} — {item['title']}" for item in register) + "\n"
    ).encode("utf-8")
    files["learning/examenverwerker-leerdataset.json"] = json.dumps(
        dataset, ensure_ascii=False, indent=2
    ).encode("utf-8")
    files["README.md"] = (
        "# Examenverwerker — gesynchroniseerde data\n\n"
        "Deze repository bevat de lokale bron-PDF's, stitched afbeeldingen, snippets, "
        "workflow-evidence en gecontroleerde leerdata. De bronvermeldingen staan in "
        "bronnenregister.json en BRONVERMELDINGEN.md. De SQLite-database en lokale "
        "bestandspaden worden niet gesynchroniseerd.\n"
    ).encode("utf-8")
    manifest = {
        "schema_version": "1.0",
        "file_count": len(files),
        "files": [
            {"path": path, "sha256": _sha(data), "size_bytes": len(data)}
            for path, data in sorted(files.items())
        ],
        "learning_dataset_schema": dataset.get("schema_version"),
    }
    files["sync-manifest.json"] = json.dumps(manifest, ensure_ascii=False, indent=2).encode("utf-8")
    return files, warnings


def _branch_head(token: str, repository: str, branch: str) -> str:
    encoded = urllib.parse.quote(branch, safe="")
    try:
        ref = _request(token, "GET", f"/repos/{repository}/git/ref/heads/{encoded}")
        return str(ref["object"]["sha"])
    except GitHubSyncError as exc:
        if "niet gevonden" not in str(exc):
            raise
    info = _request(token, "GET", f"/repos/{repository}")
    default = str(info.get("default_branch") or "")
    if default:
        try:
            ref = _request(token, "GET", f"/repos/{repository}/git/ref/heads/{urllib.parse.quote(default, safe='')}")
            sha = str(ref["object"]["sha"])
            _request(token, "POST", f"/repos/{repository}/git/refs", {"ref": "refs/heads/" + branch, "sha": sha})
            return sha
        except GitHubSyncError:
            # Een nieuw aangemaakte repository kan nog leeg zijn en dus
            # nog geen branchref hebben. Initialiseer die hieronder.
            pass

    # Ondersteun ook een lege repository zonder README of eerste commit.
    empty_tree = _request(token, "POST", f"/repos/{repository}/git/trees", {"tree": []})
    initial_commit = _request(token, "POST", f"/repos/{repository}/git/commits", {
        "message": "Initialiseer examenverwerker-synchronisatie",
        "tree": empty_tree["sha"],
        "parents": [],
    })
    _request(token, "POST", f"/repos/{repository}/git/refs", {
        "ref": "refs/heads/" + branch,
        "sha": initial_commit["sha"],
    })
    return str(initial_commit["sha"])


def synchronise(root: Path, store: Any) -> dict:
    """Upload wijzigingen als één commit en bewaar pas daarna de lokale hashstaat."""
    config = _config(root)
    repository = _repo_name(config.get("repository", ""))
    branch = str(config.get("branch") or "main")
    token = _token(repository)
    files, warnings = _snapshot(root, store)
    state = _read(root / STATE, {})
    if not isinstance(state, dict) or state.get("repository") != repository or state.get("branch") != branch:
        state = {"repository": repository, "branch": branch, "files": {}}
    previous = state.get("files") or {}
    changed = {path: data for path, data in files.items() if previous.get(path) != _sha(data)}
    if not changed:
        result = {
            "running": False, "last_status": "up_to_date",
            "last_message": "GitHub bevat al de meest recente bevestigde gegevens.",
            "last_sync_at": _now(), "files_uploaded": 0, "bytes_uploaded": 0,
            "warnings": warnings,
        }
        _status(root, **result)
        return result

    head = _branch_head(token, repository, branch)
    commit_info = _request(token, "GET", f"/repos/{repository}/git/commits/{head}")
    entries = []
    bytes_uploaded = 0
    for path, data in sorted(changed.items()):
        blob = _request(token, "POST", f"/repos/{repository}/git/blobs", {
            "content": base64.b64encode(data).decode("ascii"), "encoding": "base64",
        })
        entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]})
        bytes_uploaded += len(data)
    tree = _request(token, "POST", f"/repos/{repository}/git/trees", {
        "base_tree": commit_info["tree"]["sha"], "tree": entries,
    })
    commit = _request(token, "POST", f"/repos/{repository}/git/commits", {
        "message": "Synchroniseer examenbestanden en leerdata " + _now(),
        "tree": tree["sha"], "parents": [head],
    })
    _request(token, "PATCH", f"/repos/{repository}/git/refs/heads/{urllib.parse.quote(branch, safe='')}", {
        "sha": commit["sha"], "force": False,
    })
    _write(root / STATE, {
        "repository": repository, "branch": branch, "last_commit": commit["sha"],
        "files": {path: _sha(data) for path, data in files.items()},
    })
    result = {
        "running": False, "last_status": "success",
        "last_message": f"{len(changed)} bestanden gesynchroniseerd naar {repository}/{branch}.",
        "last_sync_at": _now(), "last_commit": commit["sha"],
        "files_uploaded": len(changed), "bytes_uploaded": bytes_uploaded,
        "warnings": warnings,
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
        _status(root, running=True, last_status="running", last_message="Synchronisatie wordt uitgevoerd.")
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
