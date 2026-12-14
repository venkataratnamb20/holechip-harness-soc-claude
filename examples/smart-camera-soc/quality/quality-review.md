# Quality review: smart-camera-soc

Reviewed on 2026-12-14 by the independent reviewer agent, which did not write the example or its quality bar. Read: `quality/quality-bar.toml`; every Markdown document under `docs/product-research/` (concept, competition and requirements; `traceability.md` was not scored); the four TOML model inputs, skimmed to check they agree with their documents; `docs/program/risk-register.md`; ADR-0001 to ADR-0005; `CLAUDE.md`; and `.npu/state.json` (G0 to G2 passed, stage S4). The example is judged as a declared MVP: a scaled-down 4MP single-sensor camera SoC on 22 nm, with an IHP SG13G2 Tiny Tapeout pilot of the NPU slice. Nineteen cited or checkable facts were fetched from their URLs (section 5). The internal checks are listed under the rubric.

## Parameter verdicts

| Category | Parameter | Our SPEC | Our value | Market range | Verdict | Reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | Application CPU | SPEC-015, SPEC-100 | One 64-bit RISC-V RV64GC core with MMU, runs Linux | 1x Arm Cortex-A7 to 4x Arm Cortex-A53 | in range | One Linux-capable 64-bit core matches the single-core RV1106 end of the range (ADR-0005), though no performance class such as CoreMark or pipeline type is stated. |
| Clock | CPU maximum frequency | SPEC-100 | 1.0 GHz or more at typical corner | 1.0 to 1.4 GHz | in range | 1.0 GHz equals the CV25S figure at the bottom of the range. |
| Compute | NPU INT8 throughput | SPEC-001, SPEC-002, SPEC-101 | 1.0 TOPS min, 1.024 TOPS typ, dense (1,024 INT8 MACs at 500 MHz) | 0.5 to 2 TOPS | in range | Matches the RV1106G3 1.0 TOPS, and 1,024 x 2 x 0.5 GHz = 1.024 TOPS holds. |
| Numerics | NPU data types | SPEC-020, SPEC-021 | INT8 weights and activations, INT16 activations per layer, 24-bit accumulators, no INT4 | INT8 to INT4, INT8, INT16 | in range | Meets the INT8 floor with a per-layer INT16 fallback; ADR-0004 gives the reason for dropping INT4. |
| Compute | ISP pixel rate | SPEC-007 | 245 MPixel/s input, two-exposure HDR with 3DNR and tone mapping on | 159 to 504 MPixel/s | in range | 2688 x 1520 x 30 x 2 = 245.1 MPixel/s counts both exposures, the CV25S "input" basis; the single-exposure figure (122.6) would sit below RV1106G2. |
| Compute | Maximum sensor resolution and frame rate | SPEC-008 | One sensor, 2688 x 1520 (4.09 MP) at 30 frames/s | 5 MP at 30 fps to 8 MP at 15 fps or 5 MP at 60 fps | scaled | 4.09 MP is below the 5 MP floor and even below RV1106G2, but SPEC-008 is marked MVP-scaled and the MRD MVP scope gives the bandwidth reason. |
| Compute | HDR and wide dynamic range | SPEC-007, SPEC-008 | Two-exposure line-interleaved HDR with tone mapping and 3DNR | WDR to multi-exposure HDR with local tone mapping | in range | Two-exposure HDR with tone mapping exceeds the WDR floor; no dynamic range in dB and no local tone mapping are specified. |
| Compute | Video encoder | SPEC-009, SPEC-010, SPEC-011, SPEC-012 | H.265 Main L5.0 and H.264 High at 2688 x 1520 at 30 frames/s, 640 x 360 sub-stream, 1 JPEG/s | H.264 and H.265, 5 MP at 30 fps to H.264 and H.265, 4Kp30+, up to eight streams | scaled | Below the 5 MP floor, but spec section 6 declares the scale (49% of the 4K pixels, a quarter of the streams) with the MRD reason; Level 5.0 is the right H.265 level for 4.09 MP. |
| Interfaces | Number of camera sensors | SPEC-008, SPEC-040 | 1 sensor | 1 to 3 sensors | in range | One sensor is the market floor and is declared in spec section 6. |
| Interfaces | MIPI CSI-2 lane rate (4 lanes) | SPEC-040 | CSI-2 on D-PHY v1.2, 4 lanes at up to 1.5 Gbit/s per lane | 1.5 to 2.5 Gbps per lane | in range | Matches the RV1106 datasheet and carries the 2.94 Gbit/s HDR stream inside the 6 Gbit/s link (srs.md section 5). |
| Memory | DRAM interface type and width | SPEC-030, SPEC-031 | 16-bit DDR3L in package, DDR3L-1866, 3,732 MB/s peak | 16-bit DDR3L to 32-bit LPDDR4 or LPDDR4x | in range | Same interface as RV1106G3; the 1866 MT/s speed bin is an assumption (SRS A2), not read from JEDEC. |
| Memory | DRAM capacity | SPEC-030 | 2 Gb DDR3L in package | 1 to 64 Gb | in range | 2 Gb equals RV1106G3, as its datasheet confirms. |
| Memory | On-chip SRAM and L2 cache | SPEC-033, SPEC-034, SPEC-035 | 1,024 KiB SRAM cap, 896 KiB allocated (512 KiB NPU, 128 KiB CPU L2, 32 KiB always-on) | 1 to 2.29 MB | in range | 1,024 KiB (1.05 MB) sits at the floor, though the 128 KiB CPU L2 is far below the CV25S 1 MB L2 behind that floor. |
| Interfaces | Ethernet | SPEC-041 | 10/100 Mbit/s MAC, RMII to an external PHY | 100 to 1000 Mbps | in range | 100 Mbit/s is the floor; dropping the PHY is declared MVP scaling (spec section 6, ADR-0005). |
| Interfaces | USB 2.0 ports | SPEC-043 | 1 USB 2.0 high-speed dual-role port | 1 to 2 ports | in range | One dual-role port matches RV1106 and CV25S. |
| Interfaces | Storage and boot interfaces | SPEC-044, SPEC-045 | SD 3.0 4-bit host; quad SPI NOR and SPI NAND boot | eMMC, SD and SPI flash to three SD controllers; boot from SPI NOR, SLC NAND, USB or eMMC | unjustified | eMMC is part of the market floor but is missing and never named in the MVP-scope interfaces row, and REQ-IF-006 justifies SPI boot by citing MR-015, which is a network need. |
| Interfaces | Audio | SPEC-046 | 1 I2S port, 2 PDM microphone channels, 8 to 48 kHz | I2S and PDM microphone input to integrated 24-bit audio codec | in range | Meets the I2S and PDM floor; dropping the analog codec is declared in the MRD MVP scope. |
| Compute | Real-time or control microcontroller | — | No SPEC row; only an always-on "controller" in the ppa-budget.md retention tree | one small MCU to 2x Arm Cortex-R5F at 800 MHz | missing | No SPEC or REQ row states a control or always-on core, though the wake, PMIC and sensor-start flows in power-states.md imply one. |
| Security | Secure boot and trusted execution | SPEC-120, SPEC-123, SPEC-124, SPEC-125 | ECDSA P-256 secure boot with key hash in 8 kbit OTP, anti-rollback, debug lock; no trusted execution environment | secure boot, TrustZone, OTP to secure boot with hardware root of trust, TrustZone TEE, HSM | unjustified | Secure boot and OTP meet the floor, but no row defines TrustZone-equivalent isolation (for example a RISC-V PMP-based secure world), which is not MVP-scalable and which PR-011 assumes. |
| Security | Crypto acceleration | SPEC-121, SPEC-122 | AES-128, AES-256 and SHA-256 in hardware; hardware TRNG | AES, SHA-2, TRNG to AES, SHA-2, RSA and ECC public-key accelerator, TRNG | in range | Meets the AES, SHA-2 and TRNG floor; with no PKA, ECDSA boot verification runs in software. |
| Process | Process node | SPEC-070 | 22 nm planar commercial (pilot SPEC-501: IHP SG13G2, 130 nm) | 10 to 16 nm | scaled | Outside 10 to 16 nm, but the MRD MVP scope declares the older node for mask and IP cost, and ADR-0003 records the decision. |
| Package | Package and body size | SPEC-080, SPEC-081 | QFN-class SiP, at most 12.3 x 12.3 mm, at least 128 pins | QFN128, 12.3 x 12.3 to 484-ball BGA, 18 x 18 mm | in range | Matches the RV1106 QFN128 12.3 mm package, as its datasheet confirms. |
| Thermal | Operating temperature range | SPEC-060, SPEC-061, SPEC-062 | -20 to 85 °C consumer, -40 to 85 °C industrial, Tj max 125 °C | -20 to 85 to -40 to 125 °C | in range | The consumer bin and Tj match the RV1106 datasheet; the industrial -40 °C bound is an assumption (PRD A2). |
| Power | Core supply voltage | — | No SPEC row; power-states.md section 6 defers voltages to S4; 1.2 V appears only as a pilot condition in SPEC-511 | 0.81 to 1.05 V | missing | No production core-rail target or range is stated, not even as a planning value. |
| Power | Low-power operation | SPEC-050, SPEC-051, SPEC-052, SPEC-053, SPEC-054 | At most 1.0 W on WL-12 (885 mW allocated), 150 mW idle, 25 mW standby, 1 mW off, 28.4 mW doorbell average | low-power claim without a figure to battery-powered wire-free camera class | in range | Numeric targets with a bottom-up basis exceed the references' qualitative claims, though every leaf is a Low-confidence estimate (RISK-014). |
| Software | Linux SDK and neural-network toolchain | SPEC-110, SPEC-111, SPEC-112, SPEC-113 | ONNX opset 13+ NPU compiler, 0 CPU-fallback operators on WL-01, model zoo, Linux BSP with RTSP and ONVIF Profile T | Linux BSP with ISP and encoder drivers to Linux SDK, tuning tools, NN toolkit for Caffe, TensorFlow and ONNX | in range | Meets the BSP floor and adds ONNX import and a model zoo; no ISP tuning tool is specified. |
| Debug | Debug port | SPEC-140, SPEC-125 | IEEE 1149.1 JTAG and UART console, locked after provisioning | JTAG | in range | JTAG is stated, with an authenticated unlock. |
| Reliability | DRAM protection | — | No SPEC row; ECC appears only in competitors.md (AM62A3 inline ECC) | DRAM scrambling to inline DRAM ECC | missing | Neither DRAM scrambling nor inline ECC is stated, and dropping them is not declared as scaling. |

