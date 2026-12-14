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
| RISK-002 | PDK rules, foundry data or other NDA material leaks into prompts, web requests, commits or docs | 2 | 5 | cad-engineer | Keep PDK installs outside the repository; `.gitignore` NDA patterns; no web or external tool calls on NDA paths | Any NDA file appears in `git status` or a prompt | Open |
| RISK-003 | Invented or unsourced numbers enter the market, competitor or spec documents and drive wrong requirements | 3 | 4 | program-manager | Evidence tags on every number; confidence on competitor and spec rows; independent gate reviews | A reviewer spot check finds an untagged number | Open |
| RISK-004 | The open shuttle chosen for the pilot closes or changes terms before the design is ready | 3 | 4 | program-manager | Record the shuttle date with its source in the NRE model; plan an alternate shuttle and PDK | Shuttle date is inside the critical path of the schedule | Open |
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift | 3 | 3 | competitive-analyst | Date every source; refresh S2 with `/npu:compete --refresh` before G2 | A tracked competitor announces a new product | Open |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Because IHP's pre-paid open-source seats are granted by selection, the first Finch chip may not get a seat in the planned window, which would delay the first student silicon by a run | 3 | 3 | program-manager | Prepare the Europractice mini@sic registration for the same window (ADR-0001) | No seat confirmation 6 weeks [A2] before the planned submission | Open |
| RISK-008 | Because the IHP open PDK is marked preview and not intended for production, cell or macro views may change or contain errors, which could break the flow or the silicon | 3 | 4 | cad-engineer | Pin the PDK commit in the toolchain lock; run DRC and LVS with the PDK's own decks; keep the design simple | A PDK release changes a cell or macro used by the design | Open |
| RISK-009 | Because pads and die area are limited by the small-die seat, the SoC may run out of pads or area for GPIO and the student area, which would shrink the teaching value | 3 | 3 | chief-architect | Budget pads and area in S3 (ppa-budget.md); serial debug and UART only | Pad or area budget headroom below 10% [A3] at S3 | Open |
| RISK-010 | Because the full open flow must run on an ordinary laptop, runtime or memory may exceed what students can use in a lab session, which would block reproduction without help | 2 | 3 | cad-engineer | Keep the design small; measure WL-04 on a reference laptop each release | WL-04 runtime above 60 min [A4] | Open |
| RISK-011 | Because X-HEEP and Caravel offer more student area and an accelerator interface, research users may prefer them, which would narrow Finch to teaching only | 3 | 2 | competitive-analyst | Add the documented student-area bus port (MR-014); refresh S2 before each course round | A course adopts X-HEEP or Caravel for tapeout teaching instead | Open |
| RISK-012 | Because the die and pad budgets close with zero headroom and rest on unconfirmed IHP SRAM and IO-cell sizes, the real macros may not fit 2 mm², which would cut the student area or the SRAM | 3 | 4 | chief-architect | Read the IHP SRAM and IO libraries before G3; fall back to 2 banks of 2 KiB [A5] or fewer GPIO pads | SRAM macro or IO cell larger than the ppa-budget estimate | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses.

| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RISK-001 | The open PDK cannot reach the production performance, power and area targets, so the pilot tile proves the flow but not product competitiveness | 4 | 4 | chief-architect | Keep pilot and production targets apart in the spec sheet; size the pilot to the shuttle; hold production numbers for the deferred commercial track | A production target is set from pilot-node data | Closed |

RISK-001 closed 2026-12-14 at S0: the concept brief makes the open-PDK chip the product itself (teaching chips on a multi-project shuttle), so there is no separate production track whose targets the pilot could miss.

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.

- [A2] Six weeks is the lead time to switch to a paid registration; program-manager estimate.
- [A3] 10% headroom threshold for pads and area; chief-architect.
- [A4] WL-04 target from the use-case catalogue.
- [A5] Fallback SRAM size if the macros are larger than estimated; chief-architect.

## Sources

None yet. Add `[S#]` entries here for any number used in a risk, mitigation or trigger.
