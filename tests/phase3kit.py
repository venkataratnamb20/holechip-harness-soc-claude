"""Build a complete Phase 3 project (S6 to S8 done, G5 open) for tests.

The project starts from :mod:`tests.phase2kit` (S4 and S5 done), moves the
first two verification-plan rows to Stage ``S6``, switches the pilot PDK to
sky130 (an open-shuttle Tiny Tapeout pilot) and records G3 and G4 as passed,
with their frozen-file hashes, as ``npu-gate record`` would. It then adds
everything main stage 3 needs for G5: ``eda/config.toml`` with the ``pilot``
target, the tile in ``pilot/tt/`` (top ``tt_um_hole_n1``), the generated
register RTL, the SDC, cocotb test files, the five stage-3 documents and the
waivers, and EDA run records (``lint``, ``sim``, ``synth``, ``dftcheck``,
``ttcheck``) written through :func:`npu_harness.runs.new_record` and
:func:`npu_harness.runs.write_record` with results shaped as Phase 3 contract
§5.1 says. No EDA tool is needed: the runs are recorded, not run.

The helpers at the end edit a snapshot of the project to break one rule at a
time (:func:`edit`, :func:`results`, :func:`add_run`, :func:`state`).
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from collections.abc import Callable, Mapping
from pathlib import Path
from types import MappingProxyType
from typing import Any

from npu_harness import checks, gates, integrity, layout, runs
from npu_harness import state as st
from npu_harness.tables import render_table
from tests import phase2kit

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
DESIGN = layout.STAGE3_DESIGN
VERIFICATION = layout.STAGE3_VERIFICATION
UARCH = phase2kit.UARCH
CREATED = "2026-12-17T10:00:00Z"
RECORDED = "2026-12-16T18:00:00Z"
ENGINE, ENGINE_VERSION = "npu-eda", "1"
TOP = "tt_um_hole_n1"
SDC = "constraints/sdc/pilot.sdc"
PARAMS = {"tile_area_headroom_pct": 40.0}


def versioned(title: str, area: str, doc: str, body: str, owner: str = "rtl-designer") -> str:
    """Wrap a body in an H1, a document control table (AREA ``DE`` or ``VE``) and a history."""
    return (
        f"# {title}\n\n"
        "| Document | Version | Status | Date | Owner |\n"
        "| --- | --- | --- | --- | --- |\n"
        f"| HOLEN1-{area}-{doc} | 0.1 | Draft | 2026-12-17 | {owner} |\n\n"
        f"{body}\n\n"
        "## Revision history\n\n"
        "| Version | Date | Author | Change |\n"
        "| --- | --- | --- | --- |\n"
        f"| 0.1 | 2026-12-17 | {owner} | First draft |\n"
    )


def table(kind: str, rows: list[tuple[str, ...]]) -> str:
    """Render a machine table."""
    return render_table(layout.HEADERS[kind], rows)


def _write(root: Path, rel: str, text: str) -> None:
    """Write a project file, creating its folder."""
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _digest(root: Path, rel: str) -> str:
    """Return a project file's SHA-256."""
    return hashlib.sha256((root / rel).read_bytes()).hexdigest()


# --------------------------------------------------------------------------
# G3 and G4: S6 verification rows, sky130, and the two records
# --------------------------------------------------------------------------


def _prepare_s5(root: Path) -> None:
    """Move VP-001 and VP-002 to Stage S6 (bit-exact GEMM and softmax in S6).

    Since 0.7.0 the Phase 2 kit already stages every pilot block in S6 (G4
    ``verification_planned``), so this changes nothing there; it stays for a
    plan that still holds the two rows at S7.
    """
    path = root / UARCH / "verification-plan.md"
    text = path.read_text(encoding="utf-8")
    for vp in ("VP-001", "VP-002"):
        start = text.index(f"| {vp} |")
        end = text.index("\n", start)
        text = text[:start] + text[start:end].replace("| S7 |", "| S6 |") + text[end:]
    path.write_text(text, encoding="utf-8")


