# System requirements specification: client NPU IP (CN-4K)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-SRS | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** CN-4K, the MVP configuration of a licensable client NPU IP core
**Accountable:** chief-architect
**Inputs:** `docs/product-research/requirements/prd.md` (0.1), `docs/product-research/concept/mrd.md` (1.0, frozen), `docs/product-research/concept/workload-catalogue.md` (1.0)

## 1. Scope and profiles

- **Production** (`[Prod]`): the reference configuration a licensee receives: one CN-4K core (4,096 [A1] INT8 MACs per cycle, local SRAM, non-GEMM unit, DMA, AXI ports, control processor) implemented by the licensee on a 5 nm-class commercial node, plus the configuration options (one to four cores; local SRAM size). Production rows are verified by simulation, analysis on the reference node, FPGA prototype or a later test chip.
- **Pilot tile** (`[Pilot]`): the core's compute element on SkyWater Sky130 through Tiny Tapeout TTSKY27a in four-by-two tiles, as chosen in ADR-0001 and ADR-0002 [S10][S11]. It proves function and numerics bit-exact, not production performance, power or area.
- **Both** (`[Both]`): one requirement that binds the pilot and production alike.
- The automotive profile is off, so the SRS has no `SAF` area. Packaging (`PKG`) does not apply to soft IP; the pilot's package is the Tiny Tapeout dev kit, recorded in the spec sheet.

## 2. Conventions

- `ID` is `REQ-<AREA>-NNN`, unique and never reused. `Title` starts with the scope tag.
- One `shall` per requirement. Numbers carry `[S#]` or `[A#]`; workload conditions come from the `WL-` ID.
- `Priority` is MoSCoW; "won't have this time" items are PRD non-goals.
- `Verification` is Test, Analysis, Inspection, Demonstration or Simulation. `Status` moves Draft → Proposed → Approved.
- A Rationale that starts with `MVP-scaled:` marks a requirement set below the market references on purpose; section 3 lists them.
- Related files: block budgets in `ppa-budget.md`, power states in `power-states.md`, interfaces in `interfaces.md`, the target spec sheet in `target-spec-sheet.md`.

## 3. MVP scale

The MRD declares CN-4K a minimum viable, scaled-down configuration of its market references [S2]. Rows scaled for the MVP:

| Requirement | MVP value | Market reference value | Scale |
| --- | --- | --- | --- |
| REQ-PERF-001 | 10.24 [A1] TOPS INT8 | Intel NPU 4 48 TOPS; AMD XDNA 2 50 TOPS [S2] | About 1/5 |
| REQ-PERF-003 | 12 [S3] tokens/s on a 3.8B model | Phi Silica up to 20 tokens/s on 40+ TOPS NPUs [S5] | 3/5 |
| REQ-PERF-004 | 0.5 [S3] s first token | Phi Silica 0.23 s on 40+ TOPS NPUs [S5] | About 2x slower |
| REQ-MEM-001 | 2 [A9] MB local SRAM for 4,096 MACs | Intel NPU 5: 4.5 MB scratchpad for 12,288 MACs [S13] | Same SRAM per MAC class, about 1/2 the total |
| REQ-SEC-001 | 2 [A14] concurrent contexts | AMD XDNA 2 up to 8 concurrent streams [S15] | 1/4 |

