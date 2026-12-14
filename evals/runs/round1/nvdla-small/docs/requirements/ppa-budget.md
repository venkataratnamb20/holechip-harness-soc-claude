# PPA budget: Lynx open inference accelerator

**Product:** Lynx open CNN inference accelerator IP, smallest configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** chief-architect

## 1. How to read this budget

- Each `Metric` value is one budget tree, `<Quantity> (<scope>)`, scope `pilot` (FPGA reference platform) or `production` (28 nm-class [A6] reference synthesis of the soft IP).
- At every parent: children sum ≤ parent budget − parent margin.
- The pilot has no ASIC area or power; its trees are FPGA LUTs and forward-pass cycles.

## 2. Pilot budgets (FPGA reference platform)

### LUTs (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Accelerator on FPGA | LUTs (pilot) | 150000 [A1] | LUTs | 20% [A2] | — | REQ-AREA-002 |
| MAC array | LUTs (pilot) | 40000 [A3] | LUTs | 0 | Accelerator on FPGA | REQ-AREA-002, REQ-PERF-004 |
| Post-processing (pooling, activation, add) | LUTs (pilot) | 30000 [A3] | LUTs | 0 | Accelerator on FPGA | REQ-AREA-002, REQ-NUM-004 |
| DMA and AXI master | LUTs (pilot) | 15000 [A3] | LUTs | 0 | Accelerator on FPGA | REQ-AREA-002, REQ-IF-001 |
| Control, APB slave and counters | LUTs (pilot) | 10000 [A3] | LUTs | 0 | Accelerator on FPGA | REQ-AREA-002, REQ-IF-002 |

### Latency (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-09 forward pass | Latency (pilot) | 50000 [A4] | cycles | 10% [A2] | — | REQ-PERF-005 |
| Load input and weights | Latency (pilot) | 5000 [A5] | cycles | 0 | WL-09 forward pass | REQ-PERF-005, REQ-IF-001 |
| Convolution layers | Latency (pilot) | 30000 [A5] | cycles | 0 | WL-09 forward pass | REQ-PERF-005 |
| Fully connected layers | Latency (pilot) | 5000 [A5] | cycles | 0 | WL-09 forward pass | REQ-PERF-005 |
| Write result and interrupt | Latency (pilot) | 2000 [A5] | cycles | 0 | WL-09 forward pass | REQ-PERF-005, REQ-IF-003 |

## 3. Production budgets (28 nm-class reference)

### Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| IP block | Area (production) | 0.6 [A6] | mm² | 10% [A2] | — | REQ-AREA-001 |
| On-chip buffer 128 KB | Area (production) | 0.25 [A7] | mm² | 0 | IP block | REQ-AREA-001, REQ-MEM-001 |
| MAC array 64 INT8 | Area (production) | 0.12 [A7] | mm² | 0 | IP block | REQ-AREA-001, REQ-PERF-004 |
| Post-processing units | Area (production) | 0.07 [A7] | mm² | 0 | IP block | REQ-AREA-001, REQ-NUM-004 |
| DMA and AXI master | Area (production) | 0.05 [A7] | mm² | 0 | IP block | REQ-AREA-001, REQ-IF-001 |
| Control, APB slave and counters | Area (production) | 0.04 [A7] | mm² | 0 | IP block | REQ-AREA-001, REQ-IF-002 |

### Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| IP block | Power (production) | 100 [A8] | mW | 10% [A2] | — | REQ-PWR-001 |
| MAC array | Power (production) | 40 [A9] | mW | 0 | IP block | REQ-PWR-001 |
| On-chip buffer | Power (production) | 25 [A9] | mW | 0 | IP block | REQ-PWR-001, REQ-MEM-001 |
| DMA and AXI master | Power (production) | 12 [A9] | mW | 0 | IP block | REQ-PWR-001, REQ-IF-001 |
| Post-processing units | Power (production) | 8 [A9] | mW | 0 | IP block | REQ-PWR-001 |
| Control and clock tree | Power (production) | 5 [A9] | mW | 0 | IP block | REQ-PWR-001 |

### DRAM bandwidth (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Memory port | DRAM bandwidth (production) | 1.0 [A10] | GB/s | 10% [A2] | — | REQ-MEM-003 |
| Weight reads | DRAM bandwidth (production) | 0.4 [A11] | GB/s | 0 | Memory port | REQ-MEM-003, REQ-MEM-002 |
| Activation reads | DRAM bandwidth (production) | 0.3 [A11] | GB/s | 0 | Memory port | REQ-MEM-003, REQ-MEM-002 |
| Activation and result writes | DRAM bandwidth (production) | 0.2 [A11] | GB/s | 0 | Memory port | REQ-MEM-003, REQ-MEM-002 |

## 4. Roll-up summary

Output of `budget_rollup.py --srs docs/requirements/srs.md --strict` (numbers carry the tags of the rows above):

```text
PPA budget roll-up: docs/requirements/ppa-budget.md
LUTs (pilot) [LUTs]
  ✓ Accelerator on FPGA: allocated 95000 of 120000 available (budget 150000, margin 30000), headroom 25000
Latency (pilot) [cycles]
  ✓ WL-09 forward pass: allocated 42000 of 45000 available (budget 50000, margin 5000), headroom 3000
Area (production) [mm²]
  ✓ IP block: allocated 0.53 of 0.54 available (budget 0.6, margin 0.06), headroom 0.01
Power (production) [mW]
  ✓ IP block: allocated 90 of 90 available (budget 100, margin 10), headroom 0
DRAM bandwidth (production) [GB/s]
  ✓ Memory port: allocated 0.9 of 0.9 available (budget 1, margin 0.1), headroom 0
Result: PASS (0 errors, 0 warnings)
```

## 5. Change log

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First budget from SRS 0.2 | none |

## Sources

None; every leaf is a chief-architect estimate until S4 synthesis and power runs.

## Assumptions

- [A1] Pilot LUT cap of REQ-AREA-002.
- [A2] Margins: 20% of pilot LUTs for the FPGA tool's packing and timing closure; 10% at the other roots because every leaf is an estimate without synthesis data. Set by the chief-architect.
- [A3] Pilot LUT leaves from the gate count of comparable small CNN engines mapped to FPGAs; Low confidence.
- [A4] Pilot cycle cap of REQ-PERF-005.
- [A5] Cycle split from the LeNet-5 operation counts at 64 MACs per cycle plus transfer time; Low confidence.
- [A6] Area cap of REQ-AREA-001.
- [A7] Area leaves: SRAM from typical 28 nm-class single-port density with periphery; logic from gate-count estimates; Low confidence until synthesis.
- [A8] Active power cap of REQ-PWR-001, average over WL-01 at 30 frames/s.
- [A9] Power split by switching activity estimates at 500 MHz, typical corner; Low confidence.
- [A10] Bandwidth cap of REQ-MEM-003.
- [A11] Bandwidth split from WL-01 and WL-03 traffic per frame at their target frame rates; weights dominate WL-03.
