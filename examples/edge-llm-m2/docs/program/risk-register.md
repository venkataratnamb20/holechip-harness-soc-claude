# Risk register: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PRG-RISK-REGISTER | 0.2 | Draft | 2026-12-14 | program-manager |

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
| RISK-007 | Because the market-sizing SOM is about 11,600 modules a year [A2] against a production break-even of about 399,000 modules [A3], the production die may never recover its NRE, which would stop the product after the pilot | 4 | 5 | product-manager | Gate production on design-win evidence (letters of intent) well above the SOM; look for NRE reductions (partner silicon, shared IP); keep the pilot cheap | No OEM letter of intent for volume by the end of pilot bring-up | Open |
| RISK-008 | Because TTSKY27a has only a planned deadline month (May 2027) [S1] and the pilot needs the largest 8x2 configuration at 84% fill [A4], the GDS may miss the run or not fit, which would delay pilot silicon by about five months | 3 | 3 | program-manager | Plan GDS for 2027-04-15; backup TTSKY27b (ADR-0001); fit options: four MACs instead of eight, KV cache off-tile | Post-synthesis cell area above 0.173 mm² [A4], or the runs page fixes a date before 2027-04-15 | Open |
| RISK-009 | Because Sky130 tile prices and chip ownership terms are not published outside the Tiny Tapeout calculator [S2], the pilot cost or the use of pilot chips in customer demos may differ from the plan | 2 | 2 | program-manager | Read the calculator and terms of service before committing; the cost is insensitive to the tile price | Calculator price above EUR 300 per tile, or terms forbid demos [A5] | Open |
| RISK-010 | Because DRAM prices move with the memory cycle, the 4 GB LPDDR4X on each module may cost more than the USD 18 assumed [A6], which would cut the unit margin and raise the break-even volume | 3 | 3 | product-manager | Track contract DRAM prices; keep a 2 GB SKU option for 1B-class models; quote two DRAM suppliers | Module unit cost estimate above USD 60 [A6] | Open |
| RISK-011 | Because the reference models carry licence terms (Llama 3.2 Community License, AGPL-3.0 for YOLO11) [S3], a bundled model zoo or demo may need licences the company lacks, which would delay customer evaluations | 2 | 3 | product-manager | Ship demos with Apache-2.0 or MIT models (Qwen3-1.7B, Phi-4-mini) and a permissively licensed detector; review licences before each release | A customer evaluation kit includes a model without a cleared licence | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init |
| 0.2 | 2026-12-14 | program-manager | S1 refresh: added RISK-007 to RISK-011 (production payback, pilot shuttle and fit, Sky130 terms, DRAM cost, model licences) |

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.
- [A2] Year-3 SOM of about 11,600 modules a year, from `docs/product-research/concept/market-sizing.md` version 0.1 (an estimate built on assumed attach rate and ASP).
- [A3] Production break-even of about 399,000 modules, from `docs/product-research/concept/nre-cost-model.md` version 0.2 (estimates, not quotes).
- [A4] Pilot cell area of 0.1449 mm² needing an 8x2 Tiny Tapeout configuration at 84% fill, whose usable area at 60% utilisation is 0.173 mm², from the tile fit in `docs/product-research/concept/nre-cost-model.md`.
- [A5] Trigger price of EUR 300 per tile is the high end of the NRE sensitivity table.
- [A6] Module unit cost of USD 48 with 4 GB LPDDR4X at about USD 18, and the USD 60 high case, from `docs/product-research/concept/nre-cost-model.md`.

## Sources

- [S1] Tiny Tapeout runs page, read 2026-12-14: TTSKY27a planned with a May 2027 submission deadline. https://www.tinytapeout.com/runs
- [S2] Tiny Tapeout customer FAQ, last updated 2025-09-29, read 2026-12-14: Sky130 pricing is in the calculator; no Sky130 ownership terms stated. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S3] Model licences, read 2026-12-14: Llama 3.2 Community License (https://huggingface.co/meta-llama/Llama-3.2-1B); YOLO11 under AGPL-3.0 or an enterprise licence (https://docs.ultralytics.com/models/yolo11/).
