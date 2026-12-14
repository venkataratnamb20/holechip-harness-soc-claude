# Heron accelerator generator target specification

**Product:** Heron open DNN accelerator generator, default configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Target
**Owner:** chief-architect
**Derived from:** `docs/requirements/srs.md`, `docs/requirements/ppa-budget.md`, `docs/competition/scorecard.md` r1
**Sign-off:** PPA budget and spec-sheet numbers reviewed and accepted by chief-architect on 2026-12-14 (ADR-0001, ADR-0002, ADR-0003).

> Target specification: every value is a design target traced to a `REQ-` ID, not a measured limit.

## 1. Key features

- Runs inside the lab's RISC-V SoC through the coprocessor port, under Linux with virtual memory and page protection (SPEC-015, SPEC-017, SPEC-024, SPEC-026).
- 16 by 16 [A1] INT8 systolic array with selectable weight- and output-stationary dataflows (SPEC-001, SPEC-007).
- At least 100x [A3] end-to-end speedup over the host on ResNet-50 (SPEC-003).
- 256 KiB [A5] scratchpad and 64 KiB [A5] accumulator, sizes configurable for research (SPEC-011, SPEC-012, SPEC-014).
- ONNX import and a C kernel library under a BSD-style licence (SPEC-022, SPEC-023, SPEC-025).
- Default configuration taped out on the lab's FinFET test chip within a 2 mm2 [A9] slot (SPEC-501, SPEC-502).

## 2. Block diagram

