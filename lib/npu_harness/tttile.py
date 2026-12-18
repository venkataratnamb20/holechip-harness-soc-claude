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
``sky130``, ``ihp`` (IHP SG13G2, the plugin's IHP PDK; give
``ihp-sg13cmos5l`` for the CMOS-only variant) and ``gf180``, to the action names.

The checks (:func:`run_ttcheck`, a ``ttcheck`` run) are the rules of the
precheck that apply without LibreLane, ported from ``project_info.py``,
``project_checks.py`` and ``project.py`` (``check_ports``,
``find_top_verilog``) with their messages: ``info.yaml`` (``yaml_version``,
the required project keys, ``tiles`` valid for the PDK, ``top_module`` with
the ``tt_um_`` prefix, ``source_files``, ``clock_hz``, the complete pinout),
``docs/info.md`` (the "How it works" and "How to test" sections filled), the
source files present, the top module in exactly one of them with exactly the
template's eight ports, plus the Pin table of
``docs/design/tile-integration.md`` agreeing with the pinout. Hook 15 applies
the rules that need no other file (:func:`hook_problems`).
"""

from __future__ import annotations

import re
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from npu_harness import edaconfig as ec
from npu_harness import edatools as et
from npu_harness import ttyaml as ty
from npu_harness.layout import PEER_EXTERNAL, TT_FIXED_PINS
from npu_harness.tables import all_rows, find_tables, render_table

#: The Port cell ``tt pinout`` writes for a pin no Port-table port matches: a
#: placeholder the machine-table rules refuse, so it cannot stay in the Pin table.
NO_PORT = "?"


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


# --------------------------------------------------------------------------
# Paths and vocabulary
# --------------------------------------------------------------------------

#: The tile folder of an open-shuttle pilot (contract §2).
TILE_DIR = "pilot/tt"
INFO_YAML = f"{TILE_DIR}/info.yaml"
INFO_MD = f"{TILE_DIR}/docs/info.md"
SRC_DIR = f"{TILE_DIR}/src"
TILE_INTEGRATION = "docs/design/tile-integration.md"
TEMPLATES = "skills/tiny-tapeout-tile/templates"
#: The example top module of the templates.
EXAMPLE_TOP = "tt_um_example"
#: ``yaml_version`` the precheck expects (``project_info.YAML_VERSION``).
YAML_VERSION = 6
MAX_ANALOG_PINS = 6
MICRO_TILE = "micro"
MICRO_PREFIX = "tt_um_microtile_group_"
#: The exact Pin table header of tile-integration.md (contract §4).
PIN_HEADER: tuple[str, ...] = ("Pin", "Port", "Block", "Direction", "Description")
#: The top module's ports: name, direction, width (``project.check_ports``).
TOP_PORTS: tuple[tuple[str, str, int], ...] = (
    ("ui_in", "input", 8),
    ("uo_out", "output", 8),
    ("uio_in", "input", 8),
    ("uio_out", "output", 8),
    ("uio_oe", "output", 8),
    ("ena", "input", 1),
    ("clk", "input", 1),
    ("rst_n", "input", 1),
)
_MICRO_PORTS = ("clk", "rst_n", "ui_in", "uo_out")
_POWER_PORTS = frozenset({"VPWR", "VGND", "VDPWR", "VAPWR"})
#: info.yaml pinout groups: key prefix, Pin table prefix, allowed directions.
_GROUPS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("ui", "ui_in", ("in",)),
    ("uo", "uo_out", ("out",)),
    ("uio", "uio", ("in", "out", "inout")),
)
_PLACEHOLDERS = (
    ("# How it works\n\nExplain how your project works", "How it works"),
    ("# How to test\n\nExplain how to use your project", "How to test"),
)
_NAME = re.compile(r"^[a-z0-9_]+$")
_MODULE = re.compile(r"(?:^|\s)module\s+(\w+)")
_COMMENTS = re.compile(r"//[^\n]*|/\*.*?\*/", re.DOTALL)
_RANGE = re.compile(r"\[\s*(-?\d+)\s*:\s*(-?\d+)\s*\]")
_DIRECTIONS = ("input", "output", "inout")


# --------------------------------------------------------------------------
# info.yaml and docs/info.md (tt-support-tools project_info.py, project_checks.py)
# --------------------------------------------------------------------------


def _text_field(project: Mapping[str, Any], key: str, label: str) -> list[str]:
    """A required non-empty text field of the project section."""
    value = project.get(key)
    if value is None:
        return [f"Missing key '{key}' in 'project' section"]
    return [f"Project {label} cannot be empty"] if value == "" else []


def _pins(pinout: dict[str, Any], name: str, count: int, optional: bool) -> tuple[list[str], int]:
    """Check one pin group (``PinoutSection._pins``); consumes its keys."""
    problems: list[str] = []
    filled = 0
    for index in range(count):
        key = f"{name}[{index}]"
        pin = pinout.get(key)
        if pin is None:
            if optional and index == 0:
                break
            problems.append(f"Missing '{key}' in 'pinout' section")
            continue
        filled += pin != ""
        del pinout[key]
    return problems, filled


def _pinout_problems(value: Any) -> list[str]:
    """The ``pinout`` section rules with ``require_pinout=True``."""
    if value is None:
        return ["Please fill in the 'pinout' section"]
    if not isinstance(value, dict):
        return ["'pinout' section must be a mapping of pin names to signals"]
    pinout = dict(value)
    problems: list[str] = []
    filled = 0
    for name, count, optional in (("ui", 8, False), ("uo", 8, False), ("uio", 8, False)) + (
        ("ua", MAX_ANALOG_PINS, True),
    ):
        found, used = _pins(pinout, name, count, optional)
        problems += found
        filled += used
    if filled == 0:
        problems.append("Please fill in the 'pinout' section")
    if pinout:
        problems.append(f"Invalid keys {list(pinout)} in 'pinout' section. Please remove them.")
    return problems


def _top_problems(project: Mapping[str, Any], language: Any) -> list[str]:
    """``top_module`` and ``source_files`` (or the Wokwi ID)."""
    if language == "Wokwi":
        wokwi = project.get("wokwi_id")
        if wokwi is None:
            return ["Missing key 'wokwi_id' in 'project' section"]
        return ["Please provide a valid Wokwi project ID"] if wokwi in ("", "0") else []
    if language in ("", None):
        return []
    problems = []
    top = project.get("top_module")
    if top is None:
        problems.append("Missing key 'top_module' in 'project' section")
    elif not isinstance(top, str):
        problems.append("'top_module' in 'project' section must be a string")
    elif not top.startswith("tt_um_"):
        problems.append("Top module must start with 'tt_um_' (e.g. tt_um_my_project)")
    elif top.startswith(MICRO_PREFIX):
        problems.append(
            f"Top module must not start with '{MICRO_PREFIX}' (reserved for micro tile containers)"
        )
    files = project.get("source_files", None)
    if "source_files" not in project:
        problems.append("Missing key 'source_files' in 'project' section")
    elif not isinstance(files, list) or not files:
        problems.append("'source_files' must be a non-empty list")
    elif not all(isinstance(item, str) for item in files):
        problems.append("Every entry in 'source_files' must be a string")
    return problems


def _analog_problems(project: Mapping[str, Any]) -> list[str]:
    """``analog_pins``, micro-tile and ``uses_vapwr`` rules."""
    problems = []
    pins = project.get("analog_pins", 0)
    if not isinstance(pins, int):
        problems.append("Invalid value for 'analog_pins' in 'project' section, must be an integer")
        pins = 0
    elif pins < 0 or pins > MAX_ANALOG_PINS:
        problems.append(
            "Invalid value for 'analog_pins' in 'project' section, must be between 0 and "
            f"{MAX_ANALOG_PINS}"
        )
        pins = 0
    if project.get("tiles") == MICRO_TILE and pins > 0:
        problems.append("Micro tile projects cannot have analog pins")
    if bool(project.get("uses_vapwr", project.get("uses_3v3", False))) and not pins > 0:
        problems.append("Projects with VAPWR power need at least one analog pin")
    return problems


def info_problems(data: Any, tiles: Collection[str] | None) -> list[str]:
    """Check parsed ``info.yaml`` the way Tiny Tapeout's precheck does.

    Args:
        data: The parsed YAML.
        tiles: The valid ``tiles`` values of the PDK, or None to skip that rule.

    Returns:
        The precheck's error messages (empty when the file passes).
    """
    if not isinstance(data, dict):
        return ["info.yaml must contain a YAML mapping"]
    problems = []
    version = data.get("yaml_version")
    if version is None:
        problems.append("Missing 'yaml_version'")
    elif version != YAML_VERSION:
        problems.append(f"Unsupported YAML version: {version}, expected {YAML_VERSION}")
    project = data.get("project")
    if project is None:
        return [*problems, "Missing 'project' section"]
    if not isinstance(project, dict):
        return [*problems, "'project' section must be a mapping of keys to values"]
    for key, label in (("title", "title"), ("author", "author"), ("description", "description")):
        problems += _text_field(project, key, label)
    if tiles is not None:
        value = project.get("tiles")
        if value is None:
            problems.append("Missing key 'tiles' in 'project' section")
        elif not isinstance(value, str) or value not in tiles:
            problems.append(f"Invalid value for 'tiles' in 'project' section: {value}")
    problems += _analog_problems(project)
    language = project.get("language")
    if language is None:
        problems.append("Missing key 'language' in 'project' section")
    elif language == "":
        problems.append("Project language cannot be empty")
    problems += _top_problems(project, language)
    if "clock_hz" not in project:
        problems.append("Missing key 'clock_hz' in 'project' section")
    elif not isinstance(project["clock_hz"], int):
        problems.append("Invalid value for 'clock_hz' in 'project' section, must be an integer")
    if "pinout" not in data:
        return [*problems, "Missing 'pinout' section"]
    return problems + _pinout_problems(data["pinout"])


def info_md_problems(text: str | None) -> list[str]:
    """Check ``docs/info.md``: present, with filled "How it works" and "How to test" sections.

    Args:
        text: The file's text, or None when it is missing.

    Returns:
        The precheck's messages (the template's placeholder text left in a
        section), plus a message for a section heading that is missing.
    """
    if text is None:
        return ["Missing docs/info.md file"]
    problems = []
    for placeholder, section in _PLACEHOLDERS:
        if placeholder in text:
            problems.append(f"Missing '{section}' section in docs/info.md")
        elif not re.search(rf"^#+\s*{section}\s*$", text, re.MULTILINE | re.IGNORECASE):
            problems.append(f"docs/info.md has no '{section}' heading")
    return problems


def all_tiles() -> frozenset[str]:
    """Every ``tiles`` value some Tiny Tapeout PDK accepts."""
    return frozenset(key for pdk in PDKS.values() for key in pdk.tiles)


def load_info(text: str) -> tuple[Any, list[str]]:
    """Parse ``info.yaml``: ``(data, [])`` or ``(None, [problem])``."""
    try:
        return ty.load(text), []
    except ty.YamlError as exc:
        return None, [f"Error parsing info.yaml: {exc}"]


def hook_problems(rel: str, text: str) -> list[str]:
    """The ``ttcheck`` rules of one written file that need no other file (hook 15).

    Args:
        rel: ``pilot/tt/info.yaml`` or ``pilot/tt/docs/info.md``.
        text: The file's text.

    Returns:
        The problems; for ``info.yaml`` the ``tiles`` value is checked against
        every PDK (the PDK is in another file).
    """
    if rel == INFO_MD:
        return info_md_problems(text)
    data, problems = load_info(text)
    return problems or info_problems(data, all_tiles())


# --------------------------------------------------------------------------
# Top module and the Pin table
# --------------------------------------------------------------------------


def find_modules(text: str) -> tuple[str, ...]:
    """Return the modules a Verilog file declares (``project.find_top_verilog``'s pattern).

    Args:
        text: Verilog source.

    Returns:
        Module names in order (comments ignored).
    """
    return tuple(_MODULE.findall(_COMMENTS.sub(" ", text)))


def _balanced(text: str, start: int) -> int:
    """Index just after the parenthesis group that opens at ``start``.

    An unclosed group ends one past the text, as if a ``)`` followed.
    """
    depth = 0
    for index in range(start, len(text)):
        depth += {"(": 1, ")": -1}.get(text[index], 0)
        if depth == 0:
            return index + 1
    return len(text) + 1


def _declarations(items: Sequence[str]) -> dict[str, tuple[str | None, int | None]]:
    """Read ANSI port items or body declarations: name to (direction, width)."""
    ports: dict[str, tuple[str | None, int | None]] = {}
    direction: str | None = None
    width: int | None = 1
    for item in items:
        words = item.replace("[", " [").split()
        if not words:
            continue
        if words[0] in _DIRECTIONS:
            direction = words[0]
            spec = _RANGE.search(item)
            width = abs(int(spec[1]) - int(spec[2])) + 1 if spec else 1
            if "[" in item and not spec:
                width = None
        ports[words[-1]] = (direction, width)
    return ports


def module_ports(text: str, top: str) -> dict[str, tuple[str | None, int | None]] | None:
    """Read a module's ports: ANSI headers and non-ANSI body declarations.

    Args:
        text: Verilog source.
        top: Module name.

    Returns:
        Port name to ``(direction, width)`` (width None when it is not
        literal), or None when the module is not declared.
    """
    code = _COMMENTS.sub(" ", text)
    found = re.search(rf"(?:^|\s)module\s+{re.escape(top)}\b", code)
    if not found:
        return None
    rest = code[found.end() :].lstrip()
    if rest.startswith("#"):
        open_ = rest.index("(")
        rest = rest[_balanced(rest, open_) :].lstrip()
    if not rest.startswith("("):
        return {}
    end = _balanced(rest, 0)
    header = rest[1 : end - 1]
    ports = _declarations(header.split(","))
    if all(direction is None for direction, _ in ports.values()):
        body = rest[end : rest.find("endmodule")] if "endmodule" in rest else rest[end:]
        statements = (s for s in body.split(";") if s.strip().startswith(_DIRECTIONS))
        declared: dict[str, tuple[str | None, int | None]] = {}
        for statement in statements:
            head, *names = statement.strip().split(",")
            first = _declarations([head])
            declared |= first
            info = next(iter(first.values()))
            declared |= {name.strip(): info for name in names if name.strip()}
        ports = {name: declared.get(name, (None, None)) for name in ports}
    return ports


def port_problems(
    ports: Mapping[str, tuple[str | None, int | None]], top: str, micro: bool, analog: bool
) -> list[str]:
    """Check the top module's ports against the template's interface (``check_ports``).

    Args:
        ports: The module's ports.
        top: Its name.
        micro: Whether the project is a micro tile (four ports).
        analog: Whether it has analog pins (``ua`` inout [7:0] too).

    Returns:
        Missing ports, wrong directions or widths, and extra ports (power
        ports aside).
    """
    required = [p for p in TOP_PORTS if not micro or p[0] in _MICRO_PORTS]
    required += [("ua", "inout", 8)] if analog else []
    problems = []
    for name, direction, width in required:
        if name not in ports:
            problems.append(f"port '{name}' missing from top module ('{top}')")
            continue
        actual, bits = ports[name]
        if actual != direction:
            problems.append(
                f"incorrect direction for port '{name}' in module '{top}': {direction} "
                f"required, {actual} found"
            )
        elif bits != width:
            problems.append(
                f"incorrect width for port '{name}' in module '{top}': {width} bits required, "
                f"{bits if bits is not None else 'an unknown number of'} found"
            )
    names = {name for name, _, _ in required}
    extra = [name for name in ports if name not in names and name not in _POWER_PORTS]
    if extra:
        problems.append(f"module '{top}' has unsupported extra ports: {', '.join(extra)}")
    return problems


def _words(text: str) -> str:
    """Lower case, ``_`` and ``-`` as spaces, spaces collapsed."""
    return " ".join(re.sub(r"[_-]", " ", text.lower()).split())


def _same(pinout: str, port: str, description: str) -> bool:
    """Whether a pinout text and a Pin table row mean the same signal.

    Compared in lower case with ``_`` and ``-`` read as spaces: the pinout
    text equals the Port or the Description, or names the Port as words
    (``SPI SCLK`` and ``spi_sclk``; ``RX data`` and ``rx``).
    """
    text, name = _words(pinout), _words(port)
    if text in (name, _words(description)):
        return True
    return bool(name) and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text) is not None


def pin_problems(pinout: Mapping[str, Any], doc: str | None) -> list[str]:
    """Check the Pin table of tile-integration.md against ``info.yaml``'s pinout.

    Args:
        pinout: The ``pinout`` mapping of ``info.yaml``.
        doc: The text of tile-integration.md, or None when it is missing.

    Returns:
        Problems: the document or table missing, unknown or repeated pins,
        directions a pin cannot have, non-blank pinout entries without a row of
        the same meaning (:func:`_same`), and rows whose pinout entry is blank.
    """
    if doc is None:
        return [f"{TILE_INTEGRATION} is missing (the Pin table)"]
    rows = all_rows(find_tables(doc, PIN_HEADER))
    if not rows:
        return [f"{TILE_INTEGRATION} has no Pin table ({' | '.join(PIN_HEADER)})"]
    problems = []
    by_pin: dict[str, tuple[str, ...]] = {}
    valid = {"clk": ("in",), "rst_n": ("in",), "ena": ("in",)}
    for _, prefix, directions in _GROUPS:
        valid |= {f"{prefix}[{i}]": directions for i in range(8)}
    for row in rows:
        pin, port, _, direction, _ = row
        if pin not in valid:
            problems.append(f"Pin table: '{pin}' is not a Tiny Tapeout pin")
        elif pin in by_pin:
            problems.append(f"Pin table: {pin} has more than one row")
        elif direction not in valid[pin]:
            allowed = " or ".join(valid[pin])
            problems.append(f"Pin table: {pin} must have Direction {allowed}, not '{direction}'")
        by_pin.setdefault(pin, row)
    for key, prefix, _ in _GROUPS:
        for index in range(8):
            text = pinout.get(f"{key}[{index}]")
            pin = f"{prefix}[{index}]"
            row = by_pin.get(pin)
            if isinstance(text, str) and text.strip():
                if row is None:
                    problems.append(f"pinout {key}[{index}] '{text}' has no Pin table row {pin}")
                elif not _same(text, row[1], row[4]):
                    problems.append(
                        f"pinout {key}[{index}] '{text}' does not match the Pin table row {pin} "
                        f"(port {row[1]}: {row[4]})"
                    )
            elif row is not None:
                problems.append(f"Pin table row {pin} (port {row[1]}) has a blank pinout entry")
    return problems


def _port_for(
    text: str, prefix: str, directions: Sequence[str], ports: Sequence[Mapping[str, str]]
) -> Mapping[str, str] | None:
    """The external port of a pin: by the meaning of its text, else named after its bus.

    Only a port the pin's group can carry counts (an ``out`` port is never
    the port of a ``ui_in`` pin).
    """
    usable = [
        port
        for port in ports
        if port["Peer"].strip() == PEER_EXTERNAL
        and port["Direction"] in directions
        and port["Port"] not in TT_FIXED_PINS
    ]
    meant = (p for p in usable if _same(text, p["Port"], p.get("Description", "")))
    return next(meant, next((p for p in usable if p["Port"] == prefix), None))


def pinout_rows(
    pinout: Mapping[str, Any], ports: Iterable[Mapping[str, str]]
) -> list[tuple[str, str, str, str, str]]:
    """Build the Pin table rows ``info.yaml``'s pinout implies.

    A pin's Port and Block come from the project's Port table: the first
    row with Peer ``external`` whose Direction the pin can have and that the
    pinout text means (:func:`_same`: the text equals the port's name or
    description, or names the port as words), else such a row named after the
    pin's bus (``ui_in``, ``uo_out`` or ``uio``). A pin no port matches gets Port
    :data:`NO_PORT` and Block ``BLK-?``, which the Pin table rules refuse, so
    the gap cannot be overlooked: G5 ``tile_valid`` accepts only ports of the
    Port table.

    Args:
        pinout: The ``pinout`` mapping.
        ports: The Port table's rows (header-to-cell).

    Returns:
        ``(Pin, Port, Block, Direction, Description)`` per non-blank pin, then
        ``clk`` and ``rst_n``, the fixed Tiny Tapeout pins that need no
        Port-table row (a port named ``clk`` or ``rst_n`` gives the row its
        Block, and is never the port of another pin).
    """
    known = tuple(ports)
    rows = []
    for key, prefix, directions in _GROUPS:
        for index in range(8):
            text = pinout.get(f"{key}[{index}]")
            if isinstance(text, str) and text.strip():
                port = _port_for(text, prefix, directions, known)
                rows.append(
                    (
                        f"{prefix}[{index}]",
                        port["Port"] if port else NO_PORT,
                        port["Block"] if port else "BLK-?",
                        port["Direction"] if port else directions[-1],
                        text.strip(),
                    )
                )
    fixed = "fixed Tiny Tapeout pin: no Port-table row"
    owners = {port["Port"]: port["Block"] for port in reversed(known)}
    rows += [
        ("clk", "clk", owners.get("clk", "BLK-?"), "in", f"Tile clock ({fixed})"),
        ("rst_n", "rst_n", owners.get("rst_n", "BLK-?"), "in", f"Reset, active low ({fixed})"),
    ]
    return rows


def pinout_table(pinout: Mapping[str, Any], ports: Iterable[Mapping[str, str]] = ()) -> str:
    """Render the Pin table skeleton ``info.yaml``'s pinout implies, for review.

    Args:
        pinout: The ``pinout`` mapping.
        ports: The Port table's rows of microarch-spec.md.

    Returns:
        A Markdown Pin table of :func:`pinout_rows`; the designer fills the
        ``?`` ports and the ``BLK-?`` blocks.
    """
    return render_table(PIN_HEADER, pinout_rows(pinout, ports))


# --------------------------------------------------------------------------
# tt check
# --------------------------------------------------------------------------

#: The tt-support-tools commit whose precheck rules this module applies.
TT_TOOLS = "tt-support-tools a329b99"


class TileError(ValueError):
    """A tile command cannot run (unknown PDK, bad name, missing template)."""


def _read(path: Path) -> str | None:
    """Read a text file, None when missing or unreadable."""
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def _source_problems(root: Path, project: Mapping[str, Any]) -> tuple[list[str], tuple[str, ...]]:
    """Source files present, the top module found once and its ports; inputs read."""
    files = project.get("source_files")
    top = project.get("top_module")
    if not isinstance(files, list) or not isinstance(top, str):
        return [], ()
    problems: list[str] = []
    texts: dict[str, str] = {}
    for name in files:
        rel = f"{SRC_DIR}/{name}"
        text = _read(root / rel) if isinstance(name, str) else None
        if text is None:
            problems.append(f"Source file src/{name} is missing")
        else:
            texts[rel] = text
    holders = [rel for rel, text in texts.items() if top in find_modules(text)]
    if not holders:
        problems.append(
            f"Couldn't find verilog module '{top}' in any of the project's source files"
        )
    elif len(holders) > 1:
        problems.append(f"Top verilog module '{top}' found in multiple source files: "
                        f"{', '.join(holders)}")  # fmt: skip
    else:
        ports = module_ports(texts[holders[0]], top) or {}
        micro = project.get("tiles") == MICRO_TILE
        analog = isinstance(project.get("analog_pins"), int) and project["analog_pins"] > 0
        problems += port_problems(ports, top, micro, analog)
    return problems, tuple(texts)


def run_ttcheck(root: Path, pdk: str) -> et.Outcome:
    """Apply the Tiny Tapeout checks to the project's tile.

    Args:
        root: Project root.
        pdk: The tile's PDK (any name :func:`normalise_pdk` knows).

    Returns:
        The outcome of a ``ttcheck`` run: ``errors`` (messages), ``pdk``,
        ``tiles`` and ``top_module``; ok when there is no error.
    """
    name = normalise_pdk(pdk)
    errors = [] if name else [f"PDK '{pdk}' has no Tiny Tapeout shuttle ({', '.join(PDKS)})"]
    info_text = _read(root / INFO_YAML)
    data, parse = load_info(info_text) if info_text is not None else (None, [])
    if info_text is None:
        errors.append("Missing info.yaml file")
    elif parse:
        errors += parse
    else:
        errors += info_problems(data, PDKS[name].tiles if name else None)
    errors += info_md_problems(_read(root / INFO_MD))
    project = data.get("project") if isinstance(data, dict) else None
    project = project if isinstance(project, dict) else {}
    sources, read = _source_problems(root, project)
    errors += sources
    pinout = data.get("pinout") if isinstance(data, dict) else None
    doc = _read(root / TILE_INTEGRATION)
    errors += pin_problems(pinout if isinstance(pinout, dict) else {}, doc)
    candidates = (ec.CONFIG_PATH, INFO_YAML, INFO_MD, *read, TILE_INTEGRATION)
    inputs = tuple(rel for rel in candidates if (root / rel).is_file())
    results = {
        "errors": errors,
        "pdk": name or pdk,
        "tiles": project.get("tiles"),
        "top_module": project.get("top_module"),
    }
    params = {
        "target": ec.PILOT,
        "tool": "tt-precheck",
        "tool_version": TT_TOOLS,
        "pdk": name or pdk,
    }
    summary = f"tt check: {len(errors)} errors (pdk {name or pdk}, tiles {results['tiles']})"
    return et.Outcome("ttcheck", not errors, params, inputs, results, (*errors, summary))


# --------------------------------------------------------------------------
# tt init
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class InitResult:
    """What ``tt init`` did.

    Attributes:
        written: Files written, project-relative.
        skipped: Files that already existed and were kept.
        top: The top module name.
        pdk: The action PDK.
        config: ``added`` (the pilot target) or ``kept`` (a pilot target existed).
    """

    written: tuple[str, ...]
    skipped: tuple[str, ...]
    top: str
    pdk: str
    config: str


def top_name(name: str) -> str:
    """Return the top module for a project name (``tt_um_<name>``).

    Args:
        name: Lower-case letters, digits and ``_``; a ``tt_um_`` prefix is kept.

    Returns:
        The top module name.

    Raises:
        TileError: For another name.
    """
    if not _NAME.match(name):
        raise TileError(f"invalid name '{name}': use lower-case letters, digits and _")
    top = name if name.startswith("tt_um_") else f"tt_um_{name}"
    if top.startswith(MICRO_PREFIX):
        raise TileError(f"'{MICRO_PREFIX}' is reserved for micro tile containers")
    return top


def template_dir(plugin_root: Path, pdk: str) -> Path:
    """Return the vendored template folder of a PDK.

    Args:
        plugin_root: Plugin root (``skills/`` sits below it).
        pdk: A PDK :func:`normalise_pdk` knows.

    Returns:
        The folder.

    Raises:
        TileError: For an unknown PDK or a missing folder.
    """
    name = normalise_pdk(pdk)
    if name is None:
        known = ", ".join(sorted({*PDKS, *ALIASES}))
        raise TileError(f"unknown PDK '{pdk}': use one of {known}")
    folder = plugin_root / TEMPLATES / PDKS[name].family
    if not (folder / "info.yaml").is_file():
        raise TileError(f"the {PDKS[name].family} template is missing from {folder}")
    return folder


def _template_files(folder: Path) -> list[str]:
    """Every file of a template folder, relative, sorted (dot files included)."""
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*") if p.is_file())


#: The template's top source file; ``tt init`` names it after the top module instead.
EXAMPLE_SOURCE = "project.v"
#: Template files that name the top module or its source file.
_ADAPTED = ("info.yaml", f"src/{EXAMPLE_SOURCE}", "test/tb.v", "test/Makefile")


def _destination(rel: str, top: str) -> str:
    """Where a template file goes: ``src/project.v`` becomes ``src/<top>.v``."""
    return f"src/{top}.v" if rel == f"src/{EXAMPLE_SOURCE}" else rel


def _adapt(rel: str, text: str, top: str) -> str:
    """Give a template file the project's top module and top file names.

    The top source is written as ``src/<top>.v`` (Verilator's DECLFILENAME
    rule wants the file named after its module), so ``info.yaml``
    (``top_module`` and ``source_files``), ``test/Makefile``
    (``PROJECT_SOURCES``), ``test/tb.v`` (the instance) and the source itself
    change with it.
    """
    source = f"{top}.v"
    if rel == "info.yaml":
        text = ty.set_value(text, ("project", "top_module"), top)
        return text.replace(f'- "{EXAMPLE_SOURCE}"', f'- "{source}"')
    if rel == "test/Makefile":
        return text.replace(f"PROJECT_SOURCES = {EXAMPLE_SOURCE}", f"PROJECT_SOURCES = {source}")
    return text.replace(EXAMPLE_TOP, top)


def pilot_target(top: str, pdk: str) -> ec.Target:
    """Return the ``pilot`` target ``tt init`` adds to ``eda/config.toml``.

    Args:
        top: The tile's top module.
        pdk: The action PDK.

    Returns:
        The target: the template's sources, test folder and an SDC path.
    """
    return ec.Target(
        name=ec.PILOT,
        top=top,
        sources=(f"{SRC_DIR}/*.v",),
        include_dirs=(SRC_DIR,),
        sdc="constraints/sdc/pilot.sdc",
        sim_dirs=(f"{TILE_DIR}/test",),
        pdk=pdk,
    )


def init_tile(root: Path, plugin_root: Path, pdk: str, name: str) -> InitResult:
    """Copy the vendored template into ``pilot/tt/`` and add the ``pilot`` target.

    Existing files are never overwritten. The top source is written as
    ``src/<top>.v`` instead of ``src/project.v``, and ``info.yaml``,
    ``test/Makefile`` and ``test/tb.v`` name the project's top module and
    file instead of ``tt_um_example`` and ``project.v``.

    Args:
        root: Project root.
        plugin_root: Plugin root.
        pdk: The tile's PDK.
        name: The project name (``tt_um_<name>``).

    Returns:
        What was written and kept.

    Raises:
        TileError: For a bad name or PDK, or a missing template.
        ConfigError: When an existing ``eda/config.toml`` is invalid.
    """
    top = top_name(name)
    folder = template_dir(plugin_root, pdk)
    action = normalise_pdk(pdk) or pdk
    config_path = root / ec.CONFIG_PATH
    current = _read(config_path) if config_path.is_file() else None
    has_pilot = current is not None and any(
        target.name == ec.PILOT for target in ec.loads(current).targets
    )
    written: list[str] = []
    skipped: list[str] = []
    for rel in _template_files(folder):
        out = f"{TILE_DIR}/{_destination(rel, top)}"
        dest = root / out
        if dest.exists():
            skipped.append(out)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = (folder / rel).read_bytes()
        if rel in _ADAPTED:
            data = _adapt(rel, data.decode("utf-8"), top).encode("utf-8")
        dest.write_bytes(data)
        written.append(out)
    if not has_pilot:
        config_path.parent.mkdir(parents=True, exist_ok=True)
        config_path.write_text(ec.add_target(current, pilot_target(top, action)), encoding="utf-8")
        written.append(ec.CONFIG_PATH)
    return InitResult(tuple(written), tuple(skipped), top, action, "kept" if has_pilot else "added")


# --------------------------------------------------------------------------
# tt workflows
# --------------------------------------------------------------------------

#: The workflows ``tt workflows --write`` writes at the project root.
WORKFLOWS: tuple[str, ...] = (".github/workflows/tt-test.yaml", ".github/workflows/tt-gds.yaml")
_COPY_STEP = """\
      - name: Copy the tile to the workspace root
        shell: bash
        run: |
          # The GDS action and the tests read a Tiny Tapeout project at the root.
          rm -rf src test docs info.yaml
          cp -R pilot/tt/info.yaml pilot/tt/src pilot/tt/test pilot/tt/docs .
          cp pilot/tt/LICENSE LICENSE
