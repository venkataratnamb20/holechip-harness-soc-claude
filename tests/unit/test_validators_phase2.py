"""Tests for the Phase 2 machine-table rules (contract §4.1 and §4.2)."""

from __future__ import annotations

import pytest
from hypothesis import assume, given
from hypothesis import strategies as st

from npu_harness import layout, validators
from npu_harness.tables import render_table

ARCH = "docs/architecture-and-plan/architecture/"
UARCH = "docs/architecture-and-plan/micro-architecture/"
RUN = "RUN-0123456789"

GOOD: dict[str, tuple[tuple[str, ...], ...]] = {
    "reference": (
        (
            "REF-gemmini",
            "Gemmini",
            "UC Berkeley",
            "2021",
            "open-source",
            "weight-stationary",
            "16x16 systolic",
            "INT8",
            "256 KB",
            "none documented",
            "n/a",
            "n/a",
            "n/a",
            "[S1]",
            "High",
        ),
        (
            "REF-coral",
            "Coral NPU",
            "Google",
            "2025",
            "IP",
            "vector",
            "256 MACs/cycle",
            "INT8",
            "40 KB",
            "none documented",
            "0.5",
            "n/a",
            "n/a",
            "https://example.org/coral",
            "Medium",
        ),
    ),
    "technique": (
        (
            "TECH-01",
            "INT4 weights",
            "numerics",
            "Halves weight traffic",
            "Accuracy",
            "[S1]",
            "REF-coral",
        ),
    ),
    "candidate": (
        (
            "CAND-01",
            "Systolic",
            "REF-gemmini",
            "TECH-01",
            "DP-01",
            "8.0",
            "Selected",
            "Best decode",
        ),
        ("CAND-02", "Vector", "REF-coral", "—", "DP-02, DP-03", "6.5", "Rejected", "Misses KPI-01"),
    ),
    "op": (
        ("WL-01", "prefill", "total", "100", "50", "2000", RUN),
        ("WL-01", "decode", "total", "2", "1000", "2", RUN),
        ("WL-02", "single", "total", "1", "0", "—", RUN),
    ),
    "roofline": (
        ("DP-01", "WL-01", "decode", "100", "10", "2", "20", "memory", RUN),
        ("DP-01", "WL-01", "prefill", "100", "10", "2000", "70", "compute", RUN),
        ("DP-01", "WL-02", "single", "100", "10", "—", "70", "compute", RUN),
    ),
    "design_point": (
        (
            "DP-01",
            "weight-stationary",
            "256",
            "50",
            "64",
            "0.05",
            "INT8",
            "0.0256",
            "1.2",
            "0.1",
            "Yes",
            RUN,
        ),
        ("DP-02", "vector", "128", "50", "64", "0.05", "INT8", "0.0128", "0.9", "0.08", "No", RUN),
        (
            "DP-03",
            "output-stationary",
            "1,024",
            "50",
            "64",
            "0.05",
            "INT8",
            "0.1",
            "2",
            "0.2",
            "No",
            RUN,
        ),
    ),
    "kpi": (
        (
            "KPI-01",
            "Decode rate",
            "REQ-PERF-001",
            "WL-01",
            "decode",
            ">= 20",
            "25",
            "tokens/s",
            "25",
            "Pass",
            RUN,
        ),
        ("KPI-02", "Power", "REQ-PWR-001", "—", "—", "<= 2", "1.5", "W", "25", "Pass", RUN),
        (
            "KPI-03",
            "Prefill",
            "REQ-PERF-002",
            "WL-01",
            "prefill",
            "≥ 10",
            "9",
            "tokens/s",
            "-10",
            "Fail",
            RUN,
        ),
    ),
    "numerics": (
        (
            "softmax",
            "—",
            "INT8",
            "INT32",
            "UINT8",
            "LUT",
            "0.004",
            "abs",
            "npu_golden.softmax.softmax_i8",
            "REQ-NUM-001",
        ),
    ),
    "isa": (
        (
            "0x01",
            "GEMM",
            "descriptor",
            "src, dst",
            "Matrix multiply",
            "GEMM",
            "BLK-mac-array",
            "REQ-PERF-001",
        ),
        ("0x2", "SOFTMAX.I8", "R", "rd, rs", "Softmax", "softmax", "BLK-softmax", "—"),
        ("0x3", "DMA", "descriptor", "src, dst", "Copy", "—", "BLK-dma", "—"),
    ),
    "block": (("BLK-mac-array", "MAC array", "INT8 GEMM", "AXI", "REQ-PERF-001, REQ-NUM-001"),),
    "memory": (
        ("L1", "BLK-mac-array", "64", "25.6", "Weights", "REQ-MEM-001"),
        ("DRAM", "—", "4,194,304", "34", "Model", "REQ-MEM-002"),
    ),
    "partition": (
        ("Softmax", "HW", "BLK-softmax", "Active", "Gap in every reference"),
        ("Wake decision", "FW", "BLK-aon", "Active, Listening", "Runs while the core sleeps"),
        ("Tokeniser", "Host", "—", "—", "Cheap on a CPU"),
    ),
    "subblock": (("BLK-mac-array", "PE grid", "MACs", "core_clk", "PD_CORE", "REQ-PERF-001"),),
    "port": (
        (
            "BLK-mac-array",
            "act_in",
            "in",
            "128",
            "valid/ready",
            "core_clk",
            "BLK-sram.act_rd",
            "Activations",
        ),
        (
            "BLK-mac-array",
            "irq",
            "out",
            "1",
            "wire",
            "async",
            "BLK-ctrl.irq_in, BLK-pmu.wake[0]",
            "Done",
        ),
        ("BLK-mac-array", "test_mode", "in", "1", "wire", "async", "external", ""),
    ),
    "signoff": (
        ("rtl-designer", "micro-architecture, ports", "2026-12-16", "Ports frozen"),
        ("compiler-engineer", "registers", "2026-12-17", ""),
    ),
    "register": (
        ("BLK-dma", "CTRL", "0x00", "32", "RW", "0x0", "EN[0]; MODE[3:1]", "Control"),
        ("BLK-dma", "STATUS", "0x04", "32", "RO", "0", "BUSY[0]", ""),
        ("BLK-dma", "LEN", "0x08", "16", "RW", "65535", "LEN[15:0]", "Length"),
    ),
    "clock": (("core_clk", "PLL", "50", "BLK-mac-array, BLK-dma", "REQ-CLK-001"),),
    "reset": (
        ("rst_n", "async-assert-sync-deassert", "pad", "core_clk", "BLK-mac-array"),
        ("por_n", "por", "POR cell", "—", "BLK-dma"),
    ),
    "cdc": (("core_clk", "host_clk", "irq", "2-flop", "BLK-dma"),),
    "power_domain": (
        (
            "PD_CORE",
            "VDD",
            "1.2",
            "Active, Idle",
            "Yes",
            "clamp 0",
            "SRAM",
            "BLK-mac-array",
            "REQ-PWR-001",
        ),
        ("PD_AON", "VDD_AON", "1.2", "Active, Retention", "No", "—", "—", "BLK-dma", "—"),
    ),
    "pilot_domain": (
        (
            "PD_PILOT_SW",
            "VDD_PILOT",
            "1.8",
            "Active (pilot)",
            "Yes",
            "clamp 0",
            "none (reloaded over SPI)",
            "BLK-dma",
            "REQ-PWR-011",
        ),
        ("PD_PILOT", "VDD_PILOT", "1.8", "Active (pilot)", "No", "—", "—", "BLK-mac-array", "—"),
    ),
    "vp": (
        (
            "VP-001",
            "GEMM bit-exact",
            "BLK-mac-array",
            "REQ-NUM-001",
            "simulation",
            "100% of vectors pass",
            "S7",
        ),
    ),
    "dft": (("Scan", "Full scan, 2 chains", ">= 99% stuck-at", "all", "REQ-DBG-001"),),
    "pd": (
        ("Die area", "1.0", "mm2", "[A1]"),
        ("Clock", "50", "MHz", "DP-01"),
        ("Utilisation", "60", "%", "ADR-0003"),
    ),
}


