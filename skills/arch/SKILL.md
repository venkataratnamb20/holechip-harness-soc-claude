---
name: arch
description: Use when the user runs /npu:arch to start or resume S4, architecture and performance model - a state-of-the-art survey, workload analysis, three or more candidate architectures scored against the frozen specification, the selected design point proven by roofline and KPI runs with margin, numerics and the golden model, the ISA and the architecture spec. Needs G2 passed. Ends with the G3 check. User-invoked only.
argument-hint: "[--sweep] [focus or notes]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-perf *) Bash(npu-source check *) Bash(npu-source fetch *) Bash(npu-source add *) Bash(npu-source find *) Bash(npu-source text *) Bash(npu-trace validate *) Bash(npu-trace allocation*) Bash(npu-trace evidence *) Bash(npu-lint *) Bash(npu-gate check *) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/architecture-selection/scripts/selection_matrix.py *) mcp__plugin_npu_sources__fetch mcp__plugin_npu_sources__add mcp__plugin_npu_sources__find mcp__plugin_npu_sources__read mcp__plugin_npu_perfmodel__workload mcp__plugin_npu_perfmodel__sweep mcp__plugin_npu_perfmodel__kpi mcp__plugin_npu_perfmodel__golden mcp__plugin_npu_perfmodel__runs mcp__plugin_npu_perfmodel__check mcp__plugin_npu_perfmodel__show
---

# /npu:arch — S4 architecture and performance model

## Purpose

Choose the chip's architecture from the state of the art and prove it meets the frozen specification. S4 is research-led (Phase 2 contract, S4 note): survey published and shipping architectures, analyse what the workloads demand, build at least three candidates from the survey, model and score them against criteria that cite the requirements, select one with an ADR, then prove the selected design point: roofline, KPIs with margin at prefill and decode, numerics and a bit-exact golden model, the ISA and the architecture spec. S4 ends at gate G3 Architecture review. Lead and accountable: `npu:chief-architect`; responsible: `npu:architecture-researcher`, `npu:performance-modeler`, `npu:ml-numerics-engineer`, `npu:compiler-engineer`.

