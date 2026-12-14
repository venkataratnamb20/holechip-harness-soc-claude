# ADR-0002: Production node 16 nm FinFET automotive; pilot on GF180MCU

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, product-manager; accepted by the example's product owner
- Stage: S3
- Related: REQ-PROC-001, REQ-PROC-003, REQ-AREA-001, REQ-PWR-002, RISK-013, RISK-015, ADR-0001

## Context

The production AVS-1 needs 4 TOPS INT8 at no more than 2.0 W typical (2 TOPS/W) [A1], a die of at most 25 mm² [A1] and a unit cost of about USD 8 [A1]. The front-camera references are built on 16 nm (TDA4 family) [S1], 10 nm (CV2FS) [S2] and 7 nm (EyeQ6 Lite, R-Car V4M) [S3][S4]. Mask sets cost about USD 1.0 M at 28 nm and USD 1.8 M at 16 nm [S5]. The pilot runs on GF180MCU through Tiny Tapeout (ADR-0001).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | 16 nm FinFET automotive | Node of the TDA4 family; mask set USD 1.8 M; FinFET leakage control for a 2 W budget | Efficiency below 7 nm parts | [S1][S5] |
| B | 28 nm planar | Mask set about USD 1.0 M | 2 TOPS/W at 125 °C junction unlikely; larger die | [S5] |
| C | 7 nm FinFET | Matches EyeQ6 Lite and R-Car V4M efficiency | Mask and IP cost well above the USD 31 M production NRE; overkill for 4 TOPS | [S3][S4] |

## Decision

We choose option A, 16 nm FinFET with an automotive qualification flow, because it is the cheapest node that can plausibly meet 2 TOPS/W [A1] and keeps the production NRE near the USD 31 M of the NRE model [A2]. The pilot stays on GF180MCU (ADR-0001), which proves function, not production PPA.

## Consequences

- Positive: mature automotive IP ecosystem at 16 nm (LPDDR4X, MIPI D-PHY, Cortex-R52 class cores).
- Negative and accepted trade-offs: AVS-1 trails 7 nm competitors on TOPS/W (RISK-013); no 16 nm density anchor was readable, so area leaves are Low confidence (RISK-015).
- Follow-ups: S4 power and area model at 16 nm; foundry quote before the production commitment.
- How to revisit: the S4 model shows more than 2.0 W typical at 4 TOPS, or a 12 nm option at a similar mask cost.

## Assumptions

- [A1] Targets from the SRS: REQ-PWR-002, REQ-AREA-001, REQ-PROC-002.
- [A2] Production NRE base of USD 31.03 M from `docs/product-research/concept/nre-cost-model.md` (1.0).

## Sources

- [S1] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14: 16-nm FinFET. https://www.ti.com/product/TDA4VM-Q1
- [S2] Ambarella, CV2FS product brief, November 2022: 10 nm. https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf
- [S3] Mobileye, EyeQ chip page, read 2026-12-14: EyeQ 6 Lite 7 nm. https://www.mobileye.com/technology/eyeq-chip/
- [S4] Renesas, 4th-generation R-Car press release, 2024-09-24: R-Car V4M 7-nm. https://www.renesas.com/en/about/newsroom/renesas-leads-adas-innovation-power-efficient-4th-generation-r-car-automotive-socs
- [S5] Silicon Analysts, wafer pricing by node, last updated Aug 2026, read 2026-12-14: mask set USD 1M (TSMC 28 nm), USD 1.8M (TSMC 16 nm). https://siliconanalysts.com/data/wafer-pricing
