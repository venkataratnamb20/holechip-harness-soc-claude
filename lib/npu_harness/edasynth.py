"""Quick synthesis runs: Yosys cell counts, area (liberty or estimate) and the tile fit (§5.4).

``npu-eda synth`` reads the target's sources into Yosys and runs

```text
read_verilog [-sv] -D<def>… -I<dir>… <sources>   # one per run of files of one language
design -save npu_read
synth -flatten -top <top>
tee -q -o <generic.json> stat -json
# with a liberty file (--liberty, or liberty in the target):
dfflibmap -liberty <lib>; abc -liberty <lib>; opt_clean
tee -q -o <mapped.json> stat -json -liberty <lib>
# the per-module statistics, from the same sources without flattening:
design -load npu_read
synth -top <top>                                 # then the liberty mapping, when there is one
tee -q -o <modules.json> stat -json [-liberty <lib>]
```

The second pass changes none of the flat numbers. It gives ``modules``: the
cells and the area of every module with the instances below it
(:func:`module_areas`), by the same area method (the estimate's typical
cells, or the ``area`` of each liberty cell, :func:`liberty_areas`). G5 judges
the tile fit on the flat area; the module areas are what a reviewer compares
with the block budgets.

The generic netlist gives the cell counts (``$scopeinfo`` left out), the
flops, the latches and the blackboxes (cells of a module type rather than a
Yosys gate: hard macros, which the target declares in ``macros``). The area
is the liberty ``stat`` area (``area_method = "liberty"``), else the
**estimate**: each generic gate counted as the smallest typical standard cell
of the PDK that implements it (:data:`CELL_AREAS`, :func:`cell_classes`;
blackboxes count 0; any other Yosys cell counts as a 2-input mux, on the
pessimistic side). Quick synthesis is untimed, so the SDC is not read.

Typical cell areas (µm², the cell's footprint, read 2026-12-17):

* ``sky130A``: ``sky130_fd_sc_hd`` drive-1 cells, LEF ``SIZE`` (width ×
  2.72 µm row) of ``google/skywater-pdk-libs-sky130_fd_sc_hd``
  ``cells/<name>/sky130_fd_sc_hd__<name>_1.lef``: inv 1.38 → 3.7536, buf
  3.7536, nand2 3.7536, nor2 3.7536, and2 2.30 → 6.256, or2 6.256, xor2
  3.22 → 8.7584, xnor2 8.7584, mux2 4.14 → 11.2608, a21oi 1.84 → 5.0048,
  o21ai 5.0048, a22oi 2.76 → 7.5072, o22ai 2.30 → 6.256, dfxtp 7.36 →
  20.0192, dfrtp 9.20 → 25.024, dfbbp 11.96 → 32.5312, dlxtp 5.52 → 15.0144.
* ``ihp-sg13g2`` and ``ihp-sg13cmos5l``: the ``area`` of
  ``sg13g2_stdcell_typ_1p20V_25C.lib`` and ``sg13cmos5l_stdcell_typ_1p20V_25C.lib``
  (``IHP-GmbH/IHP-Open-PDK``, identical for these cells): inv_1 5.4432,
  buf_1 7.2576, nand2_1 7.2576, nor2_1 7.2576, and2_1 9.072, or2_1 9.072,
  xor2_1 14.5152, xnor2_1 14.5152, mux2_1 18.144, a21oi_1 9.072, o21ai_1
  9.072, a22oi_1 10.8486 (also for OAI22: the library has no o22ai),
  dfrbpq_1 48.9888 (every flop: the library has no flop without reset),
  sdfbbp_1 63.504 (its only set-and-reset flop), dlhq_1 30.8448.
* ``gf180mcuD``: ``gf180mcu_fd_sc_mcu7t5v0`` (the library Tiny Tapeout's
  ``tech.py`` synthesises with) LEF ``SIZE`` (width × 3.92 µm row) of
  ``google/globalfoundries-pdk-libs-gf180mcu_fd_sc_mcu7t5v0``: inv_1 2.24 →
  8.7808, buf_1 3.36 → 13.1712, nand2_1 2.80 → 10.976, nor2_1 13.1712,
  and2_1 4.48 → 17.5616, or2_1 17.5616, xor2_1 6.72 → 26.3424, xnor2_1 7.28
  → 28.5376, mux2_1 7.28 → 28.5376, aoi21_1 17.5616, oai21_1 17.5616,
  aoi22_1 5.04 → 19.7568, oai22_1 5.60 → 21.952, dffq_1 16.24 → 63.6608,
  dffrnq_1 19.04 → 74.6368, dffrsnq_1 21.84 → 85.6128, latq_1 11.20 → 43.904.

The estimate is a cell-area sum, before placement: the tile fit keeps
``tile_area_headroom_pct`` (40 % by default, the Tiny Tapeout default
placement density being 60 %) free for that. Pin a real liberty file in the
project (``liberty`` in the target) to replace it.

The ``synth`` results (contract §5.1): ``top``, ``cells`` (by type),
``total_cells``, ``flops``, ``latches``, ``blackboxes`` (sorted module names),
``area_um2``, ``area_method``, ``tile_area_um2`` (the ``pilot`` target: the
die box of ``info.yaml``'s ``tiles`` on the target's PDK, :mod:`tttile`),
``fill_pct``, ``fits`` (``area_um2 ≤ tile_area_um2 × (1 − headroom / 100)``;
null without a tile) and ``modules`` (``{module, cells, area_um2}`` per
module, largest first; empty when the second pass gave no statistics). The
run is ok when Yosys succeeded, there is no latch and no undeclared blackbox,
and the pilot's area is known and fits.
"""

