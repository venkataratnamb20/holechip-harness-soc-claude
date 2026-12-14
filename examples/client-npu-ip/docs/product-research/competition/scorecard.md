# Competitor scorecard: client NPU IP (CN-4K, IDEA-01)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-SCORECARD | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: client-npu-ip · Segment: client laptop and desktop SoCs (licensable NPU IP) · Profile: client

## Method

- Products: the three integrated client NPUs with the best public evidence (Intel NPU 4, AMD XDNA 2, Qualcomm Snapdragon X2 Elite), which set the bar a licensee's SoC is judged against, and the five licensable NPU IP lines that compete for the same licences (Arm, Cadence, MIPS, Quadric, Ceva), plus `OURS`, the CN-4K MVP target from the MRD and workload catalogue. Other rows of `competitors.md` are in the brief's Landscape.
- Scores: 0 to 10 per criterion. LLM performance uses `10 × value ÷ best` on the decode-bandwidth basis of `benchmarks.md` [S2]; the other criteria use the rubric anchors in `## Assumptions` [A1], agreed before scoring.
- Weights: the client column of the LLM decoder set with the licensable-IP adjustment, then one change from the MRD [A2]; they sum to 1.00.
- Evidence confidence: each product's weighted total is multiplied by the multiplier of its confidence [A3]. `OURS` is `Low` until an S4 performance model or silicon backs the target.

## Criteria set

LLM decoder set, client column [A2], adapted for licensable IP as the scoring method says: "Integration" becomes "IP deliverables and configurability", and 0.05 moves from "Cost, area and availability" to "Licence terms and openness". From the MRD, 0.05 moves from "Memory system" to "IP deliverables and configurability", because the licensee owns the DRAM system while scaling from one to four cores is a `Must` need (MR-008, MR-010) [A2].

## Scorecard

| Criterion | Weight | COMP-intel-npu-4 | COMP-amd-xdna-2 | COMP-qualcomm-snapdragon-x2-elite | COMP-arm-ethos-u85 | COMP-cadence-neo-npu | COMP-mips-arc-npx6 | COMP-quadric-chimera-qc-perform | COMP-ceva-neupro-m | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) | 0.20 | 7.3 | 5 | 10 | 1 | 3 | 3 | 3 | 3 | 2.6 |
| Energy efficiency (tokens/J) | 0.20 | 5 | 5 | 3 | 5 | 4 | 5 | 3 | 5 | 4 |
| Memory system (bandwidth, capacity, KV cache) | 0.10 | 7 | 7 | 10 | 3 | 8 | 6 | 8 | 5 | 5 |
| Numerics (INT4/INT8/FP8, accuracy retention) | 0.10 | 6 | 7 | 8 | 4 | 9 | 7 | 8 | 5 | 8 |
| Software and model coverage | 0.20 | 10 | 9 | 10 | 5 | 5 | 6 | 6 | 6 | 6 |
| IP deliverables and configurability | 0.10 | 0 | 0 | 0 | 5 | 9 | 10 | 10 | 9 | 7 |
| Cost, area and availability | 0.05 | 10 | 10 | 10 | 5 | 5 | 5 | 7 | 5 | 2 |
| Licence terms and openness | 0.05 | 0 | 0 | 0 | 5 | 5 | 5 | 5 | 5 | 6 |

## Score basis

