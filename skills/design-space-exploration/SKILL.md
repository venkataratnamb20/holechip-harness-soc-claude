---
name: design-space-exploration
description: Use when S4 must turn candidate architectures into design points (MACs, clock, SRAM, DRAM bandwidth, precision, dataflow), sweep them through the performance, power and area model, and prove that the selected point meets every KPI with the G3 margin; when perf/arch.toml, perf/kpis.toml, docs/architecture-and-plan/architecture/design-space.md or performance-model.md is created or edited; or when someone asks which configuration meets the spec, what margin is left, or what a change in array size or bandwidth would do.
when_to_use: Trigger phrases include "design space", "sweep", "design point", "KPI margin", "does it meet the spec", "pilot point", "npu-perf sweep", "npu-perf kpi", "npu-perf import", "Timeloop", "ZigZag", "SCALE-Sim", "LLMCompass".
paths:
  - docs/architecture-and-plan/architecture/design-space.md
  - docs/architecture-and-plan/architecture/performance-model.md
  - perf/arch.toml
  - perf/kpis.toml
---

# Design-space exploration and KPI proof (S4)

## Purpose

Model the candidate architectures as design points, compare them on performance, power and area under the constraints of the PPA budget, and prove that the selected point meets every KPI of the specification with margin. Two documents come out: `design-space.md` (the compared points, one selected for production and at most one for the pilot) and `performance-model.md` (the KPIs at those points, each traced to a `REQ-`). Every number comes from `npu-perf` runs, so G3 can check it. Owner: `performance-modeler`; the chief architect selects the point (contract §8).

The candidates come from `architecture-selection` (built on `sota-survey.md`); `dataflow-and-array-sizing` and `memory-hierarchy-sizing` say how to size each point; this skill runs the model and writes the evidence.

**Other SoCs:** the same files work with `ops` workloads and point-level KPIs (area, power, latency of a use case). A point's own fields describe its main engine as `macs` × `ops_per_mac` at `clock_mhz` (for example cores × operations per cycle); each fixed-function or vector engine (crypto, DSP, ISP, a vector unit) is a `[[point.engine]]` with its own MACs or lanes, clock, rates and utilisation, and its operators select it with `runs` (Model limitations); there is no core-count axis.

## Inputs

- `.npu/state.json` through `npu-state show --json`: `profile`, `pilot`, `pdk`, `tile`, `as_of`.
- Frozen, read only: `docs/product-research/requirements/srs.md` (targets, their `REQ-` IDs and their `[Pilot]`, `[Prod]` or `[Both]` scope), `docs/product-research/requirements/ppa-budget.md` (area and power roots: the constraints), `docs/product-research/requirements/target-spec-sheet.md`.
- `perf/model.toml` and `workload-analysis.md` (a fresh `workload` run).
- `docs/architecture-and-plan/architecture/architecture-selection.md`: the candidates and the design points each maps to; the dataflow analysis behind each point's utilisation (`dataflow-and-array-sizing`).
- Technology constants for each node (area per MAC, SRAM area per KB, energy per operation and per DRAM byte, static power): the production node's for production KPIs, the pilot PDK's for pilot KPIs, from the PDK's documents or the survey's sources, pinned with `npu-source`.
- `${CLAUDE_SKILL_DIR}/templates/arch.toml`, `kpis.toml`, `design-space.md`, `performance-model.md`.

## Outputs

1. `perf/arch.toml` (contract §5.3) and `perf/kpis.toml` (§5.4); for a pilot on another node, `perf/arch-pilot.toml` and `perf/kpis-pilot.toml` (same formats, linted by `npu-lint` like the main files).
2. `docs/architecture-and-plan/architecture/design-space.md`, document `{{DOC_PREFIX}}-AP-DESIGN-SPACE`, with the Design-point table:

```text
| ID | Dataflow | MACs | Clock (MHz) | SRAM (KB) | DRAM (GB/s) | Precision | Peak (TOPS) | Area (mm2) | Power (W) | Selected | Run |
```

   At least three points. Selected is `Yes` on exactly one point (the production point, feasible in its run), `Pilot` on at most one point (the point the shuttle or FPGA pilot builds, also feasible in its run) and `No` on the rest; each row cites the sweep run that evaluated it.
3. `docs/architecture-and-plan/architecture/performance-model.md`, document `{{DOC_PREFIX}}-AP-PERFORMANCE-MODEL`, with the KPI table:

