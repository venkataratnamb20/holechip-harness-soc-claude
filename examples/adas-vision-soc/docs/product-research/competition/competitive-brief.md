# Competitive brief: AVS-1 automotive front-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-COMPETITIVE-BRIEF | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: adas-vision-soc · Segment: light-vehicle front-camera ADAS SoC · MVP scale: one 2.6 MP camera, 4 TOPS INT8, ASIL B, AEC-Q100 Grade 2 (MRD MVP scope) [S5]

## Landscape

- Eleven products from five vendors sell into front-camera ADAS or next to it (`competitors.md`) [S1]; seven are scored against OURS. None publishes an audited benchmark: MLPerf Automotive v0.5 had only GateOverflow and Nvidia as submitters [S3].
- On adjusted totals the Renesas R-Car V4M leads clearly (5.91), then Ambarella CV2FS (4.51) and TI TDA4VM (4.45); OURS ranks last (3.22) because its scores are targets at Low confidence [S2][A1]. On raw totals OURS ranks fifth (4.60), ahead of R-Car V3M, Journey 3 and EyeQ6 Lite [S2].
- Sensitivity: with the skill's default weights (camera inputs 0.10, cost 0.10) the leader is unchanged and OURS stays last on adjusted totals (3.15) [S2][A2]. The ranking is robust; OURS's position is weight-insensitive and evidence-sensitive.
- The scorecard's vision-throughput criterion rests on peak TOPS, because only TI publishes frames/s on named models (`benchmarks.md`) [S4].

## Positioning

Generated with `scorecard.py quadrant --x "Energy efficiency" --y "Vision throughput"` from the scorecard (score ÷ 10) [S2]:

```mermaid
quadrantChart
    title Front-camera ADAS SoC positioning
    x-axis Low Energy efficiency --> High Energy efficiency
    y-axis Low Vision throughput --> High Vision throughput
    quadrant-1 Strong on both
    quadrant-2 Vision throughput only
    quadrant-3 Weak on both
    quadrant-4 Energy efficiency only
    COMP-mobileye-eyeq6-lite: [0.20, 0.29]
    COMP-texas-instruments-tda4vm: [0.20, 0.47]
    COMP-texas-instruments-tda4vl: [0.20, 0.24]
    COMP-ambarella-cv2fs: [0.20, 0.40]
    COMP-renesas-r-car-v3m: [0.20, 0.20]
    COMP-renesas-r-car-v4m: [1.00, 1.00]
    COMP-horizon-robotics-journey-3: [0.22, 0.29]
    OURS: [0.18, 0.24]
```

