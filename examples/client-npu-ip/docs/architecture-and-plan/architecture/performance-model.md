# CN-4K performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-PERFORMANCE-MODEL | 0.2 | Draft | 2026-12-16 | performance-modeler |

**Inputs:** `perf/model.toml`, `perf/arch.toml`, `perf/kpis.toml`, `perf/pilot/*.toml`, CLIENTNPUIP-AP-DESIGN-SPACE, CLIENTNPUIP-PR-SRS (frozen).

## 1. Operating point

- Selected design point: DP-01 (CLIENTNPUIP-AP-DESIGN-SPACE; CAND-01 in CLIENTNPUIP-AP-ARCHITECTURE-SELECTION; ADR-0005): 4096 MACs at a 1.4 GHz design clock, 2048 KiB of SRAM, 64 GB/s of system memory (RUN-15fde73ddd).
- Pilot design point: DP-51, the Sky130 4x4 slice marked `Pilot` in CLIENTNPUIP-AP-DESIGN-SPACE, evaluated with `perf/pilot/` (RUN-9e399ebfb3); its rows are KPI-51, KPI-53 and KPI-54 (section 5).
- Model: the analytical roofline model of `npu-perf` (engine `builtin`), with the technology constants and utilisation of `perf/arch.toml` (RUN-127ac47f23).
- Margin is the headroom against the target, in percent: how far the model exceeds an at-least target, or stays under an at-most target, relative to the target. G3 asks for at least the gate's `kpi_margin_pct` on every row, except an exact target (`= X`), which passes with zero margin when the model meets it.
- Targets are the SRS acceptance criteria [S1]. Two are stated in another unit of the same quantity: REQ-PERF-007's real-time factor of 0.2 on a 10 ms hop is a latency of at most 2 ms per hop (KPI-07) [A1], and REQ-PERF-011's 40.96 TOPS for four identical cores is 10.24 TOPS per core (KPI-02) [A2].

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Peak INT8 throughput, one core | REQ-PERF-001 | — | — | >= 10.24 | 11.47 | TOPS | 12 | Pass | RUN-127ac47f23 |
| KPI-02 | Four-core peak, per-core share (40.96 TOPS / 4) | REQ-PERF-011 | — | — | >= 10.24 | 11.47 | TOPS | 12 | Pass | RUN-127ac47f23 |
| KPI-03 | Assistant decode rate, WL-01 | REQ-PERF-003 | WL-01 | decode | >= 12 | 32.79 | tokens/s | 173.3 | Pass | RUN-127ac47f23 |
| KPI-04 | Short-prompt first token, WL-02 | REQ-PERF-004 | WL-02 | prefill | <= 500 | 144.7 | ms | 71.07 | Pass | RUN-127ac47f23 |
| KPI-05 | Document-prompt first token, WL-03 | REQ-PERF-005 | WL-03 | prefill | <= 3000 | 957.1 | ms | 68.1 | Pass | RUN-127ac47f23 |
| KPI-06 | Camera effect frame rate, WL-06 | REQ-PERF-006 | WL-06 | single | >= 30 | 28672 | frames/s | 95473.33 | Pass | RUN-127ac47f23 |
| KPI-07 | Voice focus latency per 10 ms hop (real-time factor 0.2), WL-08 | REQ-PERF-007 | WL-08 | single | <= 2 | 0.03612 | ms | 98.19 | Pass | RUN-127ac47f23 |
| KPI-08 | ResNet-50 Offline throughput, WL-11 | REQ-PERF-009 | WL-11 | single | >= 600 | 701 | inferences/s | 16.84 | Pass | RUN-127ac47f23 |
| KPI-09 | Peak active power on WL-11 | REQ-PWR-001 | WL-11 | single | <= 1.5 | 0.6911 | W | 53.93 | Pass | RUN-127ac47f23 |
| KPI-10 | Camera effect energy per frame, WL-07 | REQ-PWR-002 | WL-07 | single | <= 1 | 0.02448 | mJ/frame | 97.55 | Pass | RUN-127ac47f23 |
| KPI-11 | Core area with 2048 KiB SRAM | REQ-AREA-001, REQ-MEM-001 | — | — | <= 1.5 | 1.3 | mm2 | 13.33 | Pass | RUN-127ac47f23 |
| KPI-51 | Pilot MAC rate, 16 MACs at 50 MHz | REQ-PERF-012 | — | — | = 0.0016 | 0.0016 | TOPS | 0 | Pass | RUN-9e399ebfb3 |
| KPI-53 | Pilot power on the WL-13 prompt | REQ-PWR-006 | WL-13 | prefill | <= 0.01 | 0.006476 | W | 35.24 | Pass | RUN-9e399ebfb3 |
| KPI-54 | Pilot WL-13 prompt pass (16 tokens) | REQ-PERF-013 | WL-13 | prefill | <= 1 | 0.1506 | ms | 84.94 | Pass | RUN-9e399ebfb3 |

## 3. Margins and risks

