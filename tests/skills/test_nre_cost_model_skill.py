"""Behavioural tests for the nre-cost-model skill (SKILL.md, template, reference)."""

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
SKILL = "nre-cost-model"
OUTPUT = "docs/product-research/concept/nre-cost-model.md"
INPUTS = "docs/product-research/concept/nre-inputs.toml"


def test_skill_follows_contract_conventions():
    lint.assert_skill_shape(
        SKILL, outputs=(OUTPUT, INPUTS), fork=False, paths=(OUTPUT,), validate_targets=(OUTPUT,)
    )


def test_skill_runs_the_script_and_delegates_shuttles():
    text = lint.skill_text(SKILL)
    assert '"${CLAUDE_SKILL_DIR}/scripts/nre_model.py"' in text
    assert "shuttle-selection" in text
    assert "The first follows `pilot`" in text


def test_template_sections_and_tags():
    text = lint.template_text(SKILL, "nre-cost-model.md")
    lint.assert_template_basics(text)
    found = lint.headings(text)
    for title in (
        "Scope",
        "Scenarios",
        "Cost by scenario",
        "People plan",
        "Shuttle options",
        "Break-even or cost per adopter",
        "Sensitivity",
        "Conclusion",
    ):
        assert title in found
    assert lint.untagged_number_lines(text) == []


def test_reference_lists_every_cost_category_of_the_script():
    text = lint.reference_text(SKILL, "nre-cost-elements.md")
    for category in (
        "Silicon",
        "EDA tools",
        "IP licences",
        "Packaging",
        "Test",
        "Qualification",
        "Boards",
        "Compute",
        "People",
        "Other",
    ):
        assert f"**{category}**" in text, category


def test_template_is_created_before_shuttle_selection_writes_into_it():
    procedure = lint.section(lint.skill_text(SKILL), "Procedure")
    assert "templates/nre-cost-model.md" in procedure
    assert procedure.index("templates/nre-cost-model.md") < procedure.index("shuttle-selection")


def test_scenarios_follow_the_pilot_kind_and_business_model():
    text = lint.skill_text(SKILL)
    for needle in (
        "pilot",
        "open-shuttle",
        "fpga",
        "commercial-shuttle",
        "none",
        "per_round",
        "minimum",
        "cost per adopter",
        "business_model",
        "templates/nre-inputs-open-source.toml",
    ):
        assert needle in text, needle
    assert "production scenario is optional" in text


def test_reference_covers_pilot_kinds_and_non_revenue_models():
    text = lint.reference_text(SKILL, "nre-cost-elements.md")
    for needle in ("fpga", "commercial-shuttle", "rounds", "minimum", "Cost per adopter"):
        assert needle in text, needle


def test_template_is_versioned():
    lint.assert_versioned(lint.template_text(SKILL, "nre-cost-model.md"), "nre-cost-model.md")


def test_automotive_qualification_and_sky130_default():
    text = lint.skill_text(SKILL)
    for needle in ("Qualification", "AEC-Q100", "`automotive`", "sky130", "`shuttle`"):
        assert needle in text, needle
    reference = lint.reference_text(SKILL, "nre-cost-elements.md")
    assert "**Qualification**" in reference and "AEC-Q100" in reference


def test_skill_covers_ip_licensing_and_tag_numbering():
    """examples-findings N9, I15, A7."""
    text = lint.skill_text(SKILL)
    for needle in (
        "ip-licensing",
        "[scenario.licensing]",
        "nre-inputs-ip-licensing.toml",
        "--host",
        "Qualification",
    ):
        assert needle in text, needle
    assert "numbers its Sources" in text
