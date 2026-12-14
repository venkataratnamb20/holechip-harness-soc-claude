# Product requirements document: client NPU IP (CN-4K)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-PRD | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** CN-4K, the MVP configuration of a licensable client NPU IP core (IDEA-01)
**Accountable:** chief-architect
**Inputs:** `docs/product-research/concept/mrd.md` (1.0, frozen), `docs/product-research/concept/workload-catalogue.md` (1.0), `docs/product-research/competition/competitive-brief.md` (1.0)

## 1. Product overview and scope

**Problem.** Client SoC vendors without an NPU team cannot ship the Windows NPU features (camera and audio effects below 40 TOPS, Copilot+ features at 40+ TOPS [S1][S2]) or local small language models at a known area and power; licensable NPU IP either stops at 4 TOPS (Arm Ethos-U85) or comes without a documented Windows path (MRD differentiators) [S3].

**Product.** CN-4K is configurable soft IP: synthesisable RTL of one NPU core, its compiler and quantisation tools, Windows and Linux drivers, and an ONNX Runtime execution provider. A licensee implements it on its own commercial node; the reference configuration is one core, and up to four cores tile for a Copilot+ SoC. Before release, a pilot of the core's compute element is built on the SkyWater Sky130 open PDK through Tiny Tapeout TTSKY27a in four-by-two tiles [S4][S5].

**MVP scale.** The MRD declares CN-4K a minimum viable, scaled-down configuration: one core at 10.24 TOPS INT8, about a fifth of Intel NPU 4 (48 TOPS) and AMD XDNA 2 (50 TOPS) [S3]. Rows set at that scale say so in the SRS.

| Scope | In | Out |
| --- | --- | --- |
| Production (licensed IP, reference configuration) | One CN-4K core with local SRAM, non-GEMM unit, DMA and AXI ports; one- to four-core configurations; compiler, Windows and Linux drivers, ONNX Runtime provider; integration guide and datasheet | The licensee's SoC, memory system, package and qualification; a chip or module of our own |
| Pilot tile (TTSKY27a, 4x2 Sky130 tiles) | A 4 × 4 INT8 MAC array with INT4-weight mode, softmax and RMSNorm unit, operand streaming over the tile IO, golden model and published test vectors (ADR-0001) | Production speed, power and area; GELU and SiLU in hardware; DRAM interfaces |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 Call with camera effects | Laptop user on a video call | WL-06, WL-07 | Camera starts with background blur on | Background effect runs at the camera rate for the whole call without a visible battery penalty |
| UC-02 Call with voice focus | Laptop user on a video call | WL-08 | Microphone starts with voice focus on | Noise is suppressed in real time |
| UC-03 Local assistant chat | Laptop user | WL-01, WL-02, WL-04 | User sends a short prompt | First token in about half a second; answer streams at reading speed, offline |
| UC-04 Document prompt | Laptop user | WL-03, WL-04 | User asks about an 830-token document | First token within a few seconds |
| UC-05 Live captions | Laptop user | WL-09, WL-10 | Captions turned on | Captions keep up with speech |
| UC-06 Copilot+ SoC | Licensee product line manager | WL-01 to WL-12 | A premium SoC needs 40+ TOPS [S1] | Four cores reach Copilot+ class with the same software |
| UC-07 SoC integration | Licensee SoC architect | WL-11 | Licensee evaluates the IP | IP integrates on AXI and meets the stated area and power on the reference node |
| UC-08 Pilot bring-up | Bring-up engineer | WL-13, WL-14 | Pilot chips arrive on dev kits | Outputs match the golden model bit for bit |

## 3. Non-goals

