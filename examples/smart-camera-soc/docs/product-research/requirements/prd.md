# Product requirements document: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-PRD | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Product:** SCS-1 smart-camera vision SoC (ISP, H.265 and H.264 encoder, NPU, RISC-V application core, DRAM in the package) [S1]
**Accountable:** chief-architect
**Inputs:** `docs/product-research/concept/mrd.md` (frozen at G1) [S1], `docs/product-research/concept/workload-catalogue.md`, `docs/product-research/concept/nre-cost-model.md`, `docs/product-research/competition/competitive-brief.md`, ADR-0001, ADR-0002

## 1. Product overview and scope

**Problem.** Camera makers need one low-cost chip that runs the image pipeline, H.265 recording and on-camera person and vehicle detection inside the power budget of a fanless camera or doorbell, with the security that the EU Cyber Resilience Act asks for and a supply chain that Section 889-sensitive buyers can document (MRD MR-001 to MR-010) [S1].

**Product.** SCS-1 is a camera SoC sold as a chip in a system-in-package with its DRAM inside, in a consumer bin (IDEA-01) and an industrial bin (IDEA-02) of the same die [S1]. The production die is built on a 22 nm commercial node on the deferred track [S2]. Before it, the NPU convolution slice is piloted on IHP SG13G2 through Tiny Tapeout TTIHP27a in a 4x4-tile project, closing on 2027-03-08 (ADR-0001) [S2][S3].

**MVP scale.** The MRD declares SCS-1 a scaled-down camera SoC: one 4MP sensor at 30 frames/s instead of up to three sensors and 4K, two streams instead of up to eight, 1.0 TOPS INT8, one application core, 2 Gb of 16-bit DRAM in the package and a 22 nm node [S1]. PR rows at the declared scale say so in section 6, and the SRS marks them `MVP-scaled:`.

| Scope | In | Out |
| --- | --- | --- |
| Production (deferred commercial track) | Camera SoC in a SiP: ISP, H.265/H.264 and JPEG encoder, NPU, RISC-V application core, always-on domain, security subsystem, camera, network, storage and audio interfaces; Linux BSP, NPU compiler and model zoo | 4K and multi-sensor operation, video decode and display output, HDMI, an analog audio codec, an Ethernet PHY |
| Pilot tile (TTIHP27a, IHP SG13G2) | The NPU convolution slice of WL-14 (16 INT8 MACs, requantisation, 2 KiB SRAM, serial host link) | ISP, codec, DRAM, production power and speed; pilot chips are loaned and cannot be sold [S3] |

## 2. Users and use cases

| Use case | Actor | Workload | Trigger | Successful outcome |
| --- | --- | --- | --- | --- |
| UC-01 Person and vehicle alert | Home owner, through the camera app | WL-01, WL-02 | A person or car enters the scene | The camera sends an alert with a box and a clip; no alert for shadows or pets |
| UC-02 Continuous recording and live view | Home owner, installer | WL-09, WL-10, WL-11 | The camera runs | 4MP H.265 recording and a phone live view at the same time |
| UC-03 Doorbell press | Visitor, home owner | WL-07, WL-13 | Button press or motion | Video starts before the visitor turns away; two-way talk |
| UC-04 Public-sector camera bid | Professional camera maker | WL-01 | A tender requires Section 889-compliant equipment | The maker documents the SoC's supply chain and wins the bid |
| UC-05 Store people counting | Retail analytics vendor | WL-01 | Customers enter and queue | Counts from on-camera boxes, no video to the cloud |
| UC-06 Custom model deployment | Camera maker's AI engineer | WL-03 | A new detector is trained | The ONNX model compiles and runs at the published rate |
| UC-07 Pilot bring-up | Bring-up engineer | WL-14 | Pilot silicon arrives | Output matches the golden model bit for bit |

Every Must need of the MRD (MR-001 to MR-006, MR-008 to MR-011, MR-015) appears in at least one use case.

## 3. Non-goals

- 4K, multi-sensor, fisheye and 4K60 operation (IDEA-04, IDEA-06) [S1].
- Video decode, display output and HDMI.
- Model training on the camera.
- Automotive use and functional-safety certification (the automotive profile is off).
- Production power, speed or reliability from the pilot tile; the pilot proves the NPU slice only.
- Face recognition and licence-plate reading as targets (they may run on the NPU later).

## 4. Product requirements

