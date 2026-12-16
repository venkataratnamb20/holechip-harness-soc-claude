"""Conformance tests for the memory-hierarchy-sizing skill (Phase 2 §4.1, §5.3, §9)."""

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
    name="memory-hierarchy-sizing",
    paths=(SPEC_DOC,),
    tables=("memory",),
    commands=("npu-perf sweep --no-record", f"npu-trace validate {SPEC_DOC}", "npu-gate check G3"),
)


@pytest.mark.parametrize("check", chk.SKILL_CHECKS, ids=chk.check_id)
def test_common(check):
    chk.run_checks(SPEC, check)


def test_sizes_bandwidth_from_decode_and_cuts_bytes_first():
    text = SPEC.skill_text
    for needle in ("sram_kb", "dram_gbps", "KV cache", "weight_bits", "kv_bits", "efficiency"):
        assert needle in text, needle
    assert text.index("Set the DRAM bandwidth") < text.index("Size the SRAM")
