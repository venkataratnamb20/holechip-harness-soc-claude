# CN-4K block budget

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-BLOCK-BUDGET | 0.3 | Draft | 2026-12-17 | rtl-designer |

**Inputs:** CLIENTNPUIP-PR-PPA-BUDGET (frozen S3 roots and leaves), CLIENTNPUIP-AP-ARCHITECTURE-SPEC (Block table), CLIENTNPUIP-AP-MICROARCH-SPEC, CLIENTNPUIP-AP-DESIGN-SPACE (die-area breakdown), CLIENTNPUIP-AP-PERFORMANCE-MODEL, ADR-0007.

- **Roots.** Each root row copies a row of the S3 PPA budget (same Block, Metric, Budget, Unit and Margin) [S1].
- **Leaves.** The leaves split each root over the `BLK-` blocks that the tree concerns. Production-only blocks have no pilot rows and the pilot-only block no production rows, as the contract allows.
- **Area leaves are modelled estimates, not shares of the S3 leaves.**
  - Pilot areas come from the Sky130 gate counts of ADR-0001 and ADR-0007.
  - Production areas are the cell and macro areas of the die model of CLIENTNPUIP-AP-DESIGN-SPACE: logic with 10% for scan and clock tree, SRAM macros with banking and halo [S2].
  - The production die adds the 70% placement density of the logic [S2]; its fit is checked in CLIENTNPUIP-AP-PD-PLAN.

## 1. Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile (4x2) | Area (pilot) | 144288 [S1] | µm² | 40% [S1] | — | REQ-AREA-002 |
| BLK-mac-array | Area (pilot) | 51440 [S1][A1] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002, REQ-PERF-012, REQ-NUM-001, REQ-NUM-002 |
| BLK-nonlinear | Area (pilot) | 6694 [S1][A1] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002, REQ-NUM-008 |
| BLK-pilot-io | Area (pilot) | 16244 [S1][A1] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002, REQ-IF-005, REQ-IF-006, REQ-MEM-005 |

Arithmetic: 51,440 + 6,694 + 16,244 = 74,378 µm² against 144,288 × (1 − 40%) = 86,572.8 µm² available, 12,194.8 µm² of headroom [S1][A1]. The pilot model gives 0.07438 mm² of cells for DP-51 (RUN-1f1006e717, KPI-52 at 14.09% margin).

## 2. Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile (4x2) | Power (pilot) | 10 [S1] | mW | 2 [S1] | — | REQ-PWR-006 |
| BLK-mac-array | Power (pilot) | 3.5 [S1][A3] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006, REQ-PERF-012 |
| BLK-nonlinear | Power (pilot) | 1.0 [S1] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006, REQ-NUM-008 |
| BLK-pilot-io | Power (pilot) | 3.0 [S1][A3] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006, REQ-IF-006, REQ-CLK-002 |

Arithmetic: 3.5 + 1.0 + 3.0 = 7.5 mW against 10 − 2 = 8 mW available [S1][A3]. The pilot model gives 6.476 mW on the WL-13 prompt (RUN-694b72f96f, KPI-53).

## 3. Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core | Area (production) | 1.5 [S1] | mm² | 0.15 [S1] | — | REQ-AREA-001 |
| BLK-mac-array | Area (production) | 0.3485 [S2][A4] | mm² | 0 | CN-4K core | REQ-PERF-001, REQ-NUM-004 |
| BLK-sram | Area (production) | 0.6308 [S2][A4] | mm² | 0 | CN-4K core | REQ-MEM-001 |
| BLK-ret-sram | Area (production) | 0.0203 [S2][A4] | mm² | 0 | CN-4K core | REQ-MEM-001, REQ-PWR-004 |
| BLK-nonlinear | Area (production) | 0.0637 [S2][A4] | mm² | 0 | CN-4K core | REQ-NUM-008, REQ-NUM-009 |
| BLK-dma | Area (production) | 0.0088 [S2][A4] | mm² | 0 | CN-4K core | REQ-IF-001, REQ-MEM-003, REQ-SEC-002 |
| BLK-ctrl | Area (production) | 0.0022 [S2][A4] | mm² | 0 | CN-4K core | REQ-SEC-003 |
| BLK-pmu | Area (production) | 0.0003 [S2][A4] | mm² | 0 | CN-4K core | REQ-PWR-005 |
| BLK-debug | Area (production) | 0.0003 [S2][A4] | mm² | 0 | CN-4K core | REQ-DBG-001 |

Arithmetic:

