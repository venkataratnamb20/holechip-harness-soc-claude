# Golden model: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-GOLDEN-MODEL | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU
**Code:** `model/npu_golden/` (package), `model/tests/` (tests), `model/vectors/` (vectors and `manifest.toml`)

> Template from the `python-golden-model` skill. Every sentence marked EXAMPLE shows the format only: replace it and delete the marker. Cite exactly one golden run (`RUN-` ID) in section 5: the G3 check `golden_model_verified` reads it. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Purpose

The golden model is the bit-exact reference of the NPU datapath. RTL simulation, gate-level simulation and silicon must reproduce its outputs bit for bit on the vectors in `model/vectors/`; the float references inside the package only measure how far the integer datapath is from real arithmetic. The formats and error bounds it implements are those of `numerics.md`.

## 2. Package and API

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM | INT8 matrices | INT32 matrix |
| `npu_golden.gemm.gemm_w4a8` | GEMM | INT8 activations, packed INT4 weights | INT32 matrix |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.softmax.softmax_i8` | softmax | INT8 logits, rows up to 127 | UINT8 probabilities in 1/256 |
| `npu_golden.softmax.softmax_i8_u16` | softmax (long rows) | INT8 logits, rows up to 32767 | UINT16 probabilities in 1/65536 |
| `npu_golden.norm.rmsnorm_i8` | RMSNorm | INT8 vector, INT8 gains | INT8 vector |
| `npu_golden.norm.layernorm_i8` | LayerNorm | INT8 vector, INT8 gains and biases | INT8 vector |
| `npu_golden.activation.gelu_i8` | GELU | INT8 vector | INT8 vector |
| `npu_golden.activation.silu_i8` | SiLU | INT8 vector | INT8 vector |
| `npu_golden.rope.rope_i8` | RoPE | INT8 head vector, position, table | INT8 head vector |

EXAMPLE: The project adds its own operators here as they are designed, each with a test written first and a vector case.

## 3. How to run

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY="${TMPDIR:-/tmp}/npu-golden-hypothesis" python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

Run the tests from the project root, never from inside `model/`: test caches written under `model/` would sit under a path that G3 freezes. The package needs Python 3.11 or newer and nothing else [A1].

## 4. Vectors

Each `model/vectors/<function>.jsonl` file holds one JSON object per line, `{"in": {...}, "out": ...}`, with integer inputs and outputs exactly as the RTL sees them (packed INT4 weights as a hex string). `manifest.toml` lists, per function, the operator, the dotted function name, the file, its SHA-256, the vector count, the worst error measured against the float reference, the promised bound and the metric. The generator is seeded, so regenerating with the same seed writes byte-identical files. The first vectors of every row-wise function use the production row lengths (`LONG_ROWS` in `npu_golden/vectors.py`, EXAMPLE: 4096, 2048 and 1152), so the vectors cover production sizes and not only short rows; a probability output also records its worst row-sum error against its tolerance (`sum_error`, `sum_tolerance`).

## 5. Golden run

**Golden run:** EXAMPLE: RUN-0123456789. EXAMPLE: All tests passed and every function's measured error is within its bound (RUN-0123456789); the per-function figures are in that run record and in `model/vectors/manifest.toml`.

## 6. Changes after G3

G3 freezes `model/**` and this document. A change to a golden function after G3 needs an ECO the user approves, a new golden run, and an update of this section and of `numerics.md` under the same ECO.

## Sources

- [S1] EXAMPLE: Jacob et al., "Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference", CVPR 2018, https://arxiv.org/abs/1712.05877

## Assumptions

- [A1] EXAMPLE: The project's continuous integration runs the golden model's tests with Python 3.11 or newer; the package itself needs only the standard library [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: ml-numerics-engineer | First draft from the python-golden-model template |
