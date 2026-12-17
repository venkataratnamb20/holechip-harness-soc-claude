# Golden model: SCS-1 NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-GOLDEN-MODEL | 0.3 | Draft | 2026-12-17 | ml-numerics-engineer |

**Package:** `model/npu_golden` (version 1.1.0, template version 4 [S1])
**Numerics:** SMARTCAMERASOC-AP-NUMERICS

## 1. Purpose

The golden model is the bit-exact reference of the SCS-1 NPU datapath (REQ-SW-005): the pilot slice's RTL, gate-level simulation and silicon (REQ-NUM-501) and the production NPU RTL must reproduce its outputs bit for bit on the vectors in `model/vectors/`. The float references inside the package only measure how far the integer datapath is from real arithmetic. It started from the plugin's `python-golden-model` template; the transformer-only operators (RMSNorm, LayerNorm, RoPE, GELU) and the INT4 weight path (excluded by ADR-0004) were removed, and the convolution, pooling, INT16-activation, hardswish and sigmoid operators of the camera workloads were added test first. The second round (template version 4) migrated the softmax to the template's two widths with row-length guards and row-sum checks, added the operand modes and vector-unit operators of ADR-0010, and moved the first vectors of every case to the production sizes of `perf/model.toml`.

Every command of SMARTCAMERASOC-AP-ISA that transforms data names its Numerics rows, and every Numerics row names a function below.

