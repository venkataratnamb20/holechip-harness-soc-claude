---
name: numerics-quantization
description: Use when S4 must fix the NPU's number formats and quantisation, when someone asks about INT4, INT8, FP8, FP16, BF16 or OCP MX formats, per-channel or per-tensor scales, zero points, calibration, accumulator widths, requantisation, accuracy loss against FP16, or error bounds per operator, or when docs/architecture-and-plan/architecture/numerics.md is created or edited. Writes the Numerics table, one row per datapath operator with formats, method, error bound, metric, golden function and requirement, and ties every bound to the golden run.
argument-hint: "[operator or format question]"
paths:
  - docs/architecture-and-plan/architecture/numerics.md
---

# Numerics and quantisation

## Purpose

Decide, per datapath operator, which number formats the NPU uses for weights, activations, accumulators and outputs, how values are quantised and rescaled, and how far each operator may be from real arithmetic. The result is `numerics.md`: the contract between the requirements (`REQ-NUM-`), the golden model (which implements every row bit-exactly) and the RTL. G3's `numerics_valid` checks that every row's bound is met by the golden run.

**Other SoCs:** for a SoC without reduced-precision arithmetic, the `NUM` area may not exist; then write only the operators that are fixed-point (DSP filters, sensor scaling, crypto is exact with bound 0), or record in the architecture spec that the SoC has no numerics document and why.

## Inputs

