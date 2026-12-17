# Numerics: AVS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-NUMERICS | 0.3 | Draft | 2026-12-17 | ml-numerics-engineer |

**Product:** AVS-1 automotive front-camera vision SoC
**Inputs:** `docs/product-research/requirements/srs.md` (`REQ-NUM-` rows), ADR-0003 (INT8 numerics), ADR-0007 (engine features), `docs/architecture-and-plan/architecture/golden-model.md` (the golden run), `model/vectors/manifest.toml`

## 1. Number formats

Weights and activations are INT8 for every production network and for the pilot, with per-output-channel weight scales and per-tensor activation scales; production accumulators are INT32 and the pilot's are 24-bit (ADR-0003, REQ-NUM-001, REQ-NUM-005) [S1] [S2]. Activations are symmetric (zero point 0) by default; a post-ReLU tensor may instead use the whole INT8 range with zero point -128, which the signed array computes exactly when the compiler pads with the zero point (`CONV` operand `pad_value`) and folds its `128 x sum(w)` term into the INT32 bias (golden test `test_zero_point_folds_into_the_bias`, RUN-48f4732fb8). The INT16-activation mode of REQ-NUM-006 (Could) is not built: ADR-0007 records the decision and the per-layer fallback. The same INT8 datapath serves both lockstep copies of the CNN engine (ADR-0006).

## 2. Operator numerics

| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GEMM | INT8 | INT8 | INT32 | INT32 | Exact integer multiply-accumulate for the fully connected layers, reductions up to 2,048 [S1] | 0 | abs | npu_golden.gemm.gemm_i8 | REQ-NUM-001 |
| convolution | INT8 | INT8 | INT32 | INT32 | Direct convolution, exact sums over up to 3 x 3 x 512 = 4,608 terms in 64-term passes, INT32 bias, padding by a pad value [S1] | 0 | abs | npu_golden.conv.conv2d_i8 | REQ-NUM-001, REQ-NUM-002 |
| requantize | — | INT32 | INT32 | INT8 | 31-bit multiplier, rounding right shift with ties away from zero, saturation [S1] | 0.51 | lsb | npu_golden.quant.requantize | REQ-NUM-001, REQ-NUM-003 |
| convolution (pilot WL-12) | INT8 | INT8 | INT24 | INT8 | 3 x 3 x 3 convolution in 24 bits, requantisation, ReLU [S2] | 0.51 | lsb | npu_golden.conv.pilot_layer_i8 | REQ-NUM-005, REQ-SW-004 |
| max pool | — | INT8 | — | INT8 | Exact maximum over any window and stride; padding by -128, which equals -inf padding [S3] | 0 | abs | npu_golden.conv.maxpool2d_i8 | REQ-NUM-003 |
| average pool | — | INT8 | INT32 | INT8 | Exact window sum, one requantisation by (scale ratio ÷ window area) | 0.51 | lsb | npu_golden.conv.avgpool2d_i8 | REQ-NUM-003 |
| residual add | — | INT8 | INT32 | INT8 | Each input times its 16-bit multiplier, exact sum, one rounding shift, saturation | 0.51 | lsb | npu_golden.elementwise.add_i8 | REQ-NUM-002, REQ-NUM-003 |
| concatenation | — | INT8 | — | INT8 | Channel concatenation, each input requantised to the output scale (exact pass-through at ratio 1) | 0.51 | lsb | npu_golden.elementwise.concat_i8 | REQ-NUM-002, REQ-NUM-004 |
| arg-max | — | INT8 | — | UINT16 | Index of the largest value per row, lowest index on a tie | 0 | abs | npu_golden.elementwise.argmax_i8 | REQ-NUM-002, REQ-NUM-003 |
| nearest upsample | — | INT8 | — | INT8 | Nearest-neighbour copy by an integer factor | 0 | abs | npu_golden.elementwise.resize_nearest_i8 | REQ-NUM-002 |
| ReLU | — | INT8 | — | INT8 | Exact | 0 | abs | npu_golden.activation.relu_i8 | REQ-NUM-003 |
| SiLU | — | INT8 | — | INT8 | 256-entry INT8 table, 5 fractional bits in and out [S4] | 0.51 | lsb | npu_golden.activation.silu_i8 | REQ-NUM-002, REQ-NUM-004 |
| sigmoid | — | INT8 | — | UINT8 | 256-entry table, 4 fractional bits in, probability in 1/256 out [S4] | 0.51 | lsb | npu_golden.activation.sigmoid_u8 | REQ-NUM-002, REQ-NUM-004 |
| SECDED (72,64) | — | — | — | — | Hsiao code: single-error correct, double-error detect [S5] | 0 | abs | npu_golden.secded.decode | REQ-MEM-005, REQ-SAF-011, REQ-SAF-018 |

