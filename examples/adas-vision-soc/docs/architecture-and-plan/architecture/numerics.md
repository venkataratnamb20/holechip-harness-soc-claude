# Numerics: AVS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-NUMERICS | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

**Product:** AVS-1 automotive front-camera vision SoC
**Inputs:** `docs/product-research/requirements/srs.md` (`REQ-NUM-` rows), ADR-0003 (INT8 numerics), `docs/architecture-and-plan/architecture/golden-model.md` (the golden run), `model/vectors/manifest.toml`

## 1. Number formats

Weights and activations are INT8 for every production network and for the pilot, symmetric, with per-output-channel weight scales and per-tensor activation scales; production accumulators are INT32 and the pilot's are 24-bit (ADR-0003, REQ-NUM-001, REQ-NUM-005) [S1] [S2]. The INT16-activation fallback of REQ-NUM-006 (Could) is not in golden model version 1; it is added with its own function and bound if a network misses REQ-NUM-002. The same INT8 datapath serves both lockstep copies of the CNN engine (ADR-0006).

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM | INT8 | INT8 | INT32 | INT32 | Exact integer multiply-accumulate for the fully connected layers [S1] | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001 |
| convolution | INT8 | INT8 | INT32 | INT32 | Direct convolution, exact sums, INT32 bias [S1] | 0 | abs | npu_golden.conv.conv2d_i8 | REQ-NUM-001, REQ-NUM-002 |
| requantize | — | INT32 | INT32 | INT8 | 31-bit multiplier, rounding right shift with ties away from zero, saturation [S1] | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-001, REQ-NUM-003 |
| convolution (pilot WL-12) | INT8 | INT8 | INT24 | INT8 | 3 x 3 x 3 convolution in 24 bits, requantisation, ReLU [S2] | 0.51 | lsb | npu_golden.conv.pilot_layer_i8 | REQ-NUM-005, REQ-SW-004 |
| max pool | — | INT8 | — | INT8 | Exact 2 x 2 maximum, stride 2 | 0 | abs | npu_golden.conv.maxpool2d_i8 | REQ-NUM-003 |
| ReLU | — | INT8 | — | INT8 | Exact | 0 | abs | npu_golden.activation.relu_i8 | REQ-NUM-003 |
| SiLU | — | INT8 | — | INT8 | 256-entry INT8 table, 5 fractional bits in and out [S3] | 0.51 | lsb | npu_golden.activation.silu_i8 | REQ-NUM-002, REQ-NUM-004 |
| sigmoid | — | INT8 | — | UINT8 | 256-entry table, 4 fractional bits in, probability in 1/256 out [S3] | 0.51 | lsb | npu_golden.activation.sigmoid_u8 | REQ-NUM-002, REQ-NUM-004 |
| SECDED (72,64) | — | — | — | — | Hsiao code: single-error correct, double-error detect [S4] | 0 | abs | npu_golden.secded.decode | REQ-MEM-005, REQ-SAF-011, REQ-SAF-018 |

Every Max error above is the bound of its golden function in `model/vectors/manifest.toml`; the measured worst cases are in RUN-2908d1ec79 (requantize 0.461, pilot layer 0.499996, SiLU 0.498977, sigmoid 0.496979 LSB; the others 0), so every bound holds. The bounds come from 20,000 random vectors per function (200 pilot tiles, 313,600 outputs) with 0.01 LSB of headroom [A1]: rounding to the nearest output code costs at most half an LSB and every other step is exact, so the derivation and the measurement agree. SECDED's error counts decodes whose data or status differ from the injected fault's expectation; it is zero, and the golden tests cover all 72 single and all 2,556 double flips of a codeword.

## 3. Accumulator widths

- Production: the longest dot product of the three networks and the benchmark is a 3 x 3 x 512 window of ResNet50-v1.5, 4,608 terms, which needs 28 bits (`npu_golden.conv.required_conv_acc_bits(3, 3, 512)`); YOLOX-S's largest is 3 x 3 x 256 = 2,304 terms (27 bits) and the lane head's FC layer 2,048 terms (27 bits) [S5] [A2]. INT32 leaves 4 bits of headroom for the bias (REQ-NUM-001).
- Pilot: the WL-12 window is 3 x 3 x 3 = 27 terms and needs 20 bits (`required_conv_acc_bits(3, 3, 3)`); the 24-bit accumulator of REQ-NUM-005 leaves 4 bits for the bias. `conv2d_i8` raises an overflow error when a layer's worst case does not fit its accumulator, so the compiler must refuse such a layer rather than let the hardware wrap.

## 4. Model-level accuracy

Per-channel INT8 post-training quantisation is expected to keep YOLOX-S, the lane network and the sign CNN within 1% of their FP32 scores [A3], which is the acceptance criterion of REQ-NUM-002 to REQ-NUM-004 (at least 99% of FP32 on WL-02, WL-05, WL-07, WL-08 and WL-11). The SiLU and sigmoid tables add at most half an output LSB per element (RUN-2908d1ec79). The model-level scores are measured in S7 by running the quantised networks through the golden model's functions; WL-08's night set does not exist yet (RISK-011).

## Sources

- [S1] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877 (integer GEMM with INT32 accumulators and fixed-point requantisation; plugin reference, not read in this run).
- [S2] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-NUM-001 (INT8, per-channel, 32-bit accumulators), REQ-NUM-005 (pilot, 24-bit accumulators, bit exact on WL-12), REQ-MEM-005 (96 bytes as 12 (72,64) codewords).
- [S3] Megvii, YOLOX repository `yolox/models/yolo_pafpn.py`, source pack `yolox-pafpn`, retrieved 2026-12-16: `act="silu"`; the YOLOX head applies sigmoid to objectness and class scores.
- [S4] M. Y. Hsiao, "A class of optimal minimum odd-weight-column SEC-DED codes", IBM Journal of Research and Development 14(4), 1970, https://doi.org/10.1147/rd.144.0395 (odd-weight columns; not read in this run, the code is verified exhaustively by the golden tests).
- [S5] PyTorch torchvision `resnet.py` (source pack `torchvision-resnet`) and Ultra-Fast-Lane-Detection `model/model.py` (source pack `ufld-model-py`), retrieved 2026-12-16: ResNet-50 bottleneck 3 x 3 convolutions at 512 channels; `Linear(2048, total_dim)`.

## Assumptions

- [A1] Bounds = measured worst case rounded up to 0.51 LSB for the rounding operators and 0 for the exact ones; measurement counts and seed as in `model/npu_golden/vectors.py`.
- [A2] Widths from `required_acc_bits(k) = bit_length(k x 2^14) + 1` for INT8 x INT8: 4,608 terms give 28 bits, 2,304 and 2,048 give 27, 27 terms give 20 [S5].
- [A3] Expected INT8 loss within 1% of FP32 for these CNN classes, the catalogue's planning assumption (ADASVISIONSOC-PR-WORKLOAD-CATALOGUE, assumption A4); not yet measured on AVS-1's networks.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First draft: nine operators bound by RUN-2908d1ec79; accumulator widths for production and pilot |
