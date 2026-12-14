---
name: stage
description: Use when the user runs /npu:stage N to run one main stage's sub-stages in order, stopping at each gate. Main stage 1 (product research) runs init, concept, compete and requirements, resuming where the project left off; main stages 2 to 7 are not built yet (Phase 2+). User-invoked only.
argument-hint: "<1-7> [notes passed to each sub-stage] [/npu:init flags for a new project]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state context *) Bash(npu-state init *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-state doctor *) Bash(npu-trace validate *) Bash(npu-trace matrix) Bash(npu-gate check *)
---

# /npu:stage — run a main stage

## Purpose

Run a whole main stage without typing each sub-stage command, while keeping every gate as a hard stop. Main stage 1, product research, is S0 → G0 → S1 → S2 → G1 → S3 → G2. This command never records a gate: at each gate it stops and hands over to `/npu:gate`. Run it again after the gate passes and it resumes at the next sub-stage.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS`. The first word is the main stage number, `1` to `7`; anything after it is passed as notes to each sub-stage.
- `.npu/state.json` (may not exist yet for stage 1).

## Outputs

The outputs of each sub-stage it runs (see `/npu:init`, `/npu:concept`, `/npu:compete`, `/npu:requirements`), and a short progress report naming the gate where it stopped.

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "No harness state yet - stage 1 starts with /npu:init."`

2. **Pick the main stage.** Read the first word of the arguments listed under Inputs.
   - Missing or not `1` to `7`: show the list below and stop.
   - `2` architecture and plan, `3` design, `4` layout and PnR, `5` test and verification, `6` release with GDS, `7` post-silicon validation: tell the user this main stage is not built yet (Phase 2+), name its sub-stages and gates from the list, and stop.
   - `1`: continue.

   | Main stage | Sub-stages and gates | Status |
   | --- | --- | --- |
   | 1 Product research | S0 (G0), S1, S2 (G1), S3 (G2) | built |
   | 2 Architecture and plan | S4 (G3), S5 (G4) | not built yet, Phase 2+ |
   | 3 Design | S6 (G5), S8; S7 starts | not built yet, Phase 2+ |
   | 4 Layout and PnR | S9 (G7), S10, S11 | not built yet, Phase 2+ |
   | 5 Test and verification | S7 closes (G6) | not built yet, Phase 2+ |
   | 6 Release with GDS | G8 (approve), S12 | not built yet, Phase 2+ |
   | 7 Post-silicon validation | S13 (G9), S14 (G10), S15 | not built yet, Phase 2+ |

3. **Find the resume point** for main stage 1 from the state, first match wins:

   | Condition | Run next | Then |
   | --- | --- | --- |
   | No `.npu/state.json` | S0 (`init`) | stop at G0 |
   | State exists, G0 not passed, `npu-gate check G0` fails | the rest of S0: `npu-state begin S0 --command /npu:init`, then `init` steps 5 to 7 (never re-run `npu-state init`) | stop at G0 |
   | State exists, G0 not passed, `npu-gate check G0` green | nothing | stop at G0 |
   | G0 passed and `npu-gate check G1 --partial S1` fails | S1 (`concept`), then S2 (`compete`) | stop at G1 |
   | G0 passed, partial S1 check green, G1 not passed | S2 (`compete`) | stop at G1 |
   | G1 passed, G2 not passed | S3 (`requirements`) | stop at G2 |
   | G2 passed | nothing | report main stage 1 complete; main stage 2 (`/npu:arch`) is not built yet (Phase 2+) |

   Tell the user the plan (which sub-stages will run and where it will stop) before starting.

4. **Run each sub-stage** in order. Stage commands are user-invoked only, so you cannot call them as skills. For each one:
   1. Read its command file: `${CLAUDE_PLUGIN_ROOT}/skills/init/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/concept/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/compete/SKILL.md` or `${CLAUDE_PLUGIN_ROOT}/skills/requirements/SKILL.md`.
   2. Follow its `## Procedure` exactly, every step (for `init` that includes asking the missing settings with `AskUserQuestion`). Run its step 1 yourself with the Bash tool (`npu-state show`), because the state-injection line in that file only runs when the user types the command. Wherever that file says `\$ARGUMENTS`, use the notes from this command's arguments (everything after the stage number); for `init`, pass on any `/npu:init` flags the user gave here (`--kind`, `--profile`, `--pdk`, `--pilot`, `--business-model`, `--as-of`, `--tracker`) and otherwise its defaults.
   3. If a sub-stage's entry check (`npu-state begin`) refuses (entry gate open, stage already closed, stage not built, or a different command active), stop and report its reason. A rerun of the same interrupted command resumes.
   4. S1 has no gate, so after `concept` finishes, go straight on to `compete`. If the partial S1 check is still red after the fix rounds, stop instead and report it.

5. **Stop at the gate.** After the last sub-stage before a gate, stop. Do not run `npu-gate record` and do not review the gate yourself. Tell the user:
   - what ran and the files written;
   - the `npu-gate check G<n>` result;
   - the command to close the gate: `/npu:gate G<n>` (default `auto`; it approves, commits and tags the stage documents on a pass) or `/npu:gate G<n> --mode review` for an independent review;
   - that `/npu:stage 1` resumes after the gate passes.

## Quality checks

```bash
npu-state show
npu-state context
npu-gate check G0
npu-gate check G1 --partial S1
npu-gate check G1
npu-gate check G2
```

## Pitfalls

- Never cross a gate in one run: the whole point is that a reviewer or the user sees the evidence first.
- Do not try to invoke `/npu:concept` and the others through the Skill tool; they set `disable-model-invocation`, so read and follow their files instead.
- A long run fills the context; if the conversation was compacted mid-stage, check `npu-state show` and resume from the table rather than from memory.

## References

- Phase 1 interface contract (§6 gates, §10 command steps): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- Harness plan, stage map: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`
