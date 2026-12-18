"""Conformance tests for the verification-plan skill (phase2-contract §2, §4.2, §9)."""

from __future__ import annotations

import importlib.util
import re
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
OUT = chk.STAGE_DIR + "verification-plan.md"
SPEC = chk.SkillSpec(
    name="verification-plan",
    output=OUT,
    tables=("vp",),
    template="verification-plan.md",
    commands=(
        f"npu-trace validate {OUT}",
        "npu-trace allocation",
        "npu-trace allocation --write",
        "npu-gate check G4",
    ),
    owner="dv-engineer",
)
MICRO = chk.SkillSpec(
    "microarch-spec-writer",
    chk.STAGE_DIR + "microarch-spec.md",
    ("subblock",),
    "microarch-spec.md",
    (),
    "",
)
ROWS = chk.filled_rows(SPEC, "vp")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_rows_follow_the_contract():
    ids = [row["ID"] for row in ROWS]
    assert len(ids) == len(set(ids)) and all(re.fullmatch(r"VP-\d{3,}", i) for i in ids)
    methods = ("simulation", "formal", "emulation", "fpga", "silicon", "analysis", "inspection")
    for row in ROWS:
        assert row["Method"] in methods, row
        assert row["Stage"] in ("S6", "S7", "S9", "S11", "S13", "S14"), row
        assert re.search(r"\d|>=|<=|[<>=±≥≤]|\bpass\b", row["Coverage goal"], re.I), row


def test_every_block_of_the_microarch_template_is_planned():
    blocks = {row["Block"] for row in chk.filled_rows(MICRO, "subblock")}
    assert blocks <= {row["Block"] for row in ROWS}


def test_skill_names_the_golden_model_and_open_tools():
    for needle in ("cocotb", "pyuvm", "golden model", "SymbiYosys", "bit-exact"):
        assert needle in SPEC.skill_text, needle


def test_every_example_coverage_goal_in_the_skill_is_measurable():
    """The goals step 5 suggests pass the validator's measurable rule (secure-iot-mcu F-07)."""
    from npu_harness import validators

    step = SPEC.skill_text.split("5. **Set measurable goals**", 1)[1].split("\n6. ", 1)[0]
    goals = re.findall(r"`([^`]+)`", step)
    assert len(goals) >= 3, goals
    assert [goal for goal in goals if not validators.is_measurable(goal)] == []


def test_the_example_pilot_is_judged_in_s6():
    """0.7.0 ``verification_planned``: the example is a pilot tile, so every block has an S6 row.

    The two datapath blocks are compared bit-exactly with the golden model in
    S6, and the host interface's command frames (VP-003) are an S6 row too:
    the cocotb-testbench template gives that row its passing tile test.
    """
    from npu_harness import checks

    staged = [row for row in ROWS if row["Stage"] == "S6"]
    assert {row["Block"] for row in ROWS} == {row["Block"] for row in staged}
    exact = {row["Block"] for row in staged if checks.is_bit_exact_row(row)}
    assert exact == {"BLK-mac-array", "BLK-nonlinear"}
    host = next(row for row in ROWS if row["ID"] == "VP-003")
    assert (host["Block"], host["Method"], host["Stage"]) == ("BLK-host-if", "simulation", "S6")
    assert "pilot block needs a Stage `S6` row" in SPEC.template_text