- The leaves sum to 0.3485 + 0.6308 + 0.0203 + 0.0637 + 0.0088 + 0.0022 + 0.0003 + 0.0003 = 1.0749 mm² of cells and macros, against 1.5 − 0.15 = 1.35 mm² available [S1][S2].
- The modelled die with placement is 1.239 mm² (RUN-08a454b4ed, KPI-11 at 17.39% margin).
- Version 0.2 split the S3 leaves instead (0.40 mm² for the array, 0.55 mm² for the SRAM), which the review found circular.

## 4. Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core, peak | Power (production) | 1500 [S1] | mW | 150 [S1] | — | REQ-PWR-001 |
| BLK-mac-array | Power (production) | 825 [S1][A5] | mW | 0 | CN-4K core, peak | REQ-PERF-001 |
| BLK-sram | Power (production) | 250 [S1] | mW | 0 | CN-4K core, peak | REQ-MEM-001 |
| BLK-ret-sram | Power (production) | 5 [A5] | mW | 0 | CN-4K core, peak | REQ-MEM-001 |
| BLK-nonlinear | Power (production) | 80 [S1] | mW | 0 | CN-4K core, peak | REQ-NUM-008, REQ-NUM-009 |
| BLK-dma | Power (production) | 120 [S1] | mW | 0 | CN-4K core, peak | REQ-MEM-003, REQ-IF-001 |
| BLK-ctrl | Power (production) | 50 [S1] | mW | 0 | CN-4K core, peak | REQ-SEC-003 |
| BLK-pmu | Power (production) | 10 [A5] | mW | 0 | CN-4K core, peak | REQ-CLK-003 |
| BLK-debug | Power (production) | 10 [A5] | mW | 0 | CN-4K core, peak | REQ-DBG-001 |

Arithmetic: 825 + 250 + 5 + 80 + 120 + 50 + 10 + 10 = 1350 mW against 1500 − 150 = 1350 mW available [S1][A5]. The leaves are caps, not estimates: the model gives 1.195 W on WL-11 at full activity (RUN-ff56ea4679, KPI-09 at 20.35% margin), below the 1.35 W the leaves allow.

## 5. Idle power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core, D0-idle | Idle power (production) | 20 [S1] | mW | 2 [S1] | — | REQ-PWR-003 |
| BLK-sram | Idle power (production) | 9.7 [S1][A6] | mW | 0 | CN-4K core, D0-idle | REQ-MEM-001 |
| BLK-ret-sram | Idle power (production) | 0.3 [S1][A6] | mW | 0 | CN-4K core, D0-idle | REQ-MEM-001 |
| BLK-mac-array | Idle power (production) | 4.0 [S1][A6] | mW | 0 | CN-4K core, D0-idle | REQ-CLK-003 |
| BLK-nonlinear | Idle power (production) | 0.83 [S1][A6] | mW | 0 | CN-4K core, D0-idle | REQ-CLK-003 |
| BLK-dma | Idle power (production) | 0.12 [S1][A6] | mW | 0 | CN-4K core, D0-idle | REQ-CLK-003 |
| BLK-ctrl | Idle power (production) | 0.03 [S1][A6] | mW | 0 | CN-4K core, D0-idle | REQ-CLK-003 |
| BLK-debug | Idle power (production) | 0.02 [S1][A6] | mW | 0 | CN-4K core, D0-idle | REQ-CLK-003 |
| BLK-pmu | Idle power (production) | 2 [S1] | mW | 0 | CN-4K core, D0-idle | REQ-IF-004 |

Arithmetic: 9.7 + 0.3 + 4.0 + 0.83 + 0.12 + 0.03 + 0.02 + 2 = 17.0 mW against 20 − 2 = 18 mW available [S1][A6].

## 6. Retention power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core, Retention | Retention power (production) | 0.5 [S1] | mW | 0.1 [S1] | — | REQ-PWR-004 |
| BLK-ret-sram | Retention power (production) | 0.3 [S1] | mW | 0 | CN-4K core, Retention | REQ-PWR-004 |
| BLK-pmu | Retention power (production) | 0.1 [S1] | mW | 0 | CN-4K core, Retention | REQ-IF-004 |

