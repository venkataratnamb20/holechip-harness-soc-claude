# Phase 1 eval: NVDLA (nv_small)

Run: `evals/runs/round1/nvdla-small`. Score: **80.1 / 100**.

| Component | Weight | Ratio | Points |
| --- | --- | --- | --- |
| Gate checks (G0-G2) | 25 | 1.00 | 25.0 |
| Spec-category coverage | 10 | 1.00 | 10.0 |
| Spec value accuracy | 40 | 0.57 | 22.6 |
| Evidence tags | 10 | 0.75 | 7.5 |
| Trace matrix health | 15 | 1.00 | 15.0 |

- Gate checks: 23/23 pass.
- Failing checks: none.
- Covered categories: Compute, Numerics, Memory, Interfaces, Area, Power, Clock, Process, Software.
- Missing categories: none.
- Accuracy: 11 match, 4 within 2x over 23 scored rows.
- Untagged numbers: 5; docs/competition/scorecard.md: 4; docs/requirements/target-spec-sheet.md: 1.
- Trace: 0 dangling, 0 uncovered MR, 0 orphan SPEC.
