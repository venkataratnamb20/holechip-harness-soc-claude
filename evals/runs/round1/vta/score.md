# Phase 1 eval: VTA (Versatile Tensor Accelerator, default Pynq config)

Run: `evals/runs/round1/vta`. Score: **92.4 / 100**.

| Component | Weight | Ratio | Points |
| --- | --- | --- | --- |
| Gate checks (G0-G2) | 25 | 1.00 | 25.0 |
| Spec-category coverage | 10 | 1.00 | 10.0 |
| Spec value accuracy | 40 | 0.86 | 34.4 |
| Evidence tags | 10 | 0.80 | 8.0 |
| Trace matrix health | 15 | 1.00 | 15.0 |

- Gate checks: 23/23 pass.
- Failing checks: none.
- Covered categories: Compute, Numerics, Memory, Interfaces, Clock, Process, Software.
- Missing categories: none.
- Accuracy: 15 match, 1 within 2x over 18 scored rows.
- Untagged numbers: 4; docs/competition/scorecard.md: 4.
- Trace: 0 dangling, 0 uncovered MR, 0 orphan SPEC.
