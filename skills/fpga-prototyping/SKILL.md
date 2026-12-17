---
name: fpga-prototyping
description: Use when the RTL should run on an FPGA before or beside silicon - the Tiny Tapeout tile on its iCE40 UP5K board through the template's fpga.yaml workflow, or a larger block on an iCE40 or ECP5 board with Yosys, nextpnr and icepack or ecppack - to run software or long workloads early (optional in S6–S7, the S13 prototype later), or when someone asks how to put the design on an FPGA.
when_to_use: Trigger phrases include "FPGA", "prototype", "iCE40", "ECP5", "nextpnr", "bitstream", "fpga.yaml", "ULX3S", "demo board", "run it on hardware".
---

# FPGA prototyping with open tools (optional in S6–S7)

## Purpose

Run the RTL at hardware speed before the chip exists: long golden-vector sweeps that would take hours in Icarus, the host software talking to the real register map, and a demonstration of the tile on its board. In Phase 3 this is optional and not judged at G5; the verification plan's `fpga` rows close at S13 (`${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, stage 5 tools). The flow is fully open: Yosys `synth_ice40` or `synth_ecp5`, nextpnr, and `icepack` or `ecppack` (contract §9). The `dv-engineer` or the `rtl-designer` builds the prototype; nothing here changes the RTL that goes to silicon.

**Other SoCs:** identical; a microcontroller prototype usually runs its firmware on an ECP5 board with the program in block RAM.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (an `fpga` pilot makes this the pilot itself), frozen paths.
- The target's sources in `eda/config.toml`; the tile's `pilot/tt/.github/workflows/fpga.yaml` from the Tiny Tapeout template.
- Frozen at G4: `verification-plan.md` (`fpga` rows and their goals).
- `${CLAUDE_SKILL_DIR}/references/ice40-ecp5-flow.md`: commands, devices, constraint files.

## Outputs

- A bitstream built outside the repository (`build/fpga/`, ignored), and the board constraints (`fpga/<board>.pcf` or `.lpf`) in the project.
- For a `fpga` VP row reached early: a Test row of Kind `inspection` or `analysis` naming what ran on the board and its result, or a note in `## 1. Regression` of `verification-status.md`.

## Procedure

1. **Read the state.** Run `npu-state show --json`. Decide what the prototype must show (a VP row, a software bring-up, a demo); this decides the board.
2. **Tiny Tapeout tile on its board.** The template's `fpga.yaml` workflow (`TinyTapeout/tt-gds-action/fpga/ice40up5k` at the shuttle's tag) builds a bitstream of the tile for the ice40up5k board ("TT ASIC Sim"); it runs only on `workflow_dispatch` unless you enable it. GitHub runs only workflows at the repository root: to use it, copy it to the project's `.github/workflows/` next to the `tt-test.yaml` that `npu-eda tt workflows --write` writes, with the same first step (copy `pilot/tt/` to the workspace root); or build locally as in step 3. The UP5K has far fewer logic cells than a multi-tile design needs; if it does not fit, prototype one block.
3. **Build locally** (`${CLAUDE_SKILL_DIR}/references/ice40-ecp5-flow.md`): `yosys -p "read_verilog -sv <sources>; synth_ice40 -top <top> -json build/fpga/top.json"`, then `nextpnr-ice40 --up5k --package sg48 --json build/fpga/top.json --pcf fpga/<board>.pcf --asc build/fpga/top.asc --freq <MHz>`, then `icepack build/fpga/top.asc build/fpga/top.bin`. For ECP5: `synth_ecp5`, `nextpnr-ecp5 --25k --package CABGA256 --lpf fpga/<board>.lpf --textcfg ...`, `ecppack`. Write the `.pcf` or `.lpf` from the board's schematic; never let nextpnr place IOs freely on a real board.
4. **Keep the RTL identical.** FPGA-only parts (a PLL for the board clock, an LED blinker, a UART bridge to the host) live in an FPGA top that instantiates the chip's top; never edit the chip's RTL for the FPGA. Clock gating and latches do not map well to FPGAs, which is one more reason the RTL has neither.
5. **Check timing** in nextpnr's report (`Max frequency for clock ...: PASS`), then run the test on the board: drive the same golden vectors through the host interface and compare the outputs bit-exactly (`bit-exact-compare`).
6. **Record** what ran and its result as the VP row's evidence when it is an `fpga` row; otherwise note it in the verification status. It is not judged at G5.

## Quality checks

```bash
yosys -p "read_verilog -sv rtl/mac/mac_lane.v; synth_ice40 -top mac_lane -json build/fpga/top.json"
nextpnr-ice40 --up5k --package sg48 --json build/fpga/top.json --pcf fpga/board.pcf --asc build/fpga/top.asc
icepack build/fpga/top.asc build/fpga/top.bin
```

- nextpnr places and routes with timing `PASS` at the board clock; every IO is in the `.pcf` or `.lpf`.
- The board run reproduces the golden vectors bit-exactly; it is optional evidence, not judged at G5 (no G5 check reads it).

## Pitfalls

- **Editing the chip RTL for the FPGA**: the prototype then proves a different design; wrap it instead.
- **Unconstrained IOs** (`--pcf-allow-unconstrained`) on a real board: pins land anywhere; use it only for a fit check.
- **Initial values that work on the FPGA**: FPGA flops power up initialised, ASIC flops do not; a design that only works without reset will pass here and fail on silicon.
- **Expecting ASIC timing**: FPGA frequency says nothing about the tile's timing at the shuttle's clock.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§9 `fpga-prototyping`).
- nextpnr (iCE40, ECP5): https://github.com/YosysHQ/nextpnr
- Project IceStorm (`icepack`): https://github.com/YosysHQ/icestorm
- Project Trellis (`ecppack`): https://github.com/YosysHQ/prjtrellis
- Tiny Tapeout FPGA testing of a design: https://tinytapeout.com/guides/fpga-prototyping/
- Commands and devices: `${CLAUDE_SKILL_DIR}/references/ice40-ecp5-flow.md`
