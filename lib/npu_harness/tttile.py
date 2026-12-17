"""The Tiny Tapeout tile: PDK data, checks (``ttcheck``), scaffold and CI workflows (§5.5).

PDK data, as published by Tiny Tapeout (read 2026-12-17 from the clones of
the repositories, which are vendored or cited here):

* Action PDK names and tags: the ``gds.yaml`` workflow of each template
  (``ttsky-verilog-template`` 9b7c4c5, 2026-12-04: ``sky130A`` with
  ``tt-gds-action@ttsky27a``; ``ttihp-verilog-template`` 3b87b05,
  2026-12-03: ``ihp-sg13cmos5l`` "or ihp-sg13g2" with ``@ttihp27a``;
  ``ttgf-verilog-template`` e0d770f, 2026-09-30: ``gf180mcuD`` with
  ``@ttgf26c``), and the action's ``pdk`` input options (``tt-gds-action``
  c3bc88b: ``gf180mcuD``, ``ihp-sg13g2``, ``ihp-sg13cmos5l``, ``sky130A``).
* Tile boxes: ``tech/<pdk>/tile_sizes.yaml`` of ``tt-support-tools``
  a329b99 (2026-12-10), ``"0 0 <width> <height>"`` in micrometres per
  ``tiles`` value. The precheck (``project_checks.check_info_yaml``) accepts
  exactly these keys, so they are the valid ``tiles`` of a PDK, ``micro``
  (a micro tile) included; the template comments list the shapes the
  shuttle offers ("Valid values: …") and the nominal single tile ("about
  167x108 uM" sky130, "202x155" IHP, "340x160" GF180).

The plugin's state names the PDKs ``sky130``, ``ihp-sg13g2`` and
``gf180mcu``; :func:`normalise_pdk` maps those, and the template families
``sky130``, ``ihp`` and ``gf180``, to the action names.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class TtPdk:
    """One PDK of the Tiny Tapeout GDS action.

    Attributes:
        name: The action's ``pdk`` value (``sky130A`` …).
        family: The vendored template folder (``sky130``, ``ihp``, ``gf180``).
        tag: The ``TinyTapeout/tt-gds-action`` tag of the template.
        runner: The template workflows' ``runs-on``.
        tiles: ``tiles`` value to die box (width, height) in micrometres.
    """

    name: str
    family: str
    tag: str
    runner: str
    tiles: Mapping[str, tuple[float, float]]


def _boxes(rows: str) -> Mapping[str, tuple[float, float]]:
    """Parse ``tile_sizes.yaml`` rows ``key: "0 0 W H"`` into boxes."""
    found = {}
    for row in rows.strip().splitlines():
        key, _, value = row.partition(":")
        width, height = value.strip().strip('"').split()[2:]
        found[key.strip()] = (float(width), float(height))
    return MappingProxyType(found)


# tt-support-tools a329b99, tech/sky130A/tile_sizes.yaml
_SKY130 = _boxes("""
micro: "0 0 70.38 51.68"
1x1: "0 0 161.00 111.52"
1x2: "0 0 161.00 225.76"
2x2: "0 0 334.88 225.76"
3x2: "0 0 508.76 225.76"
3x4: "0 0 508.76 511.36"
4x2: "0 0 682.64 225.76"
4x4: "0 0 682.64 511.36"
5x4: "0 0 856.52 511.36"
6x2: "0 0 1030.40 225.76"
6x4: "0 0 1030.40 511.36"
8x2: "0 0 1378.16 225.76"
8x4: "0 0 1378.16 511.36"
""")
# tt-support-tools a329b99, tech/ihp-sg13g2/tile_sizes.yaml (sg13cmos5l: the same
# boxes without the micro tile).
_IHP_ROWS = """
1x1: "0 0 202.08 154.98"
1x2: "0 0 202.08 313.74"
2x1: "0 0 419.52 154.98"
2x2: "0 0 419.52 313.74"
3x1: "0 0 636.96 154.98"
3x2: "0 0 636.96 313.74"
3x4: "0 0 636.96 710.64"
4x1: "0 0 854.40 154.98"
4x2: "0 0 854.40 313.74"
4x4: "0 0 854.40 710.64"
5x4: "0 0 1071.84 710.64"
6x1: "0 0 1289.28 154.98"
6x2: "0 0 1289.28 313.74"
6x4: "0 0 1289.28 710.64"
8x1: "0 0 1724.16 154.98"
8x2: "0 0 1724.16 313.74"
8x4: "0 0 1724.16 710.64"
"""
_IHP_CMOS5L = _boxes('micro: "0 0 86.40 68.04"' + _IHP_ROWS)
_IHP_G2 = _boxes(_IHP_ROWS)
# tt-support-tools a329b99, tech/gf180mcuD/tile_sizes.yaml
_GF180 = _boxes("""
micro: "0 0 151.20 66.64"
1x1: "0 0 346.64 160.72"
2x1: "0 0 711.20 160.72"
3x1: "0 0 1075.76 160.72"
4x1: "0 0 1440.32 160.72"
1x2: "0 0 346.64 325.36"
2x2: "0 0 711.20 325.36"
3x2: "0 0 1075.76 325.36"
3x4: "0 0 1075.76 736.96"
4x2: "0 0 1440.32 325.36"
4x4: "0 0 1440.32 736.96"
4x6: "0 0 1440.32 1148.56"
4x8: "0 0 1440.32 1560.16"
""")

#: The PDKs of the Tiny Tapeout GDS action, by action name.
PDKS: Mapping[str, TtPdk] = MappingProxyType(
    {
        "sky130A": TtPdk("sky130A", "sky130", "ttsky27a", "ubuntu-26.04", _SKY130),
        "ihp-sg13g2": TtPdk("ihp-sg13g2", "ihp", "ttihp27a", "ubuntu-26.04", _IHP_G2),
        "ihp-sg13cmos5l": TtPdk("ihp-sg13cmos5l", "ihp", "ttihp27a", "ubuntu-26.04", _IHP_CMOS5L),
        "gf180mcuD": TtPdk("gf180mcuD", "gf180", "ttgf26c", "ubuntu-24.04", _GF180),
    }
)
#: Other names accepted for an action PDK: template families and state PDK names.
ALIASES: Mapping[str, str] = MappingProxyType(
    {
        "sky130": "sky130A",
        "ihp": "ihp-sg13g2",
        "gf180": "gf180mcuD",
        "gf180mcu": "gf180mcuD",
    }
)


def normalise_pdk(name: str) -> str | None:
    """Return the action PDK name for a PDK, family or state name.

    Args:
        name: ``sky130A``, ``sky130``, ``ihp``, ``ihp-sg13g2``,
            ``ihp-sg13cmos5l``, ``gf180``, ``gf180mcu`` or ``gf180mcuD``.

    Returns:
        The action name, or None for a PDK without a Tiny Tapeout shuttle.
    """
    resolved = ALIASES.get(name, name)
    return resolved if resolved in PDKS else None


def tile_area_um2(pdk: str, tiles: str) -> float | None:
    """Return the die area of a ``tiles`` value on a PDK.

    Args:
        pdk: A PDK name :func:`normalise_pdk` knows.
        tiles: The ``tiles`` value of ``info.yaml`` (``1x1`` …).

    Returns:
        Width times height in square micrometres, or None when the PDK or the
        tile size is unknown.
    """
    name = normalise_pdk(pdk)
    box = PDKS[name].tiles.get(tiles) if name else None
    return round(box[0] * box[1], 4) if box else None