| ID | Requirement | Source | Priority | Acceptance criterion |
| --- | --- | --- | --- | --- |
| PR-001 | The product shall detect people and vehicles at least 20 [S4] frames/s on WL-01 on its NPU. | MR-001 | Must | >= 20 [S4] frames/s on WL-01, NPU inference only |
| PR-002 | The product shall keep quantised detection accuracy at least 97% [S4] of the FP32 reference on WL-02 and WL-04. | MR-002 | Must | mAP >= 97% [S4] of FP32 on WL-02 and on WL-04 |
| PR-003 | The product shall record 2688 x 1520 video at 30 [S4] frames/s in H.265 Main profile on WL-10. | MR-003 | Must | >= 30 [S4] encoded frames/s on WL-10 with no dropped frame over 60 s |
| PR-004 | The product shall also encode the WL-10 stream in H.264 High profile. | MR-003 | Should | >= 30 [S4] encoded frames/s on WL-10 in H.264 |
| PR-005 | The product shall deliver the WL-11 sub-stream and JPEG snapshots concurrently with the WL-10 main stream. | MR-004 | Must | pass: WL-10 and WL-11 run together with no dropped frame over 60 s |
| PR-006 | The product shall process one 4MP sensor with two-exposure HDR and 3D noise reduction at the WL-09 pixel rate. | MR-005 | Must | ISP input >= 245 [S4] MPixel/s on WL-09 |
| PR-007 | The product shall run the WL-12 camera pipeline within 1.0 [S4] W typical SoC power, in-package DRAM included. | MR-006 | Must | <= 1.0 [S4] W at 25 °C on WL-12 |
| PR-008 | The product shall hold its DRAM in the package, so the camera board carries no DRAM chip. | MR-007 | Should | pass: reference board runs WL-12 with no DRAM device on the board |
| PR-009 | The product shall have a production unit cost that supports a blended ASP of USD 9.24 [S2] at the planned margin. | MR-008 | Must | unit cost <= USD 4.50 [S2] at production volume, by cost analysis |
| PR-010 | The product shall boot only firmware signed with the camera maker's key. | MR-009 | Must | pass: unsigned and modified images are rejected at every boot stage |
| PR-011 | The product shall provide hardware crypto, a hardware random number source and protected key storage for the camera's own security functions. | MR-009 | Must | pass: AES, SHA-256, TRNG and OTP key storage demonstrated from the secure world |
| PR-012 | The product shall accept only firmware updates that are signed and not older than the installed version. | MR-009 | Must | pass: rollback to an older signed image is rejected |
| PR-013 | The product shall be designed, fabricated, assembled and tested without equipment, IP or services from entities covered by FAR 52.204-25 [S5]. | MR-010 | Must | pass: supplier declarations cover every die, IP block, package and test step |
| PR-014 | The product's NPU toolchain shall compile ONNX exports of the WL-01, WL-03, WL-05 and WL-07 models without hand-written kernels. | MR-011 | Must | pass: all four models compile and run within their WL targets |
| PR-015 | The product's SDK shall publish frame rate, accuracy and power for the WL-01, WL-03 and WL-05 models at launch. | MR-021 | Should | pass: model-zoo table released with the SDK |
| PR-016 | The product shall wake from standby and store the first encoded frame within 500 [S4] ms on WL-13. | MR-012 | Should | <= 500 [S4] ms from the wake edge on WL-13 |
| PR-017 | The product shall run the WL-07 person pre-filter within 2 [S4] ms per inference at the WL-08 accuracy. | MR-013 | Could | <= 2 [S4] ms on WL-07 and >= 80% [S4] top-1 on WL-08 |
| PR-018 | The product shall support the H.265 streaming, metadata streaming and two-way audio features of ONVIF Profile T [S6] in its reference software. | MR-014 | Should | pass: reference camera streams H.265, detection metadata and two-way audio |
| PR-019 | The product shall connect to wired Ethernet and to a Wi-Fi module over SDIO or USB. | MR-015 | Must | pass: RTSP stream of WL-10 over Ethernet and over an SDIO Wi-Fi module |
| PR-020 | The product shall capture a microphone and drive a speaker for two-way audio. | MR-016 | Should | pass: duplex audio at 16 [A1] kHz on the reference board |
| PR-021 | The product shall operate from -20 to +85 °C [S7] ambient in its consumer bin and from -40 to +85 °C [A2] in its industrial bin. | MR-017 | Should | pass: WL-12 runs at both ends of each bin's range |
| PR-022 | The product shall hand detection boxes to software for counting and tracking at the WL-01 rate. | MR-018 | Could | pass: boxes available to the CPU for every WL-01 frame |
| PR-023 | The product shall classify images at least 25 [S4] frames/s on WL-05 at the WL-06 accuracy. | MR-019 | Could | >= 25 [S4] frames/s on WL-05 and >= 99% [S4] of FP32 on WL-06 |
| PR-024 | A pilot tile of the NPU slice shall run WL-14 on IHP SG13G2 silicon, bit-exact with the golden model. | MR-020 | Should | pass: every output byte of WL-14 matches the golden model |
| PR-025 | The product shall boot from SPI flash and record to an SD card. | MR-003, MR-015 | Should | pass: boot from SPI NOR and SPI NAND; WL-10 recorded to an SD card for 60 s |

