# Numerics: SCS-1 NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-NUMERICS | 0.3 | Draft | 2026-12-17 | ml-numerics-engineer |

**Product:** SCS-1 smart-camera vision SoC, NPU datapath of CAND-02 at DP-02 and the WL-14 pilot slice
**Inputs:** `docs/product-research/requirements/srs.md` (REQ-NUM-001 to REQ-NUM-004, REQ-NUM-501), ADR-0004 (number formats), ADR-0010 (datapath), `docs/architecture-and-plan/architecture/golden-model.md` (golden run RUN-05fb406876), `model/vectors/manifest.toml`

## 1. Number formats

- **Production.** INT8 weights, symmetric per output channel; INT8 activations, symmetric per tensor (zero point 0); the 640 x 640 RGB input of YOLO11n's first layer as UINT8 (intensity / 255, zero point 0); INT32 accumulation; per-channel requantisation to INT8 with a 31-bit multiplier and a right shift; INT16 activations on the layers the compiler widens for accuracy, run as two INT8 passes combined in a 40-bit register in the post-processing unit; no INT4 (ADR-0004) [S1][S2].
- **Array operand modes** (ADR-0010). Each PE multiplies a 9-bit activation input by an INT8 weight, so INT8 and UINT8 activations both multiply exactly; a weight-stationary column adds 32 products into a 22-bit partial sum, and 32 INT32 accumulator lanes at the array's foot add the row tiles of longer reductions.
- **Pilot.** The same INT8 operands and requantisation with INT24 accumulators, the narrowest width REQ-NUM-001 allows, which the WL-14 reduction fits (section 3) [S1].
- **Non-linear operators.** SiLU (YOLO11), hardswish (MobileNetV3), sigmoid (squeeze-and-excitation and detection scores) as 256-entry INT8 tables in the post-processing unit; softmax on the vector unit with a base-2 exponent table, UINT8 output for the 16-bin distribution focal loss and UINT16 output for the C2PSA attention rows of 400 tokens; max pooling (SPPF) exact [S3][S4].
- **Vector-unit operators.** Element-wise add and multiply with requantisation, nearest upsampling, channel concatenation with per-input requantisation and global average pooling, each with one rounding (ties away from zero) after an exact integer step [S4].

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM | INT8 | INT8 | INT32 | INT32 | Exact integer multiply-accumulate; accumulator width checked first; vectors reach K = 2048 | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001, REQ-SW-002 |
| GEMM UINT16 x INT8 | INT8 | UINT16 | INT32 | INT32 | Attention-value product: two UINT8 passes (high and low byte of each probability) into INT32, combined as high x 256 plus low in the 40-bit register; exact; vectors reach K = 400 | 0 | abs | npu_golden.gemm.gemm_u16i8 | REQ-NUM-001, REQ-SW-002 |
| conv2d | INT8 | INT8 | INT32 | INT32 | Exact standard and pointwise convolution, zero padding, KRSC weights; vectors reach a 4,608-term reduction | 0 | abs | npu_golden.conv.conv2d_i8 | REQ-NUM-001, REQ-PERF-001 |
| conv2d UINT8 image | INT8 | UINT8 | INT32 | INT32 | YOLO11n layer 0 on the UINT8 image, zero padding (zero point 0); exact | 0 | abs | npu_golden.conv.conv2d_u8i8 | REQ-NUM-001, REQ-SW-002 |
| conv2d INT16 | INT8 | INT16 | INT32 | INT32 | Two INT8 passes (signed high byte, unsigned low byte) combined as high times 256 plus low in a 40-bit register; exact; vectors reach a 2,304-term reduction | 0 | abs | npu_golden.conv.conv2d_a16w8 | REQ-NUM-002, REQ-NUM-003 |
| depthwise conv2d | INT8 | INT8 | INT32 | INT32 | Exact per-channel convolution on the vector unit | 0 | abs | npu_golden.conv.depthwise_conv2d_i8 | REQ-NUM-001, REQ-PERF-002 |
| requantize | — | INT32 | — | INT8 | 31-bit multiplier and right shift, ties away from zero, saturation | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-001, REQ-NUM-003 |
| conv layer (pilot WL-14) | INT8 | INT8 | INT24 | INT8 | 3 x 3 convolution, per-channel requantisation, ReLU | 0.51 | lsb | npu_golden.conv.conv_layer_i8 | REQ-NUM-001, REQ-NUM-501 |
| max pool | — | INT8 | — | INT8 | Exact window maximum, padding with -128 | 0 | abs | npu_golden.conv.maxpool2d_i8 | REQ-SW-002 |
| softmax | — | INT8 | INT32 | UINT8 | Base-2 exponent, 257-entry Q16 table with linear interpolation, one division per element; rows up to 127 (distribution focal loss, 16 bins); row sum within (n/2 + 1) LSB | 0.0045 | abs | npu_golden.softmax.softmax_i8 | REQ-SW-002 |
| softmax (long rows) | — | INT8 | INT64 | UINT16 | As softmax with 14 more exponent bits (Q30) and UINT16 output; rows up to 32,767 (C2PSA attention, 400 tokens); row sum within (n/2 + 1) LSB | 1.75e-5 | abs | npu_golden.softmax.softmax_i8_u16 | REQ-SW-002 |
| SiLU | — | INT8 | — | INT8 | 256-entry INT8 table, 5 fractional bits in and out | 0.51 | lsb | npu_golden.activation.silu_i8 | REQ-SW-002 |
| hardswish | — | INT8 | — | INT8 | 256-entry INT8 table, 5 fractional bits in and out | 0.51 | lsb | npu_golden.activation.hardswish_i8 | REQ-SW-002 |
| sigmoid | — | INT8 | — | INT8 | 256-entry INT8 table, 5 fractional bits in, 7 out | 0.51 | lsb | npu_golden.activation.sigmoid_i8 | REQ-SW-002 |
| element-wise add | — | INT8 | INT64 | INT8 | Residual add: each input times its own 31-bit factor, aligned to the larger shift, added exactly, one rounding, saturation | 0.51 | lsb | npu_golden.eltwise.add_i8 | REQ-SW-002 |
| element-wise multiply | — | INT8 | INT64 | INT8 | Product of two INT8 values requantised once (squeeze-and-excitation scaling) | 0.51 | lsb | npu_golden.eltwise.mul_i8 | REQ-SW-002, REQ-PERF-002 |
| upsample | — | INT8 | — | INT8 | Nearest neighbour by two on both axes; exact copy | 0 | abs | npu_golden.eltwise.upsample2x_i8 | REQ-SW-002 |
| concat | — | INT8 | — | INT8 | Channel concatenation; each input requantised to the output scale (an exact copy when the scales agree) | 0.51 | lsb | npu_golden.eltwise.concat_i8 | REQ-SW-002 |
| global average pool | — | INT8 | INT32 | INT8 | Exact channel sum over H x W, one requantisation by a factor that folds 1 / (H x W) | 0.51 | lsb | npu_golden.eltwise.global_avgpool_i8 | REQ-SW-002, REQ-PERF-003 |

