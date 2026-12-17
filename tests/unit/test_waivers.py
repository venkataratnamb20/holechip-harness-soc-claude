"""Tests for npu_harness.waivers: the Waiver table and matching findings to waivers."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import waivers as wv
from tests.edakit import write

HEADER = "| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |\n"
RULE = "| --- | --- | --- | --- | --- | --- | --- | --- | --- |\n"


def table(*rows: str) -> str:
    return "# Waivers\n\n" + HEADER + RULE + "".join(row + "\n" for row in rows)


DOC = table(
    "| WAIV-001 | verilator | DECLFILENAME | `pilot/tt/src/project.v` | TT names the top file "
    "project.v | rtl-designer | chief-architect | G7 | Approved |",
    "| WAIV-002 | verilator | UNUSEDSIGNAL | rtl/core/*.sv | Spare bits | rtl-designer | "
    "chief-architect | 2027-01-31 | Approved |",
    "| WAIV-003 | Verilator | width | rtl/alu.sv:12 | Intended truncation | rtl-designer | "
    "chief-architect | G7 | Approved |",
    "| WAIV-004 | verilator | UNDRIVEN | rtl/x.sv | Proposed only | rtl-designer | "
    "chief-architect | G7 | Proposed |",
    "| WAIV-005 | dft | latch | u_core.lat_* | Latch-based ICG | dft-engineer | "
    "chief-architect | G7 | Approved |",
)


def test_parse_waivers_reads_every_row_with_its_line():
    found = wv.parse_waivers(DOC)
    assert [w.id for w in found] == ["WAIV-001", "WAIV-002", "WAIV-003", "WAIV-004", "WAIV-005"]
    first = found[0]
    assert first.location == "pilot/tt/src/project.v"
    assert (first.tool, first.rule, first.status, first.line) == (
        "verilator",
        "DECLFILENAME",
        "Approved",
        5,
    )
    assert first.approved and not found[3].approved


def test_parse_waivers_without_a_table_is_empty():
    assert wv.parse_waivers("# nothing\n") == ()


def test_location_forms():
    assert wv.location_matches("rtl/a.sv", "rtl/a.sv", 7)
    assert not wv.location_matches("rtl/a.sv", "rtl/b.sv", 7)
    assert wv.location_matches("rtl/a.sv:7", "rtl/a.sv", 7)
    assert not wv.location_matches("rtl/a.sv:7", "rtl/a.sv", 8)
    assert wv.location_matches("rtl/*.sv", "rtl/sub/a.sv", 1)
    assert wv.location_matches("rtl/**", "rtl/sub/a.sv", 1)
    assert not wv.location_matches("tb/*", "rtl/a.sv", 1)
    assert wv.location_matches("`rtl/a.sv`", "rtl/a.sv", 0)
    assert not wv.location_matches("", "rtl/a.sv", 0)
    assert wv.location_matches("rtl/a.sv:*", "rtl/a.sv:*", 0)


def test_waiver_for_needs_approval_tool_rule_and_location():
    found = wv.parse_waivers(DOC)
    assert wv.waiver_for(found, "verilator", "DECLFILENAME", "pilot/tt/src/project.v", 8) == (
        "WAIV-001"
    )
    assert wv.waiver_for(found, "verilator", "UNUSEDSIGNAL", "rtl/core/a.sv", 3) == "WAIV-002"
    assert wv.waiver_for(found, "verilator", "WIDTH", "rtl/alu.sv", 12) == "WAIV-003"
    assert wv.waiver_for(found, "verilator", "WIDTH", "rtl/alu.sv", 13) is None
    assert wv.waiver_for(found, "verilator", "UNDRIVEN", "rtl/x.sv", 1) is None
    assert wv.waiver_for(found, "verible", "DECLFILENAME", "pilot/tt/src/project.v", 8) is None


def test_waiver_for_matches_an_object_name_glob():
    found = wv.parse_waivers(DOC)
    assert wv.waiver_for(found, "dft", "latch", "", 0, "u_core.lat_en") == "WAIV-005"
    assert wv.waiver_for(found, "dft", "latch", "", 0, "u_io.lat_en") is None
    assert wv.waiver_for(found, "dft", "latch", "rtl/x.sv", 3) is None


def test_read_waivers(tmp_path):
    assert wv.read_waivers(tmp_path) == (None, ())
    write(tmp_path, wv.WAIVERS_PATH, DOC)
    rel, found = wv.read_waivers(tmp_path)
    assert rel == wv.WAIVERS_PATH and len(found) == 5
    (tmp_path / wv.WAIVERS_PATH).write_bytes(b"\xff")
    assert wv.read_waivers(tmp_path) == (wv.WAIVERS_PATH, ())


_SEGMENT = st.from_regex(r"[a-z][a-z0-9_]{0,6}", fullmatch=True)
_PATHS = st.lists(_SEGMENT, min_size=1, max_size=4).map(lambda parts: "/".join(parts) + ".sv")
_RULES = st.from_regex(r"[A-Z][A-Z0-9]{1,10}", fullmatch=True)


def _row(ident: int, tool: str, rule: str, location: str, status: str) -> wv.Waiver:
    return wv.Waiver(f"WAIV-{ident:03d}", tool, rule, location, "r", "o", "a", "G7", status, 1)


@given(_PATHS, st.integers(min_value=1, max_value=999), _RULES)
def test_an_exact_location_waives_every_line_and_a_line_location_one(path, line, rule):
    whole = _row(1, "verilator", rule, path, "Approved")
    exact = _row(2, "verilator", rule, f"{path}:{line}", "Approved")
    assert wv.waiver_for((whole,), "verilator", rule.lower(), path, line + 1) == "WAIV-001"
    assert wv.waiver_for((exact,), "verilator", rule, path, line) == "WAIV-002"
    assert wv.waiver_for((exact,), "verilator", rule, path, line + 1) is None


@given(_PATHS, _RULES, st.sampled_from(["Proposed", "Closed", "approved?"]))
def test_only_approved_waivers_waive(path, rule, status):
    row = _row(1, "verilator", rule, path, status)
    assert wv.waiver_for((row,), "verilator", rule, path, 1) is None


@given(_PATHS, _RULES, _RULES)
def test_a_waiver_never_waives_another_rule_or_tool(path, rule, other):
    row = _row(1, "verilator", rule, path, "Approved")
    if other.lower() != rule.lower():
        assert wv.waiver_for((row,), "verilator", other, path, 1) is None
    assert wv.waiver_for((row,), "verible", rule, path, 1) is None


@given(st.lists(_SEGMENT, min_size=2, max_size=4), _RULES)
def test_a_folder_glob_waives_files_below_it(parts, rule):
    folder = parts[0]
    row = _row(1, "verilator", rule, f"{folder}/*", "Approved")
    assert wv.waiver_for((row,), "verilator", rule, "/".join(parts) + ".sv", 3) == "WAIV-001"
    assert wv.waiver_for((row,), "verilator", rule, f"x{folder}/a.sv", 3) is None


def test_ip_licence_waivers_parse_but_never_match_a_tool_finding():
    doc = table(
        "| WAIV-009 | ip | IP-003 | rtl/ip/uart | GPL core kept off silicon | rtl-designer | "
        "chief-architect | G7 | Approved |"
    )
    (row,) = wv.parse_waivers(doc)
    assert (row.tool, row.rule, row.approved) == ("ip", "IP-003", True)
    for tool in ("verilator", "verible", "dft"):
        assert wv.waiver_for((row,), tool, "IP-003", "rtl/ip/uart", 1, "rtl/ip/uart") is None
