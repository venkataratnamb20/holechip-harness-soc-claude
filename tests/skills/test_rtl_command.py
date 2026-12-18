"""Conformance tests for the /soc:rtl command skill (phase3-contract §2, §6, §7, §8, §9)."""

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
FOLDER = chk.SKILLS / "rtl"
TEXT = (FOLDER / "SKILL.md").read_text(encoding="utf-8")
COMMAND_KEYS = {"name", "description", "argument-hint", "disable-model-invocation", "allowed-tools"}
OUTPUTS = (
    "docs/design/rtl-design.md",
    "docs/design/tile-integration.md",
    "docs/design/cdc-review.md",
    "docs/design/waivers.md",
    "eda/config.toml",
    "eda/runs/RUN-<10 hex>.json",
    "rtl/<block>/",
    "rtl/regs/gen/",
    "pilot/tt/",
    "constraints/sdc/<target>.sdc",
    ".github/workflows/tt-test.yaml",
)


def _meta():
    from scripts.plugin_health import parse_frontmatter

    meta, _, error = parse_frontmatter(TEXT)
    assert error is None, error
    return meta


def test_frontmatter_makes_a_user_invoked_command():
    meta = _meta()
    assert set(meta) <= COMMAND_KEYS
    assert meta["name"] == "rtl"
    assert str(meta["description"]).startswith("Use when the user runs /soc:rtl")
    assert str(meta["disable-model-invocation"]).lower() == "true"
    assert meta["argument-hint"] == "[block|top] [focus or notes]"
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
        "Bash(npu-trace validate *)",
        "Bash(npu-trace evidence *)",
        "Bash(npu-lint *)",
        "Bash(npu-gate check *)",
        "Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py *)",
        "mcp__plugin_npu_eda__eda_lint",
        "mcp__plugin_npu_eda__eda_synth",
    ],
)
def test_allowed_tools(tool):
    assert tool in str(_meta()["allowed-tools"])


def test_never_allows_recording_a_gate_or_an_eco():
    allowed = str(_meta()["allowed-tools"])
    assert "npu-gate record" not in allowed and "npu-state eco" not in allowed


def test_five_steps_in_order():
    steps = ["1. **Show state.**", "2. **Check the entry gate.**", "3. **Delegate.**"]
    steps += ["4. **Validate.**", "5. **Close.**"]
    positions = [TEXT.index(step) for step in steps]
    assert positions == sorted(positions)
    assert "!`npu-state show" in TEXT
    assert "npu-state begin S6 --command /soc:rtl" in TEXT and "npu-state end" in TEXT


def test_sections_in_order():
    headings = [h for h in chk.s3.level2(TEXT) if h in chk.s3.SECTION_ORDER]
    assert headings == list(chk.s3.SECTION_ORDER)


@pytest.mark.parametrize(
    "agent",
    [
        "soc:rtl-designer",
        "soc:compiler-engineer",
        "soc:dv-engineer",
        "soc:physical-design-engineer",
        "soc:security-architect",
        "soc:chief-architect",
    ],
)
def test_delegates_to_named_subagents(agent):
    assert f'subagent_type: "{agent}"' in TEXT


def test_order_of_work():
    """Tools, tile, registers, RTL, S6 tests, synthesis, security, accountable review."""
    order = [
        "npu-eda doctor",
        "npu-eda tt init --pdk",
        "regmap.py --emit-sv",
        "npu-eda lint",
        "npu-eda sim",
        "npu-eda synth",
        'subagent_type: "soc:security-architect"',
        'subagent_type: "soc:chief-architect"',
    ]
    procedure = TEXT[TEXT.index("## Procedure") : TEXT.index("4. **Validate.**")]
    positions = [procedure.index(item) for item in order]
    assert positions == sorted(positions)


@pytest.mark.parametrize("path", OUTPUTS)
def test_names_every_output(path):
    assert path in "\n".join(chk.s3.section(TEXT, "Outputs")), path


def test_validates_with_the_g5_commands():
    procedure = TEXT[TEXT.index("4. **Validate.**") : TEXT.index("## Quality checks")]
    for command in (
        "npu-trace validate docs/design/rtl-design.md",
        "npu-eda lint",
        "npu-eda synth",
        "npu-eda tt check",
        "regmap.py --check --emit-sv",
        "npu-eda check",
        "npu-gate check G5",
    ):
        assert command in procedure, command


def test_names_the_lead_the_gate_and_the_freeze():
    for needle in (
        "`soc:rtl-designer`",
        "`soc:chief-architect`",
        "G4",
        "G5",
        "/soc:gate G5",
        "/soc:verify",
        "/soc:dft",
        *chk.G5_FROZEN,
        "docs/design/waivers.md",
        "ECO",
        "`Deferred`",
        "open-shuttle",
    ):
        assert needle in TEXT, needle


def test_cli_calls_are_contract_commands():
    assert chk.eda_problems(TEXT) == []
    assert chk.run_kind_problems(TEXT) == []


def test_eda_mcp_tools_named_are_the_contract_tools():
    """The eda MCP tools named are those of contract §10."""
    tools = set(re.findall(r"mcp__plugin_npu_eda__(\w+)", TEXT))
    allowed = {"eda_doctor", "eda_lint", "eda_sim", "eda_synth", "eda_dftcheck"}
    allowed |= {"eda_tt_check", "eda_runs", "eda_show"}
    assert tools and tools <= allowed, tools - allowed


def test_closes_its_own_stage_and_names_the_stop_hook():
    """Several design stages may run together: `npu-state end S6` ends this one."""
    close = TEXT[TEXT.index("5. **Close.**") : TEXT.index("## Quality checks")]
    assert "`npu-state end S6`" in close
    assert "Running together" in TEXT
    assert "npu-gate exit-check" in TEXT and "npu-gate check G5 --partial S6" in TEXT


def test_references_the_contract():
    assert chk.CONTRACT in TEXT and chk.CONTRACT_PATH.is_file()
