# System requirements specification: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-SRS | 0.1 | Draft | 2026-12-14 | requirements-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU
**Accountable:** chief-architect
**Inputs:** `docs/product-research/requirements/prd.md`, `docs/product-research/concept/mrd.md`, `docs/product-research/concept/workload-catalogue.md`

> Template from the `system-requirements-spec` skill. Every row and assumption marked EXAMPLE shows the format only: replace it and delete the marker. Keep the SRS table header exactly and give every number an `[S#]` or `[A#]` tag. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Scope and profiles

- **Production** (`[Prod]`): EXAMPLE: the edge module of the deferred commercial track.
- **Pilot tile** (`[Pilot]`): EXAMPLE: the same architecture at small scale on SkyWater SKY130 [S1] through a Tiny Tapeout shuttle. It proves the flow and bring-up path, not production PPA.
- **Both** (`[Both]`): one requirement that binds the pilot and production alike.
- EXAMPLE: The automotive profile is off, so the SRS has no `SAF` area.

## 2. Conventions

- `ID` is `REQ-<AREA>-NNN`, unique in this file and never reused. `Title` starts with the scope tag; the subject of the requirement matches it.
- One `shall` per requirement. Numbers carry `[S#]` or `[A#]`; workload conditions come from the `WL-` ID.
- `Priority` is MoSCoW (Must, Should, Could); "won't have this time" items are PRD non-goals.
- `Verification` is Test, Analysis, Inspection, Demonstration or Simulation. `Status` moves Draft → Proposed → Approved.
- A Rationale that starts with `MVP-scaled:` marks a requirement set below the market references on purpose; section 3 lists them.
- Related files: block budgets in `ppa-budget.md`, power states in `power-states.md`, interfaces in `interfaces.md`, the target spec sheet in `target-spec-sheet.md`.

## 3. MVP scale

EXAMPLE: The MRD declares NX-1 a minimum viable product at half the market references' context length and on-chip memory [A18]. Rows scaled for the MVP:

| Requirement | MVP value | Market reference value | Scale |
| --- | --- | --- | --- |
| EXAMPLE: REQ-MEM-002 | 4096 [A9] tokens | 8192 [A18] tokens | 1/2 |
| EXAMPLE: REQ-MEM-004 | 4 [A16] MB | 8 [A18] MB | 1/2 |

## 4. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] EXAMPLE: Decode throughput | The production device shall generate at least 20 [A1] output tokens/s on WL-01 at the catalogue's model, precision, sequence lengths and batch. | Interactive chat needs a reading-speed token rate (MR-001). | PR-001 | chief-architect | Must | TPS >= 20 [A1] tokens/s, measured as MLPerf Client TPS [S2] | Test | Draft |
| REQ-PERF-002 | [Prod] EXAMPLE: Time to first token | The production device shall return the first output token of WL-01 within 1.0 [A2] s of receiving the prompt. | A slow first token is the delay users notice most (MR-001). | PR-002 | chief-architect | Should | TTFT <= 1.0 [A2] s, MLPerf Client definition [S2] | Test | Draft |
| REQ-PERF-003 | [Pilot] EXAMPLE: Forward-pass cycles | The pilot tile shall complete one forward pass of WL-03 in at most 50000 [A3] core clock cycles. | Proves the dataflow and nonlinear units at small scale (MR-007). | PR-008 | chief-architect | Must | cycles <= 50000 [A3] in RTL simulation | Simulation | Draft |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] EXAMPLE: Active power | The production device shall draw no more than 5000 [A4] mW averaged over a WL-01 decode run at the REQ-PERF-001 operating point. | Fits a passively cooled M.2 module (MR-002). | PR-003 | chief-architect | Must | average power <= 5000 [A4] mW | Test | Draft |
| REQ-PWR-002 | [Pilot] EXAMPLE: Tile power | The pilot tile shall draw no more than 20 [A5] mW from the 1.8 V [S9] core supply while running WL-03 at the REQ-CLK-001 clock. | Keeps the demo-board supply simple (MR-007). | PR-008 | chief-architect | Should | core power <= 20 [A5] mW | Analysis | Draft |
| REQ-PWR-003 | [Prod] EXAMPLE: Device power states | The production device shall implement the D0, D0-idle, D3hot and D3cold states with the limits in docs/product-research/requirements/power-states.md. | The host reaches deep idle only when the device reaches runtime D3 (MR-002). | PR-003 | chief-architect | Must | pass: every state and transition in power-states.md measured within its limits | Test | Draft |
| REQ-PWR-004 | [Pilot] EXAMPLE: Pilot power states | The pilot tile shall keep its memory contents while the host stops its clock. | Bring-up needs a safe stop without reloading weights (MR-007). | PR-008 | chief-architect | Could | pass: memory read-back after a clock stop matches the data written | Test | Draft |
| REQ-PWR-005 | [Prod] EXAMPLE: Duty-cycle average power | The production device shall average no more than 800 [A15] mW over the duty cycle in docs/product-research/requirements/power-states.md. | Laptop battery life depends on the average, not the peak (MR-002). | PR-003 | chief-architect | Should | average power <= 800 [A15] mW over the duty-cycle profile | Analysis | Draft |

