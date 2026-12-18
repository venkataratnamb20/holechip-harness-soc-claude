"""Behavioural tests for the product-ideation skill (SKILL.md, template, reference)."""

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
SKILL = "product-ideation"
OUTPUT = "docs/product-research/concept/ideation.md"
IDEA_HEADER = (
    "| ID | Idea | Problem | Target user | Value | Feasibility "
    "| Differentiation | Score | Decision |"
)


def test_skill_follows_contract_conventions():
    lint.assert_skill_shape(
        SKILL, outputs=(OUTPUT,), fork=False, paths=(OUTPUT,), validate_targets=(OUTPUT,)
    )


def test_skill_names_the_idea_table_header_exactly():
    assert IDEA_HEADER in lint.skill_text(SKILL)


def test_template_idea_table_follows_contract_rules():
    text = lint.template_text(SKILL, "ideation.md")
    lint.assert_template_basics(text, machine_headers=(IDEA_HEADER,))
    rows = lint.table_rows(text, IDEA_HEADER)
    ids = [row["ID"] for row in rows]
    assert all(re.fullmatch(r"IDEA-\d{2}", identifier) for identifier in ids)
    assert len(ids) == len(set(ids))
    for row in rows:
        scores = [int(row[c]) for c in ("Value", "Feasibility", "Differentiation")]
        assert all(1 <= score <= 5 for score in scores)
        assert float(row["Score"]) == scores[0] * scores[1] * scores[2]
        assert row["Decision"] in {"Pursue", "Park", "Drop"}
    assert any(row["Decision"] == "Pursue" for row in rows)


def test_template_ideas_span_the_four_segments():
    rows = lint.table_rows(lint.template_text(SKILL, "ideation.md"), IDEA_HEADER)
    table = " ".join(" ".join(row.values()) for row in rows).lower()
    for segment in ("llm", "speech", "translation", "embedded"):
        assert segment in table, f"no example idea for the {segment} segment"


def test_template_has_framing_and_decision_sections():
    found = lint.headings(lint.template_text(SKILL, "ideation.md"))
    for title in (
        "Problem framing",
        "Jobs to be done",
        "Constraints",
        "Scoring",
        "Ideas",
        "Score rationale",
        "Decision",
    ):
        assert title in found


def test_template_prose_numbers_carry_tags():
    text = lint.template_text(SKILL, "ideation.md")
    assert lint.untagged_number_lines(text, ignore_headers=(IDEA_HEADER,)) == []


def test_reference_defines_anchored_rubric_and_decision_rules():
    text = lint.reference_text(SKILL, "ideation-method.md")
    for word in ("Value", "Feasibility", "Differentiation", "Pursue", "Park", "Drop"):
        assert word in text
    assert "jobs-to-be-done" in text.lower()


def test_segments_come_from_the_brief_not_a_fixed_nlp_list():
    text = lint.skill_text(SKILL)
    procedure = lint.section(text, "Procedure")
    assert "from the brief" in procedure
    assert "at least one per segment (on-device LLM" not in text
    assert "embedded" in text


def test_business_models_beyond_revenue_are_scored():
    text = lint.skill_text(SKILL)
    for word in ("business_model", "open-source", "academic", "internal"):
        assert word in text, word
    reference = lint.reference_text(SKILL, "ideation-method.md")
    assert "adoption" in reference.lower()
    assert "Value for open-source, academic and internal projects" in reference


MVP_HEADER = "| Aspect | Market reference | MVP | Scale | Why |"


def test_template_is_versioned():
    lint.assert_versioned(lint.template_text(SKILL, "ideation.md"), "ideation.md")


def test_mvp_scope_and_segment_from_state():
    text = lint.skill_text(SKILL)
    assert "MVP" in text and "scaled" in text
    assert "`profile`" in text and "/soc:init" in text
    template = lint.template_text(SKILL, "ideation.md")
    rows = lint.table_rows(lint.section(template, "MVP scope"), MVP_HEADER)
    assert len(rows) >= 3
    assert all(lint.TAG_RE.search(" ".join(row.values())) for row in rows)