Verdict counts: 20 in range, 3 scaled, 0 justified, 2 unjustified, 3 missing, 0 n/a.

## Document rubric

| Document | Completeness | Correctness | Evidence | Clarity | Comment |
| --- | --- | --- | --- | --- | --- |
| docs/product-research/concept/ideation.md | 5 | 5 | 4 | 5 | Seven scored ideas whose products multiply out correctly, and an MVP table whose reference facts (RV1106, CV25S, AM62A3) match the sources; the ratings are declared judgement. |
| docs/product-research/concept/market-sizing.md | 5 | 4 | 3 | 4 | TAM, SAM and SOM reproduce exactly (USD 1.05 B, 374.4 M, 6.35 M), but the 0.97 triangulation rests on an assumed 4% SoC share, the 60 M professional unit count is unsourced, and the 17-tag cells hurt readability. |
| docs/product-research/concept/workload-catalogue.md | 5 | 5 | 4 | 5 | Fourteen use cases on named public models with metric definitions; the YOLO11n and SSDLite figures match their pages, and the WL-14 sizing (1,152 weights, 3,200 bytes) agrees across files. |
| docs/product-research/concept/nre-cost-model.md | 5 | 5 | 4 | 4 | The pilot tile fit holds (4x4 is an offered TTIHP shape and the 0.2249 mm² cell area fills 89.8% of the usable outline), while the production NRE and unit cost are clearly labelled estimates without quotes. |
| docs/product-research/concept/business-case.md | 5 | 5 | 4 | 5 | An honest "go with conditions" that shows the base case missing payback (7.1 years against a 6-year life) and sets three measurable production conditions. |
| docs/product-research/concept/mrd.md | 5 | 4 | 4 | 5 | 21 needs and a declared MVP scope, with differentiators scoped to the parts that publish power; MR-005 image quality is never quantified, and MR-004 and MR-012 rest only on internal IDEA and WL IDs. |
| docs/product-research/competition/competitors.md | 5 | 5 | 4 | 5 | Nine SoCs, six of them from primary documents, with conflicts such as AM62A3 TOPS and RV1126B sparsity documented; it uses AM62A3 rather than the bar's AM62A7 but notes the 2 TOPS variant. |
| docs/product-research/competition/benchmarks.md | 3 | 5 | 4 | 4 | The Hailo-15L (146 frames/s, 97.4%) and RV1126B (73.7 frames/s) rows reproduce exactly, but the file has no ISP pixel-rate or encoder rows, which the bar expects on one basis for three products. |
| docs/product-research/competition/scorecard.md | 5 | 4 | 3 | 4 | The totals reproduce (OURS 5.33 raw, 3.73 adjusted), but the +5 power lead comes from an OURS target scored against a neutral 5 for parts that publish no power, and three throughput scores come from an estimated 22.7 frames/s per TOPS. |
| docs/product-research/competition/competitive-brief.md | 5 | 5 | 4 | 5 | Separates declared MVP gaps from the real gaps (software -4, numerics -3, integration -2) and warns against claiming the power lead before S4. |
| docs/product-research/requirements/prd.md | 5 | 4 | 4 | 5 | 25 single-shall requirements each traced to an MR, but PR-017's WL-08 accuracy criterion has no SRS or spec row, and its supplier-declaration issue points to RISK-009, an NRE risk. |
| docs/product-research/requirements/srs.md | 4 | 5 | 4 | 5 | 72 verifiable requirements (27 Must, 38 Should, 7 Could, as stated) with correct sizing arithmetic, but no TEE, DRAM-protection, core-voltage or measurable image-quality requirement. |
| docs/product-research/requirements/ppa-budget.md | 5 | 4 | 3 | 5 | Every roll-up reproduces (885 mW, 2,294 MB/s, 5,750 kGE, 224,826 µm²), but the production leaves are unanchored estimates and the DRAM tree has no line for staging the two HDR exposures. |
| docs/product-research/requirements/power-states.md | 5 | 4 | 4 | 5 | A clear four-state model with a Linux mapping and duty-cycle averages; the 28.4 mW doorbell figure is computed from the cap powers, and its "lever" RISK-011 is a DRAM-cost risk, not a power risk. |
| docs/product-research/requirements/interfaces.md | 5 | 4 | 4 | 5 | A complete production and pilot interface set with a valid 8-in, 8-out tile pin map, but [A2] mislabels SDR50 as a 50 MHz, 25 MB/s mode (SDR50 is 100 MHz, 50 MB/s). |
| docs/product-research/requirements/target-spec-sheet.md | 4 | 4 | 4 | 5 | 82 traced rows that match the SRS and the budget, but the key features claim "lowest-power … of its class" without support, and there are no rows for a TEE, a control MCU, core voltage or DRAM protection. |
| docs/program/risk-register.md | 3 | 3 | 4 | 4 | Sixteen scored risks with quantified triggers, but no ISP-tuning, image-quality, security-certification, supply-eligibility or standby-power risk, so OI-04 and OI-05 point at cost risks RISK-011 and RISK-009. |

