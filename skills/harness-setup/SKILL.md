---
name: harness-setup
description: Use when setting up a new chip project for the npu harness in S0 (called from /soc:init by the cad-engineer), when a project's CLAUDE.md, docs/product-research folders, risk-register seed, GitHub Actions workflow or .gitignore are missing or out of date, or when the user asks how the project is laid out for Claude Code. Scaffolds CLAUDE.md for Claude Code and a short AGENTS.md for Codex, Cursor and Antigravity.
---

# Harness setup (S0)

## Purpose

Turn an empty or existing folder into a chip project that Claude Code can drive through the npu stages: a project `CLAUDE.md` that records the project settings (product kind, segment, pilot, PDK, shuttle, tile, business model, automotive, EDA vendor preference, as-of date, tracker, CI) and explains stages, commands, artifact paths (layout v2), document versioning, evidence rules and the gate and ECO process; the folders; a seeded, versioned risk register; the GitHub Actions workflow when CI is `github`; and `.gitignore` advice. This is the scaffold half of S0; the tool half is the `eda-env-doctor` skill.

`CLAUDE.md` is for Claude Code; a short `AGENTS.md` points Codex, Cursor and Antigravity at it. Do not create other tools' configuration folders (`.cursor/`, `.codex/`, `.agents/`): the plugin's installer writes those when the user asks for them.

**Other SoCs:** the scaffold is the same; the `{{KIND}}` placeholder (`SoC` or `IP block` instead of `NLP inference NPU`) carries the difference into the title and settings.

## Inputs

- `npu-state show --json` (after `npu-state init`): `project`, `profile` (segment), `pdk`, `shuttle`, `tile`, `pilot`, `business_model`, `automotive`, `eda_vendor`, `tracker`, `ci`, `flow`, `as_of`, `layout_version`.
- From the calling brief: the product kind (`NLP inference NPU`, `SoC` or `IP block`).
- Templates in `${CLAUDE_SKILL_DIR}/templates/`: `CLAUDE.md`, `AGENTS.md`, `gitignore`, `npu-product-research.yaml`.
- `${CLAUDE_PLUGIN_ROOT}/skills/risk-register/templates/risk-register.md`: the risk-register seed.
- Any existing `CLAUDE.md`, `.gitignore`, `.github/workflows/` and `docs/` in the project.

## Outputs

| Path | Content |
| --- | --- |
| `CLAUDE.md` | Filled template, or the template merged under an `## npu harness` heading if a `CLAUDE.md` already exists |
| `AGENTS.md` | Short instructions for Codex, Cursor and Antigravity that defer to `CLAUDE.md`; merged the same way |
| `docs/product-research/concept/`, `docs/product-research/competition/`, `docs/product-research/requirements/`, `docs/program/`, `docs/decisions/`, `docs/research/` | Folders, each with an empty `.gitkeep` |
| `docs/program/risk-register.md` | Control table, Risk table (contract §4), revision history |
| `.github/workflows/npu-product-research.yaml` | Only when `ci` is `github` |
| `.gitignore` | Harness lines appended once (only if missing) |
| `config/toolchain.lock` | Not written here: `npu-state doctor --write-lock` writes it (see `eda-env-doctor`) |

## Procedure