def _set_pdk(root: Path) -> None:
    """Make the pilot a sky130 Tiny Tapeout tile."""
    path = root / layout.STATE_PATH
    data = json.loads(path.read_text(encoding="utf-8"))
    data.update(pdk="sky130", shuttle="tinytapeout-sky130")
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def record_gate(root: Path, gate_id: str, now: str = RECORDED) -> None:
    """Record a gate as passed, as ``npu-gate record`` does (checks not re-run).

    Args:
        root: Project root.
        gate_id: The gate.
        now: The decision time.
    """
    defs = gates.read_gates(root, PLUGIN_ROOT)
    gate = gates.gate_by_id(defs, gate_id)
    state = st.read_state(root, PLUGIN_ROOT)
    required = gates.entry_gates(gate.closes, defs)
    new, record = gates.apply_decision(state, gate, "pass", "kit", "auto", "", (), now, required)
    frozen = integrity.matching_files(root, gate.freeze) if gate.freeze else ()
    record = gates.with_hashes(record, integrity.digests(root, frozen))
    data = gates.record_to_dict(record)
    _write(root, f".npu/gates/{gate_id}.json", json.dumps(data, indent=2) + "\n")
    decided = dataclasses.replace(
        st.gate_state(new, gate_id), frozen_digest=integrity.record_digest(data)
    )
    st.write_state(root, st.set_gate(new, gate_id, decided))


# --------------------------------------------------------------------------
# Stage-3 sources: the tile, the register RTL, the SDC and the tests
# --------------------------------------------------------------------------

CONFIG = f"""# EDA targets (Phase 3 contract §5.2)
[[target]]
name = "pilot"
top = "{TOP}"
sources = ["pilot/tt/src/*.v"]
include_dirs = ["pilot/tt/src"]
defines = []
language = "verilog"
sdc = "{SDC}"
sim_dirs = ["pilot/tt/test"]
liberty = ""
"""

TOP_V = f"""/*
 * Copyright (c) 2026 hole-n1
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none

module {TOP} (
    input  wire [7:0] ui_in,    // pcie_rx lanes and wake
    output wire [7:0] uo_out,
    input  wire [7:0] uio_in,
    output wire [7:0] uio_out,
    output wire [7:0] uio_oe,
    input  wire       ena,
    input  wire       clk,
    input  wire       rst_n
);
  wire [7:0] cmd;
  host_if u_host (.clk(clk), .rst_n(rst_n), .rx(ui_in[3:0]), .wake(ui_in[4]), .cmd(cmd));
  mac_array u_mac (.clk(clk), .rst_n(rst_n), .cmd(cmd), .acc(uo_out));
  softmax_unit u_softmax (.clk(clk), .x(uio_in), .y(uio_out));
  sram_bank u_sram (.clk(clk), .addr(ui_in[7:5]));
  scan_mux u_scan (.test_mode(1'b0), .d(1'b0), .q());
  assign uio_oe = 8'hFF;
  wire _unused = &{{ena, 1'b0}};
endmodule
"""

