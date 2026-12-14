# Business case: AVS-1 automotive front-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-BUSINESS-CASE | 0.1 | Draft | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source below is dated on or before it.
**Decision requested at:** G1 Concept approval. Business model `commercial`: chips sold to Tier-1 suppliers.

## Problem

Every new car sold in the EU has had to carry lane keeping and automated braking since 7 July 2024 [S7], and FMVSS No. 127 makes AEB standard on all new US light vehicles by September 2029 [S7]. Tier-1s build these functions into a windscreen front camera. They either buy a closed vision system from the incumbent, which supplies about 40 million new vehicles a year [S8], or an open SoC sized for multi-camera duty, such as an 8-TOPS, 827-pin part [S9]. A Tier-1 that wants to own its perception software in an entry single-camera product has no right-sized, safety-qualified open SoC (IDEA-01) [S1].

## Solution

AVS-1 is a single-front-camera vision SoC sold to Tier-1s: one 4-lane MIPI CSI-2 camera input, an HDR image pipeline, a 4-TOPS INT8 CNN engine, two application cores and a lockstep safety island, built as an ISO 26262 ASIL B safety element out of context and qualified to AEC-Q100 Grade 2 [S1]. It runs the AEB detection, lane, traffic-sign and image-pipeline workloads WL-01 to WL-11 at 30 frames/s with a 50 ms worst-case perception latency [S2]. The plan has two steps: a GF180MCU pilot tile on Tiny Tapeout TTGF27a that proves the safety datapath bit-exact (WL-12, WL-13) [S2][S4], then the production SoC on a 16 nm automotive node on the deferred commercial track [S4]. The pilot route is recorded in ADR-0001 [S6].

## MVP scope

The first product is a scaled-down front-camera SoC, declared in the ideation [S1] and carried into the MRD. The scale saves NRE and unit cost and keeps everything a Tier-1's safety case needs:

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Peak CNN compute | EyeQ6 Lite 5 TOPS INT8; TDA4VM 8 TOPS INT8 [S1] | 4 TOPS INT8 [S1] | 80% and 50% of the references [S1] | Sized to one camera's networks; saves engine area and power, gives up multi-camera headroom [S1][S2] |
| Camera inputs | 8 MP front camera; three CSI-2 ports [S1] | One 4-lane CSI-2 input, up to 2.6 MP [S1] | One camera, about a third of the pixels [S1] | Saves pins, PHY IP and ISP area; gives up long-range detection at 8 MP [S1] |
| Image signal processor | Up to 480 MPixel/s [S1] | At least 80 MPixel/s with HDR [S1] | About a sixth [S1] | One sensor at 30 frames/s [S1][S2] |
| Application CPU | Two Cortex-A72 at 2.0 GHz; four Cortex-A53 at 1 GHz [S1] | Two Cortex-A55-class at 1.2 GHz [S1] | Half the cores of the smaller reference [S1] | Post-processing for one camera only [S1] |
| Safety island, ASIL, temperature grade | Lockstep Cortex-R52; ASIL B to C; AEC-Q100 Grade 2 [S1] | Lockstep island; ASIL B; Grade 2 [S1] | Kept | A Tier-1 will not buy without them [S1] |
| External memory | LPDDR4 up to 4266 MT/s, 32-bit, inline ECC [S1] | LPDDR4/4X up to 3200 MT/s, 32-bit, inline ECC [S1] | 75% of the data rate [S1] | Fits the single-camera traffic [S2] |
| Video encode | H.264 up to 8MP30 [S1] | Removed [S1] | Removed | Not an entry front-camera function [S1] |

## Why now

- **Mandates have arrived.** The EU rules apply to every new vehicle since July 2024 [S7] and the US AEB rule applies by September 2029 [S7], so front cameras become standard fit rather than an option.
- **The processor market is growing.** Yole puts ADAS processors at about USD 4 B in 2024 and ADAS and safety processors at USD 12.3 B by 2030, a 19% CAGR [S3].
- **The pilot route is affordable.** Tiny Tapeout runs GF180MCU shuttles, with TTGF27a planned for April 2027 [S4], so the safety datapath can be proven in silicon for about USD 0.3 M including people [S4].
- **Buyers want a second source.** One vendor holds 36% of the total ADAS market [S3]; carmakers and Tier-1s seek alternatives, and newer open SoCs are only now targeting entry NCAP and GSR2 cameras [S10].

