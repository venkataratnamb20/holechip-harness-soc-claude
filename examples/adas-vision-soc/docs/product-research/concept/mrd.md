# Market requirements document: AVS-1 automotive front-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-MRD | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source below is dated on or before it.

## Product vision

AVS-1 lets a Tier-1 supplier build an entry L2 or single-camera L2+ front camera, with automatic emergency braking, lane keeping and traffic-sign recognition, on one right-sized, safety-qualified SoC that runs the Tier-1's own perception networks (IDEA-01). It is the minimum viable member of the front-camera SoC class: one camera, a 4-TOPS CNN engine [S18], an HDR image pipeline and a lockstep safety island, built for ISO 26262 ASIL B and AEC-Q100 Grade 2.

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Light-vehicle front camera (entry L2, single-camera L2+) | IDEA-01 | Tier-1 front-camera platform architect | Detection performance at camera rate, ASIL and AEC-Q100 grade, power in a sealed module, open toolchain, chip price, supply life |
| Light-vehicle front camera | IDEA-01 | Tier-1 functional-safety manager | Safety manual, FMEDA, hardware metrics, fault reaction, assessor-ready work products |
| Heavy-truck front camera | IDEA-01 (later SKU), IDEA-07 | Commercial-vehicle Tier-1 architect | Same functions on a qualified part, long availability |

## Use cases

- Automatic emergency braking for vehicles, pedestrians and cyclists, day and night (WL-01, WL-02, WL-03, WL-08).
- Lane keeping and lane departure warning (WL-04, WL-05).
- Traffic-sign recognition for intelligent speed assistance (WL-06, WL-07).
- One HDR camera processed on chip (WL-09).
- Benchmark comparison for the Tier-1's sourcing team (WL-10, WL-11).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Detect vehicles, pedestrians and cyclists from one front camera at camera rate, good enough for AEB that meets the EU General Safety Regulation and FMVSS No. 127 (vehicles up to 62 mph, pedestrians up to 45 mph, day and dark) | Light-vehicle front camera | Must | IDEA-01, WL-01, WL-08, [S1], [S2] |
| MR-002 | Keep detection, lane and sign quality close to the full-precision networks after quantisation | All | Must | WL-02, WL-05, WL-07, WL-11 |
| MR-003 | Deliver the object and lane list within a bounded worst-case latency so the braking reaction budget holds | All | Must | WL-03, [S3] |
| MR-004 | Detect lane markings for lane keeping at camera rate | Light-vehicle front camera | Must | WL-04, [S1] |
| MR-005 | Recognise speed-limit and other traffic signs for intelligent speed assistance | Light-vehicle front camera | Must | WL-06, [S1] |
| MR-006 | Process one high-dynamic-range automotive camera on chip (a 2.6 MP sensor with more than 140 dB HDR at 30 frames/s) | All | Must | WL-09, [S4] |
| MR-007 | Run the Tier-1's own perception networks through an open toolchain, without buying a closed perception stack | Light-vehicle front camera | Must | IDEA-01, COMP-mobileye-eyeq6-lite, [S5] |
| MR-008 | Be usable as an ISO 26262 ASIL B safety element out of context: safety manual, FMEDA and hardware metrics that support ASIL B (SPFM of at least 90%, LFM of at least 60%) | All | Must | IDEA-01, COMP-mobileye-eyeq6-lite, COMP-texas-instruments-tda4vm, [S6], [S7] |
| MR-009 | Operate over the AEC-Q100 Grade 2 range, -40 °C to +105 °C ambient, behind the windscreen | All | Must | COMP-ambarella-cv2fs, COMP-horizon-robotics-journey-3, [S8], [S9] |
| MR-010 | Run inside the power budget of a sealed, passively cooled windscreen camera module, a few watts for the SoC | Light-vehicle front camera | Must | COMP-horizon-robotics-journey-3, COMP-renesas-r-car-v4m, [S10], [S11] |
| MR-011 | Support the vehicle's UN R155 cybersecurity case: secure boot, authenticated updates, protected keys, developed to ISO/SAE 21434 | All | Must | [S12], [S13] |
| MR-012 | Signal an internal fault to the vehicle and reach a safe state well inside the system's fault-tolerant time | All | Must | WL-13, [S6] |
| MR-013 | Send the object list to the vehicle over CAN-FD and automotive Ethernet | All | Must | IDEA-01, [S14] |
| MR-014 | Cost an entry vehicle program well below a closed vision system priced at about USD 50 | Light-vehicle front camera | Must | IDEA-01, [S15] |
| MR-015 | Fit a small camera module: package size comparable to the smallest front-camera SoCs (about 14 mm × 14 mm) | Light-vehicle front camera | Should | COMP-ambarella-cv2fs, [S9] |
| MR-016 | Remain available for the full life of a vehicle platform | All | Should | IDEA-01, [S16] |
| MR-017 | Serve heavy-truck front cameras with the same qualified part | Heavy-truck front camera | Could | IDEA-07, [S17] |
| MR-018 | Report results on public benchmarks the sourcing team already uses | All | Could | WL-10, WL-11, [S3] |
| MR-019 | Match the energy efficiency of current low-power front-camera SoCs, about 2 TOPS per watt at the chip | Light-vehicle front camera | Should | COMP-horizon-robotics-journey-3, COMP-renesas-r-car-v4m, [S19] |
| MR-020 | Use the CNN engine at least as efficiently per TOPS as the open SoC the Tier-1 knows, on the detection networks it runs | Light-vehicle front camera | Should | COMP-texas-instruments-tda4vm, WL-01, WL-10, [S19] |

