# ADR-0004: NPU number formats INT8 with per-layer INT16, no INT4

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect; accepted by the example's product owner (the agent running this worked example; no user was present)
- Stage: S3
- Related: REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, SPEC-020, SPEC-021, WL-02, WL-04, COMP-rockchip-rv1106g3, COMP-hailo-15l

## Context

Every network row of the workload catalogue runs INT8 and must keep at least 97% of the FP32 mAP (WL-02, WL-04) [S1]. The RV1106 supports INT4, INT8 and INT16 [S2]; Hailo-15L keeps 97.4% of the float mAP on YOLO11n after quantisation [S3].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | INT8 operands, 24-bit or wider accumulators, INT16 activations per layer | Covers the WL accuracy floors with a fallback for sensitive layers; smallest MAC | No INT4 speed-up | [S1][S3] |
| B | A plus INT4 weights | Parity with RV1106 formats | Extra MAC modes and compiler work for small detectors whose weights already fit (2.6 M parameters) [S1] | [S1][S2] |
| C | INT8 only | Simplest | No recovery path for layers that lose accuracy | [S1] |

## Decision

We choose option A because it meets the accuracy floors of WL-02 and WL-04 with a per-layer fallback and keeps the MAC array small; INT4 is left out by the MVP scale.

## Consequences

- Positive: one MAC type; the pilot slice proves the same INT8 arithmetic.
- Negative and accepted trade-offs: numerics score 6 against 8 for the RV1106 in the scorecard [S3].
- Follow-ups: the S4 quantisation study confirms 97% on WL-02 and WL-04 [S1].
- How to revisit: the quantisation study misses 97% [S1] with INT16 fallback, or customers ask for INT4 models.

## Sources

- [S1] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: INT8 rows, 97% floors, YOLO11n 2.6 M parameters.
- [S2] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12: INT4, INT8 and INT16 NPU. https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf
- [S3] Project files `docs/product-research/competition/benchmarks.md` (BM-02, 97.4%) and `scorecard.md` (numerics scores), version 1.0.
