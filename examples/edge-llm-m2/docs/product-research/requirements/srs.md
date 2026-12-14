# System requirements specification: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-SRS | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** edge-llm-m2 module (production) and its Sky130 pilot tile
**Accountable:** chief-architect
**Inputs:** `docs/product-research/requirements/prd.md` (version 1.0), `docs/product-research/concept/mrd.md` (version 1.0), `docs/product-research/concept/workload-catalogue.md` (version 1.0), `docs/product-research/concept/nre-cost-model.md` (version 1.0), ADR-0001

## 1. Scope and profiles

- **Production `[Prod]`:** the M.2 2280 module and its NPU die on a 16nm/12nm FinFET node (deferred commercial track), 4 GB LPDDR4X, PCIe Gen3 x4 [S1][S2].
- **Pilot `[Pilot]`:** the engine's MAC slice, nonlinear units and control at small scale in an 8x2 Tiny Tapeout Sky130 slot on TTSKY27a, with the shuttle's 8 input, 8 output and 8 bidirectional pins [S3][S4]. It proves the engine bit-exact, not production PPA.
- **`[Both]`:** rows whose sentence binds the pilot and the production die alike.
- Settings: segment edge, PDK sky130 for the pilot, tile estimate, automotive off (no SAF area), business model commercial.

## 2. Conventions

- IDs `REQ-<AREA>-NNN`; one `shall` per row; titles start with `[Prod]`, `[Pilot]` or `[Both]`.
- Workload conditions live in `WL-` IDs of the workload catalogue [S2].
- Owners follow the system-requirements-spec defaults: PERF, PWR, AREA, MEM, NUM, CLK and SEC `chief-architect`; IF, DBG, PKG and REL `requirements-engineer`; SW `product-manager`; pilot PROC `cad-engineer`; production PROC `chief-architect`.
- Detail lives in one place: block budgets in `ppa-budget.md`, states in `power-states.md`, interfaces in `interfaces.md`, datasheet rows in `target-spec-sheet.md`.

## 3. MVP scale

Rows set at the scale the MRD declares; their Rationale starts with `MVP-scaled:` [S5].

| REQ | Parameter | Market reference | MVP value | Scale |
| --- | --- | --- | --- | --- |
| REQ-PERF-001 | Peak INT8 compute | Hailo-10H 20 TOPS [S6] | 10.24 TOPS [A1] | About half |
| REQ-PERF-002 | Peak 4-bit compute | Hailo-10H 40 TOPS INT4 [S6] | 20.48 TOPS W4A8 [A1] | About half |
| REQ-PERF-010 | YOLO11m single stream | DX-M1 about 155 YOLO11m-equivalent frames/s [S7] | 50 frames/s [S2] | About a third |
| REQ-MEM-001 | On-module DRAM | Hailo-10H 4 or 8 GB [S6] | 4 GB [S5] | Lower option |
| REQ-PKG-001 | Form factor | Hailo-10H M.2 2242 and 2280 [S6] | M.2 2280 [S5] | 2242 removed |
| REQ-REL-001 | Ambient range | Hailo-10H -40 to 85 °C [S6] | -20 to 70 °C [S5] | Narrowed |
| REQ-SW-001 | Host OS | Hailo-10H Linux, Windows, Android [S6] | Linux [S5] | Windows and Android removed |

## 4. Requirements

