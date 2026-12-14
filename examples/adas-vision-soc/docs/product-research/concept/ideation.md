# Product ideation: AVS-1 automotive front-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-IDEATION | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14 (`as_of` in `npu-state show --json`); every source below is dated on or before it.
**Product kind:** SoC (automotive ADAS front-camera vision SoC); segment profile `edge`; business model `commercial` (chips sold to Tier-1 suppliers); automotive profile on.

## Problem framing

- **Who has the pain.** Tier-1 suppliers build the forward-looking camera that carmakers fit behind the windscreen for automatic emergency braking (AEB), lane keeping and traffic-sign recognition; the carmaker is the end customer and the driver is the end user. Since 7 July 2024 every new car sold in the EU must carry intelligent speed assistance, lane keeping and automated braking systems [S1], and in the US FMVSS No. 127 requires AEB that avoids a vehicle ahead up to 62 mph [S2] and brakes for pedestrians up to 45 mph [S2], in daylight and darkness [S2], on all new light vehicles by September 2029 [S2].
- **What they do today.** Most of these cameras run a closed vision system bought from one vendor: Mobileye says it supplies driver-assistance technology for about 40 million new vehicles this year [S3], and Yole puts its share at 36% of the total ADAS processor market [S4]. Tier-1s that want to own their perception software buy open SoCs such as the TI TDA4 family (8 TOPS INT8 [S5]) or the Ambarella CV2FS (ISO 26262 ASIL C, AEC-Q100 Grade 2 [S6]).
- **Why that falls short.** The open SoCs in the field are sized for multi-camera or domain-controller duty: the TDA4VM carries two Cortex-A72 cores, six Cortex-R5F cores, a GPU and three DSPs in an 827-pin, 24 mm × 24 mm package [S5], which is more chip than an entry single-camera NCAP or GSR2 front camera needs. The closed alternative ties the Tier-1 to one vendor's algorithms.
- **Why silicon.** The perception loop (camera, ISP, CNN inference, object list) must finish inside a hard worst-case latency with ISO 26262 safety mechanisms around it [S7]; general-purpose processors cannot hold the frame rate within the camera's thermal budget behind the windscreen, so a dedicated vision SoC with a CNN engine, an ISP and a lockstep safety island is the established product shape [S5][S6].

## Jobs to be done

- **Tier-1 camera architect (buyer):** When I bid for a carmaker's next entry-level front camera, I want an automotive-qualified SoC that runs my own AEB, lane and sign networks on one camera at full frame rate, so I can win the program without licensing a closed perception stack.
- **Tier-1 functional-safety manager (buyer):** When I build the safety case of an ASIL B camera, I want a chip delivered as a safety element out of context with its safety manual and FMEDA, so I can reach the hardware metrics ISO 26262 sets for ASIL B (SPFM at least 90%, LFM at least 60% [S7]) without redesigning the silicon's diagnostics.
- **Carmaker purchasing (end customer):** When I specify the front camera for a high-volume platform, I want a second source beside the incumbent, so I can control cost and supply over the vehicle's production life.
- **Driver (end user):** When a pedestrian steps out at night, I want the car to brake on its own, so I can avoid a collision I did not see in time.

## Constraints

- **Profile and segment.** Profile `edge` chosen at `/npu:init`: an embedded, passively cooled automotive part, not a datacenter or PC device. Segments derived from the brief: (a) entry and mainstream L2 passenger-car front cameras (AEB, lane keeping, traffic-sign recognition), (b) L2+ single-front-camera lane centring and highway assist, (c) commercial-vehicle front cameras. The brief rules out surround-view, driver monitoring, parking and L3+ domain controllers, so those appear only as dropped ideas.
- **Automotive.** The product must meet ISO 26262 [S7] and AEC-Q100 qualification [S8]; the open SoCs above qualify to AEC-Q100 Grade 2, -40 °C to +105 °C ambient [S6][S8], and that grade is the starting assumption [A2].
- **Pilot.** Pilot on GF180MCU through the Tiny Tapeout run TTGF27a, preset at `/npu:init`; its submission deadline is planned for April 2027 and shipping is estimated for October 2027, both estimates [S9]. A GF180 tile is about 340 µm × 160 µm [S10] and the tile ring offers 8 inputs, 8 outputs and 8 bidirectional pins [S10]: the pilot can prove a safety-hardened CNN datapath, not a camera SoC.
- **Production.** The production SoC goes to the deferred commercial track on a commercial FinFET node (EDA preference Siemens EDA, deferred track only); its cost is costed as an estimate in `nre-cost-model.md`.

## Scoring