The pilot conv layer runs with 24-bit accumulators (`acc_bits = 24` in the golden function), which refuses any reduction that does not fit [A1].

Every Max error is the bound of the golden function in `model/vectors/manifest.toml`. The golden run RUN-05fb406876 measured, on 64 vectors per function: 0 for both GEMMs, every convolution mode, depthwise convolution, max pooling and upsampling; 0.461 LSB for requantisation; 0.4999 LSB for the pilot layer and the element-wise add; 0.4989 for the element-wise multiply, 0.4995 for concatenation and 0.4994 for global average pooling; 0.00390625 for softmax and 1.525e-5 for its UINT16 variant, whose row sums stay within 0.0234 (tolerance 0.252 at 127 logits) and 0.000977 (tolerance 0.00307 at 400 logits); 0.499, 0.4948 and 0.4985 LSB for SiLU, hardswish and sigmoid; every value is within its bound. On 20,000 vectors per function (2,000 for the convolutions, 300 for the pilot layer) the first draft measured worst cases of 0.49997 LSB for requantisation and 0.49999 LSB for the pilot layer, still within 0.51 [A2].

**Softmax width.** A row of n probabilities needs an output LSB below 1 / (2 n), else a uniform row rounds every probability to zero: 1/256 serves rows up to 127, and the C2PSA rows of 400 tokens need 1/800 or finer, so they use the UINT16 output (1/65536) [S4][A3]. The golden run's first UINT16 vector is a uniform row of 400 logits, whose row sum stays within its tolerance (RUN-05fb406876).

## 3. Accumulator widths

- **Pilot.** WL-14 reduces 3 x 3 x 8 = 72 products, which need a 22-bit signed accumulator (`npu_golden.conv.required_conv_acc_bits(3, 3, 8)`); INT24 leaves 2 bits of headroom and meets REQ-NUM-001 [S1][S5].
- **Production array.** Inside a 32-row weight-stationary column, 32 products of INT8 by INT8 or UINT8 by INT8 need 21 bits; the PE carries 22. The longest reductions are 3 x 3 x 256 = 2,304 in YOLO11n's P5 stage (27 bits) and 3 x 3 x 512 = 4,608 in ResNet50 (28 bits) [S3][A4]; the INT32 accumulator lanes leave 4 bits of headroom. A 24-bit accumulator would overflow on both, so production uses INT32.
- **First layer.** 27 products of a UINT8 pixel by an INT8 weight need 21 bits (`required_acc_bits_mixed(27, 8, 8, a_signed=False)`) [A4].
- **Production, INT16 activations.** 2,304 products of INT16 by INT8 need 35 bits; each INT8 pass fits INT32 and the combine register is 40 bits (`conv2d_a16w8`, 5 bits of headroom) [A4].
- **Attention.** C2PSA's score products reduce 32 key channels (21 bits); its value products reduce 400 tokens of UINT16 probability by INT8 value: each UINT8 pass needs 25 bits, the combined product 33 bits, within the 40-bit register (`gemm_u16i8`) [S3][A4]. Because the probabilities of a row sum to about 65,536, the combined value stays below about 2^23 in practice, but the hardware is sized for the worst case.
- **Softmax.** The UINT16 variant keeps Q30 exponentials; the sum over 400 entries needs 39 bits, held in INT64 on the vector unit; the UINT8 variant's Q16 sum over 127 entries fits 23 bits [S4].
- **Element-wise add.** Each input times a 31-bit mantissa is 39 bits; aligning the two to the larger shift adds at most the difference of the shifts, held in the vector unit's 64-bit lanes [S4].

