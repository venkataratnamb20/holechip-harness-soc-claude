---
name: roofline-analysis
description: Use when S4 needs to show, for each design point and each workload phase, whether throughput is bound by compute or by memory bandwidth, when docs/architecture-and-plan/architecture/roofline.md is created or edited, when someone asks what limits decode or prefill, where the ridge point is, or whether adding MACs or bandwidth would help.
when_to_use: Trigger phrases include "roofline", "ridge point", "compute-bound", "memory-bound", "attainable GOPS", "operational intensity".
paths:
  - docs/architecture-and-plan/architecture/roofline.md
---

# Roofline analysis (S4)

## Purpose

Place every workload phase of `workload-analysis.md` against every design point of `design-space.md` on the roofline model: attainable throughput is the lower of the compute roof (peak operations per second times achievable utilisation) and the memory roof (operational intensity times DRAM bandwidth). The result says, per design point, which resource limits each phase, so the candidates and the selection spend area and power where they buy throughput. Owner: `performance-modeler` (contract §8). The numbers come from the `sweep` run of `npu-perf sweep`; this skill explains them and draws the conclusions.

**Other SoCs:** the same table works for any throughput engine (a DSP, a crypto core, a CPU cluster): use its peak operations and its memory port bandwidth, and `ops` workloads with phase `single`.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile`, `pilot`, `as_of`.
- `docs/architecture-and-plan/architecture/workload-analysis.md`: the `total` row (GOP, MB, intensity) of every workload phase and its `workload` run.
- `perf/arch.toml` and the latest `sweep` run (`npu-perf runs`): peak GOPS, DRAM bandwidth and the utilisation of every design point.
- `docs/architecture-and-plan/architecture/sota-survey.md`: published peaks and bandwidths of the reference architectures, for a sanity check.
- `${CLAUDE_SKILL_DIR}/templates/roofline.md`.

## Outputs

`docs/architecture-and-plan/architecture/roofline.md`, document `{{DOC_PREFIX}}-AP-ROOFLINE`, Owner `performance-modeler`, with the Roofline table (contract §4.1), exact header:

```text
| Point | Workload | Phase | Peak GOPS | DRAM GB/s | Intensity | Attainable GOPS | Bound | Run |
```

| Column | Rule |
| --- | --- |
| `Point` | A `DP-` ID of the Design-point table |
| `Workload`, `Phase` | As in the Operator table |
| `Peak GOPS`, `DRAM GB/s` | The design point's peak (its own array, the `main` engine, at its base rate) and bandwidth, from the run |
| `Intensity` | The phase's operations per byte, from the run |
| `Attainable GOPS` | min(peak × utilisation, intensity × bandwidth), from the run |
| `Bound` | `memory` when intensity × bandwidth is below peak × utilisation, else `compute` |
| `Run` | The `RUN-` ID of the `sweep` run |

Also a chart (Mermaid `xychart-beta`, or a draw.io figure for detail), `## Sources`, `## Assumptions` and, last, `## Revision history`.

## Procedure

1. **Read the state and the inputs.** Run `npu-state show --json`. Confirm `workload-analysis.md` cites a fresh `workload` run (`npu-perf check`) and that `perf/arch.toml` lists the candidates' design points (written by `design-space-exploration` and `architecture-selection`).
2. **Run the sweep.** `npu-perf sweep` (MCP: `mcp__plugin_npu_perfmodel__sweep`). It prints the Design-point table and the Roofline table with the run ID and records `perf/runs/RUN-<id>.json`. Use `npu-perf show RUN-<id> --format md` to print the tables of an existing run again.
3. **Write `roofline.md`.** Start from `${CLAUDE_SKILL_DIR}/templates/roofline.md`; fill the control table (Document `{{DOC_PREFIX}}-AP-ROOFLINE`, Version `0.1`, Status `Draft`, today, Owner `performance-modeler`) and the first revision row. Paste the Roofline rows unchanged: G3 checks every number against the run (1 %) and the Bound against the arithmetic.
4. **Compute the ridge points.** For each design point, the ridge is peak × utilisation ÷ bandwidth, in operations per byte. Say where each phase sits relative to it, citing the run.
5. **Draw the chart.** One bar chart of attainable GOPS per design point for the phase that sets the main KPI (decode for a language model), or a log-log roofline in draw.io when the review needs it.
6. **Read the operators.** The row is the phase-level roofline; the run's times come from every operator at its own roof and engine (engine version 2), so a memory-bound operator (an LM head, a lane head reading its weights) can dominate a phase whose row says `compute`. `npu-perf show RUN-<id> --format json` lists each roofline entry's `operators` (engine, precision, time, bound) and its `effective_gops` (phase operations over the summed time). The row stays at the main engine's base rate, so `effective_gops` is at most Attainable only while every operator runs on the main array at its `ops_per_mac`: a W4A8 phase at a per-precision rate, or a phase moved to another engine, can show it above Attainable. Then say so and read the bound from the operators (contract §5.3, Known limits). Name in the findings every operator whose bound differs from its phase's and the share of the phase time it takes, citing the run; a phase run on another engine (a crypto or vector engine of `[[point.engine]]`) is read from its operators, not from the main-engine row.
7. **State the findings.** For each phase: which roof binds, and what would move it (more MACs or clock for compute-bound phases; more bandwidth, fewer bytes per token, weight compression, lower weight precision or on-chip residency for memory-bound ones). These findings are inputs to `architecture-selection.md`: a candidate that adds MACs to a memory-bound phase buys nothing for it.
8. **Sanity-check against the survey.** Where a reference architecture publishes a peak and a memory bandwidth, compare its ridge with ours; a large difference needs a sentence (different precision, batch or memory technology).
9. **Hand off** to `design-space-exploration` for the KPI evaluation of the selected point.

## Quality checks

```bash
npu-perf check
npu-trace validate docs/architecture-and-plan/architecture/roofline.md
npu-trace evidence docs/architecture-and-plan/architecture/roofline.md
npu-gate check G3
```

- G3 `roofline_valid` checks the table rules, `Attainable ≤ Peak`, the Bound against the run's utilisation, agreement with the `sweep` run, and that every Point is a design point.
- `perf_runs_intact` fails when the cited run is stale; rerun the sweep and paste the new rows.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; run-derived numbers cite their `RUN-` ID. Cite another document by its document ID or a row ID, not by version.
- **Peak without utilisation.** The compute roof is peak times achievable utilisation; using the bare peak hides how far real GEMMs fall short, especially matrix-vector work at batch 1.
- **One intensity for the whole model.** Use the `total` row of each phase; per-operator intensities explain the result but the roof is set by the phase's total bytes and operations.
- **Bandwidth as marketing peak.** The DRAM bandwidth in `perf/arch.toml` should be the sustained bandwidth; record the efficiency behind it as an assumption.
- **Concluding from one design point.** The point of the analysis is the comparison: always show every candidate's design points.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.1 (Roofline table), §5.3, §6 (`roofline_valid`), §7.
- S. Williams, A. Waterman and D. Patterson, "Roofline: an insightful visual performance model for multicore architectures", CACM 2009: https://doi.org/10.1145/1498765.1498785
- S. Kim et al., "Full stack optimization of transformer inference: a survey" (roofline of prefill and decode): https://arxiv.org/abs/2302.14017
- A. Parashar et al., "Timeloop: a systematic approach to DNN accelerator evaluation", ISPASS 2019: https://github.com/NVlabs/timeloop