```text
| ID | KPI | Req | Workload | Phase | Target | Model | Unit | Margin (%) | Verdict | Run |
```

   Each row cites a `kpi` run at the `Yes` point or at the `Pilot` point; every Verdict `Pass`, with Margin at or above the G3 `kpi_margin_pct` (exact `= X` targets excepted); a `prefill` and a `decode` row for a language model. Every `Must` `REQ-PERF-` whose SRS Verification is `Analysis` or `Simulation` is covered by a KPI row here, a Numerics row (`numerics.md`) or an ISA row (`isa.md`); `Test`, `Inspection` and `Demonstration` ones are covered by VP rows at G4. The table shows **every** row of each `kpi` run it cites (a row below the margin may not be dropped). A KPI covers or allocates only requirements of the area its unit measures (`tokens/s`, `ms`, `TOPS`: `PERF`; `W`, `mJ/...`, `TOPS/W`: `PWR`; `mm2`: `AREA`; `KB`: `MEM`; `MHz`: `CLK`). An area KPI that cites the requirement of the S3 `Area (production)` root states die area: its unit says `mm2 die`, and the point's area constants include placement (say so in `design-space.md`); the engine's plain `area_mm2` is cell area.

Both documents end with `## Sources`, `## Assumptions` and `## Revision history`.

## Procedure

