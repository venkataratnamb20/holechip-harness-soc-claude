# ADR-0006: CNN engine: weight-stationary systolic array with a vector DSP, in lockstep (CAND-02 at DP-06)

- Status: Proposed
- Date: 2026-12-17 (first proposed 2026-12-16 at DP-03)
- Deciders: chief-architect (proposed in S4 and reviewed on 2026-12-17; the user accepts at G3)
- Stage: S4
- Related: REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-004, REQ-PERF-005, REQ-PERF-008, REQ-AREA-001, REQ-PWR-001, REQ-SAF-010, REQ-SAF-017, REQ-SW-001, CAND-01, CAND-02, CAND-03, CAND-04, DP-03, DP-06, ADR-0007, RISK-017, RISK-018, RISK-021

## Context

AVS-1 must run YOLOX-S, the lane network and ten sign crops on every camera frame at 30 frames/s within a 50 ms worst-case latency, with at least 4 TOPS of dense INT8 compute, on a 25 mm² die at 2.5 W worst case, with the CNN datapath protected by lockstep (REQ-PERF-001 to REQ-PERF-005, REQ-AREA-001, REQ-PWR-001, REQ-SAF-010) [S1]. One frame is 43.87 G operations and 106.5 MB of CNN traffic (RUN-91badfb362). The survey (ADASVISIONSOC-AP-SOTA-SURVEY) found NVDLA's 16 nm sizing table the best area and power anchor and lockstep the documented NN-engine safety mechanism [S2]. The first proposal (DP-03, a 64 x 40 array) passed on a phase-total roofline; costed per operator, the lane head's 33.35 MB of weights take 4.562 ms at the bandwidth the engine gets and the lane network misses its 11 ms leaf at 13.568 ms (RUN-41d1f7d2ba).

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A (CAND-01) | NVDLA-derived direct-convolution engine, fixed-function post-processing, lockstep; DP-01 or DP-02 | Open RTL and software; DP-02 as fast as DP-06 | DP-01 misses the WL-04 leaf (14.694 ms); DP-02 needs 23.33 mm² of cell area, 2.08 mm² over the area leaves | RUN-41d1f7d2ba; weighted total 5.95 |
| B (CAND-02) | Weight-stationary systolic array with an accumulator buffer and a vector DSP, lockstep; DP-06 (64 x 64) | Only feasible point: every KPI with the G3 margin (thinnest KPI-07, 12.48%); 20.06 mm² of cell area; the 64 x 64 shape maps the networks' power-of-two channels at 0.90 to 0.98 | Lane latency margin rests on the utilisation derate (fails at the TDA4VM's); area margin rests on the TPU-derived per-MAC area | RUN-374668d5ca, RUN-2c9dfdb0d9, RUN-b1b02b2c36; weighted total 7.15 |
| B' (CAND-02 first sizing) | The same dataflow at 64 x 40; DP-03 | 18.13 mm² of cell area | WL-04 13.568 ms against the 11 ms leaf; 40 columns pad the 64- and 128-channel layers | RUN-41d1f7d2ba |
| C (CAND-03) | Row-stationary array of 3072 PEs with scratchpads, lockstep; DP-04 | Best energy per operation (1.4 to 2.5 times) [S3] | 26.91 mm² of cell area, above the 25 mm² die; WL-04 leaf missed; no production compiler | RUN-41d1f7d2ba; weighted total 4.05 |
| D (CAND-04) | Multi-core weight-stationary tiles, cores in lockstep pairs; DP-05 | Natural core-pair lockstep; good energy [S4] | 21.99 mm² over the area leaves; WL-04 leaf missed; below 30 frames/s at the low utilisation | RUN-41d1f7d2ba, RUN-f19db88b74; weighted total 4.85 |

## Decision

