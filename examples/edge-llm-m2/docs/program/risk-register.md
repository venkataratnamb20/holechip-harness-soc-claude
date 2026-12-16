# Risk register: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PRG-RISK-REGISTER | 0.5 | Draft | 2026-12-16 | program-manager |

Created 2026-12-14 by `/npu:init`. Owned by `program-manager`. Updated at every gate and whenever a risk is found, changes or closes.

## Scales

Likelihood and Impact are ordinal ratings from 1 to 5 [A1] on the scales below, not measured quantities. Score = Likelihood × Impact.

| Rating | Likelihood | Impact |
| --- | --- | --- |
| 1 | Rare: not expected in this program | Negligible: absorbed inside one sub-stage |
| 2 | Unlikely: could happen, no sign yet | Minor: slips one sub-stage or one non-key target |
| 3 | Possible: has happened on similar programs | Moderate: slips a gate or misses a `Should` requirement |
| 4 | Likely: early signs are present | Major: misses a `Must` requirement or a shuttle date |
| 5 | Almost certain: already happening | Severe: respin, program stop, or legal exposure |

Bands [A1]: score 15 to 25 High, 8 to 12 Medium, 1 to 6 Low. Review High risks at every gate.

## Risks

| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RISK-001 | The open PDK cannot reach the production performance, power and area targets, so the pilot tile proves the flow but not product competitiveness | 4 | 4 | chief-architect | Keep pilot and production targets apart in the spec sheet; size the pilot to the shuttle; hold production numbers for the deferred commercial track | A production target is set from pilot-node data | Open |
| RISK-002 | PDK rules, foundry data or other NDA material leaks into prompts, web requests, commits or docs | 2 | 5 | cad-engineer | Keep PDK installs outside the repository; `.gitignore` NDA patterns; no web or external tool calls on NDA paths | Any NDA file appears in `git status` or a prompt | Open |
| RISK-003 | Invented or unsourced numbers enter the market, competitor or spec documents and drive wrong requirements | 3 | 4 | program-manager | Evidence tags on every number; confidence on competitor and spec rows; independent gate reviews | A reviewer spot check finds an untagged number | Open |
| RISK-004 | The open shuttle chosen for the pilot closes or changes terms before the design is ready | 3 | 4 | program-manager | Record the shuttle date with its source in the NRE model; plan an alternate shuttle and PDK | Shuttle date is inside the critical path of the schedule | Open |
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift | 3 | 3 | competitive-analyst | Every competitor source dated or marked undated in competitors.md (S2, 2026-12-14); refresh S2 with `/npu:compete --refresh` before G2 and before any external claim | A tracked competitor announces a new product or publishes an LLM benchmark | Mitigating |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Because the market-sizing SOM is about 11,600 modules a year [A2] against a production break-even of about 399,000 modules [A3], the production die may never recover its NRE, which would stop the product after the pilot | 4 | 5 | product-manager | Gate production on design-win evidence (letters of intent) well above the SOM; look for NRE reductions (partner silicon, shared IP); keep the pilot cheap | No OEM letter of intent for volume by the end of pilot bring-up | Open |
| RISK-008 | Because TTSKY27a has only a planned deadline month (May 2027) [S1] and the pilot needs the largest 8x2 configuration [A4], the GDS may miss the run or not fit, which would delay pilot silicon by about five months | 3 | 3 | program-manager | Plan GDS for 2027-04-15; backup TTSKY27b (ADR-0001); S3 budget puts storage in latches and leaves about 13% headroom after a 15% margin (ADR-0004) [A9]; fit options: four MACs instead of eight, KV cache off-tile | Post-synthesis placed area above 245,290 µm² [A9], or the runs page fixes a date before 2027-04-15 | Mitigating |
| RISK-009 | Because Sky130 tile prices and chip ownership terms are not published outside the Tiny Tapeout calculator [S2], the pilot cost or the use of pilot chips in customer demos may differ from the plan | 2 | 2 | program-manager | Read the calculator and terms of service before committing; the cost is insensitive to the tile price | Calculator price above EUR 300 per tile, or terms forbid demos [A5] | Open |
| RISK-010 | Because DRAM prices move with the memory cycle, the 4 GB LPDDR4X on each module may cost more than the USD 18 assumed [A6], which would cut the unit margin and raise the break-even volume | 3 | 3 | product-manager | Track contract DRAM prices; keep a 2 GB SKU option for 1B-class models; quote two DRAM suppliers | Module unit cost estimate above USD 60 [A6] | Open |
| RISK-011 | Because the reference models carry licence terms (Llama 3.2 Community License, AGPL-3.0 for YOLO11) [S3], a bundled model zoo or demo may need licences the company lacks, which would delay customer evaluations | 2 | 3 | product-manager | Ship demos with Apache-2.0 or MIT models (Qwen3-1.7B, Phi-4-mini) and a permissively licensed detector; review licences before each release | A customer evaluation kit includes a model without a cleared licence | Open |
| RISK-012 | Because Hailo claims over 10 tokens/s on 2B models [S4] while a review measured 2.60 tokens/s on a 3B model [S5], a Hailo-10H software update may close the decode gap the MVP targets before our production module ships, which would remove the main performance reason to buy | 3 | 4 | competitive-analyst | Track Hailo releases and re-measure; position on decode per dollar and price, not on absolute speed alone; keep the 34.1 GB/s memory path as the lever | A published Hailo-10H measurement of 6 tokens/s or more on Llama 3.2 3B [A7] | Open |
| RISK-013 | Because the MVP ships a new compiler and runtime on Linux only, while competitors offer mature SDKs across several host OSes (software score 3 against 8 [A8]), OEM evaluations may stall, which would delay design wins and the production decision | 4 | 4 | product-manager | Build an open-runtime backend (llama.cpp or ONNX Runtime, MR-018) before samples; publish model recipes for Llama 3.2 and Qwen3; plan Windows for a second SKU | No working open-runtime backend by pilot bring-up | Open |
| RISK-014 | Because vision-first modules deliver about 2.4 times the YOLO11m-equivalent frames per dollar of the MVP target [A8], camera-heavy edge boxes may choose them, which would shrink the IPC segment the MVP can win | 3 | 3 | product-manager | Sell the module for boxes that need an assistant plus up to four cameras (WL-13, WL-17); do not compete on camera count | Two or more lost evaluations where vision throughput was the stated reason | Open |
| RISK-015 | Because no sourced logic or SRAM density for the 16nm/12nm production node was found, the 13 mm² die estimate [A10] may be wrong, which would move die cost, power and the module unit cost | 3 | 3 | chief-architect | Get foundry or IP-vendor density data on the commercial track; S4 modelled the selected point DP-02 with a conservative 250 µm² per MAC at 14.03 mm², 3.97 mm² inside the 18 mm² available [A13]; the 16nm-class node is proposed in ADR-0006 | Node data puts the 4 MiB SRAM or the PHYs above the budget leaves, or DP-02 above 18 mm² | Open |
| RISK-016 | Because the WL-01 decode budget assumes 75% DRAM efficiency and leaves only about 9 ms of 125 ms headroom [A11], real LPDDR4X efficiency may miss 8 tokens/s, which would break the lead MRD need MR-001 | 3 | 4 | chief-architect | S4 modelled 70 % sustained efficiency: WL-01 decode 9.642 tokens/s, 20.5 % above target, and 9.077 tokens/s at the 65.9 % FlightLLM measured [A14]; keep the weight double buffer; confirm with the controller vendor; fall back to a target of 7 tokens/s only through an ECO | Measured or simulated sustained read efficiency below 64 % (under the G3 margin) [A14] | Open |
| RISK-017 | Because our 20.48 TOPS 4-bit figure counts W4A8 operations while competitors quote INT4 TOPS without stating the activation width [A12], buyers may read the module as weaker than it is, or a comparison may be challenged | 2 | 2 | product-manager | Quote INT8 TOPS and tokens/s first; state W4A8 next to every 4-bit TOPS figure (ADR-0002) | A customer or reviewer compares our 4-bit TOPS with a W4A4 figure | Open |
| RISK-018 | Because the hybrid GEMM/GEMV array chosen in ADR-0005 is published only as a 256-PE research prototype in 28 nm [S6], the S6 RTL may not stream weights to all eight clusters at the DRAM rate, which would erode the 20.5 % decode margin of KPI-03 [A14] and could break REQ-PERF-003 | 3 | 4 | chief-architect | Model the GEMV mode cycle by cycle in S6 before RTL freeze; keep CAND-01 at DP-01 as the recorded fallback (ADR-0005); verification plan rows on the weight stream | A cycle model or RTL simulation of WL-01 decode below 64 % DRAM utilisation [A14] | Open |
| RISK-019 | Because the datapath encodes each 4-bit group scale as an 8-bit factor of a per-channel scale instead of the release's float scales (EDGELLMM2-AP-NUMERICS), quantised Llama 3.2 accuracy may fall below REQ-NUM-005 and REQ-NUM-006 (97 % and 95 % of BF16 MMLU [A15]) | 2 | 4 | ml-numerics-engineer | Measure MMLU through the golden model on Llama 3.2 3B and 1B in S6; fall back to 16-bit group scales with a wider accumulator through an ECO | Measured MMLU below 61.5 (3B) or 46.8 (1B) [A15] | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init |
| 0.2 | 2026-12-14 | program-manager | S1 refresh: added RISK-007 to RISK-011 (production payback, pilot shuttle and fit, Sky130 terms, DRAM cost, model licences) |
| 0.3 | 2026-12-14 | program-manager | S2 refresh before G1: added RISK-012 to RISK-014 (Hailo software catch-up, runtime gap, vision per dollar); RISK-005 moved to Mitigating |
| 0.4 | 2026-12-14 | program-manager | S3 refresh before G2: added RISK-015 to RISK-017 (node density, DRAM efficiency, 4-bit TOPS comparability); RISK-008 moved to Mitigating with the S3 tile budget |
| 0.5 | 2026-12-16 | program-manager | S4 refresh before G3: RISK-015 and RISK-016 updated with the S4 model; added RISK-018 (hybrid GEMV mode) and RISK-019 (group-scale encoding accuracy) |

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.
- [A2] Year-3 SOM of about 11,600 modules a year, from `docs/product-research/concept/market-sizing.md` version 0.1 (an estimate built on assumed attach rate and ASP).
- [A3] Production break-even of about 399,000 modules, from `docs/product-research/concept/nre-cost-model.md` version 0.2 (estimates, not quotes).
- [A4] Pilot cell area of 0.1449 mm² needing an 8x2 Tiny Tapeout configuration at 84% fill, whose usable area at 60% utilisation is 0.173 mm², from the tile fit in `docs/product-research/concept/nre-cost-model.md`.
- [A5] Trigger price of EUR 300 per tile is the high end of the NRE sensitivity table.
- [A7] Trigger of 6 tokens/s on Llama 3.2 3B: three quarters of the MVP's 8 tokens/s target (WL-01), the point where the performance lead becomes marginal.
- [A8] Software score of 3 against 8 and vision frames per USD 100 of 42.7 against 103.0, from `docs/product-research/competition/scorecard.md` version 0.1.
- [A9] Pilot area budget from `docs/product-research/requirements/ppa-budget.md` version 0.1: 212,268 µm² of leaves against 245,290 µm² available after a 15% margin on the 288,576 µm² 8x2 outline.
- [A10] Production die estimate of 13 mm² from the area tree of `ppa-budget.md`, with Low-confidence logic and SRAM leaves.
- [A11] Decode time tree of `ppa-budget.md`: 103.4 ms allocated of 112.5 ms available, with weight streaming at 75% of 34.1 GB/s.
- [A12] Hailo-10H quotes 40 TOPS INT4 without stating the activation width (`docs/product-research/competition/competitors.md`).
- [A13] S4 sweep RUN-ef4038c86f: DP-02 at 14.03 mm² against the 20 mm² root less its 10 % margin (18 mm²), 250 µm² per MAC (EDGELLMM2-AP-DESIGN-SPACE).
- [A14] S4 KPI run RUN-5ee533ce85: WL-01 decode 9.642 tokens/s at 70 % sustained DRAM efficiency, 20.5 % margin; pessimistic sweep RUN-e1bc2dc09e: 9.077 tokens/s at 65.9 %; 64 % is the efficiency at which the margin falls to 10 % (EDGELLMM2-AP-PERFORMANCE-MODEL).
- [A15] REQ-NUM-005 and REQ-NUM-006 of EDGELLMM2-PR-SRS: MMLU at least 97 % of 63.4 (61.5) for 3B and 95 % of 49.3 (46.8) for 1B.
- [A6] Module unit cost of USD 48 with 4 GB LPDDR4X at about USD 18, and the USD 60 high case, from `docs/product-research/concept/nre-cost-model.md`.

## Sources

- [S1] Tiny Tapeout runs page, read 2026-12-14: TTSKY27a planned with a May 2027 submission deadline. https://www.tinytapeout.com/runs
- [S2] Tiny Tapeout customer FAQ, last updated 2025-09-29, read 2026-12-14: Sky130 pricing is in the calculator; no Sky130 ownership terms stated. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S4] Hailo, Hailo-10H general availability press release, 2025-07-22, read 2026-12-14: over 10 tokens/s on 2B models. https://hailo.ai/?p=26236
- [S5] CNX Software, Raspberry Pi AI HAT+ 2 review, 2026-01-20, read 2026-12-14: Hailo-10H 2.60 tokens/s on Llama3.2 3B. https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/
- [S6] C.-T. Chen et al., "Hybrid systolic array accelerator with optimized dataflow for edge large language model inference", arXiv 2507.09010v1, 2025-07-11, https://arxiv.org/abs/2507.09010 (256 PEs, TSMC 28 nm).
- [S3] Model licences, read 2026-12-14: Llama 3.2 Community License (https://huggingface.co/meta-llama/Llama-3.2-1B); YOLO11 under AGPL-3.0 or an enterprise licence (https://docs.ultralytics.com/models/yolo11/).
