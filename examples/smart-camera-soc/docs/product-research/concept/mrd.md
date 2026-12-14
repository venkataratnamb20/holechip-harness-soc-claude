# Market requirements document: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-MRD | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source is dated on or before it.

## Product vision

SCS-1 lets camera makers build a 4MP AI camera or video doorbell around one low-cost chip: the image pipeline, H.265 recording and on-camera person and vehicle detection in a single package with its DRAM inside, at about half the power of today's 1-TOPS reference [S1], with the security features new regulation asks for [S2] and a supply chain that public-sector buyers can accept [S3]. It is sold as a consumer bin (IDEA-01) and an industrial bin for professional and retail cameras (IDEA-02).

## Target segments and personas

| Segment | Ideas | Persona | Buying criteria |
| --- | --- | --- | --- |
| Consumer cameras and video doorbells | IDEA-01 | Platform lead at a consumer camera or doorbell ODM | Chip and board cost, detection quality, image quality at night, power and heat, SDK maturity, time to market |
| Entry professional IP cameras | IDEA-02 | Product manager at a professional camera maker bidding public-sector projects | Supply-chain eligibility, security certification support, ONVIF features, image quality, long-term supply |
| Retail analytics cameras | IDEA-02 | System architect at a retail analytics vendor | Counting accuracy from on-camera detection, cost per camera, model flexibility |

## Use cases

- Person, vehicle and parcel alerts on a home camera or doorbell (WL-01 to WL-04).
- Continuous recording and app live view in H.265 with a low-resolution sub-stream (WL-09 to WL-11).
- Night and backlit scenes at the front door (WL-09).
- A doorbell that wakes on a button press or motion and records at once (WL-07, WL-08, WL-13).
- People counting and queue length in a store from on-camera boxes (WL-01).
- Benchmark comparisons that buyers already know (WL-05, WL-06).

## Market requirements

| ID | Need | Segment | Priority | Evidence |
| --- | --- | --- | --- | --- |
| MR-001 | Detect people and vehicles on the camera itself, on every second frame of a 30 frames/s stream, so alerts do not depend on the cloud | All | Must | WL-01, IDEA-01, IDEA-02, COMP-hailo-15l, COMP-rockchip-rv1126b, [S4] |
| MR-002 | Keep detection accuracy close to the full-precision model after quantisation | All | Must | WL-02, WL-04, COMP-hailo-15l, [S5] |
| MR-003 | Record and stream 4MP video at 30 frames/s in H.265, with H.264 for older viewers | All | Must | WL-10, COMP-rockchip-rv1106g2, [S6] |
| MR-004 | Give mobile apps a low-resolution live view and snapshots at the same time as the main recording | Consumer cameras and video doorbells | Must | WL-11, IDEA-01 |
| MR-005 | Produce usable images in backlit and low-light scenes from one 4MP sensor | All | Must | WL-09, [S7] |
| MR-006 | Run the whole camera pipeline inside the power and heat budget of a small fanless camera or doorbell | Consumer cameras and video doorbells | Must | WL-12, COMP-texas-instruments-am62a3, [S1] |
| MR-007 | Need no DRAM chip on the camera board | Consumer cameras and video doorbells | Should | IDEA-01, COMP-rockchip-rv1106g3, [S8] |
| MR-008 | Cost the camera maker less per chip than today's 1-TOPS reference at volume | All | Must | IDEA-01, COMP-texas-instruments-am62a3, [S1] |
| MR-009 | Support secure boot, hardware crypto, a hardware random number source and protected key storage so the camera can meet EU CRA obligations | All | Must | IDEA-01, IDEA-02, [S2] |
| MR-010 | Let a professional camera maker document that the camera silicon does not come from a covered entity under Section 889 | Entry professional IP cameras | Must | IDEA-02, [S3] |
| MR-011 | Import customer and permissively licensed models (ONNX) into the NPU toolchain, not only one vendor's model zoo | All | Must | WL-03, COMP-rockchip-rv1126b, COMP-hailo-15l, [S9] |
| MR-012 | Wake from standby and record the first frame fast enough to catch a visitor at the door | Consumer cameras and video doorbells | Should | WL-13, IDEA-01 |
| MR-013 | Detect a person cheaply before full wake, to save battery on false motion triggers | Consumer cameras and video doorbells | Could | WL-07, WL-08, IDEA-03 |
| MR-014 | Support the stream, metadata and two-way audio features of ONVIF Profile T | Entry professional IP cameras | Should | [S6], IDEA-02 |
| MR-015 | Connect to wired Ethernet and to Wi-Fi modules over SDIO or USB | All | Must | IDEA-01, IDEA-02, [S8] |
| MR-016 | Capture and play two-way audio (microphone and speaker) for doorbells and intercoms | Consumer cameras and video doorbells | Should | IDEA-01, [S6] |
| MR-017 | Work over the outdoor temperature range of today's camera SoCs | All | Should | [S8], [S10] |
| MR-018 | Count people and queue lengths from the camera's own detections | Retail analytics cameras | Could | WL-01, IDEA-02 |
| MR-019 | Report results on public benchmarks that buyers already use | All | Could | WL-05, WL-06, [S11] |
| MR-020 | Prove the NPU arithmetic on silicon before the production commitment | All | Should | WL-14, [S12] |
| MR-021 | See published detection frame rates, accuracy and chip power on named public models, with a model zoo in the SDK, before choosing a camera SoC | All | Should | COMP-hailo-15l, COMP-rockchip-rv1126b, [S16] |

