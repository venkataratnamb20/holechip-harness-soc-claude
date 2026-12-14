# Workload catalogue: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-WORKLOAD-CATALOGUE | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source is dated on or before it.

The product is a camera SoC, not an NLP NPU, so this file is a **use-case catalogue** with the contract's Workload table: Workload is the use case, Model the network or pipeline, Params the parameter count or `n/a`, Precision the number format or pixel depth, Seq in and Seq out the frame or image sizes, Batch the number of concurrent streams.

## Scope

- **Pursued ideas.** IDEA-01 (consumer cameras and video doorbells) and IDEA-02 (entry professional IP and retail analytics cameras, same die). Both run the same pipeline: one image sensor into the ISP, a main and a sub-stream through the encoder, and a person and vehicle detector on the NPU.
- **Classes covered.** Vision CNN detection (the brief's person and vehicle detection), a classification row for benchmark comparability, an always-on person-presence row (visual wake words), the ISP and video-encode use cases that define a camera SoC, a whole-pipeline power row, a doorbell wake row and the pilot's bit-exact row.
- **Retail analytics** (people counting, queue and dwell) reuses the WL-01 detector; tracking and counting run on the CPU from the detector's boxes [A1].
- **Classes left out.** Decoder LLMs, speech, translation and keyword spotting: the brief names vision only. Face recognition and licence-plate reading appear in competitor briefs [S1] but not in this brief; they can run on the same NPU later and set no target here [A1].
- **Licence note.** YOLO11 models are provided under AGPL-3.0 and Enterprise licences [S2]; WL-01 uses YOLO11n because it is the most used small detector and has published reference numbers, but a camera maker shipping it needs the enterprise licence. WL-03 is a BSD-licensed torchvision model [S3] so that the NPU is also judged on a model customers can ship freely [A2].
- **Feature pressure.** Detection stresses convolution data reuse and, for YOLO11's attention block, non-convolution operators on the NPU; the ISP stresses line buffers and DRAM bandwidth for HDR and temporal noise reduction; the encoder stresses reference-frame bandwidth; doorbells stress wake latency and standby power [A3].

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Person and vehicle detection on the main stream (IDEA-01, IDEA-02) | YOLO11n (COCO, 80 classes incl. person, car, truck, bus) | 2.6 M [S2] | INT8 weights and activations [A4] | 640 x 640 RGB frame [S2] | Boxes and classes for 80 COCO classes [S2] | 1 stream [A5] | Frames/s, NPU inference only | >= 20 frames/s [A6] | [S2][S10][A4][A5][A6] |
| WL-02 | Detection accuracy for WL-01 | YOLO11n (COCO val2017) | 2.6 M [S2] | INT8 weights and activations [A4] | 640 x 640 RGB frame [S2] | Boxes and classes [S2] | 1 stream [A5] | mAP50-95 relative to the FP32 reference (39.5 [S2]) | >= 97% of FP32 [A7] | [S2][A4][A7] |
| WL-03 | Person and vehicle detection with a permissively licensed model (IDEA-01, IDEA-02) | SSDLite320 MobileNetV3-Large (torchvision) | 3.44 M [S3] | INT8 weights and activations [A4] | 320 x 320 RGB frame [S3] | Boxes and classes [S3] | 1 stream [A5] | Frames/s, NPU inference only | >= 30 frames/s [A8] | [S3][A4][A5][A8] |
| WL-04 | Detection accuracy for WL-03 | SSDLite320 MobileNetV3-Large (COCO val2017) | 3.44 M [S3] | INT8 weights and activations [A4] | 320 x 320 RGB frame [S3] | Boxes and classes [S3] | 1 stream [A5] | Box mAP relative to the FP32 reference (21.3 [S3]) | >= 97% of FP32 [A7] | [S3][A4][A7] |
| WL-05 | Image classification, MLPerf Inference Edge alignment | ResNet50-v1.5 (MLPerf Inference resnet50-v1.5) | n/a (the suite's reference model) [S4] | INT8 [A4] | 224 x 224 ImageNet image [S4] | One label [S4] | 1 (SingleStream) [S4] | Frames/s at the 90th-percentile SingleStream latency | >= 25 frames/s [A9] | [S4][A4][A9] |
| WL-06 | Classification accuracy for WL-05 | ResNet50-v1.5 (MLPerf Inference resnet50-v1.5) | n/a (the suite's reference model) [S4] | INT8 [A4] | 224 x 224 ImageNet image [S4] | One label [S4] | 1 (SingleStream) [S4] | Top-1 accuracy relative to FP32 | >= 99% of FP32 (76.46% top-1) [S4] | [S4][A4] |
| WL-07 | Always-on person presence before full wake (doorbell pre-filter) | MobileNet visual wake words (MLPerf Tiny person detection) | n/a (the suite's reference model) [S5] | INT8 [A4] | One COCO-derived person or no-person image [S5] | One label [S5] | 1 (single stream) [S5] | Latency per inference | <= 2 ms [A10] | [S5][A4][A10] |
| WL-08 | Accuracy for WL-07 | MobileNet visual wake words (MLPerf Tiny) | n/a (the suite's reference model) [S5] | INT8 [A4] | One COCO-derived image [S5] | One label [S5] | 1 (single stream) [S5] | Top-1 accuracy | >= 80% top-1 [S5] | [S5][A4] |
| WL-09 | ISP: one 4MP sensor with two-exposure HDR, 3D noise reduction and tone mapping | ISP pipeline (black level, demosaic, HDR merge, 3DNR, tone mapping, colour, scaling) | n/a | 12-bit RAW in, 8-bit YUV 4:2:0 out [A11] | Two exposures of 2688 x 1520 RAW at 30 frames/s [A11] | One 2688 x 1520 YUV 4:2:0 frame per frame time [A11] | 1 sensor [A11] | Sustained ISP input pixel rate | >= 245 MPixel/s [A11] | [A11] |
| WL-10 | Main-stream recording and streaming | H.265 Main profile encoder (H.264 High as fallback) | n/a | 8-bit YUV 4:2:0 [A12] | 2688 x 1520 at 30 frames/s [A12] | H.265 bitstream, CBR or VBR [A12] | 1 stream [A12] | Encoded frames/s in real time | >= 30 frames/s [A12] | [S6][A12] |
| WL-11 | Sub-stream for mobile apps plus snapshots, concurrent with WL-10 | H.264 High encoder and JPEG encoder | n/a | 8-bit YUV 4:2:0 [A12] | 640 x 360 at 30 frames/s, plus one 2688 x 1520 JPEG per second [A12] | H.264 bitstream and JPEG images [A12] | 2 (sub-stream and JPEG) [A12] | Concurrent streams held in real time with WL-10 | >= 2 streams plus 1 JPEG/s [A12] | [S6][A12] |
| WL-12 | Whole-pipeline power: WL-09, WL-10, WL-11 and WL-01 at its target rate | Full camera pipeline | n/a | as in WL-01, WL-09 to WL-11 [A13] | One 4MP sensor [A13] | Main stream, sub-stream, detections [A13] | 1 camera [A13] | SoC typical power at 25 °C, in-package DRAM included | <= 1.0 W [A13] | [S7][S8][A13] |
| WL-13 | Battery doorbell wake to first encoded frame | Boot from standby, sensor start, ISP 3A settle, first H.265 frame | n/a | n/a | Wake event (PIR or button GPIO) [A14] | First encoded frame [A14] | 1 camera [A14] | Wake-to-first-frame latency | <= 500 ms [A14] | [A14] |
| WL-14 | Pilot tile, bit-exact NPU convolution slice (TTIHP27a) | One 3 x 3 convolution layer of a tiny person detector, INT8 with per-channel requantisation | 1,152 weights [A15] | INT8 weights and activations, INT24 accumulate [A15] | 16 x 16 x 8 activation tile [A15] | 16 x 16 x 16 activation tile [A15] | 1 [A15] | Bit-exact agreement with the golden model | 100% of output bytes [A16] | [A15][A16] |

## Metric definitions

- **Frames/s, NPU inference only:** completed inferences per second for one stream at batch 1, pre- and post-processing on other blocks excluded, at the stated input size; the convention of the RKNN and Hailo model-zoo tables S2 normalises to [A17].
- **mAP relative to FP32:** quantised COCO val2017 mAP divided by the FP32 reference mAP on the same model and resolution (MLPerf quality-target style).
- **Frames/s at the 90th-percentile SingleStream latency:** 1 ÷ the 90th-percentile early-stopping latency that MLPerf LoadGen reports in SingleStream [S4].
- **Latency per inference:** end-to-end time for one input, single stream.
- **Sustained ISP input pixel rate:** sensor pixels per second the ISP accepts with every enabled stage running, counting both HDR exposures.
- **Encoded frames/s in real time:** frames per second the encoder sustains with no dropped frame over a 60-second run at the stated resolution [A12].
- **SoC typical power:** average supply power of the SoC package (die plus in-package DRAM) at 25 °C ambient while the stated workloads run, sensor and Wi-Fi excluded [A13].
- **Wake-to-first-frame latency:** time from the wake GPIO edge to the first complete encoded frame in DRAM [A14].
- **Bit-exact agreement:** share of output bytes identical to the Python golden model's output.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-05, WL-06 | MLPerf Inference Edge, image classification, resnet50-v1.5 | rules read 2026-12-14 [S4] | Quality target 99% of FP32 (76.46%); SingleStream, MultiStream and Offline required [S4]; the frames/s target is ours [A9] |
| WL-01, WL-02 | None: MLPerf Inference Edge object detection uses YOLO11l on a 1,525-image COCO subset [S4], too large for a 1-TOPS camera SoC; WL-01 uses YOLO11n on COCO val2017 instead [S2][A6] | n/a | The 97% accuracy floor [A7] sits between MLPerf's 95% and 99% YOLO targets [S4] |
| WL-07, WL-08 | MLPerf Tiny, person detection (visual wake words) | v1.3 [S5] | Quality target 80% top-1, single stream; energy measurement optional [S5] |
| WL-10, WL-11 | No benchmark suite; ONVIF Profile T names H.264 and H.265 streaming, metadata streaming and bidirectional audio for IP devices [S6] | n/a | Targets are ours [A12] |

No camera SoC in the S1 notes publishes MLPerf results; S2 normalises vendor model-zoo numbers (frames/s on named models) instead [A17].

## Pilot workload

WL-14 is the only workload the pilot tile runs. The TTIHP27a tile carries 8 inputs, 8 outputs and 8 bidirectional pins [S9], so weights and activations are streamed in over a serial interface, the slice computes one 3 x 3 convolution layer with per-channel requantisation and ReLU, and the result is read back and compared with the Python golden model. It proves the MAC array, accumulator widths and the requantisation arithmetic bit-exact on IHP SG13G2; it does not prove production speed, ISP or codec function.

## Sources

- [S1] Ambarella, "CV25S Product Brief", November 2022, read 2026-12-14: example applications people counting, face recognition and licence-plate recognition. https://www.ambarella.com/wp-content/uploads/Ambarella_CV25S_Product_Brief.pdf
- [S2] Ultralytics, YOLO11 documentation, read 2026-12-14: YOLO11n at 640 px, 39.5 mAP50-95 on COCO val, 2.6 M parameters, 6.5 GFLOPs; AGPL-3.0 and Enterprise licences; released 2024-09-27. https://docs.ultralytics.com/models/yolo11/
- [S3] PyTorch torchvision, `ssdlite320_mobilenet_v3_large` model page, read 2026-12-14: box mAP 21.3 on COCO val2017, 3,440,060 parameters, 0.58 GFLOPS, input 320 x 320. https://docs.pytorch.org/vision/main/models/generated/torchvision.models.detection.ssdlite320_mobilenet_v3_large.html
- [S4] MLCommons, MLPerf inference rules (master branch), read 2026-12-14: Edge image classification ResNet50-v1.5 on ImageNet 224 x 224, quality 99% of FP32 (76.46%); object detection YOLO11l on a COCO 2017 subset of 1,525 images, quality 95% and 99% of FP32; SingleStream metric is the 90th-percentile early-stopping latency. https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc
- [S5] MLCommons, MLPerf Tiny page, read 2026-12-14: person detection (visual wake words) on COCO with a MobileNet, single stream, quality 80% top-1, latest version v1.3; energy optional. https://mlcommons.org/benchmarks/inference-tiny/
- [S6] ONVIF, Profile T page, read 2026-12-14: H.264 and H.265 video, imaging settings, motion and tampering events, metadata streaming, bidirectional audio, HTTPS streaming. https://www.onvif.org/profiles/profile-t/
- [S7] Texas Instruments, AM62A press release, 2023-03-15, read 2026-12-14: one to two cameras at less than 2 W. https://www.ti.com/about-ti/newsroom/news-releases/2023/2023-03-15-ti-unlocks-scalable-edge-ai-performance-in-smart-camera-applications-with-new-vision-processor-family.html
- [S8] Ambarella, CV72S press release, 2023-03-21, read 2026-12-14: "consumes less than 3W of power". https://investor.ambarella.com/node/14776
- [S9] Tiny Tapeout, ttihp-verilog-template `info.yaml`, read 2026-12-14: 8 inputs, 8 outputs, 8 bidirectional pins; a single tile is about 202 x 155 µm. https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- [S10] Project file `docs/product-research/competition/benchmarks.md`, version 0.1: BM-01 (Hailo-15L, YOLO11n, 146 frames/s), BM-05 (RV1126B, yolo11n INT8, 73.7 frames/s) and the per-TOPS view under Not comparable yet.

## Assumptions

- [A1] Scope from the concept brief: vision analytics only; retail counting and tracking on the CPU from WL-01 boxes; face and licence-plate recognition out of scope for targets.
- [A2] Product-manager choice: one permissively licensed detector row so the NPU is judged on a model customers can ship without an AGPL or enterprise licence.
- [A3] Engineering judgement on the hardware feature each use case stresses; S4 confirms with a performance model.
- [A4] Production numerics: INT8 weights and activations for every network row; INT16 allowed per layer where accuracy needs it (S3 decides).
- [A5] One detection stream per camera, batch 1, on the main stream downscaled to the model input.
- [A6] Target set by the product manager. S1 set 15 frames/s (detection on every second frame of a 30 frames/s stream); S2 raised it to 20 frames/s because the published YOLO11n results reach about 21 to 25 frames/s per stated peak TOPS (Hailo-15L 146 frames/s at 7 TOPS; RV1126B 73.7 frames/s at a sparse 3.0 TOPS) [S10], so 15 frames/s at 1.0 TOPS would trail the class. Sanity check: YOLO11n needs 6.5 GFLOPs per frame [S2], so 20 frames/s needs 6.5 x 20 = 130 GOPS, about 13% of a 1.0 TOPS INT8 peak.
- [A7] Accuracy floor set by the product manager at 97% of FP32 for small detectors after INT8 quantisation, between the 95% and 99% MLPerf YOLO targets [S4]; S2 checks it against published quantised results.
- [A8] Target set by the product manager: 30 frames/s for the 0.58-GFLOPS SSDLite model [S3], 30 x 0.58 = 17.4 GOPS, under 2% of a 1.0 TOPS peak.
- [A9] Target set by the product manager: 25 frames/s on ResNet50-v1.5; at about 8.2 GOPS per 224 x 224 image (2 operations per multiply-accumulate on about 4.1 G multiply-accumulates; the 4.1 G figure is recalled from the model's published size, not re-read in this run) it needs about 205 GOPS, about 21% of a 1.0 TOPS peak.
- [A10] Target set by the product manager for a pre-filter that runs at each motion event: 2 ms per inference on the NPU.
- [A11] ISP operating point from the MVP scope: 2688 x 1520 x 30 frames/s x 2 exposures = 245.1 MPixel/s; 12-bit RAW in, YUV 4:2:0 out.
- [A12] Encode operating point chosen by the product manager: H.265 main stream 2688 x 1520 at 30 frames/s; H.264 sub-stream 640 x 360 at 30 frames/s; one 4MP JPEG snapshot per second; real time means no dropped frame over 60 s. Bitrate targets are set in S3.
- [A13] Power target chosen by the product manager: 1.0 W typical for the package at 25 °C, half the "less than 2 W" of the 1-TOPS reference [S7] and a third of the "less than 3 W" of the 5 nm mainstream reference [S8]. S3 splits it in the PPA budget.
- [A14] Doorbell target chosen by the product manager: 500 ms from the wake edge to the first encoded frame, so a visitor pressing the button is on video before they turn away; S3 sets the standby state that makes it possible.
- [A15] Pilot slice sized by the product manager to fit a TTIHP27a tile project: 3 x 3 kernel, 8 input and 16 output channels (3 x 3 x 8 x 16 = 1,152 weights, held with a three-row line buffer in one 2 KB SRAM), a 16 x 16 activation tile streamed in and out, INT8 operands with 24-bit accumulators. The tile fit in the NRE model gives a 4x4-tile project for it.
- [A16] Method: the pilot passes only on exact agreement of every output byte with the golden model.
- [A17] Measurement convention assumed for model-zoo comparisons: NPU inference only, batch 1, pre- and post-processing excluded; S2 records each source's own convention.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: vision use-case catalogue with detection, ISP, encode, power, doorbell wake and pilot rows |
| 0.2 | 2026-12-14 | product-manager | WL-14 pilot slice reduced to 8 input and 16 output channels so its weights and line buffer fit one 2 KB IHP SRAM (tile fit in the NRE model) |
| 0.3 | 2026-12-14 | product-manager | S2: WL-01 detection target raised from 15 to 20 frames/s from the S2 benchmark evidence (BM-01, BM-05) |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G1 (auto) |
