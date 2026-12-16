"""Conformance tests for the architecture-spec-writer skill (Phase 2 §4.1, §9)."""

from __future__ import annotations

import importlib.util
import re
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
OUTPUT = f"{chk.ARCH_DIR}/architecture-spec.md"
SPEC = chk.S4Skill(
    name="architecture-spec-writer",
    paths=(OUTPUT,),
    tables=("block", "memory", "partition"),
    commands=(
        f"npu-trace validate {OUTPUT}",
        "npu-trace allocation",
        f"npu-trace evidence {OUTPUT}",
        "npu-gate check G3",
    ),
    output=OUTPUT,
    template="architecture-spec.md",
)
SPACE = chk.SKILLS / "design-space-exploration" / "templates" / "design-space.md"


@pytest.mark.parametrize("check", chk.SKILL_CHECKS + chk.TEMPLATE_CHECKS, ids=chk.check_id)
def test_common(check):
    chk.run_checks(SPEC, check)


def test_selected_design_point_matches_the_design_space_template():
    match = re.search(r"\*\*Selected design point:\*\* (DP-\d{2,})", chk.fill(SPEC.template_text))
    assert match
    rows = chk.rows(chk.fill(SPACE.read_text(encoding="utf-8")), "design_point")
    assert match.group(1) == next(row[0] for row in rows if row[10] == "Yes")


def test_blocks_are_unique_slugs_and_used_by_memory_and_partition():
    text = chk.fill(SPEC.template_text)
    blocks = [row[0] for row in chk.rows(text, "block")]
    assert len(set(blocks)) == len(blocks)
    assert all(re.fullmatch(r"BLK-[a-z0-9]+(?:-[a-z0-9]+)*", b) for b in blocks)
    used = {row[1] for row in chk.rows(text, "memory")} | {
        row[2] for row in chk.rows(text, "partition")
    }
    assert used - {"—"} <= set(blocks)
    assert {row[1] for row in chk.rows(text, "partition")} <= {"HW", "FW", "SW", "Host"}


def test_template_has_a_mermaid_block_diagram_with_block_ids():
    text = SPEC.template_text
    assert "```mermaid" in text and "BLK-mac-array" in text


def test_skill_allocates_requirements_and_writes_the_allocation_report():
    for needle in ("npu-trace allocation --write", "`Must`", "**Selected design point:** DP-NN"):
        assert needle in SPEC.skill_text, needle


def test_every_s3_area_leaf_maps_to_a_block():
    """An S3 area leaf without a block surfaces only in S5 otherwise (secure-iot-mcu F-12)."""
    text = SPEC.skill_text
    assert "area leaf" in text and "ppa-budget.md" in text and "BLK-" in text
