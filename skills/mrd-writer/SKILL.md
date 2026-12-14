---
name: mrd-writer
description: Use when S1 or S2 needs the market requirements document, when someone asks for an MRD, market needs, segment priorities or differentiators, when S2 has a scorecard and the agreed differentiators must be written into the MRD, or when docs/business/mrd.md is created or edited. Writes MR-NNN needs in the contract MRD table (Need, Segment, Priority Must/Should/Could, Evidence from IDEA-, WL-, COMP- IDs or [S#] sources), a Differentiators section with at least three bullets for the G1 check, and refines both with competitor evidence in S2. The MRD is frozen after G1.
argument-hint: "[S1 draft or S2 refine]"
paths:
  - docs/business/mrd.md
---

# MRD writer

## Purpose

State what the market needs from the product, in the buyer's words, with a priority and evidence for every need, and say what will make the product stand out. The MRD is the top of the trace chain: S3 product requirements (`PR-`) and system requirements (`REQ-`) cite its `MR-` IDs, and `npu-trace matrix` checks that every `Must` need is covered.

The MRD is written twice: a draft in S1 from ideation, market and workload evidence, and a refinement in S2 with competitor evidence. Gate G1 then freezes it.

**Other SoCs.** For a non-ML SoC, keep the table and sections; evidence comes from that product's use-case catalogue and competitors instead of NLP workloads.

## Inputs

- `docs/business/ideation.md` (`IDEA-` IDs), `docs/business/market-sizing.md` (segments), `docs/business/workload-catalogue.md` (`WL-` IDs and targets), and `docs/business/business-case.md` if it exists.
- S2 refinement: `docs/competition/scorecard.md`, `docs/competition/competitive-brief.md` and `docs/competition/competitors.md` (`COMP-` IDs).
- `npu-state show --json`: `stage`, `frozen` (whether `docs/business/mrd.md` is already frozen), `business_model` (buyers or adopters) and `as_of` (the concept date).
- Need-writing patterns, priority rules and the differentiator test: [references/mrd-guide.md](references/mrd-guide.md).
- Output skeleton: [templates/mrd.md](templates/mrd.md).

## Outputs

- `docs/business/mrd.md` with sections in order: Product vision, Target segments and personas, Use cases, Market requirements, Differentiators, Constraints, Out of scope, Questions for S2, Revision history, Sources, Assumptions.
- The **MRD table** of contract §4, exact header and column order (one table, or one per segment with the same header):

  `| ID | Need | Segment | Priority | Evidence |`

  - `ID`: `MR-NNN` (three digits), unique, never reused.
  - `Priority`: `Must`, `Should` or `Could`.
  - `Evidence`: at least one `[S#]` source tag, `COMP-` ID, `WL-` ID or `IDEA-` ID; never empty. An `[A#]` assumption alone is not evidence.
- A `## Differentiators` heading followed by at least three bullet points (the G1 `mrd_differentiators` check).

## Procedure

**S1 draft**

1. **Read the inputs and set the as-of date.** List the pursued ideas, the segments and the workloads; if the S1 business files are missing, run their skills first. With a past `as_of`, write needs as buyers saw them then, from sources dated on or before it. **Research budget.** The MRD reuses the S1 files' evidence; spend web calls only on a need that no S1 file supports, and otherwise record it under `## Questions for S2`. **No archived copy?** Cite the current page for an older fact, recording the page's access date and the fact's own date; this is sound when the page itself dates the fact (release notes, dated tables, changelogs). When the page does not date the fact, lower its confidence one step.
2. **Start the file** from `${CLAUDE_SKILL_DIR}/templates/mrd.md`.
3. **Vision, segments, use cases.** One paragraph of vision; one row per segment with persona and buying criteria; use cases that point at `WL-` IDs.
4. **Write needs.** One need per row, in the buyer's (or, for an open-source, academic or internal project, the adopter's) language, solution-free where possible ("run 8B-class chat offline at conversational speed", not "40 INT8 TOPS"). Measurable needs either carry a tagged number or point at the `WL-` row that holds the target. Number from `MR-001` upward.
5. **Prioritise.** `Must`: the buyer would not buy without it. `Should`: important, a workaround exists. `Could`: welcome, not decisive. Keep `Must` for the needs that define the product.
6. **Give evidence** on every row: the idea, workload or source behind it.
7. **Draft differentiators.** Under `## Differentiators`, write at least three bullets as hypotheses, each naming the evidence behind it and marked for S2 to confirm. Apply the differentiator test in the reference: a bullet that every competitor can also claim does not count.
8. **Finish the draft**: constraints (pilot versus production), out of scope, questions for S2, and the first row of the revision history. Delete every `EXAMPLE` line.

**S2 refinement** (from `/npu:compete`, after the scorecard exists)

9. **Confirm differentiators.** For each bullet, keep it only if the scorecard shows `OURS` ahead on the matching criterion; cite the `COMP-` IDs it beats and the criterion. Rewrite or drop the rest; at least three must remain. If the scorecard shows fewer than three leads, add differentiators on evidence-backed axes outside the scorecard, such as openness (published RTL and verification), licensing (royalty-free or permissive terms) and ecosystem (toolchain, community, teaching material), each with `[S#]` or `COMP-` evidence and marked as a non-scorecard axis; never write a target as if it were a lead.
10. **Strengthen evidence.** Add `COMP-` IDs to needs that compete on a scored criterion; adjust priorities where competitor evidence changed them; add needs the competitive brief revealed (new `MR-` IDs only).
11. **Record the revision** in `## Revision history` and answer or close the questions for S2.

**After G1**

12. **Freeze.** When G1 passes, `docs/business/mrd.md` becomes frozen and `npu-guard` blocks edits. If an edit is denied, stop and report that an ECO is needed; do not work around the guard.

## Quality checks

```bash
npu-trace validate docs/business/mrd.md
npu-gate check G1 --partial S1     # S1: mrd_valid, mrd_differentiators, no_placeholders
npu-gate check G1                  # S2: the full gate, after the competition files exist
grep -n "EXAMPLE" docs/business/mrd.md   # must print nothing
```

Then check by reading:

- Every row has an `MR-NNN` ID, one of the three priorities and non-empty evidence that resolves (the `IDEA-`, `WL-` or `COMP-` ID exists; the `[S#]` tag is listed under Sources).
- `## Differentiators` has at least three bullets; in S2 each cites `COMP-` evidence.
- No `TBD`, `TBC`, `TODO`, `XXX` or lone `?` in the table; every number is tagged.

## Pitfalls

- **Specs instead of needs.** Peak TOPS, bus widths and process nodes are S3 decisions; the MRD states what the buyer needs.
- **Everything is Must.** Then nothing is; S3 cannot trade off.
- **Assumption as evidence.** An `[A#]` alone does not satisfy the Evidence column.
- **Generic differentiators.** "Low power" or "INT8 support" are table stakes unless the scorecard shows a lead.
- **Targets dressed as leads.** With fewer than three scorecard leads, use evidence-backed non-scorecard axes (openness, licensing, ecosystem), not targets the product has not reached.
- **Renumbering.** S3 cites `MR-` IDs; never renumber or reuse them.
- **Editing after G1.** The file is frozen; changes need an ECO.

## References

- [references/mrd-guide.md](references/mrd-guide.md): need-writing patterns, priority rules, evidence rules, differentiator test, S2 refinement checklist.
- [templates/mrd.md](templates/mrd.md): output skeleton with an example table and draft differentiators.
- Contract §3 (MR IDs and the trace chain), §4 (MRD table), §6 (G1 checks and freeze): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`.
