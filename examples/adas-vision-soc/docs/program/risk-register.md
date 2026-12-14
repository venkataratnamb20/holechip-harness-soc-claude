# Risk register: adas-vision-soc

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PRG-RISK-REGISTER | 0.2 | Draft | 2026-12-14 | program-manager |

Created 2026-12-14 by `/npu:init`. Owned by `program-manager`. Updated at every gate and whenever a risk is found, changes or closes.

## Scales

Likelihood and Impact are ordinal ratings from 1 to 5 [A1] on the scales below, not measured quantities. Score = Likelihood × Impact.

| Rating | Likelihood | Impact |
| --- | --- | --- |
| 1 | Rare: not expected in this program | Negligible: absorbed inside one sub-stage |
| 2 | Unlikely: could happen, no sign yet | Minor: slips one sub-stage or one non-key target |
| 3 | Possible: has happened on similar programs | Moderate: slips a gate or misses a `Should` requirement |
| 4 | Likely: early signs are present | Major: misses a `Must` requirement or a shuttle date |
| 5 | Almost certain: already happening | Severe: respin, program stop, or legal exposure |

Bands [A1]: score 15 to 25 High, 8 to 12 Medium, 1 to 6 Low. Review High risks at every gate.

## Risks

| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RISK-001 | The open PDK cannot reach the production performance, power and area targets, so the pilot tile proves the flow but not product competitiveness | 4 | 4 | chief-architect | Keep pilot and production targets apart in the spec sheet; size the pilot to the shuttle; hold production numbers for the deferred commercial track | A production target is set from pilot-node data | Open |
| RISK-002 | PDK rules, foundry data or other NDA material leaks into prompts, web requests, commits or docs | 2 | 5 | cad-engineer | Keep PDK installs outside the repository; `.gitignore` NDA patterns; no web or external tool calls on NDA paths | Any NDA file appears in `git status` or a prompt | Open |
| RISK-003 | Invented or unsourced numbers enter the market, competitor or spec documents and drive wrong requirements | 3 | 4 | program-manager | Evidence tags on every number; confidence on competitor and spec rows; independent gate reviews | A reviewer spot check finds an untagged number | Open |
| RISK-004 | The open shuttle chosen for the pilot closes or changes terms before the design is ready | 3 | 4 | program-manager | Record the shuttle date with its source in the NRE model; plan an alternate shuttle and PDK | Shuttle date is inside the critical path of the schedule | Open |
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift | 3 | 3 | competitive-analyst | Date every source; refresh S2 with `/npu:compete --refresh` before G2 | A tracked competitor announces a new product | Open |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Because automotive is on, the ISO 26262 safety case (safety goals, ASIL decomposition, FMEDA with SPFM and LFM, safety manual) and AEC-Q100 qualification add work that a scaled-down MVP program may not staff, which would leave the MVP unsellable to Tier-1 suppliers | 4 | 4 | program-manager | Plan safety work products from S3 (REQ-SAF rows, Safety spec rows, ASIL target per safety goal); keep the safety mechanisms in the MVP even where compute is scaled; budget an external functional-safety assessment in the NRE model | No REQ-SAF row or Safety spec row exists when S3 starts its spec sheet, or the NRE model has no safety-assessment line | Open |
| RISK-008 | Because TTGF27a's deadline is published only as a planned month (April 2027) [S1] and GDS is planned for 2027-03-31 [A2], a deadline fixed earlier than planned may miss the pilot run, which would delay pilot silicon by about three months to TTGF27b [S1] | 3 | 3 | program-manager | Re-read the Tiny Tapeout runs page monthly; keep the RTL and tile plan identical for TTGF27b (ADR-0001); freeze pilot RTL by 2027-02-28 [A2] | The runs page gives TTGF27a a close date before 2027-04-01 | Open |
| RISK-009 | Because the GF180 tile price and chip ownership terms could not be read (calculator unreadable; FAQ lists only IHP prices) [S2], the pilot cost or the right to show pilot chips to Tier-1s may differ from the NRE model, which would change the pilot budget or demo plan | 2 | 2 | program-manager | Read the Tiny Tapeout calculator and GF180 terms before ordering; budget holds 25% contingency (nre-cost-model.md) | Calculator price above EUR 100 per tile [A3], or terms forbid commercial demos | Open |
| RISK-010 | Because the production NRE is recovered only near the end of a 7-year platform life at the base ASP of USD 20 and a 2% share [S3], a lower ASP or share would leave the production SoC unprofitable, which would stop the production track at G1 or later | 3 | 4 | product-manager | Business case conditions: Tier-1 price and share evidence before committing the production NRE; seek NRE reduction through IP bundles and a lean team | Tier-1 interviews price the part below USD 15 [S3], or no design-win prospect by G2 | Open |
| RISK-011 | Because no public night-time pedestrian dataset with a product-compatible licence was selected for the AEB recall workload (WL-08) [S4], INT8 accuracy for pedestrian AEB in darkness cannot be verified early, which would expose the safety case to a late accuracy gap | 3 | 4 | product-manager | Build a night validation set with a Tier-1 partner in S4; until then verify on daytime COCO person classes and record the gap | No dataset agreement by the start of S4 | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init; added RISK-007 (automotive safety-case and qualification effort) because the automotive profile is on |
| 0.2 | 2026-12-14 | program-manager | Added S1 risks RISK-008 to RISK-011 (pilot run deadline, GF180 price and terms, production break-even, night pedestrian dataset) |

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.
- [A2] Pilot plan dates: GDS ready 2027-03-31 and pilot RTL frozen 2027-02-28 (nre-cost-model.md, ADR-0001).
- [A3] Trigger threshold for RISK-009: twice the TTIHP25b tile price [S2], at which the pilot silicon line would still be a small part of the pilot cost but the plan should be re-checked.

## Sources

- [S1] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTGF27a planned with an April 2027 deadline; TTGF27b July 2027; dates are estimates. https://www.tinytapeout.com/runs
- [S2] Tiny Tapeout customer FAQ, last updated 2025-09-29, retrieved 2026-12-14: TTIHP25b at EUR 50 per tile; no GF180 prices listed. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S3] Project files `docs/product-research/concept/nre-cost-model.md` (version 0.2) and `market-sizing.md` (version 0.1): break-even 2,585,917 units at a USD 12 margin; cumulative 7-year volume about 2.55 million chips; ASP range USD 12 to 30.
- [S4] Project file `docs/product-research/concept/workload-catalogue.md` (version 0.1), assumption A8: no public night pedestrian set selected.
