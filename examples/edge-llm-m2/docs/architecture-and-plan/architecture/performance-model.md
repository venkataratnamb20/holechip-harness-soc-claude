# edge-llm-m2 performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-PERFORMANCE-MODEL | 0.2 | Draft | 2026-12-17 | performance-modeler |

> The KPIs of the frozen specification evaluated at the selected design point DP-02 (CAND-02, ADR-0005) by `npu-perf kpi` at engine version 3 (RUN-f13de004ab) from `perf/model.toml`, `perf/arch.toml` and `perf/kpis.toml`. The KPI table is pasted from the run.

## 1. Operating point

DP-02: 5,120 MACs at 1000 MHz, the operating point SPEC-003 and SPEC-095 fix [S4]; 4096 KB of SRAM; 23.87 GB/s of sustained LPDDR4X bandwidth (70 % of the 34.1 GB/s peak); 10.24 TOPS at the INT8 rate and 20.48 TOPS at the W4A8 rate; a 15.33 mm² die (RUN-3055ae71f6). Technology constants, rates, engines, utilisation and DRAM efficiency are those of `EDGELLMM2-AP-DESIGN-SPACE` [S1]. Power and energy are at the module's 3.3 V M.2 supply (plane `supply`), referred through the explicit 85 % regulator efficiency, with static power at the 105 °C junction limit [S1].

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Peak INT8 compute | REQ-PERF-001 | — | — | = 10.24 | 10.24 | TOPS | 0 | Pass | RUN-f13de004ab |
| KPI-03 | Decode, Llama 3.2 3B, WL-01 | REQ-PERF-003 | WL-01 | decode | >= 8 | 12.19 | tokens/s | 52.35 | Pass | RUN-f13de004ab |
| KPI-04 | First token, Llama 3.2 3B, WL-02 | REQ-PERF-004 | WL-02 | prefill | <= 1500 | 535.2 | ms | 64.32 | Pass | RUN-f13de004ab |
| KPI-05 | First token, Llama 3.2 1B, WL-05 | REQ-PERF-006 | WL-05 | prefill | <= 600 | 196.1 | ms | 67.32 | Pass | RUN-f13de004ab |
| KPI-06 | YOLO11m single camera, WL-11 | REQ-PERF-010 | WL-11 | single | >= 50 | 90.22 | frames/s | 80.44 | Pass | RUN-f13de004ab |
| KPI-07 | YOLO11s four cameras, WL-13 (rounds of four frames) | REQ-PERF-011 | WL-13 | single | >= 30 | 71.11 | frames/s per stream | 137 | Pass | RUN-f13de004ab |
| KPI-08 | Typical module power, WL-01 decode at 8 tokens/s | REQ-PWR-002 | WL-01 | decode | <= 3 | 1.918 | W | 36.06 | Pass | RUN-f13de004ab |
| KPI-09 | Maximum module power, highest phase (WL-02 prefill at the W4A8 rate, Tj 105 C) | REQ-PWR-001, REQ-PWR-007 | WL-02 | prefill | <= 5 | 4.003 | W | 19.94 | Pass | RUN-f13de004ab |
| KPI-10 | Production die area | REQ-AREA-001 | — | — | <= 20 | 15.33 | mm2 die | 23.34 | Pass | RUN-f13de004ab |
| KPI-11 | Decode, Llama 3.2 1B, WL-04 | REQ-PERF-005 | WL-04 | decode | >= 18 | 29.85 | tokens/s | 65.86 | Pass | RUN-f13de004ab |
| KPI-12 | First token, 3906-token prompt, WL-08 | REQ-PERF-008 | WL-08 | prefill | <= 6000 | 2435 | ms | 59.42 | Pass | RUN-f13de004ab |
| KPI-13 | Decode energy, WL-10 | REQ-PWR-005 | WL-10 | decode | <= 400 | 196.3 | mJ/token | 50.93 | Pass | RUN-f13de004ab |
| KPI-14 | ResNet50-v1.5 classification, WL-14 | REQ-PERF-012 | WL-14 | single | >= 400 | 749.3 | images/s | 87.32 | Pass | RUN-f13de004ab |
| KPI-15 | Detection energy, WL-16 (15 frames/s per W) | REQ-PWR-006 | WL-16 | single | <= 66.67 | 33.95 | mJ/frame | 49.08 | Pass | RUN-f13de004ab |

