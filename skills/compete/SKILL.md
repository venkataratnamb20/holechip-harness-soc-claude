---
name: compete
description: Use when the user runs /soc:compete to start or resume S2, competitor analysis - datasheet mining, benchmark normalization, the weighted scorecard, the competitive brief, the agreed differentiators in the MRD, the business-case S2 summary and the risk refresh. Needs G0 passed. Ends with the full G1 check. User-invoked only.
argument-hint: "[segment: edge|client|datacenter] [--refresh]"
disable-model-invocation: true
allowed-tools: Bash(npu-state show *) Bash(npu-state begin *) Bash(npu-state end *) Bash(npu-trace validate *) Bash(npu-gate check *) Bash(npu-source check *) Bash(npu-source list *)
---

# /soc:compete — S2 competitor analysis

## Purpose

Put the competition on one comparable, sourced basis and find where our chip can win: one row per competitor product, benchmark claims normalized to our reference workloads, a weighted scorecard with our target scored honestly, a competitive brief with the gap table, the S1 hypothesis differentiators confirmed or replaced with evidence and agreed in the MRD, the business case updated with the competitive picture, and the risk register refreshed. S2 ends at gate G1 Concept approval. Lead subagent: `soc:competitive-analyst`; accountable: `soc:product-manager`.

**Other SoCs:** same tables; Peak TOPS and TOPS/W become `n/a` or the SoC's headline metric, and benchmarks use the SoC's own use cases.

## Inputs

- Arguments: `$ARGUMENTS` (optional segment focus; `--refresh` re-mines sources even when the files exist).
- `.npu/state.json` via `npu-state show --json`: profile, PDK, pilot, business model, `as_of` (as-of mode: only sources dated on or before it).
- `docs/product-research/concept/workload-catalogue.md` and `docs/product-research/concept/mrd.md` from S1.
- Existing `docs/research/*.md` notes, if any.

## Outputs

| Path | Skill | Machine table |
| --- | --- | --- |
| `docs/product-research/competition/competitors.md` | datasheet-mining | Competitor table |
| `docs/product-research/competition/benchmarks.md` | benchmark-normalization | Benchmark table |
| `docs/product-research/competition/scorecard.md` | competitor-scorecard | Scorecard table and `## Weighted totals` |
| `docs/product-research/competition/competitive-brief.md` | competitor-scorecard | none |
| `docs/product-research/concept/mrd.md` (`## Differentiators`, at least three bullets, agreed) | mrd-writer | MRD table |
| `docs/product-research/concept/business-case.md` (S2 competitive summary) | business-case | none |
| `docs/program/risk-register.md` (S1–S2 risks) | risk-register | Risk table |

Every Markdown file above also carries the document control table and a revision history (`docs_versioned`, checked at G1).

## Procedure

1. **Show state.** Current harness state, captured when this command loaded:

   !`npu-state show || echo "npu-state show failed - run /soc:init first, or run npu-state show with the Bash tool."`

   If the block shows `command not found`, run `npu-state show` with the Bash tool. If there is no project, stop and suggest `/soc:init`.

2. **Check the entry gate.**
   1. Run `npu-state begin S2 --command /soc:compete`. A rerun of an interrupted `/soc:compete` resumes. If it refuses, show the reason and stop: S2 needs G0 passed (`/soc:gate G0`); a different active command must finish or be ended (`npu-state end`) first; after G1, S2 is closed and the frozen MRD changes only through an ECO the user approves.
   2. Run `npu-gate check G1 --partial S1`. If S1 files are missing, ask the user whether to mine competitors now (it does not need the MRD) or finish `/soc:concept` first. Steps 3.2 and 3.3 need the S1 files.

