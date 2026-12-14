"""Unit and property tests for the machine-table validators."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import validators
from npu_harness.layout import HEADERS
from npu_harness.tables import render_table


def doc(kind: str, *rows: tuple[str, ...], prefix: str = "", suffix: str = "") -> str:
    """Build a document holding one machine table of the given kind."""
    return prefix + "\n" + render_table(HEADERS[kind], rows) + "\n" + suffix


def rules(issues) -> list[str]:
    return sorted(issue.rule for issue in issues if issue.severity == "error")


# ---------------------------------------------------------------- cell checks


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("TBD", True),
        ("tbd later", True),
        ("value TODO", True),
        ("XXX", True),
        ("TBC", True),
        ("?", True),
        (" ? ", True),
        ("Is it? yes", False),
        ("XXXL", False),
        ("todos", False),
        ("12 W", False),
        ("<placeholder>", True),
        ("name <Placeholder> here", True),
        ("(placeholder)", True),
        ("{{product}}", True),
        ("<Product>", False),
        ("a placeholder word", False),
        ('the datasheet lists the NPU clock as "TBD"', False),
        ("vendor text \u201cTBD in Q3\u201d quoted", False),
        ('"TBD"', False),
        ('"TBD" and TBD', True),
        ('5" screen, TBD, 7"', True),
        ('quoted "fine" but TODO', True),
    ],
)
def test_is_placeholder(cell, expected):
    assert validators.is_placeholder(cell) is expected


@given(
    st.sampled_from(["TBD", "TBC", "TODO", "XXX", "tbd"]),
    st.sampled_from([('"', '"'), (chr(0x201C), chr(0x201D))]),
    st.sampled_from(["", "per vendor ", "clock "]),
)
def test_quoted_placeholder_words_are_vendor_text(word, quotes, lead):
    opening, closing = quotes
    assert not validators.is_placeholder(f"Datasheet says {opening}{lead}{word}{closing}.")
    assert validators.is_placeholder(f"Datasheet says {opening}{lead}{closing} {word}.")


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        ("EXAMPLE: decode rate", True),
        ("(EXAMPLE row)", True),
        ("Power (pilot, EXAMPLE)", True),
        ("example", True),
        (" Example ", True),
        ("(example row)", False),
        ("(Example)", False),
        ("Power (pilot, example)", False),
        ("product owner (example)", False),
        ("an Example value", False),
        ("Run the MLPerf example workload", False),
        ("EXAMPLES", False),
        ("counterEXAMPLE", False),
        ("12 W", False),
    ],
)
def test_is_example(cell, expected):
    assert validators.is_example(cell) is expected


def test_validate_tables_flags_example_rows():
    row = ("MR-001", "EXAMPLE: chat", "s", "Must", "[S1]")
    issues = validators.validate_tables("docs/business/mrd.md", doc("mrd", row))
    assert rules(issues) == ["example-row"]
    assert issues[0].message == "mrd.md row MR-001: template example row left in"


def test_example_row_issues_cover_scorecard_and_skip_other_tables():
    text = (
        "| Criterion | Weight | OURS |\n| --- | --- | --- |\n| (EXAMPLE row) | 1.0 | 5 |\n\n"
        "| Note | Text |\n| --- | --- |\n| x | example only |\n\n"
        + render_table(HEADERS["srs"], (("", "EXAMPLE", "", "", "", "", "", "", "", ""),))
    )
    issues = validators.example_row_issues("docs/x/scorecard.md", text)
    assert [i.message for i in issues] == [
        "scorecard.md row (EXAMPLE row): template example row left in",
        "scorecard.md row ?: template example row left in",
    ]
    scorecard = validators.validate_scorecard("docs/competition/scorecard.md", text)
    assert "example-row" in rules(scorecard)


_WORD_CHARS = st.text(st.sampled_from("abcdefghijklmnopqrstuvwxyz0123456789_"), max_size=6)
_SEPARATORS = st.sampled_from([" ", ": ", "(", ")", "-", ", ", "|"])


@given(_SEPARATORS, _SEPARATORS)
def test_uppercase_example_token_is_always_flagged(before, after):
    assert validators.is_example(f"value{before}EXAMPLE{after}row")


@given(_WORD_CHARS, st.sampled_from(["example", "Example", "eXample"]), _WORD_CHARS)
def test_lowercase_example_in_prose_is_never_flagged(prefix, word, suffix):
    cell = f"run the {prefix}{word}{suffix} workload"
    assert not validators.is_example(cell)


@given(st.sampled_from(["", " row", ": sample", ", pilot", " 1"]))
def test_parenthesised_upper_case_example_is_always_flagged(rest):
    assert validators.is_example(f"Row (EXAMPLE{rest})")
    assert validators.is_example(f"Row ({rest.strip(', ') or 'x'}, EXAMPLE)")


@given(
    st.sampled_from(["example", "Example", "eXample"]),
    st.sampled_from(["", " row", ": sample", ", pilot", " 1"]),
    st.sampled_from(["product owner", "Author", "Power (pilot,"]),
)
def test_parenthesised_lower_case_example_is_prose(word, rest, lead):
    assert not validators.is_example(f"{lead} ({word}{rest})")
    assert not validators.placeholder_issues("x.md", f"| 1.0 | {lead} ({word}{rest}) |\n")


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        (">= 20 tok/s", True),
        ("latency < 1 s", True),
        ("pass on all vectors", True),
        ("± 5 %", True),
        ("x = y", True),
        ("works well", False),
        ("passes review", False),
    ],
)
def test_is_measurable(cell, expected):
    assert validators.is_measurable(cell) is expected


def test_parse_number():
    assert validators.parse_number("1.5") == 1.5
    assert validators.parse_number(" 2 ") == 2.0
    assert validators.parse_number("1,000") == 1000.0
    assert validators.parse_number("abc") is None
    assert validators.parse_number("") is None


def test_issue_render():
    issue = validators.Issue("a.md", 3, "enum", "bad value")
    assert issue.render() == "a.md:3: error: [enum] bad value"


# ---------------------------------------------------------------- idea table

GOOD_IDEA = ("IDEA-01", "Edge LLM card", "Cloud cost", "OEMs", "4", "3", "4", "48", "Pursue")


def test_idea_table_valid():
    assert validators.validate_tables("docs/business/ideation.md", doc("idea", GOOD_IDEA)) == ()


def test_idea_table_errors():
    bad = ("IDEA-1", "x", "y", "z", "6", "a", "0", "n/a", "Maybe")
    issues = validators.validate_tables("docs/business/ideation.md", doc("idea", bad))
    assert rules(issues) == [
        "bad-id",
        "enum",
        "int-range",
        "int-range",
        "int-range",
        "no-pursue",
        "number",
    ]


def test_duplicate_ids_are_reported():
    text = doc("idea", GOOD_IDEA, GOOD_IDEA)
    assert rules(validators.validate_tables("docs/business/ideation.md", text)) == ["duplicate-id"]


def test_missing_table_and_empty_table():
    missing = validators.validate_tables("docs/business/ideation.md", "# Ideation\n")
    assert rules(missing) == ["missing-table"]
    empty = validators.validate_tables("docs/business/ideation.md", doc("idea"))
    assert rules(empty) == ["empty-table"]


def test_row_width_mismatch_and_placeholder():
    text = (
        "| ID | Need | Segment | Priority | Evidence |\n| - | - | - | - | - |\n"
        "| MR-001 | a | b | Must | [S1] | extra |\n| MR-002 | TBD | b | Must | [S1] |\n"
    )
    issues = validators.validate_tables("docs/business/mrd.md", text)
    assert rules(issues) == ["placeholder", "row-width"]
    assert {i.line for i in issues} == {3, 4}


def test_blank_required_cell():
    row = ("MR-001", "", "b", "Must", "[S1]")
    assert rules(validators.validate_tables("docs/business/mrd.md", doc("mrd", row))) == [
        "required"
    ]


# ---------------------------------------------------------------- mrd


def test_mrd_evidence_rules():
    rows = (
        ("MR-001", "n", "s", "Must", "[S2]"),
        ("MR-002", "n", "s", "Should", "COMP-hailo-10h"),
        ("MR-003", "n", "s", "Could", "WL-01, IDEA-02"),
        ("MR-004", "n", "s", "Must", "[A1]"),
        ("MR-005", "n", "s", "Often", "[S1]"),
    )
    issues = validators.validate_tables("docs/business/mrd.md", doc("mrd", *rows))
    assert rules(issues) == ["enum", "evidence"]


def test_differentiator_count():
    text = "## Differentiators\n\n- one\n* two\n1. three\n\n## Next\n- not counted\n"
    assert validators.differentiator_count(text) == 3
    assert validators.differentiator_count("# MRD\n") == 0


def test_differentiator_count_skips_dropped_and_nested_bullets():
    text = (
        "## Differentiators\n\nIntro with - a dash.\n\n"
        "- **Price (scorecard lead).** Text.\n"
        "  - a nested detail, not a differentiator\n"
        "- **Openness.** Text.\n"
        "- **Dropped from S1:** transformer operations in hardware.\n"
        "- Dropped in S2: LLM in 3 W.\n"
        "- _dropped_: lower-case and emphasised\n"
        "- Dropping nothing else: still counted\n"
        "\n### Notes\n- counted: same level-2 section\n"
        "\n## Next\n- not counted\n"
    )
    assert validators.differentiator_count(text) == 4


@given(st.sampled_from(["Dropped", "**Dropped", "_Dropped", "dropped", "*DROPPED*"]))
def test_dropped_bullets_are_never_differentiators(word):
    text = f"## Differentiators\n\n- a\n- b\n- {word} c\n"
    assert validators.differentiator_count(text) == 2


def test_validate_document_mrd_requires_differentiators():
    row = ("MR-001", "n", "s", "Must", "[S2]")
    text = doc("mrd", row)
    assert rules(validators.validate_document("docs/business/mrd.md", text)) == ["differentiators"]
    good = text + "\n## Differentiators\n\n- a\n- b\n- c\n"
    assert validators.validate_document("docs/business/mrd.md", good) == ()


# ---------------------------------------------------------------- competitor and benchmark

GOOD_COMP = (
    "COMP-hailo-10h",
    "Hailo",
    "Hailo-10H",
    "Edge",
    "n/a",
    "40",
    "INT4",
    "2.5",
    "16",
    "LPDDR4",
    "PCIe Gen3 x4",
    "HailoRT",
    "https://hailo.ai/x",
    "High",
)


def test_competitor_table():
    assert (
        validators.validate_tables("docs/competition/competitors.md", doc("competitor", GOOD_COMP))
        == ()
    )
    bad = ("COMP-Bad",) + GOOD_COMP[1:4] + ("",) + GOOD_COMP[5:12] + ("datasheet", "Sure")
    issues = validators.validate_tables("docs/competition/competitors.md", doc("competitor", bad))
    assert rules(issues) == ["bad-id", "enum", "required", "source"]


def test_benchmark_table():
    good = (
        "BM-01",
        "COMP-hailo-10h",
        "LLM decode",
        "Llama",
        "INT4",
        "single",
        "10",
        "tok/s",
        "4",
        "tok/s/W",
        "[S1]",
        "Medium",
    )
    assert (
        validators.validate_tables("docs/competition/benchmarks.md", doc("benchmark", good)) == ()
    )
    bad = good[:3] + ("",) + good[4:10] + ("datasheet", "Unknown")
    issues = validators.validate_tables("docs/competition/benchmarks.md", doc("benchmark", bad))
    assert rules(issues) == ["enum", "required", "source"]


_BM = ("BM-09", "OURS", "LLM decode", "Llama", "INT4", "single", "8", "tok/s", "8", "tok/s")


@pytest.mark.parametrize(
    ("product", "source", "ok"),
    [
        ("OURS", "WL-01, [A5]", True),
        ("OURS", "WL-01", True),
        ("OURS", "MR-007", True),
        ("OURS", "ADR-0004 [S3]", True),
        ("OURS", "[S16]", True),
        ("OURS", "https://example.org/x", True),
        ("OURS", "target sheet", False),
        ("OURS", "[A5]", False),
        ("OURS", "PR-001", False),
        ("COMP-hailo-10h", "WL-01, [A5]", False),
        ("COMP-hailo-10h", "MR-007", False),
        ("BASELINE", "ADR-0001", False),
        ("COMP-hailo-10h", "[S1]", True),
    ],
)
def test_benchmark_source_accepts_project_ids_on_ours_rows(product, source, ok):
    row = (_BM[0], product, *_BM[2:], source, "Low")
    issues = validators.validate_tables("docs/competition/benchmarks.md", doc("benchmark", row))
    assert (rules(issues) == []) is ok
    if not ok:
        assert rules(issues) == ["source"]
        assert "OURS rows may cite WL-, MR- or ADR- IDs" in issues[0].message


@given(
    st.sampled_from(["WL-01", "WL-16", "MR-007", "MR-1234", "ADR-0004"]),
    st.sampled_from(["", ", [A5]", " [S16]", ", [A1][S2]"]),
)
def test_ours_rows_accept_project_ids_alone_or_with_tags(ref, tags):
    row = (_BM[0], "OURS", *_BM[2:], f"{ref}{tags}", "Low")
    assert validators.validate_tables("x/benchmarks.md", doc("benchmark", row)) == ()


# ---------------------------------------------------------------- scorecard

SCORE_OK = (
    "| Criterion | Weight | COMP-hailo-10h | OURS |\n| --- | --- | --- | --- |\n"
    "| LLM performance | 0.6 | 7 | 8 |\n| Efficiency | 0.4 | 6 | 9.5 |\n"
)


def test_scorecard_valid():
    text = SCORE_OK + "\n## Weighted totals\n\nOURS 8.6\n"
    assert validators.validate_document("docs/competition/scorecard.md", text) == ()


def test_scorecard_errors():
    text = (
        "| Criterion | Weight | Hailo | COMP-x |\n| --- | --- | --- | --- |\n"
        "| Perf | 0.5 | 11 | abc |\n| Eff | heavy | 5 | 5 |\n"
    )
    issues = validators.validate_document("docs/competition/scorecard.md", text)
    assert rules(issues) == [
        "missing-ours",
        "number",
        "score-range",
        "score-range",
        "scorecard-column",
        "weighted-totals",
        "weights-sum",
    ]


def test_scorecard_missing_and_empty():
    assert rules(validators.validate_tables("docs/competition/scorecard.md", "# x\n")) == [
        "missing-table"
    ]
    empty = "| Criterion | Weight | OURS |\n| --- | --- | --- |\n"
    assert rules(validators.validate_tables("docs/competition/scorecard.md", empty)) == [
        "empty-table"
    ]


@given(st.lists(st.integers(min_value=1, max_value=100), min_size=1, max_size=8))
def test_weights_summing_to_one_pass(parts):
    total = sum(parts)
    weights = [p / total for p in parts]
    assert validators.weights_sum_ok(weights)


@given(
    st.lists(st.floats(min_value=0, max_value=1, allow_nan=False), min_size=1, max_size=8),
    st.floats(min_value=0.02, max_value=5, allow_nan=False),
)
def test_weights_off_by_more_than_tolerance_fail(weights, offset):
    shifted = [w for w in weights] + [offset]
    total = sum(weights)
    if abs(total + offset - 1.0) > 0.0100001:
        assert not validators.weights_sum_ok(shifted)


# ---------------------------------------------------------------- prd and srs


def test_prd_table():
    good = ("PR-001", "The chip shall run a 3B LLM", "MR-001, MR-002", "Must", ">= 20 tok/s")
    assert validators.validate_tables("docs/requirements/prd.md", doc("prd", good)) == ()
    bad = ("PR-1", "Run", "REQ-PERF-001", "High", "fast")
    issues = validators.validate_tables("docs/requirements/prd.md", doc("prd", bad))
    assert rules(issues) == ["bad-id", "enum", "refs", "shall"]


GOOD_REQ = (
    "REQ-PERF-001",
    "[Prod] Decode rate",
    "The NPU shall decode 20 tok/s.",
    "MR-001 need",
    "PR-001",
    "chief-architect",
    "Must",
    ">= 20 tok/s on WL-01",
    "Test",
    "Draft",
)


def test_srs_table_valid():
    assert validators.validate_tables("docs/requirements/srs.md", doc("srs", GOOD_REQ)) == ()


def test_srs_table_errors():
    bad = (
        "REQ-FOO-1",
        "t",
        "The NPU decodes fast.",
        "r",
        "IDEA-01",
        "intern",
        "Want",
        "fast enough",
        "Guess",
        "Done",
    )
    issues = validators.validate_tables("docs/requirements/srs.md", doc("srs", bad))
    assert rules(issues) == [
        "bad-id",
        "enum",
        "enum",
        "enum",
        "measurable",
        "owner",
        "refs",
        "shall",
    ]


def test_refs_require_at_least_one_id():
    row = GOOD_REQ[:4] + ("see the PRD",) + GOOD_REQ[5:]
    assert rules(validators.validate_tables("docs/requirements/srs.md", doc("srs", row))) == [
        "refs"
    ]


# ---------------------------------------------------------------- budget, power, interfaces, risk


def test_budget_power_interface_tables():
    budget = ("NPU core", "Power (production)", "1.5", "W", "10%", "SoC", "REQ-PWR-001")
    power = ("Active", "Decode", "1.5", "W", "—", "—", "—", "REQ-PWR-001")
    iface = ("Host link", "Serial", "PCIe", "x4", "Gen4", "Host", "REQ-IF-001")
    assert (
        validators.validate_tables("docs/requirements/ppa-budget.md", doc("budget", budget)) == ()
    )
    assert (
        validators.validate_tables("docs/requirements/power-states.md", doc("power_state", power))
        == ()
    )
    assert (
        validators.validate_tables("docs/requirements/interfaces.md", doc("interface", iface)) == ()
    )
    bad = ("NPU core", "Power (production)", "1.5", "W", "10%", "SoC", "PR-001")
    issues = validators.validate_tables("docs/requirements/ppa-budget.md", doc("budget", bad))
    assert rules(issues) == ["refs"]


def test_blank_optional_cells_are_allowed():
    budget = ("NPU chip", "Power (pilot)", "2.5", "W", "", "", "REQ-PWR-001")
    assert (
        validators.validate_tables("docs/requirements/ppa-budget.md", doc("budget", budget)) == ()
    )


def test_validate_document_reports_budget_tree_violations():
    rows = (
        ("NPU chip", "Power (production)", "1.0", "W", "10%", "—", "REQ-PWR-001"),
        ("Engine", "Power (production)", "1.0", "W", "—", "NPU chip", "REQ-PWR-001"),
    )
    issues = validators.validate_document("docs/requirements/ppa-budget.md", doc("budget", *rows))
    assert rules(issues) == ["budget"]
    assert "children of 'NPU chip'" in issues[0].message


def test_risk_table():
    good = ("RISK-001", "Shuttle slip", "3", "4", "program-manager", "Book two", "No slot", "Open")
    assert validators.validate_tables("docs/program/risk-register.md", doc("risk", good)) == ()
    bad = ("RISK-1", "x", "9", "0", "pm", "m", "t", "Gone")
    issues = validators.validate_tables("docs/program/risk-register.md", doc("risk", bad))
    assert rules(issues) == ["bad-id", "enum", "int-range", "int-range"]


# ---------------------------------------------------------------- spec sheet

SPEC_HEAD = (
    "# Target spec sheet\n\n**Product:** Hole-N1\n**Revision:** 0.1\n"
    "**Date:** 2026-12-14\n**Status:** Target\n"
)
GOOD_SPEC = (
    "SPEC-001",
    "Compute",
    "Peak INT8",
    "—",
    "8",
    "—",
    "TOPS",
    "1 GHz",
    "REQ-PERF-001",
    "[A1]",
    "Medium",
)


def test_spec_valid():
    text = doc("spec", GOOD_SPEC, prefix=SPEC_HEAD)
    assert validators.validate_document("docs/requirements/target-spec-sheet.md", text) == ()


def test_spec_errors():
    bad = ("SPEC-1", "Vibes", "Peak", "—", "-", "", "TOPS", "", "PR-001", "guess", "Sure")
    text = doc("spec", bad, prefix=SPEC_HEAD)
    issues = validators.validate_tables("docs/requirements/target-spec-sheet.md", text)
    assert rules(issues) == [
        "bad-id",
        "basis",
        "enum",
        "enum",
        "no-value",
        "refs",
        "required",
        "required",
    ]


@pytest.mark.parametrize(
    ("head", "expected"),
    [
        ("# Spec\n\n- Product: X\n- Revision: 1\n- Date: 2026-01-01\n- Status: Target\n", []),
        (
            "| Field | Value |\n| --- | --- |\n| Product | X |\n"
            "| Revision | 1 |\n| Date | d |\n| Status | Target |\n",
            [],
        ),
        ("# Spec\n\nProduct: X\nRevision: 1\nDate: d\nStatus: Datasheet\n", ["spec-status"]),
        ("# Spec\n\nProduct: X\nRevision: 1\nDate: d\nStatus: Target (not a Datasheet)\n", []),
        ("# Spec\n\nProduct: X\nRevision: 1\nDate: d\nStatus: Draft target\n", ["spec-status"]),
        ("# Spec\n\nProduct: X\n", ["spec-header", "spec-header", "spec-header"]),
    ],
)
def test_spec_header_block(head, expected):
    text = head + "\n" + render_table(HEADERS["spec"], (GOOD_SPEC,))
    issues = validators.validate_document("docs/requirements/target-spec-sheet.md", text)
    assert rules(issues) == expected


# ---------------------------------------------------------------- whole-document helpers


def test_unknown_path_validates_detected_tables_only():
    assert validators.validate_tables("notes/random.md", "# nothing\n") == ()
    bad = ("MR-1", "n", "s", "Must", "[S1]")
    assert rules(validators.validate_tables("notes/random.md", doc("mrd", bad))) == ["bad-id"]


def test_placeholder_issues_scan_prose_but_not_code_or_comments():
    text = (
        "# Case\n\nRevenue TBD.\n\n```\nTODO in code\n```\n\n"
        "<!-- TODO hidden -->\n| A |\n| - |\n| ? |\n"
    )
    issues = validators.placeholder_issues("docs/business/business-case.md", text)
    assert [i.line for i in issues] == [3, 12]


def test_warnings_are_not_errors():
    issue = validators.Issue("p", 1, "r", "m", "warning")
    assert validators.errors((issue,)) == ()


# ---------------------------------------------------------------- fix round: numbers, shall, status


@pytest.mark.parametrize("text", ["nan", "inf", "-inf", "NaN", "Infinity"])
def test_parse_number_rejects_non_finite(text):
    assert validators.parse_number(text) is None


def test_idea_score_must_be_finite():
    row = ("IDEA-01", "i", "p", "u", "4", "3", "4", "inf", "Pursue")
    assert rules(validators.validate_tables("docs/business/ideation.md", doc("idea", row))) == [
        "number"
    ]


def test_scorecard_weights_must_be_non_negative():
    text = (
        "| Criterion | Weight | OURS |\n| --- | --- | --- |\n"
        "| A | 2.0 | 5 |\n| B | -1.0 | 5 |\n\n## Weighted totals\n"
    )
    issues = validators.validate_document("docs/competition/scorecard.md", text)
    assert rules(issues) == ["number"]
    assert "-1.0" in issues[0].message


def test_spec_status_message_has_no_markdown():
    text = SPEC_HEAD.replace("**Status:** Target", "**Status:** Datasheet") + render_table(
        HEADERS["spec"], (GOOD_SPEC,)
    )
    (issue,) = validators.validate_document("docs/requirements/target-spec-sheet.md", text)
    assert issue.rule == "spec-status"
    assert "*" not in issue.message
    assert "'Datasheet'" in issue.message


# ---------------------------------------------------------------- fix round: warnings


def warnings(issues) -> list[str]:
    return sorted(issue.rule for issue in issues if issue.severity == "warning")


def test_srs_title_scope_prefix_warning():
    row = ("REQ-PERF-001", "Decode rate") + GOOD_REQ[2:]
    issues = validators.validate_tables("docs/requirements/srs.md", doc("srs", row))
    assert rules(issues) == []
    assert warnings(issues) == ["title-scope"]
    for prefix in ("[Pilot]", "[Prod]", "[Both]"):
        scoped = ("REQ-PERF-001", f"{prefix} Decode") + GOOD_REQ[2:]
        assert validators.validate_tables("docs/requirements/srs.md", doc("srs", scoped)) == ()


@pytest.mark.parametrize(
    ("sid", "warned"),
    [
        ("SPEC-001", False),
        ("SPEC-499", False),
        ("SPEC-501", False),
        ("SPEC-999", False),
        ("SPEC-000", True),
        ("SPEC-500", True),
        ("SPEC-1000", True),
    ],
)
def test_spec_id_ranges(sid, warned):
    row = (sid,) + GOOD_SPEC[1:]
    issues = validators.validate_tables("docs/requirements/target-spec-sheet.md", doc("spec", row))
    assert rules(issues) == []
    assert warnings(issues) == (["spec-range"] if warned else [])


def test_budget_metric_scope_warning():
    rows = (("NPU", "Power", "1", "W", "—", "—", "REQ-PWR-001"),)
    issues = validators.validate_tables("docs/requirements/ppa-budget.md", doc("budget", *rows))
    assert warnings(issues) == ["metric-scope"]
    ok = (("NPU", "Power (pilot)", "1", "W", "—", "—", "REQ-PWR-001"),)
    assert validators.validate_tables("docs/requirements/ppa-budget.md", doc("budget", *ok)) == ()


def test_benchmark_id_warning():
    row = ("foo", "COMP-a", "b", "m", "INT8", "s", "1", "u", "1", "u", "[S1]", "High")
    issues = validators.validate_tables("docs/competition/benchmarks.md", doc("benchmark", row))
    assert rules(issues) == [] and warnings(issues) == ["benchmark-id"]


def test_cross_document_scorecard_columns():
    scorecard = (
        "| Criterion | Weight | COMP-a | COMP-ghost | OURS |\n| --- | --- | --- | --- | --- |\n"
        "| P | 1.0 | 5 | 5 | 5 |\n"
    )
    competitors = render_table(
        HEADERS["competitor"], (("COMP-a",) + ("x",) * 11 + ("[S1]", "High"),)
    )
    docs = {
        "docs/competition/scorecard.md": scorecard,
        "docs/competition/competitors.md": competitors,
    }
    (issue,) = validators.cross_document_issues(docs)
    assert issue.severity == "warning" and issue.rule == "scorecard-unknown-comp"
    assert "COMP-ghost" in issue.message
    assert validators.cross_document_issues({"docs/competition/scorecard.md": scorecard}) == ()


def test_placeholder_issues_find_template_markers_in_prose():
    text = (
        "EXAMPLE figures below.\nfor example, this is fine.\nName: {{product}}\n"
        "Owner: (placeholder)\nPart <placeholder>\nSee (example) row\nSee (EXAMPLE) row\n"
        "| 0.1 | 2026-12-14 | product owner (example) | First draft |\n"
        'Gaps: the vendor datasheet gives the NPU power as "TBD" [S4].\n'
        '| "TBD" | TBD |\n'
    )
    issues = validators.placeholder_issues("docs/business/business-case.md", text)
    assert [i.line for i in issues] == [1, 3, 4, 5, 7, 10]


@pytest.mark.parametrize(
    ("basis", "ok"),
    [("ADR-0001", True), ("see ADR-0012 and [S3]", True), ("ADR-12", False), ("WL-01", True)],
)
def test_spec_basis_accepts_adr_ids(basis, ok):
    assert (validators._basis_check(basis) is None) is ok
    if not ok:
        assert "ADR-" in validators._basis_check(basis)
