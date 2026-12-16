# Numerics: CN-4K

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-NUMERICS | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

**Product:** CN-4K licensable client NPU IP core (CAND-01 at DP-01, ADR-0005) and its 4x2 Sky130 pilot slice (DP-51)
**Inputs:** CLIENTNPUIP-PR-SRS (`REQ-NUM-` rows), ADR-0003 (number formats), CLIENTNPUIP-AP-GOLDEN-MODEL (golden run RUN-d58b7305ca), `model/vectors/manifest.toml`

## 1. Number formats

- Weights: INT8 or INT4, symmetric, per output channel; INT4 weights packed two per byte [S1][S2]. Activations: INT8 for the vision and audio workloads and 16-bit for the 4-bit language models (W4A16, REQ-NUM-003), symmetric per tensor; FP16 at half the INT8 rate is the production `Should` mode of REQ-NUM-004 and has no golden function yet [S1].
- Accumulators: INT32 in the production array; 24 bits in the pilot's 4x4 slice, as ADR-0001 sized it (REQ-NUM-001 asks for at least 24 bits) [S1].
- The pilot implements INT8 and the W4A8 mode only; W4A16 and FP16 are production modes.

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM | INT8 | INT8 | INT32 | INT32 | Exact integer multiply-accumulate; the pilot accumulates in 24 bits [S3] | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001, REQ-PERF-001 |
| GEMM (W4A8) | INT4 | INT8 | INT32 | INT32 | Packed INT4 weights, exact multiply-accumulate, two products per PE per cycle [S3] | 0 | abs | npu_golden.gemm.gemm_w4a8 | REQ-NUM-002, REQ-PERF-002 |
| GEMM (W4A16) | INT4 | INT16 | INT32 | INT32 | Packed INT4 by INT16, exact; K split into passes of at most 4096 [A1] | 0 | abs | npu_golden.gemm.gemm_w4a16 | REQ-NUM-003 |
| requantize | — | INT32 | INT32 | INT8 | 31-bit fixed-point multiplier and right shift, round to nearest [S3] | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-001, REQ-NUM-006 |
| softmax | — | INT8 | INT32 | UINT8 | Max subtraction, base-2 exponent table with interpolation, integer normalisation [S4][S5] | 0.0045 | abs | npu_golden.softmax.softmax_i8 | REQ-NUM-008 |
| RMSNorm | INT8 | INT8 | INT32 | INT8 | Integer sum of squares, integer square root, fixed-point reciprocal [S4][S6] | 0.51 | lsb | npu_golden.norm.rmsnorm_i8 | REQ-NUM-008 |
| LayerNorm | INT8 | INT8 | INT64 | INT8 | Integer mean and variance, integer square root (Whisper encoder) [S4] | 0.51 | lsb | npu_golden.norm.layernorm_i8 | REQ-NUM-007 |
| GELU | — | INT8 | — | INT8 | 256-entry INT8 lookup table [S7] | 0.51 | lsb | npu_golden.activation.gelu_i8 | REQ-NUM-009 |
| SiLU | — | INT8 | — | INT8 | 256-entry INT8 lookup table [S8] | 0.51 | lsb | npu_golden.activation.silu_i8 | REQ-NUM-009 |
| RoPE | — | INT8 | INT32 | INT8 | Q1.14 cosine and sine table, interleaved pairs [S9] | 0.52 | lsb | npu_golden.rope.rope_i8 | REQ-NUM-005 |

Every Max error above is the bound of the golden function in `model/vectors/manifest.toml`; the measured worst cases are in RUN-d58b7305ca, the golden run cited by CLIENTNPUIP-AP-GOLDEN-MODEL, and each is at or below its bound: GEMM 0 in all three modes, requantisation 0.461 LSB, softmax 0.00390625, RMSNorm 0.49999 LSB, LayerNorm 0.499994 LSB, GELU 0.4968 LSB, SiLU 0.499 LSB, RoPE 0.503 LSB (RUN-d58b7305ca).

- REQ-NUM-008 asks for a mean absolute error of at most 1/256 against FP32 [S1]. Softmax's measured worst case is exactly 1/256 in probability (RUN-d58b7305ca), so its mean is at or below it; the promised bound of 0.0045 is a worst-case bound with headroom, not the requirement. RMSNorm's 0.51 LSB of an INT8 output is under one 256th of the INT8 full scale [A2].
- The nonlinear golden functions take INT8 inputs. The production W4A16 path (REQ-NUM-003) feeds the non-GEMM engines 16-bit activations; their 16-bit-input variants are not yet in the golden model and are tracked as RISK-019 for S5.