from __future__ import annotations

import json
import re
import tempfile
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path, PurePosixPath
from typing import Any

from npu_harness import edaconfig as ec
from npu_harness import edalint as el
from npu_harness import edatools as et
from npu_harness import gates
from npu_harness import tttile as tt
from npu_harness import ttyaml as ty

#: Seconds Yosys may run.
TIMEOUT = 1800.0
#: The G5 default of ``tile_area_headroom_pct`` (contract §6).
DEFAULT_HEADROOM = 40.0
TT_INFO = "pilot/tt/info.yaml"

#: The standard-cell classes the estimate counts.
CLASSES: tuple[str, ...] = (
    "inv",
    "buf",
    "nand2",
    "nor2",
    "and2",
    "or2",
    "xor2",
    "xnor2",
    "mux2",
    "aoi21",
    "oai21",
    "aoi22",
    "oai22",
    "dff",
    "dffr",
    "dffsr",
    "latch",
)


def _areas(values: Sequence[float]) -> Mapping[str, float]:
    """Pair :data:`CLASSES` with one PDK's areas."""
    return dict(zip(CLASSES, values, strict=True))


_IHP = _areas(
    (5.4432, 7.2576, 7.2576, 7.2576, 9.072, 9.072, 14.5152, 14.5152, 18.144, 9.072, 9.072)
    + (10.8486, 10.8486, 48.9888, 48.9888, 63.504, 30.8448)
)
#: Typical cell area per class and PDK, µm² (sources in the module docstring).
CELL_AREAS: Mapping[str, Mapping[str, float]] = {
    "sky130A": _areas(
        (3.7536, 3.7536, 3.7536, 3.7536, 6.256, 6.256, 8.7584, 8.7584, 11.2608, 5.0048)
        + (5.0048, 7.5072, 6.256, 20.0192, 25.024, 32.5312, 15.0144)
    ),
    "ihp-sg13g2": _IHP,
    "ihp-sg13cmos5l": _IHP,
    "gf180mcuD": _areas(
        (8.7808, 13.1712, 10.976, 13.1712, 17.5616, 17.5616, 26.3424, 28.5376, 28.5376)
        + (17.5616, 17.5616, 19.7568, 21.952, 63.6608, 74.6368, 85.6128, 43.904)
    ),
}