| Criterion | COMP-intel-npu-4 | COMP-amd-xdna-2 | COMP-qualcomm-snapdragon-x2-elite | COMP-arm-ethos-u85 | COMP-cadence-neo-npu | COMP-mips-arc-npx6 | COMP-quadric-chimera-qc-perform | COMP-ceva-neupro-m | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) | BM-01: 64.9 GB/s ÷ best 88.8 (BM-04) [S2] | Rubric: hybrid result only, BM-07 | BM-04: best, 88.8 GB/s [S2] | Rubric: FPGA demo on a 15M model, BM-08; 4 TOPS peak | Rubric: LLM support claimed, no result | Rubric: transformer support claimed, no result | Rubric: LLM claims and laptop customers, no result | Rubric: generative AI claimed, no result | BM-13: 22.8 GB/s ÷ 88.8 (WL-01) [S2] |
| Energy efficiency (tokens/J) | Rubric: relative claim, 2x NPU 3 per watt [S1] | Rubric: relative claim, 2x XDNA 1 [S1] | Rubric: no efficiency figure found | Rubric: 20% better than U55 and U65 [S1] | Rubric: efficiency claimed, no number | Rubric: up to 30 TOPS/W, no conditions [S1] | Rubric: no efficiency figure found | Rubric: up to 350 TOPS/W, no conditions [S1] | Rubric: WL-07 target of 1 mJ per frame [S3] and MR-002; no TOPS/W target until S3 |
| Memory system (bandwidth, capacity, KV cache) | Rubric: on-package LPDDR5X, scratchpad not published | Rubric: shared LPDDR5X, on-chip SRAM 1.6x XDNA 1 | Rubric: 152 GB/s LPDDR5X-9523 [S1] | Rubric: 29 to 267 KB SRAM, AXI5 [S1] | Rubric: 16 kB to 32 MB UBUF, AXI to 512 bits [S1] | Rubric: L1 and shared L2, sizes not stated | Rubric: user-sized L2, AXI to 1,024 bits [S1] | Rubric: not stated | Rubric: local SRAM sized in S3 (MRD MVP scope), AXI on-chip bus (MR-010) |
| Numerics (INT4/INT8/FP8, accuracy retention) | Rubric: INT8, FP16 | Rubric: INT8, block FP16 | Rubric: INT8 and w4a16 runs (BM-03, BM-04) | Rubric: INT8 weights, INT8 or INT16 activations | Rubric: INT4, INT8, INT16, FP16, BF16 | Rubric: FP16, BF16, MX formats optional | Rubric: INT8, FP16, optional 4-bit weights | Rubric: not stated on the page read | Rubric: INT8, INT4 weights with 8- or 16-bit activations, FP16 (MR-006, WL-01) |
| Software and model coverage | Rubric: OpenVINO and Windows NPU driver in MLPerf Client | Rubric: Ryzen AI Software and Windows NPU driver | Rubric: QNN, ONNX Runtime, Windows NPU driver, AI Hub models | Rubric: TOSA compiler path | Rubric: NeuroWeave SDK | Rubric: MetaWare MX with PyTorch, TensorFlow, ONNX | Rubric: C++-programmable elements; laptop licensees | Rubric: CDNN with TVM and ONNX | Rubric: Windows and Linux drivers and ONNX Runtime provider planned (MR-011) |
| IP deliverables and configurability | Not licensable | Not licensable | Not licensable | Rubric: 128 to 2,048 MACs, up to 4 TOPS [S1] | Rubric: 256 to 32K MACs, up to 80 TOPS [S1] | Rubric: 1K to 96K MACs, 1 to 24 cores [S1] | Rubric: 4 to 108 TOPS cores, clusters to 864 TOPS [S1] | Rubric: 4 to 256 TOPS per core, multi-core [S1] | Rubric: one core 10.24 TOPS, four cores 40.96 TOPS (MR-008) [S3] |
| Cost, area and availability | Rubric: shipping in volume PCs | Rubric: shipping in volume PCs | Rubric: devices from 1H26 | Rubric: available for licence | Rubric: available for licence | Rubric: available for licence | Rubric: licensee laptops ship in 2026 | Rubric: available for licence | Rubric: release planned for 2028 (ideation) [S3] |
| Licence terms and openness | Not licensable | Not licensable | Not licensable | Rubric: licence and royalty, terms not public | Rubric: terms not public | Rubric: terms not public | Rubric: royalty-driven, terms not public | Rubric: terms not public | Rubric: terms aimed at second-tier vendors (MR-016) and published pilot test vectors (WL-13) |

## Evidence confidence

| Product | Confidence | Basis |
| --- | --- | --- |
| COMP-intel-npu-4 | Medium | competitors.md row: Intel conference slide and press deep dive; MLPerf Client result published by Intel |
| COMP-amd-xdna-2 | Low | competitors.md row: third-party reports only |
| COMP-qualcomm-snapdragon-x2-elite | Low | competitors.md row: precision and memory from a third-party report; benchmark rows are Medium |
| COMP-arm-ethos-u85 | Medium | competitors.md row: Arm product page and blog without full conditions |
| COMP-cadence-neo-npu | Low | competitors.md row: unresolved peak (80 or 100 TOPS) [S1] |
| COMP-mips-arc-npx6 | Medium | competitors.md row: vendor page, no precision for the peak |
| COMP-quadric-chimera-qc-perform | Medium | competitors.md row: vendor press release |
| COMP-ceva-neupro-m | Low | competitors.md row: catalogue listing; vendor page not read |
| OURS | Low | targets from MR-003, MR-006, MR-008 and WL-01, WL-07; no performance model or silicon yet |

