# Benchmarks: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-BENCHMARKS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: smart-camera-soc · Segment: consumer cameras and video doorbells, entry professional IP cameras, retail analytics cameras (MRD) · As of: 2026-12-14

## Method

- Each row keeps the raw Result and Unit exactly as the source gives them; Normalized puts the result on the project basis below, or stays `n/a` when the source does not give enough to do so honestly.
- Bounds such as "less than 3 W" [S3] are written with `<`; a value derived from a bound keeps the direction of the bound.
- No camera SoC in `competitors.md` has an MLPerf Inference or MLPerf Tiny submission that was found in this run, so the rows are vendor model-zoo results and vendor claims; MLPerf names are used only for scenarios where the source matches one.
- Derived metrics: inferences/s/W = frames/s ÷ W at that workload; TOPS/W = TOPS ÷ W; accuracy retention = quantised mAP ÷ float mAP. Every Normalized value carries an `[A#]` naming its inputs; values come from `normalize.py derive`.
- Confidence: Medium = vendor result or claim with partial conditions (model, input size, batch); Low = vendor claim without a workload, or a Normalized value that combines figures measured under different conditions (for example a frame rate and a separate power bound).
- `OURS` rows hold the targets of the workload catalogue, at Low confidence until an S4 performance model backs them.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Project basis, detection speed | YOLO11n, COCO, 80 classes | 640 x 640 RGB frame in / boxes out | INT8 weights and activations | mAP50-95 at least 97% of the FP32 reference (WL-02) | Batch 1, one stream; frames/s of NPU inference only (WL-01); target at least 20 frames/s | WL-01, WL-02 |
| Project basis, efficiency | Same as above | same | same | same | Frames/s ÷ the whole-SoC power while the camera pipeline runs (inferences/s/W); target power at most 1.0 W (WL-12) | WL-12 |
| MLPerf Inference Edge, object detection | YOLO11l | COCO 2017 MLPerf subset of 1,525 images | as submitted | 95% and 99% of FP32 | SingleStream, MultiStream and Offline | [S5] |

The MLPerf detection task uses YOLO11l, a far larger model than a camera SoC of this class runs at frame rate [S5]; no result on it exists for any product here, so the project basis uses YOLO11n, which the Hailo and Rockchip model zoos both publish [S1][S2].

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-hailo-15l | Hailo Model Zoo, object detection, batch 1 | YOLO11n 640 x 640 | n/a | n/a | 146 | frames/s | 146 [A1] | frames/s | [S1] | Medium |
| BM-02 | COMP-hailo-15l | Hailo Model Zoo, object detection accuracy on hardware | YOLO11n 640 x 640 | n/a | n/a | 37.8 | mAP | 97.4 [A2] | % | [S1] | Medium |
| BM-03 | COMP-hailo-15l | Model zoo frame rate over the product-page power bound | YOLO11n 640 x 640 | n/a | n/a | 146 | frames/s | >48.67 [A3] | inferences/s/W | [S1], [S3] | Low |
| BM-04 | COMP-hailo-15l | Vendor claim: peak compute and power bound | n/a | n/a | n/a | 7 | TOPS | >2.333 [A4] | TOPS/W | [S3] | Low |
| BM-05 | COMP-rockchip-rv1126b | RKNN Model Zoo 2.5.0, inference only at the maximum NPU frequency | yolo11n 640 x 640 | INT8 | n/a | 73.7 | frames/s | 73.7 [A5] | frames/s | [S2] | Medium |
| BM-06 | COMP-rockchip-rv1126b | RKNN Model Zoo 2.5.0 | yolov8n 640 x 640 | INT8 | n/a | 83.0 | frames/s | n/a | n/a | [S2] | Medium |
| BM-07 | COMP-rockchip-rv1126b | RKNN Model Zoo 2.5.0 | mobilenetv2-12 224 x 224 | INT8 | n/a | 374.0 | frames/s | n/a | n/a | [S2] | Medium |
| BM-08 | COMP-texas-instruments-am62a3 | Vendor claim: AM62A family 2 W typical under full load, AM62A3 1 TOPS | n/a | INT8 | n/a | 1 | TOPS | 0.5 [A6] | TOPS/W | [S4], [S6] | Low |
| BM-09 | COMP-ambarella-cv72s | Vendor claim: SoC power with 4KP60 encoding | n/a | n/a | n/a | <3 | W | n/a | n/a | [S7] | Low |
| BM-10 | OURS | Target WL-01: detection speed | YOLO11n 640 x 640 | INT8 | n/a | 20 | frames/s | 20 [A7] | frames/s | [S11] | Low |
| BM-11 | OURS | Target WL-02: detection accuracy | YOLO11n 640 x 640 | INT8 | n/a | 97 | % | 97 [A7] | % | [S11] | Low |
| BM-12 | OURS | Target WL-12 over WL-01: detection frame rate over whole-SoC power | YOLO11n 640 x 640 | INT8 | n/a | 20 | frames/s | 20 [A8] | inferences/s/W | [S11] | Low |