Rubric mean: 4.40 (299 points over 68 scores).

Internal checks behind the Correctness scores:

- **ISP pixel rate:** 2688 x 1520 x 30 x 2 = 245.1 MPixel/s (WL-09, REQ-PERF-006, SPEC-007). Consistent.
- **Camera link:** 2 x 2688 x 1520 x 12 bit x 30 = 2.94 Gbit/s, below the 6 Gbit/s of 4 lanes at 1.5 Gbit/s. Consistent.
- **Encoder throughput:** the main stream is 122.6 MPixel/s. A 4.09 MP picture exceeds the H.265 Level 4.1 picture-size limit and fits Level 5.0, as SPEC-009 states. H.264 needs 15,960 macroblocks per frame, which also needs Level 5.0, and SPEC-010 does not state a level. The sub-stream (6.9 MPixel/s) and 1 JPEG/s (4.1 MPixel/s) are small additions.
- **NPU:** 1,024 x 2 x 0.5 GHz = 1.024 TOPS. YOLO11n at 6.5 GFLOPs x 20 frames/s = 130 GOPS, about 13% of peak. Consistent.
- **DRAM traffic:** the leaves add up to 2,294 MB/s, 61% of 3,732 MB/s, below the 2,612 MB/s cap.
  - There is no leaf for HDR exposure staging. The 96 KiB ISP line-buffer allocation holds about 24 lines of 2688-pixel 12-bit RAW, so a merge with a longer line offset would go through DRAM.
  - Staging both exposures would add about 735 MB/s, putting the pipeline at about 81% of peak, above REQ-MEM-003's 70% cap.
