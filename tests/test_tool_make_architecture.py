# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_make_architecture.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/make_architecture.py: the specification rules, the layout and arrows, the picture drawn from a small specification, the check of the code it points to and the command line."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_architecture as ma  # noqa: E402

SPEC = {
    "repo": "HYDRA-UMC-DEMO",
    "ecosystem": "hydra",
    "tagline": "A small repository.",
    "description": "A demo & its <picture>.",
    "footer": "Footer text",
    "columns": ["USERS"],
    "legend": {"tested": "tested here"},
    "nodes": [
        {"id": "u", "column": 0, "level": "tested", "title": "Operator", "lines": ["window", ["shortcuts", "warn"]], "code": ["app.py::run"]},
        {"id": "u2", "column": 0, "level": "external", "title": "Other", "lines": ["x"]},
        {"id": "a", "column": 1, "level": "tested", "title": "Core", "lines": ["logic"]},
        {"id": "b", "column": 1, "level": "contract", "title": "Contract", "lines": ["signed", ["ok line", "ok"]]},
        {"id": "c", "column": 1, "level": "config", "title": "Config"},
        {"id": "d", "column": 1, "level": "untested", "title": "Boards", "lines": ["no board", ["bad", "bad"]]},
        {"id": "s", "column": 2, "level": "untested", "title": "Server", "lines": ["one or many"]},
        {"id": "k", "column": 2, "level": "config", "title": "Keyring", "lines": ["secret store"]},
    ],
    "edges": [
        {"from": "u", "to": "a", "label": "uses"},
        {"from": "u2", "to": "a"},
        {"from": "a", "to": "s", "label": "sends", "level": "contract"},
        {"from": "a", "to": "k"},
        {"from": "a", "to": "b"},
        {"from": "a", "to": "c"},
        {"from": "b", "to": "d"},
    ],
}


def spec_with(**changes) -> dict:
    data = copy.deepcopy(SPEC)
    data.update(changes)
    return data


def test_validate_accepts_the_example():
    ma.validate_spec(copy.deepcopy(SPEC))


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda s: s.pop("repo"), "needs 'repo'"),
        (lambda s: s.update(ecosystem="nope"), "unknown ecosystem"),
        (lambda s: s.update(nodes=[]), "needs 'nodes'"),
        (lambda s: s.update(nodes=s["nodes"] * 2), "between 1 and 12"),
        (lambda s: s["nodes"][0].pop("title"), "missing 'title'"),
        (lambda s: s["nodes"].append(dict(s["nodes"][0])), "duplicate node id"),
        (lambda s: s["nodes"][0].update(column=5), "column must be"),
        (lambda s: s["nodes"][0].update(level="odd"), "level must be one of"),
        (lambda s: s["nodes"][0].update(lines=[["x", "loud"]]), "tone 'loud'"),
        (lambda s: s.update(nodes=[n for n in s["nodes"] if n["column"] != 1], edges=[]), "column 1"),
        (lambda s: s["edges"].append({"from": "zz", "to": "a"}), "'from' is not a node id"),
        (lambda s: s["edges"].append({"from": "u", "to": "s"}), "joins the two outer columns"),
        (lambda s: s["edges"].append({"from": "a", "to": "b", "level": "odd"}), "unknown level"),
    ],
)
def test_validate_rejects(mutate, expected):
    data = copy.deepcopy(SPEC)
    mutate(data)
    with pytest.raises(ValueError, match=expected):
        ma.validate_spec(data)


def test_load_spec(tmp_path):
    with pytest.raises(ma.SpecError, match="does not exist"):
        ma.load_spec(tmp_path / "none.json")
    bad = tmp_path / "bad.json"
    bad.write_text("{", encoding="utf-8")
    with pytest.raises(ma.SpecError, match="not valid JSON"):
        ma.load_spec(bad)
    good = tmp_path / "good.json"
    good.write_text(json.dumps(SPEC), encoding="utf-8")
    assert ma.load_spec(good)["repo"] == "HYDRA-UMC-DEMO"