def table(kind: str, rows: tuple[tuple[str, ...], ...]) -> str:
    """Render a machine table of a kind."""
    return render_table(layout.HEADERS[kind], rows)


def issues_for(kind: str, rows: tuple[tuple[str, ...], ...]) -> tuple[validators.Issue, ...]:
    """Validate one table in a neutral document."""
    return validators.validate_tables("notes.md", table(kind, rows))


def rules(found: tuple[validators.Issue, ...], severity: str = "error") -> set[str]:
    """Return the rule names of issues of a severity."""
    return {i.rule for i in found if i.severity == severity}


@pytest.mark.parametrize("kind", sorted(GOOD))
def test_good_rows_have_no_errors(kind):
    found = issues_for(kind, GOOD[kind])
    assert not validators.errors(found), [i.render() for i in found]


def mutate(kind: str, column: str, value: str, row: int = 0) -> tuple[tuple[str, ...], ...]:
    """Return the good rows with one cell changed."""
    index = layout.HEADERS[kind].index(column)
    rows = [list(r) for r in GOOD[kind]]
    rows[row][index] = value
    return tuple(tuple(r) for r in rows)


BAD = [
    ("reference", "ID", "REF-Gemmini", "bad-id"),
    ("reference", "Year", "21", "year"),
    ("reference", "Kind", "chip", "enum"),
    ("reference", "Dataflow", "magic", "enum"),
    ("reference", "Peak TOPS", "0", "positive-or-na"),
    ("reference", "TOPS/W", "lots", "positive-or-na"),
    ("reference", "Source", "a paper", "source"),
    ("reference", "Confidence", "Sure", "enum"),
    ("reference", "Process", "", "required"),
    ("technique", "ID", "TECH-1", "bad-id"),
    ("technique", "Category", "magic", "enum"),
    ("technique", "Evidence", "trust me", "source"),
    ("technique", "Refs", "COMP-x", "refs"),
    ("candidate", "ID", "CAND-1", "bad-id"),
    ("candidate", "Based on", "WL-01", "refs"),
    ("candidate", "Techniques", "TECH-1", "refs"),
    ("candidate", "Design points", "—", "refs"),
    ("candidate", "Score", "high", "number"),
    ("candidate", "Decision", "Maybe", "enum"),
    ("op", "Workload", "WL-1", "bad-id"),
    ("op", "Phase", "warmup", "enum"),
    ("op", "GOP", "-1", "nonnegative"),
    ("op", "MB", "lots", "nonnegative"),
    ("op", "Intensity", "3000", "intensity"),
    ("op", "Run", "RUN-1", "bad-id"),
    ("roofline", "Point", "DP-1", "bad-id"),
    ("roofline", "Peak GOPS", "0", "positive"),
    ("roofline", "Attainable GOPS", "150", "roofline"),
    ("roofline", "Bound", "io", "enum"),
    ("design_point", "Dataflow", "magic", "enum"),
    ("design_point", "MACs", "2.5", "int-min"),
    ("design_point", "MACs", "0", "int-min"),
    ("design_point", "Clock (MHz)", "0", "positive"),
    ("design_point", "SRAM (KB)", "-1", "nonnegative"),
    ("design_point", "Selected", "Maybe", "enum"),
    ("kpi", "Req", "PR-001", "refs"),
    ("kpi", "Workload", "WL-x", "bad-id"),
    ("kpi", "Phase", "warmup", "enum"),
    ("kpi", "Target", "20", "target"),
    ("kpi", "Target", ">= 0", "target"),
    ("kpi", "Model", "fast", "number"),
    ("kpi", "Margin (%)", "40", "margin"),
    ("kpi", "Verdict", "Fail", "verdict"),
    ("numerics", "Max error", "-1", "nonnegative"),
    ("numerics", "Metric", "bits", "enum"),
    ("numerics", "Golden", "softmax", "golden"),
    ("numerics", "Req", "—", "refs"),
    ("isa", "Opcode", "1", "hex"),
    ("isa", "Mnemonic", "gemm", "mnemonic"),
    ("isa", "Block", "MAC", "bad-id"),
    ("isa", "Req", "PR-1", "refs"),
    ("block", "ID", "BLK-MAC", "bad-id"),
    ("memory", "Block", "array", "bad-id"),
    ("memory", "Size (KB)", "-4", "nonnegative"),
    ("isa", "Numerics", "", "required"),
    ("partition", "Partition", "ASIC", "enum"),
    ("partition", "States", "", "required"),
    ("partition", "States", "—", "states"),
    ("partition", "States", "n/a", "states"),
    ("subblock", "Block", "BLK-x, BLK-y", "bad-id"),
    ("subblock", "Req", "x", "refs"),
    ("port", "Direction", "both", "enum"),
    ("port", "Width", "0", "int-min"),
    ("port", "Peer", "", "required"),
    ("port", "Peer", "the SRAM", "peer"),
    ("port", "Peer", "BLK-sram", "peer"),
    ("port", "Peer", "BLK-sram.act_rd, sram", "peer"),
    ("port", "Peer", "BLK-mac-array.loop", "peer"),
    ("port", "Peer", "external, BLK-sram.act_rd", "peer"),
    ("signoff", "Role", "architect", "enum"),
    ("signoff", "Scope", "everything", "enum"),
    ("signoff", "Scope", "ports, ", "enum"),
    ("signoff", "Date", "16 December 2026", "date"),
    ("signoff", "Date", "2026-02-30", "date"),
    ("signoff", "Date", "", "required"),
    ("register", "Offset", "4", "hex"),
    ("register", "Offset", "0x02", "alignment"),
    ("register", "Width", "24", "enum"),
    ("register", "Access", "RX", "enum"),
    ("register", "Reset", "0x1FFFFFFFF", "reset-width"),
    ("register", "Reset", "big", "reset-width"),
    ("register", "Fields", "EN[40]", "fields"),
    ("register", "Fields", "EN[0]; X[1:0]", "fields"),
    ("register", "Fields", "EN", "fields"),
    ("register", "Fields", "EN[0:3]", "fields"),
    ("clock", "Frequency (MHz)", "0", "positive"),
    ("clock", "Blocks", "all", "refs"),
    ("reset", "Kind", "soft", "enum"),
    ("reset", "Clock", "—", "reset-clock"),
    ("cdc", "To clock", "core_clk", "cdc"),
    ("cdc", "To clock", "async", "cdc"),
    ("cdc", "Synchronizer", "hope", "enum"),
    ("power_domain", "Voltage (V)", "0", "positive"),
    ("power_domain", "Switchable", "Maybe", "enum"),
    ("power_domain", "Isolation", "—", "switchable"),
    ("pilot_domain", "Switchable", "Maybe", "enum"),
    ("pilot_domain", "Retention", "—", "switchable"),
    ("pilot_domain", "Blocks", "pilot", "refs"),
    ("pilot_domain", "Pilot domain", "PD_PILOT", "duplicate-row"),
    ("vp", "ID", "VP-01", "bad-id"),
    ("vp", "Method", "prayer", "enum"),
    ("vp", "Coverage goal", "good coverage", "measurable"),
    ("vp", "Stage", "S8", "enum"),
    ("dft", "Target", "good", "measurable"),
    ("dft", "Blocks", "MAC", "refs"),
    ("pd", "Basis", "my guess", "basis"),
]


