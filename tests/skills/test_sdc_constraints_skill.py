"""Conformance tests for the sdc-constraints skill (phase3-contract §2, §6 sdc_valid, §11)."""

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
    name="sdc-constraints",
    commands=("npu-lint constraints/sdc/pilot.sdc", "npu-gate check G5"),
    checks=("sdc_valid",),
    paths=("constraints/sdc/*.sdc",),
    links=("https://tinytapeout.com/faq/", "https://librelane.readthedocs.io/"),
    files=("templates/pilot.sdc",),
)
SDC = (SPEC.folder / "templates" / "pilot.sdc").read_text(encoding="utf-8")
CLOCKS = chk.s5_rows(
    chk.s5_template("clock-reset-cdc", "clock-reset.md"),
    "| Clock | Source | Frequency (MHz) | Blocks | Req |",
)
EXCEPTIONS = ("set_false_path", "set_multicycle_path", "set_max_delay", "set_clock_groups")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize("clock", CLOCKS, ids=lambda row: row["Clock"])
def test_template_defines_every_s5_clock_at_its_period(clock):
    """sdc_valid: create_clock -name <Clock> with -period 1000 / MHz within 0.5 %."""
    line = next(
        line
        for line in SDC.splitlines()
        if line.startswith("create_clock") and f"-name {clock['Clock']} " in line
    )
    period = float(re.search(r"-period\s+([\d.]+)", line).group(1))
    expected = 1000.0 / float(clock["Frequency (MHz)"])
    assert abs(period - expected) <= 0.005 * expected, (period, expected)


def test_every_exception_carries_a_reason_after_a_tcl_command_end():
    for line in SDC.splitlines():
        if line.startswith(EXCEPTIONS):
            assert re.search(r";\s*# (reason: \S|WAIV-\d{3,})", line), line


def test_template_constrains_inputs_and_outputs():
    assert "set_input_delay" in SDC and "set_output_delay" in SDC
    for port in ("uo_out", "uio_out", "uio_oe", "uio_in", "ena"):
        assert port in SDC, port


@pytest.mark.parametrize(
    "needle",
    [
        "PNR_SDC_FILE",
        "SIGNOFF_SDC_FILE",
        "CLOCK_PERIOD",
        "src/config.json",
        ";#",
        "1000 / Frequency (MHz)",
        "set_input_delay",
        "set_output_delay",
        "`# reason:`",
        "`# WAIV-NNN`",
        "clk",
        "OpenSTA",
        "directly above",
        "`io-delay`",
    ],
)
def test_skill_teaches_the_constraint_rules(needle):
    assert needle in SPEC.skill_text, needle
