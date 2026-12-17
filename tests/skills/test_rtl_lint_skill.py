"""Conformance tests for the rtl-lint skill (phase3-contract §5.1, §6, §7, §9)."""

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
SPEC = chk.SkillSpec(
    name="rtl-lint",
    commands=("npu-eda lint", "npu-eda show", "npu-gate check G5"),
    checks=("lint_clean", "waivers_valid"),
    links=("https://veripool.org/guide/", "https://github.com/chipsalliance/verible"),
    files=("references/verilator-warnings.md",),
)
REFERENCE = (SPEC.folder / "references" / "verilator-warnings.md").read_text(encoding="utf-8")
WARNINGS = (
    "UNUSEDSIGNAL",
    "UNDRIVEN",
    "WIDTHEXPAND",
    "WIDTHTRUNC",
    "CASEINCOMPLETE",
    "LATCH",
    "DECLFILENAME",
    "UNOPTFLAT",
    "MULTIDRIVEN",
    "BLKSEQ",
    "PINCONNECTEMPTY",
    "SYNCASYNCNET",
    "IMPLICIT",
)


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize("warning", WARNINGS)
def test_reference_says_what_each_warning_means_and_whether_to_fix_or_waive(warning):
    row = next(line for line in REFERENCE.splitlines() if line.startswith(f"| `{warning}`"))
    cells = [cell.strip() for cell in row.strip().strip("|").split("|")]
    assert len(cells) == 4, row
    assert re.match(r"(Fix|Waive|Fix or waive)\b", cells[3]), row


def test_skill_explains_the_run_and_the_decision():
    text = SPEC.skill_text
    for needle in (
        "--lint-only",
        "-Wall",
        "Verible",
        "`waived_by`",
        "lint_off",
        "waivers.md",
        "`Approved`",
        "fix",
        "waive",
        "results",
    ):
        assert needle in text, needle
