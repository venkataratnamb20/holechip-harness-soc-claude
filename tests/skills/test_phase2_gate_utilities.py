"""Main stage 2 in the gate, utility and setup skills, agents and rules (contract §6, §9)."""

from __future__ import annotations

import re
import tomllib

import pytest
import yaml

from tests.conftest import PLUGIN_ROOT

SKILLS = PLUGIN_ROOT / "skills"
CONTRACT = (PLUGIN_ROOT / "docs" / "dev" / "phase2-contract.md").read_text(encoding="utf-8")
CHECKLISTS = (SKILLS / "gate-review" / "references" / "checklists.md").read_text(encoding="utf-8")


def read(rel: str) -> str:
    return (PLUGIN_ROOT / rel).read_text(encoding="utf-8")


def section(text: str, prefix: str) -> str:
    """Body of the level-2 section whose title starts with ``prefix``."""
    match = re.search(rf"^## {re.escape(prefix)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    assert match, prefix
    return match.group(1)


def contract_checks(gate: str) -> tuple[str, ...]:
    """Check IDs of a gate from the contract's §6 table."""
    row = next(line for line in CONTRACT.splitlines() if line.startswith(f"| {gate} "))
    return tuple(re.findall(r"`([a-z_]+)`", row.split("|")[5]))


def config_checks(gate: str) -> tuple[str, ...]:
    data = tomllib.loads(read("config/gates.toml"))
    return tuple(data[gate]["checks"])


@pytest.mark.parametrize(("gate", "title"), [("G3", "G3 Architecture review"), ("G4", "G4 Micro")])
def test_every_g3_and_g4_check_is_an_automated_checklist_item(gate, title):
    body = section(CHECKLISTS, title)
    wanted = set(contract_checks(gate)) | set(config_checks(gate))
    assert len(contract_checks(gate)) >= 14
    automated = set(re.findall(rf"^\| {gate}-A\d+ `([a-z_]+)` \| automated", body, re.M))
    assert wanted <= automated, sorted(wanted - automated)


def test_g3_research_and_selection_items():
    body = section(CHECKLISTS, "G3 Architecture review")
    for needle in (
        "`sota_survey_valid`",
        "`selection_valid`",
        "State of the art covered",
        "open-source",
        "commercial",
        "dated on or before `as_of`",
        "genuinely different",
        "`REQ-` IDs",
        "priorities",
        "runner-up",
        "Change control",
        "kpi_margin_pct",
        "golden",
    ):
        assert needle in body, needle
    required = re.findall(r"^\| G3-H\d+ [^|]+\| required", body, re.M)
    assert len(required) >= 12


def test_g4_items():
    body = section(CHECKLISTS, "G4 Micro")
    for needle in ("Ports frozen", "Registers reviewed for firmware", "CDC", "power-state", "tile"):
        assert needle in body, needle


def test_checklists_title_and_freeze_globs():
    assert CHECKLISTS.startswith("# Gate checklists: G0 to G4\n")
    assert (
        "freeze: `docs/architecture-and-plan/architecture/**`, `perf/**`, `model/**`" in CHECKLISTS
    )
    assert "freeze: `docs/architecture-and-plan/**`, `constraints/upf/**`" in CHECKLISTS


def test_gate_and_gate_review_accept_g3_and_g4():
    gate = read("skills/gate/SKILL.md")
    front = yaml.safe_load(gate.split("---\n", 2)[1])
    assert "G3|G4" in front["argument-hint"]
    assert "G5 or later" in gate and "G3 or later" not in gate
    assert "`/npu:uarch`" in gate and "`/npu:arch`" in gate
    assert "`model/**`" in gate and "`constraints/upf/**`" in gate
    review = read("skills/gate-review/SKILL.md")
    assert "G4 Micro-architecture review" in review.split("---\n", 2)[1]
    assert "`G0` to `G4`" in review


@pytest.mark.parametrize("name", ["gate", "stage", "next", "status", "review", "doctor"])
def test_allowed_tools_name_existing_clis(name):
    front = yaml.safe_load(read(f"skills/{name}/SKILL.md").split("---\n", 2)[1])
    clis = set(re.findall(r"Bash\((npu-[a-z]+)", front["allowed-tools"]))
    missing = [cli for cli in clis if not (PLUGIN_ROOT / "scripts" / "cli" / cli).is_file()]
    # launchers written by other work streams: the performance engine, and the npu-eda
    # worktree of Phase 3 (phase3-contract §1)
    known_later = {"npu-perf", "npu-eda"}
    assert set(missing) <= known_later, missing


def test_stage_runs_main_stage_two():
    text = read("skills/stage/SKILL.md")
    assert "| 2 Architecture and plan | S4 (G3), S5 (G4) | built |" in text
    assert "skills/arch/SKILL.md" in text and "skills/uarch/SKILL.md" in text
    assert "Main stage 2:" in text and "stop at G3" in text and "stop at G4" in text


def test_next_and_status_cover_s4_s5_and_arch_research():
    nxt, status = read("skills/next/SKILL.md"), read("skills/status/SKILL.md")
    for text in (nxt, status):
        assert "/npu:arch-research" in text
    for needle in ("`/npu:arch`", "`/npu:uarch`", "`/npu:gate G3`", "`/npu:gate G4`"):
        assert needle in nxt, needle
    assert "G0–G5" in status and "npu-perf runs" in status  # Phase 3 adds G5


def test_claude_md_template_covers_stage_two():
    text = read("skills/harness-setup/templates/CLAUDE.md")
    for needle in (
        "| S4 Architecture and performance model (research-led) | `/npu:arch` |",
        "| S5 Micro-architecture | `/npu:uarch` |",
        "`/npu:arch-research",
        "docs/architecture-and-plan/architecture/sota-survey.md",
        "docs/architecture-and-plan/architecture/architecture-selection.md",
        "perf/runs/RUN-<10 hex>.json",
        "model/vectors/manifest.toml",
        "constraints/upf/top.upf",
        "`AP` for `docs/architecture-and-plan/`",
        "`REF-<slug>`",
        "`CAND-NN`",
        "G3 freezes",
        "G4 freezes",
    ):
        assert needle in text, needle
    assert "not built yet (Phase 2+)" not in text


def test_workflow_gitignore_and_agents_templates():
    workflow = yaml.safe_load(read("skills/harness-setup/templates/npu-product-research.yaml"))
    runs = [step.get("run", "") for step in workflow["jobs"]["product-research"]["steps"]]
    assert any("npu-perf golden --no-record" in run for run in runs)
    assert any(run.startswith("npu-lint --project-dir") for run in runs)
    ignore = read("skills/harness-setup/templates/gitignore")
    for line in ("__pycache__/", ".pytest_cache/", ".hypothesis/", ".ruff_cache/"):
        assert line in ignore.splitlines(), line
    agents = read("skills/harness-setup/templates/AGENTS.md")
    assert "`npu-perf` and `npu-lint`" in agents and "-AP-<FILE>" in agents


def test_agents_and_rules_cover_stage_two():
    reviewer = read("agents/gate-reviewer.md")
    assert "(G0 to G4)" in reviewer and "npu-perf check" in reviewer
    assert "npu-trace allocation --write" in reviewer  # listed among the forbidden writes
    manager = read("agents/program-manager.md")
    assert "| S4–S5 |" in manager and "Before G0 to G4" in manager
    rules = read("rules/npu-harness.mdc")
    assert "`npu-perf` and `npu-lint`" in rules and "/npu:arch" in rules


S5_SCRIPTS = ("skills/register-map/scripts/regmap.py", "skills/low-power-upf/scripts/upf_draft.py")


@pytest.mark.parametrize(
    "rel",
    [
        "skills/stage/SKILL.md",
        "skills/next/SKILL.md",
        "skills/status/SKILL.md",
        "skills/gate-review/references/checklists.md",
    ],
)
def test_utilities_point_to_uarch_and_the_s5_scripts(rel):
    text = read(rel)
    assert "uarch" in text
    for script in S5_SCRIPTS:
        assert script in text, script
        assert (PLUGIN_ROOT / script).is_file(), script


def test_g4_checklist_names_the_s5_documents_and_read_only_checks():
    body = section(CHECKLISTS, "G4 Micro")
    for name in (
        "microarch-spec.md",
        "register-map.md",
        "clock-reset.md",
        "power-intent.md",
        "block-budget.md",
        "verification-plan.md",
        "dft-plan.md",
        "pd-plan.md",
        "`/npu:uarch`",
    ):
        assert name in body, name
    assert "regmap.py --check" in body and "upf_draft.py --check" in body
    assert "upf_draft.py --check" in read("agents/gate-reviewer.md")
