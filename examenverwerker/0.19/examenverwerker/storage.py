"""Persistente opslag voor examens, documenten en workflowstatus.

SQLite is hier bewust gekozen: de app kan lokaal draaien zonder aparte
serverdatabase. De opslaglaag is klein gehouden, maar gebruikt transacties
voor wijzigingen die meerdere tabellen raken. PDF-bestanden zelf staan als
ongewijzigde bronbestanden in een map per examen; de database bewaart alleen
hun relatieve pad en controlehash.
"""
from __future__ import annotations

import hashlib
import json
import re
import sqlite3
import shutil
from contextlib import contextmanager
from pathlib import Path
from typing import Any


def resolve_shared_data_root(version_root: Path) -> Path:
    """Gebruik één gegevensmap voor alle versie-mappen van de applicatie.

    Iedere versie blijft afzonderlijk uitvoerbaar, maar examens horen niet
    opnieuw geïmporteerd te hoeven worden wanneer de gebruiker een nieuwe
    versie start. Daarom staat de gedeelde opslag één niveau boven de
    versiemap. Als daar nog geen opslag bestaat, wordt de bestaande 0.13-data
    één keer volledig gekopieerd. De oude map blijft onaangeroerd als
    terugvalkopie; bron-PDF's en SQLite-bestand gaan dus niet verloren.
    """
    shared_root = version_root.parent / "data"
    legacy_root = version_root.parent / "0.13" / "data"

    if not shared_root.exists() and legacy_root.is_dir():
        shared_root.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(legacy_root, shared_root)

    return shared_root.resolve()


