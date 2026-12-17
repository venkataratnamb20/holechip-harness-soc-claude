---
name: transformer-workload-analysis
description: Use when S4 starts and the reference workloads must be turned into operations and memory traffic per operator for prefill and decode, when perf/model.toml or docs/architecture-and-plan/architecture/workload-analysis.md is created or edited, when someone asks how many operations or bytes a token, a prompt or an inference costs, how large the KV cache is, or whether a phase is compute- or memory-bound.
when_to_use: Trigger phrases include "workload analysis", "FLOPs per token", "bytes per token", "KV cache size", "prefill vs decode", "operational intensity", "npu-perf workload".
paths:
  - docs/architecture-and-plan/architecture/workload-analysis.md
  - perf/model.toml
---

# Transformer workload analysis (S4)

## Purpose

Turn every reference workload of the frozen workload catalogue into numbers the architecture can be sized against: giga-operations (GOP) and megabytes of external-memory traffic (MB) per operator, for the prompt (prefill) and for each generated token (decode), and their ratio, the operational intensity. The analysis is computed, not typed: the workload shapes go into `perf/model.toml`, `npu-perf workload` evaluates them and records a `workload` run, and `workload-analysis.md` shows the run's rows with its `RUN-` ID. Owner: `performance-modeler` (contract §8).

The result is the first input of the selection: a decode phase with an intensity far below every design point's ridge is limited by memory bandwidth whatever the array, and the candidates in `architecture-selection.md` must answer that.

