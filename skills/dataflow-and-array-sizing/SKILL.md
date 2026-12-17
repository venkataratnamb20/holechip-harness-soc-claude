---
name: dataflow-and-array-sizing
description: Use when S4 must choose the compute organisation of a candidate - systolic array or vector unit, weight-, output-, input- or row-stationary dataflow, array shape, MAC count, clock and precision - and write it as a design point in perf/arch.toml; or when someone asks how big the MAC array should be, which dataflow suits prefill and decode, or why utilisation is low at batch 1.
when_to_use: Trigger phrases include "dataflow", "systolic array", "weight-stationary", "output-stationary", "row-stationary", "array size", "how many MACs", "utilisation", "PE array".
paths:
  - perf/arch.toml
---

# Dataflow and array sizing (S4)

## Purpose

Size the compute part of each candidate architecture: the dataflow (which operand stays in the processing elements), the array shape and MAC count, the clock and the precision. The result is a `[[point]]` in `perf/arch.toml` per candidate, sized from the workloads' operations and intensities, from what the surveyed architectures do, and from the area and power budgets, so that `design-space-exploration` can model it and `architecture-selection` can score it. Owner: `performance-modeler`; the chief architect decides (contract §8).

**Other SoCs:** for a CPU-, DSP- or crypto-based SoC, the same reasoning sizes cores, SIMD width and clock instead of a MAC array; use dataflow `scalar` or `vector` and keep the method.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `pilot`, `pdk`, `tile`, `profile`.
- `docs/architecture-and-plan/architecture/workload-analysis.md`: operations per phase and the GEMM shapes behind them (prefill matrices have the prompt length as one dimension; decode at batch 1 is matrix-vector).
- `docs/architecture-and-plan/architecture/sota-survey.md`: the Reference-architecture rows (Dataflow, Compute, Precision) and the `dataflow` techniques.
- Frozen, read only: `docs/product-research/requirements/srs.md` (`REQ-PERF-`, `REQ-NUM-`), `docs/product-research/requirements/ppa-budget.md` (area and power for the compute leaves).

## Outputs

`[[point]]` entries in `perf/arch.toml` (contract §5.3: `id`, `dataflow`, `macs`, `clock_mhz`, `sram_kb`, `dram_gbps`, `precision`, `ops_per_mac`, plus the per-point overrides this skill derives: `utilization`, and where the organisation differs `area_per_mac_um2`, `extra_area_mm2`, `energy_per_op_pj`), and, after the sweep, their rows in the Design-point table of `docs/architecture-and-plan/architecture/design-space.md`:

```text
| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
```

Dataflow is one of `weight-stationary`, `output-stationary`, `input-stationary`, `row-stationary`, `vector`, `scalar`, `configurable`, `other`. `configurable` is an array that runs several dataflows (Gemmini: weight- or output-stationary); the Design-point row must say what the cited sweep run says (`dataflow` in `perf/arch.toml`), so a point modelled in one mode names that mode. To the engine it is only a label: two points that differ only in dataflow give identical results unless their overrides differ. A sizing rationale for each point, including the basis of its overrides, goes in the comparison section of design-space.md, with tags, `REF-`/`TECH-` IDs or an import `RUN-`.

## Procedure

1. **Read the state and the workload shapes.** Run `npu-state show --json`. For each phase, note the dominant GEMM shapes (prefill: tokens × hidden by hidden × hidden; decode at batch 1: a vector by a matrix) and the operations per token or per inference.
2. **Pick the candidate dataflows from the survey.** Each candidate in `architecture-selection.md` is based on `REF-` rows and `TECH-` techniques; take the dataflow from them, not from habit:
   - **weight-stationary** keeps weights in the PEs: high reuse on large GEMMs (prefill), poor at matrix-vector decode where each weight is used once per token;
   - **output-stationary** keeps partial sums: good when the reduction dimension is long, flexible tile shapes;
   - **row-stationary** balances reuse of all three operands for convolutions;
   - **vector** units suit decode, element-wise and nonlinear operations, and small batches.