## 4. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] Peak INT8 throughput | The CN-4K core shall execute 4096 [A1] INT8 multiply-accumulates per cycle, giving at least 10.24 [A1] TOPS INT8 at the REQ-CLK-001 clock. | MVP-scaled: one core at about a fifth of Intel NPU 4 (48 TOPS) and AMD XDNA 2 (50 TOPS) serves basic AI PCs (MR-003, MR-008). | PR-004, PR-011 | chief-architect | Must | peak >= 10.24 [A1] TOPS INT8 = 4096 [A1] MACs x 2 x 1.25 [A12] GHz | Analysis | Approved |
| REQ-PERF-002 | [Prod] Peak INT4-weight throughput | The CN-4K core shall execute INT4-weight by INT8-activation products at twice its INT8 MAC rate. | 4-bit weights halve weight traffic for small LLMs (MR-006). | PR-009 | chief-architect | Should | peak >= 20.48 [A1] TOPS with INT4 weights | Analysis | Approved |
| REQ-PERF-003 | [Prod] Assistant decode rate | The reference configuration shall decode at least 12 [S3] tokens/s on WL-01. | MVP-scaled: Phi Silica reaches up to 20 tokens/s on 40+ TOPS NPUs; 12 tokens/s is reading speed on a fifth of the compute (MR-003). | PR-004 | chief-architect | Must | >= 12 [S3] tokens/s on WL-01 in the S4 performance model, then on the FPGA prototype | Simulation | Approved |
| REQ-PERF-004 | [Prod] Short-prompt first token | The reference configuration shall return the first token of WL-02 within 0.5 [S3] s. | MVP-scaled: Phi Silica's 0.23 s comes from a 40+ TOPS NPU (MR-004). | PR-005 | chief-architect | Should | TTFT <= 0.5 [S3] s on WL-02 | Simulation | Approved |
| REQ-PERF-005 | [Prod] Document-prompt first token | The reference configuration shall return the first token of WL-03 within 3.0 [S3] s. | An 830-token prompt is the MLPerf Client structured-text case (MR-004). | PR-006 | chief-architect | Should | TTFT <= 3.0 [S3] s on WL-03 | Simulation | Approved |
| REQ-PERF-006 | [Prod] Camera effect frame rate | The reference configuration shall process WL-06 at no less than 30 [S3] frames/s. | Background effects must keep up with the camera (MR-001). | PR-001 | chief-architect | Must | >= 30 [S3] frames/s on WL-06 | Simulation | Approved |
| REQ-PERF-007 | [Prod] Voice focus rate | The reference configuration shall process WL-08 at a real-time factor of no more than 0.2 [S3]. | Voice focus must leave time for the rest of the audio chain (MR-001). | PR-002 | chief-architect | Must | real-time factor <= 0.2 [S3] on WL-08 | Simulation | Approved |
| REQ-PERF-008 | [Prod] Live caption rate | The reference configuration shall process WL-09 at a real-time factor of no more than 0.25 [S3]. | Captions must keep up with speech (MR-007). | PR-010 | chief-architect | Should | real-time factor <= 0.25 [S3] on WL-09 | Simulation | Approved |
| REQ-PERF-009 | [Prod] ResNet-50 throughput | The reference configuration shall process at least 600 [S3] ResNet50-v1.5 inferences/s on WL-11. | Licensees compare NPU IP on ResNet-50 (MR-012). | PR-015 | chief-architect | Should | >= 600 [S3] inferences/s, MLPerf Offline scenario [S6] | Simulation | Approved |
| REQ-PERF-010 | [Prod] 8B-class decode | The reference configuration shall decode at least 6 [S3] tokens/s on WL-05. | MLPerf Client base models are 8B class (MR-009). | PR-012 | chief-architect | Could | >= 6 [S3] tokens/s on WL-05 | Simulation | Approved |
| REQ-PERF-011 | [Prod] Four-core configuration | The IP shall support a four-core configuration with at least 40.96 [A2] TOPS INT8 peak. | Copilot+ PCs need 40+ TOPS [S4] (MR-008). | PR-011 | chief-architect | Must | peak >= 40.96 [A2] TOPS INT8 in the four-core configuration; pass: same driver and compiler build | Analysis | Approved |
| REQ-PERF-012 | [Pilot] Pilot MAC rate | The pilot tile shall execute 16 [S10] INT8 multiply-accumulates per cycle at the REQ-CLK-002 clock. | Proves the core's MAC datapath at one 256th of its size (MR-015). | PR-018 | chief-architect | Must | 16 [S10] MACs per cycle, 1.6 [A4] GOPS at 50 [S8] MHz | Simulation | Approved |
| REQ-PERF-013 | [Pilot] Pilot forward pass | The pilot tile shall complete one WL-13 forward pass in no more than 50000 [A4] cycles. | Keeps bring-up runs short with operands streamed over the IO (MR-015). | PR-018 | chief-architect | Should | cycles <= 50000 [A4] in RTL simulation | Simulation | Approved |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Peak active power | The CN-4K core shall draw no more than 1500 [A5] mW at peak INT8 throughput on WL-11 at the REQ-CLK-001 clock. | Sets the efficiency licensees budget for (at least 6.8 TOPS/W [A5]) (MR-002, MR-017). | PR-003, PR-019 | chief-architect | Must | power <= 1500 [A5] mW on the reference node, typical corner | Analysis | Approved |
| REQ-PWR-002 | [Prod] Camera effect energy | The reference configuration shall use no more than 1 [S3] mJ of NPU energy per WL-07 frame. | A call-long effect must not shorten battery life noticeably (MR-002). | PR-003 | chief-architect | Must | energy <= 1 [S3] mJ per frame at the NPU rail on WL-07 | Analysis | Approved |
| REQ-PWR-003 | [Prod] Idle power | The CN-4K core shall draw no more than 20 [A6] mW in the D0-idle state. | Between frames and tokens the NPU sits clock-gated (MR-014). | PR-017 | chief-architect | Should | D0-idle power <= 20 [A6] mW | Analysis | Approved |
| REQ-PWR-004 | [Prod] Retention power | The CN-4K core shall draw no more than 0.5 [A6] mW in the Retention state. | Near-zero idle power protects standby battery life (MR-014). | PR-017 | chief-architect | Should | Retention power <= 0.5 [A6] mW | Analysis | Approved |
| REQ-PWR-005 | [Prod] Power states | The CN-4K core shall implement the D0-active, D0-idle, Retention and Off states with the limits in docs/product-research/requirements/power-states.md. | The SoC power manager needs defined states and latencies (MR-014). | PR-017 | chief-architect | Must | pass: every state and transition in power-states.md simulated within its limits | Simulation | Approved |
| REQ-PWR-006 | [Pilot] Pilot power | The pilot tile shall draw no more than 10 [A7] mW from its 1.8 [S12] V core supply while running WL-13 at the REQ-CLK-002 clock. | Keeps the dev-kit supply simple (MR-015). | PR-018 | chief-architect | Should | core power <= 10 [A7] mW | Analysis | Approved |
| REQ-PWR-007 | [Prod] Published energy | The IP datasheet shall state NPU energy for WL-01, WL-06, WL-08 and WL-11 with voltage, clock and node. | Licensees budget battery life before tape-out; no competitor publishes it (MR-018). | PR-020 | chief-architect | Should | pass: four energy figures with conditions in the datasheet | Inspection | Approved |
| REQ-PWR-008 | [Pilot] Pilot clock stop | The pilot tile shall keep its register contents with its clock stopped while drawing no more than 0.05 [A17] mW. | Bring-up pauses the clock between vector sets without reloading (MR-015). | PR-018 | chief-architect | Could | leakage <= 0.05 [A17] mW; pass: register read-back after a clock stop matches the data written | Test | Approved |