**Other SoCs:** same files and order; workloads use `kind = "ops"`, candidates are SoC organisations, the ISA table lists the programming model's commands, and the golden model covers the SoC's datapaths (for example a crypto core's reference functions).

## Inputs

- Arguments: `$ARGUMENTS` (`--sweep` reruns only the candidate sweep and the KPI proof on an S4 in progress; free text adds focus, for example "pilot tile only").
- `.npu/state.json` via `npu-state show --json`: profile, PDK, pilot, tile, business model, `as_of`, frozen paths, open ECOs.
- Frozen and read only: everything under `docs/product-research/` (the MRD, workload catalogue, SRS, PPA budget, power states, interfaces, target spec sheet, traceability).
- The source pack `docs/research/sources/` and the earlier ADRs in `docs/decisions/`.

## Outputs

| Order | Path | Skill | Owner | Machine table |
| --- | --- | --- | --- | --- |
| 1 | `docs/architecture-and-plan/architecture/sota-survey.md` | architecture-research | architecture-researcher | Reference-architecture, Technique |
| 2 | `perf/model.toml`, `docs/architecture-and-plan/architecture/workload-analysis.md` | transformer-workload-analysis | performance-modeler | Operator |
| 3 | `perf/arch.toml` (and `perf/arch-pilot.toml` for a pilot on another node), `docs/architecture-and-plan/architecture/architecture-selection.md`, the selection ADR | architecture-selection | chief-architect | Selection matrix, Candidate |
| 3 | `docs/architecture-and-plan/architecture/design-space.md`, `docs/architecture-and-plan/architecture/roofline.md` | design-space-exploration, roofline-analysis | performance-modeler | Design-point, Roofline |
| 4 | `docs/architecture-and-plan/architecture/numerics.md`, `model/`, `model/vectors/manifest.toml`, `docs/architecture-and-plan/architecture/golden-model.md` | numerics-quantization, python-golden-model, test-vector-generation | ml-numerics-engineer | Numerics |
| 4 | `docs/architecture-and-plan/architecture/isa.md` | npu-isa-design | compiler-engineer | ISA |
| 4 | `docs/architecture-and-plan/architecture/architecture-spec.md` | architecture-spec-writer | chief-architect | Block, Memory, Partition |
| 4 | `perf/kpis.toml` (and `perf/kpis-pilot.toml` for pilot-scope requirements), `docs/architecture-and-plan/architecture/performance-model.md` | design-space-exploration | performance-modeler | KPI |
| 5 | `docs/architecture-and-plan/allocation.md` | `npu-trace allocation --write` | chief-architect | generated |
| any | `perf/runs/RUN-*.json` | `npu-perf` | — | run records |

Every Markdown file above except the generated `allocation.md` carries the document control table (`<PREFIX>-AP-<FILE>`) and a revision history (`docs_versioned`, checked at G3).

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /npu:init first, or run npu-state show with the Bash tool."`

   If the block shows `command not found`, run `npu-state show` with the Bash tool. If there is no project, stop and suggest `/npu:init`.

2. **Check the entry gate.** Run `npu-state begin S4 --command /npu:arch`. A rerun of an interrupted `/npu:arch` resumes. If it refuses, show the reason and stop: S4 needs G2 passed (`/npu:requirements`, then `/npu:gate G2`); a different active command must finish or be ended (`npu-state end`) first; after G3, S4 is closed and `docs/architecture-and-plan/architecture/**`, `perf/**` and `model/**` change only through an ECO the user approves.

3. **Delegate.** Use the Agent tool with named subagents (not forks) and wait for each result; if one runs in the background, continue only when its report arrives, and do not write its files yourself meanwhile. Common rules for every brief: exact contract §4.1 headers; every Markdown document starts with its H1 and the control table `| Document | Version | Status | Date | Owner |` (ID `<PREFIX>-AP-<FILE>` with the prefix from `CLAUDE.md`, version `0.x`, status `Draft`) and ends with `## Revision history` (`| Version | Date | Author | Change |`, a row matching the version); raise the minor version and add a row on every substantive change; IDs per contract §3; every number tagged `[S#]` (in `## Sources`) or `[A#]` (in `## Assumptions`), or citing the `RUN-` ID it comes from; numbers from `npu-perf` are pasted from the run, never retyped; no `TBD`, `TBC`, `TODO`, `XXX` or lone `?`; run `npu-trace validate <file>` after each file; never run `npu-gate record`, `npu-state begin`/`end` or `npu-state eco`; never write under `.npu/` or `docs/product-research/`; in as-of mode, only sources dated on or before `as_of`. With `--sweep`, skip steps 3.1 and 3.2 and start at 3.3 with the existing survey and workloads.
   1. **Research — `npu:architecture-researcher`** (`subagent_type: "npu:architecture-researcher"`). Brief: user arguments "$ARGUMENTS"; survey published and shipping architectures and techniques for the frozen specification (skill `architecture-research`): at least six references with two or more dataflows, every source pinned with `npu-source` and cited with its page, `n/a` for unknown values, every S2 competitor (`COMP-` row of `competitors.md`) covered by a REF row or under `## Competitor coverage` with what is known of its architecture or why it is a gap, the gap to each key requirement, and findings for the candidates. If `sota-survey.md` already exists from `/npu:arch-research`, refresh it only where the specification or `as_of` calls for it. Report the references, techniques, gaps and recommended candidate directions.
   2. **Workloads — `npu:performance-modeler`.** Brief: write `perf/model.toml` for every workload a `Must` requirement names, run `npu-perf workload`, write `workload-analysis.md` (skill `transformer-workload-analysis`). Report the run ID, each phase's GOP, MB and intensity, and which phases are memory-bound.
   3. **Candidates and selection — `npu:chief-architect`, with `npu:performance-modeler`.** Brief to the chief architect: from the survey's findings and the workload analysis, build at least three candidates (skill `architecture-selection`), each based on `REF-` rows and `TECH-` techniques and mapped to design points; ask the performance modeler to add the points to `perf/arch.toml` with the production node's technology constants, the PPA roots as constraints and per-point overrides (`utilization`, areas, energies, storage bits) derived from each candidate's dataflow and memory analysis, and `regulator_efficiency` when the requirements state power or energy at a supply plane other than the core rail (battery, module input), run `npu-perf sweep`, and write `design-space.md` and `roofline.md` (skills `design-space-exploration`, `dataflow-and-array-sizing`, `roofline-analysis`). When the state has a shuttle or FPGA pilot, the point the pilot builds is marked `Pilot` (at most one), modelled in `perf/arch-pilot.toml` with the pilot PDK's constants when it is on another node. Then score the candidates against criteria that cite `REQ-` IDs, generate the totals with `selection_matrix.py totals --write`, select one with a fallback, mark its design point `Yes` in `design-space.md` (exactly one), and record the selection ADR (skill `decision-record`). Report the candidates, their totals, the selected design point and the ADR.
   4. **Proof.**
      1. **`npu:ml-numerics-engineer`.** Brief: for the selected candidate, write `numerics.md` (formats, accumulators, nonlinear methods and their error bounds, skills `numerics-quantization`, `nonlinear-ops-engine`); create `model/` from the `python-golden-model` template with a function per operation: every ISA operation that transforms data (GEMM, elementwise, pooling, masking, gated multiply, convolution, crypto or DSP modes) has a Numerics row with a golden function and vectors; choose the softmax output width from the longest sequence the requirements name; generate the vectors and `model/vectors/manifest.toml` at the production row lengths, not only short rows, with the row-sum check for probability outputs (skill `test-vector-generation`), run `npu-perf golden`, write `golden-model.md` citing the golden run; fill the Datapath table (bias, zero point, clamp and rounding of every accumulating operation, each naming a golden parameter or `none:` with the reason) and the Accuracy table (one row per `WL-` with the quantised result against its target from an evaluation run or a cited source, or a line under `## No accuracy target`): G3 `numerics_valid` and `accuracy_evidenced` read both. A bit-exact `Must` `REQ-PERF-` verified by Analysis or Simulation (the pilot datapath matches the golden model) is cited in the Req cell of its Numerics row. Report the run ID, the test counts and every operation's measured error against its bound.
      2. **`npu:compiler-engineer`.** Brief: write `isa.md` for the selected architecture (skill `npu-isa-design`): every operator of the workload analysis mapped to an opcode or listed as a host fallback with its cost; every command's block from the Block table (ask the chief architect for block IDs first if `architecture-spec.md` is not written yet); a functional `Must` `REQ-PERF-` verified by Analysis or Simulation (an operator or command the engine must support, a fixed-function block's rate) is cited in the Req cell of the ISA row that provides it; list every data-transforming command for the ML numerics engineer, who gives each a golden function; write the Operands cell after the golden functions exist, so that it names every parameter they read or lists it under `## Operands not carried` with the reason (G3 `isa_operands_complete`). Report the opcode count, any host fallback, and check that each host fallback runs on a block that is on in the S3 power states where the function runs.
      3. **`npu:chief-architect`.** Brief: write `architecture-spec.md` for the selected design point (skills `architecture-spec-writer`, `memory-hierarchy-sizing`, `noc-and-interconnect`): blocks with their `REQ-` IDs, the memory hierarchy, the partition, the block diagram; ADRs for further choices. Report the blocks and any requirement no block carries.
      4. **`npu:performance-modeler`.** Brief: write `perf/kpis.toml` with one KPI per measurable `Must` requirement (targets copied from the SRS, a prefill and a decode KPI for a language model; an exact target `= X` for a requirement that fixes a value, which passes within 0.5 % and needs no margin), run `npu-perf kpi` at the selected point; prove pilot-scope requirements at the `Pilot` point with `perf/kpis-pilot.toml` (`npu-perf kpi --arch perf/arch-pilot.toml --kpis perf/kpis-pilot.toml` on another node); write `performance-model.md`. Every `Must` `REQ-PERF-` verified by Analysis or Simulation needs a KPI row, a Numerics row or an ISA row: list the ones the ML numerics and compiler engineers cover; those verified by Test, Inspection or Demonstration are covered by VP rows at G4; never add a contrived KPI to cite a requirement. State the plane of every power and energy KPI (core rail, or the supply the requirement names through `regulator_efficiency`). If a KPI fails or its margin is below the G3 margin, report it to the chief architect with the numbers; iterate (another design point or candidate, a sweep rerun, updated documents) until every KPI passes with margin, or until the chief architect concludes a frozen target cannot be met: then stop and tell the user an ECO on the requirement is needed.
   5. **Allocation — `npu:chief-architect`.** Brief: run `npu-trace allocation`, fix every unallocated `Must` requirement and dangling `BLK-` with the owners' files, then `npu-trace allocation --write`.

