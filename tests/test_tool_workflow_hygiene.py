# =============================================================================
# HYDRA-UMC-SUITE - tests/test_tool_workflow_hygiene.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""tools/workflow_hygiene.py on workflows written in a temporary folder: the six rules, how a workflow is read, the settings, the baseline and the command line."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import workflow_hygiene as wh  # noqa: E402

SHA = "0123456789abcdef0123456789abcdef01234567"

BAD = f"""name: Release build
on:
  push:
    tags: ["v*"]
  pull_request_target:
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ref: ${{{{ github.event.pull_request.head.sha }}}}
      - uses: JuanenRac/own@main
      - uses: ./local
      - uses: docker://alpine:3
      - uses: docker://alpine@sha256:abc
      - uses: some/thing
      - uses: other/act@{SHA}
      - run: echo ${{{{ secrets.TOKEN }}}}
      - run: |
          echo hi
          # ${{{{ secrets.IGNORED }}}}
          echo ${{{{ secrets.X }}}}
  call:
    uses: org/repo/.github/workflows/x.yml@v1
"""

GOOD = f"""name: Tests  # a comment
on: [push, "pull_request"]
permissions:
  contents: read
concurrency:
  group: x
jobs:
  test:
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - uses: actions/checkout@{SHA} # v4
      - run: python -m pytest
"""


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def by_rule(findings: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for f in findings:
        out.setdefault(f["rule"], []).append(f)
    return out


def test_the_six_rules_on_a_bad_workflow() -> None:
    found = by_rule(wh.check_workflow(Path("release.yml"), BAD))
    assert sorted(found) == ["no-concurrency", "no-permissions", "no-timeout", "prt-checkout", "secret-in-run", "unpinned-action"]
    messages = sorted(f["message"] for f in found["unpinned-action"])
    assert messages == ["actions/checkout@v4", "docker://alpine:3 (image without a digest)", "org/repo/.github/workflows/x.yml@v1", "some/thing (no version)"]
    assert [f["message"] for f in found["no-timeout"]] == ["job 'build' without timeout-minutes"]   # the job that calls a workflow needs none
    assert "pull_request.head.sha" in found["prt-checkout"][0]["message"] and found["prt-checkout"][0]["severity"] == "high"
    assert len(found["secret-in-run"]) == 2 and found["secret-in-run"][0]["line"] < found["secret-in-run"][1]["line"]
    assert all(f["file"] == "release.yml" for f in found["secret-in-run"])
    # an owner that is allowed needs no pin
    assert not [f for f in wh.check_workflow(Path("a.yml"), "permissions: read-all\njobs:\n  a:\n    timeout-minutes: 1\n    steps:\n      - uses: friend/tool@main\n", ("friend",)) if f["rule"] == "unpinned-action"]


def test_a_good_workflow_has_nothing_to_say() -> None:
    assert wh.check_workflow(Path("tests.yml"), GOOD) == []
    # windows line ends and comments are read the same
    assert wh.check_workflow(Path("tests.yml"), GOOD.replace("\n", "\r\n")) == []


def test_release_workflows_are_guessed_by_name_trigger_or_commands() -> None:
    def release(text: str, name: str = "x.yml") -> bool:
        return wh.Workflow(text, name).is_release()

    assert release("on: push\n", "publish.yml")
    assert release("on:\n  release:\n    types: [published]\n")
    assert release("name: Build and Publish\non: push\n")
    assert release("on:\n  push:\n    tags: ['v*']\n")
    assert release("on: push\njobs:\n  a:\n    steps:\n      - run: gh release create v1\n")
    assert release("on: push\njobs:\n  a:\n    steps:\n      - uses: softprops/action-gh-release@abc\n")
    assert not release("on: push\njobs:\n  a:\n    steps:\n      - run: echo hi\n")
    # a release with a concurrency group, at the top or in the job, is fine
    top = "name: Release\non: push\npermissions: {}\nconcurrency: x\njobs:\n  a:\n    timeout-minutes: 1\n"
    assert not [f for f in wh.check_workflow(Path("r.yml"), top) if f["rule"] == "no-concurrency"]
    in_job = "name: Release\non: push\npermissions: {}\njobs:\n  a:\n    concurrency: x\n    timeout-minutes: 1\n"
    assert not [f for f in wh.check_workflow(Path("r.yml"), in_job) if f["rule"] == "no-concurrency"]


def test_how_a_workflow_is_read() -> None:
    wf = wh.Workflow("on:\n  push:\n  pull_request:\njobs:\n  a:\n    steps:\n      - run: |\n          echo one\n          echo two\n      - run: echo three\n", "w.yml")
    assert [text for _, text in wf.run_bodies] == ["          echo one\n          echo two", "echo three"]
    assert wf.triggers() == {"push", "pull_request"}
    assert wh.Workflow('"on": [push, pull_request]\n').triggers() == {"push", "pull_request"}
    assert wh.Workflow("on: push\n").triggers() == {"push"}
    assert wh.Workflow("name: x\n").triggers() == set()
    assert wh.Workflow("on:\n  - push\n  - workflow_dispatch\njobs: {}\n").triggers() == {"push", "workflow_dispatch"}
    assert wf.top_level_keys() == {"on", "jobs"}
    jobs = wf.jobs()
    assert [j["name"] for j in jobs] == ["a"] and jobs[0]["uses"] is None
    assert wh.Workflow("name: x\n").jobs() == [] and wh.Workflow("jobs:\n").jobs() == []
    quoted = wh.Workflow('jobs:\n  "my job":\n    uses: a/b/.github/workflows/c.yml@v1\n  other:\n    timeout-minutes: 3\n').jobs()
    assert [j["name"] for j in quoted] == ["my job", "other"] and quoted[0]["uses"] and quoted[1]["keys"]["timeout-minutes"] == "3"
    assert wh.strip_comment("a: 'b # c' # d") == "a: 'b # c'"
    assert wh.strip_comment("# only") == "" and wh.strip_comment("x: 1#2") == "x: 1#2"
    assert wh.indent_of("   x") == 3


@pytest.mark.parametrize("name,eco", [("ARMOR-X", "ARMOR"), ("urtc-y", "URTC"), ("HYDRA-UMC-Z", "HYDRA"), ("EH3D-A", "EH3D"), ("ELECTRO-HOBBY-3D-UPDATER", "EH3D"), ("TOOLS", "OTHER")])
def test_ecosystem_of_a_repository(name: str, eco: str) -> None:
    assert wh.ecosystem(name) == eco


def make_tree(tmp_path: Path) -> Path:
    write(tmp_path / "ARMOR-ONE" / ".github" / "workflows" / "ci.yml", BAD)
    write(tmp_path / "ARMOR-ONE" / ".github" / "workflows" / "ok.yaml", GOOD)
    write(tmp_path / "HYDRA-TWO" / ".github" / "workflows" / "ci.yml", GOOD)
    write(tmp_path / "third_party" / ".github" / "workflows" / "ci.yml", BAD)
    write(tmp_path / "_private" / ".github" / "workflows" / "ci.yml", BAD)
    write(tmp_path / "SKIPPED" / ".github" / "workflows" / "ci.yml", BAD)
    write(tmp_path / "NOWORKFLOWS" / "README.md", "x")
    return tmp_path


def test_scan_of_a_folder_with_several_repositories(tmp_path: Path) -> None:
    root = make_tree(tmp_path)
    repos = wh.scan(root, skip=frozenset({"SKIPPED"}))
    assert sorted(repos) == ["ARMOR-ONE", "HYDRA-TWO"]
    assert repos["ARMOR-ONE"]["workflows"] == 2 and repos["ARMOR-ONE"]["ecosystem"] == "ARMOR" and not repos["HYDRA-TWO"]["findings"]
    assert sorted(wh.scan(root, only={"HYDRA-TWO"})) == ["HYDRA-TWO"]
    # a repository by itself
    assert [name for name, _ in wh.find_repos(root / "ARMOR-ONE")] == ["ARMOR-ONE"]
    summary = wh.summarize(repos)
    assert summary["total_repos"] == 2 and summary["total_workflows"] == 3 and summary["by_rule"]["no-timeout"] == 1
    assert summary["worst"][0]["repo"] == "ARMOR-ONE" and summary["ecosystems"]["ARMOR"]["repos"] == 1 and summary["total_new"] == summary["total_findings"]
    assert wh.score(repos["ARMOR-ONE"]["findings"]) > 10
    table = wh.render_table(repos, summary, detail=True)
    assert "BY ECOSYSTEM" in table and "ARMOR-ONE/ci.yml" in table and "NEW (not in the baseline)" in table and "unpin" in table


def test_settings_and_baseline_of_a_repository(tmp_path: Path) -> None:
    repo = tmp_path / "ARMOR-ONE"
    write(repo / ".github" / "workflows" / "ci.yml", BAD)
    repos = wh.scan(repo)
    total = len(repos["ARMOR-ONE"]["findings"])
    # nothing opted in: nothing blocks
    assert wh.run_in_ci(repo) == [] and wh.run_in_ci(tmp_path / "nothing") == []
    # the settings keep only some rules, from a severity up
    write(repo / "tools" / "hygiene_config.json", json.dumps({"workflow_hygiene": {"rules": ["secret-in-run", "no-timeout"], "min_severity": "high", "threshold": 1}}))
    wh.apply_config_and_baseline(repos)
    assert {f["rule"] for f in repos["ARMOR-ONE"]["findings"]} == {"secret-in-run"} and repos["ARMOR-ONE"]["threshold"] == 1
    problems = wh.run_in_ci(repo)
    assert len(problems) == 3 and problems[0].startswith(".github/workflows/ci.yml:") and "threshold 1" in problems[-1]
    # the baseline then holds the known findings; an extra one is new
    write(repo / "tools" / "hygiene_config.json", json.dumps({"workflow_hygiene": {}}))
    assert wh.main(["--root", str(repo), "--write-baseline"]) == 0
    assert wh.run_in_ci(repo) == []
    assert wh.load_baseline(repo / wh.DEFAULT_BASELINE).total() == total
    write(repo / ".github" / "workflows" / "more.yml", "name: More\non: push\njobs:\n  a:\n    runs-on: x\n")
    assert len(wh.run_in_ci(repo)) >= 2
    # a workflow that was repaired leaves a stale entry
    (repo / ".github" / "workflows" / "ci.yml").write_text(GOOD, encoding="utf-8")
    repos = wh.scan(repo)
    wh.apply_config_and_baseline(repos)
    assert repos["ARMOR-ONE"]["resolved"] == total
    # switched off
    write(repo / "tools" / "hygiene_config.json", json.dumps({"workflow_hygiene": {"enabled": False}}))
    repos = wh.scan(repo)
    wh.apply_config_and_baseline(repos)
    assert repos["ARMOR-ONE"]["disabled"] and repos["ARMOR-ONE"]["findings"] == [] and wh.run_in_ci(repo) == []
    write(repo / "tools" / "hygiene_config.json", "not json")
    assert wh.repo_section(repo) == {} and wh.repo_section(repo, None) == {}
    write(repo / "tools" / "other_baseline.json", json.dumps({"findings": ["x"]}))
    assert wh.load_baseline(repo / "tools" / "other_baseline.json").total() == 0
    assert wh.baseline_path(repo, {"baseline": "b.json"}) == repo / "b.json" and wh.baseline_path(repo, {}, "c.json") == repo / "c.json"
    assert wh.finding_key({"file": "a", "rule": "r", "message": "m"}) == "a|r|m"


def test_the_command_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_tree(tmp_path)
    assert wh.main(["--root", str(tmp_path / "missing")]) == 2
    assert wh.main(["--root", str(root), "--rules", "bogus"]) == 2
    capsys.readouterr()
    assert wh.main(["--root", str(root), "--skip", "SKIPPED", "--config", "none", "--rules", "no-timeout", "--min-severity", "low", "--detail"]) == 0
    out = capsys.readouterr().out
    assert "no-timeout" in out and "TOTAL: 1 findings in 2 repositories" in out
    assert wh.main(["--root", str(root), "--skip", "SKIPPED", "--config", "none", "--check"]) == 1
    assert "WORKFLOW_HYGIENE=FAIL" in capsys.readouterr().out
    assert wh.main(["--root", str(root), "--skip", "SKIPPED", "--config", "none", "--check", "--threshold", "100", "--repo", "ARMOR-ONE"]) == 0
    assert "WORKFLOW_HYGIENE=PASS" in capsys.readouterr().out
    assert wh.main(["--root", str(root), "--skip", "SKIPPED", "--config", "none", "--json", "--check", "--allow-owner", "actions"]) == 1
    captured = capsys.readouterr()
    data = json.loads(captured.out)
    assert data["summary"]["total_repos"] == 2 and "WORKFLOW_HYGIENE=FAIL" in captured.err
    assert not [f for f in data["repos"]["ARMOR-ONE"]["findings"] if f["message"] == "actions/checkout@v4"]
    # a baseline per repository, then the check passes
    assert wh.main(["--root", str(root), "--skip", "SKIPPED", "--write-baseline"]) == 0
    assert (root / "ARMOR-ONE" / wh.DEFAULT_BASELINE).is_file()
    capsys.readouterr()
    assert wh.main(["--root", str(root), "--skip", "SKIPPED", "--check"]) == 0
    assert "WORKFLOW_HYGIENE=PASS" in capsys.readouterr().out
    # an unreadable workflow file is told as a finding, not a crash
    broken = tmp_path / "BROKEN" / ".github" / "workflows"
    broken.mkdir(parents=True)
    (broken / "dir.yml").mkdir()
    repos = wh.scan(tmp_path, only={"BROKEN"})
    assert repos["BROKEN"]["findings"][0]["message"].startswith("could not be read")
