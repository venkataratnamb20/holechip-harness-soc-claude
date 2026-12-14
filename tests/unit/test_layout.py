"""Tests for the Phase 1 artifact layout and machine-table headers."""

from __future__ import annotations

from npu_harness import layout


def test_every_table_kind_has_a_header():
    kinds = {a.table for a in layout.ARTIFACTS if a.table}
    assert kinds <= set(layout.HEADERS) | {"scorecard"}


def test_artifact_for_known_and_unknown_paths():
    srs = layout.artifact_for("docs/requirements/srs.md")
    assert srs is not None
    assert srs.table == "srs"
    assert srs.stage == "S3"
    assert layout.artifact_for("docs/requirements/../requirements/srs.md") == srs
    assert layout.artifact_for("notes.md") is None


def test_stage_artifacts():
    s1 = layout.stage_artifacts("S1")
    assert "docs/business/mrd.md" in s1
    assert "docs/competition/competitors.md" not in s1
    assert layout.stage_artifacts("S9") == ()


def test_phase1_documents_are_markdown_in_known_dirs():
    docs = layout.phase1_documents()
    assert "docs/requirements/target-spec-sheet.md" in docs
    assert "docs/program/risk-register.md" in docs
    assert "docs/requirements/traceability.md" not in docs
    assert all(path.endswith(".md") for path in docs)


def test_in_validated_dirs():
    assert layout.in_validated_dirs("docs/business/ideation.md")
    assert layout.in_validated_dirs("docs/competition/x.md")
    assert not layout.in_validated_dirs("docs/program/risk-register.md")
    assert not layout.in_validated_dirs("docs/requirements/notes.txt")


def test_spec_header_matches_contract():
    assert layout.HEADERS["spec"] == (
        "ID",
        "Category",
        "Parameter",
        "Min",
        "Typ",
        "Max",
        "Unit",
        "Conditions",
        "Req",
        "Basis",
        "Confidence",
    )
