# Phase 1 eval: Croc SoC (MLEM tapeout, IHP SG13G2)

Run: `evals/runs/round1/croc`. Score: **80.5 / 100**.

| Component | Weight | Ratio | Points |
| --- | --- | --- | --- |
| Gate checks (G0-G2) | 25 | 1.00 | 25.0 |
| Spec-category coverage | 10 | 1.00 | 10.0 |
| Spec value accuracy | 40 | 0.56 | 22.5 |
| Evidence tags | 10 | 0.80 | 8.0 |
| Trace matrix health | 15 | 1.00 | 15.0 |

- Gate checks: 23/23 pass.
- Failing checks: none.
- Covered categories: Process, Area, Clock, Power, Compute, Memory, Interfaces, Package, Debug, Software.
- Missing categories: none.
- Accuracy: 8 match, 2 within 2x over 16 scored rows.
- Untagged numbers: 4; docs/competition/scorecard.md: 4.
- Trace: 0 dangling, 0 uncovered MR, 0 orphan SPEC.
