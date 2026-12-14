# System requirements specification: Wren open NPU

**Product:** Wren open NPU IP for wearable, hearable and IoT SoCs
**Revision:** 0.2
**Date:** 2026-12-14
**Status:** Approved by chief-architect for G2 review
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/requirements/prd.md`, `docs/business/mrd.md`, `docs/business/workload-catalogue.md`

## 1. Scope and profiles

- **Production** (`[Prod]`): the open IP release, verified in simulation, on FPGA and by analysis at a partner-class node; partner silicon carries it to production.
- **Pilot** (`[Pilot]`): the same architecture at small scale on a pilot test die on IHP SG13G2 through the Europractice open-source MPW (ADR-0001). It proves the flow, the engine and the compiler path, not production energy.
- **Both** (`[Both]`): one requirement that binds the pilot and production alike.

## 2. Conventions

- `ID` is `REQ-<AREA>-NNN`; `Title` starts with the scope tag; one `shall` per row; numbers carry `[S#]` or `[A#]`; workload conditions come from the `WL-` ID.
- Production energy and speed are closed by power and performance simulation (Simulation or Analysis) at a partner-class node before partner silicon exists, then confirmed by Test on partner silicon or the FPGA platform.
- Related files: `power-states.md`, `interfaces.md`, `ppa-budget.md`, `target-spec-sheet.md`.

## 3. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] Visual-wake-word latency | The production configuration shall complete one WL-03 inference within 10 [S1] ms at the REQ-CLK-001 clock. | Responsive person detection on glasses and watches (MR-002). | PR-003 | chief-architect | Must | latency <= 10 [S1] ms per WL-03 inference in cycle-accurate simulation | Simulation | Approved |
| REQ-PERF-002 | [Prod] Peak INT8 compute | The production base configuration shall deliver at least 256 [A1] GOPS of dense INT8 compute at the REQ-CLK-001 clock. | Covers WL-09 prefill and glasses vision with utilisation headroom (MR-004, MR-016). | PR-003, PR-021 | chief-architect | Must | peak >= 256 [A1] GOPS by MACs x 2 x clock | Analysis | Approved |
| REQ-PERF-003 | [Prod] Small-model decode | The production configuration shall decode WL-08 at no less than 10 [S1] tokens/s with weights in partner SoC memory. | Readable assistant replies on a watch (MR-004). | PR-007 | chief-architect | Should | decode >= 10 [S1] tokens/s in simulation with the REQ-MEM-003 bandwidth | Simulation | Approved |
| REQ-PERF-004 | [Prod] Small-model first token | The production configuration shall return the first WL-09 token within 1000 [S1] ms. | Short prompts must feel immediate (MR-004). | PR-008 | chief-architect | Should | TTFT <= 1000 [S1] ms in simulation | Simulation | Approved |
| REQ-PERF-005 | [Prod] Speech real-time factor | The production configuration shall transcribe WL-12 at a real-time factor of at most 0.5 [S1]. | Live captions on hearables (MR-012). | PR-017 | chief-architect | Should | RTF <= 0.5 [S1] in simulation | Simulation | Approved |
| REQ-PERF-006 | [Prod] Vision throughput | The production configuration shall process WL-03 at no less than 30 [A19] inferences/s. | Glasses vision beyond wake-up (MR-016). | PR-021 | chief-architect | Should | throughput >= 30 [A19] inferences/s | Simulation | Approved |
| REQ-PERF-007 | [Pilot] Pilot inference cycles | The pilot test die shall complete one WL-14 inference in at most 500000 [A13] core clock cycles. | Proves the dataflow at small scale (MR-015). | PR-020 | chief-architect | Should | cycles <= 500000 [A13] in RTL simulation | Simulation | Approved |
| REQ-PERF-008 | [Pilot] Pilot MAC width | The pilot test die shall perform 16 [A12] INT8 MACs per cycle in its matrix datapath. | Smallest array that exercises the production dataflow (MR-015). | PR-020 | chief-architect | Should | MACs per cycle = 16 [A12] by inspection of the configuration | Analysis | Approved |
| REQ-PERF-009 | [Prod] Scalable configurations | The production IP shall offer matrix configurations whose MAC count spans at least 4 [A18] times the base configuration with the same ISA and compiler interface. | Larger partner devices reuse the same software (MR-011). | PR-016 | chief-architect | Should | largest MAC count / base MAC count >= 4 [A18] | Inspection | Approved |

### PWR: power and energy

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Keyword-spotting energy | The production configuration shall use at most 10 [S1] uJ at the NPU core per WL-01 inference. | Always-on keyword spotting in earbuds (MR-001). | PR-001 | chief-architect | Must | energy <= 10 [S1] uJ per inference by gate-level power simulation at a partner-class node | Simulation | Approved |
| REQ-PWR-002 | [Prod] Visual-wake-word energy | The production configuration shall use at most 100 [S1] uJ at the NPU core per WL-04 inference. | Always-on person detection (MR-002). | PR-004 | chief-architect | Must | energy <= 100 [S1] uJ per inference by power simulation | Simulation | Approved |
| REQ-PWR-003 | [Prod] Active power cap | The production base configuration shall draw no more than 100 [A3] mW at full matrix utilisation at the REQ-CLK-001 clock. | Bounds peak current for wearable power rails (MR-001, MR-002). | PR-001, PR-004 | chief-architect | Must | power <= 100 [A3] mW by power analysis at the typical corner | Analysis | Approved |
| REQ-PWR-004 | [Prod] Peak efficiency | The production base configuration shall reach at least 3 [A4] TOPS/W of dense INT8 compute. | Parity with the best competitor efficiency claim (MR-001). | PR-001 | chief-architect | Should | efficiency >= 3 [A4] TOPS/W by REQ-PERF-002 divided by REQ-PWR-003 analysis | Analysis | Approved |
| REQ-PWR-005 | [Prod] Device power states | The production IP shall implement the run, idle, retention and off states with the limits in docs/requirements/power-states.md. | Always-on duty cycling needs cheap idle and retention (MR-001). | PR-001 | chief-architect | Must | pass: every state and transition simulated within its limits | Simulation | Approved |
| REQ-PWR-006 | [Prod] Small-model energy per token | The production configuration shall use at most 15 [S1] mJ per WL-10 output token including external memory traffic. | Assistant use within a watch battery (MR-004). | PR-009 | chief-architect | Should | energy <= 15 [S1] mJ per token by power analysis | Analysis | Approved |
| REQ-PWR-007 | [Prod] Anomaly-detection energy | The production configuration shall use at most 20 [S1] uJ at the NPU core per WL-06 inference. | Periodic health and IoT sensing (MR-013). | PR-018 | chief-architect | Could | energy <= 20 [S1] uJ per inference by power simulation | Simulation | Approved |
| REQ-PWR-008 | [Pilot] Pilot core power | The pilot test die shall draw no more than 50 [A15] mW from its core supply while running WL-14 at the REQ-CLK-002 clock. | Keeps the bring-up board supply simple (MR-015). | PR-020 | chief-architect | Should | core power <= 50 [A15] mW measured at bring-up | Test | Approved |
| REQ-PWR-009 | [Pilot] Pilot states | The pilot test die shall implement the active, clock-stopped, reset and off states in docs/requirements/power-states.md. | Safe stop and debug at bring-up (MR-015). | PR-020 | chief-architect | Could | pass: SRAM read-back after a clock stop matches the data written | Test | Approved |

### AREA: area

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Prod] Base configuration area | The production base configuration including its local memories shall occupy no more than 1.5 [A6] mm2 at a 22 nm-class [A2] node. | Wearable SoC die budgets are small (MR-009). | PR-014 | chief-architect | Should | area <= 1.5 [A6] mm2 after synthesis and floorplan estimate | Analysis | Approved |
| REQ-AREA-002 | [Pilot] Pilot die area | The pilot test die shall not exceed 4 [A7] mm2. | MPW cost scales with area (MR-015). | PR-020 | chief-architect | Must | pass: die outline <= 4 [A7] mm2 in the submitted GDS | Inspection | Approved |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] Local data memory | The production base configuration shall provide at least 512 [A8] KB of tightly coupled data memory. | Holds the largest `Must` model, WL-03 at 325 [S1] KB, with activations, so always-on inference avoids external memory (MR-002). | PR-003, PR-004 | chief-architect | Must | data memory >= 512 [A8] KB by RTL configuration inspection | Inspection | Approved |
| REQ-MEM-002 | [Prod] Local instruction memory | The production base configuration shall provide at least 32 [A9] KB of tightly coupled instruction memory. | Keeps the compiled always-on program local (MR-001). | PR-001 | chief-architect | Must | instruction memory >= 32 [A9] KB by inspection | Inspection | Approved |
| REQ-MEM-003 | [Prod] External memory bandwidth | The production configuration shall sustain at least 1.35 [A10] GB/s of read bandwidth from partner SoC memory over its AXI4 manager port. | WL-08 decode reads about 135 MB per token (MR-004). | PR-007 | chief-architect | Should | sustained read >= 1.35 [A10] GB/s in AXI4 simulation | Simulation | Approved |
| REQ-MEM-004 | [Pilot] Pilot SRAM | The pilot test die shall provide at least 64 [A11] KB of on-die SRAM for program and data. | Holds the WL-14 model of 38.6 [S1] K parameters at INT8 (MR-015). | PR-020 | chief-architect | Must | SRAM >= 64 [A11] KB; pass on a march test | Test | Approved |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Both] INT8 datapath | The device shall compute INT8 weights and activations with 32 [A20] -bit accumulation. | Precision of the catalogue's convolutional and speech models (MR-005). | PR-002, PR-005 | chief-architect | Must | pass: bit-exact match with the golden model on INT8 test vectors | Simulation | Approved |
| REQ-NUM-002 | [Prod] INT4 weights | The production configuration shall accept 4-bit weights with INT8 activations. | Small language model memory traffic (MR-017, MR-004). | PR-022, PR-007 | chief-architect | Should | pass: WL-08 runs with INT4 weights bit-exact with the golden model | Simulation | Approved |
| REQ-NUM-003 | [Prod] Scalar floating point | The production configuration shall execute RISC-V single-precision floating-point instructions for operators outside the integer path. | Lets any operator run on the NPU instead of the host (MR-003). | PR-006 | chief-architect | Must | pass: RISC-V F-extension compliance tests pass | Simulation | Approved |
| REQ-NUM-004 | [Prod] Keyword-spotting accuracy | The production configuration shall keep WL-02 accuracy at or above 90 [S1] % top-1. | Quantisation must not cost usable accuracy (MR-005). | PR-002 | chief-architect | Must | top-1 >= 90 [S1] % on Speech Commands v2 on the FPGA platform | Test | Approved |
| REQ-NUM-005 | [Prod] Visual-wake-word accuracy | The production configuration shall keep WL-05 accuracy at or above 80 [S1] % top-1. | Quantisation must not cost usable accuracy (MR-005). | PR-005 | chief-architect | Must | top-1 >= 80 [S1] % on the VWW dataset on the FPGA platform | Test | Approved |
| REQ-NUM-006 | [Prod] Small-model accuracy | The production configuration shall keep WL-11 task scores at or above 99 [S1] % of the BF16 reference. | Low-bit weights must not degrade replies (MR-005). | PR-010 | chief-architect | Must | score ratio >= 99 [S1] % on the FPGA platform | Test | Approved |
| REQ-NUM-007 | [Prod] Transformer operators | The production configuration shall execute softmax, layer normalisation and GELU of WL-08 and WL-12 on the NPU. | No host fallback for transformers (MR-003). | PR-006 | chief-architect | Must | pass: operator trace shows no host fallback | Simulation | Approved |
| REQ-NUM-008 | [Pilot] Pilot bit-exactness | The pilot test die shall produce outputs bit-exact with the golden model for every WL-14 vector. | Proves the datapath on silicon (MR-015). | PR-020 | chief-architect | Must | pass: 100 [S1] % of WL-14 outputs match | Test | Approved |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Prod] AXI4 manager | The production IP shall provide an AMBA AXI4 manager port of 128 [A17] bits for memory access and DMA. | Standard-bus integration (MR-009). | PR-014 | requirements-engineer | Must | pass: AXI4 protocol checker reports no violation in the reference integration | Simulation | Approved |
| REQ-IF-002 | [Prod] AXI4 subordinate | The production IP shall provide an AMBA AXI4 subordinate port of 32 [A17] bits for control registers and local-memory loading. | The host loads programs and starts runs (MR-009). | PR-014 | requirements-engineer | Must | pass: AXI4 protocol checker reports no violation | Simulation | Approved |
| REQ-IF-003 | [Prod] Host interrupt | The production IP shall raise a level interrupt to the host when a run completes or faults. | Run-to-completion handshake (MR-006). | PR-011 | requirements-engineer | Must | pass: interrupt asserted within 10 [A21] cycles of completion in simulation | Simulation | Approved |
| REQ-IF-004 | [Pilot] Pilot host link | The pilot test die shall expose an SPI target for loading programs and reading results. | Bring-up from a microcontroller board (MR-015). | PR-020 | requirements-engineer | Must | pass: WL-14 loaded and results read over SPI at bring-up | Test | Approved |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Both] Standard C toolchain | The device shall run C programs built with an upstream RISC-V GCC or LLVM toolchain without vendor patches. | Plain C on a standard ISA (MR-006). | PR-011 | product-manager | Must | pass: test suite built with upstream compilers runs on RTL and FPGA | Demonstration | Approved |
| REQ-SW-002 | [Prod] Framework import | The production software stack shall compile every catalogue model exported from TensorFlow Lite, JAX or PyTorch through the MLIR-based compiler without hand-written kernels. | One compiler path for every partner chip (MR-007). | PR-012 | product-manager | Must | pass: all WL models compile with zero hand-written kernels | Demonstration | Approved |
| REQ-SW-003 | [Prod] Run-to-completion runtime | The production software stack shall run each compiled model to completion on bare metal without an operating system on the NPU. | Simple programming model (MR-006). | PR-011 | product-manager | Must | pass: WL-01 runs to completion on bare metal on the FPGA platform | Demonstration | Approved |
| REQ-SW-004 | [Prod] Royalty-free licence | The production RTL, compiler and runtime shall be released under a royalty-free OSI-approved licence. | Partners adopt without royalties (MR-008). | PR-013 | product-manager | Must | pass: licence review finds no royalty or field-of-use term | Inspection | Approved |
| REQ-SW-005 | [Prod] Public benchmark results | The production reference configuration shall have MLPerf Tiny keyword-spotting and visual-wake-word results published. | Buyers compare on public benchmarks (MR-014). | PR-019 | product-manager | Should | pass: both results published | Demonstration | Approved |

