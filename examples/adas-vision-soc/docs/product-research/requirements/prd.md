# Product requirements document: AVS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-PRD | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** AVS-1 automotive front-camera vision SoC (minimum viable product)
**Accountable:** chief-architect
**Inputs:** `docs/product-research/concept/mrd.md` (1.0, frozen), `docs/product-research/concept/workload-catalogue.md` (1.0), `docs/product-research/competition/competitive-brief.md` (1.0)

## 1. Product overview and scope

**Problem.** Every new car sold in the EU must carry automated braking and lane keeping [S1], and US light vehicles must carry AEB by September 2029 [S2]. Tier-1 suppliers that build the front camera and own their perception software have no right-sized, safety-qualified single-camera SoC (MRD product vision).

**Product.** AVS-1 is a single-front-camera vision SoC sold as a chip to Tier-1s. The production part runs one HDR camera, an image pipeline, a CNN engine, two application cores and a lockstep safety island, as an ISO 26262 ASIL B safety element out of context qualified to AEC-Q100 Grade 2. A pilot tile on GF180MCU through Tiny Tapeout TTGF27a [S3] comes first and proves the safety-hardened CNN datapath bit-exact.

**MVP scale.** The MRD declares AVS-1 a minimum viable, scaled-down member of the front-camera SoC class: 4 TOPS INT8 against 5 to 8 TOPS in the references, one 2.6 MP camera against 8 MP and multi-port parts, half the application cores, 75% of the reference memory data rate and no video encoder; safety and qualification are kept [A1]. Rows set at that scale say so in the SRS.

| Scope | In | Out |
| --- | --- | --- |
| Production (deferred commercial track) | Single-camera front-camera SoC: camera input, image pipeline, CNN engine, application CPUs, safety island, LPDDR4/4X, vehicle network, security, toolchain, safety package | Multi-camera, surround view, video encode, L3+ domain control |
| Pilot tile (TTGF27a, GF180MCU) | Four-lane INT8 MAC datapath with lockstep shadow, SECDED buffers, byte-stream host link, fault-injection port (WL-12, WL-13) | Camera, ISP, DRAM, production PPA, qualification |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 Automatic emergency braking | Tier-1 AEB function on the vehicle | WL-01, WL-02, WL-03, WL-08 | A vehicle, pedestrian or cyclist enters the path, day or night | A valid object list reaches the brake controller within the latency budget |
| UC-02 Lane keeping | Tier-1 lane-keeping function | WL-04, WL-05 | Every camera frame while the function is active | Lane points reach the steering controller every frame |
| UC-03 Intelligent speed assistance | Tier-1 speed-assistance function | WL-06, WL-07 | A traffic sign enters the field of view | The sign class reaches the speed-assistance function |
| UC-04 Camera bring-up | Tier-1 camera engineer | WL-09 | Sensor power-on | HDR frames stream into the SoC at the sensor's full rate |
| UC-05 Network deployment | Tier-1 perception engineer | WL-01, WL-04, WL-06, WL-10 | A trained ONNX model is ready | The model compiles and runs at INT8 within the accuracy target |
| UC-06 Safety case | Tier-1 functional-safety manager | WL-13 | System safety analysis | Safety manual, FMEDA and fault-injection evidence support ASIL B |
| UC-07 Pilot bring-up | Bring-up engineer | WL-12, WL-13 | Pilot silicon arrives | Outputs match the golden model; every injected fault is flagged |

## 3. Non-goals

These are the MoSCoW "won't have this time" items; they are not rows in the PRD table.

