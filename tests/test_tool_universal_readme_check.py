# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_universal_readme_check.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/universal_readme_check.py on READMEs generated in a temporary folder: a layout that passes, then one rule broken at a time, the verdict line and the command line."""
from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import universal_readme_check as urc  # noqa: E402

OPTIONAL = {"screenshots", "features", "security", "interfaces", "configuration", "testing", "build", "troubleshooting"}


def make_readme(language: str, file: str, drop=(), tests="12", extra="", architecture=True, status_light=True, jump=True, badge=True) -> str:
    bar = " ".join(f"[{code}]({name})" for code, name in urc.LANGUAGE_FILES)
    lines = [
        '<p><img src="images/banner.svg" alt="logo"></p>',
        "",
        "# HYDRA-UMC-DEMO",
        "",
        bar,
        "",
        "### One line about the demo",
        "",
        "![b](https://img.shields.io/badge/x-y-green) " + (f"![t](https://img.shields.io/badge/Tests-{tests}-green)" if badge else ""),
        "",
        "---",
        "An honest paragraph about what is real.",
        "---",
        "",
    ]
    for section, icon in urc.SECTIONS:
        if section in drop:
            continue
        title = urc.NAMES[language][section]
        if section == "role":
            title = "Role in HYDRA-UMC" if language == "en" else title
        lines.append(f"## {icon} {title}")
        lines.append("")
        if section == "glance":
            if jump:
                lines.append("Jump to: [Status](#status) · [Overview](#overview)")
            lines.append("| Tests | " + tests + " |")
        elif section == "status":
            lines.append("| Part | State |")
            lines.append("| Core | " + ("🟢" if status_light else "ok") + " |")
        elif section == "architecture" and architecture:
            lines.append("![architecture](images/architecture.svg)")
        else:
            lines.append("Text.")
        lines.append("")
    lines.append(extra)
    return "\n".join(lines) + "\n"


def write_repo(root: Path, **options) -> None:
    for language, file in urc.LANGUAGE_FILES:
        (root / file).write_text(make_readme(language, file, **options), encoding="utf-8")


def test_a_conforming_repository_passes(tmp_path):
    write_repo(tmp_path)
    assert urc.check_repository(tmp_path) == []


def test_missing_files_are_listed(tmp_path):
    write_repo(tmp_path)
    (tmp_path / "README_por.md").unlink()
    (tmp_path / "README_spa.md").unlink()
    problems = urc.check_repository(tmp_path)
    assert "README_por.md: missing" in problems and "README_spa.md: missing" in problems


def test_clean_icon_and_readme_parsing():
    assert urc.clean_icon("📋️") == "📋"
    text = "# T\n```\n## 📋 not a heading\n```\n## 📋 At a glance\n### sub\n```\ncode\n```\ntext\n"
    readme = urc.Readme(text)
    assert [s["id"] for s in readme.sections] == ["glance"]
    assert readme.section("glance")["h3"] == 1
    assert readme.section("status") is None
    assert any("not a heading" in line for line in readme.header)
    assert "```" in "\n".join(readme.section("glance")["lines"])
    bare = urc.Readme("## \n")
    assert bare.sections[0]["title"] == ""


@pytest.mark.parametrize(
    "options, expected",
    [
        ({"drop": ("role",)}, "required section missing: Role in A.R.M.O.R."),
        ({"drop": ("glance",)}, "At a glance must be the first section"),
        ({"drop": ("status",)}, "Project status must be the second section"),
        ({"drop": ("license",)}, "AUTHOR and LICENSE must be the last two sections"),
        ({"architecture": False}, "Architecture has no diagram image"),
        ({"status_light": False}, "no table with traffic lights"),
        ({"jump": False}, "no 'Jump to' line"),
        ({"extra": "It was written on 2026-12-01."}, "it has a date"),
        ({"extra": "See the odometer rule."}, "it mentions the version rule"),
        ({"extra": "Ask " + "SON" + "NET" + " for it."}, "refers to a private document"),
        ({"extra": "Fixed in ARMOR-AB-123 yesterday."}, "refers to a private document"),
        ({"extra": "Posted on March 3, 2026."}, "it has a date"),
        ({"extra": "Posted on 3 March 2026."}, "it has a date"),
        ({"extra": "Posted on 3/4/2026."}, "it has a date"),
    ],
)
def test_one_rule_broken_at_a_time(tmp_path, options, expected):
    write_repo(tmp_path)
    (tmp_path / "README.md").write_text(make_readme("en", "README.md", **options), encoding="utf-8")
    problems = urc.check_repository(tmp_path)
    assert any(expected in item for item in problems), problems


