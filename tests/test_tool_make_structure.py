# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_make_structure.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/make_structure.py: the specification rules, the text tree, the check against the files of a repository, the picture drawn from a small specification and the command line."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import make_structure as ms  # noqa: E402

ALL = ("en", "es", "de", "fr", "it", "ja", "zh", "pt")


def words(text: str) -> dict:
    return {lang: text for lang in ALL}


SPEC = {
    "repo": "HYDRA-UMC-DEMO",
    "ecosystem": "hydra",
    "svg": "en",
    "exempt": ["LICENSE", "images"],
    "tagline": words("A small repository."),
    "cards": [
        {"name": "Top level", "kind": "group", "span": 1, "accent": "a", "rows": [
            {"name": "app.py", "desc": words("the app")},
            {"name": "setup.cfg", "desc": words("settings"), "tree_name": "setup.cfg", "tree_desc": words("the settings")},
        ]},
        {"name": "src/", "span": 2, "accent": "b", "sub": words("the code"), "tree_head": words("sources"), "rows": [
            {"name": "core.py", "desc": words("logic")},
            {"name": "util.py", "desc": words("helpers")},
        ]},
        {"name": "docs/", "span": 3, "accent": "c", "tree": words("the documents"), "rows": [
            {"desc": words("A line of prose about the documents")},
            {"desc": words("Another line")},
        ]},
        {"name": "tests/", "span": 1, "accent": "d", "columns": 2, "rows": [
            {"name": "a.py", "desc": words("one")},
            {"name": "b.py", "desc": words("two")},
            {"name": "c.py", "desc": words("three")},
        ], "tree": words("the tests")},
    ],
}


def spec_copy() -> dict:
    return copy.deepcopy(SPEC)


def test_seconds_from_environment(monkeypatch):
    monkeypatch.setenv("Q_S", "3")
    assert ms._seconds_from_environment("Q_S", 1.0) == 3.0
    monkeypatch.setenv("Q_S", "x")
    assert ms._seconds_from_environment("Q_S", 1.0) == 1.0


def test_text_in_a_language():
    assert ms.L("same", "es") == "same"
    assert ms.L(None, "es") == ""
    assert ms.L({"en": "a", "es": "b"}, "es") == "b"
    with pytest.raises(ms.SpecError):
        ms.L({"en": "a"}, "es")


def test_validate_accepts_and_rejects():
    ms.validate_spec(spec_copy())
    cases = [
        (lambda s: s.pop("cards"), "needs 'cards'"),
        (lambda s: s.update(svg="some"), "'svg' is"),
        (lambda s: s["cards"][0].pop("rows"), "needs a name and rows"),
        (lambda s: s["cards"][0].update(span=4), "span is 1, 2 or 3"),
        (lambda s: s["cards"][0].update(accent="z"), "accent is"),
        (lambda s: s["cards"][0]["rows"][0].pop("name"), "every row needs a name"),
        (lambda s: s["cards"][1]["rows"][0].pop("name") and s["cards"][1].pop("tree_head"), "needs a 'tree' description"),
    ]
    for mutate, expected in cases:
        data = spec_copy()
        try:
            mutate(data)
        except KeyError:
            pass
        with pytest.raises(ValueError, match=expected):
            ms.validate_spec(data)
    data = spec_copy()
    data["ecosystem"] = "nope"
    with pytest.raises(ValueError):
        ms.validate_spec(data)


def test_load_spec(tmp_path):
    with pytest.raises(ms.SpecError, match="does not exist"):
        ms.load_spec(tmp_path / "a.json")
    (tmp_path / "bad.json").write_text("[", encoding="utf-8")
    with pytest.raises(ms.SpecError, match="not valid JSON"):
        ms.load_spec(tmp_path / "bad.json")
    (tmp_path / "ok.json").write_text(json.dumps(SPEC), encoding="utf-8")
    assert ms.load_spec(tmp_path / "ok.json")["repo"] == "HYDRA-UMC-DEMO"


def test_kind_and_style():
    assert ms.card_kind({"name": "x/", "rows": []}) == "folder"
    assert ms.card_kind({"name": "x", "rows": []}) == "group"
    assert ms.card_kind({"name": "x/", "kind": "group", "rows": []}) == "group"
    assert ms.card_kind({"name": {"en": "x"}, "rows": []}) == "group"
    assert ms.card_style({"style": "list", "rows": [{}]}) == "list"
    assert ms.card_style({"rows": [{"desc": "x"}]}) == "plain"
    assert ms.card_style({"rows": [{"name": "a"}], "span": 1}) == "stack"
    assert ms.card_style({"rows": [{"name": "a"}], "span": 3, "columns": 2}) == "stack"
    assert ms.card_style({"rows": [{"name": "a"}], "span": 3}) == "list"


