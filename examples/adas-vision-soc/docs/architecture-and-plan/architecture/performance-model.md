# AVS-1 performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-PERFORMANCE-MODEL | 0.4 | Draft | 2026-12-17 | performance-modeler |

The KPIs the selected design point must meet, each traced to a `REQ-` row of the SRS, evaluated by `npu-perf kpi` from `perf/kpis.toml` (RUN-374668d5ca, engine version 3: each operator at its own roof, operators summed). AVS-1 runs no language model, so there is no prefill or decode KPI: every workload is a single-phase vision workload.

## 1. Operating point

- Selected design point: DP-06 (ADASVISIONSOC-AP-DESIGN-SPACE; CAND-02 of ADASVISIONSOC-AP-ARCHITECTURE-SELECTION; ADR-0006): a weight-stationary 64 x 64 INT8 array in lockstep at 1.0 GHz, 128 KiB of accumulator, a vector DSP pair, 1952 KiB of shared SRAM, LPDDR4X-3200 x32.
- Model: the analytical model of `npu-perf` (engine `builtin`) with the 16 nm constants of `perf/arch.toml`: utilisation 0.40 from the layer-level mapping and a calibrated derate (RUN-2c9dfdb0d9), worst-case-corner energy, 7.31 GB/s of DRAM left to the engine after the image pipeline and CPUs; their evidence is in ADASVISIONSOC-AP-DESIGN-SPACE.
- Targets are the SRS acceptance criteria [S1]. KPI-06 and KPI-07 use the frozen PPA budget's latency leaves for WL-01 (17 ms) and WL-04 (11 ms) [S2], stricter splits of REQ-PERF-004. Margin is the headroom against the target in percent.

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Detection frame rate, WL-01 | REQ-PERF-001 | WL-01 | single | >= 30 | 122.3 | frames/s | 307.6 | Pass | RUN-374668d5ca |
| KPI-02 | Lane detection frame rate, WL-04 | REQ-PERF-002 | WL-04 | single | >= 30 | 103.9 | frames/s | 246.2 | Pass | RUN-374668d5ca |
| KPI-03 | Sign classification rate, WL-06 | REQ-PERF-003 | WL-06 | single | >= 300 | 81920 | crops/s | 27206.67 | Pass | RUN-374668d5ca |
| KPI-04 | Concurrent pipeline frame rate, WL-03 | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003 | WL-03 | single | >= 30 | 55.78 | frames/s | 85.92 | Pass | RUN-374668d5ca |
| KPI-05 | Perception latency, CNN engine share, WL-03 | REQ-PERF-004 | WL-03 | single | <= 50 | 17.93 | ms | 64.14 | Pass | RUN-374668d5ca |
| KPI-06 | Detection latency against its PPA leaf, WL-01 | REQ-PERF-004 | WL-01 | single | <= 17 | 8.179 | ms | 51.89 | Pass | RUN-374668d5ca |
| KPI-07 | Lane detection latency against its PPA leaf, WL-04 | REQ-PERF-004 | WL-04 | single | <= 11 | 9.628 | ms | 12.48 | Pass | RUN-374668d5ca |
| KPI-08 | Peak dense INT8 compute | REQ-PERF-005 | — | — | >= 4 | 8.192 | TOPS | 104.8 | Pass | RUN-374668d5ca |
| KPI-10 | Worst-case SoC power at 30 frames/s, WL-03 | REQ-PWR-001 | WL-03 | single | <= 2.5 | 1.986 | W | 20.56 | Pass | RUN-374668d5ca |
| KPI-11 | ResNet50-v1.5 frame rate, WL-10 | REQ-PERF-006 | WL-10 | single | >= 60 | 216.7 | frames/s | 261.1 | Pass | RUN-374668d5ca |

Every KPI passes with at least the 10% G3 margin (RUN-374668d5ca). KPI-03's margin is written to two decimals (27206.67 against the run's printed 27210) because the table check recomputes it within 0.5 percentage points. KPI-10's plane is `supply`, the SoC's own supply pins, with the regulator efficiency 1 stated in `perf/arch.toml` (no on-die regulator) [A2].

- The former die-area KPI (number 9 of version 0.1) is retired. It compared the model's area, which is synthesis (cell) area, with the 25 mm² die requirement. REQ-AREA-001 is now carried by a Block row of ADASVISIONSOC-AP-ARCHITECTURE-SPEC and closed by the production die fit of ADASVISIONSOC-AP-PD-PLAN: 20.06 mm² of cell area (RUN-41d1f7d2ba) in an estimated 23.4 mm² die, 6.4% under the requirement (ADASVISIONSOC-AP-DESIGN-SPACE, section 5), below the 10% a KPI would need; RISK-021 tracks that margin.
- REQ-PERF-008 (sustained utilisation, Should) has no KPI row: utilisation is an input of the model (0.40, the lowest mapping times the derate), not an output, so a KPI on it would only restate the assumption; the mapping run (RUN-2c9dfdb0d9) gives the array's mapping on WL-01 as 0.9152, and the cycle-level simulation of S7 and silicon verify it.

## 3. What the KPIs cover