- The thinnest margins are the peak throughput rows KPI-01 and KPI-02 at 12% and the core area KPI-11 at 13.33% (RUN-127ac47f23). Peak margin comes only from the 1.4 GHz design clock, 12% above the 1.25 GHz floor of REQ-CLK-001 [S1]; if reference timing closes only at 1.25 GHz, both rows fall to 0% (DP-02, RUN-15fde73ddd). This raises RISK-015's stake.
- KPI-08 (ResNet-50, 16.84%) depends on the 0.5 utilisation: below 0.43 it fails (CLIENTNPUIP-AP-DESIGN-SPACE, section 4; RUN-efc4f093bb). RISK-017 tracks it.
- KPI-03 decode has 173.3% margin because the full 64 GB/s of REQ-MEM-003 is assumed sustained; on a 34 GB/s licensee system DP-06 still gives 17.42 tokens/s (RUN-15fde73ddd), 45% above 12 [A3].
- KPI-04 and KPI-05 assume W4A16 products run at the INT8 MAC rate, because the model has one rate per point; ADR-0003 runs INT4-by-INT16 products at the INT8 rate, so no derating applies, and if the PE ran them at half rate the times would double to 289.3 and 1914 ms, still under 500 and 3000 ms [A4].

## 4. Model limits

- The model is first-order: one utilisation for every compute-bound phase, no DMA and compute overlap losses, no host or driver overhead, and one energy per operation for every format. Before G4 the selected point is to be cross-checked with a cycle-level tool (SCALE-Sim or LLMCompass) and recorded with `npu-perf import`; none is installed in this environment [S2].
- Precision does not change the modelled MAC rate, so REQ-PERF-002 (INT4 weights at twice the INT8 rate) and REQ-NUM-004 (FP16 at half) are not modelled; both are `Should` rows carried by the Block table (BLK-mac-array).
- WL-05 and WL-09 are not modelled (CLIENTNPUIP-AP-WORKLOAD-ANALYSIS, Not modelled); REQ-PERF-008 and REQ-PERF-010 have no KPI yet.

## 5. Pilot KPIs (Sky130 tile, DP-51)

The pilot slice runs on another node, so its KPIs are evaluated at the `Pilot` design point DP-51 with `perf/pilot/` (RUN-9e399ebfb3); the KPI table carries its rows KPI-51, KPI-53 and KPI-54.

- KPI-51 is an exact target: REQ-PERF-012 fixes exactly 16 MACs per cycle at the 50 MHz template clock [S1], so the model meets it at 0% margin by construction, and G3 exempts an exact target from the margin.
- The pilot cell area of REQ-AREA-002 models 0.08034 mm² against 0.086573 mm², a margin of 7.195% (RUN-9e399ebfb3), below the G3 margin, so it is not a row of the KPI table: it is the fit ADR-0001 accepted at 92.7% of the usable area (RISK-008), carried by the Block table and the pilot area tree of the block budget, and tracked as RISK-018.
- The whole WL-13 forward pass is the prompt pass plus four decode steps of 0.0736 ms (RUN-710b35648f): 0.445 ms, about 22,250 cycles at 50 MHz against the 50,000 of REQ-PERF-013 [A5].

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): acceptance criteria of REQ-PERF-001, -003, -004, -005, -006, -007 (real-time factor 0.2), -009, -011 (40.96 TOPS in four cores), -012, -013, REQ-PWR-001, -002, -006, REQ-AREA-001, -002, REQ-MEM-001, REQ-CLK-001.
- [S2] H. Zhang et al., "LLMCompass: enabling efficient hardware design for large language model inference", ISCA 2024, https://github.com/PrincetonUniversity/LLMCompass; R. Raj et al., SCALE-Sim v3, https://github.com/scalesim-project/scale-sim-v3.

## Assumptions

- [A1] Real-time factor = processing time ÷ audio duration (CLIENTNPUIP-PR-WORKLOAD-CATALOGUE metric definition); 0.2 × 10 ms = 2 ms per hop.
- [A2] Four identical cores have four times one core's peak; 40.96 ÷ 4 = 10.24 TOPS per core.
- [A3] 17.42 ÷ 12 − 1 ≈ 45%, from DP-06's modelled decode rate (RUN-15fde73ddd).
- [A4] 2 × 144.7 ms = 289.3 ms and 2 × 957.1 ms = 1914 ms (RUN-127ac47f23), a bound if W4A16 ran at half the INT8 rate.
- [A5] 0.1506 + 4 × 0.0736 = 0.445 ms (RUN-9e399ebfb3, RUN-710b35648f) × 50 MHz ≈ 22,250 cycles.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First KPI proof at DP-01 (RUN-127ac47f23) and the pilot KPIs at DP-51 in prose (a pilot kpi run superseded in 0.2) |
| 0.2 | 2026-12-16 | performance-modeler | Pilot KPIs KPI-51, KPI-53 and KPI-54 join the KPI table at the `Pilot` point DP-51 (RUN-9e399ebfb3); KPI-51 becomes the exact target `= 0.0016` of REQ-PERF-012 |
