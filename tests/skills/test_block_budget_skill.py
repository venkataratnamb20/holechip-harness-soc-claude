"""Conformance tests for the block-budget skill (phase2-contract §2, §4.2, §9)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
HELPER = Path(__file__).with_name("_s5_skill_checks.py")
ROLLUP = REPO / "skills" / "ppa-budget" / "scripts" / "budget_rollup.py"


def _load(name: str, path: Path):
    """Load a helper or script module once."""
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load("npu_s5_skill_checks", HELPER)
br = _load("npu_skill_budget_rollup", ROLLUP)
OUT = chk.STAGE_DIR + "block-budget.md"
SPEC = chk.SkillSpec(
    name="block-budget",
    output=OUT,
    tables=("budget",),
    template="block-budget.md",
    commands=(
        f"npu-trace validate {OUT}",
        f"python3 ${{CLAUDE_PLUGIN_ROOT}}/skills/ppa-budget/scripts/budget_rollup.py {OUT}",
        "npu-gate check G4",
    ),
    owner="rtl-designer",
)
MICRO = chk.SkillSpec(
    "microarch-spec-writer",
    chk.STAGE_DIR + "microarch-spec.md",
    ("subblock",),
    "microarch-spec.md",
    (),
    "",
)
S3_BUDGET = REPO / "skills" / "ppa-budget" / "templates" / "ppa-budget.md"
ROWS = chk.filled_rows(SPEC, "budget")


def _number(cell: str) -> float:
    return float(cell.split()[0])


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_filled_template_rolls_up():
    report = br.analyse(chk.s3.fill(SPEC.template_text))
    assert [f.message for f in report.findings if f.severity == "error"] == []


def test_roots_equal_s3_budget_rows_and_stay_within_them():
    s3_rows = chk.s3.rows(chk.s3.fill(S3_BUDGET.read_text(encoding="utf-8")), "budget")
    s3 = {(row[0], row[1]): _number(row[2]) for row in s3_rows}
    roots = [row for row in ROWS if row["Parent"] == "—"]
    assert roots
    for row in roots:
        key = (row["Block"], row["Metric"])
        assert key in s3, key
        assert _number(row["Budget"]) <= s3[key], key


def test_leaves_are_blocks_and_every_block_has_an_area_row():
    leaves = [row for row in ROWS if row["Parent"] != "—"]
    assert leaves and all(chk.is_blk(row["Block"]) for row in leaves)
    blocks = {row["Block"] for row in chk.filled_rows(MICRO, "subblock")}
    with_area = {row["Block"] for row in leaves if row["Metric"] == "Area (pilot)"}
    assert blocks <= with_area


def test_skill_defines_area_scope_and_basis():
    """Either area scope per block, and cell area stated explicitly (Phase 2 findings)."""
    text = SPEC.skill_text
    for needle in (
        "`Area (pilot)` or an `Area (production)` row",
        "zero-area",
        "**cell area**",
        "not placed area",
        "hard-macro",
        "utilisation",
        "Shuttle pilot plus production",
    ):
        assert needle in text, needle
    template = SPEC.template_text
    assert "cell area" in template and "placed area" in template


# ---------------------------------------------------------------- 0.7.0: pilot count, state roots


def test_template_pilot_leaves_reach_their_cell_count_floor():
    """Each pilot leaf has a count that fits it at the Sky130 cell areas the gate uses."""
    from npu_harness import edasynth, layout
    from npu_harness.tables import find_tables, row_records

    areas = edasynth.CELL_AREAS["sky130A"]
    filled = chk.s3.fill(SPEC.template_text)
    found = find_tables(filled, layout.HEADERS["cell_count"])
    counts = {row["Block"]: row for table in found for row in row_records(table)}
    leaves = {
        row["Block"]: _number(row["Budget"])
        for row in ROWS
        if row["Metric"] == "Area (pilot)" and row["Parent"] != "—"
    }
    assert set(counts) == set(leaves)
    for block, leaf in leaves.items():
        row = counts[block]
        floor = (
            int(row["Flops"]) * areas["dff"]
            + int(row["Gates (NAND2)"]) * areas["nand2"]
            + float(row["Macros (um2)"])
        )
        assert 0.8 * leaf <= floor <= leaf, (block, floor, leaf)


def test_skill_counts_the_pilot_and_splits_the_power_states():
    text = SPEC.skill_text
    for needle in (
        "| Block | Flops | Gates (NAND2) | Macros (um2) | Basis |",
        "## Roots not split",
        "edasynth.CELL_AREAS",
        "never carry an S3 estimate into a leaf",
        "Idle, Standby, Retention and Off",
    ):
        assert needle in text, needle
    assert "## Roots not split" in SPEC.template_text
