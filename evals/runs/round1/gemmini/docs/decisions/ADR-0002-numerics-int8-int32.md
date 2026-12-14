# ADR-0002: Numerics of the default configuration

- Status: Proposed
- Date: 2026-12-14
- Deciders: chief-architect
- Stage: S3
- Related: REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, SPEC-008, COMP-nvidia-nvdla-2048-mac, COMP-google-edge-tpu

## Context

The default configuration must run full CNNs and a transformer encoder end to end with accuracy close to FP32 (MR-008) inside a 1.5 mm2 [A1] area cap. The open and commercial references quote INT8 as their headline precision (competitors.md).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | INT8 inputs and weights, 32-bit accumulation, per-layer scaling back to INT8 | Small PEs; matches references; well-known accuracy | Needs quantisation in the software flow | COMP-nvidia-nvdla-2048-mac, COMP-google-edge-tpu |
| B | FP16 or bfloat16 inputs with FP32 accumulation | No quantisation step | Several times larger PEs at the same area [A2] | [A2] |
| C | INT8 plus optional FP32 in the generator, default INT8 | Research flexibility | More verification in S5 | [A2] |

## Decision

We choose option A for the default configuration and keep the data types as generator parameters (option C) for research configurations, because A fits the area cap and matches the references' precision.

## Consequences

- Positive: smallest PE; comparable with the S2 references.
- Negative: the software stack must quantise models (REQ-NUM-003 checks accuracy).
- Follow-ups: REQ-NUM-001 to REQ-NUM-003; S4 checks accumulator overflow for the deepest reductions.
- How to revisit: if WL-02 or WL-06 accuracy misses its tolerance in simulation.

## Assumptions

- [A1] Area cap from REQ-AREA-001.
- [A2] Floating-point multipliers are several times larger than INT8 multipliers in the same node; general design judgement.

## Sources

- None external; see `docs/competition/competitors.md` for the COMP- rows.