Score = Value × Feasibility × Differentiation, each rated 1–5 with the anchored rubric of the product-ideation skill [A1]; a weak criterion sinks the total. Value uses the revenue anchors because the business model is `commercial` [A1].

Decision rule: `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas held back by one fixable weakness; `Drop` any idea with a criterion at 1, a profile mismatch, or one dominated on all three criteria [A1].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | Scaled-down front-camera vision SoC for entry L2: one camera, CNN engine, ISP, lockstep safety island, ASIL B, AEC-Q100 Grade 2 | Open ADAS SoCs are oversized for single-camera NCAP and GSR2 cameras; the closed alternative locks in the algorithms | Tier-1 front-camera suppliers | 4 | 3 | 3 | 36 | Pursue |
| IDEA-02 | High-end L2+ multi-camera domain SoC with 8 MP front and surround inputs | Highway and urban assist need many cameras and tens of TOPS | Tier-1 domain-controller suppliers | 5 | 1 | 2 | 10 | Drop |
| IDEA-03 | Safety vision co-processor chip that adds an ASIL B CNN engine beside an existing camera MCU and ISP | Tier-1s want AI on legacy camera ECUs without a full redesign | Tier-1s refreshing existing camera ECUs | 3 | 4 | 2 | 24 | Park |
| IDEA-04 | Licensable ASIL B-ready vision NPU IP with its safety package | Automotive SoC vendors need a certified CNN block | Automotive SoC vendors | 3 | 3 | 3 | 27 | Park |
| IDEA-05 | In-cabin driver-monitoring vision SoC | Driver drowsiness and attention warning is mandatory in the EU [S1] | Tier-1 interior-camera suppliers | 4 | 3 | 2 | 24 | Drop |
| IDEA-06 | Front camera plus radar fusion SoC | Fusion improves AEB at night and in rain | Tier-1 ADAS sensor suppliers | 4 | 2 | 3 | 24 | Drop |
| IDEA-07 | Ruggedised front-camera SoC variant for trucks and buses | Heavy vehicles also need AEB and lane departure warning | Commercial-vehicle Tier-1s | 3 | 3 | 2 | 18 | Drop |

## Score rationale

- **IDEA-01 (Pursue).** Value 4: the EU mandate already applies to every new car [S1] and the US one follows by September 2029 [S2], so every Tier-1 front-camera bid needs a qualified SoC; the segment is large (79.22 million light vehicles built in 2024 [S11]) but the incumbent holds much of it [S3][S4], so not 5. Feasibility 3: production needs a commercial FinFET node, licensed CPU, ISP, LPDDR4 and MIPI IP and an ISO 26262 process, while the open-PDK pilot can retire only the safety-datapath risk [S9][S10]. Differentiation 3: a right-sized single-camera part with an open software flow serves a niche between the closed incumbent and the oversized open SoCs [S5][S6]; S2 must confirm it with competitor evidence.
- **IDEA-03 (Park).** Feasibility is better than IDEA-01 (no ISP, no camera PHY), but a two-chip camera loses on cost and board area against single-chip SoCs [S6], so Differentiation is 2. Revisit if S2 finds Tier-1s committed to keeping their current camera MCUs.
- **IDEA-04 (Park).** The same CNN engine and safety mechanisms as IDEA-01 sold as IP; the brief asks for chips sold to Tier-1s, so it is held as a later business line. Revisit if S2 shows an SoC vendor without its own automotive NPU.
- **Dropped ideas.** IDEA-02 needs leading-edge silicon (the incumbent's premium part is a 7 nm, 34-TOPS chip [S12]) and a team far larger than an entry program, so Feasibility is 1. IDEA-05 and IDEA-06 fall outside the front-camera brief and face crowded fields; IDEA-07 is dominated by IDEA-01, whose qualified part can serve trucks as a later SKU.

## Decision

Pursue **IDEA-01**; park IDEA-03 and IDEA-04. Next skills:

- `market-sizing`: sizes the passenger-car front-camera SoC segment (segments a and b above) and the commercial-vehicle segment (c) as the serviceable markets of IDEA-01.
- `nlp-workload-catalogue` (used as a use-case catalogue for this vision SoC): lists the AEB detection, lane, traffic-sign, image-pipeline and pilot workloads with targets and their ASIL context.
- `mrd-writer`: cites IDEA-01 as evidence for the front-camera needs, and carries the MVP scope below.
- `business-case`: uses the problem framing and jobs above.

## MVP scope

IDEA-01 is a minimum viable, scaled-down front-camera SoC. Market references: Mobileye EyeQ6 Lite [S12][S13], TI TDA4VM [S5] and Ambarella CV2FS [S6]; S2 adds the other `COMP-` rows. Safety and qualification are kept, not scaled.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Peak CNN compute | EyeQ6 Lite: 5 TOPS INT8 [S12]; TDA4VM: 8 TOPS INT8 [S5] | 4 TOPS INT8 dense [A3] | 80% of EyeQ6 Lite, 50% of TDA4VM [A3] | Sized to one camera, not scaled further: the reference networks need about 1.3 tera-operations per second at 30 frames/s, and a 40% sustained utilisation needs about 3.3 TOPS (workload catalogue) [A3] |
| Camera inputs | EyeQ6 Lite: 8 MP front camera [S13]; CV2FS: three MIPI CSI-2 ports [S6] | One 4-lane MIPI CSI-2 input, one sensor up to 2.6 MP at 30 frames/s [A3] | One camera instead of three ports; about a third of the 8 MP pixel count [A3] | Entry NCAP and GSR2 functions run on one camera; fewer ports cut pins, area and cost [A3] |
| Image signal processor | CV2FS: up to 480 MPixel/s [S6] | At least 80 MPixel/s with HDR [A3] | About a sixth of the reference [A3] | Sized for one 2.6 MP sensor at 30 frames/s [A3] |
| Application CPU | TDA4VM: two Cortex-A72 at up to 2.0 GHz [S5]; CV2FS: four Cortex-A53 at up to 1 GHz [S6] | Two Arm Cortex-A55-class cores at 1.2 GHz [A3] | Half the cores of CV2FS [A3] | Post-processing and object tracking for one camera; no infotainment or recording [A3] |
| Safety island | CV2FS: Cortex-R52 in dual-core lockstep [S6]; TDA4VM: MCU domain to ASIL D [S5] | Cortex-R52-class dual-core lockstep island [A3] | Kept | ISO 26262 diagnostics and the safe state depend on it [S7] |
| Functional safety | EyeQ6 Lite: ASIL-B [S13]; CV2FS: ASIL C [S6] | ASIL B safety element out of context [A3] | Kept at the class the front-camera market buys [S13] | Tier-1s will not buy an unqualified camera SoC [S7] |
| Temperature grade | CV2FS: AEC-Q100 Grade 2 [S6] | AEC-Q100 Grade 2 [A2] | Kept | Behind-the-windscreen cameras run hot; Grade 2 is the class norm [S6][S8] |
| External memory | TDA4VM: LPDDR4 up to 4266 MT/s, 32-bit with inline ECC [S5] | LPDDR4/4X up to 3200 MT/s, 32-bit with inline ECC [A3] | 75% of the reference data rate [A3] | One camera's networks fit in this bandwidth (workload catalogue) [A3] |
| Video encode | CV2FS: H.264 up to 8MP30 [S6] | Removed [A3] | Removed | Recording is not part of the entry front-camera functions [A3] |
| Pilot silicon | none (a market product is a full SoC) | Safety-hardened INT8 CNN datapath slice on a Tiny Tapeout GF180 tile [S9][S10] | Datapath slice only [A3] | The pilot retires the lockstep, ECC and bit-exact numerics risk at open-shuttle cost [A3] |

## Sources

- [S1] European Commission, "Mandatory drivers assistance systems expected to help save over 25,000 lives by 2038", news, 2024-07-05, read 2026-12-14: from 7 July 2024 all new vehicles carry intelligent speed assistance and driver drowsiness and attention warning; cars and vans add lane keeping and automated braking systems (Regulation (EU) 2019/2144). https://single-market-economy.ec.europa.eu/news/mandatory-drivers-assistance-systems-expected-help-save-over-25000-lives-2038-2024-07-05_en
- [S2] NHTSA, "NHTSA Finalizes Key Safety Rule to Reduce Crashes and Save Lives" (FMVSS No. 127), press release, 2024-04-29, read 2026-12-14: AEB must stop and avoid a vehicle ahead up to 62 mph, brake for pedestrians up to 45 mph, in daylight and darkness, on all passenger cars and light trucks by September 2029. https://www.nhtsa.gov/press-releases/nhtsa-fmvss-127-automatic-emergency-braking-reduce-crashes
- [S3] Axios, "Mobileye faces new competition as cars get smarter", 2026-11-25, read 2026-12-14: Mobileye expects to supply driver-assistance technology for roughly 40 million new vehicles this year, nearly half of global production. https://axios.com/2026/11/25/mobileye-faces-new-competition-as-cars-get-smarter
- [S4] Yole Group, "AI Drives the Wheel: How Computing Power is Reshaping the Automotive Industry" (Automotive Computing and AI 2025), Edge AI and Vision Alliance, 2025-10-21, read 2026-12-14: ADAS processors about USD 4 billion in 2024; Mobileye holds 36% of the total ADAS market. https://www.edge-ai-vision.com/2025/10/ai-drives-the-wheel-how-computing-power-is-reshaping-the-automotive-industry/
- [S5] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14 (stored copy of 2026-12-09): MMA up to 8 TOPS (8b) at 1.0 GHz; two Cortex-A72 up to 2.0 GHz; six Cortex-R5F; LPDDR4 up to 4266 MT/s, 32-bit with inline ECC; ASIL D MCU domain, ASIL B main domain; AEC-Q100; 16 nm FinFET; 827-pin 24 mm × 24 mm FCBGA. https://www.ti.com/product/TDA4VM-Q1
- [S6] Ambarella, CV2FS product brief, November 2022, read 2026-12-14: 10 nm; four Cortex-A53 up to 1 GHz; Cortex-R52 in dual-core lockstep; ISP up to 480 MPixel/s; three MIPI CSI-2 ports; LPDDR4x/LPDDR4 32-bit plus 16-bit ECC; ISO 26262 ASIL C; AEC-Q100 Grade 2; -40 °C to +125 °C junction; H.264 up to 8MP30. https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf
- [S7] Texas Instruments, SLOA294A "Understanding Functional Safety FIT Base Failure Rate Estimates per IEC 62380 and SN 29500", June 2020 – April 2024, read 2026-12-14: ISO 26262-5 hardware metrics: ASIL B SPFM ≥ 90%, LFM ≥ 60%, PMHF ≤ 100 FIT. https://ti.com/document-viewer/lit/html/SLOA294A/GUID-40C460D2-21F3-4B8D-B4D7-CBB0DD232B99
- [S8] All About Circuits, "What Designers Should Know About AEC-Q100", 2020-05-29, read 2026-12-14: Grade 0 -40 °C to 150 °C, Grade 1 -40 °C to 125 °C, Grade 2 -40 °C to 105 °C, Grade 3 -40 °C to 85 °C. https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/
- [S9] Tiny Tapeout, shuttle runs page, retrieved 2026-12-14: TTGF27a planned with an April 2027 deadline and shipping estimated October 2027; "The dates are estimates and may change." https://www.tinytapeout.com/runs
- [S10] Tiny Tapeout, `ttgf-verilog-template` `info.yaml`, read 2026-12-14 (stored copy of 2026-09-30): a single tile is about 340 × 160 µm; valid tiles 1x1, 1x2, 2x2, 3x2, 4x2, 3x4, 4x4; 8 input, 8 output and 8 bidirectional pins. https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
- [S11] Automotive World, "Stable global output in 2024 but notable changes in Europe", 2025-01-31, read 2026-12-14: global light vehicle production in 2024 reached a provisional 79.22 million. https://www.automotiveworld.com/analysis/stable-global-output-in-2024-but-notable-changes-in-europe/
- [S12] Mobileye, EyeQ chip page, read 2026-12-14: EyeQ 6 Lite 5 DL TOPS (int8), 7 nm, ADAS front camera; EyeQ 6 High 34 DL TOPS (int8), 7 nm. https://www.mobileye.com/technology/eyeq-chip/
- [S13] Mobileye, "Mobileye EyeQ6 Lite Launches to Speed ADAS Upgrades Worldwide", news, 2024-04-17, read 2026-12-14: 8-megapixel camera with a 120-degree field of view; ASIL-B; 4.5 times the compute of EyeQ4M at similar power. https://www.mobileye.com/news/mobileye-eyeq6-lite-launches-to-speed-adas-upgrades-worldwide/

## Assumptions

- [A1] Scoring method of this file: product of three 1–5 ratings with the product-ideation skill's anchored rubric (revenue Value anchors) and its decision rule; harness convention, not market data.
- [A2] AEC-Q100 Grade 2 (-40 °C to +105 °C ambient [S8]) is the starting grade because the open front-camera SoCs in the class state Grade 2 [S6]; S3 confirms it against the camera mission profile.
- [A3] MVP scale chosen by the product manager for a first, single-camera product: 4 TOPS INT8, one 2.6 MP camera, one ISP, two application cores, a lockstep safety island, ASIL B and Grade 2 kept. The compute figure comes from the workload catalogue's reference networks at 30 frames/s with a planned sustained engine utilisation of 40%; the main scale-downs are the camera count and resolution, ISP rate, CPU, memory data rate and the removed video encoder. S3 refines the numbers.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: seven ideas scored, IDEA-01 pursued, MVP scope declared against EyeQ6 Lite, TDA4VM and CV2FS |
| 0.2 | 2026-12-14 | product-manager | MVP compute raised from 2 to 4 TOPS INT8 after the workload catalogue's sizing check; scale statement clarified |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
