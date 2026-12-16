# edge-llm-m2 performance model

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-PERFORMANCE-MODEL | 0.1 | Draft | 2026-12-16 | performance-modeler |

> The KPIs of the frozen specification evaluated at the selected design point DP-02 (CAND-02, ADR-0005) by `npu-perf kpi` (RUN-5ee533ce85) from `perf/model.toml`, `perf/arch.toml` and `perf/kpis.toml`. The KPI table is pasted from the run.

## 1. Operating point

DP-02: 6144 MACs at 1000 MHz, 4096 KB of SRAM, 23.87 GB/s of sustained LPDDR4X bandwidth (70 % of the 34.1 GB/s peak), 12.29 TOPS INT8 peak, 14.03 mm² modelled die area (RUN-ef4038c86f). Technology constants, utilisation and DRAM efficiency are those of `EDGELLMM2-AP-DESIGN-SPACE` [S1].

## 2. KPI table

| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| KPI-01 | Peak INT8 compute | REQ-PERF-001 | — | — | >= 10.24 | 12.29 | TOPS | 20 | Pass | RUN-5ee533ce85 |
| KPI-02 | W4A8 peak: MACs at 1000 MHz for 20.48 TOPS | REQ-PERF-002 | — | — | >= 5120 | 6144 | MACs | 20 | Pass | RUN-5ee533ce85 |
| KPI-03 | Decode, Llama 3.2 3B, WL-01 | REQ-PERF-003, REQ-MEM-003 | WL-01 | decode | >= 8 | 9.642 | tokens/s | 20.53 | Pass | RUN-5ee533ce85 |
| KPI-04 | First token, Llama 3.2 3B, WL-02 | REQ-PERF-004 | WL-02 | prefill | <= 1500 | 808.2 | ms | 46.12 | Pass | RUN-5ee533ce85 |
| KPI-05 | First token, Llama 3.2 1B, WL-05 | REQ-PERF-006 | WL-05 | prefill | <= 600 | 280.1 | ms | 53.32 | Pass | RUN-5ee533ce85 |
| KPI-06 | YOLO11m single camera, WL-11 | REQ-PERF-010 | WL-11 | single | >= 50 | 108.3 | frames/s | 116.5 | Pass | RUN-5ee533ce85 |
| KPI-07 | YOLO11s four cameras, WL-13 (rounds of four frames) | REQ-PERF-011 | WL-13 | single | >= 30 | 85.33 | frames/s per stream | 184.4 | Pass | RUN-5ee533ce85 |
| KPI-08 | Typical module power, WL-01 decode | REQ-PWR-002 | WL-01 | decode | <= 3 | 1.977 | W | 34.1 | Pass | RUN-5ee533ce85 |
| KPI-09 | Maximum module power, worst workload (WL-14) | REQ-PWR-001, REQ-PWR-007 | WL-14 | single | <= 5 | 3.755 | W | 24.9 | Pass | RUN-5ee533ce85 |
| KPI-10 | Production die area | REQ-AREA-001 | — | — | <= 20 | 14.03 | mm2 | 29.84 | Pass | RUN-5ee533ce85 |
| KPI-11 | Decode, Llama 3.2 1B, WL-04 | REQ-PERF-005 | WL-04 | decode | >= 18 | 21.7 | tokens/s | 20.54 | Pass | RUN-5ee533ce85 |
| KPI-12 | First token, 3906-token prompt, WL-08 | REQ-PERF-008 | WL-08 | prefill | <= 6000 | 3348 | ms | 44.21 | Pass | RUN-5ee533ce85 |
| KPI-13 | Decode energy, WL-10 | REQ-PWR-005 | WL-10 | decode | <= 400 | 205 | mJ/token | 48.74 | Pass | RUN-5ee533ce85 |
| KPI-14 | ResNet50-v1.5 classification, WL-14 | REQ-PERF-012 | WL-14 | single | >= 400 | 899.1 | images/s | 124.8 | Pass | RUN-5ee533ce85 |
| KPI-15 | Detection energy, WL-16 (15 frames/s per W) | REQ-PWR-006 | WL-16 | single | <= 66.67 | 28.27 | mJ/frame | 57.59 | Pass | RUN-5ee533ce85 |
| KPI-16 | Pilot slice contained in the array (coverage row) | REQ-PERF-014, REQ-NUM-008 | — | — | >= 8 | 6144 | MACs | 76700 | Pass | RUN-5ee533ce85 |

Notes on the rows:

