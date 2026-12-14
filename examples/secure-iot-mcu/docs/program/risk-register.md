# Risk register: secure-iot-mcu

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PRG-RISK-REGISTER | 0.1 | Draft | 2026-12-14 | program-manager |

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
| RISK-004 | The open shuttle chosen for the pilot (TTSKY27a) closes or changes terms before the design is ready | 3 | 4 | program-manager | Record the shuttle date with its source in the NRE model; plan an alternate shuttle and PDK | Shuttle date is inside the critical path of the schedule | Open |
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift | 3 | 3 | competitive-analyst | Date every source; refresh S2 with `/npu:compete --refresh` before G2 | A tracked competitor announces a new product | Open |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Because the product owner fixed the pilot at 2x2 Tiny Tapeout tiles (about 0.072 mm² [S1][A2]), far below any credible area for a wireless MCU with an NPU and security blocks, the pilot can hold only one critical block, so most of the SoC is unproven in silicon before production | 5 | 3 | chief-architect | S1 tile-fit plan with ranked options; pilot only the critical block; record the choice as an ADR; prove the rest on FPGA and in simulation | The S1 die-size estimate of the chosen pilot block exceeds the 2x2 usable area after all fit options | Open |
| RISK-008 | Because the product sells on security, a missing or failed security certification (PSA Certified or SESIP level the buyers ask for) or a side-channel weakness in the crypto or secure-boot blocks blocks design wins | 3 | 4 | chief-architect | Plan certification targets in S1 and S3; constant-time and masked crypto designs; side-channel review before tape-out | A target customer or evaluation lab names a certification level the plan does not meet | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init; all six seed risks apply (open-shuttle pilot); added RISK-007 (fixed 2x2 tile) and RISK-008 (security certification and side channels) |

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.
- [A2] Arithmetic, not a measurement: 2 × 2 tiles × 167 µm × 108 µm ≈ 0.072 mm², from the tile size in [S1].

## Sources

- [S1] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14: a single tile is about 167 × 108 µm; valid tile values 1x1, 1x2, 2x2, 3x2, 4x2, 6x2 or 8x2. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
