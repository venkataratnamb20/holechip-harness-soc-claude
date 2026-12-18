"""Conformance tests for the /soc:verify command skill (phase3-contract §2, §4, §6, §7, §8)."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s6_skill_checks.py")


def _load():
    """Load the shared Phase 3 check helper once."""
    name = "npu_s6_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
FOLDER = chk.SKILLS / "verify"
TEXT = (FOLDER / "SKILL.md").read_text(encoding="utf-8")
COMMAND_KEYS = {"name", "description", "argument-hint", "disable-model-invocation", "allowed-tools"}


def _meta():
    from scripts.plugin_health import parse_frontmatter

    meta, _, error = parse_frontmatter(TEXT)
    assert error is None, error
    return meta


def test_frontmatter_makes_a_user_invoked_command():
    meta = _meta()
    assert set(meta) <= COMMAND_KEYS
    assert meta["name"] == "verify"
    assert str(meta["description"]).startswith("Use when the user runs /soc:verify")
    assert str(meta["disable-model-invocation"]).lower() == "true"
    assert meta["argument-hint"] == "[block|top] [--formal] [focus or notes]"
    assert len(TEXT.splitlines()) < 500


def test_passes_the_plugin_health_skill_check():
    from scripts.plugin_health import _skill_findings

    assert [f.message for f in _skill_findings(FOLDER)] == []


@pytest.mark.parametrize(
    "tool",
    [
        "Bash(npu-state show *)",
        "Bash(npu-state begin *)",
        "Bash(npu-state end *)",
        "Bash(npu-eda *)",
        "Bash(sby *)",
        "Bash(npu-trace validate *)",
        "Bash(npu-gate check *)",
        "mcp__plugin_npu_eda__eda_sim",
    ],
)
def test_allowed_tools(tool):
    assert tool in str(_meta()["allowed-tools"])


def test_never_allows_recording_a_gate_or_an_eco():
    allowed = str(_meta()["allowed-tools"])
    assert "npu-gate record" not in allowed and "npu-state eco" not in allowed


def test_five_steps_in_order_and_s7_entry():
    steps = ["1. **Show state.**", "2. **Check the entry gate.**", "3. **Delegate.**"]
    steps += ["4. **Validate.**", "5. **Close.**"]
    positions = [TEXT.index(step) for step in steps]
    assert positions == sorted(positions)
    assert "npu-state begin S7 --command /soc:verify" in TEXT
    assert "S6 begun" in TEXT and "npu-state end" in TEXT


def test_sections_in_order():
    headings = [h for h in chk.s3.level2(TEXT) if h in chk.s3.SECTION_ORDER]
    assert headings == list(chk.s3.SECTION_ORDER)


@pytest.mark.parametrize("agent", ["soc:dv-engineer", "soc:formal-engineer", "soc:rtl-designer"])
def test_delegates_to_named_subagents(agent):
    assert f'subagent_type: "{agent}"' in TEXT


def test_formal_runs_with_the_flag_or_when_the_plan_asks():
    assert "With `--formal`" in TEXT
    assert "Method `formal`" in TEXT


def test_outputs_and_checks():
    outputs = "\n".join(chk.s3.section(TEXT, "Outputs"))
    for path in (
        "docs/verification/verification-status.md",
        "tb/<block>/Makefile",
        "tb/<block>/test_*.py",
        "pilot/tt/test/",
        "formal/<name>.sby",
        "eda/runs/RUN-<10 hex>.json",
    ):
        assert path in outputs, path
    for check in ("`tests_pass`", "`golden_compared`"):
        assert check in TEXT, check


def test_validates_and_says_s7_closes_at_g6():
    procedure = TEXT[TEXT.index("4. **Validate.**") : TEXT.index("## Quality checks")]
    for command in (
        "npu-eda sim",
        "npu-trace validate docs/verification/verification-status.md",
        "npu-eda check",
        "npu-gate check G5",
    ):
        assert command in procedure, command
    for needle in ("G6", "stay open", "tb/**", "formal/**", "docs/verification/**"):
        assert needle in TEXT, needle


def test_cli_calls_are_contract_commands():
    assert chk.eda_problems(TEXT) == [] and chk.run_kind_problems(TEXT) == []
    tools = set(re.findall(r"mcp__plugin_npu_eda__(\w+)", TEXT))
    allowed = {"eda_doctor", "eda_lint", "eda_sim", "eda_synth", "eda_dftcheck"}
    assert tools <= allowed | {"eda_tt_check", "eda_runs", "eda_show"}


def test_closes_its_own_stage_and_names_the_stop_hook():
    """Several design stages may run together: `npu-state end S7` ends this one."""
    close = TEXT[TEXT.index("5. **Close.**") : TEXT.index("## Quality checks")]
    assert "`npu-state end S7`" in close
    assert "Running together" in TEXT
    assert "npu-gate exit-check" in TEXT and "never blocks" in TEXT


def test_references_the_contract():
    assert chk.CONTRACT in TEXT