## Differentiators

Agreed in S2 from the scorecard and the competitive brief [S16]. Two bullets are scorecard leads that rest on OURS targets (Low confidence); two rest on axes outside the scorecard and say so.

- **Whole-SoC power (scorecard lead over a named subset):** OURS leads by 5 points on whole-SoC power with its 1.0 W target (WL-12) against the published 2 W typical of COMP-texas-instruments-am62a3 and the under-3 W bounds of COMP-ambarella-cv72s and COMP-hailo-15l [S16]; RV1106, RV1126B, V861 and CV25S publish no power, so the lead covers only the three that do.
- **Cost and supply eligibility (scorecard lead):** OURS leads COMP-texas-instruments-am62a3 by 1 point: a USD 9.24 blended ASP target below its USD 12 at 1,000 units, with a supply chain a Section 889-sensitive buyer can document [S3][S16]; the low-cost Chinese parts COMP-rockchip-rv1106g3 and COMP-allwinner-v861 do not serve that buyer [S16].
- **In-package DRAM from a non-Chinese supplier (axis outside the scorecard: availability and supply):** every compared part with DRAM in the package (COMP-rockchip-rv1106g2, COMP-rockchip-rv1106g3, COMP-allwinner-v861) comes from a Chinese vendor, and every non-Chinese part (COMP-ambarella-cv25s, COMP-ambarella-cv72s, COMP-texas-instruments-am62a3, COMP-hailo-15l) needs external DRAM [S16]; SCS-1 combines both for the IDEA-02 channels.
- **Open pilot evidence (axis outside the scorecard: openness):** the NPU slice is taped out on Tiny Tapeout's free open-source IHP shuttle, so its RTL and test vectors are public and buyers can inspect the quantisation arithmetic before design-in [S12]; no compared competitor publishes NPU RTL [S16].

Dropped from S1: "Open NPU toolchain" is no longer a differentiator. Software is the largest real gap (OURS 3 against 7 for COMP-rockchip-rv1126b and COMP-hailo-15l) [S16]; it becomes a Must need (MR-011) and a new need (MR-021) instead.

Agreed by product-manager on 2026-12-14 from docs/product-research/competition/competitive-brief.md.

## MVP scope

The first product is a scaled-down camera SoC. Later quality reviews judge each "scaled" spec value against this table.

