---
name: sv-rtl-coding-standards
description: Use when S6 writes or reviews synthesizable RTL for the chip - Verilog-2005 or the SystemVerilog subset that Icarus, Verilator and Yosys all accept - for a block under rtl/ or the Tiny Tapeout tile under pilot/tt/src/, when docs/design/rtl-design.md (Module and IP tables, Sign-off) is created or edited, or when someone asks how to code a reset, avoid a latch, name a module or wire the tt_um_ top.
when_to_use: Trigger phrases include "write the RTL", "Verilog", "SystemVerilog", "coding style", "reset style", "latch", "default_nettype", "tt_um_", "top module", "rtl-design.md", "Module table".
paths:
  - docs/design/rtl-design.md
  - rtl/**/*.sv
  - rtl/**/*.v
  - pilot/tt/src/**/*.v
  - pilot/tt/src/**/*.sv
---

# Synthesizable RTL on the open tools (S6)

## Purpose

Write RTL that every open tool of this phase reads the same way: Icarus Verilog (cocotb simulation and the Tiny Tapeout CI test), Verilator (`npu-eda lint` with `-Wall`), Yosys (quick synthesis, SymbiYosys, and LibreLane in the Tiny Tapeout GDS action). Code they disagree on fails at the worst moment, in CI after G5. The rules below are the ones the G5 checks and the shuttle flow enforce, plus the style that keeps lint at zero findings. The `rtl-designer` writes the RTL and `docs/design/rtl-design.md`; the `chief-architect` signs it (contract §2, §4, §6).

**Other SoCs:** identical rules; a CPU or peripheral subsystem lists its modules and third-party cores (a RISC-V core, a UART) in the same Module and IP tables.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (an `open-shuttle` pilot builds a Tiny Tapeout tile), `pdk`, `tile`, frozen paths.
- Frozen at G4: `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (sub-blocks and ports: the RTL's modules and port lists), `register-map.md`, `clock-reset.md`, `power-intent.md`, `block-budget.md`; frozen at G3: `architecture-spec.md` (Block table), `isa.md`, `numerics.md`.
- `eda/config.toml`: targets, sources in compile order, include folders, defines, `language`.
- `${CLAUDE_SKILL_DIR}/templates/rtl-design.md` (document), `${CLAUDE_SKILL_DIR}/templates/mac_lane.v` (a module in the house style), `${CLAUDE_SKILL_DIR}/references/language-subset.md` (what each tool accepts, tested).

## Outputs

- RTL: `rtl/<block>/<module>.v` or `.sv`, and for an open-shuttle pilot every tile source in `pilot/tt/src/` (Tiny Tapeout builds only `src/` and the files `info.yaml` lists).
- `docs/design/rtl-design.md` (Document `{{DOC_PREFIX}}-DE-RTL-DESIGN`, Owner `rtl-designer`) with `## 1. Conventions`, `## 2. Modules`, `## 3. IP`, `## 4. Registers`, `## 5. Constraints and quick synthesis`, `## 6. Deviations from the micro-architecture` (a prose table `| Item | Frozen value | As built | Decision |`, or "None."), `## 7. Sign-off`, `## Sources`, `## Assumptions`, `## Revision history`.

Exact headers (contract §4):

```text
| Module | File | Block | Target | Status | Note |
| Op | Block | Target | Status | Note |
| ID | IP | Source | Version | License | Blocks | Interface | Note |
| Role | Scope | Date | Note |
```

| Column | Rule |
| --- | --- |
| `Module` | The Verilog module name, unique; File declares `module <Module>` |
| `File` | Project-relative path that exists; one module per file, named after it. `—` only in a `Deferred` row whose block has no RTL yet |
| `Block` | One `BLK-` ID of the frozen Block table; the tile top goes under the block that owns the pins |
| `Target` | `pilot`, `production` or `both` (the targets of `eda/config.toml`) |
| `Status` | `Implemented`, or `Deferred` with the reason in Note, only for a block outside the target G5 judges (a production-only block on an open-shuttle project) |
| IP table | Filled with the `ip-integration` skill |
| Sign-off | `rtl-designer` and `chief-architect` rows covering `rtl` (G5 `rtl_plan_valid`); `ip`, `sdc` and `waivers` record those reviews; the `security-architect`'s advisory review is a row covering `rtl` with Note `advisory: ...` |

## Procedure