### AREA: area

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Prod] EXAMPLE: Die area | The production die shall not exceed 40 [A6] mm². | Die cost target of the NRE model (MR-002). | MR-002 | chief-architect | Should | die area <= 40 [A6] mm² | Analysis | Draft |
| REQ-AREA-002 | [Pilot] EXAMPLE: Tile footprint | The pilot design shall fit in a 2x2 [A7] Tiny Tapeout Sky130 tile project. | Shuttle cost scales with tiles; 2x2 is a valid shape [S3] (MR-007). | PR-008 | chief-architect | Must | pass: shuttle precheck accepts the 2x2 [A7] GDS | Inspection | Draft |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] EXAMPLE: DRAM bandwidth | The production device shall sustain at least 100 [A8] GB/s of DRAM read bandwidth. | Decode is bandwidth-bound, so REQ-PERF-001 needs it (MR-001). | PR-001 | chief-architect | Must | sustained read bandwidth >= 100 [A8] GB/s on a streaming kernel | Test | Draft |
| REQ-MEM-002 | [Prod] EXAMPLE: KV-cache capacity | The production device shall hold the KV cache of WL-01 for a context of 4096 [A9] tokens at INT8 without host memory. | MVP-scaled: half the market references' context (section 3); long prompts must not spill to the host (MR-001). | PR-001, PR-002 | chief-architect | Must | capacity >= 4096 [A9] tokens by the KV-cache formula | Analysis | Draft |
| REQ-MEM-003 | [Pilot] EXAMPLE: On-tile memory | The pilot tile shall provide at least 512 [S4] bits of on-tile memory for weights and activations. | Latch storage of 512 bits fits one Tiny Tapeout tile [S4] and holds the WL-03 working set (MR-007). | PR-008 | chief-architect | Must | memory >= 512 [S4] bits; pass on a march test | Test | Draft |
| REQ-MEM-004 | [Prod] EXAMPLE: Retained SRAM | The production device shall retain at least 4 [A16] MB of weight SRAM in the D3hot-retention state. | MVP-scaled: half the market references' on-chip memory (section 3); resuming without reloading weights keeps wake latency short (MR-002). | PR-003 | chief-architect | Should | retained SRAM >= 4 [A16] MB; pass: contents intact after a D3hot cycle | Test | Draft |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Prod] EXAMPLE: Accuracy versus FP16 | The production device shall keep WL-01 accuracy within 1.0 [A10] percentage point of the FP16 reference on the catalogue's accuracy benchmark. | Quantization must not cost visible quality (MR-003). | PR-004 | chief-architect | Must | accuracy delta <= 1.0 [A10] point versus FP16 | Test | Draft |
| REQ-NUM-002 | [Pilot] EXAMPLE: Bit-exact with golden model | The pilot tile shall produce outputs bit-exact with the Python golden model for every WL-03 test vector. | Bit-exact comparison is the project's proof method (MR-007). | PR-008 | chief-architect | Must | pass: every vector matches bit for bit | Simulation | Draft |
| REQ-NUM-003 | [Prod] EXAMPLE: Number formats | The production device shall support INT4 and INT8 weights with INT8 and FP16 activations. | Matches the client NPUs in the scorecard (MR-003). | PR-004 | chief-architect | Must | pass: each format runs the operator test suite | Test | Draft |
| REQ-NUM-004 | [Both] EXAMPLE: Nonlinear operators in hardware | The device shall execute softmax, LayerNorm, RMSNorm, GELU, SiLU and RoPE on on-chip units without host fallback. | No reference NPU documents hardware for these (MR-008). | PR-009 | chief-architect | Must | pass: no operator of WL-01 or WL-03 falls back to the host | Simulation | Draft |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Prod] EXAMPLE: Host interface | The production device shall connect to the host over PCIe 4.0 [S5] with 4 [A11] lanes. | M.2 modules attach over PCIe (MR-004). | PR-005 | requirements-engineer | Must | pass: link trains at 16 GT/s [S5] on 4 [A11] lanes | Test | Draft |
| REQ-IF-002 | [Pilot] EXAMPLE: SPI host link | The pilot tile shall expose an SPI target on the bidirectional pins and use no more than the 24 [S6] user IO pins of a Tiny Tapeout project. | The shuttle gives each project fixed IO (MR-007). | PR-008 | requirements-engineer | Must | pass: pin map in interfaces.md uses <= 24 [S6] pins | Inspection | Draft |
| REQ-IF-003 | [Prod] EXAMPLE: DRAM interface | The production device shall use an LPDDR5X interface as defined in JEDEC JESD209-5B [S7]. | Edge competitors attach LPDDR4X or LPDDR5X (MR-001). | PR-001 | requirements-engineer | Must | pass: controller and PHY train at the data rate in interfaces.md | Test | Draft |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Prod] EXAMPLE: Model import | The production software stack shall import ONNX models and run any unsupported operator on the host CPU. | Developers start from ONNX and PyTorch exports (MR-005). | PR-006 | product-manager | Must | pass: WL-01 imports from ONNX and runs end to end | Demonstration | Draft |
| REQ-SW-002 | [Pilot] EXAMPLE: Host driver | The pilot tile shall be driven by a Python host driver on the Tiny Tapeout demo board. | Bring-up without custom hardware; the board's RP2040 already drives the clock [S8] (MR-007). | PR-008 | product-manager | Should | pass: driver loads WL-03 and reads back the result | Demonstration | Draft |
| REQ-SW-003 | [Both] EXAMPLE: Licence | The device shall ship its RTL and host software under the Apache License 2.0 [S11]. | Open releases let partners audit and reuse the design (MR-005). | PR-006 | product-manager | Should | pass: every source file carries an Apache-2.0 SPDX header | Inspection | Draft |

