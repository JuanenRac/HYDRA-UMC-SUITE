# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_lessons_lint.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/lessons_lint.py on small repositories made in a temporary folder: each rule, the settings, the baseline and the command line."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import lessons_lint as ll  # noqa: E402


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def rules_of(result: dict) -> list[str]:
    return [f["rule"] for f in result["findings"]]


def test_subprocess_calls_need_a_timeout(tmp_path: Path) -> None:
    write(
        tmp_path / "run.py",
        "import subprocess\n"
        "import subprocess as sp\n"
        "from subprocess import call as c, Popen\n"
        "subprocess.run(['a'])\n"
        "subprocess.run(['a'], timeout=3)\n"
        "subprocess.check_output(['a'], **{})\n"
        "sp.check_call(['a'])\n"
        "subprocess.run(['a'])  # lessons: ok\n"
        "c(['b'])\n"
        "Popen(['c'])\n"
        "other.run(['d'])\n",
    )
    result = ll.lint_repo(tmp_path, ("subprocess-timeout",))
    lines = sorted(f["line"] for f in result["findings"])
    assert lines == [4, 7, 9]
    assert all(f["rule"] == "subprocess-timeout" and f["new"] for f in result["findings"])
    # a file that is not valid Python is passed over
    write(tmp_path / "broken.py", "def (:\n")
    assert len(ll.lint_repo(tmp_path, ("subprocess-timeout",))["findings"]) == 3


def make_catalogue(root: Path, languages=ll.LANGS, extra: dict | None = None) -> None:
    for lang in languages:
        data = {"title": "T", "menu": {"open": "O", "close": "C"}}
        if extra and lang in extra:
            data = extra[lang]
        write(root / "locales" / f"{lang}.json", json.dumps(data))


def test_visible_text_is_only_looked_for_where_there_is_a_catalogue(tmp_path: Path) -> None:
    write(
        tmp_path / "app.py",
        "import i18n\n"
        "import argparse\n"
        "print('Hello there my friend')\n"
        "print(i18n.t('hello'))\n"
        "print('KEY=value')\n"
        "print('Another sentence here')  # lessons: ok\n"
        "parser = argparse.ArgumentParser(description='Does a useful thing')\n"
        "parser.add_argument('--x', help=i18n.t('x'))\n"
        "raise SystemExit('Something went wrong badly')\n",
    )
    write(tmp_path / "plain.py", "print('Not catalogued sentence')\n")
    write(tmp_path / "tests" / "test_x.py", "import i18n\nprint('Test sentence here')\n")
    write(tmp_path / "test_other.py", "import i18n\nprint('Other sentence here')\n")
    # with no catalogue nothing is said
    assert "visible-text" not in rules_of(ll.lint_repo(tmp_path, ("visible-text",)))
    make_catalogue(tmp_path)
    result = ll.lint_repo(tmp_path, ("visible-text",))
    assert result["catalogs"] == ["locales"]
    found = sorted((f["file"], f["line"]) for f in result["findings"])
    assert found == [("app.py", 3), ("app.py", 7), ("app.py", 9)]
    assert "visible text outside the catalogue" in result["findings"][0]["message"]


def test_i18n_import_detection() -> None:
    import ast

    assert ll.imports_i18n(ast.parse("import i18n"))
    assert ll.imports_i18n(ast.parse("import app.i18n_tools"))
    assert ll.imports_i18n(ast.parse("from app.i18n import t"))
    assert ll.imports_i18n(ast.parse("from app import i18n_helper"))
    assert not ll.imports_i18n(ast.parse("import os\nfrom pathlib import Path"))


def test_coverage_floor_against_the_measure(tmp_path: Path) -> None:
    write(tmp_path / "pyproject.toml", "[tool.coverage.report]\nfail_under = 80\n")
    write(tmp_path / ".github" / "workflows" / "ci.yml", "run: pytest --fail-under=85.5\n")
    write(tmp_path / "tools" / "ci_validate.py", "CFG = {\"fail_under\": 70}\n")
    floor, where = ll.coverage_floor(tmp_path)
    assert floor == 85.5 and where is not None and where.name == "ci.yml"
    # no measure saved: only a note
    result = ll.lint_repo(tmp_path, ("coverage-floor",))
    assert result["findings"] == [] and "no measured coverage saved" in result["notes"][0]
    # from the command line
    result = ll.lint_repo(tmp_path, ("coverage-floor",), measured=80.0)
    assert rules_of(result) == ["coverage-floor"] and "higher than the last measured" in result["findings"][0]["message"]
    assert ll.lint_repo(tmp_path, ("coverage-floor",), measured=90.0)["findings"] == []
    # from the files that carry the measure
    write(tmp_path / ".lessons_coverage.json", json.dumps({"measured": 99}))
    assert ll.coverage_measured(tmp_path, None) == (99.0, ".lessons_coverage.json")
    write(tmp_path / ".lessons_coverage.json", "not json")
    write(tmp_path / "coverage.json", json.dumps({"totals": {"percent_covered": 60.5}}))
    assert ll.coverage_measured(tmp_path, None) == (60.5, "coverage.json")
    write(tmp_path / "coverage.json", "{}")
    write(tmp_path / "coverage.xml", '<coverage line-rate="0.915" branch-rate="0">')
    assert ll.coverage_measured(tmp_path, None) == (91.5, "coverage.xml")
    write(tmp_path / "coverage.xml", "<coverage>")
    assert ll.coverage_measured(tmp_path, None) == (None, None)
    assert ll.coverage_measured(tmp_path, 12.0) == (12.0, "--measured")
    # a repository without a floor has nothing to say
    assert ll.lint_coverage(tmp_path / "nothing", 50.0) == ([], None)


