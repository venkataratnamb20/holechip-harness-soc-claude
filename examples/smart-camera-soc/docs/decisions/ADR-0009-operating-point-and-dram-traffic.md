# ADR-0009: NPU at the frozen 500 MHz, and two ISP changes that cut the pipeline's DRAM traffic

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect, with the performance modeler and the rtl-designer; to be accepted by the user at G3
- Stage: S4
- Related: REQ-PERF-001, REQ-PERF-005, REQ-PERF-006, REQ-PERF-012, REQ-CLK-002, REQ-MEM-003, REQ-PWR-001, SPEC-101, SPEC-002, SPEC-032, DP-02, DP-03, KPI-01, KPI-04, KPI-05, RISK-010, RISK-014, RISK-020, RISK-023, ADR-0006

## Context

The first S4 draft clocked the NPU at 600 MHz (DP-03) to buy a 22.9 % peak margin over REQ-PERF-005, although the frozen spec sheet sets the NPU clock at 500 MHz (SPEC-101) and the array at 1,024 MACs (SPEC-002) [S1]. Plugin 0.6.0 judges every KPI at that specified operating point. Under the per-operator engine (version 3) the first draft's pipeline-second also summed the NPU's compute time and the media blocks' DRAM time as if they ran one after another, and a DRAM energy taken from the S3 budget leaf hid that the in-package DDR3L draws more than that leaf at the planned traffic [S2][S3].

At 500 MHz the array's compute takes 0.4242 s of each pipeline-second and the S3 traffic of 2,294 MB takes 0.878 s of the 2.612 GB/s DRAM cap; package power at the datasheet DRAM energy is about 0.919 W, an 8.1 % margin against REQ-PWR-001, below the G3 margin of 10 % [S3][A1].

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A. 600 MHz NPU | Keep DP-03 | 20 % more WL-01 frames/s | Breaks the frozen SPEC-101; needs an ECO; WL-12 stays DRAM-bound, so the pipeline gains 1 % | [S2] |
| B. 500 MHz, S3 traffic | DP-02 with the S3 bandwidth tree | No change outside the NPU | Package power margin 8.1 %, below the G3 margin [A1] | [S3] |
| C. 500 MHz, ISP traffic changes | DP-02 with (1) the ISP's scaled outputs written in its own pass and (2) the 3D noise reduction in the YUV domain against the previous output frame | Removes 368 MB/s of DRAM traffic by arithmetic, no compression ratio; WL-12 from 2,294 to 1,925 MB per second | YUV-domain noise reduction filters 8-bit 4:2:0 data instead of 12-bit RAW; the scaler is tied to the ISP's pass | [S2][S4] |
| D. Reference-frame compression in the encoder | Lossless compression of the encoder's reference reads and reconstruction writes | Encoder traffic is the largest share (827 MB/s) | Saving depends on a compression ratio not measured here; extra encoder logic | [S4] |

## Decision

We choose option C: the NPU runs at the frozen 500 MHz (DP-02) and the ISP writes its sub-stream and NPU-input outputs from its own pixel stream and filters its 3D noise reduction against the previous YUV output frame that it already writes. Option D stays a follow-up for more DRAM margin (RISK-010).

## Consequences

- Positive: every KPI is judged at the specified operating point; WL-12 needs 0.737 s of DRAM time per pipeline-second, 1.271 pipeline-seconds per second (KPI-04, 27.07 %), and the package draws 0.875 W (KPI-05, 12.5 %) in RUN-45f2714edb; no ECO on the spec sheet.
- Negative and accepted trade-offs: the peak is 1.024 TOPS, 2.4 % above REQ-PERF-005 by the spec sheet's own construction, and the NPU clock has no margin over REQ-CLK-002, so timing closure at 500 MHz on the typical corner is a risk (RISK-020); YUV-domain noise reduction loses some low-light quality against RAW-domain filtering (RISK-023); with the ISP's scaler inside its pass, a sub-stream at another frame rate than the main stream needs a frame skip in the scaler.
- Follow-ups: the S6 ISP RTL implements three output paths (main, sub-stream, NPU input) on one pass; the image-quality comparison of YUV and RAW-domain noise reduction on the reference sensor (RISK-023); encoder reference compression if the measured DRAM traffic of S9 exceeds the model.
- How to revisit: a measured pipeline traffic above 2,350 MB per second (90 % of the cap), or an image-quality loss of YUV-domain noise reduction that the product manager does not accept; RAW-domain filtering then costs back 184 MB/s (2,109 MB per second, 80.7 % of the cap) [S4].

## Assumptions

- [A1] Package power at 500 MHz with the S3 traffic (2,294 MB/s): the static and NPU terms of `design-space.md` plus 2,294 MB x 120 pJ per byte of DRAM energy, about 0.875 + 369 MB x 0.12 mJ per MB = 0.919 W, an 8.1 % margin; computed from the constants of `perf/arch.toml`, not recorded as a run.

## Sources

- [S1] Project file `docs/product-research/requirements/target-spec-sheet.md` (SMARTCAMERASOC-PR-TARGET-SPEC-SHEET): SPEC-101 NPU clock 500 MHz, SPEC-002 1,024 INT8 MACs, SPEC-032 2,294 MB/s planned DRAM traffic.
- [S2] Project files `docs/architecture-and-plan/architecture/design-space.md` (SMARTCAMERASOC-AP-DESIGN-SPACE) and `performance-model.md` (SMARTCAMERASOC-AP-PERFORMANCE-MODEL): sweep RUN-e15112b943, KPIs RUN-45f2714edb.
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): DRAM bandwidth tree 2,294 MB/s, DRAM subsystem leaf 280 mW.
- [S4] Project file `docs/architecture-and-plan/architecture/workload-analysis.md` (SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS): the per-master traffic before and after the change.
