# Numerics: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-NUMERICS | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU
**Inputs:** `docs/product-research/requirements/srs.md` (`REQ-NUM-` rows), `docs/decisions/` (the numerics ADR), `docs/architecture-and-plan/architecture/golden-model.md` (the golden run), `model/vectors/manifest.toml`

> Template from the `numerics-quantization` skill. Every row and sentence marked EXAMPLE shows the format only: replace it and delete the marker. Keep the table header exactly. Max error is the bound the golden function promises (the manifest's `bound`), never smaller than the error the golden run measured. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Number formats

EXAMPLE: Weights are INT4 for the production target and INT8 for the pilot, symmetric, per output channel; activations are INT8, symmetric, per tensor; accumulators are INT32 [S2]. The choice follows the numerics decision record and the `REQ-NUM-` rows of the SRS [A1].

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: GEMM | INT8 | INT8 | INT32 | INT32 | Exact integer multiply-accumulate [S2] | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001 |
| EXAMPLE: GEMM (W4A8) | INT4 | INT8 | INT32 | INT32 | Packed INT4 weights, exact multiply-accumulate [S2] | 0 | abs | npu_golden.gemm.gemm_w4a8 | REQ-NUM-001 |
| EXAMPLE: requantize | — | INT32 | INT32 | INT8 | 31-bit multiplier and right shift, ties away from zero [S2] | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-002 |
| EXAMPLE: softmax | — | INT8 | INT32 | UINT8 | Base-2 exponent table, 257 entries, linear interpolation [S1] [S4] | 0.0045 | abs | npu_golden.softmax.softmax_i8 | REQ-NUM-003 |
| EXAMPLE: softmax (long rows) | — | INT8 | INT64 | UINT16 | Same table, Q30 exponentials, UINT16 output for rows up to 32767 [S1] [S4] | 0.0000175 | abs | npu_golden.softmax.softmax_i8_u16 | REQ-NUM-003 |
| EXAMPLE: RMSNorm | INT8 | INT8 | INT32 | INT8 | Integer square root, Q16 reciprocal [S1] [S5] | 0.51 | lsb | npu_golden.norm.rmsnorm_i8 | REQ-NUM-003 |
| EXAMPLE: GELU | — | INT8 | — | INT8 | 256-entry INT8 lookup table [S6] | 0.51 | lsb | npu_golden.activation.gelu_i8 | REQ-NUM-003 |
| EXAMPLE: SiLU | — | INT8 | — | INT8 | 256-entry INT8 lookup table [S7] | 0.51 | lsb | npu_golden.activation.silu_i8 | REQ-NUM-003 |
| EXAMPLE: RoPE | — | INT8 | INT32 | INT8 | Q1.14 cos/sin table, interleaved pairs [S8] | 0.52 | lsb | npu_golden.rope.rope_i8 | REQ-NUM-004 |

EXAMPLE: Attention rows reach 4096 positions, so the attention softmax uses the UINT16 output: an output LSB must stay below 1/(2 × row length), which UINT8 meets only up to 127 positions [A2]. The vectors include rows of 4096 positions, and the row-sum error stays within its tolerance of (n/2 + 1) LSB (`sum_error`, `sum_tolerance` in the manifest).

EXAMPLE: Every Max error above is the bound of the golden function in `model/vectors/manifest.toml`; the measured worst cases are in RUN-0123456789, the golden run cited by `golden-model.md`. GEMM is exact, so its bound is zero.

### Datapath semantics

What each accumulating operator does besides multiply and add. A cell names the golden function's parameter that carries it, the operator that applies it (`in <Op>:`), or says `none:` with the reason.

| Op | Bias | Zero point | Clamp | Rounding |
| --- | --- | --- | --- | --- |
| EXAMPLE: GEMM | none: the reference decoder's projections have no bias term [S2] | none: weights and activations are symmetric, so both zero points are fixed at zero [S2] | in requantize: saturation at the output width | none: integer accumulation is exact |
| EXAMPLE: GEMM (W4A8) | none: the reference decoder's projections have no bias term [S2] | none: weights and activations are symmetric, so both zero points are fixed at zero [S2] | in requantize: saturation at the output width | none: integer accumulation is exact |
| EXAMPLE: requantize | none: a bias is added to the accumulator before requantisation, by the op that owns it | zero_point: output zero point, added after the shift | bits, signed: saturation to the output format; a fused ReLU needs its own bounds as parameters | ties away from zero after the right shift [S2] |
| EXAMPLE: softmax | none: a softmax adds no bias | none: logits are symmetric signed values | none: outputs are probabilities inside the output range | half up at the output LSB; `frac_bits` sets the binary point of the logits |
| EXAMPLE: softmax (long rows) | none: a softmax adds no bias | none: logits are symmetric signed values | none: outputs are probabilities inside the output range | half up at the output LSB; `frac_bits` sets the binary point of the logits |
| EXAMPLE: RMSNorm | none: RMSNorm has a gain and no bias [S5] | none: activations are symmetric | none: the output saturates in the function at its width | `out_frac_bits`: rounded half away at the output binary point |
| EXAMPLE: RoPE | none: a rotation adds no bias | none: activations are symmetric | none: the output saturates in the function at its width | `frac_bits`: rounded half away after the table product |

EXAMPLE: A CNN workload changes this table: an ONNX `Conv` carries a bias (`bias: INT32 per output channel, added to the accumulator before the shift`), and a TFLite INT8 model has non-zero activation zero points (`input_offset, zero_point: …`), which padding must use.

## 3. Accumulator widths

EXAMPLE: An INT8 × INT8 dot product of length 4096 needs a 28-bit signed accumulator (`npu_golden.gemm.required_acc_bits`), so INT32 leaves 4 bits of headroom; an INT4 × INT8 dot product of the same length needs 24 bits [A2]. RMSNorm's sum of squares fits INT32 for rows shorter than 131072 [A2]. A model that uses LayerNorm (`npu_golden.norm.layernorm_i8`) needs a 64-bit accumulator for its centred sum beyond rows of 32, or a two-pass mean with its own golden function and bound [A2].

## 4. Model-level accuracy

One row per result. `measured` rows cite the evaluation run (`npu-perf import`); `cited` rows a published result for this scheme; `proxy` rows (another scheme or model) are context and prove nothing. Every workload has a `measured` or `cited` row that meets its target, or a line under "No accuracy target".

| Workload | Quality metric | Reference | Target | Result | Scheme | Kind | Evidence | Fallback | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: WL-01 | Perplexity on the evaluation set | 9.8 | <= 10.8 | 10.4 | INT4 per-channel weights, static per-tensor INT8 activations, integer softmax and RMSNorm | measured | RUN-0123456789 | GEMM | REQ-NUM-001 |
| EXAMPLE: WL-01 | Perplexity on the evaluation set | 9.8 | <= 10.8 | 10.1 | INT4 group-wise weights, per-token dynamic INT8 activations, float softmax [S2] | proxy | [S2] | GEMM | REQ-NUM-001 |

EXAMPLE: The measured row is an evaluation of the reference decoder with a NumPy implementation of the golden functions, checked bit for bit against the golden vectors and recorded with `npu-perf import` [A3]. The published result [S2] uses dynamic activation scales, so it is a proxy and not the evidence. The fallback is the INT8-weight GEMM row.

## No accuracy target

- EXAMPLE: WL-02: a latency workload on the WL-01 model; its accuracy is the WL-01 row.

## 5. Open points

EXAMPLE: None.

## Sources

- [S1] EXAMPLE: Kim et al., "I-BERT: Integer-only BERT Quantization", ICML 2021, https://arxiv.org/abs/2101.01321
- [S2] EXAMPLE: Jacob et al., "Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference", CVPR 2018, https://arxiv.org/abs/1712.05877
- [S3] EXAMPLE: Open Compute Project, "OCP Microscaling Formats (MX) v1.0 Specification", 2023, https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf
- [S4] EXAMPLE: Stevens et al., "Softermax: Hardware/Software Co-Design of an Efficient Softmax for Transformers", DAC 2021, https://arxiv.org/abs/2103.09301
- [S5] EXAMPLE: Zhang and Sennrich, "Root Mean Square Layer Normalization", NeurIPS 2019, https://arxiv.org/abs/1910.07467
- [S6] EXAMPLE: Hendrycks and Gimpel, "Gaussian Error Linear Units (GELUs)", https://arxiv.org/abs/1606.08415
- [S7] EXAMPLE: Elfwing et al., "Sigmoid-Weighted Linear Units for Neural Network Function Approximation in Reinforcement Learning", https://arxiv.org/abs/1702.03118
- [S8] EXAMPLE: Su et al., "RoFormer: Enhanced Transformer with Rotary Position Embedding", https://arxiv.org/abs/2104.09864

## Assumptions

- [A1] EXAMPLE: The numerics ADR keeps INT8 activations for the pilot; MX formats [S3] stay an option for the production target.
- [A2] EXAMPLE: The longest dot product is the FFN down-projection of the reference decoder, 4096 inputs.
- [A3] EXAMPLE: The evaluation uses the model card's evaluation set and the bit-equivalent implementation in `model/eval/`; its result files are the inputs of the cited run.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: ml-numerics-engineer | First draft from the numerics-quantization template |