## 5. Release criteria

- **Pilot (G8 tapeout readiness, G10 validated samples):** the WL-14 slice is DRC and LVS clean and submitted to TTIHP27a by 2027-03-01 (ADR-0001) [S3]; at bring-up every output byte matches the golden model (PR-024).
- **Production (deferred commercial track, G8 to G12):** PR-001 to PR-007 measured on the reference camera board; PR-010 to PR-013 shown by test and supplier declarations; PR-014 shown with the released SDK; qualification at both temperature bins (PR-021) before G11.

## 6. Requirement quality review

- All 25 [A3] rows checked against the nine characteristics (necessary, appropriate, unambiguous, complete, singular, feasible, verifiable, correct, conforming): each has one `shall`, an `MR-` source and a measurable or pass criterion; workload conditions live in `WL-` IDs.
- MVP-scaled rows: PR-001 (1.0 TOPS class instead of 3 to 7 TOPS), PR-003 and PR-006 (one 4MP sensor instead of 4K and three sensors), PR-005 (two streams instead of eight) [S1].
- Design choices kept out: no MAC count, ISP vendor or bus width here; S3 SRS and S4 decide them. The exception is the in-package DRAM (PR-008), which the market imposes (MR-007).
- Feasibility notes: PR-007 rests on a bottom-up power budget (RISK-014); PR-009 on a cost estimate, not quotes (RISK-009); PR-016 on standby with the DRAM in self-refresh.

## 7. Open issues

| Issue | Owner | Due | Risk |
| --- | --- | --- | --- |
| Confirm the 1.0 W pipeline power and 20 frames/s with the S4 performance and power model | chief-architect | G3 | RISK-014 |
| Confirm DRAM bandwidth headroom for HDR, 3DNR, H.265 and the NPU | chief-architect | G3 | RISK-010 |
| Size the SDK and compiler team for PR-014 and PR-015 | product-manager | G3 | RISK-012 |
| Collect supplier declarations for PR-013 before IP and foundry selection | program-manager | G3 | RISK-009 |

## Sources

- [S1] Project file `docs/product-research/concept/mrd.md`, version 1.0 (frozen at G1): MR-001 to MR-021, MVP scope, IDEA-01 and IDEA-02.
- [S2] Project file `docs/product-research/concept/nre-cost-model.md`, version 1.0: production on 22 nm; blended ASP USD 9.24; unit cost USD 4.50; pilot on TTIHP27a in a 4x4-tile project.
- [S3] Tiny Tapeout, shuttle runs page and customer FAQ, read 2026-12-14: TTIHP27a closes 2027-03-08; IHP chips are loaned and cannot be sold. https://www.tinytapeout.com/runs and https://docs.google.com/document/d/12KPutDPBst7FF0ncB1qyxErDYeATmXoQLGjRq38dfjU/mobilebasic
- [S4] Project file `docs/product-research/concept/workload-catalogue.md`, version 1.0: WL-01 at least 20 frames/s; WL-02 and WL-04 at least 97% of FP32; WL-05 at least 25 frames/s; WL-06 at least 99% of FP32; WL-07 at most 2 ms; WL-08 at least 80% top-1; WL-09 at least 245 MPixel/s; WL-10 2688 x 1520 at 30 frames/s; WL-12 at most 1.0 W; WL-13 at most 500 ms.
- [S5] Acquisition.gov, FAR 52.204-25 (Nov 2021), read 2026-12-14: covered telecommunications and video surveillance equipment and services; Section 889 of the FY2019 NDAA. https://www.acquisition.gov/far/52.204-25
- [S6] ONVIF, Profile T page, read 2026-12-14: H.264 and H.265 streaming, metadata streaming, bidirectional audio. https://www.onvif.org/profiles/profile-t/
- [S7] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12, read 2026-12-14: ambient operating range -20 to 85 °C, the consumer reference kept by the MVP. https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf

## Assumptions

- [A1] Two-way audio at a 16 kHz sample rate, the common wideband voice rate for doorbells and intercoms; requirements-engineer choice.
- [A2] Industrial bin from -40 °C, the lower bound of industrial-grade parts such as the TI AM62A (-40 to 125 °C, competitors.md), capped at +85 °C to keep the consumer package; product-manager choice for IDEA-02.
- [A3] Count of the rows in the PRD table of section 4 at this version.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 25 product requirements from the frozen MRD, release criteria, quality review |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G2 (auto) |
