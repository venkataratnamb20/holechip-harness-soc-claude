"""Behavioural tests for the mrd-writer skill (SKILL.md and template)."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path


def _lint():
    """Load the shared S1 skill checks by file path."""
    name = "npu_s1_skill_lint"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, Path(__file__).with_name("_s1_skill_lint.py")
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


lint = _lint()
SKILL = "mrd-writer"
OUTPUT = "docs/product-research/concept/mrd.md"
MRD_HEADER = "| ID | Need | Segment | Priority | Evidence |"
EVIDENCE_RE = re.compile(r"\[S[1-9][0-9]*\]|COMP-[a-z0-9-]+|WL-\d{2}|IDEA-\d{2}")


def test_skill_follows_contract_conventions():
    lint.assert_skill_shape(
        SKILL, outputs=(OUTPUT,), fork=False, paths=(OUTPUT,), validate_targets=(OUTPUT,)
    )


def test_skill_covers_s2_refinement_and_g1_freeze():
    text = lint.skill_text(SKILL)
    assert MRD_HEADER in text
    assert "## Differentiators" in text
    assert "S2" in text and "frozen" in text and "ECO" in text


def test_template_mrd_rows_follow_contract():
    text = lint.template_text(SKILL, "mrd.md")
    lint.assert_template_basics(text, machine_headers=(MRD_HEADER,))
    rows = lint.table_rows(text, MRD_HEADER)
    ids = [row["ID"] for row in rows]
    assert all(re.fullmatch(r"MR-\d{3}", identifier) for identifier in ids)
    assert len(ids) == len(set(ids))
    for row in rows:
        assert row["Priority"] in {"Must", "Should", "Could"}
        assert EVIDENCE_RE.search(row["Evidence"]), f"{row['ID']} needs evidence"
    assert lint.untagged_number_lines(text) == []


def test_template_differentiators_have_at_least_three_bullets():
    text = lint.template_text(SKILL, "mrd.md")
    bullets = [
        line for line in lint.section(text, "Differentiators").splitlines() if line.startswith("- ")
    ]
    assert len(bullets) >= 3


def test_template_is_versioned_with_revision_history_last():
    lint.assert_versioned(lint.template_text(SKILL, "mrd.md"), "mrd.md")


MVP_HEADER = "| Aspect | Market reference | MVP | Scale | Why |"


def test_mrd_declares_the_mvp_scale():
    text = lint.skill_text(SKILL)
    assert "MVP" in text and "quality review" in text
    rows = lint.table_rows(
        lint.section(lint.template_text(SKILL, "mrd.md"), "MVP scope"), MVP_HEADER
    )
    assert len(rows) >= 3
    for row in rows:
        assert lint.TAG_RE.search(" ".join(row.values())), row["Aspect"]


def test_fewer_than_three_scorecard_leads_use_evidence_backed_axes():
    procedure = lint.section(lint.skill_text(SKILL), "Procedure")
    assert "fewer than three" in procedure
    for axis in ("openness", "licensing", "ecosystem"):
        assert axis in procedure, axis
