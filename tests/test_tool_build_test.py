# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_build_test.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/build_test.py with the child processes replaced by a recorder: which command each stack runs, the lock on builds that compile, and the failures."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import build_test as bt  # noqa: E402


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(bt, "ROOT", tmp_path)
    monkeypatch.setenv("CI", "1")
    calls: list[tuple] = []

    def record(*command, cwd=tmp_path, env=None):
        calls.append((command, cwd))

    monkeypatch.setattr(bt, "run", record)
    monkeypatch.setattr(bt, "local_build_refusal", lambda env=None: None)
    return tmp_path, calls


def write_manifest(root: Path, stack, name="HYDRA-UMC-DEMO") -> None:
    (root / "hydra-umc.project.json").write_text(json.dumps({"name": name, "stack": stack}), encoding="utf-8")


def test_seconds_from_environment(monkeypatch):
    monkeypatch.setenv("Z_S", "7")
    assert bt._seconds_from_environment("Z_S", 1.0) == 7.0
    monkeypatch.setenv("Z_S", "-1")
    assert bt._seconds_from_environment("Z_S", 1.0) == 1.0


def test_fail_prints_and_exits(capsys):
    with pytest.raises(SystemExit) as caught:
        bt.fail("bad")
    assert caught.value.code == 1
    assert "BUILD_TEST=FAIL bad" in capsys.readouterr().err


def test_python_stack_compiles_sources(repo, capsys):
    root, calls = repo
    write_manifest(root, "python")
    (root / "a.py").write_text("x = 1\n", encoding="utf-8")
    (root / "build").mkdir()
    (root / "build" / "skip.py").write_text("def broken(:\n", encoding="utf-8")
    assert bt.main() == 0
    out = capsys.readouterr().out
    assert "PYTHON_COMPILE=PASS files=1" in out and "BUILD_TEST=PASS" in out
    assert calls == []


def test_python_stack_with_extra_steps(repo):
    root, calls = repo
    write_manifest(root, "python-bare")
    (root / "tools").mkdir()
    (root / "tools" / "extra_build_steps.py").write_text("print('extra')\n", encoding="utf-8")
    assert bt.main() == 0
    assert calls[-1][0] == (sys.executable, str(root / "tools" / "extra_build_steps.py"))


def test_node_stack_installs_or_reuses(repo, capsys):
    root, calls = repo
    write_manifest(root, "node")
    assert bt.main() == 0
    names = [c[0][1:] for c in calls]
    assert names[0] == ("ci", "--ignore-scripts")
    assert ("run", "typecheck", "--if-present") in names and ("test", "--if-present") in names and ("run", "lint", "--if-present") in names
    calls.clear()
    (root / "node_modules").mkdir()
    assert bt.main() == 0
    assert "NODE_DEPENDENCIES=REUSED" in capsys.readouterr().out
    assert ("ci", "--ignore-scripts") not in [c[0][1:] for c in calls]


def test_rust_and_go_stacks(repo):
    root, calls = repo
    write_manifest(root, "rust")
    bt.main()
    assert calls[-1][0] == ("cargo", "build", "--all-targets")
    write_manifest(root, "go")
    bt.main()
    assert calls[-1] == (("go", "build", "./..."), root)
    (root / "src").mkdir()
    (root / "src" / "go.mod").write_text("module x\n", encoding="utf-8")
    bt.main()
    assert calls[-1] == (("go", "build", "./..."), root / "src")


def test_android_stack(repo, monkeypatch):
    root, calls = repo
    write_manifest(root, "android")
    monkeypatch.setattr(bt.os, "name", "nt")
    bt.main()
    assert calls[-1][0][0].endswith("gradlew.bat") and "assembleDebug" in calls[-1][0]


def test_android_stack_marks_wrapper_executable(repo, monkeypatch):
    root, calls = repo
    write_manifest(root, "android")
    (root / "gradlew").write_text("#!/bin/sh\n", encoding="utf-8")
    monkeypatch.setattr(bt.os, "name", "posix")
    bt.main()
    assert calls[-1][0][0] == str(root / "./gradlew")


