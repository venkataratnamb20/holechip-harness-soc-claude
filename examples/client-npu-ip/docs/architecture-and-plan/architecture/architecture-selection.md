# CN-4K architecture selection

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-ARCHITECTURE-SELECTION | 0.1 | Draft | 2026-12-16 | chief-architect |

**Inputs:** CLIENTNPUIP-AP-SOTA-SURVEY (REF- and TECH- rows, findings), CLIENTNPUIP-AP-WORKLOAD-ANALYSIS, CLIENTNPUIP-AP-DESIGN-SPACE (RUN-15fde73ddd, RUN-efc4f093bb), CLIENTNPUIP-AP-ROOFLINE, CLIENTNPUIP-PR-SRS, CLIENTNPUIP-PR-PPA-BUDGET and CLIENTNPUIP-PR-MRD (frozen).

## 1. Criteria

- Criteria come from the `Must` and `Should` requirements on which the candidates differ: peak throughput (REQ-PERF-001, REQ-PERF-011), compute-bound latency and throughput (REQ-PERF-004, REQ-PERF-009), decode (REQ-PERF-003, REQ-MEM-003), non-GEMM operators in hardware (REQ-NUM-008, REQ-NUM-009), core area (REQ-AREA-001), power and energy (REQ-PWR-001, REQ-PWR-002), the integration interface (REQ-IF-001), the pilot slice (REQ-PERF-012, REQ-AREA-002), and contexts with power gating (REQ-SEC-001, REQ-PWR-005) [S1].
- Weights follow the MRD's ordering: the licensable peak and the non-GEMM differentiator first, with area as the licensee's hard limit, then the workload KPIs, the interface, the pilot and the context and power features [S2][A1].
- Scores are 0 to 10: performance, power and area scores follow each candidate's modelled value at its design point against its requirement (RUN-15fde73ddd), area scores add the organisation deltas of assumptions A3 to A5, and qualitative scores follow the survey's evidence; the basis of every score is in section 4.

## 2. Candidates

| ID | Candidate | Based on | Techniques | Design points | Score | Decision | Rationale |
| --- | --- | --- | --- | --- | --- | --- | --- |
| CAND-01 | Weight-stationary 64x64 systolic array of 4x4 tiles, fixed-function softmax, RMSNorm, activation-table and RoPE engines, requantisation on read-out, decoupled descriptor DMA on two 256-bit AXI4 managers, small RISC-V control processor | REF-tpu-v1, REF-gemmini, REF-nvdla-small, REF-vta | TECH-01, TECH-04, TECH-06, TECH-10, TECH-12, TECH-13 | DP-01, DP-02, DP-06, DP-51 | 8.10 | Selected | Best weighted total; meets every KPI with at least 12% margin at DP-01 (RUN-127ac47f23); smallest modelled area; its 4x4 tile is the pilot slice of ADR-0001 |
| CAND-02 | Sixteen programmable RISC-V vector cores with matrix units (256 MACs each), non-GEMM operators in software on the vector units | REF-coral-npu, REF-mxgemmini | TECH-05, TECH-10 | DP-03 | 5.80 | Rejected | Misses REQ-PERF-001 (8.192 TOPS against 10.24 at its 1.0 GHz clock, RUN-15fde73ddd) and REQ-PERF-009 (500.7 against 600 inferences/s); no core of it fits the 4x2 pilot tile |
| CAND-03 | Four 32x32 weight-stationary engines, each with a vector DSP, around a shared 2048 KiB scratchpad, per-engine power gating and engines partitioned between contexts | REF-intel-npu4, REF-amd-xdna2 | TECH-01, TECH-05, TECH-07, TECH-08 | DP-04 | 7.80 | Fallback | Same modelled throughput as CAND-01 with programmable non-GEMM and better context isolation, but four vector DSPs and the crossbar cost area margin and pilot fit |
| CAND-04 | CAND-01 with four 256-bit AXI4 managers (128 GB/s) | REF-tpu-v1, REF-gemmini | TECH-01, TECH-04, TECH-12 | DP-05 | 7.20 | Rejected | Breaks REQ-IF-001 (two managers); doubles decode to 65.59 tokens/s (RUN-15fde73ddd) where KPI-03 already passes with 173% margin |

