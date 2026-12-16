# Numerics: SCS-1 NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-NUMERICS | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

**Product:** SCS-1 smart-camera vision SoC, NPU datapath of CAND-02 at DP-03 and the WL-14 pilot slice
**Inputs:** `docs/product-research/requirements/srs.md` (REQ-NUM-001 to REQ-NUM-004, REQ-NUM-501), ADR-0004 (number formats), `docs/architecture-and-plan/architecture/golden-model.md` (golden run RUN-deff6df7e2), `model/vectors/manifest.toml`

## 1. Number formats

- **Production.** INT8 weights, symmetric per output channel; INT8 activations, symmetric per tensor (zero point 0); INT32 accumulators in the array; per-channel requantisation to INT8 with a 31-bit multiplier and a right shift; INT16 activations on the layers the compiler widens for accuracy, run as two INT8 passes combined in a 40-bit register in the post-processing unit; no INT4 (ADR-0004) [S1][S2].
- **Pilot.** The same INT8 operands and requantisation with INT24 accumulators, the narrowest width REQ-NUM-001 allows, which the WL-14 reduction fits (section 3) [S1].
- **Non-linear operators.** SiLU (YOLO11), hardswish (MobileNetV3), sigmoid (squeeze-and-excitation and detection scores) as 256-entry INT8 tables; softmax (C2PSA attention and the detection head's distribution focal loss) with a base-2 exponent table and UINT8 output; max pooling (SPPF) exact [S3][S4].

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM | INT8 | INT8 | INT32 | INT32 | Exact integer multiply-accumulate; accumulator width checked first | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001, REQ-SW-002 |
| conv2d | INT8 | INT8 | INT32 | INT32 | Exact standard convolution, zero padding, KRSC weights | 0 | abs | npu_golden.conv.conv2d_i8 | REQ-NUM-001 |
| conv2d INT16 | INT8 | INT16 | INT32 | INT32 | Two INT8 passes (signed high byte, unsigned low byte) combined as high times 256 plus low in a 40-bit register; exact | 0 | abs | npu_golden.conv.conv2d_a16w8 | REQ-NUM-002, REQ-NUM-003 |
| depthwise conv2d | INT8 | INT8 | INT32 | INT32 | Exact per-channel convolution on the vector unit | 0 | abs | npu_golden.conv.depthwise_conv2d_i8 | REQ-NUM-001, REQ-PERF-002 |
| requantize | — | INT32 | — | INT8 | 31-bit multiplier and right shift, ties away from zero, saturation | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-001, REQ-NUM-003 |
| conv layer (pilot WL-14) | INT8 | INT8 | INT24 | INT8 | 3 x 3 convolution, per-channel requantisation, ReLU | 0.51 | lsb | npu_golden.conv.conv_layer_i8 | REQ-NUM-001, REQ-NUM-501 |
| max pool | — | INT8 | — | INT8 | Exact window maximum, padding with -128 | 0 | abs | npu_golden.conv.maxpool2d_i8 | REQ-SW-002 |
| softmax | — | INT8 | INT32 | UINT8 | Base-2 exponent, 257-entry Q16 table with linear interpolation, one division per element | 0.0045 | abs | npu_golden.softmax.softmax_i8 | REQ-SW-002 |
| SiLU | — | INT8 | — | INT8 | 256-entry INT8 table, 5 fractional bits in and out | 0.51 | lsb | npu_golden.activation.silu_i8 | REQ-SW-002 |
| hardswish | — | INT8 | — | INT8 | 256-entry INT8 table, 5 fractional bits in and out | 0.51 | lsb | npu_golden.activation.hardswish_i8 | REQ-SW-002 |
| sigmoid | — | INT8 | — | INT8 | 256-entry INT8 table, 5 fractional bits in, 7 out | 0.51 | lsb | npu_golden.activation.sigmoid_i8 | REQ-SW-002 |

The pilot conv layer runs with 24-bit accumulators (`acc_bits = 24` in the golden function), which refuses any reduction that does not fit [A1].

Every Max error is the bound of the golden function in `model/vectors/manifest.toml`. The golden run RUN-deff6df7e2 measured, on 64 vectors per function: 0 for GEMM, both convolutions, depthwise convolution and max pooling; 0.461 LSB for requantisation; 0.4999 LSB for the pilot layer; 0.00390625 for softmax; 0.499, 0.4948 and 0.4985 LSB for SiLU, hardswish and sigmoid; every value is within its bound. On 20,000 vectors per function (2,000 for the convolutions, 300 for the pilot layer) the worst cases were 0.49997 LSB for requantisation and 0.49999 LSB for the pilot layer, still within 0.51 [A2].

## 3. Accumulator widths

- **Pilot.** WL-14 reduces 3 x 3 x 8 = 72 products, which need a 22-bit signed accumulator (`npu_golden.conv.required_conv_acc_bits(3, 3, 8)`); INT24 leaves 2 bits of headroom and meets REQ-NUM-001 [S1][S5].
- **Production, INT8.** The longest reductions are 3 x 3 x 256 = 2,304 in YOLO11n's P5 stage (27 bits) and 3 x 3 x 512 = 4,608 in ResNet50 (28 bits) [S3][A3]; INT32 leaves 4 bits of headroom. A 24-bit accumulator would overflow on both, so production uses INT32.
- **Production, INT16 activations.** 2,304 products of INT16 by INT8 need 35 bits; each INT8 pass fits INT32 and the combine register is 40 bits (`conv2d_a16w8`, 5 bits of headroom) [A3].
- **Attention.** C2PSA's score products reduce 32 key channels (21 bits) and its value products 400 tokens of UINT8 probability by INT8 value (25 bits); both fit INT32 [S3][A3].
- **Softmax.** The exponent sum over up to 400 entries of at most 2^16 fits 25 bits; INT32 [S4].

## 4. Model-level accuracy

- REQ-NUM-003 asks for 97 % of the FP32 mAP on WL-02 and WL-04; Hailo-15L keeps 97.4 % of the float mAP on YOLO11n after quantisation (BM-02), which shows INT8 can meet it [S6].
- Per-channel INT8 weights with per-tensor INT8 activations are the conventional integer-only scheme [S7]; the INT16 path (REQ-NUM-002) is the fallback for layers whose INT8 loss is too large, typically the detection head's box regression [A4].
- The measured accuracy of the quantised WL-01, WL-03 and WL-05 graphs on COCO val2017 and ImageNet is the S6 quantisation study, run through the golden model (REQ-SW-005); until then the 97 % and 99 % targets are expectations, tracked as RISK-018.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS): REQ-NUM-001 (INT8 operands, 24-bit or wider accumulators, per-channel requantisation), REQ-NUM-002 (INT16 layers), REQ-NUM-003 (97 % of FP32 mAP), REQ-NUM-501 (bit-exact pilot), REQ-SW-002 (no CPU fallback).
- [S2] Project file `docs/decisions/ADR-0004-npu-number-formats.md`: INT8 with per-layer INT16, no INT4.
- [S3] Ultralytics, `yolo11.yaml`, https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/models/11/yolo11.yaml, source pack `yolo11-yaml`: scale n (width 0.25, so 256 channels at P5), SPPF, C2PSA, Detect. Accessed 2026-12-16.
- [S4] Project file `model/npu_golden/softmax.py` and `activation.py` (golden model, RUN-deff6df7e2): methods and their error analysis in the module docstrings.
- [S5] Project file `docs/product-research/concept/workload-catalogue.md` (SMARTCAMERASOC-PR-WORKLOAD-CATALOGUE): WL-14 3 x 3 x 8 x 16 layer, INT24 accumulate.
- [S6] Project file `docs/product-research/competition/benchmarks.md` (SMARTCAMERASOC-PR-BENCHMARKS): BM-02 Hailo-15L 97.4 % of the float mAP on YOLO11n.
- [S7] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877.

## Assumptions

- [A1] INT24 is not in the contract's example format list; the Numerics validator accepts any format text, and 24 bits is the width REQ-NUM-001 names and the pilot slice budgets (SMARTCAMERASOC-PR-PPA-BUDGET, pilot logic tree).
- [A2] Bounds are set at 0.51 LSB for every rounded operator: half an LSB from rounding plus headroom for the multiplier encoding error (at most 2^-31 relative), never below the measured worst case.
- [A3] Reduction lengths from the model shapes: YOLO11n P5 3 x 3 convolutions over 256 channels [S3]; ResNet50 3 x 3 convolutions over 512 channels; C2PSA with 128 channels in 2 heads of 64, key channels 32 and 20 x 20 = 400 tokens [S3]. Widths from `npu_golden.gemm.required_acc_bits`.
- [A4] The layers that need INT16 are found by the S6 quantisation study; the hardware supports any layer in either format.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First numerics for CAND-02: 11 operators with golden functions and bounds, accumulator widths, accuracy plan |