**Other SoCs:** use `kind = "ops"` workloads with explicit operator counts (a CNN, a DSP chain, a crypto suite, a microcontroller benchmark loop) and phase `single`; the Operator table is the same. The model runs every workload on one compute engine, so a fixed-function engine (an ISP, AES, a hash core) needs the treatment under "Model limitations" in the design-space-exploration skill.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile`, `pilot` (open-shuttle, fpga, commercial-shuttle or none), `as_of`, `pdk`.
- Frozen, read only: `docs/product-research/concept/workload-catalogue.md` (every `WL-` row: model, parameters, precision, sequence lengths, batch, metric, target), `docs/product-research/requirements/srs.md` (the `REQ-PERF-`, `REQ-MEM-` and `REQ-NUM-` rows), `docs/product-research/requirements/ppa-budget.md`.
- `docs/architecture-and-plan/architecture/sota-survey.md`: what the surveyed architectures say about the same model classes.
- Model shapes (layers, width, heads, KV heads, FFN width, vocabulary) from the model's card or configuration file, pinned in the source pack with `npu-source fetch` or `npu-source add` and cited `[S#]`.
- `${CLAUDE_SKILL_DIR}/templates/model.toml` and `${CLAUDE_SKILL_DIR}/templates/workload-analysis.md`.

## Outputs

1. `perf/model.toml` (contract §5.2): one `[[workload]]` per modelled `WL-` ID, with `source` giving the evidence for its shape.
2. `docs/architecture-and-plan/architecture/workload-analysis.md`, document `{{DOC_PREFIX}}-AP-WORKLOAD-ANALYSIS`, Owner `performance-modeler`, with the Operator table (contract §4.1), exact header:

```text
| Workload | Phase | Operator | GOP | MB | Intensity | Run |
```

| Column | Rule |
| --- | --- |
| `Workload` | A `WL-` ID of the workload catalogue |
| `Phase` | `prefill`, `decode` or `single` |
| `Operator` | `QKV projection`, `attention`, `softmax`, `output projection`, `FFN`, `norm`, `activation`, `RoPE`, `LM head`, `total` (or the `ops` names) |
| `GOP`, `MB` | From the run, four significant digits; one MAC is two operations |
| `Intensity` | Operations per byte, from the run; `—` when MB is 0 |
| `Run` | The `RUN-` ID of the `workload` run |

The document also has `## Not modelled` (every catalogue `WL-` without rows, each with a reason; one workload per line, its `WL-` ID first, because the check reads the first ID of each line), `## Sources`, `## Assumptions` and, last, `## Revision history`.

## Procedure

1. **Read the state and the catalogue.** Run `npu-state show --json`. List every `WL-` row with its model, precision, sequence lengths, batch and metric. Decide which ones the architecture must be sized for: every workload that a `Must` requirement names. The others go under `## Not modelled` with the reason (an accuracy target of another workload, a variant with the same shape, a later product).
2. **Pin the model shapes.** For each modelled transformer, fetch its model card or configuration with `npu-source fetch <url>` (or `npu-source add <file> --url <url>` for a file the user saved; MCP: `mcp__plugin_npu_sources__fetch`, `mcp__plugin_npu_sources__add`) and note the layers, hidden width, heads, KV heads, head dimension, FFN width and gating, and vocabulary with the page they come from. In as-of mode, only sources dated on or before `as_of`.
3. **Write `perf/model.toml`.** Copy `${CLAUDE_SKILL_DIR}/templates/model.toml` to `perf/model.toml`, then one `[[workload]]` per modelled `WL-`:
   - `kind = "decoder"` for a causal language model, `"encoder"` for a bidirectional one (one `single` phase), `"ops"` for anything else with explicit `[[workload.op]]` rows;
   - `seq_in`, `seq_out` and `batch` exactly as the catalogue row states; `weight_bits`, `act_bits` and `kv_bits` from the numerics requirement (`REQ-NUM-`) or the catalogue's precision;
   - `weight_bits` and `kv_bits` are the stored bits per element, scales included, so they may be fractional: 4-bit weights with a 16-bit scale per group of 32 are 4 + 16 / 32 = 4.5 bits, and an 8-bit embedding or LM head kept beside 4-bit layers raises the average (weight the widths by parameter count and give the arithmetic in `## Assumptions`). A design point that stores weights or the KV cache differently overrides them with its per-point `weight_bits` and `kv_bits` in `perf/arch.toml` (design-space-exploration); this file holds the workload's own format;
   - concurrent loads (decode while a camera stream runs, every network of one video frame) are not summed by the engine: model them as a composite `ops` workload whose operators add up the load per period, and say so;
   - `source` naming the tags or IDs behind the shape; never a blank source.
   - optional `precision` (a key of the engines' `rates` in `perf/arch.toml`, such as `W4A8` or `INT4`; per operator for `ops` workloads) when the workload runs at another rate than the array's own precision, and optional `rate` for a real-time load (frames or inferences per second; decode tokens per second for a decoder), which gives it the duty-cycle metrics `avg_power_w` and `duty_cycle` (design-space-exploration);
   - for each `[[workload.op]]` that the golden model must cover at production size, `dims` with its longest reductions or rows per golden-model class (`conv`, `gemm`, `norm`, `softmax`, `rope`), for example `dims = { conv = 4608, gemm = 2048 }` for a head whose 3x3 convolution reads 512 channels (512 × 3 × 3) and whose fully connected layer reduces over 2048; `npu-perf golden` warns when the golden vectors stop short of them;
4. **Run the analysis.** `npu-perf workload` (MCP: `mcp__plugin_npu_perfmodel__workload`). It validates the file, prints the Operator table with the run ID and records `perf/runs/RUN-<id>.json`. A validation error names the key path; fix the file and run again.
5. **Write `workload-analysis.md`.** Start from `${CLAUDE_SKILL_DIR}/templates/workload-analysis.md`; fill the control table (Document `{{DOC_PREFIX}}-AP-WORKLOAD-ANALYSIS` with the prefix from the project's `CLAUDE.md`, Version `0.1`, Status `Draft`, today, Owner `performance-modeler`) and the first revision row. Paste the run's rows as they are: never retype or round a number by hand, because G3 compares every row with the run (1 % tolerance).
6. **Explain the method and the findings.** Say how decode is modelled (one token at the mean context, prompt plus half the generated tokens), what counts as external traffic, and the two or three facts the architecture must answer: which phase is memory-bound, which operators dominate, how the KV cache grows with context. Every number in prose carries a tag or cites the run.
7. **Check the decode context.** If a requirement names a context length longer than the catalogue's (a KV-cache capacity, `REQ-MEM-`), add a workload at that context so the memory sizing has the worst case, and say so in the assumptions.
8. **Hand off.** The `sweep` run reads the same `perf/model.toml`; `roofline-analysis` and `design-space-exploration` take it from here. If the analysis shows a catalogue target cannot be met by any plausible design point (for example a decode rate that needs more bandwidth than any memory interface offers), tell the chief architect: a frozen requirement changes only through an ECO the user approves.

## Quality checks

```bash
npu-perf check
npu-trace validate docs/architecture-and-plan/architecture/workload-analysis.md
npu-trace evidence docs/architecture-and-plan/architecture/workload-analysis.md
npu-gate check G3
```

- `npu-perf check` exits 1 when a cited run is stale (an input changed after the run) or missing; rerun `npu-perf workload` and paste the new rows and ID.
- G3 `workload_analysis_valid` checks the Operator table, the intensity arithmetic, agreement with the run, a `prefill` and a `decode` row for every decoder workload, and that every catalogue `WL-` has rows or a line under `## Not modelled`.
- `docs_versioned` passes: control table after the H1 and a revision row for the current Version.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row. Numbers that come from `npu-perf` cite their `RUN-` ID instead of a tag. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`, `WL-01`), not by version: versions change at every approval.
- **Decode at the prompt length.** Decode reads the whole KV cache at the current context; modelling it at the prompt length understates its traffic. The engine uses the mean context; a capacity requirement needs the full context as its own workload.
- **Counting only the GEMMs.** Softmax, norms, activations and RoPE add few operations but sit on every layer's critical path; keep their rows so `numerics.md` and the nonlinear engines are sized from them.
- **Nominal instead of stored bits.** A "4-bit" model with group scales and 8-bit embeddings moves 30 % or more above its nominal weight bytes; use the fractional stored width, checked against the released file size.
- **Grouped-query attention ignored.** `kv_heads` smaller than `heads` shrinks the KV cache and its traffic by that ratio; leaving it at the default overstates decode traffic.
- **Hand-typed numbers.** A number that does not match the run fails G3; rounding by hand is the usual cause.
- **Stale runs.** Editing `perf/model.toml` after the run makes the run stale; rerun and update every citing row.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §2, §4.1 (Operator table), §5.1, §5.2, §6 (`workload_analysis_valid`), §7 (`npu-perf`).
- R. Pope et al., "Efficiently scaling transformer inference", MLSys 2023 (prefill versus decode cost, KV cache): https://arxiv.org/abs/2211.05102
- J. Kaplan et al., "Scaling laws for neural language models" (operations per token of a transformer): https://arxiv.org/abs/2001.08361
- MLCommons, MLPerf Inference rules (LLM scenarios, TTFT and TPOT): https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc
- J. Ainslie et al., "GQA: training generalized multi-query transformer models from multi-head checkpoints": https://arxiv.org/abs/2305.13245
