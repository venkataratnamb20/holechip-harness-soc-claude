# ADR-0006: CN-4K operating point and numerics after the architecture review

- Status: Proposed
- Date: 2026-12-17
- Deciders: chief-architect, with ml-numerics-engineer, performance-modeler and compiler-engineer; to be accepted by the user at G3
- Stage: S4
- Related: DP-01, DP-02, KPI-01, KPI-04, KPI-05, REQ-PERF-001, REQ-CLK-001, REQ-NUM-003, REQ-NUM-004, REQ-NUM-005, REQ-NUM-008, REQ-PERF-003, REQ-PERF-004, SPEC-070, RISK-015, RISK-019, RISK-020, RISK-021, ADR-0003, ADR-0005

## Context

The independent architecture review of S4 (2026-12-16) failed G3 on the operating point, the numerics and the golden model:

- **Operating point.** DP-01 ran at a 1.4 GHz design clock, 12% above SPEC-070's 1.25 GHz, and that clock was the only source of KPI-01's margin. A faster clock needs an ECO on the frozen spec sheet first [S1][S2].
- **W4A16 rate.** The architecture spec said W4A16 runs at half the INT8 rate, while the model ran it at the INT8 rate.
- **Quantisation.** Per-channel INT4 weights had no cited result at 98% of BF16 on a 3.8B model (REQ-NUM-005). REQUANT took one scalar multiplier, while weights are per output channel.
- **Accumulators and attention.**
  - A K of 8192 at W4A16 needs 33 bits, so it had to be split in two passes (GEMM.ACC) [S5].
  - Attention needs 16-bit Q, K and V and 16-bit probabilities for contexts up to 1086 tokens; UINT8 probabilities lose the row's mass at that length [S5][S6].
  - FP16 was in the ISA without a golden function.
- **Batch-1 decode.** A weight-stationary array reloads its weight tile for every token, which the model did not see.

## Options

| Option | Summary | For | Against | Evidence |
| --- | --- | --- | --- | --- |
| A | Keep 1.4 GHz and open an ECO to raise SPEC-070 | 12% peak margin; ResNet-50 at 1108 inferences/s (DP-02, RUN-08a454b4ed) | Changes a frozen customer-facing number; the margin comes from timing that is not yet proven on the node (RISK-015); nothing the specification asks for needs it | CLIENTNPUIP-AP-DESIGN-SPACE |
| B | Run at the specified 1.25 GHz; KPI-01 becomes the exact target 10.24 TOPS; every other KPI keeps its margin at that clock | No ECO; margins are real at the specified point; all KPIs pass (RUN-88287e66a5, RUN-ff56ea4679, RUN-694b72f96f) | Peak has no margin over REQ-PERF-001; it is a definition (4096 × 2 × 1.25 GHz), not a measurement | CLIENTNPUIP-AP-PERFORMANCE-MODEL |
| C | Per-channel INT4 weights only | 4 bits per weight; simplest datapath | No cited accuracy result for a 3.8B model at 98% of BF16 | CLIENTNPUIP-AP-NUMERICS |
| D | INT4 weights in groups of 128 along K, one 15-bit scale each, applied on read-out (INT4-g128) | The layout AWQ ships for W4A16 [S3]; 4.125 bits per weight, 3.1% more decode traffic (2012 against 1952.1 MB, RUN-9db2c733be) | A scale multiply per group and a wider read-out accumulator | CLIENTNPUIP-AP-SOTA-SURVEY TECH-14 |
| E | 48-bit read-out accumulator across K tiles (replaces the GEMM.ACC split) | One pass for any K up to 8192 at W4A16 with group scales (47 bits needed, RUN-4d67b85c11); the same width as REF-arm-ethos-u85's Acc48 [S4] | A 64 KiB dual-port accumulator SRAM and 48-bit lanes, 0.0631 mm² with the read-out logic (CLIENTNPUIP-AP-DESIGN-SPACE) | TECH-15 |

## Decision

We choose B, D and E, and fix the remaining formats as follows:

