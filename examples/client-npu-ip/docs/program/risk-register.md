# Risk register: client-npu-ip

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PRG-RISK-REGISTER | 0.1 | Draft | 2026-12-14 | program-manager |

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
| RISK-004 | The open shuttle chosen for the pilot (TTSKY27a, listed as planned with an estimated May 2027 submission deadline [S3]) closes or changes terms before the design is ready | 3 | 4 | program-manager | Record the shuttle date with its source in the NRE model; plan an alternate shuttle and PDK | Shuttle date is inside the critical path of the schedule, or Tiny Tapeout moves the TTSKY27a deadline | Open |
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift | 3 | 3 | competitive-analyst | Date every source; refresh S2 with `/npu:compete --refresh` before G2 | A tracked competitor announces a new product | Open |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Because the product owner fixed the pilot at 4x2 Tiny Tapeout tiles (about 0.15 mm² [A2], from 2x2 tiles of about 334 × 225 µm [S1]; roughly 1000 gates per 1x1 tile [S2]), a credible scaled-down NPU datapath with its local buffers may not fit, so the pilot could prove only a fragment of the IP | 4 | 4 | chief-architect | S3 fit plan and ADR: rank options (smaller MAC array, register-file buffers instead of SRAM, lower precision, time-multiplexed compute, pilot only the critical block); make the pilot area root in the PPA budget equal the 4x2 area so `budget_valid` enforces the fit | The S3 area estimate exceeds the 4x2 area at the planned utilisation | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init; RISK-004 names the TTSKY27a shuttle; RISK-007 added for the fixed 4x2 tile |

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.
- [A2] The 4x2 area is estimated as twice the 2x2 footprint in [S1] (2 × 334 × 225 µm² ≈ 0.150 mm²); the exact 4x2 outline, including the routing channel between tile columns, is confirmed from the shuttle template in S3.

Add further `[A#]` entries here for any number used in a risk, mitigation or trigger.

## Sources

- [S1] Tiny Tapeout, Analog specs (tile footprints on sky130A: 1x2 tiles about 160 × 225 µm, 2x2 tiles about 334 × 225 µm; 70 € per tile): https://tinytapeout.com/specs/analog/ (accessed 2026-12-14)
- [S2] Tiny Tapeout, FAQ (standard tile about 160 × 100 µm, enough for about 1000 digital logic gates; 24 general-purpose I/O pins): https://tinytapeout.com/faq/ (accessed 2026-12-14)
- [S3] Tiny Tapeout, Runs (TTSKY27a planned; submission deadline estimated May 2027; estimated shipping November 2027; dates are estimates and may change): https://www.tinytapeout.com/runs (accessed 2026-12-14)
