---
name: tiny-tapeout-tile
description: Use when S6 builds the open-shuttle pilot as a Tiny Tapeout tile - scaffolding pilot/tt/ from the vendored sky130, IHP or GF180 template, filling info.yaml and docs/info.md, wiring the blocks to the eight template ports, writing the Pin table of docs/design/tile-integration.md, running npu-eda tt check, sim and synth, and writing the tt-test and tt-gds workflows - or when pilot/tt/ or tile-integration.md is created, edited or reviewed.
when_to_use: Trigger phrases include "Tiny Tapeout", "TT tile", "tt_um_", "info.yaml", "pinout", "ui_in", "uo_out", "uio_oe", "tt-gds-action", "precheck", "gl_test", "tile fit", "pilot tile".
paths:
  - docs/design/tile-integration.md
  - pilot/tt/info.yaml
  - pilot/tt/docs/info.md
  - pilot/tt/src/**
---

# Tiny Tapeout tile (S6)

## Purpose

Build the pilot die of an open-shuttle project as a Tiny Tapeout tile that the shuttle's own tooling accepts unchanged: `pilot/tt/` is exactly the official template's layout, so a copy of it at the root of a repository is a valid Tiny Tapeout project (`${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` §2, §5.5). G5 judges the tile through `tile_valid` (a fresh `ttcheck` run without errors and the `rtl-designer` sign-off), `synth_fits` (the quick-synthesis area leaves `tile_area_headroom_pct`, 40 % by default, of the tile free) and `tests_pass`.

The `rtl-designer` owns the tile; the `physical-design-engineer` runs the quick synthesis and the tile fit, the `dv-engineer` the cocotb tests in `pilot/tt/test/`.

**Other SoCs:** any design on a Tiny Tapeout shuttle uses the same flow: a microcontroller or a root of trust maps its peripheral pins to `ui_in`, `uo_out` and `uio` the same way. A pilot that is not an open shuttle (`fpga`, `commercial-shuttle`, `none`) has no tile: skip this skill.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (`open-shuttle`), `pdk` (`sky130`, `ihp-sg13g2`, `gf180mcu`), `tile` (the fixed tile shape when the shuttle was chosen).
- `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (frozen at G4): the Port table rows whose Peer is `external` are the tile's pins; `clock-reset.md` gives `clk` and `rst_n`.
- `docs/architecture-and-plan/micro-architecture/block-budget.md`: the `Area (pilot)` rows the tile must hold.
- `${CLAUDE_SKILL_DIR}/templates/{sky130,ihp,gf180}/`: the vendored Tiny Tapeout Verilog templates (Apache-2.0; `NOTICE` names each source commit). `${CLAUDE_SKILL_DIR}/templates/tile-integration.md`: template of the integration document.
- `${CLAUDE_SKILL_DIR}/references/tt-rules.md`: the precheck rules `npu-eda tt check` applies. `${CLAUDE_SKILL_DIR}/references/pdk-tiles.md`: PDK names, action tags and tile sizes.

## Outputs

| Path | Written by | When |
| --- | --- | --- |
| `pilot/tt/` (`info.yaml`, `src/tt_um_<name>.v`, `test/`, `docs/info.md`, `.github/workflows/`, `LICENSE`, `NOTICE`) | `npu-eda tt init --pdk P --name N`, then edited | S6 |
| `eda/config.toml` target `pilot` (top `tt_um_<name>`, sources `pilot/tt/src/*.v`, `pdk`) | `npu-eda tt init` | S6 |
| `docs/design/tile-integration.md` (Document `{{DOC_PREFIX}}-DE-TILE-INTEGRATION`, Owner `rtl-designer`) | this skill, from the template | S6 |
| `.github/workflows/tt-test.yaml`, `.github/workflows/tt-gds.yaml` (project root) | `npu-eda tt workflows --write` | S6 |
| `eda/runs/RUN-*.json` of kinds `ttcheck`, `sim`, `synth` | `npu-eda tt check`, `sim`, `synth` | S6 |

Pin table (exact header, phase3-contract §4; one row per used pin, each pin once):

```text
| Pin | Port | Block | Direction | Description |
```

| Column | Rule |
| --- | --- |
| `Pin` | `ui_in[0]`…`ui_in[7]`, `uo_out[0]`…`uo_out[7]`, `uio[0]`…`uio[7]`, `clk`, `rst_n` or `ena` |
| `Port` | A port of the Port table with Peer `external` on `Block`; for the fixed pins `clk`, `rst_n` and `ena` the pin's own name, with no Port-table row needed |
| `Block` | The `BLK-` ID that owns the port (for a fixed pin, the block that uses it) |
| `Direction` | `in` for `ui_in`, `clk`, `rst_n`, `ena`; `out` for `uo_out`; `in`, `out` or `inout` for `uio` |
| `Description` | What the pin carries; the `info.yaml` pinout entry of the same pin says the same (its text equals the Port or the Description, or names the Port, `_` and `-` read as spaces) |

Sign-off table (exact header, in `## 4. Sign-off`): `| Role | Scope | Date | Note |`, with an `rtl-designer` row covering `tile`.

## Procedure

1. **Read the state.** The pilot must be `open-shuttle`; the PDK picks the template (`sky130` → `sky130A`, `ihp-sg13g2` → `ihp-sg13g2`, `gf180mcu` → `gf180mcuD`; `--pdk ihp-sg13cmos5l` selects the CMOS-only IHP process). Choose the name: lower-case letters, digits and `_`, unique on the shuttle (your GitHub user name helps); the top is `tt_um_<name>`.
2. **Scaffold.** `npu-eda tt init --pdk <pdk> --name <name>` (or `--top tt_um_<name>`) copies the template into `pilot/tt/` (never over an existing file), writes the top source as `src/tt_um_<name>.v` instead of `src/project.v` (Verilator's `DECLFILENAME` wants the file named after its module), names the module and the file in `info.yaml` (`top_module`, `source_files`), `test/Makefile` (`PROJECT_SOURCES`) and `test/tb.v`, and adds the `pilot` target to `eda/config.toml`. Set `sdc` of the target to the pilot SDC (`constraints/sdc/pilot.sdc`, written by the sdc-constraints skill).
3. **Fill `info.yaml`.** `title`, `author`, `description` (one line), `language`, `clock_hz` (the pilot clock of `clock-reset.md`, in Hz), `tiles` (the state's `tile`, or the smallest shape the synthesis fits; `${CLAUDE_SKILL_DIR}/references/pdk-tiles.md`), every source file of `src/` in `source_files`, and a pinout entry for each used pin. The pinout is not yours to design: copy the pin map from the interface spec (`docs/product-research/requirements/interfaces.md`, `### Pin map`, frozen at G2) before writing `info.yaml`, pin by pin and direction by direction, and give `uio_oe` the directions it states. Where the RTL needs a pin the map gives to another signal (a test-mode pin, a status bit moved), stop and ask the user for an ECO on the interface spec; record the pin and its `ECO-NNN` in `rtl-design.md`, "Deviations from the micro-architecture". `tile_valid` does not read the pin map, a prose table, so a contradiction passes every check and fails the gate review (G5-H15). Keep `yaml_version: 6`; never delete or add pinout keys. Comments may stay: `npu_harness.ttyaml` reads and edits the file with PyYAML's meaning.
4. **Write the RTL in `pilot/tt/src/`.** The top keeps exactly the eight template ports (`ui_in`, `uo_out`, `uio_in`, `uio_out`, `uio_oe`, `ena`, `clk`, `rst_n`); it instantiates the pilot blocks, assigns every output (`uo_out`, `uio_out`, `uio_oe`; 0 when unused) and gathers unused inputs in `wire _unused = &{ena, …, 1'b0};`. Add each new file to `source_files` and to `PROJECT_SOURCES` in `test/Makefile`. For the tile's registers run `regmap.py --emit-sv --out pilot/tt/src --block BLK-<block>` (register-map skill; one `--block` per pilot block that has registers, so the production blocks' register files stay out of the tile): it writes `<block>_regs.sv` beside the top; list each in `source_files` and `PROJECT_SOURCES`, and add `"pilot/tt/src/*.sv"` to the pilot target's `sources` in `eda/config.toml` (`tt init` lists only `*.v`, and `regmap.py` prints a note until a target lists the file). Leave the target's `language` at `verilog`: every `npu-eda` engine reads a `.sv` file as SystemVerilog and a `.v` file in the target's language, so a Verilog tile can hold generated SystemVerilog. A file that is in `src/` but not in `sources` fails `npu-eda lint` with `[npu not-in-sources]`, which cannot be waived: list the file.
5. **Write the Pin table.** Copy `${CLAUDE_SKILL_DIR}/templates/tile-integration.md` to `docs/design/tile-integration.md`, fill the control table, and start the Pin table from `npu-eda tt pinout`. It takes each pin's Port, Block and Direction from the Port table of `microarch-spec.md` (the external port the pinout text names, else one named after the pin's bus) and writes `?` and `BLK-?` where it finds none, listing those pins on standard error: give each of them a port of the Port table (Peer `external`), or ask for an ECO when the frozen table lacks the port. Never invent a Port name: `tile_valid` accepts only Port-table ports. The rows of `clk`, `rst_n` and `ena` are the exception: they are the shuttle's own pins and need no Port-table row (Port the pin's name, Block the block that uses it). Every non-blank pinout entry needs its row, and every `ui_in`/`uo_out`/`uio` row its pinout entry.
6. **Write `docs/info.md`.** Replace the template text of "How it works" and "How to test" (the precheck refuses the placeholders) and list external hardware; this is the shuttle datasheet page.
7. **Check, simulate, synthesise.** `npu-eda tt check` (a `ttcheck` run), `npu-eda lint --target pilot`, `npu-eda sim --target pilot` (the cocotb tests of `pilot/tt/test/` with Icarus, as the template's `test.yaml`), `npu-eda synth --target pilot` (cells, area and tile fit) and `npu-eda dftcheck --target pilot`. Fix every finding, or waive it through an `Approved` row of `docs/design/waivers.md` (waiver-management skill). Cite the run IDs in a document the run did not read: `tile-integration.md` is an input of the `ttcheck` run, so writing that run's ID into it makes the run stale; run `npu-eda tt check` when the Pin table is final and cite the `ttcheck` run ID in `docs/design/rtl-design.md` (`## 5. Constraints and quick synthesis`), with the lint, synthesis and DFT runs.
8. **CI.** `npu-eda tt workflows --write` writes `.github/workflows/tt-test.yaml` (cocotb on Icarus) and `tt-gds.yaml` (the Tiny Tapeout GDS action with the PDK's tag, precheck and gate-level test), each copying `pilot/tt/` to the workspace root first. When the GDS workflow passes, record its metrics with `npu-eda import --tool tt-gds-action --file <downloaded report>`.
9. **Sign off.** Add the `rtl-designer` row covering `tile` to the Sign-off table once the checks pass.

## Quality checks

```bash
npu-state show --json
npu-eda tt check
npu-eda lint --target pilot
npu-eda sim --target pilot
npu-eda synth --target pilot
npu-eda dftcheck --target pilot
npu-eda tt workflows --write
npu-trace validate docs/design/tile-integration.md
npu-gate check G5
```

- `npu-eda tt check` reports 0 errors; its `ttcheck` run is fresh (re-run it after any change of `pilot/tt/` or the Pin table).
- `npu-eda synth --target pilot` says the design fits with the headroom; the run names its area method (`estimate` until a liberty file is pinned).
- Every pin used by the RTL has a Pin row and a pinout entry; `uio_oe` drives each `uio` pin's direction as the Pin table says.

## Pitfalls

- **Editing the template's ports.** The shuttle's mux connects exactly the eight ports; an extra or missing port fails `check_ports` in the GDS flow and `npu-eda tt check` here.
- **Forgetting `source_files` or `PROJECT_SOURCES`.** The GDS flow reads `info.yaml`, the tests read `test/Makefile`: a file listed in only one passes one check and fails the other.
- **Leaving the template text in `docs/info.md`.** The precheck refuses "Explain how your project works".
- **Combinational paths from `ui_in` to `uo_out` through the whole tile.** They meet the shuttle mux's timing poorly; register outputs.
- **Latches and gated clocks.** Quick synthesis fails on latches; `dftcheck` on gated clocks without a test bypass. Use flops and the template's single `clk`.
- **Simulating the template on Verilator.** Its `test/tb.v` holds a `#1` delay, which Verilator 5 refuses without `--timing` (`NEEDTIMINGOPT`): add `ifeq ($(SIM),verilator)` / `COMPILE_ARGS += --timing` / `endif` to `test/Makefile` before `npu-eda sim --simulator verilator`. Icarus, the default and the CI simulator, needs nothing.
- **Trusting the estimate too far.** The area estimate counts typical cells; the GDS action (LibreLane) is the real test of fit and timing. Keep the headroom.
- **Copying the root LICENSE over.** `pilot/tt/LICENSE` and `NOTICE` keep the template's Apache-2.0 attribution; the CI copy step replaces the workspace's `LICENSE` only inside CI.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` §2 (paths), §4 (Pin table), §5.4 (tile fit), §5.5 (`npu-eda tt`), §6 (G5 `tile_valid`, `synth_fits`), §11 (hook 15).
- Tiny Tapeout documentation: https://tinytapeout.com/hdl/ and https://tinytapeout.com/specs/pinouts/
- Templates: https://github.com/TinyTapeout/ttsky-verilog-template, https://github.com/TinyTapeout/ttihp-verilog-template, https://github.com/TinyTapeout/ttgf-verilog-template
- Precheck and tile sizes: https://github.com/TinyTapeout/tt-support-tools (`project_info.py`, `project_checks.py`, `tech/<pdk>/tile_sizes.yaml`)
- GDS action, precheck and gate-level test: https://github.com/TinyTapeout/tt-gds-action
