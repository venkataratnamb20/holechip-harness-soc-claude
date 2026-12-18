---
name: bit-exact-compare
description: Use when RTL (and later gate-level or silicon) results must be compared with the golden model's vectors - every Numerics operation an implemented block executes, read from model/vectors by literal path in a cocotb test, compared exactly, and the first divergence reported - or when G5 golden_compared is red or a bench mismatches the golden vectors.
when_to_use: Trigger phrases include "bit-exact", "golden vectors", "compare with the golden model", "first divergence", "mismatch", "golden_compared", "jsonl vectors", "model/vectors".
---

# Bit-exact comparison with the golden model (S6–S7, S9, S14)

## Purpose

Prove that the RTL computes exactly what the golden model computes, operation by operation, on the vectors frozen at G3. The golden model is bit-exact to the intended hardware arithmetic (rounding, saturation, accumulator widths, the approximations of `numerics.md`), so the RTL's output codes must equal the vectors' `out` values exactly; the manifest's `max_error`, `bound` and `metric` describe the golden model against exact mathematics (a requantisation row with metric `lsb` and a non-zero bound states the golden model's own rounding, not a licence for the RTL), not a tolerance for the RTL. G5 `golden_compared` requires, for every Numerics op that the Op implementation table of `rtl-design.md` declares `Implemented` for the judged target (one row for each op the ISA rows of a judged block name), a passing fresh `sim` run that read that op's vector file (contract §5.1 `results.vectors`, §6). The `dv-engineer` writes the comparisons; the same procedure serves gate-level simulation (S9) and silicon (S14).

**Other SoCs:** identical; a crypto engine or DSP compares its outputs with its reference functions' vectors the same way.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, frozen paths.
- Frozen at G3: `numerics.md` (Numerics table: op, function, format), `isa.md` (which block executes which op), `golden-model.md`, `model/vectors/manifest.toml` (`op`, `function`, `file`, `sha256`, `count`, `max_error`, `bound`, `metric`) and the `model/vectors/*.jsonl` files: one `{"in": {...}, "out": ...}` object per line.
- `docs/design/rtl-design.md` (implemented modules per block), the bench template of the `cocotb-testbench` skill.
- `${CLAUDE_SKILL_DIR}/references/first-divergence.md`: the report format and the usual causes.

## Outputs

- One cocotb test per golden operation of each implemented block (`tb/<block>/test_<block>.py`, or the tile test), passing on every vector of the file.
- The `sim` run (`eda/runs/RUN-<10 hex>.json`) whose `results.vectors` lists the vector files the test files name (the literal paths found in the Python files of the folders run).
- In `docs/verification/verification-status.md`: the Test rows, and under `## 3. Golden comparison` each vector file with its test and run; a mismatch goes under `## 4. Failures and bugs` with its first-divergence report.

## Procedure

1. **List what must be compared.** Run `npu-state show --json`. For each implemented block G5 judges, take its ISA rows and the ops they name, then read the Op implementation table of `docs/design/rtl-design.md`: the ops with Status `Implemented` for the judged target are the list, each with its Numerics row and manifest entry (`file`, `count`, `metric`). That list is what `golden_compared` will check. An op with no row, or a `Deferred` op that an S6 verification row or the pilot instruction needs, goes back to the rtl-designer: the table decides what is compared, the test author does not.
2. **Name each vector file literally.** In the test, write the whole project-relative path as one string literal, `project_file("model/vectors/gemm_i8.jsonl")`: `npu-eda sim` records the files named this way in `results.vectors` and as run inputs (so editing a vector file makes the run stale). A path assembled from pieces, a glob or a variable is invisible to it.
3. **Drive each vector the way the hardware receives it.** Unpack the `in` fields exactly as the golden model packs them (signedness, two's complement on the port width, byte and nibble order, packed INT4 hex strings), through the block's ports or, for the tile, through the pin protocol. Reuse the golden package's own unpacking helpers if it has them; never its compute functions.
4. **Compare exactly.** Read the output codes as integers (`.to_signed()` or `.to_unsigned()`) and compare with `out` element by element; for fixed-point or quantized outputs compare the integer codes, never converted floats. A softmax row-sum or error bound in the manifest is the golden model's property; the RTL meets it by matching the codes.
5. **Stop at the first divergence and report it** in the format of `${CLAUDE_SKILL_DIR}/references/first-divergence.md`: vector file, line, element, expected, got, the inputs, the simulated time, the seed. One precise report beats a thousand mismatches.
6. **Find the cause in this order**: the stimulus (packing, signedness, order, timing of the handshake), the bench's reading of the output (sampling edge, width), then the RTL. Open the waveform at the reported time (`regression-triage`).
7. **Never change the reference.** The vectors and the golden model are frozen at G3: a vector that seems wrong, or an RTL that should use a different approximation, is an ECO on `numerics.md` and the golden model that the user approves, never an edit of `model/vectors/` or a tolerance in the test.
8. **Use every vector.** Run the full file (`count` lines). If Icarus is too slow for a long file, run that folder with `SIM=verilator`; do not subsample silently.
9. **Record**: the Test rows (`Kind` `cocotb`), and in `## 3. Golden comparison` each file, its test and the run ID; then run the Quality checks.

## Quality checks

```bash
npu-eda sim --target pilot
npu-eda show RUN-0123456789    # results.vectors lists every op's file; no test failed (use the run ID printed)
npu-gate check G5
```

- `golden_compared`: every Numerics op that the Op implementation table declares `Implemented` for the judged target has its vector file in the `results.vectors` of a passing fresh `sim` run, that is, named by a passing test file. The check cannot see the comparison: the gate reviewer opens the test and confirms that it reads the file and compares every line (G5-H2), so make that easy to see, with one loop over the file's lines and one exact comparison per line.
- `tests_pass`: the comparison tests are `Pass` in the Test table and passed in that run.

## Pitfalls

- **Comparing with a tolerance**: the golden model is the hardware's arithmetic; an RTL that is "close" is wrong, or the golden model needs an ECO.
- **Hand-written expected values**: a test that only checks a few values the author computed does not count for `golden_compared` and shares the author's misunderstanding.
- **Packing mismatches** (nibble order of INT4, sign of 8-bit ports): the most common first divergence; check the stimulus before the RTL.
- **Reading outputs on the wrong edge**: a one-cycle skew looks like an arithmetic bug; sample on the falling edge after the result is registered.
- **A subset of vectors**: rare corner cases (saturation, the longest rows) sit in the long tail of the file.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md` (§5.1 `sim` results and inputs, §6 `golden_compared`).
- Phase 2 contract, golden model and vector manifest: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
- cocotb `LogicArray` (`to_signed`, `to_unsigned`): https://docs.cocotb.org/en/stable/library_reference.html
- Report format and causes: `${CLAUDE_SKILL_DIR}/references/first-divergence.md`