## Not comparable yet

- **COMP-rockchip-rv1106g2 and COMP-rockchip-rv1106g3:** the RKNN Model Zoo lists RV1106 support for YOLO11 but publishes no RV1106 frame rate [S2]; no RV1106 power figure exists [S8].
- **COMP-ambarella-cv25s and COMP-ambarella-cv72s:** Ambarella publishes neither TOPS nor model frame rates [S7][S9]; BM-09 is a whole-chip power bound with a 4KP60 encode, not a detection workload.
- **COMP-texas-instruments-am62a3:** no AM62A model benchmark table was readable in this run (the application note refers to one that was not in the extracted text) [S6]; BM-08 is a TOPS-per-watt claim, not a workload result.
- **COMP-allwinner-v861 and COMP-amlogic-c305x:** no benchmark found.
- **BM-03, BM-04:** the Hailo-15L power figure is an upper bound ("<3W") with no workload [S3]; dividing the model-zoo frame rate or the peak TOPS by it gives a lower bound measured under different conditions, hence Low.
- **BM-06, BM-07:** other models than the basis; kept as context for operator coverage. The same table gives the older RV1126 11.0 to 17.0 frames/s on yolo11n and 35.4 frames/s on yolov8n [S2], showing that YOLO11's attention block runs far less efficiently than YOLOv8 on that NPU generation.
- **Per-TOPS view (for the MVP comparison only):** frames/s per stated peak TOPS on YOLO11n is 146 ÷ 7 = 20.9 for Hailo-15L [S1][S3], 73.7 ÷ 3.0 = 24.6 for RV1126B on its sparse TOPS figure [S2][S10] and 20 ÷ 1.0 = 20 for the OURS target [A7]; the Rockchip figure uses a sparse TOPS denominator, so it is not like for like [A9].

## Sources

