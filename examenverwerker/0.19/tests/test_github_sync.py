"""Regressietests voor de automatische GitHub-synchronisatie.

Deze tests gebruiken uitsluitend tijdelijke bestanden en een tijdelijke SQLite-
database. Er wordt nooit een echte GitHub-verbinding gemaakt en er is geen token
nodig om de bestandsinventaris of bronvermelding te controleren.
"""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import fitz
from PIL import Image

from examenverwerker.github_sync import (
    _repo_name,
    _snapshot,
    _source_markdown,
    get_status,
    synchronise,
)
from examenverwerker.storage import Store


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
        return pdf_path

    def test_confirmed_exam_uploads_source_stitched_image_and_attribution(self):
        self._create_exam("local-exam-123", confirmed=True)

        files, warnings = _snapshot(self.root, self.store)

        self.assertFalse(warnings)
        remote_paths = list(files)
        self.assertIn("bronnenregister.json", remote_paths)
        self.assertIn("BRONVERMELDINGEN.md", remote_paths)
        self.assertIn("learning/examenverwerker-leerdataset.json", remote_paths)
        self.assertTrue(any(path.endswith("/sources/bio-vwo-2026-1-o.pdf") for path in remote_paths))
        self.assertTrue(any(path.endswith("/derived/opgaven_stitched/exam-long.png") for path in remote_paths))
        self.assertFalse(any("examenverwerker.sqlite3" in path for path in remote_paths))

        register = json.loads(files["bronnenregister.json"].decode("utf-8"))
        source = register["exams"][0]["sources"][0]
        self.assertEqual(source["author"], "College voor Toetsen en Examens")
        self.assertEqual(source["author_source"], "PDF-metadata (author)")
        self.assertEqual(source["attribution_status"], "auteur_vermeld")

    def test_unconfirmed_import_is_not_uploaded(self):
        self._create_exam("not-yet-confirmed", confirmed=False)

        files, _warnings = _snapshot(self.root, self.store)

        self.assertFalse(any(path.startswith("exams/") for path in files))
        dataset = json.loads(files["learning/examenverwerker-leerdataset.json"].decode("utf-8"))
        self.assertEqual(dataset["exam_count"], 0)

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


class GitHubSyncValidationTests(unittest.TestCase):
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
                "branch": "main",
            }), encoding="utf-8")
            calls = []

            def fake_request(token, method, endpoint, payload=None):
                calls.append((method, endpoint, payload))
                if method == "GET" and endpoint.endswith("/git/ref/heads/main"):
                    return {"object": {"sha": "base-commit"}}
                if method == "GET" and endpoint.endswith("/git/commits/base-commit"):
                    return {"tree": {"sha": "base-tree"}}
                if method == "POST" and endpoint.endswith("/git/blobs"):
                    return {"sha": "new-blob"}
                if method == "POST" and endpoint.endswith("/git/trees"):
                    return {"sha": "new-tree"}
                if method == "POST" and endpoint.endswith("/git/commits"):
                    return {"sha": "new-commit"}
                if method == "PATCH" and endpoint.endswith("/git/refs/heads/main"):
                    return {}
                self.fail(f"Onverwachte GitHub API-aanroep: {method} {endpoint}")

            with patch("examenverwerker.github_sync._token", return_value="test-token"), \
                 patch("examenverwerker.github_sync._snapshot", return_value=({"sample.txt": b"inhoud"}, [])), \
                 patch("examenverwerker.github_sync._request", side_effect=fake_request):
                first = synchronise(root, self.store)
                first_call_count = len(calls)
                second = synchronise(root, self.store)

            self.assertEqual(first["last_status"], "success")
            self.assertEqual(first["files_uploaded"], 1)
            self.assertEqual(first["last_commit"], "new-commit")
            self.assertGreater(first_call_count, 0)
            self.assertEqual(second["last_status"], "up_to_date")
            self.assertEqual(second["files_uploaded"], 0)
            self.assertEqual(len(calls), first_call_count)


if __name__ == "__main__":
    unittest.main()
