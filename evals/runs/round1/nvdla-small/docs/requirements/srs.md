# System requirements specification: Lynx open inference accelerator

**Product:** Lynx open CNN inference accelerator IP, smallest configuration
**Revision:** 0.3
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/requirements/prd.md`, `docs/business/mrd.md`, `docs/business/workload-catalogue.md`

## 1. Scope and profiles

- **Production** (`[Prod]`): the smallest configuration of the open soft IP, characterised by reference synthesis in a 28 nm-class process [A1].
- **Pilot** (`[Pilot]`): the same RTL on the FPGA reference platform (ADR-0001). It proves the RTL, driver and compiler, not ASIC PPA.
- **Both** (`[Both]`): one requirement that binds the pilot and the release alike.

## 2. Conventions

- One `shall` per row; numbers carry `[S#]` or `[A#]`; workload conditions come from the `WL-` ID.
- Detail lives in `interfaces.md`, `power-states.md`, `ppa-budget.md` and `target-spec-sheet.md`; one number lives in one place.
- Status: rows accepted by the chief-architect are `Approved`.

## 3. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] MobileNet frame rate | The production configuration shall classify WL-01 images at no less than 30 [A2] frames/s at the 500 [A3] MHz reference clock. | Live IoT camera classification (MR-001). | PR-001 | chief-architect | Must | >= 30 [A2] frames/s on WL-01 in cycle-accurate simulation at 500 [A3] MHz | Simulation | Frozen |
| REQ-PERF-002 | [Prod] ResNet-50 frame rate | The production configuration shall classify WL-03 images at no less than 5 [A2] frames/s at the 500 [A3] MHz reference clock. | Reference classification network (MR-001). | PR-002 | chief-architect | Must | >= 5 [A2] frames/s on WL-03 in cycle-accurate simulation | Simulation | Frozen |
| REQ-PERF-003 | [Prod] Detection frame rate | The production configuration shall run WL-05 at no less than 5 [A2] frames/s at the 500 [A3] MHz reference clock. | Event-triggered smart cameras (MR-002). | PR-003 | chief-architect | Must | >= 5 [A2] frames/s on WL-05 in cycle-accurate simulation | Simulation | Frozen |
| REQ-PERF-004 | [Prod] MAC array size | The production configuration shall provide 64 [A4] INT8 multiply-accumulate units per cycle. | Smallest array that meets REQ-PERF-002 at the reference clock (sizing in section 4) (MR-001, MR-004). | PR-001, PR-002, PR-005 | chief-architect | Must | = 64 [A4] MACs per cycle by RTL parameter inspection | Inspection | Frozen |
| REQ-PERF-005 | [Pilot] FPGA forward pass | The pilot shall complete one WL-09 forward pass in no more than 50000 [A5] accelerator clock cycles. | Proves the data path end to end on FPGA (MR-008). | PR-014 | chief-architect | Must | <= 50000 [A5] cycles measured by the performance counter | Test | Frozen |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Both] Data formats | The device shall compute with INT8 weights and activations and accumulate in at least 32 [A6] bits. | Cheapest precision that keeps CNN accuracy (MR-003, ADR-0002). | PR-004 | chief-architect | Must | pass: operator tests at INT8 with >= 32 [A6]-bit accumulators match the golden model | Simulation | Frozen |
| REQ-NUM-002 | [Prod] Accuracy versus FP32 | The production configuration shall keep WL-02, WL-04 and WL-06 accuracy within their workload targets. | 8-bit must not cost visible quality (MR-003). | PR-004 | chief-architect | Must | top-1 >= 99% [A2] of FP32 on WL-02 and WL-04; mAP >= 98% [A2] on WL-06, golden-model runs | Test | Frozen |
| REQ-NUM-003 | [Pilot] Bit-exact | The pilot shall produce outputs bit-exact with the golden model for every WL-09 test vector. | Proof method of the pilot (MR-008). | PR-014 | chief-architect | Must | pass: every vector matches bit for bit | Demonstration | Frozen |
| REQ-NUM-004 | [Both] Operator set | The device shall execute convolution (including depthwise), fully connected, max and average pooling, ReLU, element-wise add and folded batch normalisation in hardware. | WL-01, WL-03 and WL-05 use only these operators (MR-001, MR-002). | PR-001, PR-002, PR-003 | chief-architect | Must | pass: no operator of WL-01, WL-03 or WL-05 falls back to the host CPU | Simulation | Frozen |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] On-chip buffer | The production configuration shall hold 128 [A7] KB of on-chip SRAM for weights and activations. | Smallest buffer that keeps WL-01 traffic under the WL-08 cap (MR-004, MR-005). | PR-005, PR-006 | chief-architect | Must | = 128 [A7] KB by RTL parameter inspection | Inspection | Frozen |
| REQ-MEM-002 | [Prod] DRAM traffic | The production configuration shall move no more than 20 [A8] MB to and from DRAM per WL-01 frame. | Shared DRAM is scarce in IoT SoCs (MR-005). | PR-006 | chief-architect | Must | <= 20 [A8] MB per frame counted on the memory port in simulation | Simulation | Frozen |
| REQ-MEM-003 | [Prod] Sustained bandwidth | The production configuration shall need no more than 1.0 [A9] GB/s of sustained DRAM bandwidth at the REQ-PERF-001 to REQ-PERF-003 operating points. | Leaves most of a low-cost LPDDR interface to the host (MR-005). | PR-006 | chief-architect | Should | <= 1.0 [A9] GB/s by the bandwidth tree in ppa-budget.md | Analysis | Frozen |