@pytest.mark.parametrize(("kind", "column", "value", "rule"), BAD)
def test_bad_cells_are_reported(kind, column, value, rule):
    found = issues_for(kind, mutate(kind, column, value))
    assert rule in rules(found), [i.render() for i in found]


@pytest.mark.parametrize(
    "scope",
    [
        "architecture",
        "isa, numerics",
        "survey, selection, workloads, roofline, design-space",
        "performance-model, golden-model",
        "clocks, power-intent, budget",
        "verification, dft, pd",
        "micro-architecture, ports, registers",
    ],
)
def test_sign_off_scopes_cover_every_s4_and_s5_document(scope):
    rows = mutate("signoff", "Scope", scope)
    assert not validators.errors(issues_for("signoff", rows))


def test_register_overlap_and_duplicates():
    rows = (*GOOD["register"], ("BLK-dma", "CTRL", "0x08", "16", "RW", "0", "X[0]", "Dup"))
    assert {"duplicate-row", "overlap"} <= rules(issues_for("register", rows))
    wide = (
        ("BLK-dma", "A", "0x00", "64", "RW", "0", "X[63:0]", ""),
        ("BLK-dma", "B", "0x04", "32", "RW", "0", "Y[0]", ""),
    )
    assert "overlap" in rules(issues_for("register", wide))
    other_block = (*GOOD["register"], ("BLK-uart", "CTRL", "0x00", "32", "RW", "0", "EN[0]", ""))
    assert not validators.errors(issues_for("register", other_block))


