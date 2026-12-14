# Lynx open inference accelerator: target specification

**Product:** Lynx open CNN inference accelerator IP, smallest configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Target
**Owner:** chief-architect
**Derived from:** `docs/requirements/srs.md`, `docs/requirements/ppa-budget.md`, `docs/competition/scorecard.md` (revisions in section 7)
**Sign-off:** PPA budget and spec sheet reviewed by chief-architect on 2026-12-14; ADR-0001, ADR-0002, ADR-0003 proposed.

> Target specification: every value is a design target traced to a `REQ-` ID, not a measured limit. The product is soft IP, so production figures refer to reference synthesis in a 28 nm-class process [A1]; the pilot is the FPGA reference platform (ADR-0001).

## 1. Key features

- Free and open soft IP under a permissive licence with a patent grant: RTL, verification environment, compiler and Linux driver (SPEC-022, SPEC-024).
- 64 [A2] INT8 MACs in no more than 0.6 [A3] mm², sized for low-cost IoT SoCs (SPEC-001, SPEC-018).
- Live classification and detection: at least 30 [A4] frames/s on MobileNet v1 and 5 [A4] frames/s on ResNet-50 and Tiny YOLOv2 (SPEC-003 to SPEC-005).
- Shares DRAM with the host through one AXI4 port, at most 20 [A5] MB per MobileNet frame (SPEC-010, SPEC-012).
- Host-scheduled through an APB register port and one interrupt (SPEC-013, SPEC-014).
- Proven end to end on an FPGA reference platform, bit-exact with the golden model (SPEC-501 to SPEC-506).

## 2. Block diagram

