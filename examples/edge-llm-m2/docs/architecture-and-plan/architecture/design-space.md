# edge-llm-m2 design-space exploration

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-DESIGN-SPACE | 0.1 | Draft | 2026-12-16 | performance-modeler |

> The candidate architectures of `EDGELLMM2-AP-ARCHITECTURE-SELECTION` as design points in `perf/arch.toml`, evaluated by `npu-perf sweep` (RUN-ef4038c86f) against the frozen PPA roots. The chief architect selected DP-02 (CAND-02, ADR-0005).

## 1. Objective and constraints

- **Objective:** maximise WL-01 decode tokens/s (REQ-PERF-003, the lead need MR-001) [S2].
- **Constraints** (each a PPA root less its margin, so a feasible point keeps the budget's reserve) [S1] [S2]:
  - die area at most 18 mm² (REQ-AREA-001: 20 mm² root, 10 % margin);
  - power on WL-02 prefill at most 4.5 W (REQ-PWR-001: 5.0 W root, 10 % margin);
  - power on WL-01 decode at most 2.7 W (REQ-PWR-002: 3.0 W root, 10 % margin);
  - on-chip SRAM at least 4096 KB (REQ-MEM-004: 4 MiB);
  - peak INT8 compute at least 11.264 TOPS (REQ-PERF-001's 10.24 TOPS plus the 10 % G3 KPI margin).
- Every point runs at the 1000 MHz clock of REQ-CLK-001 [S2] and uses the 64-bit LPDDR4X interface of REQ-IF-003 and ADR-0003 (34.1 GB/s peak [S2]).

## 2. Technology and model basis

The SRS KPIs are production KPIs, so `perf/arch.toml` holds constants for the production node, a 16nm-class FinFET (REQ-PROC-002, ADR-0006), measured at the module boundary so the modelled power compares directly with the module rows REQ-PWR-001, REQ-PWR-002 and REQ-PWR-005. The Sky130 pilot tile has no speed or energy target; its area is planned in `EDGELLMM2-AP-BLOCK-BUDGET` (S5).

| Constant | Value | Basis |
| --- | --- | --- |
| Area per MAC | 250 µm² | [A1] |
| SRAM area per KB | 1000 µm² | [S1] [A2] |
| Fixed area (LPDDR4X 3.0, PCIe 1.5, IO ring and PLLs 3.0, control 0.6, nonlinear engines and DMA 0.3 mm²) | 8.4 mm² | [S1] |
| Energy per operation | 0.25 pJ | [A3] |
| Energy per DRAM byte | 57 pJ | [S1] [A4] |
| Static power | 600 mW | [S1] [A5] |
| Sustained DRAM bandwidth | 23.87 GB/s (70 % of 34.1) | [S2] [S3] [A6] |
| Utilisation of the INT8 peak | 0.6 | [A7] |

- The model counts the INT8 rate (two operations per MAC per cycle). W4A8 runs at twice that rate (ADR-0002), which the model does not credit: prefill and vision results are conservative by up to a factor of two on the language models [A7].
- `DRAM (GB/s)` in the table below is the sustained bandwidth, not the interface peak.

## 3. Design points

| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DP-01 | weight-stationary | 8192 | 1000 | 4096 | 23.87 | INT8, W4A8 | 16.38 | 14.54 | 4.156 | No | RUN-ef4038c86f |
| DP-02 | output-stationary | 6144 | 1000 | 4096 | 23.87 | INT8, W4A8 | 12.29 | 14.03 | 3.755 | Yes | RUN-ef4038c86f |
| DP-03 | vector | 6144 | 1000 | 5120 | 23.87 | INT8, W4A8 | 12.29 | 15.06 | 3.755 | No | RUN-ef4038c86f |
| DP-04 | output-stationary | 5120 | 1000 | 4096 | 23.87 | INT8, W4A8 | 10.24 | 13.78 | 3.229 | No | RUN-ef4038c86f |

`Power (W)` is the highest average module power over all modelled workload phases (RUN-ef4038c86f).

## 4. Comparison

- **DP-01 (CAND-01, 128 x 64 weight-stationary array).** The fastest prefill (WL-02 in 606.1 ms) and vision (WL-11 at 144.4 frames/s), but the same WL-01 decode as every other point, 9.642 tokens/s (RUN-ef4038c86f): 2048 extra MACs buy nothing for the lead need and add 0.51 mm² and 0.40 W at peak (RUN-ef4038c86f). The sweep marks it best only because the first feasible point wins a tie on the objective.
- **DP-02 (CAND-02, 96 x 64 hybrid array).** WL-02 prefill in 808.2 ms, WL-01 decode at 9.642 tokens/s, 14.03 mm² and a 3.755 W worst case (RUN-ef4038c86f): every constraint holds with room. Selected by the chief architect (ADR-0005).
- **DP-03 (CAND-03, eight vector-matrix cores).** The same modelled throughput as DP-02, because the engine applies one utilisation to every dataflow, with 1024 KB of extra local memory that costs 1.02 mm² (RUN-ef4038c86f). Rejected in the selection for the pilot fit.
- **DP-04 (CAND-02 at the S3 sizing of 5120 MACs).** Peak 10.24 TOPS meets REQ-PERF-001 with no margin, so it fails the 11.264 TOPS constraint and is infeasible (RUN-ef4038c86f). This is why the selected point carries 6144 MACs, 20 % more than the SRS sizing [S2].
- **Ridge.** At DP-02 the ridge is 7373 GOPS ÷ 23.87 GB/s ≈ 309 operations per byte (RUN-ef4038c86f): every decode phase (2.4 to 3.0 operations per byte) sits two orders of magnitude below it and every prefill and vision phase above it (`EDGELLMM2-AP-ROOFLINE`).

## 5. Sensitivity

The pessimistic corner `perf/arch-pessimistic.toml` lowers the utilisation to 0.4, the DRAM efficiency to the 65.9 % FlightLLM measured [S3] and raises the three energy constants [A8]; its sweep is RUN-e1bc2dc09e.

| Point | Metric | Nominal (RUN-ef4038c86f) | Pessimistic (RUN-e1bc2dc09e) | Target [S2] |
| --- | --- | --- | --- | --- |
| DP-02 | WL-01 decode tokens/s | 9.642 | 9.077 | 8 |
| DP-02 | WL-02 time to first token, ms | 808.2 | 1212 | 1500 |
| DP-02 | WL-05 time to first token, ms | 280.1 | 420.1 | 600 |
| DP-02 | WL-04 decode tokens/s | 21.7 | 20.42 | 18 |
| DP-02 | WL-08 time to first token, ms | 3348 | 5022 | 6000 |
| DP-02 | WL-01 decode power, W | 1.977 | 2.395 | 3.0 |
| DP-02 | WL-10 energy per token, mJ | 205 | 263.8 | 400 |
| DP-02 | WL-11 frames/s | 108.3 | 72.18 | 50 |
| DP-02 | Highest power, W | 3.755 | 3.594 | 5.0 |

- Every DP-02 target still holds at the pessimistic corner with at least 13 % margin (WL-04 decode: 20.42 against 18; WL-01 decode: 9.077 against 8, RUN-e1bc2dc09e), so the choice holds. The highest power falls at the corner because the lower utilisation stretches the same energy over more time.
- DP-01's worst case rises to 4.526 W at the corner (RUN-e1bc2dc09e), above the 4.5 W available after REQ-PWR-001's margin: a second reason not to buy MACs that decode cannot use.
- Decode margin is the thinnest: below about 64 % sustained DRAM efficiency, WL-01 decode falls under the 10 % G3 margin, and below about 58 % under REQ-PERF-003 itself (2476 MB per token, RUN-a8a9ff5eb3). RISK-016 tracks it.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md`, document EDGELLMM2-PR-PPA-BUDGET (frozen at G2): area roots and leaves (20 mm² root with 10 % margin; LPDDR4X 3.0, PCIe 1.5, IO ring 3.0, control 0.6, nonlinear engines and DMA 0.3 mm²; 4 MiB SRAM in 4.1 mm² from a 0.074 µm² bitcell at 60 % array efficiency); decode-power leaves (LPDDR4X devices 600 mW, controller and PHY 350 mW, PCIe 250 mW, control 100 mW at 19.5 GB/s); idle leaves (NPU and SRAM leakage 120 mW, DRAM self-refresh 30 mW); NPU 1.5 W and SRAM 0.3 W at the full 20.48 TOPS; regulator efficiency 85 %; 0.28 mm² per million gate equivalents.
- [S2] Project file `docs/product-research/requirements/srs.md`, document EDGELLMM2-PR-SRS (frozen at G2): REQ-PERF-001 (10.24 TOPS), REQ-PERF-003 (8 tokens/s), REQ-PERF-004 (1.5 s), REQ-PERF-005 (18 tokens/s), REQ-PERF-006 (0.6 s), REQ-PERF-008 (6 s), REQ-PERF-010 (50 frames/s), REQ-PWR-001 (5.0 W), REQ-PWR-002 (3.0 W), REQ-PWR-005 (2.5 tokens/J), REQ-MEM-002 (34.1 GB/s), REQ-MEM-004 (4 MiB), REQ-AREA-001 (20 mm²), REQ-CLK-001 (1.0 GHz), section 5 sizing (5,120 MACs).
- [S3] S. Zeng et al., FlightLLM, FPGA 2024, arXiv 2401.03868, https://arxiv.org/abs/2401.03868 (65.9 % HBM bandwidth utilisation on the U280 for decode), read 2026-12-16; also REF-flightllm of `EDGELLMM2-AP-SOTA-SURVEY`.

## Assumptions

- [A1] Area per MAC: about 800 gate equivalents for an INT8 MAC that also splits into two 4 x 8 products (ADR-0002), its 32-bit accumulator and its array registers, at 0.28 µm² per placed gate equivalent [S1] (224 µm²), plus about 10 % for array wiring: 250 µm². This is more than the S3 leaf (0.5 mm² for 5,120 MACs [S1]); the area root still has room (RISK-015). Low confidence until synthesis.
- [A2] SRAM area per KB: 4.1 mm² ÷ 4096 KB ≈ 1001 µm² [S1], rounded to 1000. Low confidence (RISK-015).
- [A3] Energy per operation at the module boundary: 0.25 pJ, about 2.4 times the S3 budget's implied 0.103 pJ ((1.5 W + 0.3 W) ÷ 20.48 TOPS ÷ 0.85 [S1]); covers MAC, SRAM operand traffic, clock tree and control. Conservative estimate, Low confidence.
- [A4] Energy per DRAM byte: (600 + 350) mW ÷ 19.5 GB/s ÷ 0.85 ≈ 57.3 pJ [S1], rounded to 57.
- [A5] Static power: (250 + 100 + 120 + 30) mW ÷ 0.85 ≈ 588 mW [S1], rounded up to 600 mW; PCIe in L0, control core, leakage and DRAM background while active.
- [A6] Sustained DRAM efficiency of 70 %, between the 65.9 % FlightLLM measured [S3] and the 75 % of the S3 decode-time tree [S1]: 34.1 × 0.70 = 23.87 GB/s. RISK-016.
- [A7] Utilisation 0.6 of the INT8 peak on prefill GEMMs and convolutions, counted at the INT8 rate; equivalent to 30 % of the W4A8 peak, against the 50 % of the W4A8 peak the SRS sizing assumed (SRS section 5 [S2]). Replace with a SCALE-Sim or Timeloop result as an `import` run.
- [A8] Pessimistic corner: utilisation 0.4; DRAM 34.1 × 0.659 = 22.47 GB/s [S3]; 0.35 pJ per operation, 70 pJ per DRAM byte and 800 mW static, 40 %, 23 % and 33 % above nominal.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First sweep of the three candidates and the S3 sizing (RUN-ef4038c86f); DP-02 selected by the chief architect; pessimistic corner (RUN-e1bc2dc09e) |
