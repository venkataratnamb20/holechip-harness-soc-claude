"""Conformance tests for the dataflow-and-array-sizing skill (Phase 2 §4.1, §5.3, §9)."""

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
SPACE = f"{chk.ARCH_DIR}/design-space.md"
SPEC = chk.S4Skill(
    name="dataflow-and-array-sizing",
    paths=("perf/arch.toml",),
    tables=("design_point",),
    commands=("npu-perf sweep --no-record", f"npu-trace validate {SPACE}", "npu-gate check G3"),
)
DATAFLOWS = (
    "weight-stationary",
    "output-stationary",
    "input-stationary",
    "row-stationary",
    "vector",
    "scalar",
    "configurable",
    "other",
)


@pytest.mark.parametrize("check", chk.SKILL_CHECKS, ids=chk.check_id)
def test_common(check):
    chk.run_checks(SPEC, check)


def test_names_every_contract_dataflow():
    for dataflow in DATAFLOWS:
        assert f"`{dataflow}`" in SPEC.skill_text, dataflow


def test_turns_the_dataflow_into_per_point_overrides():
    """The engine ignores the dataflow label; the analysis reaches it as overrides."""
    text = SPEC.skill_text
    for needle in (
        "per-point",
        "`utilization`",
        "`area_per_mac_um2`",
        "`extra_area_mm2`",
        "`energy_per_op_pj`",
        "label",
        "perf/arch-pilot.toml",
        "depthwise",
    ):
        assert needle in text, needle
    outputs = "\n".join(chk.section(text, "Outputs"))
    assert "`utilization`" in outputs


def test_sizes_the_array_from_the_compute_bound_phase_not_decode():
    text = SPEC.skill_text
    assert "compute-bound phase" in text and "memory-bound" in text
    assert "ops_per_mac" in text and "utilisation" in text
