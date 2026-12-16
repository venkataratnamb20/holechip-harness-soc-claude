"""Tests for the Phase 1 artifact layout and machine-table headers."""

from __future__ import annotations

from npu_harness import layout


def test_every_table_kind_has_a_header():
    kinds = {kind for a in layout.ARTIFACTS for kind in a.table_kinds}
    assert kinds <= set(layout.HEADERS) | set(layout.PREFIX_KINDS)
    assert "scorecard" in kinds and "selection" in kinds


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
    assert not any(path.startswith(layout.STAGE2_ROOT) for path in docs)
    assert set(docs) < set(layout.LAYOUTS[1].documents())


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


# ---------------------------------------------------------------- update 1: layout v2

V2 = layout.layout_for(2)
V1 = layout.layout_for(1)


def test_layout_for_versions_and_unknown_versions():
    assert (V1.version, V2.version) == (1, 2)
    assert layout.LATEST_LAYOUT == 2
    assert layout.layout_for(7) is V1
    assert V1.artifacts == layout.ARTIFACTS


def test_v2_paths_live_under_product_research():
    assert V2.path("mrd") == "docs/product-research/concept/mrd.md"
    assert V2.path("competitors") == "docs/product-research/competition/competitors.md"
    assert V2.path("srs") == "docs/product-research/requirements/srs.md"
    assert V2.traceability == "docs/product-research/requirements/traceability.md"
    assert V1.path("mrd") == "docs/business/mrd.md"
    assert V2.path("state") == V1.path("state") == ".npu/state.json"
    assert V2.path("risk_register") == "docs/program/risk-register.md"


def test_both_layouts_register_the_same_keys_stages_and_tables():
    assert [a.key for a in V1.artifacts] == [a.key for a in V2.artifacts]
    for old, new in zip(V1.artifacts, V2.artifacts, strict=True):
        assert (old.stage, old.table, old.skill) == (new.stage, new.table, new.skill)


def test_v2_stage_documents_and_validated_dirs():
    assert "docs/product-research/concept/mrd.md" in V2.stage_artifacts("S1")
    assert V2.documents()[0] == "docs/program/risk-register.md"
    assert V2.traceability not in V2.documents()
    assert V2.in_validated_dirs("docs/product-research/competition/x.md")
    assert not V2.in_validated_dirs("docs/business/mrd.md")
    assert V1.in_validated_dirs("docs/business/mrd.md")
    assert V2.keys_for_stage("S3")[0] == "prd"


def test_versioned_documents_are_the_markdown_research_documents():
    versioned = V2.versioned_documents()
    assert V2.path("mrd") in versioned and V2.path("prd") in versioned
    assert V2.traceability not in versioned
    assert versioned[-1] == V2.path("risk_register") == "docs/program/risk-register.md"
    assert V1.versioned_documents() == ()


def test_artifact_for_finds_either_layout_and_key_of():
    assert layout.artifact_for("docs/product-research/requirements/srs.md").table == "srs"
    assert layout.artifact_for("docs/business/mrd.md").key == "mrd"
    assert layout.key_of("docs/product-research/competition/scorecard.md") == "scorecard"
    assert layout.key_of("notes.md") is None


def test_unknown_key_raises():
    import pytest

    with pytest.raises(KeyError):
        V2.path("nope")


def test_layout_version_of_state_data():
    assert layout.layout_version_of({}) == 1
    assert layout.layout_version_of({"layout_version": 2}) == 2
    assert layout.layout_version_of({"layout_version": "2"}) == 1
    assert layout.layout_version_of({"layout_version": 9}) == 1
    assert layout.layout_version_of("nonsense") == 1


def test_project_layout_version_reads_the_state_file(tmp_path):
    assert layout.project_layout_version(tmp_path) == 1
    assert layout.for_project(tmp_path) is V1
    (tmp_path / ".npu").mkdir()
    (tmp_path / ".npu" / "state.json").write_text('{"layout_version": 2}')
    assert layout.project_layout_version(tmp_path) == 2
    assert layout.for_project(tmp_path) is V2
    (tmp_path / ".npu" / "state.json").write_text("{")
    assert layout.project_layout_version(tmp_path) == 1
    (tmp_path / ".npu" / "state.json").write_bytes(b"\xff")
    assert layout.project_layout_version(tmp_path) == 1


def test_safety_is_a_spec_category():
    assert "Safety" in layout.SPEC_CATEGORIES
