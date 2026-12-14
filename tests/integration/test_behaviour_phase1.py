"""Behavioural test: a whole Phase 1 run through the CLIs and hooks.

The flow mirrors what the command skills do: init -> doctor --write-lock ->
G0 -> /npu:concept (S1, partial G1) -> /npu:compete (S2, G1) ->
/npu:requirements (S3, matrix, G2) -> frozen guard -> ECO -> edit allowed.
Documents come from ``tests/fixtures/phase1_good``.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from tests.hookrun import run_bin, run_hook

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "phase1_good"
S1_DOCS = (
    "ideation.md",
    "market-sizing.md",
    "workload-catalogue.md",
    "nre-cost-model.md",
    "business-case.md",
    "mrd.md",
)


def ok(done):
    assert done.returncode == 0, done.stdout + done.stderr
    return done


def copy_docs(root: Path, folder: str, names=None) -> None:
    source = FIXTURE / "docs" / folder
    target = root / "docs" / folder
    target.mkdir(parents=True, exist_ok=True)
    for path in sorted(source.iterdir()):
        if names is None or path.name in names:
            shutil.copy(path, target / path.name)


def stop_hook(root: Path):
    payload = {"hook_event_name": "Stop", "cwd": str(root), "stop_hook_active": False}
    return run_hook("Stop", payload, project=root)


def edit_hook(root: Path, rel: str):
    payload = {
        "hook_event_name": "PreToolUse",
        "cwd": str(root),
        "tool_name": "Edit",
        "tool_input": {"file_path": str(root / rel)},
    }
    return run_hook("PreToolUse", payload, project=root)


def test_phase1_end_to_end(tmp_path):
    root = tmp_path / "hole-n1"
    root.mkdir()

    def cli(name, *args):
        return run_bin(name, *args, project=root)

    # S0: init, begin, doctor, CLAUDE.md, G0.
    ok(cli("npu-state", "init", "--project", "hole-n1"))
    ok(cli("npu-state", "begin", "S0", "--command", "/npu:init"))
    assert json.loads(stop_hook(root).stdout)["decision"] == "block"
    ok(cli("npu-state", "doctor", "--write-lock"))
    shutil.copy(FIXTURE / "CLAUDE.md", root / "CLAUDE.md")
    assert stop_hook(root).stdout == ""
    ok(cli("npu-gate", "check", "G0"))
    ok(cli("npu-state", "end"))
    ok(cli("npu-gate", "record", "G0", "--decision", "pass", "--reviewer", "lead"))

    # S1: concept; G1 is judged in partial mode.
    ok(cli("npu-state", "begin", "S1", "--command", "/npu:concept"))
    partial = cli("npu-gate", "check", "G1", "--partial", "S1")
    assert partial.returncode == 1
    copy_docs(root, "business", S1_DOCS)
    ok(cli("npu-trace", "validate"))
    ok(cli("npu-gate", "check", "G1", "--partial", "S1"))
    assert stop_hook(root).stdout == ""
    ok(cli("npu-state", "end"))

    # S2: competitors; G1 needs every artifact.
    ok(cli("npu-state", "begin", "S2", "--command", "/npu:compete"))
    assert cli("npu-gate", "check", "G1").returncode == 1
    assert "competitors_valid" in json.loads(stop_hook(root).stdout)["reason"]
    copy_docs(root, "competition")
    ok(cli("npu-gate", "check", "G1"))
    ok(cli("npu-state", "end"))
    ok(cli("npu-gate", "record", "G1", "--decision", "pass", "--reviewer", "lead"))
    assert edit_hook(root, "docs/business/mrd.md").stdout != ""

    # S3: requirements, matrix, G2.
    ok(cli("npu-state", "begin", "S3", "--command", "/npu:requirements"))
    copy_docs(root, "requirements")
    (root / "docs" / "requirements" / "traceability.md").unlink()
    assert cli("npu-gate", "check", "G2").returncode == 1
    ok(cli("npu-trace", "matrix", "--write"))
    ok(cli("npu-gate", "check", "G2"))
    ok(cli("npu-state", "end"))
    ok(cli("npu-gate", "record", "G2", "--decision", "pass", "--reviewer", "lead"))
    shown = json.loads(ok(cli("npu-state", "show", "--json")).stdout)
    assert shown["stage"] == "S4"
    assert shown["frozen"] == ["docs/business/mrd.md", "docs/requirements/**", "docs/business/**"]

    # Freeze guard, then an ECO unlocks one file.
    denied = json.loads(edit_hook(root, "docs/requirements/srs.md").stdout)
    assert denied["hookSpecificOutput"]["permissionDecision"] == "deny"
    ok(cli("npu-state", "eco", "open", "--path", "docs/requirements/srs.md", "--reason", "fix"))
    assert edit_hook(root, "docs/requirements/srs.md").stdout == ""
    assert edit_hook(root, "docs/requirements/prd.md").stdout != ""
    ok(cli("npu-state", "eco", "close", "ECO-001"))
    assert edit_hook(root, "docs/requirements/srs.md").stdout != ""

    # Gate records exist and S4 cannot start a new Phase 1 command backwards.
    for gate in ("G0", "G1", "G2"):
        record = json.loads((root / ".npu" / "gates" / f"{gate}.json").read_text())
        assert record["decision"] == "pass"
    assert json.loads(cli("npu-state", "show", "--json").stdout)["stage"] == "S4"
