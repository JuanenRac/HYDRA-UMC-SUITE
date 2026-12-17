# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_status_lights.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/status_lights.py on small repositories made in a temporary folder: the table of the README, the ceiling of each light, the checks, the sources of the generators and the command line."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import status_lights as sl  # noqa: E402

G, Y, O, R, W = sl.GREEN, sl.YELLOW, sl.ORANGE, sl.RED, sl.WHITE


def table(lights: list[str], labels=("Software", "Hardware", "Tests")) -> str:
    rows = "".join(f"| {label} | {light} | a note |\n" for label, light in zip(labels, lights, strict=True))
    return f"# Demo\n\n## \U0001F6A6 Project status\n\n| Part | Status | Notes |\n|---|---|---|\n{rows}\n## Next\n\ntext\n"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def make_repo(tmp_path: Path, lights: list[str], manifest: dict | None = None, name: str = "ARMOR-DEMO", tests: bool = True, ci: bool = True) -> Path:
    root = tmp_path / name
    root.mkdir()
    write(root / "demo.project.json", json.dumps(manifest if manifest is not None else {"maturity": "stable", "evidence": "bench"}))
    for language in sl.LANGUAGE_FILES:
        write(root / language, table(lights))
    if tests:
        write(root / "tests" / "test_a.py", "def test_a(): pass\n")
    if ci:
        write(root / ".github" / "workflows" / "ci.yml", "name: CI\n")
    return root


def test_kinds_of_rows_and_the_test_name() -> None:
    assert [sl.kind_of(x) for x in ("Integration", "Hardware", "Board bring-up", "Firmware on the board", "Tests", "Documentation", "Docs", "Software", "Licence")] == [
        "integration", "hardware", "hardware", "hardware", "tests", "docs", "docs", "software", "other"]
    for name in ("test_a.py", "a_test.go", "a.test.ts", "FooTest.kt", "x_test.rs"):
        assert sl.TEST_NAME.search(name), name
    assert not sl.TEST_NAME.search("contest.py")


def test_reading_and_rewriting_the_table() -> None:
    text = table([G, Y, O])
    first, rows = sl.read_table(text)  # type: ignore[misc]
    assert rows == [["Software", G, "a note"], ["Hardware", Y, "a note"], ["Tests", O, "a note"]]
    assert text.split("\n")[first].startswith("| Software")
    assert sl.lights_of(rows) == [G, Y, O] and sl.lights_of([["x"]]) == [""]
    assert sl.replace_lights(text, [R, R, G]).count(R) == 2
    assert sl.read_table(sl.replace_lights(text, [R, R, G]))[1][2][1] == G  # type: ignore[index]
    # no table, a table in a fence, only a header, the heading with the bulb of ideas, a second section that ends the first
    assert sl.read_table("# x\n\n## Other\n| a | b |\n") is None
    assert sl.read_table("```\n## \U0001F6A6 Project status\n| a | b |\n|---|---|\n| x | y |\n```\n") is None
    assert sl.read_table("## \U0001F6A6 Status\n\n| a | b |\n|---|---|\n") is None
    assert sl.read_table("## \U0001F4A1 Ideas\n\n| a | b |\n|---|---|\n| x | y |\n")[1] == [["x", "y"]]  # type: ignore[index]
    assert sl.read_table("## \U0001F6A6 Status\n\n| a | b |\n|---|---|\n| x | y |\n## \U0001F6A6 Again\n| q | r |\n|---|---|\n| z | w |\n")[1] == [["x", "y"]]  # type: ignore[index]
    assert sl.read_table("## \U0001F6A6 Status\n| a | b |\n|---|---|\n| x \\| z | y |\n")[1] == [["x \\| z", "y"]]  # type: ignore[index]


def test_the_ceiling_of_each_kind_of_row() -> None:
    bound = {"maturity": "stable", "evidence": "simulator"}
    assert sl.ceiling("hardware", bound, True, True, "unknown")[0] == O
    assert sl.ceiling("integration", {"evidence": "bench"}, True, True, "unknown") == (Y, "evidence bench")
    assert sl.ceiling("hardware", {"evidence": "field"}, True, True, "unknown")[0] == G
    assert sl.ceiling("hardware", {}, True, True, "unknown")[0] == O
    assert sl.ceiling("hardware", {"evidence": "strange"}, True, True, "unknown")[0] == O
    assert sl.ceiling("hardware", {"evidence": "none", "hardware_bound": False}, True, True, "unknown")[0] == G
    assert sl.ceiling("software", bound, False, True, "unknown") == (Y, "no tests in the repository")
    assert sl.ceiling("tests", bound, True, False, "unknown") == (Y, "no CI workflow")
    assert sl.ceiling("docs", bound, True, True, "red") == (Y, "the CI of the default branch is red")
    assert sl.ceiling("docs", bound, True, True, "green") == (G, "no limit")
    assert sl.ceiling("other", {"maturity": "Alpha", "evidence": "none"}, True, True, "green") == (Y, "maturity Alpha")


