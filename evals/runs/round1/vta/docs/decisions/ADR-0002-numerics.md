# ADR-0002: Default numerics

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect (draft); user agreement pending
- Stage: S3
- Related: REQ-NUM-001, REQ-NUM-002, SPEC-009, SPEC-505, WL-04

## Context

The first networks are ResNet-class CNNs (WL-01 to WL-06) [S1]. The DSP slices of the target device do one wide multiply each; two INT8 multiplies can share a slice [A1]. Data types must stay parameters (MR-004).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | 8-bit inputs and weights, 32-bit accumulators by default; widths as parameters | Fits 256 MACs into the DSP budget; common quantised format | Accuracy must be checked per network (WL-04) | [S1], ppa-budget.md |
| B | 16-bit fixed point | Easier accuracy | Halves the MAC count in the same DSP budget | ppa-budget.md |
| C | Binarised weights | Very high throughput | Network-specific; COMP-xilinx-research-finn already covers it | competitors.md |

## Decision

We choose option A because it gives the largest general GEMM core that fits the board and keeps other widths available as parameters.

## Consequences

- Positive: 256 MACs per cycle within the DSP budget.
- Negative and accepted trade-offs: networks need INT8 quantisation (WL-04).
- Follow-ups: S4 confirms WL-04 accuracy.
- How to revisit: WL-04 fails at INT8.

## Assumptions

- [A1] Two INT8 multiplies per DSP slice, as in ppa-budget.md assumption A2.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1.
