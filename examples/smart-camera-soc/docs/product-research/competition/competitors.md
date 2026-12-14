# Competitors: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-COMPETITORS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: smart-camera-soc · Segment: consumer cameras and video doorbells, entry professional IP cameras, retail analytics cameras (MRD) · As of: 2026-12-14

## Method

- One row per silicon SKU sold to camera makers for single-sensor AI cameras, doorbells and retail cameras, from vendor product briefs, datasheets, press releases and, where no vendor document was readable, third-party reports (Low).
- The product is a camera SoC, not a discrete NPU: Peak TOPS is the NPU figure the vendor states, and the Memory and Interfaces columns carry the camera-relevant facts (DRAM type and whether it sits in the package; sensor, network and host interfaces). ISP and encode capability, which this table has no column for, is listed under `## Camera pipeline facts` with the same sources.
- Numbers are copied as the source states them. Unknown values are `n/a`. Power (W) carries its basis: `typ`, `max` (a "less than" claim is written as `max`) or `board`.
- Confidence: `High` = datasheet that states the conditions of the key cells; `Medium` = vendor brief, page or press release without full conditions, or a datasheet that omits the conditions of a key number; `Low` = third-party report, back-calculation or sparse or unconditioned TOPS.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-ambarella-cv25s | Ambarella | CV25S | Mainstream AI IP camera and doorbell SoC | 10 nm | n/a | n/a (CVflow CNN engine, no TOPS stated) | n/a | n/a | External LPDDR4/LPDDR4x/DDR4, 32-bit, up to 1.6 GHz | Sub-LVDS, MIPI CSI-2, SLVS, HiSPi and parallel sensor input (up to three sensors); 10/100/1000 Ethernet RGMII; USB 2.0; three SD/SDIO; HDMI 2.0; FC TFBGA 361, 13 x 13 mm | CVflow CNN toolkit; SDK shared with CV22 and CV2 | [S1], [S2], [S3] | Medium |
| COMP-ambarella-cv72s | Ambarella | CV72S | Mainstream professional AI security camera SoC | 5 nm | n/a | n/a (CVflow 3.0; vendor quotes 6x the AI performance of its predecessor) | 3 max | n/a | External LPDDR4x, LPDDR5 or LPDDR5x, 32-bit | Up to four 5MP sensors (multi-imager AI); radar fusion | CVflow CNN toolkit | [S3], [S4] | Medium |
| COMP-rockchip-rv1106g2 | Rockchip | RV1106G2 | Low-cost AI IP camera and doorbell SoC | n/a | 0.5 | not stated for the peak; INT4, INT8 and INT16 supported | n/a | n/a | 1 Gb DDR3L in the package, 16-bit; 256 KB on-chip shared memory | Two 2-lane MIPI CSI D-PHY at 1.5 Gbps per lane (one 4-lane link); 10/100 Ethernet with embedded PHY (RMII); USB 2.0; SDIO 3.0; QFN128, 12.3 x 12.3 mm | RKNN toolkit; RKNN model zoo lists RV1106 support for MobileNet, YOLOv5, YOLOv10 and YOLO11 | [S5], [S6] | Medium |
| COMP-rockchip-rv1106g3 | Rockchip | RV1106G3 | Low-cost AI IP camera and doorbell SoC | n/a | 1.0 | not stated for the peak; INT4, INT8 and INT16 supported | n/a | n/a | 2 Gb DDR3L in the package, 16-bit; 256 KB on-chip shared memory | Same as RV1106G2; QFN128, 12.3 x 12.3 mm | RKNN toolkit; RKNN model zoo | [S5], [S6], [S7] | Medium |
| COMP-rockchip-rv1126b | Rockchip | RV1126B | Mid-range AI camera SoC | n/a | n/a | INT8 (vendor quotes 3.0 TOPS with sparsity, dense figure not stated); INT4, INT16, FP16 supported | n/a | n/a | External DDR3/DDR3L/DDR4/LPDDR3/LPDDR4/LPDDR4X, 32-bit, up to 4 GB | Two 4-lane MIPI CSI D-PHY at 2.5 Gbps per lane; GbE (RGMII, RMII or embedded 10/100 PHY); USB 3.0 DRD and USB 2.0 host; SDIO 3.0; FCCSP 491, 14 x 14 mm | RKNN toolkit; RKNN model zoo with published RV1126B frames/s | [S6], [S8] | Medium |
| COMP-texas-instruments-am62a3 | Texas Instruments | AM62A3 | General-purpose 1-TOPS vision processor (doorbells, retail, surveillance) | 16 nm FinFET | 1 | INT8 (8-bit) | 2 typ | 0.5 [A1] | External LPDDR4, 32-bit with inline ECC, up to 3733 MT/s | One 4-lane CSI-2 receiver at up to 2.5 Gbps per lane; 3-port Ethernet switch (2 external, RGMII or RMII); two USB 2.0; FCBGA or FCCSP 484, 18 x 18 mm | n/a | [S9], [S10], [S11] | Medium |
| COMP-allwinner-v861 | Allwinner | V861 | Low-cost AI camera SiP (IP cameras, doorbells, always-on video) | n/a | 1 | INT8 | n/a | n/a | 128 MB DDR3/DDR3L in the package | 4-lane or 2 x 2-lane or 3 x 1-lane MIPI CSI (up to three cameras); 10/100 Ethernet RMII without PHY; USB 2.0 DRD; SDIO 2.0/3.0; 88-pin, 9 x 9 mm | n/a | [S12] | Low |
| COMP-amlogic-c305x | Amlogic | C305X | AI IP camera SoC | 11 nm | 2 | n/a | n/a | n/a | External 32-bit DDR3(L)/DDR4/LPDDR4 | 4-lane or 2-lane MIPI CSI | n/a | [S13] | Low |
| COMP-hailo-15l | Hailo | Hailo-15L | AI vision processor for mass-market cameras | n/a | 7 | n/a | 3 max | 2.3 [A2] | External DRAM, as low as 1 GB | n/a | Yocto Linux on the application processor; Hailo Dataflow Compiler and model zoo with Hailo-15L results | [S14], [S15] | Medium |

