import unittest
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

from core import updates


class UpdateSafetyTests(unittest.TestCase):
    def test_installed_revision_requires_checkout_root_and_valid_hash(self):
        revision = "b" * 40
        with patch.object(updates, "git") as git:
            git.return_value.stdout = f"\n{revision}\n"
            self.assertEqual(updates.installed_revision(), revision)
            git.assert_called_once_with("rev-parse", "--show-prefix", "HEAD", timeout=2)
            for output in (f"nested/\n{revision}\n", "\nunknown\n", ""):
                git.return_value.stdout = output
                self.assertIsNone(updates.installed_revision())
            git.side_effect = FileNotFoundError
            self.assertIsNone(updates.installed_revision())

    def test_apply_refuses_dirty_tree_and_feature_branch(self):
        with patch.object(updates, "status", return_value={"branch": "main", "dirty": True}):
            with self.assertRaisesRegex(RuntimeError, "cambios locales"):
                updates.apply("a" * 40)
        with patch.object(updates, "status", return_value={"branch": "phase", "dirty": False}):
            with self.assertRaisesRegex(RuntimeError, "solo se aplican desde main"):
                updates.apply("a" * 40)

    def test_apply_only_fetches_current_remote_main_sha(self):
        data = {"branch": "main", "dirty": False, "approved_main_revision": "b" * 40}
        with patch.object(updates, "status", return_value=data), patch.object(updates, "git") as git:
            with self.assertRaisesRegex(RuntimeError, "no coincide"):
                updates.apply("a" * 40)
            git.assert_not_called()

    def test_revision_must_be_full_commit_hash(self):
        with self.assertRaises(ValueError):
            updates.apply("main")

    def test_approved_update_is_fast_forward_and_preserves_ignored_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bare, seed, clone = root / "remote.git", root / "seed", root / "checkout"
            subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
            seed.mkdir(); subprocess.run(["git", "init", "-b", "main"], cwd=seed, check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=seed, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=seed, check=True)
            (seed / ".gitignore").write_text("data/\n")
            (seed / "version.txt").write_text("one")
            subprocess.run(["git", "add", ".gitignore", "version.txt"], cwd=seed, check=True)
            subprocess.run(["git", "commit", "-m", "one"], cwd=seed, check=True, capture_output=True)
            subprocess.run(["git", "remote", "add", "origin", str(bare)], cwd=seed, check=True)
            subprocess.run(["git", "push", "-u", "origin", "main"], cwd=seed, check=True, capture_output=True)
            subprocess.run(["git", "clone", "--branch", "main", str(bare), str(clone)], check=True, capture_output=True)
            subprocess.run(["git", "config", "user.email", "test@example.invalid"], cwd=clone, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=clone, check=True)
            (clone / "data").mkdir(); (clone / "data" / "settings.json").write_text("user-local")
            (seed / "version.txt").write_text("two")
            subprocess.run(["git", "commit", "-am", "two"], cwd=seed, check=True, capture_output=True)
            subprocess.run(["git", "push", "origin", "main"], cwd=seed, check=True, capture_output=True)
            revision = subprocess.run(["git", "rev-parse", "HEAD"], cwd=seed, text=True, capture_output=True, check=True).stdout.strip()
            with patch.object(updates, "ROOT", clone):
                self.assertTrue(updates.status()["update_available"])
                self.assertEqual(updates.apply(revision), revision)
            self.assertEqual((clone / "version.txt").read_text(), "two")
            self.assertEqual((clone / "data" / "settings.json").read_text(), "user-local")


if __name__ == "__main__": unittest.main()
