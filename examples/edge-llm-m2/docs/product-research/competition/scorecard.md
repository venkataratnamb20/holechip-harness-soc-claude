# Competitor scorecard: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-SCORECARD | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: edge-llm-m2 · Segment: M.2 AI accelerator modules for industrial PCs, edge boxes and PCs · Profile: edge

## Method

- Products: every `COMP-` ID in `competitors.md` (seven M.2-module products) plus `OURS`, the MVP target from the MRD and workload catalogue [S1].
- Scores: 0 to 10 per criterion. Quantitative criteria use `10 × value ÷ best` (or `10 × best ÷ value` when lower is better) on the Normalized column of `benchmarks.md` [S2]; qualitative criteria use the rubric anchors in [A1]. Rules for missing data are in [A4].
- Weights: the edge column of the LLM decoder set, adjusted for the product's two workload classes (see `## Criteria set`) [A2]; they sum to 1.00.
- Evidence confidence: each product's weighted total is multiplied by the multiplier for its confidence [A3]. `OURS` is `Low` until a performance model or silicon backs the targets.

## Criteria set

LLM decoder set, edge column, with two changes recorded in [A2]: a "Vision throughput" criterion (0.10) for the camera-analytics needs MR-004 and MR-008, taken from Energy efficiency (0.05) and Memory system (0.05); and "Cost" raised from 0.05 to 0.10 for MR-011, taken from Numerics (0.05).

## Scorecard

| Criterion | Weight | COMP-hailo-10h | COMP-hailo-8 | COMP-axelera-ai-metis | COMP-deepx-dx-m1 | COMP-nxp-ara240 | COMP-edgecortix-sakura-ii | COMP-memryx-mx3 | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LLM performance (decode tokens/s on the 3B basis) | 0.20 | 1.3 | 0 | 3 | 2 | 10 | 3 | 0 | 4.0 |
| Vision throughput (YOLO11m-eq frames/s) | 0.10 | 3 | 3 | 10 | 5.7 | 1.5 | 3 | 3 | 1.8 |
| Energy efficiency (tokens/J and frames/s per W) | 0.15 | 3.2 | 1.5 | 5.9 | 6.0 | 6.0 | 3.0 | 1.5 | 6.5 |
| Memory system (bandwidth, capacity) | 0.15 | 5.0 | 0 | 10 | 2.5 | 10 | 10 | 0 | 3.8 |
| Numerics (INT4/INT8, accuracy retention) | 0.05 | 7 | 5 | 4 | 6 | 4 | 7 | 8 | 8 |
| Software and model coverage | 0.15 | 8 | 8 | 6 | 6 | 6 | 5 | 5 | 3 |
| Integration (host interface, form factor, host OS) | 0.10 | 9 | 10 | 7 | 8 | 8 | 5 | 7 | 6 |
| Cost (module price) | 0.10 | 9.0 | 5 | 4.4 | 6.5 | 5 | 4.7 | 7.9 | 10 |

## Score basis

| Criterion | COMP-hailo-10h | COMP-hailo-8 | COMP-axelera-ai-metis | COMP-deepx-dx-m1 | COMP-nxp-ara240 | COMP-edgecortix-sakura-ii | COMP-memryx-mx3 | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LLM performance | BM-01: 2.60 ÷ 20.1 | No DRAM, cannot hold a 3B model [A4] | M.2 Max markets LLMs, no rate [A4] | 4 GB holds 3B, no LLM support stated [A4] | BM-08: best, 20.1 | Markets LLMs, no rate [A4] | No DRAM [A4] | BM-15, WL-01: 8 ÷ 20.1 |
| Vision throughput | No frame rate [A4] | No frame rate [A4] | BM-13: best, 272.3 | BM-11: 154.8 ÷ 272.3 | BM-10: 40.0 ÷ 272.3 | No frame rate [A4] | No frame rate [A4] | BM-18, WL-11: 50 ÷ 272.3 |
| Energy efficiency | LLM 3.4 (2.60 tokens/s ÷ 2.5 W typical = 1.04 ÷ 3.1), vision 3 [A4][A5] | LLM 0, vision 3 [A4] | LLM 3, vision 8.8 (BM-14: 27.2 ÷ 31.0) [A4] | LLM 2, vision 10 (BM-12) [A4] | LLM 10 (BM-09), vision 2.0 (40.0 ÷ 6.5 W ÷ 31.0) | LLM 3, vision 3 [A4] | LLM 0, vision 3 [A4] | LLM 8.1 (BM-17: 2.5 ÷ 3.1), vision 4.8 (BM-19: 15 ÷ 31.0) |
| Memory system | 8 GB ÷ 16; bandwidth n/a | No DRAM | M.2 Max 16 GB; bandwidth n/a | 4 GB ÷ 16; bandwidth n/a | 16 GB; bandwidth n/a | 16 GB and 68 GB/s, best on both | No DRAM | 4 GB ÷ 16 = 2.5 and 34.1 ÷ 68 = 5.0, averaged (MR-005) |
| Numerics | INT4 and INT8, no accuracy data | INT8 | Precision not stated | INT8, accuracy within about 0.5 mAP of FP32 (IQ8) | Precision not stated | INT8 and BF16 | INT4, INT8, INT16 weights and BF16 | INT4 group-wise and INT8 with the WL-03 and WL-06 accuracy targets |
| Software | Five frameworks, three host OSes | Same SDK as Hailo-10H | Voyager SDK | Five frameworks, Windows and Ubuntu | Three frameworks, Linux | Not read | TensorFlow, ONNX | New compiler and runtime, Linux only (MR-007, MR-010) |
| Integration | 2242 and 2280, x86 and Arm, three OSes | Key M, B+M and A+E | 2280, 5.6 mm connector height | 2280, x1 compatible, x86 and Arm | PCIe Gen4 x4 and USB | 2280, 10 W with a 25 mm fan sink | 2280, passive heatsink | 2280, PCIe Gen3 x4, Linux on x86-64 and Arm64 (MR-006, MR-007) |
| Cost | USD 117 ÷ 130 (HAT price) | No price [A4] | USD 117 ÷ 264 (EUR 229.95 × 1.15) | USD 117 ÷ 180 | No price [A4] | USD 117 ÷ 249 (8 GB) | USD 117 ÷ 149 | Best: USD 117 list-equivalent [A6] (MR-011) |