- Concurrency (REQ-PERF-002, REQ-PERF-003 "concurrently with WL-01"): KPI-04 runs all three networks for one frame on one engine (WL-03), so the frame rate already includes the sharing; KPI-01 to KPI-03 show each network alone.
- End-to-end latency (REQ-PERF-004): KPI-05's 17.93 ms is the CNN engine's share of a frame (RUN-374668d5ca). The S3 latency tree adds 2 ms of image-pipeline tail, 5 ms of CPU post-processing and 1 ms of list output [S2]: 17.93 + 8 = 25.93 ms against 50 ms, a 48% margin [A1]. The image pipeline's rate (REQ-PERF-007) and the CPU cores (REQ-PERF-010) are verified on their own blocks (ADASVISIONSOC-AP-VERIFICATION-PLAN), not by this KPI.
- Lane latency (KPI-07): 9.628 ms is the backbone's 5.066 ms of compute plus the head's 4.562 ms of weight streaming, each at its own roof (RUN-41d1f7d2ba); at the first sizing (DP-03, 64 x 40) it was 13.568 ms, which is why the array was resized (ADASVISIONSOC-AP-DESIGN-SPACE).
- Power (REQ-PWR-001): KPI-10 is the average SoC power at the 30 frames/s of D-Active, the power-state definition the requirement's budget uses [S3]: active energy per frame at the required rate plus static power over the whole period. The engine is busy 53.8% of the frame (RUN-41d1f7d2ba); while it computes the SoC draws 2.583 W on WL-03 (busy-time power, RUN-41d1f7d2ba), an input to the PMIC's current rating rather than to the thermal requirement.
- DRAM (REQ-MEM-003, Should): 106.5 MB of CNN traffic per frame (RUN-91badfb362) is 3.19 GB/s at 30 frames/s; with the image pipeline's and CPUs' 1.65 GB/s the total is 4.84 GB/s, 24% under the 6.4 GB/s cap [S1] [A3].

## 4. Margins and risks

- Lane latency (KPI-07, 12.48%) is the thinnest margin and rests on the derate: at the TDA4VM-calibrated derate it fails at 11.8 ms (RUN-b1b02b2c36), though WL-03 still meets 30 frames/s with 40.9% margin there. RISK-018 tracks the derate; the S7 cycle-level simulation replaces it.
- Power (KPI-10, 20.56%): +25% energy per operation beyond the worst-case corner and +10% static power give 2.269 W, still under 2.5 W (RUN-206de9f758). RISK-017 tracks the energy constant.
- KPI-11's 216.7 frames/s on ResNet50-v1.5 is memory-bound (RUN-41d1f7d2ba): it holds at any utilisation above 0.25, so the TDA4VM comparison of 162 frames/s [S4] no longer rests on the utilisation assumption.

## 5. Model limits

- The model is first-order: one utilisation per design point (the lowest network mapping times a derate), no SRAM bank conflicts beyond the derate, no DRAM contention tail. The 99.9th-percentile latency of REQ-PERF-004 is not modelled; the 48% end-to-end margin is what absorbs the tail; VP-045 measures it in cycle-level simulation in S7 and VP-052 counts the cycles of the concurrent networks on the FPGA prototype in S13, both before silicon.
- The mapping analysis (RUN-2c9dfdb0d9) is analytical (SCALE-Sim's weight-stationary model, written for this project because no mapping tool is installed); a cycle-level run with SRAM and DMA timing is planned in S7 (ADASVISIONSOC-AP-VERIFICATION-PLAN).

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): acceptance criteria of REQ-PERF-001 to REQ-PERF-006, REQ-PWR-001, REQ-AREA-001 and REQ-MEM-003 (6.4 GB/s).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): latency tree under REQ-PERF-004: image-pipeline tail 2 ms, WL-01 17 ms, WL-04 11 ms, WL-06 1 ms, post-processing 5 ms, list output 1 ms, 20% margin.
- [S3] Project file `docs/product-research/requirements/power-states.md` (ADASVISIONSOC-PR-POWER-STATES): D-Active is the full pipeline on WL-03 at 30 frames/s, 2500 mW at the 125 °C worst case.
- [S4] Texas Instruments, SPRY344A, https://www.ti.com/document-viewer/lit/html/SPRY344/GUID-A605292E-E4B2-4F65-8F64-F1C3D01D09C3 (read 2026-12-16): ResNet-50 V1.5 at 162 frames/s on the 8 TOPS TDA4VM.

## Assumptions

- [A1] The non-engine stages run in series with the engine's share; their PPA leaves are 2 + 5 + 1 = 8 ms [S2].
- [A2] REQ-PWR-001 is SoC power measured at the SoC's supply pins; without an on-die regulator, the supply-referred and summed rail power are the same (ADASVISIONSOC-AP-DESIGN-SPACE, assumption A13).
- [A3] DRAM rate = CNN MB per frame x 30 frames/s + 1.65 GB/s; margin (1 − 4.84 ÷ 6.4) = 24%.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First draft from the first KPI run (engine version 1, superseded): eleven KPIs at DP-03, all passing with the G3 margin; coverage, margins and model limits |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 at DP-06 (RUN-374668d5ca): KPI-07 costed per operator (9.628 ms, was 11.83 ms at DP-03); KPI-10 now average power at 30 frames/s with worst-case-corner energy and plane `supply`; the die-area KPI retired for the PD die fit; KPI-05 cites only REQ-PERF-004 |
| 0.3 | 2026-12-17 | performance-modeler | Pre-silicon latency measurement named as the S5 verification plan defines it (VP-045 simulation, VP-052 FPGA cycle counts) |
| 0.4 | 2026-12-17 | performance-modeler | Re-recorded RUN-376a8c24c0 as RUN-2c9dfdb0d9 after formatting the mapping script; results unchanged |
