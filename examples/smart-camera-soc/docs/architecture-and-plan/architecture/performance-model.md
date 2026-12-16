# SCS-1 performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-PERFORMANCE-MODEL | 0.1 | Draft | 2026-12-16 | performance-modeler |

The KPIs the selected design point must meet, each traced to a `REQ-` row of SMARTCAMERASOC-PR-SRS, evaluated by `npu-perf kpi` from `perf/kpis.toml` (RUN-5b71f68740).

## 1. Operating point

- **Selected design point:** DP-03, CAND-02 (1,024 INT8 MACs at 600 MHz, 512 KB, 2.612 GB/s of DRAM), from SMARTCAMERASOC-AP-DESIGN-SPACE and SMARTCAMERASOC-AP-ARCHITECTURE-SELECTION (ADR-0006).
- **Model:** the analytical roofline engine of `npu-perf` (engine `builtin`), with the 22 nm technology constants and utilisation 0.30 of `perf/arch.toml` (sweep RUN-d5c4f4eff1, KPIs RUN-5b71f68740).
- **Margin** is the headroom against the target in percent: how far the model exceeds an at-least target or stays under an at-most target, relative to the target. The G3 margin is 10 % [A5].
- **Targets** are the SRS acceptance criteria: 20 and 30 frames/s, 1.0 TOPS, 1,000 mW, 25 frames/s, 2 ms and 500 MHz [S1]. The WL-12 real-time target of 1 pipeline-second per second is the numeric form of REQ-PERF-012's pass criterion (all four workloads at their targets together) [S1][A1].

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Detection rate, WL-01 YOLO11n | REQ-PERF-001 | WL-01 | single | >= 20 | 56.71 | frames/s | 183.6 | Pass | RUN-5b71f68740 |
| KPI-02 | Permissive detector rate, WL-03 SSDLite MobileNetV3 | REQ-PERF-002 | WL-03 | single | >= 30 | 317.8 | frames/s | 959.3 | Pass | RUN-5b71f68740 |
| KPI-03 | NPU peak compute, dense INT8 | REQ-PERF-005 | — | — | >= 1 | 1.229 | TOPS | 22.88 | Pass | RUN-5b71f68740 |
| KPI-04 | Concurrent pipeline in real time on the DRAM cap, WL-12 | REQ-PERF-012, REQ-PERF-006, REQ-PERF-007, REQ-PERF-008, REQ-PERF-010, REQ-MEM-003 | WL-12 | single | >= 1 | 1.139 | pipeline-seconds/s | 13.86 | Pass | RUN-5b71f68740 |
| KPI-05 | Package energy per pipeline-second, WL-12 | REQ-PWR-001 | WL-12 | single | <= 1000 | 757.6 | mJ per pipeline-second | 24.24 | Pass | RUN-5b71f68740 |
| KPI-06 | Classification rate, WL-05 ResNet50 | REQ-PERF-003 | WL-05 | single | >= 25 | 44.96 | frames/s | 79.82 | Pass | RUN-5b71f68740 |
| KPI-07 | Pre-filter latency, WL-07 visual wake words | REQ-PERF-004 | WL-07 | single | <= 2 | 0.1351 | ms | 93.24 | Pass | RUN-5b71f68740 |
| KPI-08 | NPU clock | REQ-CLK-002 | — | — | >= 500 | 600 | MHz | 20 | Pass | RUN-5b71f68740 |

Every KPI passes with at least the G3 margin. SCS-1 runs no language model, so there are no prefill or decode phases; every workload is one `single` phase (SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS).

## 3. Margins and risks