def test_what_a_repository_has(tmp_path: Path) -> None:
    repo = tmp_path / "x"
    repo.mkdir()
    assert not sl.has_tests(repo) and not sl.has_ci(repo)
    write(repo / "node_modules" / "p" / "test_x.py", "")
    assert not sl.has_tests(repo)
    write(repo / "tests", "a file named tests is not a folder")
    write(repo / "src" / "tests" / "data.txt", "x")
    assert sl.has_tests(repo)
    other = tmp_path / "y"
    write(other / "src" / "a.test.js", "")
    assert sl.has_tests(other)
    (other / ".github" / "workflows").mkdir(parents=True)
    assert not sl.has_ci(other)
    write(other / ".github" / "workflows" / "a.yaml", "")
    assert sl.has_ci(other)


class Ran:
    def __init__(self, stdout: str) -> None:
        self.stdout = stdout


@pytest.mark.parametrize(
    "stdout,expected",
    [
        (json.dumps([{"status": "completed", "conclusion": "success", "headBranch": "main"}]), "green"),
        (json.dumps([{"status": "in_progress", "headBranch": "main"}, {"status": "completed", "conclusion": "failure", "headBranch": "master"}]), "red"),
        (json.dumps([{"status": "completed", "conclusion": "success", "headBranch": "feature"}]), "unknown"),
        ("", "unknown"),
        ("not json", "unknown"),
    ],
)
def test_the_state_of_the_ci_comes_from_gh(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, stdout: str, expected: str) -> None:
    monkeypatch.setattr(sl.subprocess, "run", lambda *a, **k: Ran(stdout))
    assert sl.ci_state(tmp_path) == expected