### PERF: performance

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PERF-001 | [Prod] Peak INT8 compute | The production device shall provide a dense peak of at least 10.24 TOPS for 8-bit x 8-bit MACs at the 1.0 GHz NPU clock [A1] | MVP-scaled: Hailo-10H offers 20 TOPS INT8 [S6]; half suffices because 1-3B decode is memory-bound and vision targets need at most 34% of it [S2] | PR-002, PR-006, PR-007 | chief-architect | Must | Peak = MACs x 2 x clock >= 10.24 TOPS | Analysis | Approved |
| REQ-PERF-002 | [Prod] Peak 4-bit-weight compute | The production device shall provide a dense peak of at least 20.48 TOPS for 4-bit-weight x 8-bit-activation (W4A8) MACs at 1.0 GHz [A1] | MVP-scaled: Hailo-10H offers 40 TOPS INT4 [S6]; W4A8 at twice the INT8 rate halves prefill time on 4-bit LLMs (MR-002) | PR-002, PR-003 | chief-architect | Must | Peak W4A8 >= 20.48 TOPS | Analysis | Approved |
| REQ-PERF-003 | [Prod] 3B decode | The production device shall decode Llama 3.2 3B Instruct at 8 tokens/s or more per user on WL-01 [S2] | MR-001; 57% of the 14.0 tokens/s memory bound [A2] | PR-001 | chief-architect | Must | >= 8 tokens/s over 256 output tokens | Test | Approved |
| REQ-PERF-004 | [Prod] 3B first token | The production device shall return the first token on WL-02 within 1.5 s [S2] | MR-002; prefill budget in ppa-budget.md | PR-002 | chief-architect | Must | TTFT <= 1.5 s | Test | Approved |
| REQ-PERF-005 | [Prod] 1B decode | The production device shall decode Llama 3.2 1B Instruct at 18 tokens/s or more per user on WL-04 [S2] | MR-009 | PR-013 | chief-architect | Should | >= 18 tokens/s | Test | Approved |
| REQ-PERF-006 | [Prod] 1B first token | The production device shall return the first token on WL-05 within 0.6 s [S2] | MR-002 | PR-003 | chief-architect | Must | TTFT <= 0.6 s | Test | Approved |
| REQ-PERF-007 | [Prod] Permissive-model decode | The production device shall decode Qwen3-1.7B at 15 tokens/s or more per user on WL-07 [S2] | MR-010 | PR-014 | chief-architect | Should | >= 15 tokens/s | Test | Approved |
| REQ-PERF-008 | [Prod] Long-prompt first token | The production device shall return the first token on WL-08 (3906-token prompt) within 6 s [S2] | MR-005, MR-017 | PR-008, PR-021 | chief-architect | Should | TTFT <= 6 s | Test | Approved |
| REQ-PERF-009 | [Prod] MLPerf Client base model | The production device shall decode Phi-4-mini-instruct at 7 tokens/s or more on WL-09 [S2] | MR-017; stretch above the 3B range | PR-021 | chief-architect | Could | >= 7 tokens/s | Test | Approved |
| REQ-PERF-010 | [Prod] Single-camera detection | The production device shall run YOLO11m at 50 frames/s or more on WL-11 [S2] | MVP-scaled: COMP-deepx-dx-m1 reaches about 155 YOLO11m-equivalent frames/s [S7]; 50 frames/s follows from the compute scale | PR-006 | chief-architect | Must | >= 50 frames/s | Test | Approved |
| REQ-PERF-011 | [Prod] Four-camera detection | The production device shall run YOLO11s at 30 frames/s or more on each of four streams on WL-13 [S2] | MR-004 | PR-007 | chief-architect | Must | >= 30 frames/s on the slowest stream | Test | Approved |
| REQ-PERF-012 | [Prod] Image classification | The production device shall classify 400 images/s or more with ResNet50-v1.5 in the Offline scenario on WL-14 [S2] | MR-004, MR-017 | PR-006 | chief-architect | Should | >= 400 images/s | Test | Approved |
| REQ-PERF-013 | [Prod] Concurrent assistant and camera | The production device shall decode Llama 3.2 3B at 6 tokens/s or more while running YOLO11s at 30 frames/s on WL-17 [S2] | MR-008 | PR-012 | chief-architect | Should | >= 6 tokens/s with detection >= 30 frames/s | Test | Approved |
| REQ-PERF-014 | [Pilot] Bit-exact kernels | The pilot tile shall produce WL-18 outputs identical to the Python golden model [S2] | Proves the MAC slice and nonlinear units before the production die | PR-023 | chief-architect | Must | 100% of output words equal | Simulation | Approved |

