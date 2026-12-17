# Numerics: CN-4K

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-NUMERICS | 0.3 | Draft | 2026-12-17 | ml-numerics-engineer |

**Product:** CN-4K licensable client NPU IP core (CAND-01 at DP-01, ADR-0005, ADR-0006) and its 4x2 Sky130 pilot slice (DP-51)
**Inputs:** CLIENTNPUIP-PR-SRS (`REQ-NUM-` rows), ADR-0003 and ADR-0006 (number formats), CLIENTNPUIP-AP-GOLDEN-MODEL (golden run RUN-9e3b4cdf33), `model/vectors/manifest.toml`, CLIENTNPUIP-AP-ISA

## 1. Number formats

- **Weights:** INT8 symmetric per output channel, or INT4 packed two per byte. In the language-model path (W4A16) INT4 weights carry one unsigned 15-bit scale per group of 128 along K and a per-channel scale in the requantisation table (ADR-0006), the INT4-g128 layout AWQ uses for W4A16 [S2][S12]; W4A8 keeps per-channel scales [S3].
- **Activations:** INT8 for the vision and audio workloads; INT16 for the 4-bit language models (REQ-NUM-003), with Q5.10 inside the non-GEMM unit. FP16 (IEEE binary16) is the production `Should` mode of REQ-NUM-004 at half the INT8 rate [S1].
- **Attention operands (16-bit path):** queries and the KV cache are INT16; scores are requantised to INT16 logits with the `1/sqrt(head_dim)` scale folded in; probabilities are UINT16. Q·K^T (INT16 × INT16) and P·V (UINT16 × INT16) run on the array in four byte passes (`gemm_i16`), a quarter of the INT8 rate [S1].
- **Accumulators:** each PE accumulates one 64-deep K tile in INT32; the read-out stage adds the tiles, applies group scales and holds byte-pass partial sums in a 48-bit accumulator, the width the Ethos-U85 also offers (Acc48) [S13]. The pilot accumulates in 24 bits, as ADR-0001 sized it (REQ-NUM-001 asks for at least 24) [S1].
- **Requantisation** is per output channel: the REQUANT command reads a table of a 31-bit mantissa and a shift per channel and writes INT8 or INT16 [S3].
- The pilot implements INT8 and the W4A8 mode only; W4A16, the 16-bit paths and FP16 are production modes. In the pilot, GELU, SiLU, RoPE, residual adds and pooling run on the dev-kit host (ADR-0001, CLIENTNPUIP-AP-ISA).

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM (INT8) | INT8 | INT8 | INT48 | INT48 | Exact INT8 multiply-accumulate; INT32 per 64-deep K tile, tiles added in the 48-bit read-out; the pilot accumulates in 24 bits [S3] | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001, REQ-PERF-001 |
| GEMM (W4A8) | INT4 | INT8 | INT48 | INT48 | Packed INT4 weights, two exact products per PE per cycle (twice the INT8 rate) [S3] | 0 | abs | npu_golden.gemm.gemm_w4a8 | REQ-NUM-002, REQ-PERF-002 |
| GEMM (W4A16) | INT4 | INT16 | INT48 | INT48 | Per-channel INT4 by INT16: the 9 x 9-bit PE multiplier splits into the signed high byte and unsigned low byte of the activation, one exact product per PE per cycle (the INT8 rate); K = 8192 needs 33 bits [A1] | 0 | abs | npu_golden.gemm.gemm_w4a16 | REQ-NUM-003 |
| GEMM (W4A16 g128) | INT4 | INT16 | INT48 | INT48 | INT4 by INT16 with one 15-bit scale per 128 weights along K, applied to each group's exact partial sum in the read-out; K = 8192 needs 47 bits [A1][S12] | 0 | abs | npu_golden.gemm.gemm_w4a16_grouped | REQ-NUM-003, REQ-NUM-005 |
| GEMM (INT16) | INT16 | INT16 | INT48 | INT48 | Attention products, INT16 or UINT16 by INT16 in four byte passes on the 9 x 9-bit multipliers, shifted and added in the read-out; exact | 0 | abs | npu_golden.gemm.gemm_i16 | REQ-NUM-003, REQ-NUM-005 |
| GEMM (FP16) | FP16 | FP16 | FP32 | FP32 | Products exact in binary32; pair sums, then a column running sum down each 64-deep tile, then tiles in K order, each rounded to nearest even; error relative to the sum of absolute products [A2] | 0.000252 | rel | npu_golden.gemm.gemm_fp16 | REQ-NUM-004 |
| conv2d | INT8 | INT8 | INT32 | INT32 | Dense convolution as im2col reads of SRAM and an exact INT8 GEMM; reduction Cin x kh x kw up to 4608 | 0 | abs | npu_golden.conv.conv2d_i8 | REQ-NUM-006, REQ-PERF-009 |
| depthwise conv | INT8 | INT8 | INT32 | INT32 | Depthwise kh x kw multiply-accumulate on the 64 element-wise lanes, one channel per lane; exact | 0 | abs | npu_golden.conv.depthwise_conv2d_i8 | REQ-PERF-006 |
| requantize | — | INT32 | INT32 | INT8 | 31-bit fixed-point multiplier and right shift, round to nearest, per tensor (pilot) [S3] | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-001, REQ-NUM-006 |
| requantize (per channel) | — | INT48 | INT48 | INT16 | One 31-bit mantissa and shift per output channel from a table, round to nearest, INT8 or INT16 out [S3] | 0.51 | lsb | npu_golden.quant.requantize_channels | REQ-NUM-001, REQ-NUM-003, REQ-NUM-006 |
| softmax | — | INT8 | INT32 | UINT8 | Max subtraction, base-2 exponent table with interpolation, integer normalisation; rows of at most 127 (pilot and short rows) [S4][S5] | 0.0045 | abs | npu_golden.softmax.softmax_i8 | REQ-NUM-008 |
| softmax (long rows) | — | INT8 | INT64 | UINT16 | The same with Q30 exponentials and UINT16 output for INT8 logits; rows up to 32767 [S4][S5] | 0.0000175 | abs | npu_golden.softmax.softmax_i8_u16 | REQ-NUM-008 |
| softmax (INT16 masked) | — | INT16 | INT64 | UINT16 | INT16 logits (scale folded), the same exponent datapath with a 16-bit subtractor, causal valid length: masked positions output 0 and leave the maximum and sum [S4][S5] | 0.0000175 | abs | npu_golden.softmax.softmax_i16_u16 | REQ-NUM-008, REQ-NUM-003 |
| RMSNorm | INT8 | INT8 | INT32 | INT8 | Integer sum of squares, integer square root, fixed-point reciprocal [S4][S6] | 0.51 | lsb | npu_golden.norm.rmsnorm_i8 | REQ-NUM-008 |
| RMSNorm (INT16) | INT16 | INT16 | INT48 | INT16 | The same in 16 bits with 24 fraction bits on the RMS; a 3072-wide sum of squares needs 43 bits [S6] | 0.51 | lsb | npu_golden.norm.rmsnorm_i16 | REQ-NUM-008, REQ-NUM-003 |
| LayerNorm | INT8 | INT8 | INT64 | INT8 | Integer mean and variance, integer square root (Whisper encoder) [S4] | 0.51 | lsb | npu_golden.norm.layernorm_i8 | REQ-NUM-007 |
| GELU | — | INT8 | — | INT8 | 256-entry INT8 lookup table [S7] | 0.51 | lsb | npu_golden.activation.gelu_i8 | REQ-NUM-009 |
| SiLU | — | INT8 | — | INT8 | 256-entry INT8 lookup table [S8] | 0.51 | lsb | npu_golden.activation.silu_i8 | REQ-NUM-009 |
| SiLU (INT16) | — | INT16 | INT32 | INT16 | Q5.10 in and out: 513-entry Q.16 table over [-16, 16) in steps of 1/16 with linear interpolation, 0 below and identity above [S8] | 0.8 | lsb | npu_golden.activation.silu_i16 | REQ-NUM-009, REQ-NUM-003 |
| sigmoid | — | INT8 | — | INT8 | 256-entry table, Q3.4 in, Q0.7 out (GRU gates of WL-08) [S9] | 0.51 | lsb | npu_golden.activation.sigmoid_i8 | REQ-NUM-009 |
| tanh | — | INT8 | — | INT8 | 256-entry table, Q3.4 in, Q0.7 out (GRU gates of WL-08) [S9] | 0.51 | lsb | npu_golden.activation.tanh_i8 | REQ-NUM-009 |
| RoPE | — | INT8 | INT32 | INT8 | Q1.14 cosine and sine table, interleaved pairs [S10] | 0.52 | lsb | npu_golden.rope.rope_i8 | REQ-NUM-005 |
| RoPE (INT16) | — | INT16 | INT48 | INT16 | Q2.30 cosine and sine table written by the compiler for the longest context, interleaved pairs [S10] | 0.51 | lsb | npu_golden.rope.rope_i16 | REQ-NUM-005, REQ-NUM-003 |
| residual add | — | INT16 | INT48 | INT16 | Both operands scaled by unsigned 16-bit multipliers, summed, one rounding shift; INT8 or INT16 | 0.51 | lsb | npu_golden.eltwise.add_requant | REQ-NUM-009 |
| gated multiply | — | INT16 | INT48 | INT16 | Product of the two operands times an unsigned 16-bit multiplier, one rounding shift (SwiGLU gate, GRU gates); INT8 or INT16 | 0.51 | lsb | npu_golden.eltwise.mul_requant | REQ-NUM-009 |
| max pool | — | INT8 | — | INT8 | Window maximum, one channel per lane; exact | 0 | abs | npu_golden.pool.maxpool2d_i8 | REQ-PERF-009 |
| average pool | — | INT8 | INT32 | INT8 | Window sum times a 31-bit reciprocal of k x k, round to nearest | 0.51 | lsb | npu_golden.pool.avgpool2d_i8 | REQ-PERF-009 |

