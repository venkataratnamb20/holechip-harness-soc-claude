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


def human_item(number: int) -> str:
    """Return the row of human-judgement item G5-H<number>."""
    rows = [line for line in g5_section().splitlines() if line.startswith(f"| G5-H{number} ")]
    assert len(rows) == 1, number
    return rows[0]


def test_g5_human_items_are_numbered_without_gaps():
    numbers = [int(n) for n in re.findall(r"^\| G5-H(\d+) ", g5_section(), re.M)]
    assert numbers == list(range(1, len(numbers) + 1))


def test_g5_asks_the_reviewer_to_compare_the_block_areas_with_the_budgets():
    """Finding P-12: G5 judges the tile; the block budgets are a required judgement."""
    row = human_item(14)
    assert row.startswith("| G5-H14 Area against the budgets | required |")
    assert (
        "Area against the S3/S5 budgets: each pilot block's synthesized area is within its "
        "block-budget leaf, or the overrun is recorded as a deviation in `rtl-design.md` with "
        "the owner's decision" in row
    )
    assert "`results.modules`" in row and "npu-eda show" in row
    rtl_design = PLUGIN_ROOT / "skills/sv-rtl-coding-standards/templates/rtl-design.md"
    template = rtl_design.read_text("utf-8")
    assert "## 6. Deviations from the micro-architecture" in template
    assert "| Item | Frozen value | As built | Decision |" in template
    for skill in ("rtl", "sv-rtl-coding-standards", "synthesis-check"):
        text = (PLUGIN_ROOT / "skills" / skill / "SKILL.md").read_text("utf-8")
        assert "Deviations from the micro-architecture" in text, skill
    rtl = (PLUGIN_ROOT / "skills/rtl/SKILL.md").read_text("utf-8")
    for word in ("budget overrun", "added pin", "`Could` requirement"):
        assert word in rtl, word


def test_g5_asks_the_reviewer_to_compare_the_tile_pinout_with_the_frozen_pin_map():
    """A tile contradicted its G2-frozen pin map and G5 passed: no check reads that prose table."""
    row = human_item(15)
    assert row.startswith("| G5-H15 Tile pinout against the frozen pin map | required, tile fit |")
    assert (
        "Tile pinout equals the frozen pin map of the interface spec, pin by pin and direction "
        "by direction, or each difference has an approved ECO" in row
    )
    for needle in ("`ECO-NNN`", "Deviations from the micro-architecture", "`npu-state show`"):
        assert needle in row, needle
    assert "interfaces.md" in row and "`tile_valid`" in row
    for skill in ("tiny-tapeout-tile", "rtl"):
        text = (PLUGIN_ROOT / "skills" / skill / "SKILL.md").read_text("utf-8")
        assert "copy the pin map from the interface spec" in text, skill
        assert "before writing `info.yaml`" in text, skill
    assert "G5-H15" in CONTRACT and "the pin map of interfaces.md is a prose table" in CONTRACT


def test_g5_asks_the_reviewer_to_judge_every_deferred_op():
    """An op the Op implementation table defers needs no vectors: a person accepts the reason."""
    row = human_item(16)
    assert row.startswith("| G5-H16 Deferred operations | required |")
    assert (
        "Each `Deferred` op of the Op implementation table has a reason the reviewer accepts, "
        "and none hides an operation that the pilot's S6 verification rows or the pilot "
        "instruction's Numerics row require" in row
    )
    for needle in ("`rtl-design.md`", "G5-A14", "`chief-architect`", "verification-plan.md"):
        assert needle in row, needle
    automated = next(line for line in g5_section().splitlines() if "`golden_compared`" in line)
    assert "Op implementation table" in automated and "exactly one row" in automated
    assert "G5-H16" in automated
    for skill in ("rtl", "sv-rtl-coding-standards", "bit-exact-compare"):
        text = (PLUGIN_ROOT / "skills" / skill / "SKILL.md").read_text("utf-8")
        assert "Op implementation table" in text, skill
    section = CONTRACT.split("\n## 6. ", 1)[1].split("\n## ", 1)[0]
    rule = next(line for line in section.splitlines() if line.startswith("- `golden_compared`"))
    for needle in (
        "Op implementation table",
        "exactly one row",
        "no Op implementation table",
        "G5-H16",
        "`designchecks.isa_ops`",
    ):
        assert needle in rule, needle
    assert "no S4 or S5 table tells" not in CONTRACT, "the shared-block limit is closed"


def test_g5_verification_depth_has_the_reviewer_open_the_golden_tests():
    """Finding P-13: golden_compared sees a path in a test file, not a comparison."""
    row = human_item(2)
    assert row.startswith("| G5-H2 Verification depth | required |")
    assert "G5-A14 shows only that a passing test file names each vector file" in row
    assert (
        "open each test that names a vector file and confirm it reads the file and compares "
        "every line with the RTL's output" in row
    )
    automated = next(line for line in g5_section().splitlines() if "`golden_compared`" in line)
    assert "named by a passing test file" in automated and "not that the test reads" in automated
    assert "named by a passing test file" in CONTRACT
    for skill in ("bit-exact-compare", "cocotb-testbench"):
        text = (PLUGIN_ROOT / "skills" / skill / "SKILL.md").read_text("utf-8")
        assert "named by a passing test file" in text, skill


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
