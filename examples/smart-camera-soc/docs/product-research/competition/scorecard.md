# Competitor scorecard: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-SCORECARD | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: smart-camera-soc · Segment: consumer cameras and video doorbells (primary), entry professional and retail cameras · Profile: edge

## Method

- Products: the eight `COMP-` IDs from `competitors.md` that sell single-sensor AI camera SoCs into the MRD segments, plus `OURS` (the SCS-1 targets in the MRD and workload catalogue). COMP-amlogic-c305x is left out of the table: its row rests on one third-party report with no precision, power or price [S1].
- Scores: 0 to 10 per criterion. Quantitative criteria use `scorecard.py score` (10 x value ÷ best, or 10 x best ÷ value when lower is better) on one basis per criterion; qualitative criteria use the rubric anchors in `## Assumptions` [A1].
- Weights: the vision/CNN criteria set adapted to a camera SoC, edge profile [A2]; they sum to 1.00.
- Evidence confidence: each product's weighted total is multiplied by the multiplier of its confidence [A3]. `OURS` is `Low` until an S4 performance model or silicon backs the targets.

## Criteria set

Vision/CNN set of the competitor-scorecard skill, adapted for a camera SoC [A2]: the latency criterion is folded into AI throughput (both come from the same batch-1 frame rate); "Energy efficiency (inferences/s/W)" becomes whole-SoC power, because no competitor publishes an NPU-only power; an "Image and video pipeline" criterion is added for the ISP and encoder that the MRD's Must needs MR-003 and MR-005 name; "Cost, area and availability" also scores supply-chain eligibility (MR-008, MR-010).

## Scorecard

| Criterion | Weight | COMP-ambarella-cv25s | COMP-ambarella-cv72s | COMP-rockchip-rv1106g2 | COMP-rockchip-rv1106g3 | COMP-rockchip-rv1126b | COMP-texas-instruments-am62a3 | COMP-allwinner-v861 | COMP-hailo-15l | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Vision AI throughput (YOLO11n frames/s) | 0.15 | 1 | 5 | 0.8 | 1.6 | 5 | 1.6 | 1.6 | 10 | 1.4 |
| Image and video pipeline (encode pixel rate) | 0.15 | 5 | 10 | 3.2 | 2.5 | 7.2 | 4.8 | 4.2 | 5 | 2.5 |
| Whole-SoC power | 0.15 | 5 | 3.3 | 5 | 5 | 5 | 5 | 5 | 3.3 | 10 |
| Memory system (DRAM integration and bandwidth) | 0.10 | 7 | 9 | 5 | 6 | 8 | 8 | 5 | 7 | 6 |
| Numerics (formats, accuracy retention) | 0.05 | 4 | 4 | 8 | 8 | 9 | 5 | 5 | 7 | 6 |
| Software and operator coverage | 0.15 | 5 | 5 | 6 | 6 | 7 | 4 | 2 | 7 | 3 |
| Integration (package, interfaces, board cost) | 0.10 | 6 | 5 | 9 | 9 | 6 | 5 | 8 | 4 | 7 |
| Cost and supply eligibility | 0.15 | 6 | 5 | 6 | 6 | 5 | 7 | 5 | 5 | 8 |

## Score basis