Every Max error above is the bound of the golden function in `model/vectors/manifest.toml`, and each measured worst case in RUN-9e3b4cdf33 is at or below it: every GEMM mode, the convolutions and max pooling 0; requantisation 0.461 and per-channel requantisation 0.4994 LSB; softmax 0.003906 (UINT8) and 0.00001526 (both UINT16 variants); RMSNorm 0.4998 and 0.5 LSB (INT8, INT16); LayerNorm 0.5 LSB; GELU 0.4968, SiLU 0.499 and SiLU (INT16) 0.7516 LSB; sigmoid 0.4985 and tanh 0.4961 LSB; RoPE 0.5023 and 0.4999 LSB (INT8, INT16); residual add and gated multiply 0.5 LSB; average pooling 0.5 LSB; FP16 0.0000001462 of the absolute dot product (RUN-9e3b4cdf33).

- **Production sizes.** The first vectors of every operator class reach the sizes `perf/model.toml` implies: GEMM K of 8192 and 3072, softmax rows of 3072 and 1086 (WL-03's 830 + 256 tokens), norm rows of 3072, RoPE at head_dim 128 and position 1085, convolution reductions of 4608 and the 16-bit attention products at K = 1086 and 128 (RUN-9e3b4cdf33) [S11].
- **Row sums.** Both UINT16 softmax variants carry a row-sum check; the worst row-sum error is 0.015625 against a tolerance of 0.02345 at 3072 logits, and a uniform 1086-long row keeps its mass (RUN-9e3b4cdf33). The UINT8 softmax refuses rows over 127, so a production attention row cannot reach it: at 1086 logits a UINT8 output LSB (1/256) is far above 1/(2 × 1086), and a uniform row would round to zero.
- **REQ-NUM-008** asks for a mean absolute error of at most 1/256 against FP32 [S1]. Every softmax's worst case is at most 1/256 in probability and the UINT16 variants 0.00001526 (RUN-9e3b4cdf33), so the mean is below it; RMSNorm's 0.51 LSB of an INT8 output is under one 256th of the INT8 full scale, and in INT16 under one 65,536th [A3].
- **No host fallback on the 16-bit path.** Every operator of WL-01 to WL-03 has a 16-bit golden function (GEMM (W4A16 g128), GEMM (INT16), softmax (INT16 masked), RMSNorm (INT16), SiLU (INT16), gated multiply, residual add, RoPE (INT16)), which mitigates RISK-019.

## 3. Accumulator widths

- INT8 by INT8 at the longest dot product of the workloads, K = 8192 (the WL-01 FFN down-projection [S11]), needs 29 bits (`npu_golden.gemm.required_acc_bits(8192)`), INT4 by INT8 25 bits and INT4 by INT16 33 bits [A1]; group-scaled INT4 by INT16 needs 47 (`grouped_acc_bits(8192)`), the 16-bit attention products 43 at K = 1086 and 39 at K = 128 [A1]. All fit the 48-bit read-out; each 64-deep tile fits INT32 in the PEs (INT16 × INT4 over 64 terms is 26 bits, 9 x 9-bit byte products 24 [A1]).
- The pilot's longest dot product is the WL-13 FFN at K = 64, which needs 22 bits for INT8 by INT8, inside its 24-bit accumulators [A1].
- RMSNorm's sum of squares of a 3072-wide INT8 row fits INT32 (3072 × 16384 < 2^31); in INT16 it needs 43 bits [A1]. LayerNorm's centred sum uses a 64-bit accumulator, as its golden function does.

## 4. Model-level accuracy

- **WL-04 (REQ-NUM-005, Must):** Phi-4-mini-instruct with 4-bit weights and 16-bit activations must keep at least 98% of the BF16 task score [S1]. Phi Silica ships 4-bit weights with 16-bit activations [S2]; the S2 benchmarks show W4A16 language models running on shipping NPUs (BM-03, BM-04) [S14]; AWQ's INT4-g128 W4A16 is the layout deployed by TensorRT-LLM, vLLM and Hugging Face [S12]. Per-channel INT4 alone has no cited result on a 3.8B model at 98% of BF16, so CN-4K adds group scales (ADR-0006) rather than rely on it. No pinned source states a WL-04 score for Phi-4-mini at INT4-g128; the score is measured with the golden model on the evaluation set in S7 (RISK-020) [A4].
- **WL-12 and WL-10 (REQ-NUM-006, REQ-NUM-007):** ResNet50-v1.5 and Whisper small at INT8 must keep 99% of FP32, the MLPerf quality targets [S1]; INT8 per-channel post-training quantisation is the expected route [S3][A4].

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-NUM-001 to REQ-NUM-009, REQ-PERF-002, REQ-PERF-006, REQ-PERF-009.
- [S2] Project file `docs/decisions/ADR-0003-number-formats.md`: INT8, INT4 by INT8 at twice the rate, INT4 by INT16, FP16 at half the rate; 32-bit production and 24-bit pilot accumulators; Phi Silica's 4-bit weights and 16-bit activations.
- [S3] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877.
- [S4] S. Kim et al., "I-BERT: integer-only BERT quantization", ICML 2021, https://arxiv.org/abs/2101.01321.
- [S5] J. R. Stevens et al., "Softermax: hardware/software co-design of an efficient softmax for transformers", DAC 2021, https://arxiv.org/abs/2103.09301.
- [S6] B. Zhang and R. Sennrich, "Root mean square layer normalization", NeurIPS 2019, https://arxiv.org/abs/1910.07467.
- [S7] D. Hendrycks and K. Gimpel, "Gaussian error linear units (GELUs)", https://arxiv.org/abs/1606.08415.
- [S8] S. Elfwing, E. Uchibe and K. Doya, "Sigmoid-weighted linear units for neural network function approximation in reinforcement learning", https://arxiv.org/abs/1702.03118.
- [S9] H. Schröter et al., "DeepFilterNet2: towards real-time speech enhancement on embedded devices for full-band audio", 2022, https://arxiv.org/abs/2205.05474 (recurrent layers with sigmoid and tanh gates).
- [S10] J. Su et al., "RoFormer: enhanced transformer with rotary position embedding", https://arxiv.org/abs/2104.09864.
- [S11] CLIENTNPUIP-AP-WORKLOAD-ANALYSIS and `perf/model.toml`: WL-01 to WL-03 FFN width 8192, model width 3072, head_dim 128, longest context 1086; WL-11 convolution reduction 4608; WL-13 FFN width 64.
- [S12] MIT Han Lab, llm-awq `README.md` at commit d6e797a (2025-07-17), https://github.com/mit-han-lab/llm-awq/blob/d6e797a42b9ef7778de8ee2352116e0f48a78d61/README.md, source pack `llm-awq-readme`: W4A16 with `--w_bit 4 --q_group_size 128` (INT4-g128) and its integration in TensorRT-LLM, vLLM and Hugging Face transformers; accessed 2026-12-17.
- [S13] Arm ethos-u-vela 5.3.0 (2026-11-30), `ethosu/regor/architecture/ethosu85/ethos_u85.cpp`, source pack `vela-ethos-u85`: the Ethos-U85 accumulator types Acc32 and Acc48; accessed 2026-12-17.
- [S14] Project file `docs/product-research/competition/benchmarks.md` (CLIENTNPUIP-PR-BENCHMARKS): BM-03 and BM-04, Llama 3 8B at INT4 weights and 16-bit activations on Snapdragon X Elite and X2 Elite NPUs.

## Assumptions

- [A1] Widths from `npu_golden.gemm.required_acc_bits(k, a_bits, b_bits)` and `grouped_acc_bits(k)`: (8192, 8, 8) = 29, (8192, 8, 4) = 25, (8192, 16, 4) = 33, grouped 8192 = 47, (1086, 17, 16) = 43, (128, 16, 16) = 39, (64, 16, 4) = 26, (64, 9, 9) = 24, (64, 8, 8) = 22; pinned in `model/tests/test_gemm.py`. The 3072-wide INT16 sum of squares: 3072 × 2^30 < 2^42.
- [A2] FP16 bound: the deterministic worst case of the summation order at K = 8192, (K / 2 + ⌈K / 64⌉) roundings of 2^-24 each, relative to the sum of absolute products: 4224 × 2^-24 ≈ 0.000252. Measured on random rows it is three orders of magnitude lower (RUN-9e3b4cdf33).
- [A3] REQ-NUM-008's 1/256 is read for RMSNorm as a fraction of the output's full scale; rounding to nearest within 0.51 LSB is 0.51/256 of the INT8 full scale and 0.51/65536 of the INT16 one.
- [A4] Model-level accuracy is a measurement for S7 with the quantised checkpoints; no measured figure exists at S4.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First draft: formats per ADR-0003, ten INT8 operator rows bounded by the first golden run |
| 0.2 | 2026-12-17 | ml-numerics-engineer | Rework after the independent review (ADR-0006): 27 rows, one per golden function of RUN-4d67b85c11 at production sizes; 16-bit softmax with causal mask, RMSNorm, SiLU and RoPE; group-scaled W4A16; 16-bit attention operands; FP16 with a defined summation order; convolutions, per-channel requantisation, element-wise, pooling, sigmoid and tanh; 48-bit read-out; row-sum checks |
| 0.3 | 2026-12-17 | ml-numerics-engineer | Re-recorded golden run RUN-4d67b85c11 as RUN-9e3b4cdf33 after formatting the golden model (ruff format and docstring fixes, no code change); results unchanged |
