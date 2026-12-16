# AVS-1 block budget

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-BLOCK-BUDGET | 0.2 | Draft | 2026-12-16 | rtl-designer |

**Inputs:** `docs/product-research/requirements/ppa-budget.md` (roots, frozen at G2), ADASVISIONSOC-AP-ARCHITECTURE-SPEC (blocks), ADASVISIONSOC-AP-DESIGN-SPACE and the KPI run RUN-6632c68df2 (production area and power model)

Each root repeats a row of the S3 PPA budget (same Block, Metric and Unit, a budget no larger); the children are the architecture's `BLK-` blocks. Pilot and production trees are kept apart.

## 1. Area (pilot)

The pilot tile carries the 4-lane slices of three engine blocks and the pilot stream interface; every other block is production-only and has no pilot area [A1].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot design, 3x2 GF180 tiles | Area (pilot) | 326400 [S1] | µm² | 45% [S1] | — | REQ-AREA-002 |
| BLK-cnn-array | Area (pilot) | 44514 [S1] [A10] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-NUM-005 |
| BLK-cnn-safety | Area (pilot) | 45611 [S1] [A10] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-SAF-017 |
| BLK-sram | Area (pilot) | 61290 [S1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-MEM-005, REQ-SAF-018 |
| BLK-pilot-io | Area (pilot) | 20464 [S1] [A10] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-IF-007 |
| BLK-cnn-vector | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-cnn-dma | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-noc | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-ddr | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-isp | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-csi2 | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-cpu | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-safety-island | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-can | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-eth | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-ospi | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-periph | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-security | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-sys-ctrl | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-debug | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |
| BLK-io-ring | Area (pilot) | 0 [A1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002 |

Roll-up: 44514 + 45611 + 61290 + 20464 = 171879 µm² [S1] [A10] ≤ 326400 x (1 − 0.45) = 179520 µm² [S1], headroom 7641 µm². The S3 leaves (39514, 40611, 61290 and 16464 µm²) grew by the test logic of ADASVISIONSOC-AP-DFT-PLAN [A10].

## 2. Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile active | Power (pilot) | 20 [S1] | mW | 15% [S1] | — | REQ-PWR-005 |
| BLK-cnn-array | Power (pilot) | 6 [S1] | mW | 0 | Pilot tile active | REQ-PWR-005 |
| BLK-cnn-safety | Power (pilot) | 6 [S1] | mW | 0 | Pilot tile active | REQ-PWR-005 |
| BLK-sram | Power (pilot) | 2.5 [S1] | mW | 0 | Pilot tile active | REQ-PWR-005 |
| BLK-pilot-io | Power (pilot) | 2.5 [S1] | mW | 0 | Pilot tile active | REQ-PWR-005 |

Roll-up: 6 + 6 + 2.5 + 2.5 = 17 mW [S1] ≤ 20 x (1 − 0.15) = 17 mW [S1]; no headroom, as in S3 (RISK-016).

## 3. Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Production die | Area (production) | 25 [S1] | mm² | 15% [S1] | — | REQ-AREA-001 |
| BLK-cnn-array | Area (production) | 5.27 [S2] [A2] | mm² | 0 | Production die | REQ-AREA-001, REQ-PERF-005 |
| BLK-cnn-vector | Area (production) | 0.35 [A3] | mm² | 0 | Production die | REQ-AREA-001 |
| BLK-cnn-dma | Area (production) | 0.15 [A3] | mm² | 0 | Production die | REQ-AREA-001 |
| BLK-cnn-safety | Area (production) | 0.1 [A3] | mm² | 0 | Production die | REQ-AREA-001, REQ-SAF-010 |
| BLK-sram | Area (production) | 3.79 [S2] [A2] | mm² | 0 | Production die | REQ-AREA-001, REQ-MEM-002 |
| BLK-cpu | Area (production) | 1.5 [S1] | mm² | 0 | Production die | REQ-AREA-001, REQ-PERF-010 |
| BLK-safety-island | Area (production) | 0.6 [S1] | mm² | 0 | Production die | REQ-AREA-001, REQ-SAF-009 |
| BLK-isp | Area (production) | 1.5 [S1] | mm² | 0 | Production die | REQ-AREA-001, REQ-PERF-007 |
| BLK-ddr | Area (production) | 2.5 [S1] | mm² | 0 | Production die | REQ-AREA-001, REQ-MEM-001 |
| BLK-csi2 | Area (production) | 0.6 [S1] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-001 |
| BLK-security | Area (production) | 0.4 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-SEC-002 |
| BLK-sys-ctrl | Area (production) | 0.3 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001 |
| BLK-can | Area (production) | 0.1 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-002 |
| BLK-eth | Area (production) | 0.15 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-003 |
| BLK-ospi | Area (production) | 0.1 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-004 |
| BLK-periph | Area (production) | 0.15 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-005 |
| BLK-noc | Area (production) | 0.3 [S1] [A5] | mm² | 0 | Production die | REQ-AREA-001 |
| BLK-debug | Area (production) | 0.2 [S1] [A5] | mm² | 0 | Production die | REQ-AREA-001 |
| BLK-io-ring | Area (production) | 2.0 [S1] [A5] | mm² | 0 | Production die | REQ-AREA-001, REQ-REL-001 |
| BLK-pilot-io | Area (production) | 0 [A1] | mm² | 0 | Production die | REQ-AREA-001 |

Roll-up: 5.27 + 0.35 + 0.15 + 0.1 + 3.79 + 1.5 + 0.6 + 1.5 + 2.5 + 0.6 + 0.4 + 0.3 + 0.1 + 0.15 + 0.1 + 0.15 + 0.3 + 0.2 + 2.0 = 20.06 mm² [S1] [S2] ≤ 25 x (1 − 0.15) = 21.25 mm² [S1], headroom 1.19 mm²; the total equals the modelled die of DP-03 (RUN-6632c68df2).

## 4. Power (production)

Worst case on WL-03 at 125 °C junction while the CNN engine runs.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SoC at worst case | Power (production) | 2500 [S1] | mW | 10% [S1] | — | REQ-PWR-001 |
| BLK-cnn-array | Power (production) | 760 [S2] [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-PERF-005 |
| BLK-cnn-vector | Power (production) | 120 [S2] [A6] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-cnn-dma | Power (production) | 60 [A6] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-cnn-safety | Power (production) | 40 [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-SAF-010 |
| BLK-ddr | Power (production) | 340 [S2] [A7] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-MEM-001 |
| BLK-cpu | Power (production) | 300 [S1] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-PERF-010 |
| BLK-safety-island | Power (production) | 60 [S1] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-SAF-009 |
| BLK-isp | Power (production) | 200 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-PERF-007 |
| BLK-csi2 | Power (production) | 50 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-IF-001 |
| BLK-sram | Power (production) | 100 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-MEM-002 |
| BLK-noc | Power (production) | 50 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-security | Power (production) | 50 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-SEC-002 |
| BLK-sys-ctrl | Power (production) | 30 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-eth | Power (production) | 20 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-can | Power (production) | 10 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-ospi | Power (production) | 10 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-periph | Power (production) | 10 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-debug | Power (production) | 5 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-io-ring | Power (production) | 5 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |

Roll-up: 760 + 120 + 60 + 40 + 340 + 300 + 60 + 200 + 50 + 100 + 50 + 50 + 30 + 20 + 10 + 10 + 10 + 5 + 5 = 2220 mW [S1] [S2] ≤ 2500 x (1 − 0.10) = 2250 mW [S1], headroom 30 mW. The CNN engine's four blocks take 980 mW, inside the S3 engine leaf of 1000 mW [S1], and the tree agrees with the modelled 2.204 W (RUN-6632c68df2).

## 5. DRAM bandwidth (production)

Average LPDDR4X traffic on WL-03 at 30 frames/s, re-split from the S3 leaves after the workload analysis found the lane head's weights (RISK-019).

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| LPDDR4X traffic on WL-03 | DRAM bandwidth (production) | 6.4 [S1] | GB/s | 15% [S1] | — | REQ-MEM-003 |
| BLK-cnn-dma | DRAM bandwidth (production) | 3.19 [S3] [A9] | GB/s | 0 | LPDDR4X traffic on WL-03 | REQ-MEM-003, REQ-PERF-001 |
| BLK-isp | DRAM bandwidth (production) | 0.85 [S1] | GB/s | 0 | LPDDR4X traffic on WL-03 | REQ-MEM-003, REQ-PERF-007 |
| BLK-cpu | DRAM bandwidth (production) | 0.8 [S1] | GB/s | 0 | LPDDR4X traffic on WL-03 | REQ-MEM-003, REQ-PERF-010 |

Roll-up: 3.19 + 0.85 + 0.8 = 4.84 GB/s [S3] ≤ 6.4 x (1 − 0.15) = 5.44 GB/s [S1], headroom 0.6 GB/s.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): roots and margins of every tree above; technology anchor GF180MCU NAND2 cell 10.976 µm²; pilot leaves 39514, 40611, 61290 and 16464 µm² and 6, 6, 2.5 and 2.5 mW; production area leaves CPUs 1.5, safety island 0.6, image pipeline 1.5, LPDDR4X 2.5, CSI-2 0.6, peripherals, security and power management 1.2, IO, clocking and test 2.5 mm²; worst-case power leaves CNN engine 1000, CPUs 300, safety island 60, image pipeline and CSI-2 250, LPDDR4X 350, SRAM and interconnect 150, peripherals, security and IO 140 mW; DRAM leaves 0.35 and 0.5 GB/s (image pipeline) and 0.8 GB/s (CPUs).
- [S2] Project file `docs/architecture-and-plan/architecture/design-space.md` (ADASVISIONSOC-AP-DESIGN-SPACE) and its runs RUN-9e0ecdda0d and RUN-6632c68df2: 1030 µm² per MAC, 1851 µm² per KB, 5120 MACs, 2048 KB, 0.374 pJ per useful operation, 2.048 TOPS sustained, WL-03 in 21.42 ms with 4.04 mJ of DRAM energy per frame.
- [S3] Project file `docs/architecture-and-plan/architecture/workload-analysis.md` (ADASVISIONSOC-AP-WORKLOAD-ANALYSIS), RUN-182a0807b9: CNN traffic per frame 44.64 + 28.46 + 33.35 + 0.03 MB.

## Assumptions

- [A1] Production-only blocks occupy no pilot area and the pilot interface occupies no production area; their zero rows exist so every block has an area row in both trees.
- [A2] Production engine areas from the model's constants: 5120 x 1030 µm² = 5.27 mm² for both array copies; 2048 x 1851 µm² = 3.79 mm² for the SRAM [S2].
- [A3] The 0.6 mm² of engine control in the model [S2] split by function: vector DSP pair 0.35, DMA and scheduler 0.15, comparators and monitors 0.1 mm².
- [A4] The S3 leaf "Peripherals, security and power management" (1.2 mm²) [S1] split by IP class: security 0.4, clock, reset and power control 0.3, CAN 0.1, Ethernet 0.15, octal SPI 0.1, sensor peripherals 0.15 mm².
- [A5] The S3 leaf "IO, clocking and test" (2.5 mm²) [S1] split into the pad ring 2.0, the crossbar 0.3 and the debug and test access 0.2 mm².
- [A6] Engine worst-case power: the model's 2.048 TOPS x 0.374 pJ = 766 mW dynamic plus 200 mW of leakage [S2]; array 690 dynamic plus 70 leakage, vector DSP 76 plus 44, DMA 60 and comparators 40.
- [A7] LPDDR4X controller and PHY: 150 mW that does not scale with traffic plus 4.04 mJ ÷ 21.42 ms = 189 mW of traffic energy [S2], rounded to 340 mW, inside the S3 leaf of 350 mW [S1].
- [A8] Image pipeline and CSI-2 split 200 and 50 of their S3 250 mW; SRAM and crossbar 100 and 50 of 150 mW; peripherals, security and IO split 50, 30, 20, 10, 10, 10, 5 and 5 of 140 mW [S1].
- [A10] Pilot test logic: partial scan of about 180 datapath and control flops each in the MAC lanes and in the lockstep shadow, at about 27.4 µm² per scan multiplexer (2.5 NAND2 equivalents of 10.976 µm² [S1]), about 5000 µm² each; the shared-pin JTAG TAP and test-mode multiplexing in the stream interface about 4000 µm²; the ECC buffers are not scanned (march test through the stream interface).
- [A9] CNN DMA traffic: (44.64 + 28.46 + 33.35 + 0.03) MB x 30 frames/s = 3.19 GB/s [S3], which replaces the S3 leaves for CNN weights (0.63 GB/s) and activation spill (2.5 GB/s) [S1]; image pipeline 0.35 + 0.5 = 0.85 GB/s [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: pilot area and power, production area, worst-case power and DRAM trees over the 20 blocks |
| 0.2 | 2026-12-16 | rtl-designer | Pilot area leaves raised by the DFT plan's partial scan and shared-pin TAP (14000 µm² [A10]); headroom 7641 µm² |
