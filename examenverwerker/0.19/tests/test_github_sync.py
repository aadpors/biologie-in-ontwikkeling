"""Regressietests voor de automatische GitHub-synchronisatie.

Deze tests gebruiken uitsluitend tijdelijke bestanden en een tijdelijke SQLite-
database. Er wordt nooit een echte GitHub-verbinding gemaakt en er is geen token
nodig om de bestandsinventaris of bronvermelding te controleren.
"""
from __future__ import annotations

import base64
import gzip
import hashlib
from io import BytesIO
import json
import sqlite3
import tempfile
import urllib.error
import unittest
from pathlib import Path
from unittest.mock import patch

import fitz
from PIL import Image

from examenverwerker.github_sync import (
    DEFAULT_BRANCH,
    DEFAULT_REPOSITORY,
    MAX_BLOB,
    MAX_CHUNK_BYTES,
    MAX_PARALLEL_BLOBS,
    _branch_head,
    _commit_batch,
    _make_batches,
    _repo_name,
    _request,
    _snapshot,
    _portable_sqlite_snapshot,
    _source_markdown,
    _check_local_files_against_baseline,
    _database_exam_keys,
    SYNC_DATA_DIR,
    _background,
    _download_manifest_file,
    _download_blob,
    _is_transient_github_error,
    _write,
    restore_remote_data,
    get_status,
    STATE,
    synchronise,
    GitHubSyncError,
)
from examenverwerker.storage import Store


class AtomicFileWriteTests(unittest.TestCase):
    def test_write_retries_windows_permission_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / ".github-sync-status.json"
            real_replace = __import__("os").replace
            attempts = {"count": 0}

            def replace_with_temporary_lock(source, destination):
                attempts["count"] += 1
                if attempts["count"] < 3:
                    raise PermissionError(5, "Access is denied")
                return real_replace(source, destination)

            with patch("examenverwerker.github_sync.os.replace", side_effect=replace_with_temporary_lock):
                _write(target, {"progress": 42})

            self.assertEqual(json.loads(target.read_text(encoding="utf-8")), {"progress": 42})
            self.assertEqual(attempts["count"], 3)
            self.assertEqual(list(Path(temporary).glob("*.tmp")), [])

    def test_concurrent_writes_use_unique_temporary_files(self):
        import concurrent.futures

        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / ".github-sync-status.json"
            values = [{"writer": index, "payload": "x" * 1000} for index in range(24)]
            with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                list(pool.map(lambda value: _write(target, value), values))

            saved = json.loads(target.read_text(encoding="utf-8"))
            self.assertIn(saved, values)
            self.assertEqual(list(Path(temporary).glob("*.tmp")), [])


class GeneratedContextImageBaselineTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.store = Store(self.root)
        self.exam_id = "local-context-test"
        self.store.create_exam(self.exam_id, "Testexamen", [{
            "filename": "opgaven.pdf",
            "relative_path": f"exams/{self.exam_id}/sources/opgaven.pdf",
            "sha256": "source-hash",
            "metadata": {"document_type": "opgaven"},
            "page_count": 1,
        }])
        (self.root / "exams" / self.exam_id / "derived" / "contexts").mkdir(parents=True)

    def tearDown(self):
        self.temporary.cleanup()

    def test_unpublished_selected_context_crop_is_not_a_source_conflict(self):
        relative = "derived/contexts/selected-context-01.png"
        image = self.root / "exams" / self.exam_id / relative
        image.write_bytes(b"generated-context-crop")

        conflicts = _check_local_files_against_baseline(
            self.root, self.store.db_path, {}
        )

        self.assertEqual(conflicts, [])

    def test_unpublished_non_context_png_remains_a_conflict(self):
        relative = "derived/opgaven_fragments/selected-question-01.png"
        image = self.root / "exams" / self.exam_id / relative
        image.parent.mkdir(parents=True)
        image.write_bytes(b"question-fragment")

        conflicts = _check_local_files_against_baseline(
            self.root, self.store.db_path, {}
        )

        self.assertEqual(conflicts, [relative])

    def test_selected_context_crop_with_remote_baseline_is_still_hash_checked(self):
        relative = "derived/contexts/selected-context-01.png"
        image = self.root / "exams" / self.exam_id / relative
        image.write_bytes(b"locally-changed-context")
        mapping, _documents = _database_exam_keys(self.store.db_path)
        exam_key = next(iter(mapping))
        remote_path = f"{SYNC_DATA_DIR}/exams/{exam_key}/{relative}"

        conflicts = _check_local_files_against_baseline(
            self.root, self.store.db_path, {remote_path: "f" * 64}
        )

        self.assertEqual(conflicts, [relative])


class GitHubSyncSnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.store = Store(self.root)

    def tearDown(self):
        self.temporary.cleanup()

    def _create_exam(self, exam_id: str, confirmed: bool = True):
        """Maak een klein synthetisch examen met herkenbare bronvermelding."""
        source_dir = self.root / "exams" / exam_id / "sources"
        source_dir.mkdir(parents=True)
        pdf_path = source_dir / "bio-vwo-2026-1-o.pdf"
        document = fitz.open()
        page = document.new_page()
        page.insert_text((50, 60), "College voor Toetsen en Examens")
        document.set_metadata({
            "author": "College voor Toetsen en Examens",
            "title": "Centraal examen biologie vwo",
            "creator": "Testgenerator",
        })
        document.save(pdf_path)
        document.close()

        relative_path = pdf_path.relative_to(self.root).as_posix()
        self.store.create_exam(exam_id, "Biologie vwo 2026 tijdvak 1", [{
            "filename": pdf_path.name,
            "relative_path": relative_path,
            "sha256": Store.sha256(pdf_path),
            "metadata": {"document_type": "opgaven"},
            "page_count": 1,
        }])
        if confirmed:
            self.store.confirm_metadata(exam_id, {
                "subject": "biologie", "level": "vwo",
                "year": 2026, "period": 1,
                "document_types": {pdf_path.name: "opgaven"},
            })

        # Een klein stitched voorbeeld bewijst dat afgeleide afbeeldingen
        # uit dezelfde examenmap in de synchronisatie terechtkomen.
        stitched_dir = self.root / "exams" / exam_id / "derived" / "opgaven_stitched"
        stitched_dir.mkdir(parents=True)
        Image.new("RGB", (32, 48), "white").save(stitched_dir / "exam-long.png")

        # JSON-caches worden bij synchronisatie ontdaan van lokale paden en
        # tijdelijke browser-URL's. Losse tekstbestanden worden niet gedeeld.
        cache_dir = self.root / "exams" / exam_id / "derived" / "diagnostics"
        cache_dir.mkdir(parents=True)
        (cache_dir / "cache.json").write_text(json.dumps({
            "kept": "reproduceerbare detectorinformatie",
            "absolute_path": str(self.root / "private" / "local.db"),
            "nested": {"image_url": "file:///C:/Users/Example/temp.png"},
        }), encoding="utf-8")
        (cache_dir / "local-notes.txt").write_text(
            str(self.root / "private" / "local-notes.txt"), encoding="utf-8"
        )
        return pdf_path

    def test_confirmed_exam_uploads_source_stitched_image_and_attribution(self):
        self._create_exam("local-exam-123", confirmed=True)

        files, warnings = _snapshot(self.root, self.store)

        self.assertFalse(warnings)
        remote_paths = list(files)
        sync_root = "examenverwerker/0.19/synced-data/"
        self.assertIn(sync_root + "bronnenregister.json", remote_paths)
        self.assertIn(sync_root + "BRONVERMELDINGEN.md", remote_paths)
        self.assertIn(sync_root + "learning/examenverwerker-leerdataset.json", remote_paths)
        self.assertIn(sync_root + "learning/diagnostics.json", remote_paths)
        self.assertIn(sync_root + "README.md", remote_paths)
        # Synchronisatiebestanden mogen de website-root of haar README niet raken.
        self.assertNotIn("README.md", remote_paths)
        self.assertNotIn("sync-manifest.json", remote_paths)
        diagnostics = json.loads(files[sync_root + "learning/diagnostics.json"].decode("utf-8"))
        self.assertFalse(diagnostics["policy"]["contains_question_or_answer_text"])
        self.assertTrue(diagnostics["policy"]["teacher_review_required"])
        self.assertTrue(any(path.endswith("/sources/bio-vwo-2026-1-o.pdf") for path in remote_paths))
        self.assertTrue(any(path.endswith("/derived/opgaven_stitched/exam-long.png") for path in remote_paths))
        database_path = sync_root + "database-snapshot.sqlite3.gz"
        self.assertIn(database_path, remote_paths)
        # De actieve database is niet rechtstreeks gekopieerd. De gecomprimeerde
        # back-up moet wel als een integere SQLite-database te openen zijn.
        with tempfile.TemporaryDirectory() as temporary:
            restored_db = Path(temporary) / "restored.sqlite3"
            restored_db.write_bytes(gzip.decompress(files[database_path]))
            connection = sqlite3.connect(restored_db)
            connection.row_factory = sqlite3.Row
            try:
                self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                restored_exam = connection.execute(
                    "SELECT id, title FROM exams"
                ).fetchone()
                self.assertEqual(restored_exam["title"], "Biologie vwo 2026 tijdvak 1")
                # De remote back-up bevat geen lokaal gegenereerd examen-ID.
                self.assertRegex(restored_exam["id"], r"^[a-f0-9]{20}$")
                restored_document = connection.execute(
                    "SELECT relative_path FROM documents"
                ).fetchone()
                self.assertTrue(
                    restored_document["relative_path"].startswith(
                        "exams/" + restored_exam["id"] + "/sources/"
                    )
                )
            finally:
                connection.close()
        manifest = json.loads(files[sync_root + "sync-manifest.json"].decode("utf-8"))
        self.assertEqual(manifest["database_snapshot"]["path"], database_path)
        self.assertEqual(manifest["database_snapshot"]["compressed_sha256"], hashlib.sha256(files[database_path]).hexdigest())
        self.assertFalse(any(path.endswith(".txt") for path in remote_paths))
        cache_path = next(path for path in remote_paths if path.endswith("/diagnostics/cache.json"))
        cache = json.loads(files[cache_path].decode("utf-8"))
        self.assertEqual(cache["kept"], "reproduceerbare detectorinformatie")
        self.assertNotIn("absolute_path", cache)
        self.assertNotIn("image_url", cache["nested"])

        register = json.loads(files[sync_root + "bronnenregister.json"].decode("utf-8"))
        source = register["exams"][0]["sources"][0]
        self.assertEqual(source["author"], "College voor Toetsen en Examens")
        self.assertEqual(source["author_source"], "PDF-metadata (author)")
        self.assertEqual(source["attribution_status"], "auteur_vermeld")

    def test_unconfirmed_import_is_not_uploaded(self):
        self._create_exam("not-yet-confirmed", confirmed=False)

        files, _warnings = _snapshot(self.root, self.store)

        sync_root = "examenverwerker/0.19/synced-data/"
        # Ook een onafgeronde import moet op een tweede computer hervatbaar
        # zijn. De openbare leerexport blijft wel beperkt tot bevestigde examens.
        self.assertTrue(any(path.endswith("/sources/bio-vwo-2026-1-o.pdf") for path in files))
        self.assertIn(sync_root + "database-snapshot.sqlite3.gz", files)
        portable_database = gzip.decompress(files[sync_root + "database-snapshot.sqlite3.gz"])
        with tempfile.NamedTemporaryFile(suffix=".sqlite3") as database_file:
            database_file.write(portable_database)
            database_file.flush()
            with sqlite3.connect(database_file.name) as connection:
                imported = connection.execute(
                    "SELECT confirmed FROM exams"
                ).fetchone()
        self.assertEqual(imported[0], 0)
        dataset = json.loads(files[sync_root + "learning/examenverwerker-leerdataset.json"].decode("utf-8"))
        self.assertEqual(dataset["exam_count"], 0)

    def test_large_learning_dataset_is_chunked_losslessly(self):
        """De grote leerdataset gebruikt dezelfde verliesvrije chunkroute als PDF's."""
        payload = {
            "schema_version": "1.0",
            "exam_count": 1,
            "exams": [],
            "synthetic_test_payload": "x" * 250_000,
        }
        expected = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        dataset_path = (
            "examenverwerker/0.19/synced-data/learning/"
            "examenverwerker-leerdataset.json"
        )

        with (
            patch("examenverwerker.github_sync.build_exam_learning_dataset", return_value=payload),
            patch("examenverwerker.github_sync.MAX_BLOB", 100_000),
        ):
            files, warnings = _snapshot(self.root, self.store)

        self.assertFalse(warnings)
        self.assertNotIn(dataset_path, files)
        manifest = json.loads(
            files["examenverwerker/0.19/synced-data/sync-manifest.json"].decode("utf-8")
        )
        entry = next(item for item in manifest["chunked_files"] if item["path"] == dataset_path)
        chunks = [files[item["path"]] for item in entry["chunks"]]

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 100_000 for chunk in chunks))
        self.assertEqual(b"".join(chunks), expected)
        self.assertEqual(entry["size_bytes"], len(expected))
        self.assertEqual(entry["sha256"], hashlib.sha256(expected).hexdigest())

    def test_large_stitched_png_is_chunked_losslessly(self):
        """Grote afbeeldingen worden in delen geüpload en byte-identiek hersteld."""
        self._create_exam("converted-image-exam", confirmed=True)
        stitched_path = (
            self.root / "exams" / "converted-image-exam" / "derived"
            / "opgaven_stitched" / "exam-long.png"
        )

        # Ruis voorkomt dat PNG-compressie het bestand zo klein maakt dat de
        # test de chunkroute niet raakt. Het beeld is uitsluitend testdata.
        Image.effect_noise((256, 256), 100).convert("RGB").save(
            stitched_path, format="PNG"
        )
        original = stitched_path.read_bytes()
        original_hash = Store.sha256(stitched_path)

        # Verlaag de bloblimiet om de echte chunkroute met een klein bestand
        # te testen. Elk deel moet onder dezelfde ingestelde limiet blijven.
        with patch("examenverwerker.github_sync.MAX_BLOB", 100_000):
            files, warnings = _snapshot(self.root, self.store)

        self.assertFalse(warnings)
        manifest = json.loads(
            files["examenverwerker/0.19/synced-data/sync-manifest.json"].decode("utf-8")
        )
        entry = next(
            item for item in manifest["chunked_files"]
            if item["path"].endswith("/derived/opgaven_stitched/exam-long.png")
        )
        restored = b"".join(files[chunk["path"]] for chunk in entry["chunks"])

        self.assertEqual(entry["source_sha256"], original_hash)
        self.assertEqual(entry["sha256"], original_hash)
        self.assertEqual(restored, original)
        self.assertTrue(all(len(files[chunk["path"]]) <= 100_000 for chunk in entry["chunks"]))

    def test_latest_three_visual_analysis_overlays_are_included_in_snapshot(self):
        analysis_root = self.root / "learning-analysis"
        analysis_root.mkdir(parents=True)
        exam_key = "0123456789abcdef0123"
        stamps = [
            "20261202T000000000001Z",
            "20261202T000000000002Z",
            "20261202T000000000003Z",
            "20261202T000000000004Z",
        ]
        for stamp in stamps:
            (analysis_root / f"analysis-{stamp}.json").write_text(
                json.dumps({"stamp": stamp}), encoding="utf-8"
            )
            (analysis_root / (
                f"analysis-{stamp}-boundary-{exam_key}-opgaven.png"
            )).write_bytes(f"overlay-{stamp}".encode("ascii"))

        files, warnings = _snapshot(self.root, self.store)

        self.assertFalse(warnings)
        prefix = "examenverwerker/0.19/synced-data/learning-analysis/"
        report_paths = [
            path for path in files
            if path.startswith(prefix) and path.endswith(".json")
        ]
        overlay_paths = [
            path for path in files
            if path.startswith(prefix) and path.endswith(".png")
        ]
        self.assertEqual(len(report_paths), 3)
        self.assertEqual(len(overlay_paths), 3)
        for stamp in stamps[1:]:
            self.assertTrue(any(stamp in path for path in report_paths))
            self.assertTrue(any(stamp in path for path in overlay_paths))
        self.assertFalse(any(stamps[0] in path for path in report_paths + overlay_paths))

    def test_portable_database_remaps_ids_and_preserves_publication_history(self):
        """De remote database behoudt alle relaties zonder lokale exam-ID's."""
        # Geef de lokale rij-ID's bewust hoge waarden, zodat de test
        # controleert dat de overdraagbare kopie ze opnieuw nummert.
        with self.store.connection() as db:
            db.execute(
                "INSERT OR REPLACE INTO sqlite_sequence(name, seq) VALUES (?, ?)",
                ("documents", 100),
            )
            db.execute(
                "INSERT OR REPLACE INTO sqlite_sequence(name, seq) VALUES (?, ?)",
                ("fragment_learning_feedback", 200),
            )
        self._create_exam("local-id-that-must-not-leak", confirmed=True)
        self.store.complete_step(
            "local-id-that-must-not-leak",
            "opgaven_starts",
            {
                "accepted_questions": [1, 2],
                "document_id": 101,
                "feedback_id": 201,
                "preview_url": "blob:http://localhost/temporary-preview",
                "preview_base64": "data:image/png;base64,LOCAL-IMAGE-DATA",
            },
        )
        self.store.record_fragment_feedback(
            "local-id-that-must-not-leak",
            "opgaven_starts",
            "source-hash",
            {"candidate_count": 1},
            {"examples": [{"question": 1, "accepted": True}]},
            {"reviewed_by_user": True},
        )
        self.store.publish_exam("local-id-that-must-not-leak")

        portable = _portable_sqlite_snapshot(self.store.db_path)
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "portable.sqlite3"
            path.write_bytes(portable)
            connection = sqlite3.connect(path)
            connection.row_factory = sqlite3.Row
            try:
                self.assertEqual(connection.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
                exam = connection.execute("SELECT id FROM exams").fetchone()
                self.assertRegex(exam["id"], r"^[a-f0-9]{20}$")
                self.assertNotEqual(exam["id"], "local-id-that-must-not-leak")

                document = connection.execute(
                    "SELECT id, exam_id, relative_path FROM documents"
                ).fetchone()
                self.assertEqual(document["exam_id"], exam["id"])
                self.assertEqual(document["id"], 1)
                self.assertTrue(document["relative_path"].startswith(
                    "exams/" + exam["id"] + "/"
                ))

                feedback = connection.execute(
                    "SELECT id, exam_id FROM fragment_learning_feedback"
                ).fetchone()
                self.assertEqual(feedback["exam_id"], exam["id"])
                self.assertEqual(feedback["id"], 1)

                evidence = json.loads(connection.execute(
                    "SELECT evidence_json FROM steps WHERE step_key='opgaven_starts'"
                ).fetchone()[0])
                self.assertNotIn("preview_url", evidence)
                self.assertNotIn("preview_base64", evidence)
                self.assertEqual(evidence["accepted_questions"], [1, 2])
                self.assertEqual(evidence["document_id"], 1)
                self.assertEqual(evidence["feedback_id"], 1)

                publication = json.loads(connection.execute(
                    "SELECT snapshot_json FROM publication_versions"
                ).fetchone()["snapshot_json"])
                self.assertEqual(publication["exam"]["id"], exam["id"])
                self.assertEqual(publication["documents"][0]["exam_id"], exam["id"])
                self.assertEqual(
                    publication["documents"][0]["id"],
                    document["id"],
                )
            finally:
                connection.close()

        # De actieve lokale database is door de export niet aangepast.
        self.assertIsNotNone(self.store.get_exam("local-id-that-must-not-leak"))

    def test_portable_database_normalises_windows_document_paths(self):
        pdf_path = self._create_exam("windows-exam", confirmed=True)
        windows_relative_path = chr(92).join((
            "exams", "windows-exam", "sources", pdf_path.name
        ))
        with self.store.connection() as db:
            db.execute(
                "UPDATE documents SET relative_path=? WHERE exam_id=?",
                (windows_relative_path, "windows-exam"),
            )

        portable = _portable_sqlite_snapshot(self.store.db_path)
        with tempfile.TemporaryDirectory() as temporary:
            portable_path = Path(temporary) / "portable.sqlite3"
            portable_path.write_bytes(portable)
            with sqlite3.connect(portable_path) as db:
                portable_exam_id = db.execute(
                    "SELECT id FROM exams"
                ).fetchone()[0]
                relative_path = db.execute(
                    "SELECT relative_path FROM documents"
                ).fetchone()[0]
                self.assertEqual(
                    relative_path,
                    "exams/" + portable_exam_id + "/sources/" + pdf_path.name,
                )

        # De actieve database blijft ongewijzigd; alleen de export wordt genormaliseerd.
        with self.store.connection() as db:
            stored_path = db.execute(
                "SELECT relative_path FROM documents WHERE exam_id=?",
                ("windows-exam",),
            ).fetchone()[0]
        self.assertEqual(stored_path, windows_relative_path)

    def test_snapshot_is_reproducible_when_local_data_did_not_change(self):
        self._create_exam("stable-exam", confirmed=True)

        first, _ = _snapshot(self.root, self.store)
        second, _ = _snapshot(self.root, self.store)

        self.assertEqual(
            {path: data for path, data in first.items()},
            {path: data for path, data in second.items()},
        )

    def test_unknown_author_is_not_guessed_from_organisation_mentions(self):
        source = [{
            "filename": "examen.pdf",
            "author": None,
            "author_source": "Geen expliciet auteursveld; instantie aangetroffen op eerste pagina's",
            "organisations_mentioned": ["Cito"],
            "pdf_title": None,
            "page_count": 3,
            "source_sha256": "abc123",
            "source_url": None,
            "attribution_status": "instantie_vermeld_auteur_niet_bevestigd",
        }]

        rendered = _source_markdown("Examen", "abc", source)

        self.assertIn("Niet expliciet vermeld", rendered)
        self.assertIn("Cito", rendered)
        self.assertIn("niet automatisch", rendered)


class ChunkDownloadTests(unittest.TestCase):
    def test_manifest_chunks_override_stale_direct_blob(self):
        original_path = "examenverwerker/0.19/synced-data/exams/exam-key/sources/large.pdf"
        chunk_paths = [
            original_path + ".part0001",
            original_path + ".part0002",
        ]
        parts = [b"first-", b"second"]
        manifest = {
            "chunked_files": [{
                "path": original_path,
                "sha256": hashlib.sha256(b"first-second").hexdigest(),
                "size_bytes": len(b"first-second"),
                "chunks": [
                    {
                        "path": chunk_paths[0],
                        "sha256": hashlib.sha256(parts[0]).hexdigest(),
                        "size_bytes": len(parts[0]),
                    },
                    {
                        "path": chunk_paths[1],
                        "sha256": hashlib.sha256(parts[1]).hexdigest(),
                        "size_bytes": len(parts[1]),
                    },
                ],
            }],
        }
        # De oude directe blob kan nog in de Git-boom staan, maar is niet
        # langer de versie die de actuele manifestatie aanwijst.
        tree_entries = {
            original_path: {"sha": "stale-direct-blob"},
            chunk_paths[0]: {"sha": "chunk-1"},
            chunk_paths[1]: {"sha": "chunk-2"},
        }

        with patch(
            "examenverwerker.github_sync._download_blob",
            side_effect=parts,
        ) as download:
            result = _download_manifest_file(
                "token", "owner/repository", original_path, tree_entries, manifest
            )

        self.assertEqual(result, b"first-second")
        self.assertEqual(download.call_count, 2)


class RawGitHubDownloadTests(unittest.TestCase):
    def test_public_commit_blob_uses_raw_cdn_without_blob_api_call(self):
        payload = b"herstelbestand"
        commit = "a" * 40
        entry = {
            "sha": "dummy-blob-sha",
            "path": "examenverwerker/0.19/synced-data/exams/test/sources/test.pdf",
            "size": len(payload),
        }
        with patch(
            "examenverwerker.github_sync.urllib.request.urlopen",
            return_value=BytesIO(payload),
        ) as raw_download, patch(
            "examenverwerker.github_sync._request"
        ) as api_request:
            result = _download_blob("token", DEFAULT_REPOSITORY, entry, ref=commit)

        self.assertEqual(result, payload)
        self.assertIn(commit, raw_download.call_args.args[0].full_url)
        api_request.assert_not_called()

    def test_raw_network_failure_is_retryable(self):
        entry = {
            "sha": "dummy-blob-sha",
            "path": "examenverwerker/0.19/synced-data/exams/test/sources/test.pdf",
            "size": 14,
        }
        with patch(
            "examenverwerker.github_sync.urllib.request.urlopen",
            side_effect=urllib.error.URLError("offline"),
        ):
            with self.assertRaises(GitHubSyncError) as raised:
                _download_blob("token", DEFAULT_REPOSITORY, entry, ref="a" * 40)

        self.assertTrue(_is_transient_github_error(raised.exception))


class RemoteRestoreSafetyTests(unittest.TestCase):
    def _legacy_manifest(self):
        return {"schema_version": "1.0", "files": []}

    def test_temporary_network_failure_is_retryable_not_a_data_conflict(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch(
                "examenverwerker.github_sync._config",
                return_value={"repository": "aadpors/biologie-in-ontwikkeling", "branch": DEFAULT_BRANCH},
            ), patch(
                "examenverwerker.github_sync._token", return_value="token"
            ), patch(
                "examenverwerker.github_sync._remote_manifest",
                side_effect=GitHubSyncError("GitHub is na 5 pogingen niet bereikbaar."),
            ):
                result = restore_remote_data(root)

            self.assertEqual(result["status"], "unavailable")
            status = get_status(root)
            self.assertTrue(status["restore_blocked"])
            self.assertEqual(status["remote_data_status"], "unavailable")

    def test_empty_second_computer_does_not_replace_legacy_remote_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with patch(
                "examenverwerker.github_sync._config",
                return_value={"repository": "aadpors/biologie-in-ontwikkeling", "branch": DEFAULT_BRANCH},
            ), patch(
                "examenverwerker.github_sync._token", return_value="token"
            ), patch(
                "examenverwerker.github_sync._remote_manifest",
                return_value=("remote-head", self._legacy_manifest(), {}, b"{}"),
            ):
                result = restore_remote_data(root)

            self.assertEqual(result["status"], "blocked")
            status = get_status(root)
            self.assertTrue(status["restore_blocked"])
            self.assertIn("oorspronkelijke examenbibliotheek", status["remote_data_message"])

    def test_existing_computer_can_upgrade_legacy_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            store = Store(root)
            # Een bestaande computer heeft aantoonbaar eigen examenrecords;
            # alleen zo mag zij een oude bestandsback-up naar SQLite upgraden.
            store.create_exam("existing-local-exam", "Bestaand lokaal examen", [])
            with patch(
                "examenverwerker.github_sync._config",
                return_value={"repository": "aadpors/biologie-in-ontwikkeling", "branch": DEFAULT_BRANCH},
            ), patch(
                "examenverwerker.github_sync._token", return_value="token"
            ), patch(
                "examenverwerker.github_sync._remote_manifest",
                return_value=("remote-head", self._legacy_manifest(), {}, b"{}"),
            ):
                result = restore_remote_data(root)

            self.assertEqual(result["status"], "legacy_remote_snapshot")
            self.assertFalse(get_status(root)["restore_blocked"])

    def test_local_changes_resume_when_remote_manifest_is_unchanged(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            store = Store(root)
            baseline_hash = hashlib.sha256(
                _portable_sqlite_snapshot(store.db_path)
            ).hexdigest()
            manifest_path = "examenverwerker/0.19/synced-data/sync-manifest.json"
            manifest = {
                "schema_version": "1.0",
                "files": [],
                "database_snapshot": {
                    "path": "examenverwerker/0.19/synced-data/database-snapshot.sqlite3.gz",
                    "format": "sqlite3+gzip",
                    "schema_version": 1,
                    "sha256": baseline_hash,
                },
            }
            manifest_bytes = json.dumps(
                manifest, ensure_ascii=False, indent=2
            ).encode("utf-8")
            state = {
                "repository": "aadpors/biologie-in-ontwikkeling",
                "branch": DEFAULT_BRANCH,
                "database_sha256": baseline_hash,
                "files": {
                    manifest_path: hashlib.sha256(manifest_bytes).hexdigest(),
                },
                "source_files": {},
            }
            (root / STATE).write_text(
                json.dumps(state), encoding="utf-8"
            )

            # Simuleer een lokale wijziging die al in SQLite staat, maar
            # waarvan de GitHub-upload nog niet volledig was afgerond.
            store.create_exam("local-pending-exam", "Biologie vwo 2026 tijdvak 1", [])
            store.save_step_draft(
                "local-pending-exam", "opgaven_starts", {"candidate": 1}
            )

            with patch(
                "examenverwerker.github_sync._config",
                return_value={"repository": "aadpors/biologie-in-ontwikkeling", "branch": DEFAULT_BRANCH},
            ), patch(
                "examenverwerker.github_sync._token", return_value="token"
            ), patch(
                "examenverwerker.github_sync._remote_manifest",
                return_value=("remote-head", manifest, {}, manifest_bytes),
            ):
                result = restore_remote_data(root)

            self.assertEqual(result["status"], "local_pending_upload")
            self.assertFalse(get_status(root)["restore_blocked"])

    def test_empty_store_created_before_configuration_cannot_upgrade_legacy_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            Store(root)  # Simuleer een eerste appstart zonder GitHub-configuratie.
            with patch(
                "examenverwerker.github_sync._config",
                return_value={"repository": "aadpors/biologie-in-ontwikkeling", "branch": DEFAULT_BRANCH},
            ), patch(
                "examenverwerker.github_sync._token", return_value="token"
            ), patch(
                "examenverwerker.github_sync._remote_manifest",
                return_value=("remote-head", self._legacy_manifest(), {}, b"{}"),
            ):
                result = restore_remote_data(root)

            self.assertEqual(result["status"], "blocked")
            self.assertTrue(get_status(root)["restore_blocked"])

    def test_existing_database_without_baseline_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            store = Store(root)
            store.create_exam("local-existing-exam", "Bestaand lokaal examen", [])
            manifest = {
                "schema_version": "1.0",
                "files": [],
                "database_snapshot": {
                    "path": "examenverwerker/0.19/synced-data/database-snapshot.sqlite3.gz",
                    "format": "sqlite3+gzip",
                    "schema_version": 1,
                    "sha256": "a" * 64,
                    "compressed_sha256": "b" * 64,
                },
            }
            with patch(
                "examenverwerker.github_sync._config",
                return_value={"repository": "aadpors/biologie-in-ontwikkeling", "branch": DEFAULT_BRANCH},
            ), patch(
                "examenverwerker.github_sync._token", return_value="token"
            ), patch(
                "examenverwerker.github_sync._remote_manifest",
                return_value=("remote-head", manifest, {}, b"{}"),
            ):
                result = restore_remote_data(root)

            self.assertEqual(result["status"], "blocked")
            self.assertTrue(get_status(root)["restore_blocked"])
            self.assertTrue((root / "examenverwerker.sqlite3").is_file())


class RemoteRestoreRoundTripTests(unittest.TestCase):
    def test_empty_store_created_before_configuration_restores_remote_snapshot(self):
        """Een reeds aangemaakte lege Store mag geen tweede-computerherstel blokkeren."""
        with tempfile.TemporaryDirectory() as source_temporary, \
             tempfile.TemporaryDirectory() as target_temporary:
            source_root = Path(source_temporary)
            target_root = Path(target_temporary)
            source_store = Store(source_root)

            source_dir = source_root / "exams" / "local-exam-id" / "sources"
            source_dir.mkdir(parents=True)
            pdf_path = source_dir / "bio-vwo-2026-1-o.pdf"
            pdf = fitz.open()
            page = pdf.new_page()
            page.insert_text((50, 60), "Biologie vwo 2026")
            pdf.save(pdf_path)
            pdf.close()

            relative_path = pdf_path.relative_to(source_root).as_posix()
            source_store.create_exam("local-exam-id", "Biologie vwo 2026 tijdvak 1", [{
                "filename": pdf_path.name,
                "relative_path": relative_path,
                "sha256": Store.sha256(pdf_path),
                "metadata": {"document_type": "opgaven"},
                "page_count": 1,
            }])
            source_store.confirm_metadata("local-exam-id", {
                "subject": "biologie", "level": "vwo",
                "year": 2026, "period": 1,
                "document_types": {pdf_path.name: "opgaven"},
            })
            source_store.complete_step(
                "local-exam-id", "opgaven_starts", {"accepted_questions": [1]}
            )
            source_store.record_fragment_feedback(
                "local-exam-id", "opgaven_starts", "source-hash",
                {"candidate_count": 1},
                {"examples": [{"question": 1, "accepted": True}]},
                {"reviewed_by_user": True},
            )

            # Het analysepakket en de bijbehorende overlay moeten samen naar
            # een tweede computer kunnen worden hersteld.
            analysis_root = source_root / "learning-analysis"
            analysis_root.mkdir(parents=True)
            analysis_stamp = "20261202T000000000001Z"
            analysis_report = analysis_root / f"analysis-{analysis_stamp}.json"
            analysis_report.write_text(json.dumps({
                "visual_boundary_audit": {"image_count": 1}
            }), encoding="utf-8")
            overlay_name = (
                f"analysis-{analysis_stamp}-boundary-0123456789abcdef0123-opgaven.png"
            )
            overlay_bytes = b"synthetic-png-overlay"
            (analysis_root / overlay_name).write_bytes(overlay_bytes)

            files, warnings = _snapshot(source_root, source_store)
            self.assertFalse(warnings)
            manifest_path = "examenverwerker/0.19/synced-data/sync-manifest.json"
            manifest_bytes = files[manifest_path]
            manifest = json.loads(manifest_bytes.decode("utf-8"))

            blob_contents = {}
            tree_entries = {}
            for index, item in enumerate(manifest["files"], start=1):
                path = item["path"]
                blob_sha = f"test-blob-{index}"
                data = files[path]
                blob_contents[blob_sha] = data
                tree_entries[path] = {"sha": blob_sha, "size": len(data)}
            tree_entries[manifest_path] = {
                "sha": "test-manifest-blob", "size": len(manifest_bytes)
            }
            blob_contents["test-manifest-blob"] = manifest_bytes

            def fake_request(_token, method, endpoint, _payload=None):
                if method != "GET" or "/git/blobs/" not in endpoint:
                    raise AssertionError(f"Onverwacht GitHub-verzoek: {method} {endpoint}")
                blob_sha = endpoint.rsplit("/", 1)[-1]
                data = blob_contents[blob_sha]
                return {
                    "encoding": "base64",
                    "content": base64.b64encode(data).decode("ascii"),
                }

            # De lege database bestaat al, zoals na een eerste start zonder
            # GitHub-configuratie. Er zijn nog geen examens of docentbeslissingen.
            Store(target_root)

            with patch(
                "examenverwerker.github_sync._config",
                return_value={
                    "repository": "aadpors/biologie-in-ontwikkeling",
                    "branch": DEFAULT_BRANCH,
                },
            ), patch(
                "examenverwerker.github_sync._token", return_value="token"
            ), patch(
                "examenverwerker.github_sync._remote_manifest",
                return_value=("remote-head", manifest, tree_entries, manifest_bytes),
            ), patch(
                "examenverwerker.github_sync._request", side_effect=fake_request
            ):
                result = restore_remote_data(target_root)

            self.assertEqual(result["status"], "restored")
            restored_store = Store(target_root)
            restored_rows = restored_store.list_exams()
            self.assertEqual(len(restored_rows), 1)
            restored_exam = restored_store.get_exam(restored_rows[0]["id"])
            self.assertTrue(restored_exam["confirmed"])
            self.assertEqual(
                restored_exam["steps"]["opgaven_starts"]["evidence"]["accepted_questions"],
                [1],
            )
            restored_document = restored_exam["documents"][0]
            restored_pdf = target_root / restored_document["relative_path"]
            self.assertTrue(restored_pdf.is_file())
            self.assertEqual(Store.sha256(restored_pdf), restored_document["sha256"])
            self.assertEqual(restored_store.fragment_feedback_count(), 1)
            restored_analysis = target_root / "learning-analysis"
            self.assertEqual(
                (restored_analysis / analysis_report.name).read_text(encoding="utf-8"),
                analysis_report.read_text(encoding="utf-8"),
            )
            self.assertEqual(
                (restored_analysis / overlay_name).read_bytes(),
                overlay_bytes,
            )


class BackgroundRetryTests(unittest.TestCase):
    def test_background_retries_remote_restore_after_network_recovery(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".github-sync-status.json").write_text(json.dumps({
                "restore_checked": True,
                "restore_blocked": True,
                "remote_data_status": "unavailable",
                "remote_data_message": "GitHub is tijdelijk niet bereikbaar.",
            }), encoding="utf-8")
            calls = {"restore": 0, "sync": 0}

            def restore_once_offline_then_success(_root):
                calls["restore"] += 1
                from examenverwerker.github_sync import _status
                if calls["restore"] == 1:
                    _status(
                        root, restore_checked=True, restore_blocked=True,
                        remote_data_status="unavailable",
                        remote_data_message="GitHub is tijdelijk niet bereikbaar.",
                    )
                    return {"status": "unavailable", "restored": False}
                _status(
                    root, restore_checked=True, restore_blocked=False,
                    remote_data_status="no_remote_snapshot",
                )
                return {"status": "no_remote_snapshot", "restored": False}

            def sync_after_restore(_root, _store):
                calls["sync"] += 1
                from examenverwerker.github_sync import _status
                _status(
                    root, running=False, last_status="success",
                    last_message="Synchronisatie voltooid.",
                )
                return {"last_status": "success"}

            import examenverwerker.github_sync as sync_module
            with patch.object(sync_module, "_sync_requested_again", False), \
                 patch.object(sync_module, "_thread", None), \
                 patch("examenverwerker.github_sync.restore_remote_data", side_effect=restore_once_offline_then_success), \
                 patch("examenverwerker.github_sync.synchronise", side_effect=sync_after_restore), \
                 patch("examenverwerker.github_sync.time.sleep") as sleep:
                _background(root, object())

            self.assertEqual(calls, {"restore": 2, "sync": 1})
            sleep.assert_called_once_with(30)
            self.assertFalse(get_status(root)["restore_blocked"])
            self.assertEqual(get_status(root)["last_status"], "success")

    def test_offline_sync_is_retried_without_losing_local_state(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            attempts = {"count": 0}

            def fail_once_then_succeed(_root, _store):
                attempts["count"] += 1
                if attempts["count"] == 1:
                    raise OSError("offline")
                from examenverwerker.github_sync import _status
                _status(
                    root,
                    running=False,
                    last_status="success",
                    last_message="De gegevens zijn gesynchroniseerd.",
                )

            import examenverwerker.github_sync as sync_module
            with patch.object(sync_module, "_sync_requested_again", False), \
                 patch.object(sync_module, "_thread", None), \
                 patch("examenverwerker.github_sync.synchronise", side_effect=fail_once_then_succeed), \
                 patch("examenverwerker.github_sync.time.sleep") as sleep:
                _background(root, object())

            self.assertEqual(attempts["count"], 2)
            sleep.assert_called_once_with(30)
            status = sync_module.get_status(root)
            self.assertEqual(status["last_status"], "success")
            self.assertFalse(status["running"])


class FragmentRecoveryMappingTests(unittest.TestCase):
    def test_backend_recovery_steps_match_the_browser_buttons(self):
        """De herstelknop moet dezelfde documentstap openen als de foutmelding."""
        project_root = Path(__file__).resolve().parents[1]
        backend = (project_root / "examenverwerker" / "main.py").read_text(encoding="utf-8")
        frontend = (project_root / "static" / "app.js").read_text(encoding="utf-8")

        expected = [
            ('"opgaven": "stap 3 (Vraagfragmenten opgaven)"',
             "3: {key: 'opgaven_fragments'"),
            ('"uitwerkbijlage": "stap 6 (Fragmenten uitwerkbijlage)"',
             "6: {key: 'uitwerk_fragments'"),
            ('"correctievoorschrift": "stap 8 (Correctievoorschrift verwerken)"',
             "8: {key: 'cv_fragments'"),
            ('"aanvulling_correctievoorschrift": "stap 10 (Fragmenten CV-aanvulling)"',
             "10: {key: 'supplement_fragments'"),
        ]
        for backend_label, browser_target in expected:
            with self.subTest(step=backend_label):
                self.assertIn(backend_label, backend)
                self.assertIn(browser_target, frontend)

        # Een niet-herkende stap mag niet naar stap 3 terugvallen. Dat was de
        # oorzaak van een misleidende herstelknop bij afwijkende stapnummers.
        self.assertIn("if (!target)", frontend)
        self.assertNotIn("recoveryMap[recoveryStep] || recoveryMap[3]", frontend)
        self.assertNotIn("recoveryMatch ? Number(recoveryMatch[1]) : 3", frontend)


class GitHubSyncValidationTests(unittest.TestCase):
    def test_sync_defaults_are_the_fixed_repository_and_development_branch(self):
        self.assertEqual(DEFAULT_REPOSITORY, "aadpors/biologie-in-ontwikkeling")
        self.assertEqual(DEFAULT_BRANCH, "data/examenverwerker-sync")

    def test_empty_configuration_uses_the_fixed_repository_and_branch(self):
        with tempfile.TemporaryDirectory() as temporary:
            result = get_status(Path(temporary))
        self.assertEqual(result["repository"], DEFAULT_REPOSITORY)
        self.assertEqual(result["branch"], DEFAULT_BRANCH)
        self.assertFalse(result["configured"])

    def test_legacy_sync_branch_configuration_migrates_without_losing_checkpoint(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            legacy_branch = "bouw/examenverwerker-0.19-voorzichtig"
            (root / ".github-sync-config.json").write_text(json.dumps({
                "repository": DEFAULT_REPOSITORY,
                "branch": legacy_branch,
                "repository_visibility": "public",
            }), encoding="utf-8")
            original_state = {
                "repository": DEFAULT_REPOSITORY,
                "branch": legacy_branch,
                "last_commit": "a" * 40,
                "database_sha256": "b" * 64,
                "files": {"examenverwerker/0.19/synced-data/sync-manifest.json": "c" * 64},
                "source_files": {"exam.pdf": "d" * 64},
            }
            (root / STATE).write_text(json.dumps(original_state), encoding="utf-8")

            result = get_status(root)
            migrated_config = json.loads((root / ".github-sync-config.json").read_text(encoding="utf-8"))
            migrated_state = json.loads((root / STATE).read_text(encoding="utf-8"))

            self.assertEqual(result["branch"], DEFAULT_BRANCH)
            self.assertEqual(migrated_config["branch"], DEFAULT_BRANCH)
            self.assertEqual(migrated_state["branch"], DEFAULT_BRANCH)
            self.assertEqual(migrated_state["last_commit"], original_state["last_commit"])
            self.assertEqual(migrated_state["database_sha256"], original_state["database_sha256"])
            self.assertEqual(migrated_state["files"], original_state["files"])
            self.assertEqual(migrated_state["source_files"], original_state["source_files"])

    def test_old_main_configuration_is_not_reported_as_sync_ready(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".github-sync-config.json").write_text(json.dumps({
                "repository": "aadpors/examen-data",
                "branch": "main",
            }), encoding="utf-8")
            result = get_status(root)
            self.assertEqual(result["branch"], DEFAULT_BRANCH)
            self.assertFalse(result["configured"])

    def test_sync_refuses_main_before_reading_token_or_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".github-sync-config.json").write_text(json.dumps({
                "repository": "aadpors/examen-data",
                "branch": "main",
            }), encoding="utf-8")
            with patch("examenverwerker.github_sync._token") as token:
                with self.assertRaisesRegex(GitHubSyncError, "alleen branch"):
                    synchronise(root, None)
            token.assert_not_called()

    def test_missing_configured_branch_never_falls_back_to_main(self):
        with patch(
            "examenverwerker.github_sync._request",
            side_effect=GitHubSyncError("Repository of branch niet gevonden."),
        ) as request:
            with self.assertRaisesRegex(GitHubSyncError, "geen branch vanaf main"):
                # The exact branch is requested once. No repository-default
                # lookup and no POST that could create a branch are permitted.
                _branch_head(
                    "test-token",
                    "aadpors/examen-data",
                    DEFAULT_BRANCH,
                )
        request.assert_called_once_with(
            "test-token",
            "GET",
            "/repos/aadpors/examen-data/git/ref/heads/bouw%2Fexamenverwerker-0.19-voorzichtig",
        )

    def test_repository_name_requires_owner_and_repository(self):
        self.assertEqual(_repo_name("aadpors/examen-data"), "aadpors/examen-data")
        for invalid in ("", "examen-data", "https://github.com/a/b", "a/b/c"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(Exception):
                    _repo_name(invalid)

    def test_stale_running_status_is_recovered_after_restart(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            status_file = root / ".github-sync-status.json"
            status_file.write_text(json.dumps({
                "running": True,
                "last_status": "running",
                "last_message": "Synchronisatie wordt uitgevoerd.",
            }), encoding="utf-8")

            result = get_status(root)

            self.assertFalse(result["running"])
            self.assertEqual(result["last_status"], "interrupted")
            self.assertIn("Start opnieuw", result["last_message"])

    def test_sync_commits_only_changed_files_and_skips_unchanged_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".github-sync-config.json").write_text(json.dumps({
                "repository": "aadpors/examen-data",
                "branch": DEFAULT_BRANCH,
            }), encoding="utf-8")
            calls = []

            def fake_request(token, method, endpoint, payload=None):
                calls.append((method, endpoint, payload))
                if method == "GET" and endpoint.endswith("/git/ref/heads/bouw%2Fexamenverwerker-0.19-voorzichtig"):
                    return {"object": {"sha": "base-commit"}}
                if method == "GET" and endpoint.endswith("/git/commits/base-commit"):
                    return {"tree": {"sha": "base-tree"}}
                if method == "POST" and endpoint.endswith("/git/blobs"):
                    return {"sha": "new-blob"}
                if method == "POST" and endpoint.endswith("/git/trees"):
                    return {"sha": "new-tree"}
                if method == "POST" and endpoint.endswith("/git/commits"):
                    return {"sha": "new-commit"}
                if method == "PATCH" and endpoint.endswith("/git/refs/heads/bouw%2Fexamenverwerker-0.19-voorzichtig"):
                    return {}
                self.fail(f"Onverwachte GitHub API-aanroep: {method} {endpoint}")

            with patch("examenverwerker.github_sync._token", return_value="test-token"), \
                 patch("examenverwerker.github_sync._snapshot", return_value=({"sample.txt": b"inhoud"}, [])), \
                 patch("examenverwerker.github_sync._request", side_effect=fake_request):
                first = synchronise(root, None)
                first_call_count = len(calls)
                second = synchronise(root, None)

            self.assertEqual(first["last_status"], "success")
            self.assertEqual(first["files_uploaded"], 1)
            self.assertEqual(first["last_commit"], "new-commit")
            self.assertGreater(first_call_count, 0)
            self.assertEqual(second["last_status"], "up_to_date")
            self.assertEqual(second["files_uploaded"], 0)
            self.assertEqual(len(calls), first_call_count)


class ManifestCommitOrderingTests(unittest.TestCase):
    def test_manifest_is_committed_after_all_other_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest_path = "examenverwerker/0.19/synced-data/sync-manifest.json"
            manifest_bytes = json.dumps({
                "database_snapshot": {"sha256": "database-hash"},
                "files": [],
                "chunked_files": [],
            }).encode("utf-8")
            files = {
                manifest_path: manifest_bytes,
                "examenverwerker/0.19/synced-data/exams/sample/source.pdf": b"pdf",
            }
            deliberately_wrong_order = [
                {manifest_path: manifest_bytes},
                {"examenverwerker/0.19/synced-data/exams/sample/source.pdf": b"pdf"},
            ]
            committed_batches = []

            def fake_commit(_token, _repository, _branch, batch, number, _total):
                committed_batches.append((number, list(batch)))
                return f"commit-{number}"

            with patch(
                "examenverwerker.github_sync._config",
                return_value={
                    "repository": "aadpors/biologie-in-ontwikkeling",
                    "branch": DEFAULT_BRANCH,
                },
            ), patch(
                "examenverwerker.github_sync._token", return_value="token"
            ), patch(
                "examenverwerker.github_sync._snapshot", return_value=(files, [])
            ), patch(
                "examenverwerker.github_sync._make_batches",
                return_value=deliberately_wrong_order,
            ), patch(
                "examenverwerker.github_sync._commit_batch",
                side_effect=fake_commit,
            ):
                result = synchronise(root, None)

            self.assertEqual(result["last_status"], "success")
            self.assertEqual(committed_batches[0][1], [
                "examenverwerker/0.19/synced-data/exams/sample/source.pdf"
            ])
            self.assertEqual(committed_batches[1][1], [manifest_path])
            checkpoint = json.loads(
                (root / STATE).read_text(encoding="utf-8")
            )
            self.assertEqual(checkpoint["database_sha256"], "database-hash")


class GitHubSyncBatchTests(unittest.TestCase):
    def test_default_blob_limit_keeps_base64_json_payload_conservative(self):
        # 6 MiB brondata wordt circa 8 MiB Base64, plus een kleine JSON-envelope.
        # Dit voorkomt dat de synchronisatie grote bestanden als één API-blob
        # aanbiedt terwijl de batchgrootte alleen de omliggende commit begrenst.
        expected_limit = 6 * 1024 * 1024
        self.assertEqual(MAX_BLOB, expected_limit)
        self.assertEqual(MAX_CHUNK_BYTES, expected_limit)
        encoded_size = 4 * ((MAX_BLOB + 2) // 3)
        self.assertLess(encoded_size + 1024, 9 * 1024 * 1024)

    def test_default_large_file_is_split_losslessly_below_api_blob_limit(self):
        original = b"x" * (MAX_BLOB + 1)
        files = {}
        source_hashes = {}
        chunked_files = []

        from examenverwerker.github_sync import _store_snapshot_file
        _store_snapshot_file(
            files, source_hashes, chunked_files,
            "examenverwerker/0.19/synced-data/exams/test/large.pdf",
            original,
        )

        self.assertEqual(len(chunked_files), 1)
        metadata = chunked_files[0]
        self.assertEqual(metadata["size_bytes"], len(original))
        self.assertEqual(metadata["sha256"], hashlib.sha256(original).hexdigest())
        chunks = [files[item["path"]] for item in metadata["chunks"]]
        self.assertTrue(all(len(chunk) <= MAX_BLOB for chunk in chunks))
        self.assertEqual(b"".join(chunks), original)

    def test_commit_batch_rejects_oversized_unchunked_blob_before_network(self):
        path = "examenverwerker/0.19/synced-data/learning/oversized.json"
        with (
            patch("examenverwerker.github_sync.MAX_BLOB", 4),
            patch("examenverwerker.github_sync._branch_head") as branch_head,
            patch("examenverwerker.github_sync._request") as request,
        ):
            with self.assertRaisesRegex(GitHubSyncError, r"oversized\.json.*5 bytes"):
                _commit_batch(
                    "test-token", "aadpors/biologie-in-ontwikkeling", DEFAULT_BRANCH,
                    {path: b"12345"}, 1, 1,
                )

        branch_head.assert_not_called()
        request.assert_not_called()

    def test_blob_upload_error_identifies_file_and_size(self):
        path = "examenverwerker/0.19/synced-data/exams/test/large.pdf"
        data = b"binary-data"

        def fake_request(_token, method, endpoint, payload=None):
            if method == "GET" and "/git/commits/" in endpoint:
                return {"tree": {"sha": "base-tree"}}
            if method == "POST" and endpoint.endswith("/git/blobs"):
                raise GitHubSyncError(
                    "GitHub gaf HTTP 422 terug. Sorry, your input was too large to process."
                )
            raise AssertionError(f"Onverwachte API-aanroep: {method} {endpoint}")

        with (
            patch("examenverwerker.github_sync._branch_head", return_value="base-commit"),
            patch("examenverwerker.github_sync._request", side_effect=fake_request),
        ):
            with self.assertRaisesRegex(GitHubSyncError, r"large\.pdf.*11 bytes"):
                _commit_batch(
                    "test-token", "aadpors/biologie-in-ontwikkeling", DEFAULT_BRANCH,
                    {path: data}, 1, 1,
                )

    def test_blob_upload_parallelism_is_bounded(self):
        self.assertGreaterEqual(MAX_PARALLEL_BLOBS, 2)
        self.assertLessEqual(MAX_PARALLEL_BLOBS, 4)

    def test_batches_obey_file_and_byte_limits(self):
        files = {
            "a.bin": b"1234",
            "b.bin": b"5678",
            "c.bin": b"90ab",
            "d.bin": b"cdef",
            "e.bin": b"ghij",
        }
        with patch("examenverwerker.github_sync.MAX_BATCH_FILES", 2), \
             patch("examenverwerker.github_sync.MAX_BATCH_BYTES", 8):
            batches = _make_batches(files)

        self.assertEqual([len(batch) for batch in batches], [2, 2, 1])
        self.assertTrue(all(
            sum(len(data) for data in batch.values()) <= 8
            for batch in batches
        ))
        self.assertEqual(
            [path for batch in batches for path in batch],
            sorted(files),
        )

    def test_http_502_is_retried_before_returning_success(self):
        class FakeResponse:
            def __enter__(self):
                return self

            def __exit__(self, *_args):
                return False

            def read(self):
                return b'{"ok": true}'

        temporary_error = urllib.error.HTTPError(
            "https://api.github.com/test", 502, "Bad Gateway",
            {"Retry-After": "0"}, None,
        )
        with patch(
            "examenverwerker.github_sync.urllib.request.urlopen",
            side_effect=[temporary_error, FakeResponse()],
        ) as urlopen, patch("examenverwerker.github_sync.time.sleep"):
            result = _request("test-token", "GET", "/test")

        self.assertEqual(result, {"ok": True})
        self.assertEqual(urlopen.call_count, 2)

    def test_successful_batches_are_checkpointed_and_skipped_on_retry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".github-sync-config.json").write_text(json.dumps({
                "repository": "aadpors/examen-data",
                "branch": DEFAULT_BRANCH,
            }), encoding="utf-8")

            files = {f"file-{number:02}.txt": f"inhoud-{number}".encode()
                     for number in range(4)}
            branch_head = {"sha": "base-commit"}
            commit_number = {"value": 0}
            fail_second_batch_once = {"value": True}
            successful_blob_paths = []

            def fake_request(_token, method, endpoint, payload=None):
                if method == "GET" and endpoint.endswith("/git/ref/heads/bouw%2Fexamenverwerker-0.19-voorzichtig"):
                    return {"object": {"sha": branch_head["sha"]}}
                if method == "GET" and "/git/commits/" in endpoint:
                    return {"tree": {"sha": "tree-" + branch_head["sha"]}}
                if method == "POST" and endpoint.endswith("/git/blobs"):
                    if (branch_head["sha"] != "base-commit"
                            and fail_second_batch_once["value"]):
                        fail_second_batch_once["value"] = False
                        raise GitHubSyncError("Simulated HTTP 502")
                    successful_blob_paths.append(payload["content"])
                    return {"sha": "blob-" + str(len(successful_blob_paths))}
                if method == "POST" and endpoint.endswith("/git/trees"):
                    return {"sha": "tree-new-" + str(commit_number["value"])}
                if method == "POST" and endpoint.endswith("/git/commits"):
                    commit_number["value"] += 1
                    return {"sha": f"commit-{commit_number['value']}"}
                if method == "PATCH" and endpoint.endswith("/git/refs/heads/bouw%2Fexamenverwerker-0.19-voorzichtig"):
                    branch_head["sha"] = payload["sha"]
                    return {}
                raise AssertionError(f"Onverwachte API-aanroep: {method} {endpoint}")

            patches = (
                patch("examenverwerker.github_sync._token", return_value="test-token"),
                patch("examenverwerker.github_sync._snapshot", return_value=(files, [])),
                patch("examenverwerker.github_sync._request", side_effect=fake_request),
                patch("examenverwerker.github_sync.MAX_BATCH_FILES", 2),
                patch("examenverwerker.github_sync.MAX_BATCH_BYTES", 1024),
            )
            with patches[0], patches[1], patches[2], patches[3], patches[4]:
                with self.assertRaises(GitHubSyncError):
                    synchronise(root, None)

                checkpoint = json.loads(
                    (root / ".github-sync-state.json").read_text(encoding="utf-8")
                )
                self.assertEqual(len(checkpoint["files"]), 2)
                self.assertEqual(branch_head["sha"], "commit-1")

                result = synchronise(root, None)

            self.assertEqual(result["last_status"], "success")
            self.assertEqual(result["files_uploaded"], 2)
            self.assertEqual(result["completed_files"], 2)
            self.assertEqual(result["remaining_files"], 0)
            self.assertEqual(len(successful_blob_paths), 4)
            self.assertEqual(commit_number["value"], 2)

    def test_ambiguous_patch_error_is_reconciled_against_remote_branch_head(self):
        def fake_request(_token, method, endpoint, payload=None):
            if method == "GET" and "/git/commits/base-commit" in endpoint:
                return {"tree": {"sha": "base-tree"}}
            if method == "POST" and endpoint.endswith("/git/blobs"):
                return {"sha": "blob-sha"}
            if method == "POST" and endpoint.endswith("/git/trees"):
                return {"sha": "tree-sha"}
            if method == "POST" and endpoint.endswith("/git/commits"):
                return {"sha": "new-commit"}
            if method == "PATCH" and endpoint.endswith("/git/refs/heads/bouw%2Fexamenverwerker-0.19-voorzichtig"):
                # Simuleer een gatewayfout nadat GitHub de branch-update al
                # heeft verwerkt. De daaropvolgende head-controle moet dit zien.
                raise GitHubSyncError("GitHub gaf HTTP 502 terug.")
            raise AssertionError(f"Onverwachte API-aanroep: {method} {endpoint}")

        with patch(
            "examenverwerker.github_sync._branch_head",
            side_effect=["base-commit", "new-commit"],
        ) as branch_head, patch(
            "examenverwerker.github_sync._request",
            side_effect=fake_request,
        ):
            result = _commit_batch(
                "test-token", "aadpors/examen-data", DEFAULT_BRANCH,
                {"sample.txt": b"inhoud"}, 1, 1,
            )

        self.assertEqual(result, "new-commit")
        self.assertEqual(branch_head.call_count, 2)


    def test_analysis_sync_is_queued_when_an_upload_is_already_running(self):
        import examenverwerker.github_sync as sync_module

        class RunningThread:
            def is_alive(self):
                return True

        with (
            patch.object(sync_module, "_config", return_value={"repository": "owner/repo"}),
            patch.object(sync_module, "_thread", RunningThread()),
            patch.object(sync_module, "_sync_requested_again", False),
            patch("examenverwerker.github_sync._status") as status,
        ):
            with tempfile.TemporaryDirectory() as folder:
                started = sync_module.start_background_sync(Path(folder), None)

            self.assertFalse(started)
            self.assertTrue(sync_module._sync_requested_again)
            self.assertIn("volgende ronde", status.call_args.kwargs["last_message"])




if __name__ == "__main__":
    unittest.main()
