# Product ideation: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-IDEATION | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14 (`as_of` in `npu-state show --json`); every source below is dated on or before it.
**Product kind:** SoC (camera vision SoC with ISP, video encoder and NPU), segment profile `edge`, business model `commercial` (chips sold to camera makers), pilot `open-shuttle` on IHP SG13G2 via Tiny Tapeout TTIHP27a.

## Problem framing

**Who has the pain.** Camera makers (OEMs and ODMs) that build consumer Wi-Fi cameras, video doorbells, entry professional IP cameras and retail analytics cameras. The end users are home owners, small businesses and store operators who want alerts for people and vehicles, not for every moving shadow. The buyer is the camera maker's platform team; the user never sees the chip.

**What they do today.** They buy a camera SoC that combines an image signal processor (ISP), an H.264/H.265 encoder and, increasingly, a small NPU. At the low end that is a Rockchip RV1106-class part: a single Cortex-A7 with a 0.5 or 1.0 TOPS NPU, 5MP@30 (G2) or 8MP@15 (G3) encode and 1 Gb or 2 Gb of DDR3L in the package [S1]. In the mainstream it is an Ambarella CV25S-class part: quad Cortex-A53, CVflow engine, 4KP30+ encode, 504 MPixel/s ISP input, built in 10 nm [S2]. A general-purpose alternative is TI's AM62A3, "the industry's lowest-cost 1-TOPS vision processor" at US$12 in 1,000-unit quantities and under 2 W for one to two cameras [S3].

**Why that falls short.**

- **Supply-chain eligibility.** US federal rules bar video surveillance equipment produced by Hikvision, Dahua and Hytera (and Huawei telecommunications equipment) for public safety, government facility and critical-infrastructure surveillance under Section 889 of the FY2019 NDAA [S4]. Buyers in those channels need camera silicon and cameras they can document as eligible; the low-cost SoC field is dominated by Chinese suppliers (Rockchip, Allwinner, Ingenic, SigmaStar, Amlogic), while the US supplier Ambarella sits at a higher price point [S2][S5].
- **Regulation.** The EU Cyber Resilience Act's reporting obligations for products with digital elements apply from 11 September 2026 and its full obligations from 11 December 2027 [S6]; camera makers need secure boot, crypto and update support in the SoC to meet them.
- **Power and cost at the low end.** The 1-TOPS general-purpose processor draws under 2 W [S3] and the mainstream AI camera SoCs from Ambarella and Hailo quote under 3 W [S7][S8]; a doorbell or a small fanless camera wants less, at a price under the US$12 reference [S3][A1].
- **Model licensing.** The most used small detectors (Ultralytics YOLO11) ship under AGPL-3.0 or an enterprise licence [S9]; camera makers need an NPU toolchain that runs permissively licensed or their own models just as well.

**Why silicon.** Detection on every frame, ISP and encoding at 4MP@30 fit a sub-watt envelope only with fixed-function ISP and codec blocks and an NPU next to the frame buffers; a CPU-only design cannot run a detector at 15 frames/s on a 4MP stream within that envelope [A2].

**Why now.** AI analytics have become the main upgrade driver in consumer cameras [S5], global consumer camera shipments reached 137 million units in 2024 [S10], component cost pressure from AI data centres continues through 2027 [S11], and the CRA dates above force a security refresh of camera platforms [S6].

## Jobs to be done

- **End user (home owner):** When someone approaches my door, I want an alert only for a person, a vehicle or a parcel, so I can ignore wind, pets and passing headlights.
- **End user (store operator):** When customers enter and queue, I want counts and dwell times from the camera itself, so I can staff the tills without sending video to the cloud.
- **Buyer (consumer camera ODM):** When I plan next year's 4MP [A8] camera and doorbell line, I want one low-cost chip that does ISP, H.265 and person detection with the DRAM inside the package, so I can cut board cost and power.
- **Buyer (professional camera maker selling to government and critical infrastructure):** When I bid for a public-sector project, I want a camera SoC whose supply chain I can document as NDAA-eligible, so I can win the tender without redesigning later.
- **Buyer (any camera maker shipping into the EU):** When the CRA obligations apply, I want secure boot, hardware crypto and a supported update path in the SoC, so I can certify my camera without adding a security chip.