- **Power and area roll-ups:** they reproduce as follows.
  - Active 885 mW, idle 130 mW, standby 20 mW, off 0.9 mW.
  - Logic 5,750 kGE, SRAM 896 KiB.
  - Pilot 224,826 µm² = 20 kGE x 7.2576 µm² + 79,674 µm².
  - Pilot cycles 18,432 + 64 + 256 = 18,752.
- **Doorbell average:**
  - Computed from the caps, (300 s x 1,000 mW + 86,100 s x 25 mW) ÷ 86,400 s = 28.4 mW. That is correct, but SPEC-054 lists it as Typ.
  - From the allocated typicals (885 mW active, 20 mW standby) the result is about 23.0 mW.
- **Pilot tile:** checked against the IHP shuttle's offered shapes.
  - 4x4 is an offered TTIHP shape (1x1 to 8x4), and 16 x 202 x 155 µm = 500,960 µm².
  - At 50% utilisation the design needs 449,652 µm², an 89.8% fill.
  - The 1024x16 SRAM macro needs at least 2x2 tiles rotated, so it fits.
  - The SPI load of 3,200 bytes at 10 MHz takes 2.56 ms.
- **Market and NRE arithmetic:** TAM, SAM and SOM per segment, the 687.6 K units, the sensitivity rows, the USD 23.02 M production NRE, the 4,857,173-unit break-even and the payback years all reproduce.
- **Traceability, MRD to PRD to SRS to spec:** the MRD Must needs all reach PR rows, PR rows reach REQ rows, and the spec values equal the SRS and budget values. Gaps:
  - PR-017's WL-08 accuracy is lost.
  - OI-04 and OI-05 (and the PRD and interfaces open items) point to risks that do not cover them.
  - Several source lists cite version 0.1 of files that are now at 1.0.

