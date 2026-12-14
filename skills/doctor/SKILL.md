---
name: doctor
description: Use when the user runs /npu:doctor to check the harness environment - Python, git, and the optional open EDA tools - explain what blocks gate G0 and what can wait, and with --write-lock refresh config/toolchain.lock. User-invoked only.
argument-hint: "[--write-lock]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state doctor *) Bash(npu-gate check *)
---

# /npu:doctor — environment health check

## Purpose

Tell the user whether the harness can run here and what to install before later stages, without installing anything unasked. Follows the `eda-env-doctor` skill; fixes go through `npu:cad-engineer`.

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

2. **Explain** with the `eda-env-doctor` classification: what blocks G0 (required tools), what is fine for Phase 1 (optional tools), and what to plan before S4 (the IIC-OSIC-TOOLS container, pinned tag, PDK selection).

3. **Compare with the lock.** If `config/toolchain.lock` exists, run `npu-state doctor --json` and list any version that differs from the lock.

4. **`--write-lock`.** If the user passed it: when G0 has not passed yet, run `npu-state doctor --write-lock`. When G0 has passed, show the differences first and ask the user to confirm before rewriting, and suggest an ADR for the toolchain change (decision-record skill).

5. **Fixes.** For anything that needs installing, give the exact commands and let the user decide; if they want help, delegate to `npu:cad-engineer` (Agent tool, `subagent_type: "npu:cad-engineer"`) with the doctor output and the instruction to plan, not perform, the install.

## Quality checks

```bash
npu-state doctor
npu-state doctor --json
npu-gate check G0          # toolchain_lock
```

## Pitfalls

- Tools inside the container look missing to a host-side doctor; that is expected, not a fault.
- Rewriting the lock after G0 changes a G0 artifact silently; confirm and record why.
- Never install tools or pull images without the user's go-ahead.

## References

- `eda-env-doctor` skill: `${CLAUDE_PLUGIN_ROOT}/skills/eda-env-doctor/SKILL.md`
