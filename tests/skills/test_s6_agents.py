"""Conformance tests for the Phase 3 subagents (phase3-contract §8; Phase 1 §8)."""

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

#: Contract §8 (with the earlier phases' skills kept): name -> (model, skills, paths, commands).
EXPECTED: dict[str, tuple[str, list[str], list[str], list[str]]] = {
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
            "docs/design/rtl-design.md",
            "docs/design/tile-integration.md",
            "docs/design/cdc-review.md",
            "docs/design/waivers.md",
            "constraints/sdc/<target>.sdc",
            "eda/config.toml",
            "pilot/tt/",
            "rtl/<block>/",
        ],
        ["/soc:rtl"],
    ),
    "dv-engineer": (
        "sonnet",
        ["verification-plan", "cocotb-testbench", "bit-exact-compare", "regression-triage"],
        [
            "docs/verification/verification-status.md",
            "tb/<block>/Makefile",
            "tb/<block>/test_*.py",
            "pilot/tt/test/",
        ],
        ["/soc:verify", "/soc:rtl"],
    ),
    "formal-engineer": (
        "sonnet",
        ["formal-sva"],
        ["formal/<name>.sby", "docs/verification/verification-status.md"],
        ["/soc:verify"],
    ),
    "dft-engineer": (
        "sonnet",
        ["dft-architecture", "dft-implementation"],
        ["docs/design/dft-implementation.md"],
        ["/soc:dft"],
    ),
    "security-architect": (
        "opus",
        ["dft-implementation", "register-map", "risk-register", "decision-record"],
        ["docs/design/rtl-design.md", "docs/design/dft-implementation.md"],
        ["/soc:rtl", "/soc:dft"],
    ),
    "physical-design-engineer": (
        "sonnet",
        ["physical-design-plan", "synthesis-check"],
        ["eda/runs/RUN-<10 hex>.json", "docs/design/rtl-design.md"],
        ["/soc:rtl"],
    ),
    "compiler-engineer": (
        "sonnet",
        ["npu-isa-design", "register-map"],
        ["rtl/regs/gen/", "pilot/tt/src/"],
        ["/soc:rtl"],
    ),
    "chief-architect": (
        "opus",
        [
            "ppa-budget",
            "target-spec-sheet",
            "decision-record",
            "architecture-selection",
            "architecture-spec-writer",
            "noc-and-interconnect",
            "waiver-management",
        ],
        ["docs/design/rtl-design.md", "docs/design/waivers.md"],
        ["/soc:rtl"],
    ),
}
SECTIONS = (
    "Responsibilities by sub-stage",
    "Inputs",
    "Outputs (exact paths)",
    "Rules",
    "Quality checks before you report",
    "Report back",
    "Handoff",
)
ALLOWED = {"name", "description", "model", "skills", "tools", "memory"}
#: Skills another Phase 3 worktree creates (contract §9); they exist after the merge.
OTHER_WORKTREE = {"tiny-tapeout-tile"}


def _meta(name: str):
    from scripts.plugin_health import parse_frontmatter

    meta, body, error = parse_frontmatter((chk.AGENTS / f"{name}.md").read_text(encoding="utf-8"))
    assert error is None, error
    return meta, body


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_frontmatter_matches_the_contract(name):
    meta, _ = _meta(name)
    model, skills, _, commands = EXPECTED[name]
    assert set(meta) <= ALLOWED
    assert meta["name"] == name and meta["model"] == model
    assert meta["skills"] == skills
    description = str(meta["description"])
    for command in commands:
        assert command in description, command
    assert not {"hooks", "mcpServers", "permissionMode"} & set(meta)


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_preloaded_skills_exist(name):
    _, skills, _, _ = EXPECTED[name]
    missing = [s for s in skills if not (chk.SKILLS / s / "SKILL.md").is_file()]
    if set(missing) and set(missing) <= OTHER_WORKTREE:
        pytest.skip(f"{missing} come from the npu-eda worktree (contract §9)")
    assert missing == []


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_sections_rules_and_contract(name):
    _, body = _meta(name)
    headings = [line[3:].strip() for line in body.splitlines() if line.startswith("## ")]
    assert headings == list(SECTIONS)
    for needle in (
        "npu-gate record",
        "Never",
        "[S#]",
        "[A#]",
        "npu-state show --json",
        "npu-gate check G5",
        chk.CONTRACT,
    ):
        assert needle in body, needle


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_outputs_name_the_exact_paths(name):
    _, body = _meta(name)
    outputs = body.split("## Outputs (exact paths)", 1)[1].split("\n## ", 1)[0]
    for path in EXPECTED[name][2]:
        assert path in outputs, path


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_stage_three_rows_are_built(name):
    _, body = _meta(name)
    table = body.split("## Responsibilities by sub-stage", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in table.splitlines() if re.match(r"\| S[678]\b", line)]
    assert rows, "a row for S6, S7 or S8"
    assert not any("not built yet" in row.lower() for row in rows), rows


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_cli_calls_are_contract_commands(name):
    _, body = _meta(name)
    assert chk.eda_problems(body) == [] and chk.run_kind_problems(body) == []


def test_formal_engineer_writes_properties_not_rtl():
    _, body = _meta("formal-engineer")
    for needle in ("sby -f", "`formal`", "Never change the RTL", "VP-", "TEST-"):
        assert needle in body, needle


def test_security_architect_is_advisory_and_reviews_the_three_areas():
    meta, body = _meta("security-architect")
    for needle in ("debug lock", "key storage", "test-mode lockout", "advisory", "REQ-SEC-"):
        assert needle in body, needle
    assert "advisory" in str(meta["description"])


def test_rtl_designer_owns_the_waivers_but_never_approves_its_own():
    _, body = _meta("rtl-designer")
    assert "Approver" in body and "never the Owner" in body


def test_chief_architect_is_accountable_for_s6_and_signs_rtl():
    _, body = _meta("chief-architect")
    for needle in ("S6", "covering `rtl`", "Approver", "`Deferred`", "phase3-contract.md"):
        assert needle in body, needle