1. **Read the state.** Run `npu-state show --json`. If it fails, stop and report that `npu-state init` must run first; never create `.npu/` files yourself (the guard denies it).
2. **Write `CLAUDE.md`.**
   1. Read `${CLAUDE_SKILL_DIR}/templates/CLAUDE.md`.
   2. Fill the placeholders:

      | Placeholder | Value |
      | --- | --- |
      | `{{PROJECT}}`, `{{FLOW}}`, `{{PILOT}}`, `{{PDK}}`, `{{BUSINESS_MODEL}}`, `{{AS_OF}}`, `{{CI}}`, `{{EDA_VENDOR}}` | state values as stored |
      | `{{SEGMENT}}` | state `profile` |
      | `{{SHUTTLE}}` | state `shuttle`, or `to be chosen in S1` when it is null |
      | `{{TILE}}` | `estimate`, or the fixed size (`2x2 tiles`, `0.5 mm²`) plus `, N slots` when set |
      | `{{AUTOMOTIVE}}` | `on` or `off` |
      | `{{TRACKER_KIND}}` | state `tracker` (`markdown`, `linear` or `github`) |
      | `{{TRACKER}}` | one line for the tracker in use: "Linear (via the Linear MCP connector; team and project chosen with the user)", "GitHub Issues in this repository (via `gh`)" or "Markdown in `docs/program/` (status reports and risk register)" |
      | `{{KIND}}` | product kind from the brief |
      | `{{DOC_PREFIX}}` | the project name upper-cased with every character that is not a letter or digit removed (for `edge-llm-m2`: `EDGELLMM2`) |
      | `{{FIXED_SETTINGS}}` | the settings the owner fixed before S1 (passed to `/soc:init` rather than taken as defaults, or preset for an example build), for example `tile 2x2 (owner), EDA vendor cadence (owner)`; `none` when every setting is a default or an answer to init's questions |
      | `{{CREATED}}` | today, `YYYY-MM-DD` |

   3. If no `CLAUDE.md` exists, write the filled template.
   4. If one exists and has no `## npu harness` heading, keep every existing line, then append `## npu harness` followed by the filled template with each heading pushed one level down. Never delete the user's content.
   5. If one exists and already has `## npu harness`, replace only that section.
   6. Check that no placeholder is left: `grep -n '{{' CLAUDE.md AGENTS.md` must print nothing.
   7. **Write `AGENTS.md`** the same way from `${CLAUDE_SKILL_DIR}/templates/AGENTS.md` (same placeholders; merge under `## npu harness` if the file exists). Codex, Cursor and Antigravity read `AGENTS.md`, not `CLAUDE.md`; it defers to `CLAUDE.md`, which stays the source of truth, so never copy the settings table into it.
3. **Create the folders.** `mkdir -p docs/product-research/concept docs/product-research/competition docs/product-research/requirements docs/program docs/decisions docs/research`, then `touch` a `.gitkeep` in each. Main stage 2's folders (`docs/architecture-and-plan/`, `perf/`, `model/`, `constraints/upf/`) are created by `/soc:arch` and `/soc:uarch` when they write their first file, and main stage 3's (`docs/design/`, `docs/verification/`, `rtl/`, `tb/`, `formal/`, `constraints/sdc/`, `eda/`, and `pilot/tt/` from the Tiny Tapeout template) by `/soc:rtl`, `/soc:verify` and `/soc:dft`; do not create them here.
4. **Seed the risk register.** If `docs/program/risk-register.md` does not exist, copy the risk-register template there and fill `{{PROJECT}}`, `{{DOC_PREFIX}}` and `{{CREATED}}` (control table at version `0.1`, status `Draft`, with a matching revision row). Close, never delete, a seed risk that does not apply (for example the shuttle-deadline risk when the pilot is `fpga` or `none`): set its Status to `Closed`, move the row under `## Closed risks` (same table header) and add "RISK-NNN closed at S0: does not apply because <reason>." Add a seed risk when the settings call for one: a fixed tile size smaller than a credible estimate (owner `chief-architect`), or automotive on (safety-case effort, owner `program-manager`). If the file exists, leave it alone.
5. **CI workflow** (only when `ci` is `github`). Copy `${CLAUDE_SKILL_DIR}/templates/npu-product-research.yaml` to `.github/workflows/npu-product-research.yaml` (create the folder). GitHub runs only the workflows at the repository root, so in a nested project the copy documents the checks but never runs; the parent repository's workflow must run `npu-gate ci --project-dir <project path>` (the plugin repository's `ci.yaml` does this for `examples/`). Do not change the plugin repository or the job steps. Tell the caller that the user can pin the plugin version with the repository variable `NPU_PLUGIN_REF` (a tag or commit; default `main`), and that the workflow runs `npu-gate ci` on every push and pull request once the project is pushed to GitHub. If a workflow with that name exists, leave it and report the difference.
6. **Advise on `.gitignore`.** If `.gitignore` lacks the line `.npu/logs/`, append the contents of `${CLAUDE_SKILL_DIR}/templates/gitignore`; if it has that line but not `.hypothesis/`, append the template's golden-model cache block (Python, pytest, Hypothesis and ruff caches must never land in `model/`, which G3 freezes). An unanchored `runs/` line (older templates wrote one) also ignores `perf/runs/` and `eda/runs/`, so the G3 and G5 run records would never be committed: replace it with the template's `/runs/`, `!perf/runs/` and `!eda/runs/` lines; if a broad `runs/` rule must stay, keep both `!perf/runs/` and `!eda/runs/` after it. Check with `git check-ignore -v perf/runs/RUN-0123456789.json eda/runs/RUN-0123456789.json` (it must print nothing). Explain what is committed (`.npu/state.json`, `.npu/gates/`, `.npu/eco/`, `config/`, `docs/`, `perf/` including `perf/runs/`, `model/`, `constraints/`, `rtl/`, `tb/`, `formal/` sources, `pilot/`, `eda/` including `eda/runs/`, `CLAUDE.md`, `AGENTS.md`, `.github/`) and what is not (logs, compaction snapshots, local settings, the CI's plugin checkout, the source pack's downloaded files, caches, PDK installs, NDA data).
7. **Check git.** Run `git rev-parse --is-inside-work-tree`, then `git rev-parse --show-toplevel` and compare it with the project root (`pwd -P`).
   - Same path: the project is its own repository.
   - Different path: the project is nested in another repository (for example `examples/<name>` in the plugin repository, or a monorepo). Gate commits still work: they are limited to the project path, and the tag goes on the latest commit that touched it. A CI workflow in the project's own `.github/` does not run there (step 5); report that.
   - Error: not a work tree; gates still record, without commits or tags. Do not run `git init`; report the command so the main session can ask the user.
