"""The G5 checklist of the gate-review skill and the gate reviewer (Phase 3 contract §6, §8)."""

from __future__ import annotations

import re
import tomllib

from tests.conftest import PLUGIN_ROOT

CHECKLISTS = (PLUGIN_ROOT / "skills/gate-review/references/checklists.md").read_text("utf-8")
CONTRACT = (PLUGIN_ROOT / "docs/dev/phase3-contract.md").read_text("utf-8")


def g5_section() -> str:
    match = re.search(r"^## G5 RTL freeze[^\n]*\n(.*?)(?=^## |\Z)", CHECKLISTS, re.M | re.S)
    assert match
    return match.group(1)


def test_every_g5_check_is_an_automated_item_in_order():
    config = tomllib.loads((PLUGIN_ROOT / "config/gates.toml").read_text("utf-8"))["G5"]
    automated = re.findall(r"^\| G5-A(\d+) `([a-z_]+)` \| automated", g5_section(), re.M)
    assert [name for _, name in automated] == config["checks"]
    assert [int(n) for n, _ in automated] == list(range(1, len(config["checks"]) + 1))
    row = next(line for line in CONTRACT.splitlines() if line.startswith("| G5 "))
    assert re.findall(r"`([a-z_]+)`", row.split("|")[5]) == config["checks"]


def test_g5_human_items_cover_what_checks_cannot_see():
    body = g5_section()
    required = re.findall(r"^\| G5-H\d+ ([^|]+) \| required", body, re.M)
    for topic in (
        "RTL quality",
        "Verification depth",
        "CDC structures",
        "SDC exceptions",
        "DFT access security",
        "Tile pinout sense",
        "Waiver justification",
        "Change control configured",
        "Formal results recorded",
    ):
        assert topic in required, topic
    assert "tile_area_headroom_pct" in body and "security-architect" in body


def test_g5_header_names_the_freeze_and_g4_freezes_only_the_systemrdl():
    assert "## G5 RTL freeze (closes S8, next S9, freeze: `rtl/**`" in CHECKLISTS
    assert "`constraints/upf/**`, `rtl/regs/*.rdl`)" in CHECKLISTS


def test_gate_review_skill_and_reviewer_cover_g5():
    skill = (PLUGIN_ROOT / "skills/gate-review/SKILL.md").read_text("utf-8")
    assert "G5 RTL freeze" in skill.split("---\n", 2)[1]
    assert "npu-gate check G5" in skill and "npu-eda check" in skill
    assert "phase3-contract.md" in skill
    reviewer = (PLUGIN_ROOT / "agents/gate-reviewer.md").read_text("utf-8")
    assert "| G5 items |" in reviewer and "npu-eda show RUN-ID" in reviewer
    assert "DONE (PASS, rc=0)" in reviewer and "(G5-H13)" in reviewer
    assert "never `npu-eda lint`, `sim`, `synth`, `dftcheck`" in reviewer
    assert len(skill.splitlines()) < 500
