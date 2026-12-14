# Product ideation: client NPU IP (working name CN-4K)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-IDEATION | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14 (`as_of` from `npu-state show --json`; the project is current, not in as-of mode). Every source below is dated on or before it.

**Brief (verbatim intent):** a licensable NPU IP block for client laptop and desktop SoCs, aimed at on-device AI features (Copilot+-class assistants, camera and audio effects, local small LLMs). The company licenses the IP to SoC vendors. The MVP is a minimum viable, scaled-down configuration of the IP.

## Problem framing

- **Who has the pain.** The buyer is the SoC architect at a client SoC vendor that does not design its own NPU: Arm-based PC entrants such as the CIX P1 (12 Arm cores, a 28.8 TOPS NPU whose vendor is not named, TSMC 6 nm) [S15], and laptop SoC makers that license NPU IP, which Quadric says are its first shipping market in 2026 [S11]. Ceva signed 3 PC licensing agreements in 2025 [S12]. The end user is the laptop or desktop owner who wants camera and audio effects and a local assistant.
- **What they do today.** The leading PC processor vendors build their own NPUs: Intel NPU 4 reaches 48 TOPS with 6 neural compute engines [S7], and AMD XDNA 2 reaches 50 TOPS INT8 with 32 AI Engine tiles [S9]. A vendor without an in-house NPU licenses a general edge NPU (for example Arm Ethos-U85, up to 4 TOPS at 1 GHz [S10]) or runs AI on the CPU and GPU.
- **Why that falls short.** Windows ties AI features to the NPU: Windows Studio Effects requires an NPU, and below 40 TOPS only background effects, standard eye contact, automatic framing and voice focus are offered [S5]. Copilot+ PCs need an NPU of 40+ TOPS, 16 GB of RAM and a 256 GB drive [S4]. Edge NPU IP built for microcontrollers stops an order of magnitude below that line (4 TOPS for the largest Ethos-U85 [S10]). The on-device language model that Windows ships, Phi Silica, uses 4-bit weights and 16-bit activations and reaches a 230 ms first-token latency and up to 20 tokens/s on Copilot+ NPUs [S6], so the NPU must handle low-bit weights and transformer operations, not only convolutions.
- **Why silicon.** The CPU and GPU can run these models, but Microsoft reports that Phi Silica's context processing uses only 4.8 mWh on the NPU and that the token iterator uses 56% less power than on the CPU [S6]; battery life during calls and chat is the buyer metric that silicon moves.
- **Why now.** AI PCs are forecast at 143.1 million units, 54.7% of PCs, in 2026 [S1], although surging memory costs push 50% AI PC penetration out to 2028 [S2]. IDC splits PCs into GenAI PCs (40+ TOPS) and basic AI PCs (below 40 TOPS) and forecasts 89.1 million basic AI PCs and 59.8 million GenAI PCs in 2026 [S3]. A licensable NPU that covers the basic tier in one core and the GenAI tier in four cores serves both. Open shuttles make a first silicon proof of the compute element cheap: the next Sky130 Tiny Tapeout run, TTSKY27a, is planned with a May 2027 deadline [S13].

## Jobs to be done

