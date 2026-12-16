# CN-4K block budget

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-BLOCK-BUDGET | 0.2 | Draft | 2026-12-16 | rtl-designer |

**Inputs:** CLIENTNPUIP-PR-PPA-BUDGET (frozen S3 roots and leaves), CLIENTNPUIP-AP-ARCHITECTURE-SPEC (Block table), CLIENTNPUIP-AP-MICROARCH-SPEC, CLIENTNPUIP-AP-PERFORMANCE-MODEL.

Each root row copies a row of the S3 PPA budget (same Block, Metric, Budget, Unit and Margin) [S1]; the leaves split it over the `BLK-` blocks. Production-only blocks have a zero pilot area and power, and the pilot-only block a zero production area and power.

## 1. Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile (4x2) | Area (pilot) | 144288 [S1] | µm² | 40% [S1] | — | REQ-AREA-002 |
| BLK-mac-array | Area (pilot) | 51000 [S1][A1] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002, REQ-PERF-012, REQ-NUM-001, REQ-NUM-002 |
| BLK-nonlinear | Area (pilot) | 13100 [S1] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002, REQ-NUM-008 |
| BLK-pilot-io | Area (pilot) | 16244 [S1][A1] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002, REQ-IF-005, REQ-IF-006, REQ-MEM-005 |
| BLK-sram | Area (pilot) | 0 [A2] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002 |
| BLK-dma | Area (pilot) | 0 [A2] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002 |
| BLK-ctrl | Area (pilot) | 0 [A2] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002 |
| BLK-pmu | Area (pilot) | 0 [A2] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002 |
| BLK-debug | Area (pilot) | 0 [A2] | µm² | 0 | Pilot tile (4x2) | REQ-AREA-002 |

Arithmetic: 51,000 + 13,100 + 16,244 = 80,344 µm² against 144,288 × (1 − 40%) = 86,572.8 µm² available, 6,228.8 µm² of headroom [S1][A1].

## 2. Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile (4x2) | Power (pilot) | 10 [S1] | mW | 2 [S1] | — | REQ-PWR-006 |
| BLK-mac-array | Power (pilot) | 3.5 [S1][A3] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006, REQ-PERF-012 |
| BLK-nonlinear | Power (pilot) | 1.0 [S1] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006, REQ-NUM-008 |
| BLK-pilot-io | Power (pilot) | 3.0 [S1][A3] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006, REQ-IF-006, REQ-CLK-002 |
| BLK-sram | Power (pilot) | 0 [A2] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006 |
| BLK-dma | Power (pilot) | 0 [A2] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006 |
| BLK-ctrl | Power (pilot) | 0 [A2] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006 |
| BLK-pmu | Power (pilot) | 0 [A2] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006 |
| BLK-debug | Power (pilot) | 0 [A2] | mW | 0 | Pilot tile (4x2) | REQ-PWR-006 |

Arithmetic: 3.5 + 1.0 + 3.0 = 7.5 mW against 10 − 2 = 8 mW available [S1][A3]; the pilot model gives 6.476 mW on the WL-13 prompt (RUN-9e399ebfb3, KPI-53).

## 3. Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core | Area (production) | 1.5 [S1] | mm² | 0.15 [S1] | — | REQ-AREA-001 |
| BLK-mac-array | Area (production) | 0.40 [S1] | mm² | 0 | CN-4K core | REQ-PERF-001, REQ-NUM-004 |
| BLK-sram | Area (production) | 0.55 [S1] | mm² | 0 | CN-4K core | REQ-MEM-001 |
| BLK-nonlinear | Area (production) | 0.10 [S1] | mm² | 0 | CN-4K core | REQ-NUM-008, REQ-NUM-009 |
| BLK-dma | Area (production) | 0.12 [S1] | mm² | 0 | CN-4K core | REQ-IF-001, REQ-MEM-003, REQ-SEC-002 |
| BLK-ctrl | Area (production) | 0.08 [S1] | mm² | 0 | CN-4K core | REQ-SEC-003 |
| BLK-debug | Area (production) | 0.03 [S1][A4] | mm² | 0 | CN-4K core | REQ-DBG-001 |
| BLK-pmu | Area (production) | 0.02 [S1][A4] | mm² | 0 | CN-4K core | REQ-PWR-005 |
| BLK-pilot-io | Area (production) | 0 [A2] | mm² | 0 | CN-4K core | REQ-AREA-001 |

