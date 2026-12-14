---
name: gate
description: Use when the user runs /npu:gate G0, G1 or G2 to review, version and record a gate decision. Default mode auto records G0 when every check is green and, for G1 and G2, asks the user the human-judgement items first; review has the independent gate-reviewer score the evidence; approve adds the user's explicit approval. A pass sets the stage documents to Approved, commits them and records the gate, which tags the commit. User-invoked only.
argument-hint: "<G0|G1|G2> [--mode auto|review|approve] [--waive \"reason\"] [--reopen \"reason\"] [--no-tag]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-gate check *) Bash(npu-trace validate *) Bash(git rev-parse *) Bash(git status *)
---

# /npu:gate — review, version and record a gate

## Purpose

Close a sub-stage with an auditable, versioned decision. The automated checks from `config/gates.toml` must be green, and the human-judgement items in the gate's checklist must be judged by someone other than the authors: the user (auto mode on G1 and G2) or the independent reviewer (review, approve). On a pass, the stage's documents become `Approved` at their next major version, they are committed, and `npu-gate record` writes `.npu/gates/G<n>.json` with the document versions and the commit, freezes the gate's paths, hashes the frozen files, moves the stage on and tags the commit `npu/<project>/G<n>`. Follow the `gate-review` skill and its checklists in `${CLAUDE_PLUGIN_ROOT}/skills/gate-review/references/checklists.md`.

**Other SoCs:** identical; the checklist items say how to read them for non-NPU products, FPGA or no-tape-out pilots and automotive projects.

## Inputs

- Arguments: `$ARGUMENTS`
  - Gate ID: `G0`, `G1` or `G2`. G3 to G12 are not built yet (Phase 2+); the CLI refuses gates with no checks.
  - `--mode auto|review|approve` (also accept `--mode=approve`). Default: the gate's mode shown in the state below, `auto` unless the project changed it.
  - `--waive "reason"`, `--reopen "reason"`, `--no-tag`: only if the user typed them.
- `.npu/state.json` (including `automotive`, `pilot`, `tile`, `as_of`), `config/gates.toml` (project copy first, else `${CLAUDE_PLUGIN_ROOT}/config/gates.toml`), and the gate's evidence files.

## Outputs

| Output | Written by |
| --- | --- |
| Stage documents set to `Approved` at the next major version, with a revision row | this command (pass only) |
| Commit `docs(product-research): approve for G<n>` | `git commit` (pass only, in a git work tree) |
| `.npu/gates/G<n>.json` with `doc_versions`, `git` commit and tag | `npu-gate record` |
| `.npu/state.json`: gate status, `frozen` globs and hashes, `stage` → `next_stage` | `npu-gate record` |
| Tag `npu/<project>/G<n>` (`-r<N>` after a reopen) | `npu-gate record` |

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /npu:init first, or run npu-state show with the Bash tool."`

2. **Parse and check the request.**
   1. Read the gate ID and mode from the arguments under Inputs. No gate ID: show the gates and their status from step 1 and ask which one. G3 or later: say it is not built yet (Phase 2+) and stop.
   2. If the gate is already `passed`, `failed` or `waived` and the user did not type `--reopen`, show its record path and stop. With `--reopen`, every record command below adds `--reopen` and puts the user's reason first in `--notes`.
   3. Effective mode = the requested mode, else the gate's configured mode (`auto` by default). Modes rank `auto` < `review` < `approve`. If the requested mode is weaker than the configured one, say so and ask the user to confirm the weaker mode; without a clear yes, use the configured mode.
   4. Run `npu-gate check G<n>` and show every line (it includes `docs_versioned` at G1 and G2, `frozen_intact`, and `automotive_requirements` at G2).

3. **Decide by mode.**
   - **auto**:
     - If any check failed: record nothing; list the failing checks and their owners, and stop.
     - **G0** (freezes nothing): the decision is pass; go to step 4.
     - **G1, G2** (freeze files): show the user the gate's required human-judgement items from the checklist that apply to this project (automotive items only when automotive is on; tile fit only for a shuttle pilot), one line each with the evidence path to look at; for G2 this includes change control (after the pass, `docs/product-research/**` changes only through an ECO). Ask: "Do these hold? Reply yes to approve, version, commit and record a pass, or name the items that fail." Only an explicit yes makes the decision pass, with the user as approver; named failures mean record nothing and list what to fix.
   - **review**: delegate to `npu:gate-reviewer` with the Agent tool (`subagent_type: "npu:gate-reviewer"`, a named subagent with a fresh context, never a fork) and wait for its verdict. Give it only: the gate ID, the mode, the project root, the gate's artifact list from `config/gates.toml`, and the state's `as_of`, `pilot`, `tile`, `automotive` and `business_model`, with the instruction to follow the `gate-review` skill and return the verdict block. Do not pass your own or the authors' reasoning. Show the user the full verdict block. A `fail` verdict is recorded as fail (step 5, no versioning). A `pass` verdict at G2 also needs the user's one-line confirmation that they accept change control; then the decision is pass with `gate-reviewer` as reviewer.
   - **approve**: run the review exactly as above, show the verdict, and ask: "Approve G<n>: set its documents to Approved, commit them, record the pass and freeze <freeze globs>? Reply yes or no." Only an explicit yes makes the decision pass, with the user's name as approver. On no, or a `fail` verdict, record `--decision fail` with the verdict notes only if the user agrees; otherwise record nothing.
   - **waive** (only when the user typed `--waive "reason"`): show the failing checks, confirm the user wants to waive them, skip versioning, and go to step 5 with `--decision waive --notes "<reason>"`. Ask `npu:program-manager` to add a `RISK-NNN` for the waived debt.