## Confidence multipliers

Default multipliers of the competitor-scorecard skill [A3]; change a value here and rerun `scorecard.py totals --write`.

| Confidence | Multiplier |
| --- | --- |
| High | 1.00 |
| Medium | 0.85 |
| Low | 0.70 |

## Segment weight profiles

Client weights for this project [A2]; the Edge column is the same set with the skill's edge weights and the same licensable-IP and MRD adjustments, kept as a sensitivity view.

| Criterion | Client weight | Edge weight |
| --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) | 0.20 | 0.20 |
| Energy efficiency (tokens/J) | 0.20 | 0.20 |
| Memory system (bandwidth, capacity, KV cache) | 0.10 | 0.15 |
| Numerics (INT4/INT8/FP8, accuracy retention) | 0.10 | 0.10 |
| Software and model coverage | 0.20 | 0.15 |
| IP deliverables and configurability | 0.10 | 0.15 |
| Cost, area and availability | 0.05 | 0.00 |
| Licence terms and openness | 0.05 | 0.05 |

## MVP comparison

The MRD declares CN-4K as a scaled-down configuration (one core at about a fifth of Intel NPU 4's and AMD XDNA 2's peak TOPS) [S3]. Absolute LLM performance and availability trail on purpose; the fair comparison is per peak TOPS, the closest public proxy for area, since no vendor publishes NPU area [S1].

| Criterion | MVP scaled | Normalised basis |
| --- | --- | --- |
| LLM performance (decode tokens/s, TTFT) | yes | per peak TOPS |
| Cost, area and availability | yes | n/a (release date, not a scale) |
| IP deliverables and configurability | no | absolute |

| KPI | Basis | OURS MVP absolute | OURS MVP normalised | Best competitor | Competitor normalised | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Decode weight-read bandwidth (WL-01 basis) | per peak TOPS | 22.8 GB/s | 2.23 GB/s per TOPS [A4] | COMP-intel-npu-4 (64.9 GB/s, 48 TOPS) | 1.35 GB/s per TOPS [A4] | BM-01, BM-13, [S2] |
| Decode weight-read bandwidth (WL-01 basis) | per peak TOPS | 22.8 GB/s | 2.23 GB/s per TOPS [A4] | COMP-qualcomm-snapdragon-x2-elite (88.8 GB/s, 80 TOPS) | 1.11 GB/s per TOPS [A4] | BM-04, BM-13, [S2] |
| ResNet-50 inferences/s | per peak TOPS | 600 inferences/s (Offline target) | 58.6 per TOPS [A4] | COMP-qualcomm-snapdragon-x2-elite (2,364 inferences/s SingleStream, 80 TOPS) | 29.6 per TOPS [A4] | BM-06, BM-16, [S2] |

The per-TOPS figures favour a small core because decode is memory-bound and our ResNet-50 target is Offline against SingleStream results; they show the MVP is not under-provisioned for its size, not that it is faster [A4].

## Weighted totals

Generated by `scorecard.py totals` from the Scorecard table; do not edit by hand. Raw total is the sum of weight times score; adjusted total is the raw total times the evidence-confidence multiplier of the product's confidence level [A3]; rank follows the adjusted total.

| Rank | Product | Raw total | Confidence | Multiplier | Adjusted total |
| --- | --- | --- | --- | --- | --- |
| 1 | COMP-intel-npu-4 | 6.26 | Medium | 0.85 | 5.32 |
| 2 | COMP-qualcomm-snapdragon-x2-elite | 6.90 | Low | 0.70 | 4.83 |
| 3 | COMP-mips-arc-npx6 | 5.60 | Medium | 0.85 | 4.76 |
| 4 | COMP-quadric-chimera-qc-perform | 5.60 | Medium | 0.85 | 4.76 |
| 5 | COMP-amd-xdna-2 | 5.70 | Low | 0.70 | 3.99 |
| 6 | COMP-cadence-neo-npu | 5.50 | Low | 0.70 | 3.85 |
| 7 | COMP-ceva-neupro-m | 5.20 | Low | 0.70 | 3.64 |
| 8 | OURS | 4.92 | Low | 0.70 | 3.44 |
| 9 | COMP-arm-ethos-u85 | 3.90 | Medium | 0.85 | 3.31 |

