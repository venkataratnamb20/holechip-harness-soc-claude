# Business case: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-BUSINESS-CASE | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source is dated on or before it.
**Decision requested at:** G1 Concept approval. Business model `commercial`: value is unit revenue from chips sold to camera makers.

## Problem

Camera makers building consumer cameras, video doorbells, entry professional IP cameras and retail analytics cameras need one low-cost chip that runs the ISP, H.265 encoding and on-camera person and vehicle detection (IDEA-01, IDEA-02) [S1]. Consumer cameras alone shipped 137 million units in 2024 [S1]. Three things fall short today: buyers in public-sector and critical-infrastructure channels need camera equipment outside the covered vendors of Section 889 [S5]; the EU Cyber Resilience Act's full obligations apply from 11 December 2027 [S6]; and the 1-TOPS general-purpose reference draws under 2 W while mainstream AI camera SoCs quote under 3 W [S1], more than a small fanless camera or doorbell wants [S1].

## Solution

SCS-1 is a single-chip camera SoC in a system-in-package with 2 Gb of DDR3L inside: one 4MP sensor at 30 frames/s with two-exposure HDR, an H.265 main stream plus an H.264 sub-stream and JPEG snapshots, and a 1.0 TOPS INT8 NPU that runs person and vehicle detection at 20 frames/s or more [S2]. It runs the use cases WL-01 to WL-13 [S2]. The same die ships as a consumer bin (IDEA-01) and an industrial bin with a documented supply chain (IDEA-02) [S1]. The plan: a pilot of the NPU convolution slice (WL-14) on Tiny Tapeout TTIHP27a on IHP SG13G2 [S3], then the production die on a 22 nm commercial node on the deferred track [S3].

## MVP scope

The first product is a scaled-down camera SoC against the Ambarella CV25S, the Rockchip RV1106G2/G3 and the TI AM62A3 (declared in the ideation [S1] and carried into the MRD).

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Image input | CV25S: up to 504 MPixel/s, up to three sensors [S7] | One 4MP sensor at 30 frames/s with two-exposure HDR, about 245 MPixel/s [S1] | About half the pixel rate; one sensor [S1] | Halves ISP area and DRAM traffic; fits doorbells and entry cameras [S1] |
| Video encode | CV25S: up to 4KP30+, up to eight streams [S7] | 4MP@30 H.265 plus one sub-stream and JPEG [S1] | About 49% of the 4K pixels; two streams [S1] | Smaller encoder IP and buffers; saves IP and DRAM cost [S1][S3] |
| NPU | RV1106G3 and AM62A3: 1 TOPS [S1] | 1.0 TOPS INT8 [S1] | Kept [S1] | Meets the WL-01 target with margin [S2] |
| CPU | CV25S: quad Cortex-A53 [S7] | One RISC-V application core [S1] | A quarter of the core count [S1] | Smaller die; no Arm licence [S3] |
| Memory | RV1106G3: 2 Gb DDR3L in package, 16-bit [S1] | Same [S1] | Kept [S1] | No external DRAM on the camera board [S1] |
| Process | CV25S: 10 nm [S7] | 22 nm [S1] | Older node [S1] | Mask set estimated at USD 1.5 M [S3] |
| Power | AM62A: under 2 W [S1] | 1.0 W typical [S2] | Half [S2] | Fanless doorbells and small cameras [S2] |

What the scaling saves: the production NRE is estimated at USD 23.02 M with a 22 nm mask set and licensed ISP and codec IP [S3]; a 4K, multi-sensor, 10 nm-class product (IDEA-06) was dropped as infeasible for a first product [S1]. What it gives up: 4K, multi-sensor and fisheye products (the professional high end) and INT4 models [S1].

## Why now

- AI analytics are the main upgrade driver in consumer cameras, and global shipments are still growing (66.65 million units in H1 2025, up 2.7%) [S8].
- The CRA's reporting obligations apply from 11 September 2026 and its full obligations from 11 December 2027 [S6], so camera makers refresh their platforms' security now.
- Public-sector buyers in the US must avoid covered vendors' video surveillance equipment under FAR 52.204-25 [S5], which keeps eligible low-cost camera silicon in demand.
- The open IHP shuttle makes a silicon pilot of the NPU slice cost about USD 190 K, people included [S3].

## Market

Year-3 market for the model year 2026: TAM USD 1.05 B, SAM USD 374.4 M, SOM USD 6.35 M on 687.6 K units, with a SOM range of USD 3.18 M to 12.70 M across the obtainable-share sensitivity; confidence Medium for consumer units, Low for attach rates, the professional unit count and shares [S4].

## Competition summary

