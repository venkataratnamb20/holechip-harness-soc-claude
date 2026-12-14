# Competitors: AVS-1 automotive front-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-COMPETITORS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: adas-vision-soc · Segment: light-vehicle front-camera ADAS SoC (entry L2 and single-camera L2+), sold to Tier-1s (MRD) · As of: 2026-12-14

## Method

- One row per product (one silicon SKU) that sells into front-camera ADAS now or within the program's horizon. Vision SoCs are whole chips, so Peak TOPS is the CNN engine's dense INT8 figure where the vendor states one; CPU, ISP and safety data go in the tables after the Competitor table.
- Numbers are copied as the source states them. Unknown values are `n/a`, never guessed. Power carries its basis (`typ`, `max`, `TDP`, `board`); "camera" marks a vendor figure for a whole smart-camera use case.
- A derived value carries an `[A#]` tag that names the formula.
- Confidence: `High` = vendor datasheet that states conditions, or an audited benchmark; `Medium` = vendor product page, brief or press release without full conditions; `Low` = third-party report, a conflict between sources, or a key cell missing so the row cannot be compared. A row takes the lowest level of its key cells (Peak TOPS, Precision, Power, Memory).
- Research budget: primary vendor pages were fetched for every row in this run; no datasheet PDF with electrical tables was readable for any product, so no row is High.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-mobileye-eyeq6-lite | Mobileye | EyeQ6 Lite | ADAS front camera SoC | 7 nm | 5 | INT8 (vendor: "5 DL TOPS (int8)") | n/a | n/a | n/a | One 8 MP front camera, 120-degree field of view | Mobileye perception software delivered with the chip | [S1], [S2] | Medium |
| COMP-mobileye-eyeq6-high | Mobileye | EyeQ6 High | Premium ADAS, partial or full surround | 7 nm | 34 | INT8 (vendor: "34 DL TOPS (int8)") | n/a | n/a | n/a | n/a | Mobileye perception software | [S1] | Low |
| COMP-texas-instruments-tda4vm | Texas Instruments | TDA4VM | ADAS front camera and domain SoC | 16 nm FinFET | 8 | INT8 (MMA, 8b at 1.0 GHz) | n/a | n/a | 8 MB on-chip L3 RAM; LPDDR4 up to 4266 MT/s, 32-bit, inline ECC, 17.1 GB/s [A1] | Two 4-lane CSI-2 RX at 2.5 Gbps per lane; PCIe Gen3; Ethernet switch; 16 CAN-FD; 827-pin 24 x 24 mm FCBGA | TI Processor SDK Edge AI; model zoo in ONNX and TFLite formats | [S3], [S4] | Medium |
| COMP-texas-instruments-tda4vl | Texas Instruments | TDA4VL | Entry ADAS camera SoC | 16 nm FinFET | 4 | INT8 (description "4 TOPS of AI"; feature list "up to 8TOPS (8b)") | n/a | n/a | Up to 4 MB L3 (TDA4VE family); LPDDR4 up to 4266 MT/s, one 32-bit EMIF, up to 17 GB/s | Two 4-lane CSI-2 RX; 770-pin 23 x 23 mm FCBGA | TI Processor SDK Edge AI | [S5], [S6] | Low |
| COMP-ambarella-cv2fs | Ambarella | CV2FS | ADAS front and multi-camera SoC | 10 nm | n/a | not stated (CVflow CNN engine) | n/a | n/a | LPDDR4x/LPDDR4 up to 1.8 GHz, 32-bit plus 16-bit ECC, up to 4 GB | Three MIPI CSI-2 RX; two CSI-2/DSI out; ISP up to 480 MPixel/s; 14 x 14 mm FC TFBGA | n/a | [S7] | Medium |
| COMP-ambarella-cv22fs | Ambarella | CV22FS | ADAS front and multi-camera SoC | 10 nm | n/a | not stated (CVflow CNN engine) | n/a | n/a | 1 MB safety-core SRAM; LPDDR4x/LPDDR4 32-bit plus 16-bit ECC, up to 4 GB | Three MIPI CSI-2 RX; ISP up to 480 MPixel/s; 14 x 14 mm FC TFBGA | n/a | [S8] | Medium |
| COMP-ambarella-cv3-ad685 | Ambarella | CV3-AD685 | L2+ to L4 AI domain controller | 5 nm (Samsung) | n/a | not stated (vendor: 20x the CV2 generation) | n/a | n/a | n/a | n/a | n/a | [S9] | Low |
| COMP-renesas-r-car-v3m | Renesas | R-Car V3M | NCAP front smart camera SoC | n/a | n/a | not stated (IMP-X5 engine) | n/a | n/a | DDR3L-1600, 32-bit, one channel | One 4-lane MIPI CSI-2 and two digital camera inputs; 419-pin 19 x 19 mm FCBGA | n/a | [S10] | Medium |
| COMP-renesas-r-car-v4m | Renesas | R-Car V4M | Entry ADAS: front smart camera, surround view, parking | 7 nm | 17 | not stated | 5 camera (8 MP smart camera) | 9 | n/a | n/a | n/a | [S11] | Medium |
| COMP-horizon-robotics-journey-3 | Horizon Robotics | Journey 3 | Front-view and multi-modal perception, L2+ | n/a | 5 | not stated | 2.5 typ | 2.0 [A2] | n/a | Up to 6 HD cameras, single 4K stream | n/a | [S12] | Medium |
| COMP-horizon-robotics-journey-2 | Horizon Robotics | Journey 2 | Front-view perception, L2 ADAS | n/a | n/a | not stated | 2 typ | n/a | n/a | 2 HD cameras | n/a | [S12] | Low |

