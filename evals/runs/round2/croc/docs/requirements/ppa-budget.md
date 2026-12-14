# PPA budget: Finch open teaching SoC

**Product:** Finch open teaching SoC
**Revision:** 0.1
**Date:** 2026-12-14 (as-of 2024-06-30)
**Status:** Draft
**Owner:** chief-architect

## 1. How to read this budget

- Only pilot trees exist: the shuttle chip is the product and there is no production target. At every parent: children sum ≤ parent budget − parent margin.

## 2. Pilot budgets (IHP SG13G2 shuttle chip)

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Die | Area (pilot) | 2.25 [A2] | mm² | 5% [A2] | — | REQ-AREA-001 |
| Pad ring and seal ring | Area (pilot) | 1.04 [A1] | mm² | 0 | Die | REQ-AREA-001, REQ-IF-006 |
| User area | Area (pilot) | 0.31 [A3] | mm² | 0 | Die | REQ-AREA-002 |
| SoC logic | Area (pilot) | 0.50 [A4] | mm² | 0 | Die | REQ-AREA-003 |
| SRAM, 2 x 1024x32 macros | Area (pilot) | 0.28 [S1][A5] | mm² | 0 | Die | REQ-MEM-001 |

### Logic size (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SoC logic | Logic size (pilot) | 55 [A6] | kGE | 5 [A6] | — | REQ-AREA-003 |
| RV32IMC core | Logic size (pilot) | 27 [S2][A6] | kGE | 0 | SoC logic | REQ-PERF-001 |
| Debug module and JTAG | Logic size (pilot) | 12 [A6] | kGE | 0 | SoC logic | REQ-DBG-001 |
| OBI crossbar | Logic size (pilot) | 3 [A6] | kGE | 0 | SoC logic | REQ-IF-001 |
| UART | Logic size (pilot) | 3 [A6] | kGE | 0 | SoC logic | REQ-IF-002 |
| GPIO | Logic size (pilot) | 2 [A6] | kGE | 0 | SoC logic | REQ-IF-003 |
| Timer | Logic size (pilot) | 1 [A6] | kGE | 0 | SoC logic | REQ-IF-004 |
| SoC control and reset | Logic size (pilot) | 2 [A6] | kGE | 0 | SoC logic | REQ-CLK-002 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Chip, active at 50 MHz | Power (pilot) | 20 [A7] | mW | 10% [A7] | — | REQ-PWR-001 |
| Core | Power (pilot) | 6 [A7] | mW | 0 | Chip, active at 50 MHz | REQ-PWR-001 |
| SRAM | Power (pilot) | 4 [A7] | mW | 0 | Chip, active at 50 MHz | REQ-PWR-001 |
| IO pads | Power (pilot) | 4 [A7] | mW | 0 | Chip, active at 50 MHz | REQ-PWR-001 |
| Debug and bus | Power (pilot) | 2 [A7] | mW | 0 | Chip, active at 50 MHz | REQ-PWR-001 |
| Peripherals | Power (pilot) | 1 [A7] | mW | 0 | Chip, active at 50 MHz | REQ-PWR-001 |

### Idle power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Chip, core in wait-for-interrupt | Idle power (pilot) | 3 [A8] | mW | 10% [A8] | — | REQ-PWR-002 |
| Leakage and clock tree | Idle power (pilot) | 1.5 [A8] | mW | 0 | Chip, core in wait-for-interrupt | REQ-PWR-002 |
| SRAM leakage | Idle power (pilot) | 0.5 [A8] | mW | 0 | Chip, core in wait-for-interrupt | REQ-PWR-002 |
| IO pads | Idle power (pilot) | 0.5 [A8] | mW | 0 | Chip, core in wait-for-interrupt | REQ-PWR-002 |

