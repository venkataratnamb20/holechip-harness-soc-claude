# Business case: client NPU IP (CN-4K, IDEA-01)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-BUSINESS-CASE | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14 (current project); every source is dated on or before it.
**Decision requested at:** G1 Concept approval.
**Inputs read:** ideation 0.1 [S1], market sizing 0.1 [S2], workload catalogue 0.1 [S3], NRE cost model 0.2 [S4], risk register 0.3 [S16], competitive brief 0.1 [S18], scorecard 0.1 [S19]; all pass `npu-trace validate`.

## Problem

Windows ties its on-device AI features to the NPU: Copilot+ PCs need an NPU of 40+ TOPS [S5], and Windows Studio Effects need an NPU, with only background effects, standard eye contact, automatic framing and voice focus offered below 40 TOPS [S6]. Intel [S13] and AMD [S14] build their NPUs in-house, but client SoC vendors without an NPU team have to license one, and the general edge NPU IP on offer stops at 4 TOPS for the largest Arm Ethos-U85 [S15]. These vendors need a licensable NPU that runs the Windows NPU features and small language models such as Phi Silica, which uses 4-bit weights and 16-bit activations [S7] (IDEA-01) [S1].

## Solution

A scalable client NPU IP core, licensed as RTL with its compiler and drivers. The MVP configuration, CN-4K, is one core of 4,096 INT8 MACs at a 1.25 GHz target, 10.24 TOPS INT8 and 20.48 TOPS with INT4 weights [S1]; a four-core licence option reaches 40.96 TOPS for Copilot+ SoCs [S1]. It carries a fixed-function softmax, normalisation and activation unit, and Windows and Linux drivers with an ONNX Runtime execution provider [S1]. It targets the workloads WL-01 to WL-12: a 3.8B-parameter assistant at 12 tokens/s or more, camera effects at 30 frames/s, voice focus, live captions and MLPerf-aligned rows [S3]. The plan: a pilot on Sky130 through Tiny Tapeout TTSKY27a in the owner's fixed 4x2 tile runs WL-13 and WL-14 bit-exact [S3][S4]; then the production IP release in 2028; then, if licensees ask, a test chip on a commercial node [S4].

## MVP scope

The declared scale, copied from the ideation's MVP scope [S1] and carried into the MRD:

| Aspect | Market reference | MVP | Scale | What the scale saves | What it gives up |
| --- | --- | --- | --- | --- | --- |
| Peak compute | Intel NPU 4: 48 TOPS [S13]; AMD XDNA 2: 50 TOPS INT8 [S14]; Arm Ethos-U85: up to 4 TOPS [S15] | 10.24 TOPS INT8 per core [S1] | About a fifth of NPU 4 and XDNA 2 [S1] | Licensee area and power in entry SoCs; one core to verify in the release [S4] | Copilot+ certification needs the four-core option [S5] |
| Numerics | NPU 4: INT8 and FP16 [S13]; XDNA 2: INT8 and block FP16 [S14] | INT8, INT4 weights with 8- or 16-bit activations, FP16 [S1] | Kept, block floating point removed [S1] | Datapath and verification effort for one more format [S1] | Models that rely on block FP need conversion [S1] |
| Transformer operations | NPU 4: programmable SHAVE DSPs [S13] | Fixed-function softmax, normalisation and activation unit [S1] | Kept [S1] | No DSP core and its toolchain [S1] | New operators need a hardware revision or the host [S1] |
| Software | Studio Effects and Phi Silica run on Copilot+ NPUs [S6][S7] | Windows and Linux drivers, ONNX Runtime provider [S1] | Android and macOS removed [S1] | 72 people-months of driver work instead of more [S4] | Tablets and phones need another driver later [S1] |
| Pilot silicon | References ship on commercial nodes [S13][S14] | 4 × 4 INT8 array in 4x2 Sky130 tiles at 50 MHz [S4] | One 256th of the MVP array [S1] | About USD 270 K instead of a commercial test chip at about USD 2.30 M [S4] | Proves function and numerics, not speed or power [S3] |

## Why now