## Safety, qualification and CPU

| ID | ISO 26262 | AEC-Q100 and temperature | CPU and safety cores | Source |
| --- | --- | --- | --- | --- |
| COMP-mobileye-eyeq6-lite | ASIL-B | n/a on the pages read | Two CPU cores and five accelerators | [S2] |
| COMP-mobileye-eyeq6-high | n/a on the page read | n/a | n/a | [S1] |
| COMP-texas-instruments-tda4vm | Certified up to ASIL D (MCU domain) and ASIL B (main domain) by TÜV SÜD on select part numbers | AEC-Q100 qualified (Q1 parts); -40 °C to 125 °C operating | Two Cortex-A72 up to 2.0 GHz; six Cortex-R5F up to 1.0 GHz; C7x and two C66x DSPs; GPU | [S3] |
| COMP-texas-instruments-tda4vl | ASIL B main domain, ASIL D MCU domain, on select part numbers | Automotive rating; -40 °C to 125 °C operating | Two Cortex-A72 (1200 MHz in the product table); Cortex-R5F | [S5] |
| COMP-ambarella-cv2fs | ISO 26262 compliant, ASIL C | AEC-Q100 Grade 2; -40 °C to +125 °C junction | Four Cortex-A53 up to 1 GHz; Cortex-R52 dual-core lockstep at 456 MHz | [S7] |
| COMP-ambarella-cv22fs | ISO 26262 compliant, ASIL C; ECC-protected memories and a central error handling unit | AEC-Q100 Grade 2; -40 °C to +125 °C junction | Four Cortex-A53 up to 1 GHz; Cortex-R52 dual-core lockstep at 456 MHz | [S8] |
| COMP-ambarella-cv3-ad685 | ASIL-B chip with an ASIL-D safety island | n/a | 12 Cortex-A78AE; three dual-core lockstep Cortex-R52 pairs | [S9] |
| COMP-renesas-r-car-v3m | Certified ASIL B | n/a on the page read | Two Cortex-A53 at 800 MHz; dual-lockstep Cortex-R7 at 800 MHz | [S10] |
| COMP-renesas-r-car-v4m | ASIL D real-time operation without external MCUs | n/a | Up to four Cortex-A76; up to three lockstep Cortex-R52 | [S11] |
| COMP-horizon-robotics-journey-3 | n/a on the page read | AEC-Q100 Grade 2 | n/a | [S12] |
| COMP-horizon-robotics-journey-2 | n/a on the page read | AEC-Q100 Grade 2 | n/a | [S12] |

## Gaps and conflicts

- **COMP-texas-instruments-tda4vl:** the product page's description says "4 TOPS of AI" while its feature list says "up to 8TOPS (8b) at 1.0GHz" [S5]; the companion TDA4VE page calls the TDA4VL the lower-performance option with 4 TOPS [S6]. Peak TOPS is recorded as 4 from the two statements that agree, and the row is Low until a datasheet resolves it.
- **COMP-mobileye-eyeq6-lite:** no power figure; the vendor says only "similar levels of power consumption" to the EyeQ4M at 4.5 times its compute [S2]. Memory and interfaces are not published.
- **COMP-ambarella-cv2fs, cv22fs:** the briefs give no TOPS figure for the CVflow engine and no power [S7][S8]; Peak TOPS stays `n/a`.
- **COMP-renesas-r-car-v4m:** "up to 17 TOPS" carries no precision, and the 5 W figure is for "a typical full-feature smart camera with an 8-megapixel sensor", a use-case figure, not chip TDP [S11]. The vendor states 9 TOPS/W directly; 17 ÷ 5 = 3.4 would mix a peak with a camera-use power, so the vendor figure is kept.
- **COMP-renesas-r-car-v3m:** no TOPS, power or process on the product page [S10]; the datasheet linked there was not fetched.
- **COMP-horizon-robotics-journey-3, journey-2:** precision not stated; Journey 2's TOPS cell is blank on the vendor page [S12]; no ASIL listed for either.
- **COMP-mobileye-eyeq6-high, COMP-ambarella-cv3-ad685:** premium surround and domain-controller parts, kept for the landscape only; they are outside the single-front-camera segment and are not scored.
- **Product names:** the TI rows name the TDA4VM and TDA4VL families; the automotive-qualified part numbers end in Q1 (TDA4VM-Q1, TDA4VL-Q1) [S3][S5].
- **Lint warnings kept:** the R-Car V4M TOPS/W differs from Peak ÷ Power for the reason above; [S1], [S10] and [S12] are undated vendor pages, accessed on 2026-12-14 and describing products in production then.
- **Dropped:** NVIDIA DRIVE platforms (central domain controllers, outside the front-camera segment; NVIDIA and GateOverflow were the only MLPerf Automotive v0.5 submitters [S13]); NXP S32V and Toshiba Visconti (not re-checked in this run, older vision processors).
- **Staleness:** the Ambarella briefs are dated November 2022 [S7][S8] and the R-Car V3M page is undated [S10]; both families are still listed as active, but their data are older than 18 months, so neither row can rise above Medium.

