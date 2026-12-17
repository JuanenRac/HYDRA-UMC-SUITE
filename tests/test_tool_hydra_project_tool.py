# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_hydra_project_tool.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/hydra_project_tool.py on small repositories made in a temporary folder, with the processes it starts replaced by doubles: the version, the bump, the status, the doctor and the coverage."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import hydra_project_tool as hp  # noqa: E402

MANIFEST = {
    "schema_version": 1, "ecosystem": "HYDRA-UMC", "name": "HYDRA-UMC-DEMO", "version": "0.8.1.0", "role": "tool", "stack": ["python"], "technologies": [],
    "deployment_target": "user-pc", "maturity": "functional", "family": "tools", "parent": None, "build": {}, "notes": "", "native_version": {},
}

BUMP_STUB = "def next_version(version):\n    parts = [int(x) for x in version.split('.')]\n    parts[-1] += 1\n    return '.'.join(str(x) for x in parts)\n"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def make_repo(tmp_path: Path, manifest: dict | None = None, name: str = "HYDRA-UMC-DEMO") -> Path:
    root = tmp_path / name
    data = dict(MANIFEST, name=name)
    data.update(manifest or {})
    write(root / "hydra-umc.project.json", json.dumps(data))
    return root


def done(code: int = 0, out: str = "", err: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], code, out, err)


def test_seconds_come_from_the_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for value, expected in (("5", 5.0), ("0", 9.0), ("-1", 9.0), ("inf", 9.0), ("x", 9.0), ("", 9.0)):
        monkeypatch.setenv("HYDRA_TEST_SECONDS", value)
        assert hp._seconds_from_environment("HYDRA_TEST_SECONDS", 9.0) == expected
    monkeypatch.delenv("HYDRA_TEST_SECONDS")
    assert hp._seconds_from_environment("HYDRA_TEST_SECONDS", 9.0) == 9.0


