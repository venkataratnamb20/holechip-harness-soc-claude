# Risk register: adas-vision-soc

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PRG-RISK-REGISTER | 0.5 | Draft | 2026-12-16 | program-manager |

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
| RISK-005 | Competitor data goes stale during the program, so the scorecard and differentiators drift | 4 | 3 | competitive-analyst | Date every source; refresh S2 with `/npu:compete --refresh` before G2 | A tracked competitor announces a new product | Open |
| RISK-006 | Young open EDA tools or MCP servers break or change, stalling later stages | 3 | 3 | cad-engineer | Pin the container tag in the toolchain lock and an ADR; keep third-party servers optional | `npu-state doctor` reports a version change | Open |
| RISK-007 | Because automotive is on, the ISO 26262 safety case (safety goals, ASIL decomposition, FMEDA with SPFM and LFM, safety manual) and AEC-Q100 qualification add work that a scaled-down MVP program may not staff, which would leave the MVP unsellable to Tier-1 suppliers | 4 | 4 | program-manager | Plan safety work products from S3 (REQ-SAF rows, Safety spec rows, ASIL target per safety goal); keep the safety mechanisms in the MVP even where compute is scaled; budget an external functional-safety assessment in the NRE model | No REQ-SAF row or Safety spec row exists when S3 starts its spec sheet, or the NRE model has no safety-assessment line | Open |
| RISK-008 | Because TTGF27a's deadline is published only as a planned month (April 2027) [S1] and GDS is planned for 2027-03-31 [A2], a deadline fixed earlier than planned may miss the pilot run, which would delay pilot silicon by about three months to TTGF27b [S1] | 3 | 3 | program-manager | Re-read the Tiny Tapeout runs page monthly; keep the RTL and tile plan identical for TTGF27b (ADR-0001); freeze pilot RTL by 2027-02-28 [A2] | The runs page gives TTGF27a a close date before 2027-04-01 | Open |
| RISK-009 | Because the GF180 tile price and chip ownership terms could not be read (calculator unreadable; FAQ lists only IHP prices) [S2], the pilot cost or the right to show pilot chips to Tier-1s may differ from the NRE model, which would change the pilot budget or demo plan | 2 | 2 | program-manager | Read the Tiny Tapeout calculator and GF180 terms before ordering; budget holds 25% contingency (nre-cost-model.md) | Calculator price above EUR 100 per tile [A3], or terms forbid commercial demos | Open |
| RISK-010 | Because the production NRE is recovered only near the end of a 7-year platform life at the base ASP of USD 20 and a 2% share [S3], a lower ASP or share would leave the production SoC unprofitable, which would stop the production track at G1 or later | 3 | 4 | product-manager | Business case conditions: Tier-1 price and share evidence before committing the production NRE; seek NRE reduction through IP bundles and a lean team | Tier-1 interviews price the part below USD 15 [S3], or no design-win prospect by G2 | Open |
| RISK-011 | Because no public night-time pedestrian dataset with a product-compatible licence was selected for the AEB recall workload (WL-08) [S4], INT8 accuracy for pedestrian AEB in darkness cannot be verified early, which would expose the safety case to a late accuracy gap | 3 | 4 | product-manager | Build a night validation set with a Tier-1 partner in S4; until then verify on daytime COCO person classes and record the gap | No dataset agreement by the start of S4 | Open |
| RISK-012 | Because the Renesas R-Car V4M targets the same entry front camera with up to 17 TOPS and mass production from Q1 2026 [S5], years before AVS-1's 2031 SOP [S3], Tier-1s may standardise on it, which would shrink AVS-1's obtainable share below the business case's base | 4 | 4 | product-manager | Position on openness, package and CNN-engine safety evidence (MRD differentiators); re-run the business case against the V4M before the production commitment | A Tier-1 announces a V4M-based entry camera for a platform starting after 2030 | Open |
| RISK-013 | Because AVS-1's 16 nm target of 1.6 TOPS/W at the chip trails the Journey 3's 2.0 TOPS/W [S5], the part may lose on power in sealed camera modules, which would fail MR-019 and weaken the cost case | 3 | 3 | chief-architect | Set a chip efficiency target of at least 2 TOPS/W in S3 and test it in the S4 performance and power model; revisit the node in the S3 ADR | The S4 power model shows more than 2.0 W at 4 TOPS on the reference workload | Open |
| RISK-014 | Because no front-camera vendor publishes audited benchmarks (MLPerf Automotive v0.5 had two submitters, neither in the segment) [S5], the scorecard rests on vendor claims, which could hide a competitor lead or overstate AVS-1's per-TOPS efficiency | 3 | 3 | competitive-analyst | Keep competitor rows at Medium or Low confidence; re-mine with `/npu:compete --refresh` before G2 and when MLPerf Automotive publishes a new round | A competitor publishes model-level results or an MLPerf Automotive submission | Open |
| RISK-015 | Because no 16 nm standard-cell or SRAM density anchor could be read for the production node in S3 [S6], the production area leaves (25 mm² die root) were estimates, which could understate the die and the USD 8 unit cost | 2 | 3 | chief-architect | S4 anchored the area on NVDLA's 16 nm sizing table: the selected point models a 20.06 mm² die (RUN-6632c68df2) [S7]; rebuild the area tree from S5 block budgets and S6 synthesis; keep the 15% area margin | The S4 floorplan exceeds 21.25 mm² of placed blocks [S6] | Open |
| RISK-016 | Because three budget trees are fully allocated (worst-case power, pilot power and safe-state entry latency have zero headroom) [S6], any leaf growth in S4 breaks a Must requirement unless a sibling shrinks | 3 | 3 | chief-architect | Track headroom per tree at every S4 review; trade leaves between siblings and record margin changes in an ADR | A leaf estimate in S4 exceeds its S3 budget | Open |
| RISK-017 | Because the CNN engine runs in lockstep, which doubles its datapath switching energy, and the 16 nm energy per operation is derived from NVDLA's typical-corner peak power [S7], worst-case SoC power on WL-03 keeps only 11.82% margin (RUN-6632c68df2) and fails by 0.84% at +25% energy per operation (RUN-02f6d303da), which would break REQ-PWR-001 | 3 | 4 | chief-architect | Clock-gate the shadow copy on QM layers (sign CNN); measure energy per operation by gate-level power in S6; plan a lower array supply voltage; keep the 1.86 W frame-average figure (RUN-9e0ecdda0d) as the typical case | S5 leakage above 200 mW for both copies, or S6 gate-level energy above 0.47 pJ per useful operation [S7] | Open |
| RISK-018 | Because the 0.40 sustained utilisation of the performance model is an assumption between the TDA4VM's derived 29% and NVDLA's derived 54% [S7], and no cycle-level simulation exists yet, the frame-rate and latency margins could be optimistic: at 0.29 the WL-01 and WL-04 latency leaves fail (RUN-a60d8dc259), which would push REQ-PERF-004 onto its margin | 3 | 3 | performance-modeler | Simulate YOLOX-S and ResNet-18 on the 64 x 40 weight-stationary array with SCALE-Sim or Timeloop before G4 and record the result with `npu-perf import`; compiler tiling study | Simulated utilisation below 0.29 on YOLOX-S | Open |
| RISK-019 | Because the lane network's classification head holds 33.35 M INT8 weights (RUN-182a0807b9) where the S3 sizing counted the 11.7 M backbone only [S8], CNN weight traffic is 1.61 GB/s instead of the 0.63 GB/s DRAM leaf, which eats into the DRAM tree and the REQ-MEM-003 margin | 3 | 2 | performance-modeler | Re-split the DRAM leaves in the S5 block budget; ask the Tier-1 for a pruned or compressed head; keep the 15% DRAM margin | Any later run above 5.44 GB/s of DRAM traffic on WL-03 [S8] | Open |
| RISK-020 | Because the session's download proxy refused the paper and vendor hosts, eleven S4 survey sources are cited by URL without a pinned copy, and repository files were fetched from moving branches after the as-of date [S7], the survey's evidence may not be reproducible | 2 | 2 | architecture-researcher | Save the refused documents from a browser and run `npu-source add`; re-pin repository files by commit-SHA URLs | A cited page changes or disappears before G3 is recorded | Open |