### SEC: security

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Prod] EXAMPLE: Secure boot | The production device shall execute only firmware whose signature verifies against its root key. | Protects firmware and models on customer hardware (MR-006). | PR-007 | chief-architect | Must | pass: signed image boots; unsigned and modified images do not | Test | Draft |
| REQ-SEC-002 | [Prod] EXAMPLE: Debug lock | The production device shall disable JTAG debug access after lifecycle lock unless an authenticated unlock is presented. | An open debug port bypasses secure boot (MR-006). | PR-007 | chief-architect | Should | pass: no debug access when locked; access after authenticated unlock | Test | Draft |
| REQ-SEC-003 | [Prod] EXAMPLE: Signature agility | The production device shall accept a field update that switches firmware-signature verification to a FIPS 204 or FIPS 205 [S10] signature scheme. | Post-quantum signature standards were approved in 2024 [S10]; devices in the field outlive today's algorithms (MR-006). | PR-007 | chief-architect | Could | pass: after the update, an image signed with the new scheme boots and the old scheme is refused | Demonstration | Draft |

### PKG: package

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Prod] EXAMPLE: Module form factor | The production device shall be packaged to fit an M.2 2280 [A12] module. | OEMs integrate M.2 cards (MR-004). | PR-005 | requirements-engineer | Should | pass: package and module fit the 2280 [A12] outline | Inspection | Draft |
| REQ-PKG-002 | [Pilot] EXAMPLE: Shuttle package | The pilot tile shall use the shuttle's standard chip package and demo board. | No custom package or board for the pilot (MR-007). | PR-008 | requirements-engineer | Must | pass: design submitted through the standard shuttle flow | Inspection | Draft |