## 3. Selection matrix

| Selection criterion | Weight | Req | CAND-01 | CAND-02 | CAND-03 | CAND-04 |
| --- | --- | --- | --- | --- | --- | --- |
| Peak INT8 throughput per core and for four cores | 0.15 | REQ-PERF-001, REQ-PERF-011 | 8 | 2 | 8 | 8 |
| Compute-bound latency and throughput (WL-02, WL-11) | 0.10 | REQ-PERF-004, REQ-PERF-009 | 8 | 3 | 7 | 8 |
| Decode throughput on WL-01 | 0.10 | REQ-PERF-003, REQ-MEM-003 | 7 | 7 | 7 | 10 |
| Softmax, RMSNorm, GELU and SiLU in hardware | 0.15 | REQ-NUM-008, REQ-NUM-009 | 8 | 9 | 9 | 8 |
| Core area with 2048 KiB SRAM | 0.15 | REQ-AREA-001 | 8 | 5 | 6 | 6 |
| Peak power and camera-effect energy | 0.10 | REQ-PWR-001, REQ-PWR-002 | 8 | 7 | 8 | 7 |
| Two 256-bit AXI4 managers | 0.10 | REQ-IF-001 | 10 | 10 | 10 | 2 |
| Pilot slice in the 4x2 tile | 0.10 | REQ-PERF-012, REQ-AREA-002 | 9 | 3 | 7 | 9 |
| Two contexts and power gating | 0.05 | REQ-SEC-001, REQ-PWR-005 | 6 | 8 | 9 | 6 |


## 4. Score basis and decision

- Peak: DP-01, DP-04 and DP-05 reach 11.47 TOPS at 1.4 GHz, 12% above 10.24 TOPS, and four cores 45.88 TOPS against 40.96 [A6]; DP-03 reaches 8.192 TOPS, 20% short (RUN-15fde73ddd). Scores 8, 2, 8, 8.
- Compute-bound loads: WL-02 time to first token is 144.7 ms at DP-01 and 202.5 ms at DP-03; WL-11 runs at 701 and 500.7 inferences/s (RUN-15fde73ddd). CAND-03 models like CAND-01 but splits each GEMM over four engines, which costs utilisation at tile edges [A7], hence 7.
- Decode: memory-bound at 32.79 tokens/s on every two-manager point and 65.59 on DP-05 (RUN-15fde73ddd); 7 for all but CAND-04's 10.
- Non-GEMM: CAND-01 has fixed-function engines (TECH-04) whose fixed-point methods are bounded by the golden model (CLIENTNPUIP-AP-NUMERICS) and its control processor runs any rare operator slowly; CAND-02 and CAND-03 run every operator on vector units (TECH-05), the most flexible option, as REF-coral-npu, REF-intel-npu4 and REF-mxgemmini show (CLIENTNPUIP-AP-SOTA-SURVEY). Scores 8, 9, 9, 8.
- Area: every point models 1.3 mm² (RUN-15fde73ddd) because the model has one fixed area [A2]; the organisation deltas are 0.15 mm² for CAND-02 [A3], 0.10 mm² for CAND-03 [A4] and 0.06 mm² for CAND-04 [A5], leaving margins of 13%, 3%, 7% and 9% under 1.5 mm². Scores 8, 5, 6, 6.
- Power and energy: WL-11 power is 0.6911 W at DP-01 and 0.5079 W at DP-03, camera-effect energy 0.02448 and 0.0252 mJ per frame (RUN-15fde73ddd); programmable cores add instruction-fetch energy the model does not see [A8], and CAND-04's extra managers add interface power. Scores 8, 7, 8, 7.
- Interface: REQ-IF-001 fixes two 256-bit AXI4 managers [S1]; CAND-04 needs four. Scores 10, 10, 10, 2.
- Pilot: CAND-01's 4x4 slice is ADR-0001's fit at 0.08034 mm² (RUN-710b35648f); CAND-04 shares it; one CAND-03 engine scaled to 4x4 fits but its vector DSP does not [A9]; no RISC-V vector core fits the 0.0866 mm² of usable cells [A9]. Scores 9, 3, 7, 9.
- Contexts and power gating: CAND-02 and CAND-03 partition cores or engines between the two contexts and gate them separately, as REF-amd-xdna2 does per column; CAND-01 and CAND-04 time-slice one array between contexts with memory-window isolation and gate the core as a whole. Scores 6, 8, 9, 6.
- Decision: CAND-01 at DP-01, recorded with its options and trade-offs in ADR-0005. Fallback: CAND-03 at DP-04, if licensees require programmable non-GEMM operators or more than two isolated contexts. DP-02 and DP-06 are CAND-01's clock and memory-system sensitivity points; DP-51 is its pilot slice.
- Sensitivity of the decision: moving 0.05 of weight from area to non-GEMM gives CAND-01 8.10 and CAND-03 7.95; moving 0.05 from peak to area gives 8.10 and 7.70 [A10]. CAND-01 stays first; CAND-03 ties at 8.10 only when 0.10 of weight moves from area to non-GEMM (non-GEMM 0.25, area 0.05) [A10], or wins if a licensee requires more than two contexts.
- What would change the decision: a measured sustained utilisation below 0.43 on ResNet-50 (CLIENTNPUIP-AP-DESIGN-SPACE, section 4) would favour more MACs over the clock margin; a licensee requirement for new non-GEMM operators after tape-out would favour CAND-03.

