"""Evidence guidance in the skills that write spec and requirement rows.

examples-findings I13 (one tag per row), A12 (cite documents by ID, not by
version) and A11/E9/C3 (``npu-trace evidence`` as the check at G1-H11 and G2).
"""

from __future__ import annotations

from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
WRITERS = {
    "mrd-writer": "docs/product-research/concept/mrd.md",
    "prd-writer": "docs/product-research/requirements/prd.md",
    "system-requirements-spec": "docs/product-research/requirements/srs.md",
    "target-spec-sheet": "docs/product-research/requirements/target-spec-sheet.md",
    "ppa-budget": "docs/product-research/requirements/ppa-budget.md",
    "power-state-spec": "docs/product-research/requirements/power-states.md",
    "interface-spec": "docs/product-research/requirements/interfaces.md",
    "requirements": "docs/product-research/requirements",
    "concept": "docs/product-research/concept",
    "compete": "docs/product-research/competition",
}


@pytest.mark.parametrize(("skill", "target"), sorted(WRITERS.items()))
def test_writer_skills_state_the_evidence_rules(skill, target):
    text = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
    checks = text.split("## Quality checks", 1)[1].split("\n## ", 1)[0]
    assert f"npu-trace evidence {target}" in checks
    assert "One tag in a row covers every number repeated in that row" in text
    assert "not by version" in text
    assert "G1-H11" in text and "G2-H14" in text
