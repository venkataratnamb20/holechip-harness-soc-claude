---
name: nonlinear-ops-engine
description: Use when S4 or S5 must choose how the NPU computes softmax, LayerNorm or RMSNorm, GELU or SiLU, RoPE or requantisation in integer hardware, when someone asks about exponent tables, polynomial or lookup-table approximations, integer square roots, reciprocal units, error bounds in LSB or absolute units, or the hardware cost of a non-linear unit. Picks a method per operator, derives and measures its error bound, and fills the Method and Max error cells of numerics.md with matching golden functions.
argument-hint: "[softmax | norm | gelu | silu | rope | requantize]"
---

# Non-linear operator engine

## Purpose

Non-linear operators decide whether an integer NPU runs transformers well: most edge NPUs push softmax and normalisation to a host or DSP, and the product plan makes them hardware engines. This skill chooses, for each non-linear operator, an integer method the RTL can implement, derives its error bound, checks the bound against the golden model's measurement, and records method and bound in `numerics.md`. The template golden model already implements one method per operator; this skill is where a project changes them.

**Other SoCs:** for a non-ML SoC, the same bookkeeping applies to any function approximated in fixed point (a DSP's sine table, a sensor's logarithm, a filter's coefficient rounding): method, bound derivation, measurement, golden function.

## Inputs

- `npu-state show --json`: `pilot` (a small open-shuttle pilot favours tables and shared dividers over parallel units) and `pdk`.
- `docs/architecture-and-plan/architecture/numerics.md` and the `REQ-NUM-` rows of `docs/product-research/requirements/srs.md`: formats and accuracy targets.
- `docs/product-research/concept/workload-catalogue.md`: which operators the reference workloads use (for example RMSNorm and SiLU in Llama-style decoders, LayerNorm and GELU in BERT-style encoders) and their row lengths.
- The golden functions and their measured errors: `model/npu_golden/` and `model/vectors/manifest.toml` (python-golden-model and test-vector-generation skills).
- Methods, alternatives and bound derivations: [references/methods.md](references/methods.md).

## Outputs

- The Method and Max error cells of the operator rows in `docs/architecture-and-plan/architecture/numerics.md`, whose Numerics table header is `| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |`.
- For a changed method: the golden function and its tests in `model/`, a vector case with the new bound, and an ADR in `docs/decisions/` when the choice trades area against accuracy.

## Procedure

1. **List the operators** the reference workloads need and their input and output formats from `numerics.md`.
2. **Pick a method per operator** from [references/methods.md](references/methods.md): the template's method unless a requirement, the format or the area budget says otherwise. Note the cost drivers (table bits, multipliers, dividers, passes over the data) so the micro-architecture can size the unit.
   - **Softmax output width from the longest sequence.** Take the longest row the requirements name (the context length of the longest `WL-` row, prompt plus generated tokens, or the attention window). An output format with LSB `2**-bits` serves rows up to `n` only while `2**-bits < 1/(2 n)`: `softmax_i8` (UINT8) stops at 127 logits and `softmax_i8_u16` (UINT16) at 32767; both refuse longer rows. A 1152- or 4096-token context needs the UINT16 variant (or a per-row scale, or normalisation deferred until after the probability-value product, with its own golden function). Write the width, the longest row and the rule in the derivation.
3. **Derive the bound** with the bookkeeping of section 1 of the reference: output rounding, each approximation stage propagated through the arithmetic, never saturation. Write the derivation in prose under the numerics table, every number tagged `[S#]` or `[A#]` or tied to the golden run's `RUN-` ID.
4. **Measure at production sizes.** If the method differs from the template, change the golden function test first (python-golden-model skill), measure the worst case over many random inputs plus the edge cases, and set the vector case's bound to the measured worst case plus headroom (test-vector-generation skill). The vectors must include the production row lengths (`LONG_ROWS` in `npu_golden/vectors.py`: the longest sequence and hidden size), a uniform row at the longest length, and not only short rows. For a probability output also check the **row sum**: the outputs of a row must sum to one within the stated tolerance `(n / 2 + 1)` output LSBs (`row_sum_tolerance`); the manifest records `sum_error` and `sum_tolerance`. An absolute per-element bound cannot see a row that lost its probability mass. The derivation and the measurement must agree; if the measurement exceeds the derivation, find the term you missed.
5. **Record** Method and Max error (the bound, in the metric the golden case uses: `abs` for probabilities, `lsb` for fixed-point outputs) in `numerics.md`, and the Golden dotted name of the function that implements it.
6. **Check the requirement.** Each `REQ-NUM-` acceptance criterion must hold with the bound; if it does not, raise it with the chief architect (an ADR, a wider format, or a requirement change through the requirements owner) rather than quietly loosening the bound.

## Quality checks

```bash
PYTHONPATH=model PYTHONDONTWRITEBYTECODE=1 python3 -m npu_golden.vectors --out model/vectors
npu-perf golden
npu-trace validate docs/architecture-and-plan/architecture/numerics.md
npu-gate check G3
```

`numerics_valid` (G3) fails when a row's Golden function is missing from the golden run or its measured error exceeds the row's Max error.

## Pitfalls

- **Bounds that count saturation.** Probability one saturating to 255/256 is a format choice, not arithmetic error; keep it in the bound only where the format forces it (softmax output) and say so.
- **Row length.** Norm accumulators grow with the row (LayerNorm's centred sum as the cube of the row length); size them from the longest row in the workload catalogue, not from a test vector.
- **A softmax output too narrow for the context.** A UINT8 softmax over a 4096-long uniform row returns all zeros, while every element stays within an absolute bound of one LSB; only the row-length rule and the row-sum check expose it.
- **Two-pass versus one-pass.** An online softmax or a one-pass variance changes the rounding and therefore the golden function; RTL and golden model must use the same order of operations.
- **Copying a paper's accuracy.** A published model-level accuracy for a method applies to that paper's model and format; re-measure the operator bound in the golden model and quote model-level results only with their source.

## References

- Methods and bound derivations: [references/methods.md](references/methods.md)
- Kim et al., "I-BERT: Integer-only BERT Quantization", ICML 2021: https://arxiv.org/abs/2101.01321
- Stevens et al., "Softermax: Hardware/Software Co-Design of an Efficient Softmax for Transformers", DAC 2021: https://arxiv.org/abs/2103.09301
- Su et al., "RoFormer: Enhanced Transformer with Rotary Position Embedding": https://arxiv.org/abs/2104.09864
- Phase 2 interface contract (§4.1 Numerics table; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
