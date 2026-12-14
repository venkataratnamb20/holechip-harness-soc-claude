"""Behavioural tests for the /npu:gate command skill and the gate-review checklists.

They pin the step order that examples-findings E1, I1, C6, N2, A3, N4, A4, A10,
I6, C5, I9 and N10 asked for: approve the documents with ``npu-gate
approve-docs``, validate, commit the project path in any git work tree, record
the gate, commit what the record wrote; plus the unattended reviewer
convention and the re-approval of concept documents at G2.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
GATE = (REPO / "skills" / "gate" / "SKILL.md").read_text(encoding="utf-8")
REVIEW = (REPO / "skills" / "gate-review" / "SKILL.md").read_text(encoding="utf-8")
CHECKLISTS = (REPO / "skills" / "gate-review" / "references" / "checklists.md").read_text(
    encoding="utf-8"
)
INIT = (REPO / "skills" / "init" / "SKILL.md").read_text(encoding="utf-8")
HARNESS = (REPO / "skills" / "harness-setup" / "SKILL.md").read_text(encoding="utf-8")


def section(text: str, title: str) -> str:
    """Body of a level-2 section."""
    match = re.search(rf"^## {re.escape(title)}\s*$(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert match, title
    return match.group(1)


PROCEDURE = section(GATE, "Procedure")


def test_pass_steps_run_in_the_new_order():
    steps = (
        "npu-gate approve-docs G<n>",
        "npu-trace validate",
        "git add -- <project path>",
        'git commit -m "docs(<project>): approve for G<n>" -- <project path>',
        "npu-gate record G<n>",
        "to_commit",
        'chore(<project>): record G<n>"',
    )
    positions = [PROCEDURE.find(step) for step in steps]
    assert -1 not in positions, dict(zip(steps, positions, strict=True))
    assert positions == sorted(positions), dict(zip(steps, positions, strict=True))


def test_commits_in_any_git_work_tree_limited_to_the_project_path():
    assert "git rev-parse --is-inside-work-tree" in PROCEDURE
    assert "nested" in PROCEDURE and "examples/" in PROCEDURE
    assert "equals the project root" not in PROCEDURE
    assert "docs(product-research): approve" not in GATE


def test_approve_docs_replaces_hand_edited_versions():
    assert "--dry-run" in PROCEDURE
    assert "risk register" in PROCEDURE
    assert "never commits" in PROCEDURE


def test_unattended_convention():
    for text in (GATE, REVIEW):
        assert '(unattended)"' in text
        assert "pending human confirmation" in text
        assert "automated checks only" in text


def test_concept_documents_edited_after_g1_are_reapproved_at_g2():
    assert re.search(r"edited after G1.*re-approve", PROCEDURE, re.S)
    assert "2.0" in PROCEDURE


def test_allowed_tools_cover_the_new_read_and_approve_commands():
    front = yaml.safe_load(GATE.split("---\n", 2)[1])
    tools = front["allowed-tools"]
    for tool in ("Bash(npu-gate approve-docs *)", "Bash(npu-trace evidence *)"):
        assert tool in tools, tool
    assert "npu-gate record" not in tools
    assert "git commit" not in tools


def test_review_skill_uses_the_same_steps():
    procedure = section(REVIEW, "Procedure")
    for needle in ("npu-gate approve-docs", "git add -- <project path>", "to_commit", "chore("):
        assert needle in procedure, needle
    assert "docs(product-research): approve" not in REVIEW


@pytest.mark.parametrize(
    "needle",
    [
        "npu-trace evidence",
        "approve-docs",
        "(unattended)",
        "risk register",
        "re-approve",
    ],
)
def test_checklists_match_the_gate_procedure(needle):
    assert needle in CHECKLISTS, needle


def test_evidence_check_is_named_at_g1_h11_and_g2():
    g1 = next(line for line in CHECKLISTS.splitlines() if line.startswith("| G1-H11"))
    assert "npu-trace evidence" in g1
    g2 = section(
        CHECKLISTS, "G2 Spec freeze (closes S3, next S4, freeze: `docs/product-research/**`)"
    )
    assert "npu-trace evidence" in g2


def test_version_control_item_accepts_nested_projects():
    item = next(line for line in CHECKLISTS.splitlines() if line.startswith("| G0-H4"))
    assert "work tree" in item
    assert "equals the project root" not in item


def test_init_and_harness_setup_no_longer_promise_root_only_commits():
    old_promise = "tags `npu/<project>/G0` when the project is a git repository"
    assert old_promise not in INIT
    assert "inside a git work tree" in INIT
    assert "gate commits and tags would land in that parent" not in HARNESS
