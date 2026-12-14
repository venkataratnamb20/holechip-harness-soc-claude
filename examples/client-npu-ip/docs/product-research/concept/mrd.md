# Market requirements document: client NPU IP (CN-4K, IDEA-01)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-MRD | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14 (current project); every source is dated on or before it.

## Product vision

A licensable NPU IP core that lets client SoC vendors without an NPU team ship Windows AI PCs: camera and audio effects all call long, a local assistant model at reading speed, and live captions, in an entry configuration (one core, CN-4K) that scales to a Copilot+ configuration (four cores) with one compiler and one driver (IDEA-01) [S1][S2].

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Basic AI PC SoCs (NPU below 40 TOPS) | IDEA-01 | SoC architect at a second-tier or new client SoC vendor | Windows features that run below 40 TOPS [S2]; area and power on their node; drivers ready for Windows; licence fee and royalty |
| Copilot+ class SoCs (40+ TOPS) | IDEA-01 | Product line manager of a client SoC family | Same IP and software from entry to Copilot+ [S1]; Copilot+ certification needs 40+ TOPS [S1] |
| Licensee software teams | IDEA-01 | Software lead integrating the NPU | ONNX Runtime and Windows paths; MLPerf Client results buyers compare [S4] |

## Use cases

- Camera background effects, eye contact and framing during calls (WL-06, WL-07).
- Voice focus noise suppression during calls (WL-08).
- Local assistant chat and document prompts on a 3.8B model (WL-01 to WL-04); 8B-class models as a stretch (WL-05).
- Live captions (WL-09, WL-10).
- Published, comparable benchmark results (WL-02, WL-03, WL-11, WL-12).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Run the Windows camera and audio effects that work below 40 TOPS (background effects, eye contact, framing, voice focus) for a whole call | Basic AI PC SoCs | Must | [S2], WL-06, WL-08, IDEA-01 |
| MR-002 | Keep the camera and audio effects small enough in energy that a call on battery is not noticeably shortened | Basic AI PC SoCs | Must | WL-07, [S3] |
| MR-003 | Run a 3 to 4 billion parameter local assistant model at reading speed | All | Must | WL-01, [S3], IDEA-01 |
| MR-004 | Start answering a short prompt in about half a second and a document prompt within a few seconds | All | Should | WL-02, WL-03, [S3] |
| MR-005 | Keep quantised models' accuracy close to the full-precision model, including with 4-bit weights | All | Must | WL-04, WL-10, WL-12, [S3] |
| MR-006 | Run the 4-bit-weight, 16-bit-activation scheme Windows uses for its on-device model natively | All | Must | [S3], WL-01 |
| MR-007 | Produce live captions faster than real time | Basic AI PC SoCs | Should | WL-09 |
| MR-008 | Scale from an entry configuration to a 40+ TOPS Copilot+ configuration with the same software | Copilot+ class SoCs | Must | [S1], [S5], IDEA-01 |
| MR-009 | Run 8B-class models from the MLPerf Client base suite, slowly but usefully | Copilot+ class SoCs | Could | WL-05, [S4] |
| MR-010 | Integrate as synthesisable IP on standard on-chip buses, with area and power stated for the licensee's node | All | Must | IDEA-01, [S6] |
| MR-011 | Work with the runtimes PC software already uses, through Windows and Linux drivers | Licensee software teams | Must | [S4], IDEA-01 |
| MR-012 | Report results on public benchmarks buyers already compare | Licensee software teams | Should | WL-02, WL-11, [S4], [S7] |
| MR-013 | Run several AI features at once (effects during a call while the assistant answers) without one starving the other | All | Should | [S8], WL-01, WL-06 |
| MR-014 | Draw near-zero power when idle so standby battery life is not hurt | All | Should | [S8], WL-07 |
| MR-015 | Show silicon evidence of the datapath and numerics before licensing | All | Should | WL-13, WL-14, IDEA-01 |
| MR-016 | Offer licence terms (upfront fee plus royalty) a second-tier SoC vendor can afford | Basic AI PC SoCs | Should | [S9], [S10] |
| MR-017 | Fit cost-sensitive entry laptop SoCs without dominating their die area | Basic AI PC SoCs | Should | [S11], IDEA-01 |
| MR-018 | State NPU energy on the catalogue workloads at stated conditions, so licensees can budget battery life before tape-out | All | Should | COMP-intel-npu-4, COMP-amd-xdna-2, [S16] |
| MR-019 | Reach licensees before or alongside the first licensed NPUs shipping in laptops | Basic AI PC SoCs | Should | COMP-quadric-chimera-qc-perform, [S9] |

