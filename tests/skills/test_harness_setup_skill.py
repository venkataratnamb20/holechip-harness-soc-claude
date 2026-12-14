"""Behavioural tests for the harness-setup templates (examples-findings E10, C12, I14, I13, A12)."""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DIR = REPO / "skills" / "harness-setup"
SKILL = (DIR / "SKILL.md").read_text(encoding="utf-8")
CLAUDE = (DIR / "templates" / "CLAUDE.md").read_text(encoding="utf-8")
WORKFLOW = (DIR / "templates" / "npu-product-research.yaml").read_text(encoding="utf-8")


def test_workflow_comment_says_a_nested_workflow_never_runs():
    comment = "\n".join(line for line in WORKFLOW.splitlines() if line.startswith("#"))
    assert "examples/<name>/.github" in comment
    assert "never runs" in comment
    assert "ci.yaml" in comment


def settings_rows():
    block = CLAUDE.split("## Project settings", 1)[1].split("\n## ", 1)[0]
    return {
        line.split("|")[1].strip(): line for line in block.splitlines() if line.startswith("| ")
    }


def test_settings_table_has_the_document_prefix_and_fixed_settings_rows():
    rows = settings_rows()
    assert "{{DOC_PREFIX}}" in rows["Document ID prefix"]
    assert "{{FIXED_SETTINGS}}" in rows["Preset or owner-fixed settings"]
    table = SKILL.split("| Placeholder | Value |", 1)[1].split("\n\n", 1)[0]
    assert "`{{FIXED_SETTINGS}}`" in table


def test_every_placeholder_in_the_template_is_explained_in_the_skill():
    placeholders = set(re.findall(r"\{\{[A-Z_]+\}\}", CLAUDE))
    table = SKILL.split("| Placeholder | Value |", 1)[1].split("\n\n", 1)[0]
    missing = sorted(p for p in placeholders if p not in table)
    assert not missing, missing


def test_gate_and_evidence_rules_match_the_gate_skill():
    assert "npu-gate approve-docs" in CLAUDE
    assert "docs({{PROJECT}}): approve for G<n>" in CLAUDE
    assert "chore({{PROJECT}}): record G<n>" in CLAUDE
    assert "docs(product-research): approve" not in CLAUDE
    evidence = CLAUDE.split("## Evidence rules", 1)[1].split("\n## ", 1)[0]
    assert "one tag" in evidence.lower() and "row" in evidence
    assert "not by version" in evidence
    assert "npu-trace evidence" in evidence


def test_git_check_accepts_a_nested_project():
    step = SKILL.split("**Check git.**", 1)[1].split("\n8. ", 1)[0]
    assert "--is-inside-work-tree" in step
    assert "limited to the project path" in step
