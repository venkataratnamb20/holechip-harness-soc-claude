# Risk register: smart-camera-soc

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PRG-RISK-REGISTER | 0.6 | Draft | 2026-12-16 | program-manager |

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
| RISK-004 | Because TTIHP27a closes on 2027-03-08 [S1], about twelve weeks after the concept date, the NPU slice may not reach a clean GDS in time, which would push the pilot to a 2027 Europractice IHP run whose dates are not yet published [S2] | 4 | 3 | program-manager | Freeze the slice scope now (WL-14, ADR-0001); golden model first, then RTL; weekly GDS-readiness check; keep the Europractice IHP backup costed (nre-cost-model.md) | The slice is not DRC and LVS clean on 2027-02-15, two weeks before the 2027-03-01 GDS-ready date [A2] | Open |
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift; camera SoC vendors refresh every one to two years (CV25 in 2019, CV72S in 2023, V861 in 2026) [S8] | 3 | 3 | competitive-analyst | Date every source; refresh S2 with `/npu:compete --refresh` before G2 and before the production commitment | A tracked competitor announces a new camera SoC or publishes power or frame-rate data | Open |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Because Tiny Tapeout IHP chips are loaned for up to two years, cannot be sold and ship only to the EU or Switzerland [S3], the pilot chips cannot be shown in paid demos or evaluated outside those countries, which limits customer sampling from the pilot | 3 | 2 | program-manager | Plan bring-up with an EU-based lab or partner; use FPGA demos for customers; never count pilot chips as samples for revenue | A customer asks for pilot silicon outside the EU or Switzerland | Open |
| RISK-008 | Because the professional camera unit count (60 M a year [A3]) and the attach rates are assumptions, the year-3 SOM of USD 6.35 M [S4] may be overstated, which would stretch the production payback further | 3 | 4 | product-manager | Buy or obtain an Omdia or Novaira unit count; interview at least five camera ODMs on detection attach and price in S2 or S3 | Any source puts professional camera units below 30 M a year [A3] | Open |
| RISK-009 | Because the production NRE of USD 23.02 M [S5] rests on estimates, not quotes, and breaks even only after about 7.1 years of year-3 volume [S5], the production track may not pay back within the six-year product life [A4] | 4 | 4 | product-manager | Get mask, IP and EDA quotes before G3; seek an anchor customer or co-funding; consider licensing the ISP and codec on royalty terms to cut NRE | Quotes put production NRE above USD 25 M [A5], or no anchor customer commits by G3 | Open |
| RISK-010 | Because the MVP keeps a 16-bit in-package DDR3L like the RV1106 [S6] while adding two-exposure HDR, 3D noise reduction, H.265 and a 1 TOPS NPU on a 4MP stream, DRAM bandwidth may not carry all of them at 30 frames/s, which would force lower frame rates or a wider bus | 3 | 4 | chief-architect | S3 PPA budget plans 2,294 MB/s, 61% of the DDR3L-1866 peak [S10] (ADR-0003); S4 model confirms the pipeline is DRAM-bound with KPI-04 at 13.86 % margin on the 2,612 MB/s cap [S11]; levers: NPU layer fusion and compressed weights, encoder reference compression; 32-bit DDR3L kept as design point DP-06 (needs an ECO on REQ-MEM-001) | The S4 traffic model exceeds 70% of the DDR3L peak [A6] | Mitigating |
| RISK-011 | Because component inflation driven by AI data centres is expected to continue through 2027 [S7], the in-package DRAM die may cost more than the unit-cost estimate assumes, which would cut the unit margin | 3 | 3 | product-manager | Quote known-good DRAM dies from two suppliers in S3; keep the DRAM capacity at 2 Gb; track the unit-cost sensitivity in the NRE model | A DRAM die quote is more than 25% above the estimate [A7] | Open |
| RISK-012 | Because Rockchip and Hailo publish SDKs with model zoos and frame rates while SCS-1 has no toolchain yet (software score 3 against 7) [S9], camera makers may not design in SCS-1 even if the silicon meets its targets | 4 | 4 | product-manager | Plan the SDK in S3 as Must requirements (MR-011, MR-021): ONNX import, operator list, model zoo with published frame rates; start the compiler with the pilot golden model | The S3 SDK plan cannot name the operator set of WL-01 and WL-03 | Open |
| RISK-013 | Because low-cost RISC-V camera SiPs with in-package DRAM such as the Allwinner V861 (1 TOPS, 128 MB, 9 x 9 mm) [S9] keep lowering the consumer price floor, the consumer ASP of USD 8 [S4] may not hold | 3 | 3 | product-manager | Lead with the IDEA-02 channels where supply eligibility matters; keep the die small; recheck consumer prices in S3 | A volume price below USD 6 for a 1-TOPS camera SoC is published [A8] | Open |
| RISK-014 | Because the OURS power and cost leads rest on targets (Low confidence) and on competitors not publishing power [S9], the claimed differentiators may not survive measured data | 3 | 4 | chief-architect | Build the WL-12 power budget bottom-up in S3; S4 model gives 757.6 mJ per pipeline-second (815 mJ over the full second, 18.5 % margin) at DP-03 with the rest of the SoC at its budget leaves, but only 3.3 % at the low technology corner [S11][A10]; replace the 22 nm energy assumptions with library data before any external claim | The S3 PPA budget cannot close WL-12 at 1.0 W with margin, or a 22 nm library puts the S4 model's WL-12 energy above 900 mJ per pipeline-second [A10] | Open |
| RISK-015 | Because no public 22 nm standard-cell or SRAM density was available in S3, the production die area and its cost rest on logic-size estimates (6,500 kGE cap [S10]) without an area anchor, so the USD 4.50 unit cost may be wrong | 3 | 3 | chief-architect | S4 anchors the NPU area on Gemmini's Intel 22FFL figures (2.091 mm² modelled at DP-03) [S11]; get a 22 nm library and SRAM compiler data under NDA; recompute die area and die cost; update the unit cost in the NRE model | The S4 die-area estimate puts die cost above USD 1.5 [A9] | Open |
| RISK-016 | Because the pipeline power (885 mW allocated of 1,000 mW [S10]) and the DRAM traffic (2,294 MB/s of a 2,612 MB/s cap [S10]) leave little headroom, a late block (a larger ISP or encoder IP than assumed) may break REQ-PWR-001 or REQ-MEM-003 | 3 | 4 | chief-architect | Choose ISP and codec IP with published power at 4MP@30; keep frame-buffer compression as an option; re-run the budget at every IP choice | Any IP quote states more power or bandwidth than its budget leaf | Open |
| RISK-017 | Because the S4 model applies one utilisation (0.30) to every workload and the vector unit's depthwise and C2PSA rates are estimates [S11], WL-03 (REQ-PERF-002) or WL-01 (REQ-PERF-001) may miss their frame rates if the vector unit is slower than assumed; on a plain systolic array WL-03 would reach only about 23 frames/s [S11] | 3 | 4 | chief-architect | Cycle-level cross-check of DP-03 on WL-01 and WL-03 (SCALE-Sim or ZigZag, recorded with `npu-perf import`) before G4; size the vector unit's MACs from it in S5; CAND-04 is the fallback (ADR-0006) | The cross-check gives WL-03 below 33 frames/s or WL-01 below 22 frames/s, the targets plus the G3 margin [A11] | Open |
| RISK-018 | Because INT8 accuracy on WL-02 and WL-04 is not yet measured on SCS-1's numerics (only Hailo-15L's 97.4 % on YOLO11n is published [S9]), REQ-NUM-003 (97 % of FP32 mAP) may be missed | 3 | 4 | ml-numerics-engineer | S6 quantisation study through the golden model; per-layer INT16 activations (REQ-NUM-002) on the detection head; per-channel weight scales | The quantised mAP is below 97 % of FP32 on WL-02 or WL-04 with INT16 on the detection head | Open |
| RISK-019 | Because scan, compression, MBIST and the IEEE 1687 network add about 170 kGE to the production logic while the S3 logic tree leaves 100 kGE of headroom [S12], REQ-AREA-001's 6,500 kGE may be exceeded unless the block leaves already include their test logic | 3 | 2 | chief-architect | Confirm in S6 synthesis whether the licensed ISP, encoder and core leaves include DFT; if not, take the DFT logic from block synthesis margins or ask the user for an ECO on the S3 logic tree (ADR-0008 keeps the pilot's DFT inside its area headroom) | S6 synthesis puts allocated logic plus DFT above 5,850 kGE [S12] | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init |
| 0.2 | 2026-12-14 | program-manager | S1 refresh: RISK-004 made specific to TTIHP27a; added RISK-007 to RISK-011 (pilot terms, market size, production NRE, DRAM bandwidth, DRAM cost) |
| 0.3 | 2026-12-14 | program-manager | S2 refresh: RISK-005 re-rated with camera SoC refresh cadence; added RISK-012 (software gap), RISK-013 (low-cost RISC-V SiP price floor), RISK-014 (power and cost leads rest on targets) |
| 0.4 | 2026-12-14 | program-manager | S3 refresh: RISK-010 moved to Mitigating with the DRAM bandwidth budget (ADR-0003); added RISK-015 (no 22 nm area anchor) and RISK-016 (thin power and bandwidth headroom) |
| 0.5 | 2026-12-16 | program-manager | S4 refresh: RISK-010, RISK-014 and RISK-015 updated with the S4 performance model; added RISK-017 (vector-unit and depthwise rates unverified) and RISK-018 (quantised accuracy unmeasured) |
| 0.6 | 2026-12-16 | program-manager | S5 documents: added RISK-019 (DFT logic above the production logic headroom) |

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.

