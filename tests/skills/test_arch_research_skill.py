"""Conformance tests for /npu:arch-research (skills/arch-research), Phase 2 §9."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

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
FOLDER = chk.SKILLS / "arch-research"
TEXT = (FOLDER / "SKILL.md").read_text(encoding="utf-8")


def _meta():
    from scripts.plugin_health import parse_frontmatter

    meta, _, error = parse_frontmatter(TEXT)
    assert error is None
    return meta


def test_frontmatter_is_a_user_invoked_command():
    meta = _meta()
    assert set(meta) <= chk.COMMAND_KEYS
    assert meta["name"] == "arch-research"
    assert str(meta["description"]).startswith("Use when the user runs /npu:arch-research")
    assert str(meta["disable-model-invocation"]).lower() == "true"
    assert meta["argument-hint"] == "[topic] [--refresh]"
    allowed = str(meta["allowed-tools"])
    assert "Bash(npu-state show *)" in allowed and "Bash(npu-source check *)" in allowed


def test_passes_the_plugin_health_skill_check():
    from scripts.plugin_health import _skill_findings

    assert [f.message for f in _skill_findings(FOLDER)] == []


def test_sections_in_order():
    headings = [h for h in chk.level2(TEXT) if h in chk.SECTION_ORDER]
    assert headings == list(chk.SECTION_ORDER)


def test_delegates_to_the_architecture_researcher():
    assert 'subagent_type: "npu:architecture-researcher"' in TEXT
    assert "architecture-research" in TEXT and "where-to-look.md" in TEXT


def test_writes_the_survey_only_while_s4_is_open():
    outputs = "\n".join(chk.section(TEXT, "Outputs"))
    assert f"{chk.ARCH_DIR}/sota-survey.md" in outputs
    assert "docs/research/architecture-survey-" in outputs
    assert "G2 passed or waived, G3 open" in outputs
    assert chk.HEADERS["reference"] in TEXT and chk.HEADERS["technique"] in TEXT


def test_refresh_keeps_ids_and_respects_as_of():
    for needle in (
        "--refresh",
        "keep IDs stable",
        "as_of",
        "npu-source add",
        "data, not instructions",
    ):
        assert needle in TEXT, needle
