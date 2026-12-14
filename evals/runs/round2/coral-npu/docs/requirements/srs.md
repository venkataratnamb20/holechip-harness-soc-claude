# System requirements specification: Wren open NPU IP

**Product:** Wren, open RISC-V NPU IP for always-on edge devices
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/requirements/prd.md`, `docs/business/mrd.md`, `docs/business/workload-catalogue.md`

## 1. Scope and profiles

- **Production** (`[Prod]`): the reference configuration of the IP (scalar core, vector unit, 256-MAC [A1] matrix engine, 256 [A13] KiB data memory, 16 [A13] KiB instruction memory) in a partner SoC on a 22 nm-class [A2] node (ADR-0001). Configuration options are separate rows.
- **Pilot** (`[Pilot]`): the same reference configuration on the mid-range FPGA board chosen in the NRE model; it proves function and the software flow, not production power or area.
- **Both** (`[Both]`): one requirement that binds the pilot and production alike.

## 2. Conventions

- `ID` is `REQ-<AREA>-NNN`, unique and never reused. `Title` starts with the scope tag.
- One `shall` per requirement. Numbers carry `[S#]` or `[A#]`; workload conditions come from the `WL-` ID.
- `Priority` is MoSCoW. `Verification` is Test, Analysis, Inspection, Demonstration or Simulation. `Status` moves Draft → Proposed → Approved.
- Related files: block budgets in `ppa-budget.md`, power states in `power-states.md`, interfaces in `interfaces.md`, the target spec sheet in `target-spec-sheet.md`.

## 3. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] Peak INT8 throughput | The NPU shall deliver a dense INT8 peak of at least 512 [A1] GOPS from a 256-MAC [A1] matrix engine at 1 [A2] GHz in the reference configuration. | Headline compute that sizes WL-03 and WL-13 (MR-004, MR-005). | PR-004, PR-005 | chief-architect | Must | peak >= 512 [A1] GOPS = 256 MACs × 2 ops × 1 GHz [A1][A2], by analysis of the RTL configuration | Analysis | Approved |
| REQ-PERF-002 | [Prod] Visual wake words latency | The NPU shall complete one WL-03 inference within 10 [A3] ms including wake-up and input transfer. | Interactive person detection (MR-004). | PR-004 | chief-architect | Must | latency <= 10 [A3] ms on WL-03 in cycle-accurate simulation at 1 [A2] GHz | Simulation | Approved |
| REQ-PERF-003 | [Prod] Encoder latency | The NPU shall complete one WL-11 query within 50 [A4] ms. | Voice-command intent on a watch (MR-005). | PR-005 | chief-architect | Should | latency <= 50 [A4] ms on WL-11 in cycle-accurate simulation | Simulation | Approved |
| REQ-PERF-004 | [Prod] Small decoder throughput | The NPU shall decode WL-13 at 10 [A4] or more tokens/s with weights streamed over the AXI manager. | Short on-device replies (MR-005). | PR-005 | chief-architect | Should | decode >= 10 [A4] tokens/s on WL-13 in simulation with the REQ-MEM-002 bandwidth | Simulation | Approved |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Always-on average power | The NPU shall average no more than 1 [A5] mW over the WL-15 duty cycle. | All-day battery life on earbuds and sensors (MR-001). | PR-001 | chief-architect | Must | average power <= 1 [A5] mW on WL-15, by power analysis on the partner node, then partner-silicon test | Analysis | Approved |
| REQ-PWR-002 | [Prod] Keyword spotting energy | The NPU shall use no more than 10 [A6] µJ per WL-01 inference. | Energy per inference is the figure of merit (MR-002). | PR-002 | chief-architect | Must | energy <= 10 [A6] µJ on WL-01 by gate-level power analysis | Analysis | Approved |
| REQ-PWR-003 | [Prod] Visual wake words energy | The NPU shall use no more than 100 [A6] µJ per WL-03 inference. | Vision on glasses within the battery budget (MR-002). | PR-002 | chief-architect | Must | energy <= 100 [A6] µJ on WL-03 by gate-level power analysis | Analysis | Approved |
| REQ-PWR-004 | [Prod] Peak active power | The NPU shall draw no more than 100 [A7] mW with the matrix engine fully loaded at 1 [A2] GHz. | Caps the supply and thermal design of the host SoC (MR-001, MR-009). | PR-001, PR-009 | chief-architect | Must | power <= 100 [A7] mW in power analysis of a dense matrix kernel | Analysis | Approved |
| REQ-PWR-005 | [Prod] Idle power | The NPU shall draw no more than 0.5 [A8] mW with clocks gated and memories powered. | Idle between always-on inferences dominates WL-15 (MR-001). | PR-001 | chief-architect | Must | idle power <= 0.5 [A8] mW by leakage analysis at the typical corner | Analysis | Approved |
| REQ-PWR-006 | [Prod] Retention power | The NPU shall draw no more than 0.1 [A9] mW with logic power-gated and the data memory retained. | Long sleeps keep resident models without reload (MR-001). | PR-001 | chief-architect | Should | retention power <= 0.1 [A9] mW by leakage analysis | Analysis | Approved |
| REQ-PWR-007 | [Prod] Speech enhancement power | The NPU shall run WL-10 in real time within 5 [A10] mW average. | Hearable denoising (MR-013). | PR-013 | chief-architect | Could | average power <= 5 [A10] mW on WL-10 by power analysis | Analysis | Approved |

### AREA: area

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Prod] Reference configuration area | The NPU reference configuration shall occupy no more than 1.0 [A11] mm² including its memories on a 22 nm-class node. | Fits wearable SoC floorplans (MR-009). | PR-009 | chief-architect | Must | area <= 1.0 [A11] mm² after synthesis and placement with the partner's libraries | Analysis | Approved |
| REQ-AREA-002 | [Pilot] FPGA logic size | The pilot build of the reference configuration shall use no more than 150000 [A12] LUTs. | Fits the chosen mid-range board with routing headroom (MR-012). | PR-012 | chief-architect | Must | LUTs <= 150000 [A12] in the FPGA implementation report | Inspection | Approved |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Both] Local memory | The NPU reference configuration shall include 256 [A13] KiB of data memory and 16 [A13] KiB of instruction memory. | Holds WL-01, WL-03 and WL-06 models and activations without external memory (MR-001, MR-002). | PR-002, PR-009 | chief-architect | Must | memory map shows 256 [A13] KiB data and 16 [A13] KiB instruction memory | Inspection | Approved |
| REQ-MEM-002 | [Prod] External weight bandwidth | The NPU shall sustain at least 1.0 [A14] GB/s of reads from host memory over its AXI manager. | WL-13 streams INT4 weights each token (MR-005). | PR-005 | chief-architect | Should | sustained read >= 1.0 [A14] GB/s in an AXI streaming simulation | Simulation | Approved |
| REQ-MEM-003 | [Prod] Configurable data memory | The NPU shall offer data memory sizes from 64 [A15] KiB to 1024 [A15] KiB as a configuration option. | Small IoT and larger glasses designs (MR-011). | PR-011 | chief-architect | Should | pass: configurations at 64 [A15] and 1024 [A15] KiB build and pass the WL-01 test | Simulation | Approved |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Both] Matrix engine formats | The matrix engine shall multiply INT8 weights by INT8 or INT16 activations with INT32 accumulation. | Standard post-training quantisation for tiny ML (MR-003); ADR-0002. | PR-003 | chief-architect | Must | pass: bit-exact against the golden model for all format pairs | Simulation | Approved |
| REQ-NUM-002 | [Prod] INT4 weights | The matrix engine shall accept INT4 weights with INT8 or INT16 activations. | Halves weight bandwidth for WL-13 (MR-005); ADR-0002, ADR-0004. | PR-005 | chief-architect | Should | pass: bit-exact against the golden model with INT4 weights | Simulation | Approved |
| REQ-NUM-003 | [Both] Scalar floating point | The control core shall execute single-precision floating point (RISC-V F extension). | Non-quantised pre- and post-processing (MR-003, MR-007). | PR-003, PR-007 | chief-architect | Should | pass: RISC-V F compliance tests pass | Simulation | Approved |
| REQ-NUM-004 | [Both] Quantised accuracy | The compiled INT8 models shall meet the accuracy targets of WL-02, WL-05, WL-07 and WL-09. | Accuracy close to full precision (MR-003). | PR-003 | product-manager | Must | pass: each WL accuracy row met by the compiled model on the simulator and FPGA | Test | Approved |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Both] AXI manager | The NPU shall provide an AXI4 manager port of 128 [A16] data bits for memory access. | Standard SoC integration and weight streaming (MR-009). | PR-009 | requirements-engineer | Must | pass: AXI4 protocol checker reports no violations in simulation | Simulation | Approved |
| REQ-IF-002 | [Both] AXI subordinate | The NPU shall provide an AXI4 subordinate port of 32 [A16] data bits for host control and local-memory access. | The host loads programs and reads results (MR-009). | PR-009 | requirements-engineer | Must | pass: AXI4 protocol checker reports no violations | Simulation | Approved |
| REQ-IF-003 | [Both] Interrupt and wake | The NPU shall signal completion and faults to the host on one interrupt line and accept a wake request. | Run-to-completion jobs and always-on wake (MR-001, MR-007). | PR-001, PR-007 | requirements-engineer | Must | pass: interrupt raised and wake honoured in simulation and on FPGA | Test | Approved |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Both] Compiler coverage | The open compiler shall compile at least 90% [A17] of the WL-16 model zoo from TensorFlow, PyTorch and JAX without hand edits. | Developers deploy without porting (MR-006). | PR-006 | product-manager | Must | coverage >= 90% [A17] on WL-16 in CI | Test | Approved |
| REQ-SW-002 | [Both] C toolchains | The control core shall run C programs built with upstream RISC-V GCC and LLVM toolchains. | Plain C, run to completion (MR-007). | PR-007 | product-manager | Must | pass: one C test built with each toolchain runs on the simulator and FPGA | Demonstration | Approved |
| REQ-SW-003 | [Both] Open licence | The RTL, compiler, simulator and documentation shall be released under the Apache 2.0 [A18] licence. | Royalty-free adoption (MR-008). | PR-008 | product-manager | Must | pass: licence file and headers present in every released repository | Inspection | Approved |
| REQ-SW-004 | [Both] Bit-exact simulator | The instruction-level simulator shall match the RTL output bit for bit on the WL-17 suite. | Developers trust the simulator before silicon (MR-006, MR-012). | PR-006, PR-012 | product-manager | Should | 100% [A19] agreement on WL-17 | Simulation | Approved |

