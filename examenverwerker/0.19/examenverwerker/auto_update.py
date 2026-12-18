"""Veilige, automatische code-updates voor de Windows Examenverwerker.

De updater gebruikt uitsluitend de openbare GitHub-ontwikkelbranch die in
deze module is vastgelegd. Er is geen Git-installatie of GitHub-token nodig.
Alleen programmabestanden binnen deze versie-map worden bijgewerkt. Lokale
examendata, synchronisatiebestanden, tokens, databases en virtuele omgevingen
worden expliciet uitgesloten.

De updater wordt vanuit start.bat/start.ps1 uitgevoerd voordat de webserver
start. Daardoor worden bestanden nooit vervangen terwijl de applicatie ze
gebruikt. Een volledige update wordt eerst gedownload en gecontroleerd; pas
daarna worden de bestanden vervangen. Bij een fout worden reeds vervangen
bestanden vanuit een lokale back-up hersteld.
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

OWNER = "aadpors"
REPOSITORY = "biologie-in-ontwikkeling"
BRANCH = "bouw/examenverwerker-0.21-erratum-score"
REMOTE_PREFIX = "examenverwerker/0.19/"
STATE_FILE = ".auto-update-state.json"
STAGING_DIR = ".auto-update-staging"
BACKUP_DIR = ".auto-update-backup"

# Deze kleine bootstraplaag blijft bij een rollback op de huidige versie.
# Zo blijft de rollbackpauze werken en kan de gebruiker updates later hervatten.
ROLLBACK_BOOTSTRAP_FILES = {
    "examenverwerker/auto_update.py",
    "examenverwerker/launcher.py",
    "examenverwerker/browser_sessions.py",
    "README.md",
    "CHANGELOG.md",
    "start.bat",
    "start.ps1",
    "enable-auto-updates.ps1",
    "rollback-latest.ps1",
    "resume-auto-updates.ps1",
}
TIMEOUT_SECONDS = 35
MAX_FILE_BYTES = 60 * 1024 * 1024
LOGGER = logging.getLogger("examenverwerker.auto_update")


class UpdateError(RuntimeError):
    """Een fout bij het veilig controleren, downloaden of toepassen van updates."""


def _github_token() -> str | None:
    """Lees zo mogelijk het bestaande token uit Windows Credential Manager.

    De synchronisatie slaat dit token al veilig op via keyring. Hergebruik
    dezelfde beveiligde opslag voor updatecontroles, zodat die niet afhankelijk
    zijn van GitHubs veel kleinere anonieme API-limiet. Het token wordt nooit
    naar bestanden, logs of foutmeldingen geschreven.
    """
    try:
        import keyring

        value = keyring.get_password("Examenverwerker GitHub Sync", f"{OWNER}/{REPOSITORY}")
        return value if value else None
    except Exception:
        # Een installatie zonder geconfigureerde sleutelkluis kan nog steeds
        # proberen anoniem te controleren; een API-limietfout blijft niet fataal.
        return None


def _api_json(endpoint: str) -> dict[str, Any]:
    """Vraag GitHub-metadata op; gebruik het bestaande beveiligde token indien beschikbaar."""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "Examenverwerker-Automatische-Update",
    }
    token = _github_token()
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(
        "https://api.github.com" + endpoint,
        headers=headers,
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        if exc.code == 403:
            remaining = exc.headers.get("X-RateLimit-Remaining", "")
            if remaining == "0":
                raise UpdateError(
                    "GitHub heeft de API-limiet bereikt. De updater gebruikt het "
                    "opgeslagen beveiligde token als dat beschikbaar is; controleer "
                    "of GitHub-synchronisatie eerder is ingesteld."
                ) from exc
        raise UpdateError(f"GitHub weigert de updatecontrole: HTTP {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as exc:
        raise UpdateError(f"GitHub is tijdelijk niet bereikbaar: {exc}") from exc
    if not isinstance(payload, dict):
        raise UpdateError("GitHub gaf een onverwacht antwoord terug.")
    return payload


def _download(url: str) -> bytes:
    """Download één bestand via HTTPS en begrens de maximale bestandsgrootte."""
    request = urllib.request.Request(
        url, headers={"User-Agent": "Examenverwerker-Automatische-Update"}
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            data = response.read(MAX_FILE_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise UpdateError(f"Een updatebestand kon niet worden opgehaald: {exc}") from exc
    if len(data) > MAX_FILE_BYTES:
        raise UpdateError("Een updatebestand is groter dan de toegestane 60 MB.")
    return data


def _download_commit_file(commit_sha: str, relative_path: str) -> bytes:
    """Download immutable file content from a commit, outside the GitHub API quota.

    The commit SHA makes this raw URL immutable. Callers verify the returned
    bytes against the blob SHA supplied by the recursive Git tree before use.
    """
    if not re.fullmatch(r"[0-9a-f]{40}", str(commit_sha or "")):
        raise UpdateError("GitHub gaf geen geldige commit-SHA voor de bestandsdownload.")
    if not _is_managed_program_file(relative_path):
        raise UpdateError("Een onveilig updatebestandspad is geweigerd.")
    encoded_path = urllib.parse.quote(
        f"{REMOTE_PREFIX}{relative_path}", safe="/"
    )
    url = (
        f"https://raw.githubusercontent.com/{OWNER}/{REPOSITORY}/"
        f"{commit_sha}/{encoded_path}"
    )
    return _download(url)


def _git_blob_sha(data: bytes) -> str:
    """Bereken dezelfde SHA-1 als Git voor een blob, zodat inhoud lokaal vergelijkbaar is."""
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data).hexdigest()



_VERSION_PATTERN = re.compile(r"""__version__\s*=\s*['"](\d+)\.(\d+)\.(\d+)['"]""")
_VERSION_FILE = "examenverwerker/__init__.py"


