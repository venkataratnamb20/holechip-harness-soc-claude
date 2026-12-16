# Risk register: client-npu-ip

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PRG-RISK-REGISTER | 0.6 | Draft | 2026-12-16 | program-manager |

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
| RISK-007 | Because the product owner fixed the pilot at 4x2 Tiny Tapeout tiles (about 0.15 mm² [A2], from 2x2 tiles of about 334 × 225 µm [S1]; roughly 1000 gates per 1x1 tile [S2]), a credible scaled-down NPU datapath with its local buffers may not fit, so the pilot could prove only a fragment of the IP | 3 | 4 | chief-architect | Fit plan accepted in ADR-0001 (4 × 4 array, one requantisation unit, operand streaming, reduced non-GEMM unit; 0.0803 mm² of cells against 0.0866 mm² usable [A3]); S3 keeps it: rank options (smaller MAC array, register-file buffers instead of SRAM, lower precision, time-multiplexed compute, pilot only the critical block); make the pilot area root in the PPA budget equal the 4x2 area so `budget_valid` enforces the fit | The S3 area estimate exceeds the 4x2 area at the planned utilisation | Mitigating |
| RISK-008 | Because the chosen pilot fills about 93% of the usable 4x2 area [A3], placement or routing may fail or miss the 50 MHz pilot clock, which would force a late cut | 2 | 3 | chief-architect | The Tiny Tapeout template targets 60% placement density and users report up to 80% working [S9], so 92.7% of the 60% budget is about 56% of the outline; harden an early netlist in S6; keep the INT4-mode removal and control trimming as pre-ranked fallbacks (ADR-0001) | First LibreLane run reports routing congestion or negative slack at 50 MHz [A4] | Mitigating |
| RISK-009 | Because the primary and backup pilot runs (TTSKY27a, TTSKY27b) are both Tiny Tapeout, which cancelled TT10 after Efabless closed [S3], one programme failure could leave the pilot without a run | 2 | 4 | program-manager | Keep ChipFoundry chipIgnite CI2705 (commitment 2027-03-20 [S4]) costed as the different-programme fallback (ADR-0002) | Tiny Tapeout moves TTSKY27a past June 2027 or cancels a Sky130 run | Open |
| RISK-010 | Because the leading PC processor vendors design their NPUs in-house, the licensable client market is small (base SOM about USD 2.6 M a year [S5]) and royalties alone take about 16 years to recover the release NRE [S6], so the IP may not pay back on client PCs alone | 4 | 4 | product-manager | Make production spend conditional on signed licensee interest; price licence fees to carry the release; plan adjacent segments for the same IP | Fewer than two evaluation licences or letters of intent by G3 | Open |
| RISK-011 | Because Windows exposes NPUs through vendor drivers and runtimes (MLPerf Client lists only Intel, AMD and Qualcomm NPU drivers [S7]), a new licensor's NPU may lack a supported runtime path, so licensees' PCs could not run Windows AI features on it | 4 | 5 | requirements-engineer | Budget the Windows driver and ONNX Runtime provider in the release plan (72 people-months [S6]); engage Microsoft's NPU driver programme in S4 | No working ONNX Runtime path on an FPGA prototype by the end of S7 | Open |
| RISK-012 | Because much of the licensable remainder is Chinese domestic and new Arm PC SoC vendors [S5], export controls may bar some licences, so the serviceable share may fall below the market model's base | 3 | 3 | program-manager | Classify the IP for export early; keep the sensitivity low case (4% serviceable share [S5]) in the business case | An export classification or a rule change restricts NPU IP licences to a target country | Open |
| RISK-013 | Because Quadric's licensee laptops ship in 2026 and MIPS, Cadence and Ceva offer wider configuration ranges [S8], the second-tier client SoC designs may be licensed before the CN-4K release in 2028, leaving too few design wins for the base SOM | 4 | 4 | product-manager | Sign evaluation licences before G3 (business-case condition 2); lead with the Windows path and terms sized for small volumes | Fewer than two evaluation licences or letters of intent by G3, or a target licensee announces another NPU IP | Open |
| RISK-014 | Because competitor efficiency figures carry no conditions (30, 350 and 18 TOPS/W [S8]) and no client NPU publishes power, the S3 power and efficiency targets may be set against misleading numbers | 3 | 3 | competitive-analyst | Set S3 power targets from the PPA budget and the workload energy rows, not from competitor claims; refresh S2 with `/npu:compete --refresh` before G2 | A competitor publishes measured NPU power on a client workload | Open |
| RISK-015 | Because the production power (1,500 mW), area (1.5 mm²) and clock (1.25 GHz) of the CN-4K core are estimates without synthesis on a reference node [S10], and S4 set a 1.4 GHz design clock to give the peak-throughput KPIs their 12% margin [S11], the published targets may be missed, which would weaken licensee trust in the datasheet | 3 | 4 | chief-architect | Synthesise one 4x4 PE tile and an SRAM bank on a 5 nm-class PDK in S5 and S6; keep the 0.15 mm² and 150 mW margins; if 1.4 GHz does not close, fall back to DP-02 (1.25 GHz, 0% peak margin) and ask the user for a waiver or an ECO on REQ-PERF-001 [S11] | Reference synthesis exceeds a leaf budget by more than its parent's margin, or the PE tile misses 1.4 GHz at the typical corner | Open |
| RISK-016 | Because WL-01 decode depends on the licensee's memory system (the core needs about 22.8 GB/s of weight reads out of a 64 GB/s port budget [S10]), a licensee with a narrow LPDDR interface or a busy fabric may not reach 12 tokens/s | 2 | 3 | requirements-engineer | State the memory-bandwidth assumption in the integration guide; S4 modelled WL-01 at 64 GB/s (32.79 tokens/s) and at a 34 GB/s share of a 64-bit LPDDR5X system (17.42 tokens/s, DP-06) [S11] | A licensee system gives the NPU less than about 24 GB/s sustained | Mitigating |
| RISK-017 | Because the ResNet-50 KPI (KPI-08, 701 inferences/s against 600) assumes a sustained utilisation of 0.5 of the 64x64 array and fails below 0.43 [S11], a real compiler mapping may miss REQ-PERF-009 and the published MLPerf result | 3 | 3 | performance-modeler | Cross-check the array's ResNet-50 utilisation with a cycle-level tool before G4 and record it with `npu-perf import`; keep the 1.4 GHz clock margin; the fallback CAND-03 does not help, a larger array would | The cycle-level cross-check reports a ResNet-50 utilisation below 0.45 | Open |
| RISK-018 | The pilot cell area holds only 7.2% margin against REQ-AREA-002 at the `Pilot` design point DP-51 [S11], below the 10% G3 margin, so it is reported in prose in performance-model.md section 5 rather than as a KPI row; REQ-PERF-012 (exactly 16 MACs at 50 MHz) is proven by the exact-target row KPI-51 and needs no waiver | 2 | 3 | chief-architect | Keep ADR-0001's fit under review with RISK-008; re-run the pilot KPIs after the pilot slice is synthesised | Pilot synthesis reports more cell area than REQ-AREA-002 allows | Mitigating |
| RISK-019 | Because the golden model's softmax, norm, activation and RoPE functions take INT8 inputs while the production W4A16 path feeds 16-bit activations to the non-GEMM unit (REQ-NUM-003) [S11], the 16-bit nonlinear datapath has no bit-exact reference or error bound yet | 3 | 3 | ml-numerics-engineer | Add 16-bit-input golden functions, tests and vectors under an ECO after G3 (or before G3 if the gate is re-run), and size BLK-nonlinear's 16-bit path in S5 from them | S6 RTL of BLK-nonlinear starts without a 16-bit golden function | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init; RISK-004 names the TTSKY27a shuttle; RISK-007 added for the fixed 4x2 tile |
| 0.2 | 2026-12-14 | program-manager | S1 refresh: RISK-007 to Mitigating (ADR-0001); added RISK-008 to RISK-012 (routing margin, single programme, small licensable market, Windows runtime path, export controls) |
| 0.3 | 2026-12-14 | program-manager | S2 refresh: RISK-011 likelihood raised to 4 (the Windows path is now the main differentiator); added RISK-013 (licensors reach laptops first) and RISK-014 (unconditioned competitor efficiency claims) |
| 0.4 | 2026-12-14 | program-manager | S3 refresh: RISK-008 to Mitigating at likelihood 2 (template density evidence); added RISK-015 (unsynthesised production PPA) and RISK-016 (licensee memory bandwidth for decode) |
| 0.5 | 2026-12-16 | program-manager | S4 refresh: RISK-015 adds the 1.4 GHz design clock; RISK-016 to Mitigating at likelihood 2 (DP-06 model); added RISK-017 (ResNet-50 utilisation), RISK-018 (pilot KPIs outside the G3 KPI table) and RISK-019 (16-bit nonlinear golden functions) |
| 0.6 | 2026-12-16 | program-manager | RISK-018 to Mitigating at likelihood 2: REQ-PERF-012 is the exact-target KPI-51 at the `Pilot` point DP-51 (RUN-9e399ebfb3), no waiver needed; the pilot-area margin remains |

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.
- [A2] The 4x2 area is estimated as twice the 2x2 footprint in [S1] (2 × 334 × 225 µm² ≈ 0.150 mm²); the exact 4x2 outline, including the routing channel between tile columns, is confirmed from the shuttle template in S3.
- [A3] Chosen pilot cell area 0.0803 mm² against 0.1443 mm² × 60% = 0.0866 mm² usable, from the tile fit in `docs/product-research/concept/nre-cost-model.md` and ADR-0001.
- [A4] The pilot clock target is 50 MHz, the clock used by earlier Tiny Tapeout systolic-array projects and stated as achievable by Tiny Tapeout.