### PWR: power

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PWR-001 | [Prod] Maximum module power | The production module shall draw at most 5.0 W from the M.2 3.3 V supply under any workload at 70 °C ambient [S5] | MR-006: passive cooling; DX-M1 stays within 5 W [S7] | PR-010 | chief-architect | Must | Maximum 1 s average power <= 5.0 W | Test | Approved |
| REQ-PWR-002 | [Prod] Typical module power | The production module shall draw at most 3.0 W on average while running WL-01 [S5] | MR-006 | PR-010 | chief-architect | Must | WL-01 average power <= 3.0 W | Test | Approved |
| REQ-PWR-003 | [Prod] Idle power | The production module shall draw at most 0.4 W in the Idle state defined in power-states.md [A3] | MR-015 | PR-019 | chief-architect | Should | Idle power <= 0.4 W | Test | Approved |
| REQ-PWR-004 | [Prod] Standby power | The production module shall draw at most 0.15 W in the Standby state with model weights retained in DRAM self-refresh [A3] | MR-015; resume without reloading the model | PR-019 | chief-architect | Should | Standby power <= 0.15 W | Test | Approved |
| REQ-PWR-005 | [Prod] Decode energy | The production module shall deliver 2.5 tokens/J or more at the module boundary on WL-10 [S2] | MR-012 | PR-016 | chief-architect | Should | >= 2.5 tokens/J | Test | Approved |
| REQ-PWR-006 | [Prod] Detection energy | The production module shall deliver 15 frames/s per W or more at the module boundary on WL-16 [S2] | MR-012 | PR-016 | chief-architect | Should | >= 15 frames/s per W | Test | Approved |
| REQ-PWR-007 | [Prod] Single supply | The production module shall run from the single 3.3 V M.2 supply at 1.6 A or less averaged over 1 s [A4] | MR-006: no auxiliary power connector | PR-009, PR-010 | chief-architect | Must | 1 s average current <= 1.6 A at 3.3 V | Test | Approved |
| REQ-PWR-008 | [Pilot] Pilot core power | The pilot tile shall draw at most 10 mW from the 1.8 V core supply while running WL-18 at 20 MHz [A5] | Keeps the pilot within the shuttle's shared supply | PR-023 | chief-architect | Could | <= 10 mW at 20 MHz | Simulation | Approved |

### AREA: area

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-AREA-001 | [Prod] Die area cap | The production die shall measure at most 20 mm² including the IO ring [A6] | MR-011: die cost inside the USD 48 module unit cost [S8] | PR-015 | chief-architect | Should | Die area <= 20 mm² | Analysis | Approved |
| REQ-AREA-002 | [Pilot] Tile fit | The pilot tile shall fit an 8x2 Tiny Tapeout Sky130 outline of about 288,576 µm² [S3][A7] | Tile-fit estimate (ADR-0004) | PR-024 | chief-architect | Must | pass: TTSKY27a precheck at 8x2 or smaller | Inspection | Approved |

### MEM: memory

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-MEM-001 | [Prod] DRAM capacity | The production module shall carry 4 GB of LPDDR4X DRAM on the module [S5] | MVP-scaled: Hailo-10H offers 4 or 8 GB [S6]; 4 GB holds the 2,435 MB 3B model [S9] plus a 4096-token KV cache | PR-008 | chief-architect | Must | Capacity = 4 GB | Inspection | Approved |
| REQ-MEM-002 | [Prod] DRAM peak bandwidth | The production device shall provide at least 34.1 GB/s peak DRAM bandwidth (64 bits at 4266 MT/s) [S10][A2] | MR-001: sets the decode bound (ADR-0003) | PR-001 | chief-architect | Must | Peak >= 34.1 GB/s | Analysis | Approved |
| REQ-MEM-003 | [Prod] Sustained weight streaming | The production device shall sustain at least 20 GB/s of DRAM read bandwidth while streaming weights on WL-01 [A2] | 8 tokens/s x 2.435 GB per token = 19.5 GB/s [S9][A2] | PR-001 | chief-architect | Must | Measured read bandwidth >= 20 GB/s | Test | Approved |
| REQ-MEM-004 | [Prod] On-chip SRAM | The production device shall provide at least 4 MiB of on-chip SRAM for weight double-buffering, activations, a KV-cache window and vision buffers [A8] | Split in the SRAM-capacity tree of ppa-budget.md | PR-001, PR-006 | chief-architect | Must | SRAM >= 4 MiB | Inspection | Approved |
| REQ-MEM-005 | [Prod] Context length | The production device shall hold an 8-bit KV cache of 4096 tokens for Llama 3.2 3B in module DRAM [S2][A9] | MR-005; about 235 MB (section 5) | PR-008 | chief-architect | Must | pass: WL-08 runs with a 4096-token context | Test | Approved |
| REQ-MEM-006 | [Pilot] On-tile storage | The pilot tile shall hold about 3,328 bits of activations, KV cache and scratch on the tile, 3,072 in latches and 256 in flip-flops [A10] | WL-18 runs without external memory; ADR-0004 | PR-023 | chief-architect | Must | pass: WL-18 runs from on-tile storage | Simulation | Approved |