Arithmetic: 0.3 + 0.1 = 0.4 mW against 0.5 − 0.1 = 0.4 mW available [S1]. Only PD_RET and PD_AON are powered in Retention (CLIENTNPUIP-AP-POWER-INTENT), and these are exactly their two blocks.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET):
  - Area (pilot) root 144,288 µm² with 40% margin, and leaves MAC array 44,000, skew registers 3,844, requantisation 7,000, non-GEMM 13,100, control and IO 12,400 µm².
  - Power (pilot) root 10 mW with 2 mW margin, and leaves 3.0, 1.0, 0.5, 1.5 and 1.5 mW.
  - Area (production) root 1.5 mm² with 0.15 mm² margin.
  - Power (production) root 1500 mW with 150 mW margin, and leaves 800, 250, 80, 120, 50 and 50 mW.
  - Idle power (production) root 20 mW with 2 mW margin, and leaves for SRAM leakage 10, logic leakage 5 and always-on control 2 mW.
  - Retention power (production) root 0.5 mW with 0.1 mW margin, and leaves for the retained 64 KiB 0.3 and the always-on wake logic 0.1 mW.
- [S2] Project file `docs/architecture-and-plan/architecture/design-space.md` (CLIENTNPUIP-AP-DESIGN-SPACE), section 1.1 and assumptions A1 to A4:
  - processing elements 0.2854 mm², read-out 0.0224 mm², accumulator SRAM 0.0407 mm²;
  - 317.93 µm² per KiB of banked SRAM with halo;
  - non-GEMM 2.0 M, DMA 275,000, control 70,000, PMU and debug 10,000 each NAND2-eq, at 0.028944 µm² per NAND2-eq with 10% for scan and clock tree.

## Assumptions

- [A1] Pilot leaves:
  - BLK-mac-array joins the 16 PEs (44,000 µm²), the requantisation unit (7,000 µm²) and the multiplexers and control flip-flops that share its multiplier (440.4 µm², ADR-0007): 51,440 µm².
  - BLK-nonlinear is the reduced unit (13,100 µm²) without its own 16 x 16 multiplier (6,406.1 µm², ADR-0007): 6,694 µm².
  - BLK-pilot-io joins control and IO (12,400 µm²) and the 192 skew bits (3,844 µm²) [S1].
- [A2] Production-only blocks (BLK-sram, BLK-ret-sram, BLK-dma, BLK-ctrl, BLK-pmu, BLK-debug) have no pilot rows, and the pilot-only BLK-pilot-io has no production rows; every block has an area row in one scope (CLIENTNPUIP-AP-ARCHITECTURE-SPEC).
- [A3] The pilot's requantisation power (0.5 mW) goes with BLK-mac-array, and its clock-tree power (1.5 mW) with BLK-pilot-io, which owns the clock and reset pins [S1].
- [A4] Production leaves from the die model [S2]:
  - BLK-mac-array = 0.2854 + 0.0224 + 0.0407 = 0.3485 mm²;
  - BLK-sram = 1984 KiB × 317.93 µm² = 0.6308 mm²;
  - BLK-ret-sram = 64 KiB × 317.93 µm² = 0.0203 mm²;
  - BLK-nonlinear = 2.0 M × 0.028944 µm² × 1.1 = 0.0637 mm², and likewise 0.0088 mm² for BLK-dma, 0.0022 mm² for BLK-ctrl, and 0.0003 mm² each for BLK-pmu and BLK-debug.
- [A5] Peak power:
  - The S3 "clock tree and leakage" leaf (50 mW) is spread as 30 mW with the MAC array, 10 mW to BLK-pmu and 10 mW to BLK-debug.
  - 5 mW of the MAC array's share goes to BLK-ret-sram's fetch traffic at the fabric clock [S1].
- [A6] Idle power:
  - The SRAM leakage leaf (10 mW) splits by capacity: 1984 and 64 of 2048 KiB give 9.7 and 0.3 mW.
  - The logic leakage leaf (5 mW) splits by logic cell area: the array 0.3078, non-GEMM 0.0637, DMA 0.0088, control 0.0022 and debug 0.0003 mm², rounded so the shares sum to 5 mW [S1][S2].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: pilot area and power, production area and power, every root copied from CLIENTNPUIP-PR-PPA-BUDGET |
| 0.2 | 2026-12-16 | rtl-designer | Pilot power note cites the current pilot KPI run (KPI-53) |
| 0.3 | 2026-12-17 | rtl-designer | Rework after the independent review: production area leaves from the sourced die model instead of the S3 leaves; BLK-ret-sram rows; pilot leaves after the shared multiplier of ADR-0007; idle and retention power trees carried down to the blocks; zero rows dropped; runs re-cited (RUN-1f1006e717, RUN-694b72f96f, RUN-08a454b4ed, RUN-ff56ea4679) |
