"""Tests for the gate document approval step (npu_harness.approval, findings A4/A5)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import approval, layout, versioning

V2 = layout.LAYOUTS[2]
RISKS = "docs/program/risk-register.md"
MRD = "docs/product-research/concept/mrd.md"
SRS = "docs/product-research/requirements/srs.md"


def document(version="0.3", status="Draft", rows=("0.1", "0.3"), tail="", owner="pm") -> str:
    history = "".join(
        f"| {v} | 2026-12-0{i + 1} | {owner} | Draft {v} |\n" for i, v in enumerate(rows)
    )
    return (
        "# Title\n\n"
        "| Document | Version | Status | Date | Owner |\n"
        "| --- | --- | --- | --- | --- |\n"
        f"| P-PR-X | {version} | {status} | 2026-12-03 | {owner} |\n\n"
        "## Body\n\nText.\n\n"
        "## Revision history\n\n"
        "| Version | Date | Author | Change |\n"
        "| --- | --- | --- | --- |\n"
        f"{history}"
        f"{tail}"
    )


# ---------------------------------------------------------------- scope


def test_scope_per_gate():
    concept = tuple(p for p in V2.versioned_documents() if "/concept/" in p)
    competition = tuple(p for p in V2.versioned_documents() if "/competition/" in p)
    requirements = tuple(p for p in V2.versioned_documents() if "/requirements/" in p)
    assert approval.scope(V2, "G0") == (RISKS,)
    assert approval.scope(V2, "G1") == (*concept, *competition, RISKS)
    assert approval.scope(V2, "G2") == (*requirements, RISKS, *concept, *competition)
    assert "docs/product-research/requirements/traceability.md" not in approval.scope(V2, "G2")
    assert approval.scope(V2, "G6") == ()
    assert approval.scope(layout.LAYOUTS[1], "G1") == ()
    assert approval.GATES == ("G0", "G1", "G2", "G3", "G4", "G5")


def test_scope_of_g5_is_the_stage3_documents_and_the_risk_register():
    assert approval.scope(V2, "G5") == (
        "docs/design/rtl-design.md",
        "docs/design/tile-integration.md",
        "docs/design/cdc-review.md",
        "docs/design/waivers.md",
        "docs/verification/verification-status.md",
        "docs/design/dft-implementation.md",
        RISKS,
    )


def test_scope_of_the_stage_two_gates():
    s4 = tuple(p for p in V2.versioned_documents() if p in set(V2.stage_artifacts("S4")))
    s5 = tuple(p for p in V2.versioned_documents() if p in set(V2.stage_artifacts("S5")))
    assert "docs/architecture-and-plan/architecture/sota-survey.md" in s4
    assert "docs/architecture-and-plan/micro-architecture/verification-plan.md" in s5
    assert approval.scope(V2, "G3") == (*s4, RISKS)
    assert approval.scope(V2, "G4") == (*s5, RISKS, *s4)
    assert V2.allocation not in approval.scope(V2, "G3") + approval.scope(V2, "G4")
    assert approval.scope(layout.LAYOUTS[1], "G3") == ()


# ---------------------------------------------------------------- one document


def test_approve_a_draft_document():
    result = approval.approve(MRD, document(), "G1", "2026-12-14", "")
    assert isinstance(result, approval.Approval)
    assert (result.old_version, result.new_version, result.old_status) == ("0.3", "1.0", "Draft")
    control = versioning.control(result.text)
    assert control == versioning.Control("P-PR-X", "1.0", "Approved", "2026-12-14", "pm")
    assert versioning.revisions(result.text)[-1] == versioning.Revision(
        "1.0", "2026-12-14", "pm", "Approved for G1"
    )
    assert versioning.problems(MRD, result.text) == ()


def test_the_reviewer_is_the_author_when_given():
    result = approval.approve(MRD, document(), "G1", "2026-12-14", "product-owner (unattended)")
    assert versioning.revisions(result.text)[-1].author == "product-owner (unattended)"
    assert versioning.control(result.text).owner == "pm"


def test_revision_row_goes_into_the_revision_history_wherever_it_sits():
    text = document(tail="\n## Risks\n\n| ID | Risk |\n| --- | --- |\n| RISK-001 | r |\n")
    result = approval.approve(RISKS, text, "G0", "2026-12-14", "")
    lines = result.text.split("\n")
    row = lines.index("| 1.0 | 2026-12-14 | pm | Approved for G0 |")
    assert lines[row - 1].startswith("| 0.3 |") and lines[row + 1] == ""
    assert result.text.endswith("| RISK-001 | r |\n")


def test_an_empty_revision_table_gets_its_first_row():
    text = document(rows=()).replace("| 0.3 | Draft |", "| 0.3 | Draft |")
    result = approval.approve(MRD, text, "G1", "2026-12-14", "")
    assert versioning.revisions(result.text) == (
        versioning.Revision("1.0", "2026-12-14", "pm", "Approved for G1"),
    )


def test_windows_line_endings_are_kept():
    result = approval.approve(MRD, document().replace("\n", "\r\n"), "G1", "2026-12-14", "")
    assert "\n" not in result.text.replace("\r\n", "")
    assert versioning.control(result.text).version == "1.0"


@pytest.mark.parametrize(
    ("version", "status", "rows", "expected"),
    [
        ("1.0", "Approved", ("0.1", "1.0"), None),
        ("2.0", "Frozen", ("1.0", "2.0"), None),
        ("1.0", "Approved", ("1.0", "1.1"), "2.0"),
        ("1.1", "Draft", ("1.0", "1.1"), "2.0"),
        ("1.1", "Approved", ("1.0", "1.1"), "2.0"),
        ("1.0", "Review", ("1.0",), "2.0"),
        ("0.9", "Review", ("0.9",), "1.0"),
        ("0.0", "Approved", ("0.0",), "1.0"),
    ],
)
def test_next_version_and_skip_rule(version, status, rows, expected):
    result = approval.approve(MRD, document(version, status, rows), "G2", "2026-12-14", "")
    if expected is None:
        assert result == approval.Skip(MRD, f"already {status} at {version}")
    else:
        assert result.new_version == expected


@pytest.mark.parametrize(
    ("text", "problem"),
    [
        ("# Title\n\nNo table.\n", "no document control table"),
        (document().split("## Revision history")[0], "no '## Revision history' section"),
        (
            document().replace(
                "| Version | Date | Author | Change |\n| --- | --- | --- | --- |\n", ""
            ),
            "no revision-history table",
        ),
        (document(version="one"), "Version 'one' is not MAJOR.MINOR"),
    ],
)
def test_documents_that_cannot_be_approved(text, problem):
    result = approval.approve(MRD, text, "G1", "2026-12-14", "")
    assert result == approval.Problem(MRD, problem)


@given(
    st.integers(0, 30),
    st.integers(0, 30),
    st.sampled_from(["Draft", "Review", "Approved", "Frozen"]),
)
def test_approval_always_yields_a_valid_major_version(major, minor, status):
    version = f"{major}.{minor}"
    result = approval.approve(MRD, document(version, status, (version,)), "G1", "2026-12-14", "")
    if isinstance(result, approval.Skip):
        assert status in ("Approved", "Frozen") and major >= 1 and minor == 0
    else:
        assert result.new_version == f"{max(major + 1, 1)}.0"
        assert versioning.problems(MRD, result.text) == ()
        assert versioning.control(result.text).status == "Approved"


# ---------------------------------------------------------------- a whole gate


def test_plan_covers_the_scope_and_reports_missing_and_frozen_documents():
    docs = {RISKS: document(), MRD: document("1.0", "Approved", ("1.0",)), SRS: document()}
    state = {"frozen": ["docs/product-research/concept/mrd.md"], "eco": []}
    plan = approval.plan(V2, "G2", docs, state, "2026-12-14", "")
    assert [a.path for a in plan.approved] == [SRS, RISKS]
    assert approval.Skip(MRD, "already Approved at 1.0") in plan.skipped
    assert approval.Skip(V2.path("prd"), "missing") in plan.skipped
    assert plan.problems == ()
    assert plan.ok


def test_plan_refuses_a_frozen_document_without_an_open_eco():
    docs = {MRD: document("1.1", "Draft", ("1.0", "1.1"))}
    frozen = {"frozen": [MRD], "eco": []}
    plan = approval.plan(V2, "G2", docs, frozen, "2026-12-14", "")
    assert not plan.ok and plan.approved == ()
    assert plan.problems[0].path == MRD and "is frozen" in plan.problems[0].reason
    eco = {"frozen": [MRD], "eco": [{"id": "ECO-001", "paths": [MRD], "status": "open"}]}
    assert [a.path for a in approval.plan(V2, "G2", docs, eco, "2026-12-14", "").approved] == [MRD]
