---
name: gate
description: Use when the user runs /npu:gate G0, G1, G2, G3 or G4 to review, version and record a gate decision. Default mode auto records G0 when every check is green and, for G1 to G4, asks the user the human-judgement items first (an unattended run records them as pending human confirmation); review has the independent gate-reviewer score the evidence; approve adds the user's explicit approval. A pass approves the gate's documents with npu-gate approve-docs, commits the project path, records the gate (which tags the commit) and commits the record. User-invoked only.
argument-hint: "<G0|G1|G2|G3|G4> [--mode auto|review|approve] [--waive \"reason\"] [--reopen \"reason\"] [--no-tag]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-gate check *) Bash(npu-gate approve-docs *) Bash(npu-trace validate *) Bash(npu-trace evidence *) Bash(npu-trace allocation *) Bash(npu-perf check *) Bash(npu-source check *) Bash(git rev-parse *) Bash(git status *)
---

# /npu:gate — review, version and record a gate

## Purpose

Close a sub-stage with an auditable, versioned decision. The automated checks from `config/gates.toml` must be green, and the human-judgement items in the gate's checklist must be judged by someone other than the authors: the user (auto mode on G1 to G4) or the independent reviewer (review, approve). On a pass, `npu-gate approve-docs` sets the gate's versioned documents to `Approved` at their next major version, the project path is committed, `npu-gate record` writes `.npu/gates/G<n>.json` with the document versions and the commit, freezes the gate's paths, hashes the frozen files, moves the stage on and tags the commit `npu/<project>/G<n>`, and the files the record wrote are committed. Follow the `gate-review` skill and its checklists in `${CLAUDE_PLUGIN_ROOT}/skills/gate-review/references/checklists.md`.

**Other SoCs:** identical; the checklist items say how to read them for non-NPU products, FPGA or no-tape-out pilots and automotive projects.

## Inputs

- Arguments: `$ARGUMENTS`
  - Gate ID: `G0` to `G4`. G5 to G12 are not built yet (Phase 3+); the CLI refuses gates with no checks.
  - `--mode auto|review|approve` (also accept `--mode=approve`). Default: the gate's mode shown in the state below, `auto` unless the project changed it.
  - `--waive "reason"`, `--reopen "reason"`, `--no-tag`: only if the user typed them.
- `.npu/state.json` (including `automotive`, `pilot`, `tile`, `as_of`), `config/gates.toml` (project copy first, else `${CLAUDE_PLUGIN_ROOT}/config/gates.toml`), and the gate's evidence files.

## Outputs

| Output | Written by |
| --- | --- |
| The gate's versioned documents at `Approved`, next major version, with a revision row "Approved for G<n>" | `npu-gate approve-docs` (pass only; it never commits) |
| Commit `docs(<project>): approve for G<n>`, limited to the project path | `git commit` (pass only, in any git work tree) |
| `.npu/gates/G<n>.json` with `doc_versions`, `git` commit and tag | `npu-gate record` |
| `.npu/state.json`: gate status, `frozen` globs and hashes, `stage` → `next_stage` | `npu-gate record` |
| Tag `npu/<project>/G<n>` (`-r<N>` after a reopen) on the latest commit that touched the project path | `npu-gate record` |
| Commit `chore(<project>): record G<n>` with the files `record` lists in `to_commit` | `git commit` (in a git work tree) |

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /npu:init first, or run npu-state show with the Bash tool."`

2. **Parse and check the request.**
   1. Read the gate ID and mode from the arguments under Inputs. No gate ID: show the gates and their status from step 1 and ask which one. G5 or later: say it is not built yet (Phase 3+) and stop.
   2. If the gate is already `passed`, `failed` or `waived` and the user did not type `--reopen`, show its record path and stop. With `--reopen`, every record command below adds `--reopen` and puts the user's reason first in `--notes`.
   3. Effective mode = the requested mode, else the gate's configured mode (`auto` by default). Modes rank `auto` < `review` < `approve`. If the requested mode is weaker than the configured one, say so and ask the user to confirm the weaker mode; without a clear yes, use the configured mode.
   4. Run `npu-gate check G<n>` and show every line (it includes `docs_versioned` from G1, `frozen_intact`, `automotive_requirements` at G2, the survey, selection, KPI, run and golden-model checks at G3, and the micro-architecture checks at G4). At G3 and G4 also run `npu-perf check` and `npu-trace allocation`, and at G3 `npu-source check`, and show their summary lines.

