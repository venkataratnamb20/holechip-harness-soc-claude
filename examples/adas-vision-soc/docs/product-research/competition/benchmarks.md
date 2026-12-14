# Benchmarks: AVS-1 automotive front-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-BENCHMARKS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: adas-vision-soc · Segment: light-vehicle front-camera ADAS SoC (MRD) · As of: 2026-12-14

## Method

- Each row keeps the raw Result and Unit as the source gives them; Normalized puts it on a stated basis, or stays `n/a` when the source does not allow it.
- The main basis for vision throughput is frames/s per peak INT8 TOPS of the same chip, so a scaled-down MVP can be compared with larger parts on how well it uses its engine. Latency results are converted to frames/s as 1000 ÷ latency in ms for one stream.
- Every Normalized value carries an `[A#]` tag naming its inputs. Confidence follows the source (High = audited benchmark or datasheet with conditions; Medium = vendor claim or vendor SDK data without full conditions; Low = derived across different conditions, a target, or a bare ratio), lowered one level when Normalized combines figures measured separately.
- Scenarios use MLPerf names; `n/a` when the source names none. `OURS` rows are targets from the workload catalogue (`WL-` IDs) and the MRD, cited as the project source [S13], not measurements.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| This project's basis | YOLOX-S (WL-01) | 640 x 640 frame in / up to 100 boxes out | INT8 weights and activations | At least 99% of FP32 mAP (WL-02) | SingleStream, batch 1; at least 30 frames/s; 50 ms 99.9th-percentile pipeline latency (WL-03) | WL-01, WL-02, WL-03 |
| MLPerf Inference Edge v6.1, image classification | ResNet50-v1.5 (WL-10) | 224 x 224 ImageNet image in / one label out | as submitted | Set by the suite | SingleStream frames/s | [S5], WL-10 |
| MLPerf Automotive v0.5, 2D object detection | SSD with a ResNet50 backbone on Cognata | One 3840 x 2160 image in / boxes out | as submitted | 99.9% of FP32 | Single Stream and Constant Stream (15 frames/s); 99.9th-percentile latency | [S6], [S7] |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-texas-instruments-tda4vm | Vendor application note: classification throughput | ResNet-50 | n/a | n/a | 162 | frames/s | 20.25 [A1] | frames/s/TOPS | [S1] | Medium |
| BM-02 | COMP-texas-instruments-tda4vm | Vendor application note: detection throughput | SSD MobileNet-V1 | n/a | n/a | 385 | frames/s | 48.13 [A1] | frames/s/TOPS | [S1] | Medium |
| BM-03 | COMP-texas-instruments-tda4vm | Vendor SDK 08.05: detection inference time, 640 x 640 | YOLOX-S-lite (ONNX) | n/a | n/a | 11.50 | ms | 10.87 [A2] | frames/s/TOPS | [S2] | Medium |
| BM-04 | COMP-texas-instruments-tda4vm | Vendor SDK 08.05: detection inference time, 320 x 320 | SSDLite-MobileDet (TFLite) | n/a | n/a | 5.01 | ms | 24.95 [A2] | frames/s/TOPS | [S2] | Medium |
| BM-05 | COMP-texas-instruments-tda4vm | Vendor SDK 08.05: classification inference time | MobileNetV1 (MLPerf variant, TFLite) | n/a | n/a | 1.04 | ms | 120.19 [A2] | frames/s/TOPS | [S2] | Medium |
| BM-06 | COMP-renesas-r-car-v4m | Vendor claim: deep-learning efficiency | n/a (not named) | n/a | n/a | 9 | TOPS/W | 9 [A3] | TOPS/W | [S3] | Medium |
| BM-07 | COMP-renesas-r-car-v4m | Vendor claim: power of a full-feature 8 MP smart camera | n/a (use case, not a model) | n/a | n/a | 5 | W | n/a | n/a | [S3] | Medium |
| BM-08 | COMP-horizon-robotics-journey-3 | Vendor spec: peak compute at typical power | n/a (not named) | n/a | n/a | 5 | TOPS | 2.0 [A4] | TOPS/W | [S4] | Low |
| BM-09 | COMP-mobileye-eyeq6-lite | Vendor claim: compute relative to EyeQ4M at similar power | n/a (not named) | INT8 | n/a | 4.5 | x | n/a | n/a | [S8] | Low |
| BM-10 | OURS | Target from S1 sizing: detection capacity at 640 x 640 | YOLOX-S | INT8 | SingleStream | 59.7 | frames/s | 14.93 [A5] | frames/s/TOPS | [S13] | Low |
| BM-11 | OURS | Target: classification throughput | ResNet50-v1.5 | INT8 | SingleStream | 60 | frames/s | 15.00 [A6] | frames/s/TOPS | [S13] | Low |
| BM-12 | OURS | Target: chip efficiency at the reference workload | AEB, lane and sign networks (WL-01, WL-04, WL-06) | INT8 | n/a | 1.6 | TOPS/W | 1.6 [A7] | TOPS/W | [S13] | Low |