Every Max error above is the bound of its golden function in `model/vectors/manifest.toml`; the measured worst cases are in RUN-48f4732fb8 (requantize 0.461, pilot layer 0.499996, average pool 0.4988, residual add 0.4999, concatenation 0.4998, SiLU 0.498977, sigmoid 0.496979 LSB; the others 0), so every bound holds. The bounds come from 20,000 random vectors per rounding function (2,000 for average pooling, 200 pilot tiles) with headroom [A1]: rounding to the nearest output code costs at most half an LSB and every other step is exact, except the residual add, whose two 16-bit multipliers add at most (128 + 128) x 2^-16 = 0.0039 LSB [A1]. SECDED's error counts decodes whose data or status differ from the injected fault's expectation; it is zero, and the golden tests cover all 72 single and all 2,556 double flips of a codeword.

Every data-transforming descriptor of ADASVISIONSOC-AP-ISA names its rows here (`Numerics` column): `CONV` the convolution, requantisation and the write-back activations (ReLU, SiLU, sigmoid), `GEMM` the GEMM, `POOL` the two pools, `ADD`, `CONCAT`, `ARGMAX` and `RESIZE` their own rows. YOLOX's Focus stem needs no row of its own: it runs as one 6 x 6 / 2 / 2 convolution whose kernel the compiler permutes, bit-exact against space-to-depth followed by the 3 x 3 convolution (golden tests `FocusTest` and `test_focus_is_one_strided_convolution`, RUN-48f4732fb8). YOLOX's SPP pools of 9 and 13 equal two and three cascaded 5 x 5 pools (golden test `test_spp_cascade_equals_the_large_windows`), so the compiler may use either form.

## 3. Accumulator widths

- Production: the longest dot product of the three networks and the benchmark is a 3 x 3 x 512 window of the ResNet-18 and ResNet50-v1.5 layer4 convolutions, 4,608 terms, which needs 28 bits (`npu_golden.conv.required_conv_acc_bits(3, 3, 512)`); YOLOX-S's largest is 3 x 3 x 256 = 2,304 terms (27 bits) and the lane head's FC layer 2,048 terms (27 bits) [S6] [A2]. INT32 leaves 4 bits of headroom for the bias (REQ-NUM-001).
- Passes: the 64-row array reduces 64 terms per pass and the accumulator buffer adds each pass's partial sum, 72 passes for 4,608 terms. Every running value stays inside INT32, not only the final one (`npu_golden.gemm.folded_dot_i8`; its worst case, every operand -128, reaches 75,497,472 after the last pass). The first convolution vector is that worst case at production size: RTL replays it through the accumulator buffer (VP-001).
- Pilot: the WL-12 window is 3 x 3 x 3 = 27 terms and needs 20 bits (`required_conv_acc_bits(3, 3, 3)`); the 24-bit accumulator of REQ-NUM-005 leaves 4 bits for the bias. `conv2d_i8` raises an overflow error when a layer's worst case does not fit its accumulator, so the compiler must refuse such a layer rather than let the hardware wrap.

## 4. Model-level accuracy

- Published INT8 results for the backbones: torchvision's post-training INT8 models with per-channel weights reach 69.494% top-1 on ImageNet for ResNet-18 against 69.758% in FP32 (99.62%), and 75.920% for ResNet-50 against 76.130% (99.72%) [S7] [S6]. They support REQ-NUM-003 on WL-11 (ResNet50-v1.5, at least 99% of FP32) and the INT8 robustness of the lane network's ResNet-18 backbone. Those models use unsigned activations with a zero point; AVS-1 reproduces that format with the zero-point folding of section 1, so the published figure applies to its datapath.
- YOLOX-S (WL-02, WL-08), the lane head (WL-05) and the sign CNN (WL-07): no INT8 accuracy figure was found in the sources read for this survey, so their 99% targets rest on the catalogue's planning assumption [A3]. The quantisation-sensitive parts are known: SiLU and the head's sigmoid by table (at most half an output LSB per element, RUN-48f4732fb8), CSP concatenations of differently scaled branches (requantised to a common scale, 0.4998 LSB) and the residual adds. The model-level scores are measured in S7 by running the quantised networks through the golden functions on COCO val2017, CULane and GTSRB (VP-005); WL-08's night set does not exist yet (RISK-011). RISK-022 tracks the unmeasured networks; ADR-0007's fallback (a layer kept at higher precision on the vector DSP) is the answer to a miss.

