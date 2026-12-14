# PPA budget: Wren open NPU

**Product:** Wren open NPU IP for wearable, hearable and IoT SoCs
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** chief-architect

## 1. How to read this budget

- Each `Metric` value is one budget tree, `<Quantity> (<scope>)`, scope `pilot` or `production`. Children sum to at most the parent budget minus the parent margin.
- Production numbers are for the base configuration at the 22 nm-class reference node [A1]; the production "die" is the IP block's footprint inside a partner SoC.
- Throughput and efficiency targets (GOPS, TOPS/W) are not budgeted because they do not add; energy per inference and serial latency are budgeted instead.

## 2. Pilot tile budgets (IHP SG13G2 through the Europractice open-source MPW)

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot die | Area (pilot) | 4.0 [A2] | mm² | 25% [A3] | — | REQ-AREA-002 |
| Scalar core and control | Area (pilot) | 0.2 [A4] | mm² | 0 | Pilot die | REQ-AREA-002 |
| Vector unit | Area (pilot) | 0.4 [A4] | mm² | 0 | Pilot die | REQ-AREA-002 |
| Matrix datapath, 16 MACs | Area (pilot) | 0.3 [A4] | mm² | 0 | Pilot die | REQ-AREA-002, REQ-PERF-008 |
| SRAM, 64 KB | Area (pilot) | 1.2 [A5] | mm² | 0 | Pilot die | REQ-AREA-002, REQ-MEM-004 |
| Pad ring and SPI, JTAG | Area (pilot) | 0.8 [A6] | mm² | 0 | Pilot die | REQ-AREA-002, REQ-IF-004 |
| Glue logic | Area (pilot) | 0.1 [A4] | mm² | 0 | Pilot die | REQ-AREA-002 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Pilot die | Power (pilot) | 50 [A7] | mW | 10% [A3] | — | REQ-PWR-008 |
| Scalar core and control | Power (pilot) | 8 [A7] | mW | 0 | Pilot die | REQ-PWR-008 |
| Vector unit | Power (pilot) | 10 [A7] | mW | 0 | Pilot die | REQ-PWR-008 |
| Matrix datapath, 16 MACs | Power (pilot) | 12 [A7] | mW | 0 | Pilot die | REQ-PWR-008 |
| SRAM, 64 KB | Power (pilot) | 10 [A7] | mW | 0 | Pilot die | REQ-PWR-008 |
| Pads and IO | Power (pilot) | 5 [A7] | mW | 0 | Pilot die | REQ-PWR-008 |

## 3. Production budgets

### Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| NPU base configuration | Power (production) | 100 [A8] | mW | 10% [A3] | — | REQ-PWR-003 |
| Scalar core and control | Power (production) | 8 [A9] | mW | 0 | NPU base configuration | REQ-PWR-003 |
| Vector unit | Power (production) | 20 [A9] | mW | 0 | NPU base configuration | REQ-PWR-003 |
| Matrix datapath, 256 MACs | Power (production) | 45 [A9] | mW | 0 | NPU base configuration | REQ-PWR-003, REQ-PERF-002 |
| Local memories, 544 KB | Power (production) | 12 [A9] | mW | 0 | NPU base configuration | REQ-PWR-003, REQ-MEM-001 |
| DMA and AXI4 ports | Power (production) | 5 [A9] | mW | 0 | NPU base configuration | REQ-PWR-003, REQ-IF-001 |

### Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| NPU base configuration | Area (production) | 1.5 [A10] | mm² | 10% [A3] | — | REQ-AREA-001 |
| Scalar core and control | Area (production) | 0.05 [A11] | mm² | 0 | NPU base configuration | REQ-AREA-001 |
| Vector unit | Area (production) | 0.15 [A11] | mm² | 0 | NPU base configuration | REQ-AREA-001 |
| Matrix datapath, 256 MACs | Area (production) | 0.35 [A11] | mm² | 0 | NPU base configuration | REQ-AREA-001, REQ-PERF-002 |
| Data memory, 512 KB | Area (production) | 0.55 [A11] | mm² | 0 | NPU base configuration | REQ-AREA-001, REQ-MEM-001 |
| Instruction memory, 32 KB | Area (production) | 0.04 [A11] | mm² | 0 | NPU base configuration | REQ-AREA-001, REQ-MEM-002 |
| DMA, AXI4 ports and debug | Area (production) | 0.05 [A11] | mm² | 0 | NPU base configuration | REQ-AREA-001, REQ-IF-001 |