3. **Delegate.** Use the Agent tool with named subagents (not forks) and wait for each result; if one runs in the background, continue only when its report arrives, and do not write its files yourself meanwhile.
   1. **`soc:competitive-analyst`** (`subagent_type: "soc:competitive-analyst"`). Brief:
      - Project root, profile and PDK from step 1; user arguments: "$ARGUMENTS".
      - First the source pack (`${CLAUDE_PLUGIN_ROOT}/skills/datasheet-mining/references/source-pack.md`): list the key datasheets and references (top three to five competitors, reference products, MLPerf pages, standards), download each with `npu-source fetch`, read them with `npu-source text` and `npu-source find`, and cite pages. Never install software to read a PDF. Report any document a site refused, with its URL, so the user can save it and run `npu-source add`.
      - Artifacts in order: competitors → benchmarks → scorecard with `## Weighted totals` → competitive brief with the gap table and three or more proposed differentiators, each with its evidence. With `--refresh`, re-check every source and date; otherwise update existing files.
      - Normalize benchmarks to the `WL-` workloads in `docs/product-research/concept/workload-catalogue.md`; score `OURS` from `MR-` and `WL-` targets only.
      - As-of mode (`as_of` in the past): only products announced and sources dated on or before `as_of`.
      - Rules: exact contract §4 headers; every Markdown document starts with its H1 and the control table `| Document | Version | Status | Date | Owner |` (ID `<PREFIX>-PR-<FILE>` as described in `CLAUDE.md`, version `0.x`, status `Draft`) and ends with `## Revision history` (`| Version | Date | Author | Change |`, a row matching the version); raise the minor version and add a row on every substantive change; `COMP-<vendor>-<product>` IDs; Source and Confidence on every competitor row; `n/a` for unknowns; every number tagged; weights sum to 1.00; run `npu-trace validate <file>` after each file; never run `npu-gate record` or `npu-state begin`/`end`; never edit the MRD.
      - Report: files written, rows by confidence, the source pack (downloaded, refused), validate lines, proposed differentiators with evidence, open questions.
   2. **`soc:product-manager`** (`subagent_type: "soc:product-manager"`), after the analyst reports. Brief:
      - Read `docs/product-research/competition/competitive-brief.md` and `docs/product-research/competition/scorecard.md`.
      - Differentiators: confirm, sharpen or replace the S1 hypothesis bullets under `## Differentiators` in `docs/product-research/concept/mrd.md` (at least three bullets, each citing a `COMP-` row, scorecard gap or `[S#]`). If the scorecard shows fewer than three leads for `OURS`, a bullet may rest on an axis outside the scorecard (openness, licensing, ecosystem, availability, supply) or on a lead over a named subset of competitors; say which in the bullet. After the bullets, add one line "Agreed by product-manager on <YYYY-MM-DD> from docs/product-research/competition/competitive-brief.md." (S2 accountable).
      - Add any new `MR-` rows the gaps reveal; run `npu-trace validate docs/product-research/concept/mrd.md`.
      - Business case: update `docs/product-research/concept/business-case.md` with an S2 section: a link to `docs/product-research/competition/competitive-brief.md`, the weighted totals copied with their tags from `docs/product-research/competition/scorecard.md`, our positioning, and whether S2 changes the S1 recommendation.
      - Report the business and competitive risks seen in S1 and S2.
   3. **`soc:program-manager`** (`subagent_type: "soc:program-manager"`), after the product manager reports. Brief: refresh `docs/program/risk-register.md` with the S1–S2 risks from the analyst's and product manager's reports (risk-register skill, step 5), re-rate open risks, and validate the register.

4. **Validate.**

   ```bash
   npu-trace validate docs/product-research/competition/competitors.md docs/product-research/competition/benchmarks.md docs/product-research/competition/scorecard.md docs/product-research/concept/mrd.md docs/program/risk-register.md
   npu-gate check G1
   ```

   If anything is red, send each failing line to its owner (competition files: competitive analyst; MRD, business case and other `docs/product-research/concept/` files: product manager; risk register: program manager) and re-run, at most three rounds; then report what is still red.

5. **Close.** Run `npu-state end`. Tell the user: files written; competitor rows by confidence; the differentiators now in the MRD and which rest on axes outside the scorecard; what changed in the business case; new or re-rated risks; the `npu-gate check G1` result. Then suggest `/soc:gate G1` (default `auto`: they answer the human-judgement items, then the documents are approved, committed and tagged) or `/soc:gate G1 --mode review` for an independent review. After G1 passes, the MRD is frozen and S3 starts with `/soc:requirements`.

## Quality checks

```bash
npu-trace evidence docs/product-research/competition   # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace validate docs/product-research/competition/competitors.md docs/product-research/competition/benchmarks.md docs/product-research/competition/scorecard.md docs/product-research/concept/mrd.md docs/program/risk-register.md
npu-gate check G1
grep -n -A6 '^## Differentiators' docs/product-research/concept/mrd.md
```

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- Vendor marketing numbers (sparse TOPS, "equivalent" TOPS, best-case power) inflate competitors; record them as reported, flag them, and lower confidence.
- A scorecard where `OURS` wins every row is a sign of wishful scoring; the gate reviewer checks that `OURS` cites targets.
- Product data ages quickly; every source needs a date, and `--refresh` should run again before G2 if months have passed.
- The analyst must not edit the MRD; the product manager owns it.
- Leaving the business case at its S1 draft hides the competitive result from G1; the S2 section is required.
- Three differentiators are required even when the scorecard shows fewer leads; do not inflate `OURS` scores to manufacture them, use a stated non-scorecard axis instead.

## References

- Phase 1 interface contract (§2, §3, §4, §6, §10): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`
- MLPerf Inference: Edge results: https://mlcommons.org/benchmarks/inference-edge/
