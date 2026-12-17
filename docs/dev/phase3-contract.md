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

`npu_harness.layout` registers every key above (both layouts, same path; the owners in `layout.OWNERS`); `Layout.documents()` includes the stage-3 Markdown documents and `Layout.versioned_documents()` adds them in layout 2; `validated_dirs` adds `docs/design/` and `docs/verification/` (`layout.STAGE3_ROOTS`, with their AREAs in `layout.DOCUMENT_AREAS`). `rtl/`, `tb/`, `pilot/`, `formal/` and `eda/` are fixed project paths like `perf/` (`layout.FIXED_PATHS`). The tile folder of the pilot is exactly the template's layout, so a copy of `pilot/tt/` at the root of a repository is a valid Tiny Tapeout project.

The machine tables a document must hold (`missing-table` and `empty-table` errors) are the Module table (rtl-design.md), the Pin table (tile-integration.md), the DFT implementation table and the Test table. The IP, CDC-review and Waiver tables are optional machine tables, like the Sign-off table: a project may integrate no IP, cross no clocks or waive nothing, so they are validated wherever they appear and required only by the G5 checks that read them (`cdc_reviewed` needs a review row for every judged crossing; `waivers_valid` needs the Waiver table's header in waivers.md, with no rows when nothing is waived). `layout.PILOT_ONLY` names the G5 artifacts only an open-shuttle pilot needs (`tile-integration.md`, `pilot/tt/info.yaml`).

## 3. IDs

New ID kinds (`npu_harness.ids.ID_PATTERNS`), citable and checked like the earlier kinds:

| Prefix | Pattern | Meaning | Defined in |
| --- | --- | --- | --- |
| `IP-NNN` | `IP-\d{3,}` | Integrated third-party or reused IP | IP table, `rtl-design.md` |
| `WAIV-NNN` | `WAIV-\d{3,}` | Waiver of a tool finding or a gate rule | Waiver table, `waivers.md` |
| `TEST-NNN` | `TEST-\d{3,}` | A test, proof or check that verifies VP rows | Test table, `verification-status.md` |

A `RUN-` ID is defined when `perf/runs/<ID>.json` or `eda/runs/<ID>.json` exists (`citations.defined(docs, layout, adr_names, run_names, eda_run_names)`; the dangling-reference warning then reads "no perf/runs/<ID>.json or eda/runs/<ID>.json exists", naming the stores that exist). `IP-`, `WAIV-` and `TEST-` citations that their table does not define are `dangling-reference` warnings like the earlier kinds (retired and history lines exempt). RTL modules, ports and instances are named by their Verilog names, not IDs. The allocation chain extends: `VP → TEST` (Test table), `BLK → module` (Module table), `BLK → pin` (Pin table). `npu-trace allocation` prints `VP → TEST` as a `## Verification status (VP -> TEST)` table (VP, Block, Stage, Tests, Passing; JSON key `verification`) once verification-status.md exists (`allocation.verification`); `--write` leaves it out of `allocation.md`, which G4 freezes and `npu-gate ci` re-checks at G3 and G4. In stage-3 documents a `RUN-` ID is evidence, as in stage 2.

## 4. Machine tables (exact headers, exact column order)

- **Module** (`rtl-design.md`): `| Module | File | Block | Target | Status | Note |`. Module: a Verilog module name (`[A-Za-z_][A-Za-z0-9_$]*`), unique. File: a project-relative `.v` or `.sv` path (no spaces, not absolute, no `..` part) that exists and declares `module <Module>`. Block: one `BLK-` ID of the Block table. Target: `pilot`, `production` or `both`. Status: `Implemented` or `Deferred`. A `Deferred` row needs a Note (the reason; rule `note`) and is only allowed for a block outside the target G5 judges (§0 "What G5 judges"). Note is optional otherwise.
- **IP** (`rtl-design.md`, optional): `| ID | IP | Source | Version | License | Blocks | Interface | Note |`. ID: `IP-NNN`, unique. Source: a URL or an `[S#]` tag of the source pack. Version: a tag, release or commit. License: an SPDX identifier or expression (identifiers joined by `AND`, `OR` or `WITH`). Blocks: `BLK-` IDs. Every column but Note is required. Licences other than permissive or open-hardware ones (`layout.PERMISSIVE_LICENSES`: `Apache-2.0`, `MIT`, `BSD-2-Clause`, `BSD-3-Clause`, `ISC`, `CERN-OHL-P-2.0`, `CERN-OHL-W-2.0`, `CERN-OHL-S-2.0`, `SHL-0.51`, `SHL-2.1`) need a waiver. An expression is permissive when one of its `OR` alternatives has every `AND` part (its `WITH` exception dropped) in that list (`designchecks.is_permissive`); another licence passes only when an `Approved` waiver has Tool `ip` and Rule the row's `IP-NNN` (Location: the IP's source file or folder), and the row's Note names that `WAIV-NNN`.
- **Pin** (`tile-integration.md`): `| Pin | Port | Block | Direction | Description |`. Pin: one of `ui_in[0]`…`ui_in[7]`, `uo_out[0]`…`uo_out[7]`, `uio[0]`…`uio[7]`, `clk`, `rst_n`, `ena` (`layout.TT_PINS`), each at most once. Port: a port of the Port table (Peer `external`) on Block (checked by `tile_valid`, which reads microarch-spec.md). Direction: `in`, `out` or `inout` (`uio` pins may be any; `ui_in`, `clk`, `rst_n` and `ena` in, `uo_out` out; rule `pin-direction`). Description is optional. Every pin of `info.yaml`'s pinout that is not blank has a row with the same meaning (a `ttcheck` rule).
- **CDC review** (`cdc-review.md`, optional): `| From clock | To clock | Signal | Synchronizer | Instance | Status |`. From clock, To clock, Signal, Synchronizer: a row of the S5 CDC table (same values; the row rules of the CDC table apply: the clocks differ and To clock is not `async`). Instance: the hierarchical instance or module of the synchronizer in the RTL (a module name of the Module table, or `<module>.<instance>`, deeper levels allowed; rule `instance`). Status: `Reviewed` or a `WAIV-` ID.
- **Waiver** (`waivers.md`): `| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |`. ID: `WAIV-NNN`, unique. Tool: `verilator`, `verible`, `yosys`, `sdc`, `cdc`, `dft`, `tt`, `ip` or `gate`. Rule: the tool's rule name (Verilator warning code, `latch`, `comb-loop`, ...), a check name, `io-delay` (an SDC top-level port without an I/O delay) or, for `ip`, the licence. Location: `path`, `path:line` or a glob, project-relative (no spaces, not absolute, no `..` part); for an `ip` waiver the IP's ID, for an `io-delay` waiver a port name or glob. Owner and Approver: roles of §8 or names; Approver differs from Owner (case and surrounding spaces aside; rule `approver`). Expiry: a gate ID `G0`–`G12` (the waiver cannot carry a finding through that gate: it is expired while that gate, or a later one, is judged and once that gate is passed or waived) or a date `YYYY-MM-DD` (expired after it). Status: `Proposed`, `Approved` or `Closed`. Only `Approved` waivers waive findings; `Closed` ones are history. Every column is required. The EDA tools apply the waivers when they record a run (`waived_by` in a finding); the gate checks trust `waived_by` only when it names an `Approved` row of the finding's tool (a lint finding's `tool`, `dft` for a dftcheck finding).
- **DFT implementation** (`dft-implementation.md`): `| Item | Approach | Implementation | Blocks | Status | Note |`. Item: the Item of an S5 DFT row (same text). Implementation: the RTL modules or instances that implement it, comma-separated `<module>` or `<module>.<instance>`, required for an `Implemented` row (rule `implementation`), `—` otherwise. Blocks: `BLK-` IDs or `all`. Status: `Implemented`, `Deferred` or `Not applicable`; the last two need a Note (rule `note`).
- **Test** (`verification-status.md`): `| ID | Test | VP | Block | Kind | Status |`. ID: `TEST-NNN`, unique. Test: `path::function` for a cocotb test (required for Kind `cocotb`; the function a Python identifier), `path` for a SymbiYosys task or another check; the path project-relative without spaces (rule `test-ref`). VP: `VP-` IDs. Block: one `BLK-` ID. Kind: `cocotb`, `formal`, `lint`, `synth`, `inspection` or `analysis`. Status: `Pass`, `Fail` or `Planned`; a `cocotb` row is `Pass` only when the latest fresh `sim` run that ran it passed it (`tests_pass`). The sim run names the test exactly as the Test cell does (`pilot/tt/test/test_gemm.py::test_gemm_vectors`).
- **Sign-off** (Phase 2 §4.2) gains the scopes `rtl`, `ip`, `tile`, `cdc`, `sdc`, `waivers`, `dft-implementation` and `tests` (rtl-design.md: `rtl`, `ip`; tile-integration.md: `tile`; cdc-review.md: `cdc`; the SDC review: `sdc`; waivers.md: `waivers`; dft-implementation.md: `dft-implementation`; verification-status.md: `tests`), and its Role may name the Phase 3 subagents `formal-engineer` and `security-architect`. G5 requires `rtl-designer` and `chief-architect` covering `rtl` (rtl-design.md), `rtl-designer` covering `cdc` (cdc-review.md) and `tile` (tile-integration.md), and `dft-engineer` covering `dft-implementation` (`checks.SIGNOFFS`).

