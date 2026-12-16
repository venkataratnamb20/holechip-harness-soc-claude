# Block budget: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-BLOCK-BUDGET | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Product:** edge-llm-m2 NPU: the Sky130 pilot tile on TTSKY27a (8x2, ADR-0004) and the production die (DP-02, ADR-0005)
**Inputs:** `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen at G2: the roots), `docs/architecture-and-plan/architecture/architecture-spec.md` and `design-space.md` (the blocks and DP-02), `docs/architecture-and-plan/micro-architecture/microarch-spec.md` (the sub-blocks)

> Each root repeats a row of the frozen S3 budget (same Block, Metric, Budget, Unit and Margin); the children are the architecture's `BLK-` blocks. The S3 pilot leaves were placed areas (cell area divided by the placement utilisation); the S5 pilot leaves are **standard-cell area targets** for S6 synthesis, so `EDGELLMM2-AP-PD-PLAN` applies the utilisation once.

## 1. Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot tile | Area (pilot) | 288576 [S1] | µm² | 15% [S1] | — | REQ-AREA-002 |
| BLK-mac-array | Area (pilot) | 16516 [S1] [S2] [A1] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-NUM-008 |
| BLK-nonlinear | Area (pilot) | 33782 [S1] [S2] [A1] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-NUM-004 |
| BLK-sram | Area (pilot) | 55003 [S2] [A2] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-MEM-006 |
| BLK-dma | Area (pilot) | 4504 [S2] [A3] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-IF-006 |
| BLK-ctrl | Area (pilot) | 10885 [S2] [A3] [A4] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-DBG-002 |
| BLK-host-if | Area (pilot) | 1501 [S2] [A3] | µm² | 0 | Pilot tile | REQ-AREA-002, REQ-IF-005 |
| BLK-ddr-ctrl | Area (pilot) | 0 [A5] | µm² | 0 | Pilot tile | REQ-AREA-002 |

Roll-up: 16516 + 33782 + 55003 + 4504 + 10885 + 1501 + 0 = 122191 µm² of cells against 245289.6 µm² available after the 15 % margin [S1], a headroom of 123098.6 µm² [A6]. `budget_rollup.py` confirms it (section 4).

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
| BLK-mac-array | Area (production) | 1.536 [S3] | mm² | 0 | Die | REQ-AREA-001, REQ-PERF-001 |
| BLK-sram | Area (production) | 4.096 [S3] | mm² | 0 | Die | REQ-AREA-001, REQ-MEM-004 |
| BLK-ddr-ctrl | Area (production) | 3.0 [S1] | mm² | 0 | Die | REQ-AREA-001, REQ-IF-003 |
| BLK-host-if | Area (production) | 1.5 [S1] | mm² | 0 | Die | REQ-AREA-001, REQ-IF-001 |
| BLK-ctrl | Area (production) | 0.6 [S1] | mm² | 0 | Die | REQ-AREA-001, REQ-SEC-002 |
| BLK-nonlinear | Area (production) | 0.2 [S1] [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-NUM-004 |
| BLK-dma | Area (production) | 0.1 [S1] [A8] | mm² | 0 | Die | REQ-AREA-001, REQ-MEM-003 |

Roll-up: the blocks take 11.032 mm² of the 18 mm² available after the 10 % margin [S1] [S3]; the 3.0 mm² of IO ring, PLLs and spacing [S1] belong to no block and sit in the 6.968 mm² of headroom, leaving 3.968 mm², which matches DP-02's modelled 14.03 mm² die against 18 mm² (RUN-ef4038c86f).

## 4. Roll-up check

Output of `budget_rollup.py` on this file (2026-12-16):

```text
PPA budget roll-up: docs/architecture-and-plan/micro-architecture/block-budget.md
Area (pilot) [µm²]
  ✓ Pilot tile: allocated 122191 of 245289.6 available (budget 288576, margin 43286.4), headroom 123098.6
Power (pilot) [mW]
  ✓ Pilot tile: allocated 4 of 8 available (budget 10, margin 2), headroom 4
Area (production) [mm²]
  ✓ Die: allocated 11.032 of 18 available (budget 20, margin 2), headroom 6.968
Result: PASS (0 errors, 0 warnings)
```

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): Area (pilot) root 288,576 µm² with 15 % margin; logic leaves as NAND2 equivalents (MAC slice 4,400, nonlinear units 9,000, control and weight stream 3,000); Power (pilot) root 10 mW with 20 % margin and leaves 1.0, 1.5, 0.5 and 1.0 mW; Area (production) root 20 mm² with 10 % margin; LPDDR4X 3.0, PCIe 1.5, control 0.6, nonlinear engines and DMA 0.3, IO ring and PLLs 3.0 mm².
- [S2] SkyWater sky130_fd_sc_hd liberty data (tt, 25 °C, 1.80 V), source pack `sky130-hd-nand2-1` (nand2_1 area 3.7536 µm²), `sky130-hd-dfxtp-1` (dfxtp_1 20.0192 µm²), `sky130-hd-sdfxtp-1` (sdfxtp_1 26.2752 µm²) and `sky130-hd-dlxtp-1` (dlxtp_1 15.0144 µm²), https://raw.githubusercontent.com/google/skywater-pdk-libs-sky130_fd_sc_hd/main/cells/, retrieved 2026-12-16.
- [S3] Project run RUN-ef4038c86f (`perf/runs/`), DP-02 of `EDGELLMM2-AP-DESIGN-SPACE`: 6144 MACs x 250 µm² = 1.536 mm²; 4096 KB x 1000 µm² = 4.096 mm²; die 14.03 mm².

## Assumptions

- [A1] Logic cell area = NAND2 equivalents x 3.7536 µm² [S2]: MAC slice 4,400 → 16516 µm²; nonlinear units 9,000 → 33782 µm² (the S3 gate counts [S1]).
- [A2] Storage: 3,072 latch bits x 15.0144 µm² = 46124 µm², 256 flip-flops x 20.0192 µm² = 5125 µm², and about 1,000 NAND2 equivalents of write decoders and read multiplexers = 3754 µm² [S2]; total 55003 µm².
- [A3] The S3 control and weight-stream group of 3,000 NAND2 equivalents [S1] split by the micro-architecture: weight-stream sequencer 1,200 (BLK-dma, 4504 µm²), command decoder and read-back multiplexer 1,400 (BLK-ctrl, 5255 µm²), pin interface 400 (BLK-host-if, 1501 µm²).
- [A4] Scan overhead held in BLK-ctrl: about 900 flip-flops in the pilot (256 scratch, 192 accumulator bits, pipeline and control registers) x (26.2752 − 20.0192) µm² ≈ 5630 µm² for mux-D scan cells [S2] (`EDGELLMM2-AP-DFT-PLAN`).
- [A5] BLK-ddr-ctrl has no pilot instance: the pilot has no DRAM (REQ-MEM-006).
- [A6] 288576 x (1 − 0.15) = 245289.6 µm²; 245289.6 − 122191 = 123098.6 µm².
- [A7] The S3 control-and-stream power leaf of 0.5 mW [S1] split in proportion to the logic: 0.2, 0.2 and 0.1 mW.
- [A8] The S3 leaf of 0.3 mm² for nonlinear engines, DMA and scheduler [S1] split 0.2 and 0.1 mm².

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First block budget: pilot area and power trees and the production area tree over the seven blocks |