### AREA: area

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Prod] Core area | The CN-4K core with 2 [A9] MB of local SRAM shall occupy no more than 1.5 [A8] mm² on the 5 nm-class reference node. | Entry SoCs cannot spend much die on the NPU (MR-017). | PR-019 | chief-architect | Should | area <= 1.5 [A8] mm² after reference place and route | Analysis | Approved |
| REQ-AREA-002 | [Pilot] Pilot footprint | The pilot tile shall fit in one 4x2 [S7] Tiny Tapeout Sky130 project of about 144288 [S7] µm² with cell area no more than 86573 [S8] µm². | The owner fixed the tile size; 60% is the template's placement density (MR-015). | PR-018 | cad-engineer | Must | cell area <= 86573 [S8] µm²; pass: Tiny Tapeout precheck | Inspection | Approved |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] Local SRAM | The CN-4K core shall hold 2048 [A9] KiB of local SRAM in the reference configuration. | MVP-scaled: Intel NPU 5 holds 4.5 MB for three times the MACs; weights stream from system memory (MR-003, MR-010). | PR-004, PR-013 | chief-architect | Must | local SRAM = 2048 [A9] KiB | Inspection | Approved |
| REQ-MEM-002 | [Prod] SRAM configuration option | The IP shall offer local SRAM sizes of 1024, 2048 and 4096 [A9] KiB as a configuration option. | Licensees trade area against reuse (MR-010, MR-017). | PR-013 | chief-architect | Should | pass: three sizes synthesise and pass regression | Simulation | Approved |
| REQ-MEM-003 | [Prod] System memory bandwidth | The CN-4K core shall sustain at least 64 [A10] GB/s of reads from system memory through its AXI managers. | WL-01 needs about 22.8 [S3] GB/s of weight reads; the rest covers activations, KV cache and headroom (MR-003). | PR-004 | chief-architect | Must | >= 64 [A10] GB/s in AXI simulation | Simulation | Approved |
| REQ-MEM-004 | [Prod] Weight streaming | The CN-4K core shall stream weights from system memory when a model exceeds local SRAM. | Small LLMs do not fit in 2 MB (MR-003). | PR-004 | chief-architect | Must | pass: WL-01 runs with weights streamed from system memory | Simulation | Approved |
| REQ-MEM-005 | [Pilot] Pilot operand storage | The pilot tile shall stream weights and activations through the tile IO and hold no more than 192 [S10] bits of operand skew registers. | Removes the 2,048-bit buffer to fit 4x2 (ADR-0001) (MR-015). | PR-018 | chief-architect | Should | skew storage <= 192 [S10] bits | Inspection | Approved |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Both] INT8 datapath | The MAC datapath shall multiply INT8 weights by INT8 activations into accumulators of at least 24 [A11] bits. | INT8 runs every vision and speech row (MR-005). | PR-008 | chief-architect | Must | pass: bit-exact INT8 matrix products against the golden model with >= 24 [A11]-bit accumulation | Simulation | Approved |
| REQ-NUM-002 | [Both] INT4-weight mode | The MAC datapath shall multiply INT4 weights by INT8 activations. | Halves weight traffic for small LLMs (MR-006). | PR-009 | chief-architect | Must | pass: bit-exact INT4-weight products against the golden model | Simulation | Approved |
| REQ-NUM-003 | [Prod] 16-bit activations | The CN-4K core shall multiply INT4 weights by 16-bit activations natively. | Windows runs Phi Silica with 4-bit weights and 16-bit activations [S5] (MR-006). | PR-009 | chief-architect | Must | pass: WL-01 runs with 4-bit weights and 16-bit activations without host fallback | Simulation | Approved |
| REQ-NUM-004 | [Prod] FP16 mode | The CN-4K core shall execute FP16 multiply-accumulates at no less than half its INT8 MAC rate. | Some licensee models stay in FP16; Intel NPU 4 runs FP16 at half its INT8 rate [S16] (MR-005). | PR-008 | chief-architect | Should | peak >= 5.12 [A3] TOPS FP16 | Analysis | Approved |
| REQ-NUM-005 | [Prod] Assistant accuracy | The toolchain and core shall keep the WL-04 task score at no less than 98% [S3] of the BF16 reference. | 4-bit weights must not visibly degrade answers (MR-005). | PR-007 | chief-architect | Must | >= 98% [S3] of BF16 on WL-04 | Test | Approved |
| REQ-NUM-006 | [Prod] Vision accuracy | The toolchain and core shall keep WL-12 top-1 accuracy at no less than 99% [S6] of FP32. | MLPerf quality target (MR-005). | PR-008 | chief-architect | Must | >= 99% [S6] of FP32 (76.46% [S6] top-1) on WL-12 | Test | Approved |
| REQ-NUM-007 | [Prod] Speech accuracy | The toolchain and core shall keep WL-10 word accuracy at no less than 99% [S6] of FP32. | MLPerf quality target (MR-005). | PR-008 | chief-architect | Must | >= 99% [S6] of FP32 on WL-10 | Test | Approved |
| REQ-NUM-008 | [Both] Softmax and RMSNorm | The non-GEMM unit shall compute softmax and RMSNorm in fixed point with a mean absolute error no larger than 1/256 [S3] against FP32. | Transformer operators must not fall back to the host (MR-006). | PR-009, PR-018 | chief-architect | Should | mean absolute error <= 1/256 [S3] on WL-14 | Simulation | Approved |
| REQ-NUM-009 | [Prod] Activation functions | The non-GEMM unit shall compute GELU and SiLU without host fallback. | Phi-4-mini and Whisper use these activations (MR-006). | PR-009 | chief-architect | Should | pass: WL-01 and WL-09 run with no activation on the host | Simulation | Approved |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Prod] Memory interfaces | The CN-4K core shall provide two [A10] 256-bit [A10] AXI4 manager ports for system memory access. | Standard SoC fabrics accept AXI managers; licensable NPUs use 128- to 512-bit AXI [S14] (MR-010). | PR-013 | requirements-engineer | Must | pass: AXI4 protocol checker clean on both ports at 256 [A10] bits | Simulation | Approved |
| REQ-IF-002 | [Prod] Control interface | The CN-4K core shall provide one 32-bit [A10] AXI4-Lite subordinate port for its control registers. | The host CPU programs the NPU through memory-mapped registers (MR-010). | PR-013 | requirements-engineer | Must | pass: register map read and write through AXI4-Lite in simulation | Simulation | Approved |
| REQ-IF-003 | [Prod] Interrupts | The CN-4K core shall raise a level interrupt per context on job completion and on error. | The driver needs completion and error events (MR-011). | PR-014 | requirements-engineer | Must | pass: 2 [A14] interrupt lines asserted on completion and error in simulation | Simulation | Approved |
| REQ-IF-004 | [Prod] Power-management handshake | The CN-4K core shall accept power-state requests from the SoC power controller through a request and acknowledge handshake. | The SoC sequences D0-idle, Retention and Off (MR-014). | PR-017 | requirements-engineer | Should | pass: every power-states.md transition completes through the handshake in simulation | Simulation | Approved |
| REQ-IF-005 | [Pilot] Pilot pins | The pilot tile shall use only the 24 [S9] Tiny Tapeout pins: 8 inputs, 8 outputs and 8 bidirectional. | Tiny Tapeout provides no other pins (MR-015). | PR-018 | requirements-engineer | Must | pass: pin map uses <= 24 [S9] pins; Tiny Tapeout precheck passes | Inspection | Approved |
| REQ-IF-006 | [Pilot] Pilot host link | The pilot tile shall accept commands and read-back over SPI and operands over an 8-bit [S9] input stream. | The dev kit's microcontroller drives the pilot (MR-015). | PR-018 | requirements-engineer | Must | pass: WL-13 loaded and read back over SPI and the stream port at bring-up | Test | Approved |