### NUM: numerics

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-NUM-001 | [Prod] INT8 MAC | The production device shall multiply 8-bit by 8-bit integers and accumulate in 32 bits [A1] | Vision models and activations at INT8 (WL-11 to WL-16); ADR-0002 | PR-005, PR-006 | chief-architect | Must | pass: bit-exact against the golden model on 10^6 random vectors | Simulation | Approved |
| REQ-NUM-002 | [Prod] 4-bit group-wise weights | The production device shall multiply 4-bit weights with a per-group scale (group size 32) by 8-bit activations [S9] | The quantised Llama 3.2 variants use 4-bit group-wise weights with group size 32 and 8-bit activations [S9]; ADR-0002 | PR-001, PR-004 | chief-architect | Must | pass: bit-exact against the golden model on Llama 3.2 3B layers | Simulation | Approved |
| REQ-NUM-003 | [Prod] 8-bit KV cache | The production device shall store the KV cache in 8 bits with per-head scales [A9] | Halves KV capacity and bandwidth against 16 bits (REQ-MEM-005) | PR-008 | chief-architect | Should | pass: WL-03 accuracy holds with the 8-bit cache | Simulation | Approved |
| REQ-NUM-004 | [Both] Transformer nonlinear operations | The device shall compute softmax, RMSNorm, rotary position embedding and SiLU in hardware without host fallback [S5] | MRD MVP scope: no layer falls back to the host; differentiator on openness of these units | PR-001, PR-023 | chief-architect | Must | pass: no host fallback in the WL-01 and WL-18 operator traces | Inspection | Approved |
| REQ-NUM-005 | [Prod] 3B accuracy | The production device shall keep the MMLU 5-shot score of quantised Llama 3.2 3B at 97% or more of the BF16 score of 63.4 [S11] | MR-003; SpinQuant reaches 62 (97.8%) [S11] | PR-004 | chief-architect | Must | MMLU >= 61.5 | Test | Approved |
| REQ-NUM-006 | [Prod] 1B accuracy | The production device shall keep the MMLU 5-shot score of quantised Llama 3.2 1B at 95% or more of the BF16 score of 49.3 [S11] | MR-003; SpinQuant reaches 47.3 (95.9%) [S11] | PR-004 | chief-architect | Must | MMLU >= 46.8 | Test | Approved |
| REQ-NUM-007 | [Prod] Vision accuracy | The production device shall keep YOLO11m mAP 50-95 and ResNet50-v1.5 top-1 at 99% or more of FP32 [S2] | MR-003; MLPerf quality-target style | PR-005 | chief-architect | Must | YOLO11m mAP >= 51.0 and ResNet50 top-1 >= 75.69% | Test | Approved |
| REQ-NUM-008 | [Pilot] Pilot MAC | The pilot tile shall multiply 4-bit weights by 8-bit activations and accumulate in 24 bits, matching the golden model of the pilot configuration [A10] | Same datapath semantics as the production W4A8 MAC at small scale | PR-023 | chief-architect | Must | pass: bit-exact on WL-18 | Simulation | Approved |