### REL: reliability

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Prod] EXAMPLE: Operating temperature | The production device shall meet all specifications at junction temperatures from 0 [A13] °C to 105 [A13] °C. | Client and edge enclosures (MR-002). | MR-002 | requirements-engineer | Should | pass at the 0 [A13] °C and 105 [A13] °C corners | Test | Draft |
| REQ-REL-002 | [Pilot] EXAMPLE: Laboratory conditions | The pilot tile shall be characterized at laboratory ambient temperature only. | The pilot proves the flow, not reliability (MR-007). | PR-008 | requirements-engineer | Could | pass: characterization report states the ambient temperature | Inspection | Draft |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Prod] EXAMPLE: JTAG test access | The production device shall provide an IEEE 1149.1 test access port [S12]. | Board test and bring-up need it (MR-007). | PR-010 | requirements-engineer | Must | pass: IDCODE and boundary scan read on the bring-up board | Test | Draft |
| REQ-DBG-002 | [Pilot] EXAMPLE: State read-out | The pilot tile shall let the host read the MAC-array and control state through the SPI link while the clock is stopped. | Silicon debug with only shuttle IO (MR-007). | PR-010 | requirements-engineer | Should | pass: read-out matches the golden-model state at a breakpoint | Test | Draft |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Pilot] EXAMPLE: Core clock | The pilot tile shall meet timing at a core clock of at least 20 [A14] MHz in the typical corner. | Below the shuttle's documented clock estimate for sky130 pads [S8] (MR-007). | PR-008 | chief-architect | Should | setup slack >= 0 at 20 [A14] MHz, typical corner | Analysis | Draft |

### PROC: process and flow

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Pilot] EXAMPLE: Process | The pilot tile shall be built on the SkyWater SKY130 [S1] process with its open PDK. | Default open PDK, supported by all the open tools, with a Tiny Tapeout shuttle (MR-007). | PR-008 | cad-engineer | Must | pass: the flow runs with the sky130 PDK and passes precheck | Inspection | Draft |
| REQ-PROC-002 | [Prod] EXAMPLE: Production node decision | The production device shall use a process node chosen in an approved ADR before G3. | The node drives PPA and NRE (MR-002). | MR-002 | chief-architect | Must | pass: ADR approved before G3 | Inspection | Draft |
| REQ-PROC-003 | [Pilot] EXAMPLE: Flow runtime | The pilot design shall run through the open flow from RTL to GDS in at most 4 [A17] hours on the project's CI runner. | Short flow runs keep iteration fast before the shuttle deadline (MR-007). | PR-008 | cad-engineer | Could | flow runtime <= 4 [A17] h on the CI runner | Test | Draft |

## 5. KV-cache sizing used by REQ-MEM-002

KV-cache bytes = 2 × layers × KV heads × head dimension × context tokens × bytes per element × batch. Take the model dimensions of WL-01 from its model card (cite it in `## Sources`) and the context from [A9].

## 6. Change control

- Before G2: edit freely; raise the version in the control table and add a revision-history row for each review round.
- At G2: rows accepted by the chief-architect and the gate reviewer are `Approved`. The gate skill sets the document to `Approved` at the next major version, and `npu-gate record G2` adds the freeze glob for `docs/product-research/**`; that glob is the change control. Do not edit the file after the reviewer's verdict.
- After G2: a change needs an open ECO listing this file (`npu-state eco open --path docs/product-research/requirements/srs.md --reason "..."`). Edited rows go back to `Proposed`, then `Approved`; close the ECO afterwards. IDs are never renumbered or reused; a withdrawn requirement moves to section 7 with its ECO.

## 7. Withdrawn requirements

