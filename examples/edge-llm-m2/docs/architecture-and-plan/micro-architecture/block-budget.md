# Block budget: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-BLOCK-BUDGET | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Product:** edge-llm-m2 NPU: the Sky130 pilot tile on TTSKY27a (8x2, ADR-0004) and the production die (DP-02, ADR-0005)
**Inputs:** `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen at G2: the roots), `docs/architecture-and-plan/architecture/architecture-spec.md` and `design-space.md` (the blocks and DP-02, sweep RUN-3055ae71f6), `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (the sub-blocks)

> Each root repeats a row of the frozen S3 budget (same Block, Metric, Unit and Margin, a budget no larger); the children are the architecture's `BLK-` blocks. Area leaves are **cell area** (standard cells plus hard-macro outlines, without placement whitespace), so `EDGELLMM2-AP-PD-PLAN` applies the utilisation once. Production power leaves are at the module's **3.3 V supply**, the plane of REQ-PWR-001 and REQ-PWR-002: each block's share of the regulator loss is inside its leaf.

## 1. Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile | Area (pilot) | 288576 [S1] | µm² | 15% [S1] | — | REQ-AREA-002 |
| BLK-mac-array | Area (pilot) | 16516 [S1] [S2] [A1] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-NUM-008 |
| BLK-nonlinear | Area (pilot) | 37536 [S1] [S2] [A1] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-NUM-004 |
| BLK-sram | Area (pilot) | 55003 [S2] [A2] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-MEM-006 |
| BLK-dma | Area (pilot) | 4504 [S2] [A3] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-IF-006 |
| BLK-ctrl | Area (pilot) | 10885 [S2] [A3] [A4] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-DBG-002 |
| BLK-host-if | Area (pilot) | 2064 [S2] [A3] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-IF-005 |

Roll-up: 16516 + 37536 + 55003 + 4504 + 10885 + 2064 = 126508 µm² of cells against 245289.6 µm² available after the 15 % margin [S1], a headroom of 118781.6 µm² [A6]. BLK-ddr-ctrl has no pilot instance (REQ-MEM-006) and so no pilot row; its area is in section 3.

## 2. Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile | Power (pilot) | 10 [S1] | mW | 20% [S1] | — | REQ-PWR-008 |
| BLK-mac-array | Power (pilot) | 1.0 [S1] | mW | 0 | Pilot tile | REQ-PWR-008 |
| BLK-nonlinear | Power (pilot) | 1.5 [S1] | mW | 0 | Pilot tile | REQ-PWR-008 |
| BLK-sram | Power (pilot) | 1.0 [S1] | mW | 0 | Pilot tile | REQ-PWR-008 |
| BLK-dma | Power (pilot) | 0.2 [S1] [A7] | mW | 0 | Pilot tile | REQ-PWR-008 |
| BLK-ctrl | Power (pilot) | 0.2 [S1] [A7] | mW | 0 | Pilot tile | REQ-PWR-008 |
| BLK-host-if | Power (pilot) | 0.1 [S1] [A7] | mW | 0 | Pilot tile | REQ-PWR-008 |

Roll-up: 4.0 mW against 8 mW available after the 20 % margin [S1].

