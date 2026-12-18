"""Tests for the Phase 2 additions to the artifact layout (contract §2 and §4)."""

from __future__ import annotations

import pytest

from npu_harness import layout
from tests.conftest import PLUGIN_ROOT

V1 = layout.layout_for(1)
V2 = layout.layout_for(2)
ARCH = "docs/architecture-and-plan/architecture/"
UARCH = "docs/architecture-and-plan/micro-architecture/"

STAGE2 = {
    "perf_model": ("perf/model.toml", "S4"),
    "perf_arch": ("perf/arch.toml", "S4"),
    "perf_kpis": ("perf/kpis.toml", "S4"),
    "sota_survey": (ARCH + "sota-survey.md", "S4"),
    "arch_selection": (ARCH + "architecture-selection.md", "S4"),
    "workload_analysis": (ARCH + "workload-analysis.md", "S4"),
    "roofline": (ARCH + "roofline.md", "S4"),
    "design_space": (ARCH + "design-space.md", "S4"),
    "performance_model": (ARCH + "performance-model.md", "S4"),
    "numerics": (ARCH + "numerics.md", "S4"),
    "isa": (ARCH + "isa.md", "S4"),
    "arch_spec": (ARCH + "architecture-spec.md", "S4"),
    "golden_model": (ARCH + "golden-model.md", "S4"),
    "golden_manifest": ("model/vectors/manifest.toml", "S4"),
    "allocation": ("docs/architecture-and-plan/allocation.md", "S4"),
    "microarch_spec": (UARCH + "microarch-spec.md", "S5"),
    "register_map": (UARCH + "register-map.md", "S5"),
    "clock_reset": (UARCH + "clock-reset.md", "S5"),
    "power_intent": (UARCH + "power-intent.md", "S5"),
    "upf": ("constraints/upf/top.upf", "S5"),
    "block_budget": (UARCH + "block-budget.md", "S5"),
    "verification_plan": (UARCH + "verification-plan.md", "S5"),
    "dft_plan": (UARCH + "dft-plan.md", "S5"),
    "pd_plan": (UARCH + "pd-plan.md", "S5"),
}


@pytest.mark.parametrize("key", sorted(STAGE2))
def test_stage2_paths_are_the_same_in_both_layouts(key):
    path, stage = STAGE2[key]
    assert V1.path(key) == V2.path(key) == path
    assert layout.artifact_for(path).stage == stage
    assert layout.key_of(path) == key


def test_stage_artifacts_and_keys():
    s4 = V2.stage_artifacts("S4")
    assert s4[0] == "perf/model.toml" and ARCH + "isa.md" in s4
    assert s4[3] == ARCH + "sota-survey.md"
    assert V2.keys_for_stage("S5")[0] == "microarch_spec"
    assert set(V2.stage_artifacts("S5")) == {p for p, s in STAGE2.values() if s == "S5"}


def test_documents_include_stage2_markdown_without_the_generated_files():
    docs = V2.documents()
    assert ARCH + "architecture-spec.md" in docs and UARCH + "pd-plan.md" in docs
    assert V2.path("allocation") not in docs and V2.traceability not in docs
    assert "perf/model.toml" not in docs and "constraints/upf/top.upf" not in docs
    assert all(path.endswith(".md") for path in docs)
    assert set(V1.documents()) - set(layout.LAYOUTS[1].documents()) == set()


def test_versioned_documents_add_stage2_in_layout_2_only():
    versioned = V2.versioned_documents()
    assert ARCH + "golden-model.md" in versioned and UARCH + "dft-plan.md" in versioned
    assert V2.path("allocation") not in versioned
    assert versioned[-1] == V2.path("risk_register")
    assert V1.versioned_documents() == ()


def test_validated_dirs_cover_stage2_in_both_layouts():
    for lay in (V1, V2):
        assert lay.in_validated_dirs(ARCH + "isa.md")
        assert lay.in_validated_dirs(UARCH + "notes.md")
        assert not lay.in_validated_dirs("perf/model.toml")
    assert layout.STAGE2_ROOT == "docs/architecture-and-plan/"


def test_multi_table_documents_list_every_kind():
    assert layout.artifact_for(ARCH + "architecture-spec.md").table_kinds == (
        "block",
        "memory",
        "partition",
    )
    assert layout.artifact_for(UARCH + "microarch-spec.md").table_kinds == ("subblock", "port")
    assert layout.artifact_for(UARCH + "clock-reset.md").table_kinds == ("clock", "reset")
    assert layout.artifact_for(UARCH + "block-budget.md").table_kinds == ("budget",)
    assert layout.artifact_for(ARCH + "golden-model.md").table_kinds == ()
    assert layout.artifact_for("docs/requirements/srs.md").table_kinds == ("srs",)
    assert layout.artifact_for(ARCH + "architecture-spec.md").table == "block"
    assert layout.artifact_for(ARCH + "sota-survey.md").table_kinds == ("reference", "technique")
    assert layout.artifact_for(ARCH + "architecture-selection.md").table_kinds == (
        "selection",
        "candidate",
    )