### SEC: security

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Prod] Memory protection | The production IP shall enforce RISC-V physical memory protection on every NPU access to local and SoC memory. | Isolates personal data and NPU software (MR-010). | PR-015 | chief-architect | Should | pass: protection tests block every unauthorised access in simulation | Simulation | Approved |
| REQ-SEC-002 | [Prod] Memory safety | The production IP shall offer a hardware capability-based memory-safety option for NPU software. | Memory safety is part of the design (MR-010). | PR-015 | chief-architect | Could | pass: out-of-bounds pointer tests trap in simulation | Simulation | Approved |
| REQ-SEC-003 | [Prod] Debug lock | The production IP shall disable external debug access unless the SoC asserts a debug-enable input. | Debug must not bypass isolation (MR-010). | PR-015 | chief-architect | Should | pass: debug requests are refused with debug-enable low | Simulation | Approved |

### PKG: package and deliverable form

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Prod] RTL deliverable | The production IP shall be delivered as technology-independent synthesizable SystemVerilog with memories behind replaceable wrappers. | Partners map it to their node and memory compilers (MR-009). | PR-014 | requirements-engineer | Must | pass: synthesis runs clean with two different memory wrappers | Inspection | Approved |
| REQ-PKG-002 | [Pilot] Pilot package | The pilot test die shall be packaged in the run organiser's sample package and mounted on a bring-up board. | Bring-up starts without custom packaging (MR-015). | PR-020 | requirements-engineer | Should | pass: packaged parts enumerate on the bring-up board | Inspection | Approved |

