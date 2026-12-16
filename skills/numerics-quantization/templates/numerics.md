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

## 3. Accumulator widths

EXAMPLE: An INT8 × INT8 dot product of length 4096 needs a 28-bit signed accumulator (`npu_golden.gemm.required_acc_bits`), so INT32 leaves 4 bits of headroom; an INT4 × INT8 dot product of the same length needs 24 bits [A2]. RMSNorm's sum of squares fits INT32 for rows shorter than 131072 [A2]. A model that uses LayerNorm (`npu_golden.norm.layernorm_i8`) needs a 64-bit accumulator for its centred sum beyond rows of 32, or a two-pass mean with its own golden function and bound [A2].

## 4. Model-level accuracy

EXAMPLE: W4A8 quantisation of the reference decoder is expected to cost at most 1.0 perplexity point against FP16 on the evaluation set of WL-01 [A3]; the pilot's INT8 model is checked against the same reference at S7.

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
- [A3] EXAMPLE: Budget for quantisation loss agreed with the product manager; to be measured on the golden model before G3.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: ml-numerics-engineer | First draft from the numerics-quantization template |
