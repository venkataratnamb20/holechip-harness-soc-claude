# Risk register: secure-iot-mcu

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PRG-RISK-REGISTER | 0.6 | Draft | 2026-12-17 | program-manager |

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
| RISK-009 | Because the production die needs a licensed Bluetooth LE and 802.15.4 radio IP on a 40 nm class node, the IP may cost more than the USD 1.2 M assumed [A3] or arrive late, which would raise the production NRE or slip the launch | 3 | 4 | chief-architect | Request quotes from two radio-IP vendors before the production track starts (re-planned at the S4 rework: the quotes and interviews need the product owner and were not obtained in S4); keep the production NRE condition of the business case | No quote at or below the assumed cost by the G3 review | Open |
| RISK-010 | Because incumbents already ship NPU-equipped wireless MCUs (nRF54LM20B, Balletto B1, EFR32MG24), a price cut by any of them could close the price gap SIM-1 relies on, which would cut the obtainable share | 4 | 4 | product-manager | Track distributor prices quarterly; keep the energy and security differentiators measurable; refresh S2 before G2 | A reference NPU-equipped part lists below the SIM-1 target ASP at a distributor | Open |
| RISK-011 | Because SIM-1 uses a RISC-V application core instead of the Cortex-M33 of the references, device makers may reject it for software-ecosystem reasons, which would shrink the serviceable share | 3 | 3 | product-manager | Zephyr support and a security-firmware port before sampling; ask OEMs in interviews | Two or more interviewed OEMs name the core as a blocker | Open |
| RISK-012 | Because the Sky130 tile price, dev-kit price and chip-ownership terms for TTSKY27a were not confirmed (only the TTIHP25b FAQ was read), the pilot cost or terms may differ | 2 | 2 | program-manager | Read the Tiny Tapeout calculator and terms before submission; silicon is under 1% of the pilot cost [S3] | Calculator price or terms differ from the NRE model | Open |
| RISK-013 | Because every production NRE line is an estimate and not a quote, the production NRE may exceed the USD 16 M condition of the business case [S2] | 4 | 4 | program-manager | Get foundry, EDA and IP quotes before the production track starts (re-planned at the S4 rework: the quotes and interviews need the product owner and were not obtained in S4); keep the sensitivity table current | Any quote above its estimate by more than 25% [A4] | Open |
| RISK-015 | Because the S1 radio-current and sleep targets (4.5 mA RX, 5.5 mA TX, 2.0 µA sleep [S4]) trail the volume Bluetooth LE parts (0.7 µA sleep, 3.4 mA RX, 4.8 mA TX on the nRF54L15 [S4]), battery life would be worse than the incumbent's, which breaks MR-019 | 4 | 4 | chief-architect | Set S3 targets at parity (sleep at most 1.0 µA, RX plus TX at most 8.2 mA [S2]); choose radio IP and node in S4 against them | The G2 spec sheet keeps any of these above the parity values | Mitigating |
| RISK-016 | Because the S2 scorecard shows no criterion where SIM-1 leads the best competitor (the EFR32MG24 leads the adjusted totals [S4]), design wins depend on price and on subset leads, which incumbents can erase | 4 | 4 | product-manager | Keep the differentiators measurable (published energy per inference, isolated secure core, price); re-score in S3 with the G2 targets; OEM interviews before G3 | OEM interviews name no reason to choose SIM-1 over the EFR32MG24 | Open |
| RISK-017 | Because the always-on ML energy targets (60 µJ per keyword inference, 45 µJ per anomaly inference, 300 µA listening [S5]) rest on estimated 40 nm constants and an assumed buck-converter efficiency, the first silicon may miss them, which would remove the ML-energy differentiator | 3 | 4 | chief-architect | S4 model at the supply plane: KPI-03 15.93 µJ (73.46 % margin), KPI-04 13.06 µJ, listening 122.8 µA [S6]; holds with a linear regulator at 3.6 V (26.17 %); fails by 1.877 % only with every constant pessimistic [S6]; measure cycles and energy on the FPGA prototype and with node data (VP-004 to VP-006) | Prototype energy per operation above 4 pJ, or regulator efficiency below 0.6 | Open |
| RISK-014 | Because the segment-A attach rate (4% of Bluetooth shipments [S2]) is an assumption, the SOM may stay at the low case, which would push payback past the product life | 3 | 4 | product-manager | Interview at least three smart-home OEMs before the production track starts (re-planned at the S4 rework: the quotes and interviews need the product owner and were not obtained in S4) [S2] | Interviews support less than 4% [S2] | Open |
| RISK-018 | Because the production die estimate (4.82 mm² from 4.446 mm² of cell and macro area [S6]) rests on the S3 area leaves, an assumed 0.7 µm² per gate at 40 nm and assumed placement densities, with the secure domain already 0.15 mm² over its S3 leaf (ADR-0012), its 3.6 % headroom to the 5.0 mm² cap can vanish, which would break REQ-AREA-002 and the unit cost | 4 | 4 | chief-architect | Get 40 nm library, NVM and radio-IP area quotes; floorplan analysis (VP-055); candidates to cut: the 16 KB boot ROM to 8 KB, the masked AES datapath to 64 bits | Any block quote more than 0.18 mm² above its leaf | Open |
| RISK-019 | Because the crypto KPIs (secure boot 20.81 ms, ECDH 10.97 ms, CCM 10,740 packets per second [S6]) rest on OpenTitan's published engine cycle counts, an estimated 2,000-cycle CCM firmware loop and engines on a 64 MHz clock, a slower engine, added countermeasures or a 32 MHz crypto clock would miss REQ-PERF-006 (20.9 ms at 32 MHz [S6]) or thin REQ-PERF-005's 34.75 % margin | 3 | 4 | chief-architect | Keep the 64 MHz crypto clock (`clock-reset.md`); count engine and firmware cycles in S7 simulation (VP-012, VP-014) | Simulated scalar multiplication above 1,152,000 cycles [A6] or CCM above 4,000 secure-core cycles per packet | Open |
| RISK-021 | Because the always-on front end computes MFCCs in integer hardware while the reference keyword model was trained on TensorFlow's floating-point features, real speech, a different microphone or a microphone that only accepts PDM clocks above the front end's 800 kHz (ADR-0010) could shift features enough to cost accuracy below REQ-NUM-002's 90 % or force a design change | 2 | 4 | ml-numerics-engineer | Golden front end within 0.02 of the float features (`numerics.md`); coefficient memory lets the SDK match other feature settings; accuracy run with hardware features on the FPGA (VP-007) | Prototype top-1 below 91 % with hardware features | Open |
| RISK-022 | Because the masked AES's DOM S-box stage, the big-number engine and the 2:1 synchronous crossings must close timing at 64 MHz on an uncharacterised 40 nm library, the crypto clock may have to drop, which would miss REQ-PERF-006 | 3 | 4 | rtl-designer | One S-box share stage per cycle (`microarch-spec.md`); STA of the 2:1 paths (`clock-reset.md`); fall back to a faster ECDH ladder before lowering the clock | S9 synthesis slack negative on clk_crypto | Open |
| RISK-023 | Because PD_SEC powers down in Listening and Sleep and restores its session keys from a wrapped blob in application SRAM (ADR-0012), a flaw in the warm path could leak or replay keys, or a slow restore could delay radio events | 2 | 5 | chief-architect | AES-GCM wrap under an OTP key with an always-on counter as associated data; formal and simulation checks of the warm path (VP-019, VP-059); restore of about 79 µs hidden behind the crystal start-up | A VP-059 counterexample, or a restore above 200 µs | Open |
| RISK-024 | Because the licensed radio IP's integration ports, clocks and power domain are assumed in S5 before a vendor is chosen (RISK-009), its real interface may need port and register changes after G4 | 3 | 3 | rtl-designer | Keep the radio behind one OBI slave, one DMA master, an interrupt and an async FIFO (`microarch-spec.md`); confirm with the vendor's integration guide before S6 | The vendor's interface differs from the Port table | Open |
| RISK-025 | Because the pilot holds about 704 flip-flops, about 2.2 tiles' worth by Tiny Tapeout's rule of thumb before scan, scan insertion could push the 2x2 tile past routability | 3 | 3 | dft-engineer | Scan allowance of 3,300 µm² in the PD plan (87 % of the usable area); fallbacks of ADR-0001 (latches for the AES key, a 16-byte buffer) | Placement density above 70 % after scan insertion | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