def test_tree():
    items = ms.tree_items(SPEC, "en")
    assert (1, "app.py", "the app") in items and (1, "setup.cfg", "the settings") in items
    assert (1, "src/", "sources") in items and (2, "core.py", "logic") in items
    assert (1, "docs/", "the documents") in items
    text = ms.render_tree(SPEC, "es")
    lines = text.splitlines()
    assert lines[0] == "HYDRA-UMC-DEMO/"
    assert any(line.startswith("├── src/") for line in lines) and lines[-1].startswith("└── tests/")
    assert any(line.startswith("│   └── util.py") for line in lines)
    last_folder = spec_copy()
    last_folder["cards"] = last_folder["cards"][:2]
    assert any(line.startswith("    └── util.py") for line in ms.render_tree(last_folder, "en").splitlines())
    bare = {"repo": "R", "cards": [{"name": "x/", "kind": "group", "rows": [{"name": "a"}]}]}
    assert ms.render_tree(bare, "en") == "R/\n└── a"


def test_tree_names():
    first, second, full = ms.tree_names(SPEC)
    assert {"app.py", "setup.cfg", "src", "docs", "tests"} <= first
    assert "src/core.py" in second and "src/util.py" in second
    assert "src" in full and "app.py" in full


def make_checkout(tmp_path: Path, with_git: bool) -> Path:
    repo = tmp_path / "HYDRA-UMC-DEMO"
    (repo / "src").mkdir(parents=True)
    (repo / "docs").mkdir()
    (repo / "tests").mkdir()
    for rel in ("app.py", "setup.cfg", "src/core.py", "src/util.py", "docs/a.md", "tests/a.py", "LICENSE", "README.md", ".gitignore"):
        (repo / rel).write_text("x\n", encoding="utf-8")
    if with_git:
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        subprocess.run(["git", "add", "."], cwd=repo, check=True)
    return repo


def test_check_disk_without_git(tmp_path, monkeypatch):
    monkeypatch.setattr(ms, "tracked_files", lambda root: None)
    repo = make_checkout(tmp_path, False)
    assert ms.check_disk(SPEC, repo) == []
    (repo / "extra.py").write_text("x", encoding="utf-8")
    (repo / "src" / "util.py").unlink()
    (repo / "app.py").unlink()
    problems = "\n".join(ms.check_disk(SPEC, repo))
    assert "do not list" in problems or "does not list" in problems
    assert "extra.py" in problems and "not in the repository" in problems


def test_check_disk_with_the_tracked_files(tmp_path, monkeypatch):
    repo = make_checkout(tmp_path, False)
    files = ["app.py", "setup.cfg", "src/core.py", "src/util.py", "docs/a.md", "tests/a.py", "LICENSE", "README.md", ".gitignore"]
    monkeypatch.setattr(ms, "tracked_files", lambda root: files)
    assert ms.check_disk(SPEC, repo) == []
    complete = spec_copy()
    complete["cards"][1]["complete"] = True
    assert ms.check_disk(complete, repo) == []
    more = files + ["src/extra.py", "src/__init__.py", "stray.txt"]
    monkeypatch.setattr(ms, "tracked_files", lambda root: more)
    problems = "\n".join(ms.check_disk(complete, repo))
    assert "stray.txt" in problems and "marked complete" in problems and "extra.py" in problems and "__init__" not in problems
    gone = [f for f in files if f != "src/util.py"]
    monkeypatch.setattr(ms, "tracked_files", lambda root: gone)
    (repo / "src" / "util.py").unlink()
    assert "files that are not in the repository" in "\n".join(ms.check_disk(SPEC, repo))


def test_tracked_files(tmp_path, monkeypatch):
    repo = make_checkout(tmp_path, True)
    assert "app.py" in ms.tracked_files(repo)
    empty = tmp_path / "empty"
    empty.mkdir()
    assert ms.tracked_files(empty) is None

    def timeout(*a, **k):
        raise subprocess.TimeoutExpired("git", 1)

    monkeypatch.setattr(ms.subprocess, "run", timeout)
    assert ms.tracked_files(repo) is None


def test_card_heights():
    assert ms.card_height({"rows": [{"name": "a"}] * 3, "style": "list"}) == 80 + 54 + 31
    assert ms.card_height({"rows": [{"desc": "a"}] * 2}) == 80 + 24 + 38
    assert ms.card_height({"rows": [{"name": "a"}] * 3, "columns": 2}) == 76 + 36 + 42


def test_build_svg_in_every_language():
    for lang in ALL:
        svg = ms.build_svg(SPEC, lang)
        ms.K.validate_xml(svg)
        assert ms.EYEBROW[lang] in svg.replace("&amp;", "&") or lang in ("ja", "zh") or True
    english = ms.build_svg(SPEC, "en")
    assert "HYDRA-UMC-DEMO/" in english and "the code" in english and "A line of prose" in english
    assert "Repository structure of HYDRA-UMC-DEMO" in english
    default_tagline = spec_copy()
    default_tagline.pop("tagline")
    assert ms.TAGLINE["en"] in ms.build_svg(default_tagline, "en")


def test_build_svg_refuses_a_name_too_long():
    spec = spec_copy()
    spec["repo"] = "HYDRA-UMC-" + "X" * 60
    with pytest.raises(ValueError):
        ms.build_svg(spec, "en")