- **End user.** When I am on a video call on battery, I want background blur, framing and voice focus to run all call long, so I can look and sound professional without draining the laptop.
- **End user.** When I am offline or handling private documents, I want a local assistant to summarise and draft text, so I can work without sending data to the cloud.
- **Buyer (SoC architect at a licensee).** When I plan a client SoC without an in-house NPU, I want a licensable NPU that runs the Windows NPU features at a known area and power, so I can ship an AI PC SoC without building an NPU team.
- **Buyer (licensee product line manager).** When my SoC family spans entry and premium laptops, I want one NPU architecture that scales from a basic-AI-PC configuration to a Copilot+ configuration, so I can reuse one software stack across the family.
- **Buyer (licensee software lead).** When I integrate an NPU, I want it to appear in the runtimes PC software already uses (ONNX Runtime, Windows ML and the vendors' NPU drivers named by MLPerf Client [S17]), so I can ship features without porting every model.

## Constraints

- **Profile:** `client`, chosen at `/npu:init`. Segments outside client PCs (phones, automotive, datacenter) are out of scope for this brief.
- **Business model:** `commercial` IP licensing: an upfront licence fee per SoC design plus a per-unit royalty. The company sells no chips; pilot chips are proof, not product.
- **Pilot:** open shuttle on Sky130, TTSKY27a (planned, May 2027 deadline, shipping estimated November 2027) [S13]. The owner fixed the pilot at 4x2 Tiny Tapeout tiles; one tile is about 167 × 108 µm [S16], so 4x2 is about 0.144 mm² [A4], with 24 general-purpose IO pins [S14] and roughly 1,000 logic gates per tile [S14]. The pilot can prove one compute element of the IP, not the product's performance.
- **Production:** the IP is delivered as synthesisable RTL plus compiler and drivers; licensees implement it on their own commercial node (for example TSMC 6 nm for the CIX P1 [S15]). EDA vendor preference for the deferred track: Cadence.
- **Budget and timeline:** pilot budget cap USD 400 K including people [A5]; licensable MVP release in 2028 so that licensee SoCs can ship in 2029 PCs [A6].

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1 to 5 with the anchored rubric of the product-ideation skill (the production product is scored; pilot feasibility is noted in the rationale) [A1]. A weak criterion sinks the total, which is the intent.

Decision rule: `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas held back by one criterion at 2 that new evidence could lift, with the trigger to revisit; `Drop` any idea with a criterion at 1, a profile or business-model mismatch, or one dominated by another idea [A1].

## Ideas

Derived segments within the `client` profile: (a) basic AI PC laptops and desktops (below 40 TOPS [S3]); (b) Copilot+ class laptops (40+ TOPS [S4]); (c) always-on camera and audio sensing in PCs; (d) local small-LLM acceleration. Business models the brief allows: IP licence plus royalty (primary); open-source release and module sales are scored only to test the choice.

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Scalable client NPU IP core: an MVP single-core configuration for basic AI PCs that tiles to four cores for Copilot+ PCs, with hardware softmax, normalisation and activation units and INT4-weight support | Client SoC vendors without an in-house NPU cannot ship Windows NPU features or local small LLMs at a known area and power | SoC architects at second-tier and new client SoC vendors | 4 | 4 | 3 | 48 | Pursue |
| IDEA-02 | One large monolithic 48+ TOPS [S7] NPU IP aimed only at Copilot+ SoCs | Premium SoCs need 40+ TOPS [S4] for Copilot+ certification | Premium client SoC vendors | 4 | 2 | 2 | 16 | Drop |
| IDEA-03 | Always-on sensing NPU IP below 1 TOPS [A8] for presence detection, wake word and camera privacy in the PC's low-power island | Waking the main NPU or CPU for always-on sensing costs standby power | Client SoC vendors' low-power island teams | 3 | 5 | 2 | 30 | Park |
| IDEA-04 | LLM decode co-processor IP with on-the-fly 4-bit and 3-bit weight decompression, attached beside another vendor's NPU | Decode of small LLMs is memory-bound on shared laptop memory | Client SoC vendors that already licensed an NPU | 3 | 2 | 4 | 24 | Park |
| IDEA-05 | M.2 NPU accelerator module for laptops and desktops without an NPU | Older and entry PCs lack an NPU | PC OEMs and upgrade buyers | 2 | 2 | 2 | 8 | Drop |
| IDEA-06 | Open-source client NPU RTL with paid compiler, support and certification services (open core) | Licensees fear lock-in and high licence fees | SoC vendors and academic tape-out teams | 2 | 4 | 3 | 24 | Park |
| IDEA-07 | NPU chiplet with a die-to-die interface for disaggregated client processors | Monolithic SoCs cannot add NPU capacity late | Client processor vendors using chiplets | 3 | 1 | 3 | 9 | Drop |
| IDEA-08 | Vision-only CNN NPU IP for camera effects | Camera effects need efficient convolution | Client SoC camera and ISP teams | 2 | 4 | 1 | 8 | Drop |

## Score rationale

- **IDEA-01 (Pursue).** Value 4: Windows gates camera, audio and assistant features on an NPU [S4][S5], AI PCs are forecast to be the majority of PCs by 2028 [S2][S3], and NPU IP is already being licensed into laptops [S11][S12]; not 5 because the largest PC processor vendors build NPUs in-house [S7][S9], which narrows the buyers. Feasibility 4: soft IP needs no mask set of its own; the open flow and the 4x2 pilot prove the compute element bit-exact, while the compiler and Windows driver are the large, known software cost [A7]. Differentiation 3: one architecture covering the basic tier (one core) and the Copilot+ tier (four cores), with transformer operations in hardware, is better on one buyer metric (one software stack across an SoC family) [A3]; S2 must confirm it against Quadric, Ceva, Cadence, Synopsys, VeriSilicon and Arm.
- **IDEA-03 (Park).** Strong feasibility and real value, but Arm Ethos-U85 already scales down to 128 MACs with transformer support [S10], so differentiation is 2. Trigger to revisit: a CN-4K licensee asks for a low-power island NPU next to the main core.
- **IDEA-04 (Park).** Differentiation 4 because decode is memory-bound, but feasibility 2: a co-processor that must sit inside another vendor's NPU datapath depends on that vendor's licence terms [A7]. Trigger: S2 finds an NPU licensor that allows third-party extension, or the CN-4K roadmap absorbs weight decompression.
- **IDEA-06 (Park).** Feasibility 4 and moderate differentiation, but value 2 under the `commercial` business model, because open RTL removes the royalty stream. Trigger: S2 finds licence-fee pressure from open NPU designs in client SoCs.
- **IDEA-02, IDEA-05, IDEA-07, IDEA-08 (Drop).** IDEA-02 is dominated by IDEA-01's four-core option and targets buyers who build in-house [S7][S9]; IDEA-05 is a module, outside the licensing brief; IDEA-07 needs a silicon and packaging business the company does not have (feasibility 1); IDEA-08 is me-too (differentiation 1) because every client NPU already runs convolutions [S5].

## Decision

Pursue **IDEA-01** only. Next steps:

- `market-sizing` sizes two revenue streams of IDEA-01: per-unit royalties on NPU-equipped PCs whose SoC vendor licenses third-party NPU IP, and per-design licence fees.
- `nlp-workload-catalogue` lists the Windows NPU workloads (camera segmentation, voice focus, live captions), small-LLM chat (Phi-4-mini and Llama 3.2 class), MLPerf-aligned rows for comparison, and the pilot's bit-exact workload.
- `nre-cost-model` costs the 4x2 TTSKY27a pilot, its backup and the production IP release.
- `mrd-writer` cites IDEA-01 as evidence and carries the MVP scope below.
- `business-case` uses the problem framing above.

## MVP scope

IDEA-01 is a minimum viable, scaled-down configuration of a scalable client NPU IP. Market references: Intel NPU 4 (Core Ultra, Lunar Lake) [S7][S8], AMD XDNA 2 (Ryzen AI 300) [S9] and Arm Ethos-U85 [S10]; S2 adds them and the licensable NPU IP competitors as `COMP-` rows.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Peak compute | Intel NPU 4: 48 TOPS [S7]; AMD XDNA 2: 50 TOPS INT8 [S9]; Arm Ethos-U85: up to 4 TOPS at 1 GHz [S10] | One core: 10.24 TOPS INT8 (4,096 MACs at 1.25 GHz) and 20.48 TOPS with INT4 weights [A2] | About a fifth of Intel NPU 4 and AMD XDNA 2 [S7][S9][A2]; 2.6 times the largest Ethos-U85 [S10][A2] | Serves the basic AI PC tier, where Studio Effects' core features run below 40 TOPS [S5]; a four-core licence option reaches 40.96 TOPS for Copilot+ [S4][A3] |
| MAC array | Intel NPU 4: 6 engines, 2,048 INT8 MACs per cycle each [S7][S8] | 1 engine of 4,096 INT8 MACs per cycle [A2] | A third of NPU 4's MACs [S8][A2] | Smallest array that keeps a single core above the basic-tier features' needs [A2] |
| Numerics | NPU 4: INT8 and FP16 [S8]; XDNA 2: INT8 and block FP16 [S9]; Phi Silica: 4-bit weights, 16-bit activations [S6] | INT8; INT4 weights with 8- or 16-bit activations; FP16 [A2] | Kept, except block floating point, which is removed [A2] | Phi Silica's scheme must run natively [S6]; block FP waits for licensee demand [A2] |
| Transformer operations | NPU 4: SHAVE DSPs with native activation support [S7][S8] | Fixed-function softmax, normalisation and activation unit beside the array [A2] | Kept at full function [A2] | The hypothesis differentiator must hold on every configuration [A2] |
| Software | Windows Studio Effects and Phi Silica run on Copilot+ NPUs [S5][S6] | Windows NPU driver and ONNX Runtime execution provider; Linux driver [A2] | Kept for Windows and Linux; Android and macOS removed [A2] | Client PCs run Windows first [S1] |
| Pilot silicon | Not applicable (references ship on commercial nodes [S7][S9]) | 4 × 4 INT8 MAC array with INT4 mode, reduced softmax and RMSNorm unit, operands streamed through the tile IO at 50 MHz, in 4x2 Sky130 tiles [A4] | One 256th of the MVP MAC array [A2][A4] | The owner fixed the 4x2 tile; the pilot proves the compute element and the non-GEMM unit bit-exact, not speed [A4] |

## Sources

- [S1] Gartner, "Gartner Says AI PCs Will Represent 31% of Worldwide PC Market by the End of 2025", press release, 2025-08-28, retrieved 2026-12-14: AI PCs 77.8 million units (31.0%) in 2025 and 143.1 million units (54.7%) in 2026; the page does not define an AI PC. https://www.gartner.com/en/newsroom/press-releases/2025-08-28-gartner-says-artificial-intelligence-pcs-will-represent-31-percent-of-worldwide-pc-market-by-the-end-of-2025
- [S2] Gartner, "Gartner Says Surging Memory Costs Will Reduce Global PC and Smartphone Shipments in 2026", press release, 2026-02-26, retrieved 2026-12-14: PC shipments to decline 10.4% in 2026; the projected 50% AI PC penetration is delayed until 2028. https://www.gartner.com/en/newsroom/press-releases/2026-02-26-gartner-says-surging-memory-costs-will-reduce-global-pc-and-smartphone-shipments-in-2026
- [S3] IDC, "2026 AI PC analyst brief" (hosted by AMD), February 2026, retrieved 2026-12-14: GenAI PCs have 40+ NPU TOPS, basic AI PCs below 40; forecast 2026 59.8 million GenAI and 89.1 million basic AI PCs (chart values read by column order). https://www.amd.com/content/dam/amd/en/documents/products/processors/business-systems/idc-2026-ai-pc-analyst-brief.pdf
- [S4] Microsoft Support, "Windows next-generation AI device hardware requirements", retrieved 2026-12-14: Copilot+ PCs need a processor with an NPU of 40+ TOPS, 16 GB DDR5/LPDDR5 and 256 GB storage; TOPS precision not stated. https://support.microsoft.com/en-us/topic/windows-next-generation-ai-device-hardware-requirements-35782169-6eab-4d63-a5c5-c498c3037364
- [S5] Microsoft Support, "Windows Studio Effects", retrieved 2026-12-14: Studio Effects require an NPU; on NPUs below 40 TOPS only background effects, standard eye contact, automatic framing and voice focus are available. https://support.microsoft.com/en-us/windows/ai/ai-features/windows-studio-effects
- [S6] Microsoft Windows Experience Blog, "Phi Silica, small but mighty on-device SLM", 2024-12-06, retrieved 2026-12-14: 230 ms time to first token for short prompts, up to 20 tokens/s, 4-bit weights and 16-bit activations, context processing 4.8 mWh on the NPU, token iterator 56% lower power than on the CPU. https://blogs.windows.com/windowsexperience/2024/12/06/phi-silica-small-but-mighty-on-device-slm/
- [S7] Intel, Hot Chips 2024 Lunar Lake presentation, August 2024, retrieved 2026-12-14: NPU 4 with 6 neural compute engines, 48 TOPS, up from 11 TOPS on Meteor Lake's NPU 3; 2x performance at iso power. https://www.hc2024.hotchips.org/assets/program/conference/day1/56_HC2024.Intel.AGihon.final.pdf
- [S8] TechPowerUp, "Intel Lunar Lake Technical Deep Dive", page 6 (NPU 4), 2024, retrieved 2026-12-14: 2,048 INT8 or 1,024 FP16 MACs per cycle per engine; INT8 and FP16; 2x performance per watt over NPU 3. https://techpowerup.com/review/intel-lunar-lake-technical-deep-dive/6.html
- [S9] Tom's Hardware, AMD Zen 5 and XDNA 2 deep dive, page 5, 2024, retrieved 2026-12-14: XDNA 2 reaches 50 TOPS INT8 with 32 AI Engine tiles, 1.6x the on-chip memory of XDNA 1, a block floating-point format, and twice the power efficiency of XDNA 1. https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5
- [S10] Arm, Ethos-U85 product page, retrieved 2026-12-14: scales from 128 to 2,048 MACs, 256 GOP/s to 4 TOPS at 1 GHz, native transformer support, 20% more energy efficient than Ethos-U55 and U65. https://www.arm.com/products/silicon-ip-cpu/ethos/ethos-u85
- [S11] TechCrunch via Yahoo Finance, "Quadric rides the shift from cloud AI to on-device inference", 2026-01-22, retrieved 2026-12-14: USD 15 million to 20 million licensing revenue in 2025; nearly 70 employees; first products based on its IP ship in 2026, beginning with laptops. https://finance.yahoo.com/news/quadric-rides-shift-cloud-ai-120000845.html
- [S12] Ceva, "Ceva, Inc. Announces Fourth Quarter and Full Year 2025 Financial Results", press release, 2026-02-17, retrieved 2026-12-14: 54 licensing agreements in 2025 including 3 PC; 10 NPU deals; royalty revenue USD 46.0 million; 2.1 billion Ceva-powered units. https://www.placera.se/telegram/avanza/39_a3d89603-932f-491e-9f7d-c0328105a60b.html
- [S13] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTSKY27a planned, submission deadline May 2027, estimated shipping November 2027; dates are estimates. https://www.tinytapeout.com/runs
- [S14] Tiny Tapeout, FAQ, retrieved 2026-12-14: tile about 160 × 100 µm on TT04 to TT10, enough for about 1,000 digital logic gates; 24 general-purpose IO pins; clock at least 50 MHz. https://tinytapeout.com/faq/
- [S15] CNX Software, "MetaComputing AI PC with Framework Laptop 13 features CIX P1 12-core Arm processor with up to 45 TOPS", 2025-12-04, retrieved 2026-12-14: 12 Arm cores, NPU up to 28.8 TOPS (vendor not named), INT4 to TF32, TSMC 6 nm, 28 W TDP. https://www.cnx-software.com/2025/12/04/metacomputing-ai-pc-with-framework-laptop-13-features-cix-p1-12-core-arm-processor-with-up-to-45-tops/
- [S16] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, retrieved 2026-12-14: a single tile is about 167 × 108 µm; valid tile values 1x1, 1x2, 2x2, 3x2, 4x2, 6x2 or 8x2. https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/info.yaml
- [S17] MLCommons, MLPerf Client page, retrieved 2026-12-14: version 2.5; metrics time to first token and tokens per second; Intel, AMD and Qualcomm NPU drivers listed among the supported paths. https://mlcommons.org/benchmarks/client/

## Assumptions

- [A1] Scoring method of this file: product of three 1 to 5 ratings from the product-ideation rubric, decision rule as stated under Scoring.
- [A2] MVP configuration chosen by the product manager: 4,096 INT8 MACs per cycle at a 1.25 GHz target clock on the licensee's commercial node gives 2 × 4,096 × 1.25 GHz = 10.24 TOPS INT8; INT4 weights run at twice the INT8 MAC rate (20.48 TOPS); INT8, INT4-weight and FP16 numerics; a fixed-function non-GEMM unit; Windows and Linux software. S3 confirms the clock and area on the PPA budget.
- [A3] Four MVP cores give 4 × 10.24 = 40.96 TOPS INT8, above the 40 TOPS Copilot+ line [S4]; multi-core scaling is a licence option, not part of the MVP deliverable.
- [A4] 4x2 tiles = 8 × 167 µm × 108 µm ≈ 0.144 mm² [S16]; the pilot content (a 4 × 4 MAC array, reduced non-GEMM unit, IO streaming at 50 MHz) is the fit-plan choice made in the NRE model's tile fit and recorded in an ADR.
- [A5] Pilot budget cap of USD 400 K including people, set by the product owner for this example.
- [A6] Timeline set by the product owner: licensable MVP RTL and software release in 2028, licensee tape-out in 2028, first royalty-bearing PCs in 2029.
- [A7] Team judgement: the compiler, runtime and Windows driver are the largest share of the production effort for a client NPU IP; a co-processor inside another vendor's NPU depends on that vendor's licence terms.
- [A8] Size class of the always-on idea, chosen by the product manager to fit a PC's low-power island; not a market figure.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: eight ideas scored, IDEA-01 pursued, MVP scope declared against Intel NPU 4, AMD XDNA 2 and Arm Ethos-U85 |
| 0.2 | 2026-12-14 | product-manager | Pre-G1 evidence fix: tags added to the segment list and the IDEA-02 and IDEA-03 rows; assumption A8 added |
| 1.0 | 2026-12-14 | example product owner | Approved for G1 (auto) |
