# System requirements specification: Otter open accelerator

**Product:** Otter open deep-learning accelerator and compiler stack for FPGA SoC boards
**Revision:** 0.2
**Date:** 2026-12-14
**Status:** Approved by chief-architect for G2 review
**Owner:** requirements-engineer (accountable: chief-architect)
**Inputs:** `docs/requirements/prd.md`, `docs/business/mrd.md`, `docs/business/workload-catalogue.md`

## 1. Scope and profiles

- **Production** (`[Prod]`): the parameterised release, meaning the HLS design with its configuration parameters, the compiler back end, JIT runtime, driver, RPC integration and simulator, as users retarget it to other FPGA boards.
- **Pilot** (`[Pilot]`): the first release build in its default configuration on the PYNQ-Z1 board (XC7Z020) (ADR-0001). The harness's open-PDK pilot does not apply: the brief excludes an ASIC.
- **Both** (`[Both]`): one requirement that binds the pilot and production alike.
- Security is a PRD non-goal for this research release, so the SEC area has no rows.

## 2. Conventions

- `ID` is `REQ-<AREA>-NNN`; `Title` starts with the scope tag; one `shall` per row; numbers carry `[S#]` or `[A#]`; workload conditions come from the `WL-` ID.
- Area requirements are FPGA resources (LUTs, DSP slices, block RAM), the FPGA's equivalent of die area.

## 3. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Pilot] End-to-end speedup | The pilot build shall run WL-01 at least 3 [S1] times faster end to end than the board's CPU running the same compiled model. | The brief's success test (MR-002). | PR-002 | chief-architect | Must | speedup >= 3 [S1] measured over RPC | Test | Approved |
| REQ-PERF-002 | [Pilot] Convolution speedup | The pilot build shall run the WL-02 convolution layers at least 10 [S1] times faster than the board's CPU. | Shows the accelerator, not the CPU, carries the load (MR-002). | PR-003 | chief-architect | Should | speedup >= 10 [S1] on WL-02 layers | Test | Approved |
| REQ-PERF-003 | [Pilot] Image latency | The pilot build shall classify one WL-03 image within 500 [S1] ms end to end. | Studies need reasonable run times (MR-014). | PR-004 | chief-architect | Should | latency <= 500 [S1] ms per image | Test | Approved |
| REQ-PERF-004 | [Pilot] GEMM core width | The pilot build shall perform 256 [A1] INT8 multiply-accumulates per cycle in its GEMM core. | Sets peak compute within the board's DSP budget (MR-002). | PR-002, PR-004 | chief-architect | Must | MACs per cycle = 256 [A1] by configuration inspection | Inspection | Approved |
| REQ-PERF-005 | [Pilot] Peak compute | The pilot build shall deliver at least 51.2 [A3] GOPS of peak INT8 compute at the REQ-CLK-001 clock. | Roofline headroom for WL-03 (MR-014). | PR-004 | chief-architect | Must | peak >= 51.2 [A3] GOPS by MACs x 2 x clock | Analysis | Approved |
| REQ-PERF-006 | [Pilot] Deeper network speedup | The pilot build shall run WL-05 at least 3 [S1] times faster end to end than the board's CPU. | Deeper networks (MR-012). | PR-014 | chief-architect | Could | speedup >= 3 [S1] on WL-05 | Test | Approved |
| REQ-PERF-007 | [Pilot] Load and compute overlap | The pilot build shall overlap DMA loads, GEMM compute and DMA stores through decoupled units synchronised by dependency queues. | Memory and compute arbitration is a study object and a speed lever (MR-003). | PR-005 | chief-architect | Must | pass: simulation trace shows load, compute and store active in the same cycle on WL-09 | Simulation | Approved |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Pilot] Board power | The pilot build shall keep total board power at or below 5 [A6] W while running WL-01. | The board runs from its standard supply without extra cooling (MR-007). | PR-009 | chief-architect | Should | board power <= 5 [A6] W measured at the supply | Test | Approved |
| REQ-PWR-002 | [Pilot] Power states | The pilot build shall implement the active, idle, unconfigured and off states in docs/requirements/power-states.md. | The driver loads and unloads the accelerator (MR-006). | PR-008 | chief-architect | Could | pass: each state entered and left as described | Demonstration | Approved |

