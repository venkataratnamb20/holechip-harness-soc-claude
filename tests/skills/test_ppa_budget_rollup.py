"""Unit tests for skills/ppa-budget/scripts/budget_rollup.py.

These pin the table parser, the quantity and Req parsers, the tree checks
(duplicates, parents, roots, units, cycles), the roll-up arithmetic with
absolute and percentage margins, and the text and JSON renderers.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "skills" / "ppa-budget" / "scripts" / "budget_rollup.py"

HEADER = "| Block | Metric | Budget | Unit | Margin | Parent | Req |"
DELIM = "| --- | --- | --- | --- | --- | --- | --- |"


def _load():
    """Load the script as a module without making skills/ a package."""
    spec = importlib.util.spec_from_file_location("npu_skill_budget_rollup", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


br = _load()


def table(*rows: str, header: str = HEADER) -> str:
    """Build a Markdown document holding one Budget table."""
    return "\n".join(["# Budget", "", header, DELIM, *rows, ""])


def rules(report, severity: str = "error") -> list[str]:
    """Sorted rule IDs of the findings with the given severity."""
    return sorted(f.rule for f in report.findings if f.severity == severity)


GOOD = table(
    "| Pilot tile | Power (pilot) | 10 [A1] | mW | 1 [A2] | — | REQ-PWR-001 |",
    "| MAC array | Power (pilot) | 6 [A3] | mW | 0 | Pilot tile | REQ-PWR-001 |",
    "| SRAM | Power (pilot) | 3 [A3] | mW | 0 | Pilot tile | REQ-PWR-001, REQ-MEM-002 |",
)


# ------------------------------------------------------------------ split_row


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("| a | b |", ("a", "b")),
        ("a | b", ("a", "b")),
        ("| a \\| b | c |", ("a | b", "c")),
        ("|  spaced  |", ("spaced",)),
        ("| a | |", ("a", "")),
    ],
)
def test_split_row(line, expected):
    assert br.split_row(line) == expected


# ------------------------------------------------------------ table discovery


def test_find_budget_rows_reads_rows_with_line_numbers():
    rows = br.find_budget_rows(GOOD)
    assert [row.line for row in rows] == [5, 6, 7]
    assert rows[0].cells[0] == "Pilot tile"


def test_find_budget_rows_concatenates_tables_and_skips_others():
    text = "\n".join(
        [
            "| Other | Header |",
            "| --- | --- |",
            "| x | y |",
            "",
            HEADER,
            DELIM,
            "| A | Area (pilot) | 5 [A1] | mm2 | 0 | — | REQ-AREA-001 |",
            "",
            "Some prose.",
            "",
            HEADER,
            DELIM,
            "| B | Area (production) | 5 [A1] | mm2 | 0 | — | REQ-AREA-002 |",
        ]
    )
    rows = br.find_budget_rows(text)
    assert [row.cells[0] for row in rows] == ["A", "B"]


def test_find_budget_rows_ignores_code_fences_and_comments():
    text = "\n".join(
        [
            "```markdown",
            HEADER,
            DELIM,
            "| Fenced | Power (pilot) | 1 | mW | 0 | — | REQ-PWR-001 |",
            "```",
            "<!--",
            HEADER,
            DELIM,
            "| Commented | Power (pilot) | 1 | mW | 0 | — | REQ-PWR-001 |",
            "-->",
            "<!-- one-line comment -->",
        ]
    )
    assert br.find_budget_rows(text) == ()


def test_find_budget_rows_needs_a_delimiter_row():
    text = "\n".join([HEADER, "| A | Power (pilot) | 1 | mW | 0 | — | REQ-PWR-001 |"])
    assert br.find_budget_rows(text) == ()


def test_find_budget_rows_pads_short_rows_and_stops_at_blank_line():
    text = "\n".join([HEADER, DELIM, "| A | Power (pilot) |", "", "| B | x |"])
    rows = br.find_budget_rows(text)
    assert len(rows) == 1
    assert rows[0].cells == ("A", "Power (pilot)", "", "", "", "", "")
    assert rows[0].width == 2


def test_find_budget_rows_header_is_case_sensitive():
    text = table("| A | Power (pilot) | 1 | mW | 0 | — | REQ-PWR-001 |", header=HEADER.lower())
    assert br.find_budget_rows(text) == ()


# --------------------------------------------------------------- quantities


@pytest.mark.parametrize(
    ("cell", "value", "percent", "tags"),
    [
        ("10", 10.0, False, ()),
        ("1,200.5 [S2]", 1200.5, False, ("[S2]",)),
        (".5", 0.5, False, ()),
        ("10% [A1] [S3]", 10.0, True, ("[A1]", "[S3]")),
        ("  7 % ", 7.0, True, ()),
        ("0", 0.0, False, ()),
        ("[A4] 3", 3.0, False, ("[A4]",)),
    ],
)
def test_parse_quantity(cell, value, percent, tags):
    quantity = br.parse_quantity(cell)
    assert quantity == br.Quantity(value, percent, tags)


@pytest.mark.parametrize(
    "cell", ["", "—", "abc", "-5", "about 5", "[A1]", "3 mW [A4]", "5 W", "nan", "inf", "1e3"]
)
def test_parse_quantity_rejects_non_numbers(cell):
    """Only a plain number (plus % and tags) is accepted, as G2's budget_valid requires."""
    assert br.parse_quantity(cell) is None


