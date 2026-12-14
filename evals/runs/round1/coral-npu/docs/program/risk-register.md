# Risk register: coral-npu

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
| RISK-007 | Because the shuttle prices and dates used in S1 come from later pages, the concept-year Europractice price or schedule may differ, which would change the pilot cost or date | 3 | 2 | program-manager | Re-verify with the shuttle-selection skill before S12; keep the Tiny Tapeout backup (ADR-0001) | A published Europractice schedule or price differs from nre-cost-model.md | Open |
| RISK-008 | Because the pilot die is built at 130 nm, its energy says little about partner-node energy, so efficiency claims could rest on models only | 4 | 3 | chief-architect | State pilot and production targets apart; back production energy with an S4 power model at a partner-class node | A production energy number is quoted from pilot data | Open |
| RISK-009 | Because the IP is royalty-free, adoption depends on partners choosing it over licensed NPUs with mature tools, so design wins may stay below the market-sizing base case | 3 | 4 | product-manager | Early partner program; developer kit (IDEA-06); public benchmark results | No partner commitment by the end of S4 | Open |
| RISK-010 | Because small language models are bandwidth-bound, WL-08 to WL-10 may not fit a wearable energy budget, which would weaken the transformer differentiator | 3 | 3 | chief-architect | Keep WL-08 as Should; size the memory path in S4; prefer encoder and audio transformers for always-on use | S4 model shows energy per token above the WL-10 target | Open |
| RISK-011 | Because the open compiler's framework importers are uneven, some framework models may need hand work, which breaks the no-hand-tuning promise | 3 | 4 | product-manager | Track importer coverage per framework; contribute upstream; publish a supported-operator list | A catalogue model fails to compile without manual changes | Open |
| RISK-012 | Because COMP-arm-ethos-u85 already pairs with the host CPUs wearable SoC vendors license and supports transformers, partners may default to it, which would cap adoption of the open NPU | 3 | 4 | competitive-analyst | Lead with openness and the single compiler path; publish MLPerf Tiny results; refresh S2 before G2 | A target partner announces an Ethos-U85 based wearable SoC | Open |
| RISK-013 | Because several PPA budget trees close with zero headroom after margin (production power, WL-01 energy), any block estimate that grows in S4 breaks a `Must` requirement | 3 | 4 | chief-architect | Re-run budget_rollup.py after the S4 power model; trade vector-unit power first | budget_rollup.py reports a roll-up error | Open |
| RISK-014 | Because the production reference node is not yet chosen (REQ-PROC-002), every production energy, area and clock target rests on a generic node assumption | 4 | 3 | chief-architect | Choose the reference node by ADR before G3 with a partner | No reference-node ADR accepted by G3 | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses.

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.

Add further `[A#]` entries here for any number used in a risk, mitigation or trigger.

## Sources

None yet. Add `[S#]` entries here for any number used in a risk, mitigation or trigger.