None yet.

## Sources

- [S1] SkyWater SKY130 open-source PDK README, https://github.com/google/skywater-pdk
- [S2] MLCommons, MLPerf Client benchmark (TTFT and TPS definitions), https://mlcommons.org/benchmarks/client/
- [S3] Tiny Tapeout Sky130 template `info.yaml` (valid tile shapes), https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S4] Tiny Tapeout memory specification (up to 512 latch bits per tile), https://tinytapeout.com/specs/memory/
- [S5] D. Das Sharma, "What's the Difference Going from PCIe 3.0 to PCIe 6.0?", Electronic Design (PCIe 4.0 at 16 GT/s), https://www.electronicdesign.com/industrial-automation/article/21136215/whats-the-difference-going-from-pcie-30-to-pcie-60
- [S6] Tiny Tapeout GPIO specification (clk, rst_n, 8 inputs, 8 outputs, 8 bidirectional), https://tinytapeout.com/specs/gpio
- [S7] JEDEC JESD209-5B announcement (LPDDR5X), https://www.businesswire.com/news/home/20210728005691/en/JEDEC-Publishes-New-and-Updated-Standards-for-Low-Power-Memory-Devices-Used-in-5G-and-AI-Applications
- [S8] Tiny Tapeout clock specification (clock from the demo board's RP2040; about 66 MHz estimate for sky130 pads), https://tinytapeout.com/specs/clock/
- [S9] SkyWater PDK documentation, foundry-provided standard cell libraries (sky130_fd_sc_hd at 1.8 V), https://skywater-pdk.readthedocs.io/en/main/contents/libraries/foundry-provided.html
- [S10] NIST, "Announcing Approval of Three Federal Information Processing Standards (FIPS) for Post-Quantum Cryptography", 13 August 2024 (FIPS 203, 204, 205), https://www.nist.gov/news-events/news/2024/08/announcing-approval-three-federal-information-processing-standards-fips
- [S11] Apache License, Version 2.0, https://www.apache.org/licenses/LICENSE-2.0
- [S12] M. Williams, "Low Pin-count Debug Interfaces for Multi-device Systems", ARM, 2009 (IEEE 1149.1 pins), https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Low_Pin-Count_Debug_Interfaces_for_Multi-device_Systems.pdf

## Assumptions

- [A1] EXAMPLE: 20 tokens/s target on WL-01, set above the best normalized competitor in `docs/product-research/competition/benchmarks.md`.
- [A2] EXAMPLE: First-token target from the PRD.
- [A3] EXAMPLE: Cycle budget for one WL-03 forward pass from the S1 operation count.
- [A4] EXAMPLE: Module power cap from the M.2 thermal envelope in the business case.
- [A5] EXAMPLE: Pilot core power from a spreadsheet estimate at the REQ-CLK-001 clock.
- [A6] EXAMPLE: Die-area cap from the NRE model's die-cost target.
- [A7] EXAMPLE: Two-by-two tile booking (state `tile` fixed at 2x2) from the shuttle-selection cost trade-off.
- [A8] EXAMPLE: Bandwidth from the decode roofline of WL-01 at the REQ-PERF-001 target.
- [A9] EXAMPLE: Context length from the MRD's MVP scale.
- [A10] EXAMPLE: Accuracy tolerance agreed with the product-manager.
- [A11] EXAMPLE: Lane count matching competitor M.2 modules in `docs/product-research/competition/competitors.md`.
- [A12] EXAMPLE: Module size class from the PRD's form-factor requirement.
- [A13] EXAMPLE: Junction temperature range for client and edge enclosures.
- [A14] EXAMPLE: Pilot clock target below the shuttle IO limit.
- [A15] EXAMPLE: Average-power target from the laptop battery-life goal in the MRD.
- [A16] EXAMPLE: Retained weight SRAM sized to the largest always-resident model segment at the MVP scale.
- [A17] EXAMPLE: Flow runtime target from the team's CI time budget.
- [A18] EXAMPLE: Market reference values and the MVP scale as declared in the MRD.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | EXAMPLE: First draft from PRD version 0.1 |
