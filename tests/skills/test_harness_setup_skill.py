"""Behavioural tests for the harness-setup templates (examples-findings E10, C12, I14, I13, A12).

Phase 2 findings: the ``.gitignore`` template must not hide the ``perf/runs/``
run records that G3 reads, every example carries the same lines, and projects
made before 0.5.0 get a migration note.
"""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
DIR = REPO / "skills" / "harness-setup"
SKILL = (DIR / "SKILL.md").read_text(encoding="utf-8")
CLAUDE = (DIR / "templates" / "CLAUDE.md").read_text(encoding="utf-8")
WORKFLOW = (DIR / "templates" / "npu-product-research.yaml").read_text(encoding="utf-8")
GITIGNORE = (DIR / "templates" / "gitignore").read_text(encoding="utf-8")
EXAMPLES = sorted(p for p in (REPO / "examples").iterdir() if (p / ".npu").is_dir())

#: Paths a project commits: the G3 and G5 run records above all.
KEPT = (
    "perf/runs/RUN-0123456789.json",
    "eda/runs/RUN-0123456789.json",
    "perf/model.toml",
    "perf/arch-pilot.toml",
    "model/npu_golden/gemm.py",
    "model/vectors/manifest.toml",
    "constraints/upf/top.upf",
    "rtl/regs/ctrl.rdl",
    "docs/architecture-and-plan/architecture/design-space.md",
    "docs/research/sources/sources.toml",
    ".npu/state.json",
    ".npu/gates/G3.json",
    "CLAUDE.md",
)
#: Paths that never belong in the repository.
IGNORED = (
    "runs/sim-0001/out.log",
    "wave.vcd",
    "model/__pycache__/x.cpython-313.pyc",
    "model/tests/__pycache__/test_gemm.cpython-313.pyc",
    "model/.pytest_cache/v/cache",
    ".pytest_cache/v/cache",
    ".hypothesis/examples/x",
    ".ruff_cache/0.1/x",
    ".npu/logs/session.log",
    ".npu/compact/snapshot.json",
    ".npu-plugin/README.md",
    ".claude/settings.local.json",
    "docs/research/sources/nvdla-primer.pdf",
    "docs/research/sources/nvdla-primer.txt",
    "pdk/sky130A/libs.ref/x.lib",
    "foundry.nda.pdf",
)
#: Stage-3 files a project commits: sources, benches, formal sources and the G5 run records.
STAGE3_KEPT = (
    "eda/config.toml",
    "eda/runs/RUN-0123456789.json",
    "rtl/gemm/gemm_core.sv",
    "rtl/regs/gen/ctrl_regs.sv",
    "pilot/tt/info.yaml",
    "pilot/tt/src/tt_um_acme_npu.v",
    "pilot/tt/test/Makefile",
    "pilot/tt/test/test_gemm.py",
    "pilot/tt/test/tb.v",
    "tb/gemm/Makefile",
    "tb/gemm/test_gemm_core.py",
    "constraints/sdc/pilot.sdc",
    "formal/mac_lane.sby",
    "formal/mac_lane_formal.sv",
    "formal/props/mac_lane_props.sv",
    "docs/verification/verification-status.md",
)
#: Stage-3 work output (phase 3 contract §6, Snapshot): no gate check reads it.
STAGE3_IGNORED = (
    "pilot/tt/test/sim_build/sim.vvp",
    "tb/gemm/sim_build/Vtop.cpp",
    "pilot/tt/test/results.xml",
    "tb/gemm/results.xml",
    "pilot/tt/test/tb.fst",
    "tb/gemm/dump.vcd",
    "formal/mac_lane_prove/logfile.txt",
    "formal/mac_lane_prove/engine_0/trace.vcd",
    "formal/mac_lane_cover/src/mac_lane_formal.sv",
)


def _ignored(root: Path, ignore_text: str, paths: tuple[str, ...]) -> set[str]:
    """Return the paths ``git check-ignore`` ignores under a ``.gitignore`` with that text."""
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / ".gitignore").write_text(ignore_text, encoding="utf-8")
    result = subprocess.run(
        ["git", "-C", str(root), "check-ignore", "--no-index", "--stdin"],
        input="\n".join(paths) + "\n",
        capture_output=True,
        text=True,
        check=False,
    )
    return set(result.stdout.split())


needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")


@needs_git
def test_gitignore_keeps_run_records_and_project_files(tmp_path):
    assert _ignored(tmp_path, GITIGNORE, KEPT) == set()


@needs_git
def test_gitignore_keeps_caches_logs_and_source_files_out(tmp_path):
    assert _ignored(tmp_path, GITIGNORE, IGNORED) == set(IGNORED)


@needs_git
def test_gitignore_appended_after_an_old_unanchored_runs_line_keeps_run_records(tmp_path):
    """A project .gitignore that already ignores ``runs/`` gets the run records back."""
    ignored = _ignored(tmp_path, "runs/\n*.log\n" + GITIGNORE, KEPT)
    assert ignored == set()


@needs_git
def test_an_unanchored_runs_line_alone_hides_both_run_stores(tmp_path):
    """Why the template needs both ``!`` lines: the old line ignores every ``runs/`` folder."""
    stores = ("perf/runs/RUN-0123456789.json", "eda/runs/RUN-0123456789.json")
    assert _ignored(tmp_path, "runs/\n", stores) == set(stores)


@needs_git
def test_gitignore_keeps_stage3_sources_and_ignores_their_work_output(tmp_path):
    """Simulation and formal output stays out; RTL, benches, formal sources and runs stay in."""
    paths = STAGE3_KEPT + STAGE3_IGNORED
    assert _ignored(tmp_path, GITIGNORE, paths) == set(STAGE3_IGNORED)


def test_gitignore_names_the_simulation_and_formal_work_output():
    lines = GITIGNORE.splitlines()
    block = ("sim_build/", "results.xml", "*.fst", "*.vcd", "formal/*_*/")
    start = lines.index(block[0])
    assert tuple(lines[start : start + len(block)]) == block
    assert all(lines.count(line) == 1 for line in block)
    index, comments = start, []
    while index > 0 and lines[index - 1].startswith("#"):
        index -= 1
        comments.append(lines[index].lower())
    assert "simulation and formal work output" in "\n".join(comments)


def test_gitignore_anchors_runs_and_says_why():
    lines = GITIGNORE.splitlines()
    assert "/runs/" in lines and "runs/" not in lines
    index = lines.index("/runs/")
    # Both run stores are re-included right after the anchored line, perf first.
    assert lines[index + 1 : index + 3] == ["!perf/runs/", "!eda/runs/"]
    assert lines.count("!perf/runs/") == 1 and lines.count("!eda/runs/") == 1
    comments = []
    while index > 0 and lines[index - 1].startswith("#"):
        index -= 1
        comments.append(lines[index])
    above = "\n".join(comments)  # the comment above the line explains both stores
    assert "perf/runs/" in above and "eda/runs/" in above
    assert "G3" in above and "G5" in above


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: p.name)
def test_every_example_gitignore_equals_the_template(example):
    assert (example / ".gitignore").read_text(encoding="utf-8") == GITIGNORE


def test_skill_explains_the_migration_of_projects_made_before_0_5_0():
    note = SKILL.split("### Projects made before 0.5.0", 1)[1].split("\n## ", 1)[0]
    for needle in (
        "CLAUDE.md",
        "AGENTS.md",
        ".gitignore",
        "/runs/",
        "!perf/runs/",
        "!eda/runs/",
        "`AP`",
        "/npu:arch",
        "/npu:uarch",
        "perf/runs/",
        "model/",
        "G3",
        "G4",
        "`npu-perf` and `npu-lint`",
    ):
        assert needle in note, needle
    advice = SKILL.split("**Advise on `.gitignore`.**", 1)[1].split("\n7. ", 1)[0]
    assert "unanchored" in advice
    assert "`!perf/runs/` and `!eda/runs/`" in advice
    record = "RUN-0123456789.json"
    assert f"git check-ignore -v perf/runs/{record} eda/runs/{record}" in advice
    stage3 = SKILL.split("### Projects made before main stage 3 was built", 1)[1]
    assert "!eda/runs/" in stage3.split("\n## ", 1)[0]