def _version_from_bytes(data: bytes, source: str) -> tuple[int, int, int]:
    """Lees een strikte x.y.z-versie uit de Python-applicatiemodule."""
    try:
        content = data.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise UpdateError(f"De versiemodule uit {source} is geen geldige UTF-8.") from exc
    match = _VERSION_PATTERN.search(content)
    if not match:
        raise UpdateError(f"Geen geldige applicatieversie gevonden in {source}.")
    return tuple(int(part) for part in match.groups())


def _version_text(version: tuple[int, int, int]) -> str:
    return ".".join(str(part) for part in version)


def _is_managed_program_file(relative_path: str) -> bool:
    """Sta alleen programmabestanden toe en bescherm alle lokale gegevens."""
    path = PurePosixPath(relative_path)
    if (path.is_absolute() or ".." in path.parts or not path.parts
            or "\\" in relative_path or ":" in relative_path):
        return False
    if path.parts[0] != "examenverwerker" and path.parts[0] not in {
        "static", "templates", "tools", "tests", "learning", "docs", "assets",
        # Vaste, versiebeheerde curriculumconfiguratie hoort bij de applicatie.
        # Deze twee bestanden zijn geen gebruikersdata en moeten bij een update
        # samen met main.py worden vervangen.
        "rubricering-taxonomy.json", "rubricering-legacy-2023-2026.json",
        "setup-ai-rubricering.ps1",
        "README.md", "CHANGELOG.md", "requirements.txt",
        "requirements-dev.txt", "start.bat",
        "start.ps1", "start-test.bat", "start-test.ps1",
        "enable-auto-updates.ps1", "rollback-latest.ps1",
        "resume-auto-updates.ps1",
    }:
        return False
    protected_parts = {
        ".venv", "data", "test-data", "synced-data", "__pycache__",
        ".pytest_cache", ".auto-update-staging", ".auto-update-backup",
    }
    if any(part in protected_parts for part in path.parts):
        return False
    filename = path.name.lower()
    if filename in {
        ".github-sync-config.json", ".github-sync-state.json",
        ".github-sync-status.json", STATE_FILE,
    }:
        return False
    if filename.endswith((".sqlite", ".sqlite3", ".db", ".pyc", ".log")):
        return False
    return True


def _remote_files(tree: dict[str, Any]) -> dict[str, str]:
    """Selecteer reguliere bestanden uit alleen de versie-map."""
    if tree.get("truncated"):
        raise UpdateError("GitHub heeft de volledige bestandslijst niet teruggegeven; update veilig afgebroken.")
    entries = tree.get("tree", [])
    if not isinstance(entries, list):
        raise UpdateError("De GitHub-bestandslijst is ongeldig.")
    result: dict[str, str] = {}
    for entry in entries:
        if not isinstance(entry, dict) or entry.get("type") != "blob":
            continue
        full_path = str(entry.get("path", ""))
        if not full_path.startswith(REMOTE_PREFIX):
            continue
        relative = full_path[len(REMOTE_PREFIX):]
        if not relative or not _is_managed_program_file(relative):
            continue
        if entry.get("size", 0) > MAX_FILE_BYTES:
            raise UpdateError(f"Updatebestand te groot: {relative}")
        result[relative] = str(entry["sha"])
    return result