def test_gh_that_is_not_there(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def missing(*args: object, **kwargs: object) -> Ran:
        raise FileNotFoundError("gh")

    monkeypatch.setattr(sl.subprocess, "run", missing)
    assert sl.ci_state(tmp_path) == "unknown"

    def slow(*args: object, **kwargs: object) -> Ran:
        raise subprocess.TimeoutExpired("gh", 60)

    monkeypatch.setattr(sl.subprocess, "run", slow)
    assert sl.ci_state(tmp_path) == "unknown"


def test_a_missing_manifest_or_table_stops_the_tool(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    empty = tmp_path / "EMPTY"
    empty.mkdir()
    with pytest.raises(SystemExit):
        sl.manifest_of(empty)
    assert "no *.project.json manifest" in capsys.readouterr().err
    write(empty / "a.project.json", "{ nope")
    with pytest.raises(SystemExit):
        sl.manifest_of(empty)
    assert "cannot read a.project.json" in capsys.readouterr().err
    write(empty / "a.project.json", "{}")
    with pytest.raises(SystemExit):
        sl.evaluate(empty, "off")
    assert "no README.md" in capsys.readouterr().err
    write(empty / "README.md", "# nothing\n")
    with pytest.raises(SystemExit):
        sl.evaluate(empty, "off")
    assert "no Project status table" in capsys.readouterr().err
    assert sl.run_in_ci(empty) == []
    write(empty / "README.md", table([G, G, G]))
    (empty / "a.project.json").unlink()
    assert "cannot be read" in sl.run_in_ci(empty)[0]


def test_the_checks_of_a_repository(tmp_path: Path) -> None:
    repo = make_repo(tmp_path, [G, G, G], {"maturity": "stable", "evidence": "simulator"})
    problems = sl.run_in_ci(repo)
    assert len(problems) == 1 and "'Hardware' is green but the ceiling is orange (evidence simulator)" in problems[0]
    # the same lights are fine for a repository with a bench evidence, up to yellow
    assert sl.run_in_ci(make_repo(tmp_path, [G, Y, G], {"evidence": "bench"}, name="ARMOR-B")) == []
    # no evidence, a made-up evidence, a light that is not a light, a white row where it does not apply, a language that differs
    no_evidence = make_repo(tmp_path, [Y, O, G], {}, name="ARMOR-C")
    assert any("has no 'evidence'" in p for p in sl.run_in_ci(no_evidence))
    odd = make_repo(tmp_path, ["x", W, W], {"evidence": "magic"}, name="ARMOR-D")
    found = " ".join(sl.run_in_ci(odd))
    assert "not one of" in found and "holds 'x', not a light" in found and "'Hardware' is white but the manifest does not say hardware_bound false" in found
    assert "'Tests' is white but a software, tests or documentation line always applies" in found
    unbound = make_repo(tmp_path, [G, W, G], {"evidence": "none", "hardware_bound": False}, name="ARMOR-E")
    assert sl.run_in_ci(unbound) == []
    write(repo / "README_deu.md", table([G, O, G]))
    (repo / "README_fra.md").write_text("# no table\n", encoding="utf-8")
    (repo / "README_ita.md").unlink()
    found = " ".join(sl.run_in_ci(repo))
    assert "README_deu.md: the lights differ from README.md" in found and "README_fra.md: no Project status table" in found
    # no tests, no CI: documentation and software cannot be green
    bare = make_repo(tmp_path, [G, O, G], {"evidence": "field"}, name="ARMOR-F", tests=False, ci=False)
    assert len([p for p in sl.run_in_ci(bare) if "ceiling is yellow" in p]) == 2


def test_hydra_rows_follow_glance_json(tmp_path: Path) -> None:
    docs = tmp_path / "HYDRA-UMC-DOCS" / "data"
    docs.mkdir(parents=True)
    write(docs / "glance.json", json.dumps({"repos": {"HYDRA-UMC-A": {"hardware": "not_applicable"}, "HYDRA-UMC-B": {"hardware": "bench"}, "HYDRA-UMC-C": {"hardware": "not_run"}, "HYDRA-UMC-D": {"hardware": "simulated"}, "HYDRA-UMC-E": "x"}}))
    assert sl.is_hydra(tmp_path / "HYDRA-UMC") and sl.is_hydra(tmp_path / "HYDRA-UMC-A") and not sl.is_hydra(tmp_path / "ARMOR-A")
    a = make_repo(tmp_path, [G, G, G], {"evidence": "none"}, name="HYDRA-UMC-A")
    assert any("needs \"hardware_bound\": false" in p for p in sl.run_in_ci(a))
    write(a / "demo.project.json", json.dumps({"evidence": "none", "hardware_bound": False}))
    problems = sl.run_in_ci(a)
    assert len(problems) == 1 and "has no hardware: it is white" in problems[0]
    b = make_repo(tmp_path, [G, Y, G], {"evidence": "simulator", "hardware_bound": False}, name="HYDRA-UMC-B")
    found = " ".join(sl.run_in_ci(b))
    assert "manifest says hardware_bound false but glance.json holds hardware 'bench'" in found and "expected bench" in found
    c = make_repo(tmp_path, [G, O, G], {"evidence": "field"}, name="HYDRA-UMC-C")
    assert "expected none or host-test" in " ".join(sl.run_in_ci(c))
    assert sl.hydra_problems(make_repo(tmp_path, [G, O, G], {"evidence": "simulator"}, name="HYDRA-UMC-D"), {"evidence": "simulator"}) == []
    assert sl.hydra_entry(tmp_path / "HYDRA-UMC-E") is None and sl.hydra_entry(tmp_path / "ARMOR-X") is None
    write(docs / "glance.json", "{")
    assert sl.hydra_entry(tmp_path / "HYDRA-UMC-A") is None


def test_apply_lowers_the_lights_in_every_readme(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_repo(tmp_path, [G, G, G], {"evidence": "simulator"})
    state = sl.evaluate(repo, "off")
    assert sl.apply(repo, state, False) == 8
    assert sl.lights_of(sl.read_table((repo / "README_jpn.md").read_text(encoding="utf-8"))[1]) == [G, O, G]  # type: ignore[index]
    assert "Hardware: green -> orange (evidence simulator)" in capsys.readouterr().out
    assert sl.apply(repo, sl.evaluate(repo, "off"), False) == 0
    # raising one step where the evidence allows it
    bench = make_repo(tmp_path, [G, O, G], {"evidence": "bench"}, name="ARMOR-UP")
    assert sl.apply(bench, sl.evaluate(bench, "off"), True) == 8
    assert sl.lights_of(sl.read_table((bench / "README.md").read_text(encoding="utf-8"))[1]) == [G, Y, G]  # type: ignore[index]
    # a language file with another number of rows stops it
    write(bench / "README_zho.md", table([G, G], labels=("Software", "Hardware")))
    with pytest.raises(SystemExit):
        sl.apply(bench, sl.evaluate(bench, "off"), True)
    assert "does not have the 3 rows" in capsys.readouterr().err


def test_the_source_of_the_armor_generator_follows_the_lights(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_repo(tmp_path, [G, G, G], {"evidence": "simulator"}, name="ARMOR-NODE-DEMO")
    source = write(tmp_path / "ARMOR-DOCS" / "tools" / "readme_src" / "repos" / "ARMOR_NODE_DEMO.py", 'FACTS = {\n    "status": [\n        ["software", "green"],\n        ["hardware", "green"],\n        ["tests", "green"],\n    ],\n}\n')
    assert sl.patch_armor_source(repo, [G, O, G]) == str(source)
    assert '["hardware", "orange"]' in source.read_text(encoding="utf-8") and '["tests", "green"]' in source.read_text(encoding="utf-8")
    assert sl.patch_armor_source(repo, [G, O, G]) is None   # nothing left to change
    with pytest.raises(SystemExit):
        sl.patch_armor_source(repo, [G, O])
    assert "3 rows in the source but 2 in the README" in capsys.readouterr().err
    assert sl.patch_armor_source(tmp_path / "ARMOR-NOSOURCE", [G]) is None
    write(source, "FACTS = {}\n")
    assert sl.patch_armor_source(repo, [G, O, G]) is None
    # --apply tells which sources it touched
    write(source, 'FACTS = {\n    "status": [["software", "green"], ["hardware", "green"], ["tests", "green"]],\n}\n')
    sl.apply(repo, sl.evaluate(repo, "off"), False)
    assert "source updated:" in capsys.readouterr().out and '["hardware", "orange"]' in source.read_text(encoding="utf-8")


def test_the_sources_of_the_tool_platform_generator(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    family = "URT" + "C"
    body = "| Part | Status | Notes |\n|---|---|---|\n| Software | " + G + " | a |\n| Hardware | " + G + " | b |\n"
    spec = write(tmp_path / (family + "-COMMON") / "spec" / "readme" / "sections.json", json.dumps({"sections": [
        {"id": "status_demo", "repos": [family + "-DEMO"], "body": {"en": body, "es": body}},
        {"id": "other", "repos": [family + "-DEMO"], "body": {"en": "x"}},
        {"id": "status_other", "repos": [family + "-ELSE"], "body": {"en": "x"}},
    ]}, indent=2) + "\n")
    repo = tmp_path / (family + "-DEMO")
    repo.mkdir()
    assert sl.patch_urtc_source(repo, [G, O]) == [str(spec)]
    data = json.loads(spec.read_text(encoding="utf-8"))
    assert "| Hardware | " + O in data["sections"][0]["body"]["en"] and "| Software | " + G in data["sections"][0]["body"]["es"]
    assert sl.patch_urtc_source(repo, [G, O]) == []
    with pytest.raises(SystemExit):
        sl.patch_urtc_source(repo, [G, O, O])
    assert "2 rows but 3 in the README" in capsys.readouterr().err
    # the table of its own docs repository
    status = write(tmp_path / (family + "-DOCS") / "src" / (family.lower() + "_docs") / "status.py",
                   'HEAD = 1\nOWN_ROWS = {\n    "en": [\n        ("Software", "' + G + '", "a"),\n        ("Hardware", "' + G + '", "b"),\n    ],\n    "es": [\n        ("Programa", "' + G + '", "a"),\n        ("Equipo", "' + G + '", "b"),\n    ],\n}\n')
    docs = tmp_path / (family + "-DOCS")
    assert sl.patch_urtc_source(docs, [Y, O]) == [str(status)]
    assert status.read_text(encoding="utf-8").count(O) == 2 and status.read_text(encoding="utf-8").count(Y) == 2
    with pytest.raises(SystemExit):
        sl.patch_urtc_source(docs, [Y])
    assert "2 rows in a language but 1 in the README" in capsys.readouterr().err


def test_the_command_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = make_repo(tmp_path, [G, G, G], {"evidence": "simulator"})
    assert sl.main(["--check", "--repo", str(repo)]) == 1
    captured = capsys.readouterr()
    assert "STATUS_LIGHTS=FAIL 1 problem(s)" in captured.err
    assert sl.main(["--suggest", "--repo", str(repo), "--ci", "off"]) == 0
    assert "Hardware: green is ABOVE its ceiling orange" in capsys.readouterr().out
    assert sl.main(["--apply", "--repo", str(repo), "--ci", "off"]) == 0
    assert "STATUS_LIGHTS=APPLIED ARMOR-DEMO: 8 README file(s) written" in capsys.readouterr().out
    assert sl.main(["--check", "--repo", str(repo)]) == 0
    assert "STATUS_LIGHTS=PASS ARMOR-DEMO" in capsys.readouterr().out
    # a row that could be better is suggested, never written
    low = make_repo(tmp_path, [Y, R, G], {"evidence": "field"}, name="ARMOR-LOW")
    assert sl.main(["--suggest", "--repo", str(low), "--ci", "off"]) == 0
    out = capsys.readouterr().out
    assert "Software: yellow could reach green" in out and "Hardware: red could reach green" in out
    # in the HYDRA family the lights are generated: --apply writes nothing
    hydra = make_repo(tmp_path, [G, G, G], {"evidence": "none"}, name="HYDRA-UMC-DEMO")
    assert sl.main(["--apply", "--repo", str(hydra)]) == 0
    assert "the lights are generated by HYDRA-UMC-DOCS" in capsys.readouterr().out