## Weighted totals

Generated by `selection_matrix.py totals`: each candidate's weighted total is the sum of weight times score over the Selection matrix, divided by the sum of the weights, on the same zero-to-ten scale as the scores. The Score column of the Candidate table repeats it.

| Rank | Candidate | Weighted total | Decision |
| --- | --- | --- | --- |
| 1 | CAND-01 | 8.10 | Selected |
| 2 | CAND-03 | 7.80 | Fallback |
| 3 | CAND-04 | 7.20 | Rejected |
| 4 | CAND-02 | 5.80 | Rejected |

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): the REQ- rows cited in the matrix.
- [S2] Project file `docs/product-research/concept/mrd.md` (CLIENTNPUIP-PR-MRD): MVP scope, licensable peak, hardware non-GEMM operators and the published-vectors differentiator.
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): Area (production) root 1.5 mm² with the non-GEMM unit at 0.10 mm², DMA and AXI ports at 0.12 mm² and the control processor at 0.08 mm².

## Assumptions

- [A1] Weights set by the chief architect from the MRD's order of needs [S2]; the user confirms them at G3.
- [A2] The model's fixed area is 0.35 mm² for every point (CLIENTNPUIP-AP-DESIGN-SPACE, assumption A1).
- [A3] CAND-02: sixteen RISC-V scalar front ends with vector register files, about 0.01 mm² each on the reference node by comparison with the PPA budget's 0.08 mm² control processor [S3], 0.15 mm² in all after removing the fixed-function non-GEMM unit is not credited.
- [A4] CAND-03: four vector DSPs at about 0.025 mm² each against the 0.10 mm² non-GEMM unit of the PPA budget, plus a four-port crossbar to the shared scratchpad, 0.10 mm² net [S3].
- [A5] CAND-04: two more 256-bit AXI4 managers with their read buffers, half of the 0.12 mm² DMA and AXI leaf, 0.06 mm² [S3].
- [A6] Four identical cores have four times one core's peak: 4 × 11.47 = 45.88 TOPS.
- [A7] Splitting a GEMM over four engines leaves partial tiles at engine edges; about a tenth of a point of utilisation is the chief architect's estimate, not modelled.
- [A8] Instruction fetch and register-file traffic of programmable cores, estimated by the chief architect; the builtin model has one energy per operation.
- [A9] The pilot's usable cell area is 0.0866 mm² (CLIENTNPUIP-PR-PPA-BUDGET); a RISC-V core with a vector unit needs several times that on Sky130 by comparison with the 0.0803 mm² of the whole ADR-0001 fit.
- [A10] Recomputed with `selection_matrix.py totals` on a copy of the matrix with the changed weights.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First comparison of four candidates; CAND-01 selected at DP-01, CAND-03 fallback |