## Differentiators

Confirmed in S2 from the scorecard and competitive brief. The scorecard shows no criterion where AVS-1 leads the best competitor (weighted totals: OURS last on adjusted, fifth on raw totals), so each bullet rests on a lead over named competitors or on an axis outside the scorecard, as stated [S19].

- **Open toolchain against the closed incumbent (lead over a named competitor; axis: software and toolchain).** OURS scores 7 against COMP-mobileye-eyeq6-lite 3 on software and safety-qualified toolchain, a 4-point lead, and matches the TI SDK [S19]; the incumbent ships its own perception software with the chip (MR-007).
- **Smaller single-camera package than the open TI parts (lead over named competitors; axis: cost, area and availability).** OURS scores 6 against COMP-texas-instruments-tda4vm 4 and COMP-texas-instruments-tda4vl 5, with a target of about 15 mm × 15 mm against their 24 mm and 23 mm packages [S19]; COMP-ambarella-cv2fs stays ahead at 14 mm × 14 mm (MR-014, MR-015).
- **Safety evidence inside the CNN engine (axis outside the scorecard: safety-mechanism evidence and openness).** The CNN datapath runs in lockstep with SECDED-protected buffers, proven on open GF180 pilot silicon with published fault-injection results (WL-12, WL-13); none of the competitor sources read documents lockstep inside the NN engine [S19] (MR-008, MR-012).
- **Documented ASIL B against an undocumented low-power part (lead over a named competitor; axis: ASIL capability).** OURS scores 6 against COMP-horizon-robotics-journey-3 3, whose page lists no ASIL [S19] (MR-008).

Agreed by product-manager on 2026-12-14 from docs/product-research/competition/competitive-brief.md.

## MVP scope

