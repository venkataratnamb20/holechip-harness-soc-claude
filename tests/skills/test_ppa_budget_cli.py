"""Behavioural tests for the budget_rollup.py command line.

They run ``main()`` in-process (for coverage) and the script as a subprocess
(as Claude runs it from the skill), on the template shipped with the skill
and on small projects written to a temporary directory.
"""

from __future__ import annotations

import importlib.util
import json
import runpy
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / "skills" / "ppa-budget"
SCRIPT = SKILL_DIR / "scripts" / "budget_rollup.py"
TEMPLATE = SKILL_DIR / "templates" / "ppa-budget.md"

HEADER = "| Block | Metric | Budget | Unit | Margin | Parent | Req |"
DELIM = "| --- | --- | --- | --- | --- | --- | --- |"
SRS_HEADER = (
    "| ID | Title | Requirement | Rationale | Source | Owner | Priority |"
    " Acceptance criterion | Verification | Status |"
)
SRS_DELIM = "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_budget_rollup_cli", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


br = _load()


def write_project(root: Path, rows: list[str], srs_ids: tuple[str, ...] = ()) -> Path:
    """Write docs/product-research/requirements/ppa-budget.md (and srs.md when IDs are given)."""
    req = root / "docs" / "product-research" / "requirements"
    req.mkdir(parents=True)
    (req / "ppa-budget.md").write_text("\n".join(["# PPA budget", "", HEADER, DELIM, *rows, ""]))
    if srs_ids:
        body = [
            f"| {rid} | t | The device shall x. | r | PR-001 | chief-architect | Must |"
            " <= 1 mW | Test | Draft |"
            for rid in srs_ids
        ]
        (req / "srs.md").write_text("\n".join([SRS_HEADER, SRS_DELIM, *body, ""]))
    return root


GOOD_ROWS = [
    "| Tile | Power (pilot) | 10 [A1] | mW | 1 [A2] | — | REQ-PWR-001 |",
    "| MAC | Power (pilot) | 9 [A3] | mW | 0 | Tile | REQ-PWR-001 |",
]
BAD_ROWS = [
    "| Tile | Power (pilot) | 10 [A1] | mW | 1 [A2] | — | REQ-PWR-001 |",
    "| MAC | Power (pilot) | 9.5 [A3] | mW | 0 | Tile | REQ-PWR-001 |",
]


def test_template_passes_cleanly():
    report = br.analyse(TEMPLATE.read_text(encoding="utf-8"))
    assert report.findings == ()
    metrics = {rollup.metric for rollup in report.rollups}
    assert any("pilot" in metric for metric in metrics)
    assert any("production" in metric for metric in metrics)


def test_main_default_path_under_project_dir(tmp_path, capsys):
    project = write_project(tmp_path, GOOD_ROWS)
    assert br.main(["--project-dir", str(project)]) == 0
    out = capsys.readouterr().out
    assert "PASS" in out
    assert "docs/product-research/requirements/ppa-budget.md" in out


def test_main_uses_claude_project_dir(tmp_path, capsys, monkeypatch):
    project = write_project(tmp_path, GOOD_ROWS)
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(project))
    assert br.main([]) == 0


def test_main_absolute_path_and_violation(tmp_path, capsys):
    project = write_project(tmp_path, BAD_ROWS)
    path = project / "docs" / "product-research" / "requirements" / "ppa-budget.md"
    assert br.main([str(path)]) == 1
    out = capsys.readouterr().out
    assert "FAIL" in out
    assert "[rollup]" in out


def test_main_json(tmp_path, capsys):
    project = write_project(tmp_path, BAD_ROWS)
    assert br.main(["--project-dir", str(project), "--json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is False
    assert data["errors"] == 1
    assert data["findings"][0]["rule"] == "rollup"
    assert data["rollups"][0]["block"] == "Tile"


def test_main_srs_cross_check(tmp_path, capsys):
    project = write_project(tmp_path, GOOD_ROWS, srs_ids=("REQ-PWR-002",))
    args = ["--project-dir", str(project), "--srs", "docs/product-research/requirements/srs.md"]
    assert br.main(args) == 1
    assert "REQ-PWR-001" in capsys.readouterr().out
    write_project(tmp_path / "second", GOOD_ROWS, srs_ids=("REQ-PWR-001",))
    second = [
        "--project-dir",
        str(tmp_path / "second"),
        "--srs",
        "docs/product-research/requirements/srs.md",
    ]
    assert br.main(second) == 0


def test_main_strict(tmp_path):
    project = write_project(tmp_path, ["| Tile | Power (pilot) | 10 | mW | 0 | — | REQ-PWR-001 |"])
    assert br.main(["--project-dir", str(project)]) == 0
    assert br.main(["--project-dir", str(project), "--strict"]) == 1


def test_main_missing_file_is_usage_error(tmp_path, capsys):
    assert br.main(["--project-dir", str(tmp_path)]) == 2
    assert "not found" in capsys.readouterr().err


def test_main_missing_srs_is_usage_error(tmp_path, capsys):
    project = write_project(tmp_path, GOOD_ROWS)
    assert br.main(["--project-dir", str(project), "--srs", "nope.md"]) == 2
    assert "not found" in capsys.readouterr().err


def test_main_bad_option_is_usage_error():
    with pytest.raises(SystemExit) as excinfo:
        br.main(["--no-such-option"])
    assert excinfo.value.code == 2


def test_run_as_main_module(tmp_path, monkeypatch):
    project = write_project(tmp_path, GOOD_ROWS)
    monkeypatch.setattr(sys, "argv", [str(SCRIPT), "--project-dir", str(project)])
    with pytest.raises(SystemExit) as excinfo:
        runpy.run_path(str(SCRIPT), run_name="__main__")
    assert excinfo.value.code == 0


def test_subprocess_on_template():
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), str(TEMPLATE), "--json"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    data = json.loads(result.stdout)
    assert data["ok"] is True
    assert data["errors"] == 0


def test_subprocess_violation_exit_code(tmp_path):
    project = write_project(tmp_path, BAD_ROWS)
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), "--project-dir", str(project)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 1
    assert "[rollup]" in result.stdout
