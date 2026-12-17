# CN-4K architecture selection

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-ARCHITECTURE-SELECTION | 0.2 | Draft | 2026-12-17 | chief-architect |

**Inputs:** CLIENTNPUIP-AP-SOTA-SURVEY (REF- and TECH- rows, findings), CLIENTNPUIP-AP-WORKLOAD-ANALYSIS, CLIENTNPUIP-AP-DESIGN-SPACE (RUN-08a454b4ed and the sensitivity runs), CLIENTNPUIP-AP-ROOFLINE, CLIENTNPUIP-PR-SRS, CLIENTNPUIP-PR-PPA-BUDGET and CLIENTNPUIP-PR-MRD (frozen).

## 1. Criteria

- Criteria come from the `Must` and `Should` requirements on which the candidates differ: peak throughput (REQ-PERF-001, REQ-PERF-011), compute-bound latency and throughput (REQ-PERF-004, REQ-PERF-009), decode (REQ-PERF-003, REQ-MEM-003), non-GEMM operators in hardware (REQ-NUM-008, REQ-NUM-009), core area (REQ-AREA-001), power and energy (REQ-PWR-001, REQ-PWR-002), the integration interface (REQ-IF-001), the pilot slice (REQ-PERF-012, REQ-AREA-002), and contexts with power gating (REQ-SEC-001, REQ-PWR-005) [S1].
- **Weights follow the SRS priorities** [S1][A1]. The five criteria made only of `Must` requirements (peak, decode, power, interface, pilot) carry 0.15 each, 0.75 in all. The `Should` criteria carry the rest: non-GEMM operators and area 0.075 each, compute-bound latency 0.05. Contexts and power gating, a mix of a `Should` (REQ-SEC-001) and a `Must` that every candidate meets (REQ-PWR-005), carry 0.05.
- Version 0.1 gave the non-GEMM unit and area the top weight as "the differentiator" and "the licensee's hard limit". The frozen MRD dropped "transformer operations in hardware" as a market differentiator [S2], and REQ-AREA-001 is a `Should` [S1], so both now weigh half as much as a `Must`.
- Scores run from zero to ten:
  - performance, power and area scores follow each candidate's modelled value at its design point against its requirement (RUN-08a454b4ed), where area is the die area of the sourced density model of CLIENTNPUIP-AP-DESIGN-SPACE, not an estimate added afterwards;
  - qualitative scores follow the survey's evidence;
  - the score-basis section below gives the basis of every score.

## 2. Candidates

| ID | Candidate | Based on | Techniques | Design points | Score | Decision | Rationale |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CAND-01 | Weight-stationary 64x64 systolic array of 4x4 tiles with a 48-bit read-out (group scales, per-channel requantisation), fixed-function non-GEMM engines, decoupled descriptor DMA on two 256-bit AXI4 managers, small RISC-V control processor; replicated as four cores for REQ-PERF-011 | REF-tpu-v1, REF-gemmini, REF-nvdla-small, REF-vta, REF-arm-ethos-u85 | TECH-01, TECH-04, TECH-06, TECH-10, TECH-12, TECH-13, TECH-14, TECH-15 | DP-01, DP-02, DP-06, DP-07, DP-51 | 8.20 | Selected | Best weighted total; meets every KPI at the specified 1.25 GHz (RUN-88287e66a5, RUN-ff56ea4679, RUN-694b72f96f); smallest modelled die, 1.239 mm²; its 4x4 tile is the pilot slice of ADR-0001; four cores reach 40.96 TOPS (DP-07) |
| CAND-02 | Sixteen programmable RISC-V vector cores with matrix units (256 MACs each), non-GEMM operators in software on the vector units | REF-coral-npu, REF-mxgemmini | TECH-05, TECH-10 | DP-03 | 6.92 | Rejected | At the same 1.25 GHz it has the same peak, but instruction issue costs a quarter of every engine's utilisation: first tokens in 147.4 and 1065 ms, ResNet-50 at 738.6 inferences/s and 1.316 mm² of die (RUN-08a454b4ed); no core of it fits the 4x2 pilot tile |
| CAND-03 | Four 32x32 weight-stationary engines, each with a vector DSP, around a shared 2048 KiB scratchpad, per-engine power gating and engines partitioned between contexts | REF-intel-npu4, REF-amd-xdna2 | TECH-01, TECH-05, TECH-07, TECH-08 | DP-04 | 8.05 | Fallback | Models like CAND-01 on every workload (RUN-08a454b4ed), so the model does not separate them on throughput; it buys programmable non-GEMM operators and per-engine context isolation for 0.0455 mm² more die and a pilot whose vector DSP does not fit the tile |
| CAND-04 | CAND-01 with four 256-bit AXI4 managers (128 GB/s) | REF-tpu-v1, REF-gemmini | TECH-01, TECH-04, TECH-12 | DP-05 | 7.30 | Rejected | Breaks REQ-IF-001 (two managers); doubles decode to 63.5 tokens/s (RUN-08a454b4ed) where KPI-03 already passes with 164.9% margin |

## 3. Selection matrix