| Aspect | Market reference | MVP | Scale | Why |
| --- | --- | --- | --- | --- |
| Sensor input and ISP rate | Ambarella CV25S: up to 504 MPixel/s input, up to three sensors [S10] | One 4MP sensor (2688 x 1520) at 30 frames/s with two-exposure HDR, about 245 MPixel/s [A1] | About half the pixel rate; one sensor instead of three [A1] | Doorbells and entry cameras use one sensor; halves ISP and DRAM bandwidth [A1] |
| Encode resolution and streams | CV25S: H.265 and H.264 up to 4KP30+, up to eight streams [S10]; RV1106G2: H.265 5MP@30 [S8] | H.265 Main and H.264 High at 4MP@30, one sub-stream, JPEG snapshots [A1] | About 49% of the 4K pixels; two streams instead of eight [A1] | Matches the 4MP tier; smaller encoder and buffers [A1] |
| NPU compute | RV1106G3: 1.0 TOPS, INT4/INT8/INT16 [S8]; AM62A3: 1 TOPS [S1] | 1.0 TOPS INT8 dense; INT16 per layer; no INT4 [A1] | Compute kept; INT4 removed [A1] | Meets WL-01 with margin; INT4 adds area for little gain on small detectors [A1] |
| Model size | Small detectors of 2.6 M (YOLO11n) [S9] to 3.44 M parameters (SSDLite) [S5] | Same models [A1] | Kept [A1] | The camera tier runs small detectors [A1] |
| Application CPU | CV25S: quad Cortex-A53 up to 1 GHz [S10]; RV1106: single Cortex-A7 [S8] | One 64-bit Linux-capable RISC-V core [A1] | RV1106 level; a quarter of the CV25S core count [A1] | Hardware ISP, codec and NPU leave the CPU control and tracking [A1] |
| Memory | RV1106G3: 2 Gb DDR3L in package, 16-bit [S8]; CV25S: external LPDDR4/DDR4, 32-bit [S10] | 2 Gb DDR3L in package, 16-bit [A1] | Kept at RV1106G3; half the CV25S bus width [A1] | No board DRAM; capacity for 4MP buffers [A1] |
| Interfaces | CV25S: gigabit Ethernet, USB 2.0, three SD/SDIO, HDMI [S10]; RV1106: 10/100 Ethernet with PHY, USB 2.0, SDIO 3.0 [S8] | 10/100 Ethernet MAC (RMII), USB 2.0, SDIO 3.0, I2S and PDM audio; no HDMI, no analog audio codec [A1] | Scaled below both references [A1] | Cameras stream over the network; display and analog audio add area and pins [A1] |
| Process | CV25S: 10 nm [S10]; AM62A: 16 nm FinFET [S14] | 22 nm planar [A1] | Older node [A1] | Lower mask and IP cost for a first product [A1] |
| Power | AM62A: under 2 W for one to two cameras [S1] | 1.0 W typical [A1] | Half [A1] | Fanless doorbells and small cameras [A1] |
| Pilot | Not applicable to the references | NPU convolution slice on Tiny Tapeout TTIHP27a (IHP SG13G2), 4x4 tiles [S12] | Pilot proves one block only [S12] | An open-shuttle tile cannot hold the product [S12] |

## Constraints

- The pilot on TTIHP27a proves the NPU slice bit-exact (WL-14); it does not meet any production need above, and its chips cannot be sold [S12].
- The production die needs a commercial node, licensed DRAM, MIPI and USB PHYs and licensed ISP and codec IP on the deferred track [S15].

## Out of scope

- 4K, multi-sensor and fisheye products, 4K60 and 8K (IDEA-04, IDEA-06) [A1].
- Automotive dash cameras and driver monitoring (automotive profile off).
- Video decoding for display, HDMI output and local video analytics servers.
- Face recognition and licence-plate reading as targets (possible later on the same NPU).

## Questions for S2

Answered in S2 [S16]:

- Whole-pipeline power at 4MP with detection: no competitor states one; only bounds exist (AM62A 2 W typical under full load, CV72S and Hailo-15L under 3 W) [S16].
- Detector frame rates: Hailo-15L (146 frames/s on YOLO11n, 97.4% accuracy retention) and RV1126B (73.7 frames/s on yolo11n INT8) publish them; RV1106, Ambarella, TI and Allwinner do not [S16].
- Toolchains: Rockchip (RKNN) and Hailo (Dataflow Compiler) have public model zoos; Ambarella's CVflow toolkit and TI's toolchain were not readable in this run [S16].
- In-package DRAM: RV1106G2 (1 Gb), RV1106G3 (2 Gb) and V861 (128 MB); the RV1106G3 single-unit retail price is USD 19.534, and no volume price was found [S16].
- Section 889-sensitive buyers: the non-Chinese parts compared are CV25S, CV72S, AM62A3 and Hailo-15L, all with external DRAM [S16].

Open for S3: the DRAM bandwidth needed by the MVP pipeline (RISK-010) and the SDK scope for MR-011 and MR-021.

## Sources

