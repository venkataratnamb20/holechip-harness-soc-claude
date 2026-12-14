"""Behavioural tests for the shuttle-selection skill (SKILL.md, template, reference)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path


def _lint():
    """Load the shared S1 skill checks by file path."""
    name = "npu_s1_skill_lint"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, Path(__file__).with_name("_s1_skill_lint.py")
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


lint = _lint()
SKILL = "shuttle-selection"
OUTPUT = "docs/business/nre-cost-model.md"
COMPARISON_HEADER = (
    "| Option | Programme | PDK | Area per slot | Dies delivered | Price | Deadline "
    "| Delivery | Licence and IP terms | Status | Source |"
)


def test_skill_follows_contract_conventions_and_forks():
    lint.assert_skill_shape(SKILL, outputs=(OUTPUT,), fork=True, validate_targets=(OUTPUT,))


def test_skill_requires_reverification_and_marks_unverified():
    text = lint.skill_text(SKILL)
    assert "WebFetch" in text
    assert "[unverified]" in text
    assert "S12" in text


def test_template_section_has_comparison_table_and_tags():
    text = lint.template_text(SKILL, "shuttle-options.md")
    lint.assert_template_basics(text)
    assert lint.headings(text)[0] == "Shuttle options"
    rows = lint.table_rows(text, COMPARISON_HEADER)
    assert len(rows) >= 2
    for row in rows:
        assert lint.TAG_RE.search(row["Source"]), row["Option"]
    assert lint.untagged_number_lines(text) == []


def _number(cell):
    """Return the leading number of a tagged cell such as '0.25 [A2]'."""
    return float(cell.replace("*", "").split()[0])


def test_template_score_weights_sum_to_one_and_totals_are_correct():
    rows = lint.table_rows(
        lint.template_text(SKILL, "shuttle-options.md"), "| Criterion | Weight | A | B | C | D |"
    )
    criteria = [row for row in rows if "Weighted total" not in row["Criterion"]]
    total = next(row for row in rows if "Weighted total" in row["Criterion"])
    assert abs(sum(_number(row["Weight"]) for row in criteria) - 1.0) < 1e-9
    for option in ("A", "B", "C", "D"):
        expected = sum(_number(row["Weight"]) * _number(row[option]) for row in criteria)
        assert abs(_number(total[option]) - expected) < 0.005, option


def test_reference_records_verified_programmes_with_dates_and_links():
    text = lint.reference_text(SKILL, "open-shuttles.md")
    for needle in (
        "TTIHP27a",
        "2027-03-08",
        "https://www.tinytapeout.com/runs",
        "https://europractice-ic.com/schedules-prices-2026/",
        "https://www.crowdsupply.com/wafer-space/gf180mcu-run-3",
        "ChipFoundry",
        "[unverified]",
        "Retrieved 2026-12-13",
    ):
        assert needle in text, needle


def test_skill_has_no_tape_out_outcome_die_size_step_and_script():
    text = lint.skill_text(SKILL)
    for needle in (
        "Not applicable",
        "fpga",
        "Die-size estimate",
        "score_options.py",
        "IHP Free MPW",
        "as_of",
    ):
        assert needle in text, needle
    procedure = lint.section(text, "Procedure")
    assert "PDK fit" in procedure


def test_reference_has_ihp_free_mpw_and_run_estimates():
    text = lint.reference_text(SKILL, "open-shuttles.md")
    for needle in (
        "IHP-Open-DesignLib",
        "https://ihp-open-ip.readthedocs.io/en/latest/",
        "2027-07-12",
        "2027-08-23",
        "October 2027",
        "June 2028",
        "PDK fit",
        "Die-size estimate",
    ):
        assert needle in text, needle
    assert "Not given" not in text


def test_reference_explains_the_as_of_citation_fallback():
    text = lint.reference_text(SKILL, "open-shuttles.md")
    for needle in ("archived copy", "dates the fact", "access date", "confidence one step"):
        assert needle in text, needle