def test_a_register_without_fields_is_one_data_field():
    # register-map.md templates use "—" for a register that is one DATA field.
    rows = (*GOOD["register"], ("BLK-dma", "DATA", "0x0C", "32", "RW", "0", "—", "Data"))
    assert not validators.errors(issues_for("register", rows))


@pytest.mark.parametrize(
    ("cell", "value"),
    [
        ("0.0756 [S1]", 0.0756),
        ("[A2] 12", 12.0),
        ("1,024 [S3][A1]", 1024.0),
        ("17.89", 17.89),
        ("n/a [S1]", None),
    ],
)
def test_parse_value_strips_evidence_tags(cell, value):
    assert validators.parse_value(cell) == value


def test_unique_rows_and_ids():
    assert "duplicate-id" in rules(issues_for("block", GOOD["block"] * 2))
    assert "duplicate-row" in rules(issues_for("op", GOOD["op"] + GOOD["op"][:1]))
    assert "duplicate-row" in rules(issues_for("port", GOOD["port"] + GOOD["port"][:1]))
    assert "duplicate-row" in rules(issues_for("clock", GOOD["clock"] * 2))
    assert "duplicate-row" in rules(issues_for("power_domain", GOOD["power_domain"][:1] * 2))
    isa = (*GOOD["isa"], ("0x001", "OTHER", "R", "-", "x", "BLK-mac-array", "—"))
    assert "duplicate-opcode" in rules(issues_for("isa", isa))
    isa = (*GOOD["isa"], ("0x07", "GEMM", "R", "-", "x", "BLK-mac-array", "—"))
    assert "duplicate-mnemonic" in rules(issues_for("isa", isa))


def test_design_points_need_three_and_exactly_one_selected():
    assert "design-points" in rules(issues_for("design_point", GOOD["design_point"][:2]))
    none = mutate("design_point", "Selected", "No")
    assert "selected" in rules(issues_for("design_point", none))
    two = mutate("design_point", "Selected", "Yes", row=1)
    assert "selected" in rules(issues_for("design_point", two))


