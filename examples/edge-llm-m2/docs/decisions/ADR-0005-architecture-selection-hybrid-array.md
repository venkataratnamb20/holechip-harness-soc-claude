# ADR-0005: Architecture: hybrid GEMM/GEMV array with dedicated transformer engines (CAND-02 at DP-02)

- Status: Proposed
- Date: 2026-12-16
- Deciders: chief-architect, performance-modeler; to be accepted by the example's product owner at G3
- Stage: S4
- Related: REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-004, REQ-NUM-004, REQ-AREA-002, REQ-SW-004, RISK-016, ADR-0002, ADR-0004, ADR-0006

## Context

S4 must choose the architecture from the state of the art and show it meets the frozen specification. The survey (EDGELLMM2-AP-SOTA-SURVEY) found three families: weight-stationary systolic arrays with fixed-function post-processing, a hybrid GEMM/GEMV array designed for batch-1 decode, and programmable vector-matrix clusters. The workload analysis shows WL-01 decode at 2.758 operations per byte against prefill at 2414 [S1], so decode is set by the 34.1 GB/s interface of REQ-MEM-002 [S2] on every candidate, and the choice turns on batch-1 decode efficiency, the nonlinear operators of REQ-NUM-004, the Sky130 pilot fit and model coverage. Without a decision, the ISA, the architecture spec and S5 have no subject.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A (CAND-01, DP-01) | 128 x 64 weight-stationary array, fixed-function post-processing extended with softmax, norm and RoPE | Fastest prefill (606.1 ms on WL-02) and vision, 60 % peak margin [S1] | Same decode as the others; batch-1 decode under-uses a weight-stationary array; highest power (4.156 W) and area (14.54 mm²) of the 6144-class designs [S1]; weighted total 6.75 [S3] | [S1] [S3] |
| B (CAND-02, DP-02) | 96 x 64 hybrid array, output-stationary GEMM in prefill and per-cluster GEMV in decode, group-scaled W4A8 weights dequantised in the datapath, dedicated softmax, RMSNorm, RoPE and SiLU engines | Built for batch-1 decode; all four REQ-NUM-004 operators in hardware; scales to the 8-MAC pilot slice; every KPI with at least 20 % margin at 14.03 mm² and 3.755 W [S1]; weighted total 8.25 [S3] | Fixed engines need firmware for new operators; the hybrid GEMV mode is unproven in this team's RTL | [S1] [S3] |
| C (CAND-03, DP-03) | Eight RISC-V vector cores with 768-MAC matrix engines | Best model coverage | Does not fit the 8x2 Sky130 pilot tile; largest area (15.06 mm²) [S1]; weighted total 6.55 [S3] | [S1] [S3] |
| D (do nothing) | Keep the S3 sizing of 5,120 MACs without choosing an organisation | No work | DP-04 meets REQ-PERF-001 with no margin and fails the G3 margin [S1]; S4 cannot close | [S1] |

## Decision

We choose option B, CAND-02 at design point DP-02, because it has the highest weighted total (8.25 against 6.75 and 6.55 [S3]), it is the only surveyed approach designed for batch-1 decode, and it carries every REQ-NUM-004 operator in hardware while scaling down to the pilot slice of ADR-0004. Option A (CAND-01 at DP-01) is the fallback.

## Consequences

- Positive: every KPI of `EDGELLMM2-AP-PERFORMANCE-MODEL` passes with at least 20 % margin at nominal constants and 13 % at the pessimistic corner [S1]; the pilot proves the same W4A8 slice and nonlinear engines bit-exact.
- Negative and accepted trade-offs: 6144 MACs is 20 % above the SRS sizing of 5,120 [S2] to keep the G3 margin on REQ-PERF-001 and REQ-PERF-002; new operators need firmware and, for a new nonlinear function, a respin.
- Follow-ups: ISA (EDGELLMM2-AP-ISA) and architecture spec (EDGELLMM2-AP-ARCHITECTURE-SPEC) written for DP-02; RISK-016 (DRAM efficiency) stays open; RISK-018 (hybrid GEMV mode) added.
- How to revisit: S6 RTL showing the GEMV mode cannot stream weights at 64 % or more of the DRAM peak (the KPI-03 margin floor, RUN-5ee533ce85) (switch to the fallback or raise bandwidth through an ECO); a new model family whose operator the engines cannot run.

## Assumptions

- [A1] Selection weights are the chief architect's reading of the MRD priorities (EDGELLMM2-AP-ARCHITECTURE-SELECTION, assumption A1); the user confirms them at G3.

## Sources

- [S1] Project runs RUN-a8a9ff5eb3 (workload), RUN-ef4038c86f (sweep) and RUN-e1bc2dc09e (pessimistic sweep) in `perf/runs/`, as reported in `docs/architecture-and-plan/architecture/design-space.md` (EDGELLMM2-AP-DESIGN-SPACE) and `workload-analysis.md`.
- [S2] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-MEM-002 34.1 GB/s; section 5 sizing of 5,120 MACs at 1.0 GHz.
- [S3] Project file `docs/architecture-and-plan/architecture/architecture-selection.md` (EDGELLMM2-AP-ARCHITECTURE-SELECTION): Selection matrix and weighted totals.
