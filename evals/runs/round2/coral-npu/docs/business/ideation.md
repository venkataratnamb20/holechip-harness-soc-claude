# Product ideation: Wren open NPU

**Project:** wren
**Revision:** r1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager
**As of:** 2025-01-01 [S1] (as-of mode: only sources dated on or before this date)

## Problem framing

- **Who has the pain.** SoC vendors building processors for earbuds, smartwatches, AR glasses and IoT sensors (the adopters), and the ML developers who deploy models to them (the users) [S1].
- **What they do today.** Each device family uses a proprietary NPU with its own compiler, so every model is re-optimised per chip [S1]. Licensable NPU IP of the time is closed and tied to vendor toolchains: Arm Ethos-U85 (128 to 2,048 MACs, announced 2024-04-09) [S3], Ceva NeuPro-Nano (32 or 64 MACs, 2024-06-24) [S4], Cadence Neo (256 to 32K MACs, 2023-09-15) [S5].
- **Why that falls short.** Useful models, now including small language models, do not fit the energy budget of an all-day device, and fragmentation multiplies porting cost [S1].
- **Why silicon IP.** Energy per inference is the figure of merit [S1]; only dedicated MAC hardware next to local memory reaches always-on budgets, and an open, standard-ISA design lets one compiler serve every adopter.
- **Why now.** The market is large: 538 M wearables are forecast to ship in 2024, with hearables growing 10.3% [S2]; open MLIR-based compilers such as IREE target RISC-V and bare metal [S6]; MLPerf Tiny gives a public energy benchmark for this class [S7].

## Jobs to be done

- (SoC vendor) When I plan a wearable SoC, I want royalty-free NPU IP on an open ISA with a maintained compiler, so I can ship ML features without per-unit fees or a proprietary toolchain.
- (ML developer) When I train a model in a mainstream framework, I want it to compile for any adopter's chip without hand-tuning, so I write it once.
- (End user) When my earbuds listen for a wake word or my watch monitors health all day, I want the processing on the device, so my data stays private and the battery lasts.
- (Research sponsor) When we publish an architecture, I want partners to ship it in silicon, so an ecosystem forms around one open design.

## Constraints

