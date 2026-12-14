# ADR-0002: Pilot shuttle and PDK

- Status: Accepted
- Date: 2026-12-14
- Deciders: program-manager, product-manager; the product owner preset Sky130 and TTSKY27a at `/npu:init`, which this decision confirms
- Stage: S1
- Related: RISK-004, RISK-009, ADR-0001, IDEA-01

## Context

The pilot must prove the CN-4K compute element bit-exact on silicon before the 2028 licensing talks [A1], inside the fixed 4x2 tile (ADR-0001). The state presets the Sky130 PDK and the TTSKY27a shuttle; this ADR checks that choice against the live options. On 2026-12-14 no Sky130 Tiny Tapeout run is open: TTSKY27a is planned with a May 2027 deadline and November 2027 estimated shipping, and TTSKY27b with a September 2027 deadline and April 2028 shipping [S1]. The planned GDS-ready date is 2027-04-15 [A1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Tiny Tapeout TTSKY27a, Sky130, 4x2 tiles | Matches the state PDK and tile; about EUR 560 for 8 tiles [S2][A2]; chips on a dev kit | Planned run with no fixed day; Tiny Tapeout cancelled TT10 [S1] | Score 4.35 [A3] |
| B | Tiny Tapeout TTSKY27b, Sky130, 4x2 tiles | Same design and cost; more schedule margin | Silicon about five months later (April 2028 shipping) [S1] | Score 4.25 [A3] |
| C | ChipFoundry chipIgnite CI2705, Sky130 | Different programme; 100 QFN parts; commitment 2027-03-20, tapeout 2027-05-19, delivery 2027-11-03 [S3] | USD 14,950 for far more area than the pilot uses [S3] | Score 3.45 [A3] |
| D | Tiny Tapeout TTIHP27a, IHP SG13G2 | Open now | Closes 2027-03-08, before the GDS-ready date; different PDK [S1]; IHP chips are on loan and cannot be sold [S4] | Excluded |
| E (do nothing) | No pilot silicon | Saves about USD 270 K | Licensees see no silicon proof of the datapath | NRE model |

## Decision

We choose option A, TTSKY27a on Sky130, with TTSKY27b as the backup run and chipIgnite CI2705 as the different-programme fallback, because A scores highest on deadline fit, delivery date and cost and matches the state PDK and fixed tile.

## Consequences

- Positive: no state change is needed (`pdk` sky130, `shuttle` TTSKY27a); the pilot costs about USD 270 K, almost all people [A4].
- Negative and accepted trade-offs: the TTSKY27a deadline is a month, not a date; the backup run shares the programme risk.
- Follow-ups: RISK-004 (shuttle date) and RISK-009 (single programme) in the risk register; re-verify the runs page monthly and the tile price on the calculator when TTSKY27a opens.
- How to revisit: TTSKY27a slips past June 2027, Tiny Tapeout cancels a Sky130 run, or the tile price changes by more than a factor of two.

## Assumptions

- [A1] Plan dates set by the product owner: GDS ready 2027-04-15; pilot silicon wanted before the 2028 licensing talks.
- [A2] Sky130 digital tiles priced like the 70 EUR per tile on the Tiny Tapeout analog specs page [S2]; confirm on the calculator.
- [A3] Weighted scores from `docs/product-research/concept/shuttle-scores.toml` (weights and 1 to 5 scores are team judgements).
- [A4] Pilot NRE from `docs/product-research/concept/nre-cost-model.md`, scenario `pilot-ttsky27a`.

## Sources

- [S1] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTSKY27a deadline May 2027, shipping November 2027; TTSKY27b deadline September 2027, shipping April 2028; TTIHP27a closes 2027-03-08; TT10 cancelled; dates are estimates. https://www.tinytapeout.com/runs
- [S2] Tiny Tapeout, Analog specs page, retrieved 2026-12-14: each tile is 70 EUR. https://tinytapeout.com/specs/analog/
- [S3] ChipFoundry home page, retrieved 2026-12-14: chipIgnite USD 14,950 per tapeout, up to 15 mm², 38 IOs, 100 QFN parts or bare die; CI2705 commitment 2027-03-20, tapeout 2027-05-19, delivery 2027-11-03. https://chipfoundry.io/
- [S4] Tiny Tapeout customer FAQ, last updated 2025-09-29, retrieved 2026-12-14: on IHP runs chips can only be loaned for up to two years, not bought; Sky130 chips ship worldwide. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
