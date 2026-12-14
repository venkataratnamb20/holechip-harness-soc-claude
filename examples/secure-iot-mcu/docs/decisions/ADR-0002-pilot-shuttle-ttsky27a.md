# ADR-0002: Pilot shuttle TTSKY27a with TTSKY27b as backup

- Status: Accepted
- Date: 2026-12-14
- Deciders: program-manager, product-manager; accepted by the example's product owner, who preset the shuttle at `/npu:init`
- Stage: S1
- Related: RISK-004, RISK-012, ADR-0001

## Context

The product owner preset the pilot shuttle to Tiny Tapeout TTSKY27a on Sky130. The shuttle-selection skill re-verified the programmes on 2026-12-14: TTSKY27a has a May 2027 submission deadline with shipping estimated for November 2027, and the dates are estimates [S1]. The pilot block of ADR-0001 needs GDS by 2027-04-15 [A1]. A backup on a different run or programme is required so that one slip does not stop the pilot.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Tiny Tapeout TTSKY27a, Sky130, fixed 2x2 | Same PDK; cheapest; dev kit; matches the preset | Deadline is a month, not a date; Sky130 tile price and chip terms not confirmed | [S1][S2]; weighted score 4.20 [A2] |
| B | Tiny Tapeout TTSKY27b, Sky130 | Same rules and flow as A; more schedule margin | Shipping estimated April 2028, about five months after A | [S1]; weighted score 3.95 [A2] |
| C | ChipFoundry chipIgnite CI2705, Sky130 | Packaged parts and a board; fixed dates | USD 14,950 for far more area than the block needs | [S3]; weighted score 3.00 [A2] |
| D | Tiny Tapeout TTIHP27a | Open now | Closes 2027-03-08, before GDS-ready; another PDK | [S1]; excluded |
| E (do nothing) | Pilot on FPGA only | No silicon cost | Leaves the NPU and AES datapaths unproven in silicon, against the preset | — |

## Decision

We choose A as primary and B as backup, as `score_options.py` ranks them (`docs/product-research/concept/shuttle-scores.toml`); the preset holds and the state needs no change. C remains the fallback if both Tiny Tapeout Sky130 runs slip.

## Consequences

- Positive: lowest-cost silicon on the project PDK; backup on the same flow.
- Negative and accepted trade-offs: TTSKY27a's deadline has no fixed day; falling back to B delays pilot results by about five months [S1].
- Follow-ups: re-read the runs page monthly and the calculator before submission (RISK-004, RISK-012); refresh this choice in S12.
- How to revisit: a fixed TTSKY27a date earlier than 2027-04-30, a change in Tiny Tapeout terms, or a cell area that no longer fits ADR-0001.

## Assumptions

- [A1] GDS-ready date 2027-04-15 from the program plan.
- [A2] Criterion weights and 1 to 5 scores as recorded in `shuttle-scores.toml` and `nre-cost-model.md`.

## Sources

- [S1] Tiny Tapeout, runs page, read 2026-12-14: TTSKY27a deadline May 2027, shipping estimated November 2027; TTSKY27b deadline September 2027, shipping estimated April 2028; TTIHP27a closes 2027-03-08; dates are estimates. https://www.tinytapeout.com/runs
- [S2] Tiny Tapeout customer FAQ, last updated 2025-09-29, read 2026-12-14: TTIHP25b EUR 50 per tile, Sky130 prices from the calculator. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S3] ChipFoundry home page, read 2026-12-14: chipIgnite USD 14,950 per tapeout; CI2705 commitment 2027-03-20, tapeout 2027-05-19, delivery 2027-11-03. https://chipfoundry.io/