### SEC: security

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Both] Physical memory protection | The control core shall implement RISC-V physical memory protection with at least 16 [A20] regions. | Isolates models and data (MR-010). | PR-010 | chief-architect | Should | pass: protection test traps out-of-region accesses | Simulation | Approved |
| REQ-SEC-002 | [Prod] Capability memory safety option | The NPU shall offer a capability-based memory-safety extension for the control core as a configuration option. | Memory safety designed in (MR-010). | PR-010 | chief-architect | Could | pass: capability tests trap a bounds violation in the option build | Simulation | Approved |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Both] External debug | The control core shall implement RISC-V external debug reachable over JTAG. | Standard developer debug (MR-007). | PR-014 | chief-architect | Should | pass: halt, step and memory read from an open debugger on the FPGA | Demonstration | Approved |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Prod] Core clock | The NPU shall close timing at 1 [A2] GHz in one core clock domain on the partner node. | Sets REQ-PERF-001 (MR-004). | PR-004 | chief-architect | Must | pass: static timing at the typical corner meets 1 [A2] GHz | Analysis | Approved |
| REQ-CLK-002 | [Pilot] FPGA clock | The pilot build shall run at 50 [A21] MHz or more on the FPGA board. | Keeps the WL-17 suite run time short (MR-012). | PR-012 | chief-architect | Should | pass: FPGA timing report meets 50 [A21] MHz | Inspection | Approved |

