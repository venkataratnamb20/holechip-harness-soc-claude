---
name: init
description: Use when the user runs /npu:init to start S0, harness and program setup, for a new chip project - create the .npu state (product, pilot, business model, as-of date), check tools and write the toolchain lock, write the project CLAUDE.md, create the docs folders, seed the risk register, then check gate G0. User-invoked only.
argument-hint: "[--project NAME] [--kind npu|soc|ip] [--profile edge|client|datacenter|embedded] [--pdk ihp-sg13g2|gf180mcu|sky130|other|none] [--pilot open-shuttle|fpga|commercial-shuttle|none] [--business-model commercial|open-source|academic|internal] [--as-of YYYY-MM-DD] [--tracker linear|github|local] [--flow open] [--force]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state init *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-state doctor *) Bash(npu-trace validate *) Bash(npu-gate check *)
---

# /npu:init — S0 harness and program setup

## Purpose

Create a chip project that the npu harness can drive: project state in `.npu/` that records the product's pilot, business model and research as-of date; a checked toolchain with its lock file; a project `CLAUDE.md`; the Phase 1 `docs/` folders; and a seeded risk register. S0 ends at gate G0 Kickoff. Lead subagent: `npu:cad-engineer`; accountable: program manager.

**Other SoCs:** pass `--kind soc` (or `--kind ip` for a licensable block) and the matching `--profile`, `--pdk` and `--pilot`; the generated `CLAUDE.md` then names the product kind, and the stage skills apply their "Other SoCs" lines.

## Inputs

- Arguments: `$ARGUMENTS`

  | Flag | Values | Default | Goes to |
  | --- | --- | --- | --- |
  | `--project NAME` | lower-case kebab name | current folder name in kebab form | `npu-state init` |
  | `--kind` | `npu`, `soc`, `ip` | `npu` | `CLAUDE.md` only (`NLP inference NPU`, `SoC`, `IP block`) |
  | `--profile` | `edge`, `client`, `datacenter`, `embedded` | `edge` | `npu-state init` |
  | `--pdk` | `ihp-sg13g2`, `gf180mcu`, `sky130`, `other`, `none` | `ihp-sg13g2` | `npu-state init` |
  | `--pilot` | `open-shuttle`, `fpga`, `commercial-shuttle`, `none` | `open-shuttle` | `npu-state init` |
  | `--business-model` | `commercial`, `open-source`, `academic`, `internal` | `commercial` | `npu-state init` |
  | `--as-of` | `YYYY-MM-DD` concept date | today | `npu-state init` |
  | `--tracker` | `linear`, `github`, `local` | `local` | `CLAUDE.md` only |
  | `--flow` | `open` | `open` | `npu-state init` |
  | `--force` | re-create the state over an existing project | off | only if the user typed it |

- The current folder (the project root).

**As-of mode.** A past `--as-of` date (for example re-running a concept from an earlier year, or an evaluation brief) puts the project's research in as-of mode: every research skill uses only sources dated on or before that date, treats it as "today" (deadlines, product availability, benchmark rounds), and records anything that did not exist yet (a benchmark suite, a shuttle, a product) as not available rather than borrowing later facts. The gate reviewer applies the same cut-off.

## Outputs