We choose option B: a weight-stationary 64 x 64 INT8 systolic array (4096 useful MACs) at 1.0 GHz, duplicated in lockstep, with a 128 KiB accumulator buffer, requantisation and activation at write-back, a programmable vector DSP for the other non-GEMM operators and 1952 KiB of shared SRAM, design point DP-06 (8.192 TOPS, 20.06 mm² of cell area, 55.78 frames/s on WL-03; RUN-41d1f7d2ba). The deciding criteria are the per-operator KPIs, the area leaves, operator coverage and the match with the pilot's lockstep slice (ADASVISIONSOC-AP-ARCHITECTURE-SELECTION). ADR-0007 records the engine's features. Fallback: option A at DP-02, which needs an ECO on the area budget first [A1].

## Consequences

- Positive: every KPI passes with at least 12.48% margin (RUN-374668d5ca); the pilot (WL-12, WL-13) exercises one row of the production array and its lockstep comparator; the array shape follows the networks (RUN-2c9dfdb0d9).
- Negative and accepted trade-offs: 3072 more physical MACs than DP-03, 1.93 mm² more cell area (RUN-41d1f7d2ba), so the die estimate keeps 6.4% under REQ-AREA-001 (RISK-021); the SoC draws 2.959 W while the engine runs YOLOX-S without pause (RUN-41d1f7d2ba), an input to the PMIC's current rating, while the 30 frames/s average of REQ-PWR-001 is 1.986 W (RISK-017); KPI-07 fails at the TDA4VM-calibrated derate (RUN-b1b02b2c36, RISK-018).
- Follow-ups: S5 sizes the accumulator, the vector DSP and the comparators (done in ADASVISIONSOC-AP-MICROARCH-SPEC); a cycle-level simulation in S7 replaces the derate (VP-045); S6 synthesis of one array row checks the per-MAC area.
- How to revisit: a simulated utilisation below 0.38 on the ResNet-18 backbone (where KPI-07 reaches its 10% margin), an S6 per-MAC cell area above 713 µm² (where the area leaves are used up) [A2], or an ECO on the S3 latency split or the area budget.

## Assumptions

- [A1] Fallback cost: DP-02's 23.33 mm² of cell area (RUN-41d1f7d2ba) is 2.08 mm² over the 21.25 mm² the S3 area tree leaves its blocks [S1]; reopening option A needs that budget changed by an ECO.
- [A2] Revisit thresholds from RUN-41d1f7d2ba: KPI-07 at 9.9 ms leaves the backbone 9.9 − 4.562 = 5.338 ms, so 16.6 G operations need 3.11 TOPS sustained, 0.38 of 8.192 TOPS; the area leaves leave the array 21.25 − (20.06 − 4.653) = 5.84 mm² for 8192 MACs, 713 µm² each.

## Sources

- [S1] Project files `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS) and `ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): REQ-PERF-001 to REQ-PERF-005, REQ-AREA-001, REQ-PWR-001, REQ-SAF-010; area root 25 mm² with a 15% margin; WL-04 latency leaf 11 ms.
- [S2] Project file `docs/architecture-and-plan/architecture/sota-survey.md` (ADASVISIONSOC-AP-SOTA-SURVEY): REF-nvdla-full sizing, REF-tpu-v1, REF-arc-npx6fs lockstep, REF-sparse-sta-abft coverage.
- [S3] Y.-H. Chen et al., Eyeriss, IEEE JSSC, https://eems.mit.edu/wp-content/uploads/2016/11/eyeriss_jssc_2017.pdf: row stationary 1.4 to 2.5 times more energy-efficient in AlexNet.
- [S4] Y. S. Shao et al., Simba, MICRO 2019, https://research.nvidia.com/sites/default/files/pubs/2019-10_Simba%3A-Scaling-Deep-Learning/shao2019-micro.pdf: 0.11 to 0.16 pJ/op at 16 nm.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | Proposed CAND-02 at DP-03 (64 x 40) on the first sweep (engine version 1, superseded) |
| 0.2 | 2026-12-17 | chief-architect | Re-proposed at DP-06 (64 x 64) after the per-operator model showed DP-03 missing the WL-04 leaf; accumulator buffer and write-back activation added (ADR-0007); chief-architect review dated; acceptance left to the user at G3 |
| 0.3 | 2026-12-17 | chief-architect | Re-recorded RUN-376a8c24c0 as RUN-2c9dfdb0d9 after formatting the mapping script; results unchanged |