_CLASS_RULES: tuple[tuple[re.Pattern[str], tuple[str, ...]], ...] = tuple(
    (re.compile(pattern), classes)
    for pattern, classes in (
        (r"\$_NOT_", ("inv",)),
        (r"\$_T?BUF_", ("buf",)),
        (r"\$_NAND_", ("nand2",)),
        (r"\$_NOR_", ("nor2",)),
        (r"\$_(?:AND|ANDNOT)_", ("and2",)),
        (r"\$_(?:OR|ORNOT)_", ("or2",)),
        (r"\$_XOR_", ("xor2",)),
        (r"\$_XNOR_", ("xnor2",)),
        (r"\$_N?MUX_", ("mux2",)),
        (r"\$_MUX4_", ("mux2",) * 3),
        (r"\$_MUX8_", ("mux2",) * 7),
        (r"\$_MUX16_", ("mux2",) * 15),
        (r"\$_AOI3_", ("aoi21",)),
        (r"\$_OAI3_", ("oai21",)),
        (r"\$_AOI4_", ("aoi22",)),
        (r"\$_OAI4_", ("oai22",)),
        (r"\$_DFF_[NP]_", ("dff",)),
        (r"\$_DFF_[NP]{2}[01]_", ("dffr",)),
        (r"\$_DFFE_[NP]{2}_", ("dff", "mux2")),
        (r"\$_DFFE_[NP]{2}[01][NP]_", ("dffr", "mux2")),
        (r"\$_SDFF_[NP]{2}[01]_", ("dff", "and2")),
        (r"\$_SDFFC?E_[NP]{2}[01][NP]_", ("dff", "mux2", "and2")),
        (r"\$_DFFSR_[NP]{3}_", ("dffsr",)),
        (r"\$_DFFSRE_[NP]{4}_", ("dffsr", "mux2")),
        (r"\$_ALDFF_[NP]{2}_", ("dffsr",)),
        (r"\$_ALDFFE_[NP]{3}_", ("dffsr", "mux2")),
        (r"\$_DLATCH_[NP]_", ("latch",)),
        (r"\$_DLATCH_[NP]{2}[01]_", ("latch", "and2")),
        (r"\$_DLATCHSR_[NP]{3}_", ("latch", "and2", "or2")),
        (r"\$_SR_[NP]{2}_", ("latch",)),
    )
)
#: A gate-level Yosys flop type.
FLOP_TYPE = re.compile(r"^\$_(?:DFF|DFFE|SDFF|SDFFE|SDFFCE|DFFSR|DFFSRE|ALDFF|ALDFFE)_")
_COARSE_FLOPS = frozenset(
    {"$dff", "$dffe", "$adff", "$adffe", "$sdff", "$sdffe", "$sdffce", "$dffsr", "$dffsre"}
    | {"$aldff", "$aldffe"}
)
_LATCH = re.compile(r"^\$_(?:DLATCH|DLATCHSR|SR)_")
_COARSE_LATCHES = frozenset({"$dlatch", "$adlatch", "$dlatchsr", "$sr"})
_LIB_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
_LIB_CELL = re.compile(r"\bcell\s*\(\s*\"?(?P<name>[^\"()\s]+)\"?\s*\)\s*\{")
_LIB_AREA = re.compile(r"\barea\s*:\s*(?P<value>[0-9.]+(?:[eE][-+]?[0-9]+)?)")
_WARNING = re.compile(r"^Warning:")
_ERROR = re.compile(r"\bERROR:")
#: Yosys's error for a cell whose module no file it read declares.
_MISSING = re.compile(r"ERROR: Module `\\?([^']+)' referenced in module ")


class SynthError(ValueError):
    """A synthesis run cannot be set up (no cell areas, a missing liberty)."""


# --------------------------------------------------------------------------
# Cells and area
# --------------------------------------------------------------------------


def cell_classes(cell_type: str) -> tuple[str, ...]:
    """Return the standard cells the estimate counts for one Yosys cell type.

    Args:
        cell_type: A Yosys cell type (``$_AND_`` …) or a module name.

    Returns:
        The classes of :data:`CLASSES`; empty for a module (blackbox), one
        ``mux2`` for a Yosys cell the table does not know.
    """
    if not cell_type.startswith("$"):
        return ()
    return next(
        (classes for pattern, classes in _CLASS_RULES if pattern.fullmatch(cell_type)),
        ("mux2",),
    )


