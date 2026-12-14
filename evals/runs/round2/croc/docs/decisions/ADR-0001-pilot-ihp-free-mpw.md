# ADR-0001: First chip on the IHP Free MPW (SG13G2); chipIgnite on SKY130 as backup

- Status: Proposed
- Date: 2026-12-14 (as-of 2024-06-30)
- Deciders: product-manager (drafted), chief-architect (to accept)
- Stage: S1
- Related: IDEA-01, WL-09, RISK-007, RISK-008

## Context

The brief requires an open 130 nm-class PDK on a low-cost shuttle, a small-die offer, a low-cost standard package and an academic budget. The die estimate is about 2.0 mm² [A1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | IHP Free MPW, SG13G2 | No silicon charge; open-source terms; small dies preferred | Bare dies; next date not published at the as-of date | nre-cost-model.md, option A |
| B | Efabless chipIgnite, SKY130 | Packaged parts and boards | USD 9,750 seat; fixed harness takes the pads | option B |
| C | Europractice mini@sic, SG13G2 | Established service | Paid; price unverified | option C |

## Decision

Option A, ranked first by the shuttle-selection script (3.60 against 3.45 for B) [A2]; B is the backup on a different programme and PDK.

## Consequences

- Packaging of bare dies is our job (RISK-008); a missed free-MPW date moves the course round to B (RISK-007).
- The margin between A and B is small; revisit if free area is refused.

## Assumptions

- [A1] Die-size estimate in nre-cost-model.md.
- [A2] Scores and weights in docs/business/shuttle-scores.toml.

## Sources

- None beyond the project files named above.
