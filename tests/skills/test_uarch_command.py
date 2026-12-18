"""Conformance tests for the /soc:uarch command skill (phase2-contract §6, §9; Phase 1 §10)."""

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
SKILL = chk.SKILLS / "uarch" / "SKILL.md"
TEXT = SKILL.read_text(encoding="utf-8")
META = chk.s3.frontmatter(TEXT)
OUTPUTS = (
    "microarch-spec.md",
    "register-map.md",
    "clock-reset.md",
    "power-intent.md",
    "block-budget.md",
    "verification-plan.md",
    "dft-plan.md",
    "pd-plan.md",
)


def test_frontmatter_makes_a_user_invoked_command():
    assert META["name"] == "uarch"
    assert str(META["description"]).startswith("Use when the user runs /soc:uarch")
    assert META["disable-model-invocation"] == "true"
    assert META["argument-hint"] == '"[block] [focus or notes]"'
    assert len(TEXT.splitlines()) < 500


@pytest.mark.parametrize(
    "tool",
    [
        "Bash(npu-state show *)",
        "Bash(npu-state begin *)",
        "Bash(npu-state end *)",
        "Bash(npu-trace validate *)",
        "Bash(npu-trace allocation*)",
        "Bash(npu-gate check *)",
        "Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py *)",
        "Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/low-power-upf/scripts/upf_draft.py *)",
    ],
)
def test_allowed_tools(tool):
    assert tool in str(META["allowed-tools"])


def test_five_steps_in_order():
    steps = [
        "1. **Show state.**",
        "2. **Check the entry gate.**",
        "3. **Delegate.**",
        "4. **Validate.**",
        "5. **Close.**",
    ]
    positions = [TEXT.index(step) for step in steps]
    assert positions == sorted(positions)
    assert "!`npu-state show" in TEXT
    assert "npu-state begin S5 --command /soc:uarch" in TEXT
    assert "npu-state end" in TEXT


@pytest.mark.parametrize(
    "agent",
    [
        "soc:rtl-designer",
        "soc:dv-engineer",
        "soc:dft-engineer",
        "soc:physical-design-engineer",
        "soc:chief-architect",
    ],
)
def test_delegates_to_named_subagents(agent):
    assert f'subagent_type: "{agent}"' in TEXT


@pytest.mark.parametrize("name", OUTPUTS)
def test_names_every_output(name):
    assert chk.STAGE_DIR + name in TEXT


def test_validates_with_the_g4_commands_and_names_the_gate():
    for needle in (
        "npu-trace validate",
        "npu-trace allocation --write",
        "npu-gate check G4",
        "/soc:gate G4",
        "constraints/upf/top.upf",
        "regmap.py",
        "upf_draft.py",
        "G3",
    ):
        assert needle in TEXT, needle


def test_briefs_carry_the_pilot_and_production_rules():
    """Phase 2 findings: a shuttle pilot plus a production die, and the relaxed S5 rules."""
    assert "<PREFIX>-AP-<FILE>" in TEXT and "{{DOC_PREFIX}}" not in TEXT
    for needle in (
        "**Shuttle pilot plus production.**",
        "`Area (pilot)`",
        "`Area (production)`",
        "cell area",
        "`Deferred`",
        "`Not in pilot`",
        "constraints/upf/pilot.upf",
        "Retention `none`",
        "`Pilot`",
    ):
        assert needle in TEXT, needle


def test_s4_documents_are_read_only_after_g3():
    assert "docs/architecture-and-plan/architecture/" in TEXT
    assert "frozen" in TEXT and "ECO" in TEXT


def test_references_the_contract():
    assert chk.CONTRACT in TEXT
    rel = chk.CONTRACT.removeprefix("${CLAUDE_PLUGIN_ROOT}/")
    assert (chk.REPO / rel).is_file()