8. **Optional permission rules.** Suggest, but do not write, a project `.claude/settings.json` allow list for the read-only harness commands, so stage commands prompt less:

   ```json
   { "permissions": { "allow": ["Bash(npu-state show *)", "Bash(npu-state context *)", "Bash(npu-trace validate *)", "Bash(npu-trace matrix)", "Bash(npu-trace allocation)", "Bash(npu-gate check *)", "Bash(npu-gate ci *)", "Bash(npu-perf runs *)", "Bash(npu-perf check *)", "Bash(npu-lint *)"] } }
   ```

   Leave `npu-gate record`, `npu-state eco`, `npu-state set`, `npu-state init --force` and `npu-state as-of` out of any allow list: the harness asks the user before each of them on purpose.
9. **Tracker.** The tracker line is in `CLAUDE.md` (step 2). For `linear`, check whether a Linear MCP connector is available in the session and say so; for `github`, check `gh auth status`. Creating a tracker project, milestones or issues is a separate, user-approved step; do not do it here.
10. **Report.** List files written or merged, the git result from step 7, the CI workflow status, closed or added seed risks, and any command that needs the user's go-ahead.

### Projects made before 0.5.0

A project created by plugin 0.4 or older (Phase 1 only) says "S4 onward: not built yet" in its `CLAUDE.md` and lacks the stage-2 rules. Before `/soc:arch`, refresh it from the current templates, keeping the project's own lines (settings, preset notes, tracker):