### Adjusted totals by segment profile

| Product | Client | Edge |
| --- | --- | --- |
| COMP-intel-npu-4 | 5.32 | 4.77 |
| COMP-qualcomm-snapdragon-x2-elite | 4.83 | 4.48 |
| COMP-mips-arc-npx6 | 4.76 | 4.97 |
| COMP-quadric-chimera-qc-perform | 4.76 | 4.97 |
| COMP-amd-xdna-2 | 3.99 | 3.57 |
| COMP-cadence-neo-npu | 3.85 | 4.09 |
| COMP-ceva-neupro-m | 3.64 | 3.74 |
| OURS | 3.44 | 3.58 |
| COMP-arm-ethos-u85 | 3.31 | 3.23 |

## Sources

- [S1] Project file `docs/product-research/competition/competitors.md`, version 0.1: Competitor table and confidence per product.
- [S2] Project file `docs/product-research/competition/benchmarks.md`, version 0.1: BM-01 to BM-16 on the decode-bandwidth and ResNet-50 bases.
- [S3] Project file `docs/product-research/concept/mrd.md`, version 0.1: market requirements MR-001 to MR-017 and the MVP scope.

## Assumptions

- [A1] Rubric anchors agreed before scoring (0 to 10). LLM performance without a comparable result: 0 = no LLM support, 1 = demo on a tiny model only, 3 = LLM support claimed without a result, 5 = results only in a hybrid mode with other engines. Energy efficiency: 0 = nothing published, 3 = no figure found in the sources read, 4 = efficiency claimed without numbers or only a target, 5 = relative or unconditioned vendor figure, 10 = measured tokens/J or TOPS/W at stated conditions. Memory system: 3 = under 1 MB SRAM and narrow buses, 5 = configurable but not yet specified or not stated, 7 = shared LPDDR5X with on-chip SRAM, 8 = SRAM configurable to tens of MB with wide AXI, 10 = the highest stated system bandwidth among the products. Numerics: 4 = INT8 weights only, 5 = not stated, 6 = INT8 and FP16, 7 = INT8 and a block or microscaling float, 8 = INT8, 4-bit weights and a 16-bit format, 9 = INT4, INT8, INT16, FP16 and BF16. Software: 5 = vendor compiler with ONNX or TOSA import, 6 = vendor SDK with several framework imports or a planned Windows and Linux stack, 9 = Windows NPU driver listed by MLPerf Client plus vendor runtime, 10 = that plus a public model zoo or OpenVINO-class open runtime. IP deliverables: 0 = not licensable, 5 = licensable up to 4 TOPS, 7 = licensable from basic AI PC to 40+ TOPS, 9 = licensable to 80 TOPS or more per core, 10 = licensable to hundreds of TOPS with multi-core clusters. Availability: 2 = planned release, 5 = available for licence with no client product found, 7 = licensee client products shipping this year, 10 = shipping in volume PCs. Licence terms: 0 = not licensable, 5 = licence and royalty with terms not public, 6 = terms aimed at the segment's second-tier vendors with published test vectors, 10 = open-source and royalty-free.
- [A2] Criteria set and weights: the competitor-scorecard skill's configurable defaults for the LLM decoder set, client column (performance 0.20, efficiency 0.20, memory 0.15, numerics 0.10, software 0.20, integration 0.05, cost 0.10), with the skill's licensable-IP rule (integration becomes IP deliverables; 0.05 from cost to licence terms) and one MRD-driven change (0.05 from memory to IP deliverables, set before scoring). The edge column applies the same rules to the skill's edge weights. Not an industry standard.
- [A3] Evidence-confidence multipliers High 1.00, Medium 0.85, Low 0.70 are the skill's configurable default, not an industry standard.
- [A4] Per-TOPS normalisation: 22.8 ÷ 10.24 = 2.23; 64.9 ÷ 48 = 1.35; 88.8 ÷ 80 = 1.11 GB/s per TOPS; 600 ÷ 10.24 = 58.6 and 2,364 ÷ 80 = 29.6 inferences/s per TOPS, with peaks from `competitors.md` and the MVP's 10.24 TOPS from the MRD. Peak TOPS stands in for area because no NPU area is published.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: eight competitors and OURS on the client LLM decoder set adapted for licensable IP; MVP comparison per peak TOPS |
| 1.0 | 2026-12-14 | example product owner | Approved for G1 (auto) |