## 3. Accumulator widths

- INT8 by INT8 at the longest dot product of the modelled workloads, K = 8192 (the WL-01 FFN down-projection [S10]), needs 29 bits (`npu_golden.gemm.required_acc_bits(8192)`), so INT32 leaves 3 bits of headroom [A3].
- INT4 weights by INT8 activations at K = 8192 need 25 bits; INT4 by INT16 needs 33 bits at K = 8192 and 32 bits at K = 4096 [A1][A3]. The array therefore accumulates W4A16 products in INT32 over passes of at most 4096 and the requantisation stage adds the two partial sums of the FFN down-projection before rounding; `gemm_w4a16` refuses a longer K so the compiler cannot skip the split.
- The pilot's longest dot product is the WL-13 FFN at K = 64 [S11], which needs 22 bits for INT8 by INT8, inside its 24-bit accumulators [A3].
- RMSNorm's sum of squares of a 3072-wide INT8 row fits INT32 (3072 × 16384 < 2^31) [A3]; LayerNorm's centred sum uses a 64-bit accumulator, as its golden function does.

## 4. Model-level accuracy

- WL-04: Phi-4-mini-instruct with 4-bit weights and 16-bit activations must keep at least 98% of the BF16 task score (REQ-NUM-005) [S1]; Phi Silica ships the same scheme [S2]. The score is measured with the golden model on the evaluation set in S7 [A4].
- WL-12 and WL-10: ResNet50-v1.5 and Whisper small at INT8 must keep 99% of FP32 (REQ-NUM-006, REQ-NUM-007), the MLPerf quality targets [S1]; INT8 per-channel post-training quantisation is the expected route [S3][A4].

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-NUM-001 to REQ-NUM-009, REQ-PERF-002.
- [S2] Project file `docs/decisions/ADR-0003-number-formats.md`: INT8, INT4 by INT8 at twice the rate, INT4 by INT16, FP16 at half the rate; 32-bit production and 24-bit pilot accumulators; Phi Silica's 4-bit weights and 16-bit activations.
- [S3] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877.
- [S4] S. Kim et al., "I-BERT: integer-only BERT quantization", ICML 2021, https://arxiv.org/abs/2101.01321.
- [S5] J. R. Stevens et al., "Softermax: hardware/software co-design of an efficient softmax for transformers", DAC 2021, https://arxiv.org/abs/2103.09301.
- [S6] B. Zhang and R. Sennrich, "Root mean square layer normalization", NeurIPS 2019, https://arxiv.org/abs/1910.07467.
- [S7] D. Hendrycks and K. Gimpel, "Gaussian error linear units (GELUs)", https://arxiv.org/abs/1606.08415.
- [S8] S. Elfwing, E. Uchibe and K. Doya, "Sigmoid-weighted linear units for neural network function approximation in reinforcement learning", https://arxiv.org/abs/1702.03118.
- [S9] J. Su et al., "RoFormer: enhanced transformer with rotary position embedding", https://arxiv.org/abs/2104.09864.
- [S10] CLIENTNPUIP-AP-WORKLOAD-ANALYSIS and `perf/model.toml`: WL-01 FFN width 8192 and model width 3072.
- [S11] `perf/pilot/model.toml`: WL-13 FFN width 64 and model width 16.

## Assumptions

- [A1] `required_acc_bits(4096, 16, 4)` = 32 and `required_acc_bits(8192, 16, 4)` = 33 from the golden package, pinned in `model/tests/test_gemm.py`; the K split costs one extra partial-sum add per output of the FFN down-projection.
- [A2] REQ-NUM-008's 1/256 is read for RMSNorm as a fraction of the INT8 output's full scale of 256 levels; rounding to nearest within 0.51 LSB is 0.51/256 of full scale, below 1/256.
- [A3] Widths from `npu_golden.gemm.required_acc_bits(k, a_bits, b_bits)`: (8192, 8, 8) = 29, (8192, 8, 4) = 25, (64, 8, 8) = 22.
- [A4] Model-level accuracy is a measurement for S7 with the quantised checkpoints; no measured figure exists at S4.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First draft: formats per ADR-0003, ten operator rows bounded by golden run RUN-d58b7305ca, accumulator widths and the W4A16 K split |