SOURCES = {
    "pilot/tt/src/project.v": TOP_V,
    "pilot/tt/src/host_if.v": """`default_nettype none
module host_if (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [3:0] rx,
    input  wire       wake,
    output wire [7:0] cmd
);
  async_fifo u_cmd_fifo (.wclk(clk), .rclk(clk), .din({rx, rx}), .dout(cmd));
  wire _unused = &{wake, rst_n};
endmodule
""",
    "pilot/tt/src/async_fifo.v": """`default_nettype none
module async_fifo (
    input  wire       wclk,
    input  wire       rclk,
    input  wire [7:0] din,
    output reg  [7:0] dout
);
  always @(posedge rclk) dout <= din;
  wire _unused = wclk;
endmodule
""",
    "pilot/tt/src/mac_array.v": """`default_nettype none
module mac_array (
    input  wire       clk,
    input  wire       rst_n,
    input  wire [7:0] cmd,
    output reg  [7:0] acc
);
  always @(posedge clk or negedge rst_n)
    if (!rst_n) acc <= 8'd0;
    else acc <= acc + cmd;
endmodule
""",
    "pilot/tt/src/softmax_unit.v": """`default_nettype none
module softmax_unit (
    input  wire       clk,
    input  wire [7:0] x,
    output reg  [7:0] y
);
  always @(posedge clk) y <= x;
endmodule
""",
    "pilot/tt/src/sram_bank.v": """`default_nettype none
module sram_bank (
    input wire       clk,
    input wire [2:0] addr
);
  reg [7:0] mem [0:7];
  wire _unused = &{clk, addr, mem[0]};
endmodule
""",
    "pilot/tt/src/scan_mux.v": """`default_nettype none
module scan_mux (
    input  wire test_mode,
    input  wire d,
    output wire q
);
  assign q = test_mode ? d : 1'b0;
endmodule
""",
}

REGISTER_MAP = UARCH + "register-map.md"
REGS = {
    "rtl/regs/gen/host_if_regs.sv": ("host_if_regs", ("CTRL", "STATUS")),
    "rtl/regs/gen/mac_array_regs.sv": ("mac_array_regs", ("CFG",)),
}


def regs_file(module: str, names: tuple[str, ...], version: str = "0.1") -> str:
    """Render a generated register file with the ``regmap.py`` header."""
    params = "".join(f"  localparam int {name} = {n * 4};\n" for n, name in enumerate(names))
    return (
        f"// Generated by regmap.py from {REGISTER_MAP} version {version} -- do not edit\n"
        f"module {module} (input logic clk);\n{params}endmodule\n"
    )


SDC_TEXT = """# Pilot tile timing constraints (Tiny Tapeout, sky130)
create_clock -name core_clk -period 1.000 [get_ports clk]
create_clock -name pcie_clk -period 4.000
set_input_delay 0.2 -clock core_clk [get_ports {ui_in[*] uio_in[*] ena}]
set_output_delay 0.2 -clock core_clk [get_ports {uo_out[*] uio_out[*] uio_oe[*]}]
set_clock_groups -asynchronous -group {core_clk} -group {pcie_clk}
set_false_path -from [get_ports rst_n] ;# reason: asynchronous reset, released by a synchroniser
"""

INFO_YAML = f"""# Tiny Tapeout project information
project:
  title:        "hole-n1 pilot NPU"
  author:       "hole-n1"
  discord:      ""
  description:  "A W4A8 GEMM and softmax pilot tile"
  language:     "Verilog"
  clock_hz:     50000000
  tiles: "1x1"
  top_module:  "{TOP}"
  source_files:
    - "project.v"
    - "host_if.v"
    - "async_fifo.v"
    - "mac_array.v"
    - "softmax_unit.v"
    - "sram_bank.v"
    - "scan_mux.v"

pinout:
  ui[0]: "pcie_rx[0]"
  ui[1]: "pcie_rx[1]"
  ui[2]: "pcie_rx[2]"
  ui[3]: "pcie_rx[3]"
  ui[4]: "wake"
  ui[5]: ""
  ui[6]: ""
  ui[7]: ""
  uo[0]: ""
  uo[1]: ""
  uo[2]: ""
  uo[3]: ""
  uo[4]: ""
  uo[5]: ""
  uo[6]: ""
  uo[7]: ""
  uio[0]: ""
  uio[1]: ""
  uio[2]: ""
  uio[3]: ""
  uio[4]: ""
  uio[5]: ""
  uio[6]: ""
  uio[7]: ""

yaml_version: 6
"""

INFO_MD = """## How it works

A W4A8 MAC array and an integer softmax unit behind a command FIFO.

## How to test

Drive commands on ui_in[3:0] and read the accumulator on uo_out.
"""

