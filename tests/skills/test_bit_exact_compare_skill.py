"""Conformance tests for the bit-exact-compare skill (phase3-contract §5.1, §6 golden_compared)."""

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
    name="bit-exact-compare",
    commands=("npu-eda sim", "npu-eda show", "npu-gate check G5"),
    checks=("golden_compared", "tests_pass"),
    links=("https://docs.cocotb.org/",),
    files=("references/first-divergence.md",),
)
REFERENCE = (SPEC.folder / "references" / "first-divergence.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize(
    "needle",
    [
        "model/vectors/manifest.toml",
        "`max_error`",
        "`bound`",
        "`metric`",
        "`results.vectors`",
        "literal",
        "first divergence",
        "Numerics",
        "ISA",
        "`lsb`",
        "frozen",
        "ECO",
    ],
)
def test_skill_teaches_the_compare(needle):
    assert needle in SPEC.skill_text, needle


@pytest.mark.parametrize(
    "field", ["vector file", "line", "element", "expected", "got", "inputs", "sim time", "seed"]
)
def test_first_divergence_report_has_every_field(field):
    assert field in REFERENCE.lower(), field
