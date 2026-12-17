"""Conformance tests for /npu:arch (skills/arch) and the S4 subagents (Phase 2 §8, §9, §10)."""

from __future__ import annotations

import importlib.util
import re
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
FOLDER = chk.SKILLS / "arch"
TEXT = (FOLDER / "SKILL.md").read_text(encoding="utf-8")
PERF_TOOLS = ("workload", "sweep", "kpi", "golden", "runs", "check", "show")
OUTPUTS = (
    *(
        f"{chk.ARCH_DIR}/{name}.md"
        for name in (
            "sota-survey",
            "architecture-selection",
            "workload-analysis",
            "roofline",
            "design-space",
            "performance-model",
            "numerics",
            "isa",
            "architecture-spec",
            "golden-model",
        )
    ),
    "perf/model.toml",
    "perf/arch.toml",
    "perf/kpis.toml",
    "model/vectors/manifest.toml",
    "docs/architecture-and-plan/allocation.md",
)
#: Contract §8: S4 agents written by this skill set, with model and preloaded skills.
AGENT_SPECS = {
    "architecture-researcher": (
        "opus",
        {"architecture-research", "datasheet-mining", "pdf-reading"},
    ),
    "performance-modeler": (
        "opus",
        {
            "transformer-workload-analysis",
            "roofline-analysis",
            "design-space-exploration",
            "dataflow-and-array-sizing",
            "memory-hierarchy-sizing",
        },
    ),
    # Phase 3 adds register-map (register RTL) and waiver-management (approver at G5).
    "compiler-engineer": ("sonnet", {"npu-isa-design", "register-map"}),
    "chief-architect": (
        "opus",
        {
            "ppa-budget",
            "target-spec-sheet",
            "decision-record",
            "architecture-selection",
            "architecture-spec-writer",
            "noc-and-interconnect",
            "waiver-management",
        },
    ),
}
AGENT_SECTIONS = (
    "Responsibilities by sub-stage",
    "Inputs",
    "Outputs (exact paths)",
    "Rules",
    "Quality checks before you report",
    "Report back",
    "Handoff",
)


def _meta(path: Path):
    from scripts.plugin_health import parse_frontmatter

    meta, body, error = parse_frontmatter(path.read_text(encoding="utf-8"))
    assert error is None, error
    return meta, body


# ------------------------------------------------------------------ command


def test_command_frontmatter():
    meta, _ = _meta(FOLDER / "SKILL.md")
    assert set(meta) <= chk.COMMAND_KEYS
    assert meta["name"] == "arch"
    assert str(meta["description"]).startswith("Use when the user runs /npu:arch")
    assert str(meta["disable-model-invocation"]).lower() == "true"
    assert meta["argument-hint"] == "[--sweep] [focus or notes]"


def test_command_passes_the_plugin_health_skill_check():
    from scripts.plugin_health import _skill_findings

    assert [f.message for f in _skill_findings(FOLDER)] == []


def test_command_allowed_tools():
    meta, _ = _meta(FOLDER / "SKILL.md")
    allowed = str(meta["allowed-tools"])
    for needle in (
        "Bash(npu-state show *)",
        "Bash(npu-state begin *)",
        "Bash(npu-state end *)",
        "Bash(npu-perf *)",
        "Bash(npu-trace validate *)",
        "Bash(npu-trace allocation*)",
        "Bash(npu-trace evidence *)",
        "Bash(npu-gate check *)",
        *(f"mcp__plugin_npu_perfmodel__{tool}" for tool in PERF_TOOLS),
    ):
        assert needle in allowed, needle
    assert "npu-gate record" not in allowed and "npu-state eco" not in allowed


def test_command_allows_pinning_sources_and_the_selection_script():
    """A host without subagents runs steps 3.1 and 3.3 itself (Phase 2 findings)."""
    meta, _ = _meta(FOLDER / "SKILL.md")
    allowed = str(meta["allowed-tools"])
    for needle in (
        "Bash(npu-source fetch *)",
        "Bash(npu-source add *)",
        "Bash(npu-source find *)",
        "Bash(npu-source text *)",
        "Bash(npu-lint *)",
        "Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/architecture-selection/scripts/"
        "selection_matrix.py *)",
        "mcp__plugin_npu_sources__fetch",
    ):
        assert needle in allowed, needle


def test_command_describes_the_pilot_point_exact_targets_and_coverage():
    for needle in (
        "`Pilot`",
        "perf/arch-pilot.toml",
        "perf/kpis-pilot.toml",
        "`= X`",
        "Numerics row",
        "ISA row",
        "per-point",
        "where the source pack was downloaded",
    ):
        assert needle in TEXT, needle


def test_command_sections_in_order():
    headings = [h for h in chk.level2(TEXT) if h in chk.SECTION_ORDER]
    assert headings == list(chk.SECTION_ORDER)
    assert len(TEXT.splitlines()) < 500


