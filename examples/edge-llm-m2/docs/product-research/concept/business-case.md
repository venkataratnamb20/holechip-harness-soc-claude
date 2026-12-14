# Business case: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-BUSINESS-CASE | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source is dated on or before it.
**Decision requested at:** G1 Concept approval.
**Business model:** commercial (module sales to OEMs and system integrators).

## Problem

Edge boxes and industrial PCs increasingly need a small local assistant next to their camera analytics, offline and inside a fanless power budget (IDEA-01), and installed PCs without an NPU need the same as an add-in (IDEA-02) [S1]. Vision-only M.2 accelerators cannot hold the gigabytes of weights a 3B model needs, and the first LLM-capable modules are slow on 3B models: a Hailo-10H measured 2.60 tokens/s on Llama 3.2 3B [S6]. Decode is memory-bound, so a module with a wide private DRAM path is the fix [S1].

## Solution

One M.2 2280 M-key module with a PCIe Gen3 x4 host link, an NPU die with INT4 and INT8 compute and hardware softmax, normalisation and activation units, and 4 GB of LPDDR4X on a 64-bit bus [S1]. It runs Llama 3.2 1B and 3B, Qwen3-1.7B and YOLO11 and ResNet50 vision models (WL-01 to WL-17) [S2], sold to IPC and edge-box OEMs and to PC integrators. The plan: a Sky130 pilot on Tiny Tapeout TTSKY27a that proves the engine bit-exact (WL-18) [S2][S4], then the production die on a 16nm/12nm FinFET node on the deferred commercial track [S4].

## MVP scope

The declaration lives in the ideation [S1] and is carried into the MRD; this section justifies it.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Peak compute | Hailo-10H: 40 TOPS INT4, 20 TOPS INT8 [S7] | 20 TOPS INT4, 10 TOPS INT8 [S1] | Half of Hailo-10H [S1] | Saves die area and unit cost; decode of 1-3B models is memory-bound, so it gives up little on the lead workload; it gives up vision throughput (YOLO11m target of 50 frames/s [S2]) |
| Memory | Hailo-10H: 4 or 8 GB LPDDR4/4X [S7] | 4 GB LPDDR4X on a 64-bit bus, about 34.1 GB/s [S1] | Capacity at the lower option; bandwidth not scaled [S1] | Keeps the decode lead; 8 GB [S7] and 7B-class models [S11] are given up |
| Host interface and form factor | PCIe Gen3 x4, M.2 2242 and 2280 [S7] | PCIe Gen3 x4, M.2 2280 only [S1] | 2242 removed [S1] | Saves a second module design; loses 2242-only slots |
| Power | Hailo-10H 2.5 W typical [S7] | At most 3 W typical, 5 W maximum [S1] | Same class [S1] | Passive cooling; a larger node than the leaders costs efficiency |
| Temperature and hosts | Hailo-10H: -40 to 85 °C; Linux, Windows, Android [S7] | -20 to 70 °C; Linux only [S1] | Narrowed [S1] | Saves qualification and driver NRE; industrial grade and Windows wait for a second SKU |

## Why now

- Device-sized open models with published 4-bit accuracy exist: Llama 3.2 1B and 3B (released 2024-09-25) keep 97.8% of BF16 MMLU on the 3B model with SpinQuant (62 against 63.4) [S8].
- LLM-capable M.2 modules reached general availability only in July 2025 (Hailo-10H [S9]), and the first measurements show room on 3B models [S6].
- AI PCs reach 54.7% of 2026 PC shipments [S10], leaving the other 45.3% [S10] as an add-in base while integrated NPUs spread.
- An open-shuttle pilot makes first silicon of the engine affordable: USD 343 K including people on TTSKY27a [S4].

## Market

Base case for the model year 2026: TAM USD 55.5 M, SAM USD 23.5 M, year-3 SOM USD 1.05 M (about 11,600 modules a year); low case SOM about USD 0.41 M and high case about USD 2.75 M a year; confidence Low, because the attach rate, the ASP and the China share of IPC units are assumptions [S3].

