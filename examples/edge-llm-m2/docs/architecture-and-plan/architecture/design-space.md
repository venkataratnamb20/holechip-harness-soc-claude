# edge-llm-m2 design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-DESIGN-SPACE | 0.2 | Draft | 2026-12-17 | performance-modeler |

> The candidate architectures of `EDGELLMM2-AP-ARCHITECTURE-SELECTION` as design points in `perf/arch.toml`, evaluated by `npu-perf sweep` at engine version 3 (RUN-3055ae71f6) against the frozen PPA roots, at the operating point the frozen target spec sheet fixes. The chief architect selected DP-02 (CAND-02, ADR-0005).

## 1. Objective, constraints and operating point

- **Operating point.** The frozen spec sheet fixes the array at 5,120 MACs (SPEC-003) and the clock at 1.0 GHz (SPEC-095) [S4]. Every design point uses exactly that, so the candidates are compared at the specified operating point and none needs an ECO on the spec sheet. Revision 0.1 selected 6,144 MACs to give the peak-compute KPI a 10 % margin over a value the spec defines exactly; that exceeded SPEC-003 and is withdrawn (ADR-0005).
- **Objective:** maximise WL-01 decode tokens/s (REQ-PERF-003, the lead need MR-001) [S2].
- **Constraints** (each a PPA root less its margin, so a feasible point keeps the budget's reserve) [S1] [S2]:
  - die area at most 18 mm² (REQ-AREA-001: 20 mm² root, 10 % margin);
  - power on WL-02 prefill at most 4.5 W at the 3.3 V supply (REQ-PWR-001: 5.0 W root, 10 % margin); WL-02 prefill at the W4A8 rate is the highest-power phase of every point in RUN-3055ae71f6;
  - average power of WL-01 decode at 8 tokens/s at most 2.7 W at the supply (REQ-PWR-002: 3.0 W root, 10 % margin; SPEC-051 states the 8 tokens/s);
  - on-chip SRAM at least 4096 KB (REQ-MEM-004: 4 MiB);
  - peak INT8 compute at least 10.24 TOPS (REQ-PERF-001; SPEC-001 and SPEC-003 fix it at exactly that).
- Every point uses the 64-bit LPDDR4X interface of REQ-IF-003 and ADR-0003 (34.1 GB/s peak [S2]).

## 2. Technology and model basis

The SRS KPIs are production KPIs, so `perf/arch.toml` holds constants for the production node, a 16nm-class FinFET (REQ-PROC-002, ADR-0006). Energies and static power are **point-of-load (core-rail) values**; the regulator efficiency of the S3 budget (85 % [S1]) is stated explicitly as `regulator_efficiency`, so the engine refers every power and energy metric to the module's 3.3 V M.2 supply, the plane REQ-PWR-001, -002, -005, -006 and -007 are written at [S2]. Areas are **die-referred** (logic cell area divided by the placement utilisation, macro outlines with their halo, PHY and IO die leaves), so the area metric is a die area that KPI-10 can compare with REQ-AREA-001.

| Constant | Value | Basis |
| --- | --- | --- |
| Area per MAC (die) | 471 µm²: 330 µm² of cells at 70 % placement utilisation | [A1] |
| SRAM area per KB (die) | 1100 µm²: 1000 µm² macro outline plus 10 % halo and channel | [S1] [A2] |
| Fixed die area (LPDDR4X 3.0, PCIe 1.5, IO ring and PLLs 3.0, control 0.6, DMA 0.15 mm²) | 8.25 mm² | [S1] [A12] |
| Energy per operation (core rail) | 0.2125 pJ | [A3] |
| Energy per DRAM byte (core rail) | 48.45 pJ | [S1] [A4] |
| Static power (core rail, Tj 105 °C) | 860 mW | [S1] [A5] |
| Regulator efficiency, 3.3 V supply to point-of-load rails | 0.85 | [S1] [A9] |
| Sustained DRAM bandwidth | 23.87 GB/s (70 % of 34.1) | [S2] [S3] [A6] |
| Utilisation of the array's peak | 0.6 | [A7] |
| Nonlinear engine | 128 lanes, 2 operations per lane per cycle, utilisation 0.7, 1286 µm² per lane (die) | [A10] |

- **Rates.** The array's base rate is INT8 x INT8, 2 operations per MAC per cycle: 10.24 TOPS at 5,120 MACs and 1000 MHz (RUN-3055ae71f6). Each multiplier splits into two 4 x 8 products (ADR-0002), so `rates = { W4A8 = 4 }` gives the W4A8 rate, 20,480 GOPS (RUN-3055ae71f6, engine `main`). The language models run at precision W4A8 (`perf/model.toml`): their projections and FFN take the W4A8 rate, while the attention products (8-bit K and V) and the 8-bit LM head run on engine `int8`, which is the same array at its INT8 x INT8 rate (it carries a token area of 1e-4 µm² per MAC because the engine format needs a positive area; the array's area is counted once, in `main`) [A10]. Softmax, norms, activations and RoPE run on their own engine with its own roof.
- **Peak power is modelled at the W4A8 rate and the hot corner.** The energy per operation is the same at both rates, which over-states a 4 x 8 product (about half an 8 x 8 one), and the static power is the leakage at the 105 °C junction limit of REQ-REL-002 [A5], so the modelled maximum is an upper bound.
- `DRAM (GB/s)` in the table below is the sustained bandwidth, not the interface peak.

