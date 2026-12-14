# Workload catalogue: AVS-1 automotive front-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-WORKLOAD-CATALOGUE | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source below is dated on or before it. This is a vision SoC, so the catalogue is a use-case catalogue in the Workload table format: Model is the network or pixel pipeline, Params the weights, Seq in and Seq out the input and output sizes, Batch the frames or crops per inference.

## Scope

- **Covered.** The pursued idea IDEA-01, a single-front-camera SoC for entry L2 and single-camera L2+: vehicle, pedestrian and cyclist detection for automatic emergency braking (AEB), lane detection for lane keeping, traffic-sign classification for intelligent speed assistance (ISA), the end-to-end worst-case perception latency, the image pipeline of one HDR camera, one MLPerf-aligned vision row for comparing competitors, and the pilot tile's bit-exact and safety-mechanism workloads.
- **Automotive operating conditions.** Every production row is held over the AEC-Q100 Grade 2 range, -40 °C to +105 °C ambient [S10], and is measured at worst-case process and temperature, not typical. Safety-relevant rows state the ASIL they carry into S3 and use a worst-case (99.9th-percentile) latency, as MLPerf Automotive does [S6]. The ASIL per function is the starting assumption of this catalogue [A15]; the Tier-1's hazard analysis confirms it.
- **Safety context per function [A15].** AEB detection (WL-01 to WL-03, WL-08): ASIL B, because a missed or phantom brake can injure; FMVSS No. 127 requires AEB for vehicles up to 62 mph and pedestrians up to 45 mph, in daylight and darkness [S11]. Lane detection (WL-04, WL-05): ASIL B. Traffic-sign classification (WL-06, WL-07): QM to ASIL A, because the driver keeps control of speed and EU speed assistance warns rather than brakes [S12]. Image pipeline (WL-09): inherits ASIL B from its consumers.
- **Classes left out.** Language models, speech, translation and keyword spotting (no front-camera function needs them); surround view, parking, driver monitoring and 3D bird's-eye-view perception (outside the single-front-camera brief; MLPerf Automotive's BEVFormer task uses six cameras [S7]); video recording.
- **Licences.** YOLOX is Apache-2.0 [S1] and Ultra-Fast-Lane-Detection is MIT [S2], both usable in a product demo. Ultralytics YOLO11 is AGPL-3.0 or an enterprise licence [S13], so it is used only as a comparison point, never in a shipped demo.
- **Feature pressure.** CNN convolution data reuse and an INT8 MAC array (WL-01, WL-04); deterministic memory bandwidth and quality-of-service so the 99.9th-percentile latency [S6] holds (WL-03); a multi-exposure HDR image pipeline (WL-09); lockstep, ECC and self-test diagnostics around the datapath (WL-12, WL-13).

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Vehicle, pedestrian and cyclist detection for AEB (IDEA-01; ASIL B; Grade 2) | YOLOX-S | 9.0M [S1] | INT8 weights and activations [A1] | 640 x 640 frame resized from the 2048 x 1280 camera [S1][S9] | Boxes for up to 100 objects [A2] | 1 frame [A2] | Frames/s | >= 30 frames/s [A3] | [S1][S9][A1][A2][A3] |
| WL-02 | Detection accuracy for WL-01 | YOLOX-S | 9.0M [S1] | INT8 weights and activations [A1] | 640 x 640 COCO val2017 image [S1] | Boxes and classes [S1] | 1 frame [A2] | mAP 0.5:0.95 relative to the FP32 model | >= 99% of FP32 (FP32 reference 40.5 mAP) [S1][A4] | [S1][A1][A4] |
| WL-03 | Worst-case perception latency for AEB, camera frame to object and lane list (ASIL B) | Pipeline of WL-09, WL-01, WL-04 and WL-06 | n/a (pipeline) | INT8 networks [A1] | One 2048 x 1280 RAW frame [S9] | Object and lane list [A2] | 1 frame [A2] | 99.9th-percentile latency | <= 50 ms [A5] | [S6][S9][A1][A2][A5] |
| WL-04 | Lane detection for lane keeping (IDEA-01; ASIL B; Grade 2) | Ultra-Fast-Lane-Detection, ResNet-18 backbone | 11.7M backbone [S4] | INT8 weights and activations [A1] | 288 x 800 frame [A6] | Points for up to 4 lanes [A6] | 1 frame [A2] | Frames/s | >= 30 frames/s [A3] | [S2][S4][A1][A3][A6] |
| WL-05 | Lane accuracy for WL-04 | Ultra-Fast-Lane-Detection, ResNet-18 backbone | 11.7M backbone [S4] | INT8 weights and activations [A1] | CULane test image [S2] | Lane points [S2] | 1 frame [A2] | CULane F1 relative to the FP32 model | >= 99% of FP32 (FP32 reference 69.7) [S2][A4] | [S2][S4][A1][A4] |
| WL-06 | Traffic-sign classification for speed assistance (IDEA-01; QM to ASIL A) | Compact sign CNN, 3 conv and 2 dense layers, trained on GTSRB | <= 0.3M [A7] | INT8 weights and activations [A1] | 32 x 32 RGB sign crop [S5][A7] | One of 43 classes [S5] | 10 crops per frame [A7] | Crops/s | >= 300 crops/s [A7] | [S5][A1][A7] |
| WL-07 | Sign accuracy for WL-06 | Compact sign CNN | <= 0.3M [A7] | INT8 weights and activations [A1] | GTSRB test image, 15 x 15 to 250 x 250 resized to 32 x 32 [S5] | One of 43 classes [S5] | 1 crop [A7] | Top-1 accuracy | >= 98.84% (GTSRB human performance) and >= 99% of FP32 [S5][A4] | [S5][A1][A4] |
| WL-08 | Pedestrian and cyclist recall in darkness for pedestrian AEB (ASIL B) | YOLOX-S, person and cyclist classes | 9.0M [S1] | INT8 weights and activations [A1] | 640 x 640 night frame from the project validation set [A8] | Boxes [A8] | 1 frame [A2] | Recall at IoU 0.5 relative to the FP32 model | >= 99% of FP32 [A4][A8] | [S1][S11][A4][A8] |
| WL-09 | Image pipeline of one HDR front camera (ASIL B by inheritance) | Multi-exposure HDR merge, demosaic, denoise, tone map, scaler | n/a (fixed-function) | 12-bit RAW in, 8-bit YUV out [A9] | 2048 x 1280 RAW, up to 3 exposures [S9][A9] | 2048 x 1280 YUV plus a 640 x 640 scaled copy [A9] | 1 camera [A9] | Pixel throughput | >= 78.6 MPixel/s (2048 x 1280 x 30) [S9][A3] | [S9][A3][A9] |
| WL-10 | Image classification, MLPerf Inference Edge alignment | ResNet50-v1.5 (MLPerf resnet50-v1.5) | n/a (the suite's reference model) [S8] | INT8 weights and activations [A1] | 224 x 224 ImageNet image [S8] | One label [S8] | 1 (SingleStream) [S8] | Frames/s | >= 60 frames/s [A10] | [S8][A1][A10] |
| WL-11 | Classification accuracy for WL-10 | ResNet50-v1.5 (MLPerf resnet50-v1.5) | n/a (the suite's reference model) [S8] | INT8 weights and activations [A1] | 224 x 224 ImageNet image [S8] | One label [S8] | 1 (SingleStream) [S8] | Top-1 accuracy relative to FP32 | >= 99% of FP32 [A4] | [S8][A1][A4] |
| WL-12 | Pilot tile: bit-exact INT8 convolution of the sign CNN's first layer (TTGF27a) | Sign CNN layer 1: 3 x 3 kernels, 3 input and 8 output channels | 216 weights and 8 biases [A11] | INT8 weights and activations, 24-bit accumulators [A11] | 16 x 16 x 3 crop tile [A11] | 14 x 14 x 8 feature map [A11] | 1 tile [A11] | Bit-exact agreement with the golden model | 100% of output words [A12] | [A11][A12] |
| WL-13 | Pilot tile: safety-mechanism fault-injection campaign | Lockstep comparator and SECDED ECC of the pilot datapath | n/a (test pattern set) | n/a (injected faults) [A13] | Single-bit faults injected in the buffers and the lockstep datapath [A13] | Error flags on the tile outputs [A13] | 1 campaign [A13] | Injected faults detected, and buffer faults corrected | 100% of injected faults [A13] | [A13] |

## Metric definitions

- **Frames/s:** completed frames per second at the stated input size and batch, measured end to end on the chip, at Grade 2 worst-case temperature [S10].
- **Crops/s:** sign crops classified per second.
- **99.9th-percentile latency:** the latency that 99.9% of frames do not exceed, from the last camera line of the frame entering the SoC to the object and lane list leaving it; MLPerf Automotive reports the same percentile [S6].
- **Accuracy relative to FP32:** the INT8 score divided by the FP32 model's score on the same dataset, in the MLPerf quality-target style [S6].
- **Recall at IoU 0.5:** detected ground-truth pedestrians and cyclists divided by all of them, a match needing an intersection over union of at least 0.5, the usual detection-matching threshold [A4].
- **Pixel throughput:** pixels per second the image pipeline processes for one camera, all exposures merged.
- **Bit-exact agreement:** every output word of the RTL, netlist or pilot silicon equals the golden model's output.
- **Injected faults detected:** share of injected single-bit faults that raise the tile's error flag, and for buffer faults are corrected by ECC, within the pilot's fault-handling interval.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-01, WL-03 | MLPerf Automotive, 2D object detection (SSD, ResNet50 backbone, Cognata) | v0.5 [S6] | Quality 99.9% of FP32 [S6]; one 3840 x 2160 image per query and a 15 frames/s Constant Stream [S7]; reports the 99.9th-percentile latency [S6]. The MVP's 2.6 MP camera [S9] sits below the task's 8 MP input, so WL-01 is our own row at the MVP resolution and WL-03 borrows the latency percentile [A5] |
| WL-10, WL-11 | MLPerf Inference Edge, image classification, resnet50-v1.5 | v6.1 [S8] | Kept so S2 can compare vendor ResNet-50 claims; the frames/s target is ours [A10] |
| WL-01 (comparison only) | MLPerf Inference Edge, object detection, yolo v11 on the COCO safe subset | v6.1 [S8] | Uses YOLO11 [S8], whose licence is AGPL-3.0 or enterprise [S13]; WL-01 uses YOLOX-S under Apache-2.0 [S1] instead |
| WL-06, WL-07 | No benchmark suite covers traffic signs; GTSRB is the public dataset [S5] | n/a | Human performance 98.84% and the best IJCNN 2011 entry 99.46% [S5] bound the accuracy target |

## Pilot workload

WL-12 and WL-13 are the only workloads the TTGF27a pilot runs. The pilot tile has 8 input, 8 output and 8 bidirectional pins [S14], so weights and activations stream in from the Tiny Tapeout devkit's microcontroller and results stream out; no camera or DRAM is attached. WL-12 proves the INT8 multiply-accumulate, requantisation and ReLU numerics bit-exact against the Python golden model; WL-13 proves that the lockstep comparator flags every injected datapath fault and that SECDED ECC corrects every injected single-bit buffer fault. Speed on the pilot is reported but carries no product target [A12].

## Sizing check

The production engine is sized from the per-frame work of the networks that run on every frame [A14]:

| Network | Operations per frame | At 30 frames/s |
| --- | --- | --- |
| YOLOX-S at 640 x 640 (WL-01) | 26.8 G [S1][A14] | 0.80 T/s [S1][A3][A14] |
| Ultra-Fast-Lane-Detection, ResNet-18 at 288 x 800 (WL-04) | 16.6 G [S4][A6][A14] | 0.50 T/s [S4][A3][A6][A14] |
| Sign CNN, 10 crops (WL-06) | 0.4 G [A7][A14] | 0.01 T/s [A3][A7][A14] |
| **Total** | **43.8 G [S1][S4][A6][A7][A14]** | **1.31 T/s [S1][S4][A3][A6][A7][A14]** |

At a sustained utilisation of 40% [A14], 1.31 tera-operations per second needs about 3.3 TOPS of peak INT8 compute [A14], so the MVP's 4 TOPS leaves about 20% headroom [A14]. For comparison, a TI TDA4VM (8 TOPS) runs a YOLOX-S-lite network at 640 x 640 in 11.50 ms [S15], which is about 29% utilisation by the same arithmetic [S1][S15][A14]: the 40% target is a stretch that S4's performance model must confirm. Weights of the three networks total about 21 MB at INT8 [S1][S4][A7][A14], more than on-chip SRAM can hold, so they stream from LPDDR4 every frame: about 0.6 GB/s for weights at 30 frames/s [A14], within a 32-bit LPDDR4 interface (the TDA4VM measured 2.49 GB/s of total DDR traffic for its YOLOX-S-lite demo at 30 frames/s [S15]).

## Sources

- [S1] Megvii, YOLOX repository README, read 2026-12-14 (stored copy of 2026-11-14): YOLOX-s at 640: 40.5 mAP (val 0.5:0.95), 9.0 M parameters, 26.8 GFLOPs; YOLOX-Nano and Tiny at 416; Apache-2.0 licence. https://github.com/Megvii-BaseDetection/YOLOX
- [S2] cfzd, Ultra-Fast-Lane-Detection repository README, read 2026-12-14: ResNet-18 models; CULane metric 68.4 (paper) and 69.7 (repository); TuSimple 95.87 and 95.82; 306 and 324 FPS on a GTX 1080Ti; MIT licence. https://github.com/cfzd/Ultra-Fast-Lane-Detection
- [S3] Qin, Wang and Li, "Ultra Fast Structure-aware Deep Lane Detection", arXiv:2004.11757, submitted 2020-04-24, read 2026-12-14: a light-weight version reaches 300+ frames per second. https://arxiv.org/abs/2004.11757
- [S4] PyTorch, torchvision `resnet18` documentation, read 2026-12-14: IMAGENET1K_V1 weights, 11,689,512 parameters, 1.81 GFLOPS, acc@1 69.758. https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html
- [S5] German Traffic Sign Benchmarks (GTSRB), repository page, read 2026-12-14: 43 classes, more than 50,000 images, sizes 15 × 15 to 250 × 250 pixels; human performance 98.84%, best IJCNN 2011 entry 99.46%. https://github.com/houbensebastian/GermanTrafficSignBenchmarks
- [S6] MLCommons, MLPerf Automotive benchmark page (v0.5), read 2026-12-14 (page last modified 2025-09-04): 2D object detection (SSD) and 2D semantic segmentation (DeepLabv3+) on Cognata at 99.9% of FP32, 3D detection (BEVFormer-tiny) on nuScenes at 99% of FP32; Single Stream and Constant Stream; 99.9th-percentile latency reported. https://mlcommons.org/benchmarks/mlperf-automotive/
- [S7] MLCommons, "MLPerf Automotive", arXiv:2510.27065, October 2025, read 2026-12-14: SSD and DeepLabv3+ take one 3840 × 2160 image per query; BEVFormer-tiny six 800 × 450 images; Constant Stream at 15 FPS for SSD and DeepLabv3+. https://arxiv.org/html/2510.27065v1
- [S8] MLCommons, inference repository README (v6.1 benchmark table), read 2026-12-14: resnet50-v1.5 on imagenet2012 and yolo v11 on the COCO safe subset, both in the edge category. https://github.com/mlcommons/inference
- [S9] onsemi, AR0233AT product brief (DigiKey copy), read 2026-12-14: 2048 × 1280 active pixels, 2.6 MP, 60 fps at 1080p, more than 140 dB HDR, 4-lane MIPI CSI-2, ASIL-B safety design. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7169/AR0233AT-3688810.pdf
- [S10] All About Circuits, "What Designers Should Know About AEC-Q100", 2020-05-29, read 2026-12-14: Grade 2 covers -40 °C to 105 °C. https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/
- [S11] NHTSA, FMVSS No. 127 final-rule press release, 2024-04-29, read 2026-12-14: AEB avoids a vehicle ahead up to 62 mph, brakes for pedestrians up to 45 mph, in daylight and darkness. https://www.nhtsa.gov/press-releases/nhtsa-fmvss-127-automatic-emergency-braking-reduce-crashes
- [S12] European Commission, "Mandatory drivers assistance systems expected to help save over 25,000 lives by 2038", 2024-07-05, read 2026-12-14: intelligent speed assistance, lane keeping and automated braking mandatory for new vehicles from 7 July 2024. https://single-market-economy.ec.europa.eu/news/mandatory-drivers-assistance-systems-expected-help-save-over-25000-lives-2038-2024-07-05_en
- [S13] Ultralytics, YOLO11 documentation, read 2026-12-14: YOLO11s 9.4 M parameters and 21.6 B FLOPs, YOLO11l 25.3 M and 87.2 B at 640; AGPL-3.0 or Enterprise licence. https://docs.ultralytics.com/models/yolo11/
- [S14] Tiny Tapeout, `ttgf-verilog-template` `info.yaml`, read 2026-12-14 (stored copy of 2026-09-30): 8 input, 8 output and 8 bidirectional pins per design. https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml
- [S15] Texas Instruments, Processor SDK Linux for Edge AI 08.05.00 (TDA4VM) performance page, read 2026-12-14: ONR-OD-8220-yolox-s-lite-mmdet-coco-640x640 inference time 11.50 ms at a 30.83 fps capture rate, DDR total bandwidth 2485 MB/s. https://software-dl.ti.com/jacinto7/esd/processor-sdk-linux-sk-tda4vm/08_05_00/exports/docs/datasheet.html

- [S16] Texas Instruments, SPRACZ2 application note (TDA4VM, TDA4VM-Q1), August 2022, read 2026-12-14: ResNet-50 at 162 FPS (20.29 FPS/TOPS) and SSD MobileNet-V1 at 385 FPS (48.08 FPS/TOPS) on TDA4VM. https://www.ti.com/document-viewer/lit/html/SPRACZ2/GUID-116AAD0C-5B72-44BE-B2BD-749DA179FA88

## Assumptions

- [A1] Production numerics: INT8 weights and activations for every network, with per-channel quantisation; S4 numerics work confirms the accuracy rows.
- [A2] Operating point: batch 1 per camera frame (latency-bound real-time vision), up to 100 objects per frame in the output list.
- [A3] Frame rate 30 frames/s: the camera rate the product team sets for AEB and lane keeping on one front camera; the AR0233AT sensor supports it [S9].
- [A4] Accuracy targets: INT8 within 1% of the FP32 model (at least 99% of FP32), in the MLPerf quality-target style; MLPerf Automotive's 99.9% target [S6] is tighter and is not required of the MVP.
- [A5] Worst-case perception latency 50 ms at the 99.9th percentile: about 1.5 frame periods at 30 frames/s, set by the product team as the chip's share of the AEB reaction budget; the Tier-1's hazard analysis and FTTI confirm it in S3.
- [A6] Lane-model input 288 × 800 and up to 4 lanes: the Ultra-Fast-Lane-Detection operating point the product team adopts; operations scale from the 224 × 224 torchvision figure [S4] by (288 × 800) ÷ (224 × 224) ≈ 4.59.
- [A7] Sign CNN: an in-house network of 3 convolution and 2 dense layers with at most 0.3 million parameters, about 0.04 G operations per 32 × 32 crop, up to 10 sign candidates per frame (300 crops/s at 30 frames/s); designed in S4.
- [A8] Night pedestrian validation set: a project-owned set of night-time front-camera frames with pedestrians and cyclists, to be built with a Tier-1 partner; no public dataset with the needed licence was selected in S1.
- [A9] Image pipeline: 12-bit RAW input, up to 3 exposures merged for HDR, 8-bit YUV 4:2:0 output plus one scaled copy for the networks; one camera.
- [A10] ResNet50-v1.5 frames/s target 60 (raised from 35 in version 0.1 after S2): the TDA4VM's published 162 frames/s at 8 TOPS [S16] scaled to the MVP's 4 TOPS is 81 frames/s; 60 frames/s (15 frames/s per TOPS) allows for the MVP's 2 MB on-chip SRAM against the TDA4VM's 8 MB and its 75% LPDDR4 data rate. S4's performance model confirms it.
- [A11] Pilot layer: the first convolution of the sign CNN on a 16 × 16 × 3 crop tile, 3 × 3 kernels and 8 output channels (216 weights and 8 biases), INT8 with 24-bit accumulators, sized to stream through the pilot tile's pins [S14].
- [A12] Method: the pilot passes only on exact agreement with the golden model; pilot speed is reported, not targeted.
- [A13] Pilot fault-injection campaign: single-bit faults injected through a test-mode port into every buffer word and every lockstep datapath register; passes only if all are flagged and all buffer faults are corrected.
- [A14] Sizing arithmetic: YOLOX reports 26.8 GFLOPs at 640 [S1], counted here as operations; torchvision's 1.81 GFLOPS for ResNet-18 [S4] is counted as multiply-accumulates, so operations = 2 × 1.81 G × 4.59 ≈ 16.6 G; sign CNN 10 × 0.04 G = 0.4 G. Peak needed = 1.31 T/s ÷ 0.40 utilisation ≈ 3.3 TOPS. Utilisation of the TDA4VM = (26.8 G × 1000 ÷ 11.50 ms) ÷ 8 TOPS ≈ 29%, using YOLOX-S operations for the lite variant. Weight bytes = 9.0 M + 11.7 M + 0.3 M ≈ 21 M at one byte each; × 30 frames/s ≈ 0.63 GB/s.
- [A15] ASIL per function (AEB and lane detection ASIL B, sign classification QM to ASIL A): the product team's starting assumption from the front-camera class, where the market's front-camera SoCs are rated ASIL B to ASIL C; the Tier-1's hazard analysis and risk assessment sets the final values.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: AEB detection, lane, sign, latency, image-pipeline, MLPerf-aligned and pilot workloads with targets and ASIL context; sizing check |
| 0.2 | 2026-12-14 | product-manager | S2 update: WL-10 ResNet50-v1.5 target raised from 35 to 60 frames/s after normalising the TDA4VM's published ResNet-50 result per TOPS |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