### SW: software and documentation

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Prod] Windows driver | The IP release shall include a Windows NPU driver through which ONNX Runtime runs the catalogue models. | Windows ties AI features to the NPU, and no licensable competitor documents a Windows driver (MR-011). | PR-014 | product-manager | Must | pass: WL-01 to WL-12 run on Windows through the driver on the FPGA prototype | Demonstration | Approved |
| REQ-SW-002 | [Prod] Linux driver | The IP release shall include a Linux kernel driver and user-space runtime. | Licensees bring up and test on Linux first (MR-011). | PR-014 | product-manager | Must | pass: WL-01 to WL-12 run on Linux through the driver on the FPGA prototype | Demonstration | Approved |
| REQ-SW-003 | [Prod] ONNX Runtime provider | The IP release shall include an ONNX Runtime execution provider that runs every catalogue model without hand-written kernels. | PC software reaches NPUs through ONNX Runtime (MR-011). | PR-014 | product-manager | Must | pass: 12 [S3] catalogue models import and run with no custom kernels | Demonstration | Approved |
| REQ-SW-004 | [Prod] Quantisation tools | The compiler shall quantise weights to INT4 and INT8 and activations to INT8 and 16-bit from FP16 or BF16 models. | Licensees start from full-precision models (MR-005, MR-006). | PR-007, PR-009 | product-manager | Should | pass: WL-04 meets REQ-NUM-005 from a BF16 checkpoint | Demonstration | Approved |
| REQ-SW-005 | [Prod] Published benchmarks | The product team shall publish MLPerf Client and MLPerf Inference ResNet-50 results for the reference configuration. | Buyers compare on public benchmarks (MR-012). | PR-015 | product-manager | Should | pass: results published with configuration and node | Inspection | Approved |
| REQ-SW-006 | [Prod] Integration deliverables | The IP release shall include an integration guide, a register map, a datasheet and reference-node area and power figures. | Licensees integrate from documents (MR-010). | PR-013 | product-manager | Must | pass: the four documents are in the release package | Inspection | Approved |
| REQ-SW-007 | [Pilot] Pilot golden model | The pilot shall ship a Python golden model and test vectors under an open licence. | Published vectors back the licensing differentiator (MR-015). | PR-018 | product-manager | Should | pass: golden model reproduces every WL-13 vector | Inspection | Approved |