## Differentiators

S2 result first: `OURS` ranks eighth of nine on adjusted totals (3.44) and on raw totals (4.92) and leads the best competitor on one criterion only, licence terms, by one point [S15]. The S1 hypotheses are therefore rewritten; each bullet says whether it rests on a scorecard lead, a lead over a named subset, or an axis outside the scorecard.

- **Windows-ready client NPU IP (axis outside the scorecard: ecosystem; a target, not yet a lead).** MLPerf Client lists NPU drivers only for Intel, AMD and Qualcomm [S4], and no licensable NPU IP competitor (COMP-arm-ethos-u85, COMP-cadence-neo-npu, COMP-mips-arc-npx6, COMP-ceva-neupro-m, COMP-quadric-chimera-qc-perform) documents a Windows NPU driver [S16]. CN-4K ships Windows and Linux drivers and an ONNX Runtime provider in the deliverable (MR-011); on the scorecard its software score (6) is level with MIPS, Quadric and Ceva and behind the integrated NPUs [S15].
- **Native 4-bit weights with 16-bit activations (lead over a named subset).** Numerics 8 against COMP-arm-ethos-u85 4, COMP-ceva-neupro-m 5, COMP-intel-npu-4 6, COMP-amd-xdna-2 7 and COMP-mips-arc-npx6 7; level with COMP-quadric-chimera-qc-perform and COMP-qualcomm-snapdragon-x2-elite; one point behind COMP-cadence-neo-npu [S15]. It is the scheme Windows uses for Phi Silica [S3] (WL-01, WL-04).
- **Licence terms for second-tier client SoC vendors (scorecard lead, +1 over every licensable competitor).** Terms sized for vendors shipping a few million units, with published pilot test vectors (WL-13, MR-016), where no competitor publishes terms [S15]; Quadric's licensing revenue came from a handful of customers [S9].
- **Entry-tier core that tiles to Copilot+ (lead over a named subset: COMP-arm-ethos-u85, +2 on IP deliverables).** One core for basic AI PCs and four for 40.96 TOPS [S1][S5]; MIPS, Cadence, Ceva and Quadric scale further, so the lead holds only against Arm's 4 TOPS ceiling [S12][S15].
- **Dropped from S1:** "transformer operations in hardware" is not a scorecard criterion and no competitor documents an equivalent comparison; it stays an S4 design choice to be proven on the pilot (WL-14), not a market claim.

Agreed by product-manager on 2026-12-14 from docs/product-research/competition/competitive-brief.md.

## MVP scope

The first product is a minimum viable, scaled-down configuration of the scalable IP. Market references: Intel NPU 4 (Core Ultra, Lunar Lake) [S13], AMD XDNA 2 (Ryzen AI 300) [S14] and Arm Ethos-U85 [S12]. Later quality reviews judge each "scaled" spec value against this table.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Peak compute | Intel NPU 4: 48 TOPS [S13]; AMD XDNA 2: 50 TOPS INT8 [S14]; Arm Ethos-U85: up to 4 TOPS at 1 GHz [S12] | One core: 10.24 TOPS INT8, 20.48 TOPS with INT4 weights [S1] | About a fifth of NPU 4 and XDNA 2; 2.6 times the largest Ethos-U85 [S1] | The basic AI PC tier's Windows features run below 40 TOPS [S2]; four cores reach 40.96 TOPS as a licence option [S1] |
| MAC array | Intel NPU 4: 6 engines of 2,048 INT8 MACs per cycle [S13] | 4,096 INT8 MACs per cycle at a 1.25 GHz target [S1] | A third of NPU 4's MACs [S1][S13] | Smallest single core above the basic tier's needs [S1] |
| Numerics | NPU 4: INT8, FP16 [S13]; XDNA 2: INT8, block FP16 [S14] | INT8; INT4 weights with 8- or 16-bit activations; FP16 [S1] | Kept, block floating point removed [S1] | Phi Silica's 4-bit-weight scheme must run natively [S3] |
| Transformer operations | NPU 4: SHAVE DSPs with native activation support [S13] | Fixed-function softmax, normalisation and activation unit [S1] | Kept at full function [S1] | The differentiator must hold on every configuration [S1] |
| On-chip memory | XDNA 2: 1.6 times XDNA 1's on-chip memory, size not published [S14] | Local SRAM sized in S3 from WL-01 and WL-11 [A1] | Set in S3 | References do not publish sizes [S13][S14] |
| Power | NPU 4: twice NPU 3's performance per watt, no absolute power published [S13] | Set in S3 from WL-07 and the power budget [A1] | Set in S3 | No absolute reference figure is public [S13][S14] |
| Concurrency | XDNA 2: up to eight concurrent isolated streams, per-column power gating [S8] | At least two concurrent contexts and core-level power gating [A2] | Scaled down from eight streams to two [A2] | Effects plus assistant is the common case (MR-013) [A2] |
| Software | Studio Effects and Phi Silica run on Copilot+ NPUs [S2][S3] | Windows and Linux drivers; ONNX Runtime execution provider [S1] | Android and macOS removed [S1] | Client PCs run Windows first [S1] |
| Pilot silicon | References ship on commercial nodes [S13][S14] | 4 × 4 INT8 array, INT4 mode, softmax and RMSNorm unit, 4x2 Sky130 tiles at 50 MHz (ADR-0001) [S1] | One 256th of the MVP array [S1] | The owner fixed the 4x2 tile; the pilot proves function, not speed [S1] |