## Competition summary

From the S2 competitive brief [S17]: seven M.2-module products sell into the segment. COMP-nxp-ara240 (Llama2-7B at 14 tokens/s claimed, up to 16 GB, 6.5 W typical) and COMP-axelera-ai-metis (vision-first, M.2 Max with up to 16 GB) lead the adjusted totals; COMP-hailo-10h is the closest product to the MVP (LLM-capable, 2.5 W typical, USD 130 as a HAT) but measured 2.60 tokens/s on Llama 3.2 3B, slower than the host CPU in the same review [S6][S17]. No product publishes an MLPerf result. The MVP leads on price and, against the priced LLM modules and the 5 W class, on 3B decode per dollar and per module; it trails on vision throughput, memory size, software and host OS coverage, partly by design (MVP scale) and partly not (software, integration).

## Costs

| Item | Value | Source |
| --- | --- | --- |
| Pilot NRE, TTSKY27a (primary) | USD 343 K base, USD 231 K to USD 568 K over the people-months range [S4] | NRE model, pilot scenarios and sensitivity |
| Pilot NRE, chipIgnite CI2709 (fallback) | USD 473 K [S4] | NRE model |
| Production NRE, deferred track | USD 16.8 M base, USD 14.6 M to USD 19.1 M [S4] | NRE model; estimates, not quotes |
| Unit economics, production module | ASP USD 90, unit cost USD 48, margin USD 42 [S4] | NRE model, economics block |
| Production break-even | 399,286 modules (322,500 to 559,000) [S4] | NRE model |

## Value scenarios

Arithmetic: modules a year = year-3 SOM ÷ ASP; gross profit a year = modules × (ASP − unit cost of USD 48); years to recover the base production NRE of USD 16.77 M = NRE ÷ gross profit [S3][S4][A1]. The scenarios ignore the cost of capital, price erosion and the ramp before year 3 [A1].

| Scenario | Year-3 SOM | ASP | Modules a year | Gross profit a year | Years to recover production NRE |
| --- | --- | --- | --- | --- | --- |
| Low | USD 0.41 M [S3] | USD 60 [S3] | 6,900 [S3][A1] | USD 0.08 M [S3][S4][A1] | about 200 [S3][S4][A1] |
| Base | USD 1.05 M [S3] | USD 90 [S3] | 11,600 [S3][A1] | USD 0.49 M [S3][S4][A1] | about 34 [S3][S4][A1] |
| High | USD 2.75 M [S3] | USD 130 [S3] | 21,200 [S3][A1] | USD 1.73 M [S3][S4][A1] | about 9.7 [S3][S4][A1] |

On market-sizing volumes the production die does not pay back within a product life of about five years [A2] in any case. Recovering USD 16.77 M within four years at the base margin needs about 100,000 modules a year [S4][A1], about 8.6 times the base SOM [S3][A1]; that volume must come from named OEM design wins, not from the top-down market share.

## Risks

Top risks, kept in `docs/program/risk-register.md` [S5]:

- RISK-007: the SOM of about 11,600 modules a year cannot recover a production NRE with a break-even of about 399,000 modules (score 20, High).
- RISK-001: the Sky130 pilot proves the engine but not production performance, power or area.
- RISK-008: TTSKY27a has only a planned deadline month and the pilot needs the largest 8x2 tile configuration.
- RISK-010: DRAM price swings move the module unit cost.
- RISK-011: reference-model licences (Llama 3.2 Community License, AGPL-3.0 YOLO11) constrain bundled demos.
- RISK-012 (S2): a Hailo-10H software update closes the 3B decode gap the MVP targets.
- RISK-013 (S2): the new runtime trails the competitors' SDKs (software score 3 against 8), slowing design wins.
- RISK-014 (S2): vision-first modules deliver about 2.4 times more YOLO11m-equivalent frames per dollar, so camera-heavy boxes choose them [S18].

## S2 refresh

