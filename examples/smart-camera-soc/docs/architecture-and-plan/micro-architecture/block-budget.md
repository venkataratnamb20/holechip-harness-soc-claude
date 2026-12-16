# Block budget: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-BLOCK-BUDGET | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Product:** SCS-1 smart-camera vision SoC; pilot slice on TTIHP27a (IHP SG13G2), production die on the 22 nm node of ADR-0003
**Inputs:** `docs/product-research/requirements/ppa-budget.md` (roots, frozen at G2), `docs/architecture-and-plan/architecture/architecture-spec.md` (blocks, frozen at G3), SMARTCAMERASOC-AP-PERFORMANCE-MODEL

Each root row repeats a row of the S3 PPA budget (same Block, Metric, Budget and Unit); the children are the architecture's `BLK-` blocks. A block that is not on the pilot tile has a zero pilot budget.

## 1. Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile (4x4) | Area (pilot) | 500960 [S1] | µm² | 50% [S1] | — | REQ-AREA-501 |
| BLK-npu-array | Area (pilot) | 72576 [S1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501, REQ-NUM-001 |
| BLK-npu-ppu | Area (pilot) | 29030 [S1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501, REQ-NUM-501 |
| BLK-npu-ctrl | Area (pilot) | 43546 [S1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501, REQ-IF-501 |
| BLK-npu-buffer | Area (pilot) | 79674 [S1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501, REQ-MEM-501 |
| BLK-npu-vector | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-isp | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-venc | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-csi-rx | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-cpu | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-ddr | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-noc | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-periph | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-sec | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-aon | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-clkrst | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-dbg | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |

Roll-up: 72576 + 29030 + 43546 + 79674 = 224826 µm² of cells [S1] ≤ 500960 × (1 − 0.50) = 250480 µm², headroom 25654 µm² [S1]. The pilot sweep models the same cell area, 0.2248 mm² at DP-07 (RUN-f6f7d31e92).

## 2. Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot slice | Power (pilot) | 25 [S1] | mW | 10% [S1] | — | REQ-PWR-501 |
| BLK-npu-array | Power (pilot) | 9 [S1] | mW | 0 | Pilot slice | REQ-PWR-501 |
| BLK-npu-buffer | Power (pilot) | 4 [S1] | mW | 0 | Pilot slice | REQ-PWR-501 |
| BLK-npu-ctrl | Power (pilot) | 8 [S1][A2] | mW | 0 | Pilot slice | REQ-PWR-501 |
| BLK-npu-ppu | Power (pilot) | 1 [A2] | mW | 0 | Pilot slice | REQ-PWR-501 |

Roll-up: 9 + 4 + 8 + 1 = 22 mW [S1][A2] ≤ 25 × (1 − 0.10) = 22.5 mW [S1]. The pilot sweep's flat-out power is 6.33 mW at DP-07 (RUN-f6f7d31e92), well inside it.

## 3. Logic size (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SCS-1 logic | Logic size (production) | 6500 [S1] | kGE | 10% [S1] | — | REQ-AREA-001 |
| BLK-npu-array | Logic size (production) | 520 [A3] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-PERF-005 |
| BLK-npu-ppu | Logic size (production) | 120 [A3] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-npu-vector | Logic size (production) | 200 [A3] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-SW-002 |
| BLK-npu-buffer | Logic size (production) | 40 [A3] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-npu-ctrl | Logic size (production) | 120 [A3] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-isp | Logic size (production) | 1500 [S1] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-PERF-006 |
| BLK-venc | Logic size (production) | 1400 [S1] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-PERF-008 |
| BLK-cpu | Logic size (production) | 600 [S1] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-PERF-015 |
| BLK-ddr | Logic size (production) | 300 [S1] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-MEM-002 |
| BLK-noc | Logic size (production) | 200 [A4] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-periph | Logic size (production) | 380 [A4] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-IF-008 |
| BLK-csi-rx | Logic size (production) | 60 [A4] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-IF-001 |
| BLK-clkrst | Logic size (production) | 30 [A4] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-dbg | Logic size (production) | 30 [A4] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-sec | Logic size (production) | 200 [S1] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-SEC-002 |
| BLK-aon | Logic size (production) | 50 [S1] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-MEM-005 |

Roll-up: the five NPU blocks take 520 + 120 + 200 + 40 + 120 = 1000 kGE, the S3 NPU leaf [S1][A3]; the interconnect, peripherals, CSI-2 controller, clock-reset and debug take 200 + 380 + 60 + 30 + 30 = 700 kGE, the S3 "interconnect and peripherals" leaf [S1][A4]; with the ISP 1500, encoder 1400, core 600, DDR controller 300, security 200 and always-on 50 kGE the total is 5750 kGE [S1] ≤ 6500 × (1 − 0.10) = 5850 kGE, headroom 100 kGE [S1].

## 4. Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SCS-1 package on WL-12 | Power (production) | 1000 [S1] | mW | 10% [S1] | — | REQ-PWR-001 |
| BLK-npu-array | Power (production) | 90 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-PERF-001 |
| BLK-npu-ppu | Power (production) | 15 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-npu-vector | Power (production) | 20 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-npu-buffer | Power (production) | 15 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-npu-ctrl | Power (production) | 10 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-isp | Power (production) | 120 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-PERF-006 |
| BLK-venc | Power (production) | 150 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-PERF-008 |
| BLK-cpu | Power (production) | 100 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-PERF-015 |
| BLK-ddr | Power (production) | 280 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-MEM-002 |
| BLK-csi-rx | Power (production) | 20 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-IF-001 |
| BLK-noc | Power (production) | 25 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-periph | Power (production) | 25 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-sec | Power (production) | 5 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-clkrst | Power (production) | 3 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-dbg | Power (production) | 2 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-aon | Power (production) | 5 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-MEM-005 |

Roll-up: NPU 90 + 15 + 20 + 15 + 10 = 150 mW, the S3 NPU leaf [S1][A5]; interconnect and peripherals 25 + 25 + 5 + 3 + 2 = 60 mW, the S3 leaf [S1][A6]; with ISP 120, encoder 150, core 100, DRAM subsystem 280, CSI-2 20 and always-on 5 mW the total is 885 mW [S1] ≤ 1000 × (1 − 0.10) = 900 mW, headroom 15 mW [S1]. The S4 model puts the NPU's own WL-12 share at 130 GOP x 0.5 pJ = 65 mW plus 15 mW of leakage, 80 mW against the 150 mW the NPU blocks hold (SMARTCAMERASOC-AP-PERFORMANCE-MODEL, RUN-5b71f68740).

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): Area (pilot) root 500,960 µm² with 50 % margin and leaves 72,576 (MAC array), 29,030 (requantisation), 43,546 (control, address generation and SPI) and 79,674 µm² (SRAM macro); Power (pilot) root 25 mW with 10 % margin and leaves MAC 9, SRAM 4, control and SPI 3, clock tree 3, leakage and IO 2 mW; Logic size (production) root 6,500 kGE with 10 % margin and leaves NPU 1,000, ISP 1,500, encoder 1,400, core 600, DDR controller 300, interconnect and peripherals 700, security 200, always-on 50 kGE; Power (production) root 1,000 mW with 10 % margin and leaves NPU 150, ISP 120, encoder 150, core 100, DRAM subsystem 280, CSI-2 20, interconnect and peripherals 60, always-on 5 mW.

## Assumptions

- [A1] Blocks that exist only on the production die have no cells on the pilot tile.
- [A2] Pilot control block: control and SPI 3 mW, clock tree 3 mW and leakage and IO 2 mW of the S3 leaves [S1] gathered in BLK-npu-ctrl (8 mW); 1 mW for the requantisation datapath, which the S3 tree had no leaf for.
- [A3] NPU split of the 1,000 kGE leaf: 1,024 INT8 MACs at about 500 gate equivalents each with their 32-bit accumulators (520 kGE); post-processing tables, requantisation and pooling 120 kGE; vector unit 200 kGE; buffer bank logic 40 kGE (SRAM macros are excluded from REQ-AREA-001); command processor and DMA 120 kGE.
- [A4] Split of the 700 kGE interconnect and peripherals leaf: crossbar and bridges 200, peripherals 380, CSI-2 controller 60 (the D-PHY is excluded), clock-reset logic 30 and debug 30 kGE.
- [A5] NPU power split of the 150 mW leaf in proportion to switching activity at the WL-12 load: array 90, PPU 15, vector unit 20, buffer 15, control and DMA 10 mW.
- [A6] Split of the 60 mW interconnect and peripherals leaf: crossbar 25, peripherals 25, security 5, clock-reset 3 and debug 2 mW.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: four trees tied to the S3 roots, an area row for every block |
