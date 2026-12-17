# ADR-0005: Architecture: hybrid GEMM/GEMV array with dedicated transformer engines (CAND-02 at DP-02)

- Status: Proposed
- Date: 2026-12-17 (first proposed 2026-12-16)
- Deciders: chief-architect, performance-modeler; to be accepted by the example's product owner at G3
- Stage: S4
- Related: REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-004, REQ-NUM-004, REQ-AREA-002, REQ-SW-004, SPEC-003, RISK-016, RISK-018, ADR-0002, ADR-0004, ADR-0006

## Context

S4 must choose the architecture from the state of the art and show it meets the frozen specification at the operating point the specification fixes: 5,120 MACs (SPEC-003) at 1.0 GHz (SPEC-095) [S2]. The survey (EDGELLMM2-AP-SOTA-SURVEY) found three families: weight-stationary systolic arrays with fixed-function post-processing, a hybrid GEMM/GEMV array designed for batch-1 decode, and programmable vector-matrix clusters; the disclosed competitor architectures are vision-first dataflow designs with large on-chip SRAM. The workload analysis shows WL-01 decode at 3.488 operations per byte against prefill at 3055 [S1], so decode is set by the 34.1 GB/s interface of REQ-MEM-002 [S2] on every candidate, and the choice turns on the nonlinear operators of REQ-NUM-004, the Sky130 pilot fit, prefill and vision throughput, area and model coverage.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A (CAND-01, DP-01) | 80 x 64 weight-stationary array with the W4A8 rate, fixed-function post-processing extended with softmax, norm and RoPE | The same modelled throughput, power and area as B: 535.2 ms on WL-02, 12.19 tokens/s, 15.33 mm², 4.003 W [S1]; weighted total 7.40 [S3] | Its post-processing references have no softmax, so its four nonlinear units are new designs [S3] | [S1] [S3] |
| B (CAND-02, DP-02) | 80 x 64 hybrid array in 8 clusters with the W4A8 rate, output-stationary GEMM in prefill and per-cluster GEMV in decode, group-scaled W4A8 weights dequantised in the datapath, dedicated softmax, RMSNorm, RoPE and SiLU engines | All four REQ-NUM-004 operators on engines with a surveyed precedent; scales to the 8-MAC pilot slice; every KPI passes at the specified operating point, also at the pessimistic corner [S1]; weighted total 7.95 [S3] | Fixed engines need firmware for new operators; the hybrid GEMV mode is unproven in this team's RTL (RISK-018) | [S1] [S3] |
| C (CAND-03, DP-03) | Eight RISC-V vector cores with 640-MAC matrix engines | Best model coverage | Does not fit the 8x2 Sky130 pilot tile; largest die (17.49 mm²); slowest prefill and vision, below REQ-PERF-010 at the pessimistic corner [S1]; weighted total 6.75 [S3] | [S1] [S3] |
| D (B without the W4A8 rate, DP-04) | Plain INT8 multipliers | 0.58 mm² smaller [S1] | Cannot provide REQ-PERF-002; WL-02 in 1005 ms, and 1501 ms (over 1500) at the pessimistic corner [S1] | [S1] |

## Decision

We choose option B, CAND-02 at design point DP-02 with 5,120 MACs at 1.0 GHz, because it has the highest weighted total (7.95 against 7.40 and 6.75 [S3]), it carries every REQ-NUM-004 operator in hardware on engines with a surveyed precedent, and it scales down to the pilot slice of ADR-0004. Option A (CAND-01 at DP-01) is the fallback; the model cannot separate A and B on throughput, power or area, so the lead rests on the nonlinear-engine provenance and the descriptor-driven control (criteria 4 and 9) [S3].

**Revision of 2026-12-17.** The first proposal selected DP-02 with 6,144 MACs, 20 % above SPEC-003, to give the peak-compute KPI a 10 % margin over a value the specification defines exactly. A design point may not exceed the frozen MAC count without an ECO on the spec sheet, and REQ-PERF-001 needs no margin: the peak is MACs x 2 x clock. DP-02 now has exactly 5,120 MACs; the throughput the extra MACs bought is recovered by modelling the W4A8 rate that ADR-0002 already decided (prefill at 20,480 GOPS) and the bytes the datapath actually reads per token (4.71 bits per weight instead of the file-size average of 6) [S1].

## Consequences

- Positive: every KPI of `EDGELLMM2-AP-PERFORMANCE-MODEL` passes at the specified operating point, with power at the W4A8 rate and the 105 °C junction, and every target also holds at the pessimistic corner [S1]; the pilot proves the same W4A8 slice and nonlinear engines bit-exact.
- Negative and accepted trade-offs: each PE holds two INT32 accumulators for the W4A8 rate, raising the MAC cell area from about 250 to 330 µm² [S1]; new operators need firmware and, for a new nonlinear function, a respin.
- Follow-ups: ISA (EDGELLMM2-AP-ISA) and architecture spec (EDGELLMM2-AP-ARCHITECTURE-SPEC) written for DP-02 at 5,120 MACs; RISK-016 (DRAM efficiency) and RISK-018 (hybrid GEMV mode) stay open.
- How to revisit: S6 RTL showing the GEMV mode cannot stream weights at about 51 % or more of the DRAM peak (the KPI-03 margin floor, RUN-eba433fee0 traffic) (switch to the fallback or raise bandwidth through an ECO); a new model family whose operator the engines cannot run.

## Assumptions

- [A1] Selection weights are the chief architect's reading of the MRD priorities (EDGELLMM2-AP-ARCHITECTURE-SELECTION, assumption A1); the user confirms them at G3.

## Sources

- [S1] Project runs RUN-eba433fee0 (workload), RUN-3055ae71f6 (sweep) and RUN-7b13b712a3 (pessimistic sweep) in `perf/runs/`, as reported in `docs/architecture-and-plan/architecture/design-space.md` (EDGELLMM2-AP-DESIGN-SPACE) and `workload-analysis.md`.
- [S2] Project files `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen: REQ-MEM-002 34.1 GB/s; REQ-PERF-001 peak = MACs x 2 x clock) and `target-spec-sheet.md` (EDGELLMM2-PR-TARGET-SPEC, frozen: SPEC-003 5,120 MACs, SPEC-095 1.0 GHz).
- [S3] Project file `docs/architecture-and-plan/architecture/architecture-selection.md` (EDGELLMM2-AP-ARCHITECTURE-SELECTION): Selection matrix and weighted totals.
