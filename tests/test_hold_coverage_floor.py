# =============================================================================
# HYDRA-UMC-SUITE - tests/test_hold_coverage_floor.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The comparison of the coverage with its floor: the percentages of a coverage.py report and what falls under the floor."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import hold_coverage_floor as gate  # noqa: E402

REPORT = {"totals": {"covered_lines": 90, "num_statements": 100, "covered_branches": 30, "num_branches": 40}}


def test_the_percentages_come_from_the_totals() -> None:
    assert gate.measures(REPORT) == (90.0, 75.0)


def test_an_empty_report_does_not_divide_by_zero() -> None:
    empty = {"totals": {"covered_lines": 0, "num_statements": 0, "covered_branches": 0, "num_branches": 0}}
    assert gate.measures(empty) == (0.0, 0.0)


def test_a_figure_under_its_floor_is_named() -> None:
    assert gate.below_floor(90.0, 75.0, {"lines": 90.0, "branches": 75.0}) == []
    problems = gate.below_floor(89.9, 74.0, {"lines": 90.0, "branches": 75.0})
    assert len(problems) == 2 and "lines" in problems[0] and "branches" in problems[1]


def test_the_command_line_fails_under_the_floor_and_passes_on_it(tmp_path: Path) -> None:
    report = tmp_path / "coverage.json"
    report.write_text(json.dumps(REPORT), encoding="utf-8")
    floor = tmp_path / "floor.json"
    floor.write_text(json.dumps({"lines": 90, "branches": 75}), encoding="utf-8")
    assert gate.main(["x", str(report), str(floor)]) == 0
    floor.write_text(json.dumps({"lines": 91, "branches": 75}), encoding="utf-8")
    assert gate.main(["x", str(report), str(floor)]) == 1
    assert gate.main(["x"]) == 2
