# Golden model: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-GOLDEN | 0.1 | Draft | 2026-12-16 | ml-numerics-engineer |

**Product:** edge-llm-m2 M.2 LLM and vision accelerator: the production NPU (CAND-02 at DP-02, ADR-0005) and its Sky130 pilot tile
**Code:** `model/npu_golden/` (package), `model/tests/` (tests), `model/vectors/` (vectors and `manifest.toml`)

## 1. Purpose

The golden model is the bit-exact reference of the NPU datapath. RTL simulation, gate-level simulation and pilot silicon must reproduce its outputs bit for bit on the vectors in `model/vectors/` (REQ-PERF-014, REQ-NUM-001, REQ-NUM-002, REQ-NUM-008); the float references inside the package only measure how far the integer datapath is from real arithmetic. The formats and error bounds it implements are those of `EDGELLMM2-AP-NUMERICS`. The package and its vectors are the artefacts REQ-SW-006 asks to publish under an open-source licence.

## 2. Package and API

| Function | Operator | Inputs | Output |
| --- | --- | --- | --- |
| `npu_golden.gemm.gemm_i8` | GEMM (INT8) | INT8 matrices | INT32 matrix |
| `npu_golden.gemm.gemm_w4a8` | GEMM (W4A8) | INT8 activations, packed INT4 weights | INT32 matrix |
| `npu_golden.gemm.gemm_w4a8_grouped` | GEMM (W4A8, group 32) | INT8 activations, packed INT4 weights, UINT8 scale per group of 32 and column | INT32 matrix |
| `npu_golden.gemm.gemm_w4a8_pilot` | GEMM (pilot W4A8, 24-bit) | INT8 activations, packed INT4 weights | INT24 matrix (refuses a reduction that needs more) |
| `npu_golden.gemm.required_group_acc_bits` | sizing helper | K, group, scale width | accumulator bits |
| `npu_golden.quant.requantize` | requantize | INT32 accumulator, multiplier, shift | INT8 |
| `npu_golden.softmax.softmax_i8` | softmax | INT8 logits | UINT8 probabilities in 1/256 |
| `npu_golden.norm.rmsnorm_i8` | RMSNorm | INT8 vector, INT8 gains | INT8 vector |
| `npu_golden.norm.layernorm_i8` | LayerNorm | INT8 vector, INT8 gains and biases | INT8 vector |
| `npu_golden.activation.silu_i8` | SiLU | INT8 vector | INT8 vector |
| `npu_golden.activation.gelu_i8` | GELU | INT8 vector | INT8 vector |
| `npu_golden.rope.rope_i8` | RoPE | INT8 head vector, position, table | INT8 head vector |

Project changes to the plugin template, each test first: `gemm_w4a8_grouped`, `gemm_grouped_ref` and `required_group_acc_bits` (REQ-NUM-002), `gemm_w4a8_pilot` (REQ-NUM-008), their unit tests and Hypothesis properties, two vector cases, and RoPE vectors at the Llama 3.2 3B geometry (head 128, base 500000, 4096 positions) [S1].

## 3. How to run

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
```

Run from the project root, never from inside `model/`. The package needs Python 3.11 or newer and nothing else; the property tests also need Hypothesis and are skipped without it [A1].

## 4. Vectors

Each `model/vectors/<function>.jsonl` holds 64 vectors (seed 2026), one JSON object per line, `{"in": {...}, "out": ...}`, with integer inputs and outputs exactly as the RTL sees them (packed INT4 weights as a hex string, group scales as integers) [A2]. `manifest.toml` lists per function the operator, the dotted name, the file, its SHA-256, the vector count, the worst error measured against the float reference, the bound and the metric. Regenerating with the same seed writes byte-identical files.

## 5. Golden run

**Golden run:** RUN-20539b90a6. The run passed 86 tests with none failed, errored or skipped, checked eleven vector files against their manifest hashes, and found every function within its bound: all four GEMMs exact, requantize 0.461 LSB against 0.51, softmax 0.003906 against 0.0045, RMSNorm 0.5 LSB, LayerNorm 0.5 LSB, GELU 0.4968 LSB and SiLU 0.499 LSB against 0.51, RoPE 0.502 LSB against 0.52 (RUN-20539b90a6).

## 6. Changes after G3

G3 freezes `model/**` and this document. A change to a golden function after G3 needs an ECO the user approves, a new golden run, and an update of this section and of `EDGELLMM2-AP-NUMERICS` under the same ECO.

## Sources

- [S1] Meta, llama-stack v0.1.9 `sku_list.py` (Llama 3.2 3B: width 3072, 24 heads, rope_theta 500000), source pack `llama-stack-sku-list`, https://raw.githubusercontent.com/meta-llama/llama-stack/v0.1.9/llama_stack/models/llama/sku_list.py, retrieved 2026-12-16.

## Assumptions

- [A1] The project's continuous integration runs the golden model's tests with Python 3.11 or newer; Hypothesis is a development dependency.
- [A2] 64 vectors per function (the generator's default) are enough for G3; S6 raises the count for the RTL benches without changing the seed.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | ml-numerics-engineer | First golden model from the plugin template, with the group-scaled and pilot GEMMs; golden run RUN-20539b90a6 |
