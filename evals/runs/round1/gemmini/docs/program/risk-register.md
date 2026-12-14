# Risk register: heron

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
| RISK-007 | Because the default configuration rides on the lab's shared test chip, a slip of the lab's tapeout slot may delay silicon evidence by a full cycle, which would leave area claims unproven | 3 | 3 | program-manager | Keep the FPGA-only scenario as fallback; freeze the default configuration two months before the lab's tapeout date [A2] | The lab's tapeout calendar moves or the slot area shrinks | Open |
| RISK-008 | Because the harness PDK flag only offers open PDKs, the project state names `ihp-sg13g2` while the test chip uses a commercial FinFET node under NDA, which could mislead later stages | 4 | 2 | cad-engineer | ADR-0001 records the real node; keep PDK files outside the repository | A later stage reads the PDK from `.npu/state.json` | Open |
| RISK-009 | Because adoption value rests on assumed group counts, fewer groups may adopt than the market sizing assumes, which would weaken the case for course and industry support | 3 | 3 | product-manager | Track adopters and citations after release; publish tutorials and course labs (IDEA-04) | Fewer than 3 external groups [A3] use it within a year of release | Open |
| RISK-010 | Because layers the array cannot run stay on the in-order host, end-to-end speedup may fall short of the WL-01 target even with a fast array, which would undercut the brief's success criterion | 3 | 4 | chief-architect | Run pooling, activation and requantisation on the accelerator; measure host-side time per layer on FPGA simulation early | Host time exceeds 50% [A4] of WL-01 runtime in early simulation | Open |
| RISK-011 | Because NVDLA leads on configurability and efficiency, a community port of it into a RISC-V SoC with Linux support could erase the integration differentiator, which would weaken adoption | 2 | 3 | competitive-analyst | Re-run S2 with `--refresh` before G2 and each release; publish end-to-end results early | A public NVDLA integration with a RISC-V host under Linux appears | Open |
| RISK-012 | Because the power budget leaves 10 mW [A5] of headroom on estimates with Low confidence, post-layout power may exceed the 500 mW [A5] share, which would force a lower clock on the test chip | 3 | 3 | chief-architect | Re-estimate after S4 synthesis; keep the 500 MHz [A5] bring-up floor in REQ-CLK-002 | Post-synthesis power above 450 mW [A5] | Open |
| RISK-013 | Because the 4-entry [A6] TLB is sized by judgement, page-walk stalls may push WL-08 overhead past 10% [A6], which would weaken the system-level claim | 2 | 3 | chief-architect | Make TLB entries a generator parameter; sweep it on FPGA simulation in S4 | WL-08 overhead above 10% [A6] in simulation | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses.

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.

- [A2] Two months of configuration freeze before tapeout is the lab's usual physical-design window; program-manager estimate.
- [A3] Three external groups in the first year is the minimum that shows adoption beyond the lab; product-manager judgement.
- [A5] Power headroom, share, bring-up clock and threshold from docs/requirements/ppa-budget.md and the SRS.
- [A6] TLB size and overhead target from REQ-IF-003 and REQ-PERF-006.
- [A4] If host-side layers take more than half the runtime, Amdahl's law caps end-to-end speedup at two times the host-only share; chief-architect threshold.

## Sources

None yet. Add `[S#]` entries here for any number used in a risk, mitigation or trigger.