## Closed risks

Move closed rows here with the date and the evidence that closed them; keep the same table header so the register still parses. A seed risk that does not apply to this project is closed here with the reason, never deleted.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | cad-engineer | Seeded by /npu:init; added RISK-007 (automotive safety-case and qualification effort) because the automotive profile is on |
| 0.2 | 2026-12-14 | program-manager | Added S1 risks RISK-008 to RISK-011 (pilot run deadline, GF180 price and terms, production break-even, night pedestrian dataset) |
| 0.3 | 2026-12-14 | program-manager | S2 refresh before G1: added RISK-012 (R-Car V4M in the same niche), RISK-013 (efficiency gap), RISK-014 (no audited benchmarks); RISK-005 likelihood raised to 4 because two scored rows rely on 2022 briefs |
| 0.4 | 2026-12-14 | program-manager | S3 risks before G2: RISK-015 (no 16 nm area anchor) and RISK-016 (zero-headroom budget trees) |
| 0.5 | 2026-12-16 | program-manager | S4 risks before G3: RISK-017 (lockstep power margin), RISK-018 (utilisation assumption), RISK-019 (lane-head weight traffic), RISK-020 (unpinned survey sources); RISK-015 likelihood lowered to 2 after the NVDLA 16 nm area anchor |

## Assumptions