| Selection criterion | Weight | Req | CAND-01 | CAND-02 | CAND-03 | CAND-04 |
| --- | --- | --- | --- | --- | --- | --- |
| Peak INT8 throughput per core and for four cores | 0.15 | REQ-PERF-001, REQ-PERF-011 | 8 | 7 | 8 | 8 |
| Compute-bound latency and throughput (WL-02, WL-11) | 0.05 | REQ-PERF-004, REQ-PERF-009 | 8 | 6 | 8 | 8 |
| Decode throughput on WL-01 | 0.15 | REQ-PERF-003, REQ-MEM-003 | 7 | 7 | 7 | 10 |
| Softmax, RMSNorm, GELU and SiLU in hardware | 0.075 | REQ-NUM-008, REQ-NUM-009 | 8 | 9 | 9 | 8 |
| Core die area with 2048 KiB SRAM | 0.075 | REQ-AREA-001 | 8 | 6 | 7 | 8 |
| Peak power and camera-effect energy | 0.15 | REQ-PWR-001, REQ-PWR-002 | 8 | 7 | 8 | 7 |
| Two 256-bit AXI4 managers | 0.15 | REQ-IF-001 | 10 | 10 | 10 | 2 |
| Pilot slice in the 4x2 tile | 0.15 | REQ-PERF-012, REQ-AREA-002 | 9 | 3 | 7 | 9 |
| Two contexts and power gating | 0.05 | REQ-SEC-001, REQ-PWR-005 | 6 | 8 | 9 | 6 |

## 4. Score basis and decision

- **Peak.** DP-01, DP-03, DP-04 and DP-05 all run 4096 MACs at the specified 1.25 GHz and reach exactly 10.24 TOPS (RUN-08a454b4ed); no candidate is credited a margin from a faster clock. Four CAND-01 cores reach 40.96 TOPS, modelled as DP-07 with its cluster events (ADR-0008). CAND-02's peak assumes its vector and matrix cores close timing at 1.25 GHz, which no surveyed source states for a RISC-V vector design [A2], and its four-core form is 64 vector cores. Scores 8, 7, 8, 8.
- **Compute-bound loads.** WL-02's first token arrives in 111.8 ms at DP-01 and 147.4 ms at DP-03; WL-11 runs at 988.9 and 738.6 inferences/s (RUN-08a454b4ed). DP-04 models identically to DP-01: a 32x32 engine has smaller tile-edge losses but four times the weight-load ports, and the builtin model sees neither, so CAND-03 is scored level with CAND-01, not below it. Scores 8, 6, 8, 8.
- **Decode.** Memory-bound at 31.78 tokens/s on DP-01 and DP-04, 31.77 on DP-03 and 63.5 on DP-05 (RUN-08a454b4ed). Scores 7, 7, 7, 10.
- **Non-GEMM.** CAND-01 has fixed-function engines (TECH-04) whose fixed-point methods are bounded by the golden model (CLIENTNPUIP-AP-NUMERICS), and its control processor runs any rare operator slowly. CAND-02 and CAND-03 run every operator on vector units (TECH-05), the most flexible option, as REF-coral-npu, REF-intel-npu4, REF-mxgemmini and REF-qualcomm-hexagon show (CLIENTNPUIP-AP-SOTA-SURVEY). Scores 8, 9, 9, 8.
- **Area.** The die model gives 1.239 mm² for DP-01, 1.316 mm² for DP-03 and 1.285 mm² for DP-04 (RUN-08a454b4ed), from the gate counts of CLIENTNPUIP-AP-DESIGN-SPACE assumptions A10 and A11. DP-05's two extra managers are not in the model and add about 0.0048 mm², 1.244 mm² in all [A3]. Margins under 1.5 mm² are 17.4%, 12.3%, 14.4% and 17.1%. Scores 8, 6, 7, 8.
- **Power and energy.** WL-11 power is 0.9544 W at DP-01, DP-04 and DP-05 and 0.9248 W at DP-03; camera-effect energy is 0.0618 mJ per frame at DP-01, DP-04 and DP-05 and 0.08128 at DP-03 (RUN-08a454b4ed). The vector cores' register traffic is in DP-03's energy constant (CLIENTNPUIP-AP-DESIGN-SPACE A10), and CAND-04's two extra managers add interface power the model does not see [A4]. Scores 8, 7, 8, 7.
- **Interface.** REQ-IF-001 fixes two 256-bit AXI4 managers [S1]; CAND-04 needs four. Scores 10, 10, 10, 2.
- **Pilot.** CAND-01's 4x4 slice is the pilot point DP-51, 0.07438 mm² of cells with 14.09% margin (RUN-1f1006e717, RUN-694b72f96f), and CAND-04 shares it. One CAND-03 engine scaled to 4x4 fits, but its vector DSP does not [A5]. No RISC-V vector core fits the 0.0866 mm² of usable cells [A5]. Scores 9, 3, 7, 9.
- **Contexts and power gating.** CAND-02 and CAND-03 partition cores or engines between the two contexts and gate them separately, as REF-amd-xdna2 does per column. CAND-01 and CAND-04 time-slice one array between contexts with memory-window isolation and gate the core as a whole. Scores 6, 8, 9, 6.
- **Decision.** CAND-01 at DP-01, recorded with its options and trade-offs in ADR-0005 and its operating point in ADR-0006.
  - Fallback: CAND-03 at DP-04, if licensees require programmable non-GEMM operators or more than two isolated contexts.
  - DP-02 prices the former 1.4 GHz clock, which needs an ECO on SPEC-070.
  - DP-06 is the memory-system sensitivity point.
  - DP-07 is the four-core configuration.
  - DP-51 is the pilot slice.