def generic_cells(stat: Mapping[str, Any]) -> dict[str, int]:
    """Return the cells by type of a ``stat -json`` document.

    Args:
        stat: The parsed JSON.

    Returns:
        Cell type to count, ``$scopeinfo`` left out.
    """
    design = stat.get("design", {})
    by_type = design.get("num_cells_by_type", {}) if isinstance(design, dict) else {}
    return {kind: int(n) for kind, n in sorted(by_type.items()) if kind != "$scopeinfo"}


def flop_count(cells: Mapping[str, int]) -> int:
    """Count the flops among cells (one per cell of a flop type)."""
    return sum(n for kind, n in cells.items() if FLOP_TYPE.match(kind) or kind in _COARSE_FLOPS)


def latch_count(cells: Mapping[str, int]) -> int:
    """Count the latches among cells."""
    return sum(n for kind, n in cells.items() if _LATCH.match(kind) or kind in _COARSE_LATCHES)


def blackboxes(cells: Mapping[str, int]) -> list[str]:
    """List the module types left as cells (blackboxes), sorted."""
    return sorted(kind for kind in cells if not kind.startswith("$"))


def estimate_area(cells: Mapping[str, int], pdk: str) -> float | None:
    """Estimate the cell area of a generic netlist on a PDK.

    Args:
        cells: Cell type to count.
        pdk: A PDK :func:`tttile.normalise_pdk` knows.

    Returns:
        Square micrometres, or None when the PDK has no area table.
    """
    name = tt.normalise_pdk(pdk)
    table = CELL_AREAS.get(name or "")
    if table is None:
        return None
    return sum(n * sum(table[c] for c in cell_classes(kind)) for kind, n in cells.items())


def estimate_cell_area(pdk: str) -> Callable[[str], float]:
    """Return the estimate's area of one cell of a type on a PDK.

    Args:
        pdk: A PDK with an area table (:data:`CELL_AREAS`).

    Returns:
        Cell type to µm²: the typical cells of :func:`cell_classes`, 0 for a
        blackbox, as :func:`estimate_area` counts them.
    """
    table = CELL_AREAS[tt.normalise_pdk(pdk) or ""]
    return lambda kind: sum(table[name] for name in cell_classes(kind))


def liberty_areas(text: str) -> dict[str, float]:
    """Read the cell areas of a liberty file.

    Args:
        text: The liberty file.

    Returns:
        Cell name to its ``area``, for every ``cell (<name>) { … area : <n> ; … }``
        outside a comment; a cell without an area is left out.
    """
    code = _LIB_COMMENT.sub(" ", text)
    cells = list(_LIB_CELL.finditer(code))
    ends = [*(match.start() for match in cells[1:]), len(code)]
    found = {}
    for match, end in zip(cells, ends, strict=False):
        area = _LIB_AREA.search(code, match.end(), end)
        if area:
            found[match["name"]] = float(area["value"])
    return found


def liberty_cell_area(areas: Mapping[str, float]) -> Callable[[str], float]:
    """Return the area of one cell of a type from a liberty file's areas.

    Args:
        areas: What :func:`liberty_areas` read.

    Returns:
        Cell type to µm²; 0 for a cell the library gives no area (a blackbox,
        an unmapped Yosys cell), as Yosys's ``stat -liberty`` counts it.
    """
    return lambda kind: areas.get(kind, 0.0)