- [A1] The rating scales and score bands above are the npu harness convention (risk-register skill), not measured data.
- [A2] Pilot plan dates: GDS ready 2027-03-31 and pilot RTL frozen 2027-02-28 (nre-cost-model.md, ADR-0001).
- [A3] Trigger threshold for RISK-009: twice the TTIHP25b tile price [S2], at which the pilot silicon line would still be a small part of the pilot cost but the plan should be re-checked.

## Sources

- [S1] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTGF27a planned with an April 2027 deadline; TTGF27b July 2027; dates are estimates. https://www.tinytapeout.com/runs
- [S2] Tiny Tapeout customer FAQ, last updated 2025-09-29, retrieved 2026-12-14: TTIHP25b at EUR 50 per tile; no GF180 prices listed. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S3] Project files `docs/product-research/concept/nre-cost-model.md` (version 0.2) and `market-sizing.md` (version 0.1): break-even 2,585,917 units at a USD 12 margin; cumulative 7-year volume about 2.55 million chips; ASP range USD 12 to 30; SOP 2031.
- [S4] Project file `docs/product-research/concept/workload-catalogue.md` (version 0.1), assumption A8: no public night pedestrian set selected.
- [S6] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: 25 mm² production area root with 15% margin (21.25 mm² available); zero headroom on worst-case power, pilot power and safe-state entry trees.
- [S7] Project files `docs/architecture-and-plan/architecture/design-space.md` (ADASVISIONSOC-AP-DESIGN-SPACE) and `sota-survey.md` (ADASVISIONSOC-AP-SOTA-SURVEY), version 0.1: NVDLA 16 nm area and power anchors, energy per useful operation 0.374 pJ, utilisation bracket 29% to 54%, sources read by URL only.
- [S8] Project files `docs/architecture-and-plan/architecture/workload-analysis.md` (ADASVISIONSOC-AP-WORKLOAD-ANALYSIS) and `docs/product-research/requirements/ppa-budget.md`: lane head 33.35 M weights, 1.61 GB/s of CNN weights at 30 frames/s, DRAM leaf 0.63 GB/s, 5.44 GB/s available under the 6.4 GB/s root.
- [S5] Project files `docs/product-research/competition/competitors.md`, `benchmarks.md` and `competitive-brief.md`, version 0.1: R-Car V4M up to 17 TOPS, mass production Q1 2026; Journey 3 2.0 TOPS/W; OURS 1.6 TOPS/W target; MLPerf Automotive v0.5 submitters GateOverflow and Nvidia.