## 3. Design points

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | weight-stationary | 5120 | 1000 | 4096 | 23.87 | INT8 | 10.24 | 15.33 | 4.003 | No | RUN-3055ae71f6 |
| DP-02 | output-stationary | 5120 | 1000 | 4096 | 23.87 | INT8 | 10.24 | 15.33 | 4.003 | Yes | RUN-3055ae71f6 |
| DP-03 | vector | 5120 | 1000 | 5120 | 23.87 | INT8 | 10.24 | 17.49 | 3.432 | No | RUN-3055ae71f6 |
| DP-04 | output-stationary | 5120 | 1000 | 4096 | 23.87 | INT8 | 10.24 | 14.75 | 3.641 | No | RUN-3055ae71f6 |

`Precision` is the array's base precision; DP-01 to DP-03 also run W4A8 at twice the rate, DP-04 does not. `Peak (TOPS)` is the base (INT8) rate. `Power (W)` is the highest module power at the 3.3 V supply over all modelled workload phases, and `Area (mm2)` the die area (RUN-3055ae71f6).

## 4. Comparison

- **DP-01 (CAND-01, 80 x 64 weight-stationary array) and DP-02 (CAND-02, 80 x 64 hybrid array in 8 clusters).** The model gives them identical results: WL-02 prefill in 535.2 ms, WL-01 decode at 12.19 tokens/s, 15.33 mm² and a 4.003 W worst case (RUN-3055ae71f6). Both use one utilisation; at batch-1 decode both are bound by DRAM bandwidth, not by how the array is fed (a weight-stationary array loads 128 4-bit weights per cycle into its registers, against the 23.87 bytes per cycle the DRAM delivers [A11]). The run cannot separate them, and `EDGELLMM2-AP-ARCHITECTURE-SELECTION` scores their decode equally. The sweep's `Yes` on DP-01 is only the first feasible point winning a tie on the objective.
- **DP-03 (CAND-03, eight vector cores with 640-MAC matrix engines).** Same decode (12.18 tokens/s), but slower prefill (WL-02 in 661.3 ms) and vision (WL-11 at 75.18 frames/s) at its lower utilisation, and the largest die, 17.49 mm², because it counts the eight cores and their 1024 KB of local memory (RUN-3055ae71f6) [A11].
- **DP-04 (CAND-02 without the W4A8 rate).** Plain INT8 multipliers save 0.58 mm² (14.75 against 15.33 mm², RUN-3055ae71f6) but nearly double the time to first token: WL-02 in 1005 ms against 535.2 ms (RUN-3055ae71f6), and at the pessimistic corner 1501 ms, which misses REQ-PERF-004's 1500 ms (RUN-7b13b712a3). It also cannot provide REQ-PERF-002's W4A8 peak. This is the evidence for the split multiplier of ADR-0002.
- **Ridge.** At DP-02 the INT8 ridge is 6144 GOPS ÷ 23.87 GB/s ≈ 257 operations per byte, and the W4A8 ridge twice that (RUN-3055ae71f6): every decode phase (3.29 to 3.68 operations per byte) sits two orders of magnitude below it and every prefill and vision phase above it (`EDGELLMM2-AP-ROOFLINE`).