## Camera pipeline facts

| Product | CPU | ISP | Video encode | Package and temperature | Source |
| --- | --- | --- | --- | --- | --- |
| COMP-ambarella-cv25s | Quad Cortex-A53 up to 1 GHz | Up to 504 MPixel/s input; line-interleaved HDR, WDR, 3D MCTF, dewarp, EIS | H.265 and H.264 up to 4KP30+, up to eight streams, MJPEG | FC TFBGA 361, 13 x 13 mm; -25 to +85 °C | [S1] |
| COMP-ambarella-cv72s | Dual Cortex-A76 at 1.6 GHz | AI-enhanced ISP for low-light colour and HDR | AVC and HEVC up to 4KP60 | n/a | [S4] |
| COMP-rockchip-rv1106g2 | Single Cortex-A7 | 5M (3072 x 1728) @30, two-frame HDR, 3DNR | H.265 and H.264 up to 5MP@30 | QFN128; -20 to 85 °C | [S5] |
| COMP-rockchip-rv1106g3 | Single Cortex-A7 | 8M (3840 x 2160) @15, two-frame HDR, 3DNR | H.265 and H.264 up to 8MP@15 | QFN128; -20 to 85 °C | [S5] |
| COMP-rockchip-rv1126b | Quad Cortex-A53 | 12M @30, two-frame HDR; AI-ISP up to 8M @30 | H.265 and H.264 up to 12M@30, up to 200 Mbps | FCCSP 491; ambient range not yet stated | [S8] |
| COMP-texas-instruments-am62a3 | Up to quad Cortex-A53 at 1.4 GHz, two Cortex-R5F | 315 MPixel/s, up to 5MP at 60 fps, WDR | H.265 and H.264 up to 4K | 18 x 18 mm; -40 to 125 °C | [S9] |
| COMP-allwinner-v861 | Dual RISC-V C907 up to 1.4 GHz plus an E907 | n/a | H.264 and H.265 up to 4K at 25 fps | 88-pin, 9 x 9 mm | [S12] |
| COMP-amlogic-c305x | Dual Cortex-A35 | 5M @30, HDR, WDR, 3DNR | H.264 and H.265 at 1080p30 | n/a | [S13] |
| COMP-hailo-15l | n/a | 4K30 | n/a | n/a | [S14] |