- Multi-camera input, surround view, parking, driver monitoring and 3D bird's-eye-view perception.
- Video encoding or recording, and display output.
- L3 and higher automated driving and sensor fusion with radar or lidar.
- Training or on-vehicle model adaptation.
- ASIL C or ASIL D for the whole perception path (only the safety island is designed to ASIL D systematic capability).
- Production power, performance or qualification from the pilot tile; the pilot proves the safety datapath only.
- The Tier-1's perception networks and application software.

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The product shall detect vehicles, pedestrians and cyclists at camera rate on WL-01. | MR-001 | Must | >= 30 [A2] frames/s on WL-01 |
| PR-002 | The product shall keep INT8 network quality within 1% of the FP32 networks on WL-02, WL-05, WL-07 and WL-11. | MR-002 | Must | >= 99% [A3] of FP32 on each listed workload |
| PR-003 | The product shall deliver the object and lane list of every camera frame within a bounded worst-case latency on WL-03. | MR-003 | Must | 99.9th-percentile latency <= 50 [A4] ms on WL-03 |
| PR-004 | The product shall detect lane markings at camera rate on WL-04. | MR-004 | Must | >= 30 [A2] frames/s on WL-04 |
| PR-005 | The product shall classify traffic-sign candidates on WL-06. | MR-005 | Must | >= 300 [A5] crops/s on WL-06 |
| PR-006 | The product shall process one HDR automotive camera of up to 2.6 MP at 30 frames/s on WL-09. | MR-006 | Must | >= 78.6 [S4][A2] MPixel/s on WL-09 |
| PR-007 | The product shall compile ONNX exports of the WL-01, WL-04 and WL-06 networks through an open toolchain without the vendor's perception stack. | MR-007 | Must | pass: each network compiles and runs at INT8 with no hand-written kernel |
| PR-008 | The product shall be delivered as an ISO 26262 ASIL B safety element out of context with a safety manual and FMEDA. | MR-008 | Must | SPFM >= 90% and LFM >= 60% [S5] in the FMEDA; safety manual issued |
| PR-009 | The product shall operate over the AEC-Q100 Grade 2 ambient range. | MR-009 | Must | pass: AEC-Q100 Grade 2 qualification, -40 to +105 °C ambient [S6] |
| PR-010 | The product shall stay within a sealed windscreen-camera power budget on WL-03 at worst-case conditions. | MR-010 | Must | SoC power <= 2.5 [A6] W on WL-03 at 125 °C junction |
| PR-011 | The product shall reach the energy efficiency of current low-power front-camera SoCs on WL-03 at typical conditions. | MR-019 | Should | SoC power <= 2.0 [A6] W at 4 TOPS [A1], 25 °C, typical silicon (2 TOPS/W) |
| PR-012 | The product shall boot and update only authenticated software and protect its keys, developed to ISO/SAE 21434. | MR-011 | Must | pass: unsigned or rolled-back images rejected; cybersecurity case issued |
| PR-013 | The product shall signal an internal fault to the vehicle and reach its safe state within its fault-handling time. | MR-012 | Must | fault detection plus reaction <= 10 [A7] ms in fault injection |
| PR-014 | The product shall send its object list over CAN-FD and automotive Ethernet. | MR-013 | Must | pass: object list received on both networks at frame rate |
| PR-015 | The product shall reach a unit cost that supports a chip price well below a closed vision system. | MR-014 | Must | unit cost <= 8 [A8] USD at volume |
| PR-016 | The product shall fit a small camera module. | MR-015 | Should | package body <= 15 x 15 [A9] mm |
| PR-017 | The product shall remain available for the life of a vehicle platform. | MR-016 | Should | supply commitment >= 10 [A10] years from SOP |
| PR-018 | The product shall serve heavy-truck front cameras with the same qualified part. | MR-017 | Could | pass: truck mission profile covered by the qualification report |
| PR-019 | The product shall publish results on public benchmarks the sourcing team uses. | MR-018 | Could | pass: one MLPerf Inference or Automotive result published |
| PR-020 | The product shall use its CNN engine efficiently on the classification network buyers compare. | MR-020 | Should | >= 60 [A11] frames/s on WL-10 (15 frames/s per TOPS) |
| PR-021 | A pilot tile of the safety datapath shall run WL-12 on GF180MCU silicon bit-exact with the golden model. | MR-008 | Must | pass: 100% of output words match on WL-12 |
| PR-022 | A pilot tile of the safety datapath shall flag every injected datapath fault and correct every injected single-bit buffer fault on WL-13. | MR-012 | Must | 100% of injected faults flagged, 100% of single-bit buffer faults corrected [A12] |
| PR-023 | The product shall keep pedestrian and cyclist recall in darkness within 1% of the FP32 network on WL-08. | MR-001 | Must | >= 99% [A3] of FP32 recall on WL-08 |

## 5. Release criteria

| Release | Criteria | Evidence |
| --- | --- | --- |
| Pilot tapeout | G8 approved; PR-021 and PR-022 traced to REQ rows verified in RTL and gate-level simulation | Gate record G8, traceability matrix |
| Pilot validated | PR-021 and PR-022 met on TTGF27a silicon | Gate record G10, validation report |
| Production release (deferred) | Every `Must` PR verified on AEC-Q100 Grade 2 qualified silicon; FMEDA and safety manual assessed; cybersecurity case issued | Gate records G11 and G12, assessment report |