- **`CLAUDE.md`**: replace the stage table with the template's (S4 `/soc:arch` and S5 `/soc:uarch` rows, the research-led S4 paragraph, `/soc:stage 2`, `/soc:arch-research` and `/soc:sources` in the utility commands); add the template's stage-2 artifact rows (`docs/architecture-and-plan/**`, `perf/model.toml`, `perf/arch.toml`, `perf/kpis.toml`, `perf/runs/RUN-<10 hex>.json`, `model/`, `constraints/upf/top.upf`); add the area `AP` to the document-ID rule; add the stage-2 IDs paragraph; add the evidence rules for `RUN-` IDs and stale runs (`npu-perf check`); and add the freeze rules (G3 freezes the architecture documents, `perf/**` and `model/**`; G4 freezes `docs/architecture-and-plan/**`, `constraints/upf/**` and `rtl/regs/*.rdl`). Copying the template's sections from "Stages and commands" onward, with the placeholders filled, does all of this.
- **`AGENTS.md`**: name `npu-source`, `npu-perf` and `npu-lint` among the CLIs, the `{{DOC_PREFIX}}-AP-<FILE>` IDs, `npu-perf check` for cited runs and `npu-lint` after writing UPF, SystemRDL, HDL, golden-model Python or `perf/*.toml` (the template's "Tools" and "Always" lists).
- **`.gitignore`**: replace `runs/` with `/runs/`, `!perf/runs/` and `!eda/runs/`, and append the cache and source-pack lines (step 6).

Run `grep -n '{{' CLAUDE.md AGENTS.md` afterwards; these files are not frozen, so no ECO is needed.

### Projects made before main stage 3 was built

A project whose `CLAUDE.md` still has the row `| S6 onward | ... | not built yet (Phase 3+) |` predates main stage 3. Before `/soc:rtl`, refresh it from the current templates, keeping the project's own lines:

- **`CLAUDE.md`**: replace the stage table with the template's (S6 `/soc:rtl`, S7 `/soc:verify`, S8 `/soc:dft` rows, G5 RTL freeze, and the main-stage-3 paragraph about `npu-eda doctor` and the Tiny Tapeout tile); add `/soc:stage 3`; add the stage-3 artifact rows (`eda/`, `pilot/tt/`, `rtl/`, `constraints/sdc/`, `docs/design/`, `tb/`, `formal/`, `docs/verification/`); add the areas `DE` and `VE` to the document-ID rule; add the stage-3 IDs paragraph (`IP-NNN`, `WAIV-NNN`, `TEST-NNN`); add the evidence rule for `npu-eda` runs and waivers; replace the G4 freeze sentence with the template's (G4 freezes `docs/architecture-and-plan/**`, `constraints/upf/**` and `rtl/regs/*.rdl`, so S6 can write the generated register RTL beside the SystemRDL) and add the G5 freeze line; add working rule 7. In the settings table, give the Flow row the template's Meaning (open-source tools in main stages 1 to 3). Copying the template's sections from "Stages and commands" onward, with the placeholders filled, does all of this except the Flow row; the project's own lines above that heading stay.
- **`AGENTS.md`**: the template's Tools line for `npu-eda` and `npu-eda doctor`, the two new Never lines (inline lint suppression, edits after G5), and the `-DE-<FILE>` and `-VE-<FILE>` IDs and `npu-eda check` in the Always list. The file has no project content beyond its placeholders, so the filled template replaces it.
- **`.gitignore`**: the simulation and formal outputs never belong in the repository; if the project's file lacks them, add `sim_build/`, `results.xml` and `formal/*_*/` (cocotb build folders, cocotb results, SymbiYosys work folders). The G5 run records in `eda/runs/` are committed: add `!eda/runs/` beside `!perf/runs/`, so that a broad `runs/` rule of the project's own cannot hide them.

These files are not frozen, so no ECO is needed; check with `grep -n '{{' CLAUDE.md AGENTS.md`.

## Quality checks

```bash
grep -n '{{' CLAUDE.md AGENTS.md docs/program/risk-register.md   # must print nothing
ls docs/product-research/concept docs/product-research/competition docs/product-research/requirements docs/program docs/decisions docs/research
git rev-parse --show-toplevel; pwd -P                    # equal when the project is its own repository
test -f .github/workflows/npu-product-research.yaml && echo "CI workflow present"   # when ci = github
npu-trace validate docs/program/risk-register.md
npu-gate check G0
npu-gate ci
```

`npu-gate check G0` passes only after `npu-state doctor --write-lock` has written `config/toolchain.lock` (see `eda-env-doctor`).

## Pitfalls

- A `CLAUDE.md` at the plugin root is not loaded by Claude Code; this skill writes the project's own `CLAUDE.md`, which is.
- Overwriting a user's `CLAUDE.md` or workflow loses their work. Always merge or report.
- `AGENTS.md` only points other tools at `CLAUDE.md` and repeats the never-break rules. Copying settings into it makes two sources of truth. Tool folders such as `.cursor/` come from the plugin's installer, not from this skill.
- v1 folders (`docs/business/`, `docs/competition/`, `docs/requirements/`) belong to old projects only; new projects use `docs/product-research/`.
- `git rev-parse --is-inside-work-tree` prints `true` inside a parent repository too; compare the top level with the project root instead.
- Deleting a seed risk erases the record that it was considered; close it with the reason.
- The workflow needs the project on GitHub to run; writing it locally does nothing until the user pushes.
- Do not put tokens, PDK paths under NDA or licence servers in `CLAUDE.md` or the workflow; both are committed.

## References

- Tiny Tapeout `ttsky-verilog-template` workflows (gds, docs, test, fpga), the model for the CI template: https://github.com/TinyTapeout/ttsky-verilog-template
- GitHub Actions variables (`vars` context) and job summaries (`GITHUB_STEP_SUMMARY`): https://docs.github.com/en/actions/learn-github-actions/variables
- Claude Code project `CLAUDE.md`: https://code.claude.com/docs/en/memory
- Phase 1 interface contract and update 1, Phase 2 contract (plugin guidance, not project sources): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`, `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-update-1.md`, `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
