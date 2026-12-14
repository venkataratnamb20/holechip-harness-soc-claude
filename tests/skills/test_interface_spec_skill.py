"""Conformance tests for the interface-spec skill (contract §4, §7, §9).

Besides the common checks, these pin the allowed interface types, the pilot
pin map against the Tiny Tapeout project ports (8 inputs, 8 outputs, 8
bidirectional, each listed once), and the sourced facts in the catalogue.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s3_skill_checks.py")


def _load():
    """Load the shared S3 check helper once."""
    name = "npu_s3_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


chk = _load()
SPEC = chk.SkillSpec(
    name="interface-spec",
    output="docs/product-research/requirements/interfaces.md",
    table="interface",
    template="interfaces.md",
    commands=(
        "npu-trace validate docs/product-research/requirements/interfaces.md",
        "npu-trace matrix --write",
        "npu-gate check G2",
    ),
)
ROWS = chk.rows(SPEC.template_text, "interface")


def expand(pins: str) -> list[str]:
    """Expand ``uio[7:4]`` into ``uio[7]``, ..., ``uio[4]``; ``ui[0]`` stays as is."""
    match = re.fullmatch(r"(\w+)\[(\d+)(?::(\d+))?\]", pins)
    assert match, pins
    port, high, low = match.group(1), int(match.group(2)), int(match.group(3) or match.group(2))
    return [f"{port}[{bit}]" for bit in range(low, high + 1)]


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


@pytest.mark.parametrize("row", ROWS, ids=lambda row: row[0])
def test_interface_row_rules(row):
    _, kind, _, _, _, purpose, req = row
    assert kind in ("Host", "Memory", "Debug", "Clock", "IO")
    assert purpose
    assert all(part.strip().startswith("REQ-") for part in req.split(","))


def test_pilot_pin_map_uses_each_tiny_tapeout_pin_once():
    lines = chk.section(SPEC.template_text, "2. Pilot tile interfaces (Tiny Tapeout)")
    start = lines.index("| Pins | Direction | Signal | Notes |")
    pins: list[str] = []
    for line in lines[start + 2 :]:
        if not line.startswith("|"):
            break
        pins.extend(expand(chk.split_cells(line)[0]))
    assert len(pins) == len(set(pins))
    for port in ("ui", "uo", "uio"):
        assert sorted(p for p in pins if p.startswith(f"{port}[")) == sorted(
            f"{port}[{bit}]" for bit in range(8)
        )


def test_skill_takes_budget_as_input():
    inputs = "\n".join(chk.section(SPEC.skill_text, "Inputs"))
    assert "docs/product-research/requirements/ppa-budget.md" in inputs


def test_skill_has_peripheral_selection_and_address_width_steps():
    """Opentitan #3 and nvdla #19: peripheral instance counts and bus address width."""
    procedure = "\n".join(chk.section(SPEC.skill_text, "Procedure"))
    for word in (
        "UART",
        "SPI host",
        "SPI device",
        "I2C",
        "GPIO",
        "USB",
        "timer",
        "crypto",
        "instance",
        "address width",
    ):
        assert word in procedure, word
    assert "address width" in "\n".join(chk.section(SPEC.skill_text, "Outputs"))


def test_catalogue_has_peripheral_role_checklist():
    text = (SPEC.folder / "references" / "interface-catalogue.md").read_text(encoding="utf-8")
    checklist = "\n".join(chk.section(text, "5. Microcontroller and root-of-trust peripherals"))
    for role in ("Console", "Manufacturing", "Management", "Debug", "Expansion", "Firmware update"):
        assert role in checklist, role


def test_catalogue_facts_are_sourced():
    text = (SPEC.folder / "references" / "interface-catalogue.md").read_text(encoding="utf-8")
    for fact in ("26 IO pins", "202 × 155", "16 GT/s", "8533 Mbps", "TCKC", "SWDIO"):
        assert fact in text, fact
    assert chk.tags_used(text) <= chk.tags_defined(text)
