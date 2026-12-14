"""Tests for the MR -> PR -> REQ -> SPEC trace graph (npu_harness.trace)."""

from __future__ import annotations

from npu_harness import trace
from npu_harness.layout import HEADERS
from npu_harness.tables import render_table

MRD = "docs/business/mrd.md"
PRD = "docs/requirements/prd.md"
SRS = "docs/requirements/srs.md"
SPEC = "docs/requirements/target-spec-sheet.md"


def srs_row(rid: str, source: str, priority: str = "Must", verification: str = "Test"):
    return (
        rid,
        "t",
        "The NPU shall x.",
        "r",
        source,
        "chief-architect",
        priority,
        ">= 1",
        verification,
        "Draft",
    )


def spec_row(sid: str, req: str):
    return (sid, "Compute", "p", "—", "1", "—", "u", "c", req, "[A1]", "Low")


def docs(**overrides: str) -> dict[str, str]:
    base = {
        MRD: render_table(
            HEADERS["mrd"],
            (
                ("MR-001", "n", "s", "Must", "[S1]"),
                ("MR-002", "n", "s", "Should", "[S1]"),
                ("MR-003", "n", "s", "Could", "[S1]"),
            ),
        ),
        PRD: render_table(
            HEADERS["prd"],
            (
                ("PR-001", "r", "MR-001", "Must", ">= 1"),
                ("PR-002", "r", "MR-002", "Should", ">= 1"),
            ),
        ),
        SRS: render_table(
            HEADERS["srs"],
            (
                srs_row("REQ-PERF-001", "PR-001"),
                srs_row("REQ-MEM-001", "MR-003", "Should"),
                srs_row("REQ-PWR-001", "PR-002", "Must", "Analysis"),
            ),
        ),
        SPEC: render_table(
            HEADERS["spec"],
            (spec_row("SPEC-001", "REQ-PERF-001"), spec_row("SPEC-002", "REQ-MEM-001")),
        ),
    }
    base.update(overrides)
    return base


def test_clean_graph():
    report = trace.build_report(trace.collect_nodes(docs()))
    assert report.ok
    assert report.dangling == ()
    assert report.uncovered == ()
    assert report.orphan_specs == ()
    assert report.untraced_must_reqs == ()
    assert [n.id for n in report.nodes if n.kind == "REQ"] == [
        "REQ-PERF-001",
        "REQ-MEM-001",
        "REQ-PWR-001",
    ]


def test_coverage_helpers():
    report = trace.build_report(trace.collect_nodes(docs()))
    assert trace.prs_for(report, "MR-001") == ("PR-001",)
    assert trace.reqs_for(report, "MR-001") == ("REQ-PERF-001",)
    assert trace.reqs_for(report, "MR-003") == ("REQ-MEM-001",)
    assert trace.specs_for(report, "REQ-PERF-001") == ("SPEC-001",)
    assert trace.specs_for(report, "REQ-PWR-001") == ()


def test_dangling_uncovered_orphans_and_warnings():
    bad = docs()
    bad[PRD] = render_table(HEADERS["prd"], (("PR-001", "r", "MR-001, MR-009", "Must", "1"),))
    bad[SRS] = render_table(
        HEADERS["srs"],
        (srs_row("REQ-PERF-001", "PR-001"), srs_row("REQ-SW-001", "PR-005", "Must", "Test")),
    )
    bad[SPEC] = render_table(
        HEADERS["spec"], (spec_row("SPEC-001", "REQ-PERF-001"), spec_row("SPEC-002", "REQ-X-1"))
    )
    report = trace.build_report(trace.collect_nodes(bad))
    assert not report.ok
    assert [(d.source, d.ref) for d in report.dangling] == [
        ("PR-001", "MR-009"),
        ("REQ-SW-001", "PR-005"),
    ]
    assert report.uncovered == ("MR-002", "MR-003")
    assert report.uncovered_must == ()
    assert report.orphan_specs == ("SPEC-002",)
    assert report.untraced_must_reqs == ("REQ-SW-001",)


def test_uncovered_must_makes_report_fail():
    only_mrd = {MRD: docs()[MRD]}
    report = trace.build_report(trace.collect_nodes(only_mrd))
    assert report.uncovered_must == ("MR-001",)
    assert not report.ok


def test_rows_with_invalid_ids_and_duplicates_are_skipped():
    text = render_table(
        HEADERS["mrd"],
        (("MR-1", "n", "s", "Must", "[S1]"), ("MR-001", "a", "s", "Must", "[S1]")),
    ) + render_table(HEADERS["mrd"], (("MR-001", "b", "s", "Could", "[S1]"),))
    nodes = trace.collect_nodes({MRD: text})
    assert [(n.id, n.priority) for n in nodes] == [("MR-001", "Must")]


