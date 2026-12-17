"""Tests for the Phase 3 ID kinds and where they are defined (Phase 3 contract §3)."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import citations, ids, layout
from npu_harness.tables import render_table

V2 = layout.layout_for(2)


def test_stage3_id_patterns():
    assert ids.is_id("IP", "IP-001") and ids.is_id("IP", "IP-1234")
    assert not ids.is_id("IP", "IP-01") and not ids.is_id("IP", "ip-001")
    assert ids.is_id("WAIV", "WAIV-007") and not ids.is_id("WAIV", "WAIV-7")
    assert ids.is_id("TEST", "TEST-100") and not ids.is_id("TEST", "TEST-ab1")
    assert ids.kind_of("WAIV-002") == "WAIV" and ids.kind_of("TEST-003") == "TEST"
    assert ids.find_ids("see IP-002 and WAIV-010, TEST-001.") == ("IP-002", "WAIV-010", "TEST-001")
    # Not inside a longer token.
    assert ids.find_ids("SPEC-IP-001 and IP-0010x") == ()


@given(st.integers(min_value=0, max_value=99999))
def test_numbered_ids_take_three_or_more_digits(number):
    for prefix in ("IP", "WAIV", "TEST"):
        text = f"{prefix}-{number:03d}"
        assert ids.is_id(prefix, text)
        assert ids.find_ids(f"x {text} y", (prefix,)) == (text,)


def _doc(kind: str, rows: list[tuple[str, ...]]) -> str:
    return render_table(layout.HEADERS[kind], rows)


IP_ROW = ("IP-001", "FIFO", "[S1]", "v1.0", "MIT", "BLK-a", "valid/ready", "—")
WAIVER_ROW = (
    "WAIV-001",
    "verilator",
    "UNUSEDSIGNAL",
    "rtl/a.v",
    "spare bit",
    "rtl-designer",
    "chief-architect",
    "G7",
    "Approved",
)
TEST_ROW = ("TEST-001", "tb/a/test_a.py::test_a", "VP-001", "BLK-a", "cocotb", "Pass")


def test_stage3_kinds_are_defined_in_their_tables():
    docs = {
        V2.path("rtl_design"): _doc("ip", [IP_ROW]),
        V2.path("waivers"): _doc("waiver", [WAIVER_ROW]),
        V2.path("verification_status"): _doc("test", [TEST_ROW]),
    }
    known = citations.defined(docs, V2, [])
    assert known["IP"] == (V2.path("rtl_design"), frozenset({"IP-001"}))
    assert known["WAIV"] == (V2.path("waivers"), frozenset({"WAIV-001"}))
    assert known["TEST"] == (V2.path("verification_status"), frozenset({"TEST-001"}))
    text = "IP-001, IP-002, WAIV-001, WAIV-009, TEST-001 and TEST-002 are cited.\n"
    assert [c.ref for c in citations.dangling(text, known)] == ["IP-002", "WAIV-009", "TEST-002"]


def test_a_run_is_defined_in_either_store():
    known = citations.defined({}, V2, [], ["RUN-0123456789.json"], ["RUN-abcdefabcd.json"])
    assert known["RUN"] == (
        "perf/runs or eda/runs",
        frozenset({"RUN-0123456789", "RUN-abcdefabcd"}),
    )
    text = "RUN-0123456789, RUN-abcdefabcd and RUN-ffffffffff.\n"
    assert [c.ref for c in citations.dangling(text, known)] == ["RUN-ffffffffff"]


def test_runs_are_checked_when_only_the_eda_store_exists():
    known = citations.defined({}, V2, [], None, ["RUN-abcdefabcd.json"])
    assert known["RUN"][1] == frozenset({"RUN-abcdefabcd"})
    assert "RUN" not in citations.defined({}, V2, [], None, None)
    # The performance store alone keeps its Phase 2 name.
    assert citations.defined({}, V2, [], ["RUN-0123456789.json"])["RUN"][0] == "perf/runs"


def test_run_files_names_both_stores():
    assert citations.run_files("RUN-0123456789", "perf/runs or eda/runs") == (
        "perf/runs/RUN-0123456789.json or eda/runs/RUN-0123456789.json"
    )
    assert citations.run_files("RUN-0123456789", "perf/runs") == "perf/runs/RUN-0123456789.json"