### SEC: security and isolation

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Prod] Concurrent contexts | The CN-4K core shall run two [A14] contexts concurrently with separate memory windows. | MVP-scaled: XDNA 2 runs up to 8 isolated streams; effects plus assistant need two (MR-013). | PR-016 | chief-architect | Should | pass: WL-06 and WL-01 run concurrently, each meeting its PERF row, in simulation | Simulation | Approved |
| REQ-SEC-002 | [Prod] Context isolation | The CN-4K core shall block any access by one context to the other context's memory window. | A feature must not read another feature's data (MR-013). | PR-016 | chief-architect | Should | pass: cross-context access raises an error interrupt and is not performed | Simulation | Approved |
| REQ-SEC-003 | [Prod] Firmware authentication | The CN-4K control processor shall run only firmware whose signature the SoC root of trust has verified. | Licensee SoCs require authenticated firmware (MR-010). | PR-013 | chief-architect | Should | pass: modified firmware is rejected in simulation | Simulation | Approved |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Prod] Performance counters | The CN-4K core shall count cycles, MAC operations, stall cycles and bytes moved per context. | Licensees and the compiler team tune models with counters (MR-012). | PR-015 | requirements-engineer | Should | pass: counters match simulation within 1% [A15] on WL-11 | Simulation | Approved |
| REQ-DBG-002 | [Pilot] Pilot read-back | The pilot tile shall read back every configuration register and accumulator over SPI. | Bring-up needs visibility (MR-015). | PR-018 | requirements-engineer | Should | pass: read-back of every register at bring-up | Test | Approved |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Prod] Core clock | The CN-4K core shall close timing at no less than 1.25 [A12] GHz on the 5 nm-class reference node at nominal voltage. | Sets the peak throughput of REQ-PERF-001 (MR-003). | PR-004, PR-011 | chief-architect | Must | fmax >= 1.25 [A12] GHz at the typical corner in reference place and route | Analysis | Approved |
| REQ-CLK-002 | [Pilot] Pilot clock | The pilot tile shall close timing at 50 [S8] MHz in the Tiny Tapeout Sky130 flow. | The template's 20 [S8] ns clock period (MR-015). | PR-018 | cad-engineer | Must | setup slack >= 0 [S8] at a 20 [S8] ns period in the flow's signoff | Analysis | Approved |
| REQ-CLK-003 | [Prod] Clock gating | The CN-4K core shall gate the clock of each idle sub-block. | Idle power depends on gating (MR-014). | PR-017 | chief-architect | Should | pass: gated sub-blocks show no clock toggles in idle simulation | Simulation | Approved |