## Market

Model year 2026 [S3]: light-vehicle front-camera SoC TAM USD 1.11 B, SAM USD 443.63 M, SOM by year 3 after SOP USD 4.44 M to 17.75 M with a base of USD 8.87 M (about 444 thousand chips a year); heavy-truck add-on TAM USD 54.60 M and SOM USD 655.21 K [S3]. Confidence: Medium for TAM, Low for SAM and SOM [S3].

## Competition summary

S1 draft from the team's research: the open front-camera SoCs in the field include the TI TDA4 family (8 TOPS INT8, 16 nm, ASIL D MCU domain and ASIL B main domain [S9]) and the Ambarella CV2FS (ASIL C, AEC-Q100 Grade 2, ISP up to 480 MPixel/s [S11]); the closed incumbent's front-camera part is the EyeQ6 Lite (5 TOPS INT8, 7 nm, ASIL-B [S12]); Renesas' R-Car V4M targets entry ADAS cameras at up to 17 TOPS and about 5 W [S10]. S2 completes this section from `docs/product-research/competition/competitive-brief.md` and the weighted totals in `docs/product-research/competition/scorecard.md`.

## Costs

| Item | Value | Source |
| --- | --- | --- |
| Pilot NRE, TTGF27a | USD 303.11 K [S4] | NRE model, `pilot-ttgf27a` |
| Pilot NRE, wafer.space alternative | USD 463.62 K [S4] | NRE model, `pilot-wafer-space-gf180` |
| Production NRE, 16 nm, deferred track | USD 26.16 M to 36.88 M, base USD 31.03 M [S4] | NRE model, sensitivity; estimates except the mask set |
| Unit economics, production SoC | ASP USD 20, unit cost USD 8, margin USD 12 [S4] | NRE model, economics block |
| Break-even | 2,585,917 units [S4] | NRE model |

## Value scenarios

Arithmetic: units a year = year-3 SOM ÷ ASP USD 20; gross profit a year = units × USD 12 margin; years to recover = base production NRE USD 31.03 M ÷ gross profit [S3][S4]. The scenarios ignore the cost of capital, price erosion and the ramp before year 3 [A1]; revenue starts at SOP in 2031, about 3 years after design-in [S3][A2], and the platform life is about 7 years [S3][A2].

| Scenario | SOM in the third year after SOP | Units a year | Gross profit a year | Years to recover production NRE |
| --- | --- | --- | --- | --- |
| Low (1% share) | USD 4.44 M [S3] | 222 K [S3][S4] | USD 2.66 M [S3][S4] | 11.7 [S3][S4][A1] |
| Base (2% share) | USD 8.87 M [S3] | 444 K [S3][S4] | USD 5.32 M [S3][S4] | 5.8 [S3][S4][A1] |
| High (4% share) | USD 17.75 M [S3] | 887 K [S3][S4] | USD 10.65 M [S3][S4] | 2.9 [S3][S4][A1] |

Over the 7-year platform life with the market-sizing ramp, base-case volume is about 2.55 million chips [S4], just under the 2.59 million break-even [S4]: the base case does not pay back within one platform life. The high case does, and so does the base case with a second platform award or an ASP above USD 20 [S3][S4].

## Risks

Top risks, kept in `docs/program/risk-register.md` [S5]:

- RISK-010: production NRE recovered only near the end of the platform life at the base ASP and share.
- RISK-007: the ISO 26262 safety case and AEC-Q100 qualification exceed what a scaled-down program staffs.
- RISK-001: the open PDK cannot show production performance; the pilot proves the datapath, not the product.
- RISK-008: the TTGF27a deadline is a planned month only; TTGF27b is the backup.
- RISK-011: no night pedestrian dataset yet for the AEB recall workload.

## S2 refresh

Filled by `/npu:compete` after the scorecard exists.

## Recommendation

**Go** for the pilot and **Go with conditions** for the production track.