- **Sensitivity of the decision** [A6]:
  - With version 0.1's weights and these scores, CAND-01 scores 8.10 and CAND-03 8.05 [A6].
  - Moving 0.075 of weight from area to non-GEMM makes them tie at 8.20 [A6].
  - Moving 0.05 from the pilot to contexts puts CAND-03 first, 8.15 against 8.05 [A6].
  - So the choice rests on two things: the pilot proving the production processing element (a `Must`), and the MVP's two contexts. A licensee who needs more contexts or new operators after tape-out would favour CAND-03.
- **What would change the decision.**
  - A sustained convolution utilisation below 0.479 (CLIENTNPUIP-AP-DESIGN-SPACE, section 4) fails REQ-PERF-009 on every candidate alike; it would favour more MACs, not another organisation.
  - A licensee requirement for new non-GEMM operators after tape-out would favour CAND-03.

## Weighted totals

Generated by `selection_matrix.py totals`: each candidate's weighted total is the sum of weight times score over the Selection matrix, divided by the sum of the weights, on the same zero-to-ten scale as the scores. The Score column of the Candidate table repeats it.

| Rank | Candidate | Weighted total | Decision |
| --- | --- | --- | --- |
| 1 | CAND-01 | 8.20 | Selected |
| 2 | CAND-03 | 8.05 | Fallback |
| 3 | CAND-04 | 7.30 | Rejected |
| 4 | CAND-02 | 6.92 | Rejected |

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): the REQ- rows cited in the matrix and their priorities (`Must`: REQ-PERF-001, REQ-PERF-011, REQ-PERF-003, REQ-MEM-003, REQ-PWR-001, REQ-PWR-002, REQ-IF-001, REQ-PERF-012, REQ-AREA-002, REQ-PWR-005; `Should`: REQ-PERF-004, REQ-PERF-009, REQ-NUM-008, REQ-NUM-009, REQ-AREA-001, REQ-SEC-001).
- [S2] Project file `docs/product-research/concept/mrd.md` (CLIENTNPUIP-PR-MRD), `## Differentiators`: "transformer operations in hardware" dropped from S1 as a market claim and kept as an S4 design choice to be proven on the pilot.
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): the pilot's usable cell area of 0.0866 mm².

## Assumptions

- [A1] Weights set by the chief architect from the SRS priorities [S1]: 0.15 per all-`Must` criterion, half that for a `Should` criterion with a hardware cost (non-GEMM, area), 0.05 for the `Should` latency criterion and the mixed contexts criterion; the user confirms them at G3.
- [A2] No pinned source states a clock for a RISC-V vector core with matrix units (REF-coral-npu); CLIENTNPUIP-AP-DESIGN-SPACE assumption A10 models DP-03 at the specified clock so its comparison does not rest on one, and the peak score keeps one point for that unproven timing.
- [A3] Two more 256-bit AXI4 managers with two 4 KiB read buffers: 8 KiB × 317.93 µm² per KiB = 2,543 µm², plus about 50,000 NAND2-eq of protocol logic × 0.028944 µm² × 1.1 ÷ 0.7 = 2,274 µm² (the SRAM and logic factors of CLIENTNPUIP-AP-DESIGN-SPACE), about 0.0048 mm² in all; the 50,000 NAND2-eq is the chief architect's estimate.
- [A4] The interface power of two more managers is not in the builtin model; it is small next to the 0.9544 W of WL-11 but is counted against CAND-04 by one point.
- [A5] The pilot's usable cell area is 0.0866 mm² [S3]; a RISC-V core with a vector unit needs several times that on Sky130 by comparison with the 0.07438 mm² of the whole DP-51 slice (RUN-1f1006e717), and an Ibex-class scalar core alone is 26.60 kGE (CLIENTNPUIP-AP-DESIGN-SPACE, source S8).
- [A6] Recomputed with `selection_matrix.py totals` on copies of the matrix with the changed weights.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First comparison of four candidates; CAND-01 selected at DP-01, CAND-03 fallback |
| 0.2 | 2026-12-17 | chief-architect | Rework after the independent review: weights follow the SRS priorities and the frozen MRD (all-Must criteria 0.15 each); every candidate rescored at the specified 1.25 GHz from RUN-08a454b4ed with die areas from the sourced density model; CAND-02's rejection no longer rests on an assumed clock; CAND-03 scored level with CAND-01 where the model cannot separate them; DP-07 carries REQ-PERF-011; the decision stands (8.20 against 8.05) and its sensitivity is stated |
