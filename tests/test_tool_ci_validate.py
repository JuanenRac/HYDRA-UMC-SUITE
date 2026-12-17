# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_ci_validate.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/ci_validate.py: the version readers, the prose and link checks, the optional sibling checks and the whole run on a small repository written in a temporary folder."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import ci_validate as cv  # noqa: E402


def test_seconds_from_environment(monkeypatch):
    monkeypatch.setenv("X_S", "2.5")
    assert cv._seconds_from_environment("X_S", 9.0) == 2.5
    for bad in ("abc", "0", "-3", "inf", ""):
        monkeypatch.setenv("X_S", bad)
        assert cv._seconds_from_environment("X_S", 9.0) == 9.0


def test_fail_exits_with_message(capsys):
    with pytest.raises(SystemExit) as caught:
        cv.fail("boom")
    assert caught.value.code == 1
    assert "CI_VALIDATION=FAIL boom" in capsys.readouterr().err


def test_build_run_section_in_any_language():
    assert cv.has_build_run_section("## Build & run\n")
    assert cv.has_build_run_section("## Entorno de desarrollo")
    assert cv.has_build_run_section("# 开发环境")
    assert not cv.has_build_run_section("## Usage only")


def test_read_native_version_patterns():
    text = "major=1\nminor=2\npatch=3\nbuild=4\n"
    pattern = {"major": r"major=(\d+)", "minor": r"minor=(\d+)", "patch": r"patch=(\d+)", "build": r"build=(\d+)"}
    # below 0.8.0 the build number is not part of the version
    assert cv.read_native_version(text, pattern) == "1.2.3.4"
    older = "major=0\nminor=7\npatch=1\nbuild=4\n"
    assert cv.read_native_version(older, pattern) == "0.7.1"
    with pytest.raises(ValueError):
        cv.read_native_version("major=1\n", pattern)
    # a build component that is absent is simply left out
    assert cv.read_native_version("major=1\nminor=2\npatch=3\n", pattern) == "1.2.3"

    assert cv.read_native_version('version = "1.2.3"', r'version = "(\d+)\.(\d+)\.(\d+)"') == "1.2.3"
    assert cv.read_native_version('version = "1.2.3.4"', r'version = "(\d+)\.(\d+)\.(\d+)"') == "1.2.3.4"
    assert cv.read_native_version('v 1.2.3', r"v (\d+)\.(\d+)\.(\d+)") == "1.2.3"
    with pytest.raises(ValueError):
        cv.read_native_version("nothing", r"v (\d+)\.(\d+)\.(\d+)")
    with pytest.raises(ValueError):
        cv.read_native_version("v 12", r"v (\d+)")


def test_with_optional_fourth_group_leaves_other_patterns_alone():
    assert cv._with_optional_fourth_group(r"plain") == "plain"


def test_notes_without_test_counts():
    assert cv.check_notes_have_no_test_counts({"notes": "A tool for nodes."}) == []
    assert cv.check_notes_have_no_test_counts({"notes": 5}) == []
    assert cv.check_notes_have_no_test_counts({}) == []
    for text in ("covers 142 tests", "tests: 12", "9 passing", "1,200 unit tests"):
        found = cv.check_notes_have_no_test_counts({"notes": text})
        assert found and "hand-written test count" in found[0]


def test_changelog_sections_and_notes(monkeypatch):
    for variable in ("GITHUB_REF", "GITHUB_REF_TYPE", "GITHUB_REF_NAME"):
        monkeypatch.delenv(variable, raising=False)
    changelog = "# Log\n\n## 1.2.3\n\n- one\n\n## 1.2.2\n\n- old\n"
    assert "one" in cv.changelog_version_section(changelog, "1.2.3")
    assert "old" not in cv.changelog_version_section(changelog, "1.2.3")
    assert cv.changelog_version_section(changelog, "9.9.9") is None
    assert cv.changelog_version_section("## 1.2.3", "1.2.3") == ""
    assert cv.check_changelog_note(changelog, "1.2.3", {}) == []
    assert "no heading" in cv.check_changelog_note(changelog, "9.9.9", {})[0]
    empty = "## 1.2.3\n\n### Added\n\n## 1.2.2\n- x\n"
    assert "no note" in cv.check_changelog_note(empty, "1.2.3", {})[0]
    tag_ok = {"GITHUB_REF_TYPE": "tag", "GITHUB_REF": "refs/tags/v1.2.3"}
    assert cv.check_changelog_note(changelog, "1.2.3", tag_ok) == []
    tag_bad = {"GITHUB_REF": "refs/tags/v1.2.4"}
    assert "does not name" in cv.check_changelog_note(changelog, "1.2.3", tag_bad)[0]
    by_name = {"GITHUB_REF_TYPE": "tag", "GITHUB_REF_NAME": "1.2.4"}
    assert "does not name" in cv.check_changelog_note(changelog, "1.2.3", by_name)[0]
    assert cv.check_changelog_note(changelog, "1.2.3") == []