1. **Read the state and the frozen S5 documents.** Run `npu-state show --json`. List the blocks G5 judges: with an open-shuttle `pilot`, every block in the pilot-die table of `power-intent.md` or with an `Area (pilot)` budget row; otherwise every block of the Block table. Copy `${CLAUDE_SKILL_DIR}/templates/rtl-design.md` and fill the control table (Document `{{DOC_PREFIX}}-DE-RTL-DESIGN`, Version `0.1`, Status `Draft`, Owner `rtl-designer`).
2. **One module per file, named after it.** Verilator `-Wall` reports `DECLFILENAME` when a file name differs from its module; the Tiny Tapeout template's `src/project.v` holding `tt_um_<name>` would be the first case, so `npu-eda tt init` writes the top as `src/tt_um_<name>.v` and names it in `info.yaml` (`source_files`) and `test/Makefile` (`PROJECT_SOURCES`). A tile that was not made by `tt init` and still has `src/project.v` gets the same three changes by hand. Prefix every module with the project name (`nx1_ctrl`) so a module from another project or library cannot clash in shuttle-level simulation.
3. **Write each module from its sub-block and port rows**, in this style (see `${CLAUDE_SKILL_DIR}/templates/mac_lane.v`):
   - First line after the header comment `` `default_nettype none`` (an undeclared or misspelled net becomes an error, not a silent 1-bit wire); last line `` `default_nettype wire`` so files read after yours still compile.
   - Declare every signal before its first use (Verilator `USEBEFOREDECL`, Icarus "Unable to bind"); explicit widths on every constant (`{W{1'b0}}`, `4'd3`); sign-extend before arithmetic so operand and result widths match (`WIDTHEXPAND`, `WIDTHTRUNC`).
   - Sequential logic: `always @(posedge clk or negedge rst_n)` (or `always_ff`), non-blocking `<=` only, every state flop reset. Combinational logic: `always @(*)` (or `always_comb`), blocking `=` only, a default for every output at the top of the block and a `default:` in every `case`, so no latch is inferred (Yosys prints `Latch inferred for signal`; `synth_fits` fails on a latch that is not waived).
   - Reset: active-low `rst_n`, asserted asynchronously, released through a reset synchronizer in each clock domain (`cdc-implementation`); never rely on `initial` blocks or declaration initialisers: ASIC flops power up unknown, and gate-level simulation starts at X.
   - Clocks: only the clocks of the S5 Clock table, used only as clocks; no logic on a clock path except an approved clock gate with a test bypass (`dft-implementation`); slow things run on a clock enable, not a divided clock.
   - No combinational loops, no tri-states inside the design (`uio_oe` is the only output enable), no `#` delays, no `$display` in synthesizable files.
4. **Use the open-tool language subset.** For the tile, Verilog-2005 (`.v`) is safest; SystemVerilog (`.sv`) is fine within the subset all three tools read: `logic`, `always_ff`, `always_comb`, `typedef enum`, packed structs, `localparam int`, `$clog2`. Yosys's built-in reader does not accept `import` of a package, `bind`, or interfaces at a port; write `pkg::NAME` instead of importing. Icarus needs `-g2012` for `.sv` (cocotb's Makefile passes it). The tested details are in `${CLAUDE_SKILL_DIR}/references/language-subset.md`.
5. **Tiny Tapeout top (open-shuttle pilot).** The top module is `tt_um_<name>` (unique; Tiny Tapeout suggests including your GitHub user name) with exactly the template's eight ports: `ui_in[7:0]`, `uo_out[7:0]`, `uio_in[7:0]`, `uio_out[7:0]`, `uio_oe[7:0]` (1 = output), `ena`, `clk`, `rst_n`. Assign every output (unused ones to 0); drive `uio_oe` from a register or a constant, never from a pin; collect unused inputs in `wire _unused = &{ena, ..., 1'b0};` (Verilator's default unused pattern exempts names containing `unused`). The pin meaning goes in `tile-integration.md` and `info.yaml` (`tiny-tapeout-tile` skill); `npu-eda tt check` checks the port list.
6. **Registers.** Never hand-write a register block: `python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py --emit-sv` writes one module per block into `rtl/regs/gen/` (for an open-shuttle pilot add `--out pilot/tt/src --block BLK-<block>` for each pilot block with registers, because the tile builds only `src/`), and the `compiler-engineer` owns those files. Instantiate them, add their glob (`"pilot/tt/src/*.sv"` or `"rtl/regs/gen/*.sv"`) to the target's `sources` without changing its `language` (`npu-eda` reads each file by its extension), list them in the Module table, and say the command in `## 4. Registers` (G5 `registers_implemented`).
7. **Fill the Module table** as modules land, one row per module, and keep `eda/config.toml`'s `sources` in compile order (packages first). A block of the judged target with no `Implemented` module fails `rtl_plan_valid`; `Deferred` is only for a production-only block, with the reason. Every block of the Block table has at least one row: give a production-only block that has no RTL one `Deferred` row with its planned module name, File `—`, Target `production` and the reason in Note, so the plan states what is not built instead of leaving it out (a block with no row fails `rtl_plan_valid`). Then fill the Op implementation table under it (`### 2.1 Operations`): exactly one row for every Numerics op that an ISA row of a judged block names, `Implemented` when the judged target's RTL executes it and `Deferred` with the reason when it does not (the production operations of a block the pilot shares). `golden_compared` asks for golden vectors of the `Implemented` ops only and fails when an op has no row or the table is missing; the gate reviewer reads every reason (G5-H16).
8. **Lint, then synthesize, after every block.** `npu-eda lint --target pilot` until zero errors and every warning fixed or waived (`rtl-lint`, `waiver-management`); `npu-eda synth --target pilot` for latches, blackboxes and the area (`synthesis-check`). Cite each run's `RUN-` ID in `## 5. Constraints and quick synthesis`.
9. **Record the deviations.** Compare each block's area in the synthesis run (`npu-eda show RUN-...`: the `modules` table gives each module with the instances below it) with its leaf in `block-budget.md`, the pins of the top with the frozen Port table, and the requirements the RTL was meant to meet. Write every difference into `## 6. Deviations from the micro-architecture` with the frozen value, the value as built and the decision (accepted by the chief architect, or the ECO to open): G5 compares the area only with the tile, so an overrun that is not written here is found by the reviewer (checklist item G5-H14) instead of decided by the owner.
10. **Sign off.** Add the `rtl-designer` row (Scope `rtl, ip, sdc`) and ask the `chief-architect` for theirs (`rtl, ip, waivers`); run the Quality checks.