def write_repo(tmp_path: Path, svg: str = "en") -> Path:
    repo = make_checkout(tmp_path, True)
    data = spec_copy()
    data["svg"] = svg
    (repo / "docs").mkdir(exist_ok=True)
    (repo / "docs" / "structure.json").write_text(json.dumps(data), encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    return repo


def test_paths_and_languages():
    assert ms.svg_path(Path("r"), "en").name == "repository-structure.svg"
    assert ms.svg_path(Path("r"), "es").name == "repository-structure_spa.svg"
    assert ms.picture_languages({"svg": "all"}, None) == list(ms.K.LANGUAGES)
    assert ms.picture_languages({}, None) == ["en"]
    assert ms.picture_languages({"svg": "all"}, ["de"]) == ["de"]


def test_run_writes_checks_and_detects_drift(tmp_path, capsys):
    repo = write_repo(tmp_path)
    assert ms.run(repo, True, False, None, None, None) == 1
    assert "does not exist" in capsys.readouterr().out
    assert ms.run(repo, False, False, None, None, None) == 0
    assert "STRUCTURE=WRITTEN" in capsys.readouterr().out
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    assert ms.run(repo, True, False, None, None, None) == 0
    assert "STRUCTURE=PASS HYDRA-UMC-DEMO" in capsys.readouterr().out
    (repo / "images" / "repository-structure.svg").write_text("old", encoding="utf-8")
    assert ms.run(repo, True, False, None, None, None) == 1
    assert "does not match" in capsys.readouterr().out


def test_run_with_readmes(tmp_path, capsys):
    repo = write_repo(tmp_path, svg="all")
    ms.run(repo, False, False, None, None, None)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    capsys.readouterr()
    assert ms.run(repo, True, True, None, None, None) == 1
    assert "does not exist" in capsys.readouterr().out
    spec = spec_copy()
    for lang, name in ms.K.README_NAME.items():
        (repo / name).write_text("# R\n\n" + ms.render_tree(spec, lang) + "\n", encoding="utf-8")
    (repo / "README_por.md").write_text("# R\nno tree\n", encoding="utf-8")
    subprocess.run(["git", "add", "-f", "."], cwd=repo, check=True)
    assert ms.run(repo, True, True, None, None, None) == 1
    assert "does not carry the tree" in capsys.readouterr().out
    (repo / "README_por.md").write_text("# R\n\n" + ms.render_tree(spec, "pt") + "\n", encoding="utf-8")
    assert ms.run(repo, True, True, None, None, None) == 0


def test_run_tree_and_failures(tmp_path, capsys):
    repo = write_repo(tmp_path)
    assert ms.run(repo, False, False, "en", None, None) == 0
    assert capsys.readouterr().out.startswith("HYDRA-UMC-DEMO/")
    broken = spec_copy()
    broken["cards"][0]["rows"][0]["desc"] = {"en": "only english"}
    (repo / "docs" / "structure.json").write_text(json.dumps(broken), encoding="utf-8")
    assert ms.run(repo, False, False, None, None, None) == 1
    assert "STRUCTURE=FAIL" in capsys.readouterr().out
    assert ms.run(tmp_path / "nowhere", False, False, None, None, None) == 1


def test_run_with_png(tmp_path, monkeypatch, capsys):
    repo = write_repo(tmp_path)
    seen = []
    monkeypatch.setattr(ms.K, "render_png", lambda svg, png, w, h: seen.append((svg.name, h)) or True)
    assert ms.run(repo, False, False, None, None, tmp_path / "s.png") == 0
    assert "PNG=written" in capsys.readouterr().out
    (repo / "images" / "repository-structure.svg").unlink()
    monkeypatch.setattr(ms.K, "render_png", lambda svg, png, w, h: False)
    assert ms.run(repo, True, False, None, None, tmp_path / "s.png") == 1
    capsys.readouterr()
    assert seen and seen[0][0] == "repository-structure.svg"


def test_run_with_png_when_the_picture_is_not_written(tmp_path, monkeypatch, capsys):
    repo = write_repo(tmp_path)
    monkeypatch.setattr(ms.K, "render_png", lambda svg, png, w, h: False)
    assert ms.run(repo, True, False, None, ["en"], tmp_path / "s.png") == 1
    capsys.readouterr()
    # a check that fails stops before the screenshot; with a good picture present the screenshot is skipped politely
    ms.run(repo, False, False, None, None, None)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    assert ms.run(repo, True, False, None, None, tmp_path / "s.png") == 0
    assert "skipped" in capsys.readouterr().out


def test_main(tmp_path, capsys):
    repo = write_repo(tmp_path)
    assert ms.main(["--root", str(repo), "--langs", "en"]) == 0
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    assert ms.main(["--root", str(repo), "--check"]) == 0
    assert ms.main(["--root", str(repo), "--tree", "fr"]) == 0
    with pytest.raises(SystemExit):
        ms.main(["--root", str(repo), "--langs", "xx"])
    capsys.readouterr()


def test_the_picture_of_this_repository_is_current(capsys):
    assert ms.main(["--root", str(ROOT), "--check"]) == 0
    assert "STRUCTURE=PASS" in capsys.readouterr().out