### AREA: FPGA resources

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Pilot] DSP slices | The pilot build shall use no more than 198 [A5] of the XC7Z020's 220 [S2] DSP slices. | Keeps 10% of DSP slices free for user extensions (MR-004). | PR-009 | chief-architect | Must | DSP use <= 198 [A5] in the post-route report | Inspection | Approved |
| REQ-AREA-002 | [Pilot] Look-up tables | The pilot build shall use no more than 42560 [A5] of the XC7Z020's 53200 [S2] LUTs. | Routability and room for extensions (MR-004). | PR-009 | chief-architect | Must | LUT use <= 42560 [A5] post-route | Inspection | Approved |
| REQ-AREA-003 | [Pilot] Block RAM | The pilot build shall use no more than 490 [A5] KB of the XC7Z020's 4.9 [S2] Mb of block RAM. | Leaves margin for the AXI infrastructure (MR-004). | PR-009 | chief-architect | Must | block RAM use <= 490 [A5] KB post-route | Inspection | Approved |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Pilot] Input buffer | The pilot build shall provide a 32 [A4] KB on-chip input buffer. | Holds an input tile of WL-01 feature maps (MR-003). | PR-005 | chief-architect | Must | size = 32 [A4] KB by configuration | Inspection | Approved |
| REQ-MEM-002 | [Pilot] Weight buffer | The pilot build shall provide a 256 [A4] KB on-chip weight buffer. | Weight reuse across output tiles cuts DRAM traffic (MR-002). | PR-002 | chief-architect | Must | size = 256 [A4] KB by configuration | Inspection | Approved |
| REQ-MEM-003 | [Pilot] Accumulator buffer | The pilot build shall provide a 128 [A4] KB on-chip accumulator buffer of 32-bit entries. | Partial sums stay on chip (MR-002). | PR-002 | chief-architect | Must | size = 128 [A4] KB by configuration | Inspection | Approved |
| REQ-MEM-004 | [Pilot] Instruction and micro-op storage | The pilot build shall provide 32 [A4] KB of on-chip micro-op storage and a 32 [A4] KB output staging buffer. | GEMM and ALU loops replay micro-ops without refetch (MR-003). | PR-005 | chief-architect | Should | sizes = 32 [A4] KB each by configuration | Inspection | Approved |
| REQ-MEM-005 | [Pilot] DMA bandwidth | The pilot build shall sustain at least 0.8 [A7] GB/s of DMA read bandwidth from board DRAM. | Feeds the GEMM core on WL-01 layers (MR-002). | PR-002 | chief-architect | Should | sustained read >= 0.8 [A7] GB/s on a streaming test | Test | Approved |
| REQ-MEM-006 | [Prod] Buffer-size parameters | The production design shall take every on-chip buffer size as a configuration parameter. | Buffers are research variables (MR-004). | PR-006 | chief-architect | Must | pass: two buffer-size sets build and run WL-07 | Demonstration | Approved |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Pilot] Default data types | The pilot build shall compute with 8 [A9] -bit inputs and weights and 32 [A9] -bit accumulators. | Common quantised-inference format (MR-011). | PR-013 | chief-architect | Must | pass: bit-exact match with the golden model on WL-09 | Simulation | Approved |
| REQ-NUM-002 | [Prod] Data-type parameters | The production design shall take input, weight and accumulator widths as configuration parameters. | Data types are research variables (MR-004). | PR-006 | chief-architect | Must | pass: a second width set builds and matches its golden model | Simulation | Approved |
| REQ-NUM-003 | [Pilot] Accuracy | The pilot build shall keep WL-04 top-1 accuracy at or above 99 [S1] % of the FP32 reference. | Quantisation must not void study results (MR-011). | PR-013 | chief-architect | Should | ratio >= 99 [S1] % on the validation set | Test | Approved |
| REQ-NUM-004 | [Pilot] Layer bit-exactness | The pilot build shall produce WL-09 outputs bit-exact with the golden model. | First-build acceptance (MR-001). | PR-017 | chief-architect | Must | pass: 100 [S1] % of WL-09 outputs match | Test | Approved |
| REQ-NUM-005 | [Pilot] Element-wise operations | The pilot build shall execute ReLU, max-pooling and shift-based requantisation on its ALU. | Keeps ResNet layers on the accelerator between convolutions (MR-002). | PR-001 | chief-architect | Must | pass: WL-01 runs these operators on the ALU | Simulation | Approved |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Both] DMA port | The device shall access board DRAM through an AXI4 master on a 64 [S2] -bit high-performance port of the processing system. | Explicit DMA loads and stores (MR-003). | PR-005 | requirements-engineer | Must | pass: AXI4 protocol checks clean in co-simulation | Simulation | Approved |
| REQ-IF-002 | [Both] Control port | The device shall expose its control registers to the ARM host through an AXI4-Lite slave. | The driver starts runs and reads status (MR-006). | PR-008 | requirements-engineer | Must | pass: driver writes and reads every register | Demonstration | Approved |
| REQ-IF-003 | [Both] Completion signalling | The device shall set a completion flag that the driver can poll when an instruction stream finishes. | Run-to-completion handshake (MR-006). | PR-008 | requirements-engineer | Must | pass: flag set within 10 [A11] cycles of the final instruction | Simulation | Approved |
| REQ-IF-004 | [Pilot] RPC link | The pilot board shall serve the compiler's RPC protocol over its Gigabit Ethernet port. | Laptop compiles, board runs (MR-006). | PR-008 | requirements-engineer | Must | pass: WL-01 runs from a laptop over RPC | Demonstration | Approved |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Both] Compiler back end | The team's compiler shall generate the accelerator's instruction streams for WL-01 without hand-written kernels. | End-to-end compile (MR-001). | PR-001 | product-manager | Must | pass: WL-01 compiles to instruction streams automatically | Demonstration | Approved |
| REQ-SW-002 | [Both] JIT runtime and driver | The runtime shall assemble instruction streams just in time and submit them through a user-space driver on the ARM host. | Runtime and driver are part of the stack (MR-001). | PR-001 | product-manager | Must | pass: WL-01 runs through the runtime and driver | Demonstration | Approved |
| REQ-SW-003 | [Prod] Simulator | The production stack shall include a workstation simulator whose outputs equal the board's for WL-08. | Development without a board (MR-009). | PR-011 | product-manager | Should | agreement = 100 [S1] % of outputs | Simulation | Approved |
| REQ-SW-004 | [Prod] Parameter retargeting | The production stack shall read hardware parameters from one configuration file used by both the HLS build and the compiler. | No compiler changes per configuration (MR-004). | PR-006 | product-manager | Must | >= 2 [S1] parameter sets run WL-07 | Demonstration | Approved |
| REQ-SW-005 | [Prod] Licence | The production hardware and software shall be released under the compiler project's open-source licence. | Openness (MR-008). | PR-010 | product-manager | Must | pass: licence review | Inspection | Approved |
| REQ-SW-006 | [Prod] HLS source | The production hardware shall be written in a C-like HLS language that rebuilds with the vendor's free tool edition. | Easy modification (MR-005). | PR-007 | product-manager | Must | pass: bitstream rebuilt from source with the free edition | Demonstration | Approved |
| REQ-SW-007 | [Prod] Tutorials | The production release shall include tutorials from installation to WL-01 on the board. | Teaching use (MR-013). | PR-016 | product-manager | Should | pass: a new user completes the tutorial unaided | Demonstration | Approved |
| REQ-SW-008 | [Prod] Second board family | The production release shall run WL-01 on a second FPGA board family after a configuration change only. | Retargeting (MR-010). | PR-012 | product-manager | Should | pass: WL-01 runs on a second family | Demonstration | Approved |
| REQ-SW-009 | [Both] Bottleneck network | The compiler shall compile and run WL-06 on the accelerator without hand-written kernels. | Coverage of 1x1 layers (MR-012). | PR-015 | product-manager | Could | pass: WL-06 runs end to end | Demonstration | Approved |