AVS-1 is a minimum viable, scaled-down front-camera SoC (ideation, MVP scope). Later quality reviews judge each "scaled" spec value against this table; safety and qualification are kept.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Peak CNN compute | EyeQ6 Lite: 5 TOPS INT8 [S18]; TDA4VM: 8 TOPS INT8 [S14] | 4 TOPS INT8 dense [A1] | 80% of EyeQ6 Lite, 50% of TDA4VM [A1] | Sized to one camera's networks at 30 frames/s (WL-01, WL-04, WL-06) [A1] |
| Camera inputs and resolution | EyeQ6 Lite: 8 MP front camera [S7]; CV2FS: three MIPI CSI-2 ports [S9] | One 4-lane MIPI CSI-2 input; one sensor up to 2.6 MP at 30 frames/s [S4][A1] | One camera; about a third of the 8 MP pixel count [A1] | Entry NCAP and GSR2 functions on one camera; fewer pins, PHYs and ISP area [A1] |
| Image signal processor | CV2FS: up to 480 MPixel/s [S9] | At least 80 MPixel/s with multi-exposure HDR [A1] | About a sixth [A1] | One 2.6 MP sensor at 30 frames/s needs 78.6 MPixel/s (WL-09) [S4][A1] |
| Application CPU | TDA4VM: two Cortex-A72 up to 2.0 GHz [S14]; CV2FS: four Cortex-A53 up to 1 GHz [S9] | Two Arm Cortex-A55-class cores at 1.2 GHz [A1] | Half the cores of CV2FS [A1] | Tracking and post-processing for one camera [A1] |
| Safety island | CV2FS: Cortex-R52 in dual-core lockstep [S9] | Cortex-R52-class dual-core lockstep island [A1] | Kept | Safe state and diagnostics need it [S6] |
| Functional safety | EyeQ6 Lite: ASIL-B [S7]; CV2FS: ASIL C [S9] | ASIL B safety element out of context [A1] | Kept at the class norm | MR-008 |
| Temperature grade | CV2FS: AEC-Q100 Grade 2 [S9]; Journey 3: AEC-Q100 Grade 2 [S10] | AEC-Q100 Grade 2 [A1] | Kept | MR-009 |
| External memory | TDA4VM: LPDDR4 up to 4266 MT/s, 32-bit, inline ECC [S14] | LPDDR4/4X up to 3200 MT/s, 32-bit, inline ECC [A1] | 75% of the reference data rate [A1] | One camera's weight and image traffic [A1] |
| Typical SoC power | Journey 3: 2.5 W at 5 TOPS [S10]; R-Car V4M: about 5 W in an 8 MP camera [S11] | At most 2.5 W at the reference workload [A1] | Kept at the low end of the class | MR-010 |
| Video encode | CV2FS: H.264 up to 8MP30 [S9] | Removed [A1] | Removed | Not an entry front-camera function [A1] |
| Pilot silicon | Market products are full SoCs [S14] | Safety-hardened INT8 MAC slice on 3x2 Tiny Tapeout GF180 tiles (WL-12, WL-13) [S17][A1] | Datapath slice only [A1] | Retires the lockstep, ECC and numerics risk at open-shuttle cost [A1] |

## Constraints

- The GF180MCU pilot proves the safety datapath bit-exact (WL-12, WL-13); it has no camera, ISP or DRAM interface and meets none of the production needs above.
- The production SoC needs a commercial FinFET node, licensed CPU, ISP, LPDDR4 and MIPI IP, and an ISO 26262 development process on the deferred commercial track.
- A Tier-1's hazard analysis decides the final ASIL per function; AVS-1 is developed as a safety element out of context against assumed ASIL B requirements.

## Out of scope

- Multi-camera surround view, parking, driver monitoring and 3D bird's-eye-view perception.
- L3 and higher automated driving, domain controllers and sensor fusion with radar or lidar.
- Video recording and encoding; infotainment display.
- The Tier-1's perception networks and application software (AVS-1 ships the toolchain, drivers and safety library).

## Questions for S2

Answered in S2 (competitive brief, competitors and benchmarks [S19]):

