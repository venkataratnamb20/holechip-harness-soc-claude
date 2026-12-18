---
name: trace
description: Use when the user runs /soc:trace to check the requirement trace chain MR to PR to REQ to SPEC for the whole project or one ID - dangling references, uncovered market requirements, orphan spec rows - and optionally regenerate traceability.md or have the requirements engineer fix the gaps. User-invoked only.
argument-hint: "[ID such as REQ-PERF-003 | MR-007 | SPEC-021] [--write] [--fix]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-trace validate *) Bash(npu-trace matrix) Bash(npu-trace matrix --json) Bash(npu-trace matrix --write) Bash(npu-gate check *)
---

# /soc:trace — traceability check

## Purpose

Show whether every market need reaches a verifiable requirement and a spec-sheet number, and whether every spec number has a reason. Follows the `traceability-matrix` skill. Read-only unless the user passes `--write` or `--fix`.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS`
  - An ID (`MR-NNN`, `PR-NNN`, `REQ-<AREA>-NNN`, `SPEC-NNN`): show that ID's chain.
  - `--write`: regenerate `docs/product-research/requirements/traceability.md`.
  - `--fix`: delegate repairs to the requirements engineer.
- `docs/product-research/concept/mrd.md` and `docs/product-research/requirements/*.md`.

## Outputs

- Chat report (default).
- With `--write`: `docs/product-research/requirements/traceability.md` via `npu-trace matrix --write`.
- With `--fix`: edits by `soc:requirements-engineer` (and `soc:chief-architect` for spec rows) to the requirement files.

## Procedure

1. **Show state and the matrix.** Captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /soc:init first."`

   !`npu-trace validate || echo "npu-trace validate reported errors (see above)."`

   !`npu-trace matrix || echo "npu-trace matrix reported dangling references or uncovered MRs (see above)."`

2. **One ID.** If the arguments name an ID, run `grep -n '<ID>' docs/product-research/concept/mrd.md docs/product-research/requirements/*.md` and show the chain `MR → PR → REQ → SPEC` with `path:line` for each hop and the missing hop, if any.
3. **Explain the findings** with the table in the `traceability-matrix` skill: for each dangling reference, uncovered MR, orphan SPEC row and warning, give the fix and the owner.
4. **`--fix`.** Check `npu-state show` for frozen paths first: if `docs/product-research/**` is frozen (after G2) and no open ECO lists the files, stop and say an ECO is needed; with the user's approval, open it with `npu-state eco open --paths <files> --reason "<why>"` (the harness asks them to confirm) and close it with `npu-state eco close ECO-NNN` after the fix. Otherwise delegate to `soc:requirements-engineer` (Agent tool, `subagent_type: "soc:requirements-engineer"`) with the matrix output and the instruction to fix the gaps per the `traceability-matrix` skill, asking `soc:chief-architect` for spec-row changes, then rerun `npu-trace matrix`.
5. **`--write`.** Same frozen-path check, then run `npu-trace matrix --write` and show the result.
6. **Report**: counts of dangling references, uncovered MRs, orphan SPEC rows and warnings; what changed, if anything; whether `trace_complete` would now pass (`npu-gate check G2` once S3 files exist).

## Quality checks

```bash
npu-trace validate
npu-trace matrix
npu-trace matrix --write      # only with --write, and only if the path is not frozen or an ECO is open
npu-gate check G2
```

## Pitfalls

- Fix table errors from `npu-trace validate` first; unparsed tables produce false dangling references.
- Never hand-edit `traceability.md`.
- After G2 the requirement files are frozen; `--write` and `--fix` then need an open ECO.

## References

- `traceability-matrix` skill: `${CLAUDE_PLUGIN_ROOT}/skills/traceability-matrix/SKILL.md`
