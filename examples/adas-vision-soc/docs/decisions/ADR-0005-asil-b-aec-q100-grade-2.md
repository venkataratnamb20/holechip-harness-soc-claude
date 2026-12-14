# ADR-0005: ASIL B safety element out of context and AEC-Q100 Grade 2

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, product-manager; accepted by the example's product owner
- Stage: S3
- Related: REQ-SAF-001 to REQ-SAF-016, MR-008, MR-009, RISK-007

## Context

The front-camera SoCs on the market are rated ASIL-B (EyeQ6 Lite) [S1], ASIL C (CV2FS) [S2] and ASIL D MCU domain with ASIL B main domain (TDA4VM) [S3]; the open references qualify to AEC-Q100 Grade 2 [S2]. ISO 26262-5 sets SPFM ≥ 90%, LFM ≥ 60% and PMHF ≤ 100 FIT for ASIL B, and 97%, 80% and 100 FIT for ASIL C [S4]. Grade 2 covers -40 °C to +105 °C ambient, Grade 1 -40 °C to +125 °C [S5].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | ASIL B SEooC with an ASIL D-capable lockstep island; Grade 2 | The class norm for front cameras; reachable for a first product | Two points behind TDA4VM's certified ASIL D MCU domain in the scorecard | [S1][S3][S4] |
| B | ASIL C SEooC; Grade 2 | Matches CV2FS | SPFM 97% and LFM 80% need more redundancy and area | [S2][S4] |
| C | ASIL B; Grade 1 | Wider temperature margin | Grade 1 is not the class norm for windscreen cameras; higher qualification cost | [S5] |

## Decision

We choose option A: AVS-1 supports safety goals SG-01 and SG-02 at ASIL B as a safety element out of context, with a dual-core lockstep safety island designed to ASIL D systematic capability, and qualifies to AEC-Q100 Grade 2 with junction temperatures up to 125 °C. Safety and qualification are not scaled for the MVP.

## Consequences

- Positive: FMEDA targets SPFM ≥ 90% and LFM ≥ 60% [S4] fit a first product; Grade 2 matches the class.
- Negative: no ASIL C or D perception path (PRD non-goal).
- Follow-ups: safety plan, FMEDA and safety manual from S4; external assessment budgeted in the NRE model.
- How to revisit: a Tier-1 hazard analysis allocates ASIL C or higher to the perception path.

## Sources

- [S1] Mobileye, "Mobileye EyeQ6 Lite Launches to Speed ADAS Upgrades Worldwide", 2024-04-17: ASIL-B. https://www.mobileye.com/news/mobileye-eyeq6-lite-launches-to-speed-adas-upgrades-worldwide/
- [S2] Ambarella, CV2FS product brief, November 2022: ASIL C, AEC-Q100 Grade 2. https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf
- [S3] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14. https://www.ti.com/product/TDA4VM-Q1
- [S4] Texas Instruments, SLOA294A, June 2020 – April 2024: ISO 26262-5 hardware metrics. https://ti.com/document-viewer/lit/html/SLOA294A/GUID-40C460D2-21F3-4B8D-B4D7-CBB0DD232B99
- [S5] All About Circuits, "What Designers Should Know About AEC-Q100", 2020-05-29. https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/