- **KPI-04, the shared DRAM (13.86 %).** The thinnest margin: the pipeline moves 2,294 MB per second against the 2,612 MB/s cap of REQ-MEM-003, 87.8 % of the cap and 61.5 % of the DDR3L peak, so RISK-010's trigger (70 % of peak) is not reached (RUN-5b71f68740) [S1][S2]. The NPU's 450 MB/s share is the PPA budget's conservative value with 20 MB of activation spill per frame [S2]; layer fusion in the 512 KiB buffer and compressed weights (TECH-07, TECH-11) can lower it, and DP-06 (32-bit DDR3L) is the contingency that needs an ECO on REQ-MEM-001.
- **KPI-05, package power (24.24 %).** The engine charges the 470 mW of the rest of the SoC only over the 0.878 s in which it finishes a pipeline-second; over the full second the energy is 757.6 + 470 x 0.122 = 815 mJ, an 18.5 % margin [A2]. At the low corner of the sensitivity check (utilisation 0.15, 1.0 pJ per operation, 160 pJ per DRAM byte) the engine gives 909.8 mJ, 9.0 %, and the full-second value is 967 mJ, 3.3 % (SMARTCAMERASOC-AP-DESIGN-SPACE, section 4). The power leads of RISK-014 therefore rest on the 22 nm energy assumptions; the rest-of-SoC leaves are budgets, not models.
- **KPI-02, depthwise layers.** The model uses one utilisation (0.30) for every workload. A plain systolic array loses most of it on depthwise layers: at Gemmini's MobileNetV2 rate the effective utilisation is about 2.2 % [S3][A3], which would give WL-03 1,228.8 x 0.022 / 1.16 = 23.3 frames/s, below the 30 frames/s target. CAND-02 therefore runs depthwise layers on the vector unit: with 64 INT8 MACs per cycle at 600 MHz (76.8 GOPS) at half utilisation, about 0.08 GOP of depthwise work per frame takes about 2.1 ms, and the remaining 1.08 GOP on the array about 2.9 ms, about 200 frames/s in all [A4]. The vector unit's depthwise rate is unverified until a cycle-level model or RTL runs it: RISK-017.
- **KPI-01 and KPI-06.** At utilisation 0.15 WL-01 still reaches 28.36 frames/s (41.8 %), while WL-05, a `Could` row, falls to 22.48 frames/s and would fail (SMARTCAMERASOC-AP-DESIGN-SPACE, section 4).
- **Accuracy.** REQ-NUM-003 (97 % of FP32 mAP) is not a throughput KPI; it is planned in SMARTCAMERASOC-AP-NUMERICS and tracked as RISK-018.

## 4. Model limits

- **One utilisation, one area per MAC and one energy per operation for all workloads and dataflows.** The engine (RUN-d5c4f4eff1) cannot show the per-operator utilisation of depthwise layers, the C2PSA attention on the vector unit, or the different PE areas of the candidates; section 3 and the selection's qualitative scores carry those.
- **Fixed-function blocks are budgets.** The ISP, encoder, CSI-2 receiver and application core enter only as DRAM traffic (WL-12 operators) and as static power at their PPA leaves [A2]; their throughput is sized in SMARTCAMERASOC-AP-ARCHITECTURE-SPEC, not modelled.
- **Traffic does not depend on SRAM size.** Every design point uses the same bytes per frame, so a larger buffer buys only area in this model; the layer-fusion benefit of the 512 KiB buffer [S2] is outside it.
- **No cycle-level cross-check yet.** No mapping or cycle-level tool (SCALE-Sim, ZigZag, Timeloop) is installed in this session; a cross-check of DP-03 on WL-01 and WL-03, recorded with `npu-perf import`, is a follow-up before G4 (RISK-017).

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-PERF-001 to REQ-PERF-005, REQ-PERF-012, REQ-MEM-002 (3,732 MB/s), REQ-MEM-003 (2,612 MB/s), REQ-PWR-001 (1,000 mW), REQ-CLK-002 (500 MHz).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): DRAM bandwidth tree (2,294 MB/s planned, NPU 450 MB/s), production power leaves.
- [S3] H. Genc et al., "Gemmini", DAC 2021, https://arxiv.org/abs/1911.09925, Sec. IV.B: MobileNetV2 at 18.7 frames/s at 1 GHz on 256 MACs. Accessed 2026-12-16 (not pinned; download refused).

## Assumptions

- [A1] REQ-PERF-012 is a pass/fail criterion; the model expresses it as pipeline-seconds completed per second of real time, which must be at least 1.
- [A2] The rest-of-SoC power (470 mW, SMARTCAMERASOC-AP-DESIGN-SPACE A6) is the PPA budget's leaves, Low confidence, entering the model as static power; the engine multiplies it by the busy time (0.878 s) rather than the full second, so the full-second figure is reported beside the engine's.
- [A3] Gemmini's MobileNetV2 rate implies about 0.6 GOP x 18.7 = 11 GOPS of 512 GOPS, about 2.2 %, mostly lost on depthwise layers [S3]; MobileNetV2's 0.3 G multiply-adds are recalled, not re-read in this run.
- [A4] Vector unit sized at 64 INT8 MACs per cycle (a 512-bit datapath) at the 600 MHz NPU clock, not counted in the peak of KPI-03; about 7 % of SSDLite MobileNetV3's 0.58 G multiply-adds are depthwise; half utilisation on the vector unit. Chief-architect estimates to be confirmed by the cycle-level cross-check.
- [A5] `kpi_margin_pct` of the G3 gate definition, 10 %, the minimum margin G3 accepts on every KPI.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First KPI proof at DP-03: eight KPIs pass with 13.86 % or more (RUN-5b71f68740) |
