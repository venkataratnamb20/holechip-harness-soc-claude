# PPA budget: Finch teaching SoC

**Product:** Finch minimal RISC-V teaching microcontroller SoC
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** chief-architect

## 1. How to read this budget

- Each `Metric` is one tree; children sum to at most the parent budget minus its margin.
- Only pilot trees exist: Finch has no separate production chip, and every course-round chip reuses the pilot die class (srs.md, scope section) [A1]. The ppa-budget skill expects production trees too; none are meaningful here.
- Pads are budgeted as a count because the pad ring, not area, binds a 2 mm² [A1] die.

## 2. Pilot tile budgets

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Die | Area (pilot) | 2.0 [A1] | mm² | 2% [A2] | — | REQ-AREA-001 |
| Pad ring and corners | Area (pilot) | 0.88 [A3] | mm² | 0 | Die | REQ-AREA-001, REQ-IF-006 |
| Core area | Area (pilot) | 1.08 [A3] | mm² | 10% [A2] | Die | REQ-AREA-001 |
| SRAM, 2 banks of 4 KiB | Area (pilot) | 0.36 [A4] | mm² | 0 | Core area | REQ-AREA-001, REQ-MEM-001 |
| RISC-V core | Area (pilot) | 0.19 [A5] | mm² | 0 | Core area | REQ-AREA-001, REQ-PROC-005 |
| Debug module and JTAG | Area (pilot) | 0.05 [A6] | mm² | 0 | Core area | REQ-AREA-001, REQ-DBG-001 |
| OBI interconnect | Area (pilot) | 0.03 [A6] | mm² | 0 | Core area | REQ-AREA-001, REQ-IF-001 |
| UART, GPIO, timer and SoC registers | Area (pilot) | 0.05 [A6] | mm² | 0 | Core area | REQ-AREA-001, REQ-IF-002, REQ-IF-003, REQ-IF-004 |
| Student area | Area (pilot) | 0.27 [A7] | mm² | 0 | Core area | REQ-AREA-002, REQ-IF-005 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Chip on WL-02 at 50 MHz | Power (pilot) | 25 [A8] | mW | 10% [A2] | — | REQ-PWR-001 |
| Core logic, bus and peripherals | Power (pilot) | 9 [A9] | mW | 0 | Chip on WL-02 at 50 MHz | REQ-PWR-001 |
| SRAM | Power (pilot) | 5 [A9] | mW | 0 | Chip on WL-02 at 50 MHz | REQ-PWR-001, REQ-MEM-001 |
| IO pads | Power (pilot) | 8 [A9] | mW | 0 | Chip on WL-02 at 50 MHz | REQ-PWR-001, REQ-IF-006 |

### Pads (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pad ring | Pads (pilot) | 48 [A10] | pads | 0 | — | REQ-IF-006, REQ-PKG-001 |
| Power and ground | Pads (pilot) | 16 [A10] | pads | 0 | Pad ring | REQ-IF-006 |
| JTAG | Pads (pilot) | 5 [A10] | pads | 0 | Pad ring | REQ-IF-006, REQ-DBG-001 |
| UART | Pads (pilot) | 2 [A10] | pads | 0 | Pad ring | REQ-IF-006, REQ-IF-002 |
| GPIO | Pads (pilot) | 16 [A10] | pads | 0 | Pad ring | REQ-IF-006, REQ-IF-003 |
| Student IO | Pads (pilot) | 4 [A10] | pads | 0 | Pad ring | REQ-IF-006, REQ-IF-005 |
| Clock and reset | Pads (pilot) | 2 [A10] | pads | 0 | Pad ring | REQ-IF-006, REQ-CLK-002 |
| Control | Pads (pilot) | 3 [A10] | pads | 0 | Pad ring | REQ-IF-006 |

## 3. Production budgets

None: no production chip (see "How to read this budget").

## 4. Roll-up summary

Pasted from `budget_rollup.py --srs docs/requirements/srs.md`:

```text
PPA budget roll-up: docs/requirements/ppa-budget.md
Area (pilot) [mm²]
  ✓ Die: allocated 1.96 of 1.96 available (budget 2, margin 0.04), headroom 0
  ✓ Core area: allocated 0.95 of 0.972 available (budget 1.08, margin 0.108), headroom 0.022
Power (pilot) [mW]
  ✓ Chip on WL-02 at 50 MHz: allocated 22 of 22.5 available (budget 25, margin 2.5), headroom 0.5
Pads (pilot) [pads]
  ✓ Pad ring: allocated 48 of 48 available (budget 48, margin 0), headroom 0
Result: PASS (0 errors, 0 warnings)
```

Arithmetic: die 0.88 + 1.08 = 1.96 ≤ 2.0 − 2% = 1.96 mm² [A1][A2][A3]; core 0.36 + 0.19 + 0.05 + 0.03 + 0.05 + 0.27 = 0.95 ≤ 1.08 − 10% = 0.972 mm² [A3]–[A7]; power 9 + 5 + 8 = 22 ≤ 22.5 mW [A8][A9]; pads 16 + 5 + 2 + 16 + 4 + 2 + 3 = 48 ≤ 48 [A10]. The pad tree has no margin: adding any signal needs a GPIO pad (RISK-009). The student area is 0.27 of 1.08 mm², 25% [A7], exactly the REQ-AREA-002 floor.

## 5. Change log

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First budget from SRS 1.0 | none |

## Sources

- [S1] OpenHW Group, CVE2 (CV32E20) README, https://github.com/openhwgroup/cve2 (accessed 2026-12-14): 26.60 kGE small configuration.

## Assumptions

- [A1] 2.0 mm² seat limit (REQ-AREA-001).
- [A2] Margins: 2% at die level for seal ring and spacing; 10% of core area for routing and power grid; 10% on power; set by chief-architect.
- [A3] 1.4 mm die: core 1.04 mm square (1.08 mm²) inside a ring of about 80 µm wide, 180 µm deep IO cells with 180 µm corners; ring 0.88 mm² (srs.md section 4).
- [A4] SRAM at about 5 µm² per bit with periphery: 8 KiB is 0.33 mm², rounded up to 0.36 mm² for two macros' halos `[unverified]` macro data.
- [A5] Core of about 26.6 kGE [S1] at about 5 µm² per gate equivalent and 70% utilisation.
- [A6] Debug, interconnect and peripheral areas from comparable small open blocks; Low confidence.
- [A7] Student area 0.27 mm², 25% of the core area.
- [A8] Chip power cap from REQ-PWR-001.
- [A9] At 50 MHz and 1.2 V: core logic about 0.18 mW/MHz, SRAM about 0.1 mW/MHz, IO toggling at 3.3 V about 8 mW; Low confidence.
- [A10] Pad allocation from interfaces.md.
