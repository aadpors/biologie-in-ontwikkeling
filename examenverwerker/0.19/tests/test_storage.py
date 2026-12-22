"""Opslagmigraties en publicatiestatus."""
import sqlite3
import json
import tempfile
import unittest
from pathlib import Path

from examenverwerker.storage import Store, resolve_shared_data_root


class StorageTests(unittest.TestCase):
    def test_backup_to_uses_a_consistent_sqlite_snapshot(self):
        """De backup-API bewaart ook recent bevestigde wijzigingen integraal."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            store = Store(root)
            store.create_exam("backup-exam", "Biologie havo 2026", [])
            store.complete_step("backup-exam", "opgaven_starts", {
                "accepted_questions": [1, 2, 3],
            })
            snapshot = root / "staging" / "snapshot.sqlite3"

            store.backup_to(snapshot)

            connection = sqlite3.connect(snapshot)
            try:
                self.assertEqual(
                    connection.execute("PRAGMA integrity_check").fetchone()[0],
                    "ok",
                )
                self.assertEqual(
                    connection.execute(
                        "SELECT title FROM exams WHERE id=?",
                        ("backup-exam",),
                    ).fetchone()[0],
                    "Biologie havo 2026",
                )
                evidence = connection.execute(
                    "SELECT evidence_json FROM steps "
                    "WHERE exam_id=? AND step_key=?",
                    ("backup-exam", "opgaven_starts"),
                ).fetchone()[0]
                self.assertIn('"accepted_questions": [1, 2, 3]', evidence)
            finally:
                connection.close()

            # Het maken van een back-up wijzigt of sluit de actieve Store niet.
            self.assertEqual(store.get_exam("backup-exam")["title"], "Biologie havo 2026")

    def test_library_list_exposes_confirmed_and_import_metadata_for_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            suggested_document = {
                "filename": "vw-1018-a-26-2-o.pdf",
                "relative_path": "exams/confirmed/sources/vw-1018-a-26-2-o.pdf",
                "sha256": "a" * 64,
                "metadata": {
                    "subject": "biologie",
                    "level": "vwo",
                    "year": 2026,
                    "period": 2,
                    "document_type": "opgaven",
                },
                "page_count": 12,
            }
            store.create_exam("confirmed", "vw-1018-a-26-2", [suggested_document])
            store.confirm_metadata("confirmed", {
                "subject": "biologie",
                "level": "vwo",
                "year": 2026,
                "period": 2,
                "document_types": {"vw-1018-a-26-2-o.pdf": "opgaven"},
            })

            draft_document = {
                **suggested_document,
                "filename": "ha-1025-a-25-1-o.pdf",
                "relative_path": "exams/draft/sources/ha-1025-a-25-1-o.pdf",
                "sha256": "b" * 64,
                "metadata": {
                    "subject": "biologie",
                    "level": "havo",
                    "year": 2025,
                    "period": 1,
                    "document_type": "opgaven",
                },
            }
            store.create_exam("draft", "ha-1025-a-25-1", [draft_document])
            store.save_step_draft("draft", "metadata_draft", {
                "subject": "biologie",
                "level": "havo",
                "year": 2025,
                "period": 1,
            })

            listed = {item["id"]: item for item in store.list_exams()}
            self.assertEqual(
                (listed["confirmed"]["level"], listed["confirmed"]["year"], listed["confirmed"]["period"]),
                ("vwo", 2026, 2),
            )
            self.assertEqual(
                (listed["draft"]["level"], listed["draft"]["year"], listed["draft"]["period"]),
                ("havo", 2025, 1),
            )
            self.assertEqual(listed["confirmed"]["metadata"]["subject"], "biologie")
            self.assertEqual(listed["draft"]["metadata"]["level"], "havo")

    def test_existing_database_gets_publication_columns_without_data_loss(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            connection = sqlite3.connect(root / "examenverwerker.sqlite3")
            connection.execute("CREATE TABLE exams (id TEXT PRIMARY KEY, title TEXT NOT NULL, metadata_json TEXT NOT NULL DEFAULT '{}', confirmed INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
            connection.execute("INSERT INTO exams (id,title) VALUES ('abc123','Oud examen')")
            connection.commit()
            connection.close()
            store = Store(root)
            exam = store.get_exam("abc123")
            self.assertEqual(exam["title"], "Oud examen")
            self.assertEqual(exam["published"], 0)
            connection = store.connect()
            try:
                columns = {row[1] for row in connection.execute("PRAGMA table_info(exams)")}
            finally:
                connection.close()
            self.assertIn("published_at", columns)

    def test_new_version_migrates_existing_013_data_once(self):
        """Een nieuwe versie neemt de bestaande examens en bronnen mee."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "examenverwerker"
            legacy = base / "0.13" / "data"
            current_version = base / "0.14"
            legacy.mkdir(parents=True)
            (legacy / "examenverwerker.sqlite3").write_bytes(b"sqlite-database")
            (legacy / "exams").mkdir()
            (legacy / "exams" / "source.pdf").write_bytes(b"original-pdf")

            shared = resolve_shared_data_root(current_version)

            self.assertEqual(shared, base / "data")
            self.assertEqual((shared / "examenverwerker.sqlite3").read_bytes(), b"sqlite-database")
            self.assertEqual((shared / "exams" / "source.pdf").read_bytes(), b"original-pdf")
            # De oude versie blijft intact als terugvalkopie.
            self.assertTrue((legacy / "examenverwerker.sqlite3").is_file())

    def test_existing_shared_data_is_never_overwritten_by_legacy_copy(self):
        """Latere starts mogen nieuwere gedeelde data niet terugzetten."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "examenverwerker"
            legacy = base / "0.13" / "data"
            shared = base / "data"
            legacy.mkdir(parents=True)
            shared.mkdir(parents=True)
            (legacy / "marker.txt").write_text("oud", encoding="utf-8")
            (shared / "marker.txt").write_text("nieuw", encoding="utf-8")

            resolved = resolve_shared_data_root(base / "0.14")

            self.assertEqual((resolved / "marker.txt").read_text(encoding="utf-8"), "nieuw")

    def test_publish_exam_persists_status_and_timestamp(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            store.publish_exam("012345abcdef")
            exam = store.get_exam("012345abcdef")
            self.assertEqual(exam["published"], 1)
            self.assertIsNotNone(exam["published_at"])
            self.assertEqual(exam["steps"]["publicatie"]["status"], "complete")

    def test_reopened_step_invalidates_dependents_only_after_a_real_change(self):
        """Ongewijzigd opnieuw afronden behoudt downstream-goedkeuringen."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            approved = {"candidates":[{"question_number":1,"accepted":True}]}
            downstream = {"selections":[{"question_number":1,"top":100,"bottom":300}]}
            store.complete_step("012345abcdef", "opgaven_starts", approved)
            store.complete_step("012345abcdef", "opgaven_fragments", downstream)

            store.reopen_step("012345abcdef", "opgaven_starts", approved)
            exam = store.get_exam("012345abcdef")
            self.assertEqual(exam["steps"]["opgaven_starts"]["status"], "pending")
            self.assertEqual(exam["steps"]["opgaven_fragments"]["status"], "complete")

            # Een identieke herbevestiging laat de downstream-status ongemoeid.
            changed = store.complete_step("012345abcdef", "opgaven_starts", approved)
            self.assertFalse(changed)
            self.assertEqual(
                store.get_exam("012345abcdef")["steps"]["opgaven_fragments"]["status"],
                "complete",
            )

            # Een inhoudelijke wijziging levert een expliciet signaal voor de API.
            store.reopen_step("012345abcdef", "opgaven_starts", approved)
            revised = {"candidates":[{"question_number":1,"accepted":True},
                                     {"question_number":2,"accepted":True}]}
            changed = store.complete_step("012345abcdef", "opgaven_starts", revised)
            self.assertTrue(changed)
            store.invalidate_steps("012345abcdef", ["opgaven_fragments"])
            exam = store.get_exam("012345abcdef")
            self.assertEqual(exam["steps"]["opgaven_fragments"]["status"], "pending")
            self.assertEqual(exam["steps"]["opgaven_fragments"]["evidence"], downstream)

    def test_unchanged_review_draft_preserves_completed_status(self):
        """Een ongewijzigde autosave tijdens het terugkijken laat de stap afgerond."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            approved = {"questions":[{"question_number":1,"question_type":"open","reviewed":True}]}
            store.complete_step("012345abcdef", "opgaven_analyse", approved)

            store.save_step_draft("012345abcdef", "opgaven_analyse", approved)

            exam = store.get_exam("012345abcdef")
            self.assertEqual(exam["steps"]["opgaven_analyse"]["status"], "complete")
            self.assertEqual(exam["steps"]["opgaven_analyse"]["evidence"], approved)
            with store.connection() as db:
                baseline = db.execute(
                    "SELECT evidence_json FROM step_reopen_baselines "
                    "WHERE exam_id=? AND step_key=?",
                    ("012345abcdef", "opgaven_analyse"),
                ).fetchone()
            self.assertIsNone(baseline)

    def test_changed_review_draft_preserves_approved_baseline_for_downstream_validation(self):
        """Een echte edit wordt pending; na afronding kunnen afhankelijke stappen opnieuw worden gecontroleerd."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            approved = {"candidates":[{"question_number":1,"accepted":True}]}
            downstream = {"selections":[{"question_number":1,"top":100,"bottom":300}]}
            store.complete_step("012345abcdef", "opgaven_starts", approved)
            store.complete_step("012345abcdef", "opgaven_fragments", downstream)
            revised = {"candidates":[
                {"question_number":1,"accepted":True},
                {"question_number":2,"accepted":True},
            ]}

            store.save_step_draft("012345abcdef", "opgaven_starts", revised)

            exam = store.get_exam("012345abcdef")
            self.assertEqual(exam["steps"]["opgaven_starts"]["status"], "pending")
            self.assertEqual(exam["steps"]["opgaven_starts"]["evidence"], revised)
            self.assertEqual(exam["steps"]["opgaven_fragments"]["status"], "complete")
            with store.connection() as db:
                baseline = db.execute(
                    "SELECT evidence_json FROM step_reopen_baselines "
                    "WHERE exam_id=? AND step_key=?",
                    ("012345abcdef", "opgaven_starts"),
                ).fetchone()
            self.assertIsNotNone(baseline)
            self.assertEqual(json.loads(baseline["evidence_json"]), approved)

            changed = store.complete_step("012345abcdef", "opgaven_starts", revised)
            self.assertTrue(changed)
            store.invalidate_steps("012345abcdef", ["opgaven_fragments"])
            exam = store.get_exam("012345abcdef")
            self.assertEqual(exam["steps"]["opgaven_fragments"]["status"], "pending")
            self.assertEqual(exam["steps"]["opgaven_fragments"]["evidence"], downstream)

    def test_changed_identity_review_draft_captures_approved_baseline(self):
        """Ook de opslagroute met identiteitssubset bewaart de eerste goedkeuring."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            approved = {"questions":[{"question_number":1,"answer_text":"oud","reviewed":True}]}
            revised = {"questions":[{"question_number":1,"answer_text":"nieuw","reviewed":True}]}
            store.complete_step("012345abcdef", "antwoorden", approved)

            changed = store.save_step_draft_preserving_identical_complete(
                "012345abcdef", "antwoorden", revised, identity_fields=("questions",)
            )

            self.assertTrue(changed)
            exam = store.get_exam("012345abcdef")
            self.assertEqual(exam["steps"]["antwoorden"]["status"], "pending")
            with store.connection() as db:
                baseline = db.execute(
                    "SELECT evidence_json FROM step_reopen_baselines "
                    "WHERE exam_id=? AND step_key=?",
                    ("012345abcdef", "antwoorden"),
                ).fetchone()
            self.assertIsNotNone(baseline)
            self.assertEqual(json.loads(baseline["evidence_json"]), approved)

    def test_recover_reopened_step_when_evidence_is_identical_to_approval(self):
        """Een ongewijzigde heropende vraagstartstap wordt veilig hersteld."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            approved = {
                "candidates": [
                    {"id":"p1-q1", "question_number":1, "accepted":True},
                    {"id":"p2-q2", "question_number":2, "accepted":True},
                ],
                "document_sha256":"a" * 64,
            }
            downstream = {"stitched_selections":[{"question_number":1,"top":100,"bottom":300}]}
            store.complete_step("012345abcdef", "cv_starts", approved)
            store.complete_step("012345abcdef", "cv_fragments", downstream)

            store.reopen_step("012345abcdef", "cv_starts", approved)

            self.assertTrue(store.restore_step_if_unchanged("012345abcdef", "cv_starts"))
            exam = store.get_exam("012345abcdef")
            self.assertEqual(exam["steps"]["cv_starts"]["status"], "complete")
            self.assertEqual(exam["steps"]["cv_starts"]["evidence"], approved)
            self.assertEqual(exam["steps"]["cv_fragments"]["status"], "complete")
            self.assertIsNone(store.get_step_reopen_baseline("012345abcdef", "cv_starts"))
            self.assertFalse(store.restore_step_if_unchanged("012345abcdef", "cv_starts"))

    def test_do_not_recover_reopened_step_when_question_starts_changed(self):
        """Een gewijzigde kandidaat houdt de stap open voor nieuwe goedkeuring."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            approved = {
                "candidates":[{"id":"p1-q1","question_number":1,"accepted":True}],
                "document_sha256":"b" * 64,
            }
            changed = {
                "candidates":[{"id":"p1-q1","question_number":2,"accepted":True}],
                "document_sha256":"b" * 64,
            }
            store.complete_step("012345abcdef", "cv_starts", approved)
            store.reopen_step("012345abcdef", "cv_starts", approved)
            store.save_step_draft("012345abcdef", "cv_starts", changed)

            self.assertFalse(store.restore_step_if_unchanged("012345abcdef", "cv_starts"))
            exam = store.get_exam("012345abcdef")
            self.assertEqual(exam["steps"]["cv_starts"]["status"], "pending")
            self.assertEqual(exam["steps"]["cv_starts"]["evidence"], changed)
            self.assertEqual(
                store.get_step_reopen_baseline("012345abcdef", "cv_starts"),
                approved,
            )

    def test_do_not_recover_pending_step_without_approved_baseline(self):
        """Een concept zonder bekende goedgekeurde nulmeting blijft pending."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            draft = {"candidates":[{"id":"p1-q1","question_number":1,"accepted":True}]}
            store.save_step_draft("012345abcdef", "cv_starts", draft)

            self.assertFalse(store.restore_step_if_unchanged("012345abcdef", "cv_starts"))
            self.assertEqual(
                store.get_exam("012345abcdef")["steps"]["cv_starts"]["status"],
                "pending",
            )

    def test_reopened_metadata_compares_against_approved_values(self):
        """Metadata wordt alleen als gewijzigd gezien als de bevestigde waarden afwijken."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            original = {
                "subject":"biologie", "level":"vwo", "year":2026, "period":2,
                "document_types":{"exam.pdf":"correctievoorschrift"},
            }
            store.confirm_metadata("012345abcdef", original)
            store.reopen_metadata("012345abcdef", original)
            self.assertFalse(store.confirm_metadata("012345abcdef", original))

            store.reopen_metadata("012345abcdef", original)
            revised = {**original, "period":1}
            self.assertTrue(store.confirm_metadata("012345abcdef", revised))

    def test_invalidation_preserves_review_evidence_and_clears_publication(self):
        """Ongeldig bewijs blijft als concept beschikbaar voor gerichte hercontrole."""
        with tempfile.TemporaryDirectory() as tmp:
            store = Store(Path(tmp))
            store.create_exam("012345abcdef", "Biologie vwo 2026 tv2", [])
            evidence = {"selections":[{"question_number":28,"top":100,"bottom":300}]}
            store.complete_step("012345abcdef", "cv_fragments", evidence)
            store.publish_exam("012345abcdef")

            store.invalidate_steps("012345abcdef", ["cv_fragments", "antwoorden", "publicatie"])
            exam = store.get_exam("012345abcdef")

            self.assertEqual(exam["steps"]["cv_fragments"]["status"], "pending")
            self.assertEqual(exam["steps"]["cv_fragments"]["evidence"], evidence)
            self.assertEqual(exam["steps"]["publicatie"]["status"], "pending")
            self.assertEqual(exam["published"], 0)
            self.assertIsNone(exam["published_at"])
