# Phase 1 eval: OpenTitan Earl Grey (discrete chip, earlgrey_1.0.0)

Run: `evals/runs/round1/opentitan-earlgrey`. Score: **86.3 / 100**.

| Component | Weight | Ratio | Points |
| --- | --- | --- | --- |
| Gate checks (G0-G2) | 25 | 1.00 | 25.0 |
| Spec-category coverage | 10 | 1.00 | 10.0 |
| Spec value accuracy | 40 | 0.71 | 28.3 |
| Evidence tags | 10 | 0.80 | 8.0 |
| Trace matrix health | 15 | 1.00 | 15.0 |

- Gate checks: 23/23 pass.
- Failing checks: none.
- Covered categories: Compute, Memory, Clock, Security, Interfaces, Debug, Power.
- Missing categories: none.
- Accuracy: 8 match, 1 within 2x over 12 scored rows.
- Untagged numbers: 4; docs/competition/scorecard.md: 4.
- Trace: 0 dangling, 0 uncovered MR, 0 orphan SPEC.
