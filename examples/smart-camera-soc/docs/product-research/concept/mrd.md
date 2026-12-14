# Market requirements document: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-MRD | 0.1 | Draft | 2026-12-14 | product-manager |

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
| MR-001 | Detect people and vehicles on the camera itself, on every second frame of a 30 frames/s stream, so alerts do not depend on the cloud | All | Must | WL-01, IDEA-01, IDEA-02, [S4] |
| MR-002 | Keep detection accuracy close to the full-precision model after quantisation | All | Must | WL-02, WL-04, [S5] |
| MR-003 | Record and stream 4MP video at 30 frames/s in H.265, with H.264 for older viewers | All | Must | WL-10, [S6] |
| MR-004 | Give mobile apps a low-resolution live view and snapshots at the same time as the main recording | Consumer cameras and video doorbells | Must | WL-11, IDEA-01 |
| MR-005 | Produce usable images in backlit and low-light scenes from one 4MP sensor | All | Must | WL-09, [S7] |
| MR-006 | Run the whole camera pipeline inside the power and heat budget of a small fanless camera or doorbell | Consumer cameras and video doorbells | Must | WL-12, [S1] |
| MR-007 | Need no DRAM chip on the camera board | Consumer cameras and video doorbells | Should | IDEA-01, [S8] |
| MR-008 | Cost the camera maker less per chip than today's 1-TOPS reference at volume | All | Must | IDEA-01, [S1] |
| MR-009 | Support secure boot, hardware crypto, a hardware random number source and protected key storage so the camera can meet EU CRA obligations | All | Must | IDEA-01, IDEA-02, [S2] |
| MR-010 | Let a professional camera maker document that the camera silicon does not come from a covered entity under Section 889 | Entry professional IP cameras | Must | IDEA-02, [S3] |
| MR-011 | Import customer and permissively licensed models (ONNX) into the NPU toolchain, not only one vendor's model zoo | All | Should | WL-03, [S9] |
| MR-012 | Wake from standby and record the first frame fast enough to catch a visitor at the door | Consumer cameras and video doorbells | Should | WL-13, IDEA-01 |
| MR-013 | Detect a person cheaply before full wake, to save battery on false motion triggers | Consumer cameras and video doorbells | Could | WL-07, WL-08, IDEA-03 |
| MR-014 | Support the stream, metadata and two-way audio features of ONVIF Profile T | Entry professional IP cameras | Should | [S6], IDEA-02 |
| MR-015 | Connect to wired Ethernet and to Wi-Fi modules over SDIO or USB | All | Must | IDEA-01, IDEA-02, [S8] |
| MR-016 | Capture and play two-way audio (microphone and speaker) for doorbells and intercoms | Consumer cameras and video doorbells | Should | IDEA-01, [S6] |
| MR-017 | Work over the outdoor temperature range of today's camera SoCs | All | Should | [S8], [S10] |
| MR-018 | Count people and queue lengths from the camera's own detections | Retail analytics cameras | Could | WL-01, IDEA-02 |
| MR-019 | Report results on public benchmarks that buyers already use | All | Could | WL-05, WL-06, [S11] |
| MR-020 | Prove the NPU arithmetic on silicon before the production commitment | All | Should | WL-14, [S12] |

## Differentiators

S1 hypotheses; S2 confirms, sharpens or replaces them with `COMP-` evidence.

- **Supply and compliance (axis outside the scorecard: availability and supply).** A low-cost camera SoC whose supply chain a professional camera maker can document as outside the covered entities of Section 889 [S3], with the secure boot, crypto and key storage the CRA asks for [S2]; the low-cost references in S1 come from Chinese suppliers, and the eligible US supplier sits at a higher price point (IDEA-02) [S8][S10].
- **Pipeline power (efficiency axis).** 1.0 W typical for 4MP@30 with HDR, H.265 and detection (WL-12), against "less than 2 W" for the 1-TOPS reference [S1] and "less than 3 W" for the 5 nm mainstream part [S13]; S2 checks whether any competitor states a lower whole-pipeline figure.
- **Open NPU toolchain (software axis).** ONNX import with published operator coverage so customers can deploy permissively licensed or their own detectors (WL-03), because the most used small detector is AGPL-3.0 or enterprise-licensed [S9]; S2 compares the competitors' toolchains.
- **Single package at the lowest cost (cost axis).** ISP, encoder, NPU and 2 Gb of DRAM in one package at a price below the 1-TOPS reference (MR-007, MR-008) [S1][S8]; S2 checks the price points.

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

- Which competitors state a whole-pipeline power figure at 4MP [A1] with detection, and how low?
- Which competitors publish NPU frames/s for YOLO-class or SSDLite-class detectors, and with what accuracy retention?
- What do the competitors' NPU toolchains import (ONNX, TFLite, PyTorch), and are their operator lists public?
- Which low-cost camera SoCs integrate the DRAM in the package, and at what price?
- Which camera SoC vendors could a Section 889-sensitive buyer [S3] accept at the RV1106 price point?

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
- [S15] Project file `docs/product-research/concept/nre-cost-model.md`, version 0.1: production scenario with licensed DDR3L, MIPI, USB, ISP and codec IP on 22 nm.

## Assumptions

- [A1] MVP scale chosen by the product manager (the same declaration as `ideation.md`): 2688 x 1520 x 30 frames/s x 2 exposures = about 245 MPixel/s; 4MP is about 49% of the 4K pixel count (4.09 M of 8.29 M); 1.0 TOPS INT8; one RISC-V core; 2 Gb DDR3L 16-bit in package; 22 nm; 1.0 W typical. S3 turns these into requirements.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: vision, personas, 20 market requirements, four hypothesis differentiators, MVP scope |
