# ADR-0002: Raise the WL-01 detection target from 15 to 20 frames/s

- Status: Accepted
- Date: 2026-12-14
- Deciders: product-manager, competitive-analyst; accepted by the example's product owner (the agent running this worked example; no user was present)
- Stage: S2
- Related: WL-01, MR-001, COMP-hailo-15l, COMP-rockchip-rv1126b, RISK-014

## Context

S1 set WL-01 (YOLO11n at 640 x 640, INT8, batch 1) to at least 15 frames/s, enough to run detection on every second frame of a 30 frames/s stream [S1]. S2 found two published results on the same model: Hailo-15L at 146 frames/s with a 7 TOPS NPU and RV1126B at 73.7 frames/s with a 3.0 TOPS figure counted with sparsity [S2]. Per stated peak TOPS that is 20.9 and 24.6 frames/s [S2]; at 1.0 TOPS, 15 frames/s would trail both.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Keep 15 frames/s | Easiest for the NPU; meets MR-001 | Trails the class per TOPS; weak against buyers who compare model-zoo numbers | [S1][S2] |
| B | 20 frames/s | Parity per TOPS with Hailo-15L; still meets MR-001 with margin; 130 GOPS is about 13% of a 1.0 TOPS peak [S1] | Needs good support for YOLO11's attention block, which runs poorly on older NPUs (RV1126 17.0 frames/s at 2 TOPS) [S2] | [S1][S2] |
| C | 25 frames/s | Parity per TOPS with RV1126B | That figure rests on sparse TOPS; leaves no margin for the attention block | [S2] |

## Decision

We choose option B because it reaches parity per stated TOPS with the measured non-sparse competitor while keeping the MR-001 need and the 1.0 TOPS MVP scale unchanged [S1][S2].

## Consequences

- Positive: the target is comparable with published model-zoo numbers, which MR-021 asks the SDK to publish too.
- Negative and accepted trade-offs: the NPU must support YOLO11's attention block efficiently; S3 adds an operator-coverage requirement.
- Follow-ups: WL-01 updated in `workload-catalogue.md` version 0.3; benchmarks BM-10 and BM-12 updated; S3 writes the REQ-PERF row at 20 frames/s [S1].
- How to revisit: the S4 performance model shows less than 20 frames/s at 1.0 TOPS [S1], or a competitor publishes a much higher per-TOPS figure.

## Sources

- [S1] Project file `docs/product-research/concept/workload-catalogue.md`, versions 0.2 and 0.3: WL-01 at 15, then 20 frames/s; YOLO11n 6.5 GFLOPs per frame.
- [S2] Project file `docs/product-research/competition/benchmarks.md`, version 0.1: BM-01 (Hailo-15L 146 frames/s), BM-05 (RV1126B 73.7 frames/s), the per-TOPS view and the RV1126 context figures.
