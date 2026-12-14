# PPA budget: Otter open accelerator

**Product:** Otter open deep-learning accelerator and compiler stack for FPGA SoC boards
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** chief-architect

## 1. How to read this budget

- Each `Metric` value is one budget tree, `<Quantity> (<scope>)`. Children sum to at most the parent budget minus the parent margin.
- On an FPGA, area is a set of separate resources: DSP slices, LUTs and block RAM. Each gets its own tree; all are additive.
- Only the pilot (the board build) has trees. The production release is a set of parameters; every retargeted configuration produces its own tree with the same blocks, so no production numbers are fixed here (see Production budgets below).

## 2. Pilot tile budgets (PYNQ-Z1, XC7Z020)

### DSP slices (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| XC7Z020 fabric | DSP slices (pilot) | 220 [S1] | slices | 10% [A1] | — | REQ-AREA-001 |
| GEMM core, 256 MACs | DSP slices (pilot) | 128 [A2] | slices | 0 | XC7Z020 fabric | REQ-AREA-001, REQ-PERF-004 |
| ALU | DSP slices (pilot) | 16 [A3] | slices | 0 | XC7Z020 fabric | REQ-AREA-001, REQ-NUM-005 |
| Fetch, load, store and control | DSP slices (pilot) | 4 [A3] | slices | 0 | XC7Z020 fabric | REQ-AREA-001 |

### LUTs (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| XC7Z020 fabric | LUTs (pilot) | 53200 [S1] | LUTs | 20% [A1] | — | REQ-AREA-002 |
| GEMM core, 256 MACs | LUTs (pilot) | 20000 [A3] | LUTs | 0 | XC7Z020 fabric | REQ-AREA-002 |
| ALU | LUTs (pilot) | 8000 [A3] | LUTs | 0 | XC7Z020 fabric | REQ-AREA-002 |
| Load and store units | LUTs (pilot) | 6000 [A3] | LUTs | 0 | XC7Z020 fabric | REQ-AREA-002 |
| Fetch, decode and dependency queues | LUTs (pilot) | 4000 [A3] | LUTs | 0 | XC7Z020 fabric | REQ-AREA-002, REQ-PERF-007 |
| AXI interconnect | LUTs (pilot) | 4000 [A3] | LUTs | 0 | XC7Z020 fabric | REQ-AREA-002, REQ-IF-001 |

### Block RAM (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| XC7Z020 block RAM | Block RAM (pilot) | 612.5 [S1] | KB | 20% [A1] | — | REQ-AREA-003 |
| Input buffer | Block RAM (pilot) | 32 [A4] | KB | 0 | XC7Z020 block RAM | REQ-AREA-003, REQ-MEM-001 |
| Weight buffer | Block RAM (pilot) | 256 [A4] | KB | 0 | XC7Z020 block RAM | REQ-AREA-003, REQ-MEM-002 |
| Accumulator buffer | Block RAM (pilot) | 128 [A4] | KB | 0 | XC7Z020 block RAM | REQ-AREA-003, REQ-MEM-003 |
| Output staging buffer | Block RAM (pilot) | 32 [A4] | KB | 0 | XC7Z020 block RAM | REQ-AREA-003, REQ-MEM-004 |
| Micro-op storage | Block RAM (pilot) | 32 [A4] | KB | 0 | XC7Z020 block RAM | REQ-AREA-003, REQ-MEM-004 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| PYNQ-Z1 board | Power (pilot) | 5000 [A5] | mW | 10% [A1] | — | REQ-PWR-001 |
| ARM processing system and DDR3 | Power (pilot) | 2000 [A6] | mW | 0 | PYNQ-Z1 board | REQ-PWR-001 |
| Accelerator in programmable logic | Power (pilot) | 1500 [A6] | mW | 0 | PYNQ-Z1 board | REQ-PWR-001 |
| Board peripherals and regulators | Power (pilot) | 1000 [A6] | mW | 0 | PYNQ-Z1 board | REQ-PWR-001 |

### Latency per WL-03 image (pilot)

Serial stages of one ResNet-18 image; layers on the CPU and the accelerator do not overlap in the first release [A7].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-03 image | Latency per WL-03 image (pilot) | 500 [A8] | ms | 10% [A1] | — | REQ-PERF-003 |
| Convolution layers on the accelerator | Latency per WL-03 image (pilot) | 250 [A7] | ms | 0 | WL-03 image | REQ-PERF-003, REQ-PERF-002 |
| Layers left on the CPU | Latency per WL-03 image (pilot) | 120 [A7] | ms | 0 | WL-03 image | REQ-PERF-003 |
| JIT instruction generation | Latency per WL-03 image (pilot) | 30 [A7] | ms | 0 | WL-03 image | REQ-PERF-003 |
| Driver and DMA set-up overhead | Latency per WL-03 image (pilot) | 50 [A7] | ms | 0 | WL-03 image | REQ-PERF-003, REQ-MEM-005 |

## 3. Production budgets

None fixed. The production release is parameterised (REQ-MEM-006, REQ-NUM-002, REQ-SW-004); each configuration built for another board copies the pilot trees above with that board's device resources as roots.

## 4. Roll-up summary

Output of `budget_rollup.py --srs docs/requirements/srs.md`, pasted unedited:

```text
PPA budget roll-up: docs/requirements/ppa-budget.md
DSP slices (pilot) [slices]
  ✓ XC7Z020 fabric: allocated 148 of 198 available (budget 220, margin 22), headroom 50
LUTs (pilot) [LUTs]
  ✓ XC7Z020 fabric: allocated 42000 of 42560 available (budget 53200, margin 10640), headroom 560
Block RAM (pilot) [KB]
  ✓ XC7Z020 block RAM: allocated 480 of 490 available (budget 612.5, margin 122.5), headroom 10
Power (pilot) [mW]
  ✓ PYNQ-Z1 board: allocated 4500 of 4500 available (budget 5000, margin 500), headroom 0
Latency per WL-03 image (pilot) [ms]
  ✓ WL-03 image: allocated 450 of 450 available (budget 500, margin 50), headroom 0
Result: PASS (0 errors, 0 warnings)
```

## 5. Change log

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First budget from SRS revision 0.1 |

## Sources

- [S1] Xilinx DS190 v1.11.1, 2018-07-02: Z-7020 with 220 DSP slices, 53,200 LUTs and 4.9 Mb (612.5 KB) of block RAM. https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_SoC_Overview.pdf

## Assumptions

- [A1] Margins: 10% of DSP slices and power, 20% of LUTs and block RAM held back for routing, timing closure and user extensions.
- [A2] Two INT8 MACs packed per DSP slice for the 256-MAC GEMM core.
- [A3] LUT and DSP estimates per block from comparable HLS designs, chief-architect estimate; confidence Low until the first synthesis run.
- [A4] Buffer sizes from SRS assumption A4.
- [A5] Board power cap from SRS assumption A6.
- [A6] Power split, chief-architect estimate; confidence Low.
- [A7] Latency split by stage from the sizing check in the workload catalogue, estimate.
- [A8] WL-03 latency target from REQ-PERF-003.