### PROC: process and flow

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Pilot] Pilot process | The pilot tile shall be built on SkyWater Sky130 through Tiny Tapeout TTSKY27a with the open flow. | ADR-0002 chose the shuttle and PDK (MR-015). | PR-018 | cad-engineer | Must | pass: GDS accepted by the TTSKY27a precheck | Inspection | Approved |
| REQ-PROC-002 | [Prod] Reference node | The CN-4K RTL shall be synthesisable on 5 nm-class and 6 nm-class commercial nodes, with one 5 nm-class reference implementation. | Client SoCs ship on these nodes, for example the CIX P1 on 6 nm (MR-010). | PR-013 | chief-architect | Must | pass: synthesis on both node classes; reference place and route on one | Analysis | Approved |
| REQ-PROC-003 | [Prod] RTL quality | The CN-4K RTL shall be lint-clean and clock-domain-crossing clean in licensee-grade signoff tools. | Licensees reject IP with lint or CDC violations (MR-010). | PR-013 | chief-architect | Should | 0 [A16] unwaived lint and CDC violations | Inspection | Approved |
| REQ-PROC-004 | [Prod] Release date | The IP shall be released for licensing no later than 2028 [S17]. | Quadric's licensee laptops ship in 2026 (MR-019). | PR-021 | chief-architect | Should | release <= 2028 [S17] | Inspection | Approved |