Machine-table kind names (`layout.HEADERS`, `layout.STAGE3_KINDS`): `module`, `ip`, `pin`, `cdc_review`, `waiver`, `dft_impl`, `test`. Enumerations: `layout.MODULE_TARGETS`, `MODULE_STATUSES`, `PERMISSIVE_LICENSES`, `TT_PINS`, `WAIVER_TOOLS`, `WAIVER_STATUSES`, `REVIEWED`, `DFT_IMPL_STATUSES`, `TEST_KINDS`, `TEST_STATUSES`. The rules live in `validators.RULES`; the cross-document rules are the G5 checks'.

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

G5 params: `tile_area_headroom_pct = 40.0` (the quick-synthesis area must leave this share of the tile free; the Tiny Tapeout default placement density is 60 %). A project may raise a param, never lower it (merged by maximum, Phase 2 §6).

| Gate | closes | next_stage | Artifacts | Checks | Freeze after pass |
| --- | --- | --- | --- | --- | --- |
| G5 RTL freeze | S8 | S9 | `rtl-design.md`, `cdc-review.md`, `waivers.md`, `dft-implementation.md`, `verification-status.md`, `eda/config.toml`; `tile-integration.md` and `pilot/tt/info.yaml` for an open-shuttle pilot | `artifacts_exist`, `state_valid`, `docs_versioned`, `rtl_plan_valid`, `ip_valid`, `lint_clean`, `waivers_valid`, `cdc_reviewed`, `sdc_valid`, `registers_implemented`, `tile_valid`, `synth_fits`, `tests_pass`, `golden_compared`, `dft_rules_clean`, `dft_implemented`, `eda_runs_intact`, `frozen_intact`, `no_placeholders` | `rtl/**`, `pilot/tt/src/**`, `pilot/tt/info.yaml`, `pilot/tt/docs/**`, `constraints/sdc/**`, `eda/config.toml`, `docs/design/rtl-design.md`, `docs/design/tile-integration.md`, `docs/design/cdc-review.md`, `docs/design/dft-implementation.md`, `docs/design/*/**` |

