---
name: harness-setup
description: Use when setting up a new chip project for the npu harness in S0 (called from /npu:init by the cad-engineer), when a project's CLAUDE.md, docs folders, risk-register seed or .gitignore are missing or out of date, or when the user asks how the project is laid out for Claude Code. Scaffolds for Claude Code only.
---

# Harness setup (S0)

## Purpose

Turn an empty or existing folder into a chip project that Claude Code can drive through the npu stages: a project `CLAUDE.md` that states the product kind, pilot, business model, as-of date and tracker, and explains stages, commands, artifact paths, evidence rules and the gate and ECO process; the Phase 1 `docs/` folders; a seeded risk register; and `.gitignore` advice. This is the scaffold half of S0; the tool half is the `eda-env-doctor` skill.

The setup is for Claude Code only, the tool this project uses. Do not create configuration for other agent tools or IDEs.

**Other SoCs:** the scaffold is the same; the `{{KIND}}` placeholder (`SoC` or `IP block` instead of `NLP inference NPU`) carries the difference into the title, the first paragraph and the project facts.

## Inputs

- `.npu/state.json`, created by `npu-state init` before this skill runs. Read `project`, `profile`, `pdk`, `flow`, `pilot`, `business_model` and `as_of` from `npu-state show --json`.
- From the calling brief: the product kind (`NLP inference NPU`, `SoC` or `IP block`; default `NLP inference NPU`) and the tracker (`linear`, `github` or `local`; default `local`).
- `${CLAUDE_SKILL_DIR}/templates/CLAUDE.md`: the project `CLAUDE.md` template with `{{PROJECT}}`, `{{KIND}}`, `{{PROFILE}}`, `{{PDK}}`, `{{FLOW}}`, `{{PILOT}}`, `{{BUSINESS_MODEL}}`, `{{AS_OF}}`, `{{TRACKER}}` and `{{CREATED}}`.
- `${CLAUDE_SKILL_DIR}/templates/gitignore`: lines to append to the project's `.gitignore`.
- `${CLAUDE_PLUGIN_ROOT}/skills/risk-register/templates/risk-register.md`: the risk-register seed.
- Any existing `CLAUDE.md`, `.gitignore` and `docs/` in the project.

## Outputs

| Path | Content |
| --- | --- |
| `CLAUDE.md` | Filled template, or the template merged under an `## npu harness` heading if a `CLAUDE.md` already exists |
| `docs/program/`, `docs/decisions/`, `docs/research/`, `docs/business/`, `docs/competition/`, `docs/requirements/` | Folders, each with an empty `.gitkeep` |
| `docs/program/risk-register.md` | Risk table (contract §4) seeded from the template |
| `.gitignore` | Harness lines appended once (only if missing) |
| `config/toolchain.lock` | Not written here: `npu-state doctor --write-lock` writes it (see `eda-env-doctor`) |

## Procedure

1. **Read the state.** Run `npu-state show --json`. If it fails, stop and report that `npu-state init` must run first; never create `.npu/` files yourself (the guard denies it).
2. **Write `CLAUDE.md`.**
   1. Read `${CLAUDE_SKILL_DIR}/templates/CLAUDE.md`.
   2. Replace each placeholder: `{{PROJECT}}`, `{{PROFILE}}`, `{{PDK}}`, `{{FLOW}}`, `{{PILOT}}`, `{{BUSINESS_MODEL}}` and `{{AS_OF}}` from the state; `{{KIND}}` from the brief; `{{CREATED}}` with today's date (`YYYY-MM-DD`).
   3. `{{TRACKER}}`: one line naming the choice, for example "Linear team NPU (gates as milestones, stage work as issues)", "GitHub Issues in this repository (gates as milestones)" or "local markdown: docs/program/ (status reports and risk register)". Default: the local line.
   4. If no `CLAUDE.md` exists, write the filled template.
   5. If one exists and has no `## npu harness` heading, keep every existing line, then append `## npu harness` followed by the filled template with each heading pushed one level down. Never delete the user's content.
   6. If one exists and already has `## npu harness`, replace only that section.
   7. Check that no placeholder is left: `grep -n '{{' CLAUDE.md` must print nothing.
