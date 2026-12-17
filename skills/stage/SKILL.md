---
name: stage
description: Use when the user runs /npu:stage N to run one main stage's sub-stages in order, stopping at each gate. Main stage 1 (product research) runs init, concept, compete and requirements; main stage 2 (architecture and plan) runs arch (research-led S4, gate G3) and uarch (S5, gate G4); Main stage 3 (design) runs rtl (S6), verify (S7 starts) and dft (S8), stopping at G5 RTL freeze; each resumes where the project left off. Main stages 4 to 7 are not built yet. User-invoked only.
argument-hint: "<1-7> [notes passed to each sub-stage] [/npu:init flags for a new project]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state context *) Bash(npu-state init *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-state doctor *) Bash(npu-trace validate *) Bash(npu-trace matrix) Bash(npu-trace allocation *) Bash(npu-perf *) Bash(npu-lint *) Bash(npu-eda *) Bash(sby *) Bash(npu-gate check *) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py *) Bash(python3 ${CLAUDE_PLUGIN_ROOT}/skills/low-power-upf/scripts/upf_draft.py *)
---

# /npu:stage — run a main stage

## Purpose

Run a whole main stage without typing each sub-stage command, while keeping every gate as a hard stop. Main stage 1, product research, is S0 → G0 → S1 → S2 → G1 → S3 → G2. Main stage 2, architecture and plan, is S4 → G3 → S5 → G4: S4 surveys the state of the art, selects an architecture from scored candidates and proves it meets the frozen specification; S5 turns it into a micro-architecture. Main stage 3, design, is S6 → S7 starts → S8 → G5: S6 writes the RTL on the open tools (the Tiny Tapeout tile for an open-shuttle pilot), S7 tests it bit-exactly against the golden model from the first block on, S8 makes it scan-ready; G5 freezes the RTL while S7 continues to G6. This command never records a gate: at each gate it stops and hands over to `/npu:gate`. Run it again after the gate passes and it resumes at the next sub-stage.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS`. The first word is the main stage number, `1` to `7`; anything after it is passed as notes to each sub-stage.
- `.npu/state.json` (may not exist yet for stage 1).

## Outputs

The outputs of each sub-stage it runs (see `/npu:init`, `/npu:concept`, `/npu:compete`, `/npu:requirements`, `/npu:arch`, `/npu:uarch`, `/npu:rtl`, `/npu:verify`, `/npu:dft`), and a short progress report naming the gate where it stopped.

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "No harness state yet - stage 1 starts with /npu:init."`

2. **Pick the main stage.** Read the first word of the arguments listed under Inputs.
   - Missing or not `1` to `7`: show the list below and stop.
   - `4` layout and PnR, `5` test and verification, `6` release with GDS, `7` post-silicon validation: tell the user this main stage is not built yet, name its sub-stages and gates from the list, and stop.
   - `1`, `2` or `3`: continue with that stage's resume table in step 3.

   | Main stage | Sub-stages and gates | Status |
   | --- | --- | --- |
   | 1 Product research | S0 (G0), S1, S2 (G1), S3 (G2) | built |
   | 2 Architecture and plan | S4 (G3), S5 (G4) | built |
   | 3 Design | S6 (G5), S8; S7 starts | built |
   | 4 Layout and PnR | S9 (G7), S10, S11 | not built yet |
   | 5 Test and verification | S7 closes (G6) | not built yet |
   | 6 Release with GDS | G8 (approve), S12 | not built yet |
   | 7 Post-silicon validation | S13 (G9), S14 (G10), S15 | not built yet |

3. **Find the resume point** from the state, first match wins. Main stage 1:

   | Condition | Run next | Then |
   | --- | --- | --- |
   | No `.npu/state.json` | S0 (`init`) | stop at G0 |
   | State exists, G0 not passed, `npu-gate check G0` fails | the rest of S0: `npu-state begin S0 --command /npu:init`, then `init` steps 5 to 7 (never re-run `npu-state init`) | stop at G0 |
   | State exists, G0 not passed, `npu-gate check G0` green | nothing | stop at G0 |
   | G0 passed and `npu-gate check G1 --partial S1` fails | S1 (`concept`), then S2 (`compete`) | stop at G1 |
   | G0 passed, partial S1 check green, G1 not passed | S2 (`compete`) | stop at G1 |
   | G1 passed, G2 not passed | S3 (`requirements`) | stop at G2 |
   | G2 passed | nothing | report main stage 1 complete; next is `/npu:stage 2` |

   Main stage 2:

   | Condition | Run next | Then |
   | --- | --- | --- |
   | No state, or G2 not passed | nothing | stop: main stage 1 must finish first (`/npu:stage 1`, then `/npu:gate G2`) |
   | G2 passed, G3 not passed | S4 (`arch`): state-of-the-art survey, workloads, candidates and selection, then the proof (roofline, KPIs, numerics, golden model, ISA, architecture spec) | stop at G3 |
   | G3 passed, G4 not passed | S5 (`uarch`): `microarch-spec.md`, `clock-reset.md`, `power-intent.md` with `constraints/upf/top.upf` (`skills/low-power-upf/scripts/upf_draft.py`), `register-map.md` with `rtl/regs/*.rdl` (`skills/register-map/scripts/regmap.py`), `block-budget.md`, `verification-plan.md`, `dft-plan.md`, `pd-plan.md` | stop at G4 |
   | G4 passed | nothing | report main stage 2 complete; next is `/npu:stage 3` |

   Main stage 3:

   | Condition | Run next | Then |
   | --- | --- | --- |
   | No state, or G4 not passed | nothing | stop: main stage 2 must finish first (`/npu:stage 2`, then `/npu:gate G4`) |
   | G4 passed, G5 not passed | S6 (`rtl`): `npu-eda doctor`, the tile and targets, register RTL, the RTL, IP, crossings, SDC, lint, the S6 tests, quick synthesis, sign-offs; then S7 (`verify`): the remaining plan rows of the implemented blocks and the formal rows; then S8 (`dft`): scan-ready RTL and the DFT implementation | stop at G5 |
   | G5 passed | nothing | report the RTL frozen (the pass closes S6 and S8); S7 continues with `/npu:verify` to G6; main stage 4 is not built yet |

   `/npu:arch` runs the survey itself; `/npu:arch-research` only refreshes it or researches one topic. Tell the user the plan (which sub-stages will run and where it will stop) before starting.

