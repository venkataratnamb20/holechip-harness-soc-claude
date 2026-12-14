# Risk register: wren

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
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift | 4 | 3 | competitive-analyst | Date every source; refresh S2 with `/npu:compete --refresh` before G2 | A tracked competitor announces a new product | Open |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Fewer SoC teams adopt the open IP than the 9-design SOM, so the cost per adopter rises above USD 1.04 M (nre-cost-model.md) | 3 | 4 | product-manager | Sign one launch partner before release; publish the FPGA kit and model zoo early; track design-ins each quarter | Fewer than 2 [A2] partner design-ins one year after release | Open |
| RISK-008 | Mid-range FPGA boards or vendor tool seats cost more than assumed, or the full configuration does not fit board A | 2 | 2 | cad-engineer | Re-verify board price and capacity before purchase; fall back to the high-end board B for the matrix engine | Synthesis of the full configuration exceeds 80% [A3] of board A's logic | Open |
| RISK-009 | The open compiler misses the 90% compile-coverage target (WL-16), so adopters fall back to hand-written kernels | 3 | 4 | product-manager | Fund the compiler team from S4; run the model zoo in CI; publish coverage | Coverage below 75% [A4] at the FPGA pilot | Open |
| RISK-010 | Licensed always-on NPUs already meet or beat the Wren energy target, so the energy claim is parity at best and adopters see no efficiency reason to switch | 3 | 3 | product-manager | Read the Ceva and Syntiant energy results before G2; set the S3 energy target against them; lead on openness and the compiler | Any competitor's published keyword-spotting energy below 10 [A5] µJ per inference | Open |
| RISK-011 | Existing open RTL (NVDLA) and a self-sufficient licensed tiny NPU (Ceva NeuPro-Nano) narrow the differentiation to the open compiler and RISC-V programming model | 3 | 3 | product-manager | Make the open compiler and plain-C model the headline; publish compile coverage (WL-16) | A competitor announces an open compiler for its NPU | Open |
| RISK-012 | Production power and area targets rest on estimates with no partner-node anchors, so the 1 mW always-on and 1.0 mm² targets may not hold on the partner's libraries | 3 | 4 | chief-architect | Get SRAM density and leakage from the launch partner in S4; synthesise the matrix engine early | S4 synthesis exceeds a budget leaf by more than 20% [A6] | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RISK-001 | The open PDK cannot reach the production performance, power and area targets, so the pilot tile proves the flow but not product competitiveness | 4 | 4 | chief-architect | Keep pilot and production targets apart in the spec sheet; size the pilot to the shuttle; hold production numbers for the deferred commercial track | A production target is set from pilot-node data | Closed |
| RISK-004 | The open shuttle chosen for the pilot closes or changes terms before the design is ready | 3 | 4 | program-manager | Record the shuttle date with its source in the NRE model; plan an alternate shuttle and PDK | Shuttle date is inside the critical path of the schedule | Closed |

RISK-001 closed at S0: does not apply because the pilot is `fpga` and production silicon is a partner's chip on its own node, not an open-PDK tile.
RISK-004 closed at S0: does not apply because the pilot is `fpga`; no shuttle is booked.

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.

- [A2] Two partner design-ins in the first year after release is the minimum that keeps the 9-design SOM reachable.
- [A3] 80% logic use is the usual limit before FPGA timing closure becomes hard.
- [A4] 75% coverage at the pilot leaves time to reach 90% by release.
- [A5] The WL-01 energy target of 10 µJ per inference from the workload catalogue.
- [A6] The 20% margin the chief-architect holds on the energy and area roots in ppa-budget.md.

Re-rated at S2 (2026-12-14): RISK-005 likelihood 3 to 4 because five of six competitor rows are Low confidence and one source URL was not retained.

Add further `[A#]` entries here for any number used in a risk, mitigation or trigger.

## Sources

None yet. Add `[S#]` entries here for any number used in a risk, mitigation or trigger.
