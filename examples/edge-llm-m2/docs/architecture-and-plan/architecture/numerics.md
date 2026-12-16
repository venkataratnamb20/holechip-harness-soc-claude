# edge-llm-m2 numerics

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-NUMERICS | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

> Number formats, operator methods, error bounds and accumulator widths of the selected architecture (CAND-02 at DP-02, ADR-0005), for the production die and the Sky130 pilot tile. Every bound is the bound of a golden function in `model/vectors/manifest.toml`, measured in the golden run RUN-20539b90a6 cited by `EDGELLMM2-AP-GOLDEN`.

## 1. Number formats

- **Language models (production):** 4-bit weights in groups of 32 along the reduction dimension, each group with an unsigned 8-bit scale, multiplied by 8-bit activations (REQ-NUM-002, ADR-0002) [S1]. The per-output-channel real scale is applied once, at requantisation, as a 31-bit multiplier and shift [S3]; the group scale is the channel scale's 8-bit relative factor, computed by the compiler from the released model's group scales [A1]. KV cache in INT8 with per-head scales (REQ-NUM-003) through the same requantisation.
- **Vision (production):** INT8 weights and activations, symmetric per output channel and per tensor (REQ-NUM-001) [S3].
- **Pilot tile:** the same W4A8 multiply with a 24-bit accumulator (REQ-NUM-008) [S1], and the same nonlinear units at model width 16.
- **Nonlinear operators:** INT8 in, INT8 or UINT8 out, integer-only, in dedicated engines (REQ-NUM-004) [S1].

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM (INT8) | INT8 | INT8 | INT32 | INT32 | Exact integer multiply-accumulate for vision layers and attention products [S3] | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001, REQ-NUM-007 |
| GEMM (W4A8) | INT4 | INT8 | INT32 | INT32 | Packed INT4 weights, two per byte, exact multiply-accumulate [S3] | 0 | abs | npu_golden.gemm.gemm_w4a8 | REQ-NUM-002 |
| GEMM (W4A8, group 32) | INT4 | INT8 | INT32 | INT32 | Sum of 32 products per group, times the group's UINT8 scale, accumulated exactly [S2] [A1] | 0 | abs | npu_golden.gemm.gemm_w4a8_grouped | REQ-NUM-002, REQ-NUM-005, REQ-NUM-006 |
| GEMM (pilot W4A8, 24-bit) | INT4 | INT8 | INT24 | INT24 | Packed INT4 weights, exact multiply-accumulate in 24 bits; K up to 32 [S1] | 0 | abs | npu_golden.gemm.gemm_w4a8_pilot | REQ-NUM-008, REQ-PERF-014 |
| requantize | — | INT32 | INT32 | INT8 | 31-bit multiplier and right shift, ties away from zero, saturation [S3] | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-001, REQ-NUM-003 |
| softmax | — | INT8 | INT32 | UINT8 | Max subtraction, base-2 exponent from a 257-entry Q16 table with linear interpolation, integer normalisation [S4] | 0.0045 | abs | npu_golden.softmax.softmax_i8 | REQ-NUM-004 |
| RMSNorm | INT8 | INT8 | INT32 | INT8 | Integer square root of the mean square, Q16 reciprocal, ties away from zero [S5] | 0.51 | lsb | npu_golden.norm.rmsnorm_i8 | REQ-NUM-004 |
| SiLU | — | INT8 | — | INT8 | 256-entry INT8 lookup table, one entry per input [S6] | 0.51 | lsb | npu_golden.activation.silu_i8 | REQ-NUM-004 |
| RoPE | — | INT8 | INT32 | INT8 | Q1.14 cos and sin table written by the compiler, interleaved pairs, rounding shift [S7] | 0.52 | lsb | npu_golden.rope.rope_i8 | REQ-NUM-004 |
| LayerNorm | INT8 | INT8 | INT64 | INT8 | Centred sum without division, integer square root; mode of the norm engine for imported models [S5] | 0.51 | lsb | npu_golden.norm.layernorm_i8 | REQ-SW-002 |
| GELU | — | INT8 | — | INT8 | 256-entry INT8 lookup table; mode of the activation engine for imported models [S6] | 0.51 | lsb | npu_golden.activation.gelu_i8 | REQ-SW-002 |

Every Max error above is the bound of its golden function in `model/vectors/manifest.toml`. In RUN-20539b90a6 the measured worst cases are: every GEMM exact (0); requantize 0.461 LSB; softmax 0.003906 (one output step of 1/256, from saturating probability 1 to 255/256); RMSNorm 0.5 LSB; SiLU 0.499 LSB; RoPE 0.502 LSB; LayerNorm 0.5 LSB; GELU 0.4968 LSB, each at or below its bound (RUN-20539b90a6). The RoPE vectors use the Llama 3.2 3B head, 128 wide at base 500000 over 4096 positions [S8]; the frequency scaling of Llama 3.2 changes only the table the compiler writes, not the datapath [S8].