def test_one_design_point_may_be_the_pilot():
    pilot = mutate("design_point", "Selected", "Pilot", row=1)
    assert not validators.errors(issues_for("design_point", pilot))
    only_pilot = mutate("design_point", "Selected", "Pilot", row=0)
    assert "selected" in rules(issues_for("design_point", only_pilot))
    rows = [list(r) for r in pilot]
    rows[2][layout.HEADERS["design_point"].index("Selected")] = "Pilot"
    found = issues_for("design_point", tuple(tuple(r) for r in rows))
    assert "selected" in rules(found)
    assert any(
        "at most one design point may be Selected Pilot (found 2)" in i.message for i in found
    )
    assert layout.SELECTIONS == ("Yes", "No", "Pilot")


def test_references_need_two_dataflows():
    one = mutate("reference", "Dataflow", "weight-stationary", row=1)
    assert "dataflows" in rules(issues_for("reference", one))


def test_a_configurable_array_has_its_own_dataflow_value():
    # Gemmini runs weight- or output-stationary: one REF row, Dataflow configurable.
    configurable = mutate("reference", "Dataflow", "configurable")
    assert not validators.errors(issues_for("reference", configurable))
    # With one fixed-dataflow reference it counts as a second dataflow.
    two = mutate("reference", "Dataflow", "configurable", row=1)
    assert "dataflows" not in rules(issues_for("reference", two))
    point = mutate("design_point", "Dataflow", "configurable")
    assert not validators.errors(issues_for("design_point", point))
    assert "enum" in rules(issues_for("design_point", mutate("design_point", "Dataflow", "both")))


def test_an_asynchronous_input_is_a_cdc_from_clock():
    pin = mutate("cdc", "From clock", "async")
    assert not validators.errors(issues_for("cdc", pin))
    both = mutate("cdc", "To clock", "async")
    assert "cdc" in rules(issues_for("cdc", both))


def test_candidates_need_exactly_one_selected():
    none = mutate("candidate", "Decision", "Fallback")
    assert "selected" in rules(issues_for("candidate", none))
    two = mutate("candidate", "Decision", "Selected", row=1)
    assert "selected" in rules(issues_for("candidate", two))
    # Which candidate is best is decided by the weighted totals of the matrix,
    # as skills/architecture-selection/scripts/selection_matrix.py decides it.
    higher = mutate("candidate", "Score", "9", row=1)
    assert "selected" not in rules(issues_for("candidate", higher))


def test_a_rejected_candidate_gives_its_reason():
    silent = mutate("candidate", "Rationale", "", row=1)
    assert "rationale" in rules(issues_for("candidate", silent))
    fallback = mutate("candidate", "Decision", "Fallback", row=1)
    quiet = tuple(r[:-1] + ("",) if r[0] == "CAND-02" else r for r in fallback)
    assert "rationale" not in rules(issues_for("candidate", quiet))


def test_kpi_margin_for_both_comparators():
    lower = mutate("kpi", "Margin (%)", "10", row=1)
    assert "margin" in rules(issues_for("kpi", lower))
    assert validators.kpi_margin(">= 20", 25.0) == pytest.approx(25.0)
    assert validators.kpi_margin("<= 2", 1.5) == pytest.approx(25.0)
    assert validators.kpi_margin("≤ 2", 3.0) == pytest.approx(-50.0)
    assert validators.kpi_margin("about 2", 3.0) is None
    assert validators.parse_target(">= 1,000") == (">=", 1000.0)
    assert validators.parse_target("= 3") == ("=", 3.0)
    assert validators.parse_target("== 0") == ("=", 0.0)
    assert validators.parse_target("=< 3") is None


def test_exact_targets_pass_within_half_a_percent():
    assert validators.kpi_margin("= 16", 16.07) == 0.0
    assert validators.kpi_margin("== 16", 15.93) == 0.0
    assert validators.is_exact_target("== 16") and not validators.is_exact_target(">= 16")
    assert not validators.is_exact_target("= -1") and not validators.is_exact_target("=")
    assert validators.kpi_margin("= 16", 16.16) == pytest.approx(-1.0)
    assert validators.kpi_margin("= 0", 1e-10) == 0.0
    assert validators.kpi_margin("= 0", 0.5) == -100.0
    exact = (
        "KPI-04",
        "Pilot MACs",
        "REQ-PERF-012",
        "—",
        "—",
        "= 16",
        "16",
        "MACs",
        "0",
        "Pass",
        RUN,
    )
    assert not validators.errors(issues_for("kpi", (*GOOD["kpi"], exact)))
    missed = exact[:6] + ("17", "MACs", "-6.25", "Fail", RUN)
    assert not validators.errors(issues_for("kpi", (*GOOD["kpi"], missed)))
    claimed = exact[:6] + ("17", "MACs", "0", "Pass", RUN)
    assert "margin" in rules(issues_for("kpi", (*GOOD["kpi"], claimed)))
    for target in ("= x", "= -1", "=="):
        bad = exact[:5] + (target,) + exact[6:]
        assert "target" in rules(issues_for("kpi", (*GOOD["kpi"], bad))), target


