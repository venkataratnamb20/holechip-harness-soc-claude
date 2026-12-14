# ADR-0004: Sleep and radio-current targets raised to parity with the volume parts

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, product-manager; accepted by the example's product owner
- Stage: S3
- Related: MR-019, PR-017, PR-018, PR-019, REQ-PWR-004, REQ-PWR-005, REQ-PWR-006, RISK-015, COMP-nordic-semiconductor-nrf54l15

## Context

The S1 MRD scope set sleep at 2.0 µA, RX at 4.5 mA and TX at 5.5 mA at 0 dBm [S1]. The S2 scorecard showed these trail every volume Bluetooth LE part: the nRF54L15 lists 0.7 µA sleep, 3.4 mA RX and 4.8 mA TX at 3 V [S2], and SIM-1 scored 3.5 against 10 on sleep and radio power [S3]. The MRD (frozen at G1) added MR-019, battery life no worse than the incumbent, as a `Must`; the business case made parity a G2 condition for the production track [S3]. No workload (`WL-`) target changes, and the MRD rows stay as they are; only the S3 targets move.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Keep the S1 targets (2.0 µA, 4.5 mA, 5.5 mA) | Easier on a licensed radio IP at 40 nm | Breaks MR-019; battery life worse than the incumbent | [S1][S2] |
| B | Parity: sleep 1.0 µA, RX 3.5 mA, TX 4.7 mA (RX plus TX 8.2 mA, equal to the nRF54L15) | Meets MR-019 and the business-case condition | Tight on a 40 nm node; needs a low-power radio IP and careful retention design | [S2][S3]; ppa-budget RX and TX trees |
| C | Lead: sleep 0.7 µA, RX 3.0 mA, TX 4.0 mA | Would create a scorecard lead | No evidence a licensed radio IP at 40 nm reaches it; a target the product cannot back would be wishful scoring | [S2] |

## Decision

We choose B. It is the lowest target that meets MR-019, and the budget trees close with small headroom (RX 0.025 mA, TX 0.265 mA, sleep 0 µW after margins), which shows how tight it is without pretending to a lead.

## Consequences

- Positive: SIM-1 is no longer behind on battery life; the business-case G2 condition holds.
- Negative and accepted trade-offs: radio-IP and node choice in S4 must meet these values; the targets are `Low` confidence until a vendor quote and model back them (RISK-015).
- Follow-ups: PR-017 to PR-019, REQ-PWR-004 to REQ-PWR-006, the power-state table and spec rows SPEC-015 to SPEC-017 carry the new values.
- How to revisit: a radio-IP quote or S4 model that cannot reach 3.5 mA RX, 4.7 mA TX or 1.0 µA sleep on the chosen node; then the production track is re-scoped, per the business case.

## Sources

- [S1] Project file `docs/product-research/concept/mrd.md`, version 1.0: MVP scope rows for radio current and sleep; MR-019.
- [S2] Nordic Semiconductor, nRF54L15 product page, read 2026-12-14: 3.4 mA RX and 4.8 mA TX at 3 V and 0 dBm; 0.7 µA to 2.9 µA sleep. https://www.nordicsemi.com/Products/nRF54L15
- [S3] Project files `docs/product-research/competition/scorecard.md` and `docs/product-research/concept/business-case.md`, version 1.0: scores and the G2 production condition.
