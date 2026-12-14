# Risk register: finch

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
| RISK-003 | Invented or unsourced numbers enter the market, competitor or spec documents and drive wrong requirements | 3 | 4 | program-manager | Evidence tags on every number; confidence on competitor and spec rows; independent gate reviews | A reviewer spot check finds an untagged number | Open |
| RISK-004 | The open shuttle chosen for the pilot closes or changes terms before the design is ready | 3 | 4 | program-manager | Record the shuttle date with its source in the NRE model; plan an alternate shuttle and PDK | Shuttle date is inside the critical path of the schedule | Open |
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift | 2 | 3 | competitive-analyst | Date every source; refresh S2 with `/npu:compete --refresh` before G2 | A tracked competitor announces a new product | Open |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Because the IHP Free MPW grants area per tape-in and its next date was not published at the as-of date, the first chip may miss the course round | 3 | 4 | program-manager | Keep the paid chipIgnite seat as a costed backup (ADR-0001) | No free-MPW date announced six weeks before the planned GDS date [A2] | Open |
| RISK-008 | Because free-MPW dies arrive bare, packaging into a low-cost package may delay bring-up or fail | 3 | 3 | cad-engineer | Pick the package and bonding diagram in S3; budget packaging per tape-out | Packaging quote not received before tape-in | Open |
| RISK-009 | Because readability limits features, students or researchers may find the SoC too small for their extensions | 2 | 3 | product-manager | Reserve a user area and a bus port for extensions (WL-08) | A course team cannot fit its block in the user area | Open |
| RISK-010 | Because COMP-efabless-caravel offers a turn-key open shuttle with packaged parts, courses may skip a custom SoC, reducing adoption | 3 | 3 | product-manager | Publish a course kit around the first chip; stress readability | A target course chooses the harness flow instead | Open |
| RISK-011 | Because the research-host weighting ranks OURS last, IDEA-02 adoption may not materialise | 3 | 2 | product-manager | Keep the extension port simple and documented | No research group adopts within a year of the first chip | Open |
| RISK-012 | Because the area tree has almost no headroom and every leaf is an estimate without a synthesis or density anchor, the die may exceed 2.25 mm² [A3] or squeeze the user area | 3 | 3 | chief-architect | Run a first synthesis early in S4; shrink GPIO or SRAM before the user area | First synthesis exceeds the SoC-logic leaf | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RISK-001 | The open PDK cannot reach the production performance, power and area targets, so the pilot tile proves the flow but not product competitiveness | 4 | 4 | chief-architect | Keep pilot and production targets apart in the spec sheet; size the pilot to the shuttle; hold production numbers for the deferred commercial track | A production target is set from pilot-node data | Closed |
| RISK-002 | PDK rules, foundry data or other NDA material leaks into prompts, web requests, commits or docs | 2 | 5 | cad-engineer | Keep PDK installs outside the repository; `.gitignore` NDA patterns; no web or external tool calls on NDA paths | Any NDA file appears in `git status` or a prompt | Closed |

- RISK-001 closed at S0: does not apply because the open-PDK chip is the product itself; there is no separate production track whose PPA the pilot must predict.
- RISK-002 closed at S0: does not apply because the brief allows only an open PDK and open tools, so no NDA material exists in the project.

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.

Add further `[A#]` entries here for any number used in a risk, mitigation or trigger.

- [A3] Die cap of REQ-AREA-001 in docs/requirements/srs.md.
- [A2] Six-week lead time for tape-in preparation, product-manager estimate.

## Sources

None yet. Add `[S#]` entries here for any number used in a risk, mitigation or trigger.
