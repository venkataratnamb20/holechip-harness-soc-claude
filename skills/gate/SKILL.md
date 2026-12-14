---
name: gate
description: Use when the user runs /npu:gate G0, G1 or G2 to review and record a gate decision. Mode auto records G0 when every check is green and, for gates that freeze files, asks the user the human-judgement items first; review has the independent gate-reviewer score the evidence; approve adds the user's explicit approval before a pass is recorded. User-invoked only.
argument-hint: "<G0|G1|G2> [--mode auto|review|approve] [--waive \"reason\"] [--reopen \"reason\"]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-gate check *)
---

# /npu:gate — review and record a gate

## Purpose

Close a sub-stage with an auditable decision. The automated checks from `config/gates.toml` must be green, and the human-judgement items in the gate's checklist must be judged by someone other than the authors: the independent reviewer (review, approve) or the user (auto mode on a gate that freezes files). The decision goes into `.npu/gates/G<n>.json` through `npu-gate record`, which also freezes the gate's paths, hashes the frozen files and moves the stage on. Follow the `gate-review` skill and its checklists in `${CLAUDE_PLUGIN_ROOT}/skills/gate-review/references/checklists.md`.

**Other SoCs:** identical; the checklist items say how to read them for non-NPU products and for FPGA or no-tape-out pilots.

## Inputs

- Arguments: `$ARGUMENTS`
  - Gate ID: `G0`, `G1` or `G2`. G3 to G12 are not built yet (Phase 2+); the CLI refuses gates with no checks.
  - `--mode auto|review|approve` (also accept `--mode=approve`). Default: the gate's mode shown in the state below.
  - `--waive "reason"`: only if the user typed it.
  - `--reopen "reason"`: re-decide a gate that is already decided; only if the user typed it.
- `.npu/state.json`, `config/gates.toml` (project copy first, else `${CLAUDE_PLUGIN_ROOT}/config/gates.toml`), and the gate's evidence files.

## Outputs

| Output | Written by |
| --- | --- |
| `.npu/gates/G<n>.json` | `npu-gate record` |
| `.npu/state.json`: gate status, `frozen` globs and hashes, `stage` → `next_stage` | `npu-gate record` |
| Verdict and answers shown to the user | this command, from `npu:gate-reviewer` or the user |

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /npu:init first, or run npu-state show with the Bash tool."`

2. **Parse and check the request.**
   1. Read the gate ID and mode from the arguments under Inputs. No gate ID: show the gates and their status from step 1 and ask which one. G3 or later: say it is not built yet (Phase 2+) and stop.
   2. If the gate is already `passed`, `failed` or `waived` and the user did not type `--reopen`, show its record path and stop. With `--reopen`, every record command below adds `--reopen` and puts the user's reason first in `--notes`.
   3. Effective mode = the requested mode, else the gate's configured mode. Modes rank `auto` < `review` < `approve`. If the requested mode is weaker than the configured one, say so and ask the user to confirm the weaker mode before going on; without a clear yes, use the configured mode.
   4. Run `npu-gate check G<n>` and show every line.

3. **Decide by mode.** Every `npu-gate record` call makes the harness ask the user for permission; that prompt is intended, not an error. The user approving the prompt is part of the decision.
   - **auto**:
     - If any check failed: record nothing; list the failing checks and their owners, and stop.
     - **G0** (freezes nothing): run `npu-gate record G0 --decision pass --reviewer auto --mode auto`.
     - **G1, G2** (freeze files): do not record yet. Show the user the gate's required human-judgement items from the checklist, one line each with the evidence path to look at (for G2 this includes change control: after the pass, `docs/requirements/**` and `docs/business/**` change only through an ECO). Ask: "Do these hold? Reply yes to record a pass, or name the items that fail." Only after an explicit yes: `npu-gate record G<n> --decision pass --reviewer "<the name the user gives, else user>" --mode auto --notes "checks green; human items confirmed by <name>"`. If they name failing items, record nothing and list what to fix.
   - **review**: delegate to `npu:gate-reviewer` with the Agent tool (`subagent_type: "npu:gate-reviewer"`, a named subagent with a fresh context, never a fork) and wait for its verdict. Give it only: the gate ID, the mode, the project root, the gate's artifact list from `config/gates.toml`, the state's `as_of`, `pilot` and `business_model`, and the instruction to follow the `gate-review` skill and return the verdict block. Do not pass your own or the authors' reasoning, summaries or opinions. When the verdict arrives, show the user the full verdict block, then record it:

     ```bash
     npu-gate record G<n> --decision <pass|fail> --reviewer gate-reviewer --mode review --notes "<the verdict's NOTES line>"
     ```

     For G2, the reviewer checks that change control is configured; ask the user to confirm they accept it (one line) before recording a pass.
   - **approve**: run the review exactly as above, but record nothing yet. Show the verdict and ask the user plainly: "Approve G<n> and freeze <freeze globs>? Reply yes to record a pass, or no." Only after an explicit yes in their reply:

     ```bash
     npu-gate record G<n> --decision pass --reviewer "<approver: the name the user gives, else user>" --mode approve --notes "<verdict NOTES>; approved by <approver>"
     ```

     If the verdict is `fail`, or the user says no, record `--decision fail` with the verdict notes only if the user agrees; otherwise record nothing.
   - **waive** (only when the user typed `--waive "reason"`): show the failing checks, confirm the user wants to waive them, then `npu-gate record G<n> --decision waive --reviewer "<approver>" --mode <mode> --notes "<reason>"`. Ask `npu:program-manager` to add a `RISK-NNN` for the waived debt.

4. **Handle a refusal.** `npu-gate record` refuses `pass` while any automated check fails (exit 1), and refuses to re-decide a gate that is not open without `--reopen`. Show its message; do not retry with `waive` or `--reopen` unless the user asks. If the user declines the permission prompt, record nothing and say the gate stays open.

5. **Report.** Show `npu-state show` after recording. Say what was recorded, which paths are now frozen, and the next command: after G0 → `/npu:concept`; after G1 → `/npu:requirements`; after G2 → main stage 1 is complete, and main stage 2 (`/npu:arch`) is not built yet (Phase 2+).

## Quality checks

```bash
npu-gate check G0
npu-gate check G1
npu-gate check G2
npu-state show
cat .npu/gates/G1.json       # the record just written, for the gate you ran
```

## Pitfalls

- Never record a pass in approve mode, or in auto mode on G1 or G2, without the user's explicit yes in this conversation; a reviewer verdict is not an approval.
- Auto mode on G1 and G2 still needs the human-judgement items answered; green checks cannot see whether differentiators are agreed or change control is accepted.
- Never let the reviewer see the authors' reasoning: pass paths, not summaries.
- Recording moves the stage and freezes paths. Check the gate ID against step 1 before running `npu-gate record`.
- `--reopen` rewrites history; use it only on the user's request and say what the old decision was.
- Waivers are debt: each one needs a reason, an approver and a follow-up risk.

## References

- `gate-review` skill and checklists: `${CLAUDE_PLUGIN_ROOT}/skills/gate-review/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/gate-review/references/checklists.md`
- Phase 1 interface contract (§5 records, §6 gates, §7 `npu-gate`): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