- AI PCs become the majority: IDC forecasts 89.1 million basic AI PCs and 59.8 million GenAI PCs in 2026, and more than 90% of PCs shipped in 2029 to carry an NPU [S8]; Gartner expects 50% AI PC penetration by 2028 despite memory costs [S9].
- NPU IP licensing into laptops has started: Quadric's first licensee products ship in laptops in 2026, after USD 15 M to 20 M of licensing revenue in 2025 [S10].
- Buyers now compare client NPUs on shared benchmarks: MLPerf Client v2.5 reports time to first token and tokens per second on Qwen3 8B and Phi-4 Mini and lists NPU driver paths [S11].
- Open shuttles make a silicon proof cheap: TTSKY27a is planned with a May 2027 deadline [S12], and the pilot costs about USD 270 K, almost all people [S4].

## Market

Model year 2029, USD: TAM USD 115.12 M, SAM USD 19.61 M, SOM USD 1.66 M to 3.46 M with a base of USD 2.56 M, of which USD 1.80 M is licence fees and USD 0.76 M royalties; confidence Low [S2]. The SOM is small because the largest PC processor vendors design NPUs in-house and the licensable share of NPU PCs is assumed at 8% [S2].

## Competition summary

From the S2 competitive brief [S18] and scorecard [S19]:

- Integrated client NPUs set the bar: Intel NPU 4 leads the adjusted totals (5.32) and Snapdragon X2 Elite is second (4.83); they publish LLM results that our MVP target does not match in absolute terms (for example 22.196 tokens/s on an 8B model on X2 Elite against our 12 tokens/s on a 3.8B model) [S19][S20].
- Licensable NPU IP is the direct competition: MIPS ARC NPX6 and Quadric Chimera tie at 4.76, Cadence Neo 3.85, Ceva NeuPro-M 3.64 and Arm Ethos-U85 3.31; `OURS` scores 3.44, eighth of nine, ahead only of Arm [S19]. Quadric's licensee laptops ship in 2026, two years before our release [S10][S18].
- No licensable competitor publishes a Windows NPU driver, NPU power or area, or results on our workloads [S18].

## Costs

| Item | Value | Source |
| --- | --- | --- |
| Pilot NRE, TTSKY27a, 4x2 tiles | USD 195 K to 382 K, base USD 270 K | NRE model, pilot scenario and sensitivity [S4] |
| Backup pilot, chipIgnite CI2705 | USD 366 K | NRE model [S4] |
| Production IP release | USD 8.53 M to 14.38 M, base USD 11.19 M; estimates, not quotes | NRE model, release scenario and sensitivity [S4] |
| Optional commercial-node test chip | USD 2.30 M; estimate, not a quote | NRE model [S4] |
| Unit economics, royalties | ASP USD 0.40 royalty, unit cost USD 0.04, margin USD 0.36; break-even 31.07 million units on royalties alone | NRE model, economics block [S4] |

## Value scenarios

Arithmetic: royalty units a year = royalty SOM ÷ USD 0.40 = 1.90 million [S2]; royalty margin a year = units × USD 0.36 = USD 0.68 M [S2][S4]; licence-fee margin is taken as the full licence-fee SOM [A1]; years to recover = release NRE of USD 11.19 M ÷ (royalty margin + licence-fee margin) [S4][A1]. The scenarios vary the licence fee, the input with the largest effect in the market sensitivity [S2], and ignore the cost of capital, price erosion and the ramp [A1].

| Scenario | Total SOM in 2029 | Royalty units a year | Gross margin a year | Years to recover the release NRE |
| --- | --- | --- | --- | --- |
| Low (USD 1.0 M licence fee) | USD 1.66 M [S2] | 1.90 M [S2] | USD 1.58 M [S2][S4][A1] | 7.1 [S2][S4][A1] |
| Base (USD 2.0 M licence fee) | USD 2.56 M [S2] | 1.90 M [S2] | USD 2.48 M [S2][S4][A1] | 4.5 [S2][S4][A1] |
| High (USD 3.0 M licence fee) | USD 3.46 M [S2] | 1.90 M [S2] | USD 3.38 M [S2][S4][A1] | 3.3 [S2][S4][A1] |
| Royalties only (no licence fees) | USD 0.76 M [S2] | 1.90 M [S2] | USD 0.68 M [S2][S4] | 16.3 [S2][S4][A1] |

The base case recovers the release in about 4.5 years only because licence fees carry it; royalties alone take about 16 years, longer than a client NPU generation [S4]. Adding the optional test chip (USD 2.30 M) lengthens the base case to about 5.4 years [S4][A1].

## Risks

Top risks, kept in `docs/program/risk-register.md` [S16]:

