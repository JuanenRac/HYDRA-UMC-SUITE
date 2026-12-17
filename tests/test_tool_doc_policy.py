# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_doc_policy.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/_doc_policy.py on small trees written in a temporary folder: the public/private boundary (with and without Git), the build scripts that bump and the scripts that activate a virtual environment."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import _doc_policy as dp  # noqa: E402

MARKER = dp.PRIVATE_MARKERS[0]
PHRASE = dp.PRIVATE_PHRASES[1]
CODE = "REV-" + "123"


def test_seconds_from_environment(monkeypatch):
    monkeypatch.setenv("Y_S", "4")
    assert dp._seconds_from_environment("Y_S", 1.0) == 4.0
    monkeypatch.setenv("Y_S", "nope")
    assert dp._seconds_from_environment("Y_S", 1.0) == 1.0


def force_no_git(monkeypatch):
    monkeypatch.setattr(dp, "_is_git_work_tree", lambda root: False)


def test_boundary_without_git_clean_and_dirty(tmp_path, monkeypatch):
    force_no_git(monkeypatch)
    (tmp_path / "ok.md").write_text("nothing private here", encoding="utf-8")
    (tmp_path / "bin.dat").write_bytes(b"\0" + MARKER.encode())
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "x.txt").write_text(MARKER, encoding="utf-8")
    assert dp.check_public_private_boundary(tmp_path) is None

    (tmp_path / "phrase.md").write_text("see the " + PHRASE.upper(), encoding="utf-8")
    assert "private planning" in dp.check_public_private_boundary(tmp_path)
    (tmp_path / "code.md").write_text("fixed in " + CODE, encoding="utf-8")
    assert "private planning" in dp.check_public_private_boundary(tmp_path)
    (tmp_path / "phrase.md").unlink()
    assert "tracking codes" in dp.check_public_private_boundary(tmp_path)
    (tmp_path / "marker.md").write_text("in " + MARKER, encoding="utf-8")
    assert "private documentation" in dp.check_public_private_boundary(tmp_path)


def test_boundary_without_git_unreadable_file(tmp_path, monkeypatch):
    force_no_git(monkeypatch)
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    real = Path.read_text

    def broken(self, *args, **kwargs):
        raise OSError("denied")

    monkeypatch.setattr(Path, "read_text", broken)
    assert dp.check_public_private_boundary(tmp_path) == "could not check public/private documentation boundary"
    monkeypatch.setattr(Path, "read_text", real)


def test_text_files_skips_unreadable(tmp_path, monkeypatch):
    (tmp_path / "a.txt").write_text("x", encoding="utf-8")
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "b.txt").write_text("y", encoding="utf-8")
    real_open = open

    def picky(path, *args, **kwargs):
        if str(path).endswith("b.txt"):
            raise OSError("locked")
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", picky)
    names = [p.name for p in dp._text_files(tmp_path)]
    assert names == ["a.txt"]


def test_is_git_work_tree_answers(tmp_path, monkeypatch):
    def run_ok(command, **kwargs):
        return subprocess.CompletedProcess(command, 0, stdout="true\n")

    monkeypatch.setattr(dp.subprocess, "run", run_ok)
    assert dp._is_git_work_tree(tmp_path) is True

    def run_no(command, **kwargs):
        return subprocess.CompletedProcess(command, 128, stdout="")

    monkeypatch.setattr(dp.subprocess, "run", run_no)
    assert dp._is_git_work_tree(tmp_path) is False

    def run_missing(command, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(dp.subprocess, "run", run_missing)
    assert dp._is_git_work_tree(tmp_path) is False


def test_git_grep_timeout_answers_two(tmp_path, monkeypatch):
    def slow(command, **kwargs):
        raise subprocess.TimeoutExpired(command, 1)

    monkeypatch.setattr(dp.subprocess, "run", slow)
    assert dp._git_grep(tmp_path, ("git", "grep")).returncode == 2


def test_boundary_with_git_answers(tmp_path, monkeypatch):
    monkeypatch.setattr(dp, "_is_git_work_tree", lambda root: True)

    def script(answers):
        queue = list(answers)

        def fake(root, command):
            return subprocess.CompletedProcess(command, queue.pop(0), "", "")

        return fake

    # a marker is found
    monkeypatch.setattr(dp, "_git_grep", script([0]))
    assert "private documentation" in dp.check_public_private_boundary(tmp_path)
    # the search itself fails
    monkeypatch.setattr(dp, "_git_grep", script([2]))
    assert "could not check" in dp.check_public_private_boundary(tmp_path)
    # markers clean, prose found
    monkeypatch.setattr(dp, "_git_grep", script([1, 1, 0]))
    assert "private planning" in dp.check_public_private_boundary(tmp_path)
    monkeypatch.setattr(dp, "_git_grep", script([1, 1, 2]))
    assert "could not check" in dp.check_public_private_boundary(tmp_path)
    # prose clean, code found
    monkeypatch.setattr(dp, "_git_grep", script([1, 1, 1, 0]))
    assert "tracking codes" in dp.check_public_private_boundary(tmp_path)
    monkeypatch.setattr(dp, "_git_grep", script([1, 1, 1, 2]))
    assert "could not check" in dp.check_public_private_boundary(tmp_path)
    # everything clean
    monkeypatch.setattr(dp, "_git_grep", script([1, 1, 1, 1]))
    assert dp.check_public_private_boundary(tmp_path) is None


def test_bump_calls_in_scripts_and_package(tmp_path):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (tmp_path / "build.sh").write_text("# bump_version.py is not run here\necho bump_version\npython tools/bump_version.py\n\nmake\n", encoding="utf-8")
    (scripts / "b.bat").write_text("REM bump.py\npython hydra_project_tool.py bump\n", encoding="utf-8")
    (tmp_path / "package.json").write_text(json.dumps({"scripts": {"bump:patch": "node bump.py", "build": "node bump.py", "test": "jest"}}), encoding="utf-8")
    message = dp.check_build_scripts_do_not_bump(tmp_path)
    assert message.startswith("building must never change the version")
    assert "build.sh:3" in message and "b.bat:2" in message and "package.json:build" in message
    assert "build.sh:1" not in message and "build.sh:2" not in message and "bump:patch" not in message


def test_bump_check_clean_and_bad_package(tmp_path):
    assert dp.check_build_scripts_do_not_bump(tmp_path) is None
    (tmp_path / "package.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "ok.sh").write_text("make all\n", encoding="utf-8")
    assert dp.check_build_scripts_do_not_bump(tmp_path) is None


def test_activate_check(tmp_path):
    assert dp.check_scripts_do_not_activate_venv(tmp_path) is None
    (tmp_path / "run.sh").write_text("# source .venv/bin/activate\necho venv activate\n.venv/bin/python app.py\n", encoding="utf-8")
    assert dp.check_scripts_do_not_activate_venv(tmp_path) is None
    (tmp_path / "run.sh").write_text("source .venv/bin/activate\n", encoding="utf-8")
    (tmp_path / "go.bat").write_text("call venv\\Scripts\\activate.bat\n", encoding="utf-8")
    message = dp.check_scripts_do_not_activate_venv(tmp_path)
    assert "never an activate script" in message and "run.sh:1" in message and "go.bat:1" in message