## Constraints

- **Profile `edge`.** Camera-class power (fanless, a few watts at most) and camera-class cost; datacenter or multi-chip ideas are out of scope [A3].
- **Pilot.** `open-shuttle` on IHP SG13G2 through Tiny Tapeout TTIHP27a, which closes 2027-03-08 with chips expected 2027-07-12 [S12]. A single IHP tile is about 202 x 155 µm and the largest IHP configuration is 8x4 tiles [S13]. Tiny Tapeout IHP chips are loaned for up to two years, cannot be sold and ship only to the EU or Switzerland [S14]. The pilot can therefore prove one critical block (an NPU convolution slice), not the product.
- **Production.** The product die needs a commercial node, licensed interface IP (DRAM PHY, MIPI D-PHY, USB 2.0 PHY) and a video codec on the deferred commercial track; Synopsys is the EDA preference recorded at init [A4].
- **Business model.** Commercial: chips sold to camera makers, valued by unit revenue [A3].
- **Segments ruled out.** The NLP defaults of the ideation method (on-device LLM, speech, translation) do not fit this brief: it names vision only (ISP, encoding, person and vehicle detection). Automotive dash cameras appear in the CV25 launch [S2] but the automotive profile is off, so they are out [A3].

## Scoring

Score = Value x Feasibility x Differentiation, each rated 1 to 5 with the anchored rubric of the product-ideation skill (Value on willingness to pay, because the business model is commercial) [A5]. A weak criterion sinks the total, which is the intent.

Decision rule: `Pursue` the best one or two ideas with no criterion below 3; `Park` ideas held back by one fixable weakness, with a trigger; `Drop` the rest [A5].

Derived segments (from the brief): consumer cameras and video doorbells; entry professional IP cameras; retail analytics cameras [A3].

## Ideas

| ID | Idea | Problem | Target user | Value | Feasibility | Differentiation | Score | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| IDEA-01 | SCS-1: single-sensor 4MP AI camera SoC with in-package DRAM, ISP, H.265 and a 1 TOPS INT8 NPU, for consumer cameras and video doorbells | Entry AI cameras need detection, HDR and H.265 at low power and board cost | Consumer camera and doorbell ODMs | 4 | 4 | 3 | 48 | Pursue |
| IDEA-02 | SCS-1 industrial bin: the same die screened for professional IP and retail analytics cameras, with a documented non-covered supply chain and CRA-ready security | Public-sector and critical-infrastructure buyers need NDAA-eligible camera silicon at entry cost | Professional and retail camera makers | 4 | 3 | 4 | 48 | Pursue |
| IDEA-03 | Always-on-video battery doorbell SoC with a sub-milliwatt wake domain and a tiny NPU for motion pre-filtering | Battery doorbells wake on false PIR triggers and drain batteries | Battery doorbell makers | 4 | 2 | 4 | 32 | Park |
| IDEA-04 | Four-sensor retail analytics SoC (4 x 4MP, about 4 TOPS) | Store-wide analytics need several views per device | Retail analytics system makers | 3 | 2 | 2 | 12 | Drop |
| IDEA-05 | Camera NPU IP licensed to existing camera SoC vendors | Camera SoC vendors without an in-house NPU | Camera SoC vendors | 2 | 4 | 2 | 16 | Drop |
| IDEA-06 | 4K60 multi-imager professional AI SoC (CV72S class) | High-end cameras need 4K60, fisheye dewarp and multi-imager AI | Professional camera makers | 4 | 1 | 2 | 8 | Drop |
| IDEA-07 | AI camera module (SoC, sensor and Wi-Fi on one board) sold to doorbell brands | Small brands lack camera board design teams | Doorbell and camera brands | 3 | 3 | 2 | 18 | Park |

## Score rationale