# ---------------------------------------------------------------- Req parsing


def test_parse_reqs_accepts_lists():
    assert br.parse_reqs("REQ-PWR-001, REQ-MEM-012") == (("REQ-PWR-001", "REQ-MEM-012"), ())


def test_parse_reqs_reports_bad_parts():
    ids, bad = br.parse_reqs("REQ-PWR-001, PR-003, REQ-FOO-001,")
    assert ids == ("REQ-PWR-001",)
    assert bad == ("PR-003", "REQ-FOO-001")


def test_parse_reqs_accepts_the_automotive_saf_area():
    """phase1-update-1 §5: REQ-SAF-NNN is a valid requirement ID."""
    assert br.parse_reqs("REQ-SAF-001") == (("REQ-SAF-001",), ())


def test_versioning_tables_are_ignored():
    """phase1-update-1 §4: control and revision-history tables are not Budget rows."""
    text = "\n".join(
        [
            "# PPA budget",
            "",
            "| Document | Version | Status | Date | Owner |",
            "| --- | --- | --- | --- | --- |",
            "| NX1-PR-PPA | 0.1 | Draft | 2026-12-14 | chief-architect |",
            "",
            HEADER,
            DELIM,
            "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
            "",
            "## Revision history",
            "",
            "| Version | Date | Author | Change |",
            "| --- | --- | --- | --- |",
            "| 0.1 | 2026-12-14 | chief-architect | First draft |",
        ]
    )
    report = br.analyse(text)
    assert report.findings == ()
    assert [row.block for row in report.rows] == ["Tile"]


def test_default_path_is_layout_v2():
    assert br.DEFAULT_PATH == "docs/product-research/requirements/ppa-budget.md"


def test_parse_reqs_empty():
    assert br.parse_reqs("—") == ((), ())
    assert br.parse_reqs("") == ((), ())


# ------------------------------------------------------------------ analysis


def test_good_table_has_no_findings():
    report = br.analyse(GOOD)
    assert report.findings == ()
    assert report.ok
    (rollup,) = report.rollups
    assert rollup.block == "Pilot tile"
    assert rollup.metric == "Power (pilot)"
    assert rollup.available == pytest.approx(9.0)
    assert rollup.allocated == pytest.approx(9.0)
    assert rollup.headroom == pytest.approx(0.0)
    assert rollup.children == ("MAC array", "SRAM")
    assert rollup.ok


