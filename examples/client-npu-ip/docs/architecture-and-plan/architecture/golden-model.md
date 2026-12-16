# Golden model: CN-4K

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-GOLDEN-MODEL | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

**Product:** CN-4K licensable client NPU IP core and its 4x2 Sky130 pilot tile (ADR-0001)
**Code:** `model/npu_golden/` (package), `model/tests/` (tests), `model/vectors/` (vectors and `manifest.toml`)

## 1. Purpose

The golden model is the bit-exact reference of the CN-4K datapath (CAND-01, ADR-0005) and of its pilot slice. RTL simulation, gate-level simulation, the FPGA prototype and the pilot silicon must reproduce its outputs bit for bit on the vectors in `model/vectors/` (REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-SW-007); the float references inside the package only measure how far the integer datapath is from real arithmetic. The formats and error bounds it implements are those of CLIENTNPUIP-AP-NUMERICS. The package is the plugin's template, extended for this project with the W4A16 product.

## 2. Package and API

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM | INT8 matrices | INT32 matrix (any width given; the pilot uses 24 bits) |
| `npu_golden.gemm.gemm_w4a8` | GEMM | INT8 activations, packed INT4 weights | INT32 matrix |
| `npu_golden.gemm.gemm_w4a16` | GEMM | INT16 activations, packed INT4 weights | INT32 matrix; refuses a K beyond the accumulator |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.softmax.softmax_i8` | softmax | INT8 logits | UINT8 probabilities in 1/256 |
| `npu_golden.norm.rmsnorm_i8` | RMSNorm | INT8 vector, INT8 gains | INT8 vector |
| `npu_golden.norm.layernorm_i8` | LayerNorm | INT8 vector, INT8 gains and biases | INT8 vector |
| `npu_golden.activation.gelu_i8` | GELU | INT8 vector | INT8 vector |
| `npu_golden.activation.silu_i8` | SiLU | INT8 vector | INT8 vector |
| `npu_golden.rope.rope_i8` | RoPE | INT8 head vector, position, table | INT8 head vector |

`gemm_w4a16` was added test first for REQ-NUM-003: its tests pin the hand product, the INT32 limit (K up to 4096 [A2]), the refusal of K = 8192 and the INT16 range, and its vector case is `gemm_w4a16` in `npu_golden.vectors.CASES`.

## 3. How to run

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

Run the tests from the project root, never from inside `model/`: test caches written under `model/` would sit under a path that G3 freezes. The package needs Python 3.11 or newer and nothing else [A1].

## 4. Vectors

Each `model/vectors/<function>.jsonl` file holds one JSON object per line, `{"in": {...}, "out": ...}`, with integer inputs and outputs exactly as the RTL sees them (packed INT4 weights as a hex string). `manifest.toml` lists, per function, the operator, the dotted function name, the file, its SHA-256, the vector count, the worst error measured against the float reference, the promised bound and the metric. The generator is seeded (seed 2026, 64 vectors per function [A3]), so regenerating with the same seed writes byte-identical files; the published pilot vectors of REQ-SW-007 are these files.

## 5. Golden run

**Golden run:** RUN-d58b7305ca. All tests passed under pytest and every function's measured error is within its bound (RUN-d58b7305ca): the three GEMM products are exact, requantisation, RMSNorm, LayerNorm, GELU and SiLU stay within half an output LSB, RoPE within 0.503 LSB and softmax within 0.00390625 in probability, one 8-bit LSB (RUN-d58b7305ca); the per-function figures are in that run record and in `model/vectors/manifest.toml`.

## 6. Changes after G3

G3 freezes `model/**` and this document. A change to a golden function after G3 needs an ECO the user approves, a new golden run, and an update of this section and of CLIENTNPUIP-AP-NUMERICS under the same ECO.

## Sources

- [S1] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877 (integer GEMM and fixed-point requantisation).

## Assumptions

- [A1] The project's CI runs the golden model's tests with Python 3.11 or newer; the package itself needs only the standard library [S1].
- [A2] `required_acc_bits(4096, 16, 4)` is 32 and `required_acc_bits(8192, 16, 4)` is 33, from the package's own function and pinned in its tests.
- [A3] 64 vectors per function at seed 2026 are the template generator's defaults, kept for the first golden run.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First draft: template package plus `gemm_w4a16`; golden run RUN-d58b7305ca |
