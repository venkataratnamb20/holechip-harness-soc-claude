# ADR-0002: Numeric formats of the matrix engine and control core

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect, product-manager
- Stage: S3
- Related: REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-PERF-001, WL-02, WL-13, COMP-arm-ethos-u85, COMP-ceva-neupro-nano-npn64

## Context

The workload catalogue quantises the tiny-ML models to INT8 and needs a 135M-class decoder within the host-memory bandwidth of a wearable [S1]. Licensed competitors offer INT8 weights with INT8 or INT16 activations, and 4-bit weights on the smallest Ceva block [S2]. Without a decision, the matrix engine's datapath width and the compiler's quantisation flow stay open.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | INT8 × INT8/INT16 with INT32 accumulate; INT4 weights as a Should; FP32 only in the scalar core | Matches the tiny-ML flow; INT4 halves decoder bandwidth; small datapath | INT4 needs compiler work | [S1][S2] |
| B | Add FP16 or BF16 in the matrix engine | Easier transformer porting | Larger, higher-energy datapath for always-on use | [A1] |
| C (do nothing) | INT8 only | Smallest | WL-13 needs 1.35 GB/s at INT8 [S1] | [S1] |

## Decision

We choose option A because it keeps the always-on datapath small while INT4 weights bring WL-13 within the 1.0 GB/s AXI budget.

## Consequences

- Positive: one integer datapath; the compiler targets standard post-training quantisation.
- Negative and accepted trade-offs: transformer layers that need floating point run on the vector unit or scalar core.
- Follow-ups: REQ-NUM-001 to REQ-NUM-003; ADR-0004 changes WL-13 to INT4 weights.
- How to revisit: WL-14 accuracy loss at INT4 above its target on the FPGA pilot.

## Assumptions

- [A1] Judgement: a floating-point MAC costs several times the area and energy of an INT8 MAC at the same node.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r2 (2026-12-14).
- [S2] Project file `docs/competition/competitors.md`, revision r1 (2026-12-14).