## Sources

- [S1] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877 (integer GEMM with INT32 accumulators and fixed-point requantisation; plugin reference, not read in this run).
- [S2] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-NUM-001 (INT8, per-channel, 32-bit accumulators), REQ-NUM-005 (pilot, 24-bit accumulators, bit exact on WL-12), REQ-MEM-005 (96 bytes as 12 (72,64) codewords).
- [S3] PyTorch torchvision `resnet.py` (source pack `torchvision-resnet`), retrieved 2026-12-16: `nn.MaxPool2d(kernel_size=3, stride=2, padding=1)`; Megvii YOLOX `network_blocks.py` at tag 0.3.0 (source pack `yolox-network-blocks-0-3-0`), retrieved 2026-12-17: `nn.MaxPool2d(kernel_size=ks, stride=1, padding=ks // 2)` for kernel sizes 5, 9 and 13.
- [S4] Megvii, YOLOX repository `yolox/models/yolo_pafpn.py`, source pack `yolox-pafpn`, retrieved 2026-12-16: `act="silu"`; the YOLOX head applies sigmoid to objectness and class scores.
- [S5] M. Y. Hsiao, "A class of optimal minimum odd-weight-column SEC-DED codes", IBM Journal of Research and Development 14(4), 1970, https://doi.org/10.1147/rd.144.0395 (odd-weight columns; not read in this run, the code is verified exhaustively by the golden tests).
- [S6] PyTorch torchvision `resnet.py` (source pack `torchvision-resnet`) and Ultra-Fast-Lane-Detection `model/model.py` (source pack `ufld-model-py`), retrieved 2026-12-16: ResNet layer4 3 x 3 convolutions at 512 channels; `Linear(2048, total_dim)`; float top-1 of the IMAGENET1K_V1 weights, 69.758 (ResNet-18) and 76.130 (ResNet-50).
- [S7] PyTorch torchvision v0.16.0, `torchvision/models/quantization/resnet.py`, https://raw.githubusercontent.com/pytorch/vision/v0.16.0/torchvision/models/quantization/resnet.py, source pack `torchvision-quantization-resnet-0-16-0`, published 2023-10, retrieved 2026-12-17: post-training quantised weights (backend `fbgemm`), ResNet-18 acc@1 69.494, ResNet-50 (from IMAGENET1K_V1) acc@1 75.920.

## Assumptions

- [A1] Bounds = measured worst case rounded up to 0.51 LSB for the rounding operators and 0 for the exact ones; measurement counts and seed as in `model/npu_golden/vectors.py`. The residual add's multiplier term: the larger of the two 16-bit multipliers keeps at least 15 significant bits, so each is within 2^-16 of its ratio for ratios below 2.
- [A2] Widths from `required_acc_bits(k) = bit_length(k x 2^14) + 1` for INT8 x INT8: 4,608 terms give 28 bits, 2,304 and 2,048 give 27, 27 terms give 20 [S6].
- [A3] Expected INT8 loss within 1% of FP32 for YOLOX-S, the lane network and the sign CNN, the catalogue's planning assumption (ADASVISIONSOC-PR-WORKLOAD-CATALOGUE, assumption A4); supported by the backbone results of [S7], not yet measured on AVS-1's own networks.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First draft: nine operators bound by the first golden run (engine version 1, superseded); accumulator widths for production and pilot |
| 0.2 | 2026-12-17 | ml-numerics-engineer | Golden model at template version 4 (RUN-097d778c28): rows for average pool, residual add, concatenation, arg-max and nearest upsample; padded max pool; convolution to 4,608 terms with fold-by-fold accumulation; zero-point folding for asymmetric activations; Focus and SPP mappings; cited INT8 results for ResNet-18 and ResNet-50 |
| 0.3 | 2026-12-17 | ml-numerics-engineer | Re-recorded RUN-097d778c28 as RUN-48f4732fb8 after formatting the golden model; results unchanged |