3. **Create the folders.** `mkdir -p docs/program docs/decisions docs/research docs/business docs/competition docs/requirements`, then `touch` a `.gitkeep` in each.
4. **Seed the risk register.** If `docs/program/risk-register.md` does not exist, copy the risk-register template there and replace `{{PROJECT}}` and `{{CREATED}}`. A seed risk that does not apply (for example the shuttle-deadline risk when the pilot is `fpga` or `none`) is closed, never deleted: set its Status to `Closed`, move the row under `## Closed risks` (same table header) and add the line "RISK-NNN closed at S0: does not apply because <reason>." If the file exists, leave it alone.
5. **Advise on `.gitignore`.** If `.gitignore` lacks the line `.npu/logs/`, append the contents of `${CLAUDE_SKILL_DIR}/templates/gitignore`. Explain to the caller what is committed (`.npu/state.json`, `.npu/gates/`, `.npu/eco/`, `config/`, `docs/`, `CLAUDE.md`) and what is not (logs, compaction snapshots, local settings, PDK installs, NDA data).
6. **Check git.** Run `git rev-parse --show-toplevel` and compare it with the project root (`pwd -P`).
   - Same path: the project is its own repository.
   - Different path: the project sits inside another repository (for example a plugin or monorepo checkout). Report it; the project's history and `.gitignore` then belong to that parent.
   - Error: not a repository.
   In the last two cases do not run `git init`; report the command so the main session can ask the user.
7. **Optional permission rules.** Suggest, but do not write, a project `.claude/settings.json` allow list for the read-only harness commands, so stage commands prompt less:

   ```json
   { "permissions": { "allow": ["Bash(npu-state show *)", "Bash(npu-state context *)", "Bash(npu-trace validate *)", "Bash(npu-trace matrix)", "Bash(npu-gate check *)"] } }
   ```

   Leave `npu-gate record`, `npu-state eco` and `npu-state init --force` out of any allow list: the harness asks the user before each of them on purpose.
8. **Tracker.** Write the tracker line from the brief into `CLAUDE.md` (step 2.3). Gates can map to milestones and stage work to issues in Linear (through its hosted MCP server) or GitHub Issues (through `gh` or the GitHub MCP server). Creating the tracker project is a separate, user-approved step; do not do it here.
9. **Report.** List files written or merged, the git result from step 6, closed seed risks, and any command that needs the user's go-ahead.

## Quality checks

```bash
grep -n '{{' CLAUDE.md docs/program/risk-register.md   # must print nothing
ls docs/program docs/decisions docs/research docs/business docs/competition docs/requirements
git rev-parse --show-toplevel; pwd -P                    # equal when the project is its own repository
npu-trace validate docs/program/risk-register.md
npu-gate check G0
```

`npu-gate check G0` passes only after `npu-state doctor --write-lock` has written `config/toolchain.lock` (see `eda-env-doctor`).

## Pitfalls

- A `CLAUDE.md` at the plugin root is not loaded by Claude Code; this skill writes the project's own `CLAUDE.md`, which is.
- Overwriting a user's `CLAUDE.md` loses their instructions. Always merge.
- Creating `AGENTS.md`, `.cursor/` or other tools' files is out of scope and confuses the source of truth.
- `git rev-parse --is-inside-work-tree` prints `true` inside a parent repository too; compare the top level with the project root instead.
- Deleting a seed risk erases the record that it was considered; close it with the reason.
- `.gitkeep` files are needed because git does not track empty folders; the G1 and G2 checks look for files, not folders, so the folders alone prove nothing.
- Do not put tokens, PDK paths under NDA or licence servers in `CLAUDE.md`; it is committed.

## References

- Claude Code memory and project `CLAUDE.md`: https://code.claude.com/docs/en/memory
- Plugin components (a plugin-root `CLAUDE.md` is not loaded): https://code.claude.com/docs/en/plugins/components
- Phase 1 interface contract (plugin guidance, not a project source): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
