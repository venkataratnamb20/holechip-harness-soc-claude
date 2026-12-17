---
name: cdc-implementation
description: Use when S6 implements the clock-domain crossings and reset synchronizers that the S5 CDC and Reset tables plan - 2-flop, pulse, handshake, async FIFO and gray-code synchronizers from the bundled library - and reviews each crossing in docs/design/cdc-review.md, or when G5 cdc_reviewed is red, a new clock appears in the RTL, or someone asks how to cross a signal between clocks.
when_to_use: Trigger phrases include "CDC", "clock domain crossing", "synchronizer", "async FIFO", "gray code", "handshake", "pulse synchronizer", "reset synchronizer", "metastability", "cdc-review.md".
paths:
  - docs/design/cdc-review.md
---

# Clock-domain crossings in RTL (S6)

## Purpose

Implement every crossing that `clock-reset.md` (frozen at G4) plans with the synchronizer it names, and prove each one by review: the right structure, at the right place, with nothing else crossing. No mature open-source CDC tool exists (`${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`, stage 3 tools), so the evidence is a review row per crossing in `docs/design/cdc-review.md`, lint, the formal properties the verification plan asks for, and the SDC that declares the clocks asynchronous. G5 `cdc_reviewed` checks that every S5 CDC row of the judged blocks has a review row with Status `Reviewed` or an Approved waiver and that each Instance exists in the target's RTL (contract §4, §6). The `rtl-designer` writes the RTL and the review.

**Other SoCs:** identical; a microcontroller adds its RTC and debug (JTAG TCK) domains, an IP block with one clock has only its reset synchronizer and a review that says no crossing exists.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot` (an `open-shuttle` tile usually has `clk` and perhaps one external clock on a `ui_in` pin), frozen paths.
- Frozen at G4: `docs/architecture-and-plan/micro-architecture/clock-reset.md` (Clock, Reset and CDC tables), `microarch-spec.md` (port clocks), `verification-plan.md` (formal rows for crossings).
- `docs/design/rtl-design.md` (Module table: the Instance cells name its modules).
- `${CLAUDE_SKILL_DIR}/templates/cdc-review.md` and the synchronizer library below.

## Outputs

- Synchronizer RTL copied from the library into the project (`rtl/common/` or the tile's `src/`), renamed with the project prefix.
- `docs/design/cdc-review.md` (Document `{{DOC_PREFIX}}-DE-CDC-REVIEW`, Owner `rtl-designer`) with `## 1. Method`, `## 2. Crossings`, `## 3. Resets`, `## 4. Sign-off`, `## Sources`, `## Assumptions`, `## Revision history`.

Exact headers (contract §4):

```text
| From clock | To clock | Signal | Synchronizer | Instance | Status |
| Role | Scope | Date | Note |
```

| Column | Rule |
| --- | --- |
| `From clock`, `To clock`, `Signal`, `Synchronizer` | The values of the S5 CDC row, copied exactly |
| `Instance` | The synchronizer's module (a Module-table name) or `<module>.<instance>` whose module is in the Module table and in the target's sources |
| `Status` | `Reviewed`, or the `WAIV-NNN` of an Approved `cdc` waiver |
| Sign-off | An `rtl-designer` row covering `cdc` |