- **Pilot (GF180MCU, TTGF27a):** Go. It costs USD 303.11 K [S4] and retires the safety-datapath risk (lockstep, ECC, bit-exact INT8) before the production mask set.
- **Production (16 nm, deferred track):** Go with conditions, each checked at the named gate:
  1. At G1: the S2 scorecard shows AVS-1 differentiated against the open single-camera SoCs on at least one weighted criterion beyond price, with `COMP-` evidence.
  2. At G2: the target spec sheet holds the 4-TOPS [S1], 2.5 W-class [A3] single-camera envelope with ASIL B and AEC-Q100 Grade 2 rows, so the unit cost of USD 8 [S4] stays credible.
  3. Before the production commitment (deferred-track gate): at least two Tier-1 engagements support an ASP of USD 20 or more and a share path to the high case [S3], and IP, EDA and qualification quotes bring the production NRE to USD 31 M or less [S4].
  4. Before the production commitment: TTGF27a silicon passes WL-12 (bit-exact) and WL-13 (all injected faults detected) [S2].

## Sources

- [S1] Project file `docs/product-research/concept/ideation.md`, version 0.2: IDEA-01 pursued; MVP scope against EyeQ6 Lite (5 TOPS INT8), TDA4VM (8 TOPS INT8, two Cortex-A72 at 2.0 GHz, LPDDR4 up to 4266 MT/s) and CV2FS (ISP 480 MPixel/s, three CSI-2 ports, four Cortex-A53 at 1 GHz, H.264 8MP30); MVP 4 TOPS INT8, one 2.6 MP camera, 80 MPixel/s ISP, two Cortex-A55-class at 1.2 GHz, LPDDR4/4X 3200 MT/s.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.1: WL-01 to WL-13, 30 frames/s, 50 ms 99.9th-percentile perception latency.
- [S3] Project file `docs/product-research/concept/market-sizing.md`, version 0.1: TAM, SAM, SOM and sensitivity; SOP 2031, 7-year platform life; Yole ADAS processor figures (USD 4 B in 2024, USD 12.3 B by 2030 at 19% CAGR, Mobileye 36%).
- [S4] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.2: pilot and production scenarios, sensitivity, economics (ASP USD 20, unit cost USD 8), break-even 2,585,917 units, cumulative base volume about 2.55 million; TTGF27a planned for April 2027.
- [S5] Project file `docs/program/risk-register.md`, version 0.2.
- [S6] Project file `docs/decisions/ADR-0001-pilot-shuttle-ttgf27a.md`.
- [S7] Regulations as cited in market sizing: European Commission news of 2024-07-05 (EU General Safety Regulation from 7 July 2024), https://single-market-economy.ec.europa.eu/news/mandatory-drivers-assistance-systems-expected-help-save-over-25000-lives-2038-2024-07-05_en; NHTSA FMVSS No. 127 press release of 2024-04-29 (by September 2029), https://www.nhtsa.gov/press-releases/nhtsa-fmvss-127-automatic-emergency-braking-reduce-crashes
- [S8] Axios, "Mobileye faces new competition as cars get smarter", 2026-11-25, read 2026-12-14: roughly 40 million new vehicles a year. https://axios.com/2026/11/25/mobileye-faces-new-competition-as-cars-get-smarter
- [S9] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14: 8 TOPS, 16 nm, 827-pin FCBGA, ASIL D MCU and ASIL B main domains. https://www.ti.com/product/TDA4VM-Q1
- [S10] Renesas, "Renesas Leads ADAS Innovation with Power-Efficient 4th-Generation R-Car Automotive SoCs", 2024-09-24, read 2026-12-14: R-Car V4M up to 17 TOPS, about 5 W in an 8 MP smart camera, for entry ADAS, NCAP and GSR2; mass production Q1 2026. https://www.renesas.com/en/about/newsroom/renesas-leads-adas-innovation-power-efficient-4th-generation-r-car-automotive-socs
- [S11] Ambarella, CV2FS product brief, November 2022, read 2026-12-14: ASIL C, AEC-Q100 Grade 2, ISP up to 480 MPixel/s. https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf
- [S12] Mobileye, EyeQ chip page and EyeQ6 Lite launch news of 2024-04-17, read 2026-12-14: 5 DL TOPS (int8), 7 nm, ASIL-B. https://www.mobileye.com/technology/eyeq-chip/

## Assumptions

- [A1] Method: simple payback on gross profit at year-3 volume, ignoring cost of capital, price erosion and the ramp; rounded to two or three significant digits.
- [A2] Program timeline shared with market sizing: production samples 2029, SOP 2031, about 7 years of platform production.
- [A3] Typical SoC power class of 2.5 W at the reference workload: the product team's envelope for a passively cooled windscreen camera; S3 sets the spec value.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: problem, solution, MVP scope, market, costs, value scenarios, risks and recommendation; S2 refresh pending |
