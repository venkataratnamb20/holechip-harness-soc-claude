# Golden model: AVS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-GOLDEN-MODEL | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

**Product:** AVS-1 automotive front-camera vision SoC
**Code:** `model/npu_golden/` (package), `model/tests/` (tests), `model/vectors/` (vectors and `manifest.toml`)

## 1. Purpose

The golden model is the bit-exact reference of the AVS-1 CNN datapath and of the pilot tile (REQ-SW-004). RTL simulation, gate-level simulation and silicon must reproduce its outputs bit for bit on the vectors in `model/vectors/`; the float references inside the package only measure how far the integer datapath is from real arithmetic. The formats and error bounds it implements are those of ADASVISIONSOC-AP-NUMERICS. It was created from the plugin's golden-model template; the transformer-only operators (softmax, norms, GELU, RoPE, INT4 weights) were removed and the vision operators added test first.

## 2. Package and API

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM (fully connected layers) | INT8 matrices | INT32 matrix |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.conv.conv2d_i8` | convolution | INT8 H x W x C tensor, INT8 KH x KW x C x K kernel, INT32 bias, stride, padding | INT32 OH x OW x K |
| `npu_golden.conv.pilot_layer_i8` | WL-12 pilot layer | 16 x 16 x 3 INT8 tile, 3 x 3 x 3 x 8 kernel, bias, multiplier, shift | 14 x 14 x 8 INT8 after ReLU |
| `npu_golden.conv.maxpool2d_i8` | max pool | INT8 tensor | INT8 tensor |
| `npu_golden.activation.relu_i8` | ReLU | INT8 vector | INT8 vector |
| `npu_golden.activation.silu_i8` | SiLU | INT8 vector | INT8 vector |
| `npu_golden.activation.sigmoid_u8` | sigmoid | INT8 vector | UINT8 probabilities in 1/256 |
| `npu_golden.secded.encode`, `npu_golden.secded.decode` | SECDED (72,64) | 64-bit word; 72-bit codeword | codeword; data and status (0 clean, 1 corrected, 2 uncorrectable) |

The convolution checks its accumulator width at design time (`required_conv_acc_bits`) and raises an overflow error instead of wrapping; the SECDED column order is the hardware contract for the pilot buffers (WL-13) and the production SRAM.

## 3. How to run

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

Run the tests from the project root, never from inside `model/`: test caches written under `model/` would sit under a path that G3 freezes. The package needs Python 3.11 or newer and nothing else; the property tests need Hypothesis and are skipped without it [A1].

## 4. Vectors

Each `model/vectors/<function>.jsonl` file holds one JSON object per line, `{"in": {...}, "out": ...}`, with integer inputs and outputs exactly as the RTL sees them; `manifest.toml` lists, per function, the operator, the dotted function name, the file, its SHA-256, the vector count, the worst error measured against the float reference, the promised bound and the metric. The generator is seeded per function (seed 2026, 64 vectors each [S2]), so regenerating writes byte-identical files; this was checked by generating twice and comparing the hashes. The SiLU, sigmoid and ReLU files start with a vector covering all 256 INT8 inputs [S2].

## 5. Golden run

**Golden run:** RUN-2908d1ec79. All 74 tests passed under pytest (none failed, errored or skipped), every vector file matches its manifest hash, and every function's measured error is within its bound; the per-function figures are in that run record and in `model/vectors/manifest.toml`.

## 6. Changes after G3

G3 freezes `model/**` and this document. A change to a golden function after G3 needs an ECO the user approves, a new golden run, and an update of this section and of ADASVISIONSOC-AP-NUMERICS under the same ECO.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS): REQ-SW-004 (bit-exact golden model of the CNN datapath), REQ-NUM-005 (pilot numerics), REQ-SAF-018 (pilot ECC).
- [S2] Project file `model/npu_golden/vectors.py`: DEFAULT_SEED 2026, DEFAULT_COUNT 64, the exhaustive first vector of the table cases.

## Assumptions

- [A1] The project's continuous integration runs the golden model's tests with Python 3.11 or newer and Hypothesis installed, so the property tests run there too [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First version: template adapted to the vision datapath (convolution, pilot layer, max pool, ReLU, SiLU, sigmoid, SECDED); golden run cited |
