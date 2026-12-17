"""The Phase 3 test constants and skill set agree with phase3-contract.md itself.

The header constants of ``_s6_skill_checks`` are copied from §4; these tests
fail if the contract and the constants drift apart, and check that §8 and §9
list exactly the agents and skills this worktree builds.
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
CONTRACT = chk.contract_text()
CAPABILITY = (
    "sv-rtl-coding-standards",
    "rtl-lint",
    "waiver-management",
    "ip-integration",
    "cdc-implementation",
    "sdc-constraints",
    "cocotb-testbench",
    "bit-exact-compare",
    "formal-sva",
    "synthesis-check",
    "dft-implementation",
    "regression-triage",
    "fpga-prototyping",
)
COMMANDS = ("rtl", "verify", "dft")


def section(number: int) -> str:
    """Text of the contract's ``## <number>.`` section."""
    return CONTRACT.split(f"\n## {number}. ", 1)[1].split("\n## ", 1)[0]


@pytest.mark.parametrize("kind", chk.KINDS + ("signoff",))
def test_header_constants_are_the_contract_headers(kind):
    if kind == "signoff":
        assert "Sign-off" in section(4)
        return
    assert f"`{chk.HEADERS[kind]}`" in section(4), kind


def test_g5_checks_are_the_contract_checks():
    row = next(line for line in section(6).splitlines() if line.startswith("| G5 RTL freeze"))
    assert re.findall(r"`([a-z_]+)`", row.split("|")[5]) == list(chk.G5_CHECKS)


def test_frozen_paths_are_the_contract_paths():
    row = next(line for line in section(6).splitlines() if line.startswith("| G5 RTL freeze"))
    frozen = row.split("|")[6]
    # Freeze globs have no exclusion, so the contract spells "docs/design/**
    # except waivers.md" as the frozen documents plus the versioned folders.
    design = (
        "docs/design/rtl-design.md",
        "docs/design/tile-integration.md",
        "docs/design/cdc-review.md",
        "docs/design/dft-implementation.md",
        "docs/design/*/**",
    )
    for path in (*(p for p in chk.G5_FROZEN if p != "docs/design/**"), *design):
        assert f"`{path}`" in frozen, path
    assert "`docs/design/waivers.md`" not in frozen


def test_permissive_licences_are_the_contract_list():
    ip_rule = next(line for line in section(4).splitlines() if "**IP**" in line)
    assert re.findall(r"`([A-Za-z0-9.-]+)`", ip_rule.split("need a waiver", 1)[0])[-10:] == list(
        chk.PERMISSIVE
    )


@pytest.mark.parametrize("name", CAPABILITY + COMMANDS)
def test_every_phase3_skill_of_section_9_exists(name):
    assert f"`{name}`" in section(9), name
    assert (chk.SKILLS / name / "SKILL.md").is_file(), name


@pytest.mark.parametrize("name", CAPABILITY)
def test_section_9_table_lists_each_capability_skill_with_what_it_writes(name):
    row = next(line for line in section(9).splitlines() if line.startswith(f"| `{name}` |"))
    assert len([c for c in row.strip().strip("|").split("|")]) == 4, row


@pytest.mark.parametrize("name", ["formal-engineer", "security-architect"])
def test_new_agents_of_section_8_exist(name):
    assert f"`{name}` (new)" in section(8)
    assert (chk.AGENTS / f"{name}.md").is_file()


def test_section_8_preloaded_skills_match_the_agent_files():
    from scripts.plugin_health import parse_frontmatter

    for line in section(8).splitlines():
        match = re.match(r"\| `([a-z-]+)`(?: \((?:new|extended)\))? \| (\w+) \| ([^|]+) \|", line)
        if not match or match.group(1) == "gate-reviewer":
            continue
        name, model, listed = match.groups()
        meta, _, error = parse_frontmatter((chk.AGENTS / f"{name}.md").read_text(encoding="utf-8"))
        assert error is None, error
        assert meta["model"] == model, name
        named = [s.strip() for s in listed.split(",")]
        assert named == meta["skills"][-len(named) :] or set(named) <= set(meta["skills"]), name