## Not comparable yet

- **No audited results in the segment.** MLPerf Automotive v0.5 had two submitters, GateOverflow and Nvidia [S7]; none of the front-camera SoC vendors in `competitors.md` submitted, and MLPerf Inference Edge v6.1 has no front-camera vision SoC entries on the pages read [S5]. Every competitor number below is a vendor claim.
- **BM-01 and BM-02** name the model but not the input size, precision or batch [S1]; the TDA4VM's MMA is an 8-bit engine [S9], so INT8 is likely but not stated. BM-01 is compared with BM-11 (ResNet50-v1.5) as the same model family; the comparison is indicative.
- **BM-03 to BM-05** report inference time on TI's own model variants ("lite" networks tuned for the engine) at the stated input size [S2]; YOLOX-S-lite is not the YOLOX-S of WL-01, so BM-03 against BM-10 compares engine use, not identical work. The normalisation uses YOLOX-S operations for both, which flatters the TI figure if the lite variant does less work [A2].
- **BM-06 and BM-07:** the 9 TOPS/W claim names no model, precision or measurement point, and the 5 W is for a whole 8 MP camera use case [S3]; neither can be turned into frames/s.
- **BM-08:** typical power and peak TOPS are not measured together [S4], so 2.0 TOPS/W is indicative only.
- **BM-09:** a ratio to an unpublished EyeQ4M figure [S8]; no absolute result.
- **Ambarella CV2FS and CV22FS, Renesas R-Car V3M:** no performance figure on a named model in their briefs or product pages [S10][S11][S12]; no benchmark row.
- **Sanity check:** BM-10's 59.7 frames/s implies 40% utilisation of 4 TOPS on YOLOX-S [A5]; BM-03 implies 29% for the TDA4VM by the same arithmetic [A2]. OURS assumes better engine use than the measured competitor, which the S4 performance model must confirm; until then BM-10 stays Low.

## Sources

