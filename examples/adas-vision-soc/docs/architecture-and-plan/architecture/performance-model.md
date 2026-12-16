# AVS-1 performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-PERFORMANCE-MODEL | 0.1 | Draft | 2026-12-16 | performance-modeler |

The KPIs the selected design point must meet, each traced to a `REQ-` row of the SRS, evaluated by `npu-perf kpi` from `perf/kpis.toml` (RUN-6632c68df2). AVS-1 runs no language model, so there is no prefill or decode KPI: every workload is a single-phase vision workload.

## 1. Operating point

- Selected design point: DP-03 (ADASVISIONSOC-AP-DESIGN-SPACE; CAND-02 of ADASVISIONSOC-AP-ARCHITECTURE-SELECTION; ADR-0006): a weight-stationary 64 x 40 INT8 array in lockstep at 1.0 GHz, 2048 KB of SRAM, LPDDR4X-3200 x32.
- Model: the analytical roofline model of `npu-perf` (engine `builtin`) with the 16 nm constants and the 0.40 utilisation of `perf/arch.toml` (RUN-6632c68df2); their evidence is in ADASVISIONSOC-AP-DESIGN-SPACE.
- Targets are the SRS acceptance criteria [S1]. KPI-06 and KPI-07 use the frozen PPA budget's latency leaves for WL-01 (17 ms) and WL-04 (11 ms) [S2], stricter splits of REQ-PERF-004. Margin is the headroom against the target in percent.

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Detection frame rate, WL-01 | REQ-PERF-001 | WL-01 | single | >= 30 | 76.42 | frames/s | 154.7 | Pass | RUN-6632c68df2 |
| KPI-02 | Lane detection frame rate, WL-04 | REQ-PERF-002 | WL-04 | single | >= 30 | 122.9 | frames/s | 309.6 | Pass | RUN-6632c68df2 |
| KPI-03 | Sign classification rate, WL-06 | REQ-PERF-003 | WL-06 | single | >= 300 | 51200 | crops/s | 16966.67 | Pass | RUN-6632c68df2 |
| KPI-04 | Concurrent pipeline frame rate, WL-03 | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003 | WL-03 | single | >= 30 | 46.68 | frames/s | 55.62 | Pass | RUN-6632c68df2 |
| KPI-05 | Perception latency, CNN engine share, WL-03 | REQ-PERF-004, REQ-PERF-007, REQ-PERF-010 | WL-03 | single | <= 50 | 21.42 | ms | 57.16 | Pass | RUN-6632c68df2 |
| KPI-06 | Detection latency against its PPA leaf, WL-01 | REQ-PERF-004 | WL-01 | single | <= 17 | 13.09 | ms | 23.02 | Pass | RUN-6632c68df2 |
| KPI-07 | Lane detection latency against its PPA leaf, WL-04 | REQ-PERF-004 | WL-04 | single | <= 11 | 8.139 | ms | 26.01 | Pass | RUN-6632c68df2 |
| KPI-08 | Peak dense INT8 compute | REQ-PERF-005 | — | — | >= 4 | 5.12 | TOPS | 28 | Pass | RUN-6632c68df2 |
| KPI-09 | Die area | REQ-AREA-001 | — | — | <= 25 | 20.06 | mm2 | 19.74 | Pass | RUN-6632c68df2 |
| KPI-10 | Worst-case SoC power while the CNN engine runs, WL-03 | REQ-PWR-001 | WL-03 | single | <= 2.5 | 2.204 | W | 11.82 | Pass | RUN-6632c68df2 |
| KPI-11 | ResNet50-v1.5 frame rate, WL-10 | REQ-PERF-006 | WL-10 | single | >= 60 | 250.4 | frames/s | 317.4 | Pass | RUN-6632c68df2 |

Every KPI passes with at least the 10% G3 margin (RUN-6632c68df2). KPI-03's margin is written to two decimals (16966.67 against the run's printed 16970) because the table check recomputes it within 0.5 percentage points. REQ-PERF-008 (sustained utilisation, Should) has no KPI row: utilisation is an input of the model (0.40), not an output, so a KPI on it would only restate the assumption; it is verified by the cycle-level simulation planned before G4 and by silicon.

## 3. What the KPIs cover