### REL: reliability and environment

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Prod] Signoff temperature range | The production IP shall close timing at junction temperatures from -40 [A16] °C to 125 [A16] °C at the REQ-CLK-001 clock. | Wearable and IoT partners need an industrial range (MR-009). | PR-014 | requirements-engineer | Should | pass: STA at -40 [A16] °C and 125 [A16] °C corners with no violation | Analysis | Approved |
| REQ-REL-002 | [Prod] Memory error detection | The production IP shall offer parity protection on its local memories as a configuration option. | Silent data corruption in always-on use (MR-010). | PR-015 | requirements-engineer | Could | pass: injected single-bit errors are flagged in simulation | Simulation | Approved |
| REQ-REL-003 | [Pilot] Pilot ambient | The pilot test die shall be characterised at laboratory ambient only. | Pilot proves function, not environment (MR-015). | PR-020 | requirements-engineer | Could | pass: bring-up report states ambient 25 [A22] °C | Inspection | Approved |

### DBG: debug and test access

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Both] RISC-V external debug | The device shall implement RISC-V external debug through an IEEE 1149.1 test access port. | Standard debuggers work out of the box (MR-006). | PR-011 | requirements-engineer | Must | pass: an upstream debugger halts, steps and reads memory | Demonstration | Approved |
| REQ-DBG-002 | [Prod] Performance counters | The production IP shall count cycles, retired instructions and active matrix MAC cycles. | Developers tune energy without hand-written kernels (MR-007). | PR-012 | requirements-engineer | Should | pass: counters match simulation counts within 1 [A21] % | Simulation | Approved |

