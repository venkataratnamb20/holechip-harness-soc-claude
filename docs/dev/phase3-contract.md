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
lib/npu_harness/cli_eda.py       # npu-eda
lib/npu_harness/mcp_eda.py       # npu-eda mcp: the "eda" MCP server
scripts/cli/npu-eda
.mcp.json                        # adds the "eda" server; .codex-plugin/mcp.json and .cursor-plugin/mcp.json too
skills/tiny-tapeout-tile/templates/{sky130,ihp,gf180}/   # vendored TT templates (Apache-2.0, NOTICE with source commit)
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

Same schema and ID rule as Phase 2 §5.1, in the EDA store (`runs.EDA_RUN_DIR`, `runs.write_record` puts a record in the home store of its kind). Kinds: `lint`, `sim`, `synth`, `dftcheck`, `ttcheck`, and `import` for results of a CI run (for example the Tiny Tapeout GDS action's metrics). `engine` is `npu-eda`, `engine_version` is `edatools.ENGINE_VERSION` (`"1"`; bumped whenever a result shape changes, pinned by a test as in Phase 2). `params` always hold `target`, `tool` and `tool_version` (the version line the tool prints), plus every result-changing option. `inputs` list every file the tool read: sources, includes, `eda/config.toml`, `docs/design/waivers.md` for lint, test files and the golden vectors for sim, the SDC and liberty for synth. A run is stale when any input changed (Phase 2 rule); a run whose `engine_version` is below the current one is not evidence.

Results by kind (fields the gate checks read; tools may add more):

| Kind | `results` fields |
| --- | --- |
| `lint` | `findings`: list of `{tool, rule, severity (error\|warning), file, line, message, waived_by}`; `errors`, `warnings`, `waived` (counts); `top` |
| `sim` | `tests`: list of `{name (path::function), status (pass\|fail\|skip), sim_time_ns, seed}`; `passed`, `failed`, `skipped`; `vectors`: the `model/vectors/*` files the tests read; `simulator` |
| `synth` | `top`; `cells` (by type); `total_cells`; `flops`; `latches`; `blackboxes`; `area_um2`; `area_method` (`liberty` or `estimate`); `tile_area_um2` (open shuttle); `fill_pct`; `fits` |
| `dftcheck` | `findings`: list of `{rule, severity, object, message, waived_by}` for latches, combinational loops, flops on undeclared clocks, uncontrollable asynchronous resets, gated clocks without a test bypass, undriven or multi-driven nets; `errors`, `waived`; `flops_by_clock` |
| `ttcheck` | `errors`: list of messages (info.yaml, docs/info.md, top-module ports, pinout vs Pin table); `pdk`; `tiles`; `top_module` |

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
```

A project has one target per top: `pilot` (open-shuttle tile, top `tt_um_<name>`) and/or `production`. Checks judge the target(s) G5 judges (§0).

### 5.3 Tools and versions

`npu-eda doctor` reports each tool's path and version: `iverilog`/`vvp`, `verilator`, `yosys`, `sby`, `eqy`, `verible-verilog-lint` (optional), `nextpnr-ice40` (optional), `cocotb-config`. Discovery order: `PATH`, `$NPU_EDA_HOME/bin`, `[tools] home` + `/bin`. The OSS CAD Suite release (YosysHQ) provides all but Verible; CI installs Icarus from the OS and cocotb from pip, as the Tiny Tapeout `test.yaml` does.

### 5.4 Quick synthesis and the tile

`npu-eda synth` runs Yosys `synth -top <top>` (with `-flatten`), counts cells, flops and latches, and estimates area: with a liberty (`--liberty` or `liberty` in the target) through `dfflibmap`/`abc -liberty`/`stat -liberty` (`area_method = "liberty"`); otherwise from generic gate counts times per-PDK typical cell areas documented with their source in `edasynth.py` (`area_method = "estimate"`). For an open-shuttle pilot, `tile_area_um2` is the template's tile size (sky130 about 167 × 108 µm, IHP about 202 × 155 µm, GF180 about 340 × 160 µm per tile, times the `tiles` of `info.yaml`, per the template comments) and `fits` is `area_um2 ≤ tile_area_um2 × (1 − tile_area_headroom_pct / 100)`. The Tiny Tapeout GDS action in CI (LibreLane) is the real test; its result may be recorded with `npu-eda import`.

### 5.5 The Tiny Tapeout tile

`npu-eda tt init --pdk sky130|ihp|gf180 --name <name>` copies the vendored template into `pilot/tt/` (never over existing files), sets `top_module` to `tt_um_<name>` in `info.yaml` and `src/project.v`, and adds the `pilot` target to `eda/config.toml`. `npu-eda tt check` records a `ttcheck` run of the rules Tiny Tapeout's precheck applies to `info.yaml` and `docs/info.md` (yaml_version, required project keys, `top_module` prefix `tt_um_` and present in the sources, `tiles` valid for the PDK, source files present, pinout keys complete, the "How it works" and "How to test" sections) plus the top module's port list (exactly the template's eight ports) and the Pin table agreement. `npu-eda tt workflows --write` writes `.github/workflows/tt-test.yaml` and `tt-gds.yaml` at the project root: each checks out the project, copies `pilot/tt/` to the workspace root, then runs the template's own steps (Icarus and cocotb; `TinyTapeout/tt-gds-action` with the PDK's tag, precheck, gl_test).

## 6. Gate definitions

G5 params: `tile_area_headroom_pct = 40.0` (the quick-synthesis area must leave this share of the tile free; the Tiny Tapeout default placement density is 60 %). A project may raise a param, never lower it.

| Gate | closes | next_stage | Artifacts | Checks | Freeze after pass |
| --- | --- | --- | --- | --- | --- |
| G5 RTL freeze | S8 | S9 | `rtl-design.md`, `cdc-review.md`, `waivers.md`, `dft-implementation.md`, `verification-status.md`, `eda/config.toml`; `tile-integration.md` and `pilot/tt/info.yaml` for an open-shuttle pilot | `artifacts_exist`, `state_valid`, `docs_versioned`, `rtl_plan_valid`, `ip_valid`, `lint_clean`, `waivers_valid`, `cdc_reviewed`, `sdc_valid`, `registers_implemented`, `tile_valid`, `synth_fits`, `tests_pass`, `golden_compared`, `dft_rules_clean`, `dft_implemented`, `eda_runs_intact`, `frozen_intact`, `no_placeholders` | `rtl/**`, `pilot/tt/src/**`, `pilot/tt/info.yaml`, `pilot/tt/docs/**`, `constraints/sdc/**`, `eda/config.toml`, `docs/design/rtl-design.md`, `docs/design/tile-integration.md`, `docs/design/cdc-review.md`, `docs/design/dft-implementation.md`, `docs/design/*/**` |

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

Common rules of Phase 1 §7 apply (`--project-dir`, `--json`, exit 0 ok / 1 findings or failure / 2 usage or missing tool, `--hook` silent outside a project, exit 141 on a closed stdout). Every run command records a run unless `--no-record` and prints its run ID.

| Command | Behaviour |
| --- | --- |
| `npu-eda doctor [--json]` | Tool paths and versions (§5.3); exit 1 when a required tool is missing (Icarus or Verilator, Yosys, cocotb). |
| `npu-eda lint [--target T] [--no-record] [--json]` | Verilator `--lint-only -Wall` (and Verible when present) on the target's sources; waivers applied from `waivers.md`; exit 1 on unwaived findings. |
| `npu-eda sim [--target T] [--dir D] [--test NAME] [--seed N] [--no-record] [--json]` | Run cocotb (`make` in each `sim_dirs` folder, Icarus by default, `SIM=verilator` allowed), parse `results.xml`; exit 1 when a test fails. |
| `npu-eda synth [--target T] [--liberty PATH] [--no-record] [--json]` | Quick synthesis (§5.4); exit 1 on latches, blackboxes or a tile that does not fit. |
| `npu-eda dftcheck [--target T] [--no-record] [--json]` | DFT rules (§5.1); exit 1 on unwaived errors. |
| `npu-eda tt init --pdk P --name N`, `tt check`, `tt workflows [--write]`, `tt pinout` | §5.5; `tt pinout` prints the Pin table from `info.yaml` for review. |
| `npu-eda runs [--kind K] [--json]`, `show RUN-ID`, `check [RUN-ID …]` | As `npu-perf` (Phase 2 §7) on the EDA store. |
| `npu-eda mcp` | Serve these operations over MCP stdio (§10). |
| `regmap.py --emit-sv [--out rtl/regs/gen]` | Also write SystemVerilog register blocks (one module per block, APB or the protocol the Port table gives the block's register port); `--check --emit-sv` compares them like the `.rdl` files. |
| `npu-trace validate`, `evidence` | Default file lists include the stage-3 documents that exist. |

## 8. Phase 3 subagents

| Name | Model | Preloaded skills | Role |
| --- | --- | --- | --- |
| `rtl-designer` (extended) | sonnet | sv-rtl-coding-standards, rtl-lint, cdc-implementation, sdc-constraints, ip-integration, tiny-tapeout-tile, waiver-management | S6 lead: RTL, tile, lint, CDC, SDC; owns rtl-design.md, cdc-review.md, tile-integration.md and waivers.md |
| `dv-engineer` (extended) | sonnet | cocotb-testbench, bit-exact-compare, regression-triage, verification-plan | S7: cocotb tests, golden compare, regressions; owns verification-status.md |
| `formal-engineer` (new) | sonnet | formal-sva | S7 formal: SVA properties, SymbiYosys runs; adds `formal` Test rows; never changes RTL |
| `dft-engineer` (extended) | sonnet | dft-implementation, dft-architecture | S8: scan-ready RTL, test access, DFT rules; owns dft-implementation.md |
| `security-architect` (new) | opus | dft-implementation, register-map, risk-register, decision-record | Reviews S6 RTL and the S8 test access against the `REQ-SEC-` and `REQ-DBG-` requirements (debug lock, key storage, test-mode lockout); advisory at G5: a Sign-off row whose Note starts `advisory:` in rtl-design.md (Scope `rtl`) and dft-implementation.md (Scope `dft-implementation`) |
| `physical-design-engineer` (extended) | sonnet | synthesis-check | Quick synthesis and tile fit in S6 (and the test logic's area in S8) |
| `compiler-engineer` (extended) | sonnet | register-map | Register RTL from the register map (`regmap.py --emit-sv`); C headers from the same SystemRDL |
| `chief-architect` (extended) | opus | waiver-management | Accountable for S6: Sign-off of rtl-design.md covering `rtl` (with `ip`, `waivers`), approver of design waivers, decides `Deferred` modules and whether a security finding blocks G5 |
| `gate-reviewer` (extended) | sonnet | gate-review | G5 checklist |

Extended agents keep the preloaded skills of the earlier phases and add the ones listed (the rtl-designer, for example, keeps its five S5 skills). `npu_harness.layout.AGENTS` gains `formal-engineer` and `security-architect`, so they may own documents and sign Sign-off rows.

## 9. Skills

Command skills: `rtl` (`/npu:rtl [block|top]`), `verify` (`/npu:verify [block|top] [--formal]`), `dft` (`/npu:dft`). Capability skills: `tiny-tapeout-tile`, `sv-rtl-coding-standards`, `rtl-lint`, `waiver-management`, `ip-integration`, `cdc-implementation`, `sdc-constraints`, `cocotb-testbench`, `bit-exact-compare`, `formal-sva`, `synthesis-check`, `dft-implementation`, `regression-triage`, `fpga-prototyping`. Updated: `eda-env-doctor` (OSS CAD Suite, `npu-eda doctor`), `register-map` (`--emit-sv`), `gate-review` (G5 checklist), `next`, `stage`, `status`, `harness-setup` (stage-3 instructions in the project CLAUDE.md and AGENTS.md templates).

Capability skills follow Phase 1 §9 like the Phase 2 ones; a document template has the control table with the `DE` or `VE` document ID, the exact §4 headers, `EXAMPLE` markers on sample rows and a revision history. The HDL, cocotb and SymbiYosys templates are tested with the real tools (lint with `verilator -Wall`, compile with Icarus, synthesize with Yosys, simulate with cocotb, prove with SymbiYosys).

| Skill | Stage | Writes | Template |
| --- | --- | --- | --- |
| `sv-rtl-coding-standards` | S6 | RTL under `rtl/` and `pilot/tt/src/`, rtl-design.md (Module, IP, Sign-off) | yes (rtl-design.md, `mac_lane.v`; tested language subset in references) |
| `rtl-lint` | S6 | `lint` runs; fixes, or Proposed waivers | — (Verilator warning reference) |
| `waiver-management` | S6–S12 | waivers.md | yes |
| `ip-integration` | S6 | IP table of rtl-design.md | — (AXI4-Lite, APB, SPI, Wishbone checklists; open IP sources) |
| `cdc-implementation` | S6 | synchronizer RTL, cdc-review.md | yes (cdc-review.md; 2-flop, reset, pulse, handshake and async-FIFO synchronizers) |
| `sdc-constraints` | S6–S11 | `constraints/sdc/<target>.sdc` | yes (`pilot.sdc`) |
| `cocotb-testbench` | S6–S7 | `tb/<block>/`, `pilot/tt/test/`, verification-status.md (Test, Sign-off) | yes (verification-status.md, `Makefile`, `test_mac_lane.py`) |
| `bit-exact-compare` | S6–S7, S9, S14 | golden comparisons in the benches, the first-divergence report | — (report format) |
| `formal-sva` | S7 | `formal/<name>.sby`, `formal/<name>_formal.sv`, `formal` Test rows | yes (`mac_lane.sby`, `mac_lane_formal.sv`) |
| `synthesis-check` | S6, S8 | `synth` runs and the tile fit in rtl-design.md | — (reading Yosys results) |
| `dft-implementation` | S8 | test-access RTL, dft-implementation.md | yes |
| `regression-triage` | S6–S7 | bug notes in verification-status.md | — (waveforms) |
| `fpga-prototyping` | S6–S7 (optional), S13 | FPGA builds outside the repository, board constraints | — (iCE40 and ECP5 flows) |

Conventions the skills teach, which the checks and CLIs of the other components must accept:

- **Sign-off scopes by document.** rtl-design.md: `rtl-designer` and `chief-architect` rows covering `rtl` (required by `rtl_plan_valid`); `ip`, `sdc` and `waivers` record those reviews in the same table; tile-integration.md: `tile`; cdc-review.md: `cdc`; dft-implementation.md: `dft-implementation`; verification-status.md: `tests`. waivers.md has no Sign-off table (each row has its approver).
- **Vector files by literal path.** A cocotb test names each golden vector file as one string literal holding the project-relative path (`"model/vectors/gemm_i8.jsonl"`) and finds it upward from the test file, so the same test runs in the project and in a CI copy of `pilot/tt/` at the workspace root; `npu-eda sim` records the literals it finds in the tests it ran as `results.vectors` and as run inputs.
- **IP licence waivers.** An `ip` waiver has Rule the IP's `IP-NNN` and Location the IP's files; the IP row's Note names the `WAIV-NNN`.
- **SDC comments.** An exception ends its Tcl command with `;` before the comment (`set_false_path -from [get_ports rst_n] ;# reason: ...`), because Tcl reads `#` as a comment only where a command may start; `sdc_valid` and hook 14 read the comment on the same line, after the `;`, or a full `# reason:` / `# WAIV-NNN` comment line directly above the command. A port without an IO delay is waived with Tool `sdc`, Rule `io-delay` and Location the port.
- **The tile's top file.** Verilator `-Wall` reports `DECLFILENAME` for the template's `src/project.v` holding `tt_um_<name>`; the skills rename it to `src/tt_um_<name>.v` (with `info.yaml` `source_files` and `test/Makefile` `PROJECT_SOURCES`).
- **Register RTL of a tile.** For an open-shuttle pilot, `regmap.py --emit-sv --out pilot/tt/src` puts the register blocks where the tile builds them; `registers_implemented` and `--check --emit-sv` look for them in the target's sources.
- **Formal evidence.** No run kind records SymbiYosys results; a `formal` Test row is `Pass` when every task of its job ended `DONE (PASS, rc=0)` on the current RTL, and the `DONE` lines with their date are written in verification-status.md, where the gate reviewer judges them (checklist item G5-H13). Formal sources stay at `formal/*.sby` and `formal/*.sv`, never in a subfolder whose name contains `_`: those are SymbiYosys work folders, which the gate ignores like `sim_build/` and `results.xml`.
- **Waivers by tool.** A waiver waives only findings of its own Tool (`verilator` or `verible` for lint, `dft` for dftcheck, `yosys` for synthesis, `ip` for a licence) and never carries a finding through its expiry gate. A latch is waived as a `dft` `latch` finding; `synth_fits` then accepts the latch count of synthesis. The skills tell authors to copy the rule name from the finding.
- **Closing a design stage.** `/npu:rtl` closes with `npu-state end S6`, `/npu:verify` with `npu-state end S7` and `/npu:dft` with `npu-state end S8`, because a plain `npu-state end` exits 1 while several of them run.

## 10. MCP server `eda`

`npu-eda mcp` serves `eda_doctor`, `eda_lint`, `eda_sim`, `eda_synth`, `eda_dftcheck`, `eda_tt_check`, `eda_runs` and `eda_show`, with the same inputs and outputs as the CLI (JSON). Tools are named `mcp__plugin_npu_eda__*` in Claude Code.

## 11. Hooks

No new hook entries: the PostToolUse `npu-lint --hook` dispatch (Phase 2 §11) gains three file types.

| # | File | Check | On failure |
| --- | --- | --- | --- |
| 13 | `rtl/**/*.{v,sv,svh}`, `pilot/tt/src/**/*.{v,sv}` | Verilator `--lint-only` of the target that holds the file, waivers applied; Icarus parse when Verilator is missing; skipped when neither is | Block with the findings |
| 14 | `constraints/sdc/*.sdc` | Structural: `create_clock` names are Clock-table clocks with the right period; exceptions carry a reason | Block with the problems |
| 15 | `pilot/tt/info.yaml`, `pilot/tt/docs/info.md` | The `ttcheck` rules of §5.5 that need no other file | Block with the problems |

The guard (hook 3) freezes the G5 paths after G5 through `config/gates.toml` (§6).

## 12. CI and evals

The plugin's `.github/workflows/tt-examples.yaml` runs, for every example with `pilot/tt/`, Icarus and cocotb (`npu-eda sim --target pilot --no-record`) on every push, and, on `workflow_dispatch`, the Tiny Tapeout GDS action, precheck and gate-level test with the tile copied to the workspace root. `evals/score_phase3.py` scores each example: G5 checks passed, tests passing, VP S6 rows covered, unwaived lint and DFT findings, tile fill, waivers per thousand lines of RTL.

Independent design reviews use eight criteria, 0–5 each (40 in all): 1 specification and micro-architecture conformance; 2 RTL quality and coding standards; 3 verification depth (bit-exact against the golden model, VP coverage, corner cases); 4 lint, CDC and waiver discipline; 5 timing constraints and synthesis fit; 6 DFT readiness and test access; 7 integration (tile pinout, registers, IP, documentation); 8 evidence and traceability.