## 3. Accumulator widths

- INT8 x INT8: the longest reduction is a 3 x 3 x 512 convolution of the vision models, 4608 terms, which needs 28 bits (`npu_golden.gemm.required_acc_bits`, RUN-20539b90a6 code) [A2]; INT32 leaves 4 bits.
- Group-scaled W4A8: the FFN down-projection reduces 8192 terms in 256 groups (FFN width of Llama 3.2 1B and 3B [S8]); with UINT8 scales the worst case needs exactly 32 bits (`npu_golden.gemm.required_group_acc_bits(8192, 32)`), so INT32 holds every Llama 3.2 layer and leaves no headroom: a model with an FFN wider than 8192 needs the per-channel scale split or a 40-bit accumulator [A2].
- Attention: the score product reduces over the 128-wide head (23 bits); the probability-value product reduces UINT8 probabilities over up to 4096 positions (29 bits) [A2].
- Pilot: the pilot's longest reduction is its FFN of width 32, which needs 17 bits of the 24 (REQ-NUM-008) [S1] [A2].
- RMSNorm's sum of squares fits INT32 for rows shorter than 131,072; the widest row is 3072 [S8]. LayerNorm's centred sum needs INT64 beyond 32 elements [A2].

## 4. Model-level accuracy

- The released Llama 3.2 SpinQuant models, with 4-bit group-wise weights (group 32) and 8-bit activations, reach MMLU 62 for 3B against 63.4 in BF16 (97.8 %) and 47.3 for 1B against 49.3 (95.9 %) [S2]; REQ-NUM-005 and REQ-NUM-006 need 97 % and 95 % [S1].
- This datapath encodes each group scale as an 8-bit factor of the channel scale instead of a 16-bit float [A1]. The added rounding of the scale (at most half a step of 1/255 of the channel's largest group scale) is not yet measured; RISK-019 tracks it, and the measurement on Llama 3.2 3B layers through the golden model is planned for S6 (verification plan).
- Vision at INT8 per-channel weights targets 99 % of FP32 (REQ-NUM-007) [S1]; to be measured on the WL-12 and WL-15 sets in S6.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-NUM-001 to REQ-NUM-008 (INT8 MAC with 32-bit accumulation, 4-bit group-wise weights with group size 32, INT8 KV cache, nonlinear operators in hardware, 97 % and 95 % MMLU, 99 % of FP32, pilot 24-bit accumulator).
- [S2] Project file `docs/product-research/concept/workload-catalogue.md` (EDGELLMM2-PR-WORKLOAD-CATALOGUE, frozen): Meta's quantised Llama 3.2 releases (4-bit group-wise weights, group 32, 8-bit per-token dynamic activations; MMLU 63.4, 62, 49.3 and 47.3).
- [S3] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877.
- [S4] J. R. Stevens et al., "Softermax: hardware/software co-design of an efficient softmax for transformers", DAC 2021, https://arxiv.org/abs/2103.09301 (base replacement, low-precision softmax, online normalisation).
- [S5] B. Zhang and R. Sennrich, "Root mean square layer normalization", NeurIPS 2019, https://arxiv.org/abs/1910.07467.
- [S6] S. Elfwing, E. Uchibe and K. Doya, "Sigmoid-weighted linear units for neural network function approximation in reinforcement learning", https://arxiv.org/abs/1702.03118.
- [S7] J. Su et al., "RoFormer: enhanced transformer with rotary position embedding", https://arxiv.org/abs/2104.09864.
- [S8] Meta, llama-stack v0.1.9 `sku_list.py` (Llama 3.2: width 3072 and 2048, 24 and 32 heads, rope_theta 500000, use_scaled_rope), source pack `llama-stack-sku-list`, https://raw.githubusercontent.com/meta-llama/llama-stack/v0.1.9/llama_stack/models/llama/sku_list.py, retrieved 2026-12-16; FFN width 8192 per `EDGELLMM2-AP-WORKLOAD-ANALYSIS`.

## Assumptions

- [A1] Group-scale encoding chosen by the ML numerics engineer: each group's real scale = channel scale × q ÷ 255 with q an unsigned 8-bit integer; the channel scale goes into the requantisation multiplier. Keeps every GEMM integer and the accumulator at INT32 for K up to 8192. Accuracy to be measured (RISK-019).
- [A2] Widths from `npu_golden.gemm.required_acc_bits` and `required_group_acc_bits` in `model/` (golden run RUN-20539b90a6): 4608 INT8 terms 28 bits; 128 INT8 terms 23 bits; 4096 UINT8 x INT8 terms 29 bits; 8192 group-scaled W4A8 terms 32 bits; 32 W4A8 terms 17 bits. The vision kernel size is the largest 3 x 3 convolution of YOLO11 and ResNet50 at 512 channels.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First numerics for CAND-02 at DP-02: eleven operator rows bounded by the golden run RUN-20539b90a6 |
