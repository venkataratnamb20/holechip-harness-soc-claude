# Block budget: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-BLOCK-BUDGET | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Product:** SCS-1 smart-camera vision SoC; pilot slice on TTIHP27a (IHP SG13G2), production die on the 22 nm node of ADR-0003
**Inputs:** `docs/product-research/requirements/ppa-budget.md` (roots, frozen at G2), SMARTCAMERASOC-AP-ARCHITECTURE-SPEC (blocks), SMARTCAMERASOC-AP-PERFORMANCE-MODEL (RUN-45f2714edb), SMARTCAMERASOC-AP-DESIGN-SPACE (constants, RUN-e15112b943, RUN-9ecae4f30e), SMARTCAMERASOC-AP-DFT-PLAN, ADR-0010

Each root row repeats a row of the S3 PPA budget (same Block, Metric, Budget and Unit); the children are the architecture's `BLK-` blocks. A block that is not on the pilot tile has a zero pilot area. Where a child differs from the S3 leaf it replaces, the reason is given under its table; every root still closes.

## 1. Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile (4x4) | Area (pilot) | 500960 [S1] | µm² | 50% [S1] | — | REQ-AREA-501 |
| BLK-npu-array | Area (pilot) | 72576 [S1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501, REQ-NUM-001 |
| BLK-npu-ppu | Area (pilot) | 29030 [S1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501, REQ-NUM-501 |
| BLK-npu-ctrl | Area (pilot) | 32660 [S1][A7] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501, REQ-DBG-501 |
| BLK-pilot-io | Area (pilot) | 10886 [S1][A7] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501, REQ-IF-501 |
| BLK-npu-buffer | Area (pilot) | 79674 [S1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501, REQ-MEM-501 |
| BLK-npu-vector | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-isp | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-venc | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-csi-rx | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-cpu | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-ddr | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-ddr-io | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-noc | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-periph | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-sec | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-aon | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-clkrst | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |
| BLK-dbg | Area (pilot) | 0 [A1] | µm² | 0 | Pilot tile (4x4) | REQ-AREA-501 |

Roll-up: 72576 + 29030 + 32660 + 10886 + 79674 = 224826 µm² of cells [S1][A7] ≤ 500960 × (1 − 0.50) = 250480 µm², headroom 25654 µm² [S1]. The S3 leaf "control, address generation and SPI" (43,546 µm²) is split between the sequencer (BLK-npu-ctrl) and the SPI slave and pin logic (BLK-pilot-io) [A7]. The pilot sweep models the same cell area, 0.224826 mm² at DP-07 (RUN-9ecae4f30e). The pilot's scan flops (about 4,500 µm²) come out of the headroom (SMARTCAMERASOC-AP-DFT-PLAN).

## 2. Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot slice | Power (pilot) | 25 [S1] | mW | 10% [S1] | — | REQ-PWR-501 |
| BLK-npu-array | Power (pilot) | 9 [S1] | mW | 0 | Pilot slice | REQ-PWR-501 |
| BLK-npu-buffer | Power (pilot) | 4 [S1] | mW | 0 | Pilot slice | REQ-PWR-501 |
| BLK-npu-ctrl | Power (pilot) | 6 [S1][A2] | mW | 0 | Pilot slice | REQ-PWR-501 |
| BLK-pilot-io | Power (pilot) | 2 [S1][A2] | mW | 0 | Pilot slice | REQ-PWR-501 |
| BLK-npu-ppu | Power (pilot) | 1 [A2] | mW | 0 | Pilot slice | REQ-PWR-501 |

Roll-up: 9 + 4 + 6 + 2 + 1 = 22 mW [S1][A2] ≤ 25 × (1 − 0.10) = 22.5 mW [S1]. The pilot sweep's flat-out power is 6.33 mW at DP-07 (RUN-9ecae4f30e), well inside it.

## 3. Logic size (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SCS-1 logic | Logic size (production) | 6500 [S1] | kGE | 10% [S1] | — | REQ-AREA-001 |
| BLK-npu-array | Logic size (production) | 700 [A3][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-PERF-005 |
| BLK-npu-ppu | Logic size (production) | 72 [A3][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-npu-vector | Logic size (production) | 121 [A3][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-SW-002 |
| BLK-npu-buffer | Logic size (production) | 49 [A3][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-npu-ctrl | Logic size (production) | 124 [A3][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-isp | Logic size (production) | 1553 [S1][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-PERF-006 |
| BLK-venc | Logic size (production) | 1450 [S1][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-PERF-008 |
| BLK-cpu | Logic size (production) | 626 [S1][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-PERF-015 |
| BLK-ddr | Logic size (production) | 309 [S1][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-MEM-002 |
| BLK-noc | Logic size (production) | 124 [A4][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-periph | Logic size (production) | 278 [A4][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-IF-008 |
| BLK-csi-rx | Logic size (production) | 62 [A4][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-IF-001 |
| BLK-clkrst | Logic size (production) | 31 [A4][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001 |
| BLK-dbg | Logic size (production) | 73 [A4][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-DBG-001 |
| BLK-sec | Logic size (production) | 206 [S1][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-SEC-002 |
| BLK-aon | Logic size (production) | 60 [S1][A8] | kGE | 0 | SCS-1 logic | REQ-AREA-001, REQ-MEM-005 |

Roll-up: 700 + 72 + 121 + 49 + 124 + 1553 + 1450 + 626 + 309 + 124 + 278 + 62 + 31 + 73 + 206 + 60 = 5838 kGE [S1][A3][A4][A8] ≤ 6500 × (1 − 0.10) = 5850 kGE, headroom 12 kGE [S1].

- **What each row holds.** Functional logic plus its design-for-test logic: 5,580 kGE of functional logic, of which the NPU's five blocks re-derive to 1,020 kGE [A3]; about 167 kGE of scan muxes on every block (3 %), 48 kGE of MBIST controllers in the six blocks with SRAM, and 42 kGE of scan compression, IEEE 1687 network and test controller in BLK-dbg [A8] (SMARTCAMERASOC-AP-DFT-PLAN). The tree closes with the DFT logic in it.
- **Against the S3 leaves.** The NPU blocks hold 1,066 kGE against the S3 NPU leaf of 1,000 kGE: the PE at about 650 GE (ADR-0010) and the DFT logic. The interconnect, peripherals, CSI-2 controller, clock-reset and debug blocks hold 568 kGE against the S3 leaf of 700 kGE: the leaf was a top-down allowance, and the bottom-up list of [A4] needs 510 kGE before DFT. The 12 kGE of headroom is thin (RISK-022): a PE above about 660 GE takes it.

## 4. Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| SCS-1 package on WL-12 | Power (production) | 1000 [S1] | mW | 10% [S1] | — | REQ-PWR-001 |
| BLK-npu-array | Power (production) | 60 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-PERF-001 |
| BLK-npu-ppu | Power (production) | 10 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-npu-vector | Power (production) | 10 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-npu-buffer | Power (production) | 12 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-npu-ctrl | Power (production) | 8 [A5] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-isp | Power (production) | 120 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-PERF-006 |
| BLK-venc | Power (production) | 150 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-PERF-008 |
| BLK-cpu | Power (production) | 100 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-PERF-015 |
| BLK-ddr | Power (production) | 50 [S2] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-MEM-002 |
| BLK-ddr-io | Power (production) | 290 [S2] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-MEM-002 |
| BLK-csi-rx | Power (production) | 20 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-IF-001 |
| BLK-noc | Power (production) | 25 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-periph | Power (production) | 25 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-sec | Power (production) | 5 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-clkrst | Power (production) | 3 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-dbg | Power (production) | 2 [A6] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001 |
| BLK-aon | Power (production) | 5 [S1] | mW | 0 | SCS-1 package on WL-12 | REQ-PWR-001, REQ-MEM-005 |

Roll-up: NPU 60 + 10 + 10 + 12 + 8 = 100 mW [A5]; DRAM subsystem 50 + 290 = 340 mW [S2]; with ISP 120, encoder 150, core 100, CSI-2 20, interconnect and peripherals 25 + 25 + 5 + 3 + 2 = 60 and always-on 5 mW the total is 895 mW [S1][S2] ≤ 1000 × (1 − 0.10) = 900 mW, headroom 5 mW [S1].

- **Against the model.** KPI-05 puts the package at 0.875 W on WL-12 (RUN-45f2714edb): the same rest-of-SoC leaves, the NPU's 130.31 GOP per second at 0.5 pJ (65 mW) plus 15 mW of leakage, and the DRAM subsystem of [S2]. The budget is the model plus 20 mW of NPU reserve.
- **Against the S3 leaves.** The DRAM subsystem holds 340 mW against the S3 leaf of 280 mW: the datasheet DRAM die alone draws about 58 mW of background and 231 mW of traffic at 1,925 MB/s [S2], so the S3 leaf cannot hold it (RISK-021). The NPU holds 100 mW against its S3 leaf of 150 mW, because the model needs 80 mW. The root closes with 5 mW of headroom; at the low corner of the sensitivity run the package draws 0.9982 W (RUN-7cfc0e790f), inside the 1,000 mW requirement but not this budget's 10 % margin (RISK-014).

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): Area (pilot) root 500,960 µm² with 50 % margin and leaves 72,576 (MAC array), 29,030 (requantisation), 43,546 (control, address generation and SPI, 6 kGE at 7.2576 µm² per gate) and 79,674 µm² (SRAM macro); Power (pilot) root 25 mW with 10 % margin and leaves MAC 9, SRAM 4, control and SPI 3, clock tree 3, leakage and IO 2 mW; Logic size (production) root 6,500 kGE with 10 % margin and leaves NPU 1,000, ISP 1,500, encoder 1,400, core 600, DDR controller 300, interconnect and peripherals 700, security 200, always-on 50 kGE; Power (production) root 1,000 mW with 10 % margin and leaves NPU 150, ISP 120, encoder 150, core 100, DRAM subsystem 280, CSI-2 20, interconnect and peripherals 60, always-on 5 mW.
- [S2] Project file `docs/architecture-and-plan/architecture/design-space.md` (SMARTCAMERASOC-AP-DESIGN-SPACE), assumptions A5 and A6 from the Micron DDR3L datasheet: DRAM energy 120 pJ per byte; DRAM background about 58 mW; DDR3L PHY and controller 50 mW; WL-12 traffic 1,925 MB/s (RUN-b1f4cbaeb3). BLK-ddr-io carries the IO ring and the in-package DRAM die it drives: 58 + 1,925 x 0.12 = 289 mW, rounded to 290 mW.

## Assumptions

- [A1] Blocks that exist only on the production die have no cells on the pilot tile.
- [A2] Pilot control and IO power: of the S3 leaves [S1], control and SPI 3 mW split 2 mW to the sequencer and 1 mW to the SPI slave, clock tree 3 mW to BLK-npu-ctrl, leakage and IO 2 mW split 1 mW leakage to BLK-npu-ctrl and 1 mW pad switching to BLK-pilot-io (BLK-npu-ctrl 6 mW, BLK-pilot-io 2 mW); 1 mW for the requantisation datapath, which the S3 tree had no leaf for.
- [A3] NPU functional logic, re-derived with ADR-0010: 1,024 PEs at about 650 GE (665.6 kGE) plus 32 INT32 accumulator lanes at about 450 GE (14.4 kGE), 680 kGE for the array; 16 requantisation and table lanes at about 4.4 kGE, 70 kGE; vector unit 110 kGE (SMARTCAMERASOC-AP-DESIGN-SPACE A11); buffer bank logic 40 kGE (SRAM macros are excluded from REQ-AREA-001); command processor and DMA 120 kGE; 1,020 kGE in all. At 0.25 µm² per GE and 70 % utilisation, 650 GE is 232 µm² per PE, the 230 µm² per MAC of the area model (RUN-e15112b943).
- [A4] Bottom-up interconnect and peripherals, rtl-designer estimates: crossbar with six manager ports, width converters and bridges 120 kGE; peripherals 270 kGE (Ethernet MAC 40, USB 2.0 controller 60, SDIO and SD hosts 50, quad SPI 15, I2S and PDM 20, low-speed controllers and GPIO 45, peripheral DMA 40); CSI-2 controller 60 kGE (the D-PHY is excluded); clock-reset logic 30 and debug 30 kGE; 510 kGE in all.
- [A5] NPU power split of the 100 mW in proportion to switching activity at the WL-12 load: array 60, PPU 10, vector unit 10, buffer 12, control and DMA 8 mW.
- [A6] Split of the 60 mW interconnect and peripherals leaf: crossbar 25, peripherals 25, security 5, clock-reset 3 and debug 2 mW.
- [A7] Pilot control split: of the S3 leaf's 6 kGE, about 1.5 kGE for BLK-pilot-io (SPI shift register and frame decoder, the byte handshake, the pin synchronisers, the reset synchroniser and the scan-entry latch) and 4.5 kGE for the sequencer, at 7.2576 µm² per gate [S1]: 10,886 and 32,660 µm².
- [A8] Design-for-test logic, dft-engineer estimates: scan muxes add 3 % to every block (flops are about 20 % of the gates and a scan mux adds about 15 % to a flop), rounded per block; an MBIST controller of about 8 kGE in each of BLK-npu-buffer, BLK-npu-vector, BLK-isp, BLK-venc, BLK-cpu and BLK-aon; scan compression, the IEEE 1687 network and the test controller, about 42 kGE, in BLK-dbg. Low confidence until S6 synthesis.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: four trees tied to the S3 roots, an area row for every block |
| 0.2 | 2026-12-17 | rtl-designer | Review round 2: production logic tree re-derived with the 650 GE PE of ADR-0010 and bottom-up interconnect and peripherals, DFT logic inside every leaf, 5,838 of 5,850 kGE; power tree from the model (NPU 100 mW, DRAM subsystem 340 mW from the datasheet, RISK-021); BLK-pilot-io and BLK-ddr-io rows; current runs cited |
