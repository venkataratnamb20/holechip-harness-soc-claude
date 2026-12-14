# PPA budget: Heron accelerator generator

**Product:** Heron open DNN accelerator generator and its default configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** chief-architect

## 1. How to read this budget

- Each `Metric` is one tree, `<Quantity> (<scope>)`. Children sum to at most the parent budget minus the parent margin.
- Production scope = the released default configuration in the 16 nm-class node [A11]; pilot scope = the lab's test-chip slot (ADR-0001). Area and power have both trees; the latency tree is production only, because the test chip's serial memory link sets silicon latency (interfaces.md).

## 2. Pilot tile budgets (lab test chip)

### Area (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Test-chip slot | Area (pilot) | 2.0 [A1] | mm² | 10% [A2] | — | REQ-AREA-002 |
| Accelerator, default configuration | Area (pilot) | 1.5 [A3] | mm² | 0 | Test-chip slot | REQ-AREA-001, REQ-AREA-002 |
| Host-tile share | Area (pilot) | 0.25 [A4] | mm² | 0 | Test-chip slot | REQ-AREA-002 |

### Power (pilot)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Test-chip accelerator share | Power (pilot) | 500 [A5] | mW | 10% [A2] | — | REQ-PWR-001 |
| Accelerator core | Power (pilot) | 410 [A6] | mW | 0 | Test-chip accelerator share | REQ-PWR-001 |
| IO and memory-link share | Power (pilot) | 30 [A6] | mW | 0 | Test-chip accelerator share | REQ-PWR-001, REQ-IF-004 |

## 3. Production budgets

### Area (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Accelerator, default configuration | Area (production) | 1.5 [A3] | mm² | 20% [A2] | — | REQ-AREA-001 |
| Processing-element array, 16 by 16 | Area (production) | 0.25 [A7] | mm² | 0 | Accelerator, default configuration | REQ-AREA-001, REQ-PERF-001 |
| Scratchpad, 256 KiB | Area (production) | 0.40 [A7] | mm² | 0 | Accelerator, default configuration | REQ-AREA-001, REQ-MEM-001 |
| Accumulator, 64 KiB | Area (production) | 0.20 [A7] | mm² | 0 | Accelerator, default configuration | REQ-AREA-001, REQ-MEM-002 |
| Controller, DMA and TLB | Area (production) | 0.15 [A7] | mm² | 0 | Accelerator, default configuration | REQ-AREA-001, REQ-IF-002, REQ-IF-003 |
| Scaling, activation and pooling | Area (production) | 0.08 [A7] | mm² | 0 | Accelerator, default configuration | REQ-AREA-001, REQ-NUM-002 |

### Power (production)

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Accelerator, default configuration | Power (production) | 500 [A5] | mW | 10% [A2] | — | REQ-PWR-001 |
| Processing-element array, 16 by 16 | Power (production) | 180 [A8] | mW | 0 | Accelerator, default configuration | REQ-PWR-001 |
| Scratchpad, 256 KiB | Power (production) | 100 [A8] | mW | 0 | Accelerator, default configuration | REQ-PWR-001 |
| Accumulator, 64 KiB | Power (production) | 60 [A8] | mW | 0 | Accelerator, default configuration | REQ-PWR-001 |
| Controller, DMA and TLB | Power (production) | 50 [A8] | mW | 0 | Accelerator, default configuration | REQ-PWR-001 |
| Scaling, activation and pooling | Power (production) | 20 [A8] | mW | 0 | Accelerator, default configuration | REQ-PWR-001 |
| Leakage | Power (production) | 30 [A8] | mW | 0 | Accelerator, default configuration | REQ-PWR-001 |

### Latency (production)

Serial cycle budget of one WL-01 image end to end, from the 100x speedup target over a host that needs about 16.4 G cycles [A9].