### CLK: clocks and resets

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Prod] Production clock | The production base configuration shall close timing at no less than 500 [A2] MHz at the typical corner of a 22 nm-class [A2] node. | Sets REQ-PERF-002 peak compute (MR-002). | PR-003 | chief-architect | Should | fmax >= 500 [A2] MHz by STA | Analysis | Approved |
| REQ-CLK-002 | [Pilot] Pilot clock | The pilot test die shall close timing at no less than 50 [A14] MHz at the typical corner of IHP SG13G2. | Bring-up speed for WL-14 (MR-015). | PR-020 | chief-architect | Must | fmax >= 50 [A14] MHz by STA | Analysis | Approved |

### PROC: process and flow

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Pilot] Pilot process | The pilot test die shall be built on IHP SG13G2 with its open PDK through the open flow. | Open PDK and MPW (ADR-0001, MR-015). | PR-020 | cad-engineer | Must | pass: flow completes with the ihp-sg13g2 PDK and passes the MPW checks | Inspection | Approved |
| REQ-PROC-002 | [Prod] Reference node | The production IP shall be characterised at a 22 nm-class [A2] reference node chosen in an approved ADR before G3. | PPA claims need one stated node (MR-009). | PR-014 | chief-architect | Must | pass: ADR approved before G3 | Inspection | Approved |