- **Refreshed** on 2026-12-14 from the competitive brief `docs/product-research/competition/competitive-brief.md` and the scorecard `docs/product-research/competition/scorecard.md` [S17][S18].
- **Weighted totals (edge profile):** adjusted COMP-nxp-ara240 5.91, COMP-axelera-ai-metis 5.29, COMP-hailo-10h 4.37, COMP-edgecortix-sakura-ii 4.18, COMP-deepx-dx-m1 4.16, OURS 3.48, COMP-hailo-8 2.95, COMP-memryx-mx3 2.22; raw OURS 4.97 (fourth) behind COMP-nxp-ara240 6.95, COMP-axelera-ai-metis 6.23 and COMP-hailo-10h 5.14 [S18]. OURS carries the Low multiplier because its scores are targets.
- **Positioning:** the lowest-cost way to run 1-3B assistants on the module in a fanless M.2 2280 slot, with camera analytics alongside, for Linux edge boxes and IPCs; 6.8 tokens/s per USD 100 on Llama 3.2 3B against 2.0 for COMP-hailo-10h, and a list-equivalent price of USD 117 against USD 130 and up [S17][S18]. 16 GB modules run larger models and vision-first modules run more cameras; the MVP does not compete there.
- **What changed:** the competition summary now cites the brief; the differentiators in the MRD were narrowed to one scorecard lead (price), two subset leads and one non-scorecard axis (openness) [S17]; the software and runtime gap (score 3 against 8) became the largest gap that is not MVP scale, so MR-018 (an open runtime backend) was added and RISK-013 opened; the Hailo firmware threat (RISK-012) and the vision-per-dollar gap (RISK-014) were added. The market, cost and value scenarios are unchanged, and so is the recommendation: the competitive evidence does not raise volume expectations enough to change the production condition.

## Recommendation

**Go with conditions.**

- **Pilot (Sky130, TTSKY27a): Go**, once G1 confirms at least three differentiators with S2 evidence. It costs USD 343 K base and at most USD 568 K [S4], and it retires the engine's functional risk before any production money is spent.
- **Production die (deferred track): No-go as costed today.** It becomes Go only when all three conditions hold, each checked at the review that follows pilot bring-up (G10): (1) letters of intent from OEMs or integrators totalling at least 100,000 modules a year [S4][A1]; (2) quotes for the mask set, the PCIe and LPDDR4X IP and EDA bring the production NRE to at most USD 16.8 M [S4]; (3) pilot silicon passes WL-18 bit-exact [S2] and an FPGA or simulation model of the production engine meets WL-01 (at least 8 tokens/s on Llama 3.2 3B) [S2].

## Sources