## 4. Model-level accuracy

- REQ-NUM-003 asks for 97 % of the FP32 mAP on WL-02 and WL-04; Hailo-15L keeps 97.4 % of the float mAP on YOLO11n after quantisation (BM-02), which shows INT8 can meet it [S6].
- Per-channel INT8 weights with per-tensor INT8 activations are the conventional integer-only scheme [S7]; the INT16 path (REQ-NUM-002) is the fallback for layers whose INT8 loss is too large, typically the detection head's box regression [A5]. The UINT16 attention probabilities remove the first draft's coarsest rounding in the network (UINT8 over 400-token rows).
- The measured accuracy of the quantised WL-01, WL-03 and WL-05 graphs on COCO val2017 and ImageNet is the S6 quantisation study, run through the golden model (REQ-SW-005); until then the 97 % and 99 % targets are expectations, tracked as RISK-018.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-NUM-001 (INT8 operands, 24-bit or wider accumulators, per-channel requantisation), REQ-NUM-002 (INT16 layers), REQ-NUM-003 (97 % of FP32 mAP), REQ-NUM-501 (bit-exact pilot), REQ-SW-002 (no CPU fallback).
- [S2] Project files `docs/decisions/ADR-0004-npu-number-formats.md` (INT8 with per-layer INT16, no INT4) and `ADR-0010-npu-datapath-round-2.md` (UINT8 operand mode, UINT16 softmax, weight-stationary PE).
- [S3] Ultralytics, `yolo11.yaml`, https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/models/11/yolo11.yaml, source pack `yolo11-yaml`: scale n (width 0.25, so 256 channels at P5), SPPF, C2PSA, Detect. Accessed 2026-12-16.
- [S4] Project files `model/npu_golden/softmax.py`, `eltwise.py`, `gemm.py` and `activation.py` (golden model, RUN-05fb406876): methods and their error analysis in the module docstrings; the 1 / (2 n) row-length rule and the row-sum tolerance.
- [S5] Project file `docs/product-research/concept/workload-catalogue.md` (SMARTCAMERASOC-PR-WORKLOAD-CATALOGUE): WL-14 3 x 3 x 8 x 16 layer, INT24 accumulate.
- [S6] Project file `docs/product-research/competition/benchmarks.md` (SMARTCAMERASOC-PR-BENCHMARKS): BM-02 Hailo-15L 97.4 % of the float mAP on YOLO11n.
- [S7] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877.

## Assumptions

- [A1] INT24 is not in the contract's example format list; the Numerics validator accepts any format text, and 24 bits is the width REQ-NUM-001 names and the pilot slice budgets (SMARTCAMERASOC-PR-PPA-BUDGET, pilot logic tree).
- [A2] Bounds are set at 0.51 LSB for every rounded operator: half an LSB from rounding plus headroom for the multiplier encoding error (at most 2^-31 relative), never below the measured worst case.
- [A3] The C2PSA rows are 20 x 20 = 400 tokens at YOLO11n's P5 stride for a 640 x 640 input; a larger input (a 1,280-wide model) would make the rows 1,600 long, still inside the UINT16 limit of 32,767.
- [A4] Reduction lengths from the model shapes, counted layer by layer in RUN-c42e428a2f: YOLO11n P5 3 x 3 convolutions over 256 channels; ResNet50 3 x 3 convolutions over 512 channels; C2PSA with 128 channels in 2 heads of 64, key channels 32 and 400 tokens; layer 0 a 3 x 3 x 3 kernel. Widths from `npu_golden.gemm.required_acc_bits` and `required_acc_bits_mixed`.
- [A5] The layers that need INT16 are found by the S6 quantisation study; the hardware supports any layer in either format.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First numerics for CAND-02: 11 operators with golden functions and bounds, accumulator widths, accuracy plan |
| 0.2 | 2026-12-17 | ml-numerics-engineer | Review round 2 (golden template version 4, RUN-b4fe6750a1): UINT16 softmax for the 400-token attention rows with row-sum checks; golden functions and rows for the UINT16 x INT8 attention-value product, the UINT8 first layer, element-wise add and multiply, upsample, concat and global average pooling; vectors at the production reductions; in-array partial-sum and accumulator-lane widths |
| 0.3 | 2026-12-17 | ml-numerics-engineer | Run citations moved to the re-recorded runs after a ruff format and lint clean-up with no behaviour change and identical results: golden run RUN-05fb406876 (replaces RUN-b4fe6750a1) and layer-mapping import RUN-c42e428a2f (replaces RUN-9c638aa0d2); no other change |
