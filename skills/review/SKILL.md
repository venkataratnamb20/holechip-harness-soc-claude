---
name: review
description: Use when the user runs /soc:review with a file or folder path to get an adversarial fresh-eyes review by the independent gate reviewer - untagged numbers, placeholders, dangling IDs, table errors, arithmetic that does not add up, and contradictions with upstream files - with file:line findings. Read-only; records nothing. User-invoked only.
argument-hint: "<path>"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-trace validate *) Bash(npu-trace matrix) Bash(npu-trace matrix --json) Bash(npu-trace allocation) Bash(npu-trace allocation --json) Bash(npu-perf check *) Bash(npu-perf runs *) Bash(npu-lint *)
---

# /soc:review — adversarial review of an artifact

## Purpose

Find what is wrong with a document before a gate does. The review runs in `soc:gate-reviewer`, a fresh context that sees only the file, its upstream files and the CLI output, never the authors' reasoning. It changes nothing and records nothing.

**Other SoCs:** identical.

## Inputs

- Arguments: `$ARGUMENTS` (one path, a file or a folder; if empty, ask for one and stop).
- The file, the upstream files its IDs point to, and the interface contract.

## Outputs

A findings report in chat. No file is written; if the user wants to keep it, offer to save it as `docs/program/reviews/<YYYY-MM-DD>-<slug>.md`.

## Procedure

1. **Show state.** Captured when this command loaded:

   !`npu-state show || echo "No harness state here - reviewing the path on its own."`

2. **Check the path** exists (`ls -la <path>`). If not, say so and stop.

3. **Delegate to `soc:gate-reviewer`** (Agent tool, `subagent_type: "soc:gate-reviewer"`, a named subagent with a fresh context, never a fork). Give it only: the path, the project root, and "artifact review per your instructions; return findings". Do not add your own opinion of the file or anything the authors said.

4. **Show the findings** as returned, grouped by severity:
   - **Blocker**: fails a gate check or breaks the trace chain (table errors, dangling IDs, placeholders, untagged numbers in machine tables).
   - **Major**: wrong or unsupported content (untagged numbers in prose, arithmetic that does not add up, units that do not match, contradictions with upstream files).
   - **Minor**: clarity and consistency.

   Each finding has `path:line`, what is wrong, and the evidence.

   For a stage-2 document (`docs/architecture-and-plan/**`), the reviewer also checks that every number taken from a performance or golden-model run cites a fresh `RUN-` (`npu-perf check`), that the survey's references are sourced and dated within the state's `as_of`, that the selection matrix's criteria trace to `REQ-` IDs and its totals match the Candidate table, and, for UPF, SystemRDL or `perf/*.toml` files, the `npu-lint` findings.

5. **Next step.** Name the owner of the file (from the contract §2 table of `phase1-contract.md`, or of `phase2-contract.md` for `docs/architecture-and-plan/**`, `perf/`, `model/` and `constraints/upf/`) and the command that would fix it (for example `/soc:compete --refresh`, `/soc:trace --fix`, `/soc:arch-research --refresh` or `/soc:arch`). If the file is frozen, say the fix needs an ECO.

## Quality checks

```bash
npu-trace validate <path>
npu-trace matrix          # when the path is under docs/product-research/requirements/ or is docs/product-research/concept/mrd.md
npu-trace allocation      # when the path is under docs/architecture-and-plan/
npu-perf check            # stage-2 documents: every cited run fresh
npu-lint <path>           # UPF, SystemRDL, HDL and perf/*.toml files
```

## Pitfalls

- Passing your own summary to the reviewer makes it agree with you; pass the path only.
- The review is advice. It does not change a gate; `/soc:gate` does.

## References

- `gate-reviewer` subagent: `${CLAUDE_PLUGIN_ROOT}/agents/gate-reviewer.md`
- Phase 2 interface contract (stage-2 tables, runs and checks): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase2-contract.md`
