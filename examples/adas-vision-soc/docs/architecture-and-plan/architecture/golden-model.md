# Golden model: AVS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-GOLDEN-MODEL | 0.3 | Draft | 2026-12-17 | ml-numerics-engineer |

**Product:** AVS-1 automotive front-camera vision SoC
**Code:** `model/npu_golden/` (package), `model/tests/` (tests), `model/vectors/` (vectors and `manifest.toml`)

## 1. Purpose

The golden model is the bit-exact reference of the AVS-1 CNN datapath and of the pilot tile (REQ-SW-004). RTL simulation, gate-level simulation and silicon must reproduce its outputs bit for bit on the vectors in `model/vectors/`; the float references inside the package only measure how far the integer datapath is from real arithmetic. The formats and error bounds it implements are those of ADASVISIONSOC-AP-NUMERICS. It was created from the plugin's golden-model template; the transformer-only operators (softmax, norms, GELU, RoPE, INT4 weights) were removed and the vision operators added test first. The package is at template version 4 (`__template_version__ = 4`): production-size vectors and stated convolution reductions.

## 2. Package and API

Every data-transforming descriptor of ADASVISIONSOC-AP-ISA has a function here.

| Function | Operator | Descriptor | Inputs | Output |
| --- | --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM (fully connected layers) | `GEMM` | INT8 matrices | INT32 matrix |
| `npu_golden.gemm.folded_dot_i8` | accumulation in 64-term passes | `CONV`, `GEMM` (accumulator buffer) | INT8 vectors | INT32 sum and running values |
| `npu_golden.quant.requantize` | requantize | `CONV`, `GEMM` write-back | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.conv.conv2d_i8` | convolution | `CONV` | INT8 H x W x C tensor, INT8 KH x KW x C x K kernel, INT32 bias, stride, padding, pad value | INT32 OH x OW x K |
| `npu_golden.conv.pilot_layer_i8` | WL-12 pilot layer | `CONV` (pilot form) | 16 x 16 x 3 INT8 tile, 3 x 3 x 3 x 8 kernel, bias, multiplier, shift | 14 x 14 x 8 INT8 after ReLU |
| `npu_golden.conv.maxpool2d_i8` | max pool | `POOL` (max) | INT8 tensor, window, stride, padding | INT8 tensor |
| `npu_golden.conv.avgpool2d_i8` | average pool | `POOL` (average) | INT8 tensor, window, stride, multiplier, shift | INT8 tensor |
| `npu_golden.elementwise.add_i8` | residual add | `ADD` | two INT8 vectors, two 16-bit multipliers, shift | INT8 vector |
| `npu_golden.elementwise.concat_i8` | concatenation | `CONCAT` | two INT8 tensors, two multipliers and shifts | INT8 tensor |
| `npu_golden.elementwise.argmax_i8` | arg-max | `ARGMAX` | INT8 rows | one index per row |
| `npu_golden.elementwise.resize_nearest_i8` | nearest upsample | `RESIZE` | INT8 tensor, factor | INT8 tensor |
| `npu_golden.elementwise.space_to_depth`, `focus_kernel` | Focus-stem mapping | compiler (runs as `CONV`) | tensor; 3 x 3 x 4C x K kernel | rearranged tensor; 6 x 6 x C x K kernel |
| `npu_golden.activation.relu_i8` | ReLU | `CONV`, `GEMM` write-back | INT8 vector | INT8 vector |
| `npu_golden.activation.silu_i8` | SiLU | `CONV` write-back, `ACT.LUT` | INT8 vector | INT8 vector |
| `npu_golden.activation.sigmoid_u8` | sigmoid | `CONV` write-back, `ACT.LUT` | INT8 vector | UINT8 probabilities in 1/256 |
| `npu_golden.secded.encode`, `npu_golden.secded.decode` | SECDED (72,64) | SRAM, accumulator and pilot buffers | 64-bit word; 72-bit codeword | codeword; data and status (0 clean, 1 corrected, 2 uncorrectable) |

The convolution checks its accumulator width at design time (`required_conv_acc_bits`) and raises an overflow error instead of wrapping; `folded_dot_i8` shows every pass of a 4,608-term reduction inside INT32. The SECDED column order is the hardware contract for the pilot buffers (WL-13) and the production SRAM.

## 3. How to run

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY="${TMPDIR:-/tmp}/npu-golden-hypothesis" python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

Run the tests from the project root or a temporary folder, never from inside `model/`: test caches written under `model/` would sit under a path that G3 freezes. The package needs Python 3.11 or newer and nothing else; the property tests need Hypothesis and are skipped without it [A1].

## 4. Vectors

Each `model/vectors/<function>.jsonl` file holds one JSON object per line, `{"in": {...}, "out": ...}`, with integer inputs and outputs exactly as the RTL sees them; `manifest.toml` lists, per function, the operator, the dotted function name, the file, its SHA-256, the vector count, the worst error measured against the float reference, the promised bound, the metric and, for the two convolutions, the longest reduction their vectors compute. The generator is seeded per function (seed 2026, 64 vectors each [S2]), so regenerating writes byte-identical files.

The first vectors of each function use the production shapes [S2] [S3]:

- GEMM: reductions of 2,048 and 1,800 (the lane head's two layers, ResNet-50's classifier), the first with every operand -128 [S2].
- Convolution: 3 x 3 x 512 = 4,608 terms with every operand -128 (the INT32 worst case, 75,497,472 before the bias), 3 x 3 x 256, 1 x 1 x 2048, the Focus stem as a 6 x 6 / 2 / 2 convolution and ResNet's 7 x 7 / 2 / 3 stem; the random vectors pad with 0 or with the zero point -128 [S2].
- Max pool: ResNet's 3 x 3 / 2 / 1, YOLOX's SPP windows 5, 9 and 13 at stride 1 on 20 x 20 maps, and 2 x 2 / 2 [S2].
- Average pool: ResNet50-v1.5's global 7 x 7 window. Arg-max: the lane head's 72 rows of 201 cells and the 43 sign classes. Upsample: YOLOX's 2x step on a 20 x 20 map [S2].
- SiLU, sigmoid and ReLU start with a vector covering all 256 INT8 inputs; the residual add with every pair of INT8 extremes [S2].

`npu-perf golden` records each function's largest list (`max_dim`) and stated reduction against the production sizes of `perf/model.toml`: convolution 4,608 and GEMM 2,048 are reached (RUN-48f4732fb8).

## 5. Golden run

**Golden run:** RUN-48f4732fb8. All 115 tests passed under pytest (none failed, errored or skipped), every vector file matches its manifest hash, every function's measured error is within its bound, and the run reports no coverage warning; the per-function figures are in that run record and in `model/vectors/manifest.toml`.

## 6. Changes after G3

G3 freezes `model/**` and this document. A change to a golden function after G3 needs an ECO the user approves, a new golden run, and an update of this section and of ADASVISIONSOC-AP-NUMERICS under the same ECO.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-SW-004 (bit-exact golden model of the CNN datapath), REQ-NUM-005 (pilot numerics), REQ-SAF-018 (pilot ECC).
- [S2] Project file `model/npu_golden/vectors.py`: DEFAULT_SEED 2026, DEFAULT_COUNT 64, LONG_K, CONV_SHAPES, POOL_SHAPES and ARGMAX_SHAPES.
- [S3] Project files `perf/model.toml` (production reductions `dims`) and `perf/mapping/ws_mapping.py` (layer tables), and their run RUN-2c9dfdb0d9.

## Assumptions

- [A1] The project's continuous integration runs the golden model's tests with Python 3.11 or newer and Hypothesis installed, so the property tests run there too [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First version: template adapted to the vision datapath (convolution, pilot layer, max pool, ReLU, SiLU, sigmoid, SECDED); golden run cited |
| 0.2 | 2026-12-17 | ml-numerics-engineer | Template version 4: stated reductions, production-size first vectors (convolution 4,608, GEMM 2,048); new functions for every data-transforming descriptor (average pool, residual add, concatenation, arg-max, upsample), padded max pool, pad value, fold-by-fold accumulation, Focus mapping; golden run RUN-097d778c28 |
| 0.3 | 2026-12-17 | ml-numerics-engineer | Re-recorded RUN-097d778c28 as RUN-48f4732fb8 and RUN-376a8c24c0 as RUN-2c9dfdb0d9 after formatting the golden model and the mapping script; results unchanged |