def test_language_catalogues_are_compared_with_english(tmp_path: Path) -> None:
    big = {"menu": {f"k{i}": "v" for i in range(8)}, "_optional": ["menu.k0"], "_note": "ignored"}
    make_catalogue(tmp_path, extra={"en": big, "es": {"menu": {f"k{i}": "v" for i in range(8)}}, "de": {"menu": {"k1": "v"}}})
    (tmp_path / "locales" / "fr.json").unlink()
    write(tmp_path / "locales" / "it.json", "{ nope")
    result = ll.lint_repo(tmp_path, ("lang-keys",))
    messages = {f["file"]: f["message"] for f in result["findings"]}
    assert "missing file for the language 'fr'" in messages["locales/fr.json"]
    assert messages["locales/it.json"] == "not valid JSON"
    assert "6 keys of en.json missing" in messages["locales/de.json"] and "(+1 more)" in messages["locales/de.json"]
    assert "locales/es.json" not in messages   # the optional key does not count
    # an English file that is not JSON
    write(tmp_path / "locales" / "en.json", "{")
    result = ll.lint_repo(tmp_path, ("lang-keys",))
    assert [f["message"] for f in result["findings"]] == ["en.json is not valid JSON"]


def test_catalogues_are_found_by_name_or_by_company(tmp_path: Path) -> None:
    write(tmp_path / "i18n" / "en.json", "{}")
    write(tmp_path / "data" / "en.json", "{}")
    write(tmp_path / "other" / "en.json", "{}")
    write(tmp_path / "other" / "es.json", "{}")
    write(tmp_path / "node_modules" / "i18n" / "en.json", "{}")
    found = sorted(c.relative_to(tmp_path).as_posix() for c in ll.find_catalogs(tmp_path))
    assert found == ["i18n", "other"]
    assert list(ll.flatten({"a": {"b": 1, "_c": 2}, "_d": 3, "e": [1]})) == ["a.b", "a._c", "e"]


def test_package_names_against_the_repository_name() -> None:
    assert ll.is_own_package("URTC-GATEWAY", "urtc_gateway")
    assert ll.is_own_package("URTC-GATEWAY", "gateway")
    assert not ll.is_own_package("URTC-FLASHER", "urtc_can")
    assert ll.is_own_package("HYDRA-UMC-SUITE", "hydra_suite")


def test_versions_that_do_not_agree_are_found(tmp_path: Path) -> None:
    repo = tmp_path / "ARMOR-DEMO"
    repo.mkdir()
    write(repo / "demo.project.json", json.dumps({"version": "0.8.3.0"}))
    write(repo / "pyproject.toml", '[project]\nname = "demo"\nversion = "0.8.3"\n[tool.other]\nversion = "9.9.9"\n')
    write(repo / "Cargo.toml", '[package]\nname = "demo"\nversion = "0.8.3"\n[dependencies]\nx = { version = "1.0.0" }\n')
    write(repo / "package.json", json.dumps({"version": "0.8.3"}))
    write(repo / "armor_demo" / "__init__.py", '__version__ = "0.8.3"\n')
    write(repo / "armor_other_lib" / "__init__.py", '__version__ = "5.0.0"\n')
    write(repo / "README.md", "# Demo\n\n| Version | `0.8.3` |\n|---|---|\n![v](https://img.shields.io/badge/Version-0.8.3-blue)\n")
    assert ll.lint_versions(repo) == []
    found = ll.versions_found(repo)
    assert {src for src, _, _ in found} >= {"demo.project.json", "pyproject.toml", "Cargo.toml", "package.json", "armor_demo/__init__.py", "README.md (table)", "README.md (badge)"}
    # a README that says another version
    write(repo / "README_spa.md", "| Versión | 0.7.0 |\n")
    result = ll.lint_versions(repo)
    assert len(result) == 1 and result[0]["rule"] == "version-mismatch" and "2 different versions" in result[0]["message"] and "0.7.0: README_spa.md (table)" in result[0]["message"]
    # damaged files are passed over
    write(repo / "demo.project.json", "{")
    write(repo / "package.json", "{")
    assert ll.versions_found(repo)


