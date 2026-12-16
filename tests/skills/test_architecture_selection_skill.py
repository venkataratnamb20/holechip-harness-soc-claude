"""Conformance tests for the architecture-selection skill (Phase 2 S4 note, §4.1, §9).

The script ``scripts/selection_matrix.py`` has its own tests
(``test_architecture_selection_matrix.py``); these pin the skill text and the
template against the contract and the shared S4 checks.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s4_skill_checks.py")


def _load():
    """Load the shared S4 check helper once."""
    name = "npu_s4_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
OUTPUT = f"{chk.ARCH_DIR}/architecture-selection.md"
CHECK_COMMAND = (
    'python3 "${CLAUDE_SKILL_DIR}/scripts/selection_matrix.py" check '
    f"{OUTPUT} --survey {chk.ARCH_DIR}/sota-survey.md --design-space {chk.ARCH_DIR}/design-space.md"
)
SPEC = chk.S4Skill(
    name="architecture-selection",
    paths=(OUTPUT,),
    tables=("selection", "candidate"),
    commands=(
        CHECK_COMMAND,
        f"npu-trace validate {OUTPUT}",
        f"npu-trace evidence {OUTPUT}",
        "npu-gate check G3",
    ),
    output=OUTPUT,
    template="architecture-selection.md",
)
RULES = (
    "missing-table",
    "empty-table",
    "column",
    "weight",
    "weights-sum",
    "req",
    "score",
    "bad-id",
    "duplicate-id",
    "based-on",
    "techniques",
    "design-points",
    "decision",
    "rationale",
    "total",
    "selected",
    "not-best",
    "min-candidates",
    "unknown-ref",
    "unknown-tech",
    "unknown-point",
    "selected-point",
    "template",
)


@pytest.mark.parametrize("check", chk.SKILL_CHECKS + chk.TEMPLATE_CHECKS, ids=chk.check_id)
def test_common(check):
    chk.run_checks(SPEC, check)


def test_skill_names_every_script_rule():
    for rule in RULES:
        assert f"`{rule}`" in SPEC.skill_text, rule


def test_skill_builds_three_candidates_and_records_an_adr():
    text = SPEC.skill_text
    for needle in (
        "At least three candidates",
        "min_candidates",
        "decision-record",
        "totals <file> --write",
        "npu-perf sweep",
        "Fallback",
        "`Yes` in `design-space.md`",
    ):
        assert needle in text, needle


def test_template_has_three_candidates_and_the_weighted_totals_section():
    text = chk.fill(SPEC.template_text)
    candidates = chk.rows(text, "candidate")
    assert len(candidates) >= 3
    assert [row[6] for row in candidates].count("Selected") == 1
    assert "Weighted totals" in chk.level2(text)


def test_skill_models_candidate_differences_and_marks_the_pilot_point():
    """Phase 2 findings: dataflow differences reach the model; the pilot's point is marked."""
    text = SPEC.skill_text
    for needle in ("per-point", "`utilization`", "`extra_area_mm2`", "`Pilot`", "at most one"):
        assert needle in text, needle