| Criterion | COMP-ambarella-cv25s | COMP-ambarella-cv72s | COMP-rockchip-rv1106g2 | COMP-rockchip-rv1106g3 | COMP-rockchip-rv1126b | COMP-texas-instruments-am62a3 | COMP-allwinner-v861 | COMP-hailo-15l | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Vision AI throughput | no TOPS, no result; rubric [A4] | "6x" predecessor, no TOPS; rubric [A4] | 0.5 TOPS x 22.7 frames/s per TOPS = 11.3 frames/s, estimate [A5] | 1.0 TOPS estimate, 22.7 frames/s [A5] | BM-05, 73.7 frames/s | 1 TOPS estimate, 22.7 frames/s [A5] | 1 TOPS estimate, 22.7 frames/s [A5] | BM-01, 146 frames/s (best) | WL-01 target 20 frames/s, BM-10 |
| Image and video pipeline | 4KP30, 248.8 MPixel/s [A6] | 4KP60, 497.7 MPixel/s (best) [A6] | 5MP@30, 159.3 MPixel/s [A6] | 8MP@15, 124.4 MPixel/s [A6] | 12M@30, 360 MPixel/s [A6] | encoder up to 240 MPixel/s [A6] | 4K@25, 207.4 MPixel/s [A6] | 4K30 ISP, 248.8 MPixel/s [A6] | WL-10 4MP@30, 122.6 MPixel/s [A6] |
| Whole-SoC power | no figure; neutral 5 [A7] | <3 W, BM-09 | no figure; neutral 5 [A7] | no figure; neutral 5 [A7] | no figure; neutral 5 [A7] | 2 W typical, BM-08 | no figure; neutral 5 [A7] | <3 W, BM-03 | WL-12 target 1.0 W (best), BM-12 |
| Memory system | external 32-bit LPDDR4 [A8] | external 32-bit LPDDR5/5x [A8] | 1 Gb in package, 16-bit [A8] | 2 Gb in package, 16-bit [A8] | external 32-bit LPDDR4X [A8] | external 32-bit LPDDR4 with ECC [A8] | 128 MB in package [A8] | external, at least 1 GB [A8] | MR-007, 2 Gb in package, 16-bit [A8] |
| Numerics | not stated [A9] | not stated [A9] | INT4, INT8, INT16 [A9] | INT4, INT8, INT16 [A9] | INT4, INT8, INT16, FP16 [A9] | 8-bit [A9] | INT8 [A9] | 97.4% retention, BM-02 [A9] | WL-02, INT8 and INT16 at 97% [A9] |
| Software | CVflow toolkit, vendor access [A10] | CVflow toolkit [A10] | RKNN, model zoo lists RV1106 [A10] | RKNN, model zoo lists RV1106 [A10] | RKNN, model zoo with frame rates [A10] | toolchain not read [A10] | datasheet not public [A10] | Dataflow Compiler, model zoo with frame rates, Yocto [A10] | MR-011; no toolchain exists yet [A10] |
| Integration | external DRAM, GbE, HDMI, 361-ball BGA [A11] | external DRAM [A11] | DRAM, Ethernet PHY and audio codec in a QFN128 [A11] | same as RV1106G2 [A11] | external DRAM, GbE with FEPHY, USB 3.0 [A11] | external DRAM, 484-ball, Ethernet switch [A11] | DRAM in a 9 x 9 mm SiP, no Ethernet PHY [A11] | external DRAM, interfaces not stated [A11] | MR-007, MR-015: DRAM in package, RMII without PHY [A11] |
| Cost and supply eligibility | US vendor, no price [A12] | US vendor, premium tier, no price [A12] | Chinese vendor, retail price only [A12] | Chinese vendor, USD 19.534 single unit [A12] | Chinese vendor, no price [A12] | US vendor, USD 12 at 1,000 units [A12] | Chinese vendor, no price [A12] | Israeli vendor, no price [A12] | MR-008, MR-010: blended ASP USD 9.24 target, documented supply chain [A12] |

## Evidence confidence

| Product | Confidence | Basis |
| --- | --- | --- |
| COMP-ambarella-cv25s | Medium | competitors.md row: vendor product brief without performance figures |
| COMP-ambarella-cv72s | Medium | competitors.md row: vendor press release |
| COMP-rockchip-rv1106g2 | Medium | competitors.md row: datasheet without TOPS conditions; no benchmark |
| COMP-rockchip-rv1106g3 | Medium | competitors.md row: datasheet without TOPS conditions; no benchmark |
| COMP-rockchip-rv1126b | Medium | competitors.md row and BM-05 (vendor model zoo) |
| COMP-texas-instruments-am62a3 | Medium | competitors.md row; BM-08 is Low |
| COMP-allwinner-v861 | Low | competitors.md row: third-party report only |
| COMP-hailo-15l | Medium | competitors.md row and BM-01, BM-02 (vendor model zoo) |
| OURS | Low | targets from MR- and WL- rows; no performance model or silicon yet |

## Confidence multipliers

Default multipliers of the competitor-scorecard skill [A3]; change a value here and rerun `scorecard.py totals --write`.

| Confidence | Multiplier |
| --- | --- |
| High | 1.00 |
| Medium | 0.85 |
| Low | 0.70 |

## Segment weight profiles

The project profile is `edge`; only its column is used [A2].

| Criterion | Edge weight |
| --- | --- |
| Vision AI throughput (YOLO11n frames/s) | 0.15 |
| Image and video pipeline (encode pixel rate) | 0.15 |
| Whole-SoC power | 0.15 |
| Memory system (DRAM integration and bandwidth) | 0.10 |
| Numerics (formats, accuracy retention) | 0.05 |
| Software and operator coverage | 0.15 |
| Integration (package, interfaces, board cost) | 0.10 |
| Cost and supply eligibility | 0.15 |

## MVP comparison