Most vendors state no power, so their efficiency scores sit at the rubric's "not stated" value [A3]; only the R-Car V4M (9 TOPS/W, vendor claim) and Journey 3 (2.0 TOPS/W, derived) have figures [S4].

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Same niche, more silicon, earlier | COMP-renesas-r-car-v4m | Entry ADAS front camera for NCAP, GSR2 and L2+; up to 17 TOPS; 9 TOPS/W; ASIL D real-time; mass production Q1 2026 [S1] | It targets exactly the single-chip entry camera AVS-1 aims at, five years before AVS-1's SOP [S5] |
| Incumbent's right-sized front-camera part | COMP-mobileye-eyeq6-lite | 5 TOPS INT8, 7 nm, ASIL-B, 8 MP camera; to be installed in 46 million vehicles [S1][S6] | Sets the price and performance a Tier-1 compares against; bundled software lowers the Tier-1's development cost |
| Open SoC with certified safety | COMP-texas-instruments-tda4vm, COMP-texas-instruments-tda4vl | TÜV SÜD certified to ASIL D (MCU) and ASIL B (main); SDK with an ONNX and TFLite model zoo [S1] | Leads OURS by 2 points on ASIL capability and matches it on toolchain [S2] |
| Small package with ASIL C | COMP-ambarella-cv2fs | 14 × 14 mm, ASIL C, AEC-Q100 Grade 2, ISP 480 MPixel/s [S1] | Beats OURS's cost, area and availability score by 1 point and its ASIL score by 1 [S2] |
| Low-power camera SoC | COMP-horizon-robotics-journey-3 | 5 TOPS at 2.5 W, Grade 2 [S1] | Better TOPS/W than OURS's 1.6 target at the same power [S4] |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at one point or more) [S2]:

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| ASIL capability (ISO 26262 level of the safety concept) | 0.20 | 6 | COMP-texas-instruments-tda4vm | 8 | -2 | Gap |
| AEC-Q100 temperature grade | 0.10 | 6 | COMP-ambarella-cv2fs | 6 | 0 | Parity |
| Vision throughput (peak INT8 TOPS) | 0.20 | 2.4 | COMP-renesas-r-car-v4m | 10 | -7.6 | Gap (MVP scale) |
| Energy efficiency (TOPS per W) | 0.15 | 1.8 | COMP-renesas-r-car-v4m | 10 | -8.2 | Gap |
| Camera inputs (count and resolution) | 0.05 | 4 | COMP-horizon-robotics-journey-3 | 10 | -6 | Gap (MVP scale) |
| Software and safety-qualified toolchain | 0.10 | 7 | COMP-texas-instruments-tda4vm | 7 | 0 | Parity |
| Cybersecurity (ISO/SAE 21434 readiness) | 0.05 | 5 | COMP-mobileye-eyeq6-lite | 5 | 0 | Parity |
| Cost, area and availability | 0.15 | 6 | COMP-ambarella-cv2fs | 7 | -1 | Gap |

The script finds no criterion where OURS leads the best competitor by one point or more [S2].

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| Peak INT8 compute | 4 TOPS [S5] | COMP-renesas-r-car-v4m | 17 TOPS (precision not stated) [S1] | MRD MVP scope |
| Efficiency | 1.6 TOPS/W, whole chip at the workload (BM-12) [S4] | COMP-renesas-r-car-v4m | 9 TOPS/W, vendor claim without a measurement point (BM-06) [S4] | Not the same measurement point; indicative |
| ResNet-50 class throughput per TOPS | 15.00 frames/s/TOPS (BM-11) [S4] | COMP-texas-instruments-tda4vm | 20.25 frames/s/TOPS (BM-01) [S4] | WL-10 |
| YOLOX-S class detection per TOPS | 14.93 frames/s/TOPS (BM-10) [S4] | COMP-texas-instruments-tda4vm | 10.87 frames/s/TOPS on a lite variant (BM-03) [S4] | WL-01 |
| Package | About 15 × 15 mm (MR-015) [S5] | COMP-ambarella-cv2fs | 14 × 14 mm [S1] | MR-015 |

### Deliberate MVP scaling

| Gap | Why it is deliberate | Normalised comparison |
| --- | --- | --- |
| Vision throughput | The MVP sizes compute to one 2.6 MP camera's networks (4 TOPS) instead of multi-camera headroom [S5] | Per TOPS, OURS's targets sit between the TDA4VM's two published results: 15.00 against 20.25 frames/s/TOPS on ResNet-50 and 14.93 against 10.87 on YOLOX-class detection [S4]; no other competitor publishes a per-model figure |
| Camera inputs | One camera by design (MRD MVP scope) [S5] | n/a: the single-camera need (MR-001 to MR-006) is met; multi-camera buyers are outside the SAM [S5] |

Real gaps, not MVP scaling: energy efficiency (OURS 1.6 TOPS/W against the V4M's claimed 9 and Journey 3's 2.0 [S4]), ASIL capability (no third-party certification yet), and availability (SOP 2031 [S5]).

## Recommended positioning

