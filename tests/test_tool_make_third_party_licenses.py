# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_make_third_party_licenses.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/make_third_party_licenses.py: the list holds every requirement, and a missing one stops the run."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_third_party_licenses as licenses  # noqa: E402


def test_markers_and_versions_are_read():
    text = "a==1.0\nb>=2 ; sys_platform == \"win32\"\n# c\n\nd[extra]==3\n"
    assert licenses.requirements(text, "linux") == ["a", "d"]
    assert licenses.requirements(text, "win32") == ["a", "b", "d"]


def test_every_production_requirement_is_in_the_list(tmp_path):
    out = tmp_path / "list.txt"
    assert licenses.main(["--out", str(out)]) == 0
    report = out.read_text(encoding="utf-8").lower().replace("_", "-")
    for name in licenses.requirements((ROOT / "requirements.txt").read_text(encoding="utf-8")):
        assert f"\n{name.lower().replace('_', '-')} " in report, name


def test_a_missing_requirement_stops_the_run(tmp_path):
    listed = tmp_path / "requirements.txt"
    listed.write_text("this-library-is-not-installed==1\n", encoding="utf-8")
    assert licenses.main(["--requirements", str(listed), "--out", str(tmp_path / "x")]) == 1
    assert not (tmp_path / "x").exists()


def test_the_packages_carry_the_list():
    flow = (ROOT / ".github" / "workflows" / "exe-build.yml").read_text(encoding="utf-8")
    assert "make_third_party_licenses.py" in flow and "THIRD_PARTY_LICENSES.txt" in flow