## Quality checks

```bash
npu-eda lint --target pilot     # Verilator --lint-only -Wall (and Verible); exit 1 on an unwaived finding
npu-eda synth --target pilot    # latches, blackboxes, area, tile fit
npu-trace validate docs/design/rtl-design.md
npu-gate check G5
```

- `rtl_plan_valid`: Module table rules; every judged block has an `Implemented` module; every File declares its Module; Sign-off rows of `rtl-designer` and `chief-architect` covering `rtl`.
- `lint_clean`: a fresh lint run per judged target, 0 errors, every warning waived by an Approved waiver.
- `synth_fits`: 0 latches (or each one a waived `latch` finding of the target's dftcheck run), no unexpected blackbox, the tile fits.
- `registers_implemented`: every register of a judged block is in the generated RTL, and the generated files are not stale.

## Pitfalls

- **A misspelled net without `default_nettype none`** compiles as a new 1-bit wire in every tool; the bug shows only in simulation, if at all.
- **`initial` values**: Icarus honours them, silicon does not; the RTL passes RTL simulation and fails gate-level simulation and the chip.
- **Hierarchical references** (`u_core.state`) work in Icarus but not in Yosys; keep them in testbenches only.
- **An `if` without `else` in combinational logic** is a latch. Verilator reports `LATCH` or `CASEINCOMPLETE`, Yosys `Latch inferred`.
- **Packages imported with `import`** lint and simulate, then fail in Yosys with `syntax error, unexpected TOK_IMPORT`; qualify names instead.
- **Logic optimized away**: Yosys removes logic that drives no output; a cell count far below the estimate usually means an output is not connected (Tiny Tapeout says the same).
- **Editing generated register files**: regenerate from `register-map.md` (an ECO after G4) instead; `regmap.py --check --emit-sv` catches the drift.
- **Editing after G5**: `rtl/**`, `pilot/tt/src/**` and `docs/design/**` (except `waivers.md`) are frozen; a change is an ECO the user approves.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§2 paths, §4 Module, IP and Sign-off tables, §6 G5 checks).
- Verilator warnings (`DECLFILENAME`, `USEBEFOREDECL`, `LATCH`, `WIDTH*`): https://veripool.org/guide/latest/warnings.html
- Yosys `read_verilog` and its SystemVerilog support: https://yosyshq.readthedocs.io/projects/yosys/en/latest/cmd_ref.html
- Icarus Verilog flags (`-g2012`): https://steveicarus.github.io/iverilog/usage/command_line_flags.html
- Tiny Tapeout HDL rules ("Important!"): https://tinytapeout.com/hdl/important/
- Tested language subset: `${CLAUDE_SKILL_DIR}/references/language-subset.md`