From the S2 competitive brief [S10]: nine camera SoCs sell into the segment; on evidence-adjusted totals Rockchip RV1126B (COMP-rockchip-rv1126b, 5.30), Hailo-15L (COMP-hailo-15l, 5.10) and Ambarella CV72S (COMP-ambarella-cv72s, 4.97) lead, and OURS ranks eighth at 3.73 because its scores rest on targets [S10]. OURS leads on whole-SoC power (+5, against the published 2 W of COMP-texas-instruments-am62a3 and the under-3 W bounds of CV72S and Hailo-15L) and on cost and supply eligibility (+1 against AM62A3) [S10]. Its real gaps are software and operator coverage (-4), numerics (-3) and integration (-2, against the RV1106's in-package PHY and audio codec) [S10]; the throughput, pipeline and memory gaps are the declared MVP scaling [S10].

## Costs

| Item | Value | Source |
| --- | --- | --- |
| Pilot NRE, TTIHP27a (primary) | USD 190.10 K [S3] | NRE model, `pilot-ttihp27a` |
| Pilot NRE, Europractice IHP (backup) | USD 274.60 K [S3] | NRE model, `pilot-europractice-ihp` |
| Production NRE, 22 nm, deferred track | USD 23.02 M base; USD 20.10 M to 25.95 M [S3] | NRE model; estimates, not quotes |
| Unit economics | Blended ASP USD 9.24, unit cost USD 4.50, margin USD 4.74 [S3] | NRE model, economics block |

## Value scenarios

Arithmetic: units a year = the year-3 SOM units from market sizing; gross profit a year = units x USD 4.74 unit margin [S3]; years to recover = production NRE of USD 23.02 M ÷ gross profit [S3]. The scenarios ignore the cost of capital, price erosion and the ramp before year 3 [A2].

| Scenario | SOM in the third year | Units a year | Gross profit a year | Years to recover production NRE |
| --- | --- | --- | --- | --- |
| Low (half the obtainable shares) | USD 3.18 M [S4] | 343.8 K [S4] | USD 1.63 M [S3][S4] | 14.1 [S3][S4][A2] |
| Base | USD 6.35 M [S4] | 687.6 K [S4] | USD 3.26 M [S3][S4] | 7.1 [S3][S4][A2] |
| High (double the obtainable shares) | USD 12.70 M [S4] | 1.38 M [S4] | USD 6.52 M [S3][S4] | 3.5 [S3][S4][A2] |

Only the high case recovers the production NRE inside the six-year product life assumed in the NRE model [S3]. The base case does not.

## Risks

Top risks, kept in `docs/program/risk-register.md`:

- RISK-004: the NPU slice may miss the TTIHP27a close on 2027-03-08.
- RISK-007: pilot chips are loaned, cannot be sold and ship only to the EU or Switzerland.
- RISK-008: the SOM rests on an unsourced professional unit count and assumed attach rates.
- RISK-009: the production NRE rests on estimates and does not pay back in the base case.
- RISK-010: a 16-bit in-package DDR3L [S7] may not carry HDR, 3DNR, H.265 and the NPU at 4MP@30 [S2].
- RISK-011: DRAM die cost inflation, expected to continue through 2027 [S9], erodes the unit margin.
- RISK-012: the SDK and model zoo trail Rockchip's and Hailo's, the largest real gap in the scorecard.
- RISK-013: low-cost RISC-V camera SiPs with in-package DRAM set a lower consumer price floor.
- RISK-014: the power and cost leads rest on targets and on competitors not publishing power.

## S2 refresh

- Refreshed on 2026-12-14 after S2, from the competitive brief `docs/product-research/competition/competitive-brief.md` and the scorecard `docs/product-research/competition/scorecard.md` [S10].
- Weighted totals (edge profile, adjusted for evidence confidence): COMP-rockchip-rv1126b 5.30, COMP-hailo-15l 5.10, COMP-ambarella-cv72s 4.97, COMP-rockchip-rv1106g3 4.31, COMP-rockchip-rv1106g2 4.21, COMP-texas-instruments-am62a3 4.17, COMP-ambarella-cv25s 4.08, OURS 3.73, COMP-allwinner-v861 2.95; on raw totals OURS is fourth at 5.33 [S10].
- Positioning: the lowest-power, lowest-cost single-package 4MP AI camera SoC that a Section 889-sensitive buyer can document, for consumer doorbells and entry cameras, not 4K professional cameras [S10]. Every non-Chinese competitor compared needs external DRAM [S10].
- What changed: the WL-01 detection target rose from 15 to 20 frames/s to match the published 21 to 25 frames/s per stated TOPS (ADR-0002) [S2]; the S1 "open NPU toolchain" differentiator was dropped because software is the largest real gap, and the MRD raised MR-011 to Must and added MR-021 [S11]; risks RISK-012 (software gap), RISK-013 (low-cost RISC-V SiP competitor) and RISK-014 (power lead rests on targets) were added. Market, costs and the recommendation are unchanged; the production conditions now also need the software condition below.

## Recommendation

**Go with conditions** for the pilot and **Go with conditions** for the production track.

- Pilot (open PDK): Go once G1 confirms the differentiators in S2. It costs at most USD 274.60 K including the backup [S3] and proves the NPU arithmetic the product designs itself. Condition: the slice is DRC and LVS clean by 2027-02-15 (RISK-004), else switch to the Europractice backup.
- Production: proceed to S3 requirements, but commit the production NRE only when three conditions hold, checked before the production commitment at G3: (1) letters of intent or design-in commitments from camera makers for at least 1.38 M units a year by year 3, the high case [S4]; (2) mask, IP and EDA quotes bring the production NRE to USD 20.10 M or below, the low end of the sensitivity, or an anchor customer co-funds the difference [S3]; (3) the S4 performance model confirms 20 frames/s on YOLO11n and 1.0 W for the WL-12 pipeline, and the SDK plan publishes frame rates for at least the WL-01 and WL-03 models at launch (MR-011, MR-021) [S2][S11].

## Sources

- [S1] Project file `docs/product-research/concept/ideation.md`, version 0.1: problem framing, jobs, IDEA-01 and IDEA-02, MVP scope, IDC 137 M consumer cameras in 2024, AM62A3 US$12 and under 2 W, CV72S and Hailo-15L under 3 W.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.3: use cases WL-01 to WL-14, 1.0 W typical power target, 20 frames/s detection target (raised from 15 in S2).
- [S3] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.1: pilot USD 190.10 K and backup USD 274.60 K; production USD 23.02 M (USD 20.10 M to 25.95 M); ASP USD 9.24, unit cost USD 4.50; six-year product life; mask set estimate USD 1.5 M.
- [S4] Project file `docs/product-research/concept/market-sizing.md`, version 0.1: TAM USD 1.05 B, SAM USD 374.4 M, SOM USD 6.35 M on 687.6 K units; SOM USD 3.18 M to 12.70 M (343.8 K to 1.38 M units).
- [S5] Acquisition.gov, FAR 52.204-25 (Nov 2021), retrieved 2026-12-14: covered video surveillance equipment of Hytera, Hikvision and Dahua; Section 889 of the FY2019 NDAA. https://www.acquisition.gov/far/52.204-25
- [S6] European Commission, "Safer and more secure digital products", 2026-09-11, retrieved 2026-12-14: CRA reporting from 11 September 2026, full obligations from 11 December 2027. https://commission.europa.eu/news-and-media/news/safer-and-more-secure-digital-products-2026-09-11_en
- [S7] Project file `docs/product-research/concept/ideation.md`, version 0.1, citing the Rockchip RV1106 datasheet Rev 1.8 (16-bit in-package DDR3L) and the Ambarella CV25S product brief (November 2022).
- [S8] IDC, consumer smart camera tracker press release, 2025-09-22, retrieved 2026-12-14: 66.65 million units in H1 2025, up 2.7%. https://www.idc.com/?p=104367
- [S9] Cyprus Mail, "Global video surveillance market reaches $27 billion as AI reshapes sector", 2026-08-19, quoting Omdia, retrieved 2026-12-14: component inflation expected to continue through 2027. https://cyprus-mail.com/2026/08/19/global-video-surveillance-market-reaches-27-billion-as-ai-reshapes-sector
- [S10] Project files `docs/product-research/competition/competitive-brief.md` and `scorecard.md`, version 0.1: weighted totals, gap table, positioning, in-package DRAM by vendor.
- [S11] Project file `docs/product-research/concept/mrd.md`, version 0.2: agreed differentiators, MR-011 (Must), MR-021.

## Assumptions

- [A1] Product-manager reading of the S1 reference pages: none states a whole-pipeline power figure at 4MP with detection; S2 checks every competitor.
- [A2] Method: simple payback on gross profit, ignoring cost of capital, price erosion and the ramp; rounded to two significant digits.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: problem, solution, MVP scope, market, costs, value scenarios, risks and recommendation |
| 0.2 | 2026-12-14 | product-manager | S2 refresh: competition summary from the brief, weighted totals and positioning, WL-01 target 20 frames/s, third production condition, RISK-012 to RISK-014 |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G1 (auto) |
