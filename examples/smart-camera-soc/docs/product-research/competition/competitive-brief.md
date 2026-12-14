# Competitive brief: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-COMPETITIVE-BRIEF | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: smart-camera-soc · Segment: consumer cameras and video doorbells (primary), entry professional and retail cameras · MVP scale: one 4MP sensor at 30 frames/s, two streams, 1.0 TOPS INT8, 2 Gb DRAM in package, 22 nm (MRD `## MVP scope`) [S7]

## Landscape

- Nine camera SoCs sell into the segment in `competitors.md` [S1]; eight are scored. On adjusted totals COMP-rockchip-rv1126b leads (5.30), then COMP-hailo-15l (5.10) and COMP-ambarella-cv72s (4.97); OURS ranks eighth of nine at 3.73 because its evidence is a target (Low) [S2][A1]. On raw totals OURS ranks fourth (5.33), behind the same three [S2].
- The low-cost tier (RV1106G2 and G3, V861) puts 128 MB to 2 Gb of DRAM in the package and costs little, but publishes no power and, except for Rockchip's toolchain, little software evidence [S1]. The mainstream tier (CV25S, CV72S, Hailo-15L, AM62A3) uses external 32-bit DRAM and quotes power only as bounds of 2 W to 3 W [S1][S3].
- Only two products publish YOLO11n frame rates: Hailo-15L at 146 frames/s and RV1126B at 73.7 frames/s [S3]. No camera SoC here has MLPerf results [S3].

## Positioning

Generated with `scorecard.py quadrant --x "Whole-SoC power" --y "Vision AI throughput"` from the scorecard (score ÷ 10; on the power axis a higher score means lower power) [S2]:

```mermaid
quadrantChart
    title Camera SoC positioning edge
    x-axis Low Whole-SoC power --> High Whole-SoC power
    y-axis Low Vision AI throughput --> High Vision AI throughput
    quadrant-1 Strong on both
    quadrant-2 Vision AI throughput only
    quadrant-3 Weak on both
    quadrant-4 Whole-SoC power only
    COMP-ambarella-cv25s: [0.50, 0.10]
    COMP-ambarella-cv72s: [0.33, 0.50]
    COMP-rockchip-rv1106g2: [0.50, 0.08]
    COMP-rockchip-rv1106g3: [0.50, 0.16]
    COMP-rockchip-rv1126b: [0.50, 0.50]
    COMP-texas-instruments-am62a3: [0.50, 0.16]
    COMP-allwinner-v861: [0.50, 0.16]
    COMP-hailo-15l: [0.33, 1.00]
    OURS: [1.00, 0.14]
```

## Threats

| Threat | Competitor | Evidence | Why it matters |
| --- | --- | --- | --- |
| Integration at the lowest cost | COMP-rockchip-rv1106g3 | DRAM, Ethernet PHY and audio codec in a QFN128; 1.0 TOPS; integration 9 against OURS 7 [S1][S2] | The consumer ODM's board cost; OURS drops the PHY and analog audio to save area [A2] |
| Detection speed per TOPS and a public model zoo | COMP-rockchip-rv1126b, COMP-hailo-15l | 24.6 and 20.9 YOLO11n frames/s per stated TOPS; software 7 against OURS 3 [S2][S3] | Software is a 0.15-weight criterion and the largest real gap; design wins follow the SDK [A2] |
| Image pipeline headroom | COMP-ambarella-cv72s | 4KP60 encode and four 5MP sensors at under 3 W [S1] | Professional buyers who want 4K are out of reach of the MVP |
| A newer low-cost RISC-V SiP | COMP-allwinner-v861 | 1 TOPS, 128 MB in package, 4K25 encode, 9 x 9 mm (third-party report) [S1] | Sets a lower price floor in consumer cameras; Low confidence until a datasheet appears |
| General-purpose 1-TOPS at a published price | COMP-texas-instruments-am62a3 | USD 12 at 1,000 units, 2 W typical, US vendor [S1][S3] | The only published price point; the anchor of the OURS price and eligibility lead |

## KPI gaps vs OURS

Score gaps from `scorecard.py gaps` (OURS minus the best competitor; Lead or Gap at one point or more) [S2]. For whole-SoC power the script names COMP-ambarella-cv25s as the best competitor because every product without a published figure ties on the neutral score of 5; the best *published* competitor is COMP-texas-instruments-am62a3 at 2 W [A3].

| Criterion | Weight | OURS | Best competitor | Best score | Gap | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| Vision AI throughput (YOLO11n frames/s) | 0.15 | 1.4 | COMP-hailo-15l | 10 | -8.6 | Gap (MVP scale) |
| Image and video pipeline (encode pixel rate) | 0.15 | 2.5 | COMP-ambarella-cv72s | 10 | -7.5 | Gap (MVP scale) |
| Whole-SoC power | 0.15 | 10 | COMP-ambarella-cv25s | 5 | +5 | Lead |
| Memory system (DRAM integration and bandwidth) | 0.10 | 6 | COMP-ambarella-cv72s | 9 | -3 | Gap (MVP scale) |
| Numerics (formats, accuracy retention) | 0.05 | 6 | COMP-rockchip-rv1126b | 9 | -3 | Gap |
| Software and operator coverage | 0.15 | 3 | COMP-rockchip-rv1126b | 7 | -4 | Gap |
| Integration (package, interfaces, board cost) | 0.10 | 7 | COMP-rockchip-rv1106g2 | 9 | -2 | Gap |
| Cost and supply eligibility | 0.15 | 8 | COMP-texas-instruments-am62a3 | 7 | +1 | Lead |

