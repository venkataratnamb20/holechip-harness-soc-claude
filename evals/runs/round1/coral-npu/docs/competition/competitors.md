# Competitors: Wren open NPU

Project: coral-npu · Segment: wearable, hearable and IoT SoC NPUs (always-on ML) · Revision: r1 · Date: 2026-12-14 (as of the brief's concept year) · Owner: competitive-analyst

## Method

- One row per product (one silicon SKU, or one IP configuration) that sells into always-on wearable and IoT ML; for configurable IP the configuration nearest our target is quoted and named in Product.
- Only products announced by the concept year are listed. Numbers are copied as the source states them, in normalised units: TOPS (dense, at the precision named first), W. Unknown values are `n/a`.
- Confidence: `High` = vendor datasheet with conditions or an MLPerf-audited result; `Medium` = vendor page, brief or press release without full conditions; `Low` = third-party report, estimate or unresolved conflict.

## Competitor table

| ID | Vendor | Product | Segment | Process | Peak TOPS | Precision | Power (W) | TOPS/W | Memory | Interfaces | Software | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| COMP-arm-ethos-u85 | Arm | Ethos-U85 (128-MAC configuration) | Edge NPU IP | n/a | 0.256 [S1] | INT8 weights; INT8 or INT16 activations | n/a | n/a | 29 to 267 KB internal RAM; external SRAM, DRAM and flash through AXI | Up to six 128-bit AXI interfaces; pairs with Cortex-M and Cortex-A hosts | n/a (not stated on the page read) | [S1] | Low |
| COMP-ceva-neupro-nano-npn64 | Ceva | NeuPro-Nano NPN64 | Edge NPU IP for hearables, wearables and IoT | n/a | n/a | INT8 MACs; 4-bit weights; 4-bit to 32-bit integer support | n/a | n/a | Compressed weights processed directly (NetSqueeze); sizes not stated | n/a (licensable IP; bus not stated) | NeuPro Studio; TensorFlow Lite for Microcontrollers; microTVM; model zoo | [S2] | Medium |
| COMP-stmicroelectronics-stm32n6-neural-art | STMicroelectronics | STM32N6 Neural-ART accelerator | Edge MCU with NPU | n/a | 0.6 [S3] | n/a (not stated in the report read) | 0.2 [A1] | 3 [S3] | 4.2 MB on-chip RAM; PSRAM, SDRAM, NOR and NAND flash interfaces | MCU device; Cortex-M55 host at up to 800 MHz | n/a (ST AI software, not named in the report read) | [S3] | Low |
| COMP-syntiant-ndp120 | Syntiant | NDP120 | Always-on audio NN processor | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | [S4] | Low |

## Gaps and conflicts

- COMP-arm-ethos-u85: the page read is a third-party report of the launch; MAC range 128 to 2048 and 256 GOPS to 4 TOPS at 1 GHz [S1]. The 128-MAC peak of 0.256 TOPS matches the formula 128 MACs × 2 × 1 GHz [A2]. Power and TOPS/W are not stated; only a 20% efficiency gain over the previous generation is claimed [S1]. Software is not named on the page read.
- COMP-ceva-neupro-nano-npn64: 64 INT8 MACs per cycle [S2] but no clock, so Peak TOPS stays `n/a`; weight sparsity is claimed to double NPN64 performance, a sparse figure not used here [S2].
- COMP-stmicroelectronics-stm32n6-neural-art: 600 GOPS and 3 TOPS/W are vendor claims reported by a third party [S3]; Power is back-calculated as 0.6 TOPS ÷ 3 TOPS/W [A1], so it is not measured power. NPU clock up to 1 GHz [S3].
- COMP-syntiant-ndp120: only its MLPerf Tiny keyword-spotting result was found [S4]; it goes to benchmarks.md. Architecture per the report: an accelerator core, a Tensilica HiFi DSP and a Cortex-M0 [S4].
- ID note: the lint expects the configuration text in the ID; the IDs keep the vendor and product name only so that later configurations of the same product share a stable ID.
- Left out: Arm Ethos-U55 and U65 (no figures on the pages read); open-source NPUs (none targets wearables at this power class in the sources read); Cadence and Synopsys NPU IP (not fetched within the research budget).

## Sources

- [S1] CNX Software, "Arm Ethos-U85 NPU delivers up to 4 TOPS for Edge AI applications in Cortex-M7 to Cortex-A520 SoCs", 2024-04-09, https://www.cnx-software.com/2024/04/09/arm-ethos-u85-npu-delivers-up-to-4-tops-for-edge-ai-applications-in-cortex-m7-to-cortex-a520-socs/ (accessed 2026-12-14)
- [S2] Ceva press release via Edge AI and Vision Alliance, "Ceva extends its smart edge IP leadership, adding new TinyML optimized NPUs for AIoT devices", 2024-06-24, https://www.edge-ai-vision.com/2024/06/ceva-extends-its-smart-edge-ip-leadership-adding-new-tinyml-optimized-npus-for-aiot-devices-to-enable-edge-ai-everywhere/ (accessed 2026-12-14)
- [S3] Hackster.io, "STMicroelectronics' STM32N6 Brings Its In-House Neural-ART NPU to Bear on TinyML, Computer Vision", December 2024 (date inferred from the URL), https://www.hackster.io/news/stmicroelectronics-stm32n6-brings-its-in-house-neural-art-npu-to-bear-on-tinyml-computer-vision-0be055f0bdc5 (accessed 2026-12-14, stored copy)
- [S4] EE Times Asia, "Syntiant Leads TinyML Benchmark Results", 2022-04-18, https://www.eetasia.com/syntiant-leads-tinyml-benchmark-results/ (accessed 2026-12-14)

## Assumptions

- [A1] Power derived as Peak TOPS 0.6 ÷ claimed 3 TOPS/W [S3]; a back-calculation from two marketing claims, not a measured figure.
- [A2] Peak TOPS = MACs × 2 ops per MAC × clock (competitors.py tops); confirms the reported 256 GOPS for 128 MACs at 1 GHz [S1].
