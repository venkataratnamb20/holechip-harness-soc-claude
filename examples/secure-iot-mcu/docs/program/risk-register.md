# Risk register: secure-iot-mcu

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PRG-RISK-REGISTER | 0.5 | Draft | 2026-12-16 | program-manager |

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
| RISK-009 | Because the production die needs a licensed Bluetooth LE and 802.15.4 radio IP on a 40 nm class node, the IP may cost more than the USD 1.2 M assumed [A3] or arrive late, which would raise the production NRE or slip the launch | 3 | 4 | chief-architect | Request quotes from two radio-IP vendors before G3; keep the production NRE condition of the business case | No quote at or below the assumed cost by the G3 review | Open |
| RISK-010 | Because incumbents already ship NPU-equipped wireless MCUs (nRF54LM20B, Balletto B1, EFR32MG24), a price cut by any of them could close the price gap SIM-1 relies on, which would cut the obtainable share | 4 | 4 | product-manager | Track distributor prices quarterly; keep the energy and security differentiators measurable; refresh S2 before G2 | A reference NPU-equipped part lists below the SIM-1 target ASP at a distributor | Open |
| RISK-011 | Because SIM-1 uses a RISC-V application core instead of the Cortex-M33 of the references, device makers may reject it for software-ecosystem reasons, which would shrink the serviceable share | 3 | 3 | product-manager | Zephyr support and a security-firmware port before sampling; ask OEMs in interviews | Two or more interviewed OEMs name the core as a blocker | Open |
| RISK-012 | Because the Sky130 tile price, dev-kit price and chip-ownership terms for TTSKY27a were not confirmed (only the TTIHP25b FAQ was read), the pilot cost or terms may differ | 2 | 2 | program-manager | Read the Tiny Tapeout calculator and terms before submission; silicon is under 1% of the pilot cost [S3] | Calculator price or terms differ from the NRE model | Open |
| RISK-013 | Because every production NRE line is an estimate and not a quote, the production NRE may exceed the USD 16 M condition of the business case [S2] | 4 | 4 | program-manager | Get foundry, EDA and IP quotes before G3; keep the sensitivity table current | Any quote above its estimate by more than 25% [A4] | Open |
| RISK-015 | Because the S1 radio-current and sleep targets (4.5 mA RX, 5.5 mA TX, 2.0 µA sleep [S4]) trail the volume Bluetooth LE parts (0.7 µA sleep, 3.4 mA RX, 4.8 mA TX on the nRF54L15 [S4]), battery life would be worse than the incumbent's, which breaks MR-019 | 4 | 4 | chief-architect | Set S3 targets at parity (sleep at most 1.0 µA, RX plus TX at most 8.2 mA [S2]); choose radio IP and node in S4 against them | The G2 spec sheet keeps any of these above the parity values | Mitigating |
| RISK-016 | Because the S2 scorecard shows no criterion where SIM-1 leads the best competitor (the EFR32MG24 leads the adjusted totals [S4]), design wins depend on price and on subset leads, which incumbents can erase | 4 | 4 | product-manager | Keep the differentiators measurable (published energy per inference, isolated secure core, price); re-score in S3 with the G2 targets; OEM interviews before G3 | OEM interviews name no reason to choose SIM-1 over the EFR32MG24 | Open |
| RISK-017 | Because the always-on ML energy targets (60 µJ per keyword inference, 45 µJ per anomaly inference, 300 µA listening [S5]) rest on chief-architect estimates and no wireless-MCU competitor publishes a keyword-spotting energy figure to calibrate against, the first silicon may miss them, which would remove the ML-energy differentiator | 3 | 4 | chief-architect | Build an S4 energy model of the NPU, SRAM and NVM traffic; measure on the FPGA prototype in cycles and scale with the node's energy data. S4 status: the model gives 16.72 µJ per WL-01 inference at DP-02 (72 % margin) but only 0.4 % margin at pessimistic constants [S6] | The S4 model puts WL-01 above 54 µJ (the budget after margin [S5]) | Open |
| RISK-014 | Because the segment-A attach rate (4% of Bluetooth shipments [S2]) is an assumption, the SOM may stay at the low case, which would push payback past the product life | 3 | 4 | product-manager | Interview at least three smart-home OEMs before G3 [S2] | Interviews support less than 4% [S2] | Open |
| RISK-018 | Because the modelled production die area (4.221 mm² at DP-02 [S6]) rests on the S3 area leaves and an assumed 0.7 µm² per gate at 40 nm with no foundry or IP data, its 15.6 % margin to the 5.0 mm² cap can shrink (9.3 % at pessimistic constants [S6]), which would break REQ-AREA-002 and the unit cost | 3 | 4 | chief-architect | Get 40 nm library, NVM and radio-IP area quotes and rerun the sweep; keep the smaller-buffer point DP-01 as a fallback; budget the masked AES explicitly in S5 | Any quoted area leaf more than 10 % [A5] above its S3 estimate | Open |
| RISK-019 | Because the crypto KPIs (secure boot 20.81 ms, ECDH 10.97 ms [S6]) rest on OpenTitan's published engine cycle counts and need the crypto engines on a 64 MHz clock, a slower engine, added countermeasures or a 32 MHz crypto clock would miss REQ-PERF-006 (the 32 MHz variant misses it by 7.2 % [S6]) | 3 | 4 | chief-architect | Keep the 64 MHz crypto clock in the S5 clock plan; count engine cycles in S7 simulation against the golden model; keep the big-number engine programmable so its firmware can be optimised | A simulated P-256 scalar multiplication above 1,152,000 cycles [A6] | Open |
| RISK-020 | Because the harness's performance engine models one compute roof per design point, the S4 crypto KPIs are cycle-equivalents rather than modelled engine runs, so a reviewer or a later stage could read their GOP and roofline figures as real | 2 | 3 | performance-modeler | Label the crypto rows in `workload-analysis.md` and `roofline.md`; report the limitation to the harness maintainers (`quality/phase2-findings.md`); cross-check the crypto times in S7 simulation | A stage-3 document quotes a crypto GOP or intensity figure as a result | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init; all six seed risks apply (open-shuttle pilot); added RISK-007 (fixed 2x2 tile) and RISK-008 (security certification and side channels) |
| 0.2 | 2026-12-14 | program-manager | S1 refresh: added RISK-009 to RISK-014 (radio IP, incumbent price cuts, RISC-V ecosystem, unverified Sky130 tile terms, production NRE without quotes, attach rate) |
| 0.3 | 2026-12-14 | program-manager | S2 refresh before G1: added RISK-015 (radio-power and sleep gap) and RISK-016 (no scorecard lead); RISK-010 likelihood raised from 3 to 4 after the scorecard |
| 0.4 | 2026-12-14 | program-manager | S3 refresh before G2: RISK-015 set to Mitigating (parity targets in the SRS and spec sheet, ADR-0004); added RISK-017 (always-on ML energy targets rest on estimates); RISK-007 cross-checked against the Tiny Tapeout flip-flop rule in the PPA budget |
| 0.5 | 2026-12-16 | chief-architect | S4 refresh before G3: RISK-017 updated with the S4 energy model and its sensitivity; added RISK-018 (die-area margin on estimated leaves), RISK-019 (crypto KPIs on published cycle counts and the 64 MHz crypto clock) and RISK-020 (cycle-equivalent crypto rows in the performance model) |

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.
- [A2] Arithmetic, not a measurement: 2 × 2 tiles × 167 µm × 108 µm ≈ 0.072 mm², from the tile size in [S1].
- [A3] Radio-IP licence estimate from the NRE model (`docs/product-research/concept/nre-cost-model.md`, assumption A27 there), not a quote.
- [A4] Program-manager threshold: a quote more than 25% above its estimate triggers a re-plan of the production budget.
- [A5] Chief-architect threshold for RISK-018: 10 % on one leaf is about the whole margin left at the pessimistic constants.
- [A6] REQ-PERF-006's 20 ms at 64 MHz is 1,280,000 cycles; 1,152,000 keeps the G3 margin of 10 %.

## Sources

- [S1] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14: a single tile is about 167 × 108 µm; valid tile values 1x1, 1x2, 2x2, 3x2, 4x2, 6x2 or 8x2. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S2] Project file `docs/product-research/concept/business-case.md`, version 0.2: production conditions of at most USD 16 M NRE, sleep current at most 1.0 µA and RX plus TX at most 8.2 mA at 0 dBm; segment-A attach rate base case 4%; three OEM interviews before G3.
- [S3] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.2: silicon under 0.1% of the pilot subtotal.
- [S4] Project files `docs/product-research/competition/scorecard.md` and `benchmarks.md`, version 0.1, and `docs/product-research/concept/mrd.md`, version 0.2: weighted totals, radio and sleep currents, S1 targets.
- [S5] Project files `docs/product-research/requirements/srs.md` (0.2) and `ppa-budget.md` (0.1): energy and listening targets and the keyword-energy budget after margin.
- [S6] Project files `docs/architecture-and-plan/architecture/performance-model.md` and `design-space.md` (S4 drafts): KPI run RUN-82124d5b61 and the sensitivity checks.