## Constraints

- The pilot (TTSKY27a, Sky130, 4x2 tiles) proves the compute element bit-exact on a tiny model (WL-13, WL-14); it meets none of the production needs above.
- Production performance, area and power are achieved by licensees on their own commercial nodes; the company ships RTL, compiler and drivers.
- Business model: upfront licence fee plus per-unit royalty (`commercial`).

## Out of scope

- Training; image generation (left to the four-core option); phones, tablets on Android, automotive and datacenter products; a chip or module product of our own.

## Questions for S2

Answered in S2 (`docs/product-research/competition/competitive-brief.md`):

- Hardware softmax and normalisation, 4-bit weights and a Windows path: Cadence and Quadric document 4-bit weights; Arm lists INT8 weights only; none of the licensable competitors documents a Windows NPU driver or a softmax and normalisation comparison [S16].
- Published peaks and efficiency: peaks are published per largest configuration; efficiency claims (30, 350 and 18 TOPS/W) carry no conditions; no area is published [S16].
- Client SoCs with a licensed NPU: Quadric's licensees ship in laptops in 2026 [S9]; the CIX P1's NPU vendor is not named [S6].
- Normalisable results: only the integrated NPUs publish LLM and ResNet-50 results (BM-01 to BM-06) [S17].

Carried into S3: the power and area targets of CN-4K, which no competitor publishes and which S3 must set from the PPA budget.

## Sources