def test_flutter_stack_targets(repo, monkeypatch, capsys):
    root, calls = repo
    write_manifest(root, "flutter")
    monkeypatch.setattr(bt.os, "name", "posix")
    bt.main()
    assert calls[-1][0][1] == "analyze"
    assert "FLUTTER_BUILD=SKIPPED" in capsys.readouterr().out

    monkeypatch.setattr(bt, "ROOT", root.parent / "HYDRA-UMC-DSI")
    (root.parent / "HYDRA-UMC-DSI").mkdir()
    (root.parent / "HYDRA-UMC-DSI" / "hydra-umc.project.json").write_text(json.dumps({"name": "x", "stack": "flutter"}), encoding="utf-8")
    monkeypatch.setattr(bt.sys, "platform", "linux")
    bt.main()
    assert calls[-1][0][1:] == ("build", "linux")
    monkeypatch.setattr(bt.os, "name", "nt")
    bt.main()
    assert calls[-1][0][1:] == ("build", "windows")

    ios = root.parent / "HYDRA-UMC-IOS-CONTROL"
    ios.mkdir()
    (ios / "hydra-umc.project.json").write_text(json.dumps({"name": "x", "stack": "flutter"}), encoding="utf-8")
    monkeypatch.setattr(bt, "ROOT", ios)
    monkeypatch.setattr(bt.sys, "platform", "darwin")
    bt.main()
    assert calls[-1][0][1:] == ("build", "ios", "--no-codesign")


def test_firmware_stack(repo, monkeypatch, capsys):
    root, calls = repo
    write_manifest(root, "firmware-c")
    with pytest.raises(SystemExit):
        bt.main()
    assert "missing build_firmware.sh" in capsys.readouterr().err
    (root / "build_firmware.sh").write_text("true\n", encoding="utf-8")
    monkeypatch.setattr(bt.os, "name", "posix")
    bt.main()
    assert calls[-1][0] == ("bash", "build_firmware.sh")
    monkeypatch.setattr(bt.os, "name", "nt")
    bt.main()
    assert calls[-1][0][0] == "wsl.exe" and "HYDRA_UMC_CI=1" in calls[-1][0]


def test_locked_stack_is_skipped_never_passed(repo, monkeypatch, capsys):
    root, calls = repo
    write_manifest(root, "rust")
    monkeypatch.setattr(bt, "local_build_refusal", lambda env=None: "locked here")
    assert bt.main() == 2
    assert "BUILD_TEST=SKIPPED locked here" in capsys.readouterr().out
    assert calls == []


def test_manifest_problems(repo, capsys):
    root, calls = repo
    with pytest.raises(SystemExit):
        bt.main()
    assert "cannot read project manifest" in capsys.readouterr().err
    write_manifest(root, 5)
    with pytest.raises(SystemExit):
        bt.main()
    assert "stack must be a string" in capsys.readouterr().err
    write_manifest(root, "cobol")
    with pytest.raises(SystemExit):
        bt.main()
    assert "unsupported stack" in capsys.readouterr().err


def test_run_reports_each_failure(tmp_path, monkeypatch, capsys):
    monkeypatch.undo()
    good = bt.subprocess.run

    def raiser(error):
        def inner(command, **kwargs):
            raise error

        return inner

    monkeypatch.setattr(bt.subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(a, 0))
    bt.run("x", "y", cwd=tmp_path)
    assert "+ x y" in capsys.readouterr().out
    for error, text in (
        (subprocess.TimeoutExpired("x", 1), "timed out"),
        (FileNotFoundError(), "command not found"),
        (subprocess.CalledProcessError(3, "x"), "exit code 3"),
    ):
        monkeypatch.setattr(bt.subprocess, "run", raiser(error))
        with pytest.raises(SystemExit):
            bt.run("x", cwd=tmp_path)
        assert text in capsys.readouterr().err
    monkeypatch.setattr(bt.subprocess, "run", good)


def test_fallback_refusal_rule(monkeypatch):
    # the rule the helper-less repositories keep: CI or ALLOW_LOCAL_BUILD lifts the lock
    import importlib

    blocked = sys.modules.pop("local_build", None)
    sys.modules["local_build"] = None  # an import of it now raises ImportError
    try:
        fresh = importlib.reload(bt)
        assert fresh.local_build_refusal({}) is not None
        assert fresh.local_build_refusal({"ALLOW_LOCAL_BUILD": "1"}) is None
        assert fresh.local_build_refusal({"CI": "true"}) is None
        assert fresh.local_build_refusal({"CI": "0"}) is not None
    finally:
        if blocked is not None:
            sys.modules["local_build"] = blocked
        else:
            sys.modules.pop("local_build", None)
        importlib.reload(bt)
