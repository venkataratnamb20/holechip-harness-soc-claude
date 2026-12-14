"""End-to-end checks, through the ``bin/`` launchers, of the fixes the example builds asked for.

The five examples under ``examples/`` were built to test the plugin; their
findings (``evals/reports/phase1/examples-findings.md``) drove these fixes:
the gate flow in a project nested in another repository (approve-docs,
record's commit and tag, the files to commit), the evidence lint, PATH
resolution in ``npu-trace validate``, and per-PDK tile shapes.
"""

from __future__ import annotations

import json
import shutil
import subprocess

import pytest

from tests.conftest import FIXTURES
from tests.hookrun import run_bin

GIT_ENV = {
    "GIT_AUTHOR_NAME": "Tester",
    "GIT_AUTHOR_EMAIL": "tester@example.invalid",
    "GIT_COMMITTER_NAME": "Tester",
    "GIT_COMMITTER_EMAIL": "tester@example.invalid",
}
IDEATION = "docs/product-research/concept/ideation.md"


def git(root, *args):
    done = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def ok(done):
    assert done.returncode == 0, done.stdout + done.stderr
    return done


@pytest.fixture
def plugin_repo(tmp_path, monkeypatch):
    """A repository holding a project at examples/demo/ (G0 recorded), like this plugin."""
    for key, value in GIT_ENV.items():
        monkeypatch.setenv(key, value)
    top = tmp_path / "repo"
    project = top / "examples" / "demo"
    project.mkdir(parents=True)
    ok(run_bin("npu-state", "init", "--project", "demo", project=project))
    for name in ("CLAUDE.md", "config", "docs"):
        source = FIXTURES / "phase1_good_v2" / name
        if source.is_dir():
            shutil.copytree(source, project / name)
        else:
            shutil.copy(source, project / name)
    git(top, "init", "-q")
    git(top, "add", ".")
    git(top, "commit", "-q", "-m", "docs(demo): S0 and S1")
    return top, project


def test_gate_flow_in_a_nested_project(plugin_repo):
    top, project = plugin_repo
    path = project / IDEATION
    path.write_text(path.read_text().replace("| 1.0 | Approved |", "| 0.4 | Review |", 1))
    lines = path.read_text().split("\n")
    lines.insert(
        max(i for i, line in enumerate(lines) if line.startswith("| 1.0 | 20")) + 1,
        "| 0.4 | 2026-12-12 | product-manager | Review draft |",
    )
    path.write_text("\n".join(lines))
    git(top, "add", ".")
    git(top, "commit", "-q", "-m", "docs(demo): ideation review draft")

    ok(
        run_bin(
            "npu-gate", "record", "G0", "--decision", "pass", "--reviewer", "a", project=project
        )
    )
    approved = json.loads(
        ok(
            run_bin(
                "npu-gate",
                "approve-docs",
                "G1",
                "--reviewer",
                "product-owner (unattended)",
                "--json",
                project=project,
            )
        ).stdout
    )
    assert approved["files"] == [IDEATION] and approved["changed"][0]["to"] == "1.0"
    git(top, "add", "--", "examples/demo")
    git(top, "commit", "-q", "-m", "docs(demo): approve for G1")
    approval_commit = git(top, "rev-parse", "HEAD")
    (top / "unrelated.md").write_text("another project\n")
    git(top, "add", "unrelated.md")
    git(top, "commit", "-q", "-m", "docs(other): unrelated")

    done = ok(
        run_bin(
            "npu-gate",
            "record",
            "G1",
            "--decision",
            "pass",
            "--reviewer",
            "product-owner (unattended)",
            "--notes",
            "Unattended run; human judgement G1-H8 pending.",
            "--json",
            project=project,
        )
    )
    result = json.loads(done.stdout)
    assert result["git"]["commit"] == approval_commit and result["nested"] is True
    assert result["to_commit"] == [".npu/state.json", ".npu/gates/G1.json"]
    assert git(top, "rev-list", "-n", "1", "npu/demo/G1") == approval_commit
    assert "npu-gate record (demo): warning:" in done.stderr and "not HEAD" in done.stderr
    record = json.loads((project / ".npu" / "gates" / "G1.json").read_text())
    assert record["doc_versions"][IDEATION] == "1.0"
    assert record["doc_versions"]["docs/program/risk-register.md"] == "1.0"
    assert record["reviewer"] == "product-owner (unattended)"


def test_evidence_lint_and_validate_paths_from_the_repo_root(plugin_repo):
    top, project = plugin_repo
    case = project / "docs" / "product-research" / "concept" / "business-case.md"
    case.write_text(case.read_text() + "\nVolume 300 k units.\n")
    warned = ok(run_bin("npu-trace", "evidence", project=project))
    assert "[evidence] 1 untagged number: Volume 300 k units." in warned.stdout
    strict = run_bin("npu-trace", "evidence", "--strict", project=project)
    assert strict.returncode == 1
    rel = "examples/demo/docs/product-research/requirements/srs.md"
    checked = run_bin("npu-trace", "validate", rel, "--project-dir", str(project), cwd=top)
    assert checked.returncode == 0 and "1 files checked, 0 errors" in checked.stdout


@pytest.mark.parametrize(("tile", "code"), [("4x4", 0), ("3x4", 0), ("8x2", 2), ("6x2", 2)])
def test_gf180_tiles(tmp_path, tile, code):
    done = run_bin(
        "npu-state", "init", "--project", "g", "--pdk", "gf180mcu", "--tile", tile, project=tmp_path
    )
    assert done.returncode == code, done.stderr