3. **Decide by mode.**
   - **auto**:
     - If any check failed: record nothing; list the failing checks and their owners, and stop.
     - When the failure is `adrs_decided` (G3, G4), the owner is the user: show each ADR the check names with its one-line decision and ask "Accept, reject or change?". Only on the user's answer in this conversation edit the record's status line (`Accepted`, the user among the Deciders, today's date), then run the checks again. Never accept a decision to get a gate green; a rejected one goes back to its author with the documents that cite it.
     - `issued_after_architecture` (G4) fails on S5 documents dated before the G3 decision: they were pre-drafted. The authors re-issue them through `/npu:uarch` with the changes G3 asked for; changing only the date is a false record.
     - **G0** (freezes nothing): the decision is pass; go to step 4.
     - **G1 to G4** (freeze files): show the user the gate's required human-judgement items from the checklist that apply to this project (automotive items only when automotive is on; tile fit only for a shuttle pilot), one line each with the evidence path to look at; for G2 this includes change control (after the pass, `docs/product-research/**` changes only through an ECO); for G3 it starts with the research items (survey coverage, pinned and dated sources, genuinely different candidates, criteria that reflect the SRS, the selection ADR) and ends with change control (`docs/architecture-and-plan/architecture/**`, `perf/**` and `model/**` freeze); for G4 it includes features final, ports frozen, registers reviewed for firmware and change control (`docs/architecture-and-plan/**`, `constraints/upf/**` and `rtl/regs/*.rdl` freeze). Ask: "Do these hold? Reply yes to approve, version, commit and record a pass, or name the items that fail." Only an explicit yes makes the decision pass, with the user as approver; named failures mean record nothing and list what to fix.
   - **review**: delegate to `npu:gate-reviewer` with the Agent tool (`subagent_type: "npu:gate-reviewer"`, a named subagent with a fresh context, never a fork) and wait for its verdict. Give it only: the gate ID, the mode, the project root, the gate's artifact list from `config/gates.toml`, and the state's `as_of`, `pilot`, `tile`, `automotive` and `business_model`, with the instruction to follow the `gate-review` skill and return the verdict block. Do not pass your own or the authors' reasoning. Show the user the full verdict block. A `fail` verdict is recorded as fail (step 5, no versioning). A `pass` verdict at G2, G3 or G4 also needs the user's one-line confirmation that they accept change control; then the decision is pass with `gate-reviewer` as reviewer.
   - **approve**: run the review exactly as above, show the verdict, and ask: "Approve G<n>: set its documents to Approved, commit them, record the pass and freeze <freeze globs>? Reply yes or no." Only an explicit yes makes the decision pass, with the user's name as approver. On no, or a `fail` verdict, record `--decision fail` with the verdict notes only if the user agrees; otherwise record nothing.
   - **waive** (only when the user typed `--waive "reason"`): show the failing checks, confirm the user wants to waive them, skip versioning, and go to step 5 with `--decision waive --notes "<reason>"`. Ask `npu:program-manager` to add a `RISK-NNN` for the waived debt.
   - **Unattended runs.** When no user can answer (a scheduled run, an example build, a CI job), use auto mode: it passes on the automated checks only. Record `--reviewer "<role> (unattended)"` (for example `"program-manager (unattended)"`) and list every human-judgement item of the gate in `--notes` as "pending human confirmation". Approve mode needs a person: unattended, it records nothing and says so. A later attended run confirms the pending items or reopens the gate.

4. **Approve, validate and commit (pass only).**
   1. Run `npu-gate approve-docs G<n> --reviewer "<approver>" --dry-run` and show the list. It covers the gate's versioned documents: at G0 the risk register; at G1 every concept and competition document plus the risk register; at G2 every requirements document except the generated `traceability.md`, the risk register, and any concept or competition document edited after G1 (its status is no longer `Approved`); at G3 every S4 document under `docs/architecture-and-plan/architecture/` and the risk register; at G4 every S5 document under `docs/architecture-and-plan/micro-architecture/`, the risk register and any S4 document not approved at its current version (the generated `allocation.md` is never versioned). If it names a problem (for example a frozen document such as the MRD that is not `Approved` needs an ECO), report it and stop. Otherwise run it without `--dry-run`: each document gets `Approved`, the next major version (`0.x` → `1.0`, `1.y` → `2.0`, so a concept document edited after G1 is re-approved at G2 as `2.0`) and a revision row "Approved for G<n>". It never commits and never edits a frozen file.
   2. Re-check: `npu-trace validate` on the approved documents and `npu-gate check G<n>`; fix anything red before going on.
   3. Commit whenever the project is inside any git work tree (`git rev-parse --is-inside-work-tree` prints `true`), whether it is its own repository or nested in another one (for example `examples/<name>` in the plugin repository). `<project path>` is the project root; run git from it and write `.`. Show `git status --short -- <project path>` first; if it lists changes that are not part of the gate, ask the user whether to include them. Then run `git add -- <project path>` and `git commit -m "docs(<project>): approve for G<n>" -- <project path>`, with the project name from the state. Git asks for permission as usual. If the commit fails, show the error and ask whether to record anyway (the record then marks the tree dirty). Outside a git work tree, skip the commits and say the record will carry no commit or tag.

5. **Record.** Run the record command; the harness asks the user's permission for every `npu-gate record`, and that prompt is intended:

   ```bash
   npu-gate record G<n> --decision <pass|fail|waive> --reviewer "<auto (G0 auto) | the user's name | gate-reviewer | <role> (unattended)>" --mode <mode> --notes "<checks green; human items confirmed by NAME | pending human confirmation: ITEMS | verdict NOTES | waiver reason>"
   ```

   Add `--reopen` when re-deciding and `--no-tag` only if the user asked. `npu-gate record` refuses `pass` while any automated check fails and refuses to re-decide a gate that is not open without `--reopen`; show its message and do not retry with `waive` or `--reopen` unless the user asks. If the user declines the permission prompt, the gate stays open; say so. In a project nested in another repository, `record` tags the latest commit that touched the project path and warns if that commit is not HEAD; show the warning.

   Then commit what the record wrote: it prints `to_commit` (`.npu/state.json` and `.npu/gates/G<n>.json`). In a git work tree run `git add -- <to_commit files>` and `git commit -m "chore(<project>): record G<n>" -- <to_commit files>`. The tag stays on the approval commit.

6. **Report.** Show `npu-state show` after recording. Say what was recorded, the reviewer (and any items pending human confirmation), the document versions, the two commits and the tag, which paths are now frozen, and that pushing (`git push --follow-tags`) is their call. Next command: after G0 → `/npu:concept`; after G1 → `/npu:requirements`; after G2 → main stage 1 is complete, next `/npu:arch` (main stage 2, research-led S4); after G3 → `/npu:uarch`; after G4 → main stage 2 is complete, and main stage 3 (`/npu:rtl`) is not built yet (Phase 3+).

## Quality checks

```bash
npu-gate check G0
npu-gate check G1
npu-gate check G2
npu-gate check G3
npu-gate check G4
npu-gate approve-docs G1 --dry-run              # what a pass would approve
npu-trace evidence docs/product-research        # numbers without an evidence tag (G1-H11, G2)
npu-trace evidence docs/architecture-and-plan   # G3-H15, G4-H11
npu-perf check                                  # G3: every cited run fresh
npu-trace allocation                            # G3, G4: allocation complete
npu-state show
git log -2 --oneline -- . && git tag --list 'npu/*'   # after a pass: approval and record commits, tag
cat .npu/gates/G1.json                          # the record just written, for the gate you ran
```

## Pitfalls

- Never record a pass in approve mode, or in attended auto mode on G1 to G4, without the user's explicit yes in this conversation; a reviewer verdict is not an approval. An unattended pass says so in the reviewer name and lists the pending items.
- Approval comes after the decision and before the record: approving documents for a gate that then fails leaves them claiming an approval that never happened.
- Commit only the project path; never sweep the user's unrelated changes (elsewhere in the repository, or outside the gate's files) into the gate commit.
- Never hand-edit versions or revision rows at a gate; `npu-gate approve-docs` handles every versioned document, the risk register included, whatever its section order.
- Never edit a frozen file during approval; `frozen_intact` would fail at the next gate.
- Never let the reviewer see the authors' reasoning: pass paths, not summaries.
- Recording moves the stage, freezes paths and tags the commit. Check the gate ID against step 1 first.
- On a shared branch, the latest commit touching the project path may be someone else's; read the record's warning before pushing.
- `--reopen` rewrites history; use it only on the user's request and say what the old decision was.
- Waivers are debt: each one needs a reason, an approver and a follow-up risk.
- After G3 the golden model (`model/**`) and the performance inputs and runs (`perf/**`) are frozen with the architecture documents: a later fix needs an ECO, a new run and the run ID updated in the documents, or `perf_runs_intact` and `golden_model_verified` fail in `npu-gate ci`.

## References

- `gate-review` skill and checklists: `${CLAUDE_PLUGIN_ROOT}/skills/gate-review/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/gate-review/references/checklists.md`
- Phase 1 interface contract and update 1 (§4 versioning): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`, `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md`
- Phase 2 interface contract (§6 G3 and G4, freeze globs and params): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