def module_areas(
    stat: Mapping[str, Any], top: str, area_of: Callable[[str], float]
) -> list[dict[str, Any]]:
    """Return the cells and area of every module of a hierarchy-preserving netlist.

    A module's numbers hold its own cells and those of every instance below
    it, each instance counted once per instantiation, so a block's wrapper
    module carries the block and the top carries the design. The netlist is
    synthesized without flattening, so the modules were not optimised across
    their boundaries: the top's area differs a little, either way, from the
    flat ``area_um2`` the tile fit uses.

    Args:
        stat: ``stat -json`` of the netlist (its ``modules``; names with or
            without Yosys's leading backslash).
        top: The top module.
        area_of: Area of one cell of a type (:func:`estimate_cell_area`,
            :func:`liberty_cell_area`).

    Returns:
        ``{module, cells, area_um2}`` for the top and every module reachable
        from it, largest area first, then by name; empty when the statistics
        do not hold the top.
    """
    listed = stat.get("modules")
    raw = listed if isinstance(listed, dict) else {}
    own = {
        name.removeprefix("\\"): {
            kind: int(n)
            for kind, n in (body.get("num_cells_by_type") or {}).items()
            if kind != "$scopeinfo"
        }
        for name, body in raw.items()
    }
    totals: dict[str, tuple[int, float]] = {}

    def total(name: str) -> tuple[int, float]:
        if name not in totals:
            cells, area = 0, 0.0
            for kind, count in own[name].items():
                one_cells, one_area = total(kind) if kind in own else (1, area_of(kind))
                cells += count * one_cells
                area += count * one_area
            totals[name] = (cells, area)
        return totals[name]

    if top not in own:
        return []
    total(top)
    rows = [
        {"module": name, "cells": cells, "area_um2": round(area, 4)}
        for name, (cells, area) in totals.items()
    ]
    return sorted(rows, key=lambda row: (-row["area_um2"], row["module"]))


def modules_line(top: str, modules: Sequence[Mapping[str, Any]], shown: int = 5) -> str:
    """Summarise the largest modules below the top for a terminal.

    Args:
        top: The top module.
        modules: What :func:`module_areas` returned.
        shown: How many modules to name.

    Returns:
        ``modules by area (each with the instances below it): <m> <area> µm²
        (<n> cells), …``, or an empty string when the top holds no module.
    """
    below = [row for row in modules if row["module"] != top][:shown]
    if not below:
        return ""
    parts = (f"{row['module']} {row['area_um2']:g} µm² ({row['cells']} cells)" for row in below)
    return "modules by area (each with the instances below it): " + ", ".join(parts)


def synth_results(
    top: str,
    cells: Mapping[str, int],
    area: float | None,
    method: str,
    tile: float | None,
    headroom: float,
    modules: Sequence[Mapping[str, Any]] = (),
) -> dict[str, Any]:
    """Build the ``synth`` results of contract §5.1.

    Args:
        top: The top module.
        cells: Generic cells by type.
        area: Area in µm², or None when unknown.
        method: ``liberty`` or ``estimate``.
        tile: The tile's die area in µm², or None without a tile.
        headroom: Share of the tile kept free, in percent.
        modules: The per-module cells and area (:func:`module_areas`).

    Returns:
        ``{top, cells, total_cells, flops, latches, blackboxes, area_um2,
        area_method, tile_area_um2, fill_pct, fits, modules}``.
    """
    known = area is not None and tile is not None
    fill = round(area / tile * 100, 4) if known else None
    fits = (area <= tile * (1 - headroom / 100)) if known else None
    return {
        "top": top,
        "cells": dict(cells),
        "total_cells": sum(cells.values()),
        "flops": flop_count(cells),
        "latches": latch_count(cells),
        "blackboxes": blackboxes(cells),
        "area_um2": round(area, 4) if area is not None else None,
        "area_method": method,
        "tile_area_um2": tile,
        "fill_pct": fill,
        "fits": fits,
        "modules": [dict(row) for row in modules],
    }


def quote_arg(text: str) -> str:
    """Quote a Yosys script argument that holds a space.

    Args:
        text: The argument.

    Returns:
        The argument, in double quotes when it holds white space.
    """
    return f'"{text}"' if any(char.isspace() for char in text) else text