Notes on the rows:

- **KPI-01** is an exact target. REQ-PERF-001 defines peak compute as MACs x 2 x clock [S2], and SPEC-001 and SPEC-003 fix it at 5,120 MACs and 1.0 GHz [S4], so the peak is 10.24 TOPS by definition and a margin above it would need more MACs than the frozen specification allows. The previous revision carried 6,144 MACs to show a 20 % margin here; that exceeded SPEC-003 and is withdrawn (ADR-0005).
- **REQ-PERF-002** (20.48 TOPS W4A8) has no KPI row: the engine's `peak_tops` is the base rate. It is carried by the GEMM row of `EDGELLMM2-AP-ISA`, whose W4A8 mode provides it, and it is modelled: the array's `rates` entry gives 20,480 GOPS at W4A8 for every projection and FFN operator of the language models (RUN-3055ae71f6, engine `main`), which is why KPI-04, KPI-05 and KPI-12 meet their targets with the margins above; without the rate (DP-04) WL-02 takes 1005 ms (RUN-3055ae71f6). Its closure is the `analysis` VP row of `EDGELLMM2-AP-VERIFICATION-PLAN`. The retired row 02 of the previous revision restated it as a MAC count.
- **KPI-07** counts rounds of four frames, one per stream, so 71.11 rounds/s is 71.11 frames/s on every stream (RUN-f13de004ab).
- **KPI-08** is the average module power of WL-01 decode at the 8 tokens/s that SPEC-051 and the D0-active (decode) power state name [S4]: dynamic energy per token at that rate plus static power over the whole period (duty cycle 0.656, RUN-3055ae71f6). At its full rate of 12.19 tokens/s decode draws 2.393 W (RUN-3055ae71f6).
- **KPI-09** is the highest-power phase of every modelled workload, WL-02 prefill at the W4A8 rate, at the 105 °C junction (RUN-3055ae71f6); the energy per operation at the W4A8 rate is taken equal to the INT8 one, an upper bound. REQ-PWR-007's 1.6 A at 3.3 V is 5.28 W [S2] [A2], so the 5.0 W target covers both.
- **KPI-10** is die area (`mm2 die`): the engine's area constants are die-referred (cells at 70 % placement utilisation, SRAM macros with halos, PHY and IO die leaves) [S1], and `EDGELLMM2-AP-PD-PLAN` checks the production die fit of the cell-area budget.
- **KPI-15** restates REQ-PWR-006 (15 frames/s per W [S2]) exactly: frames per second per watt is frames per joule, so 15 frames/J is at most 66.67 mJ per frame [A3].
- **Retired rows.** Row 02 (above) and row 16, a MAC-count row for REQ-PERF-014 and REQ-NUM-008 whose margin meant nothing; both requirements are carried by the pilot GEMM row of `EDGELLMM2-AP-NUMERICS` and proven by the golden model and the verification plan.

## 3. Margins and risks

- Every KPI passes at the specified operating point with at least 19.9 % margin (KPI-09), except the exact KPI-01 (RUN-f13de004ab), and every target also holds at the pessimistic corner (`EDGELLMM2-AP-DESIGN-SPACE`, RUN-7b13b712a3).
- **Maximum power (KPI-09) is the thinnest:** 4.003 W at the supply, 19.9 % under 5.0 W, with the W4A8 rate, the INT8 energy per operation and the hot leakage all at their conservative values; 4.397 W at the pessimistic corner (RUN-7b13b712a3). The hot-leakage factor is an estimate (RISK-022).
- **Decode (KPI-03, KPI-11)** rests on the 70 % sustained DRAM efficiency [S1]: it keeps the 10 % G3 margin down to about 51 % efficiency (RISK-016). The model also leaves out the 5 ms of nonlinear operations and synchronisation and the 1 ms token return of the S3 decode-time tree [S3]: adding them gives 82.05 + 6 = 88.05 ms per WL-01 token, 11.36 tokens/s, still 42 % above 8 [A4].
- **Time to first token (KPI-04)** is the prefill time only; adding the S3 tree's 5 ms prompt transfer and one 82.05 ms decode step gives about 622 ms against 1500 ms [S3] [A4].