@pytest.mark.parametrize("example", EXAMPLES, ids=lambda p: p.name)
def test_example_instructions_describe_stage_two(example):
    """The examples' CLAUDE.md and AGENTS.md describe S4 and S5, not 'not built yet'."""
    claude = (example / "CLAUDE.md").read_text(encoding="utf-8")
    agents = (example / "AGENTS.md").read_text(encoding="utf-8")
    assert "not built yet (Phase 2+)" not in claude
    for needle in (
        "| S4 Architecture and performance model (research-led) | `/npu:arch` |",
        "| S5 Micro-architecture | `/npu:uarch` |",
        "`/npu:arch-research",
        "`AP` for `docs/architecture-and-plan/`",
        "perf/runs/RUN-<10 hex>.json",
        "model/vectors/manifest.toml",
        "constraints/upf/top.upf",
        "G3 freezes",
        "G4 freezes",
        "`RUN-`",
        "npu-perf check",
    ):
        assert needle in claude, (example.name, needle)
    assert "{{" not in claude and "{{" not in agents
    assert "`npu-perf` and `npu-lint`" in agents and "-AP-<FILE>" in agents
    assert "npu-perf check" in agents


#: Examples whose instruction files another branch migrates (remove once that branch is merged).
STAGE3_PENDING = {"secure-iot-mcu"}
STAGES_HEADING = "## Stages and commands"


def _stage3_examples():
    """Every example; the ones still to be migrated may fail (their folder is owned elsewhere)."""
    pending = pytest.mark.xfail(strict=False, reason="migrated by the branch that owns the folder")
    return [
        pytest.param(p, id=p.name, marks=[pending] if p.name in STAGE3_PENDING else [])
        for p in EXAMPLES
    ]


def _setting(claude: str, name: str) -> list[str]:
    """Return the cells of one Project-settings row of a project's CLAUDE.md."""
    block = claude.split("## Project settings", 1)[1].split("\n## ", 1)[0]
    row = next(line for line in block.splitlines() if line.startswith(f"| {name} |"))
    return [cell.strip() for cell in row.strip("|").split("|")]


def _filled(template: str, example: Path, claude: str) -> str:
    """Fill a template's placeholders with the example's own settings."""
    values = {
        "{{PROJECT}}": example.name,
        "{{KIND}}": _setting(claude, "Product kind")[1],
        "{{DOC_PREFIX}}": _setting(claude, "Document ID prefix")[1],
        "{{TRACKER}}": claude.split("## Tracker\n\n", 1)[1].split("\n", 1)[0],
    }
    for placeholder, value in values.items():
        template = template.replace(placeholder, value)
    return template


@pytest.mark.parametrize("example", _stage3_examples())
def test_example_instructions_follow_the_templates_for_stage_three(example):
    """Migrated as the skill's stage-3 note says: S6 to S8, G5 and the current G4 freeze.

    From "Stages and commands" onward a project's CLAUDE.md is the filled
    template (its own content sits above), and its AGENTS.md is the filled
    template.
    """
    claude = (example / "CLAUDE.md").read_text(encoding="utf-8")
    agents = (example / "AGENTS.md").read_text(encoding="utf-8")
    for stale in ("not built yet (Phase 3+)", "| S6 onward |", "in main stages 1 and 2;"):
        assert stale not in claude, (example.name, stale)
    assert "`constraints/upf/**` and `rtl/regs/*.rdl`" in claude  # the G4 freeze of 0.7.0
    assert "G4 freezes `docs/architecture-and-plan/**` and `constraints/upf/**`." not in claude
    want = _filled(CLAUDE, example, claude)
    assert STAGES_HEADING + claude.split(STAGES_HEADING, 1)[1] == (
        STAGES_HEADING + want.split(STAGES_HEADING, 1)[1]
    )
    assert _setting(claude, "Flow")[2] == _setting(CLAUDE, "Flow")[2]
    assert agents == _filled(AGENTS_TEMPLATE.read_text(encoding="utf-8"), example, claude)
    assert "{{" not in claude and "{{" not in agents