- **IDEA-01 (Pursue).** Value 4: consumer cameras are the largest volume segment, 137 million units in 2024 [S10], and AI analytics are the main upgrade driver [S5]; buyers pay today for RV1106-class parts [S1]. Feasibility 4: a single-sensor 4MP pipeline with a 1 TOPS NPU is the RV1106G3 and AM62A3 class [S1][S3], buildable on a mainstream node with licensed PHYs and codec IP; the open pilot proves the NPU slice. Differentiation 3: the in-package DRAM and 1 TOPS already exist [S1]; the lead must come from power and toolchain, which S2 tests.
- **IDEA-02 (Pursue).** Same die as IDEA-01, so it shares the architecture and the NRE (synergy rule [A5]). Value 4: Section 889 restricts covered vendors' surveillance equipment in public-sector uses [S4] and the CRA applies to every product with digital elements in the EU [S6]. Feasibility 3: industrial screening, longer support and supply-chain documentation add cost and time. Differentiation 4: an eligible, low-cost camera SoC is scarce at the RV1106 price point; Ambarella is eligible but sits higher [S2][A6].
- **IDEA-03 (Park).** Strong need, but a sub-milliwatt always-on domain needs a low-leakage process and analog power management beyond the first product (Feasibility 2). Trigger: revisit if S2 finds no doorbell SoC with an always-on wake domain under 1 mW, or once IDEA-01 silicon exists [A7].
- **IDEA-07 (Park).** A module business needs RF certification and inventory risk the team does not carry (Feasibility 3, Differentiation 2). Trigger: revisit if two doorbell brands ask for a module during S2 or S3 [A7].
- **Dropped.** IDEA-04 and IDEA-06 need several sensors, 4K60 and a far larger die than a first product can fund (Feasibility 1 to 2) [A5]; IDEA-05 competes with established NPU IP vendors and earns royalties, not chip revenue (Value 2).

## Decision

Pursue **IDEA-01** (consumer cameras and video doorbells) and **IDEA-02** (the same die as an industrial bin for professional IP and retail analytics cameras); park IDEA-03 and IDEA-07; drop IDEA-04, IDEA-05 and IDEA-06. Next: `market-sizing` sizes the consumer, entry-professional and retail segments; `nlp-workload-catalogue` writes the vision use-case catalogue (detection, ISP, encoding, power, the pilot slice); `mrd-writer` cites IDEA-01 and IDEA-02 as evidence; `business-case` uses the problem framing above.

## MVP scope

The first product is a **scaled-down** camera SoC. Market references: Ambarella CV25S [S2], Rockchip RV1106G2 and RV1106G3 [S1] and TI AM62A3 [S3]; S2 adds the others as `COMP-` rows.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Image input | CV25S: up to 504 MPixel/s, up to three sensors [S2] | One 4MP sensor (2688 x 1520) at 30 frames/s with two-exposure HDR, about 245 MPixel/s [A8] | About half the CV25S pixel rate; one sensor instead of three [A8] | Doorbells and entry cameras use one sensor; the ISP and DRAM bandwidth halve [A8] |
| Video encode | CV25S: H.265 and H.264 up to 4KP30+, up to eight streams [S2]; RV1106G2: 5MP@30 H.265 [S1] | H.265 Main and H.264 High at 4MP@30 plus one sub-stream and JPEG snapshots [A8] | 4MP instead of 4K (about 49% of the pixels) and two streams instead of eight [A8] | Matches the consumer 4MP tier; halves encoder area and DRAM traffic [A8] |
| NPU | RV1106G3: 1.0 TOPS, INT4/INT8/INT16 [S1]; AM62A3: 1 TOPS [S3] | 1.0 TOPS INT8 dense, INT16 for sensitive layers; no INT4 [A8] | Compute kept at the 1-TOPS reference; INT4 removed [A8] | 1 TOPS runs a small detector at the WL targets; INT4 adds area for little vision accuracy gain at this size [A8] |
| CPU | CV25S: quad Cortex-A53 up to 1 GHz [S2]; RV1106: single Cortex-A7 [S1] | One 64-bit Linux-capable RISC-V application core [A8] | Kept at the RV1106 level, a quarter of the CV25S core count [A8] | Linux, the RTSP/ONVIF stack and tracking fit one core when ISP, codec and NPU are hardware [A8] |
| Memory | RV1106G3: 2 Gb DDR3L in the package, 16-bit [S1]; CV25S: external LPDDR4/DDR4, 32-bit [S2] | 2 Gb DDR3L in the package, 16-bit [A8] | Kept at the RV1106G3 level; half the CV25S bus width [A8] | No external DRAM on the camera board; enough for 4MP buffers [A8] |
| Process | CV25S: 10 nm [S2]; AM62A: 16 nm FinFET [S15] | 22 nm planar on the deferred commercial track [A8] | Older node [A8] | Lower mask and IP cost for a first product; the pilot runs on IHP SG13G2 [A8] |
| Power | AM62A: under 2 W for one to two cameras [S3]; CV72S under 3 W [S7] | 1.0 W typical at 4MP@30 encode plus detection [A8] | Half the AM62A figure [A8] | Fanless doorbells and small cameras [A8] |

