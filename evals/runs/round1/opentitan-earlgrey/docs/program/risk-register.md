# Risk register: kestrel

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
| RISK-007 | Because the pilot is an FPGA prototype (ADR-0001), embedded flash, OTP and the entropy source stay unproven until a partner tapes out, which could delay certification | 3 | 4 | chief-architect | Specify macro interfaces early; ask the first partner for an MPW with those macros | No partner commits to an MPW before the open release | Open |
| RISK-008 | Because a partner's first chip needs about 15 years of year-3 data-centre volume to recover its NRE (nre-cost-model.md), no manufacturer may build the chip | 3 | 5 | product-manager | Bring client and IoT volume into the partner case; let several partners share masks or the market | No partner signs a production commitment within 12 months of the release [A2] | Open |
| RISK-009 | Because certification labs may not accept an open design without a single responsible vendor, the chip may miss Common Criteria or FIPS 140 evaluation | 3 | 4 | program-manager | Engage a lab during S3; keep verification and documentation evaluation-ready | A lab declines to scope the evaluation | Open |
| RISK-010 | Because physical-attack hardening is still open in the brief, side-channel or fault attacks on key operations may break the root of trust in the field | 3 | 5 | chief-architect | Decide the hardening level by ADR in S3; keep masking and glitch-detection hooks in the architecture | A published attack on a comparable open crypto core | Open |
| RISK-011 | Because the 2 s host-release budget [A3] rests on a 25 MB/s quad-SPI read of a 32 MB image, larger host images or slower flash parts would break REQ-PERF-002 | 3 | 3 | chief-architect | Budget headroom of 370 ms; allow partial verification by signed manifest regions in firmware | A platform owner reports a host image above 40 MB [A3] | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses.

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.

- [A2] Partner commitment checkpoint set by the product manager.
- [A3] WL-02 and REQ-PERF-002 figures, from docs/requirements/srs.md.

Add further `[A#]` entries here for any number used in a risk, mitigation or trigger.

## Sources

None yet. Add `[S#]` entries here for any number used in a risk, mitigation or trigger.
