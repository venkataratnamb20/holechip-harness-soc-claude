"""Stage-3 navigation: next, stage, status, the project templates and the tool rules.

Phase 3 builds main stage 3 (S6 RTL, S7 verification starts, S8 DFT, gate G5);
the utility commands, the project ``CLAUDE.md`` and ``AGENTS.md`` templates and
the rules for other tools describe it (phase3-contract §6, §9).
"""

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


def read(rel: str) -> str:
    """Text of a plugin file."""
    return (chk.REPO / rel).read_text(encoding="utf-8")


NEXT = read("skills/next/SKILL.md")
STAGE = read("skills/stage/SKILL.md")
STATUS = read("skills/status/SKILL.md")
SETUP = read("skills/harness-setup/SKILL.md")
CLAUDE = read("skills/harness-setup/templates/CLAUDE.md")
AGENTS_MD = read("skills/harness-setup/templates/AGENTS.md")
RULES = read("rules/npu-harness.mdc")
FILES = {
    "next": NEXT,
    "stage": STAGE,
    "status": STATUS,
    "harness-setup": SETUP,
    "CLAUDE.md": CLAUDE,
    "AGENTS.md": AGENTS_MD,
    "rules": RULES,
}


def _meta(text: str):
    from scripts.plugin_health import parse_frontmatter

    meta, _, error = parse_frontmatter(text)
    assert error is None, error
    return meta


# ------------------------------------------------------------------ /soc:next


def test_next_recommends_the_stage_three_commands_in_order():
    for needle in (
        "`/soc:rtl`",
        "`/soc:verify`",
        "`/soc:dft`",
        "npu-gate check G5",
        "/soc:gate G5",
        "G5 passed",
    ):
        assert needle in NEXT, needle
    assert NEXT.index("`/soc:rtl`") < NEXT.index("`/soc:verify`") < NEXT.index("`/soc:dft`")
    assert "main stage 3 (`/soc:rtl`) is not built yet" not in NEXT


def test_next_says_what_comes_after_g5():
    row = next(line for line in NEXT.splitlines() if line.strip().startswith("| G5 passed"))
    assert "/soc:verify" in row and "G6" in row and "not built yet" in row


# ------------------------------------------------------------------ /soc:stage


def test_stage_builds_main_stage_three():
    meta = _meta(STAGE)
    description = str(meta["description"])
    assert "Main stage 3 (design)" in description and "G5" in description
    for needle in ("| 3 Design | S6 (G5), S8; S7 starts | built |", "stop at G5"):
        assert needle in STAGE, needle
    for command in ("rtl", "verify", "dft"):
        assert f"${{CLAUDE_PLUGIN_ROOT}}/skills/{command}/SKILL.md" in STAGE, command
    assert "npu-gate check G5" in STAGE
    assert "Bash(npu-eda *)" in str(meta["allowed-tools"])


def test_stage_resume_table_for_stage_three():
    table = STAGE.split("Main stage 3:", 1)[1].split("\n\n", 2)[1]
    for needle in ("G4 not passed", "G4 passed, G5 not passed", "G5 passed", "S6 (`rtl`)"):
        assert needle in table, needle
    assert "S8 (`dft`)" in table and "S7 (`verify`)" in table


# ------------------------------------------------------------------ /soc:status


@pytest.mark.parametrize(
    ("check", "owner"),
    [
        ("rtl_plan_valid", "rtl-designer"),
        ("ip_valid", "rtl-designer"),
        ("lint_clean", "rtl-designer"),
        ("waivers_valid", "rtl-designer"),
        ("cdc_reviewed", "rtl-designer"),
        ("sdc_valid", "rtl-designer"),
        ("tile_valid", "rtl-designer"),
        ("registers_implemented", "compiler-engineer"),
        ("synth_fits", "physical-design-engineer"),
        ("tests_pass", "dv-engineer"),
        ("golden_compared", "dv-engineer"),
        ("dft_rules_clean", "dft-engineer"),
        ("dft_implemented", "dft-engineer"),
    ],
)
def test_status_maps_each_g5_check_to_its_owner(check, owner):
    g5 = STATUS.split("G5:", 1)[1].split("\n", 1)[0]
    assert f"`{check}`" in g5, check
    clause = next(part for part in re.split(r";", g5) if f"`{check}`" in part)
    assert owner in clause, (check, clause)


def test_status_reads_the_eda_runs():
    meta = _meta(STATUS)
    assert "Bash(npu-eda runs *)" in str(meta["allowed-tools"])
    assert "npu-eda runs" in STATUS and "G0–G5" in STATUS


# ------------------------------------------------------------------ project templates