- [S1] Texas Instruments, AM62A press release, 2023-03-15, read 2026-12-14: AM62A3 "the industry's lowest-cost 1-TOPS vision processor" at US$12 in 1,000-unit quantities; one to two cameras at less than 2 W. https://www.ti.com/about-ti/newsroom/news-releases/2023/2023-03-15-ti-unlocks-scalable-edge-ai-performance-in-smart-camera-applications-with-new-vision-processor-family.html
- [S2] European Commission, "Safer and more secure digital products", 2026-09-11, read 2026-12-14: CRA reporting from 11 September 2026; full obligations from 11 December 2027. https://commission.europa.eu/news-and-media/news/safer-and-more-secure-digital-products-2026-09-11_en
- [S3] Acquisition.gov, FAR 52.204-25 (Nov 2021), read 2026-12-14: covered video surveillance equipment of Hytera, Hikvision and Dahua for public safety, government facility security and critical-infrastructure surveillance; Section 889 of the FY2019 NDAA. https://www.acquisition.gov/far/52.204-25
- [S4] IDC, consumer smart camera tracker press release, 2025-09-22, read 2026-12-14: AI analytics as an upgrade driver; 66.65 million units in H1 2025. https://www.idc.com/?p=104367
- [S5] PyTorch torchvision, `ssdlite320_mobilenet_v3_large` model page, read 2026-12-14: box mAP 21.3, 3,440,060 parameters. https://docs.pytorch.org/vision/main/models/generated/torchvision.models.detection.ssdlite320_mobilenet_v3_large.html
- [S6] ONVIF, Profile T page, read 2026-12-14: H.264 and H.265 streaming, metadata streaming, bidirectional audio, HTTPS streaming. https://www.onvif.org/profiles/profile-t/
- [S7] Ambarella, CV72S press release, 2023-03-21, read 2026-12-14: neural-network-enhanced ISP for long-range colour night vision and HDR at very low lux. https://investor.ambarella.com/node/14776
- [S8] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12, read 2026-12-14: 1 Gb or 2 Gb DDR3L in the package; 0.5 or 1.0 TOPS NPU; 10/100 Ethernet with embedded PHY; USB 2.0; SDIO 3.0; -20 to 85 °C; QFN128. https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf
- [S9] Ultralytics, YOLO11 documentation, read 2026-12-14: YOLO11n 2.6 M parameters; AGPL-3.0 and Enterprise licences. https://docs.ultralytics.com/models/yolo11/
- [S10] Ambarella, "CV25S Product Brief", November 2022, read 2026-12-14: up to 504 MPixel/s, up to three sensors, 4KP30+, up to eight streams, quad Cortex-A53 up to 1 GHz, 10 nm, -25 to +85 °C, gigabit Ethernet, HDMI. https://www.ambarella.com/wp-content/uploads/Ambarella_CV25S_Product_Brief.pdf
- [S11] MLCommons, MLPerf inference rules, read 2026-12-14: Edge image classification ResNet50-v1.5, quality 99% of FP32. https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc
- [S12] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.1, and ADR-0001: NPU slice on TTIHP27a in a 4x4-tile project; IHP chips loaned, not saleable.
- [S13] Ambarella, CV72S press release, 2023-03-21, read 2026-12-14: "consumes less than 3W of power". https://investor.ambarella.com/node/14776
- [S14] Texas Instruments, AM62A3 product page, read 2026-12-14: 16-nm FinFET. https://www.ti.com/product/AM62A3
- [S15] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.1: production scenario with licensed DDR3L, MIPI, USB, ISP and codec IP on 22 nm; blended ASP USD 9.24.
- [S16] Project files `docs/product-research/competition/competitive-brief.md` and `scorecard.md`, version 0.1: gap table (power +5, cost and supply eligibility +1, software -4), weighted totals, KPI values (AM62A 2 W typical; CV72S and Hailo-15L under 3 W; Hailo-15L 146 frames/s and 97.4% retention; RV1126B 73.7 frames/s), in-package DRAM by vendor.

## Assumptions

- [A1] MVP scale chosen by the product manager (the same declaration as `ideation.md`): 2688 x 1520 x 30 frames/s x 2 exposures = about 245 MPixel/s; 4MP is about 49% of the 4K pixel count (4.09 M of 8.29 M); 1.0 TOPS INT8; one RISC-V core; 2 Gb DDR3L 16-bit in package; 22 nm; 1.0 W typical. S3 turns these into requirements.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: vision, personas, 20 market requirements, four hypothesis differentiators, MVP scope |
| 0.2 | 2026-12-14 | product-manager | S2 refinement: differentiators agreed from the scorecard (power and cost leads, in-package DRAM from a non-Chinese supplier, open pilot evidence; open toolchain dropped); COMP- evidence added; MR-011 raised to Must; MR-021 added; S2 questions answered |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G1 (auto) |