1. **Operating point.** DP-01 runs at 1.25 GHz with 4096 MACs, exactly SPEC-070 and SPEC-004. KPI-01 is the exact target `= 10.24` TOPS. The former 1.4 GHz point is kept as DP-02, labelled as needing an ECO.
2. **W4A16 at the INT8 rate.** Each processing element has a 9 x 9-bit multiplier. A 16-bit activation is split into its signed high byte and unsigned low byte, so one PE makes the two byte products of one INT4 × INT16 product per cycle. That is one product per PE per cycle, 2 operations per MAC, the INT8 rate [S7]. The architecture spec, the ISA and `perf/arch.toml` (rates W4A8 4, W4A16 2) now all say so.
3. **Group-scaled INT4 weights** (option D). One 15-bit unsigned scale per 128 weights along K is stored in 16 bits. The read-out stage multiplies each 64-deep tile's INT32 sum by its group's scale and adds it into the 48-bit accumulator. Per-channel requantisation then takes a multiplier and shift per output channel from a table that REQUANT points to [S3][S5].
4. **48-bit read-out accumulator** (option E). It replaces the K split; GEMM.ACC (0x11) is retired [S5].
5. **Attention operands.** Q, K and V stay INT16, and probabilities are UINT16 in 1/65536. QK^T and PV run on the array in four byte passes on the same 9 x 9-bit multipliers, a quarter of the INT8 rate (the attn16 engine). Softmax takes INT16 logits and a causal valid length, and masked positions return exactly zero [S5].
6. **FP16 native at half the INT8 rate.** Each pair of PEs makes one FP16 product per cycle: the pair's two 9 x 9-bit multipliers and a correction term form the 11-bit significand product, and the pair shares one binary32 adder. The summation order is defined (PE-pair sums, a running sum per 64-deep tile, tiles in K order), so the result is bit-exact against `npu_golden.gemm.gemm_fp16`. FP16 costs about 0.19 mm² of die (CLIENTNPUIP-AP-DESIGN-SPACE) and keeps REQ-NUM-004.
7. **Weight-load path of 1024 bits per cycle** (from 512). It feeds the shadow weight registers, so batch-1 matrix-vector work at W4A16 is bounded at about 512 GOPS, twice the 247.4 GOPS memory roof at 64 GB/s (CLIENTNPUIP-AP-ROOFLINE, RUN-8584d6d199). With 512 bits the ceiling sat 3.5% above the roof.
8. **Golden model.** Golden template version 4 with production-size vectors and row-sum checks; 27 functions cover every operator the ISA names (RUN-4d67b85c11).

## Consequences

- **Positive.**
  - Every KPI is judged at the specified operating point: 12 KPIs pass with at least 14% margin, and KPI-01 and KPI-51 are exact (RUN-88287e66a5, RUN-ff56ea4679, RUN-694b72f96f).
  - The quantisation scheme is the deployed W4A16 layout.
  - One accumulator width covers every GEMM mode.
  - The golden model covers attention at the WL-03 context.
- **Negative, accepted.**
  - Peak has no margin; it is the definition of REQ-PERF-001.
  - Attention runs at a quarter rate, which WL-03's first token absorbs: 799.7 ms against 3000 ms (KPI-05).
  - FP16 and the 48-bit read-out add about 0.25 mm² of die, which still fits with 17.39% margin (KPI-11).
  - Group scales add 3.1% to decode traffic (RUN-9db2c733be).
- **Follow-ups.**
  - RISK-020: WL-04's accuracy at INT4-g128 is measured in S7 with the golden model.
  - RISK-021: the energy per operation is measured on a synthesised PE tile in S6.
  - RISK-015: timing at 1.25 GHz is closed in reference synthesis.
- **How to revisit.**
  - A licensee who needs more than 10.24 TOPS from one core: open an ECO on SPEC-070 and select DP-02.
  - A measured WL-04 score below 98% of BF16 at INT4-g128: smaller groups, or W8A16 for the sensitive layers.

## Sources

- [S1] Project file `docs/product-research/requirements/target-spec-sheet.md` (CLIENTNPUIP-PR-TARGET-SPEC-SHEET): SPEC-004 4096 MACs per cycle, SPEC-070 1.25 GHz.
- [S2] The G3 gate definition of the npu harness as applied to this project by `npu-gate check G3`: the specified-operating-point rule of `kpis_met` and the exact-target exemption from `kpi_margin_pct`.
- [S3] MIT Han Lab, llm-awq `README.md` at commit d6e797a (2025-07-17), source pack `llm-awq-readme`: INT4-g128 W4A16 inference (`--w_bit 4 --q_group_size 128`).
- [S4] Arm, ethos-u-vela 5.3.0 (2026-11-30), `ethos_u85.cpp`, source pack `vela-ethos-u85`: Acc32 and Acc48 accumulator types.
- [S5] Project files `docs/architecture-and-plan/architecture/numerics.md` (CLIENTNPUIP-AP-NUMERICS) and `golden-model.md` (CLIENTNPUIP-AP-GOLDEN-MODEL): `required_acc_bits(8192, 16, 4)` = 33 and `grouped_acc_bits(8192, 128)` = 47; 15-bit group scales per 128 weights; INT16 attention operands and UINT16 probabilities in 1/65536; the per-channel REQUANT table; the masked INT16 softmax (RUN-4d67b85c11).
- [S6] Project file `docs/architecture-and-plan/architecture/workload-analysis.md` (CLIENTNPUIP-AP-WORKLOAD-ANALYSIS): WL-03 contexts up to 1086 tokens; 4.125-bit group-scaled weights add 3.1% to WL-01 decode traffic (RUN-9db2c733be).
- [S7] Project file `docs/architecture-and-plan/architecture/architecture-spec.md` (CLIENTNPUIP-AP-ARCHITECTURE-SPEC): 9 x 9-bit PE multipliers, the INT8, W4A8, W4A16, FP16 and 16-bit attention rates.
