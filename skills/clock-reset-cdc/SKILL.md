---
name: clock-reset-cdc
description: Use when S5 defines the clocks, resets and clock-domain crossings of the design - clock sources and frequencies, reset kinds and synchronizers, and a synchronizer for every crossing between two clocks - or when docs/architecture-and-plan/micro-architecture/clock-reset.md is created, edited or reviewed.
when_to_use: Trigger phrases include "clock domains", "CDC", "clock domain crossing", "reset synchronizer", "async FIFO", "metastability", "RDC", "reset tree".
paths:
  - docs/architecture-and-plan/micro-architecture/clock-reset.md
---

# Clocks, resets and clock-domain crossings (S5)

## Purpose

Fix the clock and reset architecture before RTL: every clock with its source and frequency, every reset with its kind and the clock its release is synchronised to, and every clock-domain crossing with the synchronizer that makes it safe. No mature open-source CDC tool exists, so the plugin checks crossings by this table, review and formal properties (`${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, stage 3 tools). G4's `clocks_valid` checks the tables and that every crossing the micro-architecture creates has a row.

The `rtl-designer` writes the file; the `dv-engineer` turns each CDC row into a formal property or a test in the verification plan.

**Other SoCs:** a microcontroller adds a slow always-on clock (32 kHz RTC) and a debug clock (JTAG TCK); list them the same way. A single-clock IP block keeps one Clock row, its resets and an empty CDC section stating why no crossing exists.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (a shuttle pilot takes its clock and reset from the shuttle pins), `pdk`.
- `docs/architecture-and-plan/micro-architecture/microarch-spec.md`: sub-block clocks and port clocks (a block whose sub-blocks or ports use two clocks has a crossing).
- `docs/architecture-and-plan/architecture/design-space.md` (frozen at G3): clock of the selected design point.
- `docs/product-research/requirements/interfaces.md` and `srs.md` (frozen at G2): external clocks (SPI, PCIe reference, JTAG TCK) and `REQ-CLK-` rows.
- `${CLAUDE_SKILL_DIR}/templates/clock-reset.md`: template.

## Outputs

`docs/architecture-and-plan/micro-architecture/clock-reset.md` (Document `{{DOC_PREFIX}}-AP-CLOCK-RESET`, Owner `rtl-designer`) with `## 1. Clocks`, `## 2. Resets`, `## 3. Clock-domain crossings`, `## 4. Rules`, `## Sources`, `## Assumptions` and `## Revision history`.

Exact headers (phase2-contract §4.2):

```text
| Clock | Source | Frequency (MHz) | Blocks | Req |
| Reset | Kind | Source | Clock | Blocks |
| From clock | To clock | Signal | Synchronizer | Block |
```

| Column | Rule |
| --- | --- |
| `Clock` (Clock table) | Unique name used by every other S5 document |
| `Frequency (MHz)` | Plain number > 0; its `[S#]` or `[A#]` tag goes in the Source cell |
| `Kind` | `async-assert-sync-deassert`, `sync`, `async` or `por` |
| `Clock` (Reset table) | The clock its release is synchronised to; `—` for `por` |
| `From clock`, `To clock` | Two different names from the Clock table; `From clock` may also be `async` for an asynchronous input (a pin or an `async` port) synchronised into `To clock` |
| `Synchronizer` | `2-flop`, `pulse`, `handshake`, `async-fifo`, `gray` or `other` |
| `Block`, `Blocks` | `BLK-` IDs |

## Procedure

1. **Read the state and the micro-architecture.** Copy `${CLAUDE_SKILL_DIR}/templates/clock-reset.md` and fill the control table (Document `{{DOC_PREFIX}}-AP-CLOCK-RESET`, Version `0.1`, Status `Draft`, Owner `rtl-designer`).
2. **List the clocks**: the core clock of the selected design point, interface clocks that come from outside (SPI SCK, JTAG TCK, a PHY clock) and any divided or gated clock that defines its own timing domain. Name each once and reuse the name everywhere.
3. **List the resets**: the external reset and one reset per clock, each asserted asynchronously and released through a reset synchronizer in its own clock (`async-assert-sync-deassert`), unless the logic is fully synchronous (`sync`). Note the release order if blocks depend on each other.
4. **Find the crossings.** For every block, compare the clocks of its sub-blocks and ports; each pair that exchanges data is a crossing. Choose the synchronizer by what crosses: a single-bit level takes `2-flop`; an event takes `pulse` or `handshake`; a multi-bit value takes `async-fifo` (gray-coded pointers), `gray` (counters) or `handshake` with the data held stable. Never pass a multi-bit bus through parallel 2-flop synchronizers.
5. **Write the rules** that the RTL and the review follow, and hand each CDC row to the `dv-engineer` for the verification plan (formal properties for FIFO ordering and handshake stability).
6. **Run the Quality checks.**

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/micro-architecture/clock-reset.md
npu-trace evidence docs/architecture-and-plan/micro-architecture/clock-reset.md
npu-gate check G4
```

- Every clock name used in `microarch-spec.md` exists here; every block whose sub-blocks or ports use two clocks has CDC rows (G4 `clocks_valid`).
- Every reset names a kind and, unless `por`, a clock from the Clock table.
- Every Source cell carries the tag of its frequency; G4's `docs_versioned` passes.

## Pitfalls

- **Multi-bit buses through 2-flop synchronizers**: bits arrive in different cycles; use a FIFO, gray code or handshake.
- **Asynchronous reset released asynchronously**: flops leave reset in different cycles and metastability follows; release through a reset synchronizer.
- **Forgotten external clocks**: an SPI or JTAG clock is a clock domain even when slow.
- **Clock gating that creates a new domain** without a row; gated clocks with their own timing need their own name.
- **Reset-domain crossings**: a signal from a block reset by one reset into a block that stays out of reset needs the same care as a clock crossing.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.2 (Clock, Reset and CDC tables), §6 (G4 `clocks_valid`).
- C. E. Cummings, "Clock Domain Crossing (CDC) Design & Verification Techniques Using SystemVerilog", SNUG Boston 2008: http://www.sunburst-design.com/papers/CummingsSNUG2008Boston_CDC.pdf
- C. E. Cummings, "Simulation and Synthesis Techniques for Asynchronous FIFO Design", SNUG 2002: http://www.sunburst-design.com/papers/CummingsSNUG2002SJ_FIFO1.pdf
- C. E. Cummings, D. Mills, S. Golson, "Asynchronous & Synchronous Reset Design Techniques - Part Deux", SNUG Boston 2003: http://www.sunburst-design.com/papers/CummingsSNUG2003Boston_Resets.pdf
