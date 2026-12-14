# PPA budget: Wren open NPU IP

**Product:** Wren, open RISC-V NPU IP for always-on edge devices
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** chief-architect

## 1. How to read this budget

- Each `Metric` value is one budget tree, written `<Quantity> (<scope>)` where the scope is `pilot` or `production`.
- Budgets are additive caps. At every parent: children sum ≤ parent budget − parent margin. `Margin` is reserve held at that level.
- The root of each tree has `—` as its parent and links to the `REQ-` row that sets it.
- Production trees budget the reference configuration (configurable IP; [A1]). The pilot is an FPGA build, so its tree budgets LUTs, not area.
- Idle power, Retention power and SRAM capacity feed `power-states.md`; SRAM capacity and AXI read bandwidth feed `interfaces.md`.

## 2. Pilot budgets (FPGA)

### FPGA logic (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Wren pilot build | FPGA logic (pilot) | 150000 [A2] | LUTs | 20% [A3] | — | REQ-AREA-002 |
| Matrix engine | FPGA logic (pilot) | 40000 [A4] | LUTs | 0 | Wren pilot build | REQ-AREA-002, REQ-NUM-001 |
| Vector unit | FPGA logic (pilot) | 45000 [A4] | LUTs | 0 | Wren pilot build | REQ-AREA-002 |
| Scalar control core | FPGA logic (pilot) | 10000 [A4] | LUTs | 0 | Wren pilot build | REQ-AREA-002, REQ-SW-002 |
| AXI ports and DMA | FPGA logic (pilot) | 10000 [A4] | LUTs | 0 | Wren pilot build | REQ-AREA-002, REQ-IF-001 |
| Debug and memory protection | FPGA logic (pilot) | 5000 [A4] | LUTs | 0 | Wren pilot build | REQ-AREA-002, REQ-DBG-001 |

## 3. Production budgets

### Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Wren NPU | Power (production) | 100 [A5] | mW | 5% [A3] | — | REQ-PWR-004 |
| Matrix engine | Power (production) | 50 [A6] | mW | 0 | Wren NPU | REQ-PWR-004 |
| Vector unit | Power (production) | 20 [A6] | mW | 0 | Wren NPU | REQ-PWR-004 |
| Scalar control core | Power (production) | 5 [A6] | mW | 0 | Wren NPU | REQ-PWR-004 |
| Local SRAM | Power (production) | 15 [A6] | mW | 0 | Wren NPU | REQ-PWR-004 |
| AXI ports and DMA | Power (production) | 5 [A6] | mW | 0 | Wren NPU | REQ-PWR-004 |

### Idle power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Wren NPU idle | Idle power (production) | 0.5 [A7] | mW | 10% [A3] | — | REQ-PWR-005 |
| SRAM leakage, 272 KiB powered | Idle power (production) | 0.25 [A8] | mW | 0 | Wren NPU idle | REQ-PWR-005 |
| Logic leakage, clocks gated | Idle power (production) | 0.15 [A8] | mW | 0 | Wren NPU idle | REQ-PWR-005 |
| Wake and interrupt logic | Idle power (production) | 0.05 [A8] | mW | 0 | Wren NPU idle | REQ-PWR-005, REQ-IF-003 |

### Retention power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Wren NPU retention | Retention power (production) | 0.1 [A9] | mW | 10% [A3] | — | REQ-PWR-006 |
| Data memory retention, 256 KiB | Retention power (production) | 0.08 [A8] | mW | 0 | Wren NPU retention | REQ-PWR-006, REQ-MEM-001 |
| Wake logic | Retention power (production) | 0.01 [A8] | mW | 0 | Wren NPU retention | REQ-PWR-006, REQ-IF-003 |

### Average power, WL-15 duty cycle (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-15 duty cycle | Average power (production) | 1 [A10] | mW | 15% [A3] | — | REQ-PWR-001 |
| Keyword spotting, 10 inferences/s at 10 µJ | Average power (production) | 0.1 [A11] | mW | 0 | WL-15 duty cycle | REQ-PWR-001, REQ-PWR-002 |
| Anomaly check, 1 inference/s at 5 µJ | Average power (production) | 0.005 [A11] | mW | 0 | WL-15 duty cycle | REQ-PWR-001 |
| Idle between inferences | Average power (production) | 0.45 [A12] | mW | 0 | WL-15 duty cycle | REQ-PWR-001, REQ-PWR-005 |
| Wake transitions | Average power (production) | 0.05 [A13] | mW | 0 | WL-15 duty cycle | REQ-PWR-001 |