def read_commands(target: ec.Target, sources: Sequence[str]) -> list[str]:
    """Write the ``read_verilog`` commands of a target, each file in its own language.

    Yosys reads one command in one language, so the sources are read in
    order, in runs of the same language (:func:`npu_harness.edaconfig.file_language`:
    ``.sv`` and ``.svh`` with ``-sv``, the rest as the target says). Macros
    and packages a file defines stay known to the commands after it.

    Args:
        target: The target (language, defines, include folders).
        sources: Its sources, project-relative.

    Returns:
        One ``read_verilog [-sv] -D… -I… <files>`` per run of files.
    """
    options = [f"-D{define}" for define in target.defines]
    options += [f"-I{folder}" for folder in target.include_dirs]
    groups: list[tuple[bool, list[str]]] = []
    for source in sources:
        sv = ec.file_language(source, target.language) == "systemverilog"
        if groups and groups[-1][0] == sv:
            groups[-1][1].append(source)
        else:
            groups.append((sv, [source]))
    return [
        " ".join(
            quote_arg(part) for part in ("read_verilog", *(["-sv"] if sv else []), *options, *files)
        )
        for sv, files in groups
    ]


def missing_module_notes(
    root: Path, target: ec.Target, sources: Sequence[str], output: str
) -> list[str]:
    """Explain the modules Yosys could not find among a target's sources.

    Yosys resolves a module only from the files it is given, so a module in
    a file that ``sources`` leaves out ends the run with "Module <name>
    referenced in module … is not part of the design".

    Args:
        root: Project root.
        target: The target.
        sources: Its expanded sources.
        output: Yosys's messages.

    Returns:
        One note per missing module: the file outside the sources that
        declares it (looked for in the include folders and beside the
        sources, :func:`npu_harness.edalint.outside_message`), or that no
        such file was found. Nothing for a module a source does declare.
    """
    listed = set(sources)
    folders = dict.fromkeys(
        (*target.include_dirs, *(PurePosixPath(source).parent.as_posix() for source in sources))
    )
    candidates = [
        rel
        for folder in folders
        for path in sorted((root / folder).glob("*"))
        if path.suffix in (".v", ".sv") and path.is_file()
        for rel in [PurePosixPath(folder, path.name).as_posix()]
        if rel not in listed and not ec.is_work_file(rel)
    ]
    notes = []
    for name in dict.fromkeys(_MISSING.findall(output)):
        if any(name in el.declared_in(root, source)[0] for source in sources):
            continue
        home = next((rel for rel in candidates if name in el.declared_in(root, rel)[0]), None)
        notes.append(
            el.outside_message(target.name, (name,), home)
            if home
            else f"module {name} is not declared by any source of target {target.name}: add "
            f"its file to `sources` in {ec.CONFIG_PATH}"
        )
    return notes


def yosys_script(
    target: ec.Target,
    sources: Sequence[str],
    generic: str,
    mapped: str | None,
    liberty: str | None,
    modules: str | None = None,
) -> str:
    """Write the Yosys script of a quick synthesis.

    The flat netlist comes first and is what the run judges. With
    ``modules`` the sources read are saved before it and synthesized a second
    time without flattening, mapped the same way, for the per-module
    statistics; the flat numbers are those of a script without that pass.

    Args:
        target: The target.
        sources: Its sources, project-relative (Yosys runs in the root).
        generic: Where ``stat -json`` of the generic netlist goes.
        mapped: Where ``stat -json -liberty`` goes (liberty mode), or None.
        liberty: The liberty file (project-relative), or None.
        modules: Where ``stat -json`` of the hierarchy-preserving netlist
            goes, or None to leave that pass out.

    Returns:
        The script.
    """
    lib = quote_arg(liberty) if mapped and liberty else None
    mapping = [f"dfflibmap -liberty {lib}", f"abc -liberty {lib}", "opt_clean"] if lib else []
    stat = f"stat -json -liberty {lib}" if lib else "stat -json"
    lines = [
        *read_commands(target, sources),
        *(["design -save npu_read"] if modules else []),
        f"synth -flatten -top {target.top}",
        f"tee -q -o {quote_arg(generic)} stat -json",
        *mapping,
        *([f"tee -q -o {quote_arg(mapped or '')} {stat}"] if lib else []),
    ]
    if modules:
        lines += [
            "design -load npu_read",
            f"synth -top {target.top}",
            *mapping,
            f"tee -q -o {quote_arg(modules)} {stat}",
        ]
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------
# Edge
# --------------------------------------------------------------------------