## 5. Sensitivity

The pessimistic corner `perf/arch-pessimistic.toml` lowers the utilisation to 0.4, the DRAM efficiency to the 65.9 % FlightLLM measured [S3], the regulator efficiency to 0.80, and raises the energy per operation, the energy per DRAM byte and the static power [A8]; its sweep is RUN-7b13b712a3.

| Point | Metric | Nominal (RUN-3055ae71f6) | Pessimistic (RUN-7b13b712a3) | Target [S2] |
| --- | --- | --- | --- | --- |
| DP-02 | WL-01 decode tokens/s | 12.19 | 11.47 | 8 |
| DP-02 | WL-02 time to first token, ms | 535.2 | 795.9 | 1500 |
| DP-02 | WL-05 time to first token, ms | 196.1 | 289.5 | 600 |
| DP-02 | WL-04 decode tokens/s | 29.85 | 28.1 | 18 |
| DP-02 | WL-08 time to first token, ms | 2435 | 3627 | 6000 |
| DP-02 | WL-01 average power at 8 tokens/s, W | 1.918 | 2.617 | 3.0 |
| DP-02 | WL-01 power at full decode rate, W | 2.393 | 3.132 | — |
| DP-02 | WL-10 energy per token, mJ | 196.3 | 273 | 400 |
| DP-02 | WL-11 frames/s | 90.22 | 60.15 | 50 |
| DP-02 | WL-16 energy per frame, mJ | 33.95 | 56.56 | 66.67 |
| DP-02 | Highest power (WL-02 prefill), W | 4.003 | 4.397 | 5.0 |