- `npu-state show --json`: `pilot` (an open-shuttle pilot often runs INT8 everywhere to save area, the production target INT4 weights), `pdk`, `as_of`.
- `docs/product-research/requirements/srs.md` (`REQ-NUM-` rows and their acceptance criteria), `docs/product-research/requirements/target-spec-sheet.md` (Numerics rows), `docs/product-research/concept/workload-catalogue.md` (Precision column), the numerics ADR in `docs/decisions/`.
- Methods and bounds for non-linear operators: the `nonlinear-ops-engine` skill. Golden functions and the golden run: the `python-golden-model` and `test-vector-generation` skills.
- Template: `${CLAUDE_SKILL_DIR}/templates/numerics.md`.
- Interface contract (plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.1.

## Outputs

`docs/architecture-and-plan/architecture/numerics.md`: the H1, the control table `| Document | Version | Status | Date | Owner |` with Document `{{DOC_PREFIX}}-AP-NUMERICS`, then: Number formats, Operator numerics (the Numerics table), Accumulator widths, Model-level accuracy, Sources, Assumptions, `## Revision history` (`| Version | Date | Author | Change |`).

The Numerics table header, exactly:

`| Op | Weights | Activations | Accumulator | Output | Method | Max error | Metric | Golden | Req |`

- Weights, Activations, Accumulator, Output: `INT4`, `INT8`, `INT16`, `INT32`, `INT64`, `UINT8`, `UINT16`, `UINT32`, `FP8-E4M3`, `FP8-E5M2`, `FP16`, `BF16`, `FP32`, `MXFP4`, `MXINT8` or `—`.
- Max error: a plain number ≥ 0, the bound the golden function promises (its manifest `bound`), never smaller than the measured worst case. Metric: `abs`, `rel`, `lsb` or `ulp`.
- Golden: the dotted name of the golden function, for example `npu_golden.softmax.softmax_i8`. Req: one or more `REQ-` IDs.

## Procedure

1. **Create the document first.** Copy `${CLAUDE_SKILL_DIR}/templates/numerics.md` to `docs/architecture-and-plan/architecture/numerics.md` if it does not exist. Fill the control table (Document `{{DOC_PREFIX}}-AP-NUMERICS` with the prefix from `CLAUDE.md`, Version `0.1`, Status `Draft`, today's date, Owner `ml-numerics-engineer`) and the first revision row. Later steps edit sections in place, raising the minor version with a revision row; never set `Approved` yourself.
2. **Formats.** From the numerics ADR, the `REQ-NUM-` rows and the workload precisions, choose weight, activation and accumulator formats, separately for the pilot and the production target when they differ. Quantise weights symmetrically per output channel and activations per tensor unless a source shows the model needs otherwise (Jacob et al., in References); consider OCP MX block formats for the production target (the OCP MX specification). Record a choice that changes area or accuracy materially in an ADR.
3. **Accumulators.** Size every accumulator from the longest dot product or row in the workloads with `npu_golden.gemm.required_acc_bits(k, a_bits, b_bits)` and the norm rules in the nonlinear-ops-engine reference; write the arithmetic in section 3.
4. **Operators: every data-transforming operation.** One Numerics row per operation the hardware performs that transforms data, each with a golden function and vectors: GEMM per weight format, requantisation, softmax, the norm the workloads use, the activation they use, RoPE, and every other ISA operation that computes: elementwise operations (residual add with requantisation), pooling (max and average), masking (the causal mask), gated multiplies (SwiGLU), convolutions with their strides, and for other SoCs each crypto or DSP mode (CBC, CTR, GCM, GHASH). Go through `isa.md` row by row: only a command that moves or configures data (DMA, sync, a register write) has no row. Choose the softmax output width from the longest sequence the requirements name (`softmax_i8` serves rows up to 127, `softmax_i8_u16` up to 32767; the output LSB must stay below `1/(2 n)`). Take Method and Max error from the nonlinear-ops-engine skill, and Golden from the golden model's vector manifest. Keep cells to plain values; put tags in Method and in the prose under the table.
5. **Bounds against the golden run.** Copy each row's Max error from the manifest's `bound` for that function; check against the golden run cited in `golden-model.md` (`npu-perf show <RUN-ID>`) that the measured `max_error` is at most that bound, and say so in one line citing the `RUN-` ID. A bound is only shown at the sizes the vectors reach: the run's Max dim of each function must reach the production size of its operator (the longest context for softmax, `hidden` for the norms, the larger of `hidden` and `ffn` for GEMM, `head_dim` for RoPE, and for CNN and other `ops` workloads the `dims` of their operators, a convolution's being its reduction `Cin × kh × kw`, from `perf/model.toml`), and every softmax row needs a row-sum check; the run's warnings name what falls short. Resolve each warning with the python-golden-model and test-vector-generation skills before G3.
6. **Model-level accuracy.** State the expected loss of the reference model against FP16 (perplexity or task accuracy) with its source or as an assumption to be measured, and the acceptance criterion it must meet.
7. **Remove every `EXAMPLE` marker**, then validate.

## Quality checks

```bash
npu-trace validate docs/architecture-and-plan/architecture/numerics.md
npu-perf golden
npu-trace evidence docs/architecture-and-plan/architecture/numerics.md
npu-gate check G3
```

`numerics_valid` requires every Golden function in the golden run with the same metric and a measured error at most the row's Max error; `allocation_complete` requires each `Must` `REQ-NUM-` row to be cited in a Req cell here or in another stage-2 table. A bit-exact `Must` `REQ-PERF-` verified by `Analysis` or `Simulation` (for example "the pilot datapath matches the golden model bit for bit") is cited in the Req cell of the Numerics row whose golden function proves it; `kpis_met` counts that row as its coverage, so no contrived KPI is needed. A `Must` `REQ-PERF-` verified by `Test`, `Inspection` or `Demonstration` needs no KPI, Numerics or ISA row: its VP row at G4 covers it (`verification_planned`).

## Pitfalls

- **A bound below the measurement** fails G3; a bound far above it hides a defect. Use the manifest bound, set from the measured worst case plus stated headroom.
- **Mixing pilot and production formats** in one row; when they differ, write two rows (for example `GEMM (pilot)` and `GEMM (production)`).
- **Accumulators sized from test vectors** instead of the longest real row: size from the workload catalogue, and test at that length (`LONG_K` in the golden vectors).
- **A softmax row that loses its mass.** A per-element `abs` bound cannot see a long UINT8 row that sums to 0; the softmax rows cite a function with `sum_error` and `sum_tolerance` in the manifest, whose vectors reach the longest context.
- **Tags in number cells.** Max error is a plain number; evidence goes in Method, in the prose and through the golden run's `RUN-` ID.
- **An operation without a golden function.** A residual add, a pooling, a mask or a cipher mode that the hardware executes but `numerics.md` leaves out has nothing for its RTL to match; G3-H11 fails it even when every automated check passes.
- **Model-level claims copied from a paper** for a different model or format: quote them as context with their source, and plan the measurement.

## References

- Jacob et al., "Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference", CVPR 2018: https://arxiv.org/abs/1712.05877
- Kim et al., "I-BERT: Integer-only BERT Quantization", ICML 2021: https://arxiv.org/abs/2101.01321
- Open Compute Project, "OCP Microscaling Formats (MX) v1.0 Specification", 2023: https://www.opencompute.org/documents/ocp-microscaling-formats-mx-v1-0-spec-final-pdf
- Rouhani et al., "Microscaling Data Formats for Deep Learning", 2023: https://arxiv.org/abs/2310.10537
- Phase 2 interface contract (§4.1; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