- [S1] Project file `docs/product-research/concept/ideation.md`, version 0.1: IDEA-01 and its MVP scope (4,096 MACs at 1.25 GHz = 10.24 TOPS INT8; 20.48 TOPS INT4-weight; four cores 40.96 TOPS; INT8, INT4 weights, FP16; fixed-function non-GEMM unit; Windows and Linux software; 4x2 pilot).
- [S2] Microsoft Support, "Windows Studio Effects", retrieved 2026-12-14: Studio Effects require an NPU; below 40 TOPS only background effects, standard eye contact, automatic framing and voice focus are available. https://support.microsoft.com/en-us/windows/ai/ai-features/windows-studio-effects
- [S3] Microsoft Windows Experience Blog, "Phi Silica, small but mighty on-device SLM", 2024-12-06, retrieved 2026-12-14: 4-bit weights, 16-bit activations; 230 ms first token for short prompts; up to 20 tokens/s; context processing 4.8 mWh on the NPU. https://blogs.windows.com/windowsexperience/2024/12/06/phi-silica-small-but-mighty-on-device-slm/
- [S4] MLCommons, MLPerf Client page, retrieved 2026-12-14: version 2.5; base LLMs Qwen3 8B and Phi-4 Mini Instruct; TTFT and tokens per second; Intel, AMD and Qualcomm NPU drivers listed. https://mlcommons.org/benchmarks/client/
- [S5] Microsoft Support, "Windows next-generation AI device hardware requirements", retrieved 2026-12-14: Copilot+ PCs need an NPU of 40+ TOPS. https://support.microsoft.com/en-us/topic/windows-next-generation-ai-device-hardware-requirements-35782169-6eab-4d63-a5c5-c498c3037364
- [S6] CNX Software, CIX P1 in the MetaComputing AI PC, 2025-12-04, retrieved 2026-12-14: a client SoC on TSMC 6 nm with a 28.8 TOPS NPU whose vendor is not named. https://www.cnx-software.com/2025/12/04/metacomputing-ai-pc-with-framework-laptop-13-features-cix-p1-12-core-arm-processor-with-up-to-45-tops/
- [S7] MLCommons, MLPerf Inference rules, retrieved 2026-12-14: edge ResNet50-v1.5, quality 99% of FP32 (76.46%). https://raw.githubusercontent.com/mlcommons/inference_policies/master/inference_rules.adoc
- [S8] Tom's Hardware, AMD XDNA 2 deep dive, 2024, retrieved 2026-12-14: up to eight concurrent isolated streams; per-column power gating; 1.6 times XDNA 1's on-chip memory. https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5
- [S9] TechCrunch via Yahoo Finance, 2026-01-22, retrieved 2026-12-14: Quadric's USD 15 M to 20 M licensing revenue in 2025 from a handful of customers; first licensee products in laptops. https://finance.yahoo.com/news/quadric-rides-shift-cloud-ai-120000845.html
- [S10] Ceva, full-year 2025 results, 2026-02-17, retrieved 2026-12-14: 3 PC licensing agreements and 10 NPU deals in 2025; royalties USD 46.0 M on 2.1 billion units. https://www.placera.se/telegram/avanza/39_a3d89603-932f-491e-9f7d-c0328105a60b.html
- [S11] IDC, "2026 AI PC analyst brief" (hosted by AMD), February 2026, retrieved 2026-12-14: 89.1 million basic AI PCs (NPU below 40 TOPS) forecast for 2026. https://www.amd.com/content/dam/amd/en/documents/products/processors/business-systems/idc-2026-ai-pc-analyst-brief.pdf
- [S12] Arm, Ethos-U85 product page, retrieved 2026-12-14: 128 to 2,048 MACs, up to 4 TOPS at 1 GHz, native transformer support. https://www.arm.com/products/silicon-ip-cpu/ethos/ethos-u85
- [S13] Intel, Hot Chips 2024 Lunar Lake presentation (NPU 4: 6 engines, 48 TOPS, 2x performance at iso power over NPU 3) and TechPowerUp's Lunar Lake deep dive (2,048 INT8 MACs per cycle per engine, INT8 and FP16, SHAVE DSPs), retrieved 2026-12-14. https://www.hc2024.hotchips.org/assets/program/conference/day1/56_HC2024.Intel.AGihon.final.pdf and https://techpowerup.com/review/intel-lunar-lake-technical-deep-dive/6.html
- [S14] Tom's Hardware, AMD XDNA 2 deep dive, 2024, retrieved 2026-12-14: 50 TOPS INT8, 32 AI Engine tiles, block floating point, twice XDNA 1's power efficiency. https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5
- [S15] Project file `docs/product-research/competition/scorecard.md`, version 0.1: adjusted totals (OURS 3.44, eighth of nine; Intel NPU 4 5.32 first), raw totals (OURS 4.92), gaps (licence terms +1 the only lead) and per-criterion scores.
- [S16] Project file `docs/product-research/competition/competitors.md`, version 0.1: 15 competitor rows; no NPU power or area published; no Windows driver documented by a licensable IP vendor.
- [S17] Project file `docs/product-research/competition/benchmarks.md`, version 0.1: BM-01 to BM-16.

## Assumptions

- [A1] On-chip memory size and power targets are S3 decisions, set from the workload rows and the PPA budget, because the market references publish neither.
- [A2] Two concurrent contexts cover the common client case (effects during a call plus the assistant); core-level power gating replaces XDNA 2's per-column gating in a single core.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: 17 market requirements, four hypothesis differentiators, MVP scope against Intel NPU 4, AMD XDNA 2 and Arm Ethos-U85 |
| 0.2 | 2026-12-14 | product-manager | S2 refinement: differentiators rewritten from the scorecard (one scorecard lead, two subset leads, one ecosystem axis; hardware non-GEMM claim dropped) and agreed; MR-018 and MR-019 added; questions for S2 answered |
| 1.0 | 2026-12-14 | example product owner | Approved for G1 (auto) |
