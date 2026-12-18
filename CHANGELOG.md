# Changelog

All notable changes to the `npu` plugin. Versions follow [Semantic Versioning](https://semver.org/); the version is the same in `pyproject.toml`, `lib/npu_harness/__init__.py` and every tool's manifest.

## 0.7.0 — 2026-12-17

Main stage 3, design (S6–S8, gate G5): RTL and IP integration, the start of verification, and DFT, on open-source EDA tools, with an open-shuttle pilot built from the official Tiny Tapeout template of its PDK. Binding spec: [docs/dev/phase3-contract.md](docs/dev/phase3-contract.md).

### Added

- **Stage 3 and G5.**
  - `/npu:rtl` (S6, RTL and IP integration), `/npu:verify` (S7, functional verification, which starts beside the RTL and closes at G6) and `/npu:dft` (S8); `/npu:stage 3` runs them in that order and stops at G5.
  - G5 RTL freeze closes S8 with 19 checks: `artifacts_exist`, `state_valid`, `docs_versioned`, `rtl_plan_valid`, `ip_valid`, `lint_clean`, `waivers_valid`, `cdc_reviewed`, `sdc_valid`, `registers_implemented`, `tile_valid`, `synth_fits`, `tests_pass`, `golden_compared`, `dft_rules_clean`, `dft_implemented`, `eda_runs_intact`, `frozen_intact` and `no_placeholders`.
  - G5 judges the RTL that goes to silicon on the open track: the `pilot` target and the pilot blocks for an open-shuttle pilot (production-only blocks may be `Deferred` with a reason), otherwise the `production` target and every block.
  - After a pass G5 freezes `rtl/**`, `pilot/tt/src/**`, `pilot/tt/info.yaml`, `pilot/tt/docs/**`, `constraints/sdc/**`, `eda/config.toml`, the design documents `rtl-design.md`, `tile-integration.md`, `cdc-review.md` and `dft-implementation.md`, and every file in a subfolder of `docs/design/`. `docs/design/waivers.md`, `tb/**`, `pilot/tt/test/**`, `formal/**`, `docs/verification/**` and `eda/runs/**` stay open, because S7 continues to G6.
  - One gate parameter, `tile_area_headroom_pct = 40.0`: the quick-synthesis area must leave that share of the tile free. A project may raise it, never lower it.
  - `npu-gate check G5 --partial S6` runs the checks that need no S7 or S8 document; `npu-gate approve-docs G5` approves the stage-3 documents and the risk register.
- **Seven stage-3 machine tables** with exact headers, validated by `npu-trace validate` and the table hook: Module and IP (`rtl-design.md`), Pin (`tile-integration.md`, open-shuttle pilot only), CDC review (`cdc-review.md`), Waiver (`waivers.md`), DFT implementation (`dft-implementation.md`) and Test (`verification-status.md`). The Sign-off table gains the scopes `rtl`, `ip`, `tile`, `cdc`, `sdc`, `waivers`, `dft-implementation` and `tests`. In layout 2 the documents under `docs/design/` and `docs/verification/` are versioned documents (areas `DE` and `VE`).
- **New ID kinds** `IP-NNN` (integrated IP), `WAIV-NNN` (waiver of a tool finding or a gate rule) and `TEST-NNN` (a test, proof or check that verifies VP rows), citable and checked like the earlier kinds. `npu-trace allocation` prints a `VP → TEST` verification-status table once `verification-status.md` exists.
- **Waivers.** A waiver names its Tool (`verilator`, `verible`, `yosys`, `sdc`, `cdc`, `dft`, `tt`, `ip` or `gate`), Rule, Location, Owner, a different Approver, an Expiry (a gate or a date) and a Status. Only `Approved` waivers waive; a waiver waives only findings of its own tool and cannot carry a finding through its expiry gate, and an `Approved` lint or DFT waiver that waives nothing in the latest fresh runs fails `waivers_valid`.
- **The EDA run store `eda/runs/`.** `lint`, `sim`, `synth`, `dftcheck`, `ttcheck` and `import` runs are content-addressed records (`RUN-<10 hex>`) like the performance runs, at engine version 1; a test pins each result shape to that version. A run whose inputs changed is stale and is not evidence at G5. A `RUN-` ID is defined when either store holds it.
- **`npu-eda`**, the eighth CLI. Every EDA tool is an external program found at run time (`PATH`, `$NPU_EDA_HOME/bin`, `[tools] home` in `eda/config.toml`); a missing tool is exit 2, never an import error.
  - `doctor`: paths and versions of Icarus Verilog, Verilator, Yosys, SymbiYosys, EQY, Verible, nextpnr and cocotb, and which are required.
  - `lint`: Verilator `--lint-only -Wall` (and Verible when present) on a target's sources, with the waivers applied.
  - `sim`: cocotb in each of the target's `sim_dirs`, results read from `results.xml`, the golden vector files the tests read recorded as `results.vectors`.
  - `synth`: quick Yosys synthesis with cell, flop and latch counts and an area from a pinned liberty file or a per-PDK estimate; for the `pilot` target, the tile fit against the Tiny Tapeout tile size with the G5 headroom.
  - `dftcheck`: DFT rules on the Yosys netlist (`latch`, `comb-loop`, `undeclared-clock`, `gated-clock`, `async-reset`, `undriven`, `multi-driven`), with test bypasses found by constant propagation.
  - `tt init`, `tt check`, `tt workflows [--write]`, `tt pinout`: scaffold `pilot/tt/` from the vendored template, check it with the rules of the Tiny Tapeout precheck, write the project's `tt-test.yaml` and `tt-gds.yaml` workflows, and print the Pin table `info.yaml` implies.
  - `import`: record an outside result, such as the reports of the Tiny Tapeout GDS action.
  - `runs`, `show`, `check`: list, print and check the runs cited in the stage-3 documents (`missing`, `invalid`, `stale`, `outdated`, `failed`).
  - `mcp`: serve these operations over MCP stdio.
- **The `eda` MCP server** (`npu-eda mcp`, standard library only): tools `eda_doctor`, `eda_lint`, `eda_sim`, `eda_synth`, `eda_dftcheck`, `eda_tt_check`, `eda_runs` and `eda_show`. Declared for Claude Code (`.mcp.json`), Codex (`.codex-plugin/mcp.json`) and Cursor (`.cursor-plugin/mcp.json`).
- **Vendored Tiny Tapeout templates** in `skills/tiny-tapeout-tile/templates/` (also in the wheel), each with its Apache-2.0 `LICENSE` and a `NOTICE` naming the source commit:
  - sky130: `ttsky-verilog-template` at `9b7c4c5` (`tt-gds-action@ttsky27a`);
  - IHP SG13G2: `ttihp-verilog-template` at `3b87b05` (`tt-gds-action@ttihp27a`);
  - GF180MCU: `ttgf-verilog-template` at `e0d770f` (`tt-gds-action@ttgf26c`).
- **`regmap.py --emit-sv`** writes one SystemVerilog register block per block (`<block>_regs.sv`, an APB subordinate or a simple register bus) into `rtl/regs/gen/`, or `pilot/tt/src` for a tile, with a first-line header naming the register map and its version. `--check --emit-sv` reports drift (`sv-drift`), and `registers_implemented` reads the header at G5.
- **Hooks 13–15**, dispatched by the existing `npu-lint --hook` entry (no new hook entries):
  - 13: RTL under `rtl/` and `pilot/tt/src/` is linted with its whole target, as `npu-eda lint` does, with the waivers applied (an Icarus parse when Verilator is missing);
  - 14: `constraints/sdc/*.sdc` must parse, its `create_clock` names and periods must match the Clock table, and every timing exception needs a `# reason:` or a `# WAIV-NNN` comment;
  - 15: `pilot/tt/info.yaml` and `pilot/tt/docs/info.md` are checked against the Tiny Tapeout rules that need no other file.
- **14 capability skills:** `tiny-tapeout-tile`, `sv-rtl-coding-standards`, `rtl-lint`, `waiver-management`, `ip-integration`, `cdc-implementation`, `sdc-constraints`, `cocotb-testbench`, `bit-exact-compare`, `formal-sva`, `synthesis-check`, `dft-implementation`, `regression-triage` and `fpga-prototyping`. The HDL, cocotb and SymbiYosys templates are tested with the real tools when they are installed.
- **Two subagents:** `formal-engineer` (SVA properties and SymbiYosys runs in S7; never changes RTL) and `security-architect` (reviews the S6 RTL and the S8 test access against the security and debug requirements; advisory at G5).
- **S6, S7 and S8 run together.** `npu-state begin S7` and `begin S8` need G4 and S6 begun; beginning one design stage while another is active makes it the active command without ending the other. `npu-state end [STAGE]` ends one of them, and a plain `npu-state end` exits 1 and lists them when several run. The Stop hook follows the active command: S6 runs G5 `--partial S6`, S8 runs G5, and S7 never blocks, because its exit gate G6 is not built.
- **`evals/score_phase3.py`** scores a project out of 100: G5 checks passed (40), tests passing (15), S6 verification-plan rows covered (15), unwaived lint and DFT findings (15), tile fit (10) and waivers per thousand lines of RTL (5).
- **`.github/workflows/tt-examples.yaml`**: on every push, Icarus and cocotb run `npu-eda sim --target pilot --no-record` for each example that has `pilot/tt/` (it passes when none has one); on `workflow_dispatch`, one job per example tile builds the GDS with the Tiny Tapeout GDS action at the tag of the tile's PDK, then runs the precheck and the gate-level test.

### Changed

- **The plugin is named `soc` and every command is `/soc:<command>`** (was `npu` and `/npu:<command>`): `/soc:init`, `/soc:gate`, `/soc:rtl` and the rest; subagents are `soc:<role>` and capability skills `soc:<skill>`; install with `/plugin install soc@holechip`. In Cursor and Antigravity the installer names the skill copies `soc-<skill>` (`/soc-init`). `npu-state begin` accepts only `/soc:<name>`, so finish or end a stage begun as `/npu:<name>` before upgrading. Unchanged: the CLIs (`npu-state`, `npu-gate`, `npu-trace`, `npu-guard`, `npu-source`, `npu-perf`, `npu-lint`, `npu-eda`), the `.npu/` state folder, the `npu_harness` package and `rules/npu-harness.mdc`. Earlier entries of this changelog keep the names they were released with.
- **G4 freezes `rtl/regs/*.rdl`** instead of `rtl/regs/**`, so S6 can write the generated register RTL into `rtl/regs/gen/`; G5 then freezes `rtl/**`. A project whose G4 record already froze `rtl/regs/**` writes `rtl/regs/gen/` under an ECO.
- **Hook 7 no longer covers the RTL** under `rtl/` and `pilot/tt/src/`: hook 13 lints those files with their target. Other HDL (a test bench, for example) keeps hook 7's single-file lint.
- `rtl-designer`, `dv-engineer`, `dft-engineer`, `physical-design-engineer`, `compiler-engineer` and `chief-architect` gain their S6–S8 duties and skills; `gate-reviewer` and the gate-review checklists cover G5.
- The `eda-env-doctor`, `register-map`, `gate-review`, `gate`, `next`, `stage`, `status`, `uarch` and `harness-setup` skills cover stage 3; the project `CLAUDE.md` and `AGENTS.md` templates and the Cursor/Antigravity rule carry the stage-3 rules.
- The harness-setup skill's note for projects made before main stage 3 also names the G4 freeze sentence (`rtl/regs/*.rdl`) and the Flow row; the example projects' `CLAUDE.md` and `AGENTS.md` are migrated as it says.
- The project `.gitignore` template ignores the simulation and formal work output (`sim_build/`, `results.xml`, `*.fst`, `*.vcd` and the SymbiYosys folders `formal/*_*/`), which no gate check reads. It re-includes `eda/runs/` (`!eda/runs/`) beside `perf/runs/`, so a project with a broad `runs/` rule of its own still commits the G5 run records.
- **`npu-lint` with no path** also lints `pilot/tt/info.yaml` and `pilot/tt/docs/info.md`, and skips simulation and formal work output by the gate's own rule (`rtlfiles.is_work_file`: `sim_build/` folders, `results.xml`, `formal/<name>_<task>/`).
- **One Verilator run per target.** When one `npu-lint` invocation lints several RTL files of a target (named paths, no path, a hook payload naming several files), hook 13 lints the target once instead of once per file: each file keeps its findings and an error of the target is reported once. A single written file is linted as before.
- `npu-trace validate` and `npu-trace evidence` include the stage-3 documents that exist; `npu-state show` and `npu-state context` report the design stages begun and running together.

### Hardened: G3 and G4

Five example projects passed every automated check of G3 and G4 and failed both gates in independent review. These rules close what project data can decide; [docs/dev/phase2-hardening-0.7.0.md](docs/dev/phase2-hardening-0.7.0.md) says what an existing project must add and what stays the reviewer's judgement. A project whose G3 or G4 is already recorded keeps its record: `npu-gate ci` reports new checks on a decided gate as `new`, never as a failure.

- **G3 has 22 checks (was 19) and G4 has 17 (was 14).**
  - `accuracy_evidenced` (G3): every `WL-` has a `measured` or `cited` row of the new Accuracy table whose Result meets its Target, or a reason under `## No accuracy target`; a `measured` row cites one fresh `import` or `golden` run, a `cited` row sources listed in the document, and a `proxy` row proves nothing.
  - `isa_operands_complete` (G3): every parameter of the golden function behind an ISA row is named in its Operands cell or listed under `## Operands not carried` with a reason. The gate reads the function signatures from `model/` with `ast` and never runs them.
  - `adrs_decided` (G3 and G4): every `ADR-` the stage's documents cite has a record whose Status is `Accepted`. Only the user accepts a decision, so the Stop hook does not hold a stage on this check.
  - `isa_delivered` (G4): every ISA mnemonic is named at a port or register of the block that executes it.
  - `issued_after_architecture` (G4): G3 is passed or waived and every S5 document is dated on or after that decision.
- **Three machine tables**, validated wherever they appear, never reported as missing by `npu-trace validate`, and required by the gate:
  - Datapath in `numerics.md` (`| Op | Bias | Zero point | Clamp | Rounding |`): one row per accumulating Numerics op; each term names the golden-function parameter that carries it, the op that applies it (`in <Op>:`) or `none: <reason>`. `numerics_valid` checks the rows and the parameter names.
  - Accuracy in `numerics.md` (`| Workload | Quality metric | Reference | Target | Result | Scheme | Kind | Evidence | Fallback | Req |`).
  - Pilot cell count in `block-budget.md` (`| Block | Flops | Gates (NAND2) | Macros (um2) | Basis |`): for an open-shuttle pilot, `block_budget_valid` requires a row per pilot area leaf and a leaf budget at or above the count at the PDK's cell areas.
- **New rules inside existing G4 checks.**
  - `clocks_valid`: a reset for every block on each of its clocks; no reset shared between a switchable power domain and another domain; a CDC row for every asynchronous input port; no bus on a `2-flop` or `pulse` synchroniser; a return-path row for AXI, AHB, APB, OBI, TL-UL and Wishbone connections across clocks. The check now also reads `power-intent.md`.
  - `power_intent_valid`: a `Sequences` section names every S3 power state.
  - `block_budget_valid`: every S3 power, energy, current or time root that belongs to a power state is split by block or listed under `## Roots not split` with a reason.
  - `verification_planned`: for an open-shuttle pilot, every pilot block has a Stage `S6` row, and every pilot block that runs a Numerics op has an `S6` simulation row that is bit-exact against the golden model.
- **The G3 and G4 checklists** list the new automated items (G3-A20 to A22, G4-A15 to A17), sharpen the items five reviews failed (accuracy scheme against the evidence, datapath terms, operands, ports that reach a command's data, register widths, resets and crossings, power sequences, counted pilot area, verification rows the pilot can run) and add G3-H20, the pilot defined at S4.
- **Authoring skills, templates and agents for S4 and S5** carry the rules: `numerics-quantization`, `python-golden-model`, `test-vector-generation`, `npu-isa-design`, `architecture-spec-writer`, `architecture-research`, `decision-record`, `interface-spec`, `microarch-spec-writer`, `register-map`, `clock-reset-cdc`, `low-power-upf`, `block-budget`, `verification-plan`, `dft-architecture`, `physical-design-plan`, `arch`, `uarch`, `gate` and `gate-review`; the agents `chief-architect`, `ml-numerics-engineer`, `compiler-engineer`, `rtl-designer`, `dv-engineer`, `dft-engineer`, `physical-design-engineer`, `architecture-researcher` and `gate-reviewer`.
- **`/npu:uarch` does not pre-draft S5** while G3 is open unless the user asks for it; `npu-state begin S5` already refused, and the skill now says what a pre-draft costs.
- **The plugin's own example pilot follows the rule.** The verification-plan template stages its host-interface row (VP-003) in `S6`, and the cocotb-testbench template's TEST-003, the tile test of that row, is `Pass`, so every pilot block of the two templates has an `S6` row with a passing test.
- **The five example projects fail the new checks** until their S4 and S5 documents are reworked; they have no recorded G3 or G4, so `npu-gate ci` still passes on them.

### Fixed

- **`npu-eda sim` tells `make` the folder it runs in.** The Tiny Tapeout test Makefile finds its sources as `$(PWD)/../src`, and `make` inherited the caller's `PWD`, so a run started from another folder (the `tt-examples` workflow runs from the repository root) could fail with "No rule to make target '<root>/../src/<top>.v'". `PWD` is now the simulation folder, as a shell sets it after `cd`.
- **The gate and `npu-eda` read `eda/config.toml` the same way.** The G5 checks and the gate snapshot now use `npu-eda`'s own parser and source expansion (`npu_harness.edaconfig`), so the gate judges the files the tools ran on. No run-result shape and no engine version changes.
  - Work output (`sim_build/` folders, `results.xml`, `formal/<name>_<task>/`) is never a target source, an included file or a cocotb-folder input of a run: a leftover `pilot/tt/test/sim_build/dump.v` under `sources = ["pilot/tt/**/*.v"]` is no longer linted and synthesised.
  - A file `npu-eda` rejects (no or empty `sources`, an unknown key or table, a bad `name`, `top`, `language`, `macros`, `pdk` or `[tools]`, a name used twice) gives the gate no target: the G5 checks that read the judged targets fail with `eda/config.toml: ` and the message `npu-eda` prints, instead of judging what they could still make out. Messages count the `[[target]]` tables from 1 (`target 1: name is required`; they were `target[0].name is required` in `npu-eda`).
  - A source glob that matches no file is a problem at the gate too (`target pilot: sources pattern '<glob>' matches no file`), and a judged source the gate cannot read fails the checks instead of being dropped.
  - A path with white space is refused by both (`must not hold white space`): a Yosys script cannot name an include folder that holds a space and a cocotb Makefile cannot list such a source. `--liberty` and `--dirs` follow the same rule.
  - Source globs follow the freeze globs' rules on both sides: `**` at the end of a glob matches every file below, a character class lists its characters (no ranges), and files in `.git`, `.npu` and tool caches are never sources (contract §5.2).
- **Findings of the first project to use the design phase** (`examples/secure-iot-mcu`, its `quality/phase3-findings.md`). No run-result field is removed or renamed and the engine version stays 1.
  - **`registers_implemented` reads what `regmap.py` writes (P-02).** The check looked for an identifier equal to each register's name, but `regmap.py --emit-sv` names a register by its `<NAME>_MASK` constant, its `<name>_q` or `<name>_i` signal and a comment, so G5 failed on every generated file. The check now also takes the stem of a `*_MASK` identifier as the register's name.
  - **`npu-eda sim --test` filter (P-03).** `COCOTB_TEST_FILTER` was `(^|\.)name$`; cocotb's makefiles put the value on the simulator's command line without quotes, the shell read the parenthesis and the bar as syntax, and every `--test` run ended with `make exited 2 without results.xml`. The filter is now `[.]name$`: no shell metacharacter, and it still matches only `<module>.<function>`.
  - **`regmap.py --block` (P-04).** `regmap.py --emit-sv --out pilot/tt/src` wrote the register file of every block of the register map into the tile's source folder, production blocks included, and `--check` then expected all of them. `--block BLK-ID` (repeatable, with `--emit-sv`) limits both to the named blocks, and the rtl, register-map, sv-rtl-coding-standards and tiny-tapeout-tile skills give the write and the validate step the same `--out` and `--block`.
  - **Language by file (P-05).** Every engine reads a source file in the language its extension needs: `.sv` and `.svh` files are SystemVerilog in any target, and other files follow the target's `language`. A `verilog` tile can hold the `.sv` register blocks `regmap.py --emit-sv` writes; before, `synth` and `dftcheck` ended in a Yosys syntax error until the whole target was declared `systemverilog`. Verilator gets `+1364-2005ext+v` for a `verilog` target, Yosys one `read_verilog` per run of files of one language, and hook 13's Icarus parse uses `-g2005` when every file is Verilog.
  - **The sources are the whole design (P-05).** `npu-eda lint` passed on a target whose `sources` left a file out, because Verilator finds `<module>.sv` through the include folder. Lint now reads the files Verilator read and reports a module from a file outside the sources (found by Verilator, or included by a source) as an error of tool `npu`, rule `not-in-sources`, which no waiver covers; G5 `lint_clean` fails on it. `synth` and `dftcheck` name the file when Yosys cannot find a module, and `regmap.py --emit-sv` prints a note when no target's `sources` matches a file it wrote. `npu-eda tt init` still lists `pilot/tt/src/*.v` only, since a glob that matches no file is an error.
  - **Deferred production blocks (P-06).** A `Deferred` Module row may say File `—`: a production-only block without RTL can now be listed, which the Module-table rule (a File that exists and declares the module) made impossible. An `Implemented` row still names its File (rule `file`). `rtl_plan_valid` now needs at least one Module row, `Implemented` or `Deferred`, for every block of the Block table, where it asked only for the judged blocks; a project that named its production blocks in prose adds one `Deferred` row per block.
  - **Tests per judged block (P-14).** `tests_pass` reported "S6 rows covered" for a plan with no `S6` row on a pilot block, so it asked nothing of the pilot. Every judged block now needs a `Pass` Test row of Kind `cocotb`, naming the block, that the latest fresh sim run of a judged target passed, and the detail gives both counts ("3 judged blocks tested; 0 S6 rows covered"). `evals/score_phase3.py` scores the "S6 rows" component on the judged blocks with a passing cocotb test when the plan has no such row, instead of 0 of 0 (0 points); the component says its `basis`.
  - **Area against the budgets (P-12).** `synth_fits` compares the synthesis area with the tile only, so two of the project's three blocks were over their budget leaves under a green check. The pass rule is unchanged; the evidence is now visible. `npu-eda synth` records `modules` in its results, `{module, cells, area_um2}` per module with the instances below it, from a second, hierarchy-preserving synthesis of the same sources that leaves the flat numbers as they were (an added field: the engine version stays 1 and earlier runs stay evidence). `npu-eda synth` prints the largest modules, `npu-eda show` the table, and the `synth_fits` detail names the largest module. The G5 checklist gains the required item G5-H14, area against the S3/S5 budgets, and the `rtl-design.md` template a "Deviations from the micro-architecture" section (Item, Frozen value, As built, Decision) for budget overruns, added pins and `Could` requirements not met.
  - **What `golden_compared` proves (P-13).** The rule is unchanged and now stated as it is: a vector file counts when its literal path stands in a Python file of the cocotb folders a passing sim run executed, so the check shows that the file is named by a passing test file, not that a test reads it or compares every line. The detail and the failure message say "named by a test file" where they said "compared" and "read", and checklist item G5-H2 has the reviewer open each such test and confirm the file is read and compared line by line.
  - **Tile pinout helper (P-09).** `npu-eda tt pinout` printed a Port made from the pinout text (`host_byte_in_bit_0`), which `tile_valid` then rejected. It now takes each pin's Port, Block and Direction from the Port table of `microarch-spec.md` (the external port the pinout text means, else one named after the pin's bus) and writes `?` and `BLK-?`, which the Pin table rules refuse, where it finds none, naming those pins on standard error. `tile_valid` no longer looks up the rows of `clk`, `rst_n` and `ena` in the Port table: they are Tiny Tapeout's own pins, and a design whose clock is a Clock-table row could not write a `clk` row at all. Every other Pin rule is unchanged.
  - **Template and skill text (P-07, P-08).** The tile-integration template no longer asks for the `ttcheck` run ID inside the document that run reads (writing it made the run stale): the run is cited in `rtl-design.md`, and the waiver-management skill says the same of `waivers.md` and the lint and dftcheck runs. The rtl and sv-rtl-coding-standards skills no longer tell the author to rename `src/project.v`, which `npu-eda tt init` already writes as `src/tt_um_<name>.v`, and the plugin's own `NOTICE` beside each vendored template says which files of a project copy `tt init` adapts (the template files stay byte-identical to upstream).
  - **cocotb robustness (P-10, P-11).**
    - `npu-eda sim --set NAME=VALUE` (repeatable; `set` over MCP) passes make variables to the bench and records them in the run's params, so a waveform switch or a plusarg no longer needs a hand-run `make`. The variables the command sets itself and `GATES` are refused.
    - When `make` ends without `results.xml`, the run reports what the simulator printed before it stopped: each test's verdict, the exception and crash lines (the first-divergence message among them) and the last lines of the output, where it kept only the tail.
    - With cocotb 2.1 and Icarus Verilog 14 the simulator crashes at exit when the last test of a run ends with a pin write still pending, and the makefile deletes `results.xml`. The cocotb-testbench template's own golden test did so whenever it ran alone (`--test`), passing or failing. Its tests are now declared through `bench_test`, which awaits a time step after the test body, and the skill says exactly when the crash happens.
    - The block-bench template Makefile has `WAVES ?= 0`, and the skill shows how to keep the tile bench's dump off by default in the project's own `tb.v` (the vendored template is unchanged).
  - **`npu-trace evidence` false positives (P-16).** A cross-reference is no longer counted as an untagged number: `section 3`, `§4.2`, `step 5`, `row 12`, `line 340`, `Table 2`, `Figure 7`, and plural lists and ranges of them. Only the number directly after the word is exempt ("section 3 lists 14 blocks" still states 14). An operand value such as `lane count 0` is written as inline code, which was never counted; formulas in prose are unchanged. The same rule serves the subagent report hook and `evals/score_quality.py`, which use this lint.
  - **Documented, not changed (P-15).** `dft_implemented` needs an implementation row for every S5 DFT item whose Blocks meet a judged block, and Blocks `all` meets every block: the production die's items are `Deferred` rows with a Note in a pilot's table. The dft and dft-implementation skills now say so. Character ranges (`[0-9]`) in `sources` globs stay unsupported, as contract §5.2 states.
  - **`golden_compared` on a block shared by pilot and production: the Op implementation table.** The check asked for the golden vectors of every Numerics op that an ISA row of a judged block names. Where a pilot block is also the production block (four of the five examples), that includes operations the tile does not contain, and no S4 or S5 table says which operation the pilot implements. `rtl-design.md` now declares it in a new machine table (kind `op_impl`): `| Op | Block | Target | Status | Note |`, exactly one row for every Numerics op and judged block the ISA gives, Target `pilot`, `production` or `both`, Status `Implemented` or `Deferred`, and a reason in the Note of a `Deferred` row. `golden_compared` asks for a vector file named by a passing test only for the ops that are `Implemented` for the judged target and counts the others in its detail (`2 ops: …; 5 deferred (…)`). It fails when an op has no row or two, when a row names an op the ISA does not give that block, when an `Implemented` op sits in a block without an `Implemented` module of the judged target, and, naming the table, when `rtl-design.md` has no Op implementation table although the ISA gives a judged block an op: there is no fallback to the old rule. The chief architect's `rtl` sign-off covers the table, and the new required checklist item G5-H16 has the reviewer accept each reason and confirm that no deferred op is one the pilot's S6 verification rows or the pilot instruction's Numerics row require. The scorer is unchanged (no component reads the op count). **A stage-3 project must add the table** to `rtl-design.md` (template section `### 2.1 Operations`) before `npu-gate check G5` passes again.
  - **Tile pinout against the frozen pin map.** The first project's tile used four `uio` pins differently from the pin map its interface spec froze at G2, and G5 passed: `tile_valid` compares the Pin table with `info.yaml` and the S5 Port table, never with the S3 pin map. That pin map is a prose table written in four shapes across the five examples (one without a direction column), so no check parses it. The G5 checklist gains the required item G5-H15, "Tile pinout equals the frozen pin map of the interface spec, pin by pin and direction by direction, or each difference has an approved ECO"; a differing pin is listed with its `ECO-NNN` in the deviations section of `rtl-design.md`; and the tiny-tapeout-tile and rtl skills tell the author to copy the pin map from the interface spec before writing `info.yaml`.

## 0.6.0 — 2026-12-17

Stricter architecture gates. Five independent architecture reviews of the examples ([summary](evals/reports/phase2/architecture-review/README.md)) failed every project on judgement items that all 31 automated checks had passed, and listed 16 harness defects. This release fixes them. Projects made with 0.5.0 must migrate (see "Migrating a 0.5.0 project" below).

### Changed (breaking for stage-2 projects)

- **Performance engine version 3.**
  - Each phase is the sum of its operators' times, each at its own roof, so a memory-bound operator no longer hides inside a compute-bound phase.
  - A design point may have several engines (`[[point.engine]]`: vector unit, crypto engine) and per-precision `rates`. Operators are mapped to engines with `runs` selectors.
  - Real-time workloads (`rate`) get `avg_power_w` and `duty_cycle` over the whole period.
  - A test pins every run kind's result shape to the engine version. A cited run from an older engine is not evidence at G3 or G4.
- **KPI plane.** Power, energy and TOPS-per-W KPIs state `plane = "core"` or `"supply"` in `perf/kpis.toml`, and a `supply` KPI needs an explicit `regulator_efficiency`. Without them the `kpi` run fails the row, with a reason.
- **Golden model, template version 4.**
  - Long GEMM (`LONG_K`) and RoPE (`ROPE_DIMS`) vectors, and a `reduction` for convolutions.
  - Golden runs record `max_dim`, `reduction`, `template_version` and warnings.
  - `ops` workload operators may state production dimensions (`dims = { conv = 4608, gemm = 2048 }`).
  - The python-golden-model skill gives migration notes per template version.
- **G3 has 19 checks.**
  - `golden_coverage`: vectors reach the production sizes `perf/model.toml` implies; probability outputs check their row sums; convolutions state their reduction.
  - `isa_numerics_mapped`: every data-transforming ISA command names a Numerics op whose golden function is in the golden run.
  - `kpis_met`:
    - the KPI table keeps every row of each cited `kpi` run;
    - the `Yes` and `Pilot` points may not exceed the frozen spec clock or MAC count they serve;
    - a KPI allocates only the requirement area its unit measures;
    - an area KPI on the die-area requirement says `die`.
- **G4 rules.**
  - Ports name their peers (`Peer` column) with matching direction and width.
  - CDC rows are required between connected blocks on different clocks.
  - Sign-off tables are required in microarch-spec.md and register-map.md.
  - A block may sit in only one power domain per table, and each function's block must be powered in the power states that use it (Partition `States` column).
  - Must requirements verified by Analysis need an `analysis` VP row.
  - The production die must fit and must not exceed the frozen production area.
- **New and changed tables.** ISA gains `Numerics`, Partition gains `States`, Port gains `Peer`. There is a new Sign-off table `| Role | Scope | Date | Note |`, and an optional pilot power-domain table under `## 4. Pilot die`.

### Added

- `upf_draft.py`:
  - per-port isolation exceptions in the Isolation cell (`clamp1:`, `latch:`, `io-retention@SUPPLY:`, `no-isolation:`);
  - a separate pilot UPF (`--pilot`, `constraints/upf/pilot.upf`);
  - an optional always-on Path table that warns when a listed path crosses a domain that is off;
  - findings now have error and warning severities.
- Stage as-of dates:
  - `npu-state as-of [STAGE [DATE|today]] [--clear]` and `begin --as-of`;
  - `sota_survey_valid` judges reference years against S4's date;
  - source-pack entries may record `published` and `stage`, and `npu-source check` notes sources newer than their stage's date.
- The generated `allocation.md` passes `npu-trace evidence --strict`.

### Fixed

- The Bash guard asks before `npu-state as-of STAGE DATE`, `as-of --clear` and `begin --as-of`. It also reads option prefixes as argparse does, which closes `npu-state init --forc`.
- `npu-lint` no longer counts a `-no_isolation` strategy as isolating a switchable domain.
- The Phase 2 scorer counts Analysis Musts as verified only by their `analysis` VP rows.

### Fixed during the example rework (round 2)

Reworking the five examples on 0.6.0 surfaced more defects, all fixed before release. None of these changes alters a run-result shape or the engine version:
- **Run citations and IDs:**
  - Revision-history and control-table rows are history, not citations. This applies to `perf_runs_intact`, `npu-trace validate`, `npu-perf check` and the scorer.
  - IDs retired in prose (`retired` or `withdrawn` on the same line) are not reported as dangling.
- **Evidence scope:** `npu-trace evidence --strict` skips frozen files by default and covers `docs/decisions/`.
- **Gate checks:**
  - PD-plan items are matched exactly.
  - A Numerics cell may name ops that contain commas.
  - Sign-off scopes cover every stage-2 document.
  - The operating-point rule binds the engine clock, not interface clocks.
- **Tables:**
  - Budget leaves may be `off-chip`.
  - A `configurable` dataflow is accepted.
  - CDC rows may come from `async` inputs.
- **Freeze:** `rtl/regs/**` is frozen at G4.
- **Performance engine:**
  - Engines may have zero area, and selectors may name a phase (`WL-01:prefill`).
  - The golden template's test accepts `reduction`, and the tests leave no bytecode in the template.
  - `pointwise` counts as a convolution.
  - The engine's known limits are documented (contract §5.3).
- **`upf_draft.py`:**
  - PMIC-switched rails (`VDD_CORE (PMIC-switched)`, `VDD_NPU (from VDD_CORE)`) and `--ground`.
  - `analog:` exceptions and `sram:` retention, which `power_intent_valid` accepts without `set_retention`.
- **Source pack:**
  - `npu-source` names stored files by their content.
  - `--published undated` records a page without a date.

### Migrating a 0.5.0 project

1. Copy the golden-model template version 4 changes (see the python-golden-model skill).
2. Regenerate the vectors at production sizes, and state `dims` on `ops` operators.
3. Add `plane` to power and energy KPIs.
4. Re-run every `npu-perf` run.
5. Add the new ISA, Partition and Port columns and the Sign-off tables.
6. Move pilot domains into the pilot table.
7. Add `analysis` VP rows.
8. Regenerate `allocation.md`, `top.upf` and `pilot.upf`.

The gate-check output names each item still missing.

## 0.5.0 — 2026-12-16

Main stage 2, architecture and plan (S4–S5, gates G3–G4): the architecture is chosen from the state of the art and proven against the frozen specification before RTL starts. Binding spec: [docs/dev/phase2-contract.md](docs/dev/phase2-contract.md).

### Added

- `/npu:arch` (S4), `/npu:uarch` (S5) and `/npu:arch-research`. S4 runs in a fixed order: state-of-the-art survey, workload analysis, candidates and selection, then proof by the performance model and the golden model.
- Research and selection: the `architecture-research` skill (a sourced Reference-architecture table and a Technique table in `sota-survey.md`, every source pinned with `npu-source` and dated no later than `as_of`) and the `architecture-selection` skill (at least three candidates built from the survey, mapped to design points, modelled and scored in a weighted matrix whose criteria cite `REQ-` IDs; `scripts/selection_matrix.py` checks and totals the matrix; the choice goes into an ADR).
- `npu-perf` and the `perfmodel` MCP server: an analytical model of decoder, encoder and explicit-operator workloads (operations, bytes and intensity per operator for prefill and decode), design-point sweeps with roofline, area and power, KPI evaluation with margins, the golden-model runner, and `import` for results from Timeloop/Accelergy, ZigZag, SCALE-Sim, LLMCompass or ONNXim. Every run is a content-addressed record in `perf/runs/` (`RUN-<10 hex>`) that lists the SHA-256 of its inputs, so a document citing a run whose inputs changed fails G3.
- The golden-model template `npu_golden` (standard library only, bit-exact integer GEMM with INT8 and packed INT4 weights, requantization, softmax, RMSNorm, LayerNorm, GELU, SiLU and RoPE), seeded vector generation with measured worst-case error against a float reference, and a manifest the gate checks.
- 22 capability skills (research, selection, workload analysis, roofline, design space, dataflow and array sizing, memory hierarchy, interconnect, numerics, non-linear ops, golden model, test vectors, ISA, architecture spec; micro-architecture spec, register map with a SystemRDL writer, clocks, resets and CDC, power intent with a UPF draft writer, block budgets, verification plan, DFT plan, physical-design plan) and 8 subagents (`architecture-researcher`, `performance-modeler`, `ml-numerics-engineer`, `compiler-engineer`, `rtl-designer`, `dv-engineer`, `dft-engineer`, `physical-design-engineer`).
- Gates G3 (17 checks) and G4 (14 checks), gate parameters in `config/gates.toml` (`kpi_margin_pct`, `min_references`, `min_candidates`; a project may only raise them), approval of the stage-2 documents, and `npu-trace allocation` (requirements to blocks, KPIs and verification items; `allocation.md`).
- `npu-lint` for hooks 7, 8 and 10 (HDL lint, golden-model ruff and pytest without caches, UPF, SystemRDL and perf inputs) and hook 12 (`--evidence-hook` on SubagentStop: an `npu:` subagent's report that states numbers without a source, run ID or trace ID is sent back once).
- New ID kinds `REF-`, `TECH-`, `CAND-`, `DP-`, `KPI-`, `BLK-`, `VP-` and `RUN-`, citable and checked like the Phase 1 IDs.

### Changed

- `chief-architect` leads S4 and owns the selection; the gate, stage, next, status, review, doctor and harness-setup skills, the gate-reviewer and program-manager agents and the Cursor/Antigravity rule cover G3–G4. The gate-review checklists gain G3 and G4 sections with automated and human-judgement items.
- `npu-gate ci` validates the stage-2 documents; freeze-file scans skip Python and lint caches.

### Hardened after independent review

Two independent G3 and G4 reviews of the examples ([edge-llm-m2](evals/reports/phase2/review-edge-llm-m2.md), [secure-iot-mcu](evals/reports/phase2/review-secure-iot-mcu.md)) failed items that every automated check had passed. The harness now catches or guides them:

- `sota_survey_valid` requires every S2 competitor (`COMP-`) to be cited in a REF row or noted under `## Competitor coverage`, and warns about REF rows resting only on URLs the source pack does not pin.
- The golden-model template gains `softmax_i8_u16` (UINT16 probabilities for rows up to 32767); `softmax_i8` refuses rows over 127, where its 1/256 steps would round a uniform row to zero. Vectors start at production row lengths (`LONG_ROWS`), and probability outputs record a row-sum check (`sum_error`, `sum_tolerance`) that the golden run and G3 enforce.
- `kpis_met` asks for a KPI, Numerics or ISA row only for `Must` `REQ-PERF-` rows verified by Analysis or Simulation; `verification_planned` now also covers Inspection requirements, so nothing falls through and no contrived KPI is needed.
- `perf/arch.toml` takes an optional `regulator_efficiency` (`[tech]` and per point): power and energy are referred to the supply the requirements name.
- `npu-gate check` warns when an earlier gate is not passed (JSON `warnings`); `regmap.py --check` reports drift between `rtl/regs/*.rdl` and the register table.
- Skills, agents and the G3/G4 checklists cover golden functions for every data-transforming operation at production sizes, the partition against the S3 power states (G3-H19), supply-referred power, and firmware sign-off of ports and registers.

## 0.4.0 — 2026-12-15

Datasheets that agents can download, read and cite, with no software to install.

### Added

- `npu-source`, the fifth CLI: `fetch` downloads a datasheet, paper or page into the project's source pack (`docs/research/sources/`), `add` records a file the user saved from a browser, `text` and `find` read it page by page, `list` and `check` keep it honest. `sources.toml` records URL, date and SHA-256 and is committed; the files are not (the harness `.gitignore` keeps them out).
- A PDF reader in the standard library (`lib/npu_harness/pdfobjects.py`, `pdfcrypt.py`, `pdffonts.py`, `pdftext.py`). It handles object streams, xref streams, all common filters, RC4 and AES encryption that opens without a password, standard encodings, glyph names, ToUnicode CMaps and Type0 fonts, and a layout pass that keeps table columns. It warns about scanned pages and fonts without a character map. Unmapped glyphs print as U+FFFD instead of vanishing, so a number is never silently changed.
- The `sources` MCP server (`npu-source mcp`, `lib/npu_harness/mcp_source.py`, standard library only): tools `fetch`, `add`, `read`, `find`, `list` and `check` over stdio, so agents download and read PDFs without shell access. `read` stops at a page boundary and names the next pages; tool errors come back as results the model can act on. Declared for Claude Code (`.mcp.json`), Codex (`.codex-plugin/mcp.json`) and Cursor (`.cursor-plugin/mcp.json`); `plugin_health.py` checks every MCP config.
- `/npu:sources`: plans the key documents for the current stage, downloads them, lists the ones a site refused with the command to add them by hand, and checks the pack. Also runs single operations (`fetch`, `add`, `find`, `read`, `list`, `check`).
- The `pdf-reading` skill: pick a reader (MCP tools, then the CLI), find before reading, read values with their conditions, handle scanned pages and unmapped glyphs, cite `[S#] p. N`. The competitive analyst and the research librarian preload it.
- The source-pack guide (`skills/datasheet-mining/references/source-pack.md`): plan the pack, download, what to do when a site refuses, read, cite by page, keep.
- An agent eval suite for `claude plugin eval` in `evals/plugin/` (four cases with free graders, compared with a no-plugin baseline) and its consistency tests.
- `evals/pdf_extraction.py` and [the PDF evaluation](evals/reports/pdf-extraction/report.md): on 18 real datasheets (714 pages), mean token recall 0.989, precision 0.993 and number recall 0.978 against poppler's pdftotext.

### Changed

- datasheet-mining, `/npu:compete`, `/npu:research`, the competitive analyst and the research librarian download primary sources with `npu-source`, cite the page and never install software to read a PDF; they report every refused download so the user can save it and run `npu-source add`. High confidence needs a value read from a cited page of the source pack.
- The project templates (`CLAUDE.md`, `AGENTS.md`, `.gitignore`) and the Cursor/Antigravity rule describe the source pack.

## 0.3.0 — 2026-12-14

Multi-tool support, laid out like ECC: one source of skills, agents, rules and hooks, with one manifest per tool.

### Added

- Codex: `.codex-plugin/plugin.json`, the `holechip` marketplace in `.agents/plugins/marketplace.json`, and `hooks/codex-hooks.json` (session context, the freeze guard on `Bash` and `apply_patch`, the exit check).
- Cursor: `.cursor-plugin/plugin.json`, the always-on rule `rules/npu-harness.mdc` and `hooks/cursor-hooks.json` (`beforeShellExecution`, and `preToolUse` for `Write` and `Delete`).
- Antigravity (experimental): `.antigravity-plugin/plugin.json` and `.antigravity-plugin/hooks.json`.
- `scripts/install.py` with `install.sh` and `install.ps1`: installs the CLIs (pipx or pip), then Claude Code, Codex, Cursor and Antigravity. For Cursor and Antigravity without a plugin install, it copies the skills as `npu-<skill>` with real paths. `--dry-run` prints the plan.
- `npu-guard --hook` reads each tool's pre-tool hook payload and answers in that tool's format (`lib/npu_harness/hosts.py`). Codex cannot ask the user, so a command that needs approval is denied there with instructions to ask.
- `/npu:init` (harness-setup) also writes a short `AGENTS.md` that points Codex, Cursor and Antigravity at the project's `CLAUDE.md`. The five examples have one too.
- `AGENTS.md` for agents working on this repository, and this changelog.
- `scripts/plugin_health.py` checks every tool's manifest, the marketplaces and that all versions agree.

## 0.2.0 — 2026-12-14

### Fixed

- claude.ai and Cowork refused the plugin ("1 plugin failed validation") because it had a top-level `bin/` folder. The CLI launchers moved to `scripts/cli/`; a SessionStart hook puts them on PATH in Claude Code, and `plugin_health.py` now rejects a top-level `bin/`.

### Added

- The library installs with pip (`pip install git+https://github.com/venkataratnamb20/holechip-harness-soc-claude`) and provides `npu-state`, `npu-gate`, `npu-trace` and `npu-guard` as console scripts, with the gate configuration and schemas packaged.
- `npu-state env [--hook]` prints or persists the PATH line for the CLIs.

## 0.1.0 — 2026-12-14

First release: main stage 1, product research (S0–S3, gates G0–G2).

- 13 command skills, 23 capability skills, 8 subagents and the Claude Code hooks.
- The four CLIs, the gate configuration and JSON Schemas.
- Sky130 by default; `/npu:init` asks for the segment, PDK and shuttle, tile, tracker, automotive profile and EDA vendor.
- Git versioning of documents with gate tags.
- Six evaluation runs and five example projects, each scored against a market quality bar.
