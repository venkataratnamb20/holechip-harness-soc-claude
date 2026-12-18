---
name: business-case
description: Use when S1 must turn ideation, market sizing, workloads and NRE into a go/no-go case, when S2 has a scorecard and the case needs its refresh, when someone asks whether the chip is worth building, for a business case, revenue or adoption scenarios, payback, cost per adopter or a recommendation for G1, or when docs/product-research/concept/business-case.md is created or edited. Writes problem, solution, why now, market, competition summary, costs, value scenarios (revenue and payback for commercial products; adoption, displaced licence value, cost per adopter and strategic value for open-source, academic or internal projects), risks as RISK-NNN IDs, an S2 refresh (competitive brief, weighted totals, positioning) and a Go, No-go or Go-with-conditions recommendation; every number tagged [S#] or [A#].
argument-hint: "[IDEA-NN or decision question]"
paths:
  - docs/product-research/concept/business-case.md
---

# Business case

## Purpose

Combine the S1 evidence into one decision document: is the pursued product worth building, on which track, and under what conditions. The product manager recommends; gate G1 (with the S2 competitor evidence) decides. The case must be readable on its own by the gate reviewer, with every number traceable to its source file.

**Other SoCs.** For a non-ML SoC, keep the sections and the arithmetic; only the inputs change (use-case catalogue instead of workloads, that product's market and costs).

## Inputs

- `npu-state show --json`: `business_model` (`commercial`, `ip-licensing`, `open-source`, `academic` or `internal`) selects the value scenarios; `pilot`, `pdk`, `shuttle`, `profile`, `automotive` and `as_of` (the concept date) frame the case.
- `docs/product-research/concept/ideation.md`: pursued `IDEA-` IDs, problem framing, jobs-to-be-done.
- `docs/product-research/concept/market-sizing.md`: TAM, SAM and SOM ranges (money or adopters) and the sensitivity table.
- `docs/product-research/concept/workload-catalogue.md`: the `WL-` workloads that define the product's value.
- `docs/product-research/concept/nre-cost-model.md`: pilot and production NRE, unit economics, break-even or cost per adopter.
- `docs/product-research/competition/competitive-brief.md` and `docs/product-research/competition/scorecard.md` once S2 has run; before that, the team's own notes in `docs/research/`.
- `docs/program/risk-register.md`, kept by the `risk-register` skill.
- Output skeleton: [templates/business-case.md](templates/business-case.md).

If any S1 input above is missing, stop and run its skill first (`product-ideation`, `market-sizing`, `nlp-workload-catalogue`, `nre-cost-model`).

## Outputs

- `docs/product-research/concept/business-case.md`: every number tagged. The H1, then the document control table `| Document | Version | Status | Date | Owner |`, then sections in order: Problem, Solution, MVP scope, Why now, Market, Competition summary, Costs, Value scenarios, Risks, S2 refresh, Recommendation, Sources, Assumptions, Revision history (`| Version | Date | Author | Change |`).
- New or updated `RISK-NNN` rows in `docs/program/risk-register.md`, written through the `risk-register` skill (the business case only cites the IDs).

## Procedure

1. **Set the as-of date and the research budget.** Read `as_of` from `npu-state show --json`. With a past `as_of`, argue "why now" and the market as they stood then, with sources dated on or before it. **Research budget.** The case reuses the S1 files' evidence; spend any web calls only on a "why now" fact that no S1 file holds, and record anything unverified as `[A#]` with the reason. **No archived copy?** Cite the current page for an older fact, recording the page's access date and the fact's own date; this is sound when the page itself dates the fact (release notes, dated tables, changelogs). When the page does not date the fact, lower its confidence one step.
2. **Check inputs** exist and pass `npu-trace validate`; note their revisions.
3. **Start the file** from `${CLAUDE_SKILL_DIR}/templates/business-case.md` and fill the document control table: Document `{{DOC_PREFIX}}-PR-BUSINESS-CASE` (replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`), Version `0.1`, Status `Draft`, today's date, Owner `product-manager`, with the matching first row of `## Revision history`. On every later change (the S2 refresh included), bump the minor version and add a revision row; never set `Approved` or `1.0` yourself (the gate skill does that at G1). Cite each project file you draw on as an `[S#]` source ("project file, path, revision"), so tags stay local to this file; cite external facts by their URL.
4. **Problem and solution.** Summarise the problem framing and jobs-to-be-done of the pursued ideas; describe the solution as the buyer or adopter sees it (form factor, workloads it runs, `WL-` IDs), and the plan (the chosen pilot, then any production chip).
5. **Justify the MVP scope.** Copy the declared scale of the minimum viable or scaled-down product from `## MVP scope` in the ideation (or the MRD once it exists) and justify it here: what each scaled aspect saves (NRE, unit cost, schedule, pilot area) and what it gives up against the market references. Do not change the declared scale here; change it at its source.
6. **Why now.** Two to four tagged reasons: model or standard trends, benchmark adoption, ecosystem openings, pilot routes becoming affordable at `as_of`.
7. **Market.** Copy the TAM, SAM and SOM ranges (money, adopters, or both) with their confidence from market sizing; do not recompute them here.
8. **Competition summary.** In S1, list the competitor gaps named in the team's notes without scores and say that S2 completes the section.
9. **Costs.** Copy pilot and production NRE ranges and the unit economics or cost per adopter from the NRE model.
10. **Value scenarios.** Low, base and high cases from the market sensitivity table, in the form that fits `business_model`:
   - `commercial`: SOM, units a year (SOM ÷ ASP), gross profit a year (units × unit margin), and years to recover the production NRE (NRE ÷ gross profit). Show the arithmetic once and state what it ignores (cost of capital, price erosion, ramp).
   - `ip-licensing`: licence fees a year (licensees × fee) and royalties a year (licensee units × royalty) from the market-sizing streams, and the licensees and royalty-bearing units the NRE model says recover the NRE; state the licensee ramp the case assumes.
   - `open-source`, `academic` or `internal`: adopters a year (designs, tape-outs, users or courses), the displaced licence or royalty value where market sizing argued one, cost per adopter from the NRE model, and the strategic value (supply security, research or teaching output, ecosystem control) in tagged prose; payback does not apply, so never invent a price to compute one.
   - With `automotive` true, run the scenarios over the longer automotive product lifetime the market sizing assumes, and start revenue after the design-in cycle.
11. **Risks.** Use the `risk-register` skill to add or update the top risks (market or adoption, cost, schedule, technical, terms) with likelihood, impact, owner, mitigation and trigger; list them here by `RISK-NNN` with one line each.
12. **Recommend.** Write exactly one of `Go`, `No-go` or `Go with conditions`, separately for the pilot and for the production track if they differ. Every condition is measurable and names the gate or evidence that will check it. Do not record a gate decision.
13. **S2 refresh** (from `/soc:compete`, after the scorecard exists). Fill `## S2 refresh`: the date, a link to `docs/product-research/competition/competitive-brief.md`, the weighted totals of `OURS` and the leading `COMP-` products from `docs/product-research/competition/scorecard.md` (cited as a project source), a one-paragraph positioning statement, and what changed in the market, costs, risks or recommendation. Replace the S1 competition summary with the brief's findings, and revise the recommendation if the evidence moved it. The G1 check `business_case_refreshed` reads this section: it needs the file name `competitive-brief.md` (or `scorecard.md`) and at least one number, so write the path and the weighted totals there, not only in the competition summary.
14. **Clean up.** Delete every `EXAMPLE` line; list every tag in `## Sources` or `## Assumptions`.

## Quality checks

```bash
npu-trace validate docs/product-research/concept/business-case.md docs/program/risk-register.md
npu-gate check G1 --partial S1      # S1: artifacts_exist and no_placeholders must pass
npu-gate check G1                   # S2: the full gate, after the competition files exist
grep -n "EXAMPLE" docs/product-research/concept/business-case.md     # must print nothing
grep -o "RISK-[0-9]\{3\}" docs/product-research/concept/business-case.md | sort -u   # each ID must exist in the risk register
```

Then check by reading:

- Every number carries a tag defined in this file; copied numbers match their source files; nothing is dated after `as_of`.
- The value scenarios match `business_model`: payback only with unit revenue; adoption, displaced value and cost per adopter otherwise.
- The recommendation is one of the three words, with measurable conditions.
- In S2, `## S2 refresh` links the competitive brief, quotes the weighted totals and cites `COMP-` IDs.
- `## MVP scope` matches the declaration in the ideation or MRD; the document control table and the revision history agree (`docs_versioned` in the partial G1 check).

## Pitfalls

- **Advocacy.** The case serves a decision, not the idea. If the base case does not pay back (or attract adopters) within the product's life, say so plainly.
- **Payback for free products.** A royalty-free or academic design has no unit revenue; a payback of hundreds of years is a modelling error. Use adoption, displaced value and cost per adopter.
- **Pilot revenue.** Pilot chips on an open shuttle are not a product and may not be saleable; they carry no revenue line.
- **Recomputing upstream numbers.** Copy from market sizing and the NRE model, with their ranges; fix the source file if a number is wrong.
- **Stale after S2.** A case left at its S1 draft through G1 misses the scorecard; the S2 refresh is part of `/soc:compete`.
- **Vague conditions.** "If the market grows" is not a condition; "if buyer interviews in S2 support the attach rate assumed in market sizing" is.
- **Deciding the gate.** The product manager recommends; never run `npu-gate record`.

## References

- [templates/business-case.md](templates/business-case.md): output skeleton with a worked commercial example (reusing the market-sizing and NRE examples), a non-revenue variant and an S2 refresh.
- Upstream skills: `product-ideation`, `market-sizing`, `nlp-workload-catalogue`, `nre-cost-model`, `shuttle-selection`; companions: `risk-register`, `mrd-writer`.
- Contract §2 (paths), §3 (RISK IDs) and §4 (Risk table, evidence tags): `${CLAUDE_PLUGIN_ROOT}/docs/dev/phase1-contract.md`.
