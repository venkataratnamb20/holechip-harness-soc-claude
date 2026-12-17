"""Conformance tests for the synthesis-check skill (phase3-contract §5.1, §5.4, §6 synth_fits)."""

from __future__ import annotations

import importlib.util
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
    name="synthesis-check",
    commands=("npu-eda synth", "npu-eda show", "npu-gate check G5"),
    checks=("synth_fits", "waivers_valid"),
    links=("https://yosyshq.readthedocs.io/", "https://tinytapeout.com/"),
    files=("references/reading-yosys-stat.md",),
)
REFERENCE = (SPEC.folder / "references" / "reading-yosys-stat.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize(
    "needle",
    [
        "`tile_area_headroom_pct`",
        "40",
        "`area_method`",
        "`liberty`",
        "`estimate`",
        "`fits`",
        "`latches`",
        "`blackboxes`",
        "`fill_pct`",
        "167 × 108",
        "202 × 155",
        "340 × 160",
        "PL_TARGET_DENSITY_PCT",
        "--liberty",
        "Latch inferred",
    ],
)
def test_skill_teaches_the_fit_rules(needle):
    assert needle in SPEC.skill_text, needle


def test_reference_names_the_generic_cells_and_the_commands():
    for needle in ("$_DLATCH_", "$_DFF_", "stat", "check", "found logic loop", "synth -top"):
        assert needle in REFERENCE, needle


def test_latches_pass_only_through_waived_dftcheck_findings():
    text = SPEC.skill_text
    assert "`dft` waiver" in text and "dftcheck" in text
    assert "`yosys` waiver" not in text
