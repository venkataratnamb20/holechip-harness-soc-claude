"""Conformance tests for the noc-and-interconnect skill (Phase 2 §4.1, §9)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s4_skill_checks.py")


def _load():
    """Load the shared S4 check helper once."""
    name = "npu_s4_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
SPEC_DOC = f"{chk.ARCH_DIR}/architecture-spec.md"
SPEC = chk.S4Skill(
    name="noc-and-interconnect",
    paths=(SPEC_DOC,),
    tables=("block",),
    commands=(
        f"npu-trace validate {SPEC_DOC}",
        f"npu-trace evidence {SPEC_DOC}",
        "npu-gate check G3",
    ),
)


@pytest.mark.parametrize("check", chk.SKILL_CHECKS, ids=chk.check_id)
def test_common(check):
    chk.run_checks(SPEC, check)


def test_sizes_the_memory_path_and_names_the_blocks():
    text = SPEC.skill_text
    for needle in ("BLK-dma", "BLK-ddr-ctrl", "BLK-host-if", "REQ-IF-", "bandwidth", "AXI"):
        assert needle in text, needle
    assert text.index("Size the memory path first") < text.index("Choose the topology")