| Path | Written by |
| --- | --- |
| `.npu/state.json` (with `as_of`, `pilot`, `business_model`), `.npu/gates/`, `.npu/eco/`, `.npu/logs/` | `npu-state init` |
| `config/toolchain.lock` | `npu-state doctor --write-lock` |
| `CLAUDE.md` | `harness-setup` skill (template `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/CLAUDE.md`) |
| `docs/program/`, `docs/decisions/`, `docs/research/`, `docs/business/`, `docs/competition/`, `docs/requirements/` | `harness-setup` |
| `docs/program/risk-register.md` (Risk table) | `harness-setup` from `${CLAUDE_PLUGIN_ROOT}/skills/risk-register/templates/risk-register.md` |

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "No harness state here yet - expected for a new project."`

   If the block says `command not found`, run `npu-state show` with the Bash tool; if that also fails, stop and tell the user the npu plugin's `bin/` is not on `PATH` (suggest `/reload-plugins`).

2. **Create the state and open S0.**
   1. If the block above shows an existing project and `$ARGUMENTS` does not contain `--force`, stop: tell the user the project already exists, show its stage, and suggest `/npu:status`. Never add `--force` yourself; if the user did, the harness asks them to confirm it.
   2. Parse `$ARGUMENTS` for the flags above and apply the defaults. Tell the user the values you will use, including whether the as-of date puts the project in as-of mode. Run:

      ```bash
      npu-state init --project <NAME> --profile <PROFILE> --pdk <PDK> --pilot <PILOT> --business-model <MODEL> --as-of <YYYY-MM-DD> --flow open
      ```

      (append `--force` only if the user typed it). `--kind` and `--tracker` are not CLI flags; keep them for step 3. If the command exits non-zero, show the message and stop.
   3. Run `npu-state begin S0 --command /npu:init`. If it refuses because a different command is active, show which one and ask the user whether to finish it first or end it with `npu-state end`; if it refuses for any other reason, show the reason and stop.

3. **Delegate to `npu:cad-engineer`.** Use the Agent tool with `subagent_type: "npu:cad-engineer"` (a named subagent, not a fork), and wait for its result; if it runs in the background, continue at step 4 only when its report arrives, and do not write its files yourself meanwhile. Brief it with:
   - Project root: the current folder; the values passed to `npu-state init`; product kind (`NLP inference NPU`, `SoC` or `IP block` from `--kind`); tracker choice from `--tracker`.
   - Tasks, in order:
     1. `npu-state doctor --write-lock` and a summary of required and optional tools for this pilot kind (eda-env-doctor skill; the FPGA profile when the pilot is `fpga`).
     2. Write `CLAUDE.md` from `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/CLAUDE.md`, filling every placeholder including kind, pilot, business model, as-of date and the tracker line, and merging with any existing `CLAUDE.md` (harness-setup skill).
     3. Create `docs/program`, `docs/decisions`, `docs/research`, `docs/business`, `docs/competition`, `docs/requirements`, each with a `.gitkeep`.
     4. Seed `docs/program/risk-register.md` from `${CLAUDE_PLUGIN_ROOT}/skills/risk-register/templates/risk-register.md`; close (never delete) seed risks that do not apply to this pilot or business model, with the reason.
     5. Append the harness lines to `.gitignore` from `${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/templates/gitignore` if missing.
     6. Check whether the project root is its own git repository (`git rev-parse --show-toplevel` equals the root).
   - Rules: Claude Code only; no installs, image pulls, `git init` or tracker setup (list the commands instead); never write under `.npu/`; never run `npu-gate record` or `npu-state begin`/`end`; every number in `docs/` tagged `[S#]` or `[A#]`.
   - Report: files written or merged, doctor summary, closed seed risks, git result, `npu-gate check G0` lines, commands needing the user's go-ahead.

4. **Validate.**

   ```bash
   npu-trace validate docs/program/risk-register.md
   npu-gate check G0
   grep -n '{{' CLAUDE.md
   ```

   If a check fails or a placeholder is left, send the failing lines back to `npu:cad-engineer` to fix and re-run, at most three rounds; then report what is still red and why. A missing required tool (Python 3.11 or newer, git) is the user's to fix; explain it with the eda-env-doctor guidance.

5. **Close.** Run `npu-state end`. Tell the user what was created, the product facts recorded (kind, pilot, business model, as-of date, tracker), the doctor summary, the `npu-gate check G0` result, and any commands awaiting their go-ahead (for example `git init`, the container pull). Then suggest `/npu:gate G0` (G0 runs in `review` mode by default; `/npu:gate G0 --mode approve` adds their sign-off). After G0 passes, S1 starts with `/npu:concept`.

## Quality checks

```bash
npu-state show
npu-state show --json        # as_of, pilot, business_model present
npu-state doctor
npu-trace validate docs/program/risk-register.md
npu-gate check G0
grep -n '{{' CLAUDE.md docs/program/risk-register.md    # must print nothing
```

## Pitfalls

- Never pass `--force` unless the user typed it: it overwrites the project state.
- A wrong `--as-of` silently changes what counts as evidence; confirm the date with the user when it is not today.
- `--pdk ihp-sg13g2` with `--pilot fpga` or `none` is contradictory; when the pilot is not a shuttle, suggest `--pdk none` (no tape-out planned) or `other` (a node chosen elsewhere, recorded in an ADR).
- `npu-state doctor` runs on the host; EDA tools inside the IIC-OSIC-TOOLS container show as missing there. That does not block G0.
- Do not record G0 here. `/npu:gate G0` does that, with a reviewer.
- Do not create files for other agent tools; S0 sets up Claude Code only.

## References

- Phase 1 interface contract (§2 paths, §5 state, §6 gates, §7 CLIs, §10 command steps): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