KPI values behind the scores:

| KPI | OURS target | Best competitor | Best value | Basis |
| --- | --- | --- | --- | --- |
| YOLO11n frames/s, batch 1 | 20 (WL-01) [S4] | COMP-hailo-15l | 146 [S3] | WL-01, BM-01 |
| YOLO11n accuracy retention | 97% of FP32 (WL-02) [S4] | COMP-hailo-15l | 97.4% [S3] | WL-02, BM-02 |
| Whole-SoC power | 1.0 W (WL-12) [S4] | COMP-texas-instruments-am62a3 | 2 W typical [S3] | WL-12, BM-08 |
| Encode pixel rate | 122.6 MPixel/s (WL-10) [S2] | COMP-ambarella-cv72s | 497.7 MPixel/s [S2] | WL-10, BM-09 |
| Price | USD 9.24 blended ASP target [S5] | COMP-texas-instruments-am62a3 | USD 12 at 1,000 units [S1] | MR-008 |

### Deliberate MVP scaling

| Gap | Why it is deliberate | Normalised comparison |
| --- | --- | --- |
| Vision AI throughput | The MVP keeps 1.0 TOPS, the RV1106G3 and AM62A3 class, against 3 to 7 TOPS for RV1126B and Hailo-15L [S1] | Per stated peak TOPS: OURS 20 frames/s against 20.9 (Hailo-15L) and 24.6 (RV1126B, sparse TOPS) [S2]: parity with Hailo, behind Rockchip |
| Image and video pipeline | One 4MP sensor and two streams instead of 4K and up to eight streams [S4] | Per W: OURS 122.6 MPixel/s per W against more than 165.9 (CV72S) and 120 (AM62A3) [S2]: behind the 5 nm part, level with the 16 nm part |
| Memory system | 16-bit DRAM in the package, as RV1106G3, instead of external 32-bit LPDDR4/5 [S1] | Absolute: parity with RV1106G3 (6), behind the external-DRAM parts [S2] |

Real gaps, not MVP scaling: software and operator coverage (-4), numerics (-3) and integration (-2) [S2].

## Recommended positioning

Position SCS-1 as the lowest-power, lowest-cost single-package 4MP AI camera SoC that a Section 889-sensitive buyer can document, aimed at consumer doorbells and entry cameras rather than 4K professional cameras. The power and cost leads rest on targets and on competitors not publishing, so they do not survive the evidence discount (OURS 3.73 adjusted against 5.30 for the leader) [S2]; the S4 performance model must confirm the 1.0 W and 20 frames/s targets before they are claimed externally, and the software gap must close with a public toolchain and model zoo before launch.

## Differentiators for the MRD

Copy these into `## Differentiators` in `docs/product-research/concept/mrd.md` (product manager):

- **Whole-SoC power (scorecard lead, target-based):** OURS leads by 5 points on whole-SoC power with a 1.0 W target (WL-12) against the published 2 W of COMP-texas-instruments-am62a3 (BM-08) and the under-3 W bounds of COMP-ambarella-cv72s (BM-09) and COMP-hailo-15l (BM-03); a lead over that named subset only, since RV1106, RV1126B, V861 and CV25S publish no power [S2][S3].
- **Cost and supply eligibility (scorecard lead):** OURS leads by 1 point: a USD 9.24 blended ASP target below the USD 12 of COMP-texas-instruments-am62a3, with a supply chain a Section 889-sensitive buyer can document, which the low-cost Chinese parts (COMP-rockchip-rv1106g3, COMP-allwinner-v861) do not offer that buyer [S1][S2].
- **In-package DRAM from a non-Chinese supplier (axis outside the scorecard: availability and supply, over a named subset):** among the compared parts, the in-package DRAM products all come from Chinese vendors (RV1106G2, RV1106G3, V861) and every non-Chinese product (CV25S, CV72S, AM62A3, Hailo-15L) needs external DRAM [S1]; OURS combines both for the IDEA-02 channels.
- **Open pilot evidence (axis outside the scorecard: openness):** the NPU slice goes through Tiny Tapeout's free open-source IHP shuttle, so its RTL and test vectors are public and a buyer can inspect the quantisation arithmetic before design-in [S6]; no competitor in the table publishes NPU RTL [S1].

## Sources

- [S1] Project file `docs/product-research/competition/competitors.md`, version 0.1: competitor rows, camera pipeline facts, gaps.
- [S2] Project file `docs/product-research/competition/scorecard.md`, version 0.1: Scorecard table, Weighted totals (adjusted and raw), gap table, MVP comparison, positioning chart.
- [S3] Project file `docs/product-research/competition/benchmarks.md`, version 0.1: BM-01 to BM-12.
- [S4] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.3: WL-01, WL-02, WL-10, WL-12 targets.
- [S5] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.1: blended ASP USD 9.24.
- [S6] Tiny Tapeout customer FAQ, last updated 2025-09-29, read 2026-12-14: the IHP shuttle is a "free open source shuttle". https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S7] Project file `docs/product-research/concept/mrd.md`, version 0.1, `## MVP scope`.

## Assumptions

- [A1] OURS carries Low evidence confidence (the scorecard's multiplier 0.70) until an S4 performance model or silicon backs the targets.
- [A2] Criterion weights are the scorecard's edge-profile weights; the threat judgements are the competitive analyst's.
- [A3] Reading of the tie in the gap table: products with no published power share the neutral score of 5, so the script's "best competitor" on power is a tie, not a measured value.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: landscape, positioning, threats, gap tables, MVP scaling, four proposed differentiators |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G1 (auto) |
