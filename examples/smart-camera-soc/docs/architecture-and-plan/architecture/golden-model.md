# Golden model: SCS-1 NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-GOLDEN-MODEL | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

**Package:** `model/npu_golden` (version 1.0.0 [S1]), tests in `model/tests/`, vectors in `model/vectors/`
**Numerics:** SMARTCAMERASOC-AP-NUMERICS

## 1. Purpose

The golden model is the bit-exact reference of the SCS-1 NPU datapath (REQ-SW-005): the pilot slice's RTL, gate-level simulation and silicon (REQ-NUM-501) and the production NPU RTL must reproduce its outputs bit for bit on the vectors in `model/vectors/`. The float references inside the package only measure how far the integer datapath is from real arithmetic. It started from the plugin's `python-golden-model` template; the transformer-only operators (RMSNorm, LayerNorm, RoPE, GELU) and the INT4 weight path (excluded by ADR-0004) were removed, and the convolution, pooling, INT16-activation, hardswish and sigmoid operators of the camera workloads were added test first.

## 2. Package and API

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM (C2PSA attention products) | INT8 matrices | INT32 matrix |
| `npu_golden.conv.conv2d_i8` | conv2d | INT8 HWC tensor, INT8 KRSC weights, stride, padding | INT32 HWC accumulators |
| `npu_golden.conv.conv2d_a16w8` | conv2d INT16 | INT16 HWC tensor, INT8 KRSC weights | exact accumulators (40-bit combine) |
| `npu_golden.conv.depthwise_conv2d_i8` | depthwise conv2d | INT8 HWC tensor, INT8 CRS weights | INT32 HWC accumulators |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.conv.requantize_per_channel` | per-channel requantisation (used by the layer) | HWC accumulators, one multiplier and shift per channel, ReLU flag | INT8 HWC tensor |
| `npu_golden.conv.conv_layer_i8` | conv layer (pilot WL-14) | INT8 tensor, weights, per-channel factors; 24-bit accumulators | INT8 HWC tensor |
| `npu_golden.conv.maxpool2d_i8` | max pool | INT8 HWC tensor, window, stride, padding | INT8 HWC tensor |
| `npu_golden.softmax.softmax_i8` | softmax | INT8 logits | UINT8 probabilities in 1/256 |
| `npu_golden.activation.silu_i8` | SiLU | INT8 vector | INT8 vector |
| `npu_golden.activation.hardswish_i8` | hardswish | INT8 vector | INT8 vector |
| `npu_golden.activation.sigmoid_i8` | sigmoid | INT8 vector | INT8 vector (7 fractional bits) |

Every accumulating function checks the accumulator width before any arithmetic and raises `OverflowError` rather than wrapping (`npu_golden.conv.required_conv_acc_bits`).

## 3. How to run

From the project root, never with `model/` as the working directory, so no caches land under a path G3 freezes:

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

The property tests in `model/tests/test_properties.py` need Hypothesis and are skipped without it.

## 4. Vectors

`python3 -m npu_golden.vectors` writes one JSON-lines file per function (64 vectors each, seed 2026) and `model/vectors/manifest.toml` with each file's SHA-256, its measured worst error and its bound. Vector 0 of each table activation covers all 256 INT8 inputs; vector 0 of `conv_layer_i8` is the full WL-14 pilot shape (16 x 16 x 8 in, 16 kernels of 3 x 3 x 8, 16 x 16 x 16 out) with 24-bit accumulators, the vector the pilot's bring-up replays over SPI. Never edit a vector file or the manifest by hand: regenerate them.

## 5. Golden run

RUN-deff6df7e2 (`npu-perf golden`): 78 tests passed, none failed, errored or skipped; every vector file matches its manifest hash; every measured error is within its bound (GEMM, conv2d, conv2d INT16, depthwise conv2d and max pool exact; requantisation 0.461 LSB, the pilot layer 0.4999 LSB, SiLU 0.499 LSB, hardswish 0.4948 LSB and sigmoid 0.4985 LSB against 0.51; softmax 0.00390625 against 0.0045).

## 6. Changes after G3

After G3, `model/**` changes only under an ECO the user approves: write the test first, change the function, regenerate the vectors, rerun `npu-perf golden`, and replace the run ID under Golden run (the old run becomes stale and fails `golden_model_verified`).

## Sources

- [S1] Project files `model/npu_golden/*.py`, `model/tests/test_*.py` and `model/vectors/manifest.toml`; golden run record `perf/runs/RUN-deff6df7e2.json`.

## Assumptions

- [A1] 64 vectors per function (the generator's default) are enough for regression; the bounds were set from 20,000 random inputs per function (2,000 for the convolutions, 300 for the pilot layer) as recorded in SMARTCAMERASOC-AP-NUMERICS.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | Golden model v1 for CAND-02 and the WL-14 pilot: 11 vector functions, RUN-deff6df7e2 |