@given(
    value=st.floats(min_value=0.001, max_value=1e6),
    ratio=st.floats(min_value=0.9, max_value=1.1),
)
def test_an_exact_margin_is_zero_inside_the_band_and_negative_outside(value, ratio):
    model = value * ratio
    margin = validators.kpi_margin(f"= {value!r}", model)
    inside = abs(model - value) <= 0.005 * value
    assert (margin == 0.0) is inside
    assert (margin < 0) is not inside


def test_large_margins_are_checked_relative_to_their_size():
    # npu-perf prints four significant digits: 28672 frames/s shows as 28670 and
    # its margin of 95473.33 % as 95470; both must validate.
    row = ("KPI-04", "Frames", "REQ-PERF-006", "WL-02", "single", ">= 30", "28670")
    pasted = row + ("frames/s", "95470", "Pass", RUN)
    assert not validators.errors(issues_for("kpi", (*GOOD["kpi"], pasted)))
    wrong = row + ("frames/s", "95300", "Pass", RUN)
    assert "margin" in rules(issues_for("kpi", (*GOOD["kpi"], wrong)))
    small = mutate("kpi", "Margin (%)", "25.6")
    assert "margin" in rules(issues_for("kpi", small))
    assert not validators.errors(issues_for("kpi", mutate("kpi", "Margin (%)", "25.4")))


@given(
    target=st.floats(min_value=0.01, max_value=1e6),
    model=st.floats(min_value=0, max_value=1e6),
)
def test_margin_sign_matches_the_comparison(target, model):
    assume(abs(model - target) > 1e-6 * target)
    assert (validators.kpi_margin(f">= {target!r}", model) >= 0) == (model > target)
    assert (validators.kpi_margin(f"<= {target!r}", model) >= 0) == (model < target)


def test_deferred_dft_items_may_leave_the_target_open():
    deferred = (
        ("Scan", "Full scan, 2 chains", ">= 99% stuck-at", "all", "REQ-DBG-001"),
        ("JTAG", "Deferred to the production die", "n/a", "all", "—"),
        ("MBIST", "not in pilot: no SRAM macros", "—", "all", "—"),
    )
    assert not validators.errors(issues_for("dft", deferred))
    open_target = (("JTAG", "IEEE 1149.1 TAP", "n/a", "all", "—"),)
    assert "measurable" in rules(issues_for("dft", open_target))
    vague = (("JTAG", "Deferred to production", "good", "all", "—"),)
    assert "measurable" in rules(issues_for("dft", vague))


@given(gop=st.floats(min_value=0.001, max_value=1e6), mb=st.floats(min_value=0.001, max_value=1e6))
def test_consistent_intensity_always_passes(gop, mb):
    rows = ((("WL-01", "prefill", "x", f"{gop}", f"{mb}", f"{gop * 1000 / mb}", RUN)),)
    assert "intensity" not in rules(issues_for("op", rows))


def test_roofline_bound_rules():
    compute_row = mutate("roofline", "Bound", "memory", row=1)
    assert "roofline" in rules(issues_for("roofline", compute_row))
    no_traffic = mutate("roofline", "Bound", "memory", row=2)
    assert "roofline" in rules(issues_for("roofline", no_traffic))
    over = mutate("roofline", "Attainable GOPS", "25", row=1)
    assert not validators.errors(issues_for("roofline", over))
    over_peak = mutate("roofline", "Attainable GOPS", "120", row=2)
    assert "roofline" in rules(issues_for("roofline", over_peak))
    over_traffic = mutate("roofline", "Attainable GOPS", "30", row=0)
    assert "roofline" in rules(issues_for("roofline", over_traffic))


def test_bad_numbers_skip_the_arithmetic_rules():
    rows = mutate("op", "MB", "x")
    assert "intensity" not in rules(issues_for("op", rows))
    rows = mutate("roofline", "Peak GOPS", "x")
    assert "roofline" not in rules(issues_for("roofline", rows))
    rows = mutate("kpi", "Model", "x")
    assert "margin" not in rules(issues_for("kpi", rows))
    rows = mutate("kpi", "Margin (%)", "x")
    assert "verdict" not in rules(issues_for("kpi", rows))
    rows = mutate("register", "Width", "24")
    assert {"alignment", "fields", "reset-width"}.isdisjoint(rules(issues_for("register", rows)))
    rows = mutate("candidate", "Score", "x")
    assert "selected" not in rules(issues_for("candidate", rows))
    rows = mutate("op", "Intensity", "—", row=0)
    assert "intensity" in rules(issues_for("op", rows))


# --------------------------------------------------------------------------
# Multi-table documents and the selection matrix
# --------------------------------------------------------------------------


def selection(*rows: tuple[str, ...], header: tuple[str, ...] = ("CAND-01", "CAND-02")) -> str:
    """Render a selection matrix."""
    return render_table((*layout.SELECTION_PREFIX, *header), rows)


