# Golden model: CN-4K

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-GOLDEN-MODEL | 0.3 | Draft | 2026-12-17 | ml-numerics-engineer |

**Product:** CN-4K licensable client NPU IP core and its 4x2 Sky130 pilot tile (ADR-0001)
**Code:** `model/npu_golden/` (package, golden template version 4, RUN-9e3b4cdf33), `model/tests/` (tests), `model/vectors/` (vectors and `manifest.toml`)

## 1. Purpose

- The golden model is the bit-exact reference of the CN-4K datapath (CAND-01, ADR-0005, ADR-0006) and of its pilot slice (ADR-0001, ADR-0007).
- RTL simulation, gate-level simulation, the FPGA prototype and the pilot silicon must reproduce its outputs bit for bit on the vectors in `model/vectors/` (REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-SW-007).
- The float references inside the package only measure how far the integer datapath is from real arithmetic.
- The formats and error bounds it implements are those of CLIENTNPUIP-AP-NUMERICS; every operator of the ISA's Numerics column has a function here (CLIENTNPUIP-AP-ISA).
- The package is the plugin's golden template at version 4 (production-size vectors, row-sum checks, stated reductions; RUN-9e3b4cdf33), extended for this project with the W4A16, INT16, FP16 and convolution products and with the 16-bit non-GEMM operators.

