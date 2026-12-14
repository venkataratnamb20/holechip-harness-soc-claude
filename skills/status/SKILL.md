---
name: status
description: Use when the user runs /npu:status to see the chip project's current stage, active command, gate results, next-gate blockers, frozen paths and top risks; with --write it saves a weekly status report through the program manager. User-invoked only.
argument-hint: "[--write]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state context *) Bash(npu-gate check *) Bash(npu-trace validate *)
---

# /npu:status — project status

## Purpose

Answer "where are we?" from the harness state, not from memory: stage, gates, what blocks the next gate, and the top risks. With `--write`, produce the weekly status report file. Follows the `status-report` skill.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS` (`--write` saves the report; anything else is ignored).
- The state and context captured below; `.npu/gates/G*.json`; `docs/program/risk-register.md`; `docs/decisions/`.

## Outputs

- Chat summary (default).
- With `--write`: `docs/program/status/<YYYY-MM-DD>.md`, written by `npu:program-manager` from `${CLAUDE_PLUGIN_ROOT}/skills/status-report/templates/status-report.md`.

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - no project here (run /npu:init) or npu-state is not on PATH."`

   !`npu-state context || echo "npu-state context failed."`

   If there is no project, say so, suggest `/npu:init`, and stop.

2. **Next-gate detail.** From the context block, take the next gate and run `npu-gate check G<n>` (use `--partial S1` while the stage is S1). Map each failing check or missing file to its owner: G0 files → cad-engineer; S1 files → product-manager; S2 files → competitive-analyst; PRD, SRS, interfaces, power states, trace → requirements-engineer; PPA budget, spec sheet → chief-architect.

3. **Top risks.** Read `docs/program/risk-register.md`; for each `Open` or `Mitigating` row compute Score = Likelihood × Impact; list the top five with owner and score.

4. **Show the summary** (one screen): stage and active command; a gates table (G0–G2: status, mode, decided date, record path); frozen paths and open ECOs; next-gate blockers with owners; top risks; the single next command (as `/npu:next` would give it).

5. **Write (only with `--write`).** Delegate to `npu:program-manager` (Agent tool, `subagent_type: "npu:program-manager"`): "Write the weekly status report with the status-report skill to `docs/program/status/<today>.md`; do not post it anywhere." Show the path when done.

## Quality checks

```bash
npu-state show
npu-state context
npu-gate check G1       # the next gate shown by npu-state context
npu-trace validate docs/program/risk-register.md
```

## Pitfalls

- Do not restate gate results from earlier in the conversation; the state may have changed. Use the blocks above.
- Status never records or recommends recording a gate as passed; point to `/npu:gate` instead.
- Do not post the report to a tracker unless the user asks.

## References

- `status-report` skill: `${CLAUDE_PLUGIN_ROOT}/skills/status-report/SKILL.md`