def test_the_settings_the_baseline_and_the_orders_of_the_command_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(tmp_path / "run.py", "import subprocess\nsubprocess.run(['a'])\nsubprocess.run(['b'])\n")
    write(tmp_path / "vendor" / "gen.py", "import subprocess\nsubprocess.run(['x'])\n")
    # without a settings file or a baseline the step of the CI does not block
    assert ll.run_in_ci(tmp_path) == []
    # the repository opts in: its settings
    write(tmp_path / "tools" / "hygiene_config.json", json.dumps({"lessons_lint": {"rules": ["subprocess-timeout", "nope"], "ignore": {"subprocess-timeout": ["vendor/*"]}}}))
    problems = ll.run_in_ci(tmp_path)
    assert len(problems) == 3 and problems[0].startswith("run.py:2 subprocess-timeout") and "2 new finding(s)" in problems[-1]
    # a rule that does not exist in the settings is refused by the command line
    assert ll.main(["--repo", str(tmp_path)]) == 2
    write(tmp_path / "tools" / "hygiene_config.json", json.dumps({"lessons_lint": {"rules": ["subprocess-timeout"], "ignore": {"subprocess-timeout": ["vendor/*"]}}}))
    # the baseline records them, then nothing is new; one more is
    assert ll.main(["--repo", str(tmp_path), "--write-baseline"]) == 0
    assert (tmp_path / "tools" / "lessons_lint_baseline.json").is_file()
    assert ll.run_in_ci(tmp_path) == []
    assert ll.main(["--repo", str(tmp_path), "--check"]) == 0
    assert "LESSONS_LINT=PASS" in capsys.readouterr().out
    write(tmp_path / "run.py", "import subprocess\nsubprocess.run(['a'])\nsubprocess.run(['b'])\nsubprocess.run(['c'])\n")
    assert ll.main(["--repo", str(tmp_path), "--check"]) == 1
    assert "LESSONS_LINT=FAIL new=1" in capsys.readouterr().out
    # a finding that went away shows as a stale entry of the baseline
    write(tmp_path / "run.py", "import subprocess\n")
    assert ll.lint_repo(tmp_path, ("subprocess-timeout",), config=ll.CONFIG_FILE)["resolved"] == 2
    text = ll.render(ll.lint_repo(tmp_path, ("subprocess-timeout",), config=ll.CONFIG_FILE))
    assert "stale_baseline=2" in text and "no findings" in text
    # the settings may switch the tool off
    write(tmp_path / "tools" / "hygiene_config.json", json.dumps({"lessons_lint": {"enabled": False}}))
    assert ll.lint_repo(tmp_path, config=ll.CONFIG_FILE)["disabled"] is True
    write(tmp_path / "tools" / "hygiene_config.json", "[1]")
    assert ll.load_section(tmp_path, ll.CONFIG_FILE) == {} and ll.load_section(tmp_path, None) == {}
    assert ll.load_section(tmp_path, "tools/missing.json") == {}
    # a settings measure of the coverage
    write(tmp_path / "tools" / "hygiene_config.json", json.dumps({"lessons_lint": {"measured": 10, "rules": ["coverage-floor"]}}))
    write(tmp_path / "setup.cfg", "[coverage:report]\nfail_under = 50\n")
    assert rules_of(ll.lint_repo(tmp_path, ("coverage-floor",), config=ll.CONFIG_FILE)) == ["coverage-floor"]
    assert ll.load_baseline(tmp_path / "nothing.json") == ll.Counter()
    write(tmp_path / "bad_baseline.json", json.dumps({"findings": [1]}))
    assert ll.load_baseline(tmp_path / "bad_baseline.json") == ll.Counter()


def test_the_command_line_reports(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(tmp_path / "run.py", "import subprocess\nsubprocess.run(['a'])\n")
    assert ll.main(["--repo", str(tmp_path / "missing")]) == 2
    assert ll.main(["--repo", str(tmp_path), "--rules", "subprocess-timeout,bogus"]) == 2
    capsys.readouterr()
    assert ll.main(["--repo", str(tmp_path), "--config", "none", "--rules", "subprocess-timeout", "--json", "--check"]) == 1
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["findings"][0]["rule"] == "subprocess-timeout" and "LESSONS_LINT=FAIL" in captured.err
    assert ll.main(["--repo", str(tmp_path), "--config", "none", "--rules", "lang-keys"]) == 0
    assert "no findings" in capsys.readouterr().out
    assert ll.is_ignored({"rule": "x", "file": "a/b.py"}, {"*": ["a/*"]})
    assert not ll.is_ignored({"rule": "x", "file": "c.py"}, {"y": ["c.py"]})