TEST_FILES = {
    "pilot/tt/test/Makefile": "SIM ?= icarus\nTOPLEVEL_LANG ?= verilog\n",
    "pilot/tt/test/test_gemm.py": (
        "import cocotb\n\n\n@cocotb.test()\nasync def test_gemm_vectors(dut):\n    pass\n"
    ),
    "pilot/tt/test/test_softmax.py": (
        "import cocotb\n\n\n@cocotb.test()\nasync def test_softmax_vectors(dut):\n    pass\n"
    ),
    "pilot/tt/test/test_tile.py": (
        "import cocotb\n\n\n@cocotb.test()\nasync def test_sram_readback(dut):\n    pass\n"
        "\n\n@cocotb.test()\nasync def test_host_frames(dut):\n    pass\n"
    ),
}
GEMM_TEST = "pilot/tt/test/test_gemm.py::test_gemm_vectors"
SOFTMAX_TEST = "pilot/tt/test/test_softmax.py::test_softmax_vectors"
SRAM_TEST = "pilot/tt/test/test_tile.py::test_sram_readback"
HOST_TEST = "pilot/tt/test/test_tile.py::test_host_frames"
VECTORS = ("model/vectors/gemm_w4a8.jsonl", "model/vectors/softmax_i8.jsonl")


def _sources(root: Path) -> None:
    """Write the tile, the generated register RTL, the SDC, the configuration and the tests."""
    _write(root, "eda/config.toml", CONFIG)
    for rel, text in SOURCES.items():
        _write(root, rel, text)
    for rel, (module, names) in REGS.items():
        _write(root, rel, regs_file(module, names))
    _write(root, SDC, SDC_TEXT)
    _write(root, layout.TT_INFO, INFO_YAML)
    _write(root, layout.TT_DOCS, INFO_MD)
    for rel, text in TEST_FILES.items():
        _write(root, rel, text)


# --------------------------------------------------------------------------
# Stage-3 documents written before the runs (they are run inputs)
# --------------------------------------------------------------------------

WAIVERS = [
    (
        "WAIV-001",
        "verilator",
        "UNUSEDSIGNAL",
        "pilot/tt/src/project.v",
        "ena is driven by the Tiny Tapeout harness and unused by the design",
        "rtl-designer",
        "chief-architect",
        "G7",
        "Approved",
    ),
    (
        "WAIV-002",
        "yosys",
        "latch",
        "pilot/tt/src/sram_bank.v",
        "earlier latch-based bank, replaced by flops",
        "rtl-designer",
        "chief-architect",
        "G5",
        "Closed",
    ),
]
PINS = [
    *((f"ui_in[{n}]", "pcie_rx", "BLK-host-if", "in", f"Host lane {n}") for n in range(4)),
    ("ui_in[4]", "wake", "BLK-host-if", "in", "Wake pin"),
]
TILE_SIGNOFFS = [("rtl-designer", "tile", "2026-12-17", "Pinout matches info.yaml")]


def _early_docs(root: Path) -> None:
    """Write waivers.md and tile-integration.md (the lint and ttcheck runs read them)."""
    waivers = "Waived tool findings and gate rules.\n\n" + table("waiver", WAIVERS)
    _write(root, DESIGN + "waivers.md", versioned("Waivers", "DE", "WAIV", waivers))
    tile = (
        f"The pilot is a 1x1 sky130 Tiny Tapeout tile with top module `{TOP}`.\n\n"
        + table("pin", PINS)
        + "\n## Sign-off\n\n"
        + table("signoff", TILE_SIGNOFFS)
    )
    _write(root, DESIGN + "tile-integration.md", versioned("Tile integration", "DE", "TILE", tile))


# --------------------------------------------------------------------------
# EDA run records
# --------------------------------------------------------------------------

LINT_FINDING = {
    "tool": "verilator",
    "rule": "UNUSEDSIGNAL",
    "severity": "warning",
    "file": "pilot/tt/src/project.v",
    "line": 29,
    "message": "Signal is not used: '_unused'",
    "waived_by": "WAIV-001",
}


def eda_record(
    kind: str,
    inputs: Mapping[str, str],
    results: Mapping[str, Any],
    *,
    target: str = "pilot",
    tool: str = "yosys",
    created: str = CREATED,
    version: str = ENGINE_VERSION,
    ok: bool = True,
    extra: Mapping[str, Any] | None = None,
) -> runs.RunRecord:
    """Build an EDA run record (engine ``npu-eda``).

    Args:
        kind: Run kind.
        inputs: Input path to SHA-256.
        results: Results (contract §5.1).
        target: ``params.target``.
        tool: ``params.tool``.
        created: Creation time.
        version: Engine version.
        ok: Whether the run succeeded.
        extra: More params.

    Returns:
        The record.
    """
    params = {"target": target, "tool": tool, "tool_version": f"{tool} 1.0", **(extra or {})}
    return runs.new_record(kind, ENGINE, version, inputs, params, ok, results, created)


def _runs(root: Path) -> dict[str, str]:
    """Write the five EDA runs and return their IDs by kind."""

    def digests(*rels: str) -> dict[str, str]:
        return {rel: _digest(root, rel) for rel in rels}

    sources = (*SOURCES, "eda/config.toml")
    lint = eda_record(
        "lint",
        digests(*sources, DESIGN + "waivers.md"),
        {"findings": [LINT_FINDING], "errors": 0, "warnings": 1, "waived": 1, "top": TOP},
        tool="verilator",
    )
    tests = [
        {"name": GEMM_TEST, "status": "pass", "sim_time_ns": 1200.0, "seed": 1},
        {"name": SOFTMAX_TEST, "status": "pass", "sim_time_ns": 800.0, "seed": 1},
        {"name": SRAM_TEST, "status": "pass", "sim_time_ns": 400.0, "seed": 1},
        {"name": HOST_TEST, "status": "pass", "sim_time_ns": 300.0, "seed": 1},
    ]
    sim = eda_record(
        "sim",
        digests(*sources, *TEST_FILES, *VECTORS),
        {
            "tests": tests,
            "passed": 4,
            "failed": 0,
            "skipped": 0,
            "vectors": list(VECTORS),
            "simulator": "icarus",
        },
        tool="icarus",
    )
    synth = eda_record(
        "synth",
        digests(*sources, SDC),
        {
            "top": TOP,
            "cells": {"sky130_fd_sc_hd__dfxtp_1": 150, "sky130_fd_sc_hd__nand2_1": 1050},
            "total_cells": 1200,
            "flops": 150,
            "latches": 0,
            "blackboxes": [],
            "area_um2": 9000.0,
            "area_method": "estimate",
            "tile_area_um2": 18036.0,
            "fill_pct": 49.9,
            "fits": True,
            "modules": [
                {"module": TOP, "cells": 1210, "area_um2": 9100.0},
                {"module": "mac_array", "cells": 700, "area_um2": 5400.0},
                {"module": "sram_bank", "cells": 300, "area_um2": 2400.0},
                {"module": "softmax_unit", "cells": 150, "area_um2": 900.0},
                {"module": "host_if", "cells": 60, "area_um2": 400.0},
            ],
        },
    )
    dft = eda_record(
        "dftcheck",
        digests(*sources, DESIGN + "waivers.md"),
        {"findings": [], "errors": 0, "waived": 0, "flops_by_clock": {"core_clk": 150}},
    )
    tt = eda_record(
        "ttcheck",
        digests(*sources, layout.TT_INFO, layout.TT_DOCS, DESIGN + "tile-integration.md"),
        {"errors": [], "pdk": "sky130", "tiles": "1x1", "top_module": TOP},
        tool="ttcheck",
    )
    for record in (lint, sim, synth, dft, tt):
        runs.write_record(root, record)
    return {r.kind: r.id for r in (lint, sim, synth, dft, tt)}


# --------------------------------------------------------------------------
# Stage-3 documents that cite runs
# --------------------------------------------------------------------------

