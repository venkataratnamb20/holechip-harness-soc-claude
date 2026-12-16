# ADR-0006: CNN engine: weight-stationary systolic array with a vector DSP, in lockstep (CAND-02 at DP-03)

- Status: Proposed
- Date: 2026-12-16
- Deciders: chief-architect (proposed in S4; the user confirms at G3)
- Stage: S4
- Related: REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-004, REQ-PERF-005, REQ-PERF-008, REQ-AREA-001, REQ-PWR-001, REQ-SAF-010, REQ-SAF-017, REQ-SW-001, CAND-01, CAND-02, CAND-03, CAND-04, DP-03, RISK-017, RISK-018

## Context

AVS-1 must run YOLOX-S, the lane network and ten sign crops on every camera frame at 30 frames/s within a 50 ms worst-case latency, with at least 4 TOPS of dense INT8 compute, on a 25 mm² die at 2.5 W worst case, with the CNN datapath protected by lockstep (REQ-PERF-001 to REQ-PERF-005, REQ-AREA-001, REQ-PWR-001, REQ-SAF-010) [S1]. One frame is 43.87 G operations and 161.5 MB of LPDDR4X traffic (RUN-182a0807b9). The survey (ADASVISIONSOC-AP-SOTA-SURVEY) found NVDLA's 16 nm sizing table the best area and power anchor and lockstep the only documented NN-engine safety mechanism [S2]. Without a decision, S5 has no block structure to refine.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A (CAND-01) | NVDLA-derived direct-convolution engine, fixed-function post-processing, lockstep; DP-01 or DP-02 | Open RTL and software; fastest frame rate at DP-02 (55.49 frames/s) | Atomic sizes miss the need: DP-01 4.096 TOPS, 2.4% above REQ-PERF-005; DP-02 23.23 mm² and 2.384 W break the 10% area and power margins | RUN-9e0ecdda0d, RUN-7175b0eb79; weighted total 7.00 |
| B (CAND-02) | Weight-stationary 64 x 40 systolic array with a vector DSP, lockstep; DP-03 | Every KPI passes with the G3 margin (thinnest: power 11.8%); 33.85 frames/s at utilisation 0.29; vector DSP covers every operator; one array row is the pilot's lockstep slice | Power margin is thin and rests on an estimated energy per operation; compiler and DSP kernels to build | RUN-6632c68df2, RUN-a60d8dc259; weighted total 7.75 |
| C (CAND-03) | Row-stationary array of 3072 PEs with scratchpads, lockstep; DP-04 | Best energy per operation (1.4 to 2.5 times) [S3] | 26.81 mm² die, above REQ-AREA-001; no production compiler | RUN-9e0ecdda0d; weighted total 5.20 |
| D (CAND-04) | Multi-core weight-stationary tiles, cores in lockstep pairs; DP-05 | Feasible; natural core-pair lockstep; good energy [S4] | 8.3% margin at utilisation 0.29; research-grade multi-core compiler | RUN-9e0ecdda0d, RUN-7175b0eb79; weighted total 6.40 |
| E (do nothing) | Keep the S3 sizing (2048 MACs at 1 GHz) without a modelled choice | No work | Fails the G3 compute margin (DP-01) and leaves S5 without blocks | RUN-9e0ecdda0d |

## Decision

We choose option B: a weight-stationary 64 x 40 INT8 systolic array (2560 useful MACs) at 1.0 GHz, duplicated in lockstep, with a programmable vector DSP for non-GEMM operators and a 2048 KB shared SRAM, design point DP-03 (5.12 TOPS, 20.06 mm², 46.68 frames/s on WL-03; RUN-9e0ecdda0d). The deciding criteria are the KPI margins at the base and low utilisation, area, operator coverage and the match with the pilot's lockstep slice (ADASVISIONSOC-AP-ARCHITECTURE-SELECTION). Fallback: option A at DP-01 with a faster clock [A1].

## Consequences

- Positive: every KPI passes with at least 11.8% margin (RUN-6632c68df2); the pilot (WL-12, WL-13) exercises one row of the production array and its lockstep comparator; the S3 area estimate gets a 16 nm anchor (RISK-015).
- Negative and accepted trade-offs: lockstep doubles the datapath energy, so worst-case power keeps only 11.8% margin and fails at +25% energy per operation (RUN-02f6d303da) (RISK-017); the 0.40 utilisation is an assumption until a cycle-level simulation (RISK-018); the per-network latency leaves of the PPA budget fail at utilisation 0.29 (RUN-a60d8dc259) although REQ-PERF-004 holds.
- Follow-ups: the architecture spec names DP-03 and its blocks; S5 sizes the vector DSP, the lockstep comparators and the DMA; a cycle-level simulation of YOLOX-S on the array before G4 (recorded with `npu-perf import`); the S5 block budget re-splits the DRAM leaves for the lane head's 33.35 M weights (ADASVISIONSOC-AP-WORKLOAD-ANALYSIS).
- How to revisit: a simulated utilisation below 0.29 on YOLOX-S (RUN-a60d8dc259 shows the margin at that level), a measured lockstep energy above 0.47 pJ per useful operation (the +25% case, RUN-02f6d303da), or an ECO on the area or power requirement.

## Assumptions

- [A1] Fallback clock 1.1 GHz for DP-01 gives 2048 x 2 x 1.1 GHz = 4.5 TOPS, 12.6% above REQ-PERF-005; a timing risk at the 125 °C corner because the TDA4VM's 16 nm matrix accelerator is published at 1.0 GHz [S5].

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-PERF-001 to REQ-PERF-005, REQ-AREA-001, REQ-PWR-001, REQ-SAF-010.
- [S2] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (ADASVISIONSOC-AP-SOTA-SURVEY): REF-nvdla-full sizing, REF-arc-npx6fs lockstep, REF-sparse-sta-abft coverage.
- [S3] Y.-H. Chen et al., Eyeriss, IEEE JSSC, https://eems.mit.edu/wp-content/uploads/2016/11/eyeriss_jssc_2017.pdf: row stationary 1.4 to 2.5 times more energy-efficient in AlexNet.
- [S4] Y. S. Shao et al., Simba, MICRO 2019, https://research.nvidia.com/sites/default/files/pubs/2019-10_Simba%3A-Scaling-Deep-Learning/shao2019-micro.pdf: 0.11 to 0.16 pJ/op at 16 nm.
- [S5] Texas Instruments, TDA4VM-Q1 product page, https://www.ti.com/product/TDA4VM-Q1: MMA up to 8 TOPS at 1.0 GHz, 16-nm FinFET.
