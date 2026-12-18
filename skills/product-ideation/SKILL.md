---
name: product-ideation
description: Use when S1 concept work starts and the team must decide what chip to build, when someone asks to brainstorm chip products, frame the problem, list jobs-to-be-done, compare product ideas or pick a segment, or when docs/product-research/concept/ideation.md is created or edited. Frames the problem, writes jobs-to-be-done, derives segments from the brief (for an NLP NPU typically on-device LLM, speech, translation, embedded NLP), generates ideas across segments and business models (chip, module, IP, open-source, academic or internal), scores each on Value, Feasibility and Differentiation, and records Pursue, Park or Drop in the contract Idea table with IDEA-NN IDs.
argument-hint: "[theme, segment focus or constraint]"
paths:
  - docs/product-research/concept/ideation.md
---

# Product ideation

## Purpose

Turn a loose chip brief into a short, scored list of product ideas and a clear choice of what to pursue, before any market, workload or cost work starts. Every later S1 artifact cites the `IDEA-` IDs written here: market segments, workloads, business case and MRD evidence.

**Other SoCs.** For a non-ML SoC (for example a secure microcontroller or a teaching SoC), keep the same steps and Idea table; derive that product's segments and jobs-to-be-done from its brief (reference section 7 has grids for other SoCs).

## Inputs

