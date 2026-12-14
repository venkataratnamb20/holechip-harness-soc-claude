---
name: status-report
description: Use when the user asks for project status, a weekly digest or a gate-readiness summary; when /npu:status runs (chat summary) or /npu:status --write (saved weekly report); or before a gate review to show stage, gate results, next-gate blockers and top risks in one place.
---

# Status report

## Purpose

Give the user, in one page, where the chip project stands: current stage, gate results, what blocks the next gate, the top risks and the decisions that need them. Every statement comes from the harness state, gate records, the risk register or git, never from memory.

**Other SoCs:** identical.

## Inputs

- `npu-state show --json`: stage, active command, gate statuses and modes, frozen globs, open ECOs.
- `npu-state context`: next gate, missing artifacts, failing checks.
- `npu-gate check <next gate>`: one line per check.
- `.npu/gates/G*.json`: decision, mode, reviewer, decided_at, notes, document versions, commit and tag.
- `git tag --list 'npu/*'` and `npu-gate ci` (the same summary CI writes) when the project is a git repository.
- `docs/program/risk-register.md`: open risks with Likelihood and Impact.
- `docs/decisions/ADR-*.md`: decisions and their status.
- `git log --since=<last report date> --name-only --oneline -- docs config CLAUDE.md` for what changed.
- The last report in `docs/program/status/`, if any, for trends.
- Template: `${CLAUDE_SKILL_DIR}/templates/status-report.md`.

## Outputs

- Default (`/npu:status`): the report in chat, no file.
- On request (`/npu:status --write`): `docs/program/status/<YYYY-MM-DD>.md` from the template.
- Posting to the project's tracker (state `tracker`) only when the user asks in this session, and only after they confirm the text: `linear` through the Linear MCP connector (if it is not connected, say so and keep the file); `github` as an issue comment or discussion through `gh`; `markdown` means the file is the report.

## Procedure

1. **Collect** every input above. If `.npu/state.json` is missing, stop and suggest `/npu:init`.
2. **Gates table.** One row per gate G0–G2 from the state; add the record path, reviewer, document versions and tag for decided gates.
3. **Blockers.** From `npu-state context` and `npu-gate check <next gate>`: each failing check or missing file with the owner from the contract (S1 files: product-manager; S2: competitive-analyst; S3 PRD, SRS, interfaces, power states: requirements-engineer; PPA budget and spec sheet: chief-architect; G0 files: cad-engineer).
4. **Top risks.** Compute Score = Likelihood × Impact for each open risk; sort descending; take five. Trend: compare with the last report (up, down, same, new).
5. **Overall status.** Green: next-gate checks all pass or the stage is on plan with no High risk rising. Amber: failing checks with owners and a plan, or a High risk open. Red: a blocker without an owner or plan, a waived gate with no follow-up risk, or an entry gate refused. State the rule you applied.
6. **Decisions needed.** Pull open questions from the latest subagent reports and `Proposed` ADRs.
7. **Write or show.** Fill the template; in chat, keep it under one screen. With `--write`, save to `docs/program/status/<YYYY-MM-DD>.md`.

## Quality checks

```bash
npu-state show
npu-state context
npu-gate check G1        # the next gate for this project
npu-trace validate docs/program/risk-register.md
```

Every number in the report must point to its source path (gate record, register row, check line).

## Pitfalls

- Reporting a gate as passed from memory; read the state and the record file.
- Recomputing scores with a stale register; validate the register first.
- A status report is not a gate review: it never records a decision and never says "approved".
- Do not paste NDA content or full documents into a tracker post.

## References

- Phase 1 interface contract, §5 (state and gate records) and §7 (CLIs): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