## 6. Requirement quality review

| Check | Result |
| --- | --- |
| Every row has one `shall` and one measurable acceptance criterion | pass |
| Every `Must` MR is covered by a PR (`npu-trace matrix`) | pass: MR-001 to MR-014 covered; MR-015 to MR-020 covered |
| No design choices in the PRD (appropriate level) | pass: array size, node and IP vendors are left to the SRS and S4; ONNX and the networks are market constraints |
| Every number tagged `[S#]` or `[A#]` | pass |

## 7. Open issues

- OI-01: the item-level fault tolerant time interval behind PR-013 comes from the Tier-1's hazard analysis; the 10 ms [A7] chip budget is an assumption until then. Owner chief-architect; due G3; linked RISK-007.
- OI-02: the night pedestrian validation set for PR-023 does not exist yet. Owner product-manager; due S4; linked RISK-011.
- OI-03: PR-011's 2 TOPS/W [A6] target is unproven at 16 nm. Owner chief-architect; due G3; linked RISK-013.

## Sources

- [S1] European Commission, "Mandatory drivers assistance systems expected to help save over 25,000 lives by 2038", 2024-07-05, read 2026-12-14. https://single-market-economy.ec.europa.eu/news/mandatory-drivers-assistance-systems-expected-help-save-over-25000-lives-2038-2024-07-05_en
- [S2] NHTSA, FMVSS No. 127 final-rule press release, 2024-04-29, read 2026-12-14. https://www.nhtsa.gov/press-releases/nhtsa-fmvss-127-automatic-emergency-braking-reduce-crashes
- [S3] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTGF27a planned for April 2027. https://www.tinytapeout.com/runs
- [S4] onsemi, AR0233AT product brief (DigiKey copy), read 2026-12-14: 2048 × 1280 active pixels, 2.6 MP; 2048 × 1280 × 30 = 78.6 million pixels per second at 30 frames/s. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7169/AR0233AT-3688810.pdf
- [S5] Texas Instruments, SLOA294A, June 2020 – April 2024, read 2026-12-14: ISO 26262-5 targets for ASIL B: SPFM ≥ 90%, LFM ≥ 60%, PMHF ≤ 100 FIT. https://ti.com/document-viewer/lit/html/SLOA294A/GUID-40C460D2-21F3-4B8D-B4D7-CBB0DD232B99
- [S6] All About Circuits, "What Designers Should Know About AEC-Q100", 2020-05-29, read 2026-12-14: Grade 2 is -40 °C to 105 °C. https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/

## Assumptions

- [A1] MVP scale and the 4 TOPS INT8 engine as declared in the MRD's MVP scope (version 1.0).
- [A2] Camera rate of 30 frames/s from the workload catalogue (WL-01, WL-04, WL-09, assumption A3 there).
- [A3] Accuracy within 1% of FP32 from the workload catalogue (assumption A4 there).
- [A4] Worst-case perception latency of 50 ms from the workload catalogue (WL-03, assumption A5 there).
- [A5] 300 sign crops per second from the workload catalogue (WL-06, assumption A7 there).
- [A6] Power targets: at most 2.5 W at worst case (the MRD's MVP power class) and at most 2.0 W typical, which at 4 TOPS gives the 2 TOPS/W of the Journey 3 (MR-019, competitive brief).
- [A7] Chip fault-handling time of 10 ms: a tenth of an assumed 100 ms item FTTI, leaving the vehicle's brake and steering controllers the rest; set by the chief architect until the Tier-1 provides the FTTI (OI-01).
- [A8] Unit cost of USD 8 from the NRE model's production economics (version 1.0, assumption A24 there).
- [A9] Package of about 15 × 15 mm from the MRD (MR-015) and the competitive brief.
- [A10] Ten years of supply from SOP: longer than the 7-year platform life in market sizing, to cover service parts; product manager's target.
- [A11] 60 frames/s on ResNet50-v1.5 from the workload catalogue (WL-10, version 0.2 change).
- [A12] Pilot fault-injection pass criteria from the workload catalogue (WL-13, assumption A13 there).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft from the frozen MRD: 23 product requirements, seven use cases, release criteria |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
