---
name: concept
description: Use when the user runs /soc:concept to start or resume S1, concept and business case - product ideation, market sizing, the NLP workload catalogue, NRE and shuttle cost, the business case and the draft MRD. Needs G0 passed. Ends with the partial G1 check. User-invoked only.
argument-hint: "[segment: edge|client|datacenter] [focus or notes]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-trace validate *) Bash(npu-gate check *)
---

# /soc:concept — S1 concept and business case

## Purpose

Decide what chip is worth building, for whom, and whether it pays (or, for an open-source, academic or internal project, whether it is worth its cost): ideas scored and one chosen, the market sized, the reference workloads named with targets, the NRE and pilot cost modelled, the business case written, and the MRD drafted with at least three hypothesis differentiators. S1 has no gate of its own; G1 judges it together with S2. Lead subagent: `soc:product-manager` (responsible and accountable).

**Other SoCs:** same files and tables; the workload catalogue becomes a use-case catalogue with the same columns.

## Inputs

- Arguments: `$ARGUMENTS` (optional segment focus such as `edge`, `client` or `datacenter`, plus free-text notes; empty means use the profile in `.npu/state.json`).
- `.npu/state.json` via `npu-state show --json`: profile, PDK, flow, `pilot`, `business_model` and `as_of` (a past `as_of` means as-of mode: only sources dated on or before it count).
- Existing `docs/research/*.md` notes, if any.

## Outputs

| Path | Skill | Machine table |
| --- | --- | --- |
| `docs/product-research/concept/ideation.md` | product-ideation | Idea table |
| `docs/product-research/concept/market-sizing.md` (+ `market-model.toml`) | market-sizing | none; every number tagged |
| `docs/product-research/concept/workload-catalogue.md` | nlp-workload-catalogue | Workload table |
| `docs/product-research/concept/nre-cost-model.md` (+ `nre-inputs.toml`, `shuttle-scores.toml`) | nre-cost-model (+ shuttle-selection) | none |
| `docs/product-research/concept/business-case.md` | business-case | none (S2 adds its competitive summary) |
| `docs/product-research/concept/mrd.md` | mrd-writer | MRD table and `## Differentiators` with at least three hypothesis bullets (S2 confirms or replaces them) |

Every Markdown file above also carries the document control table and a revision history (`docs_versioned`, checked by the partial G1 check).

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /soc:init first, or run npu-state show with the Bash tool."`

   If the block shows `command not found`, run `npu-state show` with the Bash tool. If there is no project, stop and suggest `/soc:init`.

2. **Check the entry gate.** Run `npu-state begin S1 --command /soc:concept`. A rerun of an interrupted `/soc:concept` resumes. If it refuses, show the reason and stop: S1 needs G0 passed (`/soc:gate G0`); a different active command must finish or be ended (`npu-state end`) first; a closed S1 (after G1) changes only through an ECO.

3. **Delegate to `soc:product-manager`.** Use the Agent tool with `subagent_type: "soc:product-manager"` (a named subagent, not a fork) and wait for its result; if it runs in the background, continue at step 4 only when its report arrives, and do not write its files yourself meanwhile. Brief it with:
   - Project root: the current folder; profile, PDK, flow, pilot, business model and as-of date from step 1 (`npu-state show --json`).
   - User arguments: "$ARGUMENTS" (segment focus or notes; empty means use the profile).
   - Artifacts, in this order, each with its preloaded skill: ideation → market sizing → workload catalogue → NRE cost model (load `shuttle-selection` with the Skill tool for the pilot options and dates; for an `fpga` or `none` pilot it records why no shuttle applies) → business case (for a non-commercial business model, value by adoption or cost avoided, not unit revenue) → MRD. If a file exists, update it rather than starting over.
   - Differentiators: draft at least three hypothesis bullets under `## Differentiators` in `mrd.md` now (mrd-writer); the validate hook and the partial G1 check require them in S1. Each bullet names its axis and evidence; S2 confirms, sharpens or replaces them with scorecard evidence. Axes outside the scorecard (openness, licensing, ecosystem, availability, supply) are allowed when stated as such.
   - As-of mode: if `as_of` is in the past, use only sources dated on or before it and record things that did not exist yet as not available.
   - Pilot: if state `shuttle` is unset, the NRE model chooses it (shuttle-selection) and reports the shuttle ID; it prices the tile count from the fixed `tile` size, or from a provisional area estimate that S3 refines.
   - Automotive (state `automotive` true): the MRD includes market requirements for the target ASIL and AEC-Q100 temperature grade, and the workload catalogue's targets state their safety context.
   - Rules: exact contract §4 headers; every Markdown document starts with its H1 and the control table `| Document | Version | Status | Date | Owner |` (ID `<PREFIX>-PR-<FILE>` as described in `CLAUDE.md`, version `0.x`, status `Draft`) and ends with `## Revision history` (`| Version | Date | Author | Change |`, a row matching the version); raise the minor version and add a row on every substantive change; IDs `IDEA-NN`, `WL-NN`, `MR-NNN`; every number tagged `[S#]` (in `## Sources`) or `[A#]` (in `## Assumptions`); no `TBD`, `TBC`, `TODO`, `XXX` or lone `?` in machine tables; run `npu-trace validate <file>` after each file; never run `npu-gate record` or `npu-state begin`/`end`. It may ask `soc:research-librarian` for cited facts.
   - Report: files written, validate lines, the `Pursue` idea and why, new assumptions for the user to confirm, open questions.

4. **Validate.**

   ```bash
   npu-trace validate docs/product-research/concept/ideation.md docs/product-research/concept/workload-catalogue.md docs/product-research/concept/mrd.md
   npu-gate check G1 --partial S1
   ```

   If anything is red, send the failing lines back to `soc:product-manager` to fix and re-run, at most three rounds; then report what is still red.

5. **Close.** If the product manager reported a chosen shuttle and state `shuttle` is unset, tell the user and, with their OK, run `npu-state set --shuttle <id>` (allowed while G1 is open). Run `npu-state end`. Tell the user: files written; the partial G1 result; the chosen idea; the assumptions they should confirm (list each `[A#]` with its file). S1 has no gate of its own, so the next step is `/soc:compete` (S2); G1 then judges S1 and S2 together with `/soc:gate G1`.

## Quality checks

```bash
npu-trace evidence docs/product-research/concept   # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace validate docs/product-research/concept/ideation.md docs/product-research/concept/workload-catalogue.md docs/product-research/concept/mrd.md
npu-gate check G1 --partial S1
```

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- The partial check covers only S1 files; G1 also needs the S2 files. The MRD's `## Differentiators` must already hold three bullets in S1, or the validate hook blocks MRD edits and the partial check fails.
- Market numbers without sources are the most common defect; an assumption with its reasoning is better than an untraceable figure.
- Do not let the subagent pick a competitor-based target here; competitor numbers belong to S2. S1 differentiators are hypotheses until S2 evidence backs them.
- Revenue-based payback for a free or internal design is meaningless; check `business_model` before the business case.
- After G1, `docs/product-research/concept/mrd.md` is frozen; rerunning `/soc:concept` then needs an ECO for MRD changes.

## References

- Phase 1 interface contract (§2, §3, §4, §6, §10): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