### SRAM capacity (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SRAM | SRAM capacity (pilot) | 8 [A9] | KiB | 0 | — | REQ-MEM-001 |
| Program | SRAM capacity (pilot) | 4 [A9] | KiB | 0 | SRAM | REQ-MEM-001, REQ-SW-005 |
| Data and stack | SRAM capacity (pilot) | 3 [A9] | KiB | 0 | SRAM | REQ-MEM-001 |
| Buffer shared with the user area | SRAM capacity (pilot) | 1 [A9] | KiB | 0 | SRAM | REQ-MEM-001, REQ-IF-005 |

Arithmetic: area 1.04 + 0.31 + 0.50 + 0.28 = 2.13 mm² ≤ 2.25 − 5% = 2.1375 mm² [S1][A1][A2][A3][A4][A5]; logic 27 + 12 + 3 + 3 + 2 + 1 + 2 = 50 kGE ≤ 55 − 5 [S2][A6]; active power 17 mW ≤ 18 mW [A7]; idle 2.5 mW ≤ 2.7 mW [A8]; SRAM 8 KiB [A9]. User area share: 0.31 ÷ (2.25 − 1.04) = 25.6% of the core area [A2][A3].

## 3. Production budgets

None: no production target (business model `academic`; the shuttle chip is the product).

## 4. Technology anchors

| Anchor | Value | Source |
| --- | --- | --- |
| SRAM macro, single-port 1024x32 | 140,182.69 µm², 416.64 µm × 336.46 µm [S1] | Tiny Tapeout memory specification (undated page) |
| Small RV32IMC core | 26.6 kGE (Yosys), 2.47 CoreMark/MHz [S2] | Ibex README |
| Standard-cell density | 7 µm² per kGE equivalent gate [A10] | no published figure found |
| IO pad cell | 0.2 mm ring depth per side [A11] | no pad data read |

## 5. Roll-up summary

```text
PPA budget roll-up: docs/requirements/ppa-budget.md
Area (pilot) [mm²]
  ✓ Die: allocated 2.13 of 2.1375 available (budget 2.25, margin 0.1125), headroom 0.0075
Logic size (pilot) [kGE]
  ✓ SoC logic: allocated 50 of 50 available (budget 55, margin 5), headroom 0
Power (pilot) [mW]
  ✓ Chip, active at 50 MHz: allocated 17 of 18 available (budget 20, margin 2), headroom 1
Idle power (pilot) [mW]
  ✓ Chip, core in wait-for-interrupt: allocated 2.5 of 2.7 available (budget 3, margin 0.3), headroom 0.2
SRAM capacity (pilot) [KiB]
  ✓ SRAM: allocated 8 of 8 available (budget 8, margin 0), headroom 0
Result: PASS (0 errors, 0 warnings)
```

## 6. Change log

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First budget from SRS 0.1 | none |

## Sources

- [S1] Tiny Tapeout memory specification (IHP SG13G2 SRAM macros), undated page retrieved 2026-12-14; availability at the as-of date assumed. https://tinytapeout.com/specs/memory/
- [S2] lowRISC Ibex README configuration table, retrieved 2026-12-14. https://github.com/lowRISC/ibex

## Assumptions

- [A1] Pad ring: 1.5 mm die minus a 1.1 mm core = 1.04 mm², with the [A11] depth.
- [A2] Die 1.5 mm × 1.5 mm = 2.25 mm², REQ-AREA-001; margins 5% on area and 5 kGE on logic because every leaf is an estimate.
- [A3] User area 0.31 mm² to meet the 25% share of REQ-AREA-002.
- [A4] SoC logic area: 50 kGE × 7 µm² ÷ 0.7 utilisation = 0.50 mm².
- [A5] SRAM area: 2 × 140,182.69 µm² = 0.28 mm² [S1].
- [A6] Logic leaves: core from [S2] rounded up; others estimated from comparable open peripherals; Low confidence.
- [A7] Active power split at 50 MHz, 1.2 V, typical corner; 10% margin; Low confidence.
- [A8] Idle power with the core clock gated in wait-for-interrupt; Low confidence.
- [A9] SRAM split for course software; REQ-MEM-001.
- [A10] Density anchor not found for the as-of date; Low confidence.
- [A11] Pad and seal-ring depth estimate; no IHP pad data read.
