# Risk register: vta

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
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift | 3 | 3 | competitive-analyst | Date every source; refresh S2 with `/npu:compete --refresh` before G2 | A tracked competitor announces a new product | Open |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Because high-level synthesis gives less control over timing than hand-written RTL, the accelerator may not close timing at the planned fabric clock, which would cut the speedup | 3 | 3 | chief-architect | Pipeline the GEMM core; keep the clock a parameter; measure post-route timing early | Post-route timing fails at the planned clock | Open |
| RISK-008 | Because the board's FPGA has a fixed number of DSP slices and block RAMs, the chosen tensor shape and buffers may not fit, which would force a smaller, slower configuration | 3 | 3 | chief-architect | Budget DSP, LUT and block-RAM use per block in S3; keep shapes and buffers as parameters | Synthesis reports utilisation above the budget | Open |
| RISK-009 | Because adoption depends on the compiler community, researchers may not take up the accelerator, which would defeat the research-vehicle goal | 3 | 4 | product-manager | Tutorials, simulator for laptop use, RPC workflow that works out of the box | Fewer external users than the market-sizing base case by year 2 | Open |
| RISK-010 | Because the compiler back end, JIT runtime and driver must all change together, the end-to-end stack may slip, which would delay the first release | 3 | 3 | product-manager | Freeze the ISA early; build the simulator first; test end to end in CI | A WL-09 layer still fails bit-exactness one month before release | Open |
| RISK-011 | Because the first board is an older-generation part, it or its tool version may go end of life, which would strand users | 2 | 3 | cad-engineer | Pin the tool version in the toolchain lock; keep retargeting cheap (WL-07) | The board vendor announces end of life | Open |
| RISK-012 | Because COMP-nvidia-nvdla is open and much faster per MAC, researchers may adopt it and build their own compiler path, which would leave our accelerator a teaching tool only | 3 | 3 | competitive-analyst | Lead with end-to-end compiler integration and HLS editability; publish the speedup over the CPU early | A research group publishes results with the open RTL and the team's compiler | Open |
| RISK-013 | Because the power and WL-03 latency budget trees close with zero headroom after margin, any block estimate that grows in the first synthesis run breaks REQ-PWR-001 or REQ-PERF-003 | 3 | 3 | chief-architect | Re-run budget_rollup.py after the first synthesis and board measurement; move CPU-side layers to the accelerator first | budget_rollup.py reports a roll-up error | Open |
| RISK-014 | Because the CPU baseline behind every speedup target is an estimate, the 3x target may be easy or impossible once measured | 3 | 3 | chief-architect | Measure the CPU-only WL-01 latency on the board before G3 (OI-01) | Measured CPU latency differs from the catalogue estimate by more than 2x | Open |

## Closed risks

| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RISK-001 | The open PDK cannot reach the production performance, power and area targets, so the pilot tile proves the flow but not product competitiveness | 4 | 4 | chief-architect | Keep pilot and production targets apart in the spec sheet; size the pilot to the shuttle; hold production numbers for the deferred commercial track | A production target is set from pilot-node data | Closed |
| RISK-004 | The open shuttle chosen for the pilot closes or changes terms before the design is ready | 3 | 4 | program-manager | Record the shuttle date with its source in the NRE model; plan an alternate shuttle and PDK | Shuttle date is inside the critical path of the schedule | Closed |

Closed 2026-12-14 at S1: the brief puts an ASIC out of scope for the first release, so neither the open-PDK performance risk nor the shuttle risk applies (evidence: `docs/business/ideation.md`, constraints; `docs/business/nre-cost-model.md`, scope).

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.

Add further `[A#]` entries here for any number used in a risk, mitigation or trigger.

## Sources

None yet. Add `[S#]` entries here for any number used in a risk, mitigation or trigger.
