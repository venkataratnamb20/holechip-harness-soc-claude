---
name: python-golden-model
description: Use when S4 needs the bit-exact Python golden model of the NPU datapath, when someone asks for a reference model, golden model, bit-exact model, integer GEMM, softmax, norm, GELU, SiLU or RoPE reference, when model/ code or tests are written or changed, or when docs/architecture-and-plan/architecture/golden-model.md is created or edited. Copies the standard-library npu_golden package template into model/, grows it test first, records a golden run with npu-perf golden and cites that run. RTL, gate-level simulation and silicon are compared against it from S6 to S14.
argument-hint: "[operator or function to add or change]"
paths:
  - model/**/*.py
  - docs/architecture-and-plan/architecture/golden-model.md
---

# Python golden model

## Purpose

Give the chip one executable truth: a Python package whose integer functions define, bit for bit, what every datapath operator must compute. The RTL testbenches (S7), gate-level simulation (S9) and silicon validation (S14) replay its vectors and must match exactly; the float references inside it measure how far the integer datapath is from real arithmetic, which is what `numerics.md` promises. G3 needs golden model v1: tests passing and a fresh golden run cited in `golden-model.md`.

**Other SoCs:** for a non-ML SoC (crypto engine, DSP, microcontroller peripheral), keep the package layout, the TDD rules, the vectors and the golden run; replace the operators with the SoC's own (for example AES rounds or a FIR filter) and use `abs` 0 bounds for exact functions.

## Inputs