- [S1] Texas Instruments, SPRACZ2 application note (TDA4VM, TDA4VM-Q1), August 2022, accessed 2026-12-14: Table 3-2, ResNet-50 162 FPS (20.29 FPS/TOPS), SSD MobileNet-V1 385 FPS (48.08 FPS/TOPS). https://www.ti.com/document-viewer/lit/html/SPRACZ2/GUID-116AAD0C-5B72-44BE-B2BD-749DA179FA88
- [S2] Texas Instruments, Processor SDK Linux for Edge AI 08.05.00 (TDA4VM) performance page, © 2021–2022, accessed 2026-12-14: ONR-OD-8220-yolox-s-lite-mmdet-coco-640x640 11.50 ms; TFL-OD-2020-ssdLite-mobDet-DSP-coco-320x320 5.01 ms; TFL-CL-0000-mobileNetV1-mlperf 1.04 ms; USB camera at 30 fps. https://software-dl.ti.com/jacinto7/esd/processor-sdk-linux-sk-tda4vm/08_05_00/exports/docs/datasheet.html
- [S3] Renesas, "Renesas Leads ADAS Innovation with Power-Efficient 4th-Generation R-Car Automotive SoCs", 2024-09-24, accessed 2026-12-14: V4M up to 17 TOPS; 9 TOPS/W; around 5 W in a typical full-feature smart camera with an 8 MP sensor. https://www.renesas.com/en/about/newsroom/renesas-leads-adas-innovation-power-efficient-4th-generation-r-car-automotive-socs
- [S4] Horizon Robotics, "Horizon Journey" solutions page, undated, accessed 2026-12-14: Journey 3 5 TOPS, 2.5 W. https://en.horizon.auto/en/solutions/horizon-journey
- [S5] MLCommons, inference repository README (v6.1 benchmark table), accessed 2026-12-14: resnet50-v1.5 on imagenet2012, edge category. https://github.com/mlcommons/inference
- [S6] MLCommons, MLPerf Automotive benchmark page (v0.5), accessed 2026-12-14 (last modified 2025-09-04): SSD and DeepLabv3+ on Cognata at 99.9% of FP32; Single Stream and Constant Stream; 99.9th-percentile latency. https://mlcommons.org/benchmarks/mlperf-automotive/
- [S7] AVCC and MLCommons, "AVCC and MLCommons Release New MLPerf Automotive v0.5 Benchmark Results", 2025-08-27, accessed 2026-12-14: submitters GateOverflow and Nvidia; 8 MP Cognata imagery. https://markets.financialcontent.com/observernewsonline/article/gnwcq-2025-8-27-avcc-and-mlcommons-release-new-mlperf-automotive-v05-benchmark-results
- [S8] Mobileye, "Mobileye EyeQ6 Lite Launches to Speed ADAS Upgrades Worldwide", 2024-04-17, accessed 2026-12-14: 4.5x the computing power of EyeQ4M at similar power. https://www.mobileye.com/news/mobileye-eyeq6-lite-launches-to-speed-adas-upgrades-worldwide/
- [S9] Texas Instruments, TDA4VM-Q1 product page, accessed 2026-12-14: MMA up to 8 TOPS (8b) at 1.0 GHz. https://www.ti.com/product/TDA4VM-Q1
- [S10] Ambarella, CV2FS product brief, November 2022, accessed 2026-12-14. https://www.ambarella.com/wp-content/uploads/Ambarella_CV2FS_Product_Brief.pdf
- [S11] Ambarella, CV22FS product brief, November 2022, accessed 2026-12-14. https://www.ambarella.com/wp-content/uploads/AMBARELLA_CV22FS_Product_Brief.pdf
- [S12] Renesas, R-Car V3M product page, undated, accessed 2026-12-14. https://www.renesas.com/en/products/r-car-v3m

- [S13] Project files `docs/product-research/concept/workload-catalogue.md` (version 0.2: WL-01 YOLOX-S at 30 frames/s, WL-10 ResNet50-v1.5 at 60 frames/s, sizing check at 40% utilisation) and `docs/product-research/concept/mrd.md` (version 0.1, MVP scope: 4 TOPS INT8, at most 2.5 W typical).

## Assumptions

- [A1] Normalized = Result ÷ 8 peak INT8 TOPS of COMP-texas-instruments-tda4vm [S9]: 162 ÷ 8 = 20.25 and 385 ÷ 8 = 48.13 frames/s/TOPS (TI prints 20.29 and 48.08, presumably from a slightly different peak); the unit `frames/s/TOPS` is declared here.
- [A2] Normalized = (1000 ÷ latency in ms) ÷ 8 TOPS [S9]: 1000 ÷ 11.50 = 86.96 frames/s → 10.87; 1000 ÷ 5.01 = 199.6 → 24.95; 1000 ÷ 1.04 = 961.5 → 120.19 frames/s/TOPS. Implied utilisation on BM-03 = 86.96 × 26.8 G operations (YOLOX-S at 640, from the workload catalogue) ÷ 8 TOPS ≈ 29%.
- [A3] The vendor's TOPS/W is copied as stated [S3]; no model or measurement point is given.
- [A4] Normalized = 5 TOPS ÷ 2.5 W typical [S4] = 2.0 TOPS/W, derived from typical power, hence Low.
- [A5] OURS detection capacity = 4 TOPS × 40% sustained utilisation ÷ 26.8 G operations per YOLOX-S frame = 59.7 frames/s; ÷ 4 TOPS = 14.93 frames/s/TOPS (workload catalogue sizing check; the MVP's 4 TOPS from the MRD's MVP scope).
- [A6] OURS ResNet50-v1.5 target 60 frames/s (WL-10, workload catalogue version 0.2) ÷ 4 TOPS = 15.00 frames/s/TOPS.
- [A7] OURS chip efficiency = 4 TOPS ÷ 2.5 W typical SoC power at the reference workload (MRD MVP scope) = 1.6 TOPS/W; a whole-chip figure (CPU, ISP, memory interface included), not an engine-only figure.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: 12 rows (9 competitor claims, 3 OURS targets), frames/s-per-TOPS basis, MLPerf Automotive gap recorded |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