4. **Validate.**

   ```bash
   npu-source check
   npu-perf check
   npu-trace validate docs/architecture-and-plan/architecture/sota-survey.md docs/architecture-and-plan/architecture/architecture-selection.md docs/architecture-and-plan/architecture/workload-analysis.md docs/architecture-and-plan/architecture/roofline.md docs/architecture-and-plan/architecture/design-space.md docs/architecture-and-plan/architecture/performance-model.md docs/architecture-and-plan/architecture/numerics.md docs/architecture-and-plan/architecture/isa.md docs/architecture-and-plan/architecture/architecture-spec.md docs/architecture-and-plan/architecture/golden-model.md
   npu-lint perf/arch.toml perf/kpis.toml
   npu-trace allocation --write
   npu-gate check G3
   ```

   `npu-source check` passes only where the source pack was downloaded: the project commits `sources.toml` but not the files, so on a fresh clone or in CI fetch them again first (`npu-source fetch`) or rely on the manifest. If anything is red, send each failing line to its owner (survey: architecture researcher; selection, architecture spec, allocation: chief architect; workloads, design space, roofline, KPIs, stale runs: performance modeler; numerics, golden model, vectors: ML numerics engineer; ISA: compiler engineer) and re-run, at most three rounds; then report what is still red. `kpis_met` fails on any KPI below the margin; `perf_runs_intact` fails on a stale run (an input changed after the run: rerun and update the citing rows); `frozen_intact` fails if a frozen product-research file changed without an open ECO.