MATRIX = (
    ("Decode rate", "0.6", "REQ-PERF-001", "8", "6"),
    ("Area", "0.4", "REQ-AREA-001", "8", "7.25"),
)


def selection_doc(matrix: str | None = None, totals: bool = True, candidates=None) -> str:
    """Build an architecture-selection.md text."""
    parts = [
        "# Architecture selection\n",
        matrix if matrix is not None else selection(*MATRIX),
        "\n## Weighted totals\n\nCAND-01 8.0, CAND-02 6.5.\n" if totals else "",
        "\n",
        table("candidate", candidates or GOOD["candidate"]),
    ]
    return "\n".join(parts)


SELECTION_PATH = ARCH + "architecture-selection.md"


def test_selection_document_is_valid():
    found = validators.validate_document(SELECTION_PATH, selection_doc())
    assert not validators.errors(found), [i.render() for i in found]


def test_selection_document_rules():
    no_totals = validators.validate_document(SELECTION_PATH, selection_doc(totals=False))
    assert "weighted-totals" in rules(no_totals)
    wrong = mutate("candidate", "Score", "7.5")
    assert "selection-total" in rules(
        validators.validate_document(SELECTION_PATH, selection_doc(candidates=wrong))
    )
    extra = (
        *GOOD["candidate"],
        ("CAND-03", "Other", "REF-coral", "—", "DP-03", "1", "Rejected", "Area"),
    )
    unscored = validators.validate_document(SELECTION_PATH, selection_doc(candidates=extra))
    assert "selection-columns" in rules(unscored)
    ghost = selection(*(r + ("5",) for r in MATRIX), header=("CAND-01", "CAND-02", "CAND-09"))
    assert "selection-columns" in rules(
        validators.validate_document(SELECTION_PATH, selection_doc(ghost))
    )


@pytest.mark.parametrize(
    ("matrix", "rule"),
    [
        (
            selection(
                ("Decode", "0.7", "REQ-PERF-001", "8", "6"),
                ("Area", "0.4", "REQ-AREA-001", "8", "7"),
            ),
            "weights-sum",
        ),
        (selection(("Decode", "x", "REQ-PERF-001", "8", "6")), "number"),
        (selection(("Decode", "1", "REQ-PERF-001", "11", "6")), "score-range"),
        (selection(("Decode", "1", "PR-001", "8", "6")), "refs"),
        (
            selection(("Decode", "1", "REQ-PERF-001", "8", "6"), header=("CAND-01", "Option B")),
            "selection-column",
        ),
        (render_table((*layout.SELECTION_PREFIX, "CAND-01", "CAND-02"), ()), "empty-table"),
    ],
)
def test_selection_matrix_rules(matrix, rule):
    found = validators.validate_tables(SELECTION_PATH, selection_doc(matrix))
    assert rule in rules(found), [i.render() for i in found]


def test_missing_tables_in_multi_table_documents():
    found = validators.validate_tables(SELECTION_PATH, table("candidate", GOOD["candidate"]))
    assert "missing-table" in rules(found)
    assert "Selection criterion | Weight | Req" in next(
        i.message for i in found if i.rule == "missing-table"
    )
    found = validators.validate_tables(SELECTION_PATH, selection(*MATRIX))
    assert any(i.rule == "missing-table" and "candidate" in i.message for i in found)
    spec = table("block", GOOD["block"]) + "\n" + table("memory", GOOD["memory"])
    found = validators.validate_tables(ARCH + "architecture-spec.md", spec)
    assert any(i.rule == "missing-table" and "partition" in i.message for i in found)
    empty = render_table(layout.HEADERS["partition"], ())
    found = validators.validate_tables(ARCH + "architecture-spec.md", spec + "\n" + empty)
    assert "empty-table" in rules(found)


def test_the_selected_candidate_has_the_highest_weighted_total():
    swapped = (
        GOOD["candidate"][0][:6] + ("Rejected", "Lower decode"),
        GOOD["candidate"][1][:6] + ("Selected", "Cheaper"),
    )
    found = validators.validate_document(SELECTION_PATH, selection_doc(candidates=swapped))
    assert "selected" in rules(found)
    assert "CAND-02 is Selected but CAND-01 has a higher weighted total" in " ".join(
        i.message for i in found
    )
    tie = selection(("Decode", "1", "REQ-PERF-001", "8", "8"))
    level = (GOOD["candidate"][0], GOOD["candidate"][1][:5] + ("8.0",) + GOOD["candidate"][1][6:])
    found = validators.validate_document(SELECTION_PATH, selection_doc(tie, candidates=level))
    assert "selected" not in rules(found), [i.render() for i in found]


def test_a_score_on_the_tolerance_edge_matches_its_total():
    edge = mutate("candidate", "Score", "8.05")
    found = validators.validate_document(SELECTION_PATH, selection_doc(candidates=edge))
    assert "selection-total" not in rules(found)


