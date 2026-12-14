"""Tests for skills/ppa-budget/references/pdk-anchors.md and its use in the skill.

The round-2 croc eval traced die-area, logic-size and SRAM misses to budgets
built on guessed densities. These tests pin that the anchor reference exists,
covers the three open PDKs, carries dated sources, and that every derived
number in its tables (cell area, density, SRAM area per bit) follows from the
dimensions it quotes, so the arithmetic Claude copies is right.
"""

from __future__ import annotations

import importlib.util
import math
import re
import sys
from pathlib import Path

import pytest

HELPER = Path(__file__).with_name("_s3_skill_checks.py")
REPO = Path(__file__).resolve().parents[2]
SKILL_DIR = REPO / "skills" / "ppa-budget"
ANCHORS = SKILL_DIR / "references" / "pdk-anchors.md"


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
TEXT = ANCHORS.read_text(encoding="utf-8")
SKILL = (SKILL_DIR / "SKILL.md").read_text(encoding="utf-8")


def table_rows(header_start: str) -> list[tuple[str, ...]]:
    """Body rows of the first table whose header line starts with ``header_start``."""
    lines = chk.body_lines(TEXT)
    start = next(i for i, line in enumerate(lines) if line.startswith(header_start))
    rows = []
    for line in lines[start + 2 :]:
        if not line.startswith("|"):
            break
        rows.append(chk.split_cells(line))
    return rows


def number(cell: str) -> float:
    """First number in a cell, thousands separators removed."""
    return float(re.search(r"\d[\d,]*(?:\.\d+)?", cell).group(0).replace(",", ""))


def size(cell: str) -> tuple[float, float]:
    """Width and height from a ``w × h`` cell."""
    width, height = re.findall(r"\d+(?:\.\d+)?", cell)[:2]
    return float(width), float(height)


CELLS = table_rows("| PDK | Library | NAND2 cell |")
SRAMS = table_rows("| PDK | Macro | Words × bits |")
PADS = table_rows("| PDK | IO cell | Size (µm) |")


def test_sky130_the_default_pdk_comes_first():
    """phase1-update-1 §1: Sky130 is the default PDK."""
    for table in (CELLS, SRAMS, PADS):
        assert table[0][0].startswith("sky130"), table[0]


def test_tiny_tapeout_tiles_are_anchored():
    """phase1-update-1 §7: tile sizes for the estimate and fixed tile modes."""
    tiles = table_rows("| Shuttle | Tile shape | Size (µm) |")
    text = " ".join(" ".join(row) for row in tiles)
    for fact in ("167 × 108", "334 × 225", "202 × 155", "8x2"):
        assert fact in text, fact
    assert all(re.search(r"\[S\d+\]", row[-1]) for row in tiles)
    assert "smallest tile configuration" in TEXT and "slots" in TEXT


def test_reference_covers_the_three_open_pdks():
    for pdk in ("IHP SG13G2", "sky130", "GF180MCU"):
        assert pdk in TEXT, pdk
        assert any(pdk in row[0] for row in CELLS), pdk
        assert any(pdk in row[0] for row in SRAMS), pdk
        assert any(pdk in row[0] for row in PADS), pdk


@pytest.mark.parametrize("row", CELLS, ids=lambda row: row[2])
def test_cell_area_and_density_follow_from_the_lef_size(row):
    width, height = size(row[3])
    area = number(row[4])
    assert math.isclose(width * height, area, abs_tol=0.01)
    assert math.isclose(1000 / area, number(row[5]), abs_tol=0.5)
    assert re.search(r"\[S\d+\]", row[6])


@pytest.mark.parametrize("row", SRAMS, ids=lambda row: row[1])
def test_sram_area_and_bit_density_follow_from_the_macro_size(row):
    words, bits = (int(v) for v in re.findall(r"\d+", row[2])[:2])
    area = number(row[4])
    if "×" in row[3]:
        width, height = size(row[3])
        assert math.isclose(width * height, area, rel_tol=1e-4)
    assert math.isclose(area / (words * bits), number(row[5]), abs_tol=0.05)
    assert re.search(r"\[S\d+\]", row[6])


@pytest.mark.parametrize("row", PADS, ids=lambda row: row[1])
def test_pad_rows_are_sourced(row):
    assert re.search(r"\d+(?:\.\d+)? × \d+", row[2])
    assert re.search(r"\[S\d+\]", row[-1])


def test_sources_carry_access_dates_and_unverified_items_are_marked():
    sources = chk.section(TEXT, "Sources")
    bullets = [line for line in sources if line.startswith("- [S")]
    assert bullets
    assert all(re.search(r"accessed 20\d\d-\d\d-\d\d", line) for line in bullets), bullets
    assert chk.tags_used(TEXT) <= chk.tags_defined(TEXT)
    assert "(est.)" in TEXT and "unverified" in TEXT


def test_reference_explains_core_and_pad_limited_die_estimates():
    for phrase in ("core-limited", "pad-limited", "utilisation", "halo", "max("):
        assert phrase in TEXT, phrase


def test_skill_step_uses_the_anchor_reference_and_handles_other_pdks():
    procedure = "\n".join(chk.section(SKILL, "Procedure"))
    assert "${CLAUDE_SKILL_DIR}/references/pdk-anchors.md" in procedure
    assert "`pdk`" in procedure
    for case in ("other", "none"):
        assert re.search(rf"\b{case}\b", procedure), case


def test_pitfall_says_tagged_plain_numbers_are_accepted():
    """Round-2 low finding: tags are allowed in Budget cells; unit words are not."""
    pitfalls = "\n".join(chk.section(SKILL, "Pitfalls"))
    assert "`20 [A4]`" in pitfalls
    assert "fails G2" not in pitfalls
