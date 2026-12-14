---
name: mrd-writer
description: Use when S1 or S2 needs the market requirements document, when someone asks for an MRD, market needs, segment priorities or differentiators, when S2 has a scorecard and the agreed differentiators must be written into the MRD, or when docs/product-research/concept/mrd.md is created or edited. Writes MR-NNN needs in the contract MRD table (Need, Segment, Priority Must/Should/Could, Evidence from IDEA-, WL-, COMP- IDs or [S#] sources), a Differentiators section with at least three bullets for the G1 check, an MVP scope that declares the scale of a minimum viable or scaled-down product against the market reference products, and refines both with competitor evidence in S2. The MRD is frozen after G1.
argument-hint: "[S1 draft or S2 refine]"
paths:
  - docs/product-research/concept/mrd.md
---

# MRD writer

## Purpose

State what the market needs from the product, in the buyer's words, with a priority and evidence for every need, and say what will make the product stand out. The MRD is the top of the trace chain: S3 product requirements (`PR-`) and system requirements (`REQ-`) cite its `MR-` IDs, and `npu-trace matrix` checks that every `Must` need is covered.

The MRD is written twice: a draft in S1 from ideation, market and workload evidence, and a refinement in S2 with competitor evidence. Gate G1 then freezes it.

**Other SoCs.** For a non-ML SoC, keep the table and sections; evidence comes from that product's use-case catalogue and competitors instead of NLP workloads.

## Inputs

- `docs/product-research/concept/ideation.md` (`IDEA-` IDs), `docs/product-research/concept/market-sizing.md` (segments), `docs/product-research/concept/workload-catalogue.md` (`WL-` IDs and targets), and `docs/product-research/concept/business-case.md` if it exists.
- S2 refinement: `docs/product-research/competition/scorecard.md`, `docs/product-research/competition/competitive-brief.md` and `docs/product-research/competition/competitors.md` (`COMP-` IDs).
- `npu-state show --json`: `stage`, `frozen` (whether `docs/product-research/concept/mrd.md` is already frozen), `profile` (the primary segment chosen at `/npu:init`), `business_model` (buyers or adopters), `pilot`, `pdk` and `as_of` (the concept date).
- Need-writing patterns, priority rules and the differentiator test: [references/mrd-guide.md](references/mrd-guide.md).
- Output skeleton: [templates/mrd.md](templates/mrd.md).

## Outputs

- `docs/product-research/concept/mrd.md`: the H1, then the document control table `| Document | Version | Status | Date | Owner |`, then sections in order: Product vision, Target segments and personas, Use cases, Market requirements, Differentiators, MVP scope, Constraints, Out of scope, Questions for S2, Sources, Assumptions, Revision history (`| Version | Date | Author | Change |`, always last).
- The **MRD table** of contract §4, exact header and column order (one table, or one per segment with the same header):

  `| ID | Need | Segment | Priority | Evidence |`

  - `ID`: `MR-NNN` (three digits), unique, never reused.
  - `Priority`: `Must`, `Should` or `Could`.
  - `Evidence`: at least one `[S#]` source tag, `COMP-` ID, `WL-` ID or `IDEA-` ID; never empty. An `[A#]` assumption alone is not evidence.
- A `## Differentiators` heading followed by at least three bullet points (the G1 `mrd_differentiators` check).
- A `## MVP scope` table `| Aspect | Market reference | MVP | Scale | Why |`: the declaration of what the first product keeps, what it scales and by how much, which later quality reviews use to judge every "scaled" value.

## Procedure

**S1 draft**

1. **Read the inputs and set the as-of date.** List the pursued ideas, the segments and the workloads; if the S1 business files are missing, run their skills first. With a past `as_of`, write needs as buyers saw them then, from sources dated on or before it. **Research budget.** The MRD reuses the S1 files' evidence; spend web calls only on a need that no S1 file supports, and otherwise record it under `## Questions for S2`. **No archived copy?** Cite the current page for an older fact, recording the page's access date and the fact's own date; this is sound when the page itself dates the fact (release notes, dated tables, changelogs). When the page does not date the fact, lower its confidence one step.
2. **Start the file** from `${CLAUDE_SKILL_DIR}/templates/mrd.md` and fill the document control table: Document `{{DOC_PREFIX}}-PR-MRD` (replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`), Version `0.1`, Status `Draft`, today's date, Owner `product-manager`, with the matching first row of `## Revision history`. Never set `Approved` or `1.0` yourself; the gate skill does that when G1 passes.
3. **Vision, segments, use cases.** One paragraph of vision; one row per segment with persona and buying criteria; use cases that point at `WL-` IDs.
4. **Write needs.** One need per row, in the buyer's (or, for an open-source, academic or internal project, the adopter's) language, solution-free where possible ("run 8B-class chat offline at conversational speed", not "40 INT8 TOPS"). Measurable needs either carry a tagged number or point at the `WL-` row that holds the target. Number from `MR-001` upward.
5. **Prioritise.** `Must`: the buyer would not buy without it. `Should`: important, a workaround exists. `Could`: welcome, not decisive. Keep `Must` for the needs that define the product.
6. **Give evidence** on every row: the idea, workload or source behind it.
7. **Draft differentiators.** Under `## Differentiators`, write at least three bullets as hypotheses, each naming the evidence behind it and marked for S2 to confirm. Apply the differentiator test in the reference: a bullet that every competitor can also claim does not count.
8. **Declare the MVP scope.** If the product is a minimum viable or scaled-down version of the market reference products (always true for an open-shuttle pilot), copy the scope from the ideation's `## MVP scope` and complete it here: one row per aspect (compute, memory, model size, interfaces, power, packaging), naming the market reference product with a tagged figure, the MVP value, the scale ("kept", "a quarter", "removed") and why. Rows that keep the reference value say so. The MRD's `## MVP scope` is the declaration the quality review uses: a later spec value that is smaller than the market reference is "scaled" only if a row here covers it; otherwise it is a gap. For a full-scale product, write one row stating that nothing is scaled.
9. **Finish the draft**: constraints (pilot versus production), out of scope, questions for S2, and the revision history row for version `0.1`. Delete every `EXAMPLE` line.

**S2 refinement** (from `/npu:compete`, after the scorecard exists)

10. **Confirm differentiators.** For each bullet, keep it only if the scorecard shows `OURS` ahead on the matching criterion; cite the `COMP-` IDs it beats and the criterion. Rewrite or drop the rest; at least three must remain. If the scorecard shows fewer than three leads, add differentiators on evidence-backed axes outside the scorecard, such as openness (published RTL and verification), licensing (royalty-free or permissive terms) and ecosystem (toolchain, community, teaching material), each with `[S#]` or `COMP-` evidence and marked as a non-scorecard axis; never write a target as if it were a lead.
11. **Strengthen evidence.** Add `COMP-` IDs to needs that compete on a scored criterion; adjust priorities where competitor evidence changed them; add needs the competitive brief revealed (new `MR-` IDs only).
12. **Record the revision.** Bump the minor version in the document control table (for example `0.1` to `0.2`), add a `## Revision history` row with the same version, and answer or close the questions for S2.

**After G1**

13. **Freeze.** When G1 passes, the gate skill sets the document to `Approved` at version `1.0`; `docs/product-research/concept/mrd.md` becomes frozen and `npu-guard` blocks edits. If an edit is denied, stop and report that an ECO is needed; do not work around the guard.

## Quality checks

```bash
npu-trace evidence docs/product-research/concept/mrd.md   # numbers without a tag or trace ID (G1-H11, G2-H14)
npu-trace validate docs/product-research/concept/mrd.md
npu-gate check G1 --partial S1     # S1: mrd_valid, mrd_differentiators, no_placeholders
npu-gate check G1                  # S2: the full gate, after the competition files exist
grep -n "EXAMPLE" docs/product-research/concept/mrd.md   # must print nothing
```

Then check by reading:

- Every row has an `MR-NNN` ID, one of the three priorities and non-empty evidence that resolves (the `IDEA-`, `WL-` or `COMP-` ID exists; the `[S#]` tag is listed under Sources).
- `## Differentiators` has at least three bullets; in S2 each cites `COMP-` evidence.
- `## MVP scope` names a market reference with a tagged figure on every row and states each scale; it matches the ideation and the business case.
- The document control table and the last revision row agree (`docs_versioned` in the partial G1 check).
- No `TBD`, `TBC`, `TODO`, `XXX` or lone `?` in the table; every number is tagged.

## Pitfalls

- **Evidence tags.** One tag in a row covers every number repeated in that row; do not copy it into every cell. Cite another document by its document ID or a row ID (`{{DOC_PREFIX}}-PR-SRS`, `REQ-PERF-001`), not by version: versions change at every approval. `npu-trace evidence` lists numbers without a tag or trace ID; it is the evidence check behind G1-H11 and G2-H14.
- **Specs instead of needs.** Peak TOPS, bus widths and process nodes are S3 decisions; the MRD states what the buyer needs.
- **Everything is Must.** Then nothing is; S3 cannot trade off.
- **Assumption as evidence.** An `[A#]` alone does not satisfy the Evidence column.
- **Generic differentiators.** "Low power" or "INT8 support" are table stakes unless the scorecard shows a lead.
- **Targets dressed as leads.** With fewer than three scorecard leads, use evidence-backed non-scorecard axes (openness, licensing, ecosystem), not targets the product has not reached.
- **Renumbering.** S3 cites `MR-` IDs; never renumber or reuse them.
- **Unstated scale.** A scaled-down value with no `## MVP scope` row reads as a shortfall in the quality review.
- **Editing after G1.** The file is frozen; changes need an ECO.

## References

- [references/mrd-guide.md](references/mrd-guide.md): need-writing patterns, priority rules, evidence rules, differentiator test, S2 refinement checklist.
- [templates/mrd.md](templates/mrd.md): output skeleton with an example table, draft differentiators and an MVP scope.
- Contract §3 (MR IDs and the trace chain), §4 (MRD table), §6 (G1 checks and freeze): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`.
