---
name: next
description: Use when the user runs /npu:next to get the single next action for the chip project and the exact command to run, based on the current stage, gate results and failing checks. User-invoked only.
argument-hint: "[what you want to do, optional]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state context *) Bash(npu-gate check *)
---

# /npu:next — recommend the next action

## Purpose

Tell the user the one thing to do next and the command for it, so the stages run in order and no gate is skipped.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS` (optional: what the user wants to do; if it would skip a gate, explain why it has to wait).
- State and context captured below.

## Outputs

A short answer in chat: the recommended command, why, and what it will produce. No files.

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "No harness state here - the next step is /npu:init."`

   !`npu-state context || echo "npu-state context failed."`

2. **Pick the recommendation**, first match wins:

   | Situation | Recommend |
   | --- | --- |
   | No `.npu/state.json` | `/npu:init` (it asks for segment, PDK and shuttle, tile size, tracker, automotive and EDA vendor when they are not passed) |
   | A command is active (`active` not null) | Resume or finish that command; if it was interrupted, rerun it |
   | Stage S0, `npu-gate check G0` red | `/npu:doctor --write-lock` if the lock is missing; otherwise rerun the missing S0 step (`/npu:stage 1` resumes it) |
   | Stage S0, G0 checks green, G0 open | `/npu:gate G0` |
   | G0 passed, `npu-gate check G1 --partial S1` red | `/npu:concept` |
   | S1 partial green, S2 files missing or G1 red | `/npu:compete` |
   | G1 checks green, G1 open | `/npu:gate G1` (default `auto`: you answer the human items; then approve, commit and tag) |
   | G1 passed, G2 red | `/npu:requirements` |
   | G2 checks green, G2 open | `/npu:gate G2` (default `auto`, including the change-control question) or `--mode review` for an independent review first |
   | G2 passed | Main stage 1 is complete; main stage 2 (`/npu:arch`) is not built yet (Phase 2+). Meanwhile: `/npu:status --write`, `/npu:risk review`, `/npu:review <file>` |

   Run `npu-gate check` for the gate in question if the context block does not already show its result.

3. **Answer** in three lines: the command; why (the state fact or failing check that decides it); what it produces and which gate it leads to. If the user's stated wish skips a gate, name the gate that must pass first.

## Quality checks

```bash
npu-state show
npu-state context
npu-gate check G1 --partial S1
```

## Pitfalls

- Recommend exactly one next command; list alternatives only if the user asked.
- Never suggest editing frozen files directly; suggest asking for an ECO (`npu-state eco open --paths ... --reason ...`, run only with the user's approval).

## References

- Phase 1 interface contract (§6 gates, §10 commands): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