- The brief and `$ARGUMENTS` (theme, segment focus or constraint) from `/soc:concept` or the user.
- `npu-state show --json`: `profile` (`edge`, `client`, `datacenter` or `embedded`; the primary segment, chosen when `/soc:init` asked, so do not ask again), `pdk` (default `sky130`), `pilot` (`open-shuttle`, `fpga`, `commercial-shuttle` or `none`), `business_model` (`commercial`, `ip-licensing`, `open-source`, `academic` or `internal`) and `as_of` (the concept date). The profile bounds what is feasible; the business model sets what Value means.
- Evidence already in the project: `docs/research/*.md` (the team's own notes); `docs/product-research/competition/*.md` if S2 has run before (re-ideation after a failed G1).
- Method, anchored rubric and idea grid: [references/ideation-method.md](references/ideation-method.md).
- Output skeleton: [templates/ideation.md](templates/ideation.md) (`${CLAUDE_SKILL_DIR}/templates/ideation.md`).

## Outputs

- `docs/product-research/concept/ideation.md`, built from the template: the H1, then the document control table `| Document | Version | Status | Date | Owner |`, then sections in this order: Problem framing, Jobs to be done, Constraints, Scoring, Ideas, Score rationale, Decision, MVP scope, Sources, Assumptions, Revision history (`| Version | Date | Author | Change |`).
- The **Idea table** of contract §4, exact header and column order:

  `| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |`

  - `ID`: `IDEA-NN` (two digits). IDs are never reused, even for dropped ideas.
  - `Value`, `Feasibility`, `Differentiation`: integers 1–5 from the rubric.
  - `Score`: the product V × F × D unless `## Scoring` states a weighted mean instead.
  - `Decision`: `Pursue`, `Park` or `Drop`; at least one `Pursue`.

## Procedure

1. **Set the as-of date and the research budget.** Read `as_of` from `npu-state show --json`. If it lies in the past, frame the problem as it stood then: use only sources dated on or before `as_of`, and do not propose ideas that rely on models, products or programmes that did not exist yet. **Research budget.** If web calls are limited, spend them on primary sources for the few facts that decide the scores (the target users' pain and the size of the main segment); record the rest as `[A#]` assumptions with the reason. **No archived copy?** Cite the current page for an older fact, recording the page's access date and the fact's own date; this is sound when the page itself dates the fact (release notes, dated tables, changelogs). When the page does not date the fact, lower its confidence one step.
2. **Start the file.** Copy `${CLAUDE_SKILL_DIR}/templates/ideation.md` to `docs/product-research/concept/ideation.md` (create the folder if needed). Fill the document control table: Document `{{DOC_PREFIX}}-PR-IDEATION` (replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`), Version `0.1`, Status `Draft`, today's date, Owner `product-manager`, and the matching first row of `## Revision history`. On every later change, bump the minor version (`0.2`, `0.3`, ...) and add a revision row. Never set `Approved` or `1.0` yourself: the gate skill sets `1.0` `Approved` when G1 passes.
3. **Frame the problem.** In `## Problem framing`, write who has the pain, what they do today, why that falls short, and why silicon (rather than software on an existing chip) fixes it. Tag every number with `[S#]` or `[A#]`.
4. **Write jobs-to-be-done.** At least three, as "When (situation), I want to (motivation), so I can (outcome)." Cover the buyer or adopter (OEM, module maker, IP licensee, course leader, research group) as well as the end user.
5. **State constraints.** Profile envelope (an `embedded` profile means microcontroller-class power and cost), pilot kind and its limits (shuttle area and IO, or the FPGA board), PDK, budget and timeline, each tagged.
6. **Derive segments from the brief.** Start from `profile`, the segment the user chose at `/soc:init`, and list two to five segments within it that the brief and the business model imply. For an NLP NPU the reference grid's defaults are on-device LLM, speech, translation and embedded NLP, but drop the ones the brief rules out (a CNN accelerator, a root of trust or a teaching SoC has its own segments) and say why in `## Constraints`.
7. **Generate ideas.** Walk the segment × form-factor × business-model grid in the reference. Write at least six ideas with at least one per derived segment, using the business models the brief allows (chip or module sales, IP licensing, open-source release, academic use, internal use). Phrase each idea as a product someone adopts, not a feature.
8. **Score.** Rate Value, Feasibility and Differentiation 1–5 against the anchored rubric; for `business_model` `open-source`, `academic` or `internal`, use the reference's Value anchors for adoption and strategic value instead of willingness to pay. Rate each criterion on its own; never adjust one to steer the total. Compute `Score` with the formula stated in `## Scoring`.
9. **Decide.** Apply the reference decision rules: `Pursue` the best one or two ideas with no criterion below 3; `Park` promising ideas held back by one fixable weakness, with the trigger to revisit; `Drop` the rest. Dropped rows stay in the table.
10. **Justify.** Under `## Score rationale`, write two to four lines for every `Pursue` and `Park` idea, citing evidence: `[S#]` sources, competitor gaps from the team's notes, and expected workloads.
11. **Draft the MVP scope.** For each pursued idea, name two or three market reference products (from the team's notes; S2 confirms them) and declare in `## MVP scope` the minimum viable or scaled-down product against them: what is kept unchanged, what is scaled and by how much (for example a quarter of the reference compute), and why (budget, pilot tile area, time to market). Tag every number. The MRD carries this declaration forward, and a later quality review judges `scaled` values against it.
12. **Hand off.** In `## Decision`, name the pursued `IDEA-` IDs and what each next skill does with them: `market-sizing` (segments), `nlp-workload-catalogue` (workloads or use cases), `mrd-writer` (needs with `IDEA-` evidence), `business-case` (problem and solution).
13. **Clean up.** Delete every template line and row marked `EXAMPLE`; list every tag you used in `## Sources` or `## Assumptions`.

## Quality checks

Run and fix until clean:

```bash
npu-trace validate docs/product-research/concept/ideation.md
npu-gate check G1 --partial S1     # ideas_valid and no_placeholders must pass
grep -n "EXAMPLE" docs/product-research/concept/ideation.md   # must print nothing
```

Then check by reading:

- At least one `Pursue`; every derived segment has an idea; the business models the brief allows appear.
- Every V/F/D cell is an integer 1–5, and every `Score` matches the `## Scoring` formula.
- Every number outside the Idea table carries an `[S#]` or `[A#]` tag that is listed in `## Sources` or `## Assumptions`; no source is dated after `as_of`.
- No `TBD`, `TBC`, `TODO`, `XXX` or lone `?` anywhere in the Idea table.
- The document control table and the revision history agree (`docs_versioned` in the partial G1 check); `## MVP scope` names the references and the declared scale of each pursued idea.

## Pitfalls

- **Feature, not product.** "Hardware softmax" is a feature; "an M.2 module that runs 8B-class chat models offline in a laptop" is a product. Score products.
- **Fixed segments.** The NLP defaults are a starting grid, not a rule; a brief for a CNN accelerator or a microcontroller has other segments.
- **Revenue Value for free products.** An open-source or academic project scores Value on adoption and strategic value, not on price.
- **Score inflation.** If every idea scores 4 or 5, the rubric was not applied. Expect a spread.
- **Wrong track.** Score Feasibility for the product and note pilot feasibility (shuttle tile or FPGA) in the rationale.
- **Profile mismatch.** A datacenter idea under an `edge` or `embedded` profile is a `Drop` unless the user changes the profile.
- **Hindsight.** With a past `as_of`, ideas built on later products or models are anachronistic.
- **Untagged numbers.** A unit or market figure without `[S#]` is a defect; source it or make it an `[A#]` assumption with reasoning.
- **Unstated scale.** An MVP that is smaller than the market references without saying so looks like a weak product at review; declare the scale and the reason.
- **Deleting or renumbering ideas.** Other files cite `IDEA-` IDs; keep dropped rows and never reuse an ID.

## References

- [references/ideation-method.md](references/ideation-method.md): framing questions, JTBD format, idea grid, anchored 1–5 rubric with revenue and non-revenue Value anchors, decision rules, grids for other SoCs.
- [templates/ideation.md](templates/ideation.md): output skeleton with an example Idea table.
- Contract §3 (IDs) and §4 (Idea table, evidence tags): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`.