Position AVS-1 as the open, right-sized safety camera SoC for Tier-1s that own their perception software: a single-camera part in a small package, with an open ONNX toolchain and the safety evidence for its CNN engine published early. It does not win on raw compute or efficiency: the R-Car V4M already addresses the same entry camera with more of both [S1]. Before G2, S3 should set an efficiency target that at least matches Journey 3's 2.0 TOPS/W [S4], and the business case should treat the V4M as the reference competitor. The positioning rests on axes outside the scorecard and on leads over named competitors, not on a weighted-total lead [S2].

## Differentiators for the MRD

Copy into `## Differentiators` in `docs/product-research/concept/mrd.md` (product manager):

- **Open toolchain against the closed incumbent (lead over a named competitor).** Software and toolchain: OURS 7 against COMP-mobileye-eyeq6-lite 3, a lead of 4 points; parity with the TI SDK [S2]. Evidence: the EyeQ6 Lite ships with Mobileye's perception software [S1]; MR-007.
- **Smaller single-camera package than the open TI parts (lead over named competitors).** Cost, area and availability: OURS 6 against COMP-texas-instruments-tda4vm 4 and COMP-texas-instruments-tda4vl 5 (leads of 2 and 1 points), behind COMP-ambarella-cv2fs 7 [S2]. Evidence: 827-pin 24 × 24 mm and 770-pin 23 × 23 mm packages [S1] against a target of about 15 × 15 mm (MR-015).
- **Safety evidence inside the CNN engine (axis outside the scorecard: safety-mechanism evidence and openness).** The CNN datapath runs in lockstep with SECDED buffers, proven on open GF180 pilot silicon with published fault-injection results (WL-12, WL-13). None of the competitor sources read documents lockstep inside the NN engine: CV22FS documents ECC memories and a central error handler, and the TDA4 main domain is rated ASIL B [S1].
- **Documented ASIL B against an undocumented low-power part (lead over a named competitor).** ASIL capability: OURS 6 against COMP-horizon-robotics-journey-3 3 [S2], whose page lists no ASIL [S1].

## Sources

- [S1] `docs/product-research/competition/competitors.md`, version 0.1 (Competitor table; safety, qualification and CPU table; gaps and conflicts).
- [S2] `docs/product-research/competition/scorecard.md`, version 0.1 (Scorecard, Weighted totals, gap table, quadrant; raw totals and default-weight runs of `scorecard.py`).
- [S3] AVCC and MLCommons, "AVCC and MLCommons Release New MLPerf Automotive v0.5 Benchmark Results", 2025-08-27, accessed 2026-12-14: submitters GateOverflow and Nvidia. https://markets.financialcontent.com/observernewsonline/article/gnwcq-2025-8-27-avcc-and-mlcommons-release-new-mlperf-automotive-v05-benchmark-results
- [S4] `docs/product-research/competition/benchmarks.md`, version 0.1 (BM-01 to BM-12).
- [S5] `docs/product-research/concept/mrd.md`, version 0.1 (MVP scope, MR-001 to MR-015) and `docs/product-research/concept/market-sizing.md`, version 0.1 (SOP 2031).
- [S6] Mobileye, "Mobileye EyeQ6 Lite Launches to Speed ADAS Upgrades Worldwide", 2024-04-17, accessed 2026-12-14: to be installed in 46 million vehicles over the next few years. https://www.mobileye.com/news/mobileye-eyeq6-lite-launches-to-speed-adas-upgrades-worldwide/

## Assumptions

- [A1] OURS carries Low evidence confidence (multiplier 0.70) until an S4 performance model or silicon backs the targets; competitors carry Medium or Low from their rows.
- [A2] Criterion weights are the scorecard's edge weights; the default-weight run moves 0.05 back from cost to camera inputs.
- [A3] A product with no stated power scores 2 on energy efficiency (scorecard rubric); its true efficiency may be better or worse.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: landscape, positioning, threats, gap table, MVP scaling, four differentiators on named-competitor leads and one non-scorecard axis |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
