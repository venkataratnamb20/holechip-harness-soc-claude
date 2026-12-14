"""Behavioural tests for the business-case skill (SKILL.md and template)."""

from __future__ import annotations

import importlib.util
import re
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
SKILL = "business-case"
OUTPUT = "docs/product-research/concept/business-case.md"


def test_skill_follows_contract_conventions():
    lint.assert_skill_shape(
        SKILL, outputs=(OUTPUT,), fork=False, paths=(OUTPUT,), validate_targets=(OUTPUT,)
    )


def test_skill_reads_every_s1_input_and_links_s2():
    text = lint.skill_text(SKILL)
    for path in (
        "docs/product-research/concept/ideation.md",
        "docs/product-research/concept/market-sizing.md",
        "docs/product-research/concept/workload-catalogue.md",
        "docs/product-research/concept/nre-cost-model.md",
        "docs/product-research/competition/competitive-brief.md",
        "docs/program/risk-register.md",
    ):
        assert path in text, path


def test_template_sections_risk_ids_and_recommendation():
    text = lint.template_text(SKILL, "business-case.md")
    lint.assert_template_basics(text)
    found = lint.headings(text)
    for title in (
        "Problem",
        "Solution",
        "Why now",
        "Market",
        "Competition summary",
        "Costs",
        "Value scenarios",
        "Risks",
        "S2 refresh",
        "MVP scope",
        "Recommendation",
    ):
        assert title in found
    assert re.search(r"RISK-\d{3}", lint.section(text, "Risks"))
    assert re.search(r"\b(Go|No-go|Go with conditions)\b", lint.section(text, "Recommendation"))
    assert lint.untagged_number_lines(text) == []


def test_skill_handles_non_revenue_business_models():
    text = lint.skill_text(SKILL)
    for needle in (
        "business_model",
        "open-source",
        "academic",
        "internal",
        "cost per adopter",
        "displaced",
        "payback does not apply",
    ):
        assert needle in text, needle


def test_s2_refresh_links_the_competitive_brief_and_scorecard():
    text = lint.template_text(SKILL, "business-case.md")
    refresh = lint.section(text, "S2 refresh")
    assert "docs/product-research/competition/competitive-brief.md" in refresh
    assert "weighted total" in refresh.lower()
    assert "Positioning" in refresh
    procedure = lint.section(lint.skill_text(SKILL), "Procedure")
    assert "## S2 refresh" in procedure


MVP_HEADER = "| Aspect | Market reference | MVP | Scale | Why |"


def test_template_is_versioned():
    lint.assert_versioned(lint.template_text(SKILL, "business-case.md"), "business-case.md")


def test_business_case_justifies_the_mvp_scale():
    assert "MVP" in lint.skill_text(SKILL)
    rows = lint.table_rows(
        lint.section(lint.template_text(SKILL, "business-case.md"), "MVP scope"), MVP_HEADER
    )
    assert rows


def test_skill_states_what_business_case_refreshed_checks():
    """The G1 check needs competitive-brief.md or scorecard.md and a number under the heading."""
    procedure = lint.section(lint.skill_text(SKILL), "Procedure")
    assert "business_case_refreshed" in procedure
    assert "competitive-brief.md" in procedure and "at least one number" in procedure
    refresh = lint.section(lint.template_text(SKILL, "business-case.md"), "S2 refresh")
    assert "competitive-brief.md" in refresh
    assert any(ch.isdigit() for ch in refresh)
