"""Conformance tests for the physical-design-plan skill (phase2-contract §2, §4.2, §9)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s5_skill_checks.py")


def _load():
    """Load the shared S5 check helper once."""
    name = "npu_s5_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
OUT = chk.STAGE_DIR + "pd-plan.md"
SPEC = chk.SkillSpec(
    name="physical-design-plan",
    output=OUT,
    tables=("pd",),
    template="pd-plan.md",
    commands=(f"npu-trace validate {OUT}", f"npu-trace evidence {OUT}", "npu-gate check G4"),
    owner="physical-design-engineer",
)
BUDGET = chk.SkillSpec(
    "block-budget", chk.STAGE_DIR + "block-budget.md", ("budget",), "block-budget.md", (), ""
)
ITEMS = {row["Item"].lower(): row for row in chk.filled_rows(SPEC, "pd")}


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_required_items_with_units():
    assert ITEMS["die area"]["Unit"] == "mm2"
    assert ITEMS["utilisation"]["Unit"] == "%"
    assert ITEMS["clock"]["Unit"] == "MHz"


def test_area_fits_the_blocks_and_the_tile():
    tiles = pytest.importorskip("npu_harness.tiles")
    die = float(ITEMS["die area"]["Value"])
    util = float(ITEMS["utilisation"]["Value"])
    leaves = [
        row
        for row in chk.filled_rows(BUDGET, "budget")
        if row["Metric"] == "Area (pilot)" and row["Parent"] != "—"
    ]
    assert all(row["Unit"] == "µm²" for row in leaves)
    blocks_mm2 = sum(float(row["Budget"].split()[0]) for row in leaves) / 1e6
    assert die * util / 100 >= blocks_mm2
    assert die <= tiles.area_mm2("sky130", "2x2")


def test_basis_cells_carry_evidence():
    for row in chk.filled_rows(SPEC, "pd"):
        basis = row["Basis"]
        assert any(token in basis for token in ("[S", "[A", "ADR-", "RUN-", "DP-")), row


def test_skill_names_the_open_flow_and_tile_fit():
    for needle in ("LibreLane", "OpenROAD", "tile", "utilisation", "`pilot`"):
        assert needle in SPEC.skill_text, needle


def test_skill_says_which_die_the_rows_size_and_the_area_basis():
    text = SPEC.skill_text
    for needle in (
        "cell area",
        "`Area (pilot)`",
        "`Area (production)`",
        "production die",
        "`Pilot`",
        "`## 2. Area fit`",
        "first",
    ):
        assert needle in text, needle