The MRD declares an MVP scale: one 4MP sensor and two streams instead of 4K and up to eight streams, 1.0 TOPS, and an older node [S3]. The criteria below are scaled on purpose and are also compared on a normalised basis.

| Criterion | MVP scaled | Normalised basis |
| --- | --- | --- |
| Vision AI throughput (YOLO11n frames/s) | yes | per stated peak TOPS |
| Image and video pipeline (encode pixel rate) | yes | per W of whole-SoC power |
| Memory system (DRAM integration and bandwidth) | yes | absolute (bus width kept at the RV1106G3 level) |

| KPI | Basis | OURS MVP absolute | OURS MVP normalised | Best competitor | Competitor normalised | Source |
| --- | --- | --- | --- | --- | --- | --- |
| YOLO11n frames/s | per stated peak TOPS | 20 frames/s [A13] | 20 frames/s per TOPS [A13] | COMP-rockchip-rv1126b | 24.6 frames/s per TOPS (sparse TOPS) [A13] | BM-05, BM-10 |
| YOLO11n frames/s | per stated peak TOPS | 20 frames/s [A13] | 20 frames/s per TOPS [A13] | COMP-hailo-15l | 20.9 frames/s per TOPS [A13] | BM-01, BM-10 |
| Encode pixel rate | per W | 122.6 MPixel/s [A6] | 122.6 MPixel/s per W [A14] | COMP-ambarella-cv72s | more than 165.9 MPixel/s per W [A14] | BM-09, WL-10, WL-12 |
| Encode pixel rate | per W | 122.6 MPixel/s [A6] | 122.6 MPixel/s per W [A14] | COMP-texas-instruments-am62a3 | 120 MPixel/s per W [A14] | BM-08, WL-10, WL-12 |

## Weighted totals

Generated by `scorecard.py totals` from the Scorecard table; do not edit by hand. Raw total is the sum of weight times score; adjusted total is the raw total times the evidence-confidence multiplier of the product's confidence level [A3]; rank follows the adjusted total.

| Rank | Product | Raw total | Confidence | Multiplier | Adjusted total |
| --- | --- | --- | --- | --- | --- |
| 1 | COMP-rockchip-rv1126b | 6.23 | Medium | 0.85 | 5.30 |
| 2 | COMP-hailo-15l | 6.00 | Medium | 0.85 | 5.10 |
| 3 | COMP-ambarella-cv72s | 5.84 | Medium | 0.85 | 4.97 |
| 4 | COMP-rockchip-rv1106g3 | 5.06 | Medium | 0.85 | 4.31 |
| 5 | COMP-rockchip-rv1106g2 | 4.95 | Medium | 0.85 | 4.21 |
| 6 | COMP-texas-instruments-am62a3 | 4.91 | Medium | 0.85 | 4.17 |
| 7 | COMP-ambarella-cv25s | 4.80 | Medium | 0.85 | 4.08 |
| 8 | OURS | 5.33 | Low | 0.70 | 3.73 |
| 9 | COMP-allwinner-v861 | 4.22 | Low | 0.70 | 2.95 |

### Adjusted totals by segment profile

| Product | Edge |
| --- | --- |
| COMP-rockchip-rv1126b | 5.30 |
| COMP-hailo-15l | 5.10 |
| COMP-ambarella-cv72s | 4.97 |
| COMP-rockchip-rv1106g3 | 4.31 |
| COMP-rockchip-rv1106g2 | 4.21 |
| COMP-texas-instruments-am62a3 | 4.17 |
| COMP-ambarella-cv25s | 4.08 |
| OURS | 3.73 |
| COMP-allwinner-v861 | 2.95 |

## Sources

- [S1] Project file `docs/product-research/competition/competitors.md`, version 0.1: competitor rows, confidence, camera pipeline facts.
- [S2] Project file `docs/product-research/competition/benchmarks.md`, version 0.1: BM-01 to BM-12.
- [S3] Project file `docs/product-research/concept/mrd.md`, version 0.1: MR-001 to MR-020 and their priorities.

## Assumptions