class Store:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.db_path = self.root / "examenverwerker.sqlite3"
        self._initialise()

    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    @contextmanager
    def connection(self):
        """Beheer commit en sluiten expliciet; sqlite-contexten sluiten niet zelf."""
        db = self.connect()
        try:
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def backup_to(self, destination: Path) -> None:
        """Maak een consistente SQLite-momentopname zonder de actieve database te kopiëren.

        Een gewone kopie van het .sqlite3-bestand kan onvolledig zijn wanneer
        SQLite nog WAL-pagina's gebruikt. De officiële backup-API leest daarom
        een transactioneel consistente toestand, ook terwijl de applicatie
        actief is. De aanroeper schrijft het resultaat eerst naar een tijdelijk
        bestand en publiceert het pas nadat de integriteitscontrole slaagt.
        """
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)

        source = self.connect()
        target = sqlite3.connect(destination)
        try:
            # Kleine pagina-batches beperken de lockduur voor normale
            # schrijftransacties; SQLite herneemt de kopie zolang dat nodig is.
            source.backup(target, pages=256, sleep=0.01)
            check = target.execute("PRAGMA integrity_check").fetchone()
            if not check or check[0] != "ok":
                raise sqlite3.DatabaseError(
                    "De SQLite-momentopname is niet consistent: "
                    + str(check[0] if check else "geen integriteitsresultaat")
                )
            target.commit()
        except Exception:
            target.close()
            source.close()
            destination.unlink(missing_ok=True)
            raise
        else:
            target.close()
            source.close()

    def _initialise(self):
        with self.connection() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS exams (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    metadata_json TEXT NOT NULL DEFAULT '{}',
                    confirmed INTEGER NOT NULL DEFAULT 0,
                    published INTEGER NOT NULL DEFAULT 0,
                    published_at TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    exam_id TEXT NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
                    filename TEXT NOT NULL,
                    relative_path TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    page_count INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS publication_versions (
                    exam_id TEXT NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
                    version INTEGER NOT NULL,
                    published_at TEXT NOT NULL,
                    snapshot_json TEXT NOT NULL,
                    PRIMARY KEY (exam_id, version)
                );
                -- Append-only feedback: reviewed fragment outcomes are retained.
                CREATE TABLE IF NOT EXISTS fragment_learning_feedback (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    exam_id TEXT NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
                    stage TEXT NOT NULL,
                    source_hash TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    automatic_json TEXT NOT NULL,
                    accepted_json TEXT NOT NULL,
                    correction_summary_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS steps (
                    exam_id TEXT NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
                    step_key TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    evidence_json TEXT NOT NULL DEFAULT '{}',
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (exam_id, step_key)
                );
                -- Bewaar de laatst goedgekeurde momentopname wanneer een stap
                -- opnieuw wordt geopend. Pas bij de nieuwe afronding vergelijken
                -- we de definitieve inhoud en bepalen we of vervolgstappen echt
                -- opnieuw gecontroleerd moeten worden.
                CREATE TABLE IF NOT EXISTS step_reopen_baselines (
                    exam_id TEXT NOT NULL REFERENCES exams(id) ON DELETE CASCADE,
                    step_key TEXT NOT NULL,
                    evidence_json TEXT NOT NULL,
                    PRIMARY KEY (exam_id, step_key)
                );
            """)
            # SQLite CREATE TABLE IF NOT EXISTS past een bestaande database
            # niet aan. Deze migratie voegt publicatiestatus daarom alleen toe
            # wanneer de kolommen nog ontbreken; eerdere examens blijven intact.
            columns = {row[1] for row in db.execute("PRAGMA table_info(exams)").fetchall()}
            if "published" not in columns:
                db.execute("ALTER TABLE exams ADD COLUMN published INTEGER NOT NULL DEFAULT 0")
            if "published_at" not in columns:
                db.execute("ALTER TABLE exams ADD COLUMN published_at TEXT")
            self._backfill_legacy_rubricering(db)

    def _backfill_legacy_rubricering(self, db: sqlite3.Connection) -> None:
        """Vul de nieuwe rubriceringsstap voor bestaande 2023–2026-examens.

        De reeds gepubliceerde dataset bevat een docent-gecontroleerde
        rubricering. Bij de upgrade wordt die één keer naar de nieuwe
        workflowstap overgezet. Er wordt alleen een stap toegevoegd wanneer
        élke vraag een exacte koppeling op niveau/jaar/tijdvak/vraagnummer
        heeft. Een onvolledige match wordt nooit als goedgekeurd gemarkeerd.
        """
        rubric_path = Path(__file__).resolve().parent.parent / "rubricering-legacy-2023-2026.json"
        if not rubric_path.is_file():
            return
        try:
            records = json.loads(rubric_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return

        lookup: dict[tuple[str, int, int, int], dict[str, Any]] = {}
        for record in records:
            match = re.fullmatch(r"(ha|vw)(\d{2})t([12])-[^-]+-(\d+)", str(record.get("id", "")))
            if not match:
                continue
            level = "havo" if match.group(1) == "ha" else "vwo"
            key = (level, 2000 + int(match.group(2)), int(match.group(3)), int(match.group(4)))
            lookup[key] = record

        exams = db.execute("SELECT id, metadata_json FROM exams").fetchall()
        for exam_row in exams:
            existing = db.execute(
                "SELECT 1 FROM steps WHERE exam_id=? AND step_key='rubricering'",
                (exam_row["id"],),
            ).fetchone()
            if existing:
                continue
            metadata = json.loads(exam_row["metadata_json"] or "{}")
            level = str(metadata.get("level", "")).lower()
            try:
                year = int(metadata.get("year", 0))
                period = int(metadata.get("period", 0))
            except (TypeError, ValueError):
                continue
            if level not in {"havo", "vwo"} or not 2023 <= year <= 2026 or period not in {1, 2}:
                continue

            analysis_row = db.execute(
                "SELECT status, evidence_json FROM steps WHERE exam_id=? AND step_key='opgaven_analyse'",
                (exam_row["id"],),
            ).fetchone()
            if not analysis_row or analysis_row["status"] != "complete":
                continue
            analysis = json.loads(analysis_row["evidence_json"] or "{}")
            questions = analysis.get("questions", [])
            if not questions:
                continue

            assignments = []
            for question in questions:
                try:
                    number = int(question["question_number"])
                except (KeyError, TypeError, ValueError):
                    assignments = []
                    break
                record = lookup.get((level, year, period, number))
                if not record:
                    assignments = []
                    break
                assignments.append({
                    "question_number": number,
                    "theme": record["theme"],
                    "concept": record["concept"],
                    "end": record["end"],
                    "source": "legacy-curated-rubric",
                    "reviewed": True,
                })

            if len(assignments) != len(questions):
                continue
            evidence = {
                "questions": assignments,
                "reviewed": True,
                "reviewed_all_questions": True,
                "source": "legacy-curated-rubric",
                "source_version": "2023-2026",
                "level": level,
                "year": year,
                "period": period,
            }
            db.execute(
                "INSERT OR IGNORE INTO steps(exam_id, step_key, status, evidence_json) VALUES (?,?,?,?)",
                (exam_row["id"], "rubricering", "complete", json.dumps(evidence, ensure_ascii=False)),
            )

    @staticmethod
    def sha256(path: Path) -> str:
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def create_exam(self, exam_id: str, title: str, documents: list[dict[str, Any]]):
        with self.connection() as db:
            db.execute("INSERT INTO exams(id,title) VALUES (?,?)", (exam_id, title))
            for document in documents:
                db.execute(
                    "INSERT INTO documents(exam_id,filename,relative_path,sha256,metadata_json,page_count) VALUES (?,?,?,?,?,?)",
                    (exam_id, document["filename"], document["relative_path"], document["sha256"],
                     json.dumps(document["metadata"], ensure_ascii=False), document["page_count"]),
                )

    def find_exam_by_document_hashes(self, hashes: list[str]):
        """Zoek een eerder examen met exact dezelfde verzameling bron-PDF's.

        Bestandsnamen zijn niet betrouwbaar als unieke sleutel: dezelfde
        documenten kunnen later onder andere namen worden aangeboden.
        Daarom vergelijken we de SHA-256-hashes als een verzameling, zodat
        ook een andere volgorde van uploaden als hetzelfde examen geldt.
        """
        requested = sorted(set(hashes))
        if not requested:
            return None
        with self.connection() as db:
            exams = db.execute("SELECT id,title FROM exams ORDER BY created_at DESC").fetchall()
            for exam in exams:
                rows = db.execute(
                    "SELECT sha256 FROM documents WHERE exam_id=?", (exam["id"],)
                ).fetchall()
                stored = sorted(row["sha256"] for row in rows)
                if stored and stored == requested:
                    return {"id": exam["id"], "title": exam["title"]}
        return None

    def delete_exam(self, exam_id: str):
        """Verwijder de databasegegevens van één examen in een transactie.

        De bijbehorende bron- en afgeleide bestanden worden door de API-laag
        verwijderd nadat deze databasebewerking is geslaagd.
        """
        with self.connection() as db:
            db.execute("DELETE FROM exams WHERE id=?", (exam_id,))


    def remove_document(self, exam_id: str, document_id: int):
        """Remove one source document from an unconfirmed import transactionally."""
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            exam = db.execute("SELECT confirmed FROM exams WHERE id=?", (exam_id,)).fetchone()
            if not exam:
                raise ValueError("Examen niet gevonden.")
            if exam["confirmed"]:
                raise ValueError("Open eerst de documentmetadata opnieuw.")
            rows = db.execute("SELECT id,relative_path,filename FROM documents WHERE exam_id=? ORDER BY id", (exam_id,)).fetchall()
            if len(rows) <= 1:
                raise ValueError("Het laatste bronbestand kan niet worden verwijderd.")
            doc = next((row for row in rows if row["id"] == document_id), None)
            if doc is None:
                raise ValueError("Document niet gevonden in deze examenwerkruimte.")
            db.execute("DELETE FROM documents WHERE exam_id=? AND id=?", (exam_id, document_id))
            # Haal de verwijderde bestandsnaam ook uit het concept-typeoverzicht.
            draft = db.execute("SELECT evidence_json FROM steps WHERE exam_id=? AND step_key='metadata_draft'", (exam_id,)).fetchone()
            if draft:
                evidence = json.loads(draft["evidence_json"])
                types = evidence.get("document_types")
                if isinstance(types, dict):
                    types.pop(doc["filename"], None)
                db.execute("UPDATE steps SET evidence_json=?,updated_at=CURRENT_TIMESTAMP WHERE exam_id=? AND step_key='metadata_draft'", (json.dumps(evidence, ensure_ascii=False), exam_id))
            return doc["relative_path"]

    def reopen_metadata(self, exam_id: str, metadata: dict[str, Any]):
        """Open metadata als concept en bewaar de goedgekeurde nulmeting.

        Afhankelijke stappen worden nog niet ongeldig verklaard. Dat gebeurt
        pas wanneer de docent de gewijzigde metadata daadwerkelijk bevestigt.
        Bij een identieke bevestiging blijft alle vervolggoedkeuring behouden.
        """
        with self.connection() as db:
            db.execute(
                "INSERT OR REPLACE INTO step_reopen_baselines(exam_id,step_key,evidence_json) "
                "VALUES (?,?,?)",
                (exam_id, "metadata", json.dumps(metadata, ensure_ascii=False)),
            )
            db.execute("UPDATE exams SET confirmed=0 WHERE id=?", (exam_id,))
            db.execute("DELETE FROM steps WHERE exam_id=? AND step_key='metadata'", (exam_id,))
            db.execute(
                "INSERT INTO steps(exam_id,step_key,status,evidence_json,updated_at) "
                "VALUES (?,?,?,?,CURRENT_TIMESTAMP) "
                "ON CONFLICT(exam_id,step_key) DO UPDATE SET status='pending', "
                "evidence_json=excluded.evidence_json, updated_at=CURRENT_TIMESTAMP",
                (exam_id, "metadata_draft", "pending", json.dumps(metadata, ensure_ascii=False)),
            )

    def reopen_step(self, exam_id: str, step_key: str, evidence: dict[str, Any]):
        """Open een stap zonder vervolggoedkeuringen voortijdig te verliezen.

        De bestaande evidence wordt zowel als bewerkbaar concept als in een
        aparte baseline opgeslagen. Bij de nieuwe afronding kan zo exact
        worden vastgesteld of de inhoud werkelijk veranderd is.
        """
        serialised = json.dumps(evidence, ensure_ascii=False)
        with self.connection() as db:
            db.execute(
                "INSERT OR REPLACE INTO step_reopen_baselines(exam_id,step_key,evidence_json) "
                "VALUES (?,?,?)",
                (exam_id, step_key, serialised),
            )
            db.execute(
                "INSERT INTO steps(exam_id,step_key,status,evidence_json,updated_at) "
                "VALUES (?,?,?,?,CURRENT_TIMESTAMP) "
                "ON CONFLICT(exam_id,step_key) DO UPDATE SET "
                "status='pending', evidence_json=excluded.evidence_json, updated_at=CURRENT_TIMESTAMP",
                (exam_id, step_key, "pending", serialised),
            )

    def get_step_reopen_baseline(self, exam_id: str, step_key: str) -> dict[str, Any] | None:
        """Lees de laatst goedgekeurde momentopname van een heropende stap."""
        with self.connection() as db:
            row = db.execute(
                "SELECT evidence_json FROM step_reopen_baselines "
                "WHERE exam_id=? AND step_key=?",
                (exam_id, step_key),
            ).fetchone()
        return json.loads(row["evidence_json"]) if row else None

    def restore_step_if_unchanged(self, exam_id: str, step_key: str) -> bool:
        """Herstel een per ongeluk heropende stap alleen bij exact gelijke evidence.

        Een oude browser kan een afgeronde stap op 'pending' hebben gezet bij
        het alleen bekijken of verlaten ervan. Als zowel de oorspronkelijke
        goedgekeurde momentopname als de huidige opgeslagen evidence aanwezig
        zijn en exact gelijk zijn, is opnieuw goedkeuren niet nodig. Iedere
        inhoudelijke afwijking blijft pending en vereist een nieuwe review.
        """
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            step = db.execute(
                "SELECT status, evidence_json FROM steps "
                "WHERE exam_id=? AND step_key=?",
                (exam_id, step_key),
            ).fetchone()
            if not step or step["status"] == "complete":
                return False
            baseline = db.execute(
                "SELECT evidence_json FROM step_reopen_baselines "
                "WHERE exam_id=? AND step_key=?",
                (exam_id, step_key),
            ).fetchone()
            if not baseline:
                return False
            if json.loads(step["evidence_json"]) != json.loads(baseline["evidence_json"]):
                return False

            db.execute(
                "UPDATE steps SET status='complete', updated_at=CURRENT_TIMESTAMP "
                "WHERE exam_id=? AND step_key=?",
                (exam_id, step_key),
            )
            db.execute(
                "DELETE FROM step_reopen_baselines WHERE exam_id=? AND step_key=?",
                (exam_id, step_key),
            )
            return True

    def get_exam(self, exam_id: str):
        with self.connection() as db:
            exam = db.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
            if not exam:
                return None
            docs = db.execute("SELECT * FROM documents WHERE exam_id=? ORDER BY id", (exam_id,)).fetchall()
            steps = db.execute("SELECT * FROM steps WHERE exam_id=?", (exam_id,)).fetchall()
        return {
            **dict(exam),
            "metadata": json.loads(exam["metadata_json"]),
            "documents": [{**dict(row), "metadata": json.loads(row["metadata_json"])} for row in docs],
            "steps": {row["step_key"]: {"status": row["status"], "evidence": json.loads(row["evidence_json"])} for row in steps},
        }

    def list_exams(self):
        """Geef bibliotheekrecords inclusief gestructureerde filtermetadata terug.

        De zichtbare titel is bij officiële examens vaak een verkorte code
        (bijvoorbeeld 'vw-1018-a-26-2') en is daarom geen betrouwbare bron
        voor niveau, jaar of tijdvak. Gebruik eerst bevestigde metadata,
        daarna een eventueel opgeslagen metadataconcept en ten slotte de
        consistente suggesties bij de bronbestanden. Zo werken filters ook
        voor oudere titels en nog niet bevestigde imports.
        """
        with self.connection() as db:
            rows = db.execute(
                """
                SELECT
                    e.id, e.title, e.metadata_json, e.confirmed, e.published,
                    e.published_at, e.created_at,
                    draft.evidence_json AS metadata_draft_json
                FROM exams AS e
                LEFT JOIN steps AS draft
                    ON draft.exam_id = e.id AND draft.step_key = 'metadata_draft'
                ORDER BY e.created_at DESC
                """
            ).fetchall()
            document_rows = db.execute(
                "SELECT exam_id, metadata_json FROM documents ORDER BY id"
            ).fetchall()

        documents_by_exam: dict[str, list[dict[str, Any]]] = {}
        for document in document_rows:
            try:
                document_metadata = json.loads(document["metadata_json"] or "{}")
            except (TypeError, ValueError):
                document_metadata = {}
            if isinstance(document_metadata, dict):
                documents_by_exam.setdefault(document["exam_id"], []).append(document_metadata)

        result = []
        filter_fields = ("subject", "level", "year", "period")
        for row in rows:
            try:
                confirmed_metadata = json.loads(row["metadata_json"] or "{}")
            except (TypeError, ValueError):
                confirmed_metadata = {}
            try:
                draft_metadata = json.loads(row["metadata_draft_json"] or "{}")
            except (TypeError, ValueError):
                draft_metadata = {}

            if not isinstance(confirmed_metadata, dict):
                confirmed_metadata = {}
            if not isinstance(draft_metadata, dict):
                draft_metadata = {}

            document_metadata = documents_by_exam.get(row["id"], [])

            def metadata_value(field: str):
                # Bevestigde keuzes zijn leidend; daarna volgen expliciete
                # conceptkeuzes. Suggesties uit meerdere PDF's worden alleen
                # gebruikt als ze onderling overeenstemmen.
                for source in (confirmed_metadata, draft_metadata):
                    value = source.get(field)
                    if value not in (None, ""):
                        return value

                suggestions = [
                    source.get(field)
                    for source in document_metadata
                    if source.get(field) not in (None, "")
                ]
                if not suggestions:
                    return None
                unique = {str(value).strip().casefold() for value in suggestions}
                return suggestions[0] if len(unique) == 1 else None

            metadata = {field: metadata_value(field) for field in filter_fields}
            item = {
                key: row[key]
                for key in ("id", "title", "confirmed", "published", "published_at", "created_at")
            }
            item.update(metadata)
            item["metadata"] = metadata
            result.append(item)

        return result

    def confirm_metadata(self, exam_id: str, metadata: dict) -> bool:
        """Bevestig metadata en geef terug of de goedgekeurde inhoud veranderde."""
        serialised = json.dumps(metadata, ensure_ascii=False)
        with self.connection() as db:
            baseline_row = db.execute(
                "SELECT evidence_json FROM step_reopen_baselines "
                "WHERE exam_id=? AND step_key='metadata'",
                (exam_id,),
            ).fetchone()
            changed = bool(
                baseline_row
                and json.loads(baseline_row["evidence_json"]) != metadata
            )
            db.execute("UPDATE exams SET metadata_json=?, confirmed=1 WHERE id=?",
                       (serialised, exam_id))
            db.execute("INSERT OR REPLACE INTO steps(exam_id,step_key,status,evidence_json,updated_at) VALUES (?,?,?,?,CURRENT_TIMESTAMP)",
                       (exam_id, "metadata", "complete", json.dumps({"confirmed": True})))
            db.execute(
                "DELETE FROM step_reopen_baselines WHERE exam_id=? AND step_key='metadata'",
                (exam_id,),
            )
            return changed

    def complete_step(self, exam_id: str, step_key: str, evidence: dict) -> bool:
        """Rond een stap af en vergelijk met de laatst goedgekeurde momentopname.

        De retourwaarde is True als de inhoud sinds het heropenen veranderde.
        De API-laag gebruikt dat signaal om uitsluitend dan afhankelijke
        goedkeuringen ongeldig te verklaren.
        """
        serialised = json.dumps(evidence, ensure_ascii=False)
        with self.connection() as db:
            baseline_row = db.execute(
                "SELECT evidence_json FROM step_reopen_baselines "
                "WHERE exam_id=? AND step_key=?",
                (exam_id, step_key),
            ).fetchone()
            changed = bool(
                baseline_row
                and json.loads(baseline_row["evidence_json"]) != evidence
            )
            db.execute(
                "INSERT OR REPLACE INTO steps(exam_id,step_key,status,evidence_json,updated_at) "
                "VALUES (?,?,?,?,CURRENT_TIMESTAMP)",
                (exam_id, step_key, "complete", serialised),
            )
            db.execute(
                "DELETE FROM step_reopen_baselines WHERE exam_id=? AND step_key=?",
                (exam_id, step_key),
            )
            return changed


    def save_step_draft(self, exam_id: str, step_key: str, evidence: dict[str, Any]):
        """Bewaar reviewgegevens en trek goedkeuring alleen bij echte wijzigingen in.

        Het openen of opnieuw opslaan van een ongewijzigde afgeronde stap mag
        de workflow niet terugzetten naar pending. Zodra de opgeslagen inhoud
        wel afwijkt, wordt de vorige goedgekeurde versie als vergelijkingsbasis
        bewaard. Bij de latere afronding kan de API daardoor nog steeds exact
        bepalen welke vervolgstappen opnieuw gecontroleerd moeten worden.
        """
        serialised = json.dumps(evidence, ensure_ascii=False)
        with self.connection() as db:
            # Serialiseer de vergelijking en de statuswijziging. Zo kan een
            # autosave die na een afrondactie arriveert geen goedkeuring wissen
            # wanneer de inhoud identiek is.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT status, evidence_json FROM steps WHERE exam_id=? AND step_key=?",
                (exam_id, step_key),
            ).fetchone()

            if row and row["status"] == "complete":
                approved_json = row["evidence_json"]
                approved = json.loads(approved_json)
                if approved == evidence:
                    return
                # Alleen de eerste goedgekeurde momentopname is de baseline.
                # Een al expliciet heropende stap kan deze baseline al hebben.
                db.execute(
                    "INSERT OR IGNORE INTO step_reopen_baselines(exam_id,step_key,evidence_json) "
                    "VALUES (?,?,?)",
                    (exam_id, step_key, approved_json),
                )

            db.execute(
                "INSERT INTO steps(exam_id,step_key,status,evidence_json,updated_at) "
                "VALUES (?,?,?,?,CURRENT_TIMESTAMP) "
                "ON CONFLICT(exam_id,step_key) DO UPDATE SET "
                "status='pending', evidence_json=excluded.evidence_json, updated_at=CURRENT_TIMESTAMP",
                (exam_id, step_key, "pending", serialised),
            )

    def save_step_draft_preserving_identical_complete(
        self,
        exam_id: str,
        step_key: str,
        evidence: dict[str, Any],
        *,
        identity_fields: tuple[str, ...],
    ) -> bool:
        """Bewaar een conceptreview zonder een identieke goedkeuring terug te draaien.

        Een browser kan vlak vóór het afronden nog een autosave starten. Die
        HTTP-aanvraag kan pas ná de expliciete afrondactie in de database
        aankomen. Een controle buiten de transactie is dan onvoldoende: de
        autosave kan eerst 'pending' lezen en daarna alsnog de status
        'complete' overschrijven.

        BEGIN IMMEDIATE vergrendelt de SQLite-schrijfrij vóórdat de bestaande
        status wordt gelezen. Daardoor geldt een vaste volgorde:
        - komt de autosave eerst, dan kan de afrondactie daarna 'complete' zetten;
        - komt de afrondactie eerst, dan ziet de autosave de complete rij en
          behoudt zij die goedkeuring wanneer de inhoudelijke velden identiek zijn.

        De methode retourneert True wanneer een concept is opgeslagen en False
        wanneer een identieke, reeds goedgekeurde versie ongewijzigd bleef.
        """
        serialised = json.dumps(evidence, ensure_ascii=False)
        with self.connection() as db:
            # Neem vóór de SELECT de schrijflock; anders kunnen twee requests
            # allebei een oude status lezen en elkaar alsnog overschrijven.
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT status, evidence_json FROM steps WHERE exam_id=? AND step_key=?",
                (exam_id, step_key),
            ).fetchone()

            if row and row["status"] == "complete":
                approved_json = row["evidence_json"]
                approved = json.loads(approved_json)
                if all(approved.get(field) == evidence.get(field) for field in identity_fields):
                    return False
                # Ook voor reviewroutes met een expliciete identiteitssubset
                # bewaren we de vorige goedgekeurde momentopname. Zo kan een
                # gewijzigde herbeoordeling vervolgstappen correct invalidëren.
                db.execute(
                    "INSERT OR IGNORE INTO step_reopen_baselines(exam_id,step_key,evidence_json) "
                    "VALUES (?,?,?)",
                    (exam_id, step_key, approved_json),
                )

            db.execute(
                "INSERT INTO steps(exam_id,step_key,status,evidence_json,updated_at) "
                "VALUES (?,?,?,?,CURRENT_TIMESTAMP) "
                "ON CONFLICT(exam_id,step_key) DO UPDATE SET "
                "status='pending', evidence_json=excluded.evidence_json, updated_at=CURRENT_TIMESTAMP",
                (exam_id, step_key, "pending", serialised),
            )
            return True


    def record_fragment_feedback(self, exam_id: str, stage: str, source_hash: str,
                                 automatic: dict[str, Any], accepted: dict[str, Any],
                                 summary: dict[str, Any]):
        """Append a reviewed example; never update or erase earlier feedback."""
        with self.connection() as db:
            db.execute(
                "INSERT INTO fragment_learning_feedback(exam_id,stage,source_hash,automatic_json,accepted_json,correction_summary_json) VALUES (?,?,?,?,?,?)",
                (exam_id, stage, source_hash, json.dumps(automatic, ensure_ascii=False),
                 json.dumps(accepted, ensure_ascii=False), json.dumps(summary, ensure_ascii=False)),
            )

    def list_fragment_feedback(self, stage: str | None = None):
        """Lees gecontroleerde leervoorbeelden voor profielberekening.

        De feedbacktabel is append-only. Daardoor blijven eerdere correcties
        beschikbaar en kan een later algoritme de ontwikkeling reproduceren.
        """
        query = "SELECT id,exam_id,stage,source_hash,created_at,automatic_json,accepted_json,correction_summary_json FROM fragment_learning_feedback"
        parameters: tuple[Any, ...] = ()
        if stage:
            query += " WHERE stage=?"
            parameters = (stage,)
        query += " ORDER BY id"
        with self.connection() as db:
            rows = db.execute(query, parameters).fetchall()
        return [{
            # De lokale rij-ID en tijdstempel bepalen welke momentopname het
            # laatst is opgeslagen. De export gebruikt alleen een oplopend
            # revisienummer en de tijdstempel; het SQLite-ID blijft lokaal.
            "feedback_id": row["id"],
            "created_at": row["created_at"],
            "exam_id": row["exam_id"],
            "stage": row["stage"],
            "source_hash": row["source_hash"],
            "automatic": json.loads(row["automatic_json"]),
            "accepted": json.loads(row["accepted_json"]),
            "summary": json.loads(row["correction_summary_json"]),
        } for row in rows]

    def record_detection_examples(self, exam_id: str, stage: str, source_hash: str,
                                  examples: list[dict[str, Any]]):
        """Bewaar gelabelde detectievoorbeelden in de bestaande feedbacktabel."""
        if not examples:
            return
        self.record_fragment_feedback(
            exam_id, stage, source_hash,
            {"candidate_count": len(examples)},
            {"examples": examples},
            {"labelled_examples": len(examples), "reviewed_by_user": True},
        )

    def fragment_feedback_count(self, stage: str | None = None):
        """Return aggregate count of validated feedback examples."""
        with self.connection() as db:
            row = db.execute("SELECT COUNT(*) AS n FROM fragment_learning_feedback" + (" WHERE stage=?" if stage else ""), (stage,) if stage else ()).fetchone()
        return int(row["n"])

    def publish_exam(self, exam_id: str):
        """Maak een onveranderbare publicatieversie en markeer deze actueel.

        Elke publicatie krijgt een oplopend versienummer en een volledige
        momentopname van metadata, bronbestanden (hashes) en workflowbewijs.
        De vorige publicatie wordt nooit overschreven. Dit vormt later ook
        een betrouwbare set referentievoorbeelden voor het leermechanisme.
        """
        with self.connection() as db:
            exam = db.execute("SELECT * FROM exams WHERE id=?", (exam_id,)).fetchone()
            if not exam:
                raise ValueError("Examen niet gevonden.")
            documents = [dict(row) for row in db.execute(
                "SELECT * FROM documents WHERE exam_id=? ORDER BY id", (exam_id,)
            ).fetchall()]
            steps = [dict(row) for row in db.execute(
                "SELECT * FROM steps WHERE exam_id=? ORDER BY step_key", (exam_id,)
            ).fetchall()]
            versions = db.execute(
                "SELECT COALESCE(MAX(version),0) AS latest FROM publication_versions WHERE exam_id=?",
                (exam_id,)
            ).fetchone()
            version = int(versions["latest"]) + 1
            snapshot = {
                "exam": dict(exam),
                "documents": documents,
                "steps": [{**step, "evidence": json.loads(step["evidence_json"])}
                          for step in steps],
                "version": version,
            }
            db.execute(
                "INSERT INTO publication_versions(exam_id,version,published_at,snapshot_json) "
                "VALUES (?,?,CURRENT_TIMESTAMP,?)",
                (exam_id, version, json.dumps(snapshot, ensure_ascii=False)),
            )
            db.execute("UPDATE exams SET published=1, published_at=CURRENT_TIMESTAMP WHERE id=?", (exam_id,))
            db.execute(
                "INSERT OR REPLACE INTO steps(exam_id,step_key,status,evidence_json,updated_at) "
                "VALUES (?,?,?,?,CURRENT_TIMESTAMP)",
                (exam_id, "publicatie", "complete", json.dumps({"published": True, "version": version})),
            )

    def publication_versions(self, exam_id: str):
        """Geef de metadata van eerdere publicaties terug, zonder de snapshots te wijzigen."""
        with self.connection() as db:
            rows = db.execute(
                "SELECT version,published_at,snapshot_json FROM publication_versions "
                "WHERE exam_id=? ORDER BY version DESC", (exam_id,)
            ).fetchall()
        return [{"version": row["version"], "published_at": row["published_at"],
                 "snapshot": json.loads(row["snapshot_json"])} for row in rows]

    def invalidate_steps(self, exam_id: str, keys: list[str]):
        """Markeer afhankelijke stappen als opnieuw te controleren, maar bewaar hun werk.

        Een wijziging in een eerdere workflowstap maakt latere goedkeuringen
        ongeldig, maar maakt de opgeslagen correcties en selecties niet
        waardeloos. Bewaar daarom evidence_json als concept en wijzig alleen
        de status. De volgende stap kan de bestaande invoer opnieuw tonen,
        zodat de gebruiker alleen hoeft aan te passen wat werkelijk veranderd is.

        Publicatiestatus wordt teruggezet wanneer de publicatiestap zelf in de
        invalidatieset zit. Een eerder gepubliceerde versie mag na een wijziging
        nooit als actueel gepubliceerd blijven gelden.
        """
        unique_keys = list(dict.fromkeys(keys))
        if not unique_keys:
            return
        with self.connection() as db:
            db.executemany(
                "UPDATE steps SET status='pending', updated_at=CURRENT_TIMESTAMP "
                "WHERE exam_id=? AND step_key=?",
                [(exam_id, key) for key in unique_keys],
            )
            if "publicatie" in unique_keys:
                db.execute(
                    "UPDATE exams SET published=0, published_at=NULL WHERE id=?",
                    (exam_id,),
                )