4. **Run each sub-stage** in order. Stage commands are user-invoked only, so you cannot call them as skills. For each one:
   1. Read its command file: `${CLAUDE_PLUGIN_ROOT}/skills/init/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/concept/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/compete/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/requirements/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/arch/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/uarch/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/rtl/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/verify/SKILL.md` or `${CLAUDE_PLUGIN_ROOT}/skills/dft/SKILL.md`.
   2. Follow its `## Procedure` exactly, every step (for `init` that includes asking the missing settings with `AskUserQuestion`). Run its step 1 yourself with the Bash tool (`npu-state show`), because the state-injection line in that file only runs when the user types the command. Wherever that file says `\$ARGUMENTS`, use the notes from this command's arguments (everything after the stage number); for `init`, pass on any `/npu:init` flags the user gave here (`--kind`, `--profile`, `--pdk`, `--pilot`, `--business-model`, `--as-of`, `--tracker`) and otherwise its defaults.
   3. If a sub-stage's entry check (`npu-state begin`) refuses (entry gate open, stage already closed, stage not built, or a different command active), stop and report its reason. A rerun of the same interrupted command resumes.
   4. S1 has no gate, so after `concept` finishes, go straight on to `compete`. If the partial S1 check is still red after the fix rounds, stop instead and report it.
   5. In main stage 3, `rtl`, `verify` and `dft` each begin their own sub-stage (S6, S7, S8 may be active together; `npu-state show` prints `Running together: …`); run them in that order, each to its close step, then stop at G5. Each closes its own stage by name (`npu-state end S6`, `npu-state end S7`, `npu-state end S8`): a plain `npu-state end` exits 1 while several run and lists them. The Stop hook (`npu-gate exit-check`) checks the S6 share of G5 (`--partial S6`) while S6 is the latest running stage and the whole of G5 for S8; S7 never blocks, because it feeds G6.

5. **Stop at the gate.** After the last sub-stage before a gate, stop. Do not run `npu-gate record` and do not review the gate yourself. Tell the user:
   - what ran and the files written;
   - the `npu-gate check G<n>` result;
   - the command to close the gate: `/npu:gate G<n>` (default `auto`; it approves, commits and tags the stage documents on a pass) or `/npu:gate G<n> --mode review` for an independent review;
   - that `/npu:stage <N>` resumes after the gate passes.

## Quality checks

```bash
npu-state show
npu-state context
npu-gate check G0
npu-gate check G1 --partial S1
npu-gate check G1
npu-gate check G2
npu-gate check G3
npu-gate check G4
npu-gate check G5
python3 ${CLAUDE_PLUGIN_ROOT}/skills/register-map/scripts/regmap.py --check   # S5: register map rules
python3 ${CLAUDE_PLUGIN_ROOT}/skills/low-power-upf/scripts/upf_draft.py --check   # S5: UPF agrees with power-intent.md
```

## Pitfalls

- Never cross a gate in one run: the whole point is that a reviewer or the user sees the evidence first.
- Do not try to invoke `/npu:concept` and the others through the Skill tool; they set `disable-model-invocation`, so read and follow their files instead.
- A long run fills the context; if the conversation was compacted mid-stage, check `npu-state show` and resume from the table rather than from memory.
- Main stage 2 is long (S4 delegates to five subagents and records performance runs); run `/npu:stage 2` in a fresh session, and let G3 close before S5 starts: S5 builds on the frozen architecture.
- Main stage 3 runs the EDA tools (`npu-eda lint`, `sim`, `synth`, `dftcheck`); check `npu-eda doctor` first, run `/npu:stage 3` in a fresh session, and expect several fix rounds before G5 is green.

## References

- Phase 1 interface contract (§6 gates, §10 command steps): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- Phase 2 interface contract (S4 research-led flow, §6 G3 and G4): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
- Phase 3 interface contract (S6 to S8, §6 G5): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`
- Harness plan, stage map: `${CLAUDE_PLUGIN_ROOT}/docs/PLAN.md`
