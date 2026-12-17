# Phase 3 build contract: design (S6–S8, G5)

This file fixes the interfaces every Phase 3 component must follow, so skills, commands, subagents, hooks, CLIs and the MCP server written in parallel fit together. It extends [phase1-contract.md](phase1-contract.md) and [phase2-contract.md](phase2-contract.md): everything they define (state, gate records, versioning, evidence tags, the guard, run records, `npu-gate ci`) applies unchanged unless this file says otherwise. If something here conflicts with [PLAN.md](../PLAN.md), this file wins for Phase 3.

Main stage 3 (design) covers three sub-stages and one gate:

| Sub-stage | Command | Lead subagent | Accountable | Exit gate |
| --- | --- | --- | --- | --- |
| S6 RTL & IP integration | `/npu:rtl` | `rtl-designer` | `chief-architect` | G5 RTL freeze (with S8) |
| S7 Functional verification (starts here, closes at G6 in stage 5) | `/npu:verify` | `dv-engineer` | `dv-engineer` | G6 (not in this phase) |
| S8 DFT | `/npu:dft` | `dft-engineer` | `dft-engineer` | G5 RTL freeze |

S6 is responsible work for `rtl-designer`, with `compiler-engineer` (register RTL and headers), `security-architect` (security review of the RTL) and `physical-design-engineer` (quick synthesis and tile fit). S7 starts with S6: `dv-engineer` writes cocotb tests beside the RTL and compares the RTL bit-exactly with the golden model; `formal-engineer` adds SVA properties where the verification plan asks for formal. S8 makes the RTL scan-ready and implements the DFT plan of S5.

**Open-source first, Tiny Tapeout first.** Every tool of this phase is open source (Icarus Verilog, Verilator, Yosys, SymbiYosys, EQY, cocotb; LibreLane through the Tiny Tapeout GDS action in CI), and a project whose pilot is an open shuttle builds its pilot tile from the official Tiny Tapeout template for its PDK (`ttsky-verilog-template` for sky130, `ttihp-verilog-template` for IHP SG13G2, `ttgf-verilog-template` for GF180MCU). The templates are vendored into the plugin with their Apache-2.0 licence and attribution (§1).

**What G5 judges.** The RTL that goes to silicon on the open track must be complete at G5. For a project whose state `pilot` is an open shuttle, that is the pilot tile: every pilot block (a block listed in the pilot-die power-domain table, or with an `Area (pilot)` budget row) is implemented in `pilot/tt/src/`, while production-only blocks may be `Deferred` to the commercial track with a reason. A project without a pilot implements every block of the Block table.

Exit criteria (PLAN.md, G5 RTL freeze): every feature of the target implemented and traced to its blocks; lint clean with every waiver approved; CDC reviewed against the S5 crossings; SDC for every clock; the RTL passes its tests, bit-exact against the golden vectors for every implemented golden function and for every S6 row of the verification plan; a quick synthesis fits the target (the tile on an open shuttle); the RTL is scan-ready and the S5 DFT plan is implemented or deferred with a reason; the Tiny Tapeout checks pass; the registers of the register map are implemented. ATPG coverage is measured in S8/S9 and judged at G7, not here.

## 1. Repository layout additions

```text
lib/npu_harness/runs.py          # run stores: perf/runs and eda/runs (done first, §5.1)
lib/npu_harness/edaconfig.py     # parse and check eda/config.toml (§5.2)
lib/npu_harness/edatools.py      # find the tools (PATH, $NPU_EDA_HOME/bin, [tools] home), versions, run them
lib/npu_harness/edalint.py       # lint runs: Verilator (Verible when present), findings, waivers applied
lib/npu_harness/edasim.py        # simulation runs: cocotb make, JUnit results.xml, golden vectors read
lib/npu_harness/edasynth.py      # quick synthesis runs: Yosys, cell counts, area (liberty or estimate), tile fit
lib/npu_harness/edadft.py        # DFT rule runs: latches, loops, clocks, resets, clock gating (Yosys)
lib/npu_harness/ttyaml.py        # restricted YAML reader and writer for Tiny Tapeout info.yaml (stdlib only)
lib/npu_harness/tttile.py        # Tiny Tapeout tile: checks (ttcheck), scaffold from a vendored template, CI workflows
lib/npu_harness/waivers.py       # the Waiver table and matching findings to Approved waivers (lint, dftcheck)
lib/npu_harness/edahook.py       # hooks 13 and 15, dispatched by lint.py
lib/npu_harness/cli_eda.py       # npu-eda
lib/npu_harness/mcp_eda.py       # npu-eda mcp: the "eda" MCP server
scripts/cli/npu-eda
.mcp.json                        # adds the "eda" server; .codex-plugin/mcp.json and .cursor-plugin/mcp.json too
skills/tiny-tapeout-tile/templates/{sky130,ihp,gf180}/   # vendored TT templates (Apache-2.0, NOTICE with source commit; also in the wheel's _data/)
skills/<name>/                   # the Phase 3 skills of §9
agents/<name>.md                 # the Phase 3 subagents of §8
.github/workflows/tt-examples.yaml  # plugin CI: cocotb tests of every example tile; GDS on demand (§12)
```

Runtime code stays standard library only (Python ≥ 3.11). Every EDA tool is an external program found at run time; a missing tool is reported by `npu-eda doctor` and makes the run fail with exit 2 ("<tool> not found; see npu-eda doctor"), never a Python import error.

## 2. Project artifact layout

Stage-3 paths are the **same in layout 1 and layout 2**. In layout 2 every Markdown document under `docs/design/` and `docs/verification/` is a **versioned document** with document IDs `<PREFIX>-DE-<FILE>` (AREA `DE`) and `<PREFIX>-VE-<FILE>` (AREA `VE`).

| Key | Path | Written by (skill or CLI) | Owner | Sub-stage | Machine tables |
| --- | --- | --- | --- | --- | --- |
| `rtl_design` | `docs/design/rtl-design.md` | sv-rtl-coding-standards, ip-integration | rtl-designer | S6 | Module, IP, Sign-off |
| `tile_integration` | `docs/design/tile-integration.md` (open-shuttle pilot only) | tiny-tapeout-tile | rtl-designer | S6 | Pin, Sign-off |
| `cdc_review` | `docs/design/cdc-review.md` | cdc-implementation | rtl-designer | S6 | CDC review, Sign-off |
| `waivers` | `docs/design/waivers.md` | waiver-management | rtl-designer (owner of each waiver: its author) | S6–S12 | Waiver |
| `dft_implementation` | `docs/design/dft-implementation.md` | dft-implementation | dft-engineer | S8 | DFT implementation, Sign-off |
| `verification_status` | `docs/verification/verification-status.md` | cocotb-testbench, bit-exact-compare, formal-sva | dv-engineer | S7 (from S6) | Test, Sign-off |
| `eda_config` | `eda/config.toml` | rtl, `npu-eda tt init` | rtl-designer | S6 | TOML (§5.2) |
| — | `eda/runs/RUN-<10 hex>.json` | `npu-eda` | each run's author | S6–S8 | JSON (§5.1) |
| — | `rtl/<block>/*.sv`, `rtl/<block>/*.v` | sv-rtl-coding-standards | rtl-designer | S6 | code |
| — | `rtl/regs/gen/*.sv` (generated) | register-map (`regmap.py --emit-sv`) | compiler-engineer | S6 | code |
| — | `pilot/tt/` (`info.yaml`, `src/`, `test/`, `docs/info.md`) | tiny-tapeout-tile (`npu-eda tt init`) | rtl-designer | S6 | TT template |
| — | `constraints/sdc/<target>.sdc` | sdc-constraints | rtl-designer | S6 | SDC |
| — | `tb/<block>/Makefile`, `tb/<block>/test_*.py` | cocotb-testbench | dv-engineer | S7 | code |
| — | `formal/<name>.sby`, `formal/*.sv` | formal-sva | formal-engineer | S7 | SymbiYosys |
| — | `.github/workflows/tt-test.yaml`, `tt-gds.yaml` (project root) | `npu-eda tt workflows --write` | rtl-designer | S6 | YAML |

`npu_harness.layout` registers every key above (both layouts, same path); `Layout.documents()` includes the stage-3 Markdown documents; `validated_dirs` adds `docs/design/` and `docs/verification/`. `rtl/`, `tb/`, `pilot/`, `formal/` and `eda/` are fixed project paths like `perf/`. The tile folder of the pilot is exactly the template's layout, so a copy of `pilot/tt/` at the root of a repository is a valid Tiny Tapeout project.

## 3. IDs

New ID kinds (`npu_harness.ids.ID_PATTERNS`), citable and checked like the earlier kinds:

| Prefix | Pattern | Meaning | Defined in |
| --- | --- | --- | --- |
| `IP-NNN` | `IP-\d{3,}` | Integrated third-party or reused IP | IP table, `rtl-design.md` |
| `WAIV-NNN` | `WAIV-\d{3,}` | Waiver of a tool finding or a gate rule | Waiver table, `waivers.md` |
| `TEST-NNN` | `TEST-\d{3,}` | A test, proof or check that verifies VP rows | Test table, `verification-status.md` |

A `RUN-` ID is defined when `perf/runs/<ID>.json` or `eda/runs/<ID>.json` exists. RTL modules, ports and instances are named by their Verilog names, not IDs. The allocation chain extends: `VP → TEST` (Test table), `BLK → module` (Module table), `BLK → pin` (Pin table). In stage-3 documents a `RUN-` ID is evidence, as in stage 2.

## 4. Machine tables (exact headers, exact column order)

- **Module** (`rtl-design.md`): `| Module | File | Block | Target | Status | Note |`. Module: a Verilog module name, unique. File: a project-relative path that exists and declares `module <Module>`. Block: one `BLK-` ID of the Block table. Target: `pilot`, `production` or `both`. Status: `Implemented` or `Deferred`. A `Deferred` row needs a Note (the reason) and is only allowed for a block outside the target G5 judges (§0 "What G5 judges").
- **IP** (`rtl-design.md`): `| ID | IP | Source | Version | License | Blocks | Interface | Note |`. ID: `IP-NNN`. Source: a URL or an `[S#]` tag of the source pack. Version: a tag, release or commit. License: an SPDX identifier. Blocks: `BLK-` IDs. Licences other than permissive or open-hardware ones (`Apache-2.0`, `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `CERN-OHL-P-2.0`, `CERN-OHL-W-2.0`, `CERN-OHL-S-2.0`, `SHL-0.51`, `SHL-2.1`) need a waiver.
- **Pin** (`tile-integration.md`): `| Pin | Port | Block | Direction | Description |`. Pin: one of `ui_in[0]`…`ui_in[7]`, `uo_out[0]`…`uo_out[7]`, `uio[0]`…`uio[7]`, `clk`, `rst_n`, `ena`, each at most once. Port: a port of the Port table (Peer `external`) on Block. Direction: `in`, `out` or `inout` (`uio` pins may be any; `ui_in` in, `uo_out` out). Every pin of `info.yaml`'s pinout that is not blank has a row with the same meaning.
- **CDC review** (`cdc-review.md`): `| From clock | To clock | Signal | Synchronizer | Instance | Status |`. From clock, To clock, Signal, Synchronizer: a row of the S5 CDC table (same values). Instance: the hierarchical instance or module of the synchronizer in the RTL (a module name of the Module table, or `<module>.<instance>`). Status: `Reviewed` or a `WAIV-` ID.
- **Waiver** (`waivers.md`): `| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |`. Tool: `verilator`, `verible`, `yosys`, `sdc`, `cdc`, `dft`, `tt`, `ip` or `gate`. Rule: the tool's rule name (Verilator warning code, `latch`, `comb-loop`, ...) or a check name. Location: `path`, `path:line` or a glob. Owner and Approver: roles of §8 or names; Approver differs from Owner. Expiry: a gate ID (the waiver ends when that gate is recorded) or an ISO date. Status: `Proposed`, `Approved` or `Closed`. Only `Approved` waivers waive findings.
- **DFT implementation** (`dft-implementation.md`): `| Item | Approach | Implementation | Blocks | Status | Note |`. Item: the Item of an S5 DFT row (same text). Implementation: the RTL modules or instances that implement it. Status: `Implemented`, `Deferred` or `Not applicable`; the last two need a Note.
- **Test** (`verification-status.md`): `| ID | Test | VP | Block | Kind | Status |`. ID: `TEST-NNN`. Test: `path::function` for a cocotb test, `path` for a SymbiYosys task or another check. VP: `VP-` IDs. Kind: `cocotb`, `formal`, `lint`, `synth`, `inspection` or `analysis`. Status: `Pass`, `Fail` or `Planned`; a `cocotb` row is `Pass` only when the latest fresh `sim` run that ran it passed it.
- **Sign-off** (Phase 2 §4.2) gains the scopes `rtl`, `ip`, `tile`, `cdc`, `sdc`, `waivers`, `dft-implementation` and `tests`.

Machine-table kind names (`layout.HEADERS`): `module`, `ip`, `pin`, `cdc_review`, `waiver`, `dft_impl`, `test`.

## 5. EDA runs, configuration and tools

### 5.1 Run records (`eda/runs/RUN-<10 hex>.json`)

Same schema and ID rule as Phase 2 §5.1, in the EDA store (`runs.EDA_RUN_DIR`, `runs.write_record` puts a record in the home store of its kind). Kinds: `lint`, `sim`, `synth`, `dftcheck`, `ttcheck`, and `import` for results of a CI run (for example the Tiny Tapeout GDS action's metrics). `engine` is `npu-eda`, `engine_version` is `edatools.ENGINE_VERSION` (`"1"`; bumped whenever a result shape changes, pinned by a test as in Phase 2). `params` always hold `target`, `tool` and `tool_version` (the version line the tool prints), plus every result-changing option. `inputs` list every file the tool read: sources, includes, `eda/config.toml`, `docs/design/waivers.md` for lint, test files and the golden vectors for sim, the SDC and liberty for synth. A run is stale when any input changed (Phase 2 rule); a run whose `engine_version` is below the current one is not evidence. Inputs exactly: `lint` `eda/config.toml`, the sources, included files, `waivers.md` (when it exists); `sim` `eda/config.toml`, the sources and included files, the Makefiles and the Python and HDL files of the cocotb folders run (never `sim_build/`, `__pycache__/`, `results.xml` or waveforms) and the vector files that exist; `synth` `eda/config.toml`, the sources, included files, the liberty (liberty mode) and `pilot/tt/info.yaml` (the `pilot` target; quick synthesis is untimed and reads no SDC); `dftcheck` `eda/config.toml`, the sources, included files, the SDC and `waivers.md`; `ttcheck` the existing ones of `eda/config.toml`, `pilot/tt/info.yaml`, `pilot/tt/docs/info.md`, the listed sources and `docs/design/tile-integration.md`. An `import` run (`npu-eda import`, §7) records the files of an outside result, such as the GDS action's reports, in the EDA store.

Results by kind (exactly these fields in engine version 1; `tests/unit/test_eda_engine_schema.py` pins them):

| Kind | `results` fields |
| --- | --- |
| `lint` | `findings`: list of `{tool, rule, severity (error\|warning), file, line, message, waived_by}`, sorted by file, line, tool, rule; `errors`, `warnings` (counts of **unwaived** findings of each severity), `waived` (count of waived findings); `top` |
| `sim` | `tests`: list of `{name (path::function), status (pass\|fail\|skip), sim_time_ns, seed}`; `passed`, `failed`, `skipped`; `vectors`: the `model/vectors/*` files the tests read; `simulator` |
| `synth` | `top`; `cells` (generic Yosys cell type to count, `$scopeinfo` left out); `total_cells`; `flops`; `latches`; `blackboxes` (sorted module names left as cells); `area_um2` (null when unknown); `area_method` (`liberty` or `estimate`); `tile_area_um2` (the `pilot` target, else null); `fill_pct` (null without a tile); `fits` (null without a tile) |
| `dftcheck` | `findings`: list of `{rule, severity, object, message, waived_by}`, every rule an `error`, rules `latch`, `comb-loop`, `undeclared-clock`, `gated-clock`, `async-reset`, `undriven`, `multi-driven`; `errors` (unwaived), `waived`; `flops_by_clock` (clock name, else port or net name, to flop count) |
| `ttcheck` | `errors`: list of messages (info.yaml, docs/info.md, source files, top-module ports, pinout vs Pin table); `pdk` (the action name, `sky130A` …); `tiles`; `top_module` |

`ok` of each kind: `lint` when `errors` and `warnings` are 0; `sim` when every folder produced a `results.xml`, no test failed and at least one passed; `synth` when Yosys succeeded, the area is known, there is no latch, every blackbox is a declared macro (`macros` of the target) and, for the `pilot` target, `fits` is true; `dftcheck` when Yosys succeeded and `errors` is 0; `ttcheck` when `errors` is empty. Params per kind besides `target`, `tool`, `tool_version`: `lint` `top`, `language`, `defines`, `include_dirs`, `flags` (`--lint-only -Wall -Wno-fatal`; `-Wno-fatal` changes only Verilator's exit code), `verible_version` (null without Verible); `sim` (`tool` `cocotb`, version of `cocotb-config`) `simulator`, `simulator_version`, `seed`, `test`, `dirs`; `synth` `top`, `language`, `defines`, `include_dirs`, `pdk`, `liberty`, `macros`, `tile_area_headroom_pct`; `dftcheck` `top`, `language`, `defines`, `include_dirs`; `ttcheck` (`tool` `tt-precheck`, `tool_version` `tt-support-tools a329b99`) `pdk`.

Findings and waivers: a `lint` finding is waived by the first `Approved` waiver whose Tool and Rule equal its own (case aside) and whose Location is its `file`, `file:line`, or a glob matching `file` (`fnmatch`, `*` crossing `/`). A `dftcheck` finding uses Tool `dft`; its Location may also be the `object` (exact or glob) or the source `path`/`path:line` (Yosys's `src` attribute, also named at the end of the message). Waivers of the other tools (`ip` with Rule `IP-NNN`, `sdc`, `cdc`, `tt`, `gate`) never match a tool finding. DFT rules: `latch` (a latch, except the latch of a clock-gating cell whose output feeds a flop's clock path), `comb-loop`, `undriven`, `multi-driven` (from Yosys `check` after `proc; flatten`, before optimisation), `undeclared-clock` (flops whose clock is neither an SDC `create_clock` name or port nor a `create_generated_clock` object of a flop-made clock), `gated-clock` (logic other than buffers and inverters in the clock path without a test bypass), `async-reset` (an asynchronous reset, set or load not driven from a top-level port through buffers and inverters, without a test bypass). A test bypass is a top-level input that, held at 0 or 1, makes the net equal to a top-level input (a clock port for clocks), found by constant propagation through the gate-level netlist (`synth -noabc`), a transparent latch passing its data.

### 5.2 `eda/config.toml`

```toml
[tools]
home = "/opt/oss-cad-suite"        # optional; else $NPU_EDA_HOME, else PATH

[[target]]
name = "pilot"                     # unique; "pilot" for the open-shuttle tile
top = "tt_um_acme_npu"             # top module
sources = ["pilot/tt/src/*.v"]     # globs in order, project-relative
include_dirs = ["pilot/tt/src"]
defines = []
language = "verilog"               # verilog | systemverilog
sdc = "constraints/sdc/pilot.sdc"
sim_dirs = ["pilot/tt/test"]       # cocotb make folders
liberty = ""                       # optional: a pinned liberty file for synth --liberty
pdk = "sky130A"                    # optional: sky130A, ihp-sg13g2, ihp-sg13cmos5l, gf180mcuD (the GDS action's names)
macros = []                        # optional: declared hard macros (blackbox module names)
```

A project has one target per top: `pilot` (open-shuttle tile, top `tt_um_<name>`) and/or `production`. Checks judge the target(s) G5 judges (§0). Every path is project-relative (no absolute path, no `..`, forward slashes): a liberty file is pinned by copying it into the project. `name` starts with a letter (letters, digits, `_`, `-`); `top` and each `macros` entry are Verilog names; `defines` are `NAME` or `NAME=VALUE`; unknown keys and tables are errors. Commands default to the `pilot` target, else the first. `pdk` drives the area estimate and the tile size (`synth`), the valid tiles (`tt check`) and the action's `pdk` (`tt workflows`); `tt init` sets it. `npu_harness.edaconfig` parses the file.

### 5.3 Tools and versions

`npu-eda doctor` reports each tool's path and version: `iverilog`/`vvp`, `verilator`, `yosys`, `sby`, `eqy`, `verible-verilog-lint` (optional), `nextpnr-ice40` (optional), `cocotb-config`. Discovery order: `PATH`, `$NPU_EDA_HOME/bin`, `[tools] home` + `/bin`. The OSS CAD Suite release (YosysHQ) provides all but Verible; CI installs Icarus from the OS and cocotb from pip, as the Tiny Tapeout `test.yaml` does. Child processes get `PATH` followed by the two EDA folders, so tools on `PATH` win; `npu-eda sim` puts the simulator's folder first when the simulator came from an EDA folder, because the suite's simulators run the suite's own Python and need its cocotb. `npu-eda doctor` reports each tool's `need`: `required` (Yosys, cocotb), `either` (Icarus `iverilog`/`vvp` or Verilator), `recommended` (SymbiYosys, EQY) or `optional` (Verible, nextpnr).

### 5.4 Quick synthesis and the tile

`npu-eda synth` runs Yosys `synth -top <top>` (with `-flatten`), counts cells, flops and latches, and estimates area: with a liberty (`--liberty` or `liberty` in the target) through `dfflibmap`/`abc -liberty`/`stat -liberty` (`area_method = "liberty"`); otherwise from generic gate counts times per-PDK typical cell areas documented with their source in `edasynth.py` (`area_method = "estimate"`: each Yosys gate counted as the smallest typical cell implementing it, flops with an enable or a synchronous reset adding a mux or a gate, blackboxes 0, any other Yosys cell a 2-input mux; areas from the `sky130_fd_sc_hd` LEF sizes, the `sg13g2_stdcell`/`sg13cmos5l_stdcell` typical liberty and the `gf180mcu_fd_sc_mcu7t5v0` LEF sizes; a PDK without a table needs a liberty file). For an open-shuttle pilot, `tile_area_um2` is the template's tile size (sky130 about 167 × 108 µm, IHP about 202 × 155 µm, GF180 about 340 × 160 µm per tile, times the `tiles` of `info.yaml`, per the template comments) and `fits` is `area_um2 ≤ tile_area_um2 × (1 − tile_area_headroom_pct / 100)`. The die boxes are those of `tt-support-tools` (a329b99) `tech/<pdk>/tile_sizes.yaml`, whose keys are also the valid `tiles` (`npu_harness.tttile.PDKS`). `npu-eda synth` reads the headroom from G5's params (40.0 when G5 does not define it); `--headroom` may raise it, never lower it (exit 2). The Tiny Tapeout GDS action in CI (LibreLane) is the real test; its result may be recorded with `npu-eda import`.

### 5.5 The Tiny Tapeout tile

`npu-eda tt init --pdk sky130|ihp|gf180 --name <name>` (or `--top tt_um_<name>`; `--pdk` also takes the action names and the state names: `ihp` means `ihp-sg13g2`, the plugin's IHP PDK, and `ihp-sg13cmos5l` is the template's CMOS-only default) copies the vendored template into `pilot/tt/` (never over existing files: `info.yaml`, `src/`, `test/`, `docs/info.md`, `.github/workflows/`, `LICENSE`, `.gitignore`, `NOTICE`), writes the top source as `src/tt_um_<name>.v` instead of `src/project.v` (Verilator's `DECLFILENAME`), names the module and the file in `info.yaml` (`top_module`, `source_files`), `test/Makefile` (`PROJECT_SOURCES`) and `test/tb.v`, and adds the `pilot` target (sources `pilot/tt/src/*.v`, include `pilot/tt/src`, sdc `constraints/sdc/pilot.sdc`, sim `pilot/tt/test`, `pdk`) to `eda/config.toml` unless one exists. `tt check` accepts any file `source_files` lists; its PDK is `--pdk`, else the pilot target's `pdk`, else the state's (exit 2 when none). `npu-eda tt check` records a `ttcheck` run of the rules Tiny Tapeout's precheck applies to `info.yaml` and `docs/info.md` (yaml_version, required project keys, `top_module` prefix `tt_um_` and present in the sources, `tiles` valid for the PDK, source files present, pinout keys complete, the "How it works" and "How to test" sections) plus the source files present, the top module in exactly one of them, its port list (exactly the template's eight ports; four for a micro tile, `ua` added with analog pins, power ports tolerated) and the Pin table agreement (a non-blank pinout entry has its row and the row its entry; the two mean the same when, lower-cased with `_` and `-` read as spaces, the pinout text equals the Port or the Description or names the Port). The messages are those of `tt-support-tools` a329b99 (`project_info.py`, `project_checks.py`, `project.py`); `npu_harness.ttyaml` reads `info.yaml` with PyYAML's YAML 1.1 meaning (standard library only) and edits it keeping comments. `npu-eda tt workflows --write` writes `.github/workflows/tt-test.yaml` and `tt-gds.yaml` at the project root: each checks out the project, copies `pilot/tt/` to the workspace root (in the CI workspace only: removing the root's `src`, `test`, `docs`, `info.yaml` and replacing `LICENSE` with the tile's), then runs the template's own steps with the template's action versions and runner (Icarus and cocotb; `TinyTapeout/tt-gds-action` with the PDK's tag, precheck, gl_test); both run on pushes touching `pilot/tt/**` and on `workflow_dispatch`. Without `--write` they are printed. `tt pinout` prints a Pin table from the pinout with Block `BLK-?` to fill.

## 6. Gate definitions

G5 params: `tile_area_headroom_pct = 40.0` (the quick-synthesis area must leave this share of the tile free; the Tiny Tapeout default placement density is 60 %). A project may raise a param, never lower it.

| Gate | closes | next_stage | Artifacts | Checks | Freeze after pass |
| --- | --- | --- | --- | --- | --- |
| G5 RTL freeze | S8 | S9 | `rtl-design.md`, `cdc-review.md`, `waivers.md`, `dft-implementation.md`, `verification-status.md`, `eda/config.toml`; `tile-integration.md` and `pilot/tt/info.yaml` for an open-shuttle pilot | `artifacts_exist`, `state_valid`, `docs_versioned`, `rtl_plan_valid`, `ip_valid`, `lint_clean`, `waivers_valid`, `cdc_reviewed`, `sdc_valid`, `registers_implemented`, `tile_valid`, `synth_fits`, `tests_pass`, `golden_compared`, `dft_rules_clean`, `dft_implemented`, `eda_runs_intact`, `frozen_intact`, `no_placeholders` | `rtl/**`, `pilot/tt/src/**`, `pilot/tt/info.yaml`, `pilot/tt/docs/**`, `constraints/sdc/**`, `eda/config.toml`, `docs/design/**` except `docs/design/waivers.md` |

`tb/**`, `pilot/tt/test/**`, `formal/**` and `docs/verification/**` stay open: S7 continues to G6.

Check meanings (each returns `(passed, detail)`; a missing input fails with `<path> is missing`; every check that reads a run uses the latest **fresh** run of the kind and target, by `created`, and applies the engine-version rule of §5.1):

- `rtl_plan_valid`: Module table rules (§4); every block G5 judges has at least one `Implemented` module; every File declares its Module; `Deferred` only outside the judged target, with a Note; the Sign-off table of rtl-design.md has `rtl-designer` and `chief-architect` rows covering `rtl`.
- `ip_valid`: IP table rules; every non-permissive licence has an `Approved` `ip` waiver.
- `lint_clean`: a fresh `lint` run per judged target with 0 errors and every warning waived (`waived_by` an `Approved` waiver).
- `waivers_valid`: Waiver table rules; no waiver past its expiry (an expiry gate already recorded, or a date before today); every `Approved` waiver of a tool with runs matches at least one finding of that tool's latest run (a waiver that waives nothing is stale and fails).
- `cdc_reviewed`: every S5 CDC row whose blocks are in the judged target has a CDC review row with Status `Reviewed` or an `Approved` waiver; every Instance names a module of the Module table (or `<module>.<instance>` whose module is) present in the target's sources; the Sign-off of cdc-review.md has an `rtl-designer` row covering `cdc`.
- `sdc_valid`: each judged target's SDC file exists; every S5 Clock whose Blocks meet the target's blocks has `create_clock -name <Clock>` with `-period` equal to `1000 / Frequency (MHz)` within 0.5 %; every `set_false_path`, `set_multicycle_path` and `set_max_delay` line carries a `# WAIV-NNN` or `# reason:` comment; every top-level input and output except clocks and the reset has `set_input_delay`/`set_output_delay` or an `Approved` `sdc` waiver.
- `registers_implemented`: every register of the Register table on a judged block appears in the generated register RTL (`regmap.py --emit-sv`), and the generated files are not stale against the table (`regmap.py --check --emit-sv`).
- `tile_valid` (open-shuttle pilot only; passes with "no open-shuttle pilot" otherwise): a fresh `ttcheck` run with no errors; the Sign-off of tile-integration.md has an `rtl-designer` row covering `tile`.
- `synth_fits`: a fresh `synth` run per judged target with 0 latches (or each waived), no blackboxes other than declared macros, and, for the pilot, `fits` true at `tile_area_headroom_pct`; the detail names the area method.
- `tests_pass`: Test table rules; every `cocotb` row's Status agrees with the latest fresh `sim` run of its target (a `Pass` row was run and passed); no test of those runs fails; every VP row with Stage `S6` whose Block is judged has at least one `Pass` Test row.
- `golden_compared`: for every Numerics row whose op an `Implemented` judged block executes (ISA rows of that block naming the op), a passing fresh `sim` run read that op's vector file (`results.vectors`): the RTL is compared with the golden vectors, not only with hand-written expectations.
- `dft_rules_clean`: a fresh `dftcheck` run per judged target with 0 unwaived errors.
- `dft_implemented`: DFT implementation table covers every S5 DFT row whose Blocks meet the judged target; `Implemented` rows name modules or instances present in the sources; the Sign-off of dft-implementation.md has a `dft-engineer` row covering `dft-implementation`.
- `eda_runs_intact`: every `RUN-` cited in a stage-3 document (outside control tables and revision history) exists in either store, parses, has the kind the citing table needs, and is fresh and current.

`npu-state begin S6 --command /npu:rtl` needs G4; `begin S7 --command /npu:verify` needs S6 begun; `begin S8 --command /npu:dft` needs S6 begun. S6, S7 and S8 may be active together; `npu-gate exit-check --hook` runs G5 while S6 or S8 is the latest begun design stage. After G5 passes, `npu-state context` says "Main stage 3 (design) RTL frozen; S7 verification continues to G6; stage 4 is not built yet." `npu-gate approve-docs` approves at G5 the stage-3 documents and the risk register.

## 7. CLI interfaces

Common rules of Phase 1 §7 apply (`--project-dir`, `--json`, exit 0 ok / 1 findings or failure / 2 usage or missing tool, `--hook` silent outside a project, exit 141 on a closed stdout). Every run command records a run unless `--no-record` and prints its run ID (`Run: RUN-… (<kind>; recorded in eda/runs/RUN-….json)`, then the unwaived findings and a summary; `--json` prints the record). An invalid `eda/config.toml` or input is exit 1.

| Command | Behaviour |
| --- | --- |
| `npu-eda doctor [--json]` | Tool paths and versions (§5.3); exit 1 when a required tool is missing (Icarus or Verilator, Yosys, cocotb). |
| `npu-eda lint [--target T] [--no-record] [--json]` | Verilator `--lint-only -Wall` (and Verible when present) on the target's sources; waivers applied from `waivers.md`; exit 1 on unwaived findings. |
| `npu-eda sim [--target T] [--dir D …] [--test NAME] [--seed N] [--simulator icarus\|verilator] [--no-record] [--json]` | Run cocotb (`make SIM=<sim> SIM_BUILD=<temp> COCOTB_RESULTS_FILE=<temp>` in each `sim_dirs` folder, with `PYTHONDONTWRITEBYTECODE=1`, no `GATES`, the seed as `COCOTB_RANDOM_SEED` and the test as `COCOTB_TEST_FILTER`; `RANDOM_SEED`/`TESTCASE` for cocotb 1.x), parse `results.xml`; exit 1 when a test fails, a folder gives no results or no test passes. |
| `npu-eda synth [--target T] [--liberty PATH] [--headroom PCT] [--no-record] [--json]` | Quick synthesis (§5.4); exit 1 on latches, undeclared blackboxes or a tile that does not fit. |
| `npu-eda dftcheck [--target T] [--no-record] [--json]` | DFT rules (§5.1); exit 1 on unwaived errors. |
| `npu-eda tt init --pdk P --name N`, `tt check`, `tt workflows [--write]`, `tt pinout` | §5.5; `tt pinout` prints the Pin table from `info.yaml` for review. |
| `npu-eda import --tool NAME --file PATH … [--input PATH …] [--note TEXT] [--no-record] [--json]` | Record an `import` run in the EDA store (an outside result such as the GDS action's reports), as `npu-perf import`. |
| `npu-eda runs [--kind K] [--json]`, `show RUN-ID [--json]`, `check [RUN-ID …] [--json]` | As `npu-perf` (Phase 2 §7) on the EDA store; `check` takes by default every `RUN-` cited in `docs/design/**` and `docs/verification/**` (control tables and revision histories aside), finds a run in either store and reports `missing`, `invalid`, `stale`, `outdated` (an `npu-eda` run of an older engine version) or `failed`; exit 1 unless all are `ok`. |
| `npu-eda mcp` | Serve these operations over MCP stdio (§10). |
| `regmap.py --emit-sv [--out rtl/regs/gen] [--microarch PATH]` | Write SystemVerilog register blocks instead of the SystemRDL: one module `<block>_regs` per block in `<out>/<block>_regs.sv` (any project folder; `pilot/tt/src` for a tile), first line exactly `// Generated by regmap.py from <register-map.md path> version <control-table Version, or unversioned> -- do not edit`; an APB subordinate (zero wait states) when the block's `in` Port-table row names APB or no row names a register bus, a simple register bus (`reg_we`, `reg_re`, `reg_addr`, `reg_wdata`, `reg_rdata`) when its Protocol says `reg`, `regbus`, `csr`, `simple` or `native`; Verilator `-Wall` clean. `--check --emit-sv` compares the folder's `.sv` files like the `.rdl` files (`sv-drift`; files without the header are left alone). |
| `npu-trace validate`, `evidence` | Default file lists include the stage-3 documents that exist. |

## 8. Phase 3 subagents

| Name | Model | Preloaded skills | Role |
| --- | --- | --- | --- |
| `rtl-designer` (extended) | sonnet | sv-rtl-coding-standards, rtl-lint, cdc-implementation, sdc-constraints, ip-integration, tiny-tapeout-tile, waiver-management | S6 lead: RTL, tile, lint, CDC, SDC |
| `dv-engineer` (extended) | sonnet | cocotb-testbench, bit-exact-compare, regression-triage, verification-plan | S7: cocotb tests, golden compare, regressions |
| `formal-engineer` (new) | sonnet | formal-sva | S7 formal: SVA properties, SymbiYosys runs |
| `dft-engineer` (extended) | sonnet | dft-implementation, dft-architecture | S8: scan-ready RTL, test access, DFT rules |
| `security-architect` (new) | opus | security review of debug lock, key storage, test-mode lockout | Reviews S6 RTL and the DFT access against the security requirements; advisory at G5 |
| `physical-design-engineer` (extended) | sonnet | synthesis-check | Quick synthesis and tile fit in S6 |
| `compiler-engineer` (extended) | sonnet | register-map | Register RTL and C headers from the register map |
| `gate-reviewer` (extended) | sonnet | gate-review | G5 checklist |

## 9. Skills

Command skills: `rtl` (`/npu:rtl [block|top]`), `verify` (`/npu:verify [block|top] [--formal]`), `dft` (`/npu:dft`). Capability skills: `tiny-tapeout-tile`, `sv-rtl-coding-standards`, `rtl-lint`, `waiver-management`, `ip-integration`, `cdc-implementation`, `sdc-constraints`, `cocotb-testbench`, `bit-exact-compare`, `formal-sva`, `synthesis-check`, `dft-implementation`, `regression-triage`, `fpga-prototyping`. Updated: `eda-env-doctor` (OSS CAD Suite, `npu-eda doctor`), `register-map` (`--emit-sv`), `gate-review` (G5 checklist), `next`, `stage`, `status`, `harness-setup` (stage-3 instructions in the project CLAUDE.md and AGENTS.md templates).

## 10. MCP server `eda`

`npu-eda mcp` serves `eda_doctor`, `eda_lint`, `eda_sim`, `eda_synth`, `eda_dftcheck`, `eda_tt_check`, `eda_runs` and `eda_show`, with the same inputs and outputs as the CLI (each takes `project_dir`; the run tools `target` (`eda_tt_check`: `pdk`), `record` (default true) and `json`; `eda_sim` also `dir`, `test`, `seed`, `simulator`; `eda_synth` `liberty`, `headroom`; `eda_runs` `kind`; `eda_show` `run`). Server `eda` in `.mcp.json` (`${CLAUDE_PLUGIN_ROOT}/scripts/cli/npu-eda mcp`), `.codex-plugin/mcp.json` and `.cursor-plugin/mcp.json` (`npu-eda mcp` on PATH); `serverInfo.name` `npu-eda`. A verdict (findings, a failing test, a tile that does not fit) is the tool's content; a missing tool or a usage error is `isError: true`; protocol as the other servers (MCP 2024-11-05 to 2025-11-25). Tools are named `mcp__plugin_npu_eda__*` in Claude Code.

## 11. Hooks

No new hook entries: the PostToolUse `npu-lint --hook` dispatch (Phase 2 §11) gains three file types.

| # | File | Check | On failure |
| --- | --- | --- | --- |
| 13 | `rtl/**/*.{v,sv,svh}`, `pilot/tt/src/**/*.{v,sv}` | Verilator `--lint-only -Wall` of the target whose sources hold (or include) the file, as `npu-eda lint`, waivers applied; reports the unwaived findings in the written file and every unwaived error of the target; a file no target holds is linted alone; Icarus parse (`iverilog -g2012 -t null`) when Verilator is missing; skipped when neither is. Other HDL keeps hook 7 | Block with the findings |
| 14 | `constraints/sdc/*.sdc` | Structural: `create_clock` names are Clock-table clocks with the right period; exceptions carry a reason | Block with the problems |
| 15 | `pilot/tt/info.yaml`, `pilot/tt/docs/info.md` | The `ttcheck` rules of §5.5 that need no other file (`tiles` checked against every PDK's sizes) | Block with the problems |

The guard (hook 3) freezes the G5 paths after G5 through `config/gates.toml` (§6).

## 12. CI and evals

The plugin's `.github/workflows/tt-examples.yaml` runs, for every example with `pilot/tt/`, Icarus (apt), cocotb (pip, the tile's `test/requirements.txt`) and `npu-eda sim --target pilot --no-record` on every push (passing when no example has a tile), and, on `workflow_dispatch` (optional input `example`), one matrix job per example tile: the tile copied to the workspace root, then the Tiny Tapeout GDS action with the pilot target's `pdk`, the precheck and the gate-level test at that PDK's tag (one step set per tag: `uses:` takes no expression). The action uploads fixed artifact names, so with several example tiles dispatch one example at a time. `evals/score_phase3.py` scores each example: G5 checks passed, tests passing, VP S6 rows covered, unwaived lint and DFT findings, tile fill, waivers per thousand lines of RTL.

Independent design reviews use eight criteria, 0–5 each (40 in all): 1 specification and micro-architecture conformance; 2 RTL quality and coding standards; 3 verification depth (bit-exact against the golden model, VP coverage, corner cases); 4 lint, CDC and waiver discipline; 5 timing constraints and synthesis fit; 6 DFT readiness and test access; 7 integration (tile pinout, registers, IP, documentation); 8 evidence and traceability.