## Strengths

- **The arithmetic holds across files:** pixel rate, camera link, NPU peak, the DRAM, power, logic and SRAM roll-ups, market TAM/SAM/SOM, NRE and break-even all reproduce exactly (srs.md section 5, ppa-budget.md section 5, market-sizing.md, nre-cost-model.md).
- **The MVP scaling is declared once and carried through:** the table goes from ideation.md and mrd.md (MVP scope) to srs.md section 3 and target-spec-sheet.md section 6, with reasons and ADRs, so SPEC-008, SPEC-009, SPEC-011 and SPEC-070 are judged as scaled rather than as shortfalls.
- **Anchor values come from primary sources:** SPEC-030, SPEC-040, SPEC-060, SPEC-062, SPEC-080, SPEC-081 and SPEC-123 match the Rockchip RV1106 datasheet. The competitor frame rates (BM-01, BM-02, BM-05) match the Hailo and RKNN model zoos exactly.
- **The pilot is credible and fully sized:** SPEC-501 to SPEC-515 rest on the IHP LEF cell size, the Tiny Tapeout SRAM macro and an offered 4x4 tile shape, and the WL-14 cycle and SPI-time arithmetic checks out.
- **Evidence limits are reported honestly:** the competitive brief and the MRD differentiators restrict the power lead to the three parts that publish power, OURS carries Low confidence (3.73 adjusted), and business-case.md shows the base case missing payback.
- **The targets are workload-level and go beyond the references:** frame-rate and accuracy-retention targets are set on named public models (SPEC-003 to SPEC-006, SPEC-022, SPEC-023), which the reference datasheets do not publish.

## Weaknesses

- **The security floor is missed.** SPEC-120 to SPEC-125 and REQ-SEC-001 to REQ-SEC-006 give secure boot, OTP and crypto but no trusted execution environment. This is a non-scalable bar item (TrustZone or equivalent), and PR-011 itself assumes a "secure world". The register also has no security-certification risk.
- **Rows are missing for four items:**
  - a control or always-on MCU;
  - production core supply voltage;
  - DRAM protection (scrambling or ECC);
  - eMMC, which is absent from SPEC-044 and SPEC-045 with no declared scaling.