- [A2] Program-manager milestone: GDS-ready on 2027-03-01, one week before the TTIHP27a close, with a two-week clean-up window before it (ADR-0001).
- [A3] Professional camera units per year, the market-sizing assumption that carries the least evidence (market-sizing.md, A6).
- [A4] Product life of six years over which the production NRE should be recovered (nre-cost-model.md, A34).
- [A5] Trigger level set by the product manager, about 10% above the base production NRE.
- [A6] Trigger level set by the chief architect: 70% of peak DRAM bandwidth as the most a camera pipeline should plan to use.
- [A7] Trigger level set by the product manager.
- [A8] Trigger level set by the product manager, a quarter below the consumer ASP assumption.
- [A9] Trigger level: the 22 nm logic-die cost assumed inside the USD 4.50 unit cost (nre-cost-model.md, A33).
- [A10] Trigger level set by the chief architect: 900 mJ per pipeline-second leaves 10 % of the 1,000 mW cap of REQ-PWR-001 for the rest-of-SoC leaves to grow; the low corner uses utilisation 0.15, 1.0 pJ per operation and 160 pJ per DRAM byte.
- [A11] Trigger levels: the frame-rate targets of REQ-PERF-001 (20) and REQ-PERF-002 (30) plus the 10 % G3 margin.

