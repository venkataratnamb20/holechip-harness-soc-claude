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


# ---------------------------------------------------------------- Phase 2 kinds


def stage2_row(kind: str, ident: str) -> tuple[str, ...]:
    """Return a row of ``kind`` whose ID cell is ``ident`` (other cells filler)."""
    return (ident, *("x" for _ in HEADERS[kind][1:]))


def test_cited_finds_the_phase_two_kinds():
    text = (
        "REF-gemmini and TECH-03 shaped CAND-02 at DP-02 (RUN-0123456789ab is not an ID).\n"
        "KPI-01 is met by BLK-mac-array; VP-001 checks it; RUN-0123456789 holds the sweep.\n"
    )
    found = [(c.ref, c.kind, c.line) for c in citations.cited(text)]
    assert found == [
        ("REF-gemmini", "REF", 1),
        ("TECH-03", "TECH", 1),
        ("CAND-02", "CAND", 1),
        ("DP-02", "DP", 1),
        ("KPI-01", "KPI", 2),
        ("BLK-mac-array", "BLK", 2),
        ("VP-001", "VP", 2),
        ("RUN-0123456789", "RUN", 2),
    ]


def test_defined_reads_the_phase_two_defining_tables():
    survey = V2.path("sota_survey")
    docs = {
        survey: render_table(HEADERS["reference"], (stage2_row("reference", "REF-gemmini"),))
        + "\n"
        + render_table(HEADERS["technique"], (stage2_row("technique", "TECH-01"),)),
        V2.path("arch_selection"): render_table(
            HEADERS["candidate"], (stage2_row("candidate", "CAND-01"),)
        ),
        V2.path("design_space"): render_table(
            HEADERS["design_point"], (stage2_row("design_point", "DP-01"),)
        ),
        V2.path("performance_model"): render_table(HEADERS["kpi"], (stage2_row("kpi", "KPI-01"),)),
        V2.path("arch_spec"): render_table(HEADERS["block"], (stage2_row("block", "BLK-dma"),)),
        V2.path("verification_plan"): render_table(HEADERS["vp"], (stage2_row("vp", "VP-001"),)),
    }
    known = citations.defined(docs, V2, ())
    assert known["REF"] == (survey, frozenset({"REF-gemmini"}))
    assert known["TECH"] == (survey, frozenset({"TECH-01"}))
    assert known["CAND"][1] == frozenset({"CAND-01"})
    assert known["DP"][1] == frozenset({"DP-01"})
    assert known["KPI"][1] == frozenset({"KPI-01"})
    assert known["BLK"] == (V2.path("arch_spec"), frozenset({"BLK-dma"}))
    assert known["VP"][1] == frozenset({"VP-001"})
    assert "RUN" not in known
    found = citations.dangling("BLK-dma feeds BLK-npu; REF-eyeriss and TECH-01.\n", known)
    assert [c.ref for c in found] == ["BLK-npu", "REF-eyeriss"]


def test_run_ids_come_from_record_file_names():
    names = ("RUN-0123456789.json", "RUN-abcdef0123.json", "RUN-ABCDEF0123.json", "notes.md")
    assert citations.run_ids(names) == frozenset({"RUN-0123456789", "RUN-abcdef0123"})
    known = citations.defined({}, V2, (), ("RUN-0123456789.json",))
    assert known["RUN"] == (citations.RUNS_DIR, frozenset({"RUN-0123456789"}))
    found = citations.dangling("RUN-0123456789 and RUN-fedcba9876.\n", known)
    assert [c.ref for c in found] == ["RUN-fedcba9876"]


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


# ---------------------------------------------------------------- history is not evidence

CONTROL = (
    "| Document | Version | Status | Date | Owner |\n"
    "| --- | --- | --- | --- | --- |\n"
    "| X-AP-DOC | 0.2 | Draft | 2026-12-17 | chief-architect |\n"
)


def history(*changes: str) -> str:
    """Return a revision-history section with one row per change."""
    rows = "".join(
        f"| 0.{n} | 2026-12-1{n} | chief-architect | {c} |\n" for n, c in enumerate(changes)
    )
    return (
        "## Revision history\n\n| Version | Date | Author | Change |\n| --- | --- | --- | --- |\n"
        + rows
    )


