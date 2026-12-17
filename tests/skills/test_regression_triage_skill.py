"""Conformance tests for the regression-triage skill (phase3-contract §5.1 sim, §6 tests_pass)."""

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
    name="regression-triage",
    commands=("npu-eda sim --test", "npu-eda runs --kind sim", "npu-eda show"),
    checks=("tests_pass",),
    links=("https://docs.cocotb.org/", "https://gtkwave.github.io/"),
    files=("references/waveforms.md",),
)
WAVES = (SPEC.folder / "references" / "waveforms.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize(
    "needle",
    [
        "--seed",
        "COCOTB_RANDOM_SEED",
        "FST",
        "GTKWave",
        "Surfer",
        "first divergence",
        "## 4. Failures and bugs",
        "`Fail`",
        "flaky",
        "never",
    ],
)
def test_skill_teaches_triage(needle):
    assert needle in SPEC.skill_text, needle


def test_waveform_reference_covers_dumping_and_viewing():
    for needle in ("$dumpfile", "WAVES=1", "gtkwave", "surfer", ".gtkw", "tb.fst"):
        assert needle in WAVES, needle