- Every DP-02 target holds at the pessimistic corner. The thinnest margins there are WL-16 energy (56.56 against 66.67 mJ, 15 %) and WL-11 (60.15 against 50 frames/s, 20 %), and the highest power, 4.397 W, stays under the 4.5 W left after REQ-PWR-001's reserve (RUN-7b13b712a3).
- Decode at its full rate draws 3.132 W at the pessimistic corner (RUN-7b13b712a3), above 3.0 W; REQ-PWR-002 is written at 8 tokens/s (SPEC-051) [S2] [S4], where it draws 2.617 W. The runtime therefore paces decode to the requested rate, or uses the 0.5 GHz decode point of the S3 DVFS table, which the model does not credit (RISK-021).
- At the pessimistic corner DP-03 misses REQ-PERF-010 (49.62 against 50 frames/s) and DP-04 misses REQ-PERF-004 (1501 against 1500 ms) (RUN-7b13b712a3).
- Decode margin rests on the 70 % sustained DRAM efficiency: WL-01 meets 8 tokens/s down to 8 × 1958 MB ÷ 34.1 GB/s ≈ 46 % efficiency and keeps the 10 % G3 margin down to about 51 % (RUN-eba433fee0 traffic) [A6]. RISK-016 tracks it.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md`, document EDGELLMM2-PR-PPA-BUDGET (frozen at G2): area roots and leaves (20 mm² root with 10 % margin; LPDDR4X 3.0, PCIe 1.5, IO ring 3.0, control 0.6, nonlinear engines and DMA 0.3 mm²; 4 MiB SRAM in 4.1 mm² from a 0.074 µm² bitcell at 60 % array efficiency); decode-power leaves (LPDDR4X devices 600 mW, controller and PHY 350 mW, PCIe 250 mW, control 100 mW at 19.5 GB/s); idle leaves (NPU and SRAM leakage 120 mW, DRAM self-refresh 30 mW); NPU 1.5 W and SRAM 0.3 W at the full 20.48 TOPS; regulator efficiency 85 %; 0.28 mm² per million gate equivalents.
- [S2] Project file `docs/product-research/requirements/srs.md`, document EDGELLMM2-PR-SRS (frozen at G2): REQ-PERF-001 (10.24 TOPS), REQ-PERF-002 (20.48 TOPS W4A8), REQ-PERF-003 (8 tokens/s), REQ-PERF-004 (1.5 s), REQ-PERF-005 (18 tokens/s), REQ-PERF-006 (0.6 s), REQ-PERF-008 (6 s), REQ-PERF-010 (50 frames/s), REQ-PWR-001 (5.0 W at the 3.3 V supply, 70 °C ambient), REQ-PWR-002 (3.0 W on WL-01), REQ-PWR-005 (2.5 tokens/J), REQ-PWR-006 (15 frames/s per W), REQ-MEM-002 (34.1 GB/s), REQ-MEM-004 (4 MiB), REQ-AREA-001 (20 mm²), REQ-CLK-001 (1.0 GHz), REQ-REL-002 (105 °C junction).
- [S3] S. Zeng et al., FlightLLM, FPGA 2024, arXiv 2401.03868, https://arxiv.org/abs/2401.03868 (65.9 % HBM bandwidth utilisation on the U280 for decode), read 2026-12-16; also REF-flightllm of `EDGELLMM2-AP-SOTA-SURVEY`. Not pinned (arxiv.org refused by the session's network policy).
- [S4] Project file `docs/product-research/requirements/target-spec-sheet.md`, document EDGELLMM2-PR-TARGET-SPEC (frozen at G2): SPEC-001 (10.24 TOPS), SPEC-002 (20.48 TOPS W4A8), SPEC-003 (5,120 MACs, each split into two W4A8 products), SPEC-051 (3.0 W, WL-01 at 8 tokens/s), SPEC-095 (1.0 GHz).

## Assumptions

- [A1] Cell area per MAC: about 800 gate equivalents for an INT8 MAC that splits into two 4 x 8 products (ADR-0002), its array registers and one 32-bit accumulator, plus about 370 gate equivalents for the second 32-bit accumulator and adder the W4A8 mode needs (each PE owns two outputs, `EDGELLMM2-AP-ARCHITECTURE-SPEC`), at 0.28 µm² per placed gate equivalent [S1]: 1,170 × 0.28 ≈ 328 µm², with array wiring about 330 µm². Divided by a 70 % placement utilisation: 471 µm² of die. DP-04's INT8-only MAC: 250 µm² of cells, 357 µm² of die. Low confidence until synthesis (RISK-015).
- [A2] SRAM: 4.1 mm² ÷ 4096 KB ≈ 1001 µm² of macro outline per KB [S1], rounded to 1000, plus 10 % for macro halos and routing channels: 1100 µm² of die per KB. Low confidence (RISK-015).
- [A3] Energy per operation on the core rail: 0.25 pJ at the module boundary × 0.85 = 0.2125 pJ; 0.25 pJ is about 2.4 times the S3 budget's implied 0.103 pJ ((1.5 W + 0.3 W) ÷ 20.48 TOPS ÷ 0.85 [S1]) and covers the MAC, SRAM operand traffic, clock tree and control. The same value is used at the W4A8 rate, which over-states it. Conservative, Low confidence.
- [A4] Energy per DRAM byte on the point-of-load rails: (600 + 350) mW ÷ 19.5 GB/s = 48.7 pJ [S1], taken as 48.45 pJ (57 pJ at the module boundary × 0.85).
- [A5] Static power on the core rails at the 105 °C junction limit: PCIe in L0 250 mW, control core 100 mW and DRAM background 30 mW [S1], plus the 120 mW NPU and SRAM leakage of the S3 idle tree [S1] taken as a 25 °C value and multiplied by 4 for a 16nm-class FinFET at 105 °C: 250 + 100 + 30 + 480 = 860 mW. The factor 4 is an engineering estimate with Low confidence (no foundry data in the open flow); the pessimistic corner takes 33 % more. Every KPI uses the hot value, so the typical-temperature power is lower.
- [A6] Sustained DRAM efficiency of 70 %, between the 65.9 % FlightLLM measured [S3] and the 75 % of the S3 decode-time tree [S1]: 34.1 × 0.70 = 23.87 GB/s. RISK-016. 8 × 1958 MB ÷ 34.1 GB/s = 45.9 % is the efficiency at which WL-01 decode just meets 8 tokens/s; with the 10 % margin about 50.5 %.
- [A7] Utilisation 0.6 of the array's peak on prefill GEMMs and convolutions, at either rate. The S3 sizing assumed 50 % of the W4A8 peak (SRS section 5 [S2]); 0.6 of the INT8 peak was the previous basis. Replace with a SCALE-Sim or Timeloop result as an `import` run.
- [A8] Pessimistic corner: utilisation 0.4 (0.33 for DP-03, 0.5 on the nonlinear engine, 0.25 on DP-03's vector engine); DRAM 34.1 × 0.659 = 22.47 GB/s [S3]; 0.2975 pJ per operation (+40 %), 59.6 pJ per DRAM byte (+23 %), 1144 mW static (+33 %); regulator efficiency 0.80.
- [A9] Regulator efficiency 85 % from the 3.3 V M.2 supply to every point-of-load rail (core, SRAM, LPDDR4X VDD1, VDD2 and VDDQ, PCIe PHY), the S3 budget's assumption [S1]; stated explicitly in `perf/arch.toml` so the power KPIs are supply-referred.
- [A10] Engines: `int8` is the main array viewed at its INT8 x INT8 rate for the attention products on INT8 K and V and for the 8-bit LM head; `nonlinear` is 128 lanes of 16-bit table, multiply and add units at 1000 MHz, 2 operations per lane per cycle, 0.7 utilisation (row passes for max, exponent and sum, normalisation), 900 µm² of cells per lane at 70 % placement: 1286 µm² of die per lane, 0.165 mm² in all, inside the S3 leaf of 0.3 mm² [S1].
- [A11] CAND-03: eight RISC-V vector cores, each with a 640-MAC matrix engine and 128 KB of local memory; nonlinear operators as RVV code on 8 × 16 INT8 lanes at 0.35 utilisation; each core with its vector unit about 0.15 mm² of die (1.2 mm² in all, 9,375 µm² per lane); matrix utilisation 0.5 for a programmable cluster. CAND-01: a weight-stationary 80 x 64 array loads 64 bytes of weights per cycle into its registers (128 INT4 weights), above the 23.87 bytes per cycle the DRAM delivers at 1000 MHz, so its decode is DRAM-bound like CAND-02's. Medium confidence.
- [A12] Fixed die area: the S3 die leaves for LPDDR4X (3.0 mm²), PCIe (1.5 mm²), IO ring and PLLs (3.0 mm²) and control (0.6 mm²) [S1], plus 0.15 mm² for the DMA and scheduler (0.1 mm² of cells at 70 %); the nonlinear engines are counted in their engine.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First sweep of the three candidates and the S3 sizing (engine version 1, superseded); DP-02 selected by the chief architect; pessimistic corner |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-3055ae71f6, RUN-7b13b712a3): every point at the frozen 5,120 MACs and 1.0 GHz; W4A8 rate, INT8 attention and a nonlinear engine; core-rail energies with an explicit 0.85 regulator efficiency; static power at Tj 105 °C; die-referred areas; DP-04 is now CAND-02 without the W4A8 rate; decode power at 8 tokens/s |