Add further `[A#]` entries here for any number used in a risk, mitigation or trigger.

## Sources

- [S1] Tiny Tapeout, Analog specs (tile footprints on sky130A: 1x2 tiles about 160 × 225 µm, 2x2 tiles about 334 × 225 µm; 70 € per tile): https://tinytapeout.com/specs/analog/ (accessed 2026-12-14)
- [S2] Tiny Tapeout, FAQ (standard tile about 160 × 100 µm, enough for about 1000 digital logic gates; 24 general-purpose I/O pins): https://tinytapeout.com/faq/ (accessed 2026-12-14)
- [S3] Tiny Tapeout, Runs (TTSKY27a planned; submission deadline estimated May 2027; estimated shipping November 2027; dates are estimates and may change): https://www.tinytapeout.com/runs (accessed 2026-12-14); the same page lists TT10 as cancelled
- [S4] ChipFoundry home page (chipIgnite CI2705 commitment 2027-03-20, tapeout 2027-05-19, delivery 2027-11-03), accessed 2026-12-14: https://chipfoundry.io/
- [S5] Project file `docs/product-research/concept/market-sizing.md`, version 1.0: base SOM USD 2.56 M in 2029; licensable share 8% base, 4% low.
- [S6] Project file `docs/product-research/concept/nre-cost-model.md`, version 1.0: release NRE USD 11.19 M; royalties alone about 16 years; 72 people-months for runtime and drivers.
- [S7] MLCommons, MLPerf Client page (version 2.5; Intel, AMD and Qualcomm NPU drivers listed), accessed 2026-12-14: https://mlcommons.org/benchmarks/client/
- [S8] Project files `docs/product-research/competition/competitors.md` and `competitive-brief.md`, version 0.1: Quadric licensee laptops in 2026; configuration ranges of MIPS (1K to 96K MACs), Cadence (to 80 TOPS) and Ceva (4 to 256 TOPS per core); unconditioned efficiency claims of 30, 350 and 18 TOPS/W.
- [S9] Tiny Tapeout, `ttsky-verilog-template` `src/config.json` (`PL_TARGET_DENSITY_PCT` 60; users report up to 80 working), accessed 2026-12-14: https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/src/config.json
- [S10] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: production power 1,500 mW, area 1.5 mm², 1.25 GHz, 64 GB/s port budget, Low-confidence leaves; WL-01 weight reads about 22.8 GB/s.
- [S11] S4 documents CLIENTNPUIP-AP-DESIGN-SPACE, CLIENTNPUIP-AP-PERFORMANCE-MODEL and CLIENTNPUIP-AP-NUMERICS: DP-01 at 1.4 GHz with 12% peak margin, DP-02 at 1.25 GHz, DP-06 at 34 GB/s with 17.42 tokens/s (RUN-15fde73ddd); KPI-08 at 701 inferences/s, failing below a utilisation of 0.43 (RUN-127ac47f23, RUN-efc4f093bb); pilot KPIs at the `Pilot` point DP-51: KPI-51 an exact target at 0% margin, the pilot area at 7.2% (RUN-9e399ebfb3); INT8-only nonlinear golden functions (RUN-d58b7305ca).
