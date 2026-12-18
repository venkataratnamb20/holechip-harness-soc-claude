---
name: doctor
description: Use when the user runs /soc:doctor to check the harness environment - Python, git, the optional open EDA tools and the optional stage-2 tools (lint hooks, golden-model tests, PeakRDL, performance engines) - explain what blocks gate G0 and what can wait, and with --write-lock refresh config/toolchain.lock. User-invoked only.
argument-hint: "[--write-lock]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state doctor *) Bash(npu-lint --tools *) Bash(npu-gate check *) Bash(git check-ignore *)
---

# /soc:doctor — environment health check

## Purpose

Tell the user whether the harness can run here and what to install before later stages, without installing anything unasked. Follows the `eda-env-doctor` skill; fixes go through `soc:cad-engineer`.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS` (`--write-lock` rewrites `config/toolchain.lock` with the versions found).
- The doctor output captured below; `config/toolchain.lock` if it exists.

## Outputs

- Chat explanation.
- With `--write-lock`: `config/toolchain.lock`, written by `npu-state doctor --write-lock`.

## Procedure

1. **Show the doctor output.** Captured when this command loaded:

   !`npu-state doctor || echo "npu-state doctor reported a failed required check (see above), or npu-state is not on PATH."`

   !`npu-state show || echo "No harness state here - doctor still applies."`

   !`npu-lint --tools || echo "npu-lint is not on PATH - the stage-2 tool list is unavailable."`

2. **Explain** with the `eda-env-doctor` classification: what blocks G0 (required tools), what is fine for Phase 1 (optional tools), and what to plan before S4 (the IIC-OSIC-TOOLS container, pinned tag, PDK selection). For main stage 2, read the `npu-lint --tools` block: pytest runs the golden-model tests (`npu-perf golden` falls back to `unittest` without it), ruff and pytest power the golden-model hook (8), Verilator and Verible the HDL hook (7), PeakRDL turns the register map into RTL and headers; Timeloop, ZigZag and SCALE-Sim are optional external engines whose results enter through `npu-perf import`. None of them is in the lock and none blocks a gate: a missing one only turns its hook off.

3. **Compare with the lock.** If `config/toolchain.lock` exists, run `npu-state doctor --json` and list any version that differs from the lock.

4. **`--write-lock`.** If the user passed it: when G0 has not passed yet, run `npu-state doctor --write-lock`. When G0 has passed, show the differences first and ask the user to confirm before rewriting, and suggest an ADR for the toolchain change (decision-record skill).

5. **Fixes.** For anything that needs installing, give the exact commands and let the user decide; if they want help, delegate to `soc:cad-engineer` (Agent tool, `subagent_type: "soc:cad-engineer"`) with the doctor output and the instruction to plan, not perform, the install.

6. **Project files from an older plugin.** In a project, check whether `CLAUDE.md` still says "S4 onward" is "not built yet" and whether `git check-ignore -v perf/runs/RUN-0123456789.json` prints a match (an unanchored `runs/` line hides the G3 run records). If either holds, the project was made before 0.5.0: show what is stale and offer to refresh `CLAUDE.md`, `AGENTS.md` and `.gitignore` as the harness-setup skill's "Projects made before 0.5.0" note says (`${CLAUDE_PLUGIN_ROOT}/skills/harness-setup/SKILL.md`). These files are not frozen; change them only after the user agrees.

## Quality checks

```bash
npu-state doctor
npu-state doctor --json
npu-gate check G0          # toolchain_lock
npu-lint --tools           # optional stage-2 tools
```

## Pitfalls

- Tools inside the container look missing to a host-side doctor; that is expected, not a fault.
- Rewriting the lock after G0 changes a G0 artifact silently; confirm and record why.
- Never install tools or pull images without the user's go-ahead.
- Stage-2 tools are never written to `config/toolchain.lock`; record a decision to depend on one (for example PeakRDL in CI) in an ADR.

## References

- `eda-env-doctor` skill: `${CLAUDE_PLUGIN_ROOT}/skills/eda-env-doctor/SKILL.md`