| ID | Risk | Likelihood | Impact | Owner | Mitigation | Trigger | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| RISK-020 | Because the harness's performance engine modelled one compute roof per design point, the S4 crypto KPIs were cycle-equivalents rather than modelled engine runs | 1 | 1 | performance-modeler | Closed 2026-12-17: engine version 3 models the crypto engines and the secure core as engines with their own clocks (`perf/arch.toml`, `design-space.md`) | — | Closed |

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init; all six seed risks apply (open-shuttle pilot); added RISK-007 (fixed 2x2 tile) and RISK-008 (security certification and side channels) |
| 0.2 | 2026-12-14 | program-manager | S1 refresh: added RISK-009 to RISK-014 (radio IP, incumbent price cuts, RISC-V ecosystem, unverified Sky130 tile terms, production NRE without quotes, attach rate) |
| 0.3 | 2026-12-14 | program-manager | S2 refresh before G1: added RISK-015 (radio-power and sleep gap) and RISK-016 (no scorecard lead); RISK-010 likelihood raised from 3 to 4 after the scorecard |
| 0.4 | 2026-12-14 | program-manager | S3 refresh before G2: RISK-015 set to Mitigating (parity targets in the SRS and spec sheet, ADR-0004); added RISK-017 (always-on ML energy targets rest on estimates); RISK-007 cross-checked against the Tiny Tapeout flip-flop rule in the PPA budget |
| 0.5 | 2026-12-16 | chief-architect | S4 refresh before G3: RISK-017 updated with the S4 energy model and its sensitivity; added RISK-018 (die-area margin on estimated leaves), RISK-019 (crypto KPIs on published cycle counts and the 64 MHz crypto clock) and RISK-020 (cycle-equivalent crypto rows in the performance model) |
| 0.6 | 2026-12-17 | chief-architect | S4 and S5 rework after the independent review: RISK-017 at the supply plane, RISK-018 with the die estimate and the secure-domain growth (likelihood 4), RISK-019 with the CCM firmware estimate; RISK-020 closed (crypto engines modelled); mitigations of RISK-009, RISK-013 and RISK-014 re-planned; added RISK-021 (front-end feature fidelity) and the S5 risks RISK-022 to RISK-025 (crypto timing, secure warm restore, radio-IP integration, pilot flops with scan) |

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
- [S6] Project files `docs/architecture-and-plan/architecture/performance-model.md`, `design-space.md` and `docs/architecture-and-plan/micro-architecture/pd-plan.md`: KPI run RUN-d7dfb43097, sweep RUN-66408c2f42, sensitivity runs RUN-4e03c9f147 (pessimistic) and RUN-ec2ec4d7ec (linear regulator at 3.6 V), the listening derivation and the die estimate.