HEADERS = {
    "reference": "ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision"
    " | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source | Confidence",
    "technique": "ID | Technique | Category | Benefit | Cost | Evidence | Refs",
    "candidate": "ID | Candidate | Based on | Techniques | Design points | Score | Decision"
    " | Rationale",
    "op": "Workload | Phase | Operator | GOP | MB | Intensity | Run",
    "roofline": "Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS"
    " | Bound | Run",
    "design_point": "ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision"
    " | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run",
    "kpi": "ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run",
    "numerics": "Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric"
    " | Golden | Req",
    "isa": "Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req",
    "block": "ID | Block | Function | Interfaces | Req",
    "memory": "Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req",
    "partition": "Function | Partition | Block | States | Rationale",
    "subblock": "Block | Sub-block | Function | Clock | Power domain | Req",
    "port": "Block | Port | Direction | Width | Protocol | Clock | Peer | Description",
    "signoff": "Role | Scope | Date | Note",
    "register": "Block | Register | Offset | Width | Access | Reset | Fields | Description",
    "clock": "Clock | Source | Frequency (MHz) | Blocks | Req",
    "reset": "Reset | Kind | Source | Clock | Blocks",
    "cdc": "From clock | To clock | Signal | Synchronizer | Block",
    "power_domain": "Domain | Supply | Voltage (V) | States | Switchable | Isolation | Retention"
    " | Blocks | Req",
    "pilot_domain": "Pilot domain | Supply | Voltage (V) | States | Switchable | Isolation"
    " | Retention | Blocks | Req",
    "vp": "ID | Feature | Block | Req | Method | Coverage goal | Stage",
    "dft": "Item | Approach | Target | Blocks | Req",
    "pd": "Item | Value | Unit | Basis",
    # Added in 0.7.0 (optional for the validators, required by the G3 and G4 checks).
    "datapath": "Op | Bias | Zero point | Clamp | Rounding",
    "accuracy": "Workload | Quality metric | Reference | Target | Result | Scheme | Kind"
    " | Evidence | Fallback | Req",
    "cell_count": "Block | Flops | Gates (NAND2) | Macros (um2) | Basis",
}


def test_the_hardening_tables_are_in_the_contract_and_optional():
    contract = (PLUGIN_ROOT / "docs" / "dev" / "phase2-contract.md").read_text(encoding="utf-8")
    for kind in ("datapath", "accuracy", "cell_count"):
        assert f"`| {HEADERS[kind]} |`" in contract, kind
        assert all(kind not in a.table_kinds for a in layout.LAYOUTS[2].artifacts)
    assert layout.ACCURACY_KINDS == ("measured", "cited", "proxy")


@pytest.mark.parametrize("kind", sorted(HEADERS))
def test_phase2_headers_match_the_contract(kind):
    assert layout.HEADERS[kind] == tuple(HEADERS[kind].split(" | "))


def test_headers_are_distinct():
    headers = list(layout.HEADERS.values())
    assert len(headers) == len(set(headers))
    assert "selection" not in layout.HEADERS
    assert layout.SELECTION_PREFIX == ("Selection criterion", "Weight", "Req")


def test_agents_add_the_phase2_subagents():
    assert layout.AGENTS[: len(layout.PHASE1_AGENTS)] == layout.PHASE1_AGENTS
    phase2 = layout.AGENTS[len(layout.PHASE1_AGENTS) : len(layout.PHASE1_AGENTS) + 8]
    assert set(phase2) == {
        "architecture-researcher",
        "performance-modeler",
        "ml-numerics-engineer",
        "compiler-engineer",
        "rtl-designer",
        "dv-engineer",
        "dft-engineer",
        "physical-design-engineer",
    }


def test_phase2_vocabularies():
    assert layout.PHASES == ("prefill", "decode", "single")
    assert "weight-stationary" in layout.DATAFLOWS and "other" in layout.DATAFLOWS
    assert "configurable" in layout.DATAFLOWS
    assert layout.ACCESS_TYPES == ("RO", "RW", "WO", "RW1C", "RW1S", "RC")
    assert layout.VP_STAGES == ("S6", "S7", "S9", "S11", "S13", "S14")
    assert layout.SYNCHRONIZERS[-1] == "other" and layout.PARTITIONS == ("HW", "FW", "SW", "Host")
    assert layout.REF_KINDS == ("ASIC", "IP", "open-source", "research", "FPGA")
    assert layout.TECH_CATEGORIES[0] == "dataflow" and "non-gemm" in layout.TECH_CATEGORIES
    assert layout.CANDIDATE_DECISIONS == ("Selected", "Fallback", "Rejected")
    assert layout.SIGNOFF_SCOPES[:19] == (
        # S4 documents
        "survey",
        "selection",
        "workloads",
        "roofline",
        "design-space",
        "performance-model",
        "numerics",
        "golden-model",
        "isa",
        "architecture",
        # S5 documents (micro-architecture and ports: microarch-spec.md)
        "micro-architecture",
        "ports",
        "registers",
        "clocks",
        "power-intent",
        "budget",
        "verification",
        "dft",
        "pd",
    )
    assert layout.PEER_EXTERNAL == "external"


def test_npu_perf_renders_the_layout_headers():
    # npu-perf renders the operator, roofline, design-point and KPI tables that
    # the validators read: one header each, shared by both modules.
    from npu_harness import perfmodel

    assert layout.HEADERS["op"] == perfmodel.OP_HEADER
    assert layout.HEADERS["roofline"] == perfmodel.ROOFLINE_HEADER
    assert layout.HEADERS["design_point"] == perfmodel.DESIGN_POINT_HEADER
    assert layout.HEADERS["kpi"] == perfmodel.KPI_HEADER