## 4. Sizing used by REQ-MEM-003 and REQ-PERF-002

- External bandwidth: WL-08 reads about 135 MB per token [S1]; at 10 [S1] tokens/s that is 1.35 [A10] GB/s.
- Peak compute: WL-09 needs about 26 [S1] GOPS sustained; at an assumed 30 [A1] % utilisation that is about 87 [A1] GOPS, and glasses vision (REQ-PERF-006) adds headroom, giving 256 [A1] GOPS as 256 [A1] INT8 MACs at 500 [A2] MHz.

## 5. Change control

- Before G2: edit freely; bump the revision for each review round.
- After G2: `docs/requirements/**` is frozen; a change needs an open ECO listing this file (`npu-state eco open --paths docs/requirements/srs.md --reason "..."`).

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First draft from PRD revision 0.1 | none |
| 0.2 | 2026-12-14 | Rows accepted by chief-architect set to Approved | none |

## 6. Withdrawn requirements

None yet.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1: targets and sizing of WL-01 to WL-14, each with its own tag there.
- [S2] Project file `docs/competition/competitors.md`, revision r1: COMP-stmicroelectronics-stm32n6-neural-art efficiency claim.

## Assumptions

- [A1] Peak compute derived from the WL-09 prefill need with an assumed 30% utilisation for small models, plus headroom for REQ-PERF-006; realised as 256 INT8 MACs per cycle. Chief-architect estimate; S4 performance model confirms.
- [A2] Production reference: a 22 nm-class low-power node with the base configuration at 500 MHz at the typical corner; chief-architect estimate pending the ADR of REQ-PROC-002.
- [A3] Active power cap: peak compute divided by the REQ-PWR-004 efficiency is about 85 mW; rounded up to 100 mW for margin.
- [A4] Efficiency target set at parity with the best competitor claim of 3 TOPS/W [S2].
- [A5] Not used in this revision; kept so later tags stay stable.
- [A6] Base-configuration area estimate at a 22 nm-class node, dominated by the 512 KB data memory; chief-architect estimate.
- [A7] Pilot die area from the NRE model and ADR-0001.
- [A8] Data memory sized to hold the largest `Must` model (325 KB [S1]) plus activations and buffers, rounded to a power of two.
- [A9] Instruction memory for the runtime and the compiled always-on programs.
- [A10] Bandwidth arithmetic in section 4.
- [A11] Pilot SRAM for program and the WL-14 model with activations.
- [A12] Pilot matrix width: the smallest array that exercises the production dataflow.
- [A13] Pilot cycle budget estimated from the WL-14 operation count at 16 MACs per cycle; S4 refines.
- [A14] Pilot clock target on IHP SG13G2, chief-architect estimate for a 130 nm-class process.
- [A15] Pilot core power estimate at the pilot clock.
- [A16] Junction temperature range of industrial wearable and IoT parts.
- [A17] Bus widths: 128-bit manager for memory traffic, 32-bit subordinate for control.
- [A18] Scaling range from PRD assumption A1.
- [A19] Glasses frame-rate target from PRD assumption A2.
- [A20] 32-bit accumulators avoid overflow for INT8 dot products of the catalogue's layer sizes.
- [A21] Interrupt latency and counter tolerance, requirements-engineer judgement.
- [A22] Laboratory ambient temperature.
