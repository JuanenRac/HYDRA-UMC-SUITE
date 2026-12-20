# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""Tests for the profile path check of tools/extra_checks.py."""
import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("hydra_extra_checks_profile", ROOT / "tools" / "extra_checks.py")
extra = importlib.util.module_from_spec(spec)
sys.modules["hydra_extra_checks_profile"] = extra
spec.loader.exec_module(extra)

DRIVE = "C" + ":"


class ProfilePathTests(unittest.TestCase):
    def _repo(self, files):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        subprocess.run(("git", "init", "-q"), cwd=root, check=True)
        for name, text in files.items():
            (root / name).write_text(text, encoding="utf-8")
        subprocess.run(("git", "add", "-A"), cwd=root, check=True)
        return root

    def test_a_profile_path_is_found_in_any_versioned_text_file(self):
        root = self._repo({
            "a.lock": f"    #   -c {DRIVE}/Users/maria/AppData/Local/Temp/c.txt\n",
            "b.spec": f"datas=[('{DRIVE}\\\\Users\\\\maria\\\\x', 'y')]\n",
            "c.md": "see /mnt/" + "c/Users/maria/work\n",
            "ok.md": f"{DRIVE}\\Users\\x\\Temp and <workspace-root> and {DRIVE}/Users/%USERNAME%/z\n",
        })
        self.assertEqual(sorted(hit.split(":")[0] for hit in extra.profile_path_hits(root)), ["a.lock", "b.spec", "c.md"])

    def test_placeholders_and_clean_files_pass(self):
        root = self._repo({"README.md": "Use <workspace-root>/tool and ./tools/run.py.\n"})
        self.assertEqual(extra.profile_path_hits(root), [])

    def test_this_repository_is_clean(self):
        self.assertEqual(extra.profile_path_hits(ROOT), [])


if __name__ == "__main__":
    unittest.main()
