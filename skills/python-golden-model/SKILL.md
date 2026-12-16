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

   Keep `npu_golden` as the package name: the numerics table's Golden column and the manifest use dotted names `npu_golden.<module>.<function>`. If `model/` exists, change it only by the steps below, and after G3 only under an ECO the user approved.
3. **Adapt the formats, test first.** For each operator whose format or method in `numerics.md` differs from the template (for example FP8 activations, MXINT8 blocks, a different softmax output scale, half-split RoPE), first change or add the test in `model/tests/` that pins the new behaviour (hand-computed examples, the reference comparison, the error bound), see it fail, then change the function. Choose the softmax output width from the longest sequence the requirements name: `softmax_i8` (UINT8, 1/256 steps) serves rows up to 127 logits and `softmax_i8_u16` (UINT16, 1/65536 steps) up to 32767, because the output LSB must stay below `1/(2 n)`; both refuse longer rows rather than return zeros. Keep functions pure, integer and bit-exact: rounding on `fractions.Fraction` or integer shifts, never float rounding inside the datapath; floats only in `*_ref` references and in building tables at import time.
4. **Property tests.** For each new function add Hypothesis properties in `model/tests/test_properties.py` (ranges and saturation, monotonicity, exact-rounding equivalence, pack/unpack round trips, agreement with the reference within the bound). Keep the module-level `unittest.SkipTest` guard so a CI without Hypothesis still passes.
5. **Docstrings and style.** Google-style docstrings on every module, function and class; type hints; PEP 8; no third-party imports in `npu_golden`.
6. **Run the tests from the project root.** `PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 HYPOTHESIS_STORAGE_DIRECTORY="${TMPDIR:-/tmp}/npu-golden-hypothesis" python3 -m pytest -q -p no:cacheprovider model/tests` (or `python3 -m unittest discover -s model/tests -t model`). Never run them with `model/` as the working directory: caches written under `model/` sit under a path G3 freezes. `HYPOTHESIS_STORAGE_DIRECTORY` sends Hypothesis's files (its example database and the constants cache it writes even with `database=None`) to a temporary folder, so no `.hypothesis/` appears in the project.
7. **Generate the vectors.** Follow the test-vector-generation skill: add a vector case per new function with a bound set from its measured worst case plus headroom; set `LONG_ROWS` in `npu_golden/vectors.py` to the production row lengths (the longest sequence and hidden size the requirements name) so row-wise operators are tested at production sizes, not only on short rows; give a probability output a row-sum check (`row_sum`, `sum_tolerance`). Then `PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors` (exit 1 means a function exceeded its bound: fix the function or the bound, never both silently).
8. **Record the golden run.** Run `npu-perf golden` (or the MCP tool `mcp__plugin_npu_perfmodel__golden`). It runs the tests without writing caches into `model/`, checks every vector file against the manifest hash and every `max_error ≤ bound`, and writes `perf/runs/RUN-<10 hex>.json`. Exit 1 means the run is not `ok`: read its summary, fix, rerun.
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

`npu-gate check G3` runs `golden_model_verified` (the cited run is a fresh, `ok` golden run and the manifest hashes match) and `numerics_valid` (every numerics row's Golden function was measured within its Max error).

## Pitfalls

- **Float rounding in the datapath.** `round()` on a float, `math.floor` of a float product or float division inside an `*_i8` function makes the model depend on binary floating point; RTL will not match. Use `Fraction`, integer shifts and `math.isqrt`.
- **A stale run.** Any edit to `model/**/*.py`, the manifest or a vector file makes the cited golden run stale; `golden_model_verified` then fails. Rerun `npu-perf golden` and update `golden-model.md`.
- **Bounds below the measurement.** A Max error in `numerics.md` smaller than the run's measured error fails `numerics_valid`. Set the bound from the measured worst case over many random inputs, plus headroom, and say so.
- **Saturation hidden as accuracy.** Compare against a reference clipped to the output range, as the template does; otherwise the reported error is the clipping, not the arithmetic.
- **Caches under `model/` or the project root.** Copying the template with `cp -r` from a plugin checkout brings its `__pycache__` folders; running pytest without `-p no:cacheprovider` and `HYPOTHESIS_STORAGE_DIRECTORY` leaves `.pytest_cache/` or `.hypothesis/` in the working directory. The gate's frozen-file check skips those folders and the project `.gitignore` lists them, but keep them out anyway: use the commands of steps 2 and 6.
- **Short vectors only.** A softmax tested on 1 to 32 logits and a norm on 1 to 64 elements say nothing about a 4096-token context or a 3072-wide hidden state; the first vectors of every row-wise case use `LONG_ROWS`.
- **An absolute bound that cannot see mass loss.** A UINT8 softmax over a uniform 4096-long row returns all zeros, yet every element is "within" one LSB of its tiny true value; the row-length limit and the row-sum check catch it.
- **A data-transforming command without a golden function.** An ISA row that computes (residual add, pooling, a mask, a gated multiply, a cipher mode) but has no Numerics row and vectors leaves the RTL of that block with nothing to match.
- **Pytest-only tests.** Plain test functions run under pytest but not under `unittest discover`; write `unittest.TestCase` classes so the golden run passes without pytest.

## References

- Jacob et al., "Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference", CVPR 2018: https://arxiv.org/abs/1712.05877
- Kim et al., "I-BERT: Integer-only BERT Quantization", ICML 2021: https://arxiv.org/abs/2101.01321
- Hypothesis documentation: https://hypothesis.readthedocs.io/
- Phase 2 interface contract (§2, §5.1, §5.5, §6; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