## Gaps and conflicts

- **No whole-pipeline power on the low-cost parts.** Rockchip's RV1106 datasheet gives supply ranges and thermal resistance but no SoC power [S5]; the RV1126B datasheet shows none in the text read [S8]; Allwinner and Amlogic figures come from third-party reports that give none [S12][S13]. Power is known only as upper bounds: AM62A under 2 W for one to two cameras and 2 W typical under full load [S10][S11], CV72S and Hailo-15L under 3 W [S4][S14].
- **COMP-texas-instruments-am62a3, TOPS conflict.** The product page title says 1 TOPS but its body says the MMA reaches up to 2 TOPS (8-bit) at 1.0 GHz, which matches the AM62A7; the press release calls the AM62A3 a 1-TOPS processor [S9][S10]. The row keeps 1 TOPS. The 2 W typical figure is stated for the AM62A family under full load, not for the AM62A3 alone [S11]. Software is `n/a` because no TI toolchain page was read in this run.
- **COMP-rockchip-rv1126b.** The datasheet footnotes its 3.0 TOPS INT8 figure with "sparsity" [S8], so Peak TOPS is `n/a` and the row is at most Medium; the ambient operating range is not yet specified in Rev 1.1 [S8].
- **COMP-rockchip-rv1106g2 and G3.** The datasheet gives no precision for the peak TOPS figure and no CPU clock [S5]; the process node is not stated [S5]. The single-unit distributor price of the RV1106G3 is USD 19.534 [S7], a retail price, not a volume price.
- **Ambarella.** Ambarella publishes no TOPS or power figure for CV25S [S1][S3]; the CV72S power is a "less than 3W" claim without a workload [S4].
- **COMP-allwinner-v861 and COMP-amlogic-c305x** rest on CNX Software reports: the V861 datasheet is not public and Allwinner's product page loads slowly [S12]; the Amlogic product page could not be fetched in this run [S13]. Both rows are Low.
- **COMP-hailo-15l.** The product page gives 7 TOPS, 4K30 and under 3 W but no precision, CPU, encoder or interfaces [S14]; the model zoo supplies benchmark numbers [S15].
- **Left out:** HiSilicon camera SoCs (Huawei is a covered entity under Section 889, so they cannot serve the IDEA-02 segment) [S16]; SigmaStar and Ingenic camera SoCs (no primary document could be read in this run; the Ingenic T41 brief failed to load); Rockchip RV1126 (superseded by RV1126B in the same product line; its benchmark numbers appear in benchmarks.md as context only); Ambarella CV28M, CV22S, CV52S and CV75S (same family as the two Ambarella rows, no TOPS or power figures stated) [S3].
- **Precision missing.** COMP-amlogic-c305x and COMP-hailo-15l state a peak TOPS figure without its precision [S13][S14], so their peaks are not comparable with the INT8 peaks of other rows; `competitors.py lint` warns on both, and neither row is High.
- **Undated pages.** [S3], [S6], [S7], [S9], [S14] and [S15] are live vendor or distributor pages without a publication date; they were read on the as-of date itself, so they cannot postdate it.
- **Research budget.** Primary sources were read for CV25S, CV72S, RV1106, RV1126B, AM62A3 and Hailo-15L; V861 and C305X were not fetched from the vendor.

## Sources

