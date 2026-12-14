# ADR-0002: Numerics

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect (draft); user agreement pending
- Stage: S3
- Related: REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, SPEC-010, WL-01 to WL-13, RISK-010

## Context

The catalogue's audio, vision and sensing models run at INT8 [S1]; the small language model uses INT4 weights to cut external memory traffic of about 135 MB per token [S1]; some operators of transformer models do not quantise cleanly and must still run on the NPU (REQ-NUM-007).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | INT8 datapath with 32-bit accumulation, INT4 weight unpacking, RISC-V single-precision float on the scalar core | Covers every catalogue workload; FP fallback keeps every operator on chip | INT4 adds unpack logic | WL-01 to WL-13 [S1]; COMP-ceva-neupro-nano-npn64 offers 4-bit weights [S2] |
| B | INT8 only | Smallest datapath | WL-08 memory traffic doubles; WL-10 energy target at risk | [S1] |
| C (do nothing) | Leave numerics to S4 | No early commitment | SRS and spec sheet cannot state data types | — |

## Decision

We choose option A because it is the smallest set that keeps every `Must` workload on the NPU and keeps the small language model inside its energy target.

## Consequences

- Positive: one datapath for all catalogue workloads; competitive with 4-bit weight support [S2].
- Negative and accepted trade-offs: INT4 accuracy must be proven per model (WL-11).
- Follow-ups: S4 numerics study on WL-11 and WL-13 accuracy.
- How to revisit: an accuracy row that fails at INT8 or INT4.

## Assumptions

- [A1] None beyond the catalogue's own.

## Sources

- [S1] Project file `docs/business/workload-catalogue.md`, revision r1.
- [S2] Project file `docs/competition/competitors.md`, revision r1.