## Sources

- [S1] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12, via LCSC, read 2026-12-14: single Cortex-A7; NPU up to 0.5 TOPS (RV1106G2) or 1.0 TOPS (RV1106G3), INT4/INT8/INT16; ISP 5M@30 (G2) or 8M@15 (G3); H.265/H.264 encode 5MP@30 (G2), 8MP@15 (G3); 1 Gb (G2) or 2 Gb (G3) DDR3L in the package, 16-bit; QFN128 12.3 x 12.3 mm; -20 to 85 °C. https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf
- [S2] Ambarella, "CV25S Product Brief", November 2022, read 2026-12-14: quad Cortex-A53 up to 1 GHz; up to 504 MPixel/s ISP input, up to three sensors; H.265/H.264 up to 4KP30+, up to eight streams; LPDDR4/LPDDR4x/DDR4 32-bit; 10 nm; FC TFBGA 361 balls 13 x 13 mm; -25 to +85 °C; secure boot, TrustZone, AES/SHA. https://www.ambarella.com/wp-content/uploads/Ambarella_CV25S_Product_Brief.pdf
- [S3] Texas Instruments, "TI unlocks scalable edge AI performance in smart camera applications with new vision processor family", press release, 2023-03-15, read 2026-12-14: AM62A3 "the industry's lowest-cost 1-TOPS vision processor", US$12 in 1,000-unit quantities, one to two cameras at less than 2 W, video doorbells and smart retail. https://www.ti.com/about-ti/newsroom/news-releases/2023/2023-03-15-ti-unlocks-scalable-edge-ai-performance-in-smart-camera-applications-with-new-vision-processor-family.html
- [S4] Acquisition.gov, FAR 52.204-25 (Nov 2021), read 2026-12-14: covered telecommunications equipment includes video surveillance equipment produced by Hytera, Hikvision or Dahua for public safety, government facility security and critical-infrastructure surveillance; Section 889 of the FY2019 NDAA (Pub. L. 115-232). https://www.acquisition.gov/far/52.204-25
- [S5] IDC, global consumer smart camera tracker press release, 2025-09-22, read 2026-12-14: 66.65 million units in H1 2025, up 2.7%; AI analytics named as an upgrade driver. https://www.idc.com/?p=104367
- [S6] European Commission, "Safer and more secure digital products", news, 2026-09-11, read 2026-12-14: CRA reporting obligations apply from 11 September 2026; full obligations from 11 December 2027. https://commission.europa.eu/news-and-media/news/safer-and-more-secure-digital-products-2026-09-11_en
- [S7] Ambarella, CV72S launch press release, 2023-03-21, read 2026-12-14: 5 nm, 4KP60 encode, "consumes less than 3W". https://investor.ambarella.com/node/14776
- [S8] Hailo, Hailo-15L product page, read 2026-12-14: 7 TOPS, 4K30 image processing, "<3W". https://hailo.ai/products/ai-vision-processors/hailo-15-ai-vision-processor/
- [S9] Ultralytics, YOLO11 documentation, read 2026-12-14: YOLO11n 2.6 M parameters, 6.5 GFLOPs at 640 px, 39.5 mAP50-95; models provided under AGPL-3.0 and Enterprise licences; released 2024-09-27. https://docs.ultralytics.com/models/yolo11/
- [S10] IDC, 2024 global consumer camera shipments press release, 2025-03-25, read 2026-12-14: 137 million units in 2024, up 7.7%; China 51.398 million; the US 39.6% of global shipments. https://www.idc.com/resource-center/press-releases/idc%ef%bc%9a2024%e5%b9%b4%e5%85%a8%e7%90%83%e6%b6%88%e8%b4%b9%e6%91%84%e5%83%8f%e5%a4%b4%e5%87%ba%e8%b4%a71-37%e4%ba%bf%e5%8f%b0%ef%bc%8c%e5%a2%9e%e9%80%9f%e6%94%be%e7%bc%93/
- [S11] Cyprus Mail, "Global video surveillance market reaches $27 billion as AI reshapes sector", 2026-08-19, quoting Omdia, read 2026-12-14: market USD 27 billion in 2025, up 4.3%; component inflation expected to continue through 2027. https://cyprus-mail.com/2026/08/19/global-video-surveillance-market-reaches-27-billion-as-ai-reshapes-sector
- [S12] Tiny Tapeout, shuttle runs page, read 2026-12-14: TTIHP27a open, closes 2027-03-08, chips expected 2027-07-12, shipping estimated 2027-08-23; dates are estimates. https://www.tinytapeout.com/runs
- [S13] Tiny Tapeout, ttihp-verilog-template `info.yaml`, read 2026-12-14: "A single tile is about 202x155 uM"; valid tile values 1x1 to 8x4. https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- [S14] Tiny Tapeout customer FAQ, last updated 2025-09-29, read 2026-12-14: TTIHP25b at EUR 50 per tile; IHP chips can only be loaned for up to two years, cannot be sold, ship only to the EU or Switzerland. https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S15] Texas Instruments, AM62A3 product page, read 2026-12-14: 16-nm FinFET; ISP 315 MPixel/s, up to 5MP at 60 fps; H.265/H.264 up to 4K; 32-bit LPDDR4. https://www.ti.com/product/AM62A3