### IF: interfaces

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-IF-001 | [Prod] PCIe host link | The production device shall be a PCIe Gen3 x4 endpoint (8 Gb/s per lane) that also trains at x2 and x1 [S12] | MR-006: Hailo-10H, Metis and DX-M1 use PCIe Gen3 x4 [S5]; ADR-0003 | PR-009 | requirements-engineer | Must | pass: link trains at Gen3 x4, x2 and x1 in a reference host | Test | Approved |
| REQ-IF-002 | [Prod] M.2 connector | The production module shall use an M.2 2280 Key M edge connector [S5] | MR-006 | PR-009 | requirements-engineer | Must | pass: inspection against the M.2 2280 Key M outline | Inspection | Approved |
| REQ-IF-003 | [Prod] DRAM interface | The production device shall drive two 32-bit LPDDR4X channel pairs (64 bits in total) at 4266 MT/s [S10] | REQ-MEM-002; ADR-0003 | PR-001, PR-008 | requirements-engineer | Must | pass: memory test at 4266 MT/s on both channel pairs | Test | Approved |
| REQ-IF-004 | [Prod] Debug port | The production device shall expose a JTAG port on module test pads [A11] | Bring-up and failure analysis | PR-011 | requirements-engineer | Should | pass: JTAG ID read on every module at test | Test | Approved |
| REQ-IF-005 | [Pilot] Tile pins | The pilot tile shall use only the shuttle's 8 input, 8 output and 8 bidirectional pins plus clock and reset [S4] | Shuttle limit | PR-024 | requirements-engineer | Must | pass: precheck pin map | Inspection | Approved |
| REQ-IF-006 | [Pilot] Weight streaming | The pilot tile shall accept weights as 8-bit words over the bidirectional pins at one word per clock [A10] | Weights do not fit on the tile (REQ-MEM-006) | PR-023 | requirements-engineer | Must | pass: WL-18 weights load at 1 word per cycle in simulation | Simulation | Approved |

### SW: software

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SW-001 | [Prod] Linux driver and runtime | The production software shall include a Linux kernel driver and user runtime for x86-64 and Arm64 hosts [S5] | MVP-scaled: Hailo-10H supports Linux, Windows and Android hosts [S6]; MR-007 | PR-011 | product-manager | Must | pass: WL-01 and WL-11 run on one x86-64 and one Arm64 reference host | Demonstration | Approved |
| REQ-SW-002 | [Prod] Model import | The production compiler shall import ONNX models and PyTorch-exported models [S5] | MR-010 | PR-014 | product-manager | Should | pass: the WL-01 to WL-17 models compile from their released files | Demonstration | Approved |
| REQ-SW-003 | [Prod] Open runtime backend | The production software shall provide a llama.cpp or ONNX Runtime backend that reaches at least 90% of the vendor runtime's decode rate on WL-01 [S13] | MR-018; software is the largest gap that is not MVP scale (competitive brief) | PR-022 | product-manager | Should | Backend tokens/s >= 90% of the vendor runtime | Test | Approved |
| REQ-SW-004 | [Prod] Model coverage | The production software shall run Llama 3.2 1B and 3B, Qwen3-1.7B, Phi-4-mini-instruct, YOLO11 and ResNet50-v1.5 from their public releases [S2] | MR-001, MR-004, MR-010 | PR-001, PR-006, PR-014 | product-manager | Must | pass: all six model families run WL rows | Demonstration | Approved |
| REQ-SW-005 | [Prod] Benchmark report | The production runtime shall report TTFT and tokens/s for the MLPerf Client v2.5 task shapes [S13] | MR-017 | PR-021 | product-manager | Could | pass: report lists both metrics per task shape | Demonstration | Approved |
| REQ-SW-006 | [Pilot] Published golden model | The pilot's Python golden model, RTL and WL-18 test vectors shall be published under an open-source licence [A12] | Openness differentiator in the MRD | PR-023 | product-manager | Should | pass: public repository holds all three | Inspection | Approved |