- **Published performance:** only TI publishes frames/s on named models (ResNet-50, SSD MobileNet-V1, YOLOX-S-lite); no front-camera vendor submitted to MLPerf Automotive v0.5. Closed. [S19]
- **NN-engine safety mechanisms:** no competitor source read documents lockstep inside the NN engine; CV22FS documents ECC memories and a central error handler, the TDA4 main domain is ASIL B. Closed; kept as a differentiator. [S19]
- **Open toolchains:** TI ships an SDK with an ONNX and TFLite model zoo; Mobileye ships its own perception software; the others do not state their toolchain on the pages read. Closed. [S19]
- **Power and package:** only Journey 3 (2.5 W) and R-Car V4M (about 5 W in an 8 MP camera, 9 TOPS/W) state power; packages range from 14 mm × 14 mm (CV2FS) to 24 mm × 24 mm (TDA4VM). Closed; added MR-019. [S19]
- **Is the niche covered?** Partly: the R-Car V4M targets the same entry front camera with 17 TOPS and mass production from Q1 2026, so AVS-1's position rests on openness, package and safety evidence rather than compute. Open for the business case (RISK-012). [S19]

## Sources

- [S1] European Commission, "Mandatory drivers assistance systems expected to help save over 25,000 lives by 2038", 2024-07-05, read 2026-12-14: from 7 July 2024 all new vehicles carry intelligent speed assistance and driver drowsiness warning; cars and vans add lane keeping and automated braking (Regulation (EU) 2019/2144). https://single-market-economy.ec.europa.eu/news/mandatory-drivers-assistance-systems-expected-help-save-over-25000-lives-2038-2024-07-05_en
- [S2] NHTSA, FMVSS No. 127 final-rule press release, 2024-04-29, read 2026-12-14: AEB stops for a vehicle ahead up to 62 mph and brakes for pedestrians up to 45 mph, day and dark, on all new light vehicles by September 2029. https://www.nhtsa.gov/press-releases/nhtsa-fmvss-127-automatic-emergency-braking-reduce-crashes
- [S3] MLCommons, MLPerf Automotive benchmark page (v0.5), read 2026-12-14: 2D object detection and segmentation at 99.9% of FP32; Single Stream and Constant Stream; 99.9th-percentile latency. https://mlcommons.org/benchmarks/mlperf-automotive/
- [S4] onsemi, AR0233AT product brief (DigiKey copy), read 2026-12-14: 2048 × 1280, 2.6 MP, more than 140 dB HDR, 4-lane MIPI CSI-2, ASIL-B safety design. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7169/AR0233AT-3688810.pdf
- [S5] Yole Group via Edge AI and Vision Alliance, 2025-10-21, read 2026-12-14: Mobileye holds 36% of the total ADAS market; ADAS processors about USD 4 B in 2024. https://www.edge-ai-vision.com/2025/10/ai-drives-the-wheel-how-computing-power-is-reshaping-the-automotive-industry/
- [S6] Texas Instruments, SLOA294A, June 2020 – April 2024, read 2026-12-14: ISO 26262-5 hardware metrics; ASIL B SPFM ≥ 90%, LFM ≥ 60%, PMHF ≤ 100 FIT. https://ti.com/document-viewer/lit/html/SLOA294A/GUID-40C460D2-21F3-4B8D-B4D7-CBB0DD232B99
- [S7] Mobileye, "Mobileye EyeQ6 Lite Launches to Speed ADAS Upgrades Worldwide", 2024-04-17, read 2026-12-14: 8-megapixel camera, 120-degree field of view, ASIL-B. https://www.mobileye.com/news/mobileye-eyeq6-lite-launches-to-speed-adas-upgrades-worldwide/
- [S8] All About Circuits, "What Designers Should Know About AEC-Q100", 2020-05-29, read 2026-12-14: Grade 2 is -40 °C to 105 °C. https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/
- [S9] Ambarella, CV2FS product brief, November 2022, read 2026-12-14: 10 nm; four Cortex-A53 up to 1 GHz; Cortex-R52 dual-core lockstep; ISP up to 480 MPixel/s; three MIPI CSI-2 ports; ASIL C; AEC-Q100 Grade 2; 14 × 14 mm FC TFBGA; H.264 8MP30. https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf
- [S10] Horizon Robotics, Journey series page, read 2026-12-14: Journey 3 5 TOPS, 2.5 W, AEC-Q100 Grade 2, front-view perception; Journey 2 2 W, Grade 2. https://en.horizon.auto/en/solutions/horizon-journey
- [S11] Renesas, 4th-generation R-Car press release, 2024-09-24, read 2026-12-14: R-Car V4M up to 17 TOPS, about 5 W in a full-feature 8 MP smart camera. https://www.renesas.com/en/about/newsroom/renesas-leads-adas-innovation-power-efficient-4th-generation-r-car-automotive-socs
- [S12] UK Vehicle Certification Agency, "Cyber Security and Software Updating", read 2026-12-14: UN R155 for existing EU type approvals from 7 July 2024; maps closely to ISO 21434. https://www.vehicle-certification-agency.gov.uk/connected-and-automated-vehicles/cyber-security-and-software-updating/
- [S13] ISO, ISO/SAE 21434:2021 "Road vehicles — Cybersecurity engineering", published 2021-08-31, read 2026-12-14. https://www.iso.org/standard/70918.html
- [S14] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14: 8 TOPS (8b); two Cortex-A72 up to 2.0 GHz; LPDDR4 up to 4266 MT/s, 32-bit, inline ECC; 16 MCAN (CAN-FD) and an Ethernet switch; 827-pin 24 mm × 24 mm FCBGA. TDA4VE-Q1 page: 770-pin 23 mm × 23 mm FCBGA. https://www.ti.com/product/TDA4VM-Q1 and https://www.ti.com/product/TDA4VE-Q1
- [S15] Mobileye Global Inc., Form 8-K exhibit 99.1, 2026-01-22, read 2026-12-14: average system price USD 49.0 to 51.7 per quarter in 2025 (EyeQ and SuperVision, chip and software). https://www.sec.gov/Archives/edgar/data/1910139/000110465926005578/tm263599d1_ex99-1.htm
- [S16] Project file `docs/product-research/concept/market-sizing.md`, version 0.1: SOP 2031 and a platform life of about 7 years.
- [S17] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.2, and ADR-0001: GF180MCU pilot on Tiny Tapeout TTGF27a, 3x2 tiles; heavy-truck production of 3,640,069 in 2024 is in market sizing.
- [S18] Mobileye, EyeQ chip page, read 2026-12-14: EyeQ 6 Lite 5 DL TOPS (int8), 7 nm, ADAS front camera. https://www.mobileye.com/technology/eyeq-chip/