## 2. Package and API

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM (C2PSA query-key, classifier) | INT8 matrices | INT32 matrix |
| `npu_golden.gemm.gemm_u16i8` | GEMM UINT16 x INT8 (C2PSA attention-value) | UINT16 probabilities, INT8 values | exact matrix (two UINT8 passes, 40-bit combine) |
| `npu_golden.conv.conv2d_i8` | conv2d | INT8 HWC tensor, INT8 KRSC weights, stride, padding | INT32 HWC accumulators |
| `npu_golden.conv.conv2d_u8i8` | conv2d UINT8 image (YOLO11n layer 0) | UINT8 HWC image, INT8 KRSC weights | INT32 HWC accumulators |
| `npu_golden.conv.conv2d_a16w8` | conv2d INT16 | INT16 HWC tensor, INT8 KRSC weights | exact accumulators (40-bit combine) |
| `npu_golden.conv.depthwise_conv2d_i8` | depthwise conv2d | INT8 HWC tensor, INT8 CRS weights | INT32 HWC accumulators |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.conv.requantize_per_channel` | per-channel requantisation (used by the layer) | HWC accumulators, one multiplier and shift per channel, ReLU flag | INT8 HWC tensor |
| `npu_golden.conv.conv_layer_i8` | conv layer (pilot WL-14) | INT8 tensor, weights, per-channel factors; 24-bit accumulators | INT8 HWC tensor |
| `npu_golden.conv.maxpool2d_i8` | max pool | INT8 HWC tensor, window, stride, padding | INT8 HWC tensor |
| `npu_golden.softmax.softmax_i8` | softmax (rows up to 127) | INT8 logits | UINT8 probabilities in 1/256 |
| `npu_golden.softmax.softmax_i8_u16` | softmax (long rows, up to 32,767) | INT8 logits | UINT16 probabilities in 1/65536 |
| `npu_golden.activation.silu_i8` | SiLU | INT8 vector | INT8 vector |
| `npu_golden.activation.hardswish_i8` | hardswish | INT8 vector | INT8 vector |
| `npu_golden.activation.sigmoid_i8` | sigmoid | INT8 vector | INT8 vector (7 fractional bits) |
| `npu_golden.eltwise.add_i8` | element-wise add | two INT8 vectors, one factor each | INT8 vector |
| `npu_golden.eltwise.mul_i8` | element-wise multiply | two INT8 vectors, one factor | INT8 vector |
| `npu_golden.eltwise.upsample2x_i8` | upsample | INT8 HWC tensor | INT8 tensor of twice the height and width |
| `npu_golden.eltwise.concat_i8` | concat | INT8 HWC tensors, one factor each | INT8 HWC tensor |
| `npu_golden.eltwise.global_avgpool_i8` | global average pool | INT8 HWC tensor, factor | one INT8 value per channel |

Every accumulating function checks the accumulator width before any arithmetic [S1] and raises `OverflowError` rather than wrapping (`npu_golden.gemm.required_acc_bits`, `required_acc_bits_mixed`, `npu_golden.conv.required_conv_acc_bits`). Both softmax widths refuse rows longer than their output LSB allows (`softmax.max_row_length`: an LSB must stay below 1 / (2 n)), and `softmax.row_sum_error` and `row_sum_tolerance` measure and bound each row's lost or gained mass.

## 3. How to run

Run the tests from a temporary copy (or from the project root with Hypothesis's storage sent to a temporary folder), never with `model/` as the working directory, so no caches land under a path G3 freezes:

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY="${TMPDIR:-/tmp}/npu-golden-hypothesis" python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

`npu-perf golden` runs the tests in a temporary working directory itself. The property tests in `model/tests/test_properties.py` need Hypothesis and are skipped without it.

## 4. Vectors

`python3 -m npu_golden.vectors` writes one JSON-lines file per function (64 vectors each, seed 2026) [S1][A1] and `model/vectors/manifest.toml` with each file's SHA-256, its measured worst error and its bound, the worst row sum and its tolerance for the two softmax widths, and the longest reduction of every convolution case.

- **Production sizes first** [S1]. The first vectors use the production sizes stated as `dims` in `perf/model.toml`: `gemm_i8` reduces over K = 2,048 (the ResNet50 classifier) and 400; `gemm_u16i8` multiplies a `softmax_i8_u16` row of 400 tokens by a 400 x 2 value tile; `conv2d_i8` reduces 3 x 3 x 512 = 4,608 and 3 x 3 x 256 = 2,304 terms; `conv2d_a16w8` 2,304; `conv2d_u8i8` is an 8 x 8 tile of YOLO11n's layer 0 with 16 kernels; `softmax_i8_u16` starts with a uniform 400-long row, and `softmax_i8` with rows of 127 (`LONG_ROWS`, `LONG_K` and `LONG_CONV` in `npu_golden/vectors.py`).
- **Exhaustive and pilot vectors.** Vector 0 of each table activation covers all 256 INT8 inputs; vector 0 of `conv_layer_i8` is the full WL-14 pilot shape (16 x 16 x 8 in, 16 kernels of 3 x 3 x 8, 16 x 16 x 16 out) with 24-bit accumulators, the vector the pilot's bring-up replays over SPI; vector 0 of `global_avgpool_i8` is ResNet50's 7 x 7 head over 64 channels.
- Never edit a vector file or the manifest by hand: regenerate them.

## 5. Golden run

RUN-05fb406876 (`npu-perf golden`): 127 tests passed, none failed, errored or skipped; every vector file matches its manifest hash; every measured error is within its bound and both softmax row sums within their tolerances; no coverage warning: the vectors reach a convolution reduction of 4,608, a GEMM reduction of 2,048 and softmax rows of 400, the production sizes of `perf/model.toml`, and every convolution function states its reduction. The per-function errors are listed in SMARTCAMERASOC-AP-NUMERICS.

## 6. Changes after G3

After G3, `model/**` changes only under an ECO the user approves: write the test first, change the function, regenerate the vectors, rerun `npu-perf golden`, and replace the run ID under Golden run (the old run becomes stale and fails `golden_model_verified`). A vector-unit kernel added after tapeout through `VKERN` gets its golden function, Numerics row and vectors the same way.

## Sources

- [S1] Project files `model/npu_golden/*.py`, `model/tests/test_*.py` and `model/vectors/manifest.toml`; golden run record `perf/runs/RUN-05fb406876.json`.

## Assumptions

- [A1] 64 vectors per function (the generator's default) are enough for regression when the first vectors cover the production sizes; the bounds of the first draft's operators were set from 20,000 random inputs per function (2,000 for the convolutions, 300 for the pilot layer) as recorded in SMARTCAMERASOC-AP-NUMERICS; the new rounded operators use the same 0.51 LSB bound, half an LSB plus the multiplier encoding error.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | Golden model v1 for CAND-02 and the WL-14 pilot: 11 vector functions (engine version 1 run, since deleted) |
| 0.2 | 2026-12-17 | ml-numerics-engineer | Template version 4 migration and review round 2: UINT16 softmax with row-length guards and row-sum checks, UINT16 x INT8 attention-value product, UINT8 first layer, element-wise add and multiply, upsample, concat, global average pooling; vectors at the production sizes with stated reductions; 20 vector functions, golden run RUN-b4fe6750a1 |
| 0.3 | 2026-12-17 | ml-numerics-engineer | Golden-run citations moved to the re-recorded golden run RUN-05fb406876 (replaces RUN-b4fe6750a1 after a ruff format and lint clean-up of `model/` with no behaviour change; identical test counts and results); no other change |