### SEC: security

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-SEC-001 | [Prod] Signed firmware boot | The production device shall verify an ECDSA P-256 signature over SHA-256 of the firmware before running it [A13] | MR-014; COMP-nxp-ara240 offers secure boot [S5] | PR-018 | chief-architect | Should | pass: 100% of altered or unsigned images rejected | Test | Approved |
| REQ-SEC-002 | [Prod] Root key storage | The production device shall hold the hash of the firmware public key in one-time-programmable memory [A13] | MR-014 | PR-018 | chief-architect | Should | pass: key hash locked after provisioning | Inspection | Approved |

### PKG: package

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PKG-001 | [Prod] Module outline | The production module shall measure 22 mm x 80 mm (M.2 2280) [S14] | MVP-scaled: Hailo-10H also offers 2242 [S6]; two DRAM packages need the 2280 length | PR-009 | requirements-engineer | Must | Outline 22 mm x 80 mm | Inspection | Approved |
| REQ-PKG-002 | [Prod] Die package | The production die shall come in a flip-chip BGA no larger than 15 mm x 15 mm [A14] | Fits beside two LPDDR4X packages on the 22 mm wide module | PR-009 | requirements-engineer | Should | Package <= 15 mm x 15 mm | Inspection | Approved |

### REL: reliability and environment

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-REL-001 | [Prod] Operating ambient | The production module shall meet its PERF rows over -20 °C to 70 °C ambient with its passive heatsink [S5] | MVP-scaled: Hailo-10H -40 to 85 °C [S6]; Metis standard -20 to 70 °C [S14] | PR-017 | requirements-engineer | Should | pass: WL-01 and WL-11 targets met at -20 °C and 70 °C | Test | Approved |
| REQ-REL-002 | [Prod] Thermal protection | The production device shall throttle its clock to keep the junction at or below 105 °C [A15] | Protects the die in a fanless slot | PR-010 | requirements-engineer | Must | Tj <= 105 °C in a 70 °C chamber | Test | Approved |
| REQ-REL-003 | [Prod] Service life | The production module shall run continuously for 5 years at 70 °C ambient [A15] | Edge boxes run around the clock | PR-017 | requirements-engineer | Should | pass: reliability analysis and HTOL data | Analysis | Approved |
| REQ-REL-004 | [Prod] Industrial variant | An industrial variant of the production module shall meet its PERF rows over -40 °C to 85 °C ambient [S6] | MR-016 | PR-020 | requirements-engineer | Could | pass: targets met at -40 °C and 85 °C | Test | Approved |

### DBG: debug

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-DBG-001 | [Prod] Performance counters | The production device shall count cycles, MAC operations and DRAM bytes per layer and expose them to the runtime [A11] | Lets REQ-PERF and REQ-MEM rows be measured | PR-021, PR-022 | requirements-engineer | Should | pass: counters match a cycle-accurate model within ±1% | Simulation | Approved |
| REQ-DBG-002 | [Pilot] Register read-back | The pilot tile shall read back any internal accumulator or buffer word over its output pins [A10] | Bring-up visibility | PR-023 | requirements-engineer | Must | pass: every word readable in simulation | Simulation | Approved |

### CLK: clocks

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-CLK-001 | [Prod] NPU clock | The production NPU shall run at 1.0 GHz at the typical corner and nominal voltage [A1] | Sets REQ-PERF-001 and REQ-PERF-002 with 5,120 MACs | PR-001, PR-002 | chief-architect | Must | Fmax >= 1.0 GHz at signoff | Analysis | Approved |
| REQ-CLK-002 | [Pilot] Pilot clock | The pilot tile shall close timing at 20 MHz or more in the sky130_fd_sc_hd library [A5] | Enough for WL-18 bring-up on the dev kit | PR-023 | chief-architect | Should | Fmax >= 20 MHz at the typical corner | Analysis | Approved |

### PROC: process and flow

| ID | Title | Requirement | Rationale | Source | Owner | Priority | Acceptance criterion | Verification | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REQ-PROC-001 | [Pilot] Open PDK and flow | The pilot tile shall be built in Sky130 with the sky130_fd_sc_hd cells and the open flow for Tiny Tapeout TTSKY27a [S3][S15] | ADR-0001 | PR-024 | cad-engineer | Must | pass: precheck accepts the GDS | Inspection | Approved |
| REQ-PROC-002 | [Prod] Production node | The production die shall use a 16nm or 12nm FinFET node chosen by ADR in S4 [S16] | Mask cost USD 2M to 3M at that node [S16]; density for 4 MiB SRAM and PHYs | PR-015 | chief-architect | Must | pass: node ADR accepted at G3 | Inspection | Approved |