## Evidence confidence

| Product | Confidence | Basis |
| --- | --- | --- |
| COMP-hailo-10h | Medium | competitors.md row from vendor pages; its LLM rate is a Low third-party measurement (BM-01) |
| COMP-hailo-8 | Medium | competitors.md row from vendor pages |
| COMP-axelera-ai-metis | Medium | competitors.md row from the datasheet; vision rates are vendor claims (BM-13) |
| COMP-deepx-dx-m1 | Medium | competitors.md row from distributor and vendor pages; vision rates from the vendor brochure (BM-11) |
| COMP-nxp-ara240 | Medium | competitors.md row from the fact sheet; the LLM claim fails the 64-bit sanity check (BM-08), which the Medium level does not fully discount |
| COMP-edgecortix-sakura-ii | Medium | competitors.md row from the vendor page |
| COMP-memryx-mx3 | Low | competitors.md row from a press report |
| OURS | Low | targets from MR-001, MR-004, MR-011 and WL-01, WL-10, WL-11; no performance model or silicon yet |

## Confidence multipliers

Default multipliers of the competitor-scorecard skill [A3]; change a value here and rerun `scorecard.py totals --write`.

| Confidence | Multiplier |
| --- | --- |
| High | 1.00 |
| Medium | 0.85 |
| Low | 0.70 |

## Segment weight profiles

The project profile is `edge`; the Edge column is this file's weights [A2]. No other profile column is filled.

| Criterion | Edge weight |
| --- | --- |
| LLM performance (decode tokens/s on the 3B basis) | 0.20 |
| Vision throughput (YOLO11m-eq frames/s) | 0.10 |
| Energy efficiency (tokens/J and frames/s per W) | 0.15 |
| Memory system (bandwidth, capacity) | 0.15 |
| Numerics (INT4/INT8, accuracy retention) | 0.05 |
| Software and model coverage | 0.15 |
| Integration (host interface, form factor, host OS) | 0.10 |
| Cost (module price) | 0.10 |

## MVP comparison

The MRD declares an MVP scale: half the Hailo-10H compute, 4 GB of memory and a narrower host-software scope. The criteria below are scaled on purpose, so they are also compared on a normalised basis.

| Criterion | MVP scaled | Normalised basis |
| --- | --- | --- |
| LLM performance (decode tokens/s on the 3B basis) | yes | per W and per dollar |
| Vision throughput (YOLO11m-eq frames/s) | yes | per W and per dollar |
| Memory system (bandwidth, capacity) | yes | per dollar |
| Software and model coverage | yes | n/a (Linux-only scope of the MVP) |
| Cost (module price) | no | absolute |

Normalised values come from `benchmarks.md` through `normalize.py derive --watts` or `--price-usd`:

| KPI | Basis | OURS MVP absolute | OURS MVP normalised | Best competitor | Competitor normalised | Source |
| --- | --- | --- | --- | --- | --- | --- |
| 3B-eq decode tokens/s | per W | 8 (BM-15) | 2.5 tokens/J (BM-17) | COMP-nxp-ara240 | 3.1 (BM-09) | BM-09, BM-17, [A5] |
| 3B-eq decode tokens/s | per USD 100 of list-equivalent price | 8 (BM-15) | 6.8 [A6] | COMP-hailo-10h | 2.0 [A6] | BM-01, BM-15, [A6] |
| YOLO11m-eq frames/s | per W | 50 (BM-18) | 15 (BM-19) | COMP-deepx-dx-m1 | 31.0 (BM-12) | BM-12, BM-19 |
| YOLO11m-eq frames/s | per USD 100 of list-equivalent price | 50 (BM-18) | 42.7 [A6] | COMP-axelera-ai-metis | 103.0 [A6] | BM-13, BM-18, [A6] |
| Memory capacity | GB per USD 100 | 4 GB | 3.4 [A6] | COMP-edgecortix-sakura-ii | 3.2 (8 GB at USD 249) [A6] | [S1], [A6] |