- Open RISC-V ISA with standard extensions; plain C, run-to-completion; compiler from mainstream frameworks through open compiler infrastructure; royalty-free open-source IP; partners integrate at modern nodes [S1].
- Profile `embedded`: microcontroller-class power; always-on from a small battery [S1]. Pilot `fpga`: no tape-out by the project; first production silicon comes through a partner [S1]; PDK `other` (partner's node, ADR-0001).
- Segments derived from the brief: hearables, wrist wearables, AR glasses, IoT sensors. The skill's default NLP segments (laptop LLM, translation) are out: the brief targets battery devices [S1].

## Scoring

Score = Value × Feasibility × Differentiation, 1–5 each, product-ideation rubric; Value uses the open-source adoption anchors [A1]. Pursue the best one or two with no criterion below 3; Park one-weakness ideas; Drop the rest [A1].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Royalty-free open NPU IP on RISC-V (scalar core, vector unit, matrix engine) with an MLIR compiler path | Proprietary NPUs fragment models and charge royalties | Wearable and IoT SoC vendors, ML developers | 5 | 4 | 4 | 80 | Pursue |
| IDEA-02 | Partner reference program: FPGA dev kit plus the first partner SoC built from IDEA-01 | Adopters need proof before committing | SoC vendors | 4 | 3 | 3 | 36 | Pursue |
| IDEA-03 | Proprietary-ISA fixed-function NPU licensed per unit | Closed incumbents already serve this | SoC vendors | 3 | 4 | 1 | 12 | Drop |
| IDEA-04 | RISC-V vector-only ML extension, no matrix engine | Simplest open path | Core vendors | 3 | 5 | 2 | 30 | Park |
| IDEA-05 | Large configuration for AR glasses and phones running small language models | Bigger models need more throughput | Premium device vendors | 4 | 2 | 3 | 24 | Park |
| IDEA-06 | Open compiler only, targeting existing closed NPUs | Fragmentation | ML developers | 3 | 4 | 1 | 12 | Drop |
| IDEA-07 | Secure always-on sensing enclave (NPU plus memory-safe execution) | User trust in on-device data | Health-wearable vendors | 3 | 2 | 4 | 24 | Park |

## Score rationale

- IDEA-01: Value 5: large segment (538 M wearables in 2024 [S2]) and a sponsor goal of one open architecture [S1]; Feasibility 4: RISC-V extensions and MLIR compilers exist [S6]; Differentiation 4: the compared NPU IP is closed and royalty-bearing (S2 confirms).
- IDEA-02: the delivery vehicle for IDEA-01; Feasibility 3 because the partner's schedule is outside the team's control [S1].
- IDEA-04 (Park): efficient enough for audio, not for vision or transformers [A2]; revisit if area budgets prove tiny.
- IDEA-05 (Park): the brief wants scalability "later" [S1]; revisit after the first partner silicon.
- IDEA-07 (Park): fold memory safety into IDEA-01 instead; revisit if a health partner needs certification.

## Decision

Pursue IDEA-01 and IDEA-02. Next: `market-sizing` (adoption mode: SoC vendors and developers), `nlp-workload-catalogue` (MLPerf Tiny-class sensing, audio and vision plus small transformers), `mrd-writer` (needs citing IDEA-01, IDEA-02), `business-case` (cost per adopter).

## Sources

- [S1] Project Wren concept brief, concept date 2025 (project input `brief.md`).
- [S2] IDC, "Wearables to Face Continued Growth While Giving Way to New Form Factors", 2024-12-16, https://www.idc.com/resource-center/press-releases/wearables-to-face-continued-growth-while-giving-way-to-new-form-factors-according-to-idc/ (accessed 2026-12-14): 538 M units in 2024, +6.1%; hearables +10.3% in 2024; 2025 growth 3.9%.
- [S3] CNX Software, "Arm Ethos-U85 NPU delivers up to 4 TOPS", 2024-04-09, https://www.cnx-software.com/2024/04/09/arm-ethos-u85-npu-delivers-up-to-4-tops-for-edge-ai-applications-in-cortex-m7-to-cortex-a520-socs/ (accessed 2026-12-14).
- [S4] Ceva press release via Edge AI and Vision Alliance, NeuPro-Nano, 2024-06-24, https://www.edge-ai-vision.com/2024/06/ceva-extends-its-smart-edge-ip-leadership-adding-new-tinyml-optimized-npus-for-aiot-devices-to-enable-edge-ai-everywhere/ (accessed 2026-12-14).
- [S5] CNX Software, "Cadence Neo NPU IP scales from 8 GOPS to 80 TOPS", 2023-09-15, https://www.cnx-software.com/2023/09/15/cadence-neo-npu-ip-scales-from-8-gops-to-80-tops/ (accessed 2026-12-14).
- [S6] IREE project page, https://iree.dev/ (accessed 2026-12-14; current page; the dated item used is "IREE joins the LF AI & Data Foundation" on 2024-05-23): MLIR-based compiler and runtime; JAX, ONNX, PyTorch, TensorFlow inputs; RISC-V and bare-metal targets.
- [S7] C. Banbury et al., "MLPerf Tiny Benchmark", arXiv:2106.07597, 2021-06-14, https://arxiv.org/abs/2106.07597 (accessed 2026-12-14): keyword spotting, visual wake words, image classification, anomaly detection; measures accuracy, latency and energy.

## Assumptions

- [A1] Scoring method and open-source Value anchors of the product-ideation skill.
- [A2] Judgement: a vector unit alone reaches far fewer MACs per cycle per mm² than a dedicated matrix engine.
