"""Conformance tests for the microarch-spec-writer skill (phase2-contract §2, §4.2, §9)."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s5_skill_checks.py")


def _load():
    """Load the shared S5 check helper once."""
    name = "npu_s5_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
OUT = chk.STAGE_DIR + "microarch-spec.md"
SPEC = chk.SkillSpec(
    name="microarch-spec-writer",
    output=OUT,
    tables=("subblock", "port", "signoff"),
    template="microarch-spec.md",
    commands=(
        f"npu-trace validate {OUT}",
        f"npu-trace evidence {OUT}",
        "npu-trace allocation",
        "npu-gate check G4",
    ),
    owner="rtl-designer",
)
CLOCKS = chk.SkillSpec(
    "clock-reset-cdc", chk.STAGE_DIR + "clock-reset.md", ("clock",), "clock-reset.md", (), ""
)
POWER = chk.SkillSpec(
    "low-power-upf", chk.STAGE_DIR + "power-intent.md", ("power_domain",), "power-intent.md", (), ""
)


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_every_block_has_sub_blocks_and_ports():
    sub = {row["Block"] for row in chk.filled_rows(SPEC, "subblock")}
    ports = {row["Block"] for row in chk.filled_rows(SPEC, "port")}
    assert sub and sub == ports


def test_ports_are_well_formed_and_unique_per_block():
    seen: set[tuple[str, str]] = set()
    for row in chk.filled_rows(SPEC, "port"):
        assert row["Direction"] in ("in", "out", "inout"), row
        assert row["Width"].isdigit() and int(row["Width"]) >= 1, row
        key = (row["Block"], row["Port"])
        assert key not in seen, key
        seen.add(key)


def test_clocks_and_domains_come_from_the_sibling_templates():
    clocks = {row["Clock"] for row in chk.filled_rows(CLOCKS, "clock")}
    domains = {row["Domain"] for row in chk.filled_rows(POWER, "power_domain")}
    for row in chk.filled_rows(SPEC, "subblock"):
        assert row["Clock"] in clocks and row["Power domain"] in domains, row
    for row in chk.filled_rows(SPEC, "port"):
        assert row["Clock"] in clocks | {"async"}, row


def test_skill_asks_for_frozen_ports_and_reads_the_s4_documents():
    text = SPEC.skill_text
    for needle in (
        "docs/architecture-and-plan/architecture/architecture-spec.md",
        "frozen",
        "ports",
        "BLK-",
        "{{DOC_PREFIX}}-AP-MICROARCH-SPEC",
    ):
        assert needle in text, needle
