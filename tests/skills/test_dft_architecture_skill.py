"""Conformance tests for the dft-architecture skill (phase2-contract §2, §4.2, §9)."""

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
OUT = chk.STAGE_DIR + "dft-plan.md"
SPEC = chk.SkillSpec(
    name="dft-architecture",
    output=OUT,
    tables=("dft",),
    template="dft-plan.md",
    commands=(f"npu-trace validate {OUT}", f"npu-trace evidence {OUT}", "npu-gate check G4"),
    owner="dft-engineer",
)
ROWS = chk.filled_rows(SPEC, "dft")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_shuttle_pilot_has_scan_and_jtag_rows():
    items = " ".join(row["Item"] for row in ROWS)
    assert re.search(r"\bscan\b", items, re.I) and re.search(r"\bJTAG\b", items, re.I)


def test_targets_are_measurable():
    for row in ROWS:
        assert re.search(r"\d|>=|<=|[<>=±≥≤]|\bpass\b", row["Target"], re.I), row


def test_skill_names_the_standards_and_open_tools():
    for needle in ("IEEE 1149.1", "IEEE 1500", "Fault", "`pilot`", "stuck-at", "transition"):
        assert needle in SPEC.skill_text, needle


def test_skill_allows_deferred_rows_for_what_the_pilot_cannot_carry():
    """A tile without spare pins defers the TAP instead of faking a JTAG row."""
    text = SPEC.skill_text
    for needle in ("`Deferred`", "`Not in pilot`", "Target `n/a`", "Tiny Tapeout", "production"):
        assert needle in text, needle
    assert "`Deferred`" in SPEC.template_text
