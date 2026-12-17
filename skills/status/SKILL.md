---
name: status
description: Use when the user runs /npu:status to see the chip project's current stage, active command, gate results, next-gate blockers, frozen paths and top risks; with --write it saves a weekly status report through the program manager. User-invoked only.
argument-hint: "[--write]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state context *) Bash(npu-gate check *) Bash(npu-trace validate *) Bash(npu-perf runs *) Bash(npu-perf check *) Bash(npu-eda runs *) Bash(npu-eda check *)
---

# /npu:status — project status

## Purpose

Answer "where are we?" from the harness state, not from memory: stage, gates, what blocks the next gate, and the top risks. In main stage 2 it also shows the selected architecture and design point, the KPI margins and whether the performance runs are fresh; in main stage 3, the latest lint, sim, synthesis and DFT runs, the tile fit and the open waivers. With `--write`, produce the weekly status report file. Follows the `status-report` skill.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS` (`--write` saves the report; anything else is ignored).
- The state and context captured below; `.npu/gates/G*.json`; `docs/program/risk-register.md`; `docs/decisions/`.
- From S5 on: the eight documents under `docs/architecture-and-plan/micro-architecture/`, `constraints/upf/top.upf` and `rtl/regs/*.rdl`.
- From S6 on: `docs/design/` (`rtl-design.md`, `cdc-review.md`, `waivers.md`, `dft-implementation.md`, `tile-integration.md`), `docs/verification/verification-status.md`, `eda/config.toml` and `npu-eda runs` (lint, sim, synth, dftcheck, ttcheck; fresh or stale).
- From S4 on: `docs/architecture-and-plan/architecture/sota-survey.md` (surveyed references), `architecture-selection.md` (the `Selected` candidate), `design-space.md` (the `Yes` design point), `performance-model.md` (KPI margins) and `npu-perf runs` (fresh or stale).

## Outputs

- Chat summary (default).
- With `--write`: `docs/program/status/<YYYY-MM-DD>.md`, written by `npu:program-manager` from `${CLAUDE_PLUGIN_ROOT}/skills/status-report/templates/status-report.md`.

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - no project here (run /npu:init) or npu-state is not on PATH."`

   !`npu-state context || echo "npu-state context failed."`

   If there is no project, say so, suggest `/npu:init`, and stop.

2. **Next-gate detail.** From the context block, take the next gate and run `npu-gate check G<n>` (use `--partial S1` while the stage is S1). Map each failing check or missing file to its owner: G0 files → cad-engineer; S1 files → product-manager; S2 files → competitive-analyst; PRD, SRS, interfaces, power states, trace → requirements-engineer; PPA budget, spec sheet → chief-architect. G3: survey (`sota_survey_valid`) → architecture-researcher (rerun with `/npu:arch-research`); candidates and selection (`selection_valid`), architecture spec, allocation → chief-architect; workload analysis, roofline, design space, KPIs, perf runs → performance-modeler; numerics, golden model → ml-numerics-engineer; ISA → compiler-engineer. G4: micro-architecture spec, register map (`regmap_valid`; `skills/register-map/scripts/regmap.py --check` names the row), clocks and resets, power intent and UPF (`power_intent_valid`; `skills/low-power-upf/scripts/upf_draft.py --check`), block budget → rtl-designer (rerun with `/npu:uarch`); verification plan → dv-engineer; DFT plan → dft-engineer; PD plan → physical-design-engineer. G5: `rtl_plan_valid`, `ip_valid`, `lint_clean`, `waivers_valid`, `cdc_reviewed`, `sdc_valid`, `tile_valid` → rtl-designer (rerun with `/npu:rtl`); `registers_implemented` → compiler-engineer (`regmap.py --check --emit-sv` names the drift); `synth_fits` → physical-design-engineer; `tests_pass`, `golden_compared` → dv-engineer (rerun with `/npu:verify`); formal rows → formal-engineer; `dft_rules_clean`, `dft_implemented` → dft-engineer (rerun with `/npu:dft`); `eda_runs_intact` → the owner of the stale run's document.

3. **Top risks.** Read `docs/program/risk-register.md`; for each `Open` or `Mitigating` row compute Score = Likelihood × Impact; list the top five with owner and score.

4. **Show the summary** (one screen): stage and active command (in main stage 3 the `Running together: …` line of `npu-state show` lists the design stages that run at once; each ends by name, `npu-state end S6`, `npu-state end S7` or `npu-state end S8`); a gates table (G0–G5: status, mode, decided date, record path); from S4 on, one line each for the selected candidate and design point, the smallest KPI margin and the count of stale runs (`npu-perf runs`); from S6 on, one line each for the latest lint, sim, synth and dftcheck runs with their counts and freshness (`npu-eda runs`), the tile's `fill_pct` and `fits`, and the waivers by status; frozen paths and open ECOs; next-gate blockers with owners; top risks; the single next command (as `/npu:next` would give it).

5. **Write (only with `--write`).** Delegate to `npu:program-manager` (Agent tool, `subagent_type: "npu:program-manager"`): "Write the weekly status report with the status-report skill to `docs/program/status/<today>.md`; do not post it anywhere." Show the path when done.

## Quality checks

```bash
npu-state show
npu-state context
npu-gate check G1       # the next gate shown by npu-state context
npu-trace validate docs/program/risk-register.md
npu-perf runs           # from S4: run records, fresh or stale
npu-eda runs            # from S6: EDA run records, fresh or stale
```

## Pitfalls

- Do not restate gate results from earlier in the conversation; the state may have changed. Use the blocks above.
- Status never records or recommends recording a gate as passed; point to `/npu:gate` instead.
- Do not post the report to a tracker unless the user asks.
- A stale run (an input changed after the run) is not evidence: report it as a G3 blocker, not as a KPI result; in main stage 3 a stale lint, sim, synth or dftcheck run is a G5 blocker (`eda_runs_intact`).

## References

- `status-report` skill: `${CLAUDE_PLUGIN_ROOT}/skills/status-report/SKILL.md`
- Phase 2 interface contract (S4 and S5 documents, G3 and G4 checks): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
- Phase 3 interface contract (S6 to S8 documents, EDA runs, G5 checks): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`