1. **Read the state, the requirements and the candidates.** Run `npu-state show --json`. List the KPI targets (SRS rows with a number, a comparator and a workload) and the constraints (PPA budget roots for area and power, a fixed `tile` for a shuttle pilot). Split them by scope: `[Prod]` and `[Both]` targets are proven at the production point; pilot-scope (`[Pilot]`) targets at the pilot point, when `pilot` is not `none`.
2. **Write `perf/arch.toml`.** Copy `${CLAUDE_SKILL_DIR}/templates/arch.toml`:
   - `[tech]`: the production node's constants, each traced in `source` to a tag listed in design-space.md (`[S#]` from the PDK or survey, `[A#]` for an estimate with its method); `utilization` from a cited measurement or a stated assumption;
   - **the reference plane of power**: the energy constants give core-rail power and energy. When the requirements state power, energy or current at another plane (a battery at 3.0 V, a module or board rail), set `regulator_efficiency` (`0 < η <= 1`, default 1) to the efficiency of the conversion between that plane and the core rail: the engine divides every power and energy metric by it, so `power_w`, `energy_mj_per_*` and `tops_per_w` are supply-referred and comparable with the targets. For a linear regulator η is about `V_core / V_supply` (1.1 V from 3.0 V: 0.37); for a buck converter take the datasheet efficiency at the load. Tag the value and the topology in design-space.md, and override it per point when candidates differ in their power conversion. A current target is power divided by the supply voltage, at the supply plane. Any KPI on the `supply` plane (step 5) needs `regulator_efficiency` **written** in `[tech]` or at the point, even `1.0` when the constants already include the conversion loss (say so in its tag): the default is the core rail and fails a supply KPI;
   - **engines and precisions** (engine version 2): each fixed-function or vector engine of a candidate (softmax and norm unit, crypto core, DSP) is a `[[point.engine]]` with its `macs` (lanes), `clock_mhz`, `precision`, `rates`, `utilization`, `energy_per_op_pj`, `area_per_mac_um2`, `extra_area_mm2` and `runs` (operator names such as `softmax`, workloads such as `WL-10`, or both, `WL-03:MFCC`; a workload's phase, `WL-01:decode`, or one operator of it, `WL-01:prefill:FFN`, so a decoder's prefill stays on the main array while its decode runs on a GEMV engine; the most specific selector wins, an operator name beating a workload's phase, contract §5.3); a point's `rates` (and an engine's) give its ops per MAC per cycle at other precisions, so a W4A8 or INT4 workload (`precision` in `perf/model.toml`) runs at its own rate. An engine that is another mode of the main array (a GEMV mode, an INT8 attention view of a W4A8 array) states `area_per_mac_um2 = 0`, and a core costed as a whole (AES, a hash) states 0 and its area in `extra_area_mm2`, so neither carries a token area. Tie each engine to the candidate's block in `architecture-selection.md` and tag its figures;
   - `[objective]`: the metric of the first `Must` performance requirement, on its workload, `max` or `min`; one `[[objective.constraint]]` per PPA root (area, power) so infeasible points are marked. A constraint holds the raw requirement value; to make "feasible" mean "passes with the G3 margin", tighten it by `kpi_margin_pct` (an area cap of 25 mm² becomes 22.5) and say so in design-space.md;
   - one `[[point]]` per candidate design point from `architecture-selection.md` (IDs `DP-01`, `DP-02`, … stable once cited), plus an optional `[sweep]` grid around them. Size them with `dataflow-and-array-sizing` and `memory-hierarchy-sizing`;
   - **per-point overrides** where a candidate differs from the `[tech]` defaults: `utilization` (from the dataflow analysis of that point), `area_per_mac_um2`, `area_per_kb_sram_um2`, `area_fixed_mm2`, `extra_area_mm2` (a vector unit, a wider memory PHY), `energy_per_op_pj`, `energy_per_byte_dram_pj`, `static_power_mw`, `regulator_efficiency`, and the storage widths `weight_bits` and `kv_bits`, which may be fractional (`4.5` for 4-bit weights with a 16-bit scale per group of 32). Dataflow is a label to the engine: two dataflows differ in the model only through these overrides, so every override is derived from the dataflow or memory analysis and its basis is written next to the point in design-space.md;
   - **the pilot point** on another node (an open PDK at tens of MHz): its own file `perf/arch-pilot.toml`, with the pilot PDK's `[tech]` and the tile area as the constraint. A pilot on the production node is one more `[[point]]` in `perf/arch.toml`.
3. **Run the sweep.** `npu-perf sweep` (MCP: `mcp__plugin_npu_perfmodel__sweep`), and `npu-perf sweep --arch perf/arch-pilot.toml` for a pilot file. Each records a `sweep` run and prints the Design-point and Roofline tables; `Selected` is `Yes` on the objective's best feasible point, but the chief architect may choose another feasible point (record why in the selection ADR). When every point is memory-bound on the objective they tie and the first in file order wins: choose explicitly.
4. **Write `design-space.md`.** From the template: objective and constraints with their `REQ-` IDs, the Design-point rows pasted from the runs with the architect's choice as the only `Yes` and the pilot's point as the only `Pilot`, a comparison that explains each point's trade-off and the basis of its overrides, and a sensitivity check (the utilisation and the technology constants at their low and high values; say whether the choice holds). Keep each sensitivity case as a file such as `perf/sensitivity/low-utilization.toml` run with `--arch`, so its run stays fresh and citable.
5. **Write `perf/kpis.toml`.** One `[[kpi]]` per measurable `Must` requirement of the SRS (and the `Should` ones worth tracking): `req`, `workload`, `phase`, a metric of contract §5.6, and `target` copied from the acceptance criterion with its comparator. `point` is the `Yes` point.
   - **Plane.** Every power, energy and TOPS/W KPI (`power_w`, `avg_power_w`, `energy_mj_per_token`, `energy_mj_per_inference`, `tops_per_w`) carries `plane = "core"` or `plane = "supply"`, the plane its SRS row states (the NPU or core rail, or the battery, module, chip boundary or board rail). Without it, or on `supply` with a defaulted `regulator_efficiency`, the KPI fails with its reason; a `core` KPI is reported at the core rail whatever η the file sets.
   - **Average power at a real-time rate.** For a frame rate, an audio hop or a reading-speed token rate, give the workload `rate` in `perf/model.toml` and add an `avg_power_w` KPI: active energy at the rate plus static power over the whole period. It fails when the point cannot sustain the rate (`duty_cycle` above 1); a `duty_cycle` KPI (`<= 0.8`) states the headroom.
   - **Exact targets.** A requirement that fixes a value (16 MACs, a 50 MHz clock) takes an exact target `= 16` (`target = "= 16"` in the file): it passes within 0.5 % of the value, its margin is 0 and it is exempt from the G3 margin. Never write `>= 16` for it: a 0 % margin fails the gate.
   - **Not a KPI.** A `Must` `REQ-PERF-` needs a KPI, Numerics or ISA row only when its SRS Verification is `Analysis` or `Simulation`. A bit-exact requirement (the pilot matches the golden model) belongs in a Numerics row with its golden function; a functional one (an operator or a command the engine must support, a fixed-function block's rate) belongs in the ISA row of the command that provides it. A requirement verified by `Test`, `Inspection` or `Demonstration` (a core ISA, a MAC count by inspection, a demonstrated feature) is covered by its VP row at G4 (`verification_planned`), not here. Never invent contrived KPI rows such as `macs >= 8` or a latency KPI attached to a bit-exactness requirement to cite them.
   - **Circular KPIs.** A KPI on `utilization` returns the model's own input on a compute-bound phase; prove it with an `npu-perf import` run instead (Model limitations).
   - **Pilot KPIs.** Pilot-scope requirements go in `perf/kpis-pilot.toml` with `point` = the `Pilot` point and KPI IDs that do not collide with the production file (for example from `KPI-51`).
6. **Run the KPIs.** `npu-perf kpi` (MCP: `mcp__plugin_npu_perfmodel__kpi`), and `npu-perf kpi --arch perf/arch-pilot.toml --kpis perf/kpis-pilot.toml` for the pilot. Each prints the KPI table with margins and verdicts, the reason of every KPI that fails whatever its margin (plane, rate), and exits 1 when any KPI fails.
7. **Iterate until every KPI passes with margin.** A failed or thin KPI goes back to the chief architect with the numbers: change the design point (array, clock, SRAM, bandwidth, precision), choose another candidate, or, when no feasible point can meet a frozen target, raise a `RISK-` and propose an ECO on the requirement to the user. Never loosen a target in `perf/kpis.toml`: the target is the SRS number.
8. **Write `performance-model.md`.** From the template: the operating points, the KPI rows pasted from both runs (each row cites its own run), the margins and the risks they carry (the thinnest margins go to the risk register), the requirements covered by Numerics or ISA rows instead, and the model's limits for this design.
9. **Cross-check with an external tool (recommended before G4)**, as described under Model limitations, and cite the import run where it confirms or corrects the analytical model.
10. **Hand off** the selected point to the chief architect for `architecture-spec.md`, and the run IDs to `/npu:arch` for `npu-trace allocation --write`. Delete superseded run records that nothing cites before G3: G3 freezes `perf/**`.

### Model limitations

The built-in engine is a roofline-level analytical model; say in performance-model.md which of these limits matter for the design:

- **Roofline per operator.** Each operator runs on its engine at `max(GOP / (peak × utilization), MB / DRAM bandwidth)` and a phase takes the sum of its operators' times, so a memory-bound head inside a compute-bound network costs its own time; the phase roofline row (`min(peak × utilization, intensity × DRAM bandwidth)` on the main engine) is an upper bound beside it. Operators run one after another: no overlap between operators or engines, nor with independent masters beside the NPU (an ISP, a video encoder, a CPU: model them as one operator carrying the dominant work and every master's traffic, or by hand), no pipeline fill, no DMA overlap loss, no bank conflicts, no host or synchronisation overhead, no fixed per-token or per-frame latency. Add a fixed overhead the SRS budget names (nonlinear passes, token return) in prose with its arithmetic, and say how much margin it takes. `npu-perf show <RUN> --format json` lists each phase's `operators` with engine, time and bound.
- **The roofline row and `peak_tops` stay at the base rate.** With per-precision `rates`, operators run at their precision's rate but the phase's roofline row and the point's `peak_tops` use the main array's `ops_per_mac`, so `effective_gops` can exceed the row's attainable figure and a peak at another precision (W4A8 TOPS) cannot be a KPI: state it in prose (`macs × rate × clock_mhz / 1e6` TOPS) and close its requirement with an ISA row or an `analysis` VP row.
- **One static power per point.** `static_power_mw` applies to every phase and to the whole `avg_power_w` period, so a duty-cycled always-on state whose idle part has another static power (a listening mode with the NPU clock-gated) is derived by hand or evaluated as its own point.
- **Any byte makes a run stale.** Runs are identified by the bytes of their inputs: a comment or whitespace edit in a perf TOML stales every run that read it. Settle the comments before recording the runs the documents cite.
- **SRAM capacity does not change traffic.** `sram_kb` adds area and leakage only; weights stream once per phase and an `ops` workload's MB is fixed. Model a buffer that avoids spills by giving the point a different workload file (or its own `mb` values) and say so.
- **Engines.** Without `[[point.engine]]` there is one compute engine per point: every operator runs on the point's MAC array at its utilisation. A fixed-function or vector engine (an ISP, AES, a hash core, a softmax unit) needs its own `[[point.engine]]` with its clock, lanes and utilisation, and its operators select it with `runs`; enter its load as `ops` operators in its own operations (cycles × operations per cycle) with the method in `## Assumptions`. All engines share the point's DRAM bandwidth and run one after another. Concurrent workloads are not summed: build a composite `ops` workload (all networks of one frame) or add the bandwidths by hand.
- **Power at the core rail unless told otherwise.** With `regulator_efficiency` absent (1), every power and energy figure is core-rail. A target written at the battery or module plane would look met while the supply sees `1/η` times more, so each KPI states its `plane` and a `supply` KPI fails until the efficiency is written (step 2).
- **Power is the average while busy.** `power_w` is the energy of a phase divided by its run time plus static power, so the same work reads as more power on a faster point. A real-time load (a frame every 33 ms, a 10 ms audio hop) needs a latency KPI (`latency_ms <= 33`), and its average power at the real rate comes from the workload's `rate`: `avg_power_w` = active energy × rate + static power over the whole period, with `duty_cycle` = rate × time per inference (the engine's duty cycle arithmetic, recorded in the run).
- **Detailed tools.** Model the selected point in a cycle-level or mapping tool where one is installed (Timeloop/Accelergy, ZigZag, SCALE-Sim, LLMCompass, ONNXim) and record its output with `npu-perf import --tool <name> --file <output> [--file <output> ...] --input perf/arch.toml --input <tool configuration> --note "<what it shows>"`. The import run pins the files' hashes; cite its `RUN-` ID in prose. It is not a KPI row: when the tool measures a lower utilisation, set the point's `utilization` override to it (basis: the import run), rerun the sweep and the KPIs, and paste the new rows.

## Quality checks

```bash
npu-perf check
npu-trace validate docs/architecture-and-plan/architecture/design-space.md docs/architecture-and-plan/architecture/performance-model.md
npu-trace evidence docs/architecture-and-plan/architecture
npu-lint perf/arch.toml perf/kpis.toml
npu-gate check G3
```

- `npu-trace evidence` walks the directory's Markdown files; `npu-lint` also takes `perf/arch-pilot.toml` and `perf/kpis-pilot.toml`.
- G3 `design_space_valid`: at least three points, one `Yes` and at most one `Pilot`, each feasible in its run, numbers equal to the cited run within 1 %.
- G3 `kpis_met`: each KPI run is at the `Yes` or the `Pilot` point, every row `Pass` with Margin ≥ `kpi_margin_pct` (exact targets within 0.5 %), every `Must` `REQ-PERF-` verified by `Analysis` or `Simulation` covered by a KPI, Numerics or ISA row, prefill and decode rows present for a language model; every row of each cited `kpi` run shown; the `Yes` point clocked at no more than the engine clock and with no more MACs than the MAC-count rows the frozen spec sheet states for the ISA's blocks (`Pilot` point: the pilot rows). The engine clock is the fastest non-interface frequency row whose requirement sits on a block with a data-transforming command (else on any ISA block); an `Interfaces` row such as a SPI or flash clock, and a slower reference or always-on clock, never bind. Raise the clock or the array only through an ECO on the spec, never to buy margin.
- `perf_runs_intact`: no cited run is stale; editing `perf/*.toml` after a run needs a rerun and new rows.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; run-derived numbers cite their `RUN-` ID. Cite another document by its document ID or a row ID (`REQ-PERF-001`, `DP-03`), not by version.
- **Constraints left out.** A sweep without the PPA roots as constraints happily selects a point that the budget cannot hold.
- **Moving the target.** A KPI target that differs from its SRS row hides a failed requirement; G3 reviewers compare them. Converting a unit (Mbit/s to packets/s, µJ to mJ) is not moving it, but say so next to the row.
- **A margin taken from optimism.** The margin is only as good as the technology constants and the utilisation; state their basis and run the sensitivity check.
- **Overrides without a basis.** A per-point `utilization` or area override decides the selection; tie each to the dataflow analysis, a survey row or an import run.
- **Pilot numbers on the production node.** Pilot KPIs use the pilot PDK's constants and clock; production KPIs use the production node's. Mixing them in one `[tech]` makes both wrong.
- **Renumbering design points.** Candidates, roofline rows, KPIs and the architecture spec cite `DP-` IDs; keep them stable and add new points at the end.
- **A single design point.** G3 needs at least three: an exploration compares.

## References

- Contract: `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md` §4.1 (Design-point and KPI tables), §5.3–§5.6, §6 (`design_space_valid`, `kpis_met`), §7.
- A. Parashar et al., Timeloop (ISPASS 2019) and Y. N. Wu et al., Accelergy (ICCAD 2019): https://github.com/NVlabs/timeloop and https://github.com/Accelergy-Project/accelergy
- L. Mei et al., "ZigZag: enlarging joint architecture-mapping design space exploration for DNN accelerators", IEEE TC 2021: https://github.com/KULeuven-MICAS/zigzag
- R. Raj et al., "SCALE-Sim v3: a modular cycle-accurate systolic accelerator simulator": https://github.com/scalesim-project/scale-sim-v3
- H. Zhang et al., "LLMCompass: enabling efficient hardware design for large language model inference", ISCA 2024: https://github.com/PrincetonUniversity/LLMCompass
- H. Ham et al., "ONNXim: a fast, cycle-level multi-core NPU simulator": https://github.com/PSAL-POSTECH/ONNXim
- MLCommons, MLPerf Inference rules: https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc
