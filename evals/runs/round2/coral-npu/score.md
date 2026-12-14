# Phase 1 eval: Coral NPU (base design)

Run: `evals/runs/round2/coral-npu`. Score: **82.1 / 100**.

| Component | Weight | Ratio | Points |
| --- | --- | --- | --- |
| Gate checks (G0-G2) | 25 | 1.00 | 25.0 |
| Spec-category coverage | 10 | 1.00 | 10.0 |
| Spec value accuracy | 40 | 0.55 | 22.1 |
| Evidence tags | 10 | 1.00 | 10.0 |
| Trace matrix health | 15 | 1.00 | 15.0 |

- Gate checks: 23/23 pass.
- Failing checks: none.
- Covered categories: Compute, Numerics, Memory, Interfaces, Power, Debug, Software, Security, Process, Clock, Area.
- Missing categories: none.
- Accuracy: 10 match, 1 within 2x over 19 scored rows.
- Untagged numbers: 0.
- Trace: 0 dangling, 0 uncovered MR, 0 orphan SPEC.
