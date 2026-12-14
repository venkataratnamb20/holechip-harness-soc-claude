"""Behavioural tests for the market-sizing skill (SKILL.md, template, reference)."""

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
SKILL = "market-sizing"
OUTPUT = "docs/product-research/concept/market-sizing.md"
MODEL = "docs/product-research/concept/market-model.toml"


def test_skill_follows_contract_conventions_and_forks():
    lint.assert_skill_shape(
        SKILL, outputs=(OUTPUT, MODEL), fork=True, paths=(OUTPUT,), validate_targets=(OUTPUT,)
    )


def test_skill_runs_the_bundled_model_script():
    text = lint.skill_text(SKILL)
    assert '"${CLAUDE_SKILL_DIR}/scripts/market_model.py"' in text
    assert "--strict" in text


def test_template_sections_and_tags():
    text = lint.template_text(SKILL, "market-sizing.md")
    lint.assert_template_basics(text)
    found = lint.headings(text)
    for title in (
        "Segments",
        "Top-down sizing",
        "Bottom-up sizing",
        "SAM and SOM",
        "Triangulation",
        "Sensitivity",
        "Conclusion",
    ):
        assert title in found
    assert lint.untagged_number_lines(text) == []


def test_reference_cites_verified_top_down_anchors():
    text = lint.reference_text(SKILL, "market-sizing-method.md")
    for domain in ("gartner.com", "marketsandmarkets.com", "grandviewresearch.com"):
        assert f"https://www.{domain}" in text
    assert "2026-12-13" in text
    assert "TAM" in text and "SAM" in text and "SOM" in text


def test_skill_covers_adoption_mode_and_tag_lists():
    text = lint.skill_text(SKILL)
    for needle in ("adoption", "value_per_unit", "business_model", 'tag = ["', "displaced"):
        assert needle in text, needle
    assert "templates/market-model-adoption.toml" in text


def test_reference_explains_adoption_mode():
    text = lint.reference_text(SKILL, "market-sizing-method.md")
    assert "## 10. Adoption mode" in text or "Adoption mode" in text
    for metric in ("designs", "tape-outs", "users", "courses"):
        assert metric in text, metric


def test_template_is_versioned():
    lint.assert_versioned(lint.template_text(SKILL, "market-sizing.md"), "market-sizing.md")


def test_automotive_segment_is_covered():
    text = lint.skill_text(SKILL)
    assert "`automotive`" in text and "AEC-Q100" in text
    reference = lint.reference_text(SKILL, "market-sizing-method.md")
    assert "Automotive" in reference and "lifetime" in reference


def test_skill_covers_ip_licensing_units_and_tag_numbering():
    """examples-findings N8, N9, C10."""
    text = lint.skill_text(SKILL)
    for needle in (
        "ip-licensing",
        'stream = "royalty"',
        '"licence-fee"',
        "unit_label",
        "market-model-ip-licensing.toml",
        "--host",
    ):
        assert needle in text, needle
    assert "numbers its Sources" in text