### AREA: area

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Prod] IP area | The production configuration shall occupy no more than 0.6 [A10] mm² in the 28 nm-class reference process, buffer included. | Fits a low-cost IoT SoC (MR-004). | PR-005 | chief-architect | Must | <= 0.6 [A10] mm² from reference synthesis plus SRAM compiler data | Analysis | Frozen |
| REQ-AREA-002 | [Pilot] FPGA resources | The pilot shall use no more than 150000 [A11] LUTs of the reference FPGA. | Leaves room for the host interconnect on the board (MR-008). | PR-014 | chief-architect | Should | <= 150000 [A11] LUTs in the FPGA utilisation report | Inspection | Frozen |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Active power | The production configuration shall draw no more than 100 [A12] mW averaged over a WL-01 run at 30 [A2] frames/s. | Always-on camera budget (MR-011). | PR-012 | chief-architect | Should | <= 100 [A12] mW by gate-level power analysis, typical corner | Analysis | Frozen |
| REQ-PWR-002 | [Prod] Energy per inference | The production configuration shall deliver at least 300 [A2] WL-01 inferences per joule at the IP boundary. | Battery budget (MR-011). | PR-012 | chief-architect | Should | >= 300 [A2] inferences/J, derived from REQ-PWR-001 analysis | Analysis | Frozen |
| REQ-PWR-003 | [Prod] Power states | The production configuration shall implement the states in docs/requirements/power-states.md. | Idle cameras must not burn active power (MR-011). | PR-012 | chief-architect | Should | pass: each state and transition in power-states.md reached in simulation | Simulation | Frozen |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Prod] Core clock | The production configuration shall meet timing at a core clock of at least 500 [A3] MHz in the 28 nm-class reference process, typical corner. | The frame-rate rows assume it (MR-001). | PR-001, PR-002, PR-003 | chief-architect | Must | setup slack >= 0 at 500 [A3] MHz, typical corner | Analysis | Frozen |
| REQ-CLK-002 | [Both] Clock domains | The device shall run its core and its register interface in separate clock domains with synchronised crossings. | The SoC's peripheral bus runs slower than the core (MR-006). | PR-007 | chief-architect | Should | pass: clock-domain-crossing check reports no unsynchronised path | Analysis | Frozen |
| REQ-CLK-003 | [Pilot] FPGA clock | The pilot shall run at a core clock of at least 100 [A13] MHz on the reference FPGA. | Keeps WL-09 runs short on the board (MR-008). | PR-014 | chief-architect | Should | timing met at 100 [A13] MHz in the FPGA build | Test | Frozen |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Both] Memory master | The device shall reach memory through one AMBA AXI4 master port with a 64 [A14] bit data bus. | Standard SoC interconnect, shared DRAM (MR-005, MR-006, ADR-0003). | PR-006, PR-007 | requirements-engineer | Must | pass: AXI4 protocol checker clean in simulation and on FPGA | Simulation | Frozen |
| REQ-IF-002 | [Both] Register slave | The device shall expose its registers through one AMBA APB slave port with a 32 [A14] bit data bus. | Host CPU programs and schedules every layer (MR-006, ADR-0003). | PR-007 | requirements-engineer | Must | pass: APB protocol checker clean; every register reads back | Simulation | Frozen |
| REQ-IF-003 | [Both] Interrupt | The device shall raise one level-sensitive interrupt to the host when a programmed task completes or faults. | Host scheduling without polling (MR-006). | PR-007 | requirements-engineer | Must | pass: interrupt asserted within 16 [A15] core cycles of task completion | Simulation | Frozen |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Both] Linux driver | The release shall include an open Linux kernel driver and user-space runtime that submit compiled networks to the device. | Host CPU schedules work; open stack (MR-006, MR-007). | PR-007, PR-008 | product-manager | Must | pass: driver runs WL-09 on the FPGA platform | Demonstration | Frozen |
| REQ-SW-002 | [Prod] Caffe import | The compiler shall convert Caffe models of WL-01, WL-03 and WL-05 into device programs without hand-written kernels. | Framework import (MR-010). | PR-011 | product-manager | Should | pass: all three networks compile and run in simulation | Demonstration | Frozen |
| REQ-SW-003 | [Both] Release contents | The release shall publish RTL, verification environment, documentation and software under a permissive licence with a patent grant. | Openness is the product (MR-007). | PR-008 | product-manager | Must | pass: release audit finds every item and the licence text | Inspection | Frozen |
| REQ-SW-004 | [Prod] Configurability | The RTL shall take the MAC count and buffer size as build parameters. | Integrators trade area for performance (MR-009). | PR-010 | product-manager | Should | pass: two configurations build and pass the regression | Demonstration | Frozen |

