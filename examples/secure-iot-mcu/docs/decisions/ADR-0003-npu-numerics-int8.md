# ADR-0003: NPU numerics INT8 with 32-bit accumulation

- Status: Accepted
- Date: 2026-12-14
- Deciders: chief-architect; accepted by the example's product owner
- Stage: S3
- Related: REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-PERF-003, REQ-PERF-007, WL-01, WL-04, WL-15

## Context

SIM-1's NPU runs the MLPerf Tiny keyword-spotting and anomaly-detection models (WL-01, WL-04), whose quality targets are 90% top-1 and 0.85 AUC [S1]. The reference keyword-spotting model has 38.6K parameters and is distributed as a 52.5 KB TFLite model [S2]. The pilot must prove the same datapath bit-exact in fixed 2x2 tiles (ADR-0001), where every gate counts.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | INT8 weights and activations, 32-bit accumulation, per-channel requantisation | The format of the MLPerf Tiny INT8 models and TensorFlow Lite Micro; one datapath for pilot and product | Weights twice the size of INT4 | [S1][S2]; WL-01, WL-04 |
| B | INT4 weights, INT8 activations | Halves weight storage and NVM reads | Accuracy must be re-checked per model; the pilot would prove a different datapath (ADR-0001 option D) | ADR-0001 |
| C | INT16 or mixed INT8/INT16 | Headroom for sensitive layers | About four times the multiplier area of INT8 [A1]; not needed for the targets | [A1] |

## Decision

We choose A: it matches the models and toolflow buyers already use (REQ-SW-002), meets the quality targets of the MLPerf Tiny references, and lets the pilot prove the production datapath unchanged.

## Consequences

- Positive: the pilot slice and the production NPU share the 8 × 8 → 32-bit datapath; the SDK can take INT8 TFLite models directly.
- Negative and accepted trade-offs: the anomaly-detection weights (about 264 KB) stay at INT8 and are read from NVM, which sets REQ-MEM-003.
- Follow-ups: S4 numerics work confirms the accuracy rows on the target hardware.
- How to revisit: an S4 finding that WL-02 or WL-06 misses its target at INT8, or a model whose weights do not fit the 1 MB NVM.

## Assumptions

- [A1] Multiplier area grows roughly with the product of the operand widths, so 16 × 16 is about four times 8 × 8; a planning estimate, not a measurement.

## Sources

- [S1] MLCommons, MLPerf Tiny benchmark page, read 2026-12-14: keyword spotting 90% top-1, anomaly detection 0.85 AUC. https://mlcommons.org/benchmarks/inference-tiny/
- [S2] Banbury et al., "MLPerf Tiny Benchmark", arXiv 2106.07597, read 2026-12-14: DS-CNN with 38.6K parameters, 52.5 KB TFLite model. https://ar5iv.arxiv.org/html/2106.07597