### Energy per WL-01 inference (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 inference | Energy per WL-01 inference (production) | 10 [A12] | uJ | 20% [A3] | — | REQ-PWR-001 |
| Feature extraction on the vector unit | Energy per WL-01 inference (production) | 2 [A13] | uJ | 0 | WL-01 inference | REQ-PWR-001 |
| Convolution layers on the matrix datapath | Energy per WL-01 inference (production) | 4 [A13] | uJ | 0 | WL-01 inference | REQ-PWR-001 |
| Local memory access | Energy per WL-01 inference (production) | 1.5 [A13] | uJ | 0 | WL-01 inference | REQ-PWR-001 |
| Control and wake-up | Energy per WL-01 inference (production) | 0.5 [A13] | uJ | 0 | WL-01 inference | REQ-PWR-001 |

### Latency per WL-03 inference (production)

Serial stages of one visual-wake-word inference; input transfer is not overlapped in the always-on loop [A14].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-03 inference | Latency per WL-03 inference (production) | 10 [A15] | ms | 10% [A3] | — | REQ-PERF-001 |
| Image transfer into data memory | Latency per WL-03 inference (production) | 0.5 [A14] | ms | 0 | WL-03 inference | REQ-PERF-001, REQ-IF-001 |
| Convolution layers | Latency per WL-03 inference (production) | 6 [A14] | ms | 0 | WL-03 inference | REQ-PERF-001 |
| Pooling and classifier | Latency per WL-03 inference (production) | 0.5 [A14] | ms | 0 | WL-03 inference | REQ-PERF-001 |
| Control and runtime | Latency per WL-03 inference (production) | 1 [A14] | ms | 0 | WL-03 inference | REQ-PERF-001 |

## 4. Roll-up summary

Output of `budget_rollup.py --srs docs/requirements/srs.md`, pasted unedited:

```text
PPA budget roll-up: docs/requirements/ppa-budget.md
Area (pilot) [mm²]
  ✓ Pilot die: allocated 3 of 3 available (budget 4, margin 1), headroom 0
Power (pilot) [mW]
  ✓ Pilot die: allocated 45 of 45 available (budget 50, margin 5), headroom 0
Power (production) [mW]
  ✓ NPU base configuration: allocated 90 of 90 available (budget 100, margin 10), headroom 0
Area (production) [mm²]
  ✓ NPU base configuration: allocated 1.19 of 1.35 available (budget 1.5, margin 0.15), headroom 0.16
Energy per WL-01 inference (production) [uJ]
  ✓ WL-01 inference: allocated 8 of 8 available (budget 10, margin 2), headroom 0
Latency per WL-03 inference (production) [ms]
  ✓ WL-03 inference: allocated 8 of 9 available (budget 10, margin 1), headroom 1
Result: PASS (0 errors, 0 warnings)
```

## 5. Change log

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First budget from SRS revision 0.1 |

## Sources

None in this revision; every number is an assumption below.

## Assumptions

- [A1] Reference node and clock from the SRS (22 nm-class, 500 MHz typical corner).
- [A2] Pilot die area from ADR-0001 and REQ-AREA-002.
- [A3] Margins: 25% on pilot area for routing density and pad-ring uncertainty; 10% on power, area and latency roots without synthesis data; 20% on WL-01 energy because the split rests on no power model yet.
- [A4] Pilot logic areas at 130 nm-class, chief-architect estimate from gate counts of comparable open RISC-V cores and MAC arrays; confidence Low.
- [A5] Pilot SRAM area for 64 KB at 130 nm-class, estimate; confidence Low until the IHP SRAM macro data is read.
- [A6] Pad ring area for about 20 pads, estimate.
- [A7] Pilot power split at the pilot clock, estimate.
- [A8] Production active power cap from REQ-PWR-003.
- [A9] Production power split by block at full matrix utilisation, estimate; matrix datapath dominates.
- [A10] Production area cap from REQ-AREA-001.
- [A11] Production areas at a 22 nm-class node, estimate; memory dominates.
- [A12] WL-01 energy target from REQ-PWR-001.
- [A13] WL-01 energy split by stage, estimate pending the S4 power model.
- [A14] WL-03 latency split by stage, estimate pending the S4 performance model.
- [A15] WL-03 latency target from REQ-PERF-001.