- [A1] Qualitative criteria use the anchors in [A4] and [A7] to [A12], agreed before scoring; quantitative criteria use `scorecard.py score`.
- [A2] Criteria set and weights: the competitor-scorecard skill's vision/CNN set (edge column: throughput 0.20, efficiency 0.20, latency 0.10, memory 0.15, numerics 0.10, software 0.15, integration 0.05, cost 0.05) is a configurable default, not an industry standard. Changes from the MRD before scoring: latency merged into throughput (0.20 + 0.10 → 0.15, the rest released); 0.15 to a new image and video pipeline criterion (Must needs MR-003, MR-005); efficiency replaced by whole-SoC power at 0.15 (MR-006); memory 0.15 → 0.10 and numerics 0.10 → 0.05 (no Must need rests on them); integration 0.05 → 0.10 (MR-007, MR-015); cost and supply eligibility 0.05 → 0.15 (Must needs MR-008, MR-010). Weights sum to 1.00.
- [A3] Evidence-confidence multipliers High 1.00, Medium 0.85, Low 0.70 are the skill's configurable default, not an industry standard.
- [A4] Throughput rubric for products without a published TOPS or result: 1 = no figure (Ambarella CV25S, a 2019 design [S1]); 5 = no figure but a stated multiple of a mainstream predecessor (CV72S, "6x" [S1]). These are judgements, not measurements.
- [A5] Estimated frame rate for products with a stated peak TOPS but no result: the mean of the two measured YOLO11n results per stated peak TOPS, (20.9 + 24.6) ÷ 2 = 22.7 frames/s per TOPS [S2], times the product's TOPS; score = 10 x estimate ÷ 146 (BM-01). OURS uses its WL-01 target: 10 x 20 ÷ 146 = 1.4.
- [A6] Encode pixel rate = width x height x frames/s at the highest stated encode mode [S1]: 3840 x 2160 x 60 = 497.7 MPixel/s (best); 3840 x 2160 x 30 = 248.8; 3072 x 1728 x 30 = 159.3; 3840 x 2160 x 15 = 124.4; 12 MPixel x 30 = 360; AM62A3 encoder clocking option up to 240 MPixel/s; 3840 x 2160 x 25 = 207.4; Hailo-15L uses its 4K30 ISP figure (no encoder figure stated); OURS 2688 x 1520 x 30 = 122.6. Score = 10 x value ÷ 497.7.
- [A7] Power rubric: a published whole-SoC figure scores 10 x best ÷ value (OURS 1.0 W target is the lowest; AM62A 2 W → 5; less than 3 W → 3.3); a product with no published figure scores a neutral 5, neither rewarded nor punished. The OURS lead therefore rests on its target and on competitors not publishing.
- [A8] Memory rubric: 9 = external 32-bit LPDDR5-class; 8 = external 32-bit LPDDR4/4X; 7 = external DRAM of unstated type or 32-bit DDR4-class; 6 = 2 Gb in the package; 5 = 1 Gb (128 MB) in the package.
- [A9] Numerics rubric: 9 = INT4, INT8, INT16 and FP16; 8 = INT4, INT8 and INT16; 7 = formats not stated but published accuracy retention of at least 97%; 6 = INT8 and INT16 with a 97% retention target; 5 = 8-bit only; 4 = not stated.
- [A10] Software rubric (from the skill's anchors): 0 = no public toolchain; 5 = vendor compiler and runtime; 7 = vendor compiler plus a public model zoo with published frame rates for this chip; 10 = upstream support in the main open runtimes. 6 = vendor toolchain whose public zoo lists the chip without results; 4 = toolchain not read in this run; 2 = no public datasheet or toolchain; OURS 3 = a planned ONNX toolchain that does not exist yet.
- [A11] Integration rubric: 9 = DRAM, Ethernet PHY and audio codec in a small package; 8 = DRAM in a small package without the PHY; 7 = DRAM in package, standard interfaces, no PHY or analog audio; 6 = external DRAM with a broad interface set; 5 = external DRAM in a large ball-grid package; 4 = interfaces not stated.
- [A12] Cost and supply-eligibility rubric: price evidence and fit for Section 889-sensitive buyers [S3]: 8 = target price below the USD 12 reference with a documented non-covered supply chain (OURS, a target); 7 = published USD 12 at 1,000 units from a US vendor; 6 = US vendor without price, or a low-cost Chinese vendor with a retail price only; 5 = no price and a premium or unproven position.
- [A13] Frames/s per stated peak TOPS: 73.7 ÷ 3.0 = 24.6 (RV1126B, sparse TOPS), 146 ÷ 7 = 20.9 (Hailo-15L), 20 ÷ 1.0 = 20 (OURS target) [S2].
- [A14] Encode pixel rate per W: OURS 122.6 ÷ 1.0 W target; CV72S 497.7 ÷ <3 W, so more than 165.9; AM62A3 240 ÷ 2 W = 120 [S2]. The competitor figures pair a maximum encode mode with a whole-chip power claim, so they are indicative.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: camera SoC criteria set, eight competitors and OURS scored, MVP comparison |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G1 (auto) |