4. **Version and commit (pass only).**
   1. Stage documents: G1 — every `.md` under `docs/product-research/concept/` and `docs/product-research/competition/`; G2 — every `.md` under `docs/product-research/requirements/` except the generated `traceability.md`, plus any concept or competition document whose status is no longer `Approved`; G0 — none to approve. Never edit a frozen file here (for example the MRD at G2); a frozen document that is not `Approved` needs an ECO, so report it and stop.
   2. For each stage document: set the control table's Status to `Approved`, Version to the next major (`0.x` → `1.0`, `1.y` → `2.0`) and Date to today; add a `## Revision history` row `| <new version> | <today> | <approver> | Approved for G<n> (<mode>) |`.
   3. Re-check: `npu-trace validate <the edited documents>` and `npu-gate check G<n>` (with `docs_versioned`); fix anything red before going on.
   4. If `git rev-parse --show-toplevel` equals the project root: `git add` the stage documents plus the files the stage produced alongside them (the `.toml` inputs of S1, `docs/program/risk-register.md`, new ADRs; for G0 `CLAUDE.md`, `config/`, `.gitignore`, `.github/workflows/npu-product-research.yaml`, the `.gitkeep` files), then commit only those paths: `git commit -m "docs(product-research): approve for G<n>" -- <paths>`. Git asks for permission as usual. If the commit fails, show the error and ask whether to record anyway (the record then marks the tree dirty). If the project is not its own git repository, skip the commit and say the record will carry no commit or tag.

5. **Record.** Run the record command; the harness asks the user's permission for every `npu-gate record`, and that prompt is intended:

   ```bash
   npu-gate record G<n> --decision <pass|fail|waive> --reviewer "<auto (G0 auto) | the user's name | gate-reviewer>" --mode <mode> --notes "<checks green; human items confirmed by NAME | verdict NOTES | waiver reason>"
   ```

   Add `--reopen` when re-deciding and `--no-tag` only if the user asked. `npu-gate record` refuses `pass` while any automated check fails and refuses to re-decide a gate that is not open without `--reopen`; show its message and do not retry with `waive` or `--reopen` unless the user asks. If the user declines the permission prompt, the gate stays open; say so.

6. **Report.** Show `npu-state show` after recording. Say what was recorded, the document versions, the commit and tag, which paths are now frozen, and that pushing (`git push --follow-tags`) is their call. Next command: after G0 → `/npu:concept`; after G1 → `/npu:requirements`; after G2 → main stage 1 is complete, and main stage 2 (`/npu:arch`) is not built yet (Phase 2+).

## Quality checks

```bash
npu-gate check G0
npu-gate check G1
npu-gate check G2
npu-state show
git log -1 --oneline && git tag --list 'npu/*'     # after a pass in a git repository
cat .npu/gates/G1.json                              # the record just written, for the gate you ran
```

## Pitfalls

- Never record a pass in approve mode, or in auto mode on G1 or G2, without the user's explicit yes in this conversation; a reviewer verdict is not an approval.
- Versioning comes after the decision and before the record: approving documents for a gate that then fails leaves them claiming an approval that never happened.
- Commit only the stage's paths; never sweep the user's unrelated changes into the gate commit.
- Never edit a frozen file during versioning; `frozen_intact` would fail at the next gate.
- Never let the reviewer see the authors' reasoning: pass paths, not summaries.
- Recording moves the stage, freezes paths and tags the commit. Check the gate ID against step 1 first.
- `--reopen` rewrites history; use it only on the user's request and say what the old decision was.
- Waivers are debt: each one needs a reason, an approver and a follow-up risk.

## References

- `gate-review` skill and checklists: `${CLAUDE_PLUGIN_ROOT}/skills/gate-review/SKILL.md`, `${CLAUDE_PLUGIN_ROOT}/skills/gate-review/references/checklists.md`
- Phase 1 interface contract and update 1 (§4 versioning): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`, `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md`
