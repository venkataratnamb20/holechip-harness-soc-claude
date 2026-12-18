---
name: synthesis-check
description: Use when S6 runs a quick synthesis of a target with npu-eda synth (Yosys) - reading cells, flops, latches, blackboxes and area, choosing a pinned liberty or the per-PDK estimate, checking that an open-shuttle tile fits with the G5 headroom - or when G5 synth_fits is red, the cell count looks wrong, or the design may not fit its Tiny Tapeout tiles.
when_to_use: Trigger phrases include "synthesis", "Yosys", "npu-eda synth", "cell count", "area", "does it fit", "tile fit", "latch inferred", "blackbox", "liberty", "utilisation".
---

# Quick synthesis and tile fit (S6)

## Purpose

Find out in S6, not in S10, whether the RTL is synthesizable, latch-free and small enough. `npu-eda synth` runs Yosys `synth -top <top> -flatten`, counts cells, flops, latches and blackboxes, estimates the area (from a pinned liberty, or from generic gate counts times per-PDK typical cell areas) and, for an open-shuttle pilot, compares it with the tile: `fits` is `area_um2 ≤ tile_area_um2 × (1 − tile_area_headroom_pct / 100)` with the G5 param `tile_area_headroom_pct = 40` (Tiny Tapeout places at 60 % density by default) (contract §5.4, §6). The `physical-design-engineer` runs it and reports the fit; the `rtl-designer` fixes what it finds.

**Other SoCs:** identical; a production die without a fixed tile compares the area with the block budget and the PD plan's die area instead.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `pdk`, `tile`, frozen paths.
- `eda/config.toml`: each target's `top`, `sources`, and optional `liberty` (a pinned liberty file for `--liberty`).
- `pilot/tt/info.yaml` (`tiles`), the template's `src/config.json` (`PL_TARGET_DENSITY_PCT`, `CLOCK_PERIOD`).
- Frozen at G4: `block-budget.md` (cell area per block), `pd-plan.md` (utilisation, the area fit of S5).
- `${CLAUDE_SKILL_DIR}/references/reading-yosys-stat.md`.

## Outputs

`eda/runs/RUN-<10 hex>.json`, kind `synth`, with `results`: `top`, `cells` (by type), `total_cells`, `flops`, `latches`, `blackboxes`, `area_um2`, `area_method` (`liberty` or `estimate`), `tile_area_um2` and `fill_pct` (open shuttle), `fits`, and `modules`: one `{module, cells, area_um2}` per module, each with the instances below it, from a second synthesis that keeps the hierarchy (largest first; the top's area differs a little from the flat `area_um2`, because modules are not optimised across their boundaries; the tile fit uses the flat number). The run ID and the fit go in `docs/design/rtl-design.md` (`## 5. Constraints and quick synthesis`); a block whose area is over its budget leaf goes in its "Deviations from the micro-architecture" section.

Tile sizes (contract §5.4, from the template comments): sky130 about 167 × 108 µm, IHP about 202 × 155 µm, GF180 about 340 × 160 µm per tile, times the `tiles` of `info.yaml`.

## Procedure

1. **Read the state.** Run `npu-state show --json`; take the judged targets and, for the pilot, `pdk` and the `tiles` of `info.yaml`.
2. **Run** `npu-eda synth --target pilot --json` (MCP: `mcp__plugin_npu_eda__eda_synth`). Without a liberty the area is an estimate (`area_method` `estimate`); with `--liberty <file>` or the target's `liberty` it maps to that library's cells (`liberty`), which is closer to what LibreLane will place. Exit 1 means a latch, a blackbox or a tile that does not fit.
3. **Read the result** (`npu-eda show RUN-...`; `${CLAUDE_SKILL_DIR}/references/reading-yosys-stat.md`):
   - `latches` must be 0: a latch is almost always an incomplete combinational assignment (Yosys printed `Latch inferred for signal ...`). Send it to the `rtl-designer` with the signal name. A latch that is right by design passes only through DFT: the target's latest fresh dftcheck run must list at least as many `latch` findings as synthesis counted, each waived by an Approved `dft` waiver (`dft-implementation`, `waiver-management`).
   - `blackboxes`: a module Yosys could not find (a source missing from `eda/config.toml`) or a declared macro; only declared macros may remain.
   - `flops` against the registers the micro-architecture implies; `total_cells` far below the expectation means logic was optimized away because an output is unconnected.
   - `fill_pct` and `fits` for the tile; `area_um2` against the block budget's cell-area leaves for a production target.
   - `modules` against the budget, block by block: take each block's top module (its area includes the instances below it) and compare it with the block's `Area (pilot)` leaf in `block-budget.md`, and the total with the area requirement of the SRS. `synth_fits` compares the area only with the tile and names the largest module in its detail; a block over its leaf is not a failed check but a deviation the `rtl-designer` records in `rtl-design.md` (`## 6. Deviations from the micro-architecture`) for the chief architect to decide, and the gate reviewer checks it (G5-H14).
4. **If it does not fit**, report the shortfall with the numbers to the `chief-architect`: cut or narrow a pilot block (S5 documents are frozen, so a change of scope is an ECO), or move to more tiles (a change of the state's `tile`, an ADR and the user's approval). Never lower `tile_area_headroom_pct`: a project may raise it, never lower it.
5. **Repeat after every RTL change that adds logic**, and before the gate: a run is stale once a source, `eda/config.toml` or the liberty changes.
6. **Know the limit of the estimate.** The Tiny Tapeout GDS action in CI (LibreLane: synthesis, placement at `PL_TARGET_DENSITY_PCT`, routing, timing at `CLOCK_PERIOD`) is the real test; its metrics may be recorded as an `import` run (contract §5.1). A quick synthesis that fits with headroom can still fail routing when the design is wire-heavy (wide multiplexers, crossbars).

## Quality checks

```bash
npu-eda synth --target pilot     # exit 0: no latch, no unexpected blackbox, the tile fits
npu-eda show RUN-0123456789      # cells, flops, latches, area_method, fill_pct (use the run ID printed)
npu-gate check G5
```

- `synth_fits`: a fresh `synth` run per judged target with 0 latches (or every latch a waived `latch` finding of the target's fresh dftcheck run), no blackbox other than declared macros, and for the pilot `fits` true at `tile_area_headroom_pct`; the detail names the area method.
- `waivers_valid`: the `dft` waivers that cover latches must be named by findings of the latest fresh dftcheck run, or they are stale.

## Pitfalls

- **Reading the estimate as a promise**: it ignores wiring, clock tree and buffering; the headroom exists for them.
- **A blackbox hidden by `-flatten`**: a missing module still appears in `blackboxes`; never declare it a macro to make the check pass.
- **Latches from `case` without `default`**: Verilator reports `CASEINCOMPLETE` first; fix both together.
- **A cell count that halves after a change**: an output got disconnected; check the tile's `uo_out` and `uio_out` assignments.
- **A liberty under NDA**: the open PDKs' liberty files may be used; a commercial one never goes into the repository or a prompt.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§5.1 `synth` results, §5.4 area and tile fit, §6 `synth_fits` and `tile_area_headroom_pct`).
- Yosys `synth`, `stat` and `check`: https://yosyshq.readthedocs.io/projects/yosys/en/latest/cmd/index_passes.html
- Tiny Tapeout tile sizes and `src/config.json` (`PL_TARGET_DENSITY_PCT`): https://tinytapeout.com/specs/pinouts
- Reading the run: `${CLAUDE_SKILL_DIR}/references/reading-yosys-stat.md`