- **The spec sheet overclaims and mislabels.**
  - Section 1 calls SCS-1 the "lowest-power single-package 4MP AI camera SoC of its class". The single-package rivals (RV1106G2, RV1106G3, V861) publish no power, and the competitive brief says the lead must not be claimed before S4.
  - SPEC-054 lists the cap-based 28.4 mW as Typ.
  - interfaces.md [A2] mislabels SDR50.
- **The DRAM budget may be optimistic for HDR.** The ppa-budget.md DRAM tree has no exposure-staging leaf, and the 96 KiB ISP line buffer holds about 24 RAW lines. Staging through DRAM would put WL-12 at about 81% of peak, above REQ-MEM-003, and RISK-010 is marked Mitigating on a budget that omits this.
- **Image quality is not quantified.** MR-005 (backlit and low-light scenes) maps only to the pixel rate in PR-006, REQ-PERF-006 and SPEC-007. There is no dynamic range in dB, minimum illumination or SNR target, and no ISP tuning tool in SPEC-113, although "image quality at night" is a stated buying criterion.
- **The risk register has gaps and wrong links.** It has no ISP-tuning, image-quality, supply-chain-eligibility or standby-power risk. As a result, OI-04 (DRAM self-refresh power) points to RISK-011 (DRAM cost), and OI-05 and the PRD and interfaces supplier items point to RISK-009 (NRE payback).

## Source spot-checks