- Training or fine-tuning on the device.
- A chip, module or card of our own; the company licenses IP.
- Phones, Android tablets, automotive (the automotive profile is off) and datacenter products.
- Image generation on a single core (left to the four-core option).
- Production power, performance or area from the pilot tile; the pilot proves function and numerics only.
- Block floating point and FP8 in the MVP.

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The reference configuration shall run the camera background-effect workload WL-06 at the camera frame rate. | MR-001 | Must | >= 30 [S6] frames/s on WL-06 |
| PR-002 | The reference configuration shall run the voice-focus workload WL-08 faster than real time. | MR-001 | Must | real-time factor <= 0.2 [S6] on WL-08 |
| PR-003 | The reference configuration shall run the camera background effect within a call-long energy budget. | MR-002 | Must | NPU energy <= 1 [S6] mJ per frame on WL-07 |
| PR-004 | The reference configuration shall decode the 3.8B assistant model of WL-01 at reading speed. | MR-003 | Must | >= 12 [S6] tokens/s on WL-01 |
| PR-005 | The reference configuration shall return the first token of a short assistant prompt quickly. | MR-004 | Should | TTFT <= 0.5 [S6] s on WL-02 |
| PR-006 | The reference configuration shall return the first token of a document prompt within a few seconds. | MR-004 | Should | TTFT <= 3.0 [S6] s on WL-03 |
| PR-007 | The product shall keep 4-bit-weight assistant models close to full-precision quality. | MR-005 | Must | task score >= 98% [S6] of BF16 on WL-04 |
| PR-008 | The product shall keep INT8 vision and speech models within MLPerf quality targets. | MR-005 | Must | >= 99% [S7] of FP32 on WL-10 and WL-12 |
| PR-009 | The product shall execute 4-bit weights with 16-bit activations natively, the scheme Windows uses for Phi Silica. | MR-006 | Must | pass: WL-01 runs with 4-bit weights and 16-bit activations without host fallback |
| PR-010 | The reference configuration shall produce live captions faster than real time. | MR-007 | Should | real-time factor <= 0.25 [S6] on WL-09 |
| PR-011 | The IP shall offer a four-core configuration that reaches the Copilot+ NPU threshold with the same software as one core. | MR-008 | Must | >= 40 [S1] TOPS INT8 peak with four cores; pass: one driver and compiler build serves both |
| PR-012 | The reference configuration shall decode an 8B-class MLPerf Client base model. | MR-009 | Could | >= 6 [S6] tokens/s on WL-05 |
| PR-013 | The IP shall be delivered as synthesisable RTL with standard on-chip bus interfaces and a stated area and power on a reference node. | MR-010 | Must | pass: integration guide, AXI interfaces and reference-node area and power figures in the release |
| PR-014 | The IP shall be usable from the runtimes PC software already uses, through Windows and Linux drivers. | MR-011 | Must | pass: every WL-01 to WL-12 model runs through the ONNX Runtime provider on Windows and Linux |
| PR-015 | The IP shall have published results on public benchmarks buyers compare. | MR-012 | Should | pass: MLPerf Client and MLPerf Inference ResNet-50 results published for the reference configuration |
| PR-016 | The IP shall run two AI features at once without one starving or reading the other. | MR-013 | Should | pass: WL-06 and WL-01 run concurrently, each within its target, with isolated memory |
| PR-017 | The IP shall draw near-zero power when idle. | MR-014 | Should | retention-state power <= 0.5 [A1] mW |
| PR-018 | A pilot tile of the core's compute element shall run the pilot workloads bit-exact on open-PDK silicon before licensing. | MR-015 | Should | pass: silicon output matches the golden model on every WL-13 vector |
| PR-019 | The reference configuration shall fit cost-sensitive entry SoCs. | MR-017 | Should | core area <= 1.5 [A2] mm² including local SRAM on the reference node |
| PR-020 | The IP datasheet shall state NPU energy on the catalogue workloads at stated conditions. | MR-018 | Should | pass: energy per frame, per inference or per token stated for WL-01, WL-06, WL-08 and WL-11 with voltage, clock and node |
| PR-021 | The IP shall be released for licensing early enough to meet the first licensed NPUs in laptops. | MR-019 | Should | release date <= 2028 [S8] |

MR-016 (licence terms for second-tier vendors) is a commercial term, not a product function; the business case carries it, and no PR row is written for it (section 7).

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| Pilot tapeout (TTSKY27a) | G8 approved; every pilot-scope REQ verified in simulation; Tiny Tapeout precheck passed | Gate record G8, traceability matrix |
| Pilot validated | PR-018 met on silicon; errata published | Gate record G10, validation report |
| IP release (production) | Every `Must` PR verified by simulation, FPGA prototype or analysis on the reference node; datasheet published | Gate records for the release (deferred track) |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| Every row has one `shall` and one measurable acceptance criterion | pass |
| Every `Must` MR (MR-001, MR-002, MR-003, MR-005, MR-006, MR-008, MR-010, MR-011) is covered by a PR | pass |
| No design choices in the PRD (array sizes, dataflows) | pass; MAC count and clock are SRS decisions |
| Every number tagged `[S#]` or `[A#]` | pass |

## 7. Open issues

- OI-01: MR-016 (licence terms) is covered by the business case, not by a product requirement; owner product-manager; checked at G3 with the licensee letters of intent; linked risk RISK-010.
- OI-02: the Windows driver path (PR-014) has no prototype yet; owner requirements-engineer; due at G3; linked risk RISK-011.

## Sources

- [S1] Microsoft Support, "Windows next-generation AI device hardware requirements", retrieved 2026-12-14: Copilot+ PCs need an NPU of 40+ TOPS. https://support.microsoft.com/en-us/topic/windows-next-generation-ai-device-hardware-requirements-35782169-6eab-4d63-a5c5-c498c3037364
- [S2] Microsoft Support, "Windows Studio Effects", retrieved 2026-12-14: below 40 TOPS only background effects, standard eye contact, automatic framing and voice focus. https://support.microsoft.com/en-us/windows/ai/ai-features/windows-studio-effects
- [S3] Project file `docs/product-research/concept/mrd.md`, version 1.0: MVP scope (10.24 TOPS INT8; Intel NPU 4 48 TOPS; AMD XDNA 2 50 TOPS), differentiators, MR-001 to MR-019.
- [S4] Project file `docs/decisions/ADR-0002-pilot-shuttle-and-pdk.md`: TTSKY27a on Sky130.
- [S5] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md`: 4 × 4 array, reduced non-GEMM unit, operand streaming.
- [S6] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 (12 tokens/s), WL-02 (0.5 s), WL-03 (3.0 s), WL-04 (98% of BF16), WL-05 (6 tokens/s), WL-06 (30 frames/s), WL-07 (1 mJ per frame), WL-08 (real-time factor 0.2), WL-09 (0.25).
- [S7] MLCommons, MLPerf Inference rules, retrieved 2026-12-14: quality targets 99% of FP32 for ResNet50-v1.5 and Whisper. https://raw.githubusercontent.com/mlcommons/inference_policies/master/inference_rules.adoc
- [S8] Project file `docs/product-research/concept/ideation.md`, version 1.0: licensable MVP release in 2028.

## Assumptions

- [A1] Retention-state power target of 0.5 mW, set by the chief architect so the idle NPU is negligible beside a laptop's standby budget; the PPA budget splits it.
- [A2] Core area target of 1.5 mm² on a 5 nm-class reference node, set by the chief architect from the PPA budget estimate; the PPA budget carries its basis.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 21 product requirements covering every Must MR; pilot and production scope |
| 1.0 | 2026-12-14 | example product owner | Approved for G2 (auto) |