- RISK-010: the licensable client market is small and royalties alone do not recover the release NRE (product-manager).
- RISK-011: no supported Windows runtime path for a new licensor's NPU (requirements-engineer).
- RISK-007: the fixed 4x2 tile limits the pilot to one compute element; mitigated by ADR-0001 (chief-architect).
- RISK-004 and RISK-009: the TTSKY27a date and dependence on one shuttle programme (program-manager).
- RISK-012: export controls may bar licences to part of the licensable market (program-manager).
- RISK-013: Quadric and other licensors win the same client SoC designs before our 2028 release (product-manager).
- RISK-003: unsourced numbers entering the documents (program-manager).

## S2 refresh

- **Refreshed** on 2026-12-14 from the competitive brief `docs/product-research/competition/competitive-brief.md` [S18] and the scorecard `docs/product-research/competition/scorecard.md` [S19].
- **Weighted totals (client profile, adjusted):** COMP-intel-npu-4 5.32, COMP-qualcomm-snapdragon-x2-elite 4.83, COMP-mips-arc-npx6 4.76, COMP-quadric-chimera-qc-perform 4.76, COMP-amd-xdna-2 3.99, COMP-cadence-neo-npu 3.85, COMP-ceva-neupro-m 3.64, OURS 3.44, COMP-arm-ethos-u85 3.31; on raw totals OURS is also eighth (4.92) [S19].
- **Positioning:** the entry client NPU IP for second-tier and new client SoC vendors, with the Windows driver and ONNX Runtime path in the deliverable, native 4-bit weights, and licence terms sized for small volumes. It trails on absolute performance by MVP design and on configuration range and software maturity for real [S18].
- **What changed:** S2 weakens the case. The S1 hypothesis "transformer operations in hardware" did not survive as a market claim; the scorecard shows one lead over the best competitor (licence terms, +1) and two leads over named subsets (numerics, IP deliverables) [S19]. Competitive risk rises: Quadric reaches laptops first (RISK-013), and our only distinctive axis, the Windows path, is a plan (RISK-011). Market size, costs and value scenarios are unchanged.

## Recommendation

**Go** for the pilot and **Go with conditions** for the production track; S2 keeps this recommendation but tightens the conditions.

- **Pilot (TTSKY27a, 4x2 tiles): Go.** It costs about USD 270 K, inside the USD 400 K cap [S1][S4], and proves the MAC datapath, INT4-weight mode and fixed-point softmax and RMSNorm bit-exact [S3]; it is also the evidence behind the published-test-vector part of the licensing differentiator [S18].
- **Production IP release: Go with conditions**, each checked at the gate named:
  1. At G1 (checked in S2): `OURS` leads every licensable NPU IP competitor on at least one weighted criterion, or the MRD states the non-scorecard axis. Met, narrowly: licence terms lead by one point, and the Windows path is stated as an ecosystem axis [S19].
  2. At G3: at least two client SoC vendors have signed evaluation licences or letters of intent, because the base SOM needs about one design win a year [S2] and Quadric is already in laptops [S10].
  3. At G3: EDA and FPGA-board quotes keep the release NRE at or below the high case of USD 14.38 M [S4].
  4. At G3: a working ONNX Runtime path and a Windows driver prototype on an FPGA board, with dated milestones, because the Windows path is the main differentiator and is not yet built (RISK-011) [S16][S18].

## Sources