def repo_with_docs(tmp_path: Path, name: str = "HYDRA-UMC-DEMO") -> Path:
    repo = tmp_path / name
    repo.mkdir()
    return repo


def test_version_prose(tmp_path, monkeypatch, capsys):
    repo = repo_with_docs(tmp_path)
    monkeypatch.setattr(cv, "ROOT", repo)
    manifest = {"name": "HYDRA-UMC-DEMO", "version": "1.2.3"}
    (repo / "README.md").write_text("Real today: version `1.2.3`.\nDemo 0.1.0 -> 0.2.0\nOther 9.9.9\n", encoding="utf-8")
    (repo / "NOTES.md").write_text("Status: v7.7.7\n", encoding="utf-8")
    cv.validate_readme_version_prose(manifest)
    (repo / "README_spa.md").write_text("Versión: 1.2.0\nHYDRA-UMC-DEMO v0.9.9\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        cv.validate_readme_version_prose(manifest)
    err = capsys.readouterr().err
    assert "README_spa.md:1: states 1.2.0" in err and "README_spa.md:2: states 0.9.9" in err
    many = "\n".join(f"Status: {i}.0.0" for i in range(1, 14))
    (repo / "README_fra.md").write_text(many, encoding="utf-8")
    with pytest.raises(SystemExit):
        cv.validate_readme_version_prose(manifest)
    assert "more)" in capsys.readouterr().err


def test_local_markdown_links(tmp_path, monkeypatch, capsys):
    repo = repo_with_docs(tmp_path)
    monkeypatch.setattr(cv, "ROOT", repo)
    (repo / "docs").mkdir()
    (repo / "docs" / "a.md").write_text("x", encoding="utf-8")
    (repo / "node_modules").mkdir()
    (repo / "node_modules" / "skip.md").write_text("[bad](nowhere.md)", encoding="utf-8")
    (repo / "README.md").write_text(
        "[ok](docs/a.md#top) [web](https://x.y) [mail](mailto:a@b.c) [abs](/root) ![img](missing.png) "
        "[anchor](#here) [titled](docs/a.md \"Title\") [angle](<docs/a.md>)\n",
        encoding="utf-8",
    )
    cv.validate_local_markdown_links()
    (repo / "README.md").write_text("[gone](docs/zzz.md) [gone2](docs/y.md?x=1)\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        cv.validate_local_markdown_links()
    err = capsys.readouterr().err
    assert "README.md:1 -> docs/zzz.md" in err
    (repo / "README.md").write_text("\n".join(f"[b](gone{i}.md)" for i in range(12)), encoding="utf-8")
    with pytest.raises(SystemExit):
        cv.validate_local_markdown_links()
    assert "+2 more" in capsys.readouterr().err


def make_docs(tmp_path: Path, listed: dict, name: str = "HYDRA-UMC-DEMO") -> Path:
    docs = tmp_path / "docs-checkout"
    (docs / "tools").mkdir(parents=True)
    (docs / "data").mkdir()
    return docs


def test_glance_check(tmp_path, monkeypatch):
    repo = repo_with_docs(tmp_path, "HYDRA-UMC-DEMO")
    env = {"HYDRA_UMC_DOCS_DIR": str(tmp_path / "none")}
    assert cv.check_glance(repo, env) == []
    docs = make_docs(tmp_path, {})
    env = {"HYDRA_UMC_DOCS_DIR": str(docs)}
    assert cv.check_glance(repo, env) == []
    (docs / "tools" / "make_glance.py").write_text("import sys\nprint('drift one')\nsys.exit(1)\n", encoding="utf-8")
    (docs / "data" / "glance.json").write_text("{not json", encoding="utf-8")
    assert "cannot be read" in cv.check_glance(repo, env)[0]
    (docs / "data" / "glance.json").write_text(json.dumps({"repos": {"OTHER": {}}}), encoding="utf-8")
    assert cv.check_glance(repo, env) == []
    (docs / "data" / "glance.json").write_text(json.dumps({"repos": {"HYDRA-UMC-DEMO": {}}}), encoding="utf-8")
    assert "make_glance.py --check: drift one" in cv.check_glance(repo, env)[0]
    (docs / "tools" / "make_glance.py").write_text("print('fine')\n", encoding="utf-8")
    assert cv.check_glance(repo, env) == []
    # the sibling folder is found next to the repository when the variable is not set
    sibling = tmp_path / "HYDRA-UMC-DOCS"
    (sibling / "tools").mkdir(parents=True)
    (sibling / "data").mkdir()
    assert cv.check_glance(repo, {}) == []

    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired("x", 1)

    monkeypatch.setattr(cv.subprocess, "run", timeout)
    (docs / "tools" / "make_glance.py").write_text("print('fine')\n", encoding="utf-8")
    assert "timed out" in cv.check_glance(repo, env)[0]


def write_release_file(docs: Path, entry) -> None:
    (docs / "data").mkdir(parents=True, exist_ok=True)
    (docs / "data" / "ecosystem-release.json").write_text(json.dumps({"repositories": [entry]}), encoding="utf-8")


def test_ecosystem_release(tmp_path, monkeypatch):
    repo = repo_with_docs(tmp_path)
    docs = tmp_path / "docs-eco"
    env = {"HYDRA_UMC_DOCS_DIR": str(docs)}
    assert cv.check_ecosystem_release(repo, env) == []
    (docs / "data").mkdir(parents=True)
    (docs / "data" / "ecosystem-release.json").write_text("{bad", encoding="utf-8")
    assert "cannot be read" in cv.check_ecosystem_release(repo, env)[0]
    write_release_file(docs, {"name": "OTHER"})
    assert cv.check_ecosystem_release(repo, env) == []

    (repo / "hydra-umc.project.json").write_text(json.dumps({"version": "1.2.3"}), encoding="utf-8")
    commit = "a" * 40
    write_release_file(docs, {"name": repo.name, "version": "1.2.4", "commit": commit})
    calls = []

    def fake_run(args, **kwargs):
        calls.append(args)
        if "rev-parse" in args:
            return subprocess.CompletedProcess(args, 0, stdout="false\n", stderr="")
        return subprocess.CompletedProcess(args, 1)

    monkeypatch.setattr(cv.subprocess, "run", fake_run)
    problems = cv.check_ecosystem_release(repo, env)
    assert any("ahead of the manifest" in item for item in problems)
    assert any("not in the history" in item for item in problems)

    write_release_file(docs, {"name": repo.name, "version": "1.2", "commit": "xyz"})
    problems = cv.check_ecosystem_release(repo, env)
    assert problems == ["ecosystem-release.json lists a commit that is not 40 hexadecimal characters"]

    write_release_file(docs, {"name": repo.name, "version": "oops", "commit": commit})
    assert any("cannot be compared" in item for item in cv.check_ecosystem_release(repo, env))

    def known(args, **kwargs):
        if "rev-parse" in args:
            return subprocess.CompletedProcess(args, 0, stdout="true\n", stderr="")
        return subprocess.CompletedProcess(args, 0)

    write_release_file(docs, {"name": repo.name, "version": "1.2.3.0", "commit": commit})
    monkeypatch.setattr(cv.subprocess, "run", known)
    assert cv.check_ecosystem_release(repo, env) == []

    def broken(args, **kwargs):
        raise OSError("no git")

    monkeypatch.setattr(cv.subprocess, "run", broken)
    assert cv.check_ecosystem_release(repo, env) == []


def test_extra_checks(tmp_path, monkeypatch, capsys):
    repo = repo_with_docs(tmp_path)
    monkeypatch.setattr(cv, "ROOT", repo)
    cv.run_extra_checks()
    (repo / "tools").mkdir()
    extra = repo / "tools" / "extra_checks.py"
    extra.write_text("x = 1\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        cv.run_extra_checks()
    assert "must define check" in capsys.readouterr().err
    extra.write_text("def check(root):\n    return []\n", encoding="utf-8")
    cv.run_extra_checks()
    extra.write_text("def check(root):\n    return ['one', 'two']\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        cv.run_extra_checks()
    assert "one; two" in capsys.readouterr().err
    monkeypatch.setattr(cv.importlib.util, "spec_from_file_location", lambda *a, **k: None)
    with pytest.raises(SystemExit):
        cv.run_extra_checks()
    assert "cannot be loaded" in capsys.readouterr().err


def test_sibling_tool_hooks(tmp_path, monkeypatch):
    repo = repo_with_docs(tmp_path)
    assert isinstance(cv._universal_readme_ci(repo), list)
    assert isinstance(cv._status_lights_ci(repo), list)
    assert isinstance(cv._hygiene_ci(repo), list)


MANIFEST = {
    "schema_version": 1, "ecosystem": "HYDRA-UMC", "name": "HYDRA-UMC-DEMO", "version": "1.2.3", "role": "demo",
    "stack": "python", "technologies": ["python"], "deployment_target": "pc", "maturity": "alpha", "family": "x",
    "parent": None, "build": {}, "notes": "A demo.", "native_version": {"file": "ver.txt", "pattern": r"v(\d+)\.(\d+)\.(\d+)"},
}


def build_repo(tmp_path: Path, monkeypatch) -> Path:
    repo = tmp_path / "HYDRA-UMC-DEMO"
    repo.mkdir()
    for name in cv.REQUIRED_DOCUMENTS:
        (repo / name).write_text("# " + name + "\n", encoding="utf-8")
    (repo / "CHANGELOG.md").write_text("# Changelog\n\n## 1.2.3\n\n- first\n", encoding="utf-8")
    (repo / "tools").mkdir()
    for name in ("build-test.bat", "build-test.sh", "tools/build_test.py", "bump_manifest_version.py"):
        (repo / name).write_text("x\n", encoding="utf-8")
    (repo / "ver.txt").write_text("v1.2.3\n", encoding="utf-8")
    (repo / ".gitignore").write_text(".env\n!.env.example\n", encoding="utf-8")
    (repo / "hydra-umc.project.json").write_text(json.dumps(MANIFEST), encoding="utf-8")
    monkeypatch.setattr(cv, "ROOT", repo)
    for variable in ("GITHUB_REF", "GITHUB_REF_TYPE", "GITHUB_REF_NAME"):
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setattr(cv, "MANIFEST_PATH", repo / "hydra-umc.project.json")
    monkeypatch.setattr(cv, "check_readme_section_parity", lambda root: [])
    monkeypatch.setattr(cv, "_universal_readme_ci", lambda root: [])
    monkeypatch.setattr(cv, "_status_lights_ci", lambda root: [])
    monkeypatch.setattr(cv, "_hygiene_ci", lambda root: [])
    monkeypatch.setenv("HYDRA_UMC_DOCS_DIR", str(tmp_path / "no-docs"))
    return repo


def write_manifest(repo: Path, **changes) -> None:
    data = dict(MANIFEST)
    data.update(changes)
    (repo / "hydra-umc.project.json").write_text(json.dumps(data), encoding="utf-8")


def test_main_passes_on_a_complete_repository(tmp_path, monkeypatch, capsys):
    build_repo(tmp_path, monkeypatch)
    assert cv.main() == 0
    assert "CI_VALIDATION=PASS project=HYDRA-UMC-DEMO version=1.2.3" in capsys.readouterr().out


@pytest.mark.parametrize(
    "mutate, expected",
    [
        (lambda r: write_manifest(r, ecosystem="X"), "ecosystem must be"),
        (lambda r: write_manifest(r, name="OTHER"), "must match repository directory"),
        (lambda r: write_manifest(r, version="1.2"), "MAJOR.MINOR.PATCH"),
        (lambda r: write_manifest(r, version=5), "MAJOR.MINOR.PATCH"),
        (lambda r: write_manifest(r, technologies=[]), "technologies"),
        (lambda r: write_manifest(r, native_version="x"), "native_version must be an object"),
        (lambda r: (r / "SECURITY.md").unlink(), "documentation missing"),
        (lambda r: (r / "bump_manifest_version.py").unlink(), "bump_manifest_version.py"),
        (lambda r: (r / "build-test.sh").unlink(), "build-test files missing"),
        (lambda r: write_manifest(r, native_version={"file": "gone.txt", "pattern": "x"}), "cannot validate native version"),
        (lambda r: write_manifest(r, native_version={"pattern": "x"}), "cannot validate native version"),
        (lambda r: (r / "ver.txt").write_text("v1.2.4\n", encoding="utf-8"), "differs from manifest"),
        (lambda r: (r / "CHANGELOG.md").write_text("## 1.2.2\n- a\n", encoding="utf-8"), "latest changelog version 1.2.2"),
        (lambda r: (r / "CHANGELOG.md").write_text("no heading\n", encoding="utf-8"), "<none>"),
        (lambda r: (r / "CHANGELOG.md").write_text("## 1.2.3\n", encoding="utf-8"), "no note under"),
        (lambda r: (r / "README.md").write_text("Status: 0.0.1\n", encoding="utf-8"), "stale current-version"),
        (lambda r: write_manifest(r, notes="12 tests"), "hand-written test count"),
        (lambda r: (r / ".gitignore").unlink(), ".gitignore is required"),
        (lambda r: (r / ".gitignore").write_text("x\n", encoding="utf-8"), "exclude .env"),
        (lambda r: (r / ".gitignore").write_text(".env\n", encoding="utf-8"), ".env.example"),
        (lambda r: (r / "README.md").write_text("[x](nope.md)\n", encoding="utf-8"), "broken local Markdown"),
    ],
)
def test_main_failures(tmp_path, monkeypatch, capsys, mutate, expected):
    repo = build_repo(tmp_path, monkeypatch)
    mutate(repo)
    with pytest.raises(SystemExit):
        cv.main()
    assert expected in capsys.readouterr().err


def test_main_unreadable_and_incomplete_manifest(tmp_path, monkeypatch, capsys):
    repo = build_repo(tmp_path, monkeypatch)
    (repo / "hydra-umc.project.json").write_text("{bad", encoding="utf-8")
    with pytest.raises(SystemExit):
        cv.main()
    assert "cannot read manifest" in capsys.readouterr().err
    (repo / "hydra-umc.project.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit):
        cv.main()
    assert "missing required keys" in capsys.readouterr().err


@pytest.mark.parametrize(
    "native_file, text, manifest_version, ok",
    [
        ("pubspec.yaml", "v1.2.3\n", "1.2.3.4", True),
        ("pubspec.yaml", "v1.2.9\n", "1.2.3.4", False),
        ("package.json", "v1.2.3\n", "1.2.3.4", True),
        ("package.json", "v1.2.3.4\n", "1.2.3.4", True),
        ("package.json", "v1.2.5\n", "1.2.3.4", False),
    ],
)
def test_main_native_version_by_file_kind(tmp_path, monkeypatch, capsys, native_file, text, manifest_version, ok):
    repo = build_repo(tmp_path, monkeypatch)
    (repo / native_file).write_text(text, encoding="utf-8")
    (repo / "CHANGELOG.md").write_text(f"## {manifest_version}\n\n- a note\n", encoding="utf-8")
    write_manifest(repo, version=manifest_version, native_version={"file": native_file, "pattern": r"v(\d+)\.(\d+)\.(\d+)"})
    if ok:
        assert cv.main() == 0
    else:
        with pytest.raises(SystemExit):
            cv.main()
        assert "differs from manifest" in capsys.readouterr().err


@pytest.mark.parametrize(
    "hook, text",
    [
        ("check_public_private_boundary", "boundary problem"),
        ("check_build_scripts_do_not_bump", "bump problem"),
        ("check_scripts_do_not_activate_venv", "venv problem"),
    ],
)
def test_main_doc_policy_hooks(tmp_path, monkeypatch, capsys, hook, text):
    build_repo(tmp_path, monkeypatch)
    monkeypatch.setattr(cv, hook, lambda root: text)
    with pytest.raises(SystemExit):
        cv.main()
    assert text in capsys.readouterr().err


@pytest.mark.parametrize("hook", ["check_readme_section_parity", "_universal_readme_ci", "_status_lights_ci", "_hygiene_ci", "check_glance", "check_ecosystem_release"])
def test_main_list_hooks(tmp_path, monkeypatch, capsys, hook):
    build_repo(tmp_path, monkeypatch)
    monkeypatch.setattr(cv, hook, lambda root: ["hook says no"])
    with pytest.raises(SystemExit):
        cv.main()
    assert "hook says no" in capsys.readouterr().err