- [S19] Project files `docs/product-research/competition/competitive-brief.md`, `scorecard.md`, `competitors.md` and `benchmarks.md`, all version 0.1 (2026-12-14): weighted totals (OURS 3.22 adjusted, 4.60 raw; R-Car V4M 5.91 adjusted), gap table, leads over named competitors, safety and package data, Journey 3 2.0 TOPS/W, TDA4VM 20.25 frames/s per TOPS on ResNet-50.

## Assumptions

- [A1] MVP scale chosen by the product manager (ideation, version 0.2): 4 TOPS INT8, one 2.6 MP camera at 30 frames/s, at least 80 MPixel/s ISP, two Cortex-A55-class cores at 1.2 GHz, a lockstep island, ASIL B, AEC-Q100 Grade 2, LPDDR4/4X at 3200 MT/s, at most 2.5 W typical, no video encode; the GF180 pilot is a datapath slice. S3 turns these into requirements.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: 18 market requirements including ASIL B (MR-008) and AEC-Q100 Grade 2 (MR-009), three hypothesis differentiators, MVP scope |
| 0.2 | 2026-12-14 | product-manager | S2 refinement: differentiators confirmed on named-competitor leads and one non-scorecard axis, agreement recorded; COMP- evidence added; MR-019 (efficiency) and MR-020 (engine use per TOPS) added; S2 questions answered |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