- Concurrency (REQ-PERF-002, REQ-PERF-003 "concurrently with WL-01"): KPI-04 runs all three networks for one frame on one engine (WL-03), so the frame rate already includes the sharing; KPI-01 to KPI-03 show each network alone.
- End-to-end latency (REQ-PERF-004): KPI-05's 21.42 ms is the CNN engine's share of a frame (RUN-6632c68df2). The S3 latency tree adds 2 ms of image-pipeline tail (REQ-PERF-007), 5 ms of CPU post-processing (REQ-PERF-010) and 1 ms of list output [S2]: 21.42 + 8 = 29.42 ms against 50 ms, a 41% margin [A1]. The image pipeline's pixel rate and the CPU cores themselves are carried by BLK-isp and BLK-cpu in ADASVISIONSOC-AP-ARCHITECTURE-SPEC and verified there; KPI-05 cites REQ-PERF-007 and REQ-PERF-010 because their stages sit in this latency chain.
- Power (REQ-PWR-001): KPI-10 is the average power while the engine processes a frame, an upper bound. At the required 30 frames/s the frame-average power is (47.22 mJ − 1.25 W x 21.42 ms) x 30 + 1.25 W = 1.86 W (RUN-9e0ecdda0d, WL-03 energy and latency) [A2], 25.6% under 2.5 W.
- DRAM (REQ-MEM-003, Should): 161.5 MB per frame (RUN-182a0807b9) is 4.84 GB/s at 30 frames/s, 24% under the 6.4 GB/s cap [S1] [A3].

## 4. Margins and risks

- Worst-case power (KPI-10, 11.82%) is the thinnest margin and the most sensitive: +25% energy per operation and +10% static power make it fail by 0.84% (RUN-02f6d303da). It rests on the NVDLA-derived energy per operation doubled for lockstep and on estimated leakage; RISK-017 tracks it.
- Utilisation: at 0.29, the TDA4VM's level on YOLOX-S-lite, the SRS-level KPIs still pass (KPI-04 12.82%, KPI-05 40.91%) but the PPA latency leaves KPI-06 and KPI-07 fail at 18.05 ms and 11.23 ms (RUN-a60d8dc259). The S5 latency tree must then move budget from its 10 ms margin; RISK-018 tracks the utilisation assumption.
- KPI-11's 250.4 frames/s on ResNet50-v1.5 (RUN-6632c68df2) implies 40% utilisation where the TDA4VM measures about 17% [S3] [A4]; this is the same assumption seen from a benchmark that buyers compare, and the first thing the cycle-level simulation must confirm.

## 5. Model limits

- The model is first-order: one utilisation for every layer and dataflow, no SRAM bank conflicts, no DMA overlap losses, no DRAM contention tail. The 99.9th-percentile latency of REQ-PERF-004 is not modelled; the 41% end-to-end margin is what absorbs the tail.
- No cycle-level or mapping tool (SCALE-Sim, Timeloop, ZigZag, ONNXim) is installed in this environment, so no `npu-perf import` cross-check exists yet; running SCALE-Sim on YOLOX-S's layers for the 64 x 40 weight-stationary array is the first S5 action [A5].

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): acceptance criteria of REQ-PERF-001 to REQ-PERF-006, REQ-PWR-001, REQ-AREA-001 and REQ-MEM-003 (6.4 GB/s).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): latency tree under REQ-PERF-004: image-pipeline tail 2 ms, WL-01 17 ms, WL-04 11 ms, WL-06 1 ms, post-processing 5 ms, list output 1 ms, 20% margin.
- [S3] Texas Instruments, SPRY344A, https://www.ti.com/document-viewer/lit/html/SPRY344/GUID-A605292E-E4B2-4F65-8F64-F1C3D01D09C3 (read 2026-12-16): ResNet-50 V1.5 at 162 frames/s on the 8 TOPS TDA4VM.

## Assumptions

- [A1] The non-engine stages run in series with the engine's share; their PPA leaves are 2 + 5 + 1 = 8 ms [S2].
- [A2] Frame-average power: the engine's dynamic and DRAM energy per frame (47.22 mJ minus the static 1.25 W over the 21.42 ms run) repeated 30 times a second, plus the static 1.25 W; the static figure is the model's (ADASVISIONSOC-AP-DESIGN-SPACE, assumption A5).
- [A3] DRAM rate = MB per frame x 30 frames/s; margin (1 − 4.84 ÷ 6.4) = 24%.
- [A4] TDA4VM utilisation 162 x 8.18 G operations ÷ 8 TOPS ≈ 17% [S3]; AVS-1's 250.4 x 8.178 G ÷ 5.12 TOPS = 40%.
- [A5] SCALE-Sim or Timeloop are open tools the CAD engineer can install with the user's approval; the import run then cites their output.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from RUN-6632c68df2: eleven KPIs at DP-03, all passing with the G3 margin; coverage, margins and model limits |
