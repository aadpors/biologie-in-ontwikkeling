"""Regressietests voor de veilige automatische updater."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path

from examenverwerker.auto_update import (
    ROLLBACK_BOOTSTRAP_FILES,
    STATE_FILE,
    _configured_branch,
    _download_commit_file,
    _git_blob_sha,
    _is_managed_program_file,
    _remote_files,
    _safe_destination,
    _version_from_bytes,
    check_and_apply,
    rollback_latest,
    resume_auto_updates,
)


class AutomaticUpdateTests(unittest.TestCase):

    def test_updater_refuses_to_downgrade_newer_local_program(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            version_path = root / "examenverwerker" / "__init__.py"
            version_path.parent.mkdir(parents=True)
            version_path.write_text('__version__ = "0.21.0"\\n', encoding="utf-8")
            old_remote = b'__version__ = "0.19.49"\\n'
            commit_payload = {"sha": "remote-old", "commit": {"tree": {"sha": "tree-old"}}}
            tree_payload = {"tree": [{
                "path": "examenverwerker/0.19/examenverwerker/__init__.py",
                "type": "blob", "sha": _git_blob_sha(old_remote), "size": len(old_remote),
            }]}

            with patch(
                "examenverwerker.auto_update._api_json",
                side_effect=[commit_payload, tree_payload],
            ), patch(
                "examenverwerker.auto_update._download_commit_file",
                return_value=old_remote,
            ) as download:
                result = check_and_apply(root)

            self.assertFalse(result["updated"])
            self.assertTrue(result["version_downgrade_blocked"])
            self.assertEqual(result["local_version"], "0.21.0")
            self.assertEqual(result["remote_version"], "0.19.49")
            self.assertEqual(version_path.read_text(encoding="utf-8"), '__version__ = "0.21.0"\\n')
            download.assert_called_once()

    def test_updater_accepts_newer_remote_version_and_reuses_verified_blob(self):
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            version_path = root / "examenverwerker" / "__init__.py"
            version_path.parent.mkdir(parents=True)
            version_path.write_text('__version__ = "0.20.0"\\n', encoding="utf-8")
            new_remote = b'__version__ = "0.21.0"\\n'
            commit_payload = {"sha": "remote-new", "commit": {"tree": {"sha": "tree-new"}}}
            tree_payload = {"tree": [{
                "path": "examenverwerker/0.19/examenverwerker/__init__.py",
                "type": "blob", "sha": _git_blob_sha(new_remote), "size": len(new_remote),
            }]}

            with patch(
                "examenverwerker.auto_update._api_json",
                side_effect=[commit_payload, tree_payload],
            ), patch(
                "examenverwerker.auto_update._download_commit_file",
                return_value=new_remote,
            ) as download:
                result = check_and_apply(root)

            self.assertTrue(result["updated"])
            self.assertEqual(version_path.read_bytes(), new_remote)
            download.assert_called_once()

    def test_semantic_version_parser_reads_the_application_version(self):
        self.assertEqual(
            _version_from_bytes(b'__version__ = "0.21.0"\\n', "test"),
            (0, 21, 0),
        )

    def test_updater_defaults_to_main_and_accepts_only_safe_ci_branch_override(self):
        from unittest.mock import patch

        with patch.dict(os.environ, {}, clear=True):
            self.assertEqual(_configured_branch(), "main")
        with patch.dict(os.environ, {"EXAMENVERWERKER_UPDATE_BRANCH": "release/examenverwerker-1.0.0-integration"}):
            self.assertEqual(
                _configured_branch(),
                "release/examenverwerker-1.0.0-integration",
            )
        for invalid in ("../main", "/main", "main/../private", "main\\\\private"):
            with self.subTest(branch=invalid), patch.dict(
                os.environ, {"EXAMENVERWERKER_UPDATE_BRANCH": invalid}
            ):
                with self.assertRaises(ValueError):
                    _configured_branch()

    def test_start_scripts_refresh_updater_before_running_it(self):
        root = Path(__file__).resolve().parents[1]
        release_branch = "main"
        for filename in ("start.bat", "start.ps1"):
            with self.subTest(filename=filename):
                content = (root / filename).read_text(encoding="utf-8")
                self.assertIn(release_branch, content)
                self.assertIn('EXAMENVERWERKER_UPDATE_BRANCH', content)
                self.assertIn("auto_update.bootstrap.tmp", content)
                self.assertIn("auto_update.py", content)
                # Een oude updater wordt niet meer uitgevoerd wanneer de
                # bootstrapdownload van de releasebranch mislukt.
                self.assertIn("bestaande programmaversie blijft behouden", content.lower())

        batch = (root / "start.bat").read_text(encoding="utf-8")
        powershell = (root / "start.ps1").read_text(encoding="utf-8")
        smoke_test = (root / "tools" / "windows_smoke_test.ps1").read_text(encoding="utf-8")
        self.assertIn("if ($b -notmatch '^[A-Za-z0-9._/-]{1,120}$'", batch)
        self.assertIn("'+$b+'/examenverwerker/0.19/examenverwerker/auto_update.py'", batch)
        self.assertIn("if ($UpdateBranch -notmatch '^[A-Za-z0-9._/-]{1,120}$'", powershell)
        self.assertIn("/$UpdateBranch/examenverwerker/0.19/examenverwerker/auto_update.py", powershell)
        self.assertNotIn("bouw/examenverwerker-0.21-erratum-score", batch + powershell)
        self.assertIn("if ($expectedUpdateBranch -match '[^A-Za-z0-9._/-]' -or", smoke_test)
        self.assertIn("($expectedUpdateBranch -split '/') -contains '..'", smoke_test)

    def test_browser_runtime_modules_survive_program_rollback(self):
        self.assertIn("examenverwerker/launcher.py", ROLLBACK_BOOTSTRAP_FILES)
        self.assertIn("examenverwerker/browser_sessions.py", ROLLBACK_BOOTSTRAP_FILES)

    def test_update_file_download_uses_immutable_commit_raw_url(self):
        from unittest.mock import patch
        from examenverwerker.auto_update import UpdateError

        commit_sha = "0123456789abcdef0123456789abcdef01234567"
        expected = b"immutable file content"
        with patch(
            "examenverwerker.auto_update._download",
            return_value=expected,
        ) as download:
            actual = _download_commit_file(commit_sha, "examenverwerker/main.py")
        self.assertEqual(actual, expected)
        download.assert_called_once_with(
            "https://raw.githubusercontent.com/aadpors/biologie-in-ontwikkeling/"
            "0123456789abcdef0123456789abcdef01234567/"
            "examenverwerker/0.19/examenverwerker/main.py"
        )

        with self.assertRaises(UpdateError):
            _download_commit_file("main", "examenverwerker/main.py")
        with self.assertRaises(UpdateError):
            _download_commit_file(commit_sha, "../data/examenverwerker.sqlite3")

    def test_git_blob_hash_matches_git_object_format(self):
        data = b"voorbeeld"
        expected = hashlib.sha1(b"blob 9\0" + data).hexdigest()
        self.assertEqual(_git_blob_sha(data), expected)

    def test_program_files_are_allowed(self):
        for path in (
            "examenverwerker/main.py",
            "static/app.js",
            "templates/index.html",
            "tools/auto_update.py",
            "learning/README.md",
            "docs/update-guide.md",
            "start.bat",
            "rollback-latest.ps1",
            "resume-auto-updates.ps1",
            "README.md",
            "rubricering-taxonomy.json",
            "rubricering-legacy-2023-2026.json",
        ):
            with self.subTest(path=path):
                self.assertTrue(_is_managed_program_file(path))

    def test_obsolete_local_ai_bootstrap_is_not_a_managed_program_file(self):
        # De lokale workflow voert geen AI-rubricering meer uit. Oude installaties
        # mogen een achtergebleven setupscript houden, maar de updater hoeft het
        # niet meer te verspreiden of als programmabestand te beheren.
        self.assertFalse(_is_managed_program_file("setup-ai-rubricering.ps1"))

    def test_local_data_and_secrets_are_never_updated(self):
        for path in (
            "data/examens.sqlite3",
            "examenverwerker/data/examens.sqlite3",
            "examenverwerker/synced-data/examens.json",
            ".venv/Scripts/python.exe",
            ".github-sync-config.json",
            ".github-sync-state.json",
            ".auto-update-state.json",
            "test-data/example.pdf",
            "arbitrary-root-settings.json",
            "../outside.py",
            "C:/outside.py",
            "examenverwerker\\..\\outside.py",
        ):
            with self.subTest(path=path):
                self.assertFalse(_is_managed_program_file(path))

    def test_remote_tree_is_limited_to_version_and_regular_files(self):
        tree = {"tree": [
            {"path": "examenverwerker/0.19/examenverwerker/main.py",
             "type": "blob", "sha": "abc"},
            {"path": "examenverwerker/0.19/templates/index.html",
             "type": "blob", "sha": "tpl"},
            {"path": "examenverwerker/0.19/synced-data/data.json",
             "type": "blob", "sha": "def"},
            {"path": "examenverwerker/0.18/main.py",
             "type": "blob", "sha": "ghi"},
            {"path": "examenverwerker/0.19/examenverwerker",
             "type": "tree", "sha": "jkl"},
        ]}
        self.assertEqual(
            _remote_files(tree),
            {"examenverwerker/main.py": "abc", "templates/index.html": "tpl"},
        )

    def test_upgrade_installs_root_rubricering_files_missing_from_previous_updater_inventory(self):
        """Een oude installatie moet de actuele curriculumconfiguratie ophalen."""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            old_template = root / "templates" / "index.html"
            old_template.parent.mkdir(parents=True)
            old_template.write_text("<html>oude bibliotheek</html>", encoding="utf-8")
            old_taxonomy = root / "rubricering-taxonomy.json"
            old_taxonomy.write_text('{"programmeFrameworks": {}}', encoding="utf-8")
            old_legacy = root / "rubricering-legacy-2023-2026.json"
            old_legacy.write_text('{"records": []}', encoding="utf-8")

            # Lokale examendata blijven byte-identiek behouden tijdens dezelfde update.
            local_exam = root / "data" / "exams" / "keep" / "source.pdf"
            local_exam.parent.mkdir(parents=True)
            local_exam.write_bytes(b"lokale examenbron")

            previous_state = {
                "repository": "aadpors/biologie-in-ontwikkeling",
                "branch": "bouw/examenverwerker-0.19-voorzichtig",
                "commit": "previous-commit",
                # De oude updater had zowel templates als root-configuratie uitgesloten.
                "managed_files": [],
            }
            (root / STATE_FILE).write_text(
                json.dumps(previous_state), encoding="utf-8"
            )

            new_template = b'<html><button id="runLearningAnalysis">Analyse</button></html>'
            new_taxonomy = (
                b'{"programmeFrameworks":{"havo":{"current":{"endterms":[{"code":"M2"}]},'
                b'"from2029":{"endterms":[{"id":"ET1"}]}}}}'
            )
            new_legacy = b'{"records":[{"id":"ha21t1q1"}]}'
            blobs = {
                "templates/index.html": new_template,
                "rubricering-taxonomy.json": new_taxonomy,
                "rubricering-legacy-2023-2026.json": new_legacy,
            }
            commit_payload = {
                "sha": "new-commit",
                "commit": {"tree": {"sha": "new-tree"}},
            }
            tree_payload = {"tree": [
                {
                    "path": f"examenverwerker/0.19/{relative}",
                    "type": "blob",
                    "sha": _git_blob_sha(content),
                    "size": len(content),
                }
                for relative, content in blobs.items()
            ]}

            from unittest.mock import patch
            with patch(
                "examenverwerker.auto_update._api_json",
                side_effect=[commit_payload, tree_payload],
            ), patch(
                "examenverwerker.auto_update._download_commit_file",
                side_effect=lambda _commit, relative: blobs[relative],
            ):
                result = check_and_apply(root)

            self.assertTrue(result["updated"])
            for relative, content in blobs.items():
                with self.subTest(path=relative):
                    self.assertEqual(
                        (root / Path(*relative.split("/"))).read_bytes(),
                        content,
                        f"Het programmabestand {relative} moet worden bijgewerkt.",
                    )
            state = json.loads((root / STATE_FILE).read_text(encoding="utf-8"))
            self.assertEqual(set(state["managed_files"]), set(blobs))
            self.assertEqual(local_exam.read_bytes(), b"lokale examenbron")

    def test_truncated_remote_tree_is_rejected(self):
        from examenverwerker.auto_update import UpdateError
        with self.assertRaises(UpdateError):
            _remote_files({"truncated": True, "tree": []})

    def test_manual_rollback_restores_overwritten_deleted_and_added_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "examenverwerker").mkdir()
            (root / "examenverwerker" / "main.py").write_text("oude versie", encoding="utf-8")
            (root / "examenverwerker" / "auto_update.py").write_text("oude updater", encoding="utf-8")
            (root / "examenverwerker" / "old_module.py").write_text("oud bestand", encoding="utf-8")
            backup_parent = root / ".auto-update-backup"
            for index in range(7):
                old_backup = backup_parent / f"20000101-00000{index}-000000"
                old_backup.mkdir(parents=True)
                (old_backup / "placeholder.txt").write_text("oude herstelset", encoding="utf-8")

            previous_state = {
                "repository": "aadpors/biologie-in-ontwikkeling",
                "branch": "bouw/examenverwerker-0.19-voorzichtig",
                "commit": "previous-commit",
                "managed_files": [
                    "examenverwerker/main.py",
                    "examenverwerker/auto_update.py",
                    "examenverwerker/old_module.py",
                ],
            }
            (root / STATE_FILE).write_text(
                json.dumps(previous_state), encoding="utf-8"
            )

            new_main = b"nieuwe versie"
            new_updater = b"nieuwe updater met rollbackpauze"
            new_module = b"nieuw bestand"
            commit_payload = {
                "sha": "new-commit",
                "commit": {"tree": {"sha": "new-tree"}},
            }
            tree_payload = {"tree": [
                {
                    "path": "examenverwerker/0.19/examenverwerker/auto_update.py",
                    "type": "blob",
                    "sha": _git_blob_sha(new_updater),
                    "size": len(new_updater),
                },
                {
                    "path": "examenverwerker/0.19/examenverwerker/main.py",
                    "type": "blob",
                    "sha": _git_blob_sha(new_main),
                    "size": len(new_main),
                },
                {
                    "path": "examenverwerker/0.19/examenverwerker/new_module.py",
                    "type": "blob",
                    "sha": _git_blob_sha(new_module),
                    "size": len(new_module),
                },
            ]}

            from unittest.mock import patch
            with patch(
                "examenverwerker.auto_update._api_json",
                side_effect=[commit_payload, tree_payload],
            ), patch(
                "examenverwerker.auto_update._download_commit_file",
                side_effect=[new_updater, new_main, new_module],
            ):
                result = check_and_apply(root)

            self.assertTrue(result["updated"])
            self.assertEqual(
                len([item for item in backup_parent.iterdir() if item.is_dir()]),
                5,
            )
            self.assertEqual(
                (root / "examenverwerker" / "main.py").read_text(encoding="utf-8"),
                "nieuwe versie",
            )
            self.assertFalse((root / "examenverwerker" / "old_module.py").exists())
            self.assertTrue((root / "examenverwerker" / "new_module.py").is_file())
            self.assertEqual(
                (root / "examenverwerker" / "auto_update.py").read_text(encoding="utf-8"),
                "nieuwe updater met rollbackpauze",
            )

            rolled_back = rollback_latest(root)
            self.assertTrue(rolled_back["rolled_back"])
            self.assertTrue(rolled_back["updates_paused"])
            self.assertEqual(
                (root / "examenverwerker" / "main.py").read_text(encoding="utf-8"),
                "oude versie",
            )
            self.assertEqual(
                (root / "examenverwerker" / "old_module.py").read_text(encoding="utf-8"),
                "oud bestand",
            )
            self.assertFalse((root / "examenverwerker" / "new_module.py").exists())
            # De rollback-aware updater blijft actueel als bootstrapcomponent.
            self.assertEqual(
                (root / "examenverwerker" / "auto_update.py").read_text(encoding="utf-8"),
                "nieuwe updater met rollbackpauze",
            )

            # De updater mag de teruggezette code niet meteen opnieuw vervangen.
            with patch(
                "examenverwerker.auto_update._api_json",
                side_effect=AssertionError("Rollbackpauze had netwerkcontrole moeten overslaan"),
            ):
                paused = check_and_apply(root)
            self.assertTrue(paused["rollback_active"])

            resumed = resume_auto_updates(root)
            self.assertTrue(resumed["resumed"])
            self.assertNotIn("rollback_pin", json.loads(
                (root / STATE_FILE).read_text(encoding="utf-8")
            ))

    def test_destination_cannot_escape_installation_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.assertEqual(
                _safe_destination(root, "examenverwerker/main.py"),
                root / "examenverwerker" / "main.py",
            )
            with self.assertRaises(Exception):
                _safe_destination(root, "../outside.py")


if __name__ == "__main__":
    unittest.main()