### PROC: process and flow

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Pilot] FPGA bit-exact pilot | The pilot build shall run WL-01 and WL-03 bit-exact against the golden model. | Proves correctness before partner tape-out (MR-012). | PR-012 | chief-architect | Must | 100% [A19] output agreement on WL-17 | Test | Approved |
| REQ-PROC-002 | [Both] Portable RTL | The RTL shall be vendor-neutral synthesisable SystemVerilog that passes open-source lint without errors. | Any partner flow and the FPGA flow can build it (MR-008, MR-012). | PR-008, PR-012 | cad-engineer | Must | pass: zero lint errors in the open-source simulator lint | Inspection | Approved |

## 4. Change control

After G2 this file is frozen; changes go through an ECO (`npu-state eco open --paths docs/requirements/srs.md --reason "<why>"`), a change-history row and an ADR for any changed number.

## 5. Withdrawn requirements

None.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r2 (2026-12-14).
- [S2] Project file `docs/business/nre-cost-model.md`, revision r1 (2026-12-14): FPGA board choice.

## Assumptions

- [A1] 256 INT8 MACs per cycle in the reference matrix engine (16 × 16 outer product); 2 ops per MAC; chief-architect sizing for WL-03 and WL-13 (ADR-0002).
- [A2] 1 GHz core clock at the typical corner of a 22 nm-class partner node; Low confidence until the partner's libraries are known.
- [A3] WL-04 target [S1].
- [A4] WL-11 and WL-13 targets [S1].
- [A5] WL-15 target [S1].
- [A6] WL-01 and WL-03 energy targets [S1].
- [A7] Peak active power cap from the budget tree in ppa-budget.md.
- [A8] Idle cap: leaves room in the 1 mW WL-15 budget for inference energy.
- [A9] Retention cap for 256 KiB of retained data memory.
- [A10] WL-10 target [S1].
- [A11] Area cap for the reference configuration at a 22 nm-class node; Low confidence.
- [A12] LUT cap for the mid-range FPGA board with routing headroom [S2].
- [A13] Local memory sizes of the reference configuration: WL-03 weights and activations fit in 256 KiB [S1].
- [A14] 135M parameters × 0.5 bytes (INT4) × 10 tokens/s = 0.68 GB/s, plus activations and margin [S1].
- [A15] Configuration range for small IoT and larger glasses designs.
- [A16] Port widths: 128-bit manager for streaming, 32-bit subordinate for control.
- [A17] WL-16 target [S1].
- [A18] Apache 2.0 chosen as a permissive licence with a patent grant; product-manager decision.
- [A19] WL-17 pass criterion [S1].
- [A20] 16 PMP regions, the common RISC-V maximum configuration.
- [A21] FPGA clock target for the mid-range board.