def test_versions(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    assert hp.declared_version(root) == "0.8.1.0" and hp.next_version(root) is None
    write(root / "bump_manifest_version.py", BUMP_STUB)
    assert hp.next_version(root) == "0.8.1.1"
    assert [hp._version_key(v) for v in ("0.8.1", "0.10.0.2")] == [(0, 8, 1), (0, 10, 0, 2)]


def test_commands_run_with_a_time_limit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert hp._run([sys.executable, "-c", "pass"], tmp_path) == 0
    monkeypatch.setattr(hp, "COMMAND_TIMEOUT_S", 0.2)
    assert hp._run([sys.executable, "-c", "import time; time.sleep(5)"], tmp_path) == 124
    assert "timed out after 0.2 s" in capsys.readouterr().err
    monkeypatch.setattr(hp, "GIT_TIMEOUT_S", 0.05)

    def slow(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired("git", 0.05)

    monkeypatch.setattr(hp.subprocess, "run", slow)
    result = hp._git(tmp_path, "status")
    assert result.returncode == 124 and "timed out" in result.stderr
    monkeypatch.undo()
    # a folder that is not a checkout cannot be asked whether it is clean
    monkeypatch.setattr(hp, "_git", lambda root, *args: done(128))
    with pytest.raises(SystemExit):
        hp.dirty_files(tmp_path)
    monkeypatch.setattr(hp, "_git", lambda root, *args: done(0, " M a.py\n\n?? b.py\n"))
    assert hp.dirty_files(tmp_path) == [" M a.py", "?? b.py"]
    monkeypatch.setattr(hp, "_git", lambda root, *args: done(0, "v0.8.1.0\nv0.8.0.9\nvbeta\n"))
    assert hp.last_tag_version(tmp_path) == "0.8.1.0"
    monkeypatch.setattr(hp, "_git", lambda root, *args: done(0, ""))
    assert hp.last_tag_version(tmp_path) is None


def test_a_check_must_not_bump(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    assert hp.non_mutating("ci_validate.py", root) == 1 and "tools/ci_validate.py is missing" in capsys.readouterr().err
    write(root / "tools" / "ci_validate.py", "")
    seen: dict[str, object] = {}

    def quiet(command: list[str], where: Path, env: dict[str, str] | None = None) -> int:
        seen["env"] = env
        return 3

    monkeypatch.setattr(hp, "_run", quiet)
    assert hp.non_mutating("ci_validate.py", root) == 3 and seen["env"]["HYDRA_UMC_CI"] == "1"  # type: ignore[index]

    def bumper(command: list[str], where: Path, env: dict[str, str] | None = None) -> int:
        write(root / "hydra-umc.project.json", json.dumps(dict(MANIFEST, version="0.8.1.1")))
        return 0

    monkeypatch.setattr(hp, "_run", bumper)
    assert hp.non_mutating("ci_validate.py", root) == 1 and "changed the version 0.8.1.0 -> 0.8.1.1" in capsys.readouterr().err


@pytest.mark.parametrize(
    "file,text,expected",
    [
        ("Cargo.toml", 'version = "0.8.1+0"\n', None),
        ("Cargo.toml", 'version = "0.8.1.0"\n', "cannot build"),
        ("Cargo.toml", "name = 'x'\n", "has no version line"),
        ("app/pubspec.yaml", "version: 0.8.1+3\n", None),
        ("app/pubspec.yaml", "version: 0.8.1.0\n", "must look like a.b.c+N"),
        ("package.json", '{\n  "version": "0.8.1"\n}\n', None),
        ("package.json", '{\n  "version": "0.8"\n}\n', "must look like a.b.c"),
    ],
)
def test_the_native_version_of_a_toolchain(tmp_path: Path, file: str, text: str, expected: str | None) -> None:
    root = make_repo(tmp_path, {"native_version": {"file": file}})
    write(root / file, text)
    problem = hp.native_version_problem(root)
    assert (problem is None) if expected is None else (problem is not None and expected in problem)


def test_native_version_edge_cases(tmp_path: Path) -> None:
    root = make_repo(tmp_path, {"native_version": {"file": "Cargo.toml"}})
    assert "has no version line" in (hp.native_version_problem(root) or "")   # the file is not there
    other = make_repo(tmp_path, {"native_version": {"file": "build.gradle"}}, name="HYDRA-UMC-OTHER")
    assert hp.native_version_problem(other) is None
    assert hp.native_version_problem(tmp_path / "nothing") is None
    write(other / "hydra-umc.project.json", "{")
    assert hp.native_version_problem(other) is None


def test_the_bump(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    commands: list[list[str]] = []
    new_version = {"value": "0.8.1.1"}

    def fake_run(command: list[str], where: Path, env: dict[str, str] | None = None) -> int:
        commands.append([Path(part).name for part in command[1:]])
        assert env is not None and "HYDRA_UMC_CI" not in env
        write(root / "hydra-umc.project.json", json.dumps(dict(MANIFEST, version=new_version["value"])))
        return 0

    monkeypatch.setattr(hp, "_run", fake_run)
    monkeypatch.setattr(hp, "dirty_files", lambda where: [])
    # neither bump script: the repository cannot be bumped
    assert hp.bump(root) == 1 and "neither bump_version.py nor bump_manifest_version.py" in capsys.readouterr().err
    write(root / "bump_manifest_version.py", BUMP_STUB)
    assert hp.bump(root, dry_run=True) == 0 and "0.8.1.0 -> 0.8.1.1 (dry run" in capsys.readouterr().out
    assert hp.bump(root) == 0 and commands == [["bump_manifest_version.py"]] and "PROJECT_TOOL=BUMPED 0.8.1.0 -> 0.8.1.1" in capsys.readouterr().out
    # a script of its own, then the sync, then the version code of an Android project
    commands.clear()
    write(root / "bump_version.py", "")
    write(root / "bump_version_code.py", "")
    new_version["value"] = "0.8.1.1"
    write(root / "hydra-umc.project.json", json.dumps(MANIFEST))
    assert hp.bump(root) == 0
    assert commands == [["bump_version.py"], ["bump_manifest_version.py", "--sync"], ["bump_version_code.py"]]
    # a bump that lands on another version is refused; so is a step that fails; a dirty tree too
    new_version["value"] = "0.9.0.0"
    write(root / "hydra-umc.project.json", json.dumps(MANIFEST))
    assert hp.bump(root) == 1 and "expected 0.8.1.1 after the bump but the manifest says 0.9.0.0" in capsys.readouterr().err
    monkeypatch.setattr(hp, "_run", lambda command, where, env=None: 1)
    assert hp.bump(root) == 1 and "the bump step failed" in capsys.readouterr().err
    monkeypatch.setattr(hp, "dirty_files", lambda where: [f" M f{i}" for i in range(12)])
    assert hp.bump(root) == 1
    err = capsys.readouterr().err
    assert "working tree is not clean" in err and err.count(" M f") == 10
    # --allow-dirty goes on; a native version file that the toolchain rejects is reported after it
    monkeypatch.setattr(hp, "_run", fake_run)
    new_version["value"] = "0.8.1.1"
    write(root / "hydra-umc.project.json", json.dumps(dict(MANIFEST, native_version={"file": "Cargo.toml"})))
    write(root / "Cargo.toml", 'version = "0.8.1.1"\n')
    new_version["value"] = "0.8.1.1"

    def fake_run_keeping_native(command: list[str], where: Path, env: dict[str, str] | None = None) -> int:
        write(root / "hydra-umc.project.json", json.dumps(dict(MANIFEST, version="0.8.1.1", native_version={"file": "Cargo.toml"})))
        return 0

    monkeypatch.setattr(hp, "_run", fake_run_keeping_native)
    assert hp.bump(root, allow_dirty=True) == 1 and "cannot build" in capsys.readouterr().err


def test_the_status(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    monkeypatch.setattr(hp, "dirty_files", lambda where: [])
    monkeypatch.setattr(hp, "last_tag_version", lambda where: "0.8.1.0")
    assert hp.status(root) == 0
    assert "version 0.8.1.0; last tag 0.8.1.0; working tree clean" in capsys.readouterr().out
    monkeypatch.setattr(hp, "last_tag_version", lambda where: "0.9.0.0")
    monkeypatch.setattr(hp, "dirty_files", lambda where: [" M a"])
    assert hp.status(root) == 1
    out = capsys.readouterr().out
    assert "older than the last tag 0.9.0.0" in out and "working tree is not clean" in out and "dirty (1 files)" in out
    monkeypatch.setattr(hp, "last_tag_version", lambda where: None)
    monkeypatch.setattr(hp, "dirty_files", lambda where: [])
    assert hp.status(root) == 0 and "last tag none" in capsys.readouterr().out


def test_doctor_manifest(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    assert hp.doctor_manifest(root, {}) == []
    bad = make_repo(tmp_path, {"ecosystem": "X", "name": "other", "version": "1.2", "role": "wizard", "maturity": "done", "deployment_target": "moon"}, name="HYDRA-UMC-BAD")
    found = " | ".join(problem for problem, _ in hp.doctor_manifest(bad, {}))
    assert "ecosystem is 'X'" in found and "differs from the directory" in found and "version '1.2'" in found and "role 'wizard' is not one of" in found
    assert "maturity 'done'" in found and "deployment_target 'moon'" in found
    write(bad / "hydra-umc.project.json", json.dumps({"ecosystem": "HYDRA-UMC", "name": "HYDRA-UMC-BAD", "version": "0.1.0"}))
    assert "the manifest lacks schema_version" in hp.doctor_manifest(bad, {})[0][0]
    write(bad / "hydra-umc.project.json", "{")
    assert "cannot be read" in hp.doctor_manifest(bad, {})[0][0]
    cargo = make_repo(tmp_path, {"native_version": {"file": "Cargo.toml"}}, name="HYDRA-UMC-CARGO")
    write(cargo / "Cargo.toml", 'version = "1.0.0.0"\n')
    assert any("cannot build" in problem for problem, _ in hp.doctor_manifest(cargo, {}))


def test_doctor_readme(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    assert hp.doctor_readme(root, {})[0][0] == "tools/universal_readme_check.py is missing"
    write(root / "tools" / "universal_readme_check.py", "def check_repository(root):\n    return ['problem %d' % i for i in range(8)]\n")
    found = hp.doctor_readme(root, {})
    assert len(found) == 7 and found[0][0] == "problem 0" and "and 2 more README problems" in found[-1][0]
    write(root / "tools" / "universal_readme_check.py", "def check_repository(root):\n    return []\n")
    assert hp.doctor_readme(root, {}) == []


def test_doctor_changelog(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    assert "cannot be read" in hp.doctor_changelog(root, {})[0][0]
    write(root / "CHANGELOG.md", "# Changelog\n\nnothing\n")
    assert "no version heading" in hp.doctor_changelog(root, {})[0][0]
    write(root / "CHANGELOG.md", "# Changelog\n\n## [0.8.0.9]\n\n- old\n")
    assert "newest CHANGELOG heading is 0.8.0.9 but the manifest says 0.8.1.0" in hp.doctor_changelog(root, {})[0][0]
    write(root / "CHANGELOG.md", "# Changelog\n\n## [0.8.1.0]\n\n### Added\n\n## [0.8.0.9]\n\n- old\n")
    assert "has no note under it" in hp.doctor_changelog(root, {})[0][0]
    write(root / "CHANGELOG.md", "# Changelog\n\n## [0.8.1.0]\n\n- a note\n\n## [0.8.0.9]\n\n- old\n")
    assert hp.doctor_changelog(root, {}) == []
    write(root / "CHANGELOG.md", "## 0.8.1.0\n\n- a note\n")
    assert hp.doctor_changelog(root, {}) == []


def test_doctor_glance(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    with pytest.raises(hp.Skipped):
        hp.doctor_glance(root, {})
    docs = tmp_path / "HYDRA-UMC-DOCS"
    write(docs / "tools" / "make_glance.py", "import sys\nprint('stale line one')\nprint('stale line two')\nsys.exit(1)\n")
    assert hp._sibling(root, "HYDRA-UMC-DOCS", "HYDRA_UMC_DOCS_DIR", {}) == docs
    assert hp._sibling(root, "HYDRA-UMC-DOCS", "HYDRA_UMC_DOCS_DIR", {"HYDRA_UMC_DOCS_DIR": str(tmp_path / "nowhere")}) is None
    assert "cannot be read" in hp.doctor_glance(root, {})[0][0]
    write(docs / "data" / "glance.json", json.dumps({"repos": {"HYDRA-UMC-OTHER": {}}}))
    with pytest.raises(hp.Skipped):
        hp.doctor_glance(root, {})
    write(docs / "data" / "glance.json", json.dumps({"repos": {"HYDRA-UMC-DEMO": {}}}))
    found = hp.doctor_glance(root, {})
    assert "the At a glance section is stale: stale line one; stale line two" in found[0][0] and "make_glance.py --apply --repo HYDRA-UMC-DEMO" in found[0][1]
    write(docs / "tools" / "make_glance.py", "print('fine')\n")
    assert hp.doctor_glance(root, {}) == []
    monkeypatch.setattr(hp.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(subprocess.TimeoutExpired("x", 1)))
    assert "timed out" in hp.doctor_glance(root, {})[0][0]


def test_doctor_shared_tools(tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    with pytest.raises(hp.Skipped):
        hp.doctor_shared_tools(root, {})
    sdk = tmp_path / "HYDRA-UMC-SDK"
    write(sdk / "tools" / "sync_repo_tools.py", "X = 1\n")
    with pytest.raises(hp.Skipped):
        hp.doctor_shared_tools(root, {})
    write(sdk / "tools" / "sync_repo_tools.py", "def drift_of_repository(root):\n    return ['tools/a.py', 'tools/b.py']\n")
    found = hp.doctor_shared_tools(root, {})
    assert [problem for problem, _ in found] == ["tools/a.py differs from the shared copy", "tools/b.py differs from the shared copy"]
    # in the SDK itself the checkout is the repository
    assert len(hp.doctor_shared_tools(sdk, {})) == 2


def test_doctor_sdk_pin(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    root = make_repo(tmp_path)
    assert hp.sdk_references(root) == [] and hp.doctor_sdk_pin(root, {}) == []
    write(root / "requirements.txt", "git+https://github.com/JuanenRac/HYDRA-UMC-SDK.git@v0.8.0.0\n")
    write(root / "pyproject.toml", 'dep = "x @ git+https://github.com/JuanenRac/HYDRA-UMC-SDK.git@main"\n')
    write(root / ".github" / "workflows" / "ci.yml", "      with:\n        repository: JuanenRac/HYDRA-UMC-SDK\n        path: sdk\n        ref: v0.7.0.0\n  b:\n    uses: x\n  - repository: JuanenRac/HYDRA-UMC-SDK, ref: v0.8.0.0\n")
    references = hp.sdk_references(root)
    assert ("requirements.txt", "v0.8.0.0") in references and ("pyproject.toml", "main") in references and (".github/workflows/ci.yml", "v0.7.0.0") in references
    # with no checkout of the SDK only the pins that are not tags are told
    found = hp.doctor_sdk_pin(root, {})
    assert [problem for problem, _ in found] == ["pyproject.toml names the SDK by 'main', not by a release tag"]
    # with a checkout, the pins behind its newest tag too
    (tmp_path / "HYDRA-UMC-SDK").mkdir()
    monkeypatch.setattr(hp, "_newest_sdk_tag", lambda sdk: "v0.8.0.0")
    found = [problem for problem, _ in hp.doctor_sdk_pin(root, {})]
    assert any("pins the SDK at v0.7.0.0; the newest release is v0.8.0.0" in p for p in found) and any("'main'" in p for p in found)
    write(root / "pyproject.toml", "")
    write(root / ".github" / "workflows" / "ci.yml", "")
    monkeypatch.setattr(hp, "_newest_sdk_tag", lambda sdk: None)
    with pytest.raises(hp.Skipped):
        hp.doctor_sdk_pin(root, {})
    assert hp.doctor_sdk_pin(tmp_path / "HYDRA-UMC-SDK", {}) == []


def test_the_newest_tag_of_the_sdk(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(hp.subprocess, "run", lambda *a, **k: done(0, "v0.8.0.9\nv0.10.0.0\nnightly\nv0.9.0.0\n"))
    assert hp._newest_sdk_tag(tmp_path) == "v0.10.0.0"
    monkeypatch.setattr(hp.subprocess, "run", lambda *a, **k: done(0, "nightly\n"))
    assert hp._newest_sdk_tag(tmp_path) is None
    monkeypatch.setattr(hp.subprocess, "run", lambda *a, **k: (_ for _ in ()).throw(subprocess.TimeoutExpired("git", 1)))
    assert hp._newest_sdk_tag(tmp_path) is None


def test_the_doctor_prints_each_check(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    write(root / "tools" / "universal_readme_check.py", "def check_repository(root):\n    return []\n")
    write(root / "CHANGELOG.md", "## 0.8.0.9\n- x\n")
    assert hp.doctor(root, {}) == 1
    out = capsys.readouterr().out
    assert "OK    manifest" in out and "OK    readme" in out and "SKIP  glance" in out and "FIX   changelog:" in out and "-> promote the unreleased notes" in out
    assert "SKIP  shared tools" in out and "SKIP  sdk pin" not in out and "DOCTOR=FAIL 1" in out
    write(root / "CHANGELOG.md", "## 0.8.1.0\n\n- x\n")
    assert hp.doctor(root, {}) == 0 and "DOCTOR=PASS" in capsys.readouterr().out
    monkeypatch.setenv("HYDRA_UMC_SDK_DIR", str(tmp_path / "nowhere"))
    assert hp.doctor(root) == 0


def test_the_figures_of_a_coverage_run() -> None:
    profile = "mode: set\na.go:1.1,2.2 4 1\na.go:3.1,4.2 6 0\nb.go:1.1,2.2 10 3\nbad line\n"
    assert hp.parse_go_profile(profile) == pytest.approx(70.0)
    assert hp.parse_go_profile("mode: set\n") is None
    assert hp.parse_node_total("ℹ all files  |  81.25 | 70 | 90 |") == 81.25
    assert hp.parse_node_total("nothing") is None


def test_measuring_each_stack(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    calls: list[list[str]] = []

    def python_run(command: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        if "json" in command:
            return done(0, json.dumps({"totals": {"percent_covered": 88.5}}))
        return done(0)

    monkeypatch.setattr(hp, "_capture", python_run)
    assert hp.measure_coverage({"stack": "python", "source": "pkg", "pythonpath": "src"}, tmp_path) == 88.5
    assert any("--source=pkg" in command for command in calls)
    # the coverage tool is not installed, or its report is not JSON
    monkeypatch.setattr(hp, "_capture", lambda command, cwd, env=None: done(1, "", "No module named coverage"))
    assert hp.measure_coverage({"stack": "python", "source": "pkg"}, tmp_path) is None
    monkeypatch.setattr(hp, "_capture", lambda command, cwd, env=None: done(0, "not json"))
    assert hp.measure_coverage({"stack": "python", "source": "pkg"}, tmp_path) is None

    def go_run(command: list[str], cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
        target = next(part.split("=", 1)[1] for part in command if part.startswith("-coverprofile="))
        Path(target).write_text("mode: set\na.go:1.1,2.2 5 1\n", encoding="utf-8")
        return done(0)

    monkeypatch.setattr(hp, "_capture", go_run)
    assert hp.measure_coverage({"stack": "go"}, tmp_path) == 100.0
    monkeypatch.setattr(hp, "_capture", lambda command, cwd, env=None: done(0))
    assert hp.measure_coverage({"stack": "go"}, tmp_path) is None
    monkeypatch.setattr(hp, "_capture", lambda command, cwd, env=None: done(0, "all files | 50.0 | 1 | 1 |"))
    assert hp.measure_coverage({"stack": "node"}, tmp_path) == 50.0
    assert hp.measure_coverage({"stack": "rust"}, tmp_path) is None


def test_capture_has_a_time_limit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    assert hp._capture([sys.executable, "-c", "print('hi')"], tmp_path).stdout.strip() == "hi"
    monkeypatch.setattr(hp, "COMMAND_TIMEOUT_S", 0.2)
    slow = hp._capture([sys.executable, "-c", "import time; time.sleep(5)"], tmp_path)
    assert slow.returncode == 124 and "timed out" in slow.stderr


def test_the_coverage_command(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_repo(tmp_path)
    assert hp.coverage(root) == 0 and "COVERAGE=SKIP" in capsys.readouterr().out
    write(root / "tools" / "coverage_floor.json", "{")
    assert hp.coverage(root) == 1 and "COVERAGE=FAIL" in capsys.readouterr().err
    write(root / "tools" / "coverage_floor.json", json.dumps([{"stack": "python", "floor": 80}, {"stack": "go", "workdir": "svc", "floor": 50}, {"stack": "node", "floor": 90}]))
    figures = {"python": 85.0, "go": None, "node": 70.0}
    measure = lambda entry, where: figures[entry["stack"]]  # noqa: E731
    assert hp.coverage(root, measure=measure) == 0
    out = capsys.readouterr().out
    assert "OK    python:.: 85.0% (floor 80%)" in out and "SKIP  go:svc" in out and "WARN  node:.: 70.0% is below the floor of 90%" in out and "COVERAGE=WARN 1 below the floor" in out
    assert hp.coverage(root, strict=True, measure=measure) == 1
    figures["node"] = 95.0
    assert hp.coverage(root, strict=True, measure=measure) == 0 and "COVERAGE=PASS" in capsys.readouterr().out


def test_the_command_line(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    ran: list[str] = []
    monkeypatch.setattr(hp, "non_mutating", lambda script, root=hp.ROOT: ran.append(script) or (1 if script == "build_test.py" and "fail" in ran else 0))
    assert hp.main(["validate"]) == 0 and hp.main(["test"]) == 0 and hp.main(["ci"]) == 0
    assert ran == ["ci_validate.py", "build_test.py", "ci_validate.py", "build_test.py"]
    monkeypatch.setattr(hp, "declared_version", lambda root=hp.ROOT: "1.2.3.4")
    monkeypatch.setattr(hp, "next_version", lambda root=hp.ROOT: None)
    assert hp.main(["version"]) == 0 and "1.2.3.4 (next decided by the repository own bump script)" in capsys.readouterr().out
    monkeypatch.setattr(hp, "status", lambda: 7)
    monkeypatch.setattr(hp, "doctor", lambda: 8)
    monkeypatch.setattr(hp, "coverage", lambda strict=False: 9 if strict else 4)
    monkeypatch.setattr(hp, "bump", lambda allow_dirty=False, dry_run=False: 5 if dry_run else (6 if allow_dirty else 0))
    assert [hp.main(["status"]), hp.main(["doctor"]), hp.main(["coverage"]), hp.main(["coverage", "--strict"])] == [7, 8, 4, 9]
    assert [hp.main(["bump"]), hp.main(["bump", "--allow-dirty"]), hp.main(["bump", "--dry-run"])] == [0, 6, 5]
