# edge-llm-m2 numerics

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-NUMERICS | 0.2 | Draft | 2026-12-17 | ml-numerics-engineer |

> Number formats, operator methods, error bounds and accumulator widths of the selected architecture (CAND-02 at DP-02, ADR-0005), for the production die and the Sky130 pilot tile. Every bound is the bound of a golden function in `model/vectors/manifest.toml`, measured in the golden run RUN-6803e23f42 cited by `EDGELLMM2-AP-GOLDEN`, and every data-transforming command of `EDGELLMM2-AP-ISA` names one of the rows below.

## 1. Number formats

- **Language models (production):** 4-bit weights in groups of 32 along the reduction dimension, each group with an unsigned 8-bit scale, multiplied by 8-bit activations (REQ-NUM-002, ADR-0002) [S1]. The per-output-channel real scale is applied once, at requantisation, as a 31-bit multiplier and shift [S3]; the group scale is the channel scale's 8-bit relative factor, encoded by the compiler from the released model's group scales (`group-scale encoding` row) [A1]. KV cache in INT8 with per-head scales (REQ-NUM-003) through the same requantisation.
- **Attention:** scores are INT8 GEMM outputs requantised to INT8 logits with 4 fractional bits; the softmax returns **UINT16** probabilities (steps of 2^-16), because the longest row the requirements name is 4,096 keys (REQ-MEM-005 [S1]) and an output step must stay below 1 / (2 × 4096) = 1/8,192 [A3]; the probability-value product multiplies them by the INT8 values in two unsigned-byte passes of the array.
- **Vision (production):** INT8 weights and activations, symmetric per output channel and per tensor (REQ-NUM-001) [S3].
- **Pilot tile:** the same W4A8 multiply with a 24-bit accumulator (REQ-NUM-008) [S1], and the same nonlinear functions at model width 16.
- **Nonlinear operators:** INT8 in, INT8 or UINT16 out, integer-only, in dedicated engines (REQ-NUM-004) [S1].

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM (INT8) | INT8 | INT8 | INT32 | INT32 | Exact integer multiply-accumulate for vision layers, the score product on INT8 keys and the 8-bit LM head [S3]; vectors reduce up to K = 8,192 | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001, REQ-NUM-007 |
| GEMM (W4A8) | INT4 | INT8 | INT32 | INT32 | Packed INT4 weights, two per byte, exact multiply-accumulate [S3] | 0 | abs | npu_golden.gemm.gemm_w4a8 | REQ-NUM-002 |
| GEMM (W4A8 group 32) | INT4 | INT8 | INT32 | INT32 | Sum of 32 products per group, times the group's UINT8 scale, accumulated exactly; vectors include the K = 8,192 worst case at the INT32 edge [S2] [A1] | 0 | abs | npu_golden.gemm.gemm_w4a8_grouped | REQ-NUM-002, REQ-NUM-005, REQ-NUM-006 |
| GEMM (probability x value) | INT8 | UINT16 | INT32 | INT32 | UINT16 probabilities times INT8 values in two unsigned-byte passes (high byte, then low byte), exact; accumulator checked on the row sum [A2] | 0 | abs | npu_golden.gemm.gemm_pv_u16 | REQ-NUM-003, REQ-NUM-004 |
| GEMM (pilot W4A8 24-bit) | INT4 | INT8 | INT24 | INT24 | Packed INT4 weights, exact multiply-accumulate in 24 bits; K up to 32 [S1] | 0 | abs | npu_golden.gemm.gemm_w4a8_pilot | REQ-NUM-008, REQ-PERF-014 |
| group-scale encoding | — | — | — | UINT8 | Compiler: per output column q = round(255 × s / max s) with ties away from zero; specified for a spread of scales up to 16 times within a column [A1] | 0.032 | rel | npu_golden.gemm.encode_group_scales | REQ-NUM-002, REQ-NUM-005 |
| CONV | INT8 | INT8 | INT32 | INT32 | Exact convolution with zero padding, stride and channel groups (depthwise when groups equal the input channels); vectors reach the 3 x 3 x 512 reduction of 4,608 terms [S3] | 0 | abs | npu_golden.conv.conv2d_i8 | REQ-NUM-001, REQ-NUM-007 |
| requantize | — | INT32 | INT32 | INT8 | 31-bit multiplier and right shift, ties away from zero, saturation [S3] | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-001, REQ-NUM-003 |
| softmax | — | INT8 | INT64 | UINT16 | Max subtraction; base-2 exponent from a 257-entry Q16 table with linear interpolation, kept in Q30; per-lane cumulative rounding over 128 lanes, so each lane's outputs sum to its rounded share; rows up to 32,767 [S4] [A3] | 0.00002 | abs | npu_golden.softmax.softmax_i8_u16_cum | REQ-NUM-004 |
| softmax (causal mask) | — | INT8 | INT64 | UINT16 | The softmax row over keys 0 to offset + r for query row r; later keys are excluded from the maximum and the sum and return exactly 0 [A3] | 0.00002 | abs | npu_golden.softmax.softmax_causal_u16 | REQ-NUM-004 |
| RMSNorm | INT8 | INT8 | INT32 | INT8 | Integer square root of the mean square, Q16 reciprocal, ties away from zero [S5]; vectors reach 4,096 elements | 0.51 | lsb | npu_golden.norm.rmsnorm_i8 | REQ-NUM-004 |
| SiLU | — | INT8 | — | INT8 | 256-entry INT8 lookup table, one entry per input [S6] | 0.51 | lsb | npu_golden.activation.silu_i8 | REQ-NUM-004 |
| SwiGLU gate | — | INT8 | INT16 | INT8 | The SiLU table's output times the up projection, exact INT16 product, requantised [S6] | 0.51 | lsb | npu_golden.eltwise.swiglu_i8 | REQ-NUM-004 |
| EWADD | — | INT8 | INT32 | INT8 | Residual add: each input times a UINT16 multiplier, shared right shift of 15, exact sum, ties away from zero, saturation [S3] | 0.51 | lsb | npu_golden.eltwise.ewadd_i8 | REQ-NUM-004, REQ-NUM-001 |
| RoPE | — | INT8 | INT32 | INT8 | Q1.14 cos and sin table at a fixed DRAM address (`EDGELLMM2-AP-ISA`), interleaved pairs, rounding shift; head 128 and 64 at base 500000 over 4,096 positions [S7] [S8] | 0.52 | lsb | npu_golden.rope.rope_i8 | REQ-NUM-004 |
| LayerNorm | INT8 | INT8 | INT64 | INT8 | Centred sum without division, integer square root; mode of the norm engine for imported models [S5] | 0.51 | lsb | npu_golden.norm.layernorm_i8 | REQ-SW-002 |
| GELU | — | INT8 | — | INT8 | 256-entry INT8 lookup table; mode of the activation engine for imported models [S6] | 0.51 | lsb | npu_golden.activation.gelu_i8 | REQ-SW-002 |
| max pool | — | INT8 | — | INT8 | Exact maximum over the real values of each window; padding ignored (YOLO11 SPPF 5 x 5, ResNet50 stem 3 x 3) | 0 | abs | npu_golden.pool.maxpool2d_i8 | REQ-NUM-007 |
| average pool | — | INT8 | INT32 | INT8 | Exact mean of the real values of each window, ties away from zero; windows up to 8 x 8 (ResNet50's global 7 x 7) | 0.51 | lsb | npu_golden.pool.avgpool2d_i8 | REQ-NUM-007 |

Every Max error above is the bound of its golden function in `model/vectors/manifest.toml`, measured in RUN-6803e23f42: every GEMM, the convolution and max pooling exact (0); requantize 0.461 LSB; softmax and the causal mask 1.526e-5 (one output step, against 2.0e-5); RMSNorm 0.4998 LSB; SiLU 0.499 LSB; the SwiGLU gate 0.5 LSB; EWADD 0.5012 LSB; RoPE 0.5022 LSB; LayerNorm 0.5 LSB; GELU 0.4968 LSB; average pooling 0.5 LSB; group-scale encoding 0.02999 relative (RUN-6803e23f42). The golden package also keeps the template's UINT8 `softmax_i8` (rows up to 127) and per-element-rounding UINT16 `softmax_i8_u16` as references; no command computes them.

## 3. Softmax at production context

- **Why UINT16.** A UINT8 probability has a step of 1/256. At the 1,152-token mean decode context of WL-01 a flat attention row has true probabilities of 1/1,152, below half a step, and every output rounds to zero; at 4,096 tokens a typical row keeps about a third of its mass [A3]. The row-length rule is an output step below 1 / (2 n): 1/8,192 at n = 4,096, so 16 bits (1/65,536) with a factor of 8 to spare [A3].
- **Why cumulative rounding.** Rounding each UINT16 probability on its own still lets a flat row lose or gain up to n / 2 steps: at 4,034 keys (WL-08) a flat row sums to 0.985 and at 3,971 keys to 1.030 [A4]. The engine's 128 lanes each keep a running sum of their exponentials and emit the difference of its rounded shares, so each lane's outputs sum to its rounded share of the row and the whole row sums to one within 128 / 2 + 1 = 65 steps, 0.1 %, whatever its length [A3]. Each output stays within about one step of the true value (1.526e-5 measured, bound 2.0e-5).
- **Measured row sums.** The manifest records the worst row-sum error of every softmax vector set, including flat rows of 4,096 and 4,034 keys and random rows of 4,096, 4,034, 3,072, 2,048 and 1,152 keys: 0.000488 against the tolerance of 0.000992 for the SOFTMAX function and 0.0000458 for the causal mask (RUN-6803e23f42). The per-element-rounding reference measures 0.00165 against its looser tolerance of 0.0313 on the same kind of rows (RUN-6803e23f42).
- **Normalisation hardware.** Each quotient is exact: a 59-bit running sum divided by a row total of up to 43 bits [A3]. The engine computes a reciprocal of the total once per row and corrects each quotient in one step; RISK-020 tracks its timing at 1 GHz.

## 4. Accumulator widths

- INT8 x INT8: the longest reduction is a 3 x 3 x 512 convolution of the vision models, 4,608 terms, which needs 28 bits (`npu_golden.gemm.required_acc_bits`, RUN-6803e23f42 code) [A5]; the vectors reach it (`reduction` 4,608 in RUN-6803e23f42). INT32 leaves 4 bits.
- Group-scaled W4A8: the FFN down-projection reduces 8,192 terms in 256 groups (FFN width of Llama 3.2 1B and 3B [S8]); with UINT8 scales the worst case needs exactly 32 bits (`npu_golden.gemm.required_group_acc_bits(8192, 32)`), so INT32 holds every Llama 3.2 layer with no headroom: a model with an FFN wider than 8,192 needs the per-channel scale split or a 40-bit accumulator [A5]. The golden vectors include that worst case: every activation −128, every weight −8 and every scale 255 give 2,139,095,040, inside INT32 (RUN-6803e23f42).
- Attention: the score product reduces over the 128-wide head (23 bits); the probability-value product's sum is at most the row's probability sum (65,536 + 65 steps) times 128, which needs 25 bits whatever the context length [A2].
- Pilot: the pilot's longest reduction is its FFN of width 32, which needs 17 bits of the 24 (REQ-NUM-008) [S1] [A5].
- RMSNorm's sum of squares fits INT32 for rows shorter than 131,072; the widest row is 3,072 [S8]. LayerNorm's centred sum needs INT64 beyond 32 elements [A5].

## 5. Model-level accuracy

- The released Llama 3.2 SpinQuant models, with 4-bit group-wise weights (group 32) and 8-bit activations, reach MMLU 62 for 3B against 63.4 in BF16 (97.8 %) and 47.3 for 1B against 49.3 (95.9 %) [S2]; REQ-NUM-005 and REQ-NUM-006 need 97 % and 95 % [S1].
- **Group-scale encoding, now measured.** This datapath encodes each group scale as an 8-bit factor of the column's largest scale instead of a 16-bit float [A1]. For a spread of scales up to 16 times within a column the decoded scale is within 3.2 % of the released one (bound 0.032, measured 0.02999 over 64 columns of up to 256 groups, RUN-6803e23f42); a column with a wider spread is refused by the encoder and needs the compiler to split the column's scale. A 3.2 % scale error on a group is smaller than the ±7 % step of a 4-bit weight within that group [A1]. Whether the combined error keeps MMLU above 61.5 and 46.8 is measured through the golden model on Llama 3.2 3B and 1B in S6 (VP-028); RISK-019 tracks it.
- **Softmax.** Each probability is within about one 2^-16 step and each row within 0.1 % of one (section 3), against the float softmax that the released models' accuracy was measured with [S2]; the decode attention rows of 1,152 to 4,096 keys keep their mass.
- Vision at INT8 per-channel weights targets 99 % of FP32 (REQ-NUM-007) [S1]; to be measured on the WL-12 and WL-15 sets in S6.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-NUM-001 to REQ-NUM-008 (INT8 MAC with 32-bit accumulation, 4-bit group-wise weights with group size 32, INT8 KV cache, nonlinear operators in hardware, 97 % and 95 % MMLU, 99 % of FP32, pilot 24-bit accumulator); REQ-MEM-005 (4,096-token context).
- [S2] Project file `docs/product-research/concept/workload-catalogue.md` (EDGELLMM2-PR-WORKLOAD-CATALOGUE, frozen): Meta's quantised Llama 3.2 releases (4-bit group-wise weights, group 32, 8-bit per-token dynamic activations; MMLU 63.4, 62, 49.3 and 47.3).
- [S3] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877.
- [S4] J. R. Stevens et al., "Softermax: hardware/software co-design of an efficient softmax for transformers", DAC 2021, https://arxiv.org/abs/2103.09301 (base replacement, low-precision softmax, online normalisation).
- [S5] B. Zhang and R. Sennrich, "Root mean square layer normalization", NeurIPS 2019, https://arxiv.org/abs/1910.07467.
- [S6] S. Elfwing, E. Uchibe and K. Doya, "Sigmoid-weighted linear units for neural network function approximation in reinforcement learning", https://arxiv.org/abs/1702.03118.
- [S7] J. Su et al., "RoFormer: enhanced transformer with rotary position embedding", https://arxiv.org/abs/2104.09864.
- [S8] Meta, llama-stack v0.1.9 `sku_list.py` (Llama 3.2: width 3072 and 2048, 24 and 32 heads, rope_theta 500000, use_scaled_rope), source pack `llama-stack-sku-list`, https://raw.githubusercontent.com/meta-llama/llama-stack/v0.1.9/llama_stack/models/llama/sku_list.py, retrieved 2026-12-16; FFN width 8192 per `EDGELLMM2-AP-WORKLOAD-ANALYSIS`.

## Assumptions

- [A1] Group-scale encoding chosen by the ML numerics engineer: each group's real scale = column scale × q ÷ 255 with q an unsigned 8-bit integer of at least 16; the column scale goes into the requantisation multiplier. Keeps every GEMM integer and the accumulator at INT32 for K up to 8,192. The 16 x spread within a column is the specified range; a 4-bit weight's own quantisation step is 1/7 of its group's largest magnitude, about ±7 % of it.
- [A2] Probability-value product: Σ p_k v_k is at most Σ p_k × 128 in magnitude, and a row's probabilities sum to 65,536 within 65 steps (section 3), so (65,601 × 128) needs 24 bits plus sign: 25 bits; `gemm_pv_u16` checks each row's actual sum. The array's activation port has an unsigned-byte mode, so UINT16 runs as two passes, high byte then low byte, combined as 256 × high + low, which is exact (EDGELLMM2-AP-MICROARCH-SPEC).
- [A3] Softmax design: 1 / (2 × 4,096) = 1/8,192 is the largest output step for a 4,096-long row; UINT8's 1/256 rounds a flat 1,152-long row to zero (true value 1/1,152 < 1/512) and keeps about a third of the mass of a random 4,096-long row (the architecture review's probe of the previous golden function). The running sum of a lane reaches the row total, at most 4,096 × 2^30 (43 bits), times 2^17 in the rounding numerator: 59 bits. Lanes: 128, the nonlinear engine's width (EDGELLMM2-AP-DESIGN-SPACE).
- [A4] Flat rows with per-element rounding: 65,536 / 4,034 = 16.246 steps rounds to 16, sum 64,544 (−1.5 %); 65,536 / 3,971 = 16.504 rounds to 17, sum 67,507 (+3.0 %); with cumulative rounding the same rows sum within 0.05 % and 0.07 % (`model/tests/test_softmax.py`).
- [A5] Widths from `npu_golden.gemm.required_acc_bits` and `required_group_acc_bits` in `model/` (golden run RUN-6803e23f42): 4,608 INT8 terms 28 bits; 128 INT8 terms 23 bits; 8,192 group-scaled W4A8 terms 32 bits; 32 W4A8 terms 17 bits. The vision kernel size is the largest 3 x 3 convolution of YOLO11 and ResNet50 at 512 channels.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First numerics for CAND-02 at DP-02: eleven operator rows bounded by the first golden run (engine version 1, superseded) |
| 0.2 | 2026-12-17 | ml-numerics-engineer | Golden template version 4 (RUN-6803e23f42): UINT16 softmax with per-lane cumulative rounding and its causal mask; rows for the probability-value product, the convolution, the residual add, the SwiGLU gate, max and average pooling and the group-scale encoding (measured, 3.2 % for a 16 x spread); every vector set at production size; softmax-at-context and accumulator sections rewritten |
