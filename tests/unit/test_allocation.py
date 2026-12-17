"""Unit tests for the stage-2 allocation report (npu_harness.allocation)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import allocation, evidence, layout
from npu_harness.layout import HEADERS
from npu_harness.tables import render_table

V2 = layout.LAYOUTS[2]
SRS = V2.path("srs")
ARCH = V2.path("arch_spec")
ISA = V2.path("isa")
KPIS = V2.path("performance_model")
NUMERICS = V2.path("numerics")
VPLAN = V2.path("verification_plan")
SELECTION = V2.path("arch_selection")


def srs_row(req: str, priority: str = "Must", verification: str = "Test") -> tuple[str, ...]:
    """Return an SRS row with the given ID, priority and verification method."""
    return (
        req,
        "t",
        "r",
        "why",
        "PR-001",
        "requirements-engineer",
        priority,
        "a",
        verification,
        "",
    )


def srs(*rows: tuple[str, ...]) -> str:
    """Render an SRS document from rows."""
    return "# SRS\n\n" + render_table(HEADERS["srs"], rows) + "\n"


def doc(*tables: tuple[str, list[tuple[str, ...]]]) -> str:
    """Render a document holding one machine table per ``(kind, rows)``."""
    return "# Doc\n\n" + "\n\n".join(render_table(HEADERS[k], rows) for k, rows in tables) + "\n"


def block(bid: str, req: str = "—") -> tuple[str, ...]:
    """Return a Block-table row."""
    return (bid, "b", "f", "AXI", req)


def vp(vid: str, blk: str, req: str = "—", method: str = "Simulation") -> tuple[str, ...]:
    """Return a verification-plan row."""
    return (vid, "feature", blk, req, method, "100% line", "S7")


def kpi(kid: str, req: str, unit: str) -> tuple[str, ...]:
    """Return a KPI-table row with a unit."""
    return (kid, "k", req, "—", "—", ">= 1", "2", unit, "100", "Pass", "RUN-0123456789")


FILES = {
    SRS: srs(
        srs_row("REQ-PERF-001"),
        srs_row("REQ-MEM-001"),
        srs_row("REQ-NUM-001", verification="Analysis"),
        srs_row("REQ-IF-001"),
        srs_row("REQ-PWR-001"),
        srs_row("REQ-SW-001"),
        srs_row("REQ-PROC-001", verification="Inspection"),
        srs_row("REQ-AREA-001", priority="Should"),
    ),
    ARCH: doc(
        ("block", [block("BLK-mac", "REQ-PERF-001"), block("BLK-sram"), block("BLK-host")]),
        ("memory", [("L1", "BLK-sram", "512", "64", "weights", "REQ-MEM-001")]),
    ),
    ISA: doc(("isa", [("0x01", "GEMM", "R", "rd", "C=A*B", "GEMM", "BLK-host", "REQ-IF-001")])),
    KPIS: doc(
        (
            "kpi",
            [
                (
                    "KPI-01",
                    "Power",
                    "REQ-PWR-001",
                    "WL-01",
                    "decode",
                    "≤ 2 W",
                    "1.7",
                    "W",
                    "15",
                    "Met",
                    "RUN-0123456789",
                )
            ],
        )
    ),
    NUMERICS: doc(
        (
            "numerics",
            [
                (
                    "softmax",
                    "—",
                    "INT8",
                    "INT32",
                    "INT8",
                    "LUT",
                    "0.01",
                    "max-abs",
                    "t",
                    "REQ-NUM-001",
                )
            ],
        )
    ),
}


def test_allocations_follow_each_table():
    report = allocation.build(FILES, V2)
    by_req = {row.req: row for row in report.rows}
    assert [row.req for row in report.rows][:3] == ["REQ-PERF-001", "REQ-MEM-001", "REQ-NUM-001"]
    assert by_req["REQ-PERF-001"].blocks == ("BLK-mac",)
    assert by_req["REQ-MEM-001"].blocks == ("BLK-sram",)
    assert by_req["REQ-IF-001"].blocks == ("BLK-host",)
    assert by_req["REQ-PWR-001"].kpis == ("KPI-01",) and by_req["REQ-PWR-001"].blocks == ()
    assert by_req["REQ-NUM-001"].numerics == ("softmax",)
    assert by_req["REQ-SW-001"].allocated is False and by_req["REQ-SW-001"].hardware is False
    assert by_req["REQ-PERF-001"].hardware is True
    assert report.blocks == ("BLK-mac", "BLK-sram", "BLK-host")
    assert report.planned is False and report.unverified == () and report.blocks_without_vp == ()
    # REQ-AREA-001 is only a Should; REQ-SW-001 and REQ-PROC-001 are not hardware areas.
    assert report.unallocated == ()
    assert report.unallocated_other == ("REQ-SW-001", "REQ-PROC-001")
    assert report.dangling == () and report.ok
    assert allocation.problems(report) == ()


def test_a_memory_row_without_a_block_id_allocates_nothing():
    files = dict(FILES)
    files[ARCH] = doc(
        ("block", [block("BLK-mac", "REQ-PERF-001"), block("BLK-host")]),
        ("memory", [("DRAM", "off-chip", "—", "8", "weights", "REQ-MEM-001")]),
    )
    report = allocation.build(files, V2)
    assert report.unallocated == ("REQ-MEM-001",)
    assert not report.ok
    assert allocation.problems(report) == (
        "Must requirements not carried by a block, KPI or numerics row: REQ-MEM-001",
    )


def test_g4_rules_apply_once_the_verification_plan_exists():
    files = dict(FILES)
    files[VPLAN] = doc(
        (
            "vp",
            [
                vp("VP-001", "BLK-mac", "REQ-PERF-001, REQ-MEM-001"),
                vp("VP-002", "BLK-sram", "REQ-SW-001"),
            ],
        )
    )
    report = allocation.build(files, V2)
    by_req = {row.req: row for row in report.rows}
    assert report.planned and by_req["REQ-PERF-001"].vps == ("VP-001",)
    # Test, Simulation, Demonstration and Inspection need a VP row; Analysis an analysis one.
    assert report.unverified == ("REQ-IF-001", "REQ-PWR-001", "REQ-PROC-001")
    assert report.unanalysed == ("REQ-NUM-001",)
    assert report.blocks_without_vp == ("BLK-host",)
    # A requirement carried only by a VP row is not reported as uncarried.
    assert "REQ-SW-001" not in report.unallocated_other
    assert allocation.problems(report) == (
        "testable Must requirements without a VP row: REQ-IF-001, REQ-PWR-001, REQ-PROC-001",
        "Must requirements verified by Analysis without an analysis VP row: REQ-NUM-001",
        "blocks without a VP row: BLK-host",
    )


def test_an_analysis_must_needs_an_analysis_vp_row():
    def report(*rows):
        return allocation.build({**FILES, VPLAN: doc(("vp", list(rows)))}, V2)

    simulated = report(vp("VP-001", "BLK-mac", "REQ-NUM-001"))
    assert simulated.unanalysed == ("REQ-NUM-001",) and not simulated.ok
    analysed = report(vp("VP-001", "BLK-mac", "REQ-NUM-001", method="analysis"))
    by_req = {row.req: row for row in analysed.rows}
    assert analysed.unanalysed == () and by_req["REQ-NUM-001"].analyses == ("VP-001",)
    # A Should requirement verified by Analysis needs nothing, and nothing applies before S5.
    should = srs(srs_row("REQ-NUM-002", "Should", "Analysis"))
    assert allocation.build({SRS: should, VPLAN: doc(("vp", []))}, V2).unanalysed == ()
    assert allocation.build(FILES, V2).unanalysed == ()


@pytest.mark.parametrize(
    ("unit", "area"),
    [
        ("tokens/s", "PERF"),
        ("ms", "PERF"),
        ("frames/s per stream", "PERF"),
        ("fraction", "PERF"),
        ("TOPS", "PERF"),
        ("MACs", "PERF"),
        ("MB/s", "PERF"),
        ("W", "PWR"),
        ("mW", "PWR"),
        ("µW", "PWR"),
        ("mJ/token", "PWR"),
        ("mJ per pipeline-second", "PWR"),
        ("TOPS/W", "PWR"),
        ("frames/s per W", "PWR"),
        ("inferences/J", "PWR"),
        ("mA", "PWR"),
        ("mm2", "AREA"),
        ("mm2 die", "AREA"),
        ("µm²", "AREA"),
        ("kGE", "AREA"),
        ("KB", "MEM"),
        ("MiB", "MEM"),
        ("bytes", "MEM"),
        ("MHz", "CLK"),
        ("GHz", "CLK"),
    ],
)
def test_a_kpi_unit_names_the_requirement_area_it_measures(unit, area):
    assert allocation.kpi_area(unit) == area


@given(st.text(max_size=20))
def test_every_unit_measures_exactly_one_area(unit):
    assert allocation.kpi_area(unit) in allocation.KPI_AREAS


def test_a_kpi_allocates_only_the_requirements_of_its_metric_area():
    files = dict(FILES)
    files[SRS] = srs(
        srs_row("REQ-PERF-001"),
        srs_row("REQ-PWR-001"),
        srs_row("REQ-MEM-001"),
        srs_row("REQ-CLK-001", verification="Analysis"),
        srs_row("REQ-AREA-001"),
    )
    files[ARCH] = doc(("block", [block("BLK-mac")]))
    files[KPIS] = doc(
        (
            "kpi",
            [
                kpi("KPI-01", "REQ-PERF-001, REQ-MEM-001, REQ-CLK-001", "tokens/s"),
                kpi("KPI-02", "REQ-PWR-001, REQ-PERF-001", "W"),
                kpi("KPI-03", "REQ-AREA-001, REQ-MEM-001", "mm2 die"),
            ],
        )
    )
    report = allocation.build(files, V2)
    by_req = {row.req: row for row in report.rows}
    assert by_req["REQ-PERF-001"].kpis == ("KPI-01",)
    assert by_req["REQ-PWR-001"].kpis == ("KPI-02",)
    assert by_req["REQ-AREA-001"].kpis == ("KPI-03",)
    # Cited only by KPIs of another metric: not allocated by them.
    assert report.unallocated == ("REQ-MEM-001", "REQ-CLK-001")
    assert allocation.kpi_allocates(
        {"Unit": "MHz", "Req": "REQ-CLK-001"}, "REQ-CLK-001"
    ) and not allocation.kpi_allocates({"Unit": "MHz", "Req": "REQ-PERF-001"}, "REQ-CLK-001")


def test_every_method_but_analysis_needs_a_vp_row():
    assert allocation.TESTABLE == ("Test", "Simulation", "Demonstration", "Inspection")
    assert set(allocation.TESTABLE) | {"Analysis"} == set(layout.VERIFICATION)


def test_dangling_requirements_and_blocks_in_stage_two_documents():
    files = dict(FILES)
    files[ISA] = doc(
        ("isa", [("0x01", "GEMM", "R", "rd", "C=A*B", "GEMM", "BLK-dma", "REQ-IF-009")])
    )
    files[SELECTION] = (
        "# Selection\n\n"
        "| Selection criterion | Weight | Req | CAND-01 |\n| --- | --- | --- | --- |\n"
        "| Throughput | 1.0 | REQ-PERF-404 | 8 |\n"
    )
    files["docs/product-research/requirements/prd.md"] = "REQ-NOPE-001 outside stage 2\n"
    report = allocation.build(files, V2)
    assert report.dangling == (
        f"{SELECTION} -> REQ-PERF-404",
        f"{ISA} -> REQ-IF-009",
        f"{ISA} -> BLK-dma",
    )
    assert "dangling references: " in allocation.problems(report)[-1]


def test_without_an_srs_requirements_are_not_dangling_but_blocks_are():
    files = {ISA: FILES[ISA]}
    report = allocation.build(files, V2)
    assert report.rows == () and report.blocks == ()
    assert report.dangling == (f"{ISA} -> BLK-host",)
    assert allocation.build({}, V2).ok


def test_render_and_currency():
    report = allocation.build(FILES, V2)
    text = allocation.render(report)
    assert text.startswith("# Requirement allocation\n\nGenerated by `npu-trace allocation")
    assert "| REQ-PERF-001 | Must | Test | BLK-mac | — | — | — |" in text
    assert "| REQ-PWR-001 | Must | Test | — | KPI-01 | — | — |" in text
    # The counts sit in a table, so `npu-trace evidence` does not flag the generated file.
    assert "| Requirements | Blocks | Verification plan |" in text
    assert "| 8 | 3 | not yet (S5) |" in text
    assert evidence.scan(V2.allocation, text).findings == ()
    assert "- Unallocated Must hardware requirements: none." in text
    assert "not yet carried (warning): REQ-SW-001, REQ-PROC-001." in text
    assert "VP row" not in text and text.endswith("\n")
    assert allocation.is_current(text.replace("\n", "  \r\n"), report)
    assert not allocation.is_current(text + "extra\n", report)
    planned = allocation.render(allocation.build({**FILES, VPLAN: doc(("vp", []))}, V2))
    assert "- Blocks without a VP row: BLK-mac, BLK-sram, BLK-host." in planned
    assert "- Analysis Must requirements without an analysis VP row: REQ-NUM-001." in planned
    assert "| 8 | 3 | yes |" in planned


def test_report_to_dict():
    data = allocation.report_to_dict(allocation.build(FILES, V2))
    assert list(data) == [
        "ok",
        "planned",
        "blocks",
        "rows",
        "unallocated",
        "unallocated_other",
        "unverified",
        "unanalysed",
        "blocks_without_vp",
        "dangling",
    ]
    assert data["rows"][0] == {
        "req": "REQ-PERF-001",
        "priority": "Must",
        "verification": "Test",
        "blocks": ["BLK-mac"],
        "kpis": [],
        "numerics": [],
        "vps": [],
        "analyses": [],
    }


_AREAS = st.sampled_from(("PERF", "MEM", "SW", "PROC", "CLK"))


@given(st.lists(st.tuples(_AREAS, st.booleans(), st.booleans()), min_size=1, max_size=8))
def test_unallocated_is_exactly_the_uncarried_must_hardware_rows(spec):
    reqs = [(f"REQ-{area}-{n:03d}", must, carried) for n, (area, must, carried) in enumerate(spec)]
    files = {
        SRS: srs(*(srs_row(req, "Must" if must else "Could") for req, must, _ in reqs)),
        ARCH: doc(("block", [block("BLK-a", ", ".join(r for r, _, c in reqs if c) or "—")])),
    }
    report = allocation.build(files, V2)
    expected = tuple(
        req
        for req, must, carried in reqs
        if must and not carried and req.split("-")[1] in allocation.HARDWARE_AREAS
    )
    assert report.unallocated == expected


# ---------------------------------------------------------------- Phase 3: VP -> TEST


def _vp_files(lay):
    vp = render_table(
        layout.HEADERS["vp"],
        [
            ("VP-001", "GEMM", "BLK-a", "REQ-NUM-001", "simulation", "100 %", "S6"),
            ("VP-002", "Softmax", "BLK-b", "REQ-NUM-001", "simulation", "100 %", "S7"),
            ("VP-003", "Link", "BLK-b", "REQ-IF-001", "formal", "pass", "S7"),
        ],
    )
    tests = render_table(
        layout.HEADERS["test"],
        [
            ("TEST-001", "tb/a/test_a.py::test_a", "VP-001", "BLK-a", "cocotb", "Pass"),
            ("TEST-002", "tb/b/test_b.py::test_b", "VP-001, VP-002", "BLK-b", "cocotb", "Fail"),
            ("TEST-003", "formal/b.sby", "VP-002", "BLK-b", "formal", "Pass"),
        ],
    )
    return {lay.path("verification_plan"): vp, lay.path("verification_status"): tests}


def test_verification_rows_map_vp_rows_to_tests():
    lay = layout.layout_for(2)
    found = allocation.verification(_vp_files(lay), lay)
    assert found == (
        allocation.Verification("VP-001", "BLK-a", "S6", ("TEST-001", "TEST-002"), ("TEST-001",)),
        allocation.Verification("VP-002", "BLK-b", "S7", ("TEST-002", "TEST-003"), ("TEST-003",)),
        allocation.Verification("VP-003", "BLK-b", "S7", (), ()),
    )
    text = allocation.render_verification(found)
    assert text.startswith("## Verification status (VP -> TEST)\n\n| VP | Block | Stage | Tests |")
    assert "| VP-001 | BLK-a | S6 | TEST-001, TEST-002 | TEST-001 |" in text
    assert "| VP-003 | BLK-b | S7 | — | — |" in text
    assert allocation.verification_to_dicts(found)[0] == {
        "vp": "VP-001",
        "block": "BLK-a",
        "stage": "S6",
        "tests": ["TEST-001", "TEST-002"],
        "passing": ["TEST-001"],
    }
    plan_only = {lay.path("verification_plan"): _vp_files(lay)[lay.path("verification_plan")]}
    assert allocation.verification(plan_only, lay) == ()