def test_skill_stage_three_migration_note_lists_what_the_examples_received():
    note = SKILL.split("### Projects made before main stage 3 was built", 1)[1].split("\n## ", 1)[0]
    for needle in (
        "| S6 onward |",
        "/npu:rtl",
        "/npu:verify",
        "/npu:dft",
        "/npu:stage 3",
        "`DE` and `VE`",
        "`IP-NNN`, `WAIV-NNN`, `TEST-NNN`",
        "G5 freeze line",
        "`rtl/regs/*.rdl`",
        "working rule 7",
        "Flow row",
        "`npu-eda doctor`",
        "`npu-eda check`",
        "-DE-<FILE>",
    ):
        assert needle in note, needle


def test_workflow_comment_says_a_nested_workflow_never_runs():
    comment = "\n".join(line for line in WORKFLOW.splitlines() if line.startswith("#"))
    assert "examples/<name>/.github" in comment
    assert "never runs" in comment
    assert "ci.yaml" in comment


def settings_rows():
    block = CLAUDE.split("## Project settings", 1)[1].split("\n## ", 1)[0]
    return {
        line.split("|")[1].strip(): line for line in block.splitlines() if line.startswith("| ")
    }


def test_settings_table_has_the_document_prefix_and_fixed_settings_rows():
    rows = settings_rows()
    assert "{{DOC_PREFIX}}" in rows["Document ID prefix"]
    assert "{{FIXED_SETTINGS}}" in rows["Preset or owner-fixed settings"]
    table = SKILL.split("| Placeholder | Value |", 1)[1].split("\n\n", 1)[0]
    assert "`{{FIXED_SETTINGS}}`" in table


def test_every_placeholder_in_the_template_is_explained_in_the_skill():
    placeholders = set(re.findall(r"\{\{[A-Z_]+\}\}", CLAUDE))
    table = SKILL.split("| Placeholder | Value |", 1)[1].split("\n\n", 1)[0]
    missing = sorted(p for p in placeholders if p not in table)
    assert not missing, missing


def test_gate_and_evidence_rules_match_the_gate_skill():
    assert "npu-gate approve-docs" in CLAUDE
    assert "docs({{PROJECT}}): approve for G<n>" in CLAUDE
    assert "chore({{PROJECT}}): record G<n>" in CLAUDE
    assert "docs(product-research): approve" not in CLAUDE
    evidence = CLAUDE.split("## Evidence rules", 1)[1].split("\n## ", 1)[0]
    assert "one tag" in evidence.lower() and "row" in evidence
    assert "not by version" in evidence
    assert "npu-trace evidence" in evidence


def test_git_check_accepts_a_nested_project():
    step = SKILL.split("**Check git.**", 1)[1].split("\n8. ", 1)[0]
    assert "--is-inside-work-tree" in step
    assert "limited to the project path" in step


AGENTS_TEMPLATE = DIR / "templates" / "AGENTS.md"


def test_agents_template_points_other_tools_at_claude_md():
    """Codex, Cursor and Antigravity read AGENTS.md; it defers to CLAUDE.md for the details."""
    text = AGENTS_TEMPLATE.read_text(encoding="utf-8")
    assert "CLAUDE.md" in text
    for tool in ("Codex", "Cursor", "Antigravity"):
        assert tool in text
    for rule in (".npu/", "config/gates.toml", "frozen", "npu-gate record", "eco open"):
        assert rule in text


def test_agents_template_placeholders_are_explained_in_the_skill():
    """Every placeholder the AGENTS.md template uses is filled by the skill's table."""
    text = AGENTS_TEMPLATE.read_text(encoding="utf-8")
    placeholders = set(re.findall(r"\{\{[A-Z_]+\}\}", text))
    assert placeholders
    table = SKILL.split("| Placeholder | Value |", 1)[1].split("\n\n", 1)[0]
    assert sorted(p for p in placeholders if p not in table) == []


def test_skill_writes_agents_md_and_no_longer_calls_it_out_of_scope():
    """AGENTS.md is an output with its own step, and the old pitfall is gone."""
    outputs = SKILL.split("## Outputs", 1)[1].split("\n## ", 1)[0]
    assert "| `AGENTS.md` |" in outputs
    assert "templates/AGENTS.md" in SKILL
    assert "Creating `AGENTS.md`" not in SKILL
    assert "grep -n '{{' CLAUDE.md AGENTS.md" in SKILL