def test_rollup_violation_is_an_error():
    text = table(
        "| Chip | Power (production) | 100 [A1] | mW | 10% [A2] | — | REQ-PWR-001 |",
        "| NPU | Power (production) | 60 [A3] | mW | 0 | Chip | REQ-PWR-001 |",
        "| IO | Power (production) | 31 [A3] | mW | 0 | Chip | REQ-PWR-001 |",
    )
    report = br.analyse(text)
    assert rules(report) == ["rollup"]
    assert not report.ok
    (rollup,) = report.rollups
    assert rollup.margin == pytest.approx(10.0)
    assert rollup.available == pytest.approx(90.0)
    assert rollup.allocated == pytest.approx(91.0)
    assert rollup.headroom == pytest.approx(-1.0)
    assert not rollup.ok
    (finding,) = report.findings
    assert finding.line == 5
    assert finding.block == "Chip"
    assert "91" in finding.message and "90" in finding.message


def test_metrics_form_separate_trees():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| MAC | Power (pilot) | 4 [A1] | mW | 0 | Tile | REQ-PWR-001 |",
        "| Tile | Area (pilot) | 5 [A1] | mm2 | 0 | — | REQ-AREA-001 |",
        "| MAC | Area (pilot) | 6 [A1] | mm2 | 0 | Tile | REQ-AREA-001 |",
    )
    report = br.analyse(text)
    assert rules(report) == ["rollup"]
    assert report.findings[0].metric == "Area (pilot)"


def test_no_budget_table_is_an_error():
    report = br.analyse("# Empty\n\nNo tables here.\n")
    assert rules(report) == ["table"]


def test_row_width_mismatch_is_an_error():
    text = table("| Tile | Power (pilot) | 10 [A1] | mW | 0 | — |")
    assert "width" in rules(br.analyse(text))


@pytest.mark.parametrize("word", ["TBD", "tbc", "TODO", "XXX", "?"])
def test_placeholders_are_errors(word):
    text = table(f"| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | {word} |")
    assert "placeholder" in rules(br.analyse(text))


def test_empty_block_or_metric_is_an_error():
    text = table("|  | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |")
    assert rules(br.analyse(text)) == ["cell"]
    text = table("| Tile |  | 10 [A1] | mW | 0 | — | REQ-PWR-001 |")
    assert rules(br.analyse(text)) == ["cell"]


def test_bad_budget_number_is_an_error():
    text = table("| Tile | Power (pilot) | lots | mW | 0 | — | REQ-PWR-001 |")
    assert rules(br.analyse(text)) == ["number"]


def test_percent_budget_is_an_error():
    text = table("| Tile | Power (pilot) | 10% [A1] | mW | 0 | — | REQ-PWR-001 |")
    assert rules(br.analyse(text)) == ["number"]


def test_empty_unit_is_an_error():
    text = table("| Tile | Power (pilot) | 10 [A1] |  | 0 | — | REQ-PWR-001 |")
    assert rules(br.analyse(text)) == ["cell"]


@pytest.mark.parametrize(
    ("margin", "rule"),
    [("abc", "margin"), ("120% [A1]", "margin"), ("11 [A1]", "margin")],
)
def test_bad_margins_are_errors(margin, rule):
    text = table(f"| Tile | Power (pilot) | 10 [A1] | mW | {margin} | — | REQ-PWR-001 |")
    assert rules(br.analyse(text)) == [rule]


@pytest.mark.parametrize("margin", ["—", "-", "", "0", "n/a"])
def test_empty_margin_means_zero(margin):
    text = table(f"| Tile | Power (pilot) | 10 [A1] | mW | {margin} | — | REQ-PWR-001 |")
    report = br.analyse(text)
    assert report.findings == ()


def test_duplicate_block_is_an_error():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
    )
    assert rules(br.analyse(text)) == ["duplicate"]


def test_unknown_parent_is_an_error():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| MAC | Power (pilot) | 1 [A1] | mW | 0 | Chip | REQ-PWR-001 |",
    )
    assert rules(br.analyse(text)) == ["parent"]


def test_parent_from_other_metric_is_unknown():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| Tile | Area (pilot) | 10 [A1] | mm2 | 0 | — | REQ-AREA-001 |",
        "| MAC | Area (production) | 1 [A1] | mm2 | 0 | Tile | REQ-AREA-001 |",
    )
    assert rules(br.analyse(text)) == ["parent", "root"]