- [S1] Project file `docs/product-research/concept/ideation.md`, version 0.1: IDEA-01, MVP scope (4,096 MACs at 1.25 GHz, 10.24 TOPS INT8, 20.48 TOPS INT4-weight; four cores 40.96 TOPS), pilot budget cap USD 400 K.
- [S2] Project file `docs/product-research/concept/market-sizing.md`, version 0.1: 2029 TAM USD 115.12 M, SAM USD 19.61 M, SOM USD 2.56 M (USD 1.66 M to 3.46 M); royalty SOM USD 760.96 K at USD 0.40; licence-fee SOM USD 1.80 M.
- [S3] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.1: WL-01 to WL-14.
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.2: pilot USD 269.95 K (USD 194.95 K to 382.45 K); chipIgnite backup USD 366.19 K; release USD 11.19 M (USD 8.53 M to 14.38 M); test chip USD 2.30 M; royalty margin USD 0.36; break-even 31.07 million units; 72 people-months of driver and runtime work.
- [S5] Microsoft Support, "Windows next-generation AI device hardware requirements", retrieved 2026-12-14: Copilot+ PCs need an NPU of 40+ TOPS. https://support.microsoft.com/en-us/topic/windows-next-generation-ai-device-hardware-requirements-35782169-6eab-4d63-a5c5-c498c3037364
- [S6] Microsoft Support, "Windows Studio Effects", retrieved 2026-12-14: require an NPU; below 40 TOPS only background effects, standard eye contact, automatic framing and voice focus. https://support.microsoft.com/en-us/windows/ai/ai-features/windows-studio-effects
- [S7] Microsoft Windows Experience Blog, "Phi Silica, small but mighty on-device SLM", 2024-12-06, retrieved 2026-12-14: 4-bit weights, 16-bit activations. https://blogs.windows.com/windowsexperience/2024/12/06/phi-silica-small-but-mighty-on-device-slm/
- [S8] IDC, "2026 AI PC analyst brief" (hosted by AMD), February 2026, retrieved 2026-12-14: 2026 forecast 59.8 million GenAI and 89.1 million basic AI PCs; more than 90% of PCs shipped in 2029 to feature an NPU. https://www.amd.com/content/dam/amd/en/documents/products/processors/business-systems/idc-2026-ai-pc-analyst-brief.pdf
- [S9] Gartner, press release, 2026-02-26, retrieved 2026-12-14: 50% AI PC penetration delayed until 2028. https://www.gartner.com/en/newsroom/press-releases/2026-02-26-gartner-says-surging-memory-costs-will-reduce-global-pc-and-smartphone-shipments-in-2026
- [S10] TechCrunch via Yahoo Finance, 2026-01-22, retrieved 2026-12-14: Quadric licensing revenue USD 15 M to 20 M in 2025; first licensee products ship in 2026, beginning with laptops. https://finance.yahoo.com/news/quadric-rides-shift-cloud-ai-120000845.html
- [S11] MLCommons, MLPerf Client page, retrieved 2026-12-14: version 2.5; metrics TTFT and tokens per second; base LLMs Qwen3 8B and Phi-4 Mini Instruct; Intel, AMD and Qualcomm NPU drivers listed. https://mlcommons.org/benchmarks/client/
- [S12] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTSKY27a deadline May 2027, shipping estimated November 2027. https://www.tinytapeout.com/runs
- [S13] Intel, Hot Chips 2024 Lunar Lake presentation, retrieved 2026-12-14: NPU 4, 48 TOPS, 6 neural compute engines; and TechPowerUp's Lunar Lake deep dive: INT8 and FP16 MAC arrays, SHAVE DSPs. https://www.hc2024.hotchips.org/assets/program/conference/day1/56_HC2024.Intel.AGihon.final.pdf and https://techpowerup.com/review/intel-lunar-lake-technical-deep-dive/6.html
- [S14] Tom's Hardware, AMD XDNA 2 deep dive, 2024, retrieved 2026-12-14: 50 TOPS INT8, block floating point. https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5
- [S15] Arm, Ethos-U85 product page, retrieved 2026-12-14: 128 to 2,048 MACs, up to 4 TOPS at 1 GHz. https://www.arm.com/products/silicon-ip-cpu/ethos/ethos-u85
- [S16] Project file `docs/program/risk-register.md`, version 0.3: RISK-001 to RISK-014.
- [S17] Ceva, full-year 2025 results, 2026-02-17, retrieved 2026-12-14: 10 NPU deals in 2025; 3 PC licensing agreements. https://www.placera.se/telegram/avanza/39_a3d89603-932f-491e-9f7d-c0328105a60b.html
- [S18] Project file `docs/product-research/competition/competitive-brief.md`, version 0.1: landscape, threats, positioning and differentiators.
- [S19] Project file `docs/product-research/competition/scorecard.md`, version 0.1: weighted totals (raw and adjusted), gaps and scores.
- [S20] Project file `docs/product-research/competition/benchmarks.md`, version 0.1: BM-04 (22.196 tokens/s, Llama 3 8B, X2 Elite) and BM-13 (our 12 tokens/s target).

## Assumptions

- [A1] Method: simple payback on gross margin; licence fees are counted as margin in full (their support cost is inside the release people plan); ignores cost of capital, price erosion and the ramp; results rounded to two significant digits.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: S1 case with value scenarios on licence fees and royalties; Go for the pilot, Go with conditions for production |
| 0.2 | 2026-12-14 | product-manager | S2 refresh: competition summary from the brief, weighted totals, positioning, what changed; recommendation kept with condition 1 met narrowly and condition 4 tightened |
| 1.0 | 2026-12-14 | example product owner | Approved for G1 (auto) |
