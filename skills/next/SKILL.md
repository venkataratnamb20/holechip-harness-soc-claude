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
   | A command is active (`active` not null) | Resume or finish that command; if it was interrupted, rerun it. In main stage 3 several of S6, S7 and S8 may run at once (`npu-state show` prints `Running together: …`): pick by the failing G5 checks in the rows below, and close a finished one by name (`npu-state end S6`, `npu-state end S7` or `npu-state end S8`; a plain `npu-state end` exits 1 and lists them) |
   | Stage S0, `npu-gate check G0` red | `/npu:doctor --write-lock` if the lock is missing; otherwise rerun the missing S0 step (`/npu:stage 1` resumes it) |
   | Stage S0, G0 checks green, G0 open | `/npu:gate G0` |
   | G0 passed, `npu-gate check G1 --partial S1` red | `/npu:concept` |
   | S1 partial green, S2 files missing or G1 red | `/npu:compete` |
   | G1 checks green, G1 open | `/npu:gate G1` (default `auto`: you answer the human items; then approve, commit and tag) |
   | G1 passed, G2 red | `/npu:requirements` |
   | G2 checks green, G2 open | `/npu:gate G2` (default `auto`, including the change-control question) or `--mode review` for an independent review first |
   | G2 passed, `npu-gate check G3` red, no `docs/architecture-and-plan/architecture/sota-survey.md` yet | `/npu:arch` (S4, research-led: it surveys the state of the art, builds and scores at least three candidate architectures against the frozen SRS, selects one with an ADR, then proves it with the performance model, numerics, golden model, ISA and architecture spec). `/npu:arch-research [topic]` only refreshes the survey or researches one topic |
   | G2 passed, S4 started, G3 red | `/npu:arch` again (it resumes); name the failing G3 checks and their owners |
   | G3 checks green, G3 open | `/npu:gate G3` (default `auto`: you answer the human items, including the survey, candidate and selection items; the pass freezes `docs/architecture-and-plan/architecture/**`, `perf/**` and `model/**`) or `--mode review` |
   | G3 passed, `npu-gate check G4` red | `/npu:uarch` (S5: `microarch-spec.md`, `register-map.md` with `rtl/regs/*.rdl` from `skills/register-map/scripts/regmap.py`, `clock-reset.md`, `power-intent.md` with `constraints/upf/top.upf` from `skills/low-power-upf/scripts/upf_draft.py`, `block-budget.md`, `verification-plan.md`, `dft-plan.md`, `pd-plan.md` under `docs/architecture-and-plan/micro-architecture/`); if only the register map or the UPF is red, name the script's `--check` output and the rtl-designer |
   | G4 checks green, G4 open | `/npu:gate G4` (the pass freezes `docs/architecture-and-plan/**`, `constraints/upf/**` and `rtl/regs/*.rdl`) or `--mode review` |
   | G4 passed, S6 not begun, or S6 begun and a G5 check of S6 red (`rtl_plan_valid`, `ip_valid`, `lint_clean`, `waivers_valid`, `cdc_reviewed`, `sdc_valid`, `registers_implemented`, `tile_valid`, `synth_fits`) | `/npu:rtl` (S6: `npu-eda doctor`, the Tiny Tapeout tile for an open-shuttle pilot, register RTL from `regmap.py --emit-sv`, the RTL of every judged block, IP, crossings and `cdc-review.md`, the SDC, lint to zero unwaived findings, the S6 tests, quick synthesis and the tile fit, sign-offs); name the failing checks and their owners |
   | S6 begun, `tests_pass` or `golden_compared` red | `/npu:verify` (S7 starts with the RTL: cocotb benches, bit-exact comparison with the golden vectors, the Test table; `--formal` for the plan's formal rows) |
   | S6 begun, `dft_rules_clean` or `dft_implemented` red | `/npu:dft` (S8: scan-ready RTL with `npu-eda dftcheck`, test mode and access, `dft-implementation.md`) |
   | `npu-gate check G5` green, G5 open | `/npu:gate G5` (the pass freezes `rtl/**`, `pilot/tt/src/**`, `pilot/tt/info.yaml`, `pilot/tt/docs/**`, `constraints/sdc/**`, `eda/config.toml` and `docs/design/**` except `waivers.md`) or `--mode review` |
   | G5 passed | Main stage 3 RTL is frozen; S6 and S8 are closed and S7 continues: `/npu:verify` for the remaining verification-plan rows, which close at G6 (main stage 5, not built yet); main stage 4 (`/npu:synth` and the back end) is not built yet. Meanwhile: `/npu:status --write`, `/npu:risk review`, `/npu:review <file>` |

   Run `npu-gate check` for the gate in question if the context block does not already show its result.

3. **Answer** in three lines: the command; why (the state fact or failing check that decides it); what it produces and which gate it leads to. If the user's stated wish skips a gate, name the gate that must pass first.

## Quality checks

```bash
npu-state show
npu-state context
npu-gate check G1 --partial S1
npu-gate check G3
npu-gate check G4
npu-gate check G5
```

## Pitfalls

- Recommend exactly one next command; list alternatives only if the user asked.
- Do not send the user to `/npu:uarch` before G3 passes: S5 builds on the architecture G3 freezes.
- Do not send the user to `/npu:rtl` before G4 passes, or to `/npu:verify` or `/npu:dft` before S6 has begun; `/npu:verify` and `/npu:dft` may run while `/npu:rtl` is still active (S6, S7 and S8 overlap).
- The Stop hook (`npu-gate exit-check`) checks the S6 share of G5 (`npu-gate check G5 --partial S6`) while S6 is the latest running stage and the whole of G5 for S8; S7 never blocks, because it feeds G6, which is not built.
- Never suggest editing frozen files directly; suggest asking for an ECO (`npu-state eco open --paths ... --reason ...`, run only with the user's approval).

## References

- Phase 1 interface contract (§6 gates, §10 commands): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- Phase 2 interface contract (S4 and S5, G3 and G4): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
- Phase 3 interface contract (S6 to S8, G5): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase3-contract.md`
