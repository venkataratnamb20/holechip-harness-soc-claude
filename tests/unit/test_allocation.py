"""Unit tests for the stage-2 allocation report (npu_harness.allocation)."""

from __future__ import annotations

from hypothesis import given
from hypothesis import strategies as st

from npu_harness import allocation, layout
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


def vp(vid: str, blk: str, req: str = "—") -> tuple[str, ...]:
    """Return a verification-plan row."""
    return (vid, "feature", blk, req, "Simulation", "100% line", "S7")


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
    ISA: doc(("isa", [("0x01", "GEMM", "R", "rd", "C=A*B", "BLK-host", "REQ-IF-001")])),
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
    # Analysis needs no VP row; Test, Simulation, Demonstration and Inspection do.
    assert report.unverified == ("REQ-IF-001", "REQ-PWR-001", "REQ-PROC-001")
    assert report.blocks_without_vp == ("BLK-host",)
    # A requirement carried only by a VP row is not reported as uncarried.
    assert "REQ-SW-001" not in report.unallocated_other
    assert allocation.problems(report) == (
        "testable Must requirements without a VP row: REQ-IF-001, REQ-PWR-001, REQ-PROC-001",
        "blocks without a VP row: BLK-host",
    )


def test_every_method_but_analysis_needs_a_vp_row():
    assert allocation.TESTABLE == ("Test", "Simulation", "Demonstration", "Inspection")
    assert set(allocation.TESTABLE) | {"Analysis"} == set(layout.VERIFICATION)


def test_dangling_requirements_and_blocks_in_stage_two_documents():
    files = dict(FILES)
    files[ISA] = doc(("isa", [("0x01", "GEMM", "R", "rd", "C=A*B", "BLK-dma", "REQ-IF-009")]))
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
    assert "- Requirements: 8; blocks: 3; verification plan: not yet (S5)." in text
    assert "- Unallocated Must hardware requirements: none." in text
    assert "not yet carried (warning): REQ-SW-001, REQ-PROC-001." in text
    assert "VP row" not in text and text.endswith("\n")
    assert allocation.is_current(text.replace("\n", "  \r\n"), report)
    assert not allocation.is_current(text + "extra\n", report)
    planned = allocation.render(allocation.build({**FILES, VPLAN: doc(("vp", []))}, V2))
    assert "- Blocks without a VP row: BLK-mac, BLK-sram, BLK-host." in planned
    assert "verification plan: yes" in planned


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
