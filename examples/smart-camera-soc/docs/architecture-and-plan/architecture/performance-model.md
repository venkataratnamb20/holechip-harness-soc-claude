# SCS-1 performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-PERFORMANCE-MODEL | 0.3 | Draft | 2026-12-17 | performance-modeler |

The KPIs the selected design point must meet, each traced to a `REQ-` row of SMARTCAMERASOC-PR-SRS, evaluated by `npu-perf kpi` from `perf/kpis.toml` (RUN-45f2714edb).

## 1. Operating point

- **Selected design point:** DP-02, CAND-02 (1,024 INT8 MACs in a 32 x 32 weight-stationary array at the frozen 500 MHz, a 32-lane vector unit, 512 KB, 2.612 GB/s of DRAM), from SMARTCAMERASOC-AP-DESIGN-SPACE and SMARTCAMERASOC-AP-ARCHITECTURE-SELECTION (ADR-0006, ADR-0009). The point's clock and MAC count equal the frozen SPEC-101 and SPEC-002 [S1].
- **Model:** the analytical engine of `npu-perf` (engine `builtin`, version 3): each operator runs on its own engine (the array or the vector unit) at its own roof, a phase is the sum of its operators, and a workload with a real-time `rate` gets its average power over the whole period (sweep RUN-e15112b943, KPIs RUN-45f2714edb). Constants and their basis are in SMARTCAMERASOC-AP-DESIGN-SPACE: utilisation 0.30 from the layer mapping RUN-c42e428a2f and same-class measurements, DRAM energy from the DDR3L datasheet.
- **Margin** is the headroom against the target in percent: how far the model exceeds an at-least target or stays under an at-most target, relative to the target. The G3 margin is 10 % [A5].
- **Targets** are the SRS acceptance criteria: 20 and 30 frames/s, 1,000 mW (written 1.0 W, the engine's unit), 25 frames/s and 2 ms [S2]. The WL-12 real-time target of 1 pipeline-second per second is the numeric form of REQ-PERF-012's pass criterion (all four workloads at their targets together) [S2][A1].
- **Plane.** KPI-05 is on the `supply` plane, the package pins of REQ-PWR-001, with the regulator efficiency written as 1.0 because no conversion sits inside the package (SMARTCAMERASOC-AP-DESIGN-SPACE A15).

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Detection rate, WL-01 YOLO11n | REQ-PERF-001 | WL-01 | single | >= 20 | 42.18 | frames/s | 110.9 | Pass | RUN-45f2714edb |
| KPI-02 | Permissive detector rate, WL-03 SSDLite MobileNetV3 | REQ-PERF-002 | WL-03 | single | >= 30 | 103.1 | frames/s | 243.6 | Pass | RUN-45f2714edb |
| KPI-04 | Concurrent pipeline in real time on the shared DRAM, WL-12 | REQ-PERF-012 | WL-12 | single | >= 1 | 1.271 | pipeline-seconds/s | 27.07 | Pass | RUN-45f2714edb |
| KPI-05 | Package power on the WL-12 pipeline at its real-time rate | REQ-PWR-001 | WL-12 | single | <= 1 | 0.875 | W | 12.5 | Pass | RUN-45f2714edb |
| KPI-06 | Classification rate, WL-05 ResNet50 | REQ-PERF-003 | WL-05 | single | >= 25 | 36.7 | frames/s | 46.81 | Pass | RUN-45f2714edb |
| KPI-07 | Pre-filter latency, WL-07 visual wake words | REQ-PERF-004 | WL-07 | single | <= 2 | 0.1351 | ms | 93.24 | Pass | RUN-45f2714edb |

Every KPI passes with at least the G3 margin [A5]. SCS-1 runs no language model, so there are no prefill or decode phases; every workload is one `single` phase (SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS). The first draft's peak-compute and NPU-clock KPIs are retired, and their IDs are not reused (section 3).

## 3. Requirements covered by other rows

- **REQ-PERF-005, peak compute (`Must`, Analysis).** The peak is the product of two frozen inputs, not a model output: 1,024 MACs x 2 operations x 500 MHz = 1.024 TOPS (SPEC-001 Typ), 2.4 % above the 1.0 TOPS floor by the spec sheet's own sizing [S1]. A KPI on it would restate the design input, and its 2.4 % cannot reach the 10 % G3 margin without breaking SPEC-101 or SPEC-002, as the first draft's 600 MHz did. It is carried instead by the ISA rows of the array's commands (`CONV`, `GEMM` in SMARTCAMERASOC-AP-ISA) and closed by VP-002, an analysis of the signed-off clock and the MAC count at S9; the thin design margin is RISK-020.
- **REQ-CLK-002, NPU clock (`Should`, Analysis).** 500 MHz equals the frozen floor, a 0 % margin; it sits in the Block and Clock tables (BLK-npu-array, `clk_npu`) and is closed by static timing analysis at the typical corner (VP-039), RISK-020.
- **REQ-MEM-003, DRAM traffic (`Must`, Analysis).** WL-12 moves 1,925 MB per second (RUN-b1f4cbaeb3) against the 2,612 MB/s of REQ-MEM-003, 73.7 % of the cap and 26.3 % under it; the Memory table carries it, KPI-04 checks the real-time consequence, and the analysis row VP-040 closes it with the DRAM traffic model of S7.
- **REQ-MEM-002, DRAM bandwidth (`Must`, Analysis).** 1,866 MT/s x 2 bytes = 3,732 MB/s, the DDR3L-1866 x16 configuration of ADR-0003; the Memory table carries it and the analysis row VP-041 closes it from the PHY timing at S9.
- **REQ-PERF-006, -007, -008, -010 (`Must`, Test).** The ISP, sensor and encoder rates are fixed-function datapaths sized in SMARTCAMERASOC-AP-ARCHITECTURE-SPEC and verified by VP rows at G4; WL-12 models only their DRAM traffic, so KPI-04 does not claim them.

## 4. Margins and risks

- **KPI-05, package power (12.5 %).** At the real-time rate the package draws 0.875 W: 0.578 W of static power (the rest of the SoC at its S3 leaves, NPU leakage, the DRAM die's background and the DDR PHY), 0.231 W of DRAM traffic (1,925 MB x 120 pJ) and 0.066 W of NPU work (RUN-45f2714edb, [A2]). At the low corner (utilisation 0.19, 1.15 pJ per operation, 140 pJ per DRAM byte) it is 0.9982 W, inside the cap by 0.18 % (RUN-7cfc0e790f). The DRAM die's datasheet power at the S3 traffic exceeds the S3 DRAM leaf; without the ADR-0009 traffic changes the margin would be 8.1 %, under the G3 margin (ADR-0009). The rest-of-SoC leaves are budgets, not models: RISK-014 and RISK-021.
- **KPI-04, the shared DRAM (27.07 %).** WL-12 is DRAM-bound: per pipeline-second the array needs 0.4242 s of compute and the shared DRAM 0.737 s, and the vector unit adds 0.05 s (RUN-e15112b943). The engine adds operators one after another, so the pipeline is modelled as one operator carrying the array's work and every master's traffic, whose time is the larger of the two, because the ISP, the encoders and the CPU are hardware that streams while the NPU computes (SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS A7). The per-frame check confirms it: in each 50 ms frame of WL-01 the other masters need 1,475 / 20 = 73.75 MB, 28.2 ms of the DRAM cap, which leaves the NPU 1,137 MB/s; its 22.5 MB per frame then takes 19.8 ms of DRAM time against 23.7 ms of its own frame time (KPI-01), so the NPU frame finishes in about 23.7 ms of the 50 ms [A3]. Only if the array never computed while another master used DRAM would the second take 1.039 s; QoS arbitration and the decoupled load, compute and store queues of the command processor (TECH-08) are what prevent that, and VP-015 measures it in emulation. RISK-010.
- **KPI-02, depthwise layers (243.6 %).** The first draft's 317.8 frames/s ran depthwise layers on the array at its full utilisation. The model now runs them on the 32-lane vector unit at half utilisation, 5 ms of the 9.7 ms per WL-03 frame (RUN-e15112b943), so the margin rests on the vector unit's depthwise rate, an estimate until the S7 cycle-accurate RTL: RISK-017.
- **KPI-01 and KPI-06.** At the low corner WL-01 still reaches 27.79 frames/s (38.9 %), while WL-05, a `Could` row, falls to 23.44 frames/s and would fail (RUN-7cfc0e790f).
- **Accuracy.** REQ-NUM-003 (97 % of FP32 mAP) is not a throughput KPI; it is planned in SMARTCAMERASOC-AP-NUMERICS and tracked as RISK-018.

## 5. Model limits

- **Utilisation.** One utilisation per engine for every workload. Its basis is the layer-by-layer mapping of YOLO11n and ResNet50 (RUN-c42e428a2f, a spatial mapping with ideal overlap, not a cycle-level simulation) and same-class measurements (SMARTCAMERASOC-AP-DESIGN-SPACE A7); WL-03 is not yet counted layer by layer.
- **Concurrency.** The engine has no concurrency between operators or engines; WL-12 is modelled as one operator for the array and the shared DRAM (section 4) and one for the vector unit, which is pessimistic for the vector unit and assumes the overlap that VP-015 must show.
- **Fixed-function blocks are budgets.** The ISP, encoder, CSI-2 receiver and application core enter only as DRAM traffic (WL-12) and as static power at their PPA leaves [A2]; their throughput is sized in SMARTCAMERASOC-AP-ARCHITECTURE-SPEC, not modelled.
- **Traffic does not depend on SRAM size.** Every design point uses the same bytes per frame, so a larger buffer buys only area in this model; the layer-fusion benefit of the 512 KiB buffer is outside it, and the WL-01 traffic is the S3 budget's conservative 22.5 MB per frame.
- **CPU fallback.** DP-01 and DP-04 run their missing operators on a CPU-fallback engine without the DRAM round trips a real fallback adds, so their WL-01 rates are optimistic.
- **No cycle-level cross-check yet.** No mapping or cycle-level tool (SCALE-Sim, ZigZag, Timeloop) is installed in this session; the project's own layer mapping (RUN-c42e428a2f) bounds the spatial utilisation, and a cycle-level check of DP-02 on WL-01 and WL-03 is due in S7 (RISK-017).

## Sources

- [S1] Project file `docs/product-research/requirements/target-spec-sheet.md` (SMARTCAMERASOC-PR-TARGET-SPEC-SHEET): SPEC-001 1.024 TOPS Typ and 1.0 TOPS Min at 500 MHz, SPEC-002 1,024 INT8 MACs, SPEC-101 500 MHz.
- [S2] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-PERF-001 to REQ-PERF-005, REQ-PERF-012, REQ-MEM-002 (3,732 MB/s), REQ-MEM-003 (2,612 MB/s), REQ-PWR-001 (1,000 mW), REQ-CLK-002 (500 MHz).

## Assumptions

- [A1] REQ-PERF-012 is a pass/fail criterion; the model expresses it as pipeline-seconds completed per second of real time, which must be at least 1.
- [A2] The power split of KPI-05 is the engine's arithmetic with the constants of SMARTCAMERASOC-AP-DESIGN-SPACE: 578 mW static, 1,925 MB x 120 pJ = 231 mJ of DRAM energy, 130.31 GOP x 0.5 pJ + 0.8 GOP x 1.0 pJ = 66 mJ of NPU energy per pipeline-second; the rest-of-SoC part of the static power is the PPA budget's leaves, Low confidence.
- [A3] Per-frame check of WL-12: the other masters' traffic of 1,475 MB per second spread evenly over the 20 detection frames, the NPU's frame time from KPI-01 (1 / 42.18 = 23.7 ms) and its traffic of 22.5 MB per frame (SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS); the media masters stream at constant rates through FIFOs, which the QoS classes of the interconnect serve first.
- [A4] Vector unit at 32 INT8 lanes and half utilisation (SMARTCAMERASOC-AP-DESIGN-SPACE A11); chief-architect estimate to be confirmed by the S7 cycle-accurate RTL.
- [A5] `kpi_margin_pct` of the G3 gate definition, 10 %, the minimum margin G3 accepts on every KPI.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First KPI proof at DP-03 (engine version 1 run, since deleted) |
| 0.2 | 2026-12-17 | performance-modeler | Review round 2 at the frozen operating point DP-02 with engine version 3 (RUN-45f2714edb): KPI-05 as average package power on the supply plane, KPI-04 on the shared DRAM with the per-frame check, the peak-compute and clock KPIs retired as restated design inputs (REQ-PERF-005 to the ISA rows and VP-002, REQ-CLK-002 to VP-039), Req cells limited to what each KPI measures |
| 0.3 | 2026-12-17 | performance-modeler | Layer-mapping citations moved to the re-recorded import run RUN-c42e428a2f (replaces RUN-9c638aa0d2 after a ruff format clean-up of `perf/mapping/array_mapping.py`; identical output file and results); no other change |
