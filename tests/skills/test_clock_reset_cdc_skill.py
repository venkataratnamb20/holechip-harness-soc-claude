"""Conformance tests for the clock-reset-cdc skill (phase2-contract §2, §4.2, §9)."""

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
OUT = chk.STAGE_DIR + "clock-reset.md"
SPEC = chk.SkillSpec(
    name="clock-reset-cdc",
    output=OUT,
    tables=("clock", "reset", "cdc"),
    template="clock-reset.md",
    commands=(f"npu-trace validate {OUT}", f"npu-trace evidence {OUT}", "npu-gate check G4"),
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
CLOCKS = [row["Clock"] for row in chk.filled_rows(SPEC, "clock")]


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_clock_names_unique_with_positive_frequencies():
    assert len(CLOCKS) == len(set(CLOCKS)) >= 2
    for row in chk.filled_rows(SPEC, "clock"):
        assert float(row["Frequency (MHz)"].split()[0]) > 0, row


def test_reset_rows_use_contract_kinds_and_known_clocks():
    for row in chk.filled_rows(SPEC, "reset"):
        assert row["Kind"] in ("async-assert-sync-deassert", "sync", "async", "por"), row
        assert row["Clock"] in CLOCKS or (row["Kind"] == "por" and row["Clock"] == "—"), row


def test_cdc_rows_cross_two_known_clocks_with_a_contract_synchronizer():
    for row in chk.filled_rows(SPEC, "cdc"):
        assert row["From clock"] in CLOCKS and row["To clock"] in CLOCKS, row
        assert row["From clock"] != row["To clock"], row
        assert row["Synchronizer"] in (
            "2-flop",
            "pulse",
            "handshake",
            "async-fifo",
            "gray",
            "other",
        ), row


def test_every_multi_clock_block_of_the_microarch_template_has_cdc_rows():
    clocks_by_block: dict[str, set[str]] = {}
    for row in chk.filled_rows(MICRO, "subblock"):
        clocks_by_block.setdefault(row["Block"], set()).add(row["Clock"])
    crossed = {row["Block"] for row in chk.filled_rows(SPEC, "cdc")}
    for block, clocks in clocks_by_block.items():
        if len(clocks) > 1:
            assert block in crossed, block


def test_skill_cites_the_cdc_paper_and_reset_rules():
    text = SPEC.skill_text
    for needle in ("Cummings", "reset synchronizer", "async-fifo", "gray", "metastab"):
        assert needle in text, needle