- **KPI-02** restates REQ-PERF-002 (W4A8 peak at least 20.48 TOPS [S2]) in a metric the engine has: at the fixed 1000 MHz clock of REQ-CLK-001 and four W4A8 operations per MAC per cycle (ADR-0002), 20.48 TOPS needs 5120 MACs [A1]; DP-02's 6144 MACs give 24.58 TOPS [A1].
- **KPI-07** counts rounds of four frames, one per stream, so 85.33 rounds/s is 85.33 frames/s on every stream (RUN-5ee533ce85).
- **KPI-09** is the highest module power over every modelled workload, which falls on WL-14 (RUN-ef4038c86f); WL-02 prefill draws 2.617 W (RUN-ef4038c86f). REQ-PWR-007's 1.6 A at 3.3 V is 5.28 W [S2] [A2], so the 5.0 W target covers both.
- **KPI-15** restates REQ-PWR-006 (15 frames/s per W [S2]) exactly: frames per second per watt is frames per joule, so 15 frames/J is at most 66.67 mJ per frame [A3].
- **KPI-16** exists because the G3 check needs every `Must` REQ-PERF- on a KPI row. REQ-PERF-014 asks the pilot to match the golden model bit for bit, which no throughput metric measures; this row only records that the production array contains the pilot's 8-MAC slice [S2]. The bit-exact proof is the golden run cited in `EDGELLMM2-AP-GOLDEN` and the verification plan of S5.

## 3. Margins and risks

- Every KPI passes with at least 20 % margin at the nominal constants, double the 10 % G3 margin (RUN-5ee533ce85), and at least 13 % at the pessimistic corner (`EDGELLMM2-AP-DESIGN-SPACE`, RUN-e1bc2dc09e).
- **Thinnest: decode (KPI-03, KPI-11) at 20.5 %.** It rests on the 70 % sustained DRAM efficiency [S1]; below about 64 % it drops under the G3 margin (RISK-016). The model also leaves out the 5 ms of nonlinear operations and synchronisation and the 1 ms token return of the S3 decode-time tree [S3]: adding them gives 103.7 + 6 = 109.7 ms per WL-01 token, 9.12 tokens/s, still 14 % above 8 [A4].
- **Time to first token (KPI-04)** is the prefill time only; adding the S3 tree's 5 ms prompt transfer and one 103.7 ms decode step gives about 917 ms against 1500 ms [S3] [A4].
- **Peak compute (KPI-01, KPI-02)** carries 20 % margin by construction: the S3 sizing of 5120 MACs had none (DP-04 of `EDGELLMM2-AP-DESIGN-SPACE`).

## 4. Model limits

- One utilisation (0.6 of the INT8 peak) for every phase and dataflow; the W4A8 double rate is not credited, so prefill KPIs are conservative [S1].
- Module power is modelled from three energy constants and a static term with regulator losses folded in [S1]; LPDDR4X and PCIe PHY power come from the S3 budget leaves, not from vendor data (RISK-015).
- Concurrent workloads (WL-17) are not modelled; `EDGELLMM2-AP-ARCHITECTURE-SPEC` checks their combined bandwidth by hand.
- Vision traffic uses an estimated feature-map spill (`EDGELLMM2-AP-WORKLOAD-ANALYSIS`, assumption A3); every vision throughput KPI has over 100 % margin (KPI-06, KPI-07, KPI-14 in RUN-5ee533ce85), so the estimate does not decide a verdict.
- No cycle-level cross-check was run: none of Timeloop, ZigZag, SCALE-Sim, LLMCompass or ONNXim is installed in this environment (`config/toolchain.lock`). The S5 or S6 work should record one as an `import` run.

## Sources

- [S1] Project file `docs/architecture-and-plan/architecture/design-space.md` (EDGELLMM2-AP-DESIGN-SPACE): technology constants, utilisation 0.6, DRAM efficiency 70 %, pessimistic corner.
- [S2] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-PERF-002 (20.48 TOPS W4A8 at 1.0 GHz), REQ-PERF-014, REQ-PWR-006 (15 frames/s per W), REQ-PWR-007 (1.6 A at 3.3 V), REQ-CLK-001 (1.0 GHz), pilot of 8 W4A8 MACs (assumption A10 of the SRS).
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): decode-time tree (5 ms nonlinear and synchronisation, 1 ms token return) and first-token tree (5 ms prompt transfer, one decode step).

## Assumptions

- [A1] 5120 MACs x 4 operations x 1000 MHz = 20.48 TOPS; 6144 x 4 x 1000 MHz = 24.58 TOPS (ADR-0002: each 8 x 8 multiplier splits into two 4 x 8 products).
- [A2] 1.6 A x 3.3 V = 5.28 W.
- [A3] 1 ÷ 15 frames/J = 0.06667 J = 66.67 mJ per frame.
- [A4] 1000 ÷ 9.642 tokens/s = 103.7 ms per token (RUN-5ee533ce85); 103.7 + 5 + 1 = 109.7 ms, i.e. 9.12 tokens/s; 808.2 + 5 + 103.7 ≈ 917 ms.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First KPI proof at DP-02 (RUN-5ee533ce85): sixteen KPIs, all passing with at least 20 % margin |