### Energy per inference, WL-01 (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 inference | Energy WL-01 (production) | 10 [A14] | µJ | 20% [A3] | — | REQ-PWR-002 |
| Matrix engine | Energy WL-01 (production) | 3 [A15] | µJ | 0 | WL-01 inference | REQ-PWR-002 |
| Vector unit | Energy WL-01 (production) | 1.5 [A15] | µJ | 0 | WL-01 inference | REQ-PWR-002 |
| Scalar control core | Energy WL-01 (production) | 0.5 [A15] | µJ | 0 | WL-01 inference | REQ-PWR-002 |
| Local SRAM accesses | Energy WL-01 (production) | 2.5 [A15] | µJ | 0 | WL-01 inference | REQ-PWR-002 |
| Wake and input DMA | Energy WL-01 (production) | 0.5 [A15] | µJ | 0 | WL-01 inference | REQ-PWR-002 |

### Energy per inference, WL-03 (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-03 inference | Energy WL-03 (production) | 100 [A14] | µJ | 20% [A3] | — | REQ-PWR-003 |
| Matrix engine | Energy WL-03 (production) | 40 [A15] | µJ | 0 | WL-03 inference | REQ-PWR-003 |
| Vector unit | Energy WL-03 (production) | 10 [A15] | µJ | 0 | WL-03 inference | REQ-PWR-003 |
| Scalar control core | Energy WL-03 (production) | 3 [A15] | µJ | 0 | WL-03 inference | REQ-PWR-003 |
| Local SRAM accesses | Energy WL-03 (production) | 20 [A15] | µJ | 0 | WL-03 inference | REQ-PWR-003 |
| Wake and input DMA | Energy WL-03 (production) | 7 [A15] | µJ | 0 | WL-03 inference | REQ-PWR-003 |

### Latency, WL-03 (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-03 end to end | Latency WL-03 (production) | 10 [A16] | ms | 10% [A3] | — | REQ-PERF-002 |
| Wake from idle | Latency WL-03 (production) | 0.5 [A17] | ms | 0 | WL-03 end to end | REQ-PERF-002, REQ-PWR-005 |
| Input image DMA | Latency WL-03 (production) | 0.5 [A17] | ms | 0 | WL-03 end to end | REQ-PERF-002, REQ-IF-001 |
| Compute | Latency WL-03 (production) | 7 [A17] | ms | 0 | WL-03 end to end | REQ-PERF-002, REQ-PERF-001 |
| Result and interrupt | Latency WL-03 (production) | 0.1 [A17] | ms | 0 | WL-03 end to end | REQ-PERF-002, REQ-IF-003 |

### Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Wren NPU | Area (production) | 1.0 [A18] | mm² | 20% [A3] | — | REQ-AREA-001 |
| Local SRAM, 272 KiB | Area (production) | 0.35 [A19] | mm² | 0 | Wren NPU | REQ-AREA-001, REQ-MEM-001 |
| Matrix engine | Area (production) | 0.15 [A19] | mm² | 0 | Wren NPU | REQ-AREA-001 |
| Vector unit | Area (production) | 0.15 [A19] | mm² | 0 | Wren NPU | REQ-AREA-001 |
| Scalar control core | Area (production) | 0.04 [A19] | mm² | 0 | Wren NPU | REQ-AREA-001 |
| AXI ports, DMA, debug and protection | Area (production) | 0.08 [A19] | mm² | 0 | Wren NPU | REQ-AREA-001, REQ-IF-001 |

### SRAM capacity (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Local memory | SRAM capacity (production) | 272 [A20] | KiB | 0 | — | REQ-MEM-001 |
| Data memory | SRAM capacity (production) | 256 [A20] | KiB | 0 | Local memory | REQ-MEM-001 |
| Instruction memory | SRAM capacity (production) | 16 [A20] | KiB | 0 | Local memory | REQ-MEM-001, REQ-SW-002 |
| Resident model weights | SRAM capacity (production) | 160 [A21] | KiB | 0 | Data memory | REQ-MEM-001 |
| Activations | SRAM capacity (production) | 64 [A21] | KiB | 0 | Data memory | REQ-MEM-001 |
| Scratch and stack | SRAM capacity (production) | 32 [A21] | KiB | 0 | Data memory | REQ-MEM-001 |

### AXI read bandwidth (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| AXI manager sustained reads | AXI read bandwidth (production) | 1.0 [A22] | GB/s | 10% [A3] | — | REQ-MEM-002 |
| WL-13 weight streaming, INT4 | AXI read bandwidth (production) | 0.68 [A23] | GB/s | 0 | AXI manager sustained reads | REQ-MEM-002, REQ-PERF-004 |
| Activations and cache spill | AXI read bandwidth (production) | 0.15 [A23] | GB/s | 0 | AXI manager sustained reads | REQ-MEM-002 |
| Input DMA | AXI read bandwidth (production) | 0.05 [A23] | GB/s | 0 | AXI manager sustained reads | REQ-MEM-002, REQ-IF-001 |

## 4. Technology anchors

No anchor for the partner's 22 nm-class node was read in this run (pdk `other`, no open data, web budget spent in S1 and S2) [A24]. Every production leaf is an estimate with Low confidence; S4 replaces them with synthesis of the RTL on the partner's libraries.