## 5. Sizing behind REQ-MEM and REQ-PERF

- **MACs (REQ-PERF-001, REQ-CLK-001):** 5,120 MACs × 2 operations × 1.0 GHz = 10.24 TOPS; at twice the rate for W4A8, 20.48 TOPS [A1].
- **Decode bound (REQ-PERF-003, REQ-MEM-002):** 34.1 GB/s ÷ 2.435 GB per token ≈ 14.0 tokens/s; 8 tokens/s needs 19.5 GB/s sustained (REQ-MEM-003) [S9][A2].
- **Prefill (REQ-PERF-004):** 2 × 3.21 × 10^9 × 1024 ≈ 6.57 × 10^12 operations; at 50% of 20.48 TOPS that is about 0.64 s [S9][A1].
- **KV cache (REQ-MEM-005):** 2 × 28 layers × 8 KV heads × 128 × 4096 tokens × 1 byte ≈ 235 MB [A9].
- **Pilot storage (REQ-MEM-006):** activations 8 tokens × 16 × 8 bits = 1,024 bits; KV 2 × 8 × 16 × 8 bits = 2,048 bits; scratch 32 × 8 bits = 256 bits; total 3,328 bits [A10].

## 6. Change control

After G2 this file is frozen with `docs/product-research/**`. A change needs a user-approved ECO (`npu-state eco open --paths docs/product-research/requirements/srs.md --reason "..."`), a revision row naming the ECO, the dependent files updated, and `npu-state eco close`.

## 7. Withdrawn requirements

None.

## Sources

- [S1] Project file `docs/product-research/requirements/prd.md`, version 1.0 (approved for G2): PR-001 to PR-024.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 to WL-18 targets (8, 1.5 s, 18, 0.6 s, 15, 6 s, 7 tokens/s; 50, 30 and 400 per second; 2.5 tokens/J; 15 frames/s per W; 99% of FP32).
- [S3] Project files `docs/product-research/concept/nre-cost-model.md`, version 1.0, and `docs/decisions/ADR-0001-pilot-shuttle-ttsky27a.md`: pilot on TTSKY27a in an 8x2 configuration.
- [S4] Tiny Tapeout ttsky-verilog-template `info.yaml`, read 2026-12-14: tiles of about 167 x 108 µm, 1x1 to 8x2; eight input, eight output and eight bidirectional pins. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S5] Project file `docs/product-research/concept/mrd.md`, version 1.0 (frozen): MR-001 to MR-018, MVP scope (4 GB, M.2 2280, at most 3 W typical and 5 W maximum, -20 to 70 °C, Linux).
- [S6] Hailo, Hailo-10H M.2 module page, read 2026-12-14: 40 TOPS INT4, 20 TOPS INT8, 4 or 8 GB LPDDR4/4X, M.2 2242 and 2280, -40 to 85 °C, Linux, Windows and Android. https://hailo.ai/products/generative-ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/
- [S7] Project file `docs/product-research/competition/benchmarks.md`, version 1.0: BM-11, DX-M1 about 154.8 YOLO11m-equivalent frames/s; DX-M1 module at 5 W maximum.
- [S8] Project file `docs/product-research/concept/nre-cost-model.md`, version 1.0: unit cost USD 48 with the die at about USD 10.
- [S9] Meta, Llama 3.2 1B model card, read 2026-12-14: 3.21B parameters for 3B; 4-bit group-wise weights with group size 32 and 8-bit activations; 3B SpinQuant file of 2,435 MB. https://huggingface.co/meta-llama/Llama-3.2-1B
- [S10] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023, read 2026-12-14: 4266 Mb/s per pin; x32 per die as 2 channels x 16. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf
- [S11] Meta, Llama 3.2 3B Instruct model card, read 2026-12-14: MMLU 63.4 and 62 (3B), 49.3 and 47.3 (1B), BF16 and SpinQuant. https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
- [S12] Hailo, Hailo-8 M.2 module page, read 2026-12-14: "PCIe Gen-3.0, 4 lanes (up to 32 Gbs)". https://hailo.ai/products/ai-accelerators/hailo-8-m2-ai-acceleration-module/
- [S13] MLCommons, MLPerf Client page, read 2026-12-14: v2.5 task shapes and runtime paths (llama.cpp, ONNX Runtime GenAI). https://mlcommons.org/benchmarks/client/
- [S14] Axelera AI, Metis M.2 datasheet issue 9, 2025-07-25, read 2026-12-14: M.2 2280 M-key, 22 mm x 80 mm; -20 to 70 °C ambient. https://docs.axelera.ai/assets/files/metis-m2-datasheet-7aaabc0fd72cba4edff377cbbe276c09.pdf
- [S15] SkyWater PDK, sky130_fd_sc_hd liberty data, read 2026-12-14: nand2_1 3.7536 µm²; dfxtp_1 20.0192 µm². https://foss-eda-tools.googlesource.com/skywater-pdk/libs/sky130_fd_sc_hd/
- [S16] Silicon Analysts, Foundry Engagement Guide, August 2026, read 2026-12-14: 16nm/12nm full mask set USD 2M to 3M (estimates). https://siliconanalysts.com/guide/foundry-engagement

