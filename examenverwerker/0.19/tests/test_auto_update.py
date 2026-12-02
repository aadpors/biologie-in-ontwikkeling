"""Regressietests voor de veilige automatische updater."""
from __future__ import annotations

import hashlib
import tempfile
import unittest
from pathlib import Path

from examenverwerker.auto_update import (
    _git_blob_sha,
    _is_managed_program_file,
    _remote_files,
    _safe_destination,
)


class AutomaticUpdateTests(unittest.TestCase):
    def test_git_blob_hash_matches_git_object_format(self):
        data = b"voorbeeld"
        expected = hashlib.sha1(b"blob 9\0" + data).hexdigest()
        self.assertEqual(_git_blob_sha(data), expected)

    def test_program_files_are_allowed(self):
        for path in (
            "examenverwerker/main.py",
            "static/app.js",
            "tools/auto_update.py",
            "learning/README.md",
            "docs/update-guide.md",
            "start.bat",
            "README.md",
        ):
            with self.subTest(path=path):
                self.assertTrue(_is_managed_program_file(path))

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
            {"path": "examenverwerker/0.19/synced-data/data.json",
             "type": "blob", "sha": "def"},
            {"path": "examenverwerker/0.18/main.py",
             "type": "blob", "sha": "ghi"},
            {"path": "examenverwerker/0.19/examenverwerker",
             "type": "tree", "sha": "jkl"},
        ]}
        self.assertEqual(
            _remote_files(tree),
            {"examenverwerker/main.py": "abc"},
        )

    def test_truncated_remote_tree_is_rejected(self):
        from examenverwerker.auto_update import UpdateError
        with self.assertRaises(UpdateError):
            _remote_files({"truncated": True, "tree": []})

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