| Claim | Document | URL | Result |
| --- | --- | --- | --- |
| A single IHP tile is about 202 x 155 µm; valid shapes run 1x1 to 8x4 and include 4x4 | nre-cost-model.md [S3], srs.md [S6] | https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml | confirmed |
| The IHP SG13G2 1024x16 single-port SRAM is 236.80 x 336.46 µm and needs at least 2x2 tiles when rotated | ppa-budget.md [S3], srs.md [S12] | https://tinytapeout.com/specs/memory/ | confirmed |
| TTIHP27a closes 2027-03-08; chips are expected 2027-07-12 and shipping is estimated for 2027-08-23 | nre-cost-model.md [S1], risk-register.md [S1] | https://www.tinytapeout.com/runs | confirmed |
| RV1106G3 has 2 Gb of x16 DDR3L in package; 2-lane D-PHYs at 1.5 Gbps combine to 4 lanes; H.265 Main L5.0; 8 kbit OTP; QFN128 12.3 mm; -20 to 85 °C ambient; Tj 125 °C | target-spec-sheet.md [S9], srs.md [S8] | https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf | confirmed |
| CV25S has quad A53 up to 1 GHz, 504 MPixel/s input, up to three sensors, 4KP30+ with eight streams, 32-bit LPDDR4, 10 nm and -25 to +85 °C | competitors.md [S1], mrd.md [S10] | https://www.ambarella.com/wp-content/uploads/Ambarella_CV25S_Product_Brief.pdf | confirmed |
| AM62A3 costs US$12 at 1,000 units, is called the "lowest-cost 1-TOPS" vision processor, and handles one to two cameras at less than 2 W | mrd.md [S1], ideation.md [S3] | https://www.ti.com/about-ti/newsroom/news-releases/2023/2023-03-15-ti-unlocks-scalable-edge-ai-performance-in-smart-camera-applications-with-new-vision-processor-family.html | confirmed |
| AM62A draws "2 Watts (typ.) under full load" (family-level, as the docs say) | competitors.md [S11], benchmarks.md [S6] | https://www.ti.com/document-viewer/lit/html/SPRAD74 | confirmed |
| Hailo-15L runs YOLO11n at 146 frames/s at batch 1, with float mAP 38.8 and hardware mAP 37.8 | benchmarks.md [S1] | https://github.com/hailo-ai/hailo_model_zoo/blob/master/docs/public_models/HAILO15L/HAILO15L_object_detection.rst | confirmed |
| RKNN zoo: RV1126B yolo11n 73.7, yolov8n 83.0 and mobilenetv2-12 374.0 frames/s; RV1126 yolo11n 17.0; RV1106 listed without figures | benchmarks.md [S2] | https://github.com/airockchip/rknn_model_zoo | confirmed |
| YOLO11n has 2.6 M parameters, 6.5 GFLOPs and 39.5 mAP50-95, under AGPL-3.0 and Enterprise licences | workload-catalogue.md [S2] | https://docs.ultralytics.com/models/yolo11/ | confirmed |
| SSDLite320 MobileNetV3-Large has box mAP 21.3, 3,440,060 parameters and 0.58 GFLOPS | workload-catalogue.md [S3] | https://docs.pytorch.org/vision/main/models/generated/torchvision.models.detection.ssdlite320_mobilenet_v3_large.html | confirmed |
| CRA reporting applies from 11 September 2026 and the main obligations from 11 December 2027 | srs.md [S10], mrd.md [S2] | https://commission.europa.eu/news-and-media/news/safer-and-more-secure-digital-products-2026-09-11_en | confirmed |
| SG13G2 is a 130 nm BiCMOS process with a 1.2 V digital core, 3.3 V IO and an Apache 2.0 licence | srs.md [S7], power-states.md [S5] | https://github.com/IHP-GmbH/IHP-Open-PDK | confirmed |
| sg13g2_nand2_1 is 1.92 x 3.78 µm and sg13g2_dfrbp_1 is 13.92 x 3.78 µm (read via the file's raw view; the blob page is truncated) | ppa-budget.md [S2] | https://github.com/IHP-GmbH/IHP-Open-PDK/blob/main/ihp-sg13g2/libs.ref/sg13g2_stdcell/lef/sg13g2_stdcell.lef | confirmed |
| 137 M consumer cameras shipped in 2024 (up 7.7%), 51.398 M of them in China; the US took 39.6% of global shipments | market-sizing.md [S1] | https://www.idc.com/resource-center/press-releases/idc%ef%bc%9a2024%e5%b9%b4%e5%85%a8%e7%90%83%e6%b6%88%e8%b4%b9%e6%91%84%e5%83%8f%e5%a4%b4%e5%87%ba%e8%b4%a71-37%e4%ba%bf%e5%8f%b0%ef%bc%8c%e5%a2%9e%e9%80%9f%e6%94%be%e7%bc%93/ | confirmed |
| Hailo-15L offers 7 TOPS at under 3 W with 4K30 image processing | competitors.md [S14] | https://hailo.ai/products/ai-vision-processors/hailo-15-ai-vision-processor/ | confirmed |
| CV72S consumes less than 3 W, is built on 5 nm and encodes 4KP60 | competitors.md [S4], workload-catalogue.md [S8] | https://investor.ambarella.com/node/14776 | confirmed |
| Ambarella FY2026 revenue was USD 390.7 M (up 37.2%), edge AI SoCs were 80% of it, the installed base exceeds 42 M AI SoCs, and cumulative edge AI revenue is about USD 1 B | market-sizing.md [S4] | https://www.sec.gov/Archives/edgar/data/1280263/000119312526076823/d108529dex991.htm | confirmed |
| SDR50 is a 50 MHz clock on 4 bits at about 25 MB/s (the table gives SDR50 as 100 MHz and 50 MB/s; 50 MHz and 25 MB/s is SDR25) | interfaces.md [A2] | https://docs.amd.com/r/en-US/am011-versal-acap-trm/Speed-Modes | not confirmed |

## Verdict

This mostly passes as a datasheet-grade target spec for an MVP of this class. Of the 28 market parameters, 20 are in range and 3 are scaled with a declared reason, the arithmetic reproduces across all files, and 18 of 19 spot-checked sources confirm the documents. It falls short of datasheet grade on security (no trusted execution environment, a non-scalable floor), on three parameters with no SPEC row (control MCU, core voltage, DRAM protection), on the unexplained loss of eMMC, and on an unsupported "lowest-power" headline. What would most raise it:

- add a TEE or isolation requirement and spec row, plus rows for the always-on MCU, core-rail targets, DRAM scrambling or ECC, and eMMC, or declare them scaled;
- add an HDR exposure-staging leaf to the DRAM budget, or a line-buffer sizing that rules it out;
- set quantified image-quality targets;
- align the risk register with the open items that cite it.
