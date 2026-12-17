# Golden model: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-GOLDEN | 0.2 | Draft | 2026-12-17 | ml-numerics-engineer |

**Product:** edge-llm-m2 M.2 LLM and vision accelerator: the production NPU (CAND-02 at DP-02, ADR-0005) and its Sky130 pilot tile
**Code:** `model/npu_golden/` (package), `model/tests/` (tests), `model/vectors/` (vectors and `manifest.toml`)

## 1. Purpose

The golden model is the bit-exact reference of the NPU datapath. RTL simulation, gate-level simulation and pilot silicon must reproduce its outputs bit for bit on the vectors in `model/vectors/` (REQ-PERF-014, REQ-NUM-001, REQ-NUM-002, REQ-NUM-008); the float references inside the package only measure how far the integer datapath is from real arithmetic. The formats and error bounds it implements are those of `EDGELLMM2-AP-NUMERICS`. The package and its vectors are the artefacts REQ-SW-006 asks to publish under an open-source licence.

## 2. Package and API

`npu_golden.__template_version__` is 4 [S2]: the package matches the plugin's golden-model template version 4 (UINT16 softmax with row sums, production-size vectors `LONG_ROWS`, `LONG_K`, `ROPE_DIMS`, stated reductions) plus this project's own operators.

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM (INT8) | INT8 matrices | INT32 matrix |
| `npu_golden.gemm.gemm_w4a8` | GEMM (W4A8) | INT8 activations, packed INT4 weights | INT32 matrix |
| `npu_golden.gemm.gemm_w4a8_grouped` | GEMM (W4A8 group 32) | INT8 activations, packed INT4 weights, UINT8 scale per group of 32 and column | INT32 matrix |
| `npu_golden.gemm.gemm_pv_u16` | GEMM (probability x value) | UINT16 probabilities, INT8 values | INT32 matrix (accumulator checked on the row sums) |
| `npu_golden.gemm.gemm_w4a8_pilot` | GEMM (pilot W4A8 24-bit) | INT8 activations, packed INT4 weights | INT24 matrix (refuses a reduction that needs more) |
| `npu_golden.gemm.encode_group_scales` | group-scale encoding | float group scales of one column | UINT8 codes and the column scale |
| `npu_golden.conv.conv2d_i8` | CONV | INT8 map `[C][H][W]`, INT8 kernels, stride, padding, groups | INT32 map |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.softmax.softmax_i8_u16_cum` | softmax | INT8 logits, fractional bits, lanes | UINT16 probabilities, per-lane cumulative rounding |
| `npu_golden.softmax.softmax_causal_u16` | softmax (causal mask) | rows of INT8 scores, fractional bits, offset | UINT16 probability rows, masked keys 0 |
| `npu_golden.norm.rmsnorm_i8` | RMSNorm | INT8 vector, INT8 gains | INT8 vector |
| `npu_golden.norm.layernorm_i8` | LayerNorm | INT8 vector, INT8 gains and biases | INT8 vector |
| `npu_golden.activation.silu_i8` | SiLU | INT8 vector | INT8 vector |
| `npu_golden.activation.gelu_i8` | GELU | INT8 vector | INT8 vector |
| `npu_golden.eltwise.swiglu_i8` | SwiGLU gate | INT8 gate and up vectors, multiplier, shift | INT8 vector |
| `npu_golden.eltwise.ewadd_i8` | EWADD | two INT8 vectors, two UINT16 multipliers | INT8 vector |
| `npu_golden.pool.maxpool2d_i8` | max pool | INT8 map, kernel, stride, padding | INT8 map |
| `npu_golden.pool.avgpool2d_i8` | average pool | INT8 map, kernel, stride, padding | INT8 map |
| `npu_golden.rope.rope_i8` | RoPE | INT8 head vector, position, table | INT8 head vector |
| `npu_golden.softmax.softmax_i8`, `softmax_i8_u16` | template references | INT8 logits | UINT8 (rows up to 127) and per-element-rounded UINT16 probabilities; no command computes them |

Project changes to the plugin template, each test first: `gemm_w4a8_grouped`, `gemm_grouped_ref`, `required_group_acc_bits`, `gemm_w4a8_pilot`, `gemm_pv_u16`, `split_u16` and `encode_group_scales` in `gemm`; `softmax_i8_u16_cum`, `softmax_causal_u16` and their references in `softmax`; the new modules `conv`, `eltwise` and `pool`; their unit tests (`tests/test_conv.py`, `test_eltwise.py`, `test_pool.py` and additions to `test_gemm.py` and `test_softmax.py`), Hypothesis properties and vector cases; RoPE vectors at the Llama 3.2 geometry (heads 128 and 64, base 500000, 4096 positions) [S1]. The template's `WriteTest` was adapted to accept the `reduction` key the convolution case writes.

## 3. How to run

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY="${TMPDIR:-/tmp}/npu-golden-hypothesis" python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

Run from the project root, never from inside `model/`. `HYPOTHESIS_STORAGE_DIRECTORY` keeps Hypothesis's files out of the project (the previous revision's command omitted it and left a `.hypothesis/` folder in the project root). The package needs Python 3.11 or newer and nothing else; the property tests also need Hypothesis and are skipped without it [A1].

## 4. Vectors

Each `model/vectors/<function>.jsonl` holds 64 vectors (seed 2026), one JSON object per line, `{"in": {...}, "out": ...}`, with integer inputs and outputs exactly as the RTL sees them (packed INT4 weights as a hex string, group scales as integers) [A2]. The first vectors of each function are at production size (`perf/model.toml`): softmax rows of 4,096 and 4,034 keys (flat and random), 3,072, 2,048 and 1,152; GEMM reductions of 8,192 and 3,072, with the group-scaled worst case at 8,192; the probability-value product over 4,096 and 4,034 keys; a 3 x 3 x 512 convolution (4,608 terms) and a depthwise one; norms of 4,096 to 1,152 elements; an 8,192-wide SwiGLU gate and a 3,072-wide residual add; RoPE heads of 128 and 64; the vision pooling windows. `manifest.toml` lists per function the operator, the dotted name, the file, its SHA-256, the vector count, the worst error measured against the float reference, the bound and the metric, and for the softmax functions the worst row-sum error and its tolerance, and for the convolution its longest reduction. Regenerating with the same seed writes byte-identical files.

## 5. Golden run

**Golden run:** RUN-6803e23f42. The run passed 153 tests with none failed, errored or skipped, checked 21 vector files against their manifest hashes, and found every function within its bound and every softmax within its row-sum tolerance (RUN-6803e23f42): every GEMM, the convolution and max pooling exact; requantize 0.461 LSB against 0.51; softmax and the causal mask 1.526e-5 against 2.0e-5 with row sums within 0.000488 and 0.0000458 of one against 0.000992; RMSNorm 0.4998 LSB, LayerNorm 0.5 LSB, GELU 0.4968 LSB, SiLU 0.499 LSB, the SwiGLU gate 0.5 LSB, EWADD 0.5012 LSB and average pooling 0.5 LSB against 0.51; RoPE 0.5022 LSB against 0.52; the group-scale encoding 0.02999 relative against 0.032. The run's largest dimensions reach every production size `perf/model.toml` implies (softmax 4,096 against 4,034; GEMM 8,192; norm 4,096 against 3,072; RoPE 128; convolution reduction 4,608), and it reported no coverage warning (RUN-6803e23f42).

## 6. Changes after G3

G3 freezes `model/**` and this document. A change to a golden function after G3 needs an ECO the user approves, a new golden run, and an update of this section and of `EDGELLMM2-AP-NUMERICS` under the same ECO.

## Sources

- [S1] Meta, llama-stack v0.1.9 `sku_list.py` (Llama 3.2 3B and 1B: width 3072 and 2048, 24 and 32 heads, rope_theta 500000), source pack `llama-stack-sku-list`, https://raw.githubusercontent.com/meta-llama/llama-stack/v0.1.9/llama_stack/models/llama/sku_list.py, retrieved 2026-12-16.
- [S2] Project file `model/npu_golden/__init__.py`: `__template_version__ = 4`, `__version__ = "2.0.0"`.

## Assumptions

- [A1] The project's continuous integration runs the golden model's tests with Python 3.11 or newer; Hypothesis is a development dependency.
- [A2] 64 vectors per function (the generator's default) are enough for G3; S6 raises the count for the RTL benches without changing the seed.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First golden model from the plugin template, with the group-scaled and pilot GEMMs (engine version 1 golden run, superseded) |
| 0.2 | 2026-12-17 | ml-numerics-engineer | Template version 4; golden functions for the SOFTMAX command (UINT16, cumulative rounding), the causal mask, the probability-value product, CONV, EWADD, the SwiGLU gate, max and average pooling and the group-scale encoding; vectors at production sizes with row sums and reductions; golden run RUN-6803e23f42 |
