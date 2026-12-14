import importlib.util
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/package-release.py"
spec = importlib.util.spec_from_file_location("package_release", SCRIPT)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


class SourceArchiveTests(unittest.TestCase):
    def test_only_tracked_allowlisted_files_are_archived(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            src = root / "sources"
            src.mkdir()
            (root / ".gitignore").write_text("*.local\n")
            for name in ("input.txt", "notes.txt", "signing.local"):
                (src / name).write_text(name)
            # SECURITY-REVIEW: fixed git arguments in a temporary test repo.
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            subprocess.run(
                ["git", "add", ".gitignore", "sources/input.txt"], cwd=root, check=True
            )
            with patch.object(packager, "REPO_ROOT", root), patch.object(
                packager, "SOURCE_PATHS", ("sources",)
            ):
                archive = root / "source.tar.gz"
                packager.write_source_archive(archive)
                with tarfile.open(archive) as tar:
                    self.assertEqual(
                        tar.getnames(), ["t440w-android-v0.1.0/sources/input.txt"]
                    )
                # A stale index entry must not silently produce a partial bundle.
                (src / "input.txt").unlink()
                with self.assertRaisesRegex(SystemExit, "sources/input.txt"):
                    packager.write_source_archive(archive)
