---
name: test-vector-generation
description: Use when the golden model needs test vectors or its vector manifest, when someone asks for golden vectors, test vectors, stimulus and expected outputs for RTL, gate-level simulation or silicon, error bounds per function, or when model/vectors/ or model/vectors/manifest.toml is created or changed. Adds a seeded vector case per golden function with a bound set from measured worst cases, regenerates model/vectors with python -m npu_golden.vectors, and checks the result with npu-perf golden. Used from S4 to S7 and replayed at S9 and S14.
argument-hint: "[function to add or regenerate]"
paths:
  - model/vectors/manifest.toml
---

# Test-vector generation

## Purpose

Freeze the golden model's behaviour into files every later stage can replay: one JSON-lines file per golden function with integer inputs and expected outputs, and a manifest that records each file's SHA-256, the worst error measured against the float reference and the bound the function promises. The S7 testbenches (cocotb), S9 gate-level simulation and S14 silicon validation compare against these files bit for bit; G3 checks the manifest through the golden run.

**Other SoCs:** for a non-ML SoC, keep the files, the manifest and the seeding; a case's inputs and outputs are whatever the block consumes and produces (for example plaintext, key and ciphertext for an AES core), and exact functions use metric `abs` with bound 0.

## Inputs

- `npu-state show --json`: `pilot` (an FPGA pilot replays the same vectors on the board) and the frozen paths; after G3, `model/**` changes only under an ECO.
- The golden package `model/npu_golden/` and its generator `model/npu_golden/vectors.py` (from the python-golden-model skill's template): the `CASES` tuple, one `Case(name, op, function, metric, bound, build)` per function (a probability output adds `row_sum` and `sum_tolerance`), and the production sizes: `LONG_ROWS` (row lengths), `LONG_K` (GEMM reduction lengths) and `ROPE_DIMS` (RoPE head dimensions).
- `perf/model.toml` (transformer-workload-analysis skill): the production sizes the vectors must reach, the longest context `seq_in + seq_out`, `hidden`, `ffn` and `head_dim`.
- `docs/architecture-and-plan/architecture/numerics.md`: every Numerics row's Golden function needs a case, and its Max error must be at least the case's bound.
- Manifest format: `${CLAUDE_SKILL_DIR}/templates/manifest-example.toml`.
- Interface contract (plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §5.5.

## Outputs

- `model/vectors/<name>.jsonl`: one canonical JSON object per line, `{"in": {...}, "out": ...}` (sorted keys, no spaces; packed INT4 weights as a hex string), so files are byte-identical for the same seed.
- `model/vectors/manifest.toml`: one `[[vector]]` table per function with `op`, `function`, `file` (project-relative, `model/vectors/<name>.jsonl`), `sha256`, `count`, `max_error`, `bound` and `metric` (`abs`, `rel`, `lsb` or `ulp`), exactly as the contract's §5.5; a function whose output rows are probabilities (softmax) also has `sum_error` (the worst `|sum - 1|` of a row) and `sum_tolerance` (what it promises).

## Procedure

1. **List the functions.** Read the Golden column of `numerics.md`; every dotted name there needs a case in `CASES`, and every case should appear in `numerics.md`. Cross-check with `isa.md`: every operation that transforms data (GEMM, elementwise, pooling, masking, gated multiply, convolution, a crypto or DSP mode) has a Numerics row, so it has a case here.
2. **Write the case test first.** In `model/tests/test_vectors.py`, extend the test that every case meets its bound (or add one for the new case), then add the case. A case's `build(rng, index)` returns `(inputs, output, error)` for one vector: draw inputs from `rng` only (never from `random` directly, so seeding stays per function), call the golden function, and measure the error against the `*_ref` reference in the case's metric. Include the edge inputs the hardware must survive: vector 0 can be exhaustive for an 8-bit input (all 256 values), extremes (`-128`, `127`), equal inputs and saturating outputs. **Include the production sizes:** set `LONG_ROWS` to the longest context and hidden size of `perf/model.toml`, `LONG_K` to its largest reductions (the larger of `hidden` and `ffn`, or an `ops` operator's stated `dims`) and `ROPE_DIMS` to its `head_dim`, and let the first vectors of every row-wise and reduction case (softmax, norms, GEMM, convolution, RoPE, any reduction) use those sizes, one softmax row uniform; short random shapes come after. A convolution's reduction `Cin × kh × kw` spans several input axes, so its case adds `reduction=lambda inputs: …` (that vector's `Cin × kh × kw`, `kh × kw` for a depthwise convolution) and the manifest records the largest as `reduction`; the first vectors reach the production reduction the operator's `dims` state. A probability output gets `row_sum` and `sum_tolerance` (`(n / 2 + 1)` output LSBs at the longest row) so the manifest records the worst row sum.
3. **Measure, then set the bound.** Run the case on many random inputs (for example 20,000 [A1]) and set `bound` to the measured worst case plus headroom; write the measured value and the headroom in the generator's docstring. The bound is a promise to the RTL and to `numerics.md`; never set it below the measurement.
4. **Generate.** From the project root: `PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors` (defaults: 64 vectors per function, seed 2026). Exit 1 names any function whose measured error exceeds its bound, or whose row-sum error exceeds its tolerance; fix the function (a wider output, another method) or justify a new bound in `numerics.md`, then regenerate.
5. **Record and check.** Run `npu-perf golden`: it verifies every file against its manifest hash (and that every line is a JSON object with an `in` value), every `max_error ≤ bound` and every `sum_error ≤ sum_tolerance`, records each function's `max_dim` (the largest list length in its vectors' inputs) and stated `reduction` (refused when larger than the values of the largest input argument), runs the tests and records the golden run that `golden-model.md` cites. Its warnings name a probability output without `sum_error`/`sum_tolerance` and any operator class (softmax rows, GEMM K, convolution reduction, norm rows, RoPE head_dim) whose vectors stop short of `perf/model.toml`: fix them before citing the run. Update the cited `RUN-` ID.
6. **Keep the vectors reproducible.** Never edit a vector file or the manifest by hand: a hand edit breaks the hash check, and the next regeneration silently reverts it. Change the seed only with a revision note in `golden-model.md`.

## Quality checks

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
npu-trace validate docs/architecture-and-plan/architecture/numerics.md
npu-gate check G3
```

A second generation with the same seed must leave `git diff model/vectors` empty.

## Pitfalls

- **Global random state.** `random.randint` outside the case's `rng` makes vectors depend on test order. Use the `rng` argument only.
- **Short rows only.** Vectors of 1 to 32 logits pass while the production context is 4096: a UINT8 softmax then returns all zeros on the real rows. The first vectors use `LONG_ROWS`, and the GEMM and RoPE cases `LONG_K` and `ROPE_DIMS` (a K of 16 never exercises the accumulator width an 8192-long reduction needs).
- **Vectors that only saturate.** Random INT32 accumulators rescaled by small factors almost always saturate, so they test nothing; draw inputs so outputs land inside the range (the template's requantize case does this).
- **Float noise in outputs.** Outputs are the golden function's integers; never write a float reference value as an expected output.
- **Bounds tighter than the measurement.** The generator exits 1 and `numerics_valid` fails at G3; raise the bound with a reason or fix the function.
- **Changed files after G3.** `model/vectors/**` is frozen at G3; regenerating changes hashes and needs an ECO, a new golden run and updated documents.
- **Operands the hardware cannot hold.** The vectors' `in` values are the operands the RTL will be fed: draw each from the range its register or descriptor field has (a pilot requantiser with a 16-bit multiplier register cannot run vectors with 31-bit mantissas and shifts of 31 to 50). Give the pilot its own case at the pilot's widths.
- **Parameters left at their defaults.** A bias of zero, a zero point of 0 and a clamp that never bites test nothing: every parameter of the function takes non-trivial values in some vectors, including the padding value at the borders.

## References

- Python `random` (string seeds are hashed with SHA-512, so `Random("2026:softmax_i8")` is the same on every platform): https://docs.python.org/3/library/random.html#random.seed
- JSON Lines format: https://jsonlines.org/
- cocotb (S7 testbenches replay these vectors): https://docs.cocotb.org/
- Phase 2 interface contract (§5.5; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`

## Assumptions

- [A1] Twenty thousand random vectors per function keep a measurement under a minute in the standard-library model on a laptop; use more for functions with rare worst cases.