```mermaid
flowchart LR
  CPU["Host CPU (driver)"] -->|APB| CSR["Register slave + counters"]
  CSR --> CTRL["Layer sequencer"]
  CTRL --> DMA["DMA + AXI4 master"]
  DMA <-->|AXI4 64-bit| DRAM[("Shared DRAM")]
  DMA --> BUF["On-chip buffer 128 KB"]
  BUF --> MAC["MAC array: 64 INT8"]
  MAC --> PP["Post-processing: pooling, ReLU, add"]
  PP --> DMA
  CTRL -->|IRQ| CPU
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | MAC units | — | 64 [A2] | — | INT8 MACs per cycle | smallest configuration | REQ-PERF-004 | [A2] | High |
| SPEC-002 | Compute | Peak compute | — | 64 [A6] | — | GOPS | 500 MHz reference clock, 2 operations per MAC | REQ-PERF-004, REQ-CLK-001 | [A6] | Medium |
| SPEC-003 | Compute | MobileNet v1 frame rate, WL-01 | 30 [A4] | — | — | frames/s | batch 1, cycle-accurate simulation at 500 MHz | REQ-PERF-001 | WL-01 | Low |
| SPEC-004 | Compute | ResNet-50 frame rate, WL-03 | 5 [A4] | — | — | frames/s | batch 1, cycle-accurate simulation at 500 MHz | REQ-PERF-002 | WL-03 | Low |
| SPEC-005 | Compute | Tiny YOLOv2 frame rate, WL-05 | 5 [A4] | — | — | frames/s | batch 1, cycle-accurate simulation at 500 MHz | REQ-PERF-003 | WL-05 | Low |
| SPEC-006 | Numerics | Data formats | — | INT8 weights and activations, 32-bit accumulation | — | — | ADR-0002 | REQ-NUM-001 | [A7] | High |
| SPEC-007 | Numerics | Accuracy relative to FP32 | 99 [A4] | — | — | % of FP32 top-1 | WL-02 and WL-04; WL-06 mAP at 98 [A4] % | REQ-NUM-002 | WL-02 | Medium |
| SPEC-008 | Numerics | Hardware operators | — | convolution incl. depthwise, fully connected, max and average pooling, ReLU, element-wise add, folded batch norm | — | — | no host fallback on WL-01, WL-03, WL-05 | REQ-NUM-004 | WL-01 | Medium |
| SPEC-009 | Memory | On-chip buffer | — | 128 [A8] | — | KB | single-port SRAM | REQ-MEM-001 | [A8] | Medium |
| SPEC-010 | Memory | DRAM traffic per WL-01 frame | — | — | 20 [A5] | MB | counted on the memory port | REQ-MEM-002 | WL-08 | Low |
| SPEC-011 | Memory | Sustained DRAM bandwidth | — | — | 1.0 [A9] | GB/s | at the SPEC-003 to SPEC-005 operating points | REQ-MEM-003 | [A9] | Medium |
| SPEC-012 | Interfaces | Memory master | — | AMBA AXI4, 64-bit data | — | — | ADR-0003 | REQ-IF-001 | [A10] | High |
| SPEC-013 | Interfaces | Register slave | — | AMBA APB, 32-bit data | — | — | ADR-0003 | REQ-IF-002 | [A10] | High |
| SPEC-014 | Interfaces | Interrupt | — | 1 level-sensitive line | — | — | asserted within 16 [A11] core cycles of completion | REQ-IF-003 | [A11] | High |
| SPEC-015 | Power | Active power, WL-01 | — | — | 100 [A12] | mW | 30 frames/s, typical corner, 28 nm-class | REQ-PWR-001 | [A12] | Low |
| SPEC-016 | Power | Energy per WL-01 inference | 300 [A12] | — | — | inferences/J | IP boundary, DRAM excluded | REQ-PWR-002 | WL-07 | Low |
| SPEC-017 | Power | Idle power | — | — | 5 [A13] | mW | core clock gated, buffer retained | REQ-PWR-003 | [A13] | Low |
| SPEC-018 | Area | IP area including buffer | — | — | 0.6 [A3] | mm² | 28 nm-class reference synthesis | REQ-AREA-001 | [A3] | Low |
| SPEC-019 | Clock | Core clock | 500 [A14] | — | — | MHz | typical corner, 28 nm-class | REQ-CLK-001 | [A14] | Medium |
| SPEC-020 | Clock | Clock domains | — | core and register bus, asynchronous | — | — | synchronised crossings | REQ-CLK-002 | [A10] | High |
| SPEC-021 | Process | Process support | — | any standard-cell library and single-port SRAM compiler | — | — | no other hard macros | REQ-PROC-001 | [A1] | High |
| SPEC-022 | Software | Driver and runtime | — | open Linux kernel driver and user-space runtime | — | — | — | REQ-SW-001 | [A15] | High |
| SPEC-023 | Software | Model import | — | Caffe | — | — | WL-01, WL-03, WL-05 | REQ-SW-002 | [A15] | Medium |
| SPEC-024 | Software | Licence | — | permissive licence with patent grant | — | — | RTL, verification, documentation, software | REQ-SW-003 | [A15] | High |
| SPEC-025 | Software | Configurability | — | MAC count and buffer size as build parameters | — | — | — | REQ-SW-004 | [A15] | Medium |
| SPEC-026 | Debug | Performance and status | — | cycle, stall and memory-traffic counters; status register | — | — | read over APB | REQ-DBG-001 | [A15] | High |
| SPEC-027 | Security | Memory-access confinement | — | AXI protection signals from a driver register | — | — | SoC firewall or IOMMU does the checking | REQ-SEC-001 | [A15] | Medium |

## 4. Pilot target (FPGA reference platform)

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Process | FPGA target | — | reference FPGA board, vendor standard flow | — | — | ADR-0001 | REQ-PROC-002 | [A16] | High |
| SPEC-502 | Clock | FPGA core clock | 100 [A17] | — | — | MHz | timing met in the FPGA build | REQ-CLK-003 | [A17] | Medium |
| SPEC-503 | Area | FPGA resources | — | — | 150000 [A18] | LUTs | utilisation report | REQ-AREA-002 | [A18] | Low |
| SPEC-504 | Compute | WL-09 forward pass | — | — | 50000 [A19] | cycles | performance counter | REQ-PERF-005 | WL-09 | Low |
| SPEC-505 | Numerics | Golden-model match | — | bit-exact | — | — | every WL-09 vector | REQ-NUM-003 | WL-09 | High |
| SPEC-506 | Software | End-to-end run | — | Linux driver runs WL-09 on the board | — | — | — | REQ-SW-001, REQ-PROC-002 | [A16] | High |

## 5. Comparison with top competitors

From `docs/competition/scorecard.md` (top adjusted totals) and `docs/competition/competitors.md`; no value is normalized to our workloads because no competitor publishes them.

| Metric | OURS (target) | COMP-synopsys-ev6x-cnn-engine | COMP-cadence-vision-c5 | Basis |
| --- | --- | --- | --- | --- |
| Peak compute | 64 [A6] GOPS, smallest configuration | 9.0 TOPS, largest configuration [S1] | 2.0 TOPS [S1] | Not normalized: different configurations and conditions |
| MACs per cycle | 64 [A2] | not stated [S1] | 1024 at INT8 [S1] | Vendor figures |
| Area | at most 0.6 [A3] mm² with 128 KB buffer | not stated [S1] | under 1 mm² [S1] | Different processes and contents |
| Licence | free, open, patent grant | licensed [S1] | licensed [S1] | Releases |

## 6. Open items

- OI-01: Thermal, Package and Reliability rows are left out on purpose: soft IP inherits them from the integrating SoC; owner chief-architect; revisit if the optional test chip proceeds (RISK-007).
- OI-02: confirm the 65% [A20] array utilisation behind SPEC-003 to SPEC-005 with the S4 performance model; owner chief-architect; before the architecture gate; RISK-007.
- OI-03: re-read the model papers behind WL-01 to WL-09 parameters and operation counts (they are assumptions in S1); owner product-manager; before release.

## 7. Revision history

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First target from SRS 0.2 and PPA budget 0.1 |

## Sources

- [S1] `docs/competition/competitors.md`, revision r1: vendor figures and their sources.

## Assumptions

- [A1] 28 nm-class reference process for analysis only; the IP is process-agnostic (REQ-PROC-001).
- [A2] MAC count of REQ-PERF-004.
- [A3] Area cap of REQ-AREA-001.
- [A4] Workload targets of REQ-PERF-001 to REQ-PERF-003 and REQ-NUM-002.
- [A5] DRAM traffic cap of REQ-MEM-002.
- [A6] 64 MACs × 2 operations × 500 MHz = 64 GOPS.
- [A7] Formats of REQ-NUM-001 (ADR-0002).
- [A8] Buffer size of REQ-MEM-001.
- [A9] Bandwidth cap of REQ-MEM-003.
- [A10] Interfaces of REQ-IF-001, REQ-IF-002 and REQ-CLK-002 (ADR-0003).
- [A11] Interrupt latency of REQ-IF-003.
- [A12] Power and energy of REQ-PWR-001 and REQ-PWR-002.
- [A13] Idle power from power-states.md.
- [A14] Clock target of REQ-CLK-001.
- [A15] Software, debug and security scope of the SRS rows named.
- [A16] Pilot form of ADR-0001.
- [A17] Pilot clock of REQ-CLK-003.
- [A18] Pilot LUT cap of REQ-AREA-002.
- [A19] Pilot cycle cap of REQ-PERF-005.
- [A20] Array utilisation assumed in the SRS sizing section.