def test_digest_is_stable_and_sensitive():
    assert ma.spec_digest(SPEC) == ma.spec_digest(copy.deepcopy(SPEC))
    assert ma.spec_digest(SPEC) != ma.spec_digest(spec_with(footer="other"))
    assert len(ma.spec_digest(SPEC)) == 16


def test_styles_lines_and_heights():
    pal = ma.K.palette("hydra")
    for level in ma.LEVELS:
        assert {"stroke", "title", "sw", "dash"} <= set(ma.level_style(level, pal))
    for tone in ma.TONES:
        assert ma.tone_color(tone, pal).startswith("#")
    assert ma.node_lines({"lines": ["a", "b", ["c", "ok"]]}) == [("a", "primary"), ("b", "muted"), ("c", "ok")]
    assert ma.node_lines({}) == []
    assert ma.node_height({}) == 72
    assert ma.node_height({"lines": ["a", "b"]}) == 90
    assert ma.node_height({"level": "untested"}) == 84


def test_layout_places_the_columns():
    lay = ma.layout(copy.deepcopy(SPEC))
    assert lay["present"] == {0, 2}
    boxes = lay["boxes"]
    assert boxes["u"]["x"] == ma.MARGIN and boxes["s"]["x"] == ma.W - ma.MARGIN - ma.SIDE_W
    assert boxes["u2"]["y"] > boxes["u"]["y"]
    assert boxes["a"]["sub"] == 0 and boxes["b"]["sub"] == 1 and boxes["c"]["row"] == 1
    only_inner = copy.deepcopy(SPEC)
    only_inner["nodes"] = [n for n in SPEC["nodes"] if n["column"] == 1][:1]
    only_inner["edges"] = []
    assert ma.layout(only_inner)["present"] == set()


def test_layout_refuses_a_column_that_is_too_tall():
    tall = copy.deepcopy(SPEC)
    tall["nodes"] = [{"id": f"s{i}", "column": 2, "title": "T", "lines": ["a", "b", "c", "d"]} for i in range(8)] + [n for n in SPEC["nodes"] if n["column"] == 1]
    tall["edges"] = []
    with pytest.raises(ma.SpecError, match="too tall"):
        ma.layout(tall)
    big = copy.deepcopy(SPEC)
    big["nodes"] = [{"id": f"i{i}", "column": 1, "title": "T", "lines": ["a", "b", "c", "d", "e", "f", "g"]} for i in range(10)]
    big["edges"] = []
    with pytest.raises(ma.SpecError, match="repository column is too tall"):
        ma.layout(big)


def test_edge_geometry_joins_neighbours_only():
    spec = copy.deepcopy(SPEC)
    geo = ma.edge_geometry(spec, ma.layout(spec))
    assert len(geo) == len(spec["edges"])
    assert any(" H" in g["d"] for g in geo) and any(" V" in g["d"] for g in geo) and any(" C" in g["d"] for g in geo)
    far = copy.deepcopy(SPEC)
    far["edges"] = [{"from": "a", "to": "d"}]
    with pytest.raises(ma.SpecError, match="next to each other"):
        ma.edge_geometry(far, ma.layout(far))


def test_build_svg_is_valid_and_complete():
    svg = ma.build_svg(copy.deepcopy(SPEC))
    ma.K.validate_xml(svg)
    assert "HYDRA-UMC-DEMO architecture" in svg and "&amp;" in svg and "&lt;picture&gt;" in svg
    assert "Footer text" in svg and "tested here" in svg and "uses" in svg and "stroke-dashoffset" in svg
    assert ma.build_svg(copy.deepcopy(SPEC)) == svg


