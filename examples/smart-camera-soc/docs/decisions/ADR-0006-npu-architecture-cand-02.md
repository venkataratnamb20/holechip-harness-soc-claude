# ADR-0006: NPU architecture — INT8 weight-stationary systolic array with a vector unit (CAND-02 at DP-02)

- Status: Proposed
- Date: 2026-12-17 (first written 2026-12-16 for DP-03; revised after the review of 2026-12-16 for the frozen operating point)
- Deciders: chief-architect, with the architecture researcher and the performance modeler; to be accepted by the user at G3
- Stage: S4
- Related: REQ-PERF-001, REQ-PERF-002, REQ-PERF-005, REQ-SW-002, REQ-PWR-001, REQ-MEM-003, REQ-MEM-004, REQ-AREA-001, REQ-NUM-001, REQ-NUM-501, CAND-01, CAND-02, CAND-03, CAND-04, DP-02, DP-08, RISK-010, RISK-014, RISK-017, ADR-0009, ADR-0010

## Context

SCS-1 must detect with YOLO11n at 20 frames/s or more (REQ-PERF-001) with every operator, the C2PSA attention block included, on the NPU (REQ-SW-002), run the depthwise-heavy SSDLite MobileNetV3 at 30 frames/s (REQ-PERF-002), offer 1.0 TOPS or more (REQ-PERF-005) and fit the 1,000 mW package and the 512 KiB NPU buffer [S1], at the frozen operating point of 1,024 MACs and 500 MHz (SPEC-002, SPEC-101). The state-of-the-art survey found one disclosed camera-SoC NPU of this organisation, TI's AM62A (a 32 x 32 INT8 matrix engine beside a vector DSP, REF-ti-am62a), but none that shares a 16-bit DDR3L with the ISP and the encoder [S2]. The architecture must be chosen before the micro-architecture (S5) and the pilot RTL start; the pilot's GDS is due on 2027-03-01 (ADR-0001).

## Options

All four candidates are modelled at the frozen 1,024 MACs and 500 MHz (RUN-e15112b943); DP-03 (CAND-02 at 600 MHz) and DP-05 (CAND-04 at 800 MHz) are kept as explored points that the clock constraint marks infeasible [S3].

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| CAND-01 | NVDLA-style direct-convolution engine with fixed-function post-processing, CPU fallback for softmax, depthwise and element-wise operators (DP-01), total 4.45 | Smallest engine, lowest energy per operation | 14.59 frames/s on WL-01 with the fallback on the application core, below REQ-PERF-001; breaks REQ-SW-002 | [S2][S3] |
| CAND-02 | 32 x 32 INT8 weight-stationary systolic array with fused requantisation and look-up activations, a 32-lane vector unit and a 512 KiB buffer (DP-02), total 8.0 | Every operator on the NPU; 42.18 frames/s on WL-01; package 0.875 W on WL-12 | Vector unit adds logic; depthwise layers rely on the vector unit | [S2][S3] |
| CAND-03 | Eyeriss v2-style row-stationary array with sparse operands (DP-04), total 4.5 | Depthwise convolutions on the array itself | 768 KB of SRAM breaks the 512 KiB NPU leaf of the S3 SRAM tree; no non-GEMM unit (CPU fallback, 16.34 frames/s on WL-01) | [S2][S3] |
| CAND-04 | Four Coral NPU-class RISC-V cores, each a 256-MAC matrix unit and a 16-lane vector unit (DP-08), total 7.85 | Fully programmable; 47.04 frames/s on WL-01 | Package 0.901 W on WL-12, a 9.9 % margin under the G3 margin; four front ends cost logic | [S2][S3] |
| Do nothing | Keep the S3 sizing without an organisation | — | No basis for S5 | [S3] |

## Decision

We choose CAND-02 at DP-02. It has the highest weighted total (8.0 against 7.85 for CAND-04) [S3]. CAND-04 at DP-08 also keeps every WL-01 operator on the NPU, meets the peak and holds the 512 KiB buffer, and its WL-01 rate is higher in the model (47.04 against 42.18 frames/s); CAND-02 is chosen over it because DP-08's package power on WL-12 (0.901 W) misses the G3 margin while DP-02's (0.875 W) keeps 12.5 %, because CAND-04 becomes infeasible at the low corner of the sensitivity check (1.058 W), and because four scalar front ends cost logic the S3 tree does not have (SMARTCAMERASOC-AP-ARCHITECTURE-SELECTION, section 4). The NPU runs at the frozen 500 MHz (ADR-0009); the datapath details (weight-stationary PE, unsigned operand modes, no weight compression) are ADR-0010.

## Consequences

- Positive: one multiplier, requantisation and control design serves the pilot (16 MACs output-stationary, INT24 accumulators) and production (1,024 MACs weight-stationary, INT32 accumulation); every KPI of `performance-model.md` passes with 10 % or more at DP-02 (RUN-45f2714edb).
- Negative and accepted trade-offs: the vector unit, the post-processing unit, the command processor and the buffer logic take about 340 kGE beside the 680 kGE array [S4]; depthwise layers run on the vector unit at lower utilisation than the array (RISK-017); the peak is 1.024 TOPS, 2.4 % above REQ-PERF-005 by the spec sheet's own sizing (RISK-020).
- Follow-ups: cycle-level cross-check of the vector unit and the post-processing throttle in S7 (RISK-017); traffic reduction by layer fusion and encoder reference compression to widen the WL-12 DRAM margin (RISK-010); 22 nm library data for the area anchors (RISK-015).
- Fallback: CAND-04 at DP-08.
- How to revisit: a measured C2PSA or depthwise rate that misses WL-01's 20 frames/s or WL-03's 30 frames/s, or a library that puts the NPU above about 1,100 kGE.

## Assumptions

- [A1] Weights of the selection matrix are the chief architect's reading of the MRD priorities; the user confirms them at G3.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-PERF-001, REQ-PERF-002, REQ-PERF-005, REQ-SW-002, REQ-PWR-001, REQ-MEM-004, REQ-CLK-002; and `target-spec-sheet.md`: SPEC-002, SPEC-101.
- [S2] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (SMARTCAMERASOC-AP-SOTA-SURVEY).
- [S3] Project files `docs/architecture-and-plan/architecture/architecture-selection.md` (SMARTCAMERASOC-AP-ARCHITECTURE-SELECTION) and `design-space.md` (SMARTCAMERASOC-AP-DESIGN-SPACE), sweep RUN-e15112b943 and sensitivity runs RUN-7cfc0e790f and RUN-0056c3753e.
- [S4] Project file `docs/architecture-and-plan/micro-architecture/block-budget.md` (SMARTCAMERASOC-AP-BLOCK-BUDGET): NPU logic split.
