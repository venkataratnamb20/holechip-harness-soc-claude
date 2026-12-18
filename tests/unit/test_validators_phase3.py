"""Tests for the Phase 3 table rules (npu_harness.validators, Phase 3 contract §4)."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import layout, validators
from npu_harness.tables import render_table

V2 = layout.layout_for(2)
RTL = V2.path("rtl_design")
TILE = V2.path("tile_integration")
CDC = V2.path("cdc_review")
WAIVERS = V2.path("waivers")
DFT = V2.path("dft_implementation")
TESTS = V2.path("verification_status")


def table(kind: str, rows: list[tuple[str, ...]]) -> str:
    return render_table(layout.HEADERS[kind], rows)


def rules(path: str, text: str) -> list[str]:
    """Return the rules of the error issues, in order."""
    return [i.rule for i in validators.errors(validators.validate_document(path, text))]


MODULE = ("mac_array", "rtl/mac/mac_array.sv", "BLK-mac-array", "pilot", "Implemented", "—")


def test_a_valid_module_table_passes_and_is_expected():
    assert rules(RTL, table("module", [MODULE])) == []
    assert rules(RTL, "# RTL design\n") == ["missing-table"]
    assert validators.expected_kinds(RTL) == ("module",)


def test_module_cells():
    bad = ("2mac", "/abs/mac.sv", "mac", "fpga", "Done", "")
    assert rules(RTL, table("module", [bad])) == ["verilog-name", "path", "bad-id", "enum", "enum"]
    for path in ("rtl/../x.sv", "rtl/mac.vhd", "rtl/a b.sv"):
        row = (MODULE[0], path, *MODULE[2:])
        assert rules(RTL, table("module", [row])) == ["path"], path
    deferred = (*MODULE[:4], "Deferred", "—")
    assert rules(RTL, table("module", [deferred])) == ["note"]
    reasoned = (*MODULE[:4], "Deferred", "production only: PCIe PHY")
    assert rules(RTL, table("module", [reasoned])) == []
    escaped = ("tt_um_x$top", "pilot/tt/src/project.v", "BLK-a", "both", "Implemented", "")
    assert rules(RTL, table("module", [escaped])) == []


def test_a_deferred_module_needs_no_file_and_an_implemented_one_does():
    """A production block without RTL is a Deferred row with File `—` (finding P-06)."""
    no_file = ("pcie_phy", "—", "BLK-pcie", "production", "Deferred", "production only: no RTL")
    assert rules(RTL, table("module", [MODULE, no_file])) == []
    unreasoned = (*no_file[:5], "—")
    assert rules(RTL, table("module", [unreasoned])) == ["note"]
    implemented = (*no_file[:4], "Implemented", "—")
    issues = validators.errors(validators.validate_document(RTL, table("module", [implemented])))
    assert [issue.rule for issue in issues] == ["file"]
    assert "an Implemented row names the File that declares the module" in issues[0].message
    bad_path = ("pcie_phy", "rtl/pcie.vhd", "BLK-pcie", "production", "Deferred", "later")
    assert rules(RTL, table("module", [bad_path])) == ["path"]
    blank = ("pcie_phy", "", "BLK-pcie", "production", "Deferred", "later")
    assert rules(RTL, table("module", [blank])) == ["required"]


def test_module_names_are_unique():
    assert rules(RTL, table("module", [MODULE, MODULE])) == ["duplicate-row"]


IP = ("IP-001", "async FIFO", "https://example.org/fifo", "v1.2", "Apache-2.0", "BLK-a", "AXI", "—")


def test_ip_table_rules():
    assert rules(RTL, table("module", [MODULE]) + "\n" + table("ip", [IP])) == []
    bad = ("IP-1", "x", "vendor", "", "GPL 3", "a", "", "")
    found = rules(RTL, table("module", [MODULE]) + "\n" + table("ip", [bad]))
    assert found == ["bad-id", "source", "required", "license", "refs", "required"]
    for spdx in ("GPL-3.0-only", "MIT OR Apache-2.0", "Apache-2.0 WITH LLVM-exception"):
        row = (*IP[:4], spdx, *IP[5:])
        assert rules(RTL, table("module", [MODULE]) + "\n" + table("ip", [row])) == [], spdx
    twice = rules(RTL, table("module", [MODULE]) + "\n" + table("ip", [IP, IP]))
    assert twice == ["duplicate-id"]


PIN = ("ui_in[0]", "pcie_rx", "BLK-host-if", "in", "lane 0")


def test_pin_table_rules():
    assert rules(TILE, table("pin", [PIN])) == []
    assert validators.expected_kinds(TILE) == ("pin",)
    bad = ("ui_in[8]", "x", "host", "bus", "")
    assert rules(TILE, table("pin", [bad])) == ["enum", "bad-id", "enum"]
    assert rules(TILE, table("pin", [PIN, PIN])) == ["duplicate-row"]
    wrong = [
        ("ui_in[1]", "a", "BLK-a", "out", ""),
        ("uo_out[0]", "b", "BLK-a", "in", ""),
        ("clk", "c", "BLK-a", "inout", ""),
        ("rst_n", "d", "BLK-a", "out", ""),
        ("ena", "e", "BLK-a", "out", ""),
    ]
    assert rules(TILE, table("pin", wrong)) == ["pin-direction"] * 5
    fine = [("uio[3]", "f", "BLK-a", direction, "") for direction in ("in", "out", "inout")]
    fine = [(f"uio[{n}]", *row[1:]) for n, row in enumerate(fine)]
    assert rules(TILE, table("pin", [*fine, ("uo_out[1]", "g", "BLK-a", "out", "")])) == []


CROSSING = ("pcie_clk", "core_clk", "cmd", "async-fifo", "host_if.u_cmd_fifo", "Reviewed")


def test_cdc_review_rules():
    assert rules(CDC, table("cdc_review", [CROSSING])) == []
    assert validators.expected_kinds(CDC) == ()
    waived = (*CROSSING[:5], "WAIV-001")
    assert rules(CDC, table("cdc_review", [waived])) == []
    bad = ("a", "a", "s", "magic", "u-1", "OK")
    assert rules(CDC, table("cdc_review", [bad])) == ["cdc", "enum", "instance", "enum"]


WAIVER = (
    "WAIV-001",
    "verilator",
    "UNUSEDSIGNAL",
    "pilot/tt/src/project.v:12",
    "Unused spare input bits",
    "rtl-designer",
    "chief-architect",
    "G7",
    "Approved",
)


def test_waiver_rules():
    assert rules(WAIVERS, table("waiver", [WAIVER])) == []
    assert validators.expected_kinds(WAIVERS) == ()
    dated = (*WAIVER[:7], "2027-03-31", "Proposed")
    globbed = ("WAIV-002", "dft", "latch", "rtl/**/*.sv", *WAIVER[4:])
    assert rules(WAIVERS, table("waiver", [dated, globbed])) == []
    bad = ("W-1", "lint", "", "/etc/x", "r", "rtl-designer", "rtl-designer", "soon", "Open")
    found = rules(WAIVERS, table("waiver", [bad]))
    assert found == ["bad-id", "enum", "required", "location", "approver", "expiry", "enum"]
    for location in ("a b.v", "../x.v"):
        row = (*WAIVER[:3], location, *WAIVER[4:])
        assert rules(WAIVERS, table("waiver", [row])) == ["location"], location
    same = (*WAIVER[:6], " RTL-Designer ", *WAIVER[7:])
    assert rules(WAIVERS, table("waiver", [same])) == ["approver"]
    assert rules(WAIVERS, table("waiver", [WAIVER, WAIVER])) == ["duplicate-id"]
    assert rules(WAIVERS, table("waiver", [(*WAIVER[:7], "2027-02-30", "Closed")])) == ["expiry"]


IMPL = ("Scan", "Full scan, 2 chains", "scan_mux, tt_um_x.u_scan", "all", "Implemented", "—")


def test_dft_implementation_rules():
    assert rules(DFT, table("dft_impl", [IMPL])) == []
    assert validators.expected_kinds(DFT) == ("dft_impl",)
    deferred = ("JTAG", "TAP", "—", "BLK-host-if", "Deferred", "Not in pilot: no pins")
    not_applicable = ("BIST", "none", "n/a", "BLK-sram", "Not applicable", "no SRAM macro")
    assert rules(DFT, table("dft_impl", [deferred, not_applicable])) == []
    missing_note = ("JTAG", "TAP", "—", "BLK-host-if", "Deferred", "")
    assert rules(DFT, table("dft_impl", [missing_note])) == ["note"]
    missing_impl = ("Scan", "x", "—", "all", "Implemented", "")
    assert rules(DFT, table("dft_impl", [missing_impl])) == ["implementation"]
    bad = ("Scan", "x", "scan mux", "everything", "Done", "")
    assert rules(DFT, table("dft_impl", [bad])) == ["instance", "refs", "enum"]


OP = ("GEMM (W4A8, group 32)", "BLK-mac-array", "pilot", "Implemented", "—")


def with_ops(*rows: tuple[str, ...]) -> str:
    """Render an rtl-design.md body: the Module table, then an Op implementation table."""
    return table("module", [MODULE]) + "\n## Operations\n\n" + table("op_impl", list(rows))


def test_op_implementation_rules():
    """The table that says which Numerics ops of a judged block the RTL implements."""
    assert rules(RTL, with_ops(OP)) == []
    assert validators.expected_kinds(RTL) == ("module",), (
        "optional where no ISA row of a judged block names an op: golden_compared asks for it"
    )
    deferred = ("convolution", "BLK-mac-array", "production", "Deferred", "production die only")
    blank_note = ("softmax", "BLK-softmax", "both", "Implemented", "")
    assert rules(RTL, with_ops(OP, deferred, blank_note)) == []
    unreasoned = (*deferred[:4], "—")
    issues = validators.errors(validators.validate_document(RTL, with_ops(unreasoned)))
    assert [issue.rule for issue in issues] == ["note"]
    assert "a Deferred row needs a Note (the reason)" in issues[0].message
    bad = ("GEMM", "mac", "fpga", "Done", "")
    assert rules(RTL, with_ops(bad)) == ["bad-id", "enum", "enum"]
    no_op = ("", "BLK-mac-array", "pilot", "Implemented", "")
    assert rules(RTL, with_ops(no_op)) == ["required"]
    assert rules(RTL, with_ops(OP, OP)) == ["duplicate-row"]
    other_block = (OP[0], "BLK-softmax", *OP[2:])
    assert rules(RTL, with_ops(OP, other_block)) == []


TEST = ("TEST-001", "pilot/tt/test/test_gemm.py::test_gemm_vectors", "VP-001", "BLK-a", "cocotb")


def test_test_table_rules():
    assert rules(TESTS, table("test", [(*TEST, "Pass")])) == []
    assert validators.expected_kinds(TESTS) == ("test",)
    formal = ("TEST-002", "formal/host_if.sby", "VP-002, VP-003", "BLK-a", "formal", "Planned")
    assert rules(TESTS, table("test", [formal])) == []
    no_function = ("TEST-003", "pilot/tt/test/test_gemm.py", "VP-001", "BLK-a", "cocotb", "Fail")
    assert rules(TESTS, table("test", [no_function])) == ["test-ref"]
    bad = ("T-1", "a b.py::f", "REQ-PERF-001", "a", "unit", "Passed")
    assert rules(TESTS, table("test", [bad])) == [
        "bad-id",
        "test-ref",
        "refs",
        "bad-id",
        "enum",
        "enum",
    ]
    twice = [(*TEST, "Pass"), (*TEST, "Pass")]
    assert rules(TESTS, table("test", twice)) == ["duplicate-id"]
    assert rules(TESTS, table("test", [("TEST-004", "tb/x.py::", *TEST[2:], "Pass")])) == [
        "test-ref"
    ]


def test_signoff_takes_the_stage3_scopes_and_agents():
    rows = [
        ("rtl-designer", "rtl, ip, tile", "2026-12-17", "—"),
        ("formal-engineer", "tests", "2026-12-17", "—"),
        ("security-architect", "rtl", "2026-12-17", "advisory"),
        ("dft-engineer", "dft-implementation", "2026-12-17", "—"),
    ]
    text = table("module", [MODULE]) + "\n" + table("signoff", rows)
    assert rules(RTL, text) == []


@given(
    st.from_regex(r"[A-Za-z_][A-Za-z0-9_$]{0,20}", fullmatch=True).filter(
        # TBD, TODO, XXX and EXAMPLE are placeholders in any machine-table cell.
        lambda name: not validators.is_placeholder(name) and not validators.is_example(name)
    )
)
def test_any_verilog_identifier_is_a_module_name(name):
    row = (name, *MODULE[1:])
    assert rules(RTL, table("module", [row])) == []


@given(st.sampled_from(layout.TT_PINS), st.sampled_from(layout.DIRECTIONS))
def test_pin_directions_follow_the_pin_kind(pin, direction):
    found = rules(TILE, table("pin", [(pin, "p", "BLK-a", direction, "")]))
    allowed = (
        pin.startswith("uio")
        or (pin.startswith("uo_out") and direction == "out")
        or (not pin.startswith(("uio", "uo_out")) and direction == "in")
    )
    assert found == ([] if allowed else ["pin-direction"])