## Sources

- [S1] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTIHP27a closes 2027-03-08. https://www.tinytapeout.com/runs
- [S2] Europractice, schedules and prices 2026, retrieved 2026-12-14: no 2027 IHP dates shown. https://europractice-ic.com/schedules-prices-2026/
- [S3] Tiny Tapeout customer FAQ, last updated 2025-09-29, retrieved 2026-12-14: IHP chips loaned up to two years, cannot be sold, EU and Switzerland shipping only. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S4] Project file `docs/product-research/concept/market-sizing.md`, version 0.1: year-3 SOM USD 6.35 M.
- [S5] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.1: production NRE USD 23.02 M; break-even 4,857,173 units.
- [S6] Rockchip, RV1106 Datasheet Rev 1.8, 2025-03-12: 16-bit DDR3L interface, 1 Gb or 2 Gb in the package. https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf
- [S7] Cyprus Mail, 2026-08-19, quoting Omdia: component inflation expected to continue through 2027. https://cyprus-mail.com/2026/08/19/global-video-surveillance-market-reaches-27-billion-as-ai-reshapes-sector
- [S8] Project file `docs/product-research/competition/competitors.md`, version 0.1: CV25 announced 2019-01-07, CV72S 2023-03-21, V861 reported 2026-01-04.
- [S9] Project files `docs/product-research/competition/scorecard.md` and `competitors.md`, version 0.1: software scores (OURS 3, RV1126B and Hailo-15L 7), V861 row, power leads resting on targets.
- [S10] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: production logic cap 6,500 kGE; power 885 mW allocated of 1,000 mW; DRAM traffic 2,294 MB/s against a 2,612 MB/s cap.
- [S12] Project files `docs/architecture-and-plan/micro-architecture/dft-plan.md` (SMARTCAMERASOC-AP-DFT-PLAN) and `block-budget.md` (SMARTCAMERASOC-AP-BLOCK-BUDGET): DFT about 3 % of 5,750 kGE; logic headroom 100 kGE under the 5,850 kGE available.
- [S11] Project files `docs/architecture-and-plan/architecture/performance-model.md` (SMARTCAMERASOC-AP-PERFORMANCE-MODEL, KPI run RUN-5b71f68740) and `design-space.md` (SMARTCAMERASOC-AP-DESIGN-SPACE, sweep RUN-d5c4f4eff1): KPI margins, the sensitivity corners, the depthwise estimate and the NPU area.