- [S1] Hailo, Hailo Model Zoo, HAILO15L object detection table (compiled v5.5.0; FPS measured on the SoC at room temperature with an Intel Core i5-9400 host), undated, https://github.com/hailo-ai/hailo_model_zoo/blob/master/docs/public_models/HAILO15L/HAILO15L_object_detection.rst (accessed 2026-12-14): yolov11n 640 x 640, float mAP 38.8, hardware mAP 37.8, 146 frames/s at batch 1, 204 at batch 8.
- [S2] Rockchip, RKNN Model Zoo README, version 2.5.0, undated, https://github.com/airockchip/rknn_model_zoo (accessed 2026-12-14): INT8 frames/s at the maximum NPU frequency, inference only; RV1126B yolo11n 73.7, yolov8n 83.0, mobilenetv2-12 374.0; RV1126 yolo11n 17.0, yolov8n 35.4; RV1106 listed as supported without frame rates.
- [S3] Hailo, Hailo-15L product page, undated, https://hailo.ai/products/ai-vision-processors/hailo-15-ai-vision-processor/ (accessed 2026-12-14): 7 TOPS, "<3W", 4K30.
- [S4] Texas Instruments, AM62A press release, 2023-03-15, https://www.ti.com/about-ti/newsroom/news-releases/2023/2023-03-15-ti-unlocks-scalable-edge-ai-performance-in-smart-camera-applications-with-new-vision-processor-family.html (accessed 2026-12-14): AM62A3 1-TOPS vision processor; one to two cameras at less than 2 W.
- [S5] MLCommons, MLPerf inference rules (master branch), undated, https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc (accessed 2026-12-14): Edge object detection YOLO11l on a 1,525-image COCO subset, quality 95% and 99% of FP32, SingleStream, MultiStream and Offline.
- [S6] Texas Instruments, white paper SPRAD74, March 2023, https://www.ti.com/document-viewer/lit/html/SPRAD74 (accessed 2026-12-14): "2 Watts (typ.) under full load".
- [S7] Ambarella, CV72S launch press release, 2023-03-21, https://investor.ambarella.com/node/14776 (accessed 2026-12-14): 4KP60 encoding, "consumes less than 3W of power", 6x the AI performance of its predecessor, no TOPS figure.
- [S8] Rockchip, "RV1106 Datasheet", Rev 1.8, 2025-03-12, https://atta.szlcsc.com/upload/public/pdf/source/20250728/0F25565987B346BAFAE15AD3F3BED3E9.pdf (accessed 2026-12-14): no SoC power figures.
- [S9] Ambarella, "CV25S Product Brief", November 2022, https://www.ambarella.com/wp-content/uploads/Ambarella_CV25S_Product_Brief.pdf (accessed 2026-12-14): no TOPS or power figure.
- [S10] Rockchip, "RV1126B Datasheet", Rev 1.1, 2025-04-28, https://armdesigner.com/download/Rockchip_RV1126B_Datasheet_V1.1-20250428.pdf (accessed 2026-12-14): 3.0 TOPS INT8 with a sparsity footnote.
- [S11] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.3: WL-01 (YOLO11n at least 20 frames/s), WL-02 (at least 97% of FP32 mAP) and WL-12 (whole-SoC power at most 1.0 W); the OURS rows are these targets.

## Assumptions

- [A1] Normalized = Result: the row already sits on the project basis model and input size at batch 1 [S1]; the Hailo table does not state whether pre- and post-processing are excluded, and its precision is not stated.
- [A2] Accuracy retention = hardware mAP ÷ float mAP = 37.8 ÷ 38.8 = 97.4% [S1]. Unit `mAP` is COCO mAP50-95 in percent points; unit `%` is a share of the float reference.
- [A3] `normalize.py derive --result 146 --unit frames/s --watts 3` = 48.67 inferences/s/W; the 3 W is an upper bound for the whole chip with no workload [S3], so the true figure is at least this; frame rate and power were not measured together.
- [A4] `normalize.py derive --result 7 --unit TOPS --watts 3` = 2.333 TOPS/W, a lower bound for the same reason as [A3]; the TOPS precision is not stated [S3].
- [A5] Normalized = Result: INT8 yolo11n at 640 x 640, inference only at the maximum NPU frequency [S2], the project basis.
- [A6] `normalize.py derive --result 1 --unit TOPS --watts 2` = 0.5 TOPS/W; the 2 W typical figure is for the AM62A family under full load [S6], not measured together with the AM62A3's 1 TOPS [S4].
- [A7] OURS targets copied from WL-01 (at least 20 frames/s, raised from 15 in S2 on BM-01 and BM-05) and WL-02 (at least 97% of FP32) of the workload catalogue; no model or silicon backs them yet.
- [A8] `normalize.py derive --result 20 --unit frames/s --watts 1.0` = 20 inferences/s/W, using the WL-12 whole-SoC power target of at most 1.0 W while the WL-01 detection runs at its target rate.
- [A9] Per-TOPS comparison is a judgement aid for the MVP comparison only: peak TOPS figures differ in precision and in sparsity counting between vendors [S3][S10].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: YOLO11n basis, model-zoo results for Hailo-15L and RV1126B, power-bound claims, OURS targets |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G1 (auto) |
