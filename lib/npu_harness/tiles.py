"""Tiny Tapeout tile shapes and sizes per PDK (findings A1 and I11).

Each Tiny Tapeout shuttle family offers its own project sizes and has its own
tile pitch. ``npu-state init|set --tile WxH`` checks the shape against the
PDK's shuttle; skills read the sizes here instead of copying the Sky130 tile
into every PDK.

Data, as published (fetched 2026-12-14; the fetch tool served cached copies
dated 2026-09-17 to 2026-11-21):

* Offered shapes: the ``tiles:`` line ("Valid values: ...") of each shuttle's
  project template ``info.yaml``.
* Nominal single tile: the comment above that line ("A single tile is about
  ... uM").
* Die box of each shape (width x height, micrometres): the shuttle tools'
  ``tile_sizes.yaml`` (``"0 0 <width> <height>"`` per shape). The tools list
  more shapes than the templates offer (for example 8x4); only the offered
  ones are kept here.

Verification notes:

* Sky130 and GF180MCU: template list, template tile size and tool boxes agree.
* IHP SG13G2: the live template (read 2026-12-14) offers twelve shapes, the
  Sky130 list plus ``3x4``, ``4x4``, ``5x4``, ``6x4`` and ``8x4``, with "a single
  tile is about 202x155 uM"; the tool file has a box for every one of them
  (four-row shapes are 710.64 um tall). An older cached template showed only
  the Sky130 list and size.
* ``--pdk other`` and ``--pdk none`` have no Tiny Tapeout shuttle: they keep
  the Sky130 list, as before this table existed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

_TOOLS = "https://raw.githubusercontent.com/TinyTapeout/tt-support-tools/main/tech"
_TEMPLATES = "https://raw.githubusercontent.com/TinyTapeout"


@dataclass(frozen=True)
class TileSpec:
    """The tiles one PDK's Tiny Tapeout shuttle offers.

    Attributes:
        pdk: PDK name as in ``state.json``.
        shuttle: Shuttle family prefix, for example ``TTSKY``.
        shapes: Offered project sizes (columns x rows), template order.
        tile_um: Die box of a 1x1 project, width and height in micrometres.
        nominal_um: The template's "about W x H uM" figure.
        shape_um: Die box of each offered shape, in micrometres.
        sources: Where the data comes from.
    """

    pdk: str
    shuttle: str
    shapes: tuple[str, ...]
    tile_um: tuple[float, float]
    nominal_um: tuple[int, int]
    shape_um: Mapping[str, tuple[float, float]]
    sources: tuple[str, ...]


SPECS: Mapping[str, TileSpec] = MappingProxyType(
    {
        "sky130": TileSpec(
            "sky130",
            "TTSKY",
            # ttsky-verilog-template info.yaml: "Valid values: 1x1, 1x2, 2x2, 3x2, 4x2, 6x2 or 8x2"
            ("1x1", "1x2", "2x2", "3x2", "4x2", "6x2", "8x2"),
            (161.0, 111.52),
            # info.yaml: "A single tile is about 167x108 uM."
            (167, 108),
            MappingProxyType(
                {
                    # tt-support-tools tech/sky130A/tile_sizes.yaml
                    "1x1": (161.0, 111.52),
                    "1x2": (161.0, 225.76),
                    "2x2": (334.88, 225.76),
                    "3x2": (508.76, 225.76),
                    "4x2": (682.64, 225.76),
                    "6x2": (1030.4, 225.76),
                    "8x2": (1378.16, 225.76),
                }
            ),
            (
                f"{_TEMPLATES}/ttsky-verilog-template/main/info.yaml",
                f"{_TOOLS}/sky130A/tile_sizes.yaml",
                "https://tinytapeout.com/specs/analog/",
            ),
        ),
        "gf180mcu": TileSpec(
            "gf180mcu",
            "TTGF",
            # ttgf-verilog-template info.yaml: "Valid values: 1x1, 1x2, 2x2, 3x2, 4x2, 3x4 or 4x4"
            ("1x1", "1x2", "2x2", "3x2", "4x2", "3x4", "4x4"),
            (346.64, 160.72),
            # info.yaml: "A single tile is about 340x160 uM."
            (340, 160),
            MappingProxyType(
                {
                    # tt-support-tools tech/gf180mcuD/tile_sizes.yaml
                    "1x1": (346.64, 160.72),
                    "1x2": (346.64, 325.36),
                    "2x2": (711.2, 325.36),
                    "3x2": (1075.76, 325.36),
                    "4x2": (1440.32, 325.36),
                    "3x4": (1075.76, 736.96),
                    "4x4": (1440.32, 736.96),
                }
            ),
            (
                f"{_TEMPLATES}/ttgf-verilog-template/main/info.yaml",
                f"{_TOOLS}/gf180mcuD/tile_sizes.yaml",
            ),
        ),
        "ihp-sg13g2": TileSpec(
            "ihp-sg13g2",
            "TTIHP",
            # ttihp-verilog-template info.yaml: "Valid values: 1x1, 1x2, 2x2, 3x2, 4x2, 6x2,
            # 8x2, 3x4, 4x4, 5x4, 6x4 or 8x4" and "A single tile is about 202x155 uM."
            ("1x1", "1x2", "2x2", "3x2", "4x2", "6x2", "8x2", "3x4", "4x4", "5x4", "6x4", "8x4"),
            (202.08, 154.98),
            (202, 155),
            MappingProxyType(
                {
                    # tt-support-tools tech/ihp-sg13g2/tile_sizes.yaml
                    "1x1": (202.08, 154.98),
                    "1x2": (202.08, 313.74),
                    "2x2": (419.52, 313.74),
                    "3x2": (636.96, 313.74),
                    "4x2": (854.4, 313.74),
                    "6x2": (1289.28, 313.74),
                    "8x2": (1724.16, 313.74),
                    "3x4": (636.96, 710.64),
                    "4x4": (854.4, 710.64),
                    "5x4": (1071.84, 710.64),
                    "6x4": (1289.28, 710.64),
                    "8x4": (1724.16, 710.64),
                }
            ),
            (
                f"{_TEMPLATES}/ttihp-verilog-template/main/info.yaml",
                f"{_TOOLS}/ihp-sg13g2/tile_sizes.yaml",
            ),
        ),
    }
)

#: Shapes for a PDK without a Tiny Tapeout shuttle (``other``, ``none``).
FALLBACK: tuple[str, ...] = SPECS["sky130"].shapes

#: Every shape some shuttle offers (the state schema accepts these).
ALL_SHAPES: tuple[str, ...] = tuple(
    dict.fromkeys(shape for spec in SPECS.values() for shape in spec.shapes)
)


def spec_for(pdk: str) -> TileSpec | None:
    """Return the tile data of a PDK's Tiny Tapeout shuttle.

    Args:
        pdk: PDK name from ``state.json``.

    Returns:
        The data, or None for a PDK without a Tiny Tapeout shuttle.
    """
    return SPECS.get(pdk)


def shapes_for(pdk: str) -> tuple[str, ...]:
    """Return the tile shapes ``--tile`` accepts for a PDK.

    Args:
        pdk: PDK name.

    Returns:
        The shuttle's shapes; the Sky130 list for ``other``, ``none`` or an
        unknown PDK.
    """
    spec = spec_for(pdk)
    return spec.shapes if spec else FALLBACK


def check(pdk: str, shape: str) -> str | None:
    """Check a tile shape against a PDK's shuttle.

    Args:
        pdk: PDK name.
        shape: Tiny Tapeout notation such as ``3x4``.

    Returns:
        None when offered, else a message naming the shapes that are.
    """
    allowed = shapes_for(pdk)
    if shape in allowed:
        return None
    spec = spec_for(pdk)
    shuttle = f" (Tiny Tapeout {spec.shuttle})" if spec else ""
    return f"tile {shape} is not offered on {pdk}{shuttle}: use one of {', '.join(allowed)}"


def area_mm2(pdk: str, shape: str) -> float | None:
    """Return the die area of a shape on a PDK's shuttle.

    Args:
        pdk: PDK name.
        shape: An offered shape.

    Returns:
        Width x height in mm², or None when the PDK has no shuttle data or
        does not offer the shape.
    """
    spec = spec_for(pdk)
    box = spec.shape_um.get(shape) if spec else None
    return box[0] * box[1] / 1e6 if box else None
