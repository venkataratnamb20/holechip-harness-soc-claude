"""Tests for trace IDs cited anywhere in a document (npu_harness.citations, finding R1)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import citations, layout
from npu_harness.layout import HEADERS
from npu_harness.tables import render_table

V2 = layout.LAYOUTS[2]
SPEC = V2.path("spec")
SRS = V2.path("srs")
RISKS = V2.path("risk_register")


def spec_doc(*ids: str) -> str:
    rows = tuple(
        (i, "Compute", "p", "—", "1", "—", "x", "c", "REQ-PERF-001", "[A1]", "Low") for i in ids
    )
    return "# Spec\n\n" + render_table(HEADERS["spec"], rows) + "\n"


def test_cited_finds_every_kind_with_lines_and_skips_code_and_comments():
    text = (
        "# Doc\n"
        "See SPEC-517 and REQ-PERF-001, BM-04 and COMP-hailo-10h.\n"
        "Also IDEA-03, WL-01, MR-007, PR-012, RISK-004 and ADR-0002; SPEC-517 again.\n"
        "```\nSPEC-999 in code\n```\n"
        "<!-- SPEC-998 in a comment -->\n"
        "`SPEC-501` in an inline code span counts.\n"
    )
    found = citations.cited(text)
    assert [(c.ref, c.kind, c.line) for c in found] == [
        ("SPEC-517", "SPEC", 2),
        ("REQ-PERF-001", "REQ", 2),
        ("BM-04", "BM", 2),
        ("COMP-hailo-10h", "COMP", 2),
        ("IDEA-03", "IDEA", 3),
        ("WL-01", "WL", 3),
        ("MR-007", "MR", 3),
        ("PR-012", "PR", 3),
        ("RISK-004", "RISK", 3),
        ("ADR-0002", "ADR", 3),
        ("SPEC-517", "SPEC", 3),
        ("SPEC-501", "SPEC", 8),
    ]


def test_cited_ignores_id_lookalikes():
    text = "XSPEC-517, SPEC-5, MR-07, ADR-12, BM-4, SPEC-517a, notCOMP-x, REQ-FOO-001\n"
    assert citations.cited(text) == ()


def test_defined_reads_the_id_column_of_each_defining_table():
    docs = {
        SPEC: spec_doc("SPEC-001", "SPEC-501"),
        RISKS: render_table(HEADERS["risk"], (("RISK-001", "r", "1", "1", "o", "m", "t", "Open"),)),
    }
    known = citations.defined(docs, V2, ("ADR-0001-pilot-pdk.md", "README.md", "ADR-0002.md"))
    assert known["SPEC"] == (SPEC, frozenset({"SPEC-001", "SPEC-501"}))
    assert known["RISK"] == (RISKS, frozenset({"RISK-001"}))
    assert known["ADR"] == ("docs/decisions", frozenset({"ADR-0001", "ADR-0002"}))
    assert "REQ" not in known and "MR" not in known


def test_dangling_reports_only_kinds_whose_defining_document_is_present():
    docs = {SPEC: spec_doc("SPEC-001")}
    known = citations.defined(docs, V2, ())
    text = "SPEC-001 is fine; SPEC-517 is not. REQ-PERF-009 has no SRS yet. ADR-0003 has no file.\n"
    found = citations.dangling(text, known)
    assert [(c.ref, c.line) for c in found] == [("SPEC-517", 1), ("ADR-0003", 1)]
    assert citations.where(known, "SPEC") == SPEC
    assert citations.where(known, "ADR") == "docs/decisions"


def test_dangling_lists_each_reference_once_per_line():
    known = citations.defined({SPEC: spec_doc("SPEC-001")}, V2, ())
    found = citations.dangling("SPEC-517 SPEC-517\nSPEC-517\n", known)
    assert [(c.ref, c.line) for c in found] == [("SPEC-517", 1), ("SPEC-517", 2)]


def test_adr_ids_from_file_names():
    names = ("ADR-0001-x.md", "ADR-0002.md", "ADR-12-short.md", "adr-0003.md", "ADR-0004-x.txt")
    assert citations.adr_ids(names) == frozenset({"ADR-0001", "ADR-0002"})


@given(st.integers(min_value=1, max_value=999), st.integers(min_value=1, max_value=999))
def test_a_spec_id_is_dangling_exactly_when_no_row_defines_it(defined_number, cited_number):
    sid, cited_id = f"SPEC-{defined_number:03d}", f"SPEC-{cited_number:03d}"
    known = citations.defined({SPEC: spec_doc(sid)}, V2, ())
    found = citations.dangling(f"The sheet cites {cited_id} here.\n", known)
    assert bool(found) is (sid != cited_id)


@pytest.mark.parametrize(
    "line",
    [
        "Production rows are SPEC-001 to SPEC-499; pilot rows SPEC-501 to SPEC-999.",
        "Production rows use `SPEC-001` to `SPEC-499`, pilot rows `SPEC-501` to `SPEC-999`.",
        "Rows SPEC-001 through SPEC-499 and SPEC-501..SPEC-999.",
        "Rows SPEC-001\u2013SPEC-499.",
    ],
)
def test_the_spec_numbering_scheme_is_not_a_citation(line):
    assert citations.cited(line + "\n") == ()


def test_other_ranges_cite_both_bounds():
    refs = [
        c.ref for c in citations.cited("Pilot rows (SPEC-501 to SPEC-517); SPEC-001 to SPEC-066.\n")
    ]
    assert refs == ["SPEC-501", "SPEC-517", "SPEC-001", "SPEC-066"]
    assert [c.ref for c in citations.cited("SPEC-001 to SPEC-499; see SPEC-517.\n")] == ["SPEC-517"]
