"""Conformance tests for the ip-integration skill (phase3-contract §3, §4 IP table, §6)."""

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
    name="ip-integration",
    commands=(
        "npu-trace validate docs/design/rtl-design.md",
        "npu-eda lint",
        "npu-gate check G5",
    ),
    checks=("ip_valid", "rtl_plan_valid", "waivers_valid"),
    links=("https://spdx.org/licenses/", "https://developer.arm.com/"),
    files=("references/integration-checklists.md", "references/open-ip-sources.md"),
)
CHECKLISTS = (SPEC.folder / "references" / "integration-checklists.md").read_text(encoding="utf-8")
SOURCES = (SPEC.folder / "references" / "open-ip-sources.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("check", chk.COMMON_CHECKS, ids=chk.check_id)
def test_common(check):
    check(SPEC)


def test_skill_names_the_ip_header_and_its_template():
    assert chk.HEADERS["ip"] in SPEC.skill_text
    template = "${CLAUDE_PLUGIN_ROOT}/skills/sv-rtl-coding-standards/templates/rtl-design.md"
    assert template in SPEC.skill_text


@pytest.mark.parametrize("licence", chk.PERMISSIVE)
def test_skill_lists_every_licence_that_needs_no_waiver(licence):
    assert f"`{licence}`" in SPEC.skill_text


@pytest.mark.parametrize("bus", ["AXI4-Lite", "APB", "SPI", "Wishbone"])
def test_checklists_cover_each_bus(bus):
    assert f"## {bus}" in CHECKLISTS, bus


def test_checklists_have_checkbox_items_and_sources():
    assert CHECKLISTS.count("- [ ]") >= 20
    assert "https://" in CHECKLISTS


def test_open_ip_sources_say_to_pin_a_commit_and_read_the_licence():
    for needle in ("commit", "LICENSE", "SPDX", "https://"):
        assert needle in SOURCES, needle