### PKG: board and package

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Pilot] Board | The pilot build shall run on the PYNQ-Z1 board with the XC7Z020-1CLG400C device. | Student-affordable board (MR-007). | PR-009 | requirements-engineer | Must | pass: bitstream loads and WL-09 runs on the board | Demonstration | Approved |

### REL: reliability and environment

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Pilot] Operating environment | The pilot build shall be characterised at laboratory ambient with the board's passive cooling. | Research use only (MR-007). | PR-009 | requirements-engineer | Could | pass: benchmark log states ambient 25 [A12] °C | Inspection | Approved |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Both] Cycle counters | The device shall count cycles per load, compute and store unit, readable by the runtime. | Researchers study arbitration (MR-003). | PR-005 | requirements-engineer | Should | pass: counters match simulation within 1 [A11] % | Simulation | Approved |
| REQ-DBG-002 | [Prod] Instruction trace | The simulator shall log every executed instruction with its cycle. | Debug of compiler output (MR-009). | PR-011 | requirements-engineer | Should | pass: trace of WL-09 replays to the same outputs | Simulation | Approved |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Pilot] Fabric clock | The pilot build shall close timing at no less than 100 [A2] MHz in the XC7Z020's -1 speed grade. | Sets REQ-PERF-005 (MR-002). | PR-004 | chief-architect | Must | fmax >= 100 [A2] MHz in the post-route timing report | Analysis | Approved |