| Anchor | Value | Used for | Source |
| --- | --- | --- | --- |
| SRAM density, 22 nm-class | not read; area leaf assumes about 0.15 µm² per bit with periphery [A19] | SRAM area leaf | none |
| FPGA board capacity | not re-read; board A assumed to hold more than 150000 LUTs [A2] | Pilot LUT root | none |

## 5. Roll-up summary

Pasted below from `budget_rollup.py --srs docs/requirements/srs.md`.

```text
PPA budget roll-up: docs/requirements/ppa-budget.md
FPGA logic (pilot) [LUTs]
  ✓ Wren pilot build: allocated 110000 of 120000 available (budget 150000, margin 30000), headroom 10000
Power (production) [mW]
  ✓ Wren NPU: allocated 95 of 95 available (budget 100, margin 5), headroom 0
Idle power (production) [mW]
  ✓ Wren NPU idle: allocated 0.45 of 0.45 available (budget 0.5, margin 0.05), headroom 0
Retention power (production) [mW]
  ✓ Wren NPU retention: allocated 0.09 of 0.09 available (budget 0.1, margin 0.01), headroom 1.38778e-17
Average power (production) [mW]
  ✓ WL-15 duty cycle: allocated 0.605 of 0.85 available (budget 1, margin 0.15), headroom 0.245
Energy WL-01 (production) [µJ]
  ✓ WL-01 inference: allocated 8 of 8 available (budget 10, margin 2), headroom 0
Energy WL-03 (production) [µJ]
  ✓ WL-03 inference: allocated 80 of 80 available (budget 100, margin 20), headroom 0
Latency WL-03 (production) [ms]
  ✓ WL-03 end to end: allocated 8.1 of 9 available (budget 10, margin 1), headroom 0.9
Area (production) [mm²]
  ✓ Wren NPU: allocated 0.77 of 0.8 available (budget 1, margin 0.2), headroom 0.03
SRAM capacity (production) [KiB]
  ✓ Local memory: allocated 272 of 272 available (budget 272, margin 0), headroom 0
  ✓ Data memory: allocated 256 of 256 available (budget 256, margin 0), headroom 0
AXI read bandwidth (production) [GB/s]
  ✓ AXI manager sustained reads: allocated 0.88 of 0.9 available (budget 1, margin 0.1), headroom 0.02
Result: PASS (0 errors, 0 warnings)
```

## 6. Change log

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First budget; WL-13 moved to INT4 weights to fit the AXI read budget (ADR-0004) | none |

## Sources

- [S1] Project file `docs/requirements/srs.md`, revision 0.1 (2026-12-14).
- [S2] Project file `docs/business/workload-catalogue.md`, revision r2 (2026-12-14).

## Assumptions

- [A1] Configurable IP: the production trees budget the reference configuration in SRS section 1.
- [A2] REQ-AREA-002 cap of 150000 LUTs for board A (nre-cost-model.md), capacity not re-read.
- [A3] Margins set by the chief-architect: 20% where no synthesis or silicon data exists (FPGA logic, energy, area), 15% on the duty-cycle average, 10% on idle, retention, latency and bandwidth roots, 5% on peak power, which is a cap above the leaves.
- [A4] FPGA leaves estimated from comparable RISC-V vector and systolic designs; Low confidence.
- [A5] REQ-PWR-004 cap [S1].
- [A6] Peak power split by activity at full matrix load; Low confidence.
- [A7] REQ-PWR-005 cap [S1].
- [A8] Leakage split for a 22 nm-class low-leakage library; Low confidence.
- [A9] REQ-PWR-006 cap [S1].
- [A10] REQ-PWR-001 cap: WL-15 [S2].
- [A11] Inference energy rate = energy per inference × rate: 10 µJ × 10 per second and 5 µJ × 1 per second [S2].
- [A12] Idle between inferences uses the idle leaves (0.25 + 0.15 + 0.05) mW for nearly all of the time.
- [A13] Wake transitions: clock ungating and memory wake 10 times a second; Low confidence.
- [A14] REQ-PWR-002 and REQ-PWR-003 caps [S2].
- [A15] Energy split by block for an INT8 CNN on the matrix engine with data in local SRAM; Low confidence.
- [A16] REQ-PERF-002 cap [S2].
- [A17] Serial stages of one WL-03 inference at 1 GHz; compute from the MobileNet MAC count at about 30% matrix utilisation; Low confidence.
- [A18] REQ-AREA-001 cap [S1].
- [A19] Block areas at a 22 nm-class node; SRAM at about 0.15 µm² per bit including periphery (272 KiB ≈ 2.2 Mbit ≈ 0.33 mm²); Low confidence.
- [A20] REQ-MEM-001 sizes [S1].
- [A21] Data memory split for WL-03: INT8 weights fit in 160 KiB, peak activation buffers in 64 KiB [S2].
- [A22] REQ-MEM-002 cap [S1].
- [A23] WL-13 streaming at INT4: 135 M × 0.5 bytes × 10 tokens/s = 0.68 GB/s (ADR-0004); other shares estimated.
- [A24] Technology anchors were not researched for the partner node; this is a gap for S4.
