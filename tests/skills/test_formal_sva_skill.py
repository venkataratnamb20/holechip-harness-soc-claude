"""Conformance tests for the formal-sva skill (phase3-contract §2 formal/, §4 Test table, §8)."""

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
    name="formal-sva",
    commands=("sby -f", "npu-trace validate docs/verification/verification-status.md"),
    checks=("tests_pass", "cdc_reviewed"),
    paths=("formal/**/*.sby", "formal/**/*.sv"),
    links=("https://yosyshq.readthedocs.io/projects/sby/", "https://yosyshq.readthedocs.io/"),
    files=("templates/mac_lane.sby", "templates/mac_lane_formal.sv"),
)
SBY = (SPEC.folder / "templates" / "mac_lane.sby").read_text(encoding="utf-8")
HARNESS = (SPEC.folder / "templates" / "mac_lane_formal.sv").read_text(encoding="utf-8")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_sby_template_has_the_sections_and_tasks():
    for section in ("[tasks]", "[options]", "[engines]", "[script]", "[files]"):
        assert section in SBY, section
    for needle in ("mode prove", "mode cover", "read -formal", "prep -top mac_lane_formal"):
        assert needle in SBY, needle


def test_harness_uses_the_open_source_subset():
    """Open-source Yosys: immediate assertions with $past; no bind, no concurrent SVA."""
    code = "\n".join(line.split("//", 1)[0] for line in HARNESS.splitlines())
    assert "$past" in code and "assert (" in code and "cover (" in code
    assert "f_past_valid" in code
    for unsupported in ("bind ", "assert property", "|->", "|=>", "dut."):
        assert unsupported not in code, unsupported


@pytest.mark.parametrize(
    "needle",
    [
        "`bind`",
        "concurrent",
        "Verific",
        "`$past`",
        "`f_past_valid`",
        "mode bmc",
        "mode prove",
        "mode cover",
        "multiclock on",
        "EQY",
        "S9",
        "`formal`",
        "formal/<name>.sby",
        "DONE (PASS",
        "induction",
        "G5-H13",
        "`formal/*.sby`",
        "`formal/*.sv`",
        "never in a subfolder",
        "`sim_build/`",
        "`results.xml`",
    ],
)
def test_skill_teaches_the_formal_flow(needle):
    assert needle in SPEC.skill_text, needle