### PROC: device and flow

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Pilot] Target device | The pilot build shall target the Xilinx Zynq-7020 FPGA SoC. | First board (ADR-0001, MR-007). | PR-009 | cad-engineer | Must | pass: build targets XC7Z020 | Inspection | Approved |
| REQ-PROC-002 | [Prod] Tool flow | The production release shall build with the vendor's HLS and implementation tools in a version pinned in the toolchain lock. | Reproducible builds (MR-005). | PR-007 | chief-architect | Should | pass: build reproduces with the pinned version | Inspection | Approved |

## 4. Sizing used by REQ-PERF-005 and REQ-AREA-003

- Peak compute: 256 [A1] MACs × 2 × 100 [A2] MHz = 51.2 [A3] GOPS.
- On-chip buffers: 32 + 256 + 128 + 32 + 32 = 480 [A4] KB, under the 490 [A5] KB cap, which is 80% of the device's 4.9 [S2] Mb.

## 5. Change control

- After G2: `docs/requirements/**` is frozen; a change needs an open ECO (`npu-state eco open --path docs/requirements/srs.md --reason "..."`).

| Revision | Date | Change | ECO |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | First draft from PRD revision 0.1 | none |
| 0.2 | 2026-12-14 | Rows accepted by chief-architect set to Approved | none |

## 6. Withdrawn requirements

None yet.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1: targets of WL-01 to WL-09.
- [S2] Xilinx DS190 v1.11.1, 2018-07-02: Z-7020 with 220 DSP slices, 53,200 LUTs, 4.9 Mb block RAM, four 64-bit AXI HP ports. https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_SoC_Overview.pdf

## Assumptions

- [A1] GEMM core of 256 INT8 MACs per cycle (a 16 by 16 matrix-vector tile at batch one); with two INT8 MACs packed per DSP slice it needs about 128 DSP slices, inside the 220 available [S2]; chief-architect estimate.
- [A2] 100 MHz fabric clock for an HLS design on the -1 speed grade; chief-architect estimate.
- [A3] Arithmetic in section 4.
- [A4] Buffer sizes: weights get the largest share for reuse; powers of two; chief-architect estimate.
- [A5] Resource caps at 90% of DSP slices and 80% of LUTs and block RAM, leaving room for routing and user extensions.
- [A6] Board power cap for the standard 5 V supply without extra cooling.
- [A7] One 64-bit HP port at 100 MHz moves 0.8 GB/s; used as the sustained target.
- [A8] Not used in this revision.
- [A9] Default widths: 8-bit inputs and weights, 32-bit accumulators.
- [A10] Not used in this revision.
- [A11] Completion-flag latency and counter tolerance, requirements-engineer judgement.
- [A12] Laboratory ambient temperature.
