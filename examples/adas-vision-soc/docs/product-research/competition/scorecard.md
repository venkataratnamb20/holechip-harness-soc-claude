# Competitor scorecard: AVS-1 automotive front-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-SCORECARD | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: adas-vision-soc · Segment: light-vehicle front-camera ADAS SoC (MRD) · Profile: edge (automotive on)

## Method

- Products: the `COMP-` IDs from `competitors.md` that sell into front-camera ADAS today (EyeQ6 High, CV22FS, CV3-AD685 and Journey 2 are in the brief's landscape only: premium, duplicate or unscored parts), plus `OURS`, the AVS-1 target from the MRD and workload catalogue.
- Scores: 0–10 per criterion. Quantitative criteria use `10 × value ÷ best` on the same basis (`scorecard.py score`); a product without a stated value scores from the rubric in `## Assumptions` [A1].
- Weights: the automotive ADAS criteria set of the competitor-scorecard skill, edge column, with 0.05 moved from camera inputs to cost before scoring [A2]; they sum to 1.00.
- Evidence confidence: each product's total is multiplied by the multiplier of its confidence [A3]. `OURS` is `Low` until an S4 performance model or silicon backs the targets.

## Criteria set

Automotive ADAS set (state `automotive: true`) [A2]: ASIL capability, AEC-Q100 temperature grade, vision throughput, energy efficiency, camera inputs, software and safety-qualified toolchain, cybersecurity, cost, area and availability. Vision throughput is scored on peak INT8 TOPS, the only figure most vendors publish; frames/s results exist for one competitor only (`benchmarks.md`), so they inform the MVP comparison instead.

## Scorecard

| Criterion | Weight | COMP-mobileye-eyeq6-lite | COMP-texas-instruments-tda4vm | COMP-texas-instruments-tda4vl | COMP-ambarella-cv2fs | COMP-renesas-r-car-v3m | COMP-renesas-r-car-v4m | COMP-horizon-robotics-journey-3 | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ASIL capability (ISO 26262 level of the safety concept) | 0.20 | 6 | 8 | 8 | 7 | 6 | 7 | 3 | 6 |
| AEC-Q100 temperature grade | 0.10 | 3 | 5 | 5 | 6 | 3 | 3 | 6 | 6 |
| Vision throughput (peak INT8 TOPS) | 0.20 | 2.9 | 4.7 | 2.4 | 4 | 2 | 10 | 2.9 | 2.4 |
| Energy efficiency (TOPS per W) | 0.15 | 2 | 2 | 2 | 2 | 2 | 10 | 2.2 | 1.8 |
| Camera inputs (count and resolution) | 0.05 | 6 | 7 | 7 | 8 | 6 | 5 | 10 | 4 |
| Software and safety-qualified toolchain | 0.10 | 3 | 7 | 7 | 5 | 5 | 5 | 5 | 7 |
| Cybersecurity (ISO/SAE 21434 readiness) | 0.05 | 5 | 5 | 5 | 5 | 5 | 5 | 5 | 5 |
| Cost, area and availability | 0.15 | 5 | 4 | 5 | 7 | 6 | 5 | 5 | 6 |

## Score basis

| Criterion | COMP-mobileye-eyeq6-lite | COMP-texas-instruments-tda4vm | COMP-texas-instruments-tda4vl | COMP-ambarella-cv2fs | COMP-renesas-r-car-v3m | COMP-renesas-r-car-v4m | COMP-horizon-robotics-journey-3 | OURS |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ASIL capability | ASIL-B (competitors.md safety table) | ASIL D MCU and ASIL B main, TÜV SÜD | ASIL B main, ASIL D MCU | ASIL C | ASIL B certified | ASIL D real-time without external MCU; main domain not stated | No ASIL on the page | MR-008: ASIL B target with a lockstep island, not yet assessed |
| AEC-Q100 temperature grade | Not stated | AEC-Q100, -40 °C to 125 °C, grade not named | -40 °C to 125 °C, grade not named | Grade 2 | Not stated | Not stated | Grade 2 | MR-009: Grade 2 |
| Vision throughput | 5 TOPS: 10 × 5 ÷ 17 | 8 TOPS: 10 × 8 ÷ 17 | 4 TOPS (conflicting 8): 10 × 4 ÷ 17 | No TOPS; rubric [A1] | No TOPS; rubric [A1] | 17 TOPS, the best | 5 TOPS | MRD MVP scope 4 TOPS (MVP scale) |
| Energy efficiency | Not stated; rubric [A1] | Not stated | Not stated | Not stated | Not stated | 9 TOPS/W (BM-06), the best | 2.0 TOPS/W (BM-08) | 1.6 TOPS/W (BM-12, MR-010) |
| Camera inputs | One 8 MP front camera | Two 4-lane CSI-2 RX | Two 4-lane CSI-2 RX | Three CSI-2 RX | One 4-lane CSI-2 plus two digital | Not stated; 8 MP camera use case | Six HD cameras | MRD MVP scope: one 4-lane CSI-2, 2.6 MP (MVP scale) |
| Software and safety-qualified toolchain | Closed perception stack | SDK with ONNX and TFLite model zoo | Same SDK | Not stated | Not stated | Not stated | Not stated | MR-007: open ONNX toolchain and safety library (target) |
| Cybersecurity | Not stated | Not stated | Not stated | Not stated | Not stated | Not stated | Not stated | MR-011: secure boot and ISO/SAE 21434 (target, not yet better than the class) |
| Cost, area and availability | 7 nm; system ASP about USD 50 with software | 827-pin 24 × 24 mm | 770-pin 23 × 23 mm | 14 × 14 mm | 419-pin 19 × 19 mm | 7 nm, mass production Q1 2026 | Not stated | MR-014, MR-015: USD 20 ASP, about 15 × 15 mm, but not available before 2031 |

## Evidence confidence

| Product | Confidence | Basis |
| --- | --- | --- |
| COMP-mobileye-eyeq6-lite | Medium | competitors.md row: vendor pages without conditions |
| COMP-texas-instruments-tda4vm | Medium | competitors.md row: vendor product page; benchmarks from a vendor note and SDK |
| COMP-texas-instruments-tda4vl | Low | competitors.md row: conflicting TOPS on the vendor page |
| COMP-ambarella-cv2fs | Medium | competitors.md row: product brief without TOPS or power |
| COMP-renesas-r-car-v3m | Medium | competitors.md row: product page without TOPS or power |
| COMP-renesas-r-car-v4m | Medium | competitors.md row: press release |
| COMP-horizon-robotics-journey-3 | Medium | competitors.md row: vendor page; TOPS/W derived from typical power |
| OURS | Low | Targets from MR-007 to MR-015, WL-01 and WL-10; no performance model or silicon yet |

## Confidence multipliers

Default multipliers of the competitor-scorecard skill [A3].

| Confidence | Multiplier |
| --- | --- |
| High | 1.00 |
| Medium | 0.85 |
| Low | 0.70 |

## Segment weight profiles

Edge column of the automotive ADAS set as used here [A2]. With the skill's unchanged default (camera inputs 0.10, cost 0.15 → 0.10) the ranking was also checked; see the competitive brief.

| Criterion | Edge weight |
| --- | --- |
| ASIL capability (ISO 26262 level of the safety concept) | 0.20 |
| AEC-Q100 temperature grade | 0.10 |
| Vision throughput (peak INT8 TOPS) | 0.20 |
| Energy efficiency (TOPS per W) | 0.15 |
| Camera inputs (count and resolution) | 0.05 |
| Software and safety-qualified toolchain | 0.10 |
| Cybersecurity (ISO/SAE 21434 readiness) | 0.05 |
| Cost, area and availability | 0.15 |

## MVP comparison

The MRD declares an MVP scale. The criteria below are scaled on purpose; `scorecard.py gaps` marks their gaps `Gap (MVP scale)`.

| Criterion | MVP scaled | Normalised basis |
| --- | --- | --- |
| Vision throughput (peak INT8 TOPS) | yes | frames/s per TOPS |
| Camera inputs (count and resolution) | yes | n/a (one camera by design) |
| Energy efficiency (TOPS per W) | no | absolute |
| Cost, area and availability | no | absolute |

| KPI | Basis | OURS MVP absolute | OURS MVP normalised | Best competitor | Competitor normalised | Source |
| --- | --- | --- | --- | --- | --- | --- |
| ResNet-50 class throughput | frames/s per TOPS | 60 frames/s (BM-11) | 15.00 frames/s/TOPS | COMP-texas-instruments-tda4vm | 20.25 frames/s/TOPS (BM-01) | BM-01, BM-11, [S2] |
| YOLOX-S class detection | frames/s per TOPS | 59.7 frames/s (BM-10) | 14.93 frames/s/TOPS | COMP-texas-instruments-tda4vm | 10.87 frames/s/TOPS (BM-03, lite variant) | BM-03, BM-10, [S2] |

## Weighted totals

Generated by `scorecard.py totals` from the Scorecard table; do not edit by hand. Raw total is the sum of weight times score; adjusted total is the raw total times the evidence-confidence multiplier of the product's confidence level [A3]; rank follows the adjusted total.

| Rank | Product | Raw total | Confidence | Multiplier | Adjusted total |
| --- | --- | --- | --- | --- | --- |
| 1 | COMP-renesas-r-car-v4m | 6.95 | Medium | 0.85 | 5.91 |
| 2 | COMP-ambarella-cv2fs | 5.30 | Medium | 0.85 | 4.51 |
| 3 | COMP-texas-instruments-tda4vm | 5.24 | Medium | 0.85 | 4.45 |
| 4 | COMP-renesas-r-car-v3m | 4.15 | Medium | 0.85 | 3.53 |
| 5 | COMP-horizon-robotics-journey-3 | 4.11 | Medium | 0.85 | 3.49 |
| 6 | COMP-texas-instruments-tda4vl | 4.93 | Low | 0.70 | 3.45 |
| 7 | COMP-mobileye-eyeq6-lite | 3.98 | Medium | 0.85 | 3.38 |
| 8 | OURS | 4.60 | Low | 0.70 | 3.22 |

### Adjusted totals by segment profile

| Product | Edge |
| --- | --- |
| COMP-renesas-r-car-v4m | 5.91 |
| COMP-ambarella-cv2fs | 4.51 |
| COMP-texas-instruments-tda4vm | 4.45 |
| COMP-renesas-r-car-v3m | 3.53 |
| COMP-horizon-robotics-journey-3 | 3.49 |
| COMP-texas-instruments-tda4vl | 3.45 |
| COMP-mobileye-eyeq6-lite | 3.38 |
| OURS | 3.22 |

## Sources

- [S1] `docs/product-research/competition/competitors.md` (Competitor table and the safety, qualification and CPU table), version 0.1.
- [S2] `docs/product-research/competition/benchmarks.md` (Normalized results BM-01 to BM-12), version 0.1.
- [S3] `docs/product-research/concept/mrd.md` (MR-007 to MR-015 and the MVP scope), version 0.1, and `docs/product-research/concept/workload-catalogue.md` (WL-01, WL-10), version 0.2.

## Assumptions

- [A1] Rubric anchors, agreed before scoring. ASIL capability: 3 no ASIL stated; 5 ASIL B target not yet assessed; 6 ASIL B stated or certified; 7 ASIL C, or an ASIL D island with the main domain not stated; 8 ASIL D MCU domain plus ASIL B main domain with third-party certification; 10 ASIL D for the whole perception path. AEC-Q100 grade: 3 not stated; 5 AEC-Q100 qualified with -40 °C to 125 °C but grade not named; 6 Grade 2; 8 Grade 1; 10 Grade 0. Vision throughput without a TOPS figure: 4 for a current CNN engine with an 8MP30-class pipeline, 2 for an older engine. Energy efficiency not stated: 2. Camera inputs: 4 one camera up to 3 MP; 6 one 8 MP camera or one port plus digital inputs; 7 two 4-lane ports; 8 three ports; 10 six or more cameras. Software: 3 closed perception stack only; 5 vendor toolchain, details not public; 7 vendor SDK with a public ONNX and TFLite model zoo, or an open ONNX toolchain with a safety library; 10 open toolchain plus ISO 26262-qualified compiler and runtime. Cybersecurity: 5 not stated in the sources read (the class norm assumed equal for all). Cost, area and availability: 4 large multi-camera package; 5 mid-size or premium node; 6 small package or mature part; 7 smallest package in the class; each minus one point when not available before 2030.
- [A2] Criteria set and weights: the competitor-scorecard skill's automotive ADAS set, edge column, is a configurable default, not an industry standard. Change before scoring: 0.05 moved from camera inputs (0.10 to 0.05) to cost, area and availability (0.10 to 0.15), because the MRD makes cost a Must (MR-014) and the MVP deliberately supports one camera.
- [A3] Evidence-confidence multipliers High 1.00, Medium 0.85, Low 0.70 are the skill's configurable default, not an industry standard.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: automotive ADAS criteria, seven competitors and OURS, MVP comparison |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