| Block | Metric | Budget | Unit | Margin | Parent | Req |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 image, end to end | Latency (production) | 164 [A9] | Mcycles | 10% [A2] | — | REQ-PERF-002 |
| Convolution and matrix layers on the array | Latency (production) | 32 [A10] | Mcycles | 0 | WL-01 image, end to end | REQ-PERF-002, REQ-PERF-001 |
| Layers left on the host | Latency (production) | 60 [A10] | Mcycles | 0 | WL-01 image, end to end | REQ-PERF-002, REQ-NUM-002 |
| DMA not overlapped with compute | Latency (production) | 20 [A10] | Mcycles | 0 | WL-01 image, end to end | REQ-PERF-002, REQ-MEM-003 |
| OS and virtual-memory overhead | Latency (production) | 11 [A10] | Mcycles | 0 | WL-01 image, end to end | REQ-PERF-002, REQ-PERF-006 |

## 4. Roll-up summary

Pasted from `budget_rollup.py --srs docs/requirements/srs.md`:

```text
PPA budget roll-up: docs/requirements/ppa-budget.md
Area (pilot) [mm²]
  ✓ Test-chip slot: allocated 1.75 of 1.8 available (budget 2, margin 0.2), headroom 0.05
Power (pilot) [mW]
  ✓ Test-chip accelerator share: allocated 440 of 450 available (budget 500, margin 50), headroom 10
Area (production) [mm²]
  ✓ Accelerator, default configuration: allocated 1.08 of 1.2 available (budget 1.5, margin 0.3), headroom 0.12
Power (production) [mW]
  ✓ Accelerator, default configuration: allocated 440 of 450 available (budget 500, margin 50), headroom 10
Latency (production) [Mcycles]
  ✓ WL-01 image, end to end: allocated 123 of 147.6 available (budget 164, margin 16.4), headroom 24.6
Result: PASS (0 errors, 0 warnings)
```

Arithmetic: production area 0.25 + 0.40 + 0.20 + 0.15 + 0.08 = 1.08 mm² ≤ 1.5 − 20% = 1.2 mm² [A3][A7]; pilot area 1.5 + 0.25 = 1.75 ≤ 1.8 mm² [A1][A3][A4]; production power 180 + 100 + 60 + 50 + 20 + 30 = 440 ≤ 450 mW [A5][A8]; pilot power 410 + 30 = 440 ≤ 450 mW [A5][A6]; latency 32 + 60 + 20 + 11 = 123 ≤ 147.6 Mcycles [A9][A10].

## 5. Change log

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First budget from SRS 0.2 | none |

## Sources

- None external; all figures are estimates pending S4 synthesis in the test-chip node (PDK data under NDA).

## Assumptions

- [A1] Test-chip slot of 2 mm² from the NRE model and REQ-AREA-002.
- [A2] Margins: 20% on production area (no synthesis yet), 10% on pilot area and on power, 10% on the latency root; chief-architect.
- [A3] Accelerator area cap of 1.5 mm² from REQ-AREA-001.
- [A4] Host-tile share on the slot (part of the in-order core and its L2 slice used by the accelerator path); estimate.
- [A5] Power cap of 500 mW from REQ-PWR-001.
- [A6] Pilot split: core 410 mW from the production tree's dynamic blocks less margin, IO and memory link 30 mW; estimate.
- [A7] Block areas in a 16 nm-class node: about 1,000 µm² per INT8 PE with its 32-bit accumulator register and pipeline registers [A11]; SRAM at about 0.15 mm² per Mbit with periphery for the 2.1 Mbit scratchpad, and about twice that density cost for the dual-ported 0.5 Mbit accumulator; control and post-processing from comparable controllers; Low confidence.
- [A8] Block power at 1 GHz, typical corner, on WL-07: about 0.7 pJ per INT8 MAC including registers for 256 MACs per cycle, SRAM access energy for one 16-byte read and write per bank per cycle, leakage of about 0.8 mm² of logic and SRAM; Low confidence.
- [A9] Host-only WL-01 needs about 16.4 G cycles (SRS section 4); 100x speedup gives 164 M cycles per image.
- [A10] Split from the SRS sizing: 32 M array cycles at 50% utilisation, host-side layers 60 M, unhidden DMA 20 M, OS and VM about 10% of the rest; Low confidence until the S4 model.
- [A11] Per-PE area is a scaling estimate for a 16 nm-class node, not PDK data.