3. **Size the MAC count from the compute-bound phase.** The compute-bound phase (usually prefill) sets the array: MACs ≥ operations of the phase ÷ (2 × clock × utilisation × target time). Take the target time from the requirement (for example time to first token), the clock from the PDK and pilot (a shuttle pilot on an open PDK runs at tens of MHz; a production node at around a GHz), and the utilisation from a cited simulator result or an assumption.
4. **Check the memory-bound phase separately.** Decode on a language model is usually memory-bound: more MACs do not raise it. Do not size the array for decode throughput; size bandwidth and bytes per token (`memory-hierarchy-sizing`). Say so in the rationale.
5. **Choose the array shape.** Square arrays suit large GEMMs; a wide, short array or a vector unit suits matrix-vector work. Check that the common matrix dimensions of the workloads divide into the array without large padding losses; state the expected utilisation per phase.
6. **Turn the dataflow into per-point overrides.** The engine models a dataflow only through numbers, so write the analysis into the point:
   - `utilization`: the fraction of peak this dataflow and array shape reach on the workloads that decide the selection, from a cited simulator or measurement (a surveyed design's reported utilisation, a SCALE-Sim or ZigZag run recorded with `npu-perf import`) or a stated assumption with its arithmetic (padding loss of the common shapes, fill and drain of the array, depthwise layers that use one column in sixteen). One value per point covers every phase; when the phases differ widely, take the one of the phase that decides the KPIs and say so;
   - `area_per_mac_um2` when the PE differs from the `[tech]` default (a wider accumulator, operand registers of an output-stationary PE), `extra_area_mm2` for blocks the candidate adds (a vector unit, a nonlinear engine), `energy_per_op_pj` when the operand movement per MAC differs (a stationary operand saves register-file reads).
   Leave the `[tech]` default where the candidate has no reason to differ: an override without a basis decides the selection by assumption.

7. **Choose the precision.** From the numerics requirement and `numerics.md`: INT8 multipliers with INT4 weights packed two per byte double effective weight bandwidth; set `ops_per_mac` to 2 unless a MAC counts double (for example two INT4 products per multiplier).
8. **Bound by area and power.** Check each point's MAC area and power against the compute leaves of the PPA budget before the sweep; a point that cannot fit is not a candidate. For a fixed `tile`, start from the tile area and size down.
9. **Write the points.** One `[[point]]` per candidate (and neighbours worth comparing), IDs stable once cited, with its overrides. A pilot on another node (an open-PDK shuttle tile) is sized the same way in `perf/arch-pilot.toml`, with that PDK's clock and constants. Then run `npu-perf sweep` through `design-space-exploration`.

## Quality checks

```bash
npu-perf sweep --no-record
npu-trace validate docs/architecture-and-plan/architecture/design-space.md
npu-gate check G3
```

- `npu-perf sweep --no-record` checks `perf/arch.toml` and prints the points without recording a run; record the run once the points are final.
- Every point's dataflow appears in a `REF-` or `TECH-` row of the survey, or the rationale says why it is new.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; run-derived numbers cite their `RUN-` ID. Cite another document by its document ID or a row ID, not by version.
- **Sizing the array for decode.** A memory-bound phase ignores the MAC count; a larger array only adds area and leakage.
- **Peak instead of utilised throughput.** Systolic arrays reach their peak only on large, well-shaped GEMMs; quote the utilisation you assume and where it comes from.
- **Scoring the dataflow by hand only.** Without per-point overrides the sweep shows every dataflow as equal and the matrix carries the whole difference as opinion; put the analysis into `utilization` and the area overrides so the model shows it.
- **A clock from another node.** Open-PDK pilots close timing at a fraction of a production node's clock; use the PDK's own evidence.
- **Ignoring the nonlinear operators.** An array that is fast at GEMM but sends softmax and norms to the host stalls every layer; pair it with the non-GEMM technique of its candidate.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.1 (Design-point table), §5.3.
- V. Sze, Y.-H. Chen, T.-J. Yang and J. Emer, "Efficient processing of deep neural networks: a tutorial and survey", Proc. IEEE 2017 (dataflow taxonomy): https://arxiv.org/abs/1703.09039
- Y.-H. Chen, J. Emer and V. Sze, "Eyeriss: a spatial architecture for energy-efficient dataflow for convolutional neural networks", ISCA 2016: https://doi.org/10.1109/ISCA.2016.40
- H. Kwon et al., "MAESTRO: a data-centric approach to understand reuse, performance, and hardware cost of DNN mappings": https://arxiv.org/abs/1805.02566
- N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017: https://arxiv.org/abs/1704.04760
