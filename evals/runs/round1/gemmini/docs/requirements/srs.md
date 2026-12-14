# System requirements specification: Heron accelerator generator

**Product:** Heron open DNN accelerator generator and its default configuration
**Revision:** 1.0
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/requirements/prd.md`, `docs/business/mrd.md` r2, `docs/business/workload-catalogue.md` r1

## 1. Scope and profiles

- **Production** (`[Prod]`): the released generator and its default configuration, verified in RTL and FPGA-accelerated simulation.
- **Pilot** (`[Pilot]`): the default configuration taped out on the lab's shared research test chip on a 16 nm-class FinFET node [A6] (ADR-0001). The harness's open-PDK pilot tile does not apply.
- **Both** (`[Both]`): one requirement that binds the released default configuration and the test-chip instance alike.

## 2. Conventions

- IDs `REQ-<AREA>-NNN`; one `shall` per row; numbers tagged; workload conditions come from `WL-` IDs.
- Numerics, host-interface and test-chip decisions: ADR-0002, ADR-0003, ADR-0001. Detail files: `interfaces.md`, `power-states.md`, `ppa-budget.md`, `target-spec-sheet.md`.

## 3. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Both] Array size of the default configuration | The default configuration shall contain a 16 by 16 [A1] array of INT8 multiply-accumulate processing elements, 256 [A1] MACs per cycle. | Sized from the WL-01 speedup target (section 4) (MR-007). | PR-007 | chief-architect | Must | MACs per cycle = 256 [A1] in the generated configuration | Inspection | Frozen |
| REQ-PERF-002 | [Prod] ResNet-50 end-to-end speedup | The default configuration shall run WL-01 end to end at least 100 [A2] times faster than the host core alone. | Brief's success criterion (MR-007). | PR-007 | chief-architect | Must | speedup >= 100x [A2] on WL-01 in FPGA-accelerated simulation | Simulation | Frozen |
| REQ-PERF-003 | [Prod] MobileNetV2 end-to-end speedup | The default configuration shall run WL-03 end to end at least 20 [A2] times faster than the host core alone. | Depthwise layers map poorly to the array (MR-007). | PR-008 | chief-architect | Should | speedup >= 20x [A2] on WL-03 | Simulation | Frozen |
| REQ-PERF-004 | [Prod] BERT-base end-to-end speedup | The default configuration shall run WL-05 end to end at least 50 [A2] times faster than the host core alone. | Transformer encoders in scope (MR-015). | PR-009 | chief-architect | Should | speedup >= 50x [A2] on WL-05 | Simulation | Frozen |
| REQ-PERF-005 | [Both] GEMM utilisation | The default configuration shall keep at least 90% [A3] of its processing elements busy on WL-07. | Shows the dataflow, not tiling edges (MR-005). | PR-005 | chief-architect | Must | utilisation >= 90% [A3] on WL-07 | Simulation | Frozen |
| REQ-PERF-006 | [Prod] OS and virtual-memory overhead | The default configuration shall run WL-08 under Linux with virtual memory no more than 10% [A4] slower than bare metal. | System effects must not swamp results (MR-003). | PR-003 | chief-architect | Must | slowdown <= 10% [A4] on WL-08 | Simulation | Frozen |
| REQ-PERF-007 | [Prod] Design-space turnaround | The generator flow shall return a WL-09 end-to-end result for a new configuration within 24 [A5] hours. | Sweeps of tens of points per month (MR-009). | PR-011 | chief-architect | Should | turnaround <= 24 h [A5] | Demonstration | Frozen |
| REQ-PERF-008 | [Both] Selectable dataflow | The generator shall support weight-stationary and output-stationary dataflows in one configuration, chosen per operation by software. | Dataflow comparison is a research use case (MR-012). | PR-001 | chief-architect | Should | pass: WL-07 runs bit-exact in both dataflows | Simulation | Frozen |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Both] Target clock | The default configuration shall meet timing at 1 [A6] GHz in the typical corner of the 16 nm-class test-chip node. | Matches the host tile clock so the speedup is not clock-limited (MR-007). | PR-007 | chief-architect | Must | setup slack >= 0 at 1 GHz [A6], typical corner | Analysis | Frozen |
| REQ-CLK-002 | [Pilot] Silicon clock at bring-up | The test-chip instance shall run WL-10 correctly at a clock of at least 500 [A7] MHz. | Bring-up margin below the timing target (MR-014). | PR-014 | chief-architect | Should | pass: WL-10 bit-exact at >= 500 MHz [A7] | Test | Frozen |
| REQ-CLK-003 | [Both] Clock domain | The accelerator shall run in the clock domain of its host tile. | No clock crossing on the coprocessor port (MR-002). | PR-002 | chief-architect | Could | pass: no clock-domain crossing between host port and accelerator | Inspection | Frozen |

### AREA: area

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Both] Accelerator area | The default configuration shall occupy no more than 1.5 [A8] mm2 in the 16 nm-class node. | Leaves room for the host-tile share in the 2 mm2 slot (MR-006). | PR-006 | chief-architect | Must | area <= 1.5 mm2 [A8] after place and route | Analysis | Frozen |
| REQ-AREA-002 | [Pilot] Test-chip slot | The test-chip instance and its host-tile share shall fit the lab's 2 [A9] mm2 slot. | Shared shuttle budget (MR-006). | PR-006 | chief-architect | Must | pass: floorplan area <= 2 mm2 [A9] | Inspection | Frozen |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Both] Scratchpad | The default configuration shall provide a 256 [A10] KiB software-managed scratchpad in 4 [A10] banks for INT8 inputs and weights. | Double-buffers ResNet-50 tiles (section 4) (MR-007). | PR-007 | chief-architect | Must | capacity = 256 KiB [A10], 4 banks [A10] | Inspection | Frozen |
| REQ-MEM-002 | [Both] Accumulator | The default configuration shall provide a 64 [A11] KiB accumulator memory of 32-bit [A11] entries. | Holds one output tile of 1024 [A11] rows by 16 columns (MR-007). | PR-007 | chief-architect | Must | capacity = 64 KiB [A11] of 32-bit entries | Inspection | Frozen |
| REQ-MEM-003 | [Both] DMA bandwidth | The accelerator shall move at least 16 [A12] bytes per cycle between the shared L2 cache and the scratchpad. | One array row per cycle; WL-01 needs far less on average (section 4) (MR-003). | PR-007 | chief-architect | Must | sustained >= 16 B/cycle [A12] on a streaming copy in simulation | Simulation | Frozen |
| REQ-MEM-004 | [Prod] Configurable memories | The generator shall accept scratchpad capacities from 16 [A13] KiB to 1024 [A13] KiB in powers of two. | Memory sizing is a design-space axis (MR-001). | PR-001 | chief-architect | Should | pass: both end points generate and pass the regression | Demonstration | Frozen |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Both] Data types | The default configuration shall multiply INT8 inputs by INT8 weights and accumulate in 32-bit [A14] integers. | Common inference format of the period (ADR-0002) (MR-008). | PR-010 | chief-architect | Must | pass: operator tests pass for INT8 by INT8 into INT32 [A14] | Simulation | Frozen |
| REQ-NUM-002 | [Both] On-chip post-processing | The accelerator shall apply per-layer scaling to INT8, ReLU and max-pooling on chip. | Keeps host-side work small (RISK-010) (MR-007). | PR-007 | chief-architect | Should | pass: WL-01 runs with no host-side scaling, ReLU or max-pool | Simulation | Frozen |
| REQ-NUM-003 | [Prod] Accuracy | The software stack shall keep WL-01 top-1 accuracy within 1.0 [A15] point of FP32. | Quantisation must not change conclusions (MR-008). | PR-010 | chief-architect | Must | loss <= 1.0 point [A15] on WL-02 | Simulation | Frozen |
| REQ-NUM-004 | [Both] Golden model | The accelerator shall produce outputs bit-exact with the functional golden model on WL-10. | Verification and bring-up method (MR-014). | PR-014 | chief-architect | Must | pass: every WL-10 output matches | Simulation | Frozen |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Both] Coprocessor port | The accelerator shall receive commands as custom instructions over the host core's tightly coupled coprocessor port (interfaces.md). | Brief's attachment constraint (ADR-0003) (MR-002). | PR-002 | requirements-engineer | Must | pass: command and response handshake passes the port's protocol tests | Simulation | Frozen |
| REQ-IF-002 | [Both] System-bus DMA | The accelerator shall read and write memory through a 128-bit [A12] master port on the SoC's coherent system bus to the shared L2. | Shares caches and bandwidth with the host (MR-003). | PR-003 | requirements-engineer | Must | pass: DMA traffic is coherent with host caches in simulation | Simulation | Frozen |
| REQ-IF-003 | [Both] Address translation | The accelerator shall translate virtual addresses through a private TLB of 4 [A16] entries backed by the host's page-table walker. | Virtual memory under an OS (MR-003). | PR-003 | requirements-engineer | Must | pass: WL-08 runs with paging enabled and correct results | Simulation | Frozen |
| REQ-IF-004 | [Pilot] Test-chip IO | The test chip shall expose JTAG debug, a UART and a serial off-chip memory link for bring-up. | Bring-up without a large package (MR-014). | PR-014 | requirements-engineer | Should | pass: pin list in interfaces.md fits the lab package | Inspection | Frozen |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Prod] Model import | The software stack shall import ONNX [A17] models of WL-01, WL-03 and WL-05 and offload supported layers to the accelerator. | Real models from a standard exchange format (MR-004). | PR-004 | product-manager | Must | pass: all three networks run end to end from ONNX files | Demonstration | Frozen |
| REQ-SW-002 | [Prod] C library | The software stack shall provide a C library with matrix-multiply and convolution routines and direct access to the accelerator instructions. | Hand-written kernels (MR-005). | PR-005 | product-manager | Must | pass: WL-07 written against the library meets REQ-PERF-005 | Demonstration | Frozen |
| REQ-SW-003 | [Prod] Linux user space | The software stack shall drive the accelerator from Linux user processes. | OS coexistence (MR-003). | PR-003 | product-manager | Must | pass: WL-08 runs as a Linux user process | Demonstration | Frozen |
| REQ-SW-004 | [Prod] Licence | The generator and software shall carry a permissive BSD-style [A18] open-source licence. | Academic and industry adoption (MR-011). | PR-013 | product-manager | Must | pass: licence file is BSD-style [A18] | Inspection | Frozen |
| REQ-SW-005 | [Prod] Configuration report | The generator flow shall report per-block area and ResNet-50 inferences/s and inferences/s/W for each configuration. | Credible design-space results (MR-010, MR-016). | PR-012 | product-manager | Should | pass: report present for 3 [A19] configurations | Demonstration | Frozen |
| REQ-SW-006 | [Prod] Course material | The project shall publish lab exercises for the generator and simulation flow. | Course adoption (MR-013). | PR-015 | product-manager | Could | pass: 2 [A19] exercises run from the documentation alone | Demonstration | Frozen |

### SEC: security

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Both] Memory protection | The accelerator shall perform every memory access with the page permissions of the issuing process. | An accelerator must not bypass OS protection (MR-003). | PR-003 | chief-architect | Must | pass: accesses to unmapped or read-only pages raise a fault to the host | Simulation | Frozen |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Both] Active power | The default configuration shall draw no more than 500 [A20] mW on WL-07 at 1 [A6] GHz in the typical corner. | Fits the test chip's power share (MR-006). | PR-016 | chief-architect | Should | power <= 500 mW [A20] by post-layout power analysis | Analysis | Frozen |
| REQ-PWR-002 | [Both] Idle clock gating | The accelerator shall gate its array and memory clocks when no command is queued (power-states.md). | Saves power while the host runs layers (MR-006). | PR-016 | chief-architect | Could | pass: clock-gating enable observed within 16 [A21] cycles of an empty queue | Simulation | Frozen |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Both] Performance counters | The accelerator shall expose cycle, MAC, stall and DMA-byte counters readable by software. | Design-space results need measured breakdowns (MR-010). | PR-012 | requirements-engineer | Should | pass: counters match a simulation trace within 1% [A22] | Simulation | Frozen |
| REQ-DBG-002 | [Pilot] Debug access | The test-chip instance shall be observable through the SoC's JTAG debug module. | Silicon bring-up (MR-014). | PR-014 | requirements-engineer | Should | pass: host reads accelerator status over JTAG at bring-up | Test | Frozen |

### PKG: package

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Pilot] Package and board | The test chip shall use the lab's shared wire-bond package and bring-up board. | Shared shuttle budget (MR-006). | PR-014 | requirements-engineer | Must | pass: design submitted in the lab's package template | Inspection | Frozen |

### REL: reliability

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Pilot] Characterisation conditions | The test chip shall be characterised at laboratory ambient of 25 [A23] °C only. | Research chip, not a product (MR-014). | PR-014 | requirements-engineer | Could | pass: bring-up report states the ambient temperature | Inspection | Frozen |

### PROC: process

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Prod] Technology independence | The generator shall map its memories to technology SRAM macros through a configurable macro-mapping step with no hand layout. | Users target different nodes (MR-001). | PR-001 | chief-architect | Must | pass: default configuration maps to 2 [A24] different nodes' macros | Demonstration | Frozen |
| REQ-PROC-002 | [Pilot] Test-chip node | The test-chip instance shall be built on the lab's 16 nm-class FinFET node chosen in ADR-0001. | Lab's tapeout channel (MR-006). | PR-014 | chief-architect | Must | pass: ADR-0001 accepted and the tapeout uses that node | Inspection | Frozen |

## 4. Sizing used by REQ-PERF-001, REQ-MEM-001 to REQ-MEM-003

- Host baseline: the in-order host runs INT8 convolution at about 0.25 [A25] MACs per cycle. ResNet-50 needs about 4.1 [A25] GMACs per image, so the host alone needs about 16.4 [A25] G cycles.
- With 256 [A1] MACs per cycle at an assumed 50% [A25] average utilisation, the convolutions take about 32 [A25] M cycles, a raw ratio of about 500 [A25] on the offloaded layers; host-side layers and data movement bring the end-to-end result toward the 100 [A2] target, which is why 256 [A1] is the smallest power-of-two array with margin. 16 INT8 values make 128 [A12] bits, one system-bus beat.
- Scratchpad: a 3x3 kernel over 256 [A10] input channels for 16 output channels is about 36.9 [A10] KB of weights; a 3-row input strip of 56 by 256 [A10] channels is about 43 [A10] KB; double-buffering both needs about 160 [A10] KB, rounded up to 256 [A10] KiB.
- DMA: at about 31 [A25] images per second, WL-01 weight traffic is about 0.8 [A25] GB/s, far below 16 [A12] GB/s at 1 [A6] GHz.

## 5. Change control

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First draft from PRD 0.1 | none |
| 0.2 | 2026-12-14 | Numbers accepted by chief-architect; rows set to Approved | none |
| 1.0 | 2026-12-14 | All Approved rows set to Frozen before the G2 record | none |

## 6. Withdrawn requirements

None yet.

## Sources

- None external; numbers come from the project files under Inputs and the assumptions below.

## Assumptions

- [A1] 16 by 16 array, 256 MACs per cycle: smallest power-of-two array that meets the WL-01 target with margin (section 4); chief-architect.
- [A2] Speedup targets from WL-01, WL-03 and WL-05.
- [A3] Utilisation target from WL-07.
- [A4] Slowdown target from WL-08.
- [A5] Turnaround target from WL-09.
- [A6] 1 GHz typical-corner target in a 16 nm-class FinFET node, matching the lab's in-order host tile; chief-architect estimate, Medium confidence.
- [A7] 500 MHz bring-up floor, half the target clock, for margin on first silicon.
- [A8] 1.5 mm2 accelerator area cap inside the 2 mm2 slot (ppa-budget.md).
- [A9] 2 mm2 slot from the NRE model.
- [A10] Scratchpad sizing from ResNet-50 tiles (section 4); 4 banks let DMA and the array access different banks in one cycle.
- [A11] Accumulator of 1024 rows by 16 columns of 32-bit values = 64 KiB.
- [A12] 128-bit system-bus beat = 16 bytes per cycle.
- [A13] Scratchpad range of 16 KiB to 1024 KiB covers tiny and large research configurations.
- [A14] INT8 by INT8 products accumulate in 32-bit integers without overflow for the reduction depths of WL-01 to WL-07 (ADR-0002).
- [A15] Accuracy tolerance from WL-02.
- [A16] 4-entry private TLB backed by the host page-table walker; sized for the few pages a tile touches; S4 refines with WL-08 simulation.
- [A17] ONNX is the model-exchange format the brief names generically; product-manager choice.
- [A18] BSD-style licence, the lab's usual permissive licence.
- [A19] Three configurations and two exercises, from the PRD.
- [A20] 500 mW power share from the PRD; post-layout analysis confirms.
- [A21] 16-cycle clock-gate entry, a few pipeline drains.
- [A22] Counter accuracy within 1% of a simulation trace.
- [A23] 25 °C laboratory ambient.
- [A24] Two nodes (the test-chip node and one other) prove the macro mapping is not hard-wired.
- [A25] Sizing estimates: host 0.25 MACs per cycle for scalar INT8 code; ResNet-50 about 4.1 GMACs per image; 50% average array utilisation; derived cycle counts and traffic; Low confidence until the S4 performance model.