```mermaid
flowchart LR
  CORE["RISC-V host core"] -- "coprocessor port" --> CTRL["Command queue and controller"]
  CTRL --> DMA["DMA engine + 4-entry TLB"]
  DMA -- "128-bit coherent bus" --> L2["Shared L2 cache"]
  CORE -- "page-table walker" --> DMA
  DMA --> SP["Scratchpad 256 KiB, 4 banks"]
  SP --> ARR["16x16 INT8 PE array (WS or OS)"]
  ARR --> ACC["Accumulator 64 KiB, INT32"]
  ACC --> POST["Scaling, ReLU, max-pool"]
  POST --> SP
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | Processing-element array | — | 16 x 16 INT8 MAC array, 256 MACs per cycle | — | — | default configuration | REQ-PERF-001 | [A1] | Medium |
| SPEC-002 | Compute | Peak INT8 throughput | — | 512 [A2] | — | GOPS | 256 MACs x 2 operations x 1 GHz | REQ-PERF-001, REQ-CLK-001 | [A2] | Medium |
| SPEC-003 | Compute | End-to-end speedup over host, WL-01 | 100 [A3] | — | — | x | FPGA-accelerated simulation, Linux, batch 1 | REQ-PERF-002 | WL-01 | Low |
| SPEC-004 | Compute | End-to-end speedup over host, WL-03 | 20 [A3] | — | — | x | as SPEC-003 | REQ-PERF-003 | WL-03 | Low |
| SPEC-005 | Compute | End-to-end speedup over host, WL-05 | 50 [A3] | — | — | x | as SPEC-003 | REQ-PERF-004 | WL-05 | Low |
| SPEC-006 | Compute | PE utilisation, WL-07 | 90 [A3] | — | — | % | INT8 GEMM 512 cubed | REQ-PERF-005 | WL-07 | Medium |
| SPEC-007 | Compute | Dataflows | — | weight-stationary and output-stationary, selected per operation | — | — | — | REQ-PERF-008 | [A4] | High |
| SPEC-008 | Numerics | Data types | — | INT8 inputs and weights, INT32 accumulation | — | — | ADR-0002 | REQ-NUM-001 | [A4] | High |
| SPEC-009 | Numerics | On-chip post-processing | — | per-layer scaling to INT8, ReLU, max-pool | — | — | — | REQ-NUM-002 | [A4] | Medium |
| SPEC-010 | Numerics | Top-1 accuracy loss versus FP32, WL-02 | — | — | 1.0 [A3] | points | ImageNet validation set | REQ-NUM-003 | WL-02 | Low |
| SPEC-011 | Memory | Scratchpad | — | 256 [A5] in 4 banks | — | KiB | default configuration | REQ-MEM-001 | [A5] | Medium |
| SPEC-012 | Memory | Accumulator | — | 64 [A5] of 32-bit entries | — | KiB | default configuration | REQ-MEM-002 | [A5] | Medium |
| SPEC-013 | Memory | DMA bandwidth to shared L2 | 16 [A6] | — | — | B/cycle | streaming copy | REQ-MEM-003 | [A6] | Medium |
| SPEC-014 | Memory | Generator scratchpad range | 16 [A5] | — | 1024 [A5] | KiB | powers of two | REQ-MEM-004 | [A5] | Medium |
| SPEC-015 | Interfaces | Host interface | — | custom instructions on the core's tightly coupled coprocessor port | — | — | ADR-0003 | REQ-IF-001 | [A4] | High |
| SPEC-016 | Interfaces | Memory interface | — | 128-bit [A6] master on the coherent system bus | — | — | shares L2 with the host | REQ-IF-002 | [A6] | High |
| SPEC-017 | Interfaces | Address translation | — | private TLB, 4 [A7] entries, host page-table walker | — | — | — | REQ-IF-003 | [A7] | Medium |
| SPEC-018 | Clock | Target clock | — | 1 [A8] | — | GHz | typical corner, 16 nm-class node | REQ-CLK-001 | [A8] | Medium |
| SPEC-019 | Area | Accelerator area | — | — | 1.5 [A9] | mm2 | after place and route, 16 nm-class node | REQ-AREA-001 | [A9] | Low |
| SPEC-020 | Power | Active power, WL-07 | — | — | 500 [A10] | mW | 1 GHz, typical corner | REQ-PWR-001 | [A10] | Low |
| SPEC-021 | Power | Idle state | — | clock-gated within 16 [A10] cycles | — | — | power-states.md | REQ-PWR-002 | [A10] | Medium |
| SPEC-022 | Software | Model import | — | ONNX models of WL-01, WL-03, WL-05 | — | — | — | REQ-SW-001 | [A4] | Medium |
| SPEC-023 | Software | Kernel interface | — | C library with matmul and convolution routines plus raw instructions | — | — | — | REQ-SW-002 | [A4] | High |
| SPEC-024 | Software | Operating system | — | Linux user space with virtual memory, overhead at most 10% [A3] | — | — | WL-08 | REQ-SW-003, REQ-PERF-006 | WL-08 | Medium |
| SPEC-025 | Software | Licence | — | BSD-style open source | — | — | — | REQ-SW-004 | [A4] | High |
| SPEC-026 | Security | Memory protection | — | every access uses the issuing process's page permissions | — | — | — | REQ-SEC-001 | [A4] | Medium |
| SPEC-027 | Debug | Performance counters | — | cycles, MACs, stalls, DMA bytes | — | — | software-readable | REQ-DBG-001 | [A4] | Medium |
| SPEC-028 | Process | Technology mapping | — | memories mapped to technology SRAM macros, no hand layout | — | — | — | REQ-PROC-001 | [A4] | Medium |
| SPEC-029 | Software | Design-space turnaround, WL-09 | — | — | 24 [A3] | h | FPGA-accelerated simulation | REQ-PERF-007 | WL-09 | Low |
| SPEC-030 | Software | Configuration report | — | per-block area, inferences/s and inferences/s/W | — | — | — | REQ-SW-005 | [A4] | Medium |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | Test-chip node | — | lab's 16 nm-class FinFET node, university MPW | — | — | ADR-0001 | REQ-PROC-002 | [A11] | Medium |
| SPEC-502 | Area | Test-chip slot, accelerator plus host-tile share | — | — | 2.0 [A9] | mm2 | floorplan | REQ-AREA-002 | [A9] | Medium |
| SPEC-503 | Clock | Bring-up clock | 500 [A8] | — | — | MHz | WL-10 bit-exact | REQ-CLK-002 | [A8] | Medium |
| SPEC-504 | Numerics | Golden-model match | — | bit-exact | — | — | every WL-10 output | REQ-NUM-004 | WL-10 | High |
| SPEC-505 | Interfaces | Bring-up IO | — | JTAG, UART, serial off-chip memory link, 18 [A12] signal pins | — | — | interfaces.md | REQ-IF-004 | [A12] | Medium |
| SPEC-506 | Debug | Debug access | — | SoC JTAG debug module | — | — | — | REQ-DBG-002 | [A12] | Medium |
| SPEC-507 | Package | Package and board | — | lab shared wire-bond package and bring-up board | — | — | — | REQ-PKG-001 | [A11] | Medium |
| SPEC-508 | Thermal | Ambient during characterisation | — | 25 [A13] | — | °C | laboratory | REQ-REL-001 | [A13] | High |
| SPEC-509 | Reliability | Characterisation scope | — | laboratory ambient only, no qualification | — | — | — | REQ-REL-001 | [A13] | High |
| SPEC-510 | Power | Accelerator share of test-chip power | — | — | 500 [A10] | mW | at the clock reached on silicon | REQ-PWR-001 | [A10] | Low |

## 5. Comparison with top competitors

From `docs/competition/scorecard.md` (top adjusted totals) and `docs/competition/benchmarks.md`.

| Metric | OURS (target) | COMP-nvidia-nvdla-2048-mac | COMP-nvidia-nvdla-32-mac | Basis |
| --- | --- | --- | --- | --- |
| MACs per cycle | 256 [A1] | 2048 [S1] | 32 [S1] | Vendor configuration table |
| Peak INT8 throughput | 512 GOPS [A2] | 4096 GOPS [S1] | 64 GOPS [S1] | Derived at 1 GHz |
| Area, 16 nm-class | at most 1.5 mm2 [A9] | 3.3 mm2 [S1] | 0.51 mm2 [S1] | Estimates, not measured |
| On-chip buffers | 256 KiB + 64 KiB [A5] | 512 KB [S1] | 128 KB [S1] | Different buffer roles |
| OS and virtual memory | yes (SPEC-024) | not documented [S1] | not documented [S1] | Datasheet-level |

## 6. Open items

- OI-01: confirm the 1 GHz [A8] target and per-block areas with S4 synthesis in the test-chip node; owner chief-architect; due G3; RISK-010.
- OI-02: confirm the TLB size against WL-08 overhead; owner chief-architect; due G3.

## 7. Revision history

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First target from SRS 0.2 and PPA budget 0.1 |

## Sources

- [S1] `docs/competition/competitors.md` r1 (NVDLA primer figures: 2048 and 32 MAC configurations, buffers, 16 nm area estimates).

## Assumptions

- [A1] Array size from REQ-PERF-001 (SRS sizing, section 4).
- [A2] Peak = 256 MACs x 2 operations x 1 GHz = 512 GOPS (0.512 TOPS).
- [A3] Workload targets from WL-01 to WL-09 via the SRS.
- [A4] Qualitative values from the SRS rows and ADR-0002 and ADR-0003.
- [A5] Memory sizes and ranges from REQ-MEM-001, REQ-MEM-002, REQ-MEM-004.
- [A6] 128-bit bus, 16 bytes per cycle, from REQ-MEM-003 and REQ-IF-002.
- [A7] TLB size from REQ-IF-003.
- [A8] Clocks from REQ-CLK-001 and REQ-CLK-002.
- [A9] Area caps from REQ-AREA-001 and REQ-AREA-002.
- [A10] Power from REQ-PWR-001 and REQ-PWR-002.
- [A11] Test-chip node and package from ADR-0001 and REQ-PKG-001.
- [A12] Bring-up IO from interfaces.md.
- [A13] Laboratory ambient of 25 °C from REQ-REL-001.