## Assumptions

- [A1] Production compute: 5,120 MACs at 1.0 GHz; W4A8 MACs run at twice the INT8 rate by splitting each 8 x 8 multiplier into two 4 x 8 products. Chief-architect choice for the declared MVP scale; S4 confirms the array geometry.
- [A2] Bandwidth arithmetic: 4266 MT/s × 64 bits ÷ 8 = 34.1 GB/s; decode reads the whole 2,435 MB 4-bit file per token; 8 tokens/s × 2.435 GB = 19.5 GB/s, rounded up to 20 GB/s.
- [A3] Idle and standby targets set by the product manager (PRD [A3]); split in the PPA budget.
- [A4] Arithmetic: 5.0 W ÷ 3.3 V ≈ 1.52 A, rounded up to 1.6 A.
- [A5] Pilot clock and power: 20 MHz is a conservative target for about 16,400 NAND2 equivalents in sky130_fd_sc_hd; 10 mW is a cap well above the expected dynamic power at that clock.
- [A6] Production die cap of 20 mm² set by the chief architect against the USD 10 die cost in the unit cost; the PPA budget estimates about 13 mm².
- [A7] Tile outline: 16 tiles × 167 µm × 108 µm = 288,576 µm²; the real 8x2 outline includes spacing between tiles and is somewhat larger, so this is conservative.
- [A8] On-chip SRAM of 4 MiB split as in the PPA budget (weight double buffer, activations, KV window, vision buffers, firmware).
- [A9] Llama 3.2 3B KV-cache geometry of 28 layers, 8 KV heads and head dimension 128, from the model's config.json as recalled (not re-read); S4 verifies.
- [A10] Pilot configuration from the S1 die-size estimate and ADR-0004: 8 W4A8 MACs with 24-bit accumulators, model width 16, 8 tokens; weights streamed over the pins.
- [A11] Debug features chosen by the requirements engineer from common practice; S4 sizes them.
- [A12] The team publishes the pilot design, as the MRD's openness differentiator assumes.
- [A13] Signature scheme chosen by the chief architect as a widely supported default; S4 may choose another approved scheme.
- [A14] Package limit set so the die package and two LPDDR4X packages fit the 22 mm x 80 mm module; S4 floorplans the module.
- [A15] Junction limit and service life set by the requirements engineer for a commercial edge module running continuously; quality engineering confirms them on the deferred track.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 64 requirements over PERF, PWR, AREA, MEM, NUM, IF, SW, SEC, PKG, REL, DBG, CLK and PROC; MVP-scaled rows marked |
| 0.2 | 2026-12-14 | requirements-engineer | Chief architect accepted all rows; rows set to Approved; channel-pair wording fixed in REQ-IF-003 |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