def gate_headroom(root: Path, plugin_root: Path) -> float:
    """Return G5's ``tile_area_headroom_pct`` (project over plugin, raised only).

    Args:
        root: Project root.
        plugin_root: Plugin root (``config/gates.toml``).

    Returns:
        The param, or :data:`DEFAULT_HEADROOM` when G5 does not define it or
        the gate configuration cannot be read.
    """
    try:
        defs = gates.read_gates(root, plugin_root)
    except (gates.GateError, OSError):
        return DEFAULT_HEADROOM
    g5 = gates.gate_by_id(defs, "G5")
    value = g5.params.get("tile_area_headroom_pct") if g5 else None
    return float(value) if value is not None else DEFAULT_HEADROOM


def _tile(root: Path, target: ec.Target) -> tuple[float | None, list[str], tuple[str, ...]]:
    """The pilot tile's die area, problems, and the inputs read."""
    if target.name != ec.PILOT:
        return None, [], ()
    path = root / TT_INFO
    if not path.is_file():
        return None, [f"{TT_INFO} is missing; the tile area is unknown"], ()
    try:
        info = ty.load(path.read_text(encoding="utf-8"))
    except (ty.YamlError, UnicodeDecodeError) as exc:
        return None, [f"{TT_INFO}: {exc}"], (TT_INFO,)
    project = info.get("project") if isinstance(info, dict) else None
    tiles = project.get("tiles") if isinstance(project, dict) else None
    area = tt.tile_area_um2(target.pdk, str(tiles))
    if area is None:
        return None, [f"tiles '{tiles}' is not a {target.pdk} tile"], (TT_INFO,)
    return area, [], (TT_INFO,)


def _liberty(root: Path, target: ec.Target, liberty: str | None) -> str | None:
    """The liberty file to map with (option over target), checked."""
    chosen = liberty if liberty is not None else (target.liberty or None)
    if chosen is None:
        if tt.normalise_pdk(target.pdk) not in CELL_AREAS:
            known = ", ".join(CELL_AREAS)
            raise SynthError(
                f"no cell areas for PDK '{target.pdk}': give --liberty or set pdk to one of "
                f"{known} in {ec.CONFIG_PATH}"
            )
        return None
    problem = ec.path_problem(chosen)
    if problem:
        raise SynthError(f"liberty '{chosen}' {problem}")
    if not (root / chosen).is_file():
        raise SynthError(f"liberty {chosen} is missing (a project-relative file)")
    return chosen


