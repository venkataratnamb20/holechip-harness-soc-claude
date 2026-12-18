"""Tests for the Phase 3 additions to the artifact layout (Phase 3 contract §2 and §4)."""

from __future__ import annotations

import pytest

from npu_harness import layout

V1 = layout.layout_for(1)
V2 = layout.layout_for(2)
DESIGN = "docs/design/"
VERIFICATION = "docs/verification/"

STAGE3 = {
    "rtl_design": (DESIGN + "rtl-design.md", "S6", ("module",)),
    "tile_integration": (DESIGN + "tile-integration.md", "S6", ("pin",)),
    "cdc_review": (DESIGN + "cdc-review.md", "S6", ()),
    "waivers": (DESIGN + "waivers.md", "S6", ()),
    "eda_config": ("eda/config.toml", "S6", ()),
    "verification_status": (VERIFICATION + "verification-status.md", "S7", ("test",)),
    "dft_implementation": (DESIGN + "dft-implementation.md", "S8", ("dft_impl",)),
}


@pytest.mark.parametrize("key", sorted(STAGE3))
def test_stage3_paths_are_the_same_in_both_layouts(key):
    path, stage, kinds = STAGE3[key]
    assert V1.path(key) == V2.path(key) == path
    found = layout.artifact_for(path)
    assert found.stage == stage and found.table_kinds == kinds
    assert layout.key_of(path) == key


def test_stage3_sub_stages_and_owners():
    assert V2.keys_for_stage("S6") == (
        "rtl_design",
        "tile_integration",
        "cdc_review",
        "waivers",
        "eda_config",
    )
    assert V2.stage_artifacts("S7") == (VERIFICATION + "verification-status.md",)
    assert V2.stage_artifacts("S8") == (DESIGN + "dft-implementation.md",)
    assert layout.artifact_for(DESIGN + "waivers.md").skill == "waiver-management"
    assert layout.OWNERS["rtl_design"] == "rtl-designer"
    assert layout.OWNERS["verification_status"] == "dv-engineer"
    assert layout.OWNERS["dft_implementation"] == "dft-engineer"
    assert set(layout.OWNERS) == set(STAGE3)


def test_documents_and_versioned_documents_include_stage3():
    docs = V2.documents()
    stage3 = [p for p, _, _ in STAGE3.values() if p.endswith(".md")]
    assert all(p in docs for p in stage3)
    assert "eda/config.toml" not in docs
    versioned = V2.versioned_documents()
    assert all(p in versioned for p in stage3)
    assert versioned[-1] == V2.path("risk_register")
    assert all(p in V1.documents() for p in stage3)
    assert V1.versioned_documents() == ()


def test_validated_dirs_add_the_design_and_verification_folders():
    for lay in (V1, V2):
        assert DESIGN in lay.validated_dirs and VERIFICATION in lay.validated_dirs
        assert lay.in_validated_dirs(DESIGN + "rtl-design.md")
        assert lay.in_validated_dirs(VERIFICATION + "notes.md")
        assert not lay.in_validated_dirs("rtl/top.md")
    assert layout.STAGE3_ROOTS == (DESIGN, VERIFICATION)
    assert layout.DOCUMENT_AREAS == {DESIGN: "DE", VERIFICATION: "VE"}


def test_fixed_project_paths_stay_at_the_root():
    assert layout.FIXED_PATHS[-5:] == ("rtl/", "tb/", "pilot/", "formal/", "eda/")
    assert V2.path("eda_config") == "eda/config.toml"


def test_stage3_headers_are_exact():
    headers = layout.HEADERS
    assert headers["module"] == ("Module", "File", "Block", "Target", "Status", "Note")
    assert headers["ip"] == (
        "ID",
        "IP",
        "Source",
        "Version",
        "License",
        "Blocks",
        "Interface",
        "Note",
    )
    assert headers["pin"] == ("Pin", "Port", "Block", "Direction", "Description")
    assert headers["cdc_review"] == (
        "From clock",
        "To clock",
        "Signal",
        "Synchronizer",
        "Instance",
        "Status",
    )
    assert headers["waiver"] == (
        "ID",
        "Tool",
        "Rule",
        "Location",
        "Reason",
        "Owner",
        "Approver",
        "Expiry",
        "Status",
    )
    assert headers["dft_impl"] == ("Item", "Approach", "Implementation", "Blocks", "Status", "Note")
    assert headers["test"] == ("ID", "Test", "VP", "Block", "Kind", "Status")
    assert headers["op_impl"] == ("Op", "Block", "Target", "Status", "Note"), (
        "the ops a judged block implements; `op` is the S4 workload-analysis table"
    )
    assert len(set(headers.values())) == len(headers)
    assert layout.STAGE3_KINDS == (
        "module",
        "ip",
        "pin",
        "cdc_review",
        "waiver",
        "dft_impl",
        "test",
        "op_impl",
    )


def test_stage3_vocabularies():
    assert layout.MODULE_TARGETS == ("pilot", "production", "both")
    assert layout.MODULE_STATUSES == ("Implemented", "Deferred")
    assert layout.PERMISSIVE_LICENSES == (
        "Apache-2.0",
        "MIT",
        "BSD-2-Clause",
        "BSD-3-Clause",
        "ISC",
        "CERN-OHL-P-2.0",
        "CERN-OHL-W-2.0",
        "CERN-OHL-S-2.0",
        "SHL-0.51",
        "SHL-2.1",
    )
    assert layout.TT_PINS[:2] == ("ui_in[0]", "ui_in[1]")
    assert layout.TT_PINS[-3:] == ("clk", "rst_n", "ena") and len(layout.TT_PINS) == 27
    assert "uio[7]" in layout.TT_PINS and "uo_out[0]" in layout.TT_PINS
    assert layout.WAIVER_TOOLS == (
        "verilator",
        "verible",
        "yosys",
        "sdc",
        "cdc",
        "dft",
        "tt",
        "ip",
        "gate",
    )
    assert layout.WAIVER_STATUSES == ("Proposed", "Approved", "Closed")
    assert layout.REVIEWED == "Reviewed"
    assert layout.DFT_IMPL_STATUSES == ("Implemented", "Deferred", "Not applicable")
    assert layout.TEST_KINDS == ("cocotb", "formal", "lint", "synth", "inspection", "analysis")
    assert layout.TEST_STATUSES == ("Pass", "Fail", "Planned")
    assert layout.PILOT_TARGET == "pilot" and layout.PRODUCTION_TARGET == "production"


def test_signoff_scopes_gain_the_stage3_scopes():
    assert layout.SIGNOFF_SCOPES[-8:] == (
        "rtl",
        "ip",
        "tile",
        "cdc",
        "sdc",
        "waivers",
        "dft-implementation",
        "tests",
    )


def test_agents_add_the_phase3_subagents():
    assert layout.AGENTS[-2:] == ("formal-engineer", "security-architect")


def test_pilot_only_artifacts():
    assert layout.PILOT_ONLY == ("docs/design/tile-integration.md", "pilot/tt/info.yaml")
    assert layout.TT_INFO == "pilot/tt/info.yaml" and layout.TT_DOCS == "pilot/tt/docs/info.md"
    assert layout.REGS_GEN == "rtl/regs/gen"