Arithmetic: 0.40 + 0.55 + 0.10 + 0.12 + 0.08 + 0.03 + 0.02 = 1.30 mm² against 1.5 − 0.15 = 1.35 mm² available [S1]; DP-01 models 1.3 mm² (RUN-127ac47f23, KPI-11).

## 4. Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| CN-4K core, peak | Power (production) | 1500 [S1] | mW | 150 [S1] | — | REQ-PWR-001 |
| BLK-mac-array | Power (production) | 830 [S1][A5] | mW | 0 | CN-4K core, peak | REQ-PERF-001 |
| BLK-sram | Power (production) | 250 [S1] | mW | 0 | CN-4K core, peak | REQ-MEM-001 |
| BLK-nonlinear | Power (production) | 80 [S1] | mW | 0 | CN-4K core, peak | REQ-NUM-008, REQ-NUM-009 |
| BLK-dma | Power (production) | 120 [S1] | mW | 0 | CN-4K core, peak | REQ-MEM-003, REQ-IF-001 |
| BLK-ctrl | Power (production) | 50 [S1] | mW | 0 | CN-4K core, peak | REQ-SEC-003 |
| BLK-pmu | Power (production) | 10 [A5] | mW | 0 | CN-4K core, peak | REQ-CLK-003 |
| BLK-debug | Power (production) | 10 [A5] | mW | 0 | CN-4K core, peak | REQ-DBG-001 |
| BLK-pilot-io | Power (production) | 0 [A2] | mW | 0 | CN-4K core, peak | REQ-PWR-001 |

Arithmetic: 830 + 250 + 80 + 120 + 50 + 10 + 10 = 1350 mW against 1500 − 150 = 1350 mW available, no headroom left in the budget [S1][A5]; the model gives 0.6911 W on WL-11 at DP-01 (RUN-127ac47f23, KPI-09), so the leaves are caps, not estimates.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): Area (pilot) root 144,288 µm² with 40% margin and leaves MAC array 44,000, skew registers 3,844, requantisation 7,000, non-GEMM 13,100, control and IO 12,400 µm²; Power (pilot) root 10 mW with 2 mW margin and leaves 3.0, 1.0, 0.5, 1.5 and 1.5 mW; Area (production) root 1.5 mm² with 0.15 mm² margin and leaves 0.40, 0.55, 0.10, 0.12, 0.08 and 0.05 mm²; Power (production) root 1500 mW with 150 mW margin and leaves 800, 250, 80, 120, 50 and 50 mW.

## Assumptions

- [A1] BLK-mac-array's pilot area joins the 4x4 PEs (44,000 µm²) and the requantisation unit (7,000 µm²), which reads out the array; BLK-pilot-io joins control and IO (12,400 µm²) and the 192 skew bits (3,844 µm²) [S1].
- [A2] Zero rows: BLK-sram, BLK-dma, BLK-ctrl, BLK-pmu and BLK-debug are production-only and BLK-pilot-io is pilot-only (CLIENTNPUIP-AP-ARCHITECTURE-SPEC); every block keeps a row so G4 sees an area for each.
- [A3] The pilot's requantisation power (0.5 mW) goes with BLK-mac-array and its clock-tree power (1.5 mW) with BLK-pilot-io, which owns the clock and reset pins [S1].
- [A4] The S3 leaf "debug counters and context isolation" (0.05 mm²) is split into 0.03 mm² of counters in BLK-debug and 0.02 mm² for BLK-pmu; the context windows sit in BLK-dma's 0.12 mm² [S1].
- [A5] The S3 "clock tree and leakage" leaf (50 mW) is spread as 30 mW with the MAC array, 10 mW to BLK-pmu and 10 mW to BLK-debug [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: pilot area and power, production area and power, every root copied from CLIENTNPUIP-PR-PPA-BUDGET |
| 0.2 | 2026-12-16 | rtl-designer | Pilot power note cites the current pilot KPI run (KPI-53) |