"""


def _uses(text: str, action: str) -> str:
    """The ``uses:`` reference of an action in a template workflow."""
    match = re.search(rf"uses:\s*({re.escape(action)}@\S+)", text)
    if not match:
        raise TileError(f"the template workflows do not use {action}")
    return match.group(1)


def workflow_texts(plugin_root: Path, pdk: str) -> dict[str, str]:
    """Write the project-root workflows of the pilot tile.

    The steps and action versions are those of the vendored template's
    ``test.yaml`` and ``gds.yaml``; a copy step puts ``pilot/tt/`` at the
    workspace root first, and both run on pushes that touch ``pilot/tt/``.

    Args:
        plugin_root: Plugin root.
        pdk: The tile's PDK.

    Returns:
        Project-relative path to YAML text, for :data:`WORKFLOWS`.

    Raises:
        TileError: For an unknown PDK or a template without the expected steps.
    """
    folder = template_dir(plugin_root, pdk)
    spec = PDKS[normalise_pdk(pdk) or ""]
    test = (folder / ".github/workflows/test.yaml").read_text(encoding="utf-8")
    checkout = _uses(test, "actions/checkout")
    python = _uses(test, "actions/setup-python")
    summary = _uses(test, "test-summary/action")
    upload = _uses(test, "actions/upload-artifact")
    action = f"TinyTapeout/tt-gds-action@{spec.tag}"
    header = (
        f"# Generated by npu-eda tt workflows from the Tiny Tapeout {spec.family} template\n"
        f"# ({action}, pdk {spec.name}). The project keeps its tile in pilot/tt/; each job\n"
        "# copies it to the workspace root, where the template's steps expect it.\n"
    )
    trigger = (
        'on:\n  push:\n    paths:\n      - "pilot/tt/**"\n'
        '      - ".github/workflows/{name}.yaml"\n  workflow_dispatch:\n'
    )
    checkout_step = (
        f"      - name: Checkout repo\n        uses: {checkout}\n"
        "        with:\n          submodules: recursive\n\n"
    )
    test_yaml = (
        header + "name: tt-test\n\n" + trigger.format(name="tt-test") + "\njobs:\n  test:\n"
        f"    runs-on: {spec.runner}\n    steps:\n" + checkout_step + _COPY_STEP + "\n"
        "      - name: Install iverilog\n        shell: bash\n"
        "        run: sudo apt-get update && sudo apt-get install -y iverilog\n\n"
        f"      - name: Setup python\n        uses: {python}\n        with:\n"
        "          python-version: '3.11'\n\n"
        "      - name: Install Python packages\n        shell: bash\n"
        "        run: pip install -r test/requirements.txt\n\n"
        "      - name: Run tests\n        run: |\n          cd test\n          make clean\n"
        "          make\n          # make may succeed when tests fail: check results.xml\n"
        "          python -m cocotb_tools.check_results results.xml\n\n"
        f"      - name: Test Summary\n        uses: {summary}\n        with:\n"
        '          paths: "test/results.xml"\n        if: always()\n\n'
        f"      - name: Upload waveform and test results\n        if: success() || failure()\n"
        f"        uses: {upload}\n        with:\n          name: test-results\n"
        "          path: |\n            test/tb.fst\n            test/results.xml\n"
        "            test/output/*\n"
    )
    gds_yaml = (
        header + "name: tt-gds\n\n" + trigger.format(name="tt-gds") + "\njobs:\n  gds:\n"
        f"    runs-on: {spec.runner}\n    steps:\n" + checkout_step + _COPY_STEP + "\n"
        f"      - name: Build GDS\n        uses: {action}\n        with:\n"
        f"          pdk: {spec.name}\n\n"
        f"  precheck:\n    needs: gds\n    runs-on: {spec.runner}\n    steps:\n"
        "      - name: Run Tiny Tapeout Precheck\n"
        f"        uses: TinyTapeout/tt-gds-action/precheck@{spec.tag}\n\n"
        f"  gl_test:\n    needs: gds\n    runs-on: {spec.runner}\n    steps:\n"
        + checkout_step
        + _COPY_STEP
        + "\n      - name: GL test\n"
        f"        uses: TinyTapeout/tt-gds-action/gl_test@{spec.tag}\n"
    )
    return {WORKFLOWS[0]: test_yaml, WORKFLOWS[1]: gds_yaml}