- [S1] Ambarella, "CV25S Product Brief", November 2022, https://www.ambarella.com/wp-content/uploads/Ambarella_CV25S_Product_Brief.pdf (accessed 2026-12-14)
- [S2] Ambarella, "Ambarella Introduces CV25 SoC with CVflow Computer Vision", press release, 2019-01-07, https://investor.ambarella.com/node/10966/pdf (accessed 2026-12-14)
- [S3] Ambarella, security products page, undated, https://www.ambarella.com/products/security/ (accessed 2026-12-14)
- [S4] Ambarella, CV72S launch press release, 2023-03-21, https://investor.ambarella.com/node/14776 (accessed 2026-12-14)
- [S5] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12, https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf (accessed 2026-12-14)
- [S6] Rockchip, RKNN Model Zoo repository README, version 2.5.0, undated, https://github.com/airockchip/rknn_model_zoo (accessed 2026-12-14)
- [S7] LCSC, RV1106G3 product listing C5328706, undated, https://www.lcsc.com/product-detail/C5328706.html (accessed 2026-12-14)
- [S8] Rockchip, "RV1126B Datasheet", Rev 1.1, 2025-04-28, https://armdesigner.com/download/Rockchip_RV1126B_Datasheet_V1.1-20250428.pdf (accessed 2026-12-14)
- [S9] Texas Instruments, AM62A3 product page (datasheet SPRSP77F, Rev. F), undated, https://www.ti.com/product/AM62A3 (accessed 2026-12-14)
- [S10] Texas Instruments, "TI unlocks scalable edge AI performance in smart camera applications with new vision processor family", press release, 2023-03-15, https://www.ti.com/about-ti/newsroom/news-releases/2023/2023-03-15-ti-unlocks-scalable-edge-ai-performance-in-smart-camera-applications-with-new-vision-processor-family.html (accessed 2026-12-14)
- [S11] Texas Instruments, white paper SPRAD74, March 2023, https://www.ti.com/document-viewer/lit/html/SPRAD74 (accessed 2026-12-14)
- [S12] CNX Software, "Allwinner V861 dual-core 64-bit RISC-V AI Camera SiP features 128MB DDR3L, 4K H.265/H.264 video encoder", 2026-01-04, https://www.cnx-software.com/2026/01/04/allwinner-v861-dual-core-64-bit-risc-v-ai-camera-sip-features-128mb-ddr3l-4k-h-265-h-264-video-encoder/ (accessed 2026-12-14)
- [S13] CNX Software, "Amlogic C302X, C305X, and C308X Arm SoCs target Smart IP cameras", 2023-07-05, https://cnx-software.com/?p=116095 (accessed 2026-12-14)
- [S14] Hailo, Hailo-15L product page, undated, https://hailo.ai/products/ai-vision-processors/hailo-15-ai-vision-processor/ (accessed 2026-12-14)
- [S15] Hailo, Hailo Model Zoo, HAILO15L object detection table (compiled v5.5.0), undated, https://github.com/hailo-ai/hailo_model_zoo/blob/master/docs/public_models/HAILO15L/HAILO15L_object_detection.rst (accessed 2026-12-14)
- [S16] Acquisition.gov, FAR 52.204-25, Nov 2021, https://www.acquisition.gov/far/52.204-25 (accessed 2026-12-14)

## Assumptions

- [A1] TOPS/W derived as Peak TOPS ÷ Power from the same row: 1 ÷ 2 = 0.5. The 2 W typical figure is stated for the AM62A family under full load [S11], not measured together with the 1 TOPS peak, so treat it as indicative.
- [A2] TOPS/W derived as 7 TOPS ÷ the 3 W upper bound = 2.33, rounded to 2.3; precision not stated and power is a "less than" bound, so it is a lower bound on the vendor's claim and indicative only.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: nine camera SoCs from primary briefs, datasheets and press releases; camera pipeline facts; gaps |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G1 (auto) |
