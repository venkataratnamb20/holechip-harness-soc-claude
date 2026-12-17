# Waivers: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-DE-WAIVERS | 0.1 | Draft | 2026-12-17 | rtl-designer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU, pilot tile on a Tiny Tapeout sky130 shuttle
**Inputs:** the latest `lint`, `synth` and `dftcheck` runs (`npu-eda runs`), `docs/design/rtl-design.md` (IP table)

> Template from the `waiver-management` skill. Every row marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table header exactly. Only `Approved` rows waive findings, and only findings of their own Tool; the Expiry gate is later than the gate the waiver must pass; the Approver differs from the Owner; close a fixed waiver instead of deleting it. This document stays open after G5. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Rules

EXAMPLE: Fix first; waive only a false alarm or a risk another check covers. One row per rule and location; the chief architect approves design waivers, the user approves `gate` waivers [S1].

## 2. Waivers

| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: WAIV-001 | verilator | UNUSEDSIGNAL | pilot/tt/src/tt_um_nx1_npu.v:42 | The pilot gives uio_in[7:4] no function; the pins stay inputs with uio_oe low, as tile-integration.md says | rtl-designer | chief-architect | G6 | Approved |
| EXAMPLE: WAIV-002 | sdc | io-delay | ena | The tile's ena input is held high whenever the tile is powered; no timing path starts at it | rtl-designer | chief-architect | G7 | Approved |
| EXAMPLE: WAIV-003 | dft | latch | pilot/tt/src/nx1_latch_bank.v | The latch memory of BLK-sram is latches by design (microarch-spec.md) and scan cannot reach it; the controller's march test in dft-implementation.md tests every word | dft-engineer | chief-architect | G7 | Approved |
| EXAMPLE: WAIV-004 | ip | IP-002 | pilot/tt/src/nx1_uart_tx.v | The LGPL-2.1-only debug UART stays an unmodified separate file and module; the obligations are in ADR-0012 | rtl-designer | chief-architect | 2027-06-30 | Approved |
| EXAMPLE: WAIV-005 | verilator | PINCONNECTEMPTY | pilot/tt/src/nx1_ctrl.v:120 | The sequencer does not use the busy output of the second MAC lane instance | rtl-designer | chief-architect | G6 | Proposed |
| EXAMPLE: WAIV-006 | verilator | WIDTHTRUNC | pilot/tt/src/nx1_nonlinear.v:57 | The truncation was a real overflow in the norm sum; fixed in the RTL, row kept for the record | rtl-designer | chief-architect | G6 | Closed |

## Sources

- [S1] EXAMPLE: OpenTitan lint waiver practice, https://github.com/lowRISC/opentitan/tree/master/hw/lint

## Assumptions

- EXAMPLE: None; every finding is cited by the run that reported it.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-17 | rtl-designer | EXAMPLE: First waivers after the pilot's lint and synthesis runs |