def test_command_shows_state_and_begins_s4():
    assert "!`npu-state show" in TEXT
    assert "npu-state begin S4 --command /npu:arch" in TEXT
    assert "G2" in TEXT and "npu-state end" in TEXT and "/npu:gate G3" in TEXT


@pytest.mark.parametrize("path", OUTPUTS)
def test_command_lists_every_s4_output(path):
    assert path in "\n".join(chk.section(TEXT, "Outputs")), path


def test_command_delegates_research_first_then_workloads_selection_and_proof():
    order = [
        'subagent_type: "npu:architecture-researcher"',
        "**Workloads — `npu:performance-modeler`.**",
        "**Candidates and selection — `npu:chief-architect`",
        "**`npu:ml-numerics-engineer`.**",
        "**`npu:compiler-engineer`.**",
        "**`npu:chief-architect`.** Brief: write `architecture-spec.md`",
        "**`npu:performance-modeler`.** Brief: write `perf/kpis.toml`",
        "**Allocation — `npu:chief-architect`.**",
    ]
    positions = [TEXT.index(item) for item in order]
    assert positions == sorted(positions)


def test_command_validates_with_every_check():
    procedure = TEXT[TEXT.index("## Procedure") : TEXT.index("## Quality checks")]
    for command in (
        "npu-source check",
        "npu-perf check",
        "npu-trace allocation --write",
        "npu-gate check G3",
        "npu-perf golden",
        "selection_matrix.py totals --write",
    ):
        assert command in procedure, command
    validate = next(
        line
        for line in procedure.splitlines()
        if line.strip().startswith("npu-trace validate docs/")
    )
    for path in OUTPUTS[:10]:
        assert path in validate, path


def test_command_explains_sweep_and_the_g3_freeze():
    assert "With `--sweep`" in TEXT
    for frozen in ("docs/architecture-and-plan/architecture/**", "`perf/**`", "`model/**`"):
        assert frozen in TEXT, frozen


def test_command_references_exist():
    for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", TEXT):
        assert (chk.REPO / rel).exists(), rel


# ------------------------------------------------------------------- agents


@pytest.mark.parametrize("name", sorted(AGENT_SPECS))
def test_agent_frontmatter_matches_the_contract(name):
    meta, _ = _meta(chk.AGENTS / f"{name}.md")
    model, skills = AGENT_SPECS[name]
    assert meta["name"] == name and meta["model"] == model
    assert set(meta["skills"]) == skills
    assert str(meta["description"]).strip()
    for skill in skills:
        assert (chk.SKILLS / skill / "SKILL.md").is_file(), skill
    assert not {"hooks", "mcpServers", "permissionMode"} & set(meta)


@pytest.mark.parametrize("name", sorted(AGENT_SPECS))
def test_agent_sections_and_guard_rules(name):
    _, body = _meta(chk.AGENTS / f"{name}.md")
    headings = [line[3:].strip() for line in body.splitlines() if line.startswith("## ")]
    assert headings == list(AGENT_SECTIONS)
    assert "npu-gate record" in body and "Never" in body
    assert "Not built yet" not in body


def test_chief_architect_leads_s4_and_owns_selection_and_spec():
    _, body = _meta(chk.AGENTS / "chief-architect.md")
    for needle in (
        "architecture-selection.md",
        "architecture-spec.md",
        "npu-trace allocation --write",
        "npu-gate check G3",
        "phase2-contract.md",
        "You lead S4",
    ):
        assert needle in body, needle


def test_performance_modeler_never_changes_a_target():
    _, body = _meta(chk.AGENTS / "performance-modeler.md")
    assert "Never loosen a target" in body and "npu-perf import" in body


def test_every_perfmodel_tool_named_exists():
    from npu_harness import mcp_perf

    names = set(mcp_perf.TOOLS)
    pattern = re.compile(r"mcp__plugin_npu_perfmodel__([a-z_]+)")
    files = [
        *(chk.SKILLS / name / "SKILL.md" for name in ("arch", *_s4_skill_names())),
        *(chk.AGENTS / f"{name}.md" for name in AGENT_SPECS),
    ]
    named = {m for path in files for m in pattern.findall(path.read_text(encoding="utf-8"))}
    assert named and named <= set(PERF_TOOLS) and named <= names, named - names


def _s4_skill_names() -> tuple[str, ...]:
    return (
        "architecture-research",
        "architecture-selection",
        "transformer-workload-analysis",
        "roofline-analysis",
        "design-space-exploration",
        "dataflow-and-array-sizing",
        "memory-hierarchy-sizing",
        "npu-isa-design",
        "noc-and-interconnect",
        "architecture-spec-writer",
    )
