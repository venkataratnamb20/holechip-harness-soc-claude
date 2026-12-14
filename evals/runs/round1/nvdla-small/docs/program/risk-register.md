# Risk register: lynx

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
| RISK-007 | Because the pilot is an FPGA platform (ADR-0001), integrators may doubt the area and power targets of the smallest configuration, which would slow the first third-party tape-out | 3 | 3 | chief-architect | Publish synthesis area and power estimates with the release; keep the optional test-chip scenario costed | Two or more integrators ask for silicon evidence | Open |
| RISK-008 | Because the IP earns no revenue, the sponsor may cut the release team if adoption is slow, leaving integrators with unmaintained RTL and driver | 2 | 4 | product-manager | Set adoption checkpoints in the business case; publish the roadmap | Fewer than two external integrations announced 12 months after release [A2] | Open |
| RISK-009 | Because licensed vision DSP and accelerator IP from established vendors already ships with mapping tools [A3], integrators may prefer them despite royalties | 3 | 3 | competitive-analyst | Match framework import (Caffe, TensorFlow) and publish a comparison in S2 | A competitor drops royalties or opens its programming model | Open |
| RISK-010 | Because the 64-MAC array is sized on an assumed 65% utilisation [A4], WL-03 may fall below 5 frames/s if depthwise and 1x1 layers map poorly, which would miss a Must requirement | 3 | 4 | chief-architect | Build the S4 performance model first; keep the MAC count a build parameter (REQ-SW-004) | Performance model shows utilisation below 60% [A4] on WL-03 | Open |
| RISK-011 | Because every PPA leaf is an estimate with no synthesis data, the 0.6 mm² area cap [A5] may not close with 128 KB of SRAM | 3 | 3 | chief-architect | Early synthesis in S4; buffer size is a build parameter | First synthesis exceeds the area root minus its margin | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses.

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.
- [A2] Adoption checkpoint set by the product manager.
- [A4] Utilisation figures from docs/requirements/srs.md section 4.
- [A5] Area cap of REQ-AREA-001.
- [A3] Vendor press releases of 2017 list Caffe and TensorFlow mapping tools (see docs/competition/competitors.md once S2 runs).

Add further `[A#]` entries here for any number used in a risk, mitigation or trigger.

## Sources

None yet. Add `[S#]` entries here for any number used in a risk, mitigation or trigger.
