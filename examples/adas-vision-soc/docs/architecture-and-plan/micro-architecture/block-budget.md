# AVS-1 block budget

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-BLOCK-BUDGET | 0.3 | Draft | 2026-12-17 | rtl-designer |

**Inputs:** `docs/product-research/requirements/ppa-budget.md` (roots, frozen at G2), ADASVISIONSOC-AP-ARCHITECTURE-SPEC (blocks), ADASVISIONSOC-AP-DESIGN-SPACE, the sweep run RUN-41d1f7d2ba and the KPI run RUN-374668d5ca at DP-06, the workload run RUN-91badfb362

Each root repeats a row of the S3 PPA budget (same Block, Metric and Unit, a budget no larger); the children are the architecture's `BLK-` blocks. Pilot and production trees are kept apart.

## 1. Area (pilot)

The pilot tile carries the 4-lane slices of three engine blocks and the pilot stream interface; every other block is production-only and has only a production area row [A1].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot design, 3x2 GF180 tiles | Area (pilot) | 326400 [S1] | µm² | 45% [S1] | — | REQ-AREA-002 |
| BLK-cnn-array | Area (pilot) | 44514 [S1] [A10] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-NUM-005 |
| BLK-cnn-safety | Area (pilot) | 45611 [S1] [A10] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-SAF-017 |
| BLK-sram | Area (pilot) | 61290 [S1] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-MEM-005, REQ-SAF-018 |
| BLK-pilot-io | Area (pilot) | 20464 [S1] [A10] | µm² | 0 | Pilot design, 3x2 GF180 tiles | REQ-AREA-002, REQ-IF-007 |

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

Cell area for the engine's blocks (the model's DP-06 constants) and the S3 die shares for the rest, the same split the design point's 20.06 mm² uses (RUN-41d1f7d2ba) [S2]; the die that holds them is estimated in ADASVISIONSOC-AP-PD-PLAN.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Production die | Area (production) | 25 [S1] | mm² | 15% [S1] | — | REQ-AREA-001 |
| BLK-cnn-array | Area (production) | 5.143 [S2] [A2] | mm² | 0 | Production die | REQ-AREA-001, REQ-PERF-005 |
| BLK-cnn-vector | Area (production) | 0.5 [S2] [A3] | mm² | 0 | Production die | REQ-AREA-001 |
| BLK-cnn-dma | Area (production) | 0.2 [S2] [A3] | mm² | 0 | Production die | REQ-AREA-001 |
| BLK-cnn-safety | Area (production) | 0.1 [S2] [A3] | mm² | 0 | Production die | REQ-AREA-001, REQ-SAF-010 |
| BLK-sram | Area (production) | 3.613 [S2] [A2] | mm² | 0 | Production die | REQ-AREA-001, REQ-MEM-002 |
| BLK-cpu | Area (production) | 1.5 [S1] | mm² | 0 | Production die | REQ-AREA-001, REQ-PERF-010 |
| BLK-safety-island | Area (production) | 0.6 [S1] | mm² | 0 | Production die | REQ-AREA-001, REQ-SAF-009 |
| BLK-isp | Area (production) | 1.53 [S1] [A11] | mm² | 0 | Production die | REQ-AREA-001, REQ-PERF-007 |
| BLK-ddr | Area (production) | 2.5 [S1] | mm² | 0 | Production die | REQ-AREA-001, REQ-MEM-001 |
| BLK-csi2 | Area (production) | 0.61 [S1] [A11] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-001 |
| BLK-security | Area (production) | 0.4 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-SEC-002 |
| BLK-sys-ctrl | Area (production) | 0.3 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001 |
| BLK-can | Area (production) | 0.1 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-002 |
| BLK-eth | Area (production) | 0.15 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-003 |
| BLK-ospi | Area (production) | 0.1 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-004 |
| BLK-periph | Area (production) | 0.15 [S1] [A4] | mm² | 0 | Production die | REQ-AREA-001, REQ-IF-005 |
| BLK-noc | Area (production) | 0.34 [S1] [A5] [A11] | mm² | 0 | Production die | REQ-AREA-001, REQ-SAF-003 |
| BLK-debug | Area (production) | 0.2 [S1] [A5] | mm² | 0 | Production die | REQ-AREA-001 |
| BLK-io-ring | Area (production) | 2.0 [S1] [A5] | mm² | 0 | Production die | REQ-AREA-001, REQ-REL-001 |
| BLK-aon-bus | Area (production) | 0.02 [A11] | mm² | 0 | Production die | REQ-AREA-001, REQ-PWR-004 |