def test_render_matrix_is_deterministic_and_complete():
    report = trace.build_report(trace.collect_nodes(docs()))
    text = trace.render_matrix(report)
    assert text == trace.render_matrix(report)
    assert "| MR-001 | Must | PR-001 | REQ-PERF-001 | SPEC-001 |" in text
    assert "| MR-003 | Could | — | REQ-MEM-001 | SPEC-002 |" in text
    assert "| REQ-PWR-001 | Must | Analysis | PR-002 | — |" in text
    assert "No issues." in text
    assert trace.matrix_is_current(text + "\n\n", report)
    assert not trace.matrix_is_current("# old\n", report)


def test_render_matrix_lists_issues():
    report = trace.build_report(trace.collect_nodes({MRD: docs()[MRD]}))
    text = trace.render_matrix(report)
    assert "Uncovered MR (Must): MR-001" in text
    assert "Uncovered MR (Should/Could): MR-002, MR-003" in text


def test_report_to_dict():
    report = trace.build_report(trace.collect_nodes(docs()))
    data = trace.report_to_dict(report)
    assert data["ok"] is True
    assert data["counts"] == {"MR": 3, "PR": 2, "REQ": 3, "SPEC": 2}
    assert data["dangling"] == []
    assert data["chains"][0] == {
        "mr": "MR-001",
        "priority": "Must",
        "pr": ["PR-001"],
        "req": ["REQ-PERF-001"],
        "spec": ["SPEC-001"],
    }


def test_issue_lines():
    bad = {
        MRD: docs()[MRD],
        PRD: render_table(HEADERS["prd"], (("PR-001", "r", "MR-777", "Must", "1"),)),
    }
    report = trace.build_report(trace.collect_nodes(bad))
    lines = trace.issue_lines(report)
    assert any("PR-001 -> MR-777" in line for line in lines)
    assert any("uncovered Must MR: MR-001" in line for line in lines)


def test_render_is_linear_enough_for_5000_rows():
    import time

    n = 5000
    mrd = render_table(
        HEADERS["mrd"], tuple((f"MR-{i:04d}", "n", "s", "Must", "[S1]") for i in range(n))
    )
    prd = render_table(
        HEADERS["prd"], tuple((f"PR-{i:04d}", "r", f"MR-{i:04d}", "Must", "1") for i in range(n))
    )
    srs = render_table(
        HEADERS["srs"], tuple(srs_row(f"REQ-PERF-{i:04d}", f"PR-{i:04d}") for i in range(n))
    )
    spec = render_table(
        HEADERS["spec"], tuple(spec_row(f"SPEC-{i:04d}", f"REQ-PERF-{i:04d}") for i in range(n))
    )
    start = time.perf_counter()
    report = trace.build_report(trace.collect_nodes({MRD: mrd, PRD: prd, SRS: srs, SPEC: spec}))
    text = trace.render_matrix(report)
    elapsed = time.perf_counter() - start
    assert report.ok
    assert "| MR-4999 | Must | PR-4999 | REQ-PERF-4999 | SPEC-4999 |" in text
    assert elapsed < 2.0, elapsed


def test_reqs_for_keeps_document_order_and_deduplicates():
    docs_ = docs()
    docs_[SRS] = render_table(
        HEADERS["srs"],
        (
            srs_row("REQ-SW-001", "MR-001, PR-001"),
            srs_row("REQ-PERF-001", "PR-001"),
            srs_row("REQ-MEM-001", "MR-003", "Should"),
        ),
    )
    report = trace.build_report(trace.collect_nodes(docs_))
    assert trace.reqs_for(report, "MR-001") == ("REQ-SW-001", "REQ-PERF-001")
    assert trace.reqs_for(report, "MR-404") == ()


# ---------------------------------------------------------------- update 1: layouts


def test_sources_follow_the_layout():
    from npu_harness import layout

    v2 = trace.sources_for(layout.layout_for(2))
    assert [s.path for s in v2] == [
        "docs/product-research/concept/mrd.md",
        "docs/product-research/requirements/prd.md",
        "docs/product-research/requirements/srs.md",
        "docs/product-research/requirements/target-spec-sheet.md",
    ]
    assert trace.sources_for(layout.layout_for(1)) == trace.SOURCES
    moved = {source.path: docs()[old.path] for source, old in zip(v2, trace.SOURCES, strict=True)}
    assert trace.collect_nodes(moved, v2) == tuple(
        trace.Node(n.id, n.kind, n.refs, n.priority, n.verification, new, n.line)
        for n, new in (
            (node, v2[trace.KINDS.index(node.kind)].path) for node in trace.collect_nodes(docs())
        )
    )
