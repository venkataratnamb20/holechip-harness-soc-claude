# Waivers: SIM-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-DE-WAIVERS | 0.1 | Draft | 2026-12-18 | rtl-designer |

**Product:** SIM-1 secure wireless microcontroller, pilot tile on the Tiny Tapeout sky130 shuttle TTSKY27a
**Inputs:** the latest `lint`, `synth` and `dftcheck` runs (`npu-eda runs`), `docs/design/rtl-design.md` (IP table)

## 1. Rules

Fix first; waive only a false alarm or a risk another check covers. One row per rule and location; the chief architect approves design waivers, the user approves `gate` waivers [S1]. Only `Approved` rows waive findings, and only findings of their own tool. This document stays open after G5.

## 2. Waivers

Nothing is waived: the lint, DFT-rule and SDC findings of the design stages were fixed in the RTL and the constraints, and the only integrated IP has a permissive licence (`rtl-design.md`, IP table).

| ID | Tool | Rule | Location | Reason | Owner | Approver | Expiry | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

## Sources

- [S1] The npu plugin's waiver-management skill, following OpenTitan's lint waiver practice (a reason and a reviewer per waiver), https://github.com/lowRISC/opentitan/tree/master/hw/lint

## Assumptions

- None.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-18 | rtl-designer | Waiver table created; no waiver needed for the pilot tile |