- `npu-state show --json`: `pilot` (`open-shuttle`, `fpga`, `commercial-shuttle` or `none`) and `pdk`, which decide how small the pilot datapath is; frozen paths and open ECOs.
- `docs/architecture-and-plan/architecture/numerics.md` (numerics-quantization skill): formats, methods and the error bound of every operator; write the two together.
- `docs/product-research/requirements/srs.md`: the `REQ-NUM-` rows the bounds must meet.
- The template package: `${CLAUDE_SKILL_DIR}/templates/model/` (`npu_golden`: `quant`, `gemm`, `softmax`, `norm`, `activation`, `rope`, `vectors`; tests in `tests/`, unittest classes plus Hypothesis property tests).
- The document template: `${CLAUDE_SKILL_DIR}/templates/golden-model.md`.
- Vector generation and the manifest: the `test-vector-generation` skill. Approximation methods and their error derivations: the `nonlinear-ops-engine` skill.
- Interface contract (plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §5.5.

## Outputs

| Path | What |
| --- | --- |
| `model/npu_golden/*.py` | The golden package (standard library only, Python 3.11 or newer) |
| `model/tests/test_*.py` | Tests as `unittest.TestCase` classes, so `npu-perf golden` passes with pytest or plain unittest; property tests guarded by `unittest.SkipTest` when Hypothesis is missing |
| `model/vectors/*.jsonl`, `model/vectors/manifest.toml` | Vectors and manifest (test-vector-generation skill) |
| `perf/runs/RUN-<10 hex>.json` | The golden run written by `npu-perf golden` |
| `docs/architecture-and-plan/architecture/golden-model.md` | H1, the control table `\| Document \| Version \| Status \| Date \| Owner \|` with Document `{{DOC_PREFIX}}-AP-GOLDEN-MODEL`, purpose, API, how to run, vectors, the golden run (exactly one `RUN-` ID of kind `golden`), changes after G3, Sources, Assumptions, `## Revision history` |

No machine table: the G3 check `golden_model_verified` reads the one `RUN-` ID cited in `golden-model.md`, requires that run to be `ok` and fresh (no input changed since), and checks the manifest hashes; `numerics_valid` checks each `numerics.md` row against the run's measured errors.

## Procedure

1. **Read the state, the numerics and the ISA.** Run `npu-state show --json`; read `numerics.md` (or write it with the numerics-quantization skill in the same session), `isa.md` and the `REQ-NUM-` rows. Every operation the hardware performs that transforms data needs a Numerics row with a golden function and vectors: GEMM and its precisions, elementwise operations (residual add with requantisation, scaling), pooling (max and average), masking (the causal mask of attention), gated multiplies (SwiGLU's gate), convolutions with their strides, nonlinear operators, and for other SoCs each crypto or DSP mode (CBC, CTR, GCM, GHASH, a FIR tap set). List the ISA rows and check each one off: a command that only moves or configures data (DMA, sync, a register write) needs none; every other one does.
2. **Copy the template once.** If `model/` does not exist, copy `${CLAUDE_SKILL_DIR}/templates/model/` to `model/` from the project root with this command, which leaves the plugin checkout's `__pycache__` folders and other caches behind (a plain `cp -r` copies them into a path G3 freezes) and refuses to overwrite an existing `model/`:

   ```bash
   python3 -c "import shutil, sys; shutil.copytree(sys.argv[1], 'model', ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '.pytest_cache', '.hypothesis', '.ruff_cache'))" "${CLAUDE_SKILL_DIR}/templates/model"
   ```

   Keep `npu_golden` as the package name: the numerics table's Golden column and the manifest use dotted names `npu_golden.<module>.<function>`. Keep `__template_version__` in `model/npu_golden/__init__.py`: it records the template version the copy matches. If `model/` exists, change it only by the steps below, and after G3 only under an ECO the user approved; if its `__template_version__` is missing or older than the plugin's (`npu-perf golden` warns), follow **Template versions** below.
3. **Adapt the formats, test first.** For each operator whose format or method in `numerics.md` differs from the template (for example FP8 activations, MXINT8 blocks, a different softmax output scale, half-split RoPE), first change or add the test in `model/tests/` that pins the new behaviour (hand-computed examples, the reference comparison, the error bound), see it fail, then change the function. Choose the softmax output width from the longest sequence the requirements name: `softmax_i8` (UINT8, 1/256 steps) serves rows up to 127 logits and `softmax_i8_u16` (UINT16, 1/65536 steps) up to 32767, because the output LSB must stay below `1/(2 n)`; both refuse longer rows rather than return zeros. Keep functions pure, integer and bit-exact: rounding on `fractions.Fraction` or integer shifts, never float rounding inside the datapath; floats only in `*_ref` references and in building tables at import time.
   **The signature is the contract (0.7.0).** G3 reads each golden function's parameters from its source (`isa_operands_complete`, and the Datapath table of `numerics.md`), so write every golden function as a plain top-level `def` in the module its dotted name gives, and make every value the hardware needs a named parameter: the data operands, the geometry (kernel, stride, padding, groups), a per-channel `bias`, the input offset and output `zero_point`, the requantisation `multiplier` and `shift`, the clamp bounds of a fused activation, and the widths. A layer function that hard-codes zero point 0, pads with literal zeros or has no bias cannot run the networks whose frameworks define them (an ONNX `Conv` has a bias; a TFLite INT8 tensor has a zero point): add the parameter, test it with non-trivial values, and let `numerics.md` say `none:` only where the workloads really have none. The pilot's function covers everything the pilot command runs, at the pilot's own widths.
4. **Property tests.** For each new function add Hypothesis properties in `model/tests/test_properties.py` (ranges and saturation, monotonicity, exact-rounding equivalence, pack/unpack round trips, agreement with the reference within the bound). Keep the module-level `unittest.SkipTest` guard so a CI without Hypothesis still passes.
5. **Docstrings and style.** Google-style docstrings on every module, function and class; type hints; PEP 8; no third-party imports in `npu_golden`.
6. **Run the tests from the project root.** `PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY="${TMPDIR:-/tmp}/npu-golden-hypothesis" python3 -m pytest -q -p no:cacheprovider model/tests` (or `python3 -m unittest discover -s model/tests -t model`). Never run them with `model/` as the working directory: caches written under `model/` sit under a path G3 freezes. `HYPOTHESIS_STORAGE_DIRECTORY` sends Hypothesis's files (its example database and the constants cache it writes even with `database=None`) to a temporary folder, so no `.hypothesis/` appears in the project.
7. **Generate the vectors.** Follow the test-vector-generation skill: add a vector case per new function with a bound set from its measured worst case plus headroom; set the production sizes in `npu_golden/vectors.py` from `perf/model.toml` so every operator is tested at production size, not only on toy shapes: `LONG_ROWS` (the longest context `seq_in + seq_out`, and `hidden`, for softmax and the norms), `LONG_K` (the GEMM reduction lengths, the largest of `hidden` and `ffn`) and `ROPE_DIMS` (`head_dim`); for a CNN or other `ops` workload take them from each operator's `dims` (`conv`, `gemm`) in `perf/model.toml`; give a probability output a row-sum check (`row_sum`, `sum_tolerance`), and a convolution (whose reduction `Cin × kh × kw` spans several input axes) a `reduction(inputs)` function so the manifest records the longest reduction its vectors compute. Then `PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors` (exit 1 means a function exceeded its bound: fix the function or the bound, never both silently).
8. **Record the golden run.** Run `npu-perf golden` (or the MCP tool `mcp__plugin_npu_perfmodel__golden`). It runs the tests without writing caches into `model/`, checks every vector file against the manifest hash and every `max_error ≤ bound`, records each function's largest vector dimension (`max_dim`) and stated `reduction` (refused when it exceeds the values of the largest input), and writes `perf/runs/RUN-<10 hex>.json`. Exit 1 means the run is not `ok`: read its summary, fix, rerun. Then read its **Warnings**: a probability output without a row-sum check, an operator class (softmax rows, GEMM K, convolution reduction, norm rows, RoPE head_dim) whose vectors stop short of the production size `perf/model.toml` implies, or an outdated template copy. Warnings do not fail the run, but each one is a G3 finding: fix it (step 7, or **Template versions**) and rerun before citing the run.
9. **Write `golden-model.md`.** Copy `${CLAUDE_SKILL_DIR}/templates/golden-model.md` to `docs/architecture-and-plan/architecture/golden-model.md` if it does not exist; fill the control table (Document `{{DOC_PREFIX}}-AP-GOLDEN-MODEL` with the prefix from `CLAUDE.md`, Version `0.1`, Status `Draft`, today's date, Owner `ml-numerics-engineer`) and the first revision row. List the API, and in section 5 cite exactly one `RUN-` ID: the latest golden run. Remove every `EXAMPLE` marker. After any later change to `model/`, rerun step 8 and update the cited ID (an older run becomes stale and fails G3).
10. **Hand back.** Report the run ID, the test counts and each function's measured error and bound from the run, so the numerics table's Max error cells can be set to the bounds.

## Quality checks

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY="${TMPDIR:-/tmp}/npu-golden-hypothesis" python3 -m pytest -q -p no:cacheprovider model/tests
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
npu-perf check
npu-trace validate docs/architecture-and-plan/architecture/golden-model.md docs/architecture-and-plan/architecture/numerics.md
npu-gate check G3
```

`npu-gate check G3` runs `golden_model_verified` (the cited run is a fresh, `ok` golden run and the manifest hashes match), `numerics_valid` (every numerics row's Golden function was measured within its Max error, and every parameter a Datapath row names exists in it) and `isa_operands_complete` (every parameter of a golden function is an operand of the command that runs it, or excused with a reason).

## Pitfalls

- **Float rounding in the datapath.** `round()` on a float, `math.floor` of a float product or float division inside an `*_i8` function makes the model depend on binary floating point; RTL will not match. Use `Fraction`, integer shifts and `math.isqrt`.
- **A stale run.** Any edit to `model/**/*.py`, the manifest or a vector file makes the cited golden run stale; `golden_model_verified` then fails. Rerun `npu-perf golden` and update `golden-model.md`.
- **Bounds below the measurement.** A Max error in `numerics.md` smaller than the run's measured error fails `numerics_valid`. Set the bound from the measured worst case over many random inputs, plus headroom, and say so.
- **Saturation hidden as accuracy.** Compare against a reference clipped to the output range, as the template does; otherwise the reported error is the clipping, not the arithmetic.
- **Caches under `model/` or the project root.** Copying the template with `cp -r` from a plugin checkout brings its `__pycache__` folders; running pytest without `-p no:cacheprovider` and `HYPOTHESIS_STORAGE_DIRECTORY` leaves `.pytest_cache/` or `.hypothesis/` in the working directory. The gate's frozen-file check skips those folders and the project `.gitignore` lists them, but keep them out anyway: use the commands of steps 2 and 6.
- **Short vectors only.** A softmax tested on 1 to 32 logits, a norm on 1 to 64 elements and a GEMM reducing over 16 say nothing about a 4096-token context, a 3072-wide hidden state or an 8192-long reduction (accumulator width, rounding drift); the first vectors use `LONG_ROWS`, `LONG_K` and `ROPE_DIMS`, and `npu-perf golden` warns when they stop short of `perf/model.toml`.
- **A template fix that never arrived.** Copying `model/` once means later template fixes do not reach the project; `npu-perf golden` warns when `__template_version__` is missing or older than the plugin's, and **Template versions** says what to copy.
- **An absolute bound that cannot see mass loss.** A UINT8 softmax over a uniform 4096-long row returns all zeros, yet every element is "within" one LSB of its tiny true value; the row-length limit and the row-sum check catch it.
- **A data-transforming command without a golden function.** An ISA row that computes (residual add, pooling, a mask, a gated multiply, a cipher mode) but has no Numerics row and vectors leaves the RTL of that block with nothing to match.
- **Pytest-only tests.** Plain test functions run under pytest but not under `unittest discover`; write `unittest.TestCase` classes so the golden run passes without pytest.
- **Semantics missing from the model.** Reviews found a model with the word "bias" nowhere in it, and one whose convolutions took no input offset and requantised with zero point 0 while the document claimed bit-exactness with TFLite Micro. What the golden function does not take as a parameter, the ISA cannot carry and the RTL will not implement.
- **A benchmark "through the golden model".** Plain Python cannot run MMLU or COCO in useful time. Model-level accuracy needs a fast bit-equivalent implementation (checked against these vectors) whose results `npu-perf import` records; see the numerics-quantization skill.

## Template versions

`npu_golden.__template_version__` records the template version a project's `model/` matches; `npu-perf golden` compares it with the plugin's (`TEMPLATE_VERSION` in `npu_harness.goldenrun`) and warns when it is missing or older. To migrate, do every step from the project's version up, test first as in steps 3 to 6, regenerate the vectors (step 7), set `__template_version__` to the new number, rerun `npu-perf golden`, update the cited `RUN-` in `golden-model.md` and every changed Max error in `numerics.md`. After G3 this is an ECO. Copy from `${CLAUDE_SKILL_DIR}/templates/model/`, keeping the project's own operators: copy single `.py` files, or copy the template with the step-2 command into a temporary folder and take the files from there; never `cp -r` a template folder, which also copies any `__pycache__`, `.pytest_cache` or `.hypothesis` folder a local plugin checkout holds into `model/`.

- **1** (no marker): the first template. `softmax_i8` returns UINT8 probabilities for rows of any length, so a long row loses its mass; vectors are toy-sized (softmax rows up to 32, norms up to 64, GEMM K up to 16, RoPE head_dim 64); the manifest has no row-sum keys.
- **2** (no marker): the softmax fix. Copy `npu_golden/softmax.py` (`softmax_i8` refuses rows over 127 logits; `softmax_i8_u16` for rows up to 32767; `max_row_length`, `row_sum_error`, `row_sum_tolerance`), the `softmax_i8_u16` case, `LONG_ROWS`, `row_sum` and `sum_tolerance` in `npu_golden/vectors.py` (the manifest gains `sum_error` and `sum_tolerance`), and their tests in `tests/test_softmax.py`, `tests/test_vectors.py` and `tests/test_properties.py`. Add a Numerics row for `npu_golden.softmax.softmax_i8_u16` (UINT16 output, Max error `1.75e-5`) and move every softmax over rows longer than 127 to it. A copy that already has `softmax_i8_u16` and `sum_tolerance` is version 2.
- **3** (`__template_version__ = 3`): production sizes for every operator class and the version marker. Copy `LONG_K`, `ROPE_DIMS`, `_gemm_shape` and the head-dimension-aware `_rope_table` and `_rope_case` into `npu_golden/vectors.py` and the `ProductionSizeTest` classes of `tests/test_gemm.py` and `tests/test_rope.py`; set `LONG_ROWS`, `LONG_K` and `ROPE_DIMS` from `perf/model.toml` (the warnings of `npu-perf golden` name the sizes); add `__template_version__ = 3` to `npu_golden/__init__.py`.
- **4** (`__template_version__ = 4`): stated reductions. Copy the `reduction` field of `Case` and `Entry`, `max_reduction`, and the `reduction` lines of `render_manifest` and `write_vectors` into `npu_golden/vectors.py`, and `ReductionTest` into `tests/test_vectors.py`; give every convolution case (and any case whose dot product spans several input axes) a `reduction(inputs)` function returning that vector's `Cin × kh × kw` (`kh × kw` for a depthwise convolution); state the production reductions as `dims` on the `ops` operators of `perf/model.toml`; regenerate; set `__template_version__ = 4`. If your copy's `WriteTest` (in `tests/test_vectors.py`) rejects `reduction` (the copy from plugin 0.6.0 compares each manifest row with a key set without it, so it fails once a case states a reduction), copy the fixed test: `REDUCTION_KEYS` and the `reduced` lines of `WriteTest.test_writes_files_and_manifest`. The template version stays 4.

## References

- Jacob et al., "Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference", CVPR 2018: https://arxiv.org/abs/1712.05877
- Kim et al., "I-BERT: Integer-only BERT Quantization", ICML 2021: https://arxiv.org/abs/2101.01321
- Hypothesis documentation: https://hypothesis.readthedocs.io/
- Phase 2 interface contract (§2, §5.1, §5.5, §6; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
