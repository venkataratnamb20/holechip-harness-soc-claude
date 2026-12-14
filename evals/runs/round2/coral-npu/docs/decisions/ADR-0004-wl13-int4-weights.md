# ADR-0004: WL-13 weight precision changed from INT8 to INT4

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, product-manager
- Stage: S3
- Related: WL-13, WL-14, REQ-MEM-002, REQ-NUM-002, REQ-PERF-004, ADR-0002

## Context

S3 back-propagation. WL-13 (135M-class decoder, 10 tokens/s) streams all weights from host memory every token [S1]. Old value: INT8 weights, which need 135 M × 1 byte × 10 tokens/s = 1.35 GB/s [S1]. The AXI read budget in ppa-budget.md is 1.0 GB/s (REQ-MEM-002) [S2], so the old value does not fit.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | New value: INT4 weights, INT16 activations (0.68 GB/s) | Fits the budget with margin; no extra memory | Accuracy loss to check (WL-14) | [S1][S2] |
| B | Keep INT8 and lower the target to 7 tokens/s | No quantisation change | Below readable speed | [A1] |
| C (do nothing) | Keep INT8 at 10 tokens/s | none | Breaks REQ-MEM-002 | [S2] |

## Decision

We choose option A: WL-13 and WL-14 weight precision changes from INT8 (old) to INT4 (new), because it keeps 10 tokens/s within the 1.0 GB/s read budget.

## Consequences

- Positive: REQ-PERF-004 is feasible on the AXI budget.
- Negative and accepted trade-offs: WL-14 perplexity target must hold at INT4.
- Follow-ups: workload-catalogue.md r2 (product-manager); REQ-NUM-002.
- How to revisit: WL-14 fails at INT4 on the pilot.

## Assumptions

- [A1] Judgement: below about 10 tokens/s text output feels slow on a watch.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r2 (2026-12-14).
- [S2] Project file `docs/requirements/ppa-budget.md`, revision 0.1 (2026-12-14).