## Assumptions

- [A1] Product-manager judgement: a doorbell or small fanless camera needs a chip clearly below the 2 W and 3 W figures of the references and priced below the US$12 1,000-unit reference; S1 market sizing and S3 set the numbers.
- [A2] Arithmetic and judgement: YOLO11n needs 6.5 GFLOPs per 640 px frame [S9], about 97.5 GFLOP/s at 15 frames/s (6.5 x 15); a single Linux-class CPU core delivers far less than that within a sub-watt envelope, so an NPU is needed. To be confirmed by the S4 performance model.
- [A3] Scope set from the concept brief and the init settings (profile `edge`, business model `commercial`, automotive off): vision segments only.
- [A4] Init setting: EDA vendor preference `synopsys` for the deferred commercial track only; nothing commercial runs in Phase 1.
- [A5] Scoring method of this file: product of three 1 to 5 ratings with the product-ideation rubric; decision rules as stated under Scoring; ties broken by architecture synergy.
- [A6] Product-manager judgement from the competitor pages read in S1 [S1][S2][S3]: the eligible low-cost alternatives are few; S2 replaces this with `COMP-` evidence.
- [A7] Park triggers chosen by the product manager.
- [A8] MVP scale chosen by the product manager for a first product: one 4MP sensor (2688 x 1520 x 30 frames/s x 2 exposures = about 245 MPixel/s), 4MP encode plus one sub-stream, 1.0 TOPS INT8, one RISC-V application core, 2 Gb in-package DDR3L, 22 nm, 1.0 W typical; 4MP has 2688 x 1520 = 4.09 M pixels against 3840 x 2160 = 8.29 M for 4K (about 49%). S3 turns these into requirements; the quality review judges "scaled" values against this table.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: problem framing, jobs, seven ideas scored, IDEA-01 and IDEA-02 pursued, MVP scope declared |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G1 (auto) |