@pytest.mark.parametrize(
    ("matrix", "present", "absent"),
    [
        # A negative weight is reported once and still counts towards the sum.
        (
            selection(
                ("Decode", "1.2", "REQ-PERF-001", "8", "6"),
                ("Area", "-0.2", "REQ-AREA-001", "8", "7"),
            ),
            {"number"},
            {"weights-sum"},
        ),
        # With no numeric weight the sum is 0.
        (selection(("Decode", "x", "REQ-PERF-001", "8", "6")), {"number", "weights-sum"}, set()),
        (
            selection(("Decode", "1", "REQ-PERF-001", "8", "6"), header=("CAND-01", "CAND-01")),
            {"selection-column"},
            set(),
        ),
    ],
)
def test_selection_matrix_rules_match_the_skill(matrix, present, absent):
    found = rules(validators.validate_tables(SELECTION_PATH, selection_doc(matrix)))
    assert present <= found and not absent & found, found


def test_selection_totals_divide_by_the_weight_sum():
    near = selection(
        ("Decode", "0.6", "REQ-PERF-001", "8", "5"),
        ("Area", "0.39", "REQ-AREA-001", "8", "5"),
    )
    assert validators.selection_totals(near) == {
        "CAND-01": pytest.approx(8.0),
        "CAND-02": pytest.approx(5.0),
    }
    negative = selection(
        ("Decode", "1", "REQ-PERF-001", "8", "5"),
        ("Area", "-0.5", "REQ-AREA-001", "0", "10"),
    )
    assert validators.selection_totals(negative) == {"CAND-01": 8.0, "CAND-02": 5.0}
    zero = selection(("Decode", "0", "REQ-PERF-001", "8", "5"))
    assert validators.selection_totals(zero) == {"CAND-01": 0.0, "CAND-02": 0.0}


@given(
    st.lists(
        st.tuples(
            st.integers(0, 100),
            st.integers(0, 10),
            st.integers(0, 10),
        ),
        min_size=1,
        max_size=5,
    )
)
def test_totals_stay_on_the_score_scale(rows):
    matrix = selection(
        *((f"c{i}", str(w), "REQ-PERF-001", str(a), str(b)) for i, (w, a, b) in enumerate(rows))
    )
    totals = validators.selection_totals(matrix)
    assert all(0.0 <= value <= 10.0 + 1e-9 for value in totals.values())
    if all(w == 0 for w, _, _ in rows):
        assert set(totals.values()) == {0.0}


def test_selection_matrix_outside_its_document_is_ignored():
    assert validators.validate_tables("notes.md", selection(("x", "9", "nope", "99", "99"))) == ()


def test_selection_totals_helper():
    totals = validators.selection_totals(selection(*MATRIX))
    assert totals == {"CAND-01": pytest.approx(8.0), "CAND-02": pytest.approx(6.5)}
    assert validators.selection_totals("no table") == {}
    bad = selection(("Decode", "x", "REQ-PERF-001", "8", "y"))
    assert validators.selection_totals(bad) == {"CAND-01": 0.0, "CAND-02": 0.0}


def test_example_rows_in_the_selection_matrix_are_found():
    doc = selection(("EXAMPLE: decode", "1", "REQ-PERF-001", "8", "6"))
    assert validators.example_row_issues(SELECTION_PATH, doc)


def test_expected_kinds():
    assert validators.expected_kinds(SELECTION_PATH) == ("selection", "candidate")
    assert validators.expected_kinds("notes.md") == ()
    assert validators.expected_kind(UARCH + "clock-reset.md") == "clock"


def test_block_budget_document_uses_the_budget_rules():
    doc = render_table(
        layout.HEADERS["budget"],
        (
            ("Pilot tile", "Area (pilot)", "1", "mm2", "0", "—", "REQ-AREA-001"),
            ("BLK-mac-array", "Area (pilot)", "2", "mm2", "0", "Pilot tile", "REQ-AREA-001"),
        ),
    )
    found = validators.validate_document(UARCH + "block-budget.md", doc)
    assert "budget" in rules(found)


def test_srs_owner_accepts_phase2_agents():
    doc = render_table(
        layout.HEADERS["srs"],
        (
            (
                "REQ-PERF-001",
                "[Prod] x",
                "It shall run.",
                "r",
                "PR-001",
                "performance-modeler",
                "Must",
                ">= 1",
                "Test",
                "Draft",
            ),
        ),
    )
    assert not validators.errors(validators.validate_tables("notes.md", doc))


def test_selection_document_without_a_candidate_table_only_needs_the_totals_section():
    doc = selection(*MATRIX) + "\n## Weighted totals\n\nCAND-01 8.0.\n"
    assert validators.document_issues(SELECTION_PATH, doc) == ()
