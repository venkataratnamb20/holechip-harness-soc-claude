"""Conformance tests for the roofline-analysis skill (Phase 2 §4.1, §9)."""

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
OUTPUT = f"{chk.ARCH_DIR}/roofline.md"
SPEC = chk.S4Skill(
    name="roofline-analysis",
    paths=(OUTPUT,),
    tables=("roofline",),
    commands=(
        "npu-perf check",
        f"npu-trace validate {OUTPUT}",
        f"npu-trace evidence {OUTPUT}",
        "npu-gate check G3",
    ),
    output=OUTPUT,
    template="roofline.md",
)
SPACE = (chk.SKILLS / "design-space-exploration" / "templates" / "design-space.md").read_text(
    encoding="utf-8"
)


@pytest.mark.parametrize("check", chk.SKILL_CHECKS + chk.TEMPLATE_CHECKS, ids=chk.check_id)
def test_common(check):
    chk.run_checks(SPEC, check)


def test_roofline_rows_follow_the_arithmetic():
    utilisation = chk.load_toml("design-space-exploration", "arch.toml")["tech"]["utilization"]
    for row in chk.rows(chk.fill(SPEC.template_text), "roofline"):
        peak, bandwidth, intensity, attainable = (float(row[i]) for i in (3, 4, 5, 6))
        compute, memory = peak * utilisation, intensity * bandwidth
        assert attainable <= peak
        assert attainable == pytest.approx(min(compute, memory), rel=0.01), row
        assert row[7] == ("memory" if memory < compute else "compute"), row


def test_every_point_is_a_design_point_of_the_design_space_template():
    points = {row[0] for row in chk.rows(chk.fill(SPACE), "design_point")}
    used = {row[0] for row in chk.rows(chk.fill(SPEC.template_text), "roofline")}
    assert used == points


def test_skill_explains_ridge_and_sweep():
    for needle in ("ridge", "npu-perf sweep", "mcp__plugin_npu_perfmodel__sweep", "utilisation"):
        assert needle in SPEC.skill_text, needle


def test_skill_says_effective_may_exceed_attainable_with_rates_or_engines():
    """edge-llm R2-3: the row stays at the main engine's base rate (contract §5.3 Known limits)."""
    text = SPEC.skill_text
    assert "never above Attainable" not in text
    for needle in ("base rate", "above Attainable", "per-precision rate", "another engine"):
        assert needle in text, needle