### PROC: process

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Prod] Process independence | The production RTL shall synthesise with any standard-cell library and single-port SRAM compiler, with no other hard macros. | No foundry is assumed (MR-008). | PR-009 | chief-architect | Must | pass: synthesis completes on two different libraries without RTL changes | Inspection | Frozen |
| REQ-PROC-002 | [Pilot] FPGA target | The pilot shall build for the reference FPGA board with the vendor's standard flow. | FPGA reference flow is a success criterion (MR-008). | PR-009, PR-014 | cad-engineer | Must | pass: bitstream builds and loads on the board | Demonstration | Frozen |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Both] Counters and status | The device shall expose cycle, stall and memory-traffic counters and a status register through the register interface. | Integrators tune networks (MR-012). | PR-013 | requirements-engineer | Could | pass: counters match simulation within 1 [A15] count per task | Simulation | Frozen |

### SEC: security

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Prod] Confined memory access | The device shall drive the AXI protection signals from a driver-programmed register so that the SoC's firewall or IOMMU can confine its accesses. | The accelerator shares DRAM with the host (MR-005). | PR-006 | chief-architect | Should | pass: protection signals follow the register in simulation | Simulation | Frozen |

## 4. Sizing used by REQ-PERF-004 and REQ-MEM-003

Sustained compute needed = 19.3 GMAC/s, set by WL-03 [A16]. With 64 [A4] MACs at 500 [A3] MHz and 65% [A17] array utilisation the configuration sustains 64 × 0.5 × 0.65 = 20.8 GMAC/s [A3][A4][A17], above the need. Peak compute is 64 × 2 × 0.5 = 64 GOPS [A3][A4]. Bandwidth: WL-01 at 30 frames/s [A2] and the 20 MB cap [A8] give at most 0.6 GB/s [A2][A8]; the 1.0 GB/s cap [A9] covers WL-03 and WL-05 as well.

## 5. Change control

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First draft from PRD 0.1 | none |
| 0.2 | 2026-12-14 | Rows accepted by the chief-architect set to Approved | none |
| 0.3 | 2026-12-14 | Approved rows set to Frozen before the G2 record | none |

## 6. Withdrawn requirements

None yet.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1 (WL targets and sizing check).

## Assumptions

- [A1] 28 nm-class process as the reference for area, power and timing analysis; the IP itself is process-agnostic.
- [A2] Targets copied from the workload catalogue [S1] and the PRD.
- [A3] 500 MHz reference core clock: a low-power 28 nm-class library at the typical corner reaches it for a short MAC pipeline (chief-architect estimate, ADR-0002).
- [A4] 64 MACs: smallest power-of-two array that meets WL-03 at [A3] and [A17].
- [A5] Pilot cycle budget for LeNet-5: about 0.42 M multiply-adds ÷ 64 MACs plus load and read-back overheads.
- [A6] 32-bit accumulators avoid overflow for 8-bit operands over the deepest WL-03 reduction.
- [A7] 128 KB buffer: holds a band of input rows plus one weight block for the WL-01 layers (chief-architect estimate).
- [A8] DRAM traffic cap copied from WL-08 [S1].
- [A9] Sustained bandwidth cap with margin over the WL-01 need.
- [A10] Area cap from PR-005.
- [A11] Pilot LUT cap: under half of a high-end FPGA of the time.
- [A12] Active power from WL-07: 30 frames/s at 300 inferences/J.
- [A13] FPGA core clock for the pilot.
- [A14] Bus widths: 64-bit AXI matches common IoT SoC interconnects; 32-bit APB matches common peripheral buses.
- [A15] Latency and counter tolerances chosen by the requirements engineer for testability.
- [A16] Sizing check of the workload catalogue [S1].
- [A17] 65% average array utilisation on WL-03 convolutions; to confirm with the S4 performance model.
