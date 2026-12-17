"""Conformance tests for the fpga-prototyping skill (phase3-contract §9; optional in Phase 3)."""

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
    name="fpga-prototyping",
    commands=("yosys", "nextpnr-ice40", "icepack"),
    checks=(),
    links=("https://github.com/YosysHQ/nextpnr", "https://tinytapeout.com/"),
    files=("references/ice40-ecp5-flow.md",),
)
FLOW = (SPEC.folder / "references" / "ice40-ecp5-flow.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize(
    "needle",
    [
        "synth_ice40",
        "nextpnr-ice40",
        "icepack",
        "fpga.yaml",
        "ice40up5k",
        "optional",
        "not judged",
        "G5",
        "`.pcf`",
        "S13",
    ],
)
def test_skill_teaches_the_open_fpga_flow(needle):
    assert needle in SPEC.skill_text, needle


def test_flow_reference_covers_ice40_and_ecp5():
    for needle in ("synth_ice40", "nextpnr-ice40", "icepack", "synth_ecp5", "nextpnr-ecp5"):
        assert needle in FLOW, needle
    assert "ecppack" in FLOW and ".lpf" in FLOW
