"""Tests for the Tiny Tapeout tile table per PDK (npu_harness.tiles, findings A1/I11)."""

from __future__ import annotations

import pytest
from hypothesis import given
from hypothesis import strategies as st

from npu_harness import state as st_mod
from npu_harness import tiles

SKY = ("1x1", "1x2", "2x2", "3x2", "4x2", "6x2", "8x2")
GF = ("1x1", "1x2", "2x2", "3x2", "4x2", "3x4", "4x4")
IHP = (*SKY, "3x4", "4x4", "5x4", "6x4", "8x4")


def test_shapes_follow_each_shuttle_template():
    assert tiles.shapes_for("sky130") == SKY
    assert tiles.shapes_for("gf180mcu") == GF
    assert tiles.shapes_for("ihp-sg13g2") == IHP
    for fallback in ("other", "none", "unknown-pdk"):
        assert tiles.shapes_for(fallback) == SKY
    assert (*SKY, "3x4", "4x4", "5x4", "6x4", "8x4") == tiles.ALL_SHAPES
    assert st_mod.TILE_SIZES == SKY


def test_single_tile_sizes_and_shuttles():
    assert tiles.spec_for("sky130").tile_um == (161.0, 111.52)
    assert tiles.spec_for("gf180mcu").tile_um == (346.64, 160.72)
    assert tiles.spec_for("ihp-sg13g2").tile_um == (202.08, 154.98)
    assert tiles.spec_for("gf180mcu").nominal_um == (340, 160)
    assert tiles.spec_for("ihp-sg13g2").nominal_um == (202, 155)
    assert tiles.spec_for("sky130").shuttle == "TTSKY"
    assert tiles.spec_for("other") is None and tiles.spec_for("none") is None


def test_every_offered_shape_has_its_die_box_and_a_source():
    for pdk in ("sky130", "gf180mcu", "ihp-sg13g2"):
        spec = tiles.spec_for(pdk)
        assert set(spec.shape_um) == set(spec.shapes)
        assert spec.shape_um["1x1"] == spec.tile_um
        assert all(url.startswith("https://") for url in spec.sources)
        assert any("info.yaml" in url for url in spec.sources)
        assert any("tile_sizes.yaml" in url for url in spec.sources)


def test_area_of_a_shape():
    assert tiles.area_mm2("sky130", "2x2") == pytest.approx(0.334880 * 0.225760)
    assert tiles.area_mm2("gf180mcu", "4x4") == pytest.approx(1.44032 * 0.73696)
    assert tiles.area_mm2("gf180mcu", "8x2") is None
    assert tiles.area_mm2("other", "2x2") is None


@pytest.mark.parametrize(
    ("pdk", "shape", "ok"),
    [
        ("gf180mcu", "3x4", True),
        ("gf180mcu", "4x4", True),
        ("gf180mcu", "6x2", False),
        ("gf180mcu", "8x2", False),
        ("sky130", "3x4", False),
        ("ihp-sg13g2", "8x2", True),
        ("ihp-sg13g2", "4x4", True),
        ("ihp-sg13g2", "8x4", True),
        ("gf180mcu", "8x4", False),
        ("other", "8x2", True),
        ("none", "4x4", False),
    ],
)
def test_check(pdk, shape, ok):
    problem = tiles.check(pdk, shape)
    assert (problem is None) is ok
    if not ok:
        assert (
            f"tile {shape} is not offered" in problem
            and ", ".join(tiles.shapes_for(pdk)) in problem
        )


@given(st.sampled_from(("sky130", "gf180mcu", "ihp-sg13g2", "other", "none")), st.data())
def test_offered_shapes_always_pass_and_parse(pdk, data):
    shape = data.draw(st.sampled_from(tiles.shapes_for(pdk)))
    assert tiles.check(pdk, shape) is None
    assert st_mod.parse_tile(shape) == st_mod.Tile("fixed", tiles=shape)


@given(st.sampled_from(("sky130", "gf180mcu", "ihp-sg13g2")), st.data())
def test_shapes_grow_with_the_tile_count(pdk, data):
    spec = tiles.spec_for(pdk)
    shape = data.draw(st.sampled_from(spec.shapes))
    width, height = (int(n) for n in shape.split("x"))
    box_w, box_h = spec.shape_um[shape]
    assert box_w >= width * spec.tile_um[0] and box_h >= height * spec.tile_um[1]