def test_header_problems(tmp_path):
    write_repo(tmp_path)
    text = make_readme("en", "README.md")
    broken = text.replace("images/banner.svg", "images/x.svg").replace("# HYDRA-UMC-DEMO", "HYDRA-UMC-DEMO").replace("### One line about the demo", "One line")
    broken = broken.replace("img.shields.io", "example.invalid").replace("---", "- - -")
    broken = broken.replace("[es](README_spa.md)", "es")
    (tmp_path / "README.md").write_text(broken, encoding="utf-8")
    joined = "\n".join(urc.check_repository(tmp_path))
    for part in ("no banner image", "no title", "language bar does not link README_spa.md", "no one-line description", "no badges", "no honesty paragraph"):
        assert part in joined


def test_section_problems(tmp_path):
    write_repo(tmp_path)
    text = make_readme("en", "README.md")
    text = text.replace("## 🎯 Overview", "## 🎯 1. Overview")
    text = text.replace("## 🔒 Security & Safety", "## ❓ Mystery")
    text = text.replace("## 🗺 Roadmap & Known limits", "## 🗺 Plans")
    text = text.replace("## 🤝 Contributing & Community\n\nText.\n", "## 🤝 Contributing & Community\n\nText.\n\n## 🚀 Quick start again\n\nText.\n")
    text = text.replace("## 🏛 Architecture", "## 🏛 Role in X")
    (tmp_path / "README.md").write_text(text, encoding="utf-8")
    joined = "\n".join(urc.check_repository(tmp_path))
    assert "is numbered" in joined
    assert "unknown icon" in joined
    assert "it must be 'Roadmap & Known limits'" in joined
    assert "appears more than once" in joined
    assert "out of order" in joined


def test_role_name_in_english_is_checked(tmp_path):
    write_repo(tmp_path)
    text = make_readme("en", "README.md").replace("Role in HYDRA-UMC", "The part it plays")
    (tmp_path / "README.md").write_text(text, encoding="utf-8")
    assert any("must be 'Role in <ecosystem>'" in item for item in urc.check_repository(tmp_path))


def test_translations_must_mirror_english(tmp_path):
    write_repo(tmp_path)
    spanish = make_readme("es", "README_spa.md", drop=("features",))
    (tmp_path / "README_spa.md").write_text(spanish, encoding="utf-8")
    french = make_readme("fr", "README_fra.md").replace("## 📂", "### sub\n\n## 📂")
    (tmp_path / "README_fra.md").write_text(french, encoding="utf-8")
    problems = "\n".join(urc.check_repository(tmp_path))
    assert "README_spa.md: the sequence of sections differs from README.md" in problems
    assert "README_fra.md: the section" in problems and "sub-sections" in problems


def test_test_counts(tmp_path):
    readme = urc.Readme(make_readme("en", "README.md", tests="1234"))
    assert urc.tests_in_readme(readme) == {1234}
    mixed = make_readme("en", "README.md", tests="12").replace("| Tests | 12 |", "| Tests | 99 |")
    assert urc.tests_in_readme(urc.Readme(mixed)) == {12, 99}
    write_repo(tmp_path)
    (tmp_path / "README.md").write_text(mixed, encoding="utf-8")
    assert any("number of tests differs" in item for item in urc.check_repository(tmp_path))
    spanish = make_readme("es", "README_spa.md", tests="7").replace("| Tests |", "| Pruebas |")
    assert urc.tests_in_readme(urc.Readme(spanish)) == {7}
    assert urc.tests_in_readme(urc.Readme("no table")) == set()
    nodigits = make_readme("en", "README.md", badge=False).replace("| Tests | 12 |", "| Tests | many |")
    assert urc.tests_in_readme(urc.Readme(nodigits)) == set()


def test_run_tests_counts_with_the_suites_own_runner(tmp_path, monkeypatch):
    assert urc.run_tests(tmp_path) is None
    (tmp_path / "tests").mkdir()
    answers = iter([
        subprocess.CompletedProcess([], 0, stdout="", stderr="Ran 0 tests in 0.1s"),
        subprocess.CompletedProcess([], 0, stdout="25 passed in 1s", stderr=""),
    ])
    monkeypatch.setattr(urc.subprocess, "run", lambda *a, **k: next(answers))
    assert urc.run_tests(tmp_path) == 25
    monkeypatch.setattr(urc.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess([], 0, stdout="Ran 4 tests", stderr=""))
    assert urc.run_tests(tmp_path) == 4

    def broken(*a, **k):
        raise OSError("no python")

    monkeypatch.setattr(urc.subprocess, "run", broken)
    assert urc.run_tests(tmp_path) is None


