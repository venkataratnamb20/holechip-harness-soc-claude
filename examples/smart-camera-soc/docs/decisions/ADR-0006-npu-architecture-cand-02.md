# ADR-0006: NPU architecture — INT8 systolic array with a vector unit (CAND-02 at DP-03)

- Status: Proposed
- Date: 2026-12-16
- Deciders: chief-architect, with the architecture researcher and the performance modeler; to be accepted by the user at G3
- Stage: S4
- Related: REQ-PERF-001, REQ-PERF-002, REQ-PERF-005, REQ-SW-002, REQ-PWR-001, REQ-MEM-003, REQ-MEM-004, REQ-AREA-001, REQ-NUM-001, REQ-NUM-501, CAND-01, CAND-02, CAND-03, CAND-04, DP-03, RISK-010, RISK-014, RISK-017

## Context

SCS-1 must detect with YOLO11n at 20 frames/s or more (REQ-PERF-001) with every operator, the C2PSA attention block included, on the NPU (REQ-SW-002), run the depthwise-heavy SSDLite MobileNetV3 at 30 frames/s (REQ-PERF-002), offer 1.0 TOPS or more (REQ-PERF-005) and fit the 1,000 mW package and the 512 KiB NPU buffer [S1]. The state-of-the-art survey found no reference that does all of this inside a camera SoC on a shared 16-bit DDR3L [S2]. The architecture must be chosen before the micro-architecture (S5) and the pilot RTL start; the pilot's GDS is due on 2027-03-01 (ADR-0001).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| CAND-01 | NVDLA-style direct-convolution engine with fixed-function post-processing, CPU fallback for other operators (DP-01), total 5.5 | Smallest and most energy-efficient engine | C2PSA softmax on the CPU breaks REQ-SW-002; 1.024 TOPS is 2.4 % above REQ-PERF-005 | [S2][S3] |
| CAND-02 | 32 x 32 INT8 weight- or output-stationary systolic array, fused requantisation and look-up activations, programmable vector unit, layer fusion in 512 KiB, compressed weights (DP-03: 1,024 MACs at 600 MHz), total 7.85 | Every operator on the NPU; 56.71 frames/s modelled on WL-01; the pilot's output-stationary PE reused | Vector unit adds logic; depthwise layers rely on the vector unit | [S2][S3] |
| CAND-03 | Eyeriss v2-style row-stationary array with sparse operands (DP-04), total 5.5 | Best depthwise efficiency | 768 KB of SRAM breaks REQ-MEM-004; no non-GEMM unit; 20-bit partial sums | [S2][S3] |
| CAND-04 | Three Coral NPU-class RISC-V vector cores with 256-MAC matrix units (DP-05), total 7.1 | Fully programmable | Lower convolution efficiency and higher energy per operation expected; three front ends | [S2][S3] |
| Do nothing | Keep the S3 sizing of 1,024 MACs at 500 MHz without an organisation | — | No basis for S5; the 1.024 TOPS peak misses the G3 margin | [S3] |

## Decision

We choose CAND-02 at DP-03 because it is the only candidate that keeps every WL-01 operator on the NPU while meeting the peak with a 22.9 % margin and holding the 512 KiB buffer, and it has the highest weighted total (7.85 against 7.1 for CAND-04) [S3]. The NPU clock rises from the S3 sizing of 500 MHz to 600 MHz, within REQ-CLK-002 (500 MHz or more), to reach that margin.

## Consequences

- Positive: one PE design serves the pilot (16 MACs output-stationary, INT24 accumulators) and production (1,024 MACs, INT32 accumulators); every KPI of `performance-model.md` passes with 10 % or more at DP-03.
- Negative and accepted trade-offs: the vector unit and the post-processing unit take about 300 kGE of the 1,000 kGE NPU leaf [S4]; depthwise layers run on the vector unit at lower utilisation than the array (RISK-017).
- Follow-ups: cycle-level cross-check of DP-03 and of the vector unit on the C2PSA block before G4 (RISK-017); traffic reduction by layer fusion and encoder reference compression to widen the WL-12 DRAM margin (RISK-010); 22 nm library data to replace the Intel 22FFL area anchors (RISK-015).
- Fallback: CAND-04 at DP-05.
- How to revisit: a measured C2PSA or depthwise rate that misses WL-01's 20 frames/s or WL-03's 30 frames/s, or a library that puts the NPU above its 1,000 kGE leaf.

## Assumptions

- [A1] Weights of the selection matrix are the chief architect's reading of the MRD priorities; the user confirms them at G3.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-PERF-001, REQ-PERF-002, REQ-PERF-005, REQ-SW-002, REQ-PWR-001, REQ-MEM-004, REQ-CLK-002.
- [S2] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY).
- [S3] Project files `docs/architecture-and-plan/architecture/architecture-selection.md` (SMARTCAMERASOC-AP-ARCHITECTURE-SELECTION) and `design-space.md` (SMARTCAMERASOC-AP-DESIGN-SPACE), sweep RUN-d5c4f4eff1.
- [S4] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): NPU logic leaf 1,000 kGE.