`config/gates.toml` lists all eight artifacts; `artifacts_exist` (and `gates.missing_artifacts`) skips `layout.PILOT_ONLY` when the state's pilot is not `open-shuttle` (`checks.required_artifacts`). A freeze glob cannot exclude a file, so the design documents are frozen by name with every file in a subfolder of `docs/design/`; `docs/design/waivers.md` (waivers of S7–S12) and any other new top-level file there stay open. `tb/**`, `pilot/tt/test/**`, `formal/**`, `docs/verification/**` and `eda/runs/**` stay open: S7 continues to G6.

**G4 freezes only the SystemRDL.** Phase 2 froze `rtl/regs/**` at G4; S6 writes the generated register RTL into `rtl/regs/gen/`, which a frozen glob would refuse (`frozen_intact` reports a file added under a frozen path). G4's freeze glob is therefore `rtl/regs/*.rdl` (the files `regmap.py` generates in S5); G5 freezes `rtl/**`. A project whose G4 record already froze `rtl/regs/**` writes `rtl/regs/gen/` under an ECO.

**What G5 judges** (`npu_harness.designchecks`): for an open-shuttle pilot (the state's `pilot`, `open-shuttle` by default) the `pilot` target of `eda/config.toml` and the pilot blocks: the Block-table blocks named in a Blocks cell of the pilot-die power-domain table or given an `Area (pilot)` row in block-budget.md (`judged_targets`, `judged_blocks`). Any other project is judged on its `production` target and every block of the Block table. A judged target missing from `eda/config.toml` fails every check that needs it ("eda/config.toml has no [[target]] named pilot"). A target's **sources** are the snapshot files its `sources` globs match (`rtlfiles.target_files`; globs that leave the project are dropped); a module is **present** when a source declares it, and `<module>.<instance>` when the instance name is also an identifier of that module's text (`rtlfiles.declared_modules`, `module_text`, `identifiers`; comments ignored). `eda/config.toml` is read by `rtlfiles.targets` (the `[[target]]` keys of §5.2).

**Runs.** Each EDA run record's `params["target"]` is its target. The **latest fresh run** of a kind and target is the newest by `created` among the records of that kind and target whose `engine` is `npu-eda`, whose `engine_version` is a number at least `designchecks.EDA_ENGINE_VERSION` (`"1"`; a lower or non-numeric version is not evidence) and whose inputs are unchanged (`designchecks.latest_run`). A missing run fails with "no fresh <kind> run of target <t> (<n> stale or of an older engine); run `npu-eda <kind> --target <t>`". A finding is **waived** when its `waived_by` names a waiver whose Status is `Approved` and whose Tool is the finding's: the finding's `tool` (`verilator`, `verible`) for a lint run, `dft` for a dftcheck run (`designchecks.waived`). `gates.run_gate` sets the snapshot's `gate` to the gate being run.

**Snapshot.** For G5 the gate snapshot also reads (`rtlfiles.design_paths`): every target's source files (globs expanded on disk) and SDC file, the Module table's Files, `constraints/sdc/*.sdc`, `rtl/regs/gen/*.sv`, `pilot/tt/info.yaml`, `pilot/tt/docs/info.md` and the records of `eda/runs/` (`runs.record_paths(project_dir, runs.EDA_RUN_DIR)`); the current digests of every input of a record of either store; and `today` (UTC) for waiver expiry dates. No check and no snapshot reads work output (`rtlfiles.is_work_file`): a path with a `sim_build/` folder, a file named `results.xml`, or a path under `formal/<name>_<task>/` (a folder of `formal/` whose name holds `_`, as SymbiYosys writes them; keep formal sources at `formal/*.sby`, `formal/*.sv` or in folders without `_`). Target globs skip them, and an EDA record's inputs that are work files are neither hashed nor judged for freshness (`designchecks.stale_inputs`); npu-eda should not record them as inputs.

Check meanings (each returns `(passed, detail)`; a missing input fails with `<path> is missing`; every check that reads a run uses the latest fresh run of the kind and target, as above):

- `rtl_plan_valid`: Module table rules (§4); every Module-table Block is a Block-table block; every File exists and declares its Module; every judged block has, in each judged target, an `Implemented` module whose Target covers the target (`pilot` or `both` for the pilot, `production` or `both` for production) and whose File is among the target's sources; `Deferred` only outside the judged blocks, with a Note; the Sign-off table of rtl-design.md has `rtl-designer` and `chief-architect` rows covering `rtl`.
- `ip_valid`: IP table rules (no IP table: passes with "no integrated IP"); every Blocks cell defined; every licence that is not permissive (§4) has an `Approved` waiver with Tool `ip` and Rule the row's `IP-NNN`, and the row's Note names that `WAIV-NNN` (a waiver of another tool or rule, or one the Note does not name, does not count).
- `lint_clean`: a fresh `lint` run per judged target in which every finding, error or warning, is waived (`results.findings` must be a list). "0 errors" means no unwaived error.
- `waivers_valid`: waivers.md holds the Waiver table (its header, rows optional) and its rules hold; no waiver that is not `Closed` is past its expiry (an Expiry gate that is passed or waived in the state, or whose number is at most the gate being run's, so a waiver expiring at G5 fails G5 and cannot keep `npu-gate ci`'s re-run of G5 failing later; or an Expiry date before today); every `Approved` waiver of a tool whose runs list findings — `verilator` and `verible` (the `lint` runs, matched on the finding's `tool`) and `dft` (the `dftcheck` runs) — is named by the `waived_by` of a finding of the latest fresh run of that kind of some target, when such runs exist (a waiver that waives nothing is stale and fails). Waivers of `yosys`, `sdc`, `cdc`, `tt`, `ip` and `gate` are matched by the checks that read them.
- `cdc_reviewed`: every S5 CDC row whose Block is judged has a CDC-review row with the same From clock, To clock, Signal and Synchronizer and Status `Reviewed` or an `Approved` waiver with Tool `cdc`; every review row is a row of the S5 CDC table; every Instance names a module of the Module table (or `<module>.<instance>` whose module is) present in the judged target's sources; the Sign-off of cdc-review.md has an `rtl-designer` row covering `cdc`.
- `sdc_valid`: each judged target names an SDC file (`sdc` in `eda/config.toml`) that exists and parses (`npu_harness.sdc`); every S5 Clock whose Blocks meet the judged blocks has `create_clock -name <Clock>` with `-period` equal to `1000 / Frequency (MHz)` within 0.5 % (the last `create_clock` of a name counts); every `set_false_path`, `set_multicycle_path` and `set_max_delay` carries a `# reason: <text>` or `# WAIV-NNN` comment on its line (`;# ...` or a `#` word after the arguments) or on a full-line comment directly above it, and a cited waiver is an `Approved` waiver with Tool `sdc`; every input and output port of the target's top module (`rtlfiles.ports`, ANSI or non-ANSI) except the `create_clock` source ports, the Reset-table resets and `rst_n` has `set_input_delay`/`set_output_delay` on a matching `get_ports` pattern (a trailing `[...]` index dropped, then a glob; `all_inputs`/`all_outputs` match every port) or an `Approved` waiver with Tool `sdc`, Rule `io-delay` and a Location glob matching the port; an `inout` port needs both delays. `set_clock_groups` is read, not judged.
- `registers_implemented`: every register of the Register table on a judged block appears as an identifier (case aside) in the generated register RTL — the files `rtl/regs/gen/*.sv` and every source file of a judged target in `eda/config.toml` (for the pilot, `pilot/tt/src/`) whose first line is the header — the header being `// Generated by regmap.py from <register-map.md path> version <version> -- do not edit`; every generated file names register-map.md's path and its current version (the control table's Version, or `unversioned` without one): that is the staleness rule at the gate, and `regmap.py --check --emit-sv` compares the bytes. No judged register: passes; judged registers and no generated file: fails. A file in `rtl/regs/gen/` without the header fails; a target source without it is simply not a generated file.
- `tile_valid` (open-shuttle pilot only; passes with "no open-shuttle pilot" otherwise; the tile top is found by its module name among the target sources, so its file may be `pilot/tt/src/project.v` or `pilot/tt/src/tt_um_<name>.v` — no check assumes a file name): tile-integration.md and `pilot/tt/info.yaml` exist; the Pin table rules hold and every Pin row's Block and Port is a Port-table port whose Peer is `external`; a fresh `ttcheck` run of the `pilot` target whose `results.errors` is an empty list; the Sign-off of tile-integration.md has an `rtl-designer` row covering `tile`.
- `synth_fits`: a fresh `synth` run per judged target with `latches` 0 — or every latch waived: the target's latest fresh `dftcheck` run lists at least as many `latch` findings (rule `latch`) as synthesis counted, each waived by an Approved `dft` waiver — `blackboxes` a list of cell names each declared as a macro (a word of the IP or Interface cell of an IP-table row; an integer count passes only at 0), and, for the pilot of an open-shuttle project, `fits` true **and** `area_um2 ≤ tile_area_um2 × (1 − tile_area_headroom_pct / 100)` at the gate's param; the detail names the area method (`area_method`) and says how latches pass, per target: `latches 0` or `N latches waived in RUN-…` (the dftcheck run).
- `tests_pass`: Test table rules; every VP cell names VP-table rows and every Block is defined; every `cocotb` row's Status agrees with the latest fresh `sim` run of the target whose `sim_dirs` hold its file (`Pass`: the run has the test with status `pass`; `Fail`: with `fail`; `Planned`: the run did not run it); a `cocotb` row outside every target's `sim_dirs` fails; every judged target has a fresh `sim` run in which no test fails; every VP row with Stage `S6` whose Block is judged is cited by a `Pass` Test row. There is no `formal` run kind: the run rule applies only to `cocotb` rows. A `formal` row's Status is judged by the gate reviewer (G5-H13): its SymbiYosys `DONE (PASS, rc=0)` lines are recorded with a date in verification-status.md and match the current RTL.
- `golden_compared`: for every Numerics row whose op an `Implemented` judged block executes (an ISA row of that block names the op, `checks.numerics_ops`; the block has an `Implemented` module whose Target covers a judged target), the latest fresh `sim` run of a judged target passed (`ok`, at least one test, none failing) and lists in `results.vectors` one of the vector files the manifest (`model/vectors/manifest.toml`) gives the row's Golden function: the RTL is compared with the golden vectors, not only with hand-written expectations.
- `dft_rules_clean`: a fresh `dftcheck` run per judged target in which every finding of severity `error` is waived.
- `dft_implemented`: the DFT implementation table has a row with the same Item for every S5 DFT row whose Blocks meet the judged blocks (`all` meets every block); every implementation row's Item is an S5 DFT item; the modules and instances of `Implemented` rows are present in the judged target's sources (the Module table is not required for them); the Sign-off of dft-implementation.md has a `dft-engineer` row covering `dft-implementation`.
- `eda_runs_intact`: every `RUN-` cited in a stage-3 document (outside control tables and revision history) exists in either store and parses; an EDA record is fresh and from `npu-eda` at the current engine version; a performance record follows Phase 2's `perf_runs_intact` rule. No stage-3 table has a Run column, so no run kind is required.

`state_valid`, `docs_versioned`, `frozen_intact` and `no_placeholders` are the Phase 1 and 2 checks. In the registry the G5 checks list only the stage-3 artifacts they read (S0–S5 inputs are frozen by G4), so `npu-gate check G5 --partial S6` runs every check that needs no S7 or S8 document.

**Stages and the Stop hook.** A sub-stage's exit gate (`gates.feeding_gate`) is the gate that closes it, else the first gate in gate order that closes a later stage, with partial mode: S6 feeds G5 `--partial S6`, S7 feeds G6 (it closes S7) and S8 feeds G5. A stage is built when a built gate closes it or a later stage (`gates.stage_built`: S0–S8 in this phase; S7 is built through G5 although its exit gate G6 is not). `npu-state begin S6 --command /npu:rtl` needs G4; `begin S7 --command /npu:verify` and `begin S8 --command /npu:dft` need G4 and S6 begun (`state.prerequisite`); each design sub-stage records its first start in the state's optional `begun` map (`{"S6": "<ISO time>", …}`, written only when set). S6, S7 and S8 may be active together (`state.concurrent`): beginning one while another design command is active makes it the active command (the latest begun) without `npu-state end`; any other stage still refuses a second command. The state's optional `running` list (`[{"stage": "S6", "command": "/npu:rtl", "started_at": …}, …]`, written only when set) holds the design commands running together, in begin order; beginning a running one again keeps its start. `npu-state end S8` ends one design stage: the latest other running one becomes the active command (the Stop hook follows it), or none is left; ending a stage that is not running exits 1. `npu-state end` without a stage ends the command when at most one stage runs, and with several exits 1 listing them ("several design stages are running: S6 (/npu:rtl), S8 (/npu:dft); end one with `npu-state end S8`"). `npu-state show` adds "Running together: /npu:rtl (S6), /npu:dft (S8)" when more than one runs. `npu-gate exit-check --hook` follows the active command: S6 runs G5 `--partial S6`, S8 runs G5, and S7 (its exit gate G6 not built) never blocks. Once G5 has passed, `begin S6` and `begin S8` are refused (closed) and `begin S7` is allowed (S7 continues to G6). `npu-state context` shows the next gate for an active S7 as G5 (`gates.judging_gate`, the first built gate closing the stage or a later one) until G5 passes, and after G5 passes says "Main stage 3 (design) RTL frozen; S7 verification continues to G6; stage 4 is not built yet." `npu-state show` lists "Design stages begun: S6 since …". `npu-gate approve-docs G5` approves the stage-3 documents (S6, S7, then S8 order: rtl-design.md, tile-integration.md, cdc-review.md, waivers.md, verification-status.md, dft-implementation.md) and the risk register.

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
- **SDC comments.** An exception ends its Tcl command with `;` before the comment (`set_false_path -from [get_ports rst_n] ;# reason: ...`), because Tcl reads `#` as a comment only where a command may start; `sdc_valid` and hook 14 read the comment on the same line, after the `;`.
- **The tile's top file.** Verilator `-Wall` reports `DECLFILENAME` for the template's `src/project.v` holding `tt_um_<name>`; the skills rename it to `src/tt_um_<name>.v` (with `info.yaml` `source_files` and `test/Makefile` `PROJECT_SOURCES`).
- **Register RTL of a tile.** For an open-shuttle pilot, `regmap.py --emit-sv --out pilot/tt/src` puts the register blocks where the tile builds them; `registers_implemented` and `--check --emit-sv` look for them in the target's sources.
- **Formal evidence.** No run kind records SymbiYosys results; a `formal` Test row is `Pass` when every task of its job ended `DONE (PASS, rc=0)` on the current RTL, and the `DONE` lines with their date are written in verification-status.md.

## 10. MCP server `eda`

`npu-eda mcp` serves `eda_doctor`, `eda_lint`, `eda_sim`, `eda_synth`, `eda_dftcheck`, `eda_tt_check`, `eda_runs` and `eda_show`, with the same inputs and outputs as the CLI (JSON). Tools are named `mcp__plugin_npu_eda__*` in Claude Code.

## 11. Hooks

No new hook entries: the PostToolUse `npu-lint --hook` dispatch (Phase 2 §11) gains three file types.

| # | File | Check | On failure |
| --- | --- | --- | --- |
| 13 | `rtl/**/*.{v,sv,svh}`, `pilot/tt/src/**/*.{v,sv}` | Verilator `--lint-only` of the target that holds the file, waivers applied; Icarus parse when Verilator is missing; skipped when neither is | Block with the findings |
| 14 | `constraints/sdc/*.sdc` | Structural (`lint.sdc_problems`): the file parses (`npu_harness.sdc`); `create_clock` names are Clock-table clocks with the right period (±0.5 %); exceptions carry a reason or a waiver. Which clocks a target must create, the waivers' status and the I/O delays are `sdc_valid`'s | Block with the problems |
| 15 | `pilot/tt/info.yaml`, `pilot/tt/docs/info.md` | The `ttcheck` rules of §5.5 that need no other file | Block with the problems |

The guard (hook 3) freezes the G5 paths after G5 through `config/gates.toml` (§6).

## 12. CI and evals

The plugin's `.github/workflows/tt-examples.yaml` runs, for every example with `pilot/tt/`, Icarus and cocotb (`npu-eda sim --target pilot --no-record`) on every push, and, on `workflow_dispatch`, the Tiny Tapeout GDS action, precheck and gate-level test with the tile copied to the workspace root. `evals/score_phase3.py` scores each example: G5 checks passed, tests passing, VP S6 rows covered, unwaived lint and DFT findings, tile fill, waivers per thousand lines of RTL. Weights (out of 100): gates 40 (a check whose stage-3 inputs are missing counts as failed), tests 15 (passing / run in the judged targets' latest fresh sim runs), S6 rows 15 (S6 VP rows of judged blocks with a `Pass` test), clean 15 (`max(0, 1 − unwaived / 10)` over lint findings and DFT errors), tile 10 (`min(1, usable tile area / area)` for an open-shuttle pilot; a production synthesis run otherwise), waivers 5 (`max(0, 1 − Approved waivers per thousand non-blank RTL lines / 20)`); a ratio without a denominator is 0.

Independent design reviews use eight criteria, 0–5 each (40 in all): 1 specification and micro-architecture conformance; 2 RTL quality and coding standards; 3 verification depth (bit-exact against the golden model, VP coverage, corner cases); 4 lint, CDC and waiver discipline; 5 timing constraints and synthesis fit; 6 DFT readiness and test access; 7 integration (tile pinout, registers, IP, documentation); 8 evidence and traceability.