## 2. Package and API

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM (INT8) | INT8 matrices | INT32 matrix (any width given; the pilot uses 24 bits) |
| `npu_golden.gemm.gemm_w4a8` | GEMM (W4A8) | INT8 activations, packed INT4 weights | INT32 matrix |
| `npu_golden.gemm.gemm_w4a16` | GEMM (W4A16) | INT16 activations, packed INT4 weights | 48-bit sums (the read-out accumulator of ADR-0006) |
| `npu_golden.gemm.gemm_w4a16_grouped` | GEMM (W4A16 g128) | INT16 activations, packed INT4 weights, one 15-bit scale per 128 weights along K | 48-bit sums of the scaled group sums |
| `npu_golden.gemm.gemm_i16` | GEMM (INT16) | INT16 Q and K, or UINT16 probabilities and INT16 V | 48-bit sums, computed as four byte passes on 9 x 9-bit products |
| `npu_golden.gemm.gemm_fp16` | GEMM (FP16) | FP16 matrices (bit patterns) | FP32 sums in the defined order: PE-pair sums, a running sum per 64-deep tile, tiles in K order |
| `npu_golden.conv.conv2d_i8` | conv2d | INT8 input map and kernels, stride and padding | INT32 output map, through the same im2col addressing as the CONV command |
| `npu_golden.conv.depthwise_conv2d_i8` | depthwise conv | INT8 input map and per-channel kernels | INT32 output map |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.quant.requantize_channels` | requantize (per channel) | 48-bit sums, a multiplier and shift per output channel | INT8 or INT16 |
| `npu_golden.softmax.softmax_i8` | softmax | INT8 logits, rows up to 127 | UINT8 probabilities in 1/256 |
| `npu_golden.softmax.softmax_i8_u16` | softmax (long rows) | INT8 logits, rows up to 3072 | UINT16 probabilities in 1/65536 |
| `npu_golden.softmax.softmax_i16_u16` | softmax (INT16 masked) | INT16 logits with 8 fraction bits, a causal valid length | UINT16 probabilities; masked positions are exactly 0 |
| `npu_golden.norm.rmsnorm_i8` | RMSNorm | INT8 vector, INT8 gains | INT8 vector |
| `npu_golden.norm.rmsnorm_i16` | RMSNorm (INT16) | INT16 vector, INT16 gains with 12 fraction bits | INT16 vector with 10 fraction bits |
| `npu_golden.norm.layernorm_i8` | LayerNorm | INT8 vector, INT8 gains and biases | INT8 vector |
| `npu_golden.activation.gelu_i8` | GELU | INT8 vector | INT8 vector |
| `npu_golden.activation.silu_i8` | SiLU | INT8 vector | INT8 vector |
| `npu_golden.activation.silu_i16` | SiLU (INT16) | INT16 vector with 10 fraction bits | INT16 vector, a 513-entry table with linear interpolation |
| `npu_golden.activation.sigmoid_i8` | sigmoid | INT8 vector | INT8 vector |
| `npu_golden.activation.tanh_i8` | tanh | INT8 vector | INT8 vector |
| `npu_golden.rope.rope_i8` | RoPE | INT8 head vector, position, table | INT8 head vector |
| `npu_golden.rope.rope_i16` | RoPE (INT16) | INT16 head vector, position, 32-bit table | INT16 head vector |
| `npu_golden.eltwise.add_requant` | residual add | two INT8 vectors, 16-bit multipliers, shift | INT8 vector |
| `npu_golden.eltwise.mul_requant` | gated multiply | two INT8 vectors, 16-bit multiplier, shift | INT8 vector |
| `npu_golden.pool.maxpool2d_i8` | max pool | INT8 map, window, stride | INT8 map |
| `npu_golden.pool.avgpool2d_i8` | average pool | INT8 map, window, stride | INT8 map, rounded |

- Every function was added test first: `model/tests/` pins hand-computed cases, the range checks, the accumulator limits and property tests against the float references.
- The accumulator limits are pinned in the tests:
  - `grouped_acc_bits(8192, 128)` is 47, inside the 48-bit read-out [A2];
  - `required_acc_bits(8192, 16, 4)` is 33, which is why W4A16 cannot stay in the INT32 tile accumulator across a full K [A2].

## 3. How to run

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

Run the tests from the project root or a temporary directory, never from inside `model/`: test caches written under `model/` would sit under a path that G3 freezes. The package needs Python 3.11 or newer and nothing else [A1].

## 4. Vectors

- **Format.** Each `model/vectors/<function>.jsonl` file holds one JSON object per line, `{"in": {...}, "out": ...}`, with integer inputs and outputs exactly as the RTL sees them (packed INT4 weights as a hex string, FP16 as bit patterns).
- **Manifest.** `manifest.toml` lists, per function:
  - the operator, the dotted function name, the file, its SHA-256 and the vector count;
  - the worst error measured against the float reference, the promised bound and the metric;
  - for probability outputs, the worst row-sum error and its tolerance;
  - for convolutions, the largest reduction length.
- **Determinism.** The generator is seeded per function (seed 2026, 64 vectors per function [A3]), so regenerating writes byte-identical files. The published pilot vectors of REQ-SW-007 are the files of the pilot's functions.
- **Production sizes** (RUN-9e3b4cdf33). The first vectors of each case run at the sizes the workloads of `perf/model.toml` need:

| Case | Production size in the vectors |
| --- | --- |
| GEMM | K up to 8192, the Phi-4-mini FFN |
| INT16 attention products | K up to 1086, the WL-03 context |
| FP16 GEMM | K up to 3072 |
| Long-row and INT16 softmax | rows up to 3072, past the 1086-token context |
| Norms | rows of 3072, the hidden size |
| INT16 SiLU | rows up to 4096 |
| Gated multiply | rows up to 8192, the FFN width |
| RoPE | head dimension 128 |
| Convolution | a reduction of 4608 (3 x 3 x 512, the deepest ResNet-50 layer) |

`npu-perf golden` compares these with `perf/model.toml` and reports no size the vectors miss.

- **Row sums.** The three softmax cases carry a row-sum check (RUN-9e3b4cdf33):
  - the long-row and INT16 cases' worst row sum is 0.015625 from one, against a tolerance of 0.023452758789 (RUN-9e3b4cdf33);
  - the short UINT8 case's is 0.0234375 against 0.251953125 (RUN-9e3b4cdf33).

  A row that lost its probability mass would fail the run.

## 5. Golden run

**Golden run:** RUN-9e3b4cdf33. All 148 tests passed under pytest; the run records golden template version 4 and no problems or warnings. Every function's measured error is within its bound (RUN-9e3b4cdf33):

| Group | Measured error |
| --- | --- |
| Integer GEMM modes (INT8, W4A8, W4A16, W4A16 g128, INT16), both convolutions, max pooling | exact |
| FP16 GEMM | 1.46177e-07 of the absolute dot product, against 0.000252 |
| Requantisation (scalar and per channel), the norms (INT8 and INT16), GELU, SiLU, sigmoid, tanh, INT16 RoPE, residual add, gated multiply and average pooling | within 0.51 of an output LSB |
| INT8 RoPE | 0.502313114844 LSB, against 0.52 |
| INT16 SiLU | 0.751646502113 LSB, against 0.8 |
| UINT8 softmax | 0.00390625 in probability |
| UINT16 softmaxes | 1.5258789e-05, against 1.75e-05 |

The per-function figures are in that run record and in `model/vectors/manifest.toml`.

## 6. Changes after G3

G3 freezes `model/**` and this document. A change to a golden function after G3 needs an ECO the user approves, a new golden run, and an update of this section and of CLIENTNPUIP-AP-NUMERICS under the same ECO.

## Sources

- [S1] B. Jacob et al., "Quantization and training of neural networks for efficient integer-arithmetic-only inference", CVPR 2018, https://arxiv.org/abs/1712.05877 (integer GEMM and fixed-point requantisation).

## Assumptions

- [A1] The project's CI runs the golden model's tests with Python 3.11 or newer; the package itself needs only the standard library [S1].
- [A2] The package's own functions, pinned in its tests:
  - `grouped_acc_bits(8192, 128)` = 47 bits: 64 groups of 128 INT4 × INT16 products, each scaled by a 15-bit group scale, plus a sign bit.
  - `required_acc_bits(8192, 16, 4)` = 33 bits for the unscaled sum.
- [A3] 64 vectors per function at seed 2026 are the template generator's defaults; the first vectors of each case are at production size, the rest at random shorter sizes.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First draft: template package plus `gemm_w4a16`; first golden run |
| 0.2 | 2026-12-17 | ml-numerics-engineer | Rework after the independent review: golden template version 4 with production-size vectors, row-sum checks and stated reductions; 27 golden functions covering every ISA operator (group-scaled W4A16, INT16 attention operands, FP16, convolutions, per-channel requantisation, INT16 softmax with the causal mask, INT16 RMSNorm, SiLU and RoPE, sigmoid, tanh, element-wise and pooling); golden run RUN-4d67b85c11 |
| 0.3 | 2026-12-17 | ml-numerics-engineer | Re-recorded golden run RUN-4d67b85c11 as RUN-9e3b4cdf33 after formatting the golden model (ruff format and docstring fixes, no code change); results unchanged |