## 4. Model limits

- One utilisation per engine (0.6 of the array's peak at either rate, 0.7 on the nonlinear engine) for every phase and dataflow [S1].
- Operators run one after another: the model adds their times and does not overlap the weight stream of one operator with the compute of another, which over-states prefill time slightly.
- Module power is modelled from three energy constants, a static term and the regulator efficiency [S1]; LPDDR4X and PCIe PHY power come from the S3 budget leaves, not from vendor data (RISK-015), and the hot leakage is an estimate (RISK-022).
- Concurrent workloads (WL-17) are not modelled; `EDGELLMM2-AP-ARCHITECTURE-SPEC` checks their combined bandwidth by hand.
- Vision traffic uses an estimated feature-map spill (`EDGELLMM2-AP-WORKLOAD-ANALYSIS`, assumption A3); every vision throughput KPI has at least 80 % margin (KPI-06, KPI-07, KPI-14 in RUN-f13de004ab), so the estimate does not decide a verdict.
- No cycle-level cross-check was run: none of Timeloop, ZigZag, SCALE-Sim, LLMCompass or ONNXim is installed in this environment (`config/toolchain.lock`). The pre-silicon throughput item of `EDGELLMM2-AP-VERIFICATION-PLAN` (emulation at S13) and an `import` run in S6 close that gap.

## Sources

- [S1] Project file `docs/architecture-and-plan/architecture/design-space.md` (EDGELLMM2-AP-DESIGN-SPACE): technology constants, rates and engines, utilisation, DRAM efficiency, regulator efficiency 0.85, static power at Tj 105 °C, die-referred areas, pessimistic corner.
- [S2] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-PERF-001 (peak = MACs x 2 x clock, 10.24 TOPS), REQ-PERF-002 (20.48 TOPS W4A8 at 1.0 GHz), REQ-PERF-014, REQ-PWR-001 (5.0 W at the M.2 3.3 V supply), REQ-PWR-006 (15 frames/s per W), REQ-PWR-007 (1.6 A at 3.3 V), REQ-CLK-001 (1.0 GHz).
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): decode-time tree (5 ms nonlinear and synchronisation, 1 ms token return) and first-token tree (5 ms prompt transfer, one decode step).
- [S4] Project file `docs/product-research/requirements/target-spec-sheet.md` (EDGELLMM2-PR-TARGET-SPEC, frozen): SPEC-001 (10.24 TOPS), SPEC-003 (5,120 MACs), SPEC-051 (3.0 W, WL-01 at 8 tokens/s), SPEC-095 (1.0 GHz); and `power-states.md` (EDGELLMM2-PR-POWER-STATES): D0-active (decode) at 8 tokens/s.

## Assumptions

- [A2] 1.6 A x 3.3 V = 5.28 W.
- [A3] 1 ÷ 15 frames/J = 0.06667 J = 66.67 mJ per frame.
- [A4] 1000 ÷ 12.19 tokens/s = 82.05 ms per token (RUN-f13de004ab); 82.05 + 5 + 1 = 88.05 ms, i.e. 11.36 tokens/s; 535.2 + 5 + 82.05 ≈ 622 ms.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First KPI proof at DP-02 (engine version 1 run, superseded): sixteen KPIs |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-f13de004ab) at the frozen 5,120 MACs: KPI-01 exact; rows 02 and 16 retired (REQ-PERF-002 on the ISA GEMM row and modelled through the W4A8 rate; REQ-PERF-014 on the Numerics row); power and energy KPIs at the 3.3 V supply plane with static power at Tj 105 °C; KPI-08 at the 8 tokens/s of SPEC-051; KPI-09 at the W4A8 prefill rate; KPI-10 in die area |
