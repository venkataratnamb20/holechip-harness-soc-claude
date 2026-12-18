"""Conformance tests for the S5 subagents (phase2-contract §8; Phase 1 §8)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s5_skill_checks.py")


def _load():
    """Load the shared S5 check helper once."""
    name = "npu_s5_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
AGENTS = chk.REPO / "agents"

#: Contract §8: name -> (model, preloaded skills, documents it owns). Phase 3 extends the
#: four agents with their stage-3 skills (phase3-contract §8; tests/skills/test_s6_agents.py).
EXPECTED = {
    "rtl-designer": (
        "sonnet",
        [
            "microarch-spec-writer",
            "register-map",
            "clock-reset-cdc",
            "low-power-upf",
            "block-budget",
            "sv-rtl-coding-standards",
            "rtl-lint",
            "cdc-implementation",
            "sdc-constraints",
            "ip-integration",
            "tiny-tapeout-tile",
            "waiver-management",
        ],
        [
            "microarch-spec.md",
            "register-map.md",
            "clock-reset.md",
            "power-intent.md",
            "block-budget.md",
        ],
    ),
    "dv-engineer": (
        "sonnet",
        ["verification-plan", "cocotb-testbench", "bit-exact-compare", "regression-triage"],
        ["verification-plan.md"],
    ),
    "dft-engineer": (
        "sonnet",
        ["dft-architecture", "dft-implementation"],
        ["dft-plan.md"],
    ),
    "physical-design-engineer": (
        "sonnet",
        ["physical-design-plan", "synthesis-check"],
        ["pd-plan.md"],
    ),
}
#: Skills another Phase 3 worktree creates (phase3-contract §9); they exist after the merge.
OTHER_WORKTREE = {"tiny-tapeout-tile"}
_ALLOWED = {"name", "description", "model", "skills", "tools", "memory"}


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_frontmatter(name):
    text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
    meta = chk.s3.frontmatter(text)
    model, skills, _ = EXPECTED[name]
    assert set(meta) <= _ALLOWED
    assert meta["name"] == name and meta["model"] == model
    assert meta["skills"] == skills
    for skill in skills:
        assert (chk.SKILLS / skill / "SKILL.md").is_file() or skill in OTHER_WORKTREE, skill
    description = str(meta["description"])
    assert "S5" in description and "/soc:uarch" in description


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_body_sections_outputs_and_rules(name):
    text = (AGENTS / f"{name}.md").read_text(encoding="utf-8")
    for heading in (
        "## Responsibilities by sub-stage",
        "## Inputs",
        "## Outputs (exact paths)",
        "## Rules",
        "## Quality checks before you report",
        "## Report back",
        "## Handoff",
    ):
        assert heading in text, heading
    for document in EXPECTED[name][2]:
        assert chk.STAGE_DIR + document in text, document
    for needle in ("npu-gate record", "npu-gate check G4", "[S#]", "[A#]", "npu-state show --json"):
        assert needle in text, needle
    assert chk.CONTRACT in text