5. **Close.** Run `npu-state end`. Tell the user: files written; references surveyed; the candidates with their totals and the selected design point with its ADR; every KPI with its margin; the golden run's tests and error bounds; the allocation result; the `npu-gate check G3` result; the assumptions they should confirm (technology constants, utilisation, weights); every ADR still `Proposed`, each with its one-line decision, for them to accept or reject (G3 `adrs_decided` fails until the cited ones are `Accepted`; never accept one for them). Then suggest `/npu:gate G3` (default `auto`: they answer the human-judgement items; G3 freezes `docs/architecture-and-plan/architecture/**`, `perf/**` and `model/**`) or `/npu:gate G3 --mode review` for an independent review first.

## Quality checks

```bash
npu-trace evidence docs/architecture-and-plan/architecture   # numbers without a tag, run ID or trace ID
npu-perf runs                                                # every run, with its kind and freshness
npu-perf check
npu-trace allocation
npu-gate check G3
```

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; numbers from `npu-perf` cite their `RUN-` ID. Cite another document by its document ID or a row ID (`DP-03`, `KPI-01`, `REQ-PERF-001`), not by version: versions change at every approval.
- **Selecting before researching.** A design point chosen before the survey and the candidates turns S4 into a justification exercise; G3 checks the survey and the scored comparison.
- **Stale runs.** Any edit to `perf/*.toml` or `model/` after a run makes it stale; rerun and update every row that cites it before the gate.
- **Moving targets.** KPI targets are the SRS numbers. When the model cannot meet one, the answer is another candidate or an ECO the user approves, not a softer target.
- **The selected point in two places.** `architecture-selection.md` (Selected candidate), `design-space.md` (`Yes` row), `perf/kpis.toml` (`point`) and `architecture-spec.md` must name the same `DP-`; the `Pilot` row and `perf/kpis-pilot.toml` (`point`) name the pilot's.
- **Contrived KPIs.** A requirement the model cannot measure (bit-exactness, a supported operator, a core count) is covered by a Numerics or ISA row, or by a VP row at G4 when it is verified by Test, Inspection or Demonstration, not by a KPI such as `macs >= 8` whose margin means nothing.
- **Golden gaps.** A computing command without a golden function, or vectors only at short lengths, passes every automated check and fails G3-H11 at review.
- **Accuracy asserted.** "INT8 loses under one point" without a run or a source is the most common G3 failure: the Accuracy table needs a measured result, a cited one, or a `proxy` row with its fallback, and a `Must` target is never proved by a proxy.
- **A golden model that leaves out what the hardware does.** Bias, zero point, saturation and rounding belong in the golden functions, the Datapath table and the ISA operands together; a term missing from one of the three is a different datapath.
- **Starting S5 early.** `/npu:uarch` refuses while G3 is open, and S5 documents issued before G3 passed fail G4 `issued_after_architecture`.
- After G3 even small changes to the architecture, the model or the golden model need an ECO, so finish the review before recording the gate.

## References

- Phase 2 interface contract (S4 note, §2, §3, §4.1, §5, §6, §7; plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
- Phase 1 contract (§2 versioning, §4 evidence tags, §10 command steps): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