@pytest.mark.parametrize("marker", ["—", "-", "–", "", "n/a", "N/A"])
def test_root_markers(marker):
    text = table(f"| Tile | Power (pilot) | 10 [A1] | mW | 0 | {marker} | REQ-PWR-001 |")
    assert br.analyse(text).findings == ()


def test_two_roots_in_one_metric_is_an_error():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| Other | Power (pilot) | 10 [A1] | mW | 0 | - | REQ-PWR-001 |",
    )
    report = br.analyse(text)
    assert rules(report) == ["root"]
    assert "Other" in report.findings[0].message


def test_self_parent_is_a_cycle():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| Loop | Power (pilot) | 1 [A1] | mW | 0 | Loop | REQ-PWR-001 |",
    )
    assert rules(br.analyse(text)) == ["cycle"]


def test_two_node_cycle_without_root():
    text = table(
        "| A | Power (pilot) | 10 [A1] | mW | 0 | B | REQ-PWR-001 |",
        "| B | Power (pilot) | 10 [A1] | mW | 0 | A | REQ-PWR-001 |",
    )
    assert rules(br.analyse(text)) == ["cycle", "cycle", "root"]


def test_branch_hanging_off_a_cycle_is_not_a_cycle_itself():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| A | Power (pilot) | 5 [A1] | mW | 0 | B | REQ-PWR-001 |",
        "| B | Power (pilot) | 5 [A1] | mW | 0 | A | REQ-PWR-001 |",
        "| C | Power (pilot) | 1 [A1] | mW | 0 | A | REQ-PWR-001 |",
    )
    report = br.analyse(text)
    assert rules(report) == ["cycle", "cycle", "rollup"]
    assert sorted(f.block for f in report.findings if f.rule == "cycle") == ["A", "B"]


def test_unit_mismatch_is_an_error():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| MAC | Power (pilot) | 1 [A1] | W | 0 | Tile | REQ-PWR-001 |",
    )
    report = br.analyse(text)
    assert rules(report) == ["unit"]
    assert report.findings[0].block == "MAC"


def test_missing_and_malformed_req_are_errors():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | — |",
        "| MAC | Power (pilot) | 1 [A1] | mW | 0 | Tile | PR-001 |",
    )
    assert rules(br.analyse(text)) == ["req", "req"]


def test_unknown_req_against_srs_ids():
    known = frozenset({"REQ-PWR-001"})
    report = br.analyse(GOOD, known_reqs=known)
    assert rules(report) == ["req"]
    assert "REQ-MEM-002" in report.findings[0].message
    assert br.analyse(GOOD, known_reqs=known | {"REQ-MEM-002"}).ok


def test_untagged_numbers_are_warnings():
    text = table(
        "| Tile | Power (pilot) | 10 | mW | 1 | — | REQ-PWR-001 |",
        "| MAC | Power (pilot) | 0 | mW | 0 | Tile | REQ-PWR-001 |",
    )
    report = br.analyse(text)
    assert rules(report) == []
    assert rules(report, "warning") == ["tag", "tag"]
    assert report.ok


@pytest.mark.parametrize("metric", ["Power", "Power (prod)", "(pilot)", "Power pilot"])
def test_metric_without_scope_is_a_warning(metric):
    text = table(f"| Tile | {metric} | 10 [A1] | mW | 0 | — | REQ-PWR-001 |")
    report = br.analyse(text)
    assert rules(report, "warning") == ["metric"]
    assert report.ok


@pytest.mark.parametrize("metric", ["Power (pilot)", "DRAM bandwidth (production)"])
def test_metric_with_scope_is_fine(metric):
    text = table(f"| Tile | {metric} | 10 [A1] | mW | 0 | — | REQ-PWR-001 |")
    assert br.analyse(text).findings == ()


def test_metric_warning_once_per_metric():
    text = table(
        "| Tile | Power | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| MAC | Power | 1 [A1] | mW | 0 | Tile | REQ-PWR-001 |",
    )
    assert rules(br.analyse(text), "warning") == ["metric"]


def test_strict_promotes_warnings():
    text = table("| Tile | Power (pilot) | 10 | mW | 0 | — | REQ-PWR-001 |")
    report = br.analyse(text, strict=True)
    assert rules(report) == ["tag"]
    assert not report.ok


def test_findings_are_sorted_by_line():
    text = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| X | Power (pilot) | 1 [A1] | mW | 0 | Nope | REQ-PWR-001 |",
        "| Y | Power (pilot) | 1 [A1] | mW | 0 | Nope | — |",
    )
    lines = [f.line for f in br.analyse(text).findings]
    assert lines == sorted(lines)


def test_floating_point_sums_within_tolerance_pass():
    text = table(
        "| Tile | Power (pilot) | 0.3 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| A | Power (pilot) | 0.1 [A1] | mW | 0 | Tile | REQ-PWR-001 |",
        "| B | Power (pilot) | 0.2 [A1] | mW | 0 | Tile | REQ-PWR-001 |",
    )
    assert br.analyse(text).ok


# ------------------------------------------------------------ SRS ID reading


def test_read_req_ids_from_srs_tables():
    srs = "\n".join(
        [
            "| ID | Title | Requirement | Rationale | Source | Owner | Priority |"
            " Acceptance criterion | Verification | Status |",
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |",
            "| REQ-PWR-001 | t | The device shall x. | r | PR-001 | chief-architect | Must |"
            " <= 1 mW | Test | Draft |",
            "| not-an-id | t | r | r | r | r | r | r | r | r |",
            "",
            "Mentions REQ-MEM-099 in prose only.",
        ]
    )
    assert br.read_req_ids(srs) == frozenset({"REQ-PWR-001"})


# -------------------------------------------------------------- rendering


def test_render_text_ok_and_fail():
    ok_text = br.render_text(br.analyse(GOOD), "ppa-budget.md")
    assert "Power (pilot) [mW]" in ok_text
    assert "Pilot tile" in ok_text
    assert "PASS" in ok_text

    bad = table(
        "| Tile | Power (pilot) | 10 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| MAC | Power (pilot) | 11 [A1] | mW | 0 | Tile | REQ-PWR-001 |",
        "| SRAM | Power (pilot) | 1 | mW | 0 | Tile | REQ-PWR-001 |",
    )
    fail_text = br.render_text(br.analyse(bad), "ppa-budget.md")
    assert "FAIL" in fail_text
    assert "error: [rollup]" in fail_text
    assert "warning: [tag]" in fail_text
    assert "1 error, 1 warning" in fail_text


def test_report_to_dict_shape():
    data = br.report_to_dict(br.analyse(GOOD), "ppa-budget.md")
    assert data["file"] == "ppa-budget.md"
    assert data["ok"] is True
    assert data["errors"] == 0
    assert data["warnings"] == 0
    assert data["findings"] == []
    (rollup,) = data["rollups"]
    assert rollup["block"] == "Pilot tile"
    assert rollup["children"] == ["MAC array", "SRAM"]
    assert rollup["ok"] is True


@pytest.mark.parametrize(
    ("value", "text"),
    [
        (10.0, "10"),
        (0.25, "0.25"),
        (1e-7, "0.0000001"),
        (1.3877787807814457e-17, "0"),
        (-1e-17, "0"),
        (0.30000000000000004, "0.3"),
        (123456789.5, "123456789.5"),
        (-2.5, "-2.5"),
    ],
)
def test_fmt(value, text):
    """Printed numbers are fixed-point, rounded, with no float noise or exponents."""
    assert br.fmt(value) == text


def test_float_noise_is_rounded_in_text_and_json():
    text = table(
        "| Tile | Power (pilot) | 0.3 [A1] | mW | 0 | — | REQ-PWR-001 |",
        "| A | Power (pilot) | 0.1 [A1] | mW | 0 | Tile | REQ-PWR-001 |",
        "| B | Power (pilot) | 0.2 [A1] | mW | 0 | Tile | REQ-PWR-001 |",
    )
    report = br.analyse(text)
    assert "e-" not in br.render_text(report, "x.md")
    (rollup,) = br.report_to_dict(report, "x.md")["rollups"]
    assert rollup["headroom"] == 0.0
    assert rollup["allocated"] == 0.3