## Sources

- [S1] Mobileye, "EyeQ chip" technology page, undated, accessed 2026-12-14: EyeQ 6 High 34 DL TOPS (int8), 7 nm; EyeQ 6 Lite 5 DL TOPS (int8), 7 nm, ADAS front camera. https://www.mobileye.com/technology/eyeq-chip/
- [S2] Mobileye, "Mobileye EyeQ6 Lite Launches to Speed ADAS Upgrades Worldwide", 2024-04-17, accessed 2026-12-14: two CPU cores and five accelerators; 4.5x EyeQ4M compute at similar power; 8 MP camera with a 120-degree field of view; ASIL-B; hardware and software delivered to customers. https://www.mobileye.com/news/mobileye-eyeq6-lite-launches-to-speed-adas-upgrades-worldwide/
- [S3] Texas Instruments, TDA4VM-Q1 product page, undated, accessed 2026-12-14 (stored copy of 2026-12-09). https://www.ti.com/product/TDA4VM-Q1
- [S4] Texas Instruments, Processor SDK Linux for Edge AI 08.05.00 (TDA4VM) performance page, © 2021–2022, accessed 2026-12-14: model names with ONR- (ONNX Runtime) and TFL- (TFLite) prefixes. https://software-dl.ti.com/jacinto7/esd/processor-sdk-linux-sk-tda4vm/08_05_00/exports/docs/datasheet.html
- [S5] Texas Instruments, TDA4VL-Q1 product page, undated, accessed 2026-12-14 (stored copy of 2026-11-27). https://www.ti.com/product/TDA4VL-Q1
- [S6] Texas Instruments, TDA4VE-Q1 product page, undated, accessed 2026-12-14 (stored copy of 2026-12-11): TDA4VL is the lower-performance option with 4 TOPS and a single LPDDR4 interface; TDA4VE has up to 4 MB L3 RAM and 17 GB/s per EMIF. https://www.ti.com/product/TDA4VE-Q1
- [S7] Ambarella, "CV2FS product brief", November 2022, accessed 2026-12-14. https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf
- [S8] Ambarella, "CV22FS product brief", November 2022, accessed 2026-12-14. https://www.ambarella.com/wp-content/uploads/AMBARELLA_CV22FS_Product_Brief.pdf
- [S9] EEJournal (reprint of Ambarella's announcement), "Ambarella Expands CV3 Family of Automotive AI Domain Controllers with New CV3-AD685", 2023-01-05, accessed 2026-12-14. https://www.eejournal.com/industry_news/ambarella-expands-cv3-family-of-automotive-ai-domain-controllers-with-new-cv3-ad685/
- [S10] Renesas, R-Car V3M product page, undated, accessed 2026-12-14. https://www.renesas.com/en/products/r-car-v3m
- [S11] Renesas, "Renesas Leads ADAS Innovation with Power-Efficient 4th-Generation R-Car Automotive SoCs", 2024-09-24, accessed 2026-12-14. https://www.renesas.com/en/about/newsroom/renesas-leads-adas-innovation-power-efficient-4th-generation-r-car-automotive-socs
- [S12] Horizon Robotics, "Horizon Journey" solutions page, undated, accessed 2026-12-14. https://en.horizon.auto/en/solutions/horizon-journey
- [S13] AVCC and MLCommons, "AVCC and MLCommons Release New MLPerf Automotive v0.5 Benchmark Results", 2025-08-27, accessed 2026-12-14: submitters GateOverflow and Nvidia. https://markets.financialcontent.com/observernewsonline/article/gnwcq-2025-8-27-avcc-and-mlcommons-release-new-mlperf-automotive-v05-benchmark-results

## Assumptions

- [A1] Bandwidth derived as 32-bit bus ÷ 8 × 4266 MT/s ÷ 1000 = 17.1 GB/s for COMP-texas-instruments-tda4vm [S3]; TI states 17 GB/s per EMIF for the TDA4VE family [S6].
- [A2] TOPS/W derived as Peak TOPS ÷ typical power from the same row: 5 ÷ 2.5 = 2.0 for COMP-horizon-robotics-journey-3 [S12]; peak compute and typical power are not measured together, so the value is optimistic.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: 11 products from 5 vendors, safety and qualification table, gaps and conflicts |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