The library (Verilog-2005, lint-clean under `verilator -Wall`, synthesized latch-free by Yosys; the FIFO and the handshake are simulated across two clocks by the plugin's tests):

| Synchronizer | Use for | Template |
| --- | --- | --- |
| `2-flop` | A single-bit level (status, enable, a pin) | `${CLAUDE_SKILL_DIR}/templates/cdc_sync_2ff.v` |
| `pulse` | A single-cycle event, events at least three destination cycles apart | `${CLAUDE_SKILL_DIR}/templates/cdc_pulse_sync.v` |
| `handshake` | A multi-bit word that changes rarely (a configuration, a response byte) | `${CLAUDE_SKILL_DIR}/templates/cdc_handshake.v` |
| `async-fifo` | A stream of words | `${CLAUDE_SKILL_DIR}/templates/cdc_async_fifo.v` |
| `gray` | A counter read in another domain: convert to gray, synchronize each bit with `2-flop`, convert back | the pointer logic of `cdc_async_fifo.v` |
| `other` | Anything else | needs a formal proof or a `cdc` waiver |

Reset synchronizer (Reset kind `async-assert-sync-deassert`): `${CLAUDE_SKILL_DIR}/templates/cdc_reset_sync.v`, one per clock domain, with a `test_mode` bypass for scan test.

## Procedure

1. **Read the state and the S5 tables.** Run `npu-state show --json`. List the CDC rows whose blocks are in the judged target; copy `${CLAUDE_SKILL_DIR}/templates/cdc-review.md` and fill the control table (Document `{{DOC_PREFIX}}-DE-CDC-REVIEW`, Version `0.1`, Status `Draft`, Owner `rtl-designer`).
2. **Implement each crossing with its synchronizer.** Copy the library file, rename the module and file with the project prefix (`nx1_async_fifo.v`), add it to `eda/config.toml`'s `sources` and to the Module table, and instantiate it with a stable instance name (`u_cmd_fifo`) at the boundary of the destination domain. Never pass a multi-bit value through parallel 2-flop synchronizers: the bits settle in different cycles. Never put logic between the source flop and the first synchronizer flop; the signal that crosses comes straight from a flop of the source domain.
3. **Synchronize every reset release.** One `cdc_reset_sync` per clock domain from the reset pin (`rst_n`), its `test_mode` tied to the DFT test-mode signal or to 0; a domain released late (the SPI domain from the core domain) chains its reset synchronizer after the parent's.
4. **Review each crossing** against the S5 row and write its review row: the structure matches the Synchronizer; the source drives from a flop, never from logic; no other signal crosses between the two clocks (search the RTL for every signal of one domain read in the other: each one must be the input of a synchronizer or the data of a handshake or FIFO); the pulse spacing or FIFO depth meets the traffic the micro-architecture states. A deviation is fixed, or recorded as a `cdc` waiver and its ID written in Status.
5. **Constrain the clocks.** The SDC declares unrelated clocks asynchronous (`set_clock_groups -asynchronous`, with its reason) and nothing more is needed for these synchronizers (`sdc-constraints`).
6. **Add the formal and simulation evidence the plan asks for.** For every crossing the verification plan gives Method `formal` (FIFO ordering, handshake stability), hand the instance to the `formal-engineer` (`formal-sva`; two clocks need `multiclock on`); benches drive the clocks at unrelated periods (`cocotb-testbench`).
7. **Write the resets section and sign off** (`rtl-designer` covering `cdc`), then run the Quality checks.

## Quality checks

```bash
npu-trace validate docs/design/cdc-review.md
npu-eda lint --target pilot
npu-gate check G5
```

- `cdc_reviewed`: every S5 CDC row whose blocks are judged has a review row, Status `Reviewed` or an Approved waiver; every Instance names a Module-table module present in the target's sources; the Sign-off has an `rtl-designer` row covering `cdc`.
- `sdc_valid`: both clocks of each crossing are defined with their periods; the asynchronous clock group carries a reason.

## Pitfalls

- **A crossing the plan missed**: if the RTL needs a crossing that `clock-reset.md` lacks, the frozen S5 table needs an ECO; do not add an unplanned synchronizer silently.
- **Combinational logic before the synchronizer**: glitches are sampled as events; register the signal in its source domain first.
- **Pulses too close together** for `pulse`: the toggle flips twice and the destination sees nothing; use the handshake or the FIFO.
- **Reading FIFO pointers in binary** across domains: several bits change at once; only gray pointers cross.
- **Reset released in different cycles** across a domain: metastable start-up; every domain gets its own reset synchronizer.
- **Simulation as proof**: a two-clock bench rarely hits the metastable window; the structural review and formal properties are the evidence.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§4 CDC review table, §6 `cdc_reviewed`).
- C. E. Cummings, "Clock Domain Crossing (CDC) Design & Verification Techniques Using SystemVerilog", SNUG 2008, and "Simulation and Synthesis Techniques for Asynchronous FIFO Design", SNUG 2002: http://www.sunburst-design.com/papers/
- SymbiYosys multi-clock designs (`multiclock on`): https://yosyshq.readthedocs.io/projects/sby/en/latest/reference.html
- OpenTitan `prim` synchronizers (silicon-proven reference designs): https://github.com/lowRISC/opentitan/tree/master/hw/ip/prim