- [S1] Project file `docs/product-research/concept/ideation.md`, version 0.1: problem framing, IDEA-01 and IDEA-02, MVP scope (10 TOPS INT8, 20 TOPS INT4, 4 GB LPDDR4X on a 64-bit bus at about 34.1 GB/s, PCIe Gen3 x4, M.2 2280, at most 3 W typical and 5 W maximum, -20 to 70 °C, Linux hosts).
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.1: WL-01 to WL-18, including the 8 tokens/s target of WL-01 and the 50 frames/s target of WL-11.
- [S3] Project file `docs/product-research/concept/market-sizing.md`, version 0.1: TAM USD 55.5 M, SAM USD 23.5 M, year-3 SOM USD 1.05 M (about 11,600 modules a year), low case about USD 0.41 M at an ASP of USD 60, high case about USD 2.75 M at USD 130.
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.2: pilot USD 343.24 K (USD 230.74 K to 568.24 K), chipIgnite USD 472.81 K, production USD 16.77 M (USD 14.63 M to 19.11 M), unit cost USD 48, break-even 399,286 modules.
- [S5] Project file `docs/program/risk-register.md`, version 0.3: RISK-001 to RISK-014.
- [S6] CNX Software, Raspberry Pi AI HAT+ 2 review, 2026-01-20, read 2026-12-14: Hailo-10H measured 2.60 tokens/s on Llama3.2 3B. https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/
- [S7] Hailo, Hailo-10H M.2 module page, read 2026-12-14: 40 TOPS INT4, 20 TOPS INT8, 2.5 W typical, 4 or 8 GB LPDDR4/4X, PCIe Gen3 x4, M.2 2242 and 2280, -40 to 85 °C, Linux, Windows and Android. https://hailo.ai/products/generative-ai-accelerators/hailo-10h-m-2-generative-ai-acceleration-module/
- [S8] Meta, Llama 3.2 3B Instruct model card, read 2026-12-14: MMLU 63.4 in BF16 and 62 with SpinQuant for the 3B model. https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
- [S9] Hailo, Hailo-10H general availability press release, 2025-07-22, read 2026-12-14. https://hailo.ai/?p=26236
- [S10] Gartner, AI PC press release, 2025-08-28, read 2026-12-14: AI PCs 54.7% of 2026 PC shipments. https://www.gartner.com/en/newsroom/press-releases/2025-08-28-gartner-says-artificial-intelligence-pcs-will-represent-31-percent-of-worldwide-pc-market-by-the-end-of-2025
- [S11] NXP, Ara240 DNPU fact sheet, read 2026-12-14: up to 40 eTOPS, up to 16 GB LPDDR4, PCIe Gen4 x4, 6.5 W typical, Llama2-7B at 14 output tokens/s. https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf
- [S12] EdgeCortix, SAKURA-II modules and cards page, read 2026-12-14: 60 TOPS INT8, 16 GB LPDDR4 at up to 68 GB/s, 10 W typical. https://edgecortix.com/en/products/sakura-modules-and-cards
- [S13] Axelera AI, "Axelera AI boosts LLMs at the edge by 2x with Metis M.2 Max introduction", 2025-09-08, read 2026-12-14: up to 16 GB, typical average power of 6.5 W. https://axelera.ai/news/axelera-ai-boosts-llms-at-the-edge-by-2x-with-metis-m.2-max-introduction
- [S14] DigiKey, DEEPX DX-M1 M.2 module product highlight, read 2026-12-14: 25 TOPS, 4 GB LPDDR5, USD 180. https://www.digikey.com/en/product-highlight/d/deepx/dx-m1-m2-ai-acceleration-module
- [S15] Axelera AI, Metis M.2 datasheet issue 9, 2025-07-25, read 2026-12-14: up to 214 TOPS, 1 GB LPDDR4X. https://docs.axelera.ai/assets/files/metis-m2-datasheet-7aaabc0fd72cba4edff377cbbe276c09.pdf
- [S16] Tom's Hardware, MemryX MX3 M.2 launch, 2024-12-20, read 2026-12-14: 24 TOPS, no onboard DRAM, USD 149. https://www.tomshardware.com/tech-industry/artificial-intelligence/memryx-launches-usd149-mx3-m-2-ai-accelerator-module-capable-of-24-tops-compute-power
- [S17] Project file `docs/product-research/competition/competitive-brief.md`, version 0.1: landscape, threats, gaps, MVP-scale comparison and four differentiators.
- [S18] Project file `docs/product-research/competition/scorecard.md`, version 0.1: weighted totals, Cost lead of +1.0 over COMP-hailo-10h, MVP comparison per W and per dollar.

## Assumptions

- [A1] Method: simple payback on gross profit (modules a year × unit margin), ignoring cost of capital, price erosion and ramp; modules a year = SOM ÷ ASP; four-year recovery volume = 16.77 M ÷ 42 ÷ 4 ≈ 100,000 modules a year; rounded to two or three significant digits.
- [A2] Product life of about five years for an edge accelerator module generation, the horizon over which the production NRE should be recovered; set by the product manager.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: problem, MVP justification, market, costs, value scenarios and a Go-with-conditions recommendation (pilot Go, production No-go as costed) |
| 0.2 | 2026-12-14 | product-manager | S2 refresh: competition summary from the competitive brief, weighted totals, positioning; recommendation unchanged; new risks RISK-012 to RISK-014 |
| 0.3 | 2026-12-14 | product-manager | Pre-gate review: evidence tags added to the MVP-scope table |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