MODULES = [
    (TOP, "pilot/tt/src/project.v", "BLK-host-if", "pilot", "Implemented", "Tile top"),
    ("host_if", "pilot/tt/src/host_if.v", "BLK-host-if", "pilot", "Implemented", "—"),
    ("async_fifo", "pilot/tt/src/async_fifo.v", "BLK-host-if", "both", "Implemented", "IP-001"),
    ("mac_array", "pilot/tt/src/mac_array.v", "BLK-mac-array", "pilot", "Implemented", "—"),
    ("softmax_unit", "pilot/tt/src/softmax_unit.v", "BLK-softmax", "pilot", "Implemented", "—"),
    ("sram_bank", "pilot/tt/src/sram_bank.v", "BLK-sram", "pilot", "Implemented", "—"),
    ("scan_mux", "pilot/tt/src/scan_mux.v", "BLK-host-if", "pilot", "Implemented", "DFT"),
]
IPS = [
    (
        "IP-001",
        "async_fifo gray-pointer FIFO",
        "https://example.org/async-fifo",
        "v1.0",
        "MIT",
        "BLK-host-if",
        "valid/ready, gray pointers",
        "—",
    )
]
#: One row for every Numerics op an ISA row of a judged block names (contract §4).
OPS = [
    ("GEMM", "BLK-mac-array", "pilot", "Implemented", "—"),
    ("softmax", "BLK-softmax", "pilot", "Implemented", "—"),
]
RTL_SIGNOFFS = [
    ("rtl-designer", "rtl, ip", "2026-12-17", "Module plan complete"),
    ("chief-architect", "rtl", "2026-12-17", "Matches the micro-architecture"),
]
CDC_REVIEWS = [
    ("pcie_clk", "core_clk", "cmd", "async-fifo", "host_if.u_cmd_fifo", "Reviewed"),
    ("async", "pcie_clk", "wake", "2-flop", "host_if", "Reviewed"),
]
CDC_SIGNOFFS = [("rtl-designer", "cdc", "2026-12-17", "Every S5 crossing reviewed")]
DFT_ROWS = [
    ("Scan", "Full scan, 2 chains", f"scan_mux, {TOP}.u_scan", "all", "Implemented", "—"),
    (
        "JTAG",
        "IEEE 1149.1 TAP",
        "—",
        "BLK-host-if",
        "Deferred",
        "Not in pilot: the tile has no spare pins for a TAP; production die",
    ),
]
DFT_SIGNOFFS = [("dft-engineer", "dft-implementation", "2026-12-17", "Scan-ready")]
TESTS = [
    ("TEST-001", GEMM_TEST, "VP-001", "BLK-mac-array", "cocotb", "Pass"),
    ("TEST-002", SOFTMAX_TEST, "VP-002", "BLK-softmax", "cocotb", "Pass"),
    ("TEST-003", "formal/host_if.sby", "VP-005", "BLK-host-if", "formal", "Planned"),
    ("TEST-004", SRAM_TEST, "VP-008", "BLK-sram", "cocotb", "Pass"),
    ("TEST-005", HOST_TEST, "VP-005", "BLK-host-if", "cocotb", "Pass"),
]
TEST_SIGNOFFS = [("dv-engineer", "tests", "2026-12-17", "S6 rows bit-exact")]