def test_record_lines_are_the_control_and_revision_history_tables():
    text = (
        "# Doc\n\n" + CONTROL + "\nBody cites RUN-0123456789.\n\n"
        "| ID | Name |\n| --- | --- |\n| A-1 | x |\n\n"
        + history("First draft, RUN-aaaaaaaaaa", "Re-run, RUN-bbbbbbbbbb")
    )
    lines = text.splitlines()
    found = citations.record_lines(text)
    assert {lines[n - 1].split("|")[1].strip() for n in found} == {
        "Document",
        "---",
        "X-AP-DOC",
        "Version",
        "0.0",
        "0.1",
    }
    assert all(n not in found for n, line in enumerate(lines, 1) if "A-1" in line or "Body" in line)
    blanked = citations.without_records(text)
    assert len(blanked.splitlines()) == len(lines)
    assert "RUN-aaaaaaaaaa" not in blanked and "X-AP-DOC" not in blanked
    assert "RUN-0123456789" in blanked and "| A-1 | x |" in blanked
    # A table in a code block is not a record table, and an empty history has only a header.
    empty = "| Version | Date | Author | Change |\n| --- | --- | --- | --- |\n"
    fenced = "```\n" + empty + "| 0.1 | d | a | c |\n```\n"
    assert citations.record_lines(fenced) == frozenset()
    assert citations.record_lines(empty) == frozenset({1, 2})


def test_a_run_named_in_the_history_is_not_a_dangling_citation():
    known = citations.defined({}, V2, (), ("RUN-0123456789.json",))
    text = "# Doc\n\n" + CONTROL + "\nNow RUN-0123456789.\n\n" + history("Used RUN-fedcba9876")
    assert citations.dangling(text, known) == ()
    # Every kind in the history is history; a deleted run or a missing ID in prose dangles.
    known = citations.defined({SPEC: spec_doc("SPEC-001")}, V2, (), ())
    text = "Prose cites RUN-fedcba9876 and SPEC-518.\n\n" + history(
        "Merged SPEC-517 into SPEC-001, dropped RUN-1111111111"
    )
    assert [c.ref for c in citations.dangling(text, known)] == ["RUN-fedcba9876", "SPEC-518"]
    control = CONTROL.replace("X-AP-DOC", "X-AP-DOC (was SPEC-519)")
    assert citations.dangling(control, known) == ()


@given(st.text(alphabet="0123456789abcdef", min_size=10, max_size=10), st.booleans())
def test_history_rows_never_make_a_run_dangle(digits, in_history):
    rid = f"RUN-{digits}"
    known = citations.defined({}, V2, (), ())
    text = history(f"Superseded {rid}") if in_history else f"The model is {rid}.\n"
    assert bool(citations.dangling(text, known)) is not in_history


# ---------------------------------------------------------------- retired IDs


@pytest.mark.parametrize(
    "line",
    [
        "KPI-02 is retired: REQ-PERF-011 is a configuration.",
        "The old KPI-02 (one core's peak) measured nothing new and is Retired.",
        "| 0.3 | 2026-12-17 | performance-modeler | KPI-02 retired (carried by ISA rows) |",
        "KPI-02 was WITHDRAWN at version 0.3.",
    ],
)
def test_an_id_retired_on_its_line_is_not_dangling(line):
    known = citations.defined({V2.path("performance_model"): KPI_DOC}, V2, ())
    assert citations.dangling(line + "\n", known) == ()
    assert citations.retired_lines(line + "\n") == frozenset({1})


KPI_DOC = render_table(HEADERS["kpi"], (stage2_row("kpi", "KPI-01"),))


def test_only_the_retiring_line_is_exempt():
    known = citations.defined({V2.path("performance_model"): KPI_DOC}, V2, ())
    text = (
        "KPI-02 is retired.\n"
        "KPI-02 still models the decode rate.\n"  # a live citation of a missing ID
        "The retirement of KPI-03 is planned.\n"  # not the word "retired"
        "```\nretired\n```\nKPI-04 after a code block.\n"
    )
    assert [(c.ref, c.line) for c in citations.dangling(text, known)] == [
        ("KPI-02", 2),
        ("KPI-03", 3),
        ("KPI-04", 7),
    ]
    assert citations.retired_lines(text) == frozenset({1})


@given(st.integers(min_value=2, max_value=99), st.sampled_from(["retired", "withdrawn", ""]))
def test_a_missing_id_dangles_unless_its_line_retires_it(number, word):
    known = citations.defined({V2.path("performance_model"): KPI_DOC}, V2, ())
    text = f"KPI-{number:02d} {word} here.\n"
    assert bool(citations.dangling(text, known)) is (word == "")