Roll-up: 5.143 + 0.5 + 0.2 + 0.1 + 3.613 + 1.5 + 0.6 + 1.53 + 2.5 + 0.61 + 0.4 + 0.3 + 0.1 + 0.15 + 0.1 + 0.15 + 0.34 + 0.2 + 2.0 + 0.02 = 20.056 mm² [S1] [S2] ≤ 25 x (1 − 0.15) = 21.25 mm² [S1], headroom 1.194 mm²; the total equals the 20.06 mm² of DP-06 (RUN-41d1f7d2ba). The die estimate that holds these leaves is 23.4 mm² (ADASVISIONSOC-AP-PD-PLAN, RISK-021).

## 4. Power (production)

Worst case on WL-03 at 125 °C junction, fast-leakage silicon and the worst-case supply, averaged over a frame period at the 30 frames/s the requirement runs WL-03 at: the KPI definition of REQ-PWR-001 (KPI-10, RUN-374668d5ca) [S2].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SoC at worst case | Power (production) | 2500 [S1] | mW | 10% [S1] | — | REQ-PWR-001 |
| BLK-cnn-array | Power (production) | 660 [S2] [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-PERF-005 |
| BLK-cnn-vector | Power (production) | 100 [S2] [A6] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-cnn-dma | Power (production) | 35 [S2] [A6] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-cnn-safety | Power (production) | 20 [S2] [A6] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-SAF-010 |
| BLK-ddr | Power (production) | 271 [S2] [A7] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-MEM-001 |
| BLK-cpu | Power (production) | 300 [S1] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-PERF-010 |
| BLK-safety-island | Power (production) | 60 [S1] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-SAF-009 |
| BLK-isp | Power (production) | 200 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-PERF-007 |
| BLK-csi2 | Power (production) | 50 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-IF-001 |
| BLK-sram | Power (production) | 100 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-MEM-002 |
| BLK-noc | Power (production) | 50 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-security | Power (production) | 50 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001, REQ-SEC-002 |
| BLK-sys-ctrl | Power (production) | 28 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-aon-bus | Power (production) | 2 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-eth | Power (production) | 20 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-can | Power (production) | 10 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-ospi | Power (production) | 10 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-periph | Power (production) | 10 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-debug | Power (production) | 5 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |
| BLK-io-ring | Power (production) | 5 [S1] [A8] | mW | 0 | SoC at worst case | REQ-PWR-001 |

Roll-up: 660 + 100 + 35 + 20 + 271 + 300 + 60 + 200 + 50 + 100 + 50 + 50 + 28 + 2 + 20 + 10 + 10 + 10 + 5 + 5 = 1986 mW [S1] [S2] ≤ 2500 x (1 − 0.10) = 2250 mW [S1], headroom 264 mW; the tree equals the modelled 1.986 W of KPI-10 (RUN-374668d5ca). The CNN engine's four blocks take 815 mW, inside the S3 engine leaf of 1000 mW [S1]. While the engine runs WL-03 the SoC draws 2.583 W, for 54% of each frame period (duty cycle 0.538), and up to 2.959 W on the detection network alone, DP-06's highest phase power (RUN-41d1f7d2ba) [S2]: the PMIC and the thermal design must carry that peak; RISK-017 tracks it, and VP-051 measures the gate-level power in S9.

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
- [S2] Project file `docs/architecture-and-plan/architecture/design-space.md` (ADASVISIONSOC-AP-DESIGN-SPACE) with the sweep run RUN-41d1f7d2ba and the KPI run RUN-374668d5ca: DP-06 has 8192 MACs at 568 µm², 1952 KB at 1851 µm² per KB, 1.29 mm² of further engine parts and 10.5 mm² of S3 leaves and S5 additions, 20.06 mm² in all; 0.4675 pJ per useful operation and 25 pJ per DRAM byte at the worst-case corner, 1291 mW of static power; average WL-03 power 1.986 W at 30 frames/s, busy power 2.583 W on WL-03 with duty cycle 0.538, and 2.959 W on WL-01 alone.
- [S3] Project file `docs/architecture-and-plan/architecture/workload-analysis.md` (ADASVISIONSOC-AP-WORKLOAD-ANALYSIS), RUN-91badfb362: WL-03 moves 44.639 + 28.457 + 33.346 + 0.031 = 106.47 MB and computes 43.87 GOP per frame.

## Assumptions

- [A1] Production-only blocks occupy no pilot area and the pilot interface occupies no production area; each block has a row only in the tree where it has area.
- [A2] Production engine areas from the model's DP-06 constants [S2]: 8192 x 568 µm² = 4.653 mm² for both array copies plus the accumulator buffer (0.29 mm²) and the write-back with its tables (0.2 mm²) = 5.143 mm² for BLK-cnn-array; 1952 x 1851 µm² = 3.613 mm² for the SRAM.
- [A3] The 1.29 mm² of further engine parts in the model [S2] by block: the accumulator buffer and the write-back (0.49 mm²) in BLK-cnn-array; the vector-DSP pair 0.3 and its 96 KiB of memories 0.2 = 0.5 mm²; DMA and scheduler 0.15 plus engine control 0.05 = 0.2 mm²; comparators, monitors and self-test 0.1 mm².
- [A4] The S3 leaf "Peripherals, security and power management" (1.2 mm²) [S1] split by IP class: security 0.4, clock, reset and power control 0.3, CAN 0.1, Ethernet 0.15, octal SPI 0.1, sensor peripherals 0.15 mm².
- [A5] The S3 leaf "IO, clocking and test" (2.5 mm²) [S1] split into the pad ring 2.0, the crossbar 0.3 and the debug and test access 0.2 mm².
- [A6] Engine power at 30 frames/s [S2] [S3]: 43.87 GOP x 0.4675 pJ x 30 = 615 mW of dynamic power plus the 200 mW of leakage of both copies; dynamic split array 520, vector DSP 60, DMA 25, safety 10 mW, leakage split 140, 40, 10 and 10 mW, by their share of switching logic and area; S9 gate-level power replaces the split (VP-051).
- [A7] LPDDR4X controller and PHY: 150 mW that does not scale with traffic, the engine's traffic 106.47 MB x 25 pJ x 30 = 80 mW and the image pipeline's and CPUs' traffic 41 mW [S2] [S3]: 271 mW, inside the S3 leaf of 350 mW [S1].
- [A8] Image pipeline and CSI-2 split 200 and 50 of their S3 250 mW; SRAM and crossbar 100 and 50 of 150 mW; peripherals, security and IO split 50, 28, 2, 20, 10, 10, 10, 5 and 5 of 140 mW (security, power control, always-on bus, Ethernet, CAN, octal SPI, sensor peripherals, debug, pads) [S1]. These blocks are in the model's 1291 mW of static power [S2], so the tree sums to the model.
- [A9] CNN DMA traffic: 106.47 MB x 30 frames/s = 3.19 GB/s [S3], which replaces the S3 leaves for CNN weights (0.63 GB/s) and activation spill (2.5 GB/s) [S1]; image pipeline 0.35 + 0.5 = 0.85 GB/s [S1].
- [A10] Pilot test logic: partial scan of about 180 datapath and control flops each in the MAC lanes and in the lockstep shadow, at about 27.4 µm² per scan multiplexer (2.5 NAND2 equivalents of 10.976 µm² [S1]), about 5000 µm² each; the shared-pin JTAG TAP and test-mode multiplexing in the stream interface about 4000 µm²; the ECC buffers are not scanned (march test through the stream interface).
- [A11] The 0.1 mm² of S5 safety and always-on logic in the model's fixed area [S2], by block: image-pipeline pattern and signature checker 0.03, CSI-2 counters 0.01, crossbar ECC, parity, timeout and firewall logic 0.04, always-on bus 0.02 mm²; estimates, Low confidence.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: pilot area and power, production area, worst-case power and DRAM trees over the 20 blocks |
| 0.2 | 2026-12-16 | rtl-designer | Pilot area leaves raised by the DFT plan's partial scan and shared-pin TAP (14000 µm² [A10]); headroom 7641 µm² |
| 0.3 | 2026-12-17 | rtl-designer | Rework for DP-06 on engine version 3 (RUN-41d1f7d2ba, RUN-374668d5ca): production area leaves sum to the design point's 20.056 mm² with BLK-aon-bus and the S5 safety logic; power tree at the KPI-10 definition, 1986 mW with the busy 2.583 W and 2.959 W stated; DRAM tree from RUN-91badfb362; zero-area rows dropped |