## Weighted totals

Generated by `scorecard.py totals` from the Scorecard table; do not edit by hand. Raw total is the sum of weight times score; adjusted total is the raw total times the evidence-confidence multiplier of the product's confidence level [A3]; rank follows the adjusted total.

| Rank | Product | Raw total | Confidence | Multiplier | Adjusted total |
| --- | --- | --- | --- | --- | --- |
| 1 | COMP-nxp-ara240 | 6.95 | Medium | 0.85 | 5.91 |
| 2 | COMP-axelera-ai-metis | 6.23 | Medium | 0.85 | 5.29 |
| 3 | COMP-hailo-10h | 5.14 | Medium | 0.85 | 4.37 |
| 4 | COMP-edgecortix-sakura-ii | 4.92 | Medium | 0.85 | 4.18 |
| 5 | COMP-deepx-dx-m1 | 4.89 | Medium | 0.85 | 4.16 |
| 6 | OURS | 4.97 | Low | 0.70 | 3.48 |
| 7 | COMP-hailo-8 | 3.48 | Medium | 0.85 | 2.95 |
| 8 | COMP-memryx-mx3 | 3.17 | Low | 0.70 | 2.22 |

### Adjusted totals by segment profile

| Product | Edge |
| --- | --- |
| COMP-nxp-ara240 | 5.91 |
| COMP-axelera-ai-metis | 5.29 |
| COMP-hailo-10h | 4.37 |
| COMP-edgecortix-sakura-ii | 4.18 |
| COMP-deepx-dx-m1 | 4.16 |
| OURS | 3.48 |
| COMP-hailo-8 | 2.95 |
| COMP-memryx-mx3 | 2.22 |

## Sources

- [S1] `docs/product-research/competition/competitors.md` version 0.1 (Competitor table, prices seen, confidence per product)
- [S2] `docs/product-research/competition/benchmarks.md` version 0.1 (Normalized results BM-01 to BM-19)
- [S3] `docs/product-research/concept/mrd.md` version 0.1 and `docs/product-research/concept/workload-catalogue.md` version 0.1 (the MR- and WL- targets behind OURS)

## Assumptions

- [A1] Rubric anchors for qualitative criteria, agreed before scoring. Software: 0 = no public toolchain, 5 = vendor compiler with ONNX import and a runtime, 10 = upstream support in the main open runtimes (llama.cpp, ONNX Runtime) and a model zoo. Integration: 0 = custom interface only, 5 = standard interface with a vendor driver for one OS, 10 = standard interface and several M.2 key or length options with drivers for every target OS. Numerics: 4 = precision not stated, 5 = INT8, 6 = INT8 with published accuracy retention, 7 = INT4 or BF16 beside INT8 without accuracy data, 8 = several low-bit formats or INT4 with an accuracy target backed by published retention data.
- [A2] Criteria set: the competitor-scorecard skill's LLM decoder set, edge column (0.20, 0.20, 0.20, 0.10, 0.15, 0.10, 0.05), a configurable default, not an industry standard. Changes for this product: Vision throughput added at 0.10 (MR-004, MR-008), taken 0.05 from Energy efficiency and 0.05 from Memory system; Cost raised to 0.10 (MR-011, the price differentiator), taken from Numerics (0.10 to 0.05).
- [A3] Evidence-confidence multipliers High 1.00, Medium 0.85, Low 0.70 are the skill's configurable default, not an industry standard.
- [A4] Rules for missing data: a product without external DRAM scores 0 on LLM performance and on the LLM half of Energy efficiency (it cannot hold a 3B model); a DRAM-carrying product that markets LLMs but publishes no rate scores 3; a DRAM-carrying product that does not claim LLM support scores 2; a product with no published frame rate scores 3 on Vision throughput and on the vision half of Energy efficiency; a product with no published price scores 5 on Cost.
- [A5] Energy efficiency is the mean of an LLM half (3B-eq tokens/J ÷ best 3.1) and a vision half (YOLO11m-eq frames/s per W ÷ best 31.0), each scaled to 10. Hailo-10H's LLM half divides the measured 2.60 tokens/s by the 2.5 W typical module power, which was not measured during the run.
- [A6] OURS list-equivalent price = the USD 90 volume ASP of the market sizing × 1.3 for a distributor margin = USD 117, so it compares with the single-unit prices of the competitors; the Hailo-10H price is the Raspberry Pi AI HAT+ 2 (8 GB), not the M.2 module; the Metis price is converted at EUR 1 = USD 1.15. Per-USD-100 values: OURS 8 ÷ 1.17 = 6.8 tokens/s and 50 ÷ 1.17 = 42.7 frames/s; Hailo-10H 2.60 ÷ 1.30 = 2.0; Metis 272.3 ÷ 2.644 = 103.0; capacity 4 ÷ 1.17 = 3.4 GB and 8 ÷ 2.49 = 3.2 GB.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: eight criteria, seven competitors and OURS, MVP comparison |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