def _late_docs(root: Path, ids: Mapping[str, str]) -> None:
    """Write rtl-design.md, cdc-review.md, dft-implementation.md and verification-status.md."""
    rtl = (
        f"Lint is clean in {ids['lint']} and the tile fits in {ids['synth']}.\n\n"
        + table("module", MODULES)
        + "\n## Integrated IP\n\n"
        + table("ip", IPS)
        + "\n## Operations\n\n"
        + table("op_impl", OPS)
        + "\n## Sign-off\n\n"
        + table("signoff", RTL_SIGNOFFS)
    )
    _write(root, DESIGN + "rtl-design.md", versioned("RTL design", "DE", "RTL", rtl))
    cdc = table("cdc_review", CDC_REVIEWS) + "\n## Sign-off\n\n" + table("signoff", CDC_SIGNOFFS)
    _write(root, DESIGN + "cdc-review.md", versioned("CDC review", "DE", "CDC", cdc))
    dft = (
        f"The DFT rules pass in {ids['dftcheck']}.\n\n"
        + table("dft_impl", DFT_ROWS)
        + "\n## Sign-off\n\n"
        + table("signoff", DFT_SIGNOFFS)
    )
    _write(
        root,
        DESIGN + "dft-implementation.md",
        versioned("DFT implementation", "DE", "DFT", dft, owner="dft-engineer"),
    )
    status = (
        f"The S6 tests pass bit-exactly in {ids['sim']}.\n\n"
        + table("test", TESTS)
        + "\n## Sign-off\n\n"
        + table("signoff", TEST_SIGNOFFS)
    )
    _write(
        root,
        VERIFICATION + "verification-status.md",
        versioned("Verification status", "VE", "VS", status, owner="dv-engineer"),
    )


def build(target: Path) -> Path:
    """Build the project.

    Args:
        target: Folder to create (must not exist).

    Returns:
        The project root: G0 to G4 passed, stage S6, every G5 check passing.
    """
    root = phase2kit.build(target)
    _prepare_s5(root)
    _set_pdk(root)
    record_gate(root, "G3")
    record_gate(root, "G4")
    _sources(root)
    _early_docs(root)
    _late_docs(root, _runs(root))
    return root


# --------------------------------------------------------------------------
# Helpers that break one rule of a snapshot
# --------------------------------------------------------------------------


def snapshot(root: Path) -> checks.Snapshot:
    """Read the project with the G5 params and a fixed date."""
    base = checks.read_snapshot(root, PLUGIN_ROOT)
    return dataclasses.replace(base, params=MappingProxyType(PARAMS), today="2026-12-17")


def edit(snap: checks.Snapshot, rel: str, old: str, new: str, count: int = 1) -> checks.Snapshot:
    """Replace text in one file of the snapshot (the text must be there)."""
    text = snap.files[rel]
    assert old in text, (rel, old)
    return checks.with_files(snap, {rel: text.replace(old, new, count)})


def state(snap: checks.Snapshot, **changes: Any) -> checks.Snapshot:
    """Change fields of the project state."""
    data = json.loads(snap.files[layout.STATE_PATH])
    data.update(changes)
    return checks.with_files(snap, {layout.STATE_PATH: json.dumps(data)})


def run_id(snap: checks.Snapshot, kind: str) -> str:
    """Return the ID of the kit's EDA run of a kind."""
    records = runs.parse_records(snap.files, runs.EDA_RUN_DIR)[0]
    return next(rid for rid, record in records.items() if record.kind == kind)


def results(
    snap: checks.Snapshot, kind: str, change: Callable[[dict[str, Any]], None]
) -> checks.Snapshot:
    """Rewrite the results of the kit's run of a kind (the ID does not cover results)."""
    rel = runs.run_path(run_id(snap, kind), runs.EDA_RUN_DIR)
    data = json.loads(snap.files[rel])
    change(data)
    return checks.with_files(snap, {rel: json.dumps(data)})


def add_run(snap: checks.Snapshot, record: runs.RunRecord) -> checks.Snapshot:
    """Add a run record to the snapshot's EDA store."""
    text = json.dumps(runs.record_to_dict(record))
    return checks.with_files(snap, {runs.run_path(record.id, runs.EDA_RUN_DIR): text})


def remove_run(snap: checks.Snapshot, kind: str) -> checks.Snapshot:
    """Remove the kit's run of a kind."""
    return checks.with_files(snap, {runs.run_path(run_id(snap, kind), runs.EDA_RUN_DIR): None})


def changed_input(snap: checks.Snapshot, rel: str) -> checks.Snapshot:
    """Make a run input look changed (its current digest differs)."""
    inputs = {**snap.inputs, rel: "0" * 64}
    return dataclasses.replace(snap, inputs=MappingProxyType(inputs))