def test_run_compares_the_count(tmp_path, monkeypatch):
    write_repo(tmp_path, tests="12")
    monkeypatch.setattr(urc, "run_tests", lambda root: 12)
    assert urc.check_repository(tmp_path, run=True) == []
    monkeypatch.setattr(urc, "run_tests", lambda root: 13)
    assert any("suite ran 13" in item for item in urc.check_repository(tmp_path, run=True))
    monkeypatch.setattr(urc, "run_tests", lambda root: None)
    assert any("could not be run" in item for item in urc.check_repository(tmp_path, run=True))


def test_report_verdicts():
    out = io.StringIO()
    assert urc.report([], stream=out) == 0 and "UNIVERSAL_README=PASS" in out.getvalue()
    out = io.StringIO()
    assert urc.report(["a"], strict=False, stream=out) == 0 and "WARN 1" in out.getvalue()
    out = io.StringIO()
    many = [f"p{i}" for i in range(15)]
    assert urc.report(many, strict=True, limit=2, stream=out) == 1
    assert "FAIL 15" in out.getvalue() and "and 13 more" in out.getvalue()


def test_report_survives_a_console_that_cannot_show_icons():
    class Narrow:
        def __init__(self):
            self.parts = []

        def write(self, text):
            if any(ord(ch) > 127 for ch in text):
                raise UnicodeEncodeError("ascii", text, 0, 1, "no")
            self.parts.append(text)

        def flush(self):
            pass

    narrow = Narrow()
    urc.report(["has an icon \U0001F6A6"], stream=narrow)
    assert "?" in "".join(narrow.parts)


def test_strict_requested_and_family(monkeypatch):
    monkeypatch.delenv("UNIVERSAL_README_STRICT", raising=False)
    assert urc.strict_requested() is False and urc.strict_requested(True) is True
    monkeypatch.setenv("UNIVERSAL_README_STRICT", "0")
    assert urc.strict_requested(True) is False
    monkeypatch.setenv("UNIVERSAL_README_STRICT", "1")
    assert urc.strict_requested() is True
    assert urc.family_of(Path("ARMOR-X")) == "ARMOR"
    assert urc.family_of(Path("urtc-x")) == "URTC"
    assert urc.family_of(Path("HYDRA-UMC-X")) == "HYDRA"
    assert urc.family_of(Path("EH3D-X")) == "EH3D"
    assert urc.family_of(Path("ELECTRO-HOBBY-3D-UPDATER")) == "EH3D"
    assert urc.family_of(Path("OTHER")) == ""


def test_run_in_ci(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("UNIVERSAL_README_STRICT", raising=False)
    repo = tmp_path / "HYDRA-UMC-DEMO"
    repo.mkdir()
    write_repo(repo)
    assert urc.run_in_ci(repo) == []
    (repo / "README.md").unlink()
    assert "universal layout" in urc.run_in_ci(repo)[0]
    other = tmp_path / "OTHER"
    other.mkdir()
    assert urc.run_in_ci(other) == []
    monkeypatch.setattr(urc, "check_repository", lambda root: (_ for _ in ()).throw(RuntimeError("bug")))
    capsys.readouterr()
    assert urc.run_in_ci(repo) == []
    assert "UNIVERSAL_README=ERROR RuntimeError: bug" in capsys.readouterr().out


def test_main_command_line(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("UNIVERSAL_README_STRICT", raising=False)
    write_repo(tmp_path)
    assert urc.main(["--repo", str(tmp_path)]) == 0
    assert "PASS" in capsys.readouterr().out
    (tmp_path / "README.md").unlink()
    assert urc.main(["--repo", str(tmp_path)]) == 0
    assert "WARN" in capsys.readouterr().out
    assert urc.main(["--repo", str(tmp_path), "--strict", "--all"]) == 1
    assert "FAIL" in capsys.readouterr().out
    monkeypatch.setattr(urc, "run_tests", lambda root: 12)
    assert urc.main(["--repo", str(tmp_path), "--run"]) == 0