## 3. Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Die | Area (production) | 20 [S1] | mm² | 10% [S1] | — | REQ-AREA-001 |
| BLK-mac-array | Area (production) | 1.690 [S3] [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-PERF-001 |
| BLK-sram | Area (production) | 4.096 [S3] | mm² | 0 | Die | REQ-AREA-001, REQ-MEM-004 |
| BLK-ddr-ctrl | Area (production) | 3.0 [S1] | mm² | 0 | Die | REQ-AREA-001, REQ-IF-003 |
| BLK-host-if | Area (production) | 1.5 [S1] | mm² | 0 | Die | REQ-AREA-001, REQ-IF-001 |
| BLK-ctrl | Area (production) | 0.6 [S1] | mm² | 0 | Die | REQ-AREA-001, REQ-SEC-002 |
| BLK-nonlinear | Area (production) | 0.115 [S3] [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-NUM-004 |
| BLK-dma | Area (production) | 0.1 [S1] [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-MEM-003 |

Roll-up: the blocks take 11.101 mm² of cells and macro outlines against the 18 mm² available after the 10 % margin [S1] [S3]; the 3.0 mm² of IO ring and PLLs [S1] belong to no block. The PD plan places them on a 16.0 mm² die at 72 % utilisation (`EDGELLMM2-AP-PD-PLAN`); the engine's die-area estimate for DP-02 is 15.33 mm² (RUN-3055ae71f6, KPI-10).

## 4. Power (production), maximum

The maximum-power root of the S3 budget, split over the blocks at the highest-power phase of every modelled workload: WL-02 prefill at the W4A8 rate with leakage at the 105 °C junction, 4.003 W at the supply (RUN-3055ae71f6, KPI-09). Each leaf is the block's modelled share [A9] rounded up to a budget.

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Module | Power (production) | 5000 [S1] | mW | 10% [S1] | — | REQ-PWR-001, REQ-PWR-007 |
| BLK-mac-array | Power (production) | 2500 [A9] | mW | 0 | Module | REQ-PWR-001, REQ-PERF-002 |
| BLK-sram | Power (production) | 900 [A9] | mW | 0 | Module | REQ-PWR-001, REQ-MEM-004 |
| BLK-nonlinear | Power (production) | 50 [A9] | mW | 0 | Module | REQ-PWR-001, REQ-NUM-004 |
| BLK-dma | Power (production) | 50 [A9] | mW | 0 | Module | REQ-PWR-001, REQ-MEM-003 |
| BLK-ddr-ctrl | Power (production) | 300 [A9] | mW | 0 | Module | REQ-PWR-001, REQ-IF-003 |
| BLK-host-if | Power (production) | 350 [A9] | mW | 0 | Module | REQ-PWR-001, REQ-IF-001 |
| BLK-ctrl | Power (production) | 150 [A9] | mW | 0 | Module | REQ-PWR-001, REQ-REL-002 |

Roll-up: 4300 mW of leaves against 4500 mW available after the 10 % margin [S1]; the modelled phase draws 4003 mW (RUN-3055ae71f6). The BLK-ddr-ctrl leaf includes the LPDDR4X devices it drives, at the modest DRAM traffic of prefill.

## 5. Decode power (production)

The decode root of the S3 budget, split over the blocks for WL-01 decode at the 8 tokens/s of SPEC-051 with leakage at 105 °C: 1.918 W at the supply (RUN-3055ae71f6, KPI-08). Here the DRAM stream dominates [A10].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Module on WL-01 | Decode power (production) | 3000 [S1] | mW | 10% [S1] | — | REQ-PWR-002 |
| BLK-mac-array | Decode power (production) | 250 [A10] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| BLK-sram | Decode power (production) | 300 [A10] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| BLK-nonlinear | Decode power (production) | 25 [A10] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| BLK-dma | Decode power (production) | 25 [A10] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| BLK-ddr-ctrl | Decode power (production) | 1100 [A10] | mW | 0 | Module on WL-01 | REQ-PWR-002, REQ-MEM-003 |
| BLK-host-if | Decode power (production) | 350 [A10] | mW | 0 | Module on WL-01 | REQ-PWR-002 |
| BLK-ctrl | Decode power (production) | 150 [A10] | mW | 0 | Module on WL-01 | REQ-PWR-002 |

Roll-up: 2200 mW of leaves against 2700 mW available after the 10 % margin [S1]; the modelled average draws 1918 mW (RUN-3055ae71f6).

## 6. Roll-up check

Output of `budget_rollup.py` on this file (2026-12-17):

```text
PPA budget roll-up: docs/architecture-and-plan/micro-architecture/block-budget.md
Area (pilot) [µm²]
  ✓ Pilot tile: allocated 126508 of 245289.6 available (budget 288576, margin 43286.4), headroom 118781.6
Power (pilot) [mW]
  ✓ Pilot tile: allocated 4 of 8 available (budget 10, margin 2), headroom 4
Area (production) [mm²]
  ✓ Die: allocated 11.101 of 18 available (budget 20, margin 2), headroom 6.899
Power (production) [mW]
  ✓ Module: allocated 4300 of 4500 available (budget 5000, margin 500), headroom 200
Decode power (production) [mW]
  ✓ Module on WL-01: allocated 2200 of 2700 available (budget 3000, margin 300), headroom 500
Result: PASS (0 errors, 0 warnings)
```

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): Area (pilot) root 288,576 µm² with 15 % margin; logic leaves as NAND2 equivalents (MAC slice 4,400, nonlinear units 9,000, control and weight stream 3,000); Power (pilot) root 10 mW with 20 % margin and leaves 1.0, 1.5, 0.5 and 1.0 mW; Area (production) root 20 mm² with 10 % margin; LPDDR4X 3.0, PCIe 1.5, control 0.6, nonlinear engines and DMA 0.3, IO ring and PLLs 3.0 mm²; Power (production) root 5,000 mW and Decode power (production) root 3,000 mW, each with 10 % margin; regulator efficiency 85 %.
- [S2] SkyWater sky130_fd_sc_hd liberty data (tt, 25 °C, 1.80 V), source pack `sky130-hd-nand2-1` (nand2_1 area 3.7536 µm²), `sky130-hd-dfxtp-1` (dfxtp_1 20.0192 µm²), `sky130-hd-sdfxtp-1` (sdfxtp_1 26.2752 µm²) and `sky130-hd-dlxtp-1` (dlxtp_1 15.0144 µm²), https://raw.githubusercontent.com/google/skywater-pdk-libs-sky130_fd_sc_hd/main/cells/, retrieved 2026-12-16.
- [S3] Project run RUN-3055ae71f6 (`perf/runs/`), DP-02 of `EDGELLMM2-AP-DESIGN-SPACE`: 5,120 MACs, 4096 KB of SRAM at 1000 µm² of macro outline per KB, a 128-lane nonlinear engine; die 15.33 mm²; WL-02 prefill 4.003 W and WL-01 decode at 8 tokens/s 1.918 W at the supply.

## Assumptions

- [A1] Logic cell area = NAND2 equivalents x 3.7536 µm² [S2]: MAC slice 4,400 → 16516 µm²; nonlinear units 10,000 → 37536 µm² (the S3 gate count of 9,000 [S1] plus about 1,000 for the UINT16 softmax's wider exponents and quotient).
- [A2] Storage: 3,072 latch bits x 15.0144 µm² = 46124 µm², 256 flip-flops x 20.0192 µm² = 5125 µm², and about 1,000 NAND2 equivalents of write decoders and read multiplexers = 3754 µm² [S2]; total 55003 µm².
- [A3] The S3 control and weight-stream group of 3,000 NAND2 equivalents [S1] split by the micro-architecture: weight-stream sequencer 1,200 (BLK-dma, 4504 µm²), command decoder with the P.MODE key and read-back multiplexer 1,400 (BLK-ctrl, 5255 µm²), pin interface 400 (1501 µm²) plus the pin-mode register and the scan test-mode multiplexer, about 150 (563 µm²): BLK-host-if 2064 µm².
- [A4] Scan overhead held in BLK-ctrl: about 900 flip-flops in the pilot (256 scratch, 192 accumulator bits, pipeline and control registers) x (26.2752 − 20.0192) µm² ≈ 5630 µm² for mux-D scan cells [S2] (`EDGELLMM2-AP-DFT-PLAN`).
- [A6] 288576 x (1 − 0.15) = 245289.6 µm²; 245289.6 − 126508 = 118781.6 µm².
- [A7] The S3 control-and-stream power leaf of 0.5 mW [S1] split in proportion to the logic: 0.2, 0.2 and 0.1 mW.
- [A8] Cell area from the design point: 5,120 MACs x 330 µm² = 1.690 mm²; 128 nonlinear lanes x 900 µm² = 0.115 mm²; DMA and scheduler 0.1 mm² of the S3 leaf of 0.3 mm² for engines and DMA [S1] (`EDGELLMM2-AP-DESIGN-SPACE`, assumptions A1, A10, A12).
- [A9] Maximum phase, WL-02 prefill (RUN-3055ae71f6) on the core rails: array operations 5,954.6 GOP x 0.2125 pJ ÷ 0.5352 s = 2.364 W, split 79 % to the MACs, accumulators and array clock (1.863 W) and 21 % to SRAM operand reads (0.501 W) [A11]; DRAM traffic 1,950 MB x 48.45 pJ ÷ 0.5352 s = 0.177 W plus 30 mW of DRAM background; static PCIe 250 mW and control core 100 mW; leakage at 105 °C 480 mW split 168 mW array, 240 mW SRAM, 10 mW each nonlinear and DMA, 20 mW control, 16 mW each DDR controller and host interface [A11]. Divided by the 0.85 regulator efficiency: array 2,389, SRAM 872, nonlinear 14, DMA 12, DDR controller with the DRAM devices 262, host interface 313, control 141 mW, together 4,003 mW.
- [A10] Decode at 8 tokens/s (RUN-3055ae71f6) on the core rails: per token 6.828 GOP x 0.2125 pJ = 1.451 mJ (array 1.143, SRAM 0.308 mJ) and 1,958 MB x 48.45 pJ = 94.87 mJ of DRAM energy; at 8 tokens/s 9.1, 2.5 and 759 mW; plus the static and leakage terms of A9. Divided by 0.85: array 208, SRAM 285, nonlinear 12, DMA 12, DDR controller with the DRAM devices 947, host interface 313, control 141 mW, together 1,918 mW.
- [A11] Split of the 0.2125 pJ per operation into 0.1675 pJ for the MAC, accumulators, array registers and clock and 0.045 pJ for SRAM operand reads, and of the hot leakage by area (SRAM half, the array a third), are the RTL designer's estimates before synthesis; the totals are the design point's.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: pilot area and power trees and the production area tree over the seven blocks |
| 0.2 | 2026-12-17 | rtl-designer | DP-02 at 5,120 MACs (RUN-3055ae71f6); production power trees for the maximum (WL-02 prefill at the W4A8 rate, 105 °C) and decode (WL-01 at 8 tokens/s) roots at the 3.3 V supply; pilot nonlinear and host-interface leaves for the UINT16 softmax and the P.MODE path; the zero-area pilot row of BLK-ddr-ctrl removed |