def test_build_svg_legend_wraps_and_labels_must_fit():
    spec = copy.deepcopy(SPEC)
    spec["legend"] = {level: "a rather long legend sentence for " + level for level in ma.LEVELS}
    spec["nodes"].append({"id": "x", "column": 1, "level": "external", "title": "Ext"})
    ma.K.validate_xml(ma.build_svg(spec))
    spec["edges"][0]["label"] = "a label that is far too long for the gap between the columns"
    with pytest.raises(ma.SpecError, match="edge label"):
        ma.build_svg(spec)


def test_code_refs(tmp_path):
    (tmp_path / "app.py").write_text("def run(): pass\n", encoding="utf-8")
    (tmp_path / "pkg").mkdir()
    spec = copy.deepcopy(SPEC)
    assert ma.check_code_refs(spec, tmp_path) == []
    spec["nodes"][0]["code"] = ["app.py::missing", "gone.py", "pkg::thing", "pkg", "app.py"]
    problems = "\n".join(ma.check_code_refs(spec, tmp_path))
    assert "no longer contains 'missing'" in problems and "does not exist" in problems and "is a folder" in problems


def make_repo(tmp_path: Path) -> Path:
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "architecture.json").write_text(json.dumps(SPEC), encoding="utf-8")
    (tmp_path / "app.py").write_text("def run(): pass\n", encoding="utf-8")
    return tmp_path


def test_run_writes_then_checks(tmp_path, capsys):
    repo = make_repo(tmp_path)
    assert ma.run(repo, check=True, png=None) == 1
    assert "does not exist" in capsys.readouterr().out
    assert ma.run(repo, check=False, png=None) == 0
    assert "ARCHITECTURE=WRITTEN" in capsys.readouterr().out
    assert ma.run(repo, check=True, png=None) == 0
    assert "ARCHITECTURE=PASS HYDRA-UMC-DEMO (8 boxes)" in capsys.readouterr().out
    (repo / "images" / "architecture.svg").write_text("old", encoding="utf-8")
    assert ma.run(repo, check=True, png=None) == 1
    assert "does not match" in capsys.readouterr().out
    (repo / "app.py").write_text("nothing", encoding="utf-8")
    ma.run(repo, check=False, png=None)
    assert ma.run(repo, check=True, png=None) == 1
    assert "no longer contains" in capsys.readouterr().out


def test_run_reports_a_bad_specification(tmp_path, capsys):
    assert ma.run(tmp_path, check=False, png=None) == 1
    assert "ARCHITECTURE=FAIL" in capsys.readouterr().out


def test_run_with_png(tmp_path, monkeypatch, capsys):
    repo = make_repo(tmp_path)
    monkeypatch.setattr(ma.K, "render_png", lambda svg, png, w, h: True)
    assert ma.run(repo, check=False, png=tmp_path / "shot.png") == 0
    assert "PNG=written" in capsys.readouterr().out
    monkeypatch.setattr(ma.K, "render_png", lambda svg, png, w, h: False)
    (repo / "images" / "architecture.svg").unlink()
    assert ma.run(repo, check=True, png=tmp_path / "shot.png") == 1
    capsys.readouterr()
    shot = {}
    monkeypatch.setattr(ma.K, "render_png", lambda svg, png, w, h: shot.update(svg=svg) or False)
    assert ma.run(repo, check=False, png=tmp_path / "shot.png") == 0
    assert "skipped" in capsys.readouterr().out
    assert Path(ma._tmp_svg("<svg/>")).read_text(encoding="utf-8") == "<svg/>"


def test_main(tmp_path, capsys):
    repo = make_repo(tmp_path)
    assert ma.main(["--root", str(repo)]) == 0
    assert ma.main(["--root", str(repo), "--check"]) == 0
    assert "PASS" in capsys.readouterr().out


def test_the_picture_of_this_repository_is_current(capsys):
    assert ma.main(["--root", str(ROOT), "--check"]) == 0
    assert "ARCHITECTURE=PASS" in capsys.readouterr().out