@pytest.mark.parametrize(
    "needle",
    [
        "| S6 RTL and IP integration | `/soc:rtl` |",
        "| S7 Functional verification (starts in stage 3, closes at G6) | `/soc:verify` |",
        "| S8 DFT | `/soc:dft` |",
        "G5 RTL freeze",
        "`/soc:stage 3`",
        "npu-eda doctor",
        "docs/design/rtl-design.md",
        "docs/verification/verification-status.md",
        "eda/runs/RUN-<10 hex>.json",
        "pilot/tt/",
        "`DE` for `docs/design/`",
        "`VE` for `docs/verification/`",
        "`IP-NNN`",
        "`WAIV-NNN`",
        "`TEST-NNN`",
        "G5 freezes",
        "npu-eda check",
    ],
)
def test_claude_template_covers_stage_three(needle):
    assert needle in CLAUDE, needle


def test_claude_template_lists_the_g5_freeze_and_what_stays_open():
    freeze = CLAUDE.split("G5 freezes", 1)[1].split("\n", 1)[0]
    for path in chk.G5_FROZEN:
        assert path in freeze, path
    for path in ("docs/design/waivers.md", "tb/**", "pilot/tt/test/**", "formal/**"):
        assert path in freeze, path
    assert "| S6 onward |" not in CLAUDE


def test_claude_template_adds_no_new_placeholder():
    """Every placeholder stays one the harness-setup skill fills."""
    table = SETUP.split("| Placeholder | Value |", 1)[1].split("\n\n", 1)[0]
    assert [p for p in set(re.findall(r"\{\{[A-Z_]+\}\}", CLAUDE)) if p not in table] == []


def test_agents_template_names_the_eda_cli_and_the_stage_three_ids():
    for needle in ("npu-eda", "-DE-<FILE>", "-VE-<FILE>", "npu-eda check", "G5"):
        assert needle in AGENTS_MD, needle


def test_harness_setup_explains_the_stage_three_folders_and_migration():
    for needle in ("/soc:rtl", "docs/design/", "pilot/tt/", "eda/"):
        assert needle in SETUP, needle
    note = SETUP.split("### Projects made before main stage 3 was built", 1)[1]
    note = note.split("\n## ", 1)[0]
    for needle in ("CLAUDE.md", "AGENTS.md", "G5", "`DE`", "`VE`", "npu-eda"):
        assert needle in note, needle


def test_rules_cover_stage_three():
    for needle in ("npu-eda", "/soc:rtl", "/soc:verify", "/soc:dft", "G5", "waivers.md"):
        assert needle in RULES, needle


# ------------------------------------------------------------------ G4 freeze, stage end


@pytest.mark.parametrize(
    "rel",
    [
        "skills/gate/SKILL.md",
        "skills/uarch/SKILL.md",
        "skills/next/SKILL.md",
        "skills/harness-setup/SKILL.md",
        "skills/harness-setup/templates/CLAUDE.md",
        "agents/rtl-designer.md",
        "rules/npu-harness.mdc",
    ],
)
def test_g4_freezes_only_the_systemrdl(rel):
    """S6 writes generated register RTL under rtl/regs/, so G4 freezes rtl/regs/*.rdl only."""
    text = read(rel)
    assert "rtl/regs/**" not in text
    assert "`rtl/regs/*.rdl`" in text


def test_phase2_contract_records_the_g4_freeze_change():
    contract = read("docs/dev/phase2-contract.md")
    row = next(
        line for line in contract.splitlines() if line.startswith("| G4 Micro-architecture review")
    )
    assert "`rtl/regs/*.rdl` (changed in 0.7.0: was `rtl/regs/**`;" in row
    assert "rtl/regs/gen/" in row  # why: S6 writes the generated register RTL there


@pytest.mark.parametrize("name", ["next", "stage", "status", "CLAUDE.md"])
def test_running_design_stages_end_by_name(name):
    """Plain `npu-state end` exits 1 while several of S6, S7, S8 run; each ends by name."""
    text = FILES[name]
    assert "Running together" in text, name
    for stage in ("S6", "S7", "S8"):
        assert f"npu-state end {stage}" in text, (name, stage)


def test_stage_and_next_describe_the_stop_hook_and_what_g5_closes():
    for text in (STAGE, NEXT):
        assert "npu-gate exit-check" in text
        assert "S7 never blocks" in text
    assert "S6 and S8 are closed" in NEXT and "S6 and S8 are closed" in CLAUDE


# ------------------------------------------------------------------ CLI names everywhere


@pytest.mark.parametrize("name", sorted(FILES))
def test_navigation_files_name_only_contract_commands(name):
    assert chk.eda_problems(FILES[name]) == []
    assert chk.run_kind_problems(FILES[name]) == []
