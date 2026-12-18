"""Conformance tests for the tiny-tapeout-tile and eda-env-doctor skills (phase3-contract §9)."""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

from npu_harness import tttile as tt
from npu_harness import versioning

HELPER = Path(__file__).with_name("_s3_skill_checks.py")


def _load():
    name = "npu_s3_skill_checks"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HELPER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


s3 = _load()
TILE = s3.SKILLS / "tiny-tapeout-tile"
DOCTOR = s3.SKILLS / "eda-env-doctor"
TEXT = (TILE / "SKILL.md").read_text(encoding="utf-8")
TEMPLATE = (TILE / "templates" / "tile-integration.md").read_text(encoding="utf-8")
PIN = "| Pin | Port | Block | Direction | Description |"
SIGNOFF = "| Role | Scope | Date | Note |"


@pytest.mark.parametrize("folder", [TILE, DOCTOR], ids=["tiny-tapeout-tile", "eda-env-doctor"])
def test_frontmatter_sections_limits_and_bundled_paths(folder):
    text = (folder / "SKILL.md").read_text(encoding="utf-8")
    data = s3.frontmatter(text)
    assert set(data) <= s3.ALLOWED_KEYS and data["name"] == folder.name
    description = str(data["description"])
    assert description.startswith("Use when") and len(description) <= 1024
    assert [h for h in s3.level2(text) if h in s3.SECTION_ORDER] == list(s3.SECTION_ORDER)
    assert len(text.splitlines()) < 500
    assert "**Other SoCs:**" in "\n".join(s3.section(text, "Purpose"))
    for rel in re.findall(r"\$\{CLAUDE_SKILL_DIR\}/([\w./-]+)", text):
        assert (folder / rel).exists(), rel
    for rel in re.findall(r"\$\{CLAUDE_PLUGIN_ROOT\}/([\w./-]+)", text):
        assert (s3.REPO / rel).exists(), rel


def test_tile_skill_names_its_outputs_tables_and_commands():
    assert "docs/design/tile-integration.md" in s3.frontmatter(TEXT)["paths"]
    assert PIN in TEXT and SIGNOFF in TEXT
    assert "{{DOC_PREFIX}}-DE-TILE-INTEGRATION" in TEXT
    quality = TEXT[TEXT.index("## Quality checks") : TEXT.index("## Pitfalls")]
    for command in (
        "npu-eda tt check",
        "npu-eda synth --target pilot",
        "npu-eda sim --target pilot",
        "npu-eda tt workflows --write",
        "npu-gate check G5",
        "npu-state show --json",
    ):
        assert command in quality, command
    for needle in ("`pilot`", "src/tt_um_<name>.v", "--out pilot/tt/src", "tile_area_headroom_pct"):
        assert needle in TEXT, needle
    for pdk in ("sky130", "ihp", "gf180"):
        assert (TILE / "templates" / pdk / "NOTICE").read_text().startswith("Tiny Tapeout Verilog")


def test_the_template_does_not_ask_for_a_run_id_that_would_make_the_run_stale():
    """Finding P-07: tile-integration.md is an input of the ttcheck run that reads it."""
    assert "run ID here" not in TEMPLATE
    assert "this document is an input of the `ttcheck` run" in TEMPLATE
    assert "cite the run ID in `docs/design/rtl-design.md`" in TEMPLATE
    assert "cite the `ttcheck` run ID in `docs/design/rtl-design.md`" in TEXT
    waivers = (s3.SKILLS / "waiver-management" / "SKILL.md").read_text(encoding="utf-8")
    assert "never write a `RUN-` ID of a lint or dftcheck run into `waivers.md`" in waivers


def test_tt_init_names_the_top_file_so_no_text_tells_the_author_to_rename_it():
    """Finding P-08: `tt init` already writes src/tt_um_<name>.v."""
    for skill in ("rtl", "sv-rtl-coding-standards", "tiny-tapeout-tile"):
        text = (s3.SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
        assert "rename `src/project.v`" not in text, skill
        assert "rename it to `src/tt_um_" not in text, skill
        assert "src/tt_um_<name>.v" in text, skill
    warnings = (s3.SKILLS / "rtl-lint" / "references" / "verilator-warnings.md").read_text()
    assert "`npu-eda tt init` already names the top file after its module" in warnings
    contract = (s3.REPO / "docs/dev/phase3-contract.md").read_text(encoding="utf-8")
    assert "the skills rename it" not in contract
    for pdk in ("sky130", "ihp", "gf180"):
        notice = (TILE / "templates" / pdk / "NOTICE").read_text(encoding="utf-8")
        assert "src/project.v and test/tb.v" not in notice, pdk
        assert "writes src/project.v as src/tt_um_<name>.v" in notice, pdk
        assert "In this folder of the plugin the files are byte-identical" in notice, pdk
        for rel in tt._ADAPTED:
            assert rel in notice, (pdk, rel)
    assert set(tt._ADAPTED) == {"info.yaml", "src/project.v", "test/tb.v", "test/Makefile"}


def test_template_is_versioned_with_example_rows():
    lines = [line for line in s3.body_lines(TEMPLATE) if line.strip()]
    assert lines[0].startswith("# ") and lines[1] == s3.HEADERS["doc_control"]
    assert "| {{DOC_PREFIX}}-DE-TILE-INTEGRATION | 0.1 | Draft |" in TEMPLATE
    filled = s3.fill(TEMPLATE)
    assert versioning.problems("docs/design/tile-integration.md", filled) == ()
    pin_rows = [line for line in TEMPLATE.splitlines() if line.startswith("| ") and "BLK-" in line]
    assert pin_rows and all("EXAMPLE" in row for row in pin_rows)
    assert "EXAMPLE" not in filled
    assert s3.tags_used(TEMPLATE) == s3.tags_defined(TEMPLATE)
    assert not re.search(r"(?<!\w)(?:TBD|TBC|TODO|XXX)(?!\w)", TEMPLATE)


def test_filled_pin_table_agrees_with_a_matching_pinout():
    pinout = {f"{g}[{i}]": "" for g in ("ui", "uo", "uio") for i in range(8)}
    pinout |= {
        "ui[0]": "SPI SCLK",
        "ui[1]": "spi_mosi",
        "ui[2]": "SPI chip select, active low",
        "uo[0]": "SPI MISO",
        "uo[1]": "IRQ",
        "uio[0]": "DBG DATA",
    }
    assert tt.pin_problems(pinout, s3.fill(TEMPLATE)) == []


def test_references_hold_the_rules_and_the_tile_table():
    rules = (TILE / "references" / "tt-rules.md").read_text(encoding="utf-8")
    for message in (
        "Missing 'yaml_version'",
        "Top module must start with 'tt_um_'",
        "Please fill in the 'pinout' section",
    ):
        assert message in rules
    tiles = (TILE / "references" / "pdk-tiles.md").read_text(encoding="utf-8")
    for spec in tt.PDKS.values():
        assert f"`{spec.name}`" in tiles and f"`{spec.tag}`" in tiles
        width, height = spec.tiles["1x1"]
        assert f"{width:.2f} × {height:.2f}" in tiles


def test_doctor_skill_covers_the_oss_cad_suite_and_npu_eda_doctor():
    text = (DOCTOR / "SKILL.md").read_text(encoding="utf-8")
    for needle in (
        "npu-eda doctor",
        "NPU_EDA_HOME",
        "[tools] home",
        "OSS CAD Suite",
        "cocotb==2.1.0",
        "not found; see npu-eda doctor",
        "PYTHONHOME",
    ):
        assert needle in text, needle