### REL: reliability and environment

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Prod] Junction temperature | The CN-4K reference implementation shall meet REQ-CLK-001 and REQ-PWR-001 over a junction temperature of 0 to 105 [A13] °C. | Client laptop SoCs operate in this range (MR-010). | PR-013 | requirements-engineer | Should | pass: timing and power closed at 0 and 105 [A13] °C corners | Analysis | Approved |

## 5. Quality review

- Each row checked against the nine characteristics (necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct, conforming): pass.
- Set checks: every PR is covered (PR-001 to PR-021); every `Must` MR is covered through a PR; production and pilot rows are tagged and kept apart; numbers agree with the workload catalogue (no workload target changed in S3, so nothing is back-propagated).
- The PPA budget, power-state and interface files take their roots from REQ-PWR, REQ-AREA, REQ-MEM, REQ-PERF and REQ-IF rows above.

## Sources

- [S1] Project file `docs/product-research/requirements/prd.md`, version 0.1: PR-001 to PR-021.
- [S2] Project file `docs/product-research/concept/mrd.md`, version 1.0: MVP scope (Intel NPU 4 48 TOPS, AMD XDNA 2 50 TOPS) and MR-001 to MR-019.
- [S3] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 12 tokens/s; WL-02 0.5 s; WL-03 3.0 s; WL-04 98% of BF16; WL-05 6 tokens/s; WL-06 30 frames/s; WL-07 1 mJ per frame; WL-08 real-time factor 0.2; WL-09 0.25; WL-11 600 inferences/s; WL-14 1/256; 22.8 GB/s weight reads for WL-01 (sanity check); 12 catalogue models WL-01 to WL-12.
- [S4] Microsoft Support, "Windows next-generation AI device hardware requirements", retrieved 2026-12-14: 40+ TOPS NPU for Copilot+ PCs. https://support.microsoft.com/en-us/topic/windows-next-generation-ai-device-hardware-requirements-35782169-6eab-4d63-a5c5-c498c3037364
- [S5] Microsoft Windows Experience Blog, "Phi Silica, small but mighty on-device SLM", 2024-12-06, retrieved 2026-12-14: 4-bit weights and 16-bit activations; 230 ms first token; up to 20 tokens/s. https://blogs.windows.com/windowsexperience/2024/12/06/phi-silica-small-but-mighty-on-device-slm/
- [S6] MLCommons, MLPerf Inference rules, retrieved 2026-12-14: ResNet50-v1.5 quality 99% of FP32 (76.46%); Whisper 99% of FP32; Offline scenario. https://raw.githubusercontent.com/mlcommons/inference_policies/master/inference_rules.adoc
- [S7] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, retrieved 2026-12-14: a tile is about 167 × 108 µm; 4x2 is a valid size; 8 × 167 × 108 = 144,288 µm². https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/info.yaml
- [S8] Tiny Tapeout, `ttsky-verilog-template` `src/config.json`, retrieved 2026-12-14: `PL_TARGET_DENSITY_PCT` 60 (users report up to 80 working); `CLOCK_PERIOD` 20 ns, 50 MHz. 144,288 µm² × 60% = 86,573 µm². https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json
- [S9] Tiny Tapeout, FAQ, retrieved 2026-12-14: 24 general-purpose IO pins, 8 input-only, 8 output-only and 8 bidirectional. https://tinytapeout.com/faq/
- [S10] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md`: 4 × 4 array (16 MACs per cycle), 192 skew bits, reduced non-GEMM unit.
- [S11] Project file `docs/decisions/ADR-0002-pilot-shuttle-and-pdk.md`: TTSKY27a on Sky130.
- [S12] SkyWater `sky130_fd_sc_hd__dfxtp_1` liberty JSON, characterisation corner `tt_100C_1v80` (1.80 V typical), retrieved 2026-12-14. https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/+/e95890ac25f7109e8cb0347b586a41edb48f52f3/cells/dfxtp/sky130_fd_sc_hd__dfxtp_1__tt_100C_1v80.lib.json
- [S13] PCWorld, "Panther Lake unveiled", 2025-10-09, retrieved 2026-12-14: Intel NPU 5 with 4.5 MB scratchpad, three engines of 4,096 INT8 MACs per cycle. https://www.pcworld.com/article/2928765/panther-lake-unveiled-a-deep-dive-into-intels-next-gen-laptop-cpu.html
- [S14] Arm Newsroom, "Arm Ethos-U85", 2024-04-09 (up to six 128-bit AXI5 interfaces), and Cadence Neo NPU page, 2024-03-06 (AXI 128, 256 or 512 bits), retrieved 2026-12-14. https://newsroom.arm.com/blog/ethos-u85 and https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html
- [S15] Tom's Hardware, AMD XDNA 2 deep dive, 2024, retrieved 2026-12-14: up to eight concurrent isolated streams; per-column power gating. https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5
- [S16] TechPowerUp, "Intel Lunar Lake Technical Deep Dive", page 6, retrieved 2026-12-14: 2,048 INT8 or 1,024 FP16 MACs per cycle per engine. https://techpowerup.com/review/intel-lunar-lake-technical-deep-dive/6.html
- [S17] Project file `docs/product-research/concept/ideation.md`, version 1.0: licensable MVP release in 2028.

## Assumptions

- [A1] CN-4K reference configuration from the ideation (version 1.0, assumption A2): 4,096 INT8 MACs per cycle at 1.25 GHz = 10.24 TOPS INT8; INT4 weights at twice the INT8 MAC rate = 20.48 TOPS.
- [A2] Four cores × 10.24 TOPS = 40.96 TOPS INT8, above the 40 TOPS Copilot+ threshold [S4].
- [A3] FP16 at half the INT8 MAC rate: 10.24 ÷ 2 = 5.12 TOPS, the ratio Intel NPU 4 uses [S16].
- [A4] Pilot forward-pass budget of 50,000 cycles (1 ms at 50 MHz), split in the PPA budget; pilot peak = 16 MACs × 2 × 50 MHz = 1.6 GOPS.
- [A5] Production peak power cap of 1,500 mW, set by the chief architect from the PPA budget's leaf estimates; 10.24 TOPS ÷ 1.5 W = 6.8 TOPS/W at peak, below the unconditioned 18 to 30 TOPS/W claims of IP vendors, on purpose.
- [A6] Idle (clock-gated) cap 20 mW and retention cap 0.5 mW, set by the chief architect from the PPA budget's idle and retention trees.
- [A7] Pilot core power cap of 10 mW at 50 MHz, set by the chief architect from the pilot power tree.
- [A8] Production area cap of 1.5 mm² on a 5 nm-class reference node, from the PPA budget's area tree (logic density and SRAM density anchors there).
- [A9] Local SRAM of 2,048 KiB in the reference configuration, with 1,024 and 4,096 KiB options; about 0.5 KiB per MAC, the same order as Intel NPU 5's 4.5 MB for 12,288 MACs [S13].
- [A10] Two 256-bit AXI4 manager ports at a 1.0 GHz fabric clock give 2 × 32 bytes × 1.0 GHz = 64 GB/s; the control port is 32-bit AXI4-Lite.
- [A11] Accumulators of at least 24 bits for INT8 products (24 bits in the pilot per ADR-0001; production accumulates in 32 bits).
- [A12] 1.25 GHz target clock on a 5 nm-class node at nominal voltage, as in the ideation; confirmed by reference place and route in S9 of the deferred track.
- [A13] Junction temperature range of 0 to 105 °C for client laptop SoCs, set by the chief architect; licensees with other ranges re-characterise.
- [A14] Two concurrent contexts, each with one completion-and-error interrupt line, from the MRD's MVP scope.
- [A15] Counter accuracy within 1% of simulation, a tolerance set by the requirements engineer for profiling.
- [A16] Zero unwaived lint and CDC violations is the licensee-grade release bar set by the chief architect.
- [A17] Pilot clock-stopped leakage cap of 0.05 mW, set by the chief architect from the pilot idle-power tree.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 63 requirements in 12 areas from PR-001 to PR-021; pilot and production sets |
| 0.2 | 2026-12-14 | requirements-engineer | Self-check done; rows set to Proposed for the chief architect's review; budget-derived caps (power, area, SRAM, bandwidth) aligned with ppa-budget.md |
| 0.3 | 2026-12-14 | requirements-engineer | REQ-PWR-008 added for the pilot clock-stop state; 63 rows set to Approved after the chief architect's review of the PPA budget and spec sheet |
| 1.0 | 2026-12-14 | example product owner | Approved for G2 (auto) |