def _read_state(project_root: Path) -> dict[str, Any]:
    """Lees de vorige update-inventaris; een ontbrekend bestand is een eerste start."""
    try:
        value = json.loads((project_root / STATE_FILE).read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError, TypeError):
        return {}


def _safe_destination(root: Path, relative: str) -> Path:
    """Zet een gevalideerd GitHub-pad om naar een pad binnen de applicatiemap."""
    destination = (root / Path(*PurePosixPath(relative).parts)).resolve()
    if root.resolve() not in destination.parents:
        raise UpdateError("GitHub bevat een ongeldig bestandspad; update afgebroken.")
    return destination


def check_and_apply(project_root: Path) -> dict[str, Any]:
    """Controleer de branch-head en pas alle codewijzigingen als één transactie toe."""
    root = project_root.resolve()
    previous = _read_state(root)
    # Een handmatige rollback zet een tijdelijke updatepauze. De volgende
    # start mag de zojuist teruggezette versie niet direct weer overschrijven.
    if previous.get("rollback_pin"):
        return {
            "updated": False,
            "rollback_active": True,
            "commit": str(previous.get("commit") or ""),
            "changed_files": 0,
            "message": "Handmatige rollback actief; automatische updates zijn gepauzeerd.",
        }
    commit = _api_json(
        f"/repos/{OWNER}/{REPOSITORY}/commits/{urllib.parse.quote(BRANCH, safe='')}"
    )
    commit_sha = str(commit.get("sha", ""))
    tree_sha = str(commit.get("commit", {}).get("tree", {}).get("sha", ""))
    if not commit_sha or not tree_sha:
        raise UpdateError("GitHub gaf geen geldige commit- en tree-identiteit terug.")

    tree = _api_json(
        f"/repos/{OWNER}/{REPOSITORY}/git/trees/{tree_sha}?recursive=1"
    )
    remote = _remote_files(tree)

    # Een portable pakket bevat altijd zijn eigen applicatieversie. De
    # updater mag een nieuwere installatie nooit terugzetten naar een oudere
    # main-branch snapshot (dit gebeurde bij 0.20 toen main nog 0.19.49 was).
    # Vergelijk de semantische versie vóórdat enig programmabestand wordt
    # vervangen. De Git-blob blijft ook voor de latere staging herbruikbaar.
    preloaded_blobs: dict[str, bytes] = {}
    local_version_path = _safe_destination(root, _VERSION_FILE)
    if local_version_path.is_file():
        local_version = _version_from_bytes(
            local_version_path.read_bytes(), str(local_version_path)
        )
        remote_version_sha = remote.get(_VERSION_FILE)
        if not remote_version_sha:
            raise UpdateError(
                "De remote programmaversie ontbreekt; automatische update veilig afgebroken."
            )
        remote_version_data = _download_commit_file(commit_sha, _VERSION_FILE)
        if _git_blob_sha(remote_version_data) != remote_version_sha:
            raise UpdateError("Integriteitscontrole van de remote versiemodule is mislukt.")
        remote_version = _version_from_bytes(
            remote_version_data, f"GitHub {BRANCH}/{REMOTE_PREFIX}{_VERSION_FILE}"
        )
        if remote_version < local_version:
            LOGGER.warning(
                "Automatische update overgeslagen: lokale versie %s is nieuwer dan remote %s.",
                _version_text(local_version), _version_text(remote_version),
            )
            return {
                "updated": False,
                "version_downgrade_blocked": True,
                "local_version": _version_text(local_version),
                "remote_version": _version_text(remote_version),
                "commit": commit_sha,
                "changed_files": 0,
                "message": (
                    f"Update overgeslagen: lokale versie {_version_text(local_version)} "
                    f"is nieuwer dan de beschikbare remote versie {_version_text(remote_version)}."
                ),
            }
        preloaded_blobs[_VERSION_FILE] = remote_version_data

    previous_managed = set(previous.get("managed_files", []))
    staging = root / STAGING_DIR
    backup_root = root / BACKUP_DIR / datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True, exist_ok=True)

    changed: dict[str, bytes] = {}
    for relative, remote_sha in remote.items():
        local_path = _safe_destination(root, relative)
        try:
            local_data = local_path.read_bytes()
        except OSError:
            local_data = None
        if local_data is not None and _git_blob_sha(local_data) == remote_sha:
            continue
        # Gebruik de commit-SHA in de raw URL: de inhoud is immutable, wordt
        # niet per bestand via de anonieme GitHub API opgehaald en blijft toch
        # geverifieerd met de blob-SHA uit de recursive tree.
        data = preloaded_blobs.get(relative)
        if data is None:
            data = _download_commit_file(commit_sha, relative)
        if _git_blob_sha(data) != remote_sha:
            raise UpdateError(f"Integriteitscontrole mislukt voor {relative}.")
        staged_path = _safe_destination(staging, relative)
        staged_path.parent.mkdir(parents=True, exist_ok=True)
        staged_path.write_bytes(data)
        changed[relative] = data

    deleted = sorted(previous_managed - set(remote))
    if not changed and not deleted and previous.get("commit") == commit_sha:
        shutil.rmtree(staging, ignore_errors=True)
        return {"updated": False, "commit": commit_sha, "changed_files": 0}

    # Alle downloads zijn nu compleet en op hun Git-blobhash gecontroleerd.
    # Bewaar bestaande bestanden voordat één enkele programmamap wordt aangepast.
    applied: list[str] = []
    overwritten_files: list[str] = []
    added_files: list[str] = []
    deleted_files: list[str] = []
    backup_root.mkdir(parents=True, exist_ok=True)
    (backup_root / "previous-state.json").write_text(
        json.dumps(previous, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    try:
        for relative in sorted(changed):
            destination = _safe_destination(root, relative)
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                backup = _safe_destination(backup_root, relative)
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(destination, backup)
                overwritten_files.append(relative)
            else:
                added_files.append(relative)
            os.replace(_safe_destination(staging, relative), destination)
            applied.append(relative)

        # Verwijder uitsluitend bestanden die deze updater in een eerdere
        # versie zelf heeft beheerd. Onbekende lokale bestanden blijven staan.
        for relative in deleted:
            destination = _safe_destination(root, relative)
            if destination.is_file():
                backup = _safe_destination(backup_root, relative)
                backup.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(destination, backup)
                destination.unlink()
                applied.append(relative)
                deleted_files.append(relative)

        state = {
            "repository": f"{OWNER}/{REPOSITORY}",
            "branch": BRANCH,
            "commit": commit_sha,
            "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "managed_files": sorted(remote),
        }
        # Leg eerst de rollbackinformatie vast. De nieuwe statefile wordt
        # als laatste atomisch vervangen; bij een fout blijft de oude state actief.
        rollback_manifest = {
            "schema_version": 1,
            "from_commit": previous.get("commit"),
            "to_commit": commit_sha,
            "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "previous_state": previous,
            "overwritten_files": sorted(overwritten_files),
            "added_files": sorted(added_files),
            "deleted_files": sorted(deleted_files),
        }
        (backup_root / "rollback-manifest.json").write_text(
            json.dumps(rollback_manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        temporary_state = root / (STATE_FILE + ".tmp")
        temporary_state.write_text(
            json.dumps(state, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary_state, root / STATE_FILE)
    except Exception as exc:
        # Rollback van alle reeds vervangen bestanden; nieuwe bestanden worden
        # verwijderd en oude versies worden uit de back-up teruggezet.
        for relative in reversed(applied):
            destination = _safe_destination(root, relative)
            backup = _safe_destination(backup_root, relative)
            if backup.is_file():
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(backup, destination)
            elif destination.exists():
                destination.unlink()
        raise UpdateError(f"Update niet volledig toegepast; herstel uitgevoerd: {exc}") from exc
    finally:
        shutil.rmtree(staging, ignore_errors=True)

    # Bewaar vijf recente volledige herstelsets; oudere sets worden pas
    # verwijderd nadat de nieuwe versie en het rollbackmanifest zijn bevestigd.
    backup_parent = root / BACKUP_DIR
    if backup_parent.exists():
        backups = sorted(p for p in backup_parent.iterdir() if p.is_dir())
        for old_backup in backups[:-5]:
            shutil.rmtree(old_backup, ignore_errors=True)

    return {
        "updated": bool(changed or deleted),
        "commit": commit_sha,
        "changed_files": len(changed),
        "deleted_files": len(deleted),
        "rollback_available": bool(previous.get("commit") and previous.get("commit") != commit_sha),
        "retained_rollback_sets": 5,
    }




def rollback_latest(project_root: Path) -> dict[str, Any]:
    """Zet de vorige programmaversie terug en pauzeert updates tot vrijgave."""
    root = project_root.resolve()
    current_state = _read_state(root)
    current_commit = str(current_state.get("commit") or "")
    backup_parent = root / BACKUP_DIR
    candidates = sorted(
        (path for path in backup_parent.iterdir() if path.is_dir()),
        reverse=True,
    ) if backup_parent.is_dir() else []

    selected = None
    manifest = None
    for backup_root in candidates:
        manifest_path = backup_root / "rollback-manifest.json"
        if not manifest_path.is_file():
            continue
        try:
            candidate = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if str(candidate.get("to_commit") or "") == current_commit:
            selected = backup_root
            manifest = candidate
            break

    if selected is None or manifest is None:
        raise UpdateError(
            "Er is geen bewaarde herstelset voor de huidige versie. "
            "De updater heeft niets gewijzigd."
        )
    previous_state = manifest.get("previous_state") or {}
    previous_commit = str(manifest.get("from_commit") or "")
    if (
        not previous_commit
        or previous_commit == current_commit
        or str(previous_state.get("commit") or "") != previous_commit
    ):
        raise UpdateError(
            "De herstelset bevat geen geldige vorige programmaversie; rollback is afgebroken."
        )

    overwritten = list(manifest.get("overwritten_files") or [])
    added = list(manifest.get("added_files") or [])
    deleted = list(manifest.get("deleted_files") or [])
    # Laat updater en start-/beheerbestanden staan. De nieuwere bootstrap
    # moet de rollbackpauze herkennen; anders zou de oude updater de rollback
    # bij de eerstvolgende start direct weer ongedaan maken.
    restore_paths = sorted(set(overwritten + deleted) - ROLLBACK_BOOTSTRAP_FILES)
    remove_paths = sorted(set(added) - ROLLBACK_BOOTSTRAP_FILES)

    # Controleer alle paden en back-ups voordat de eerste wijziging plaatsvindt.
    for relative in restore_paths:
        backup = _safe_destination(selected, relative)
        if not backup.is_file():
            raise UpdateError(f"De rollbackkopie voor '{relative}' ontbreekt.")
        _safe_destination(root, relative)
    for relative in remove_paths:
        _safe_destination(root, relative)

    # Bewaar de huidige versie tijdelijk zodat ook een mislukte rollback
    # volledig kan worden teruggedraaid.
    with tempfile.TemporaryDirectory(prefix="examenverwerker-rollback-", dir=root) as temporary:
        current_backup_root = Path(temporary)
        existing_now: set[str] = set()
        for relative in sorted(set(restore_paths + remove_paths)):
            destination = _safe_destination(root, relative)
            if destination.is_file():
                staged = _safe_destination(current_backup_root, relative)
                staged.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(destination, staged)
                existing_now.add(relative)

        try:
            for relative in restore_paths:
                source = _safe_destination(selected, relative)
                destination = _safe_destination(root, relative)
                destination.parent.mkdir(parents=True, exist_ok=True)
                staged = destination.with_name(destination.name + ".rollback-tmp")
                shutil.copy2(source, staged)
                os.replace(staged, destination)

            for relative in remove_paths:
                destination = _safe_destination(root, relative)
                if destination.is_file():
                    destination.unlink()

            restored_state = dict(previous_state)
            restored_state["managed_files"] = sorted(
                set(previous_state.get("managed_files", []))
                | ROLLBACK_BOOTSTRAP_FILES
            )
            restored_state["rollback_pin"] = previous_commit
            restored_state["rollback_from_commit"] = current_commit
            restored_state["rollback_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            temporary_state = root / (STATE_FILE + ".rollback-tmp")
            temporary_state.write_text(
                json.dumps(restored_state, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
            os.replace(temporary_state, root / STATE_FILE)
        except Exception as exc:
            # Herstel de huidige programmaversie wanneer de rollback zelf
            # ergens halverwege faalt.
            for relative in sorted(set(restore_paths + remove_paths)):
                destination = _safe_destination(root, relative)
                staged = _safe_destination(current_backup_root, relative)
                if relative in existing_now and staged.is_file():
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(staged, destination)
                elif destination.exists():
                    destination.unlink()
            temporary_state = root / (STATE_FILE + ".rollback-tmp")
            temporary_state.unlink(missing_ok=True)
            raise UpdateError(f"Rollback afgebroken; de huidige versie is hersteld: {exc}") from exc

    return {
        "rolled_back": True,
        "from_commit": current_commit,
        "to_commit": previous_commit,
        "restored_files": len(restore_paths),
        "removed_added_files": len(remove_paths),
        "updates_paused": True,
    }


def resume_auto_updates(project_root: Path) -> dict[str, Any]:
    """Hervat branch-updates nadat een rollback bewust is beoordeeld."""
    root = project_root.resolve()
    state = _read_state(root)
    if not state.get("rollback_pin"):
        return {"resumed": False, "message": "Er is geen rollbackpauze actief."}
    state.pop("rollback_pin", None)
    state.pop("rollback_from_commit", None)
    state.pop("rollback_at", None)
    temporary_state = root / (STATE_FILE + ".resume-tmp")
    temporary_state.write_text(
        json.dumps(state, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary_state, root / STATE_FILE)
    return {"resumed": True, "commit": state.get("commit")}


def main() -> int:
    """CLI voor automatische updates en expliciete herstelhandelingen."""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    root = Path(__file__).resolve().parent.parent

    # Rollback en hervatten zijn expliciete beheeracties. Fouten hierbij
    # krijgen een niet-nul exitcode zodat een beheerder weet dat herstel niet lukte.
    if "--rollback-latest" in sys.argv:
        try:
            result = rollback_latest(root)
        except Exception as exc:
            LOGGER.error("Rollback niet uitgevoerd: %s", exc)
            return 1
        print(
            f"Rollback uitgevoerd: {result['from_commit'][:10]} → "
            f"{result['to_commit'][:10]}. Automatische updates zijn gepauzeerd."
        )
        return 0

    if "--resume-auto-updates" in sys.argv:
        try:
            result = resume_auto_updates(root)
        except Exception as exc:
            LOGGER.error("Automatische updates konden niet worden hervat: %s", exc)
            return 1
        print(result.get("message") or "Automatische updates worden hervat.")
        return 0

    try:
        result = check_and_apply(root)
    except Exception as exc:
        LOGGER.warning("Automatische update niet uitgevoerd: %s", exc)
        LOGGER.warning("De lokaal geïnstalleerde versie wordt gewoon gestart.")
        return 0
    if result.get("rollback_active"):
        print(result.get("message") or "Handmatige rollback actief; automatische updates zijn gepauzeerd.")
    elif result["updated"]:
        print(
            f"Automatische update toegepast: {result['changed_files']} "
            f"bestanden bijgewerkt; commit {result['commit'][:10]}."
        )
    else:
        print("De Examenverwerker is al bijgewerkt.")

    # Bij een bestaande installatie wordt start.bat/start.ps1 zelf pas bij de
    # volgende start uitgevoerd. Laat daarom direct na een geslaagde code-update
    # de nieuwe lokale AI-bootstrap draaien. De normale starter controleert die
    # daarna opnieuw, maar slaat de modeldownload over zodra Qwen3 8B aanwezig is.
    # De CI kan dit expliciet uitschakelen; op andere platforms is Ollama Windows
    # niet van toepassing. Mislukte AI-installatie blokkeert de app-update niet.
    if result.get("updated") and os.name == "nt" and os.environ.get("EXAMENVERWERKER_SKIP_LOCAL_AI") != "1":
        ai_setup = root / "setup-ai-rubricering.ps1"
        if ai_setup.is_file():
            LOGGER.info("Lokale AI-engine na programmaupdate controleren en zo nodig installeren...")
            try:
                ai_result = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(ai_setup)],
                    check=False,
                )
                if ai_result.returncode != 0:
                    LOGGER.warning(
                        "Lokale AI-installatie is nog niet afgerond (exitcode %s); "
                        "de Examenverwerker start wel en probeert het bij een volgende start opnieuw.",
                        ai_result.returncode,
                    )
            except OSError as exc:
                LOGGER.warning("Lokale AI-installatie kon niet worden gestart: %s", exc)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