def _read_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    """Read a stat JSON file: ``(document, None)`` or ``(None, problem)``."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return None, f"yosys stat output is not valid JSON: {exc}"
    return (data, None) if isinstance(data, dict) else (None, "yosys stat output is not an object")


def run_yosys(
    root: Path, exe: str, script: str, scratch: Path, env: Mapping[str, str], timeout: float
) -> tuple[bool, list[str]]:
    """Run a Yosys script in the project root.

    Args:
        root: Project root (the working directory: sources are relative).
        exe: The yosys program.
        script: The script, written to ``<scratch>/synth.ys``.
        scratch: A temporary folder.
        env: Environment.
        timeout: Seconds Yosys may run.

    Returns:
        ``(succeeded, messages)``: Yosys's warnings (at most 20) and, on
        failure, why: the first lines it printed and every ``ERROR:`` line
        after them.
    """
    (scratch / "synth.ys").write_text(script, encoding="utf-8")
    done = et.run([exe, "-q", "-s", str(scratch / "synth.ys")], root, env, timeout)
    if done is None:
        return False, ["yosys could not start"]
    if done.timed_out:
        return False, [f"yosys timed out after {timeout:g} s"]
    warnings = [line for line in done.output.splitlines() if _WARNING.match(line)][:20]
    if done.code != 0:
        first = et.excerpt(done.output, 12)
        errors = [line.rstrip() for line in done.output.splitlines() if _ERROR.search(line)]
        later = [line for line in errors if line not in first.splitlines()]
        return False, [*warnings, "\n".join([f"yosys exited {done.code}: {first}", *later])]
    return True, warnings


def run_synth(
    root: Path,
    target: ec.Target,
    box: et.Toolbox,
    headroom: float = DEFAULT_HEADROOM,
    liberty: str | None = None,
    timeout: float = TIMEOUT,
) -> et.Outcome:
    """Run quick synthesis on a target.

    Args:
        root: Project root.
        target: The target.
        box: The toolbox.
        headroom: ``tile_area_headroom_pct``.
        liberty: A liberty file to map with, overriding the target's.
        timeout: Seconds Yosys may run.

    Returns:
        The outcome of a ``synth`` run.

    Raises:
        MissingTool: When Yosys is missing.
        SynthError: Without a liberty file for a PDK without cell areas, or
            with a liberty file that does not exist.
        ConfigError: When a source pattern matches nothing.
    """
    exe = box.require("yosys")
    lib = _liberty(root, target, liberty)
    sources = ec.expand_sources(root, target)
    includes = ec.included_files(root, target, sources)
    tile, messages, tile_inputs = _tile(root, target)
    with tempfile.TemporaryDirectory(prefix="npu-eda-synth-") as folder:
        scratch = Path(folder)
        generic, mapped = scratch / "generic.json", scratch / "mapped.json"
        hier = scratch / "modules.json"
        script = yosys_script(
            target, sources, str(generic), str(mapped) if lib else None, lib, str(hier)
        )
        ran, notes = run_yosys(root, exe, script, scratch, box.env, timeout)
        messages += notes + missing_module_notes(root, target, sources, "\n".join(notes))
        stat, problem = _read_json(generic) if ran else (None, None)
        mapped_stat, mapped_problem = _read_json(mapped) if ran and lib else (None, None)
        hier_stat, hier_problem = _read_json(hier) if ran else (None, None)
    messages += [p for p in (problem, mapped_problem) if p]
    messages += [f"no per-module statistics: {hier_problem}"] if hier_problem else []
    cells = generic_cells(stat or {})
    if lib:
        area = (mapped_stat or {}).get("design", {}).get("area") if mapped_stat else None
        library = (root / lib).read_text(encoding="utf-8", errors="replace")
        area_of = liberty_cell_area(liberty_areas(library))
    else:
        area = estimate_area(cells, target.pdk) if stat else None
        area_of = estimate_cell_area(target.pdk)
    modules = module_areas(hier_stat or {}, target.top, area_of)
    results = synth_results(
        target.top, cells, area, "liberty" if lib else "estimate", tile, headroom, modules
    )
    undeclared = [name for name in results["blackboxes"] if name not in target.macros]
    messages += [f"{results['latches']} latch(es) inferred"] if results["latches"] else []
    messages += [f"undeclared blackbox {name}" for name in undeclared]
    if results["fits"] is False:
        messages.append(
            f"the design does not fit: {results['area_um2']} µm² is {results['fill_pct']} % of "
            f"the {tile} µm² tile; at most {100 - headroom:g} % may be used"
        )
    largest = modules_line(target.top, modules)
    messages += [largest] if largest else []
    pilot_ok = target.name != ec.PILOT or results["fits"] is True
    ok = bool(stat) and area is not None and not results["latches"] and not undeclared
    ok = ok and pilot_ok and not mapped_problem
    messages.append(
        f"synth: {results['total_cells']} cells, {results['flops']} flops, area "
        f"{results['area_um2']} µm² ({results['area_method']}), fill {results['fill_pct']} % "
        f"(target {target.name})"
    )
    params = {
        "target": target.name,
        "tool": "yosys",
        "tool_version": box.version("yosys"),
        "top": target.top,
        "language": target.language,
        "defines": list(target.defines),
        "include_dirs": list(target.include_dirs),
        "pdk": target.pdk,
        "liberty": lib,
        "macros": list(target.macros),
        "tile_area_headroom_pct": headroom,
    }
    inputs = (ec.CONFIG_PATH, *sources, *includes, *((lib,) if lib else ()), *tile_inputs)
    return et.Outcome("synth", ok, params, tuple(dict.fromkeys(inputs)), results, tuple(messages))
