# Workload catalogue: Lynx open inference accelerator

**Project:** lynx
**Revision:** r1
**Date:** 2026-12-14 (workload choices as of the 2017 concept year)
**Status:** Draft
**Owner:** product-manager

## Scope

- Covers IDEA-01 (open IP, smallest configuration for IoT SoCs) and IDEA-05 (FPGA reference platform). The product runs convolutional networks for image classification and detection; inference only (brief).
- This file uses the Workload table as a CNN use-case catalogue. Decoder LLM, encoder, speech and translation rows are out of scope: the brief names only image classification and detection networks.
- Input and output sizes go in the `Seq in` and `Seq out` columns (image tensor in, result tensor out).
- Model sizes and operation counts come from the original papers and are recalled, not re-fetched in this run (web budget spent on competitor and market evidence); they are tagged `[A#]` until S2 or S3 re-reads them.

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | IoT camera image classification (IDEA-01) | MobileNet v1, 224, width 1.0 | 4.2M [A1] | INT8 weights and activations [A2] | 224x224x3 image [A1] | 1000-class vector [A1] | 1 [A3] | Frames/s | >= 30 frames/s [A4] | [A1][A2][A3][A4] |
| WL-02 | Accuracy for WL-01 | MobileNet v1, 224, width 1.0 | 4.2M [A1] | INT8 weights and activations [A2] | 224x224x3 image [A1] | 1000-class vector [A1] | 1 [A3] | ImageNet top-1 relative to FP32 | >= 99% of FP32 [A5] | [A1][A2][A5] |
| WL-03 | Reference classification network (IDEA-01) | ResNet-50 | 25.6M [A1] | INT8 weights and activations [A2] | 224x224x3 image [A1] | 1000-class vector [A1] | 1 [A3] | Frames/s | >= 5 frames/s [A4] | [A1][A2][A3][A4] |
| WL-04 | Accuracy for WL-03 | ResNet-50 | 25.6M [A1] | INT8 weights and activations [A2] | 224x224x3 image [A1] | 1000-class vector [A1] | 1 [A3] | ImageNet top-1 relative to FP32 | >= 99% of FP32 [A5] | [A1][A2][A5] |
| WL-05 | Smart-camera object detection (IDEA-01) | Tiny YOLOv2 (VOC) | 16M [A1] | INT8 weights and activations [A2] | 416x416x3 image [A1] | 13x13x125 grid [A1] | 1 [A3] | Frames/s | >= 5 frames/s [A4] | [A1][A2][A3][A4] |
| WL-06 | Accuracy for WL-05 | Tiny YOLOv2 (VOC) | 16M [A1] | INT8 weights and activations [A2] | 416x416x3 image [A1] | 13x13x125 grid [A1] | 1 [A3] | VOC2007 mAP relative to FP32 | >= 98% of FP32 [A5] | [A1][A2][A5] |
| WL-07 | Battery and thermal budget for WL-01 (IDEA-01) | MobileNet v1, 224, width 1.0 | 4.2M [A1] | INT8 weights and activations [A2] | 224x224x3 image [A1] | 1000-class vector [A1] | 1 [A3] | Inferences/J at the IP boundary | >= 300 inferences/J [A6] | [A1][A2][A6] |
| WL-08 | Shared-DRAM traffic for WL-01 (IDEA-01) | MobileNet v1, 224, width 1.0 | 4.2M [A1] | INT8 weights and activations [A2] | 224x224x3 image [A1] | 1000-class vector [A1] | 1 [A3] | DRAM bytes moved per frame | <= 20 MB per frame [A7] | [A1][A2][A7] |
| WL-09 | Pilot: FPGA reference platform, bit-exact small CNN (IDEA-05) | LeNet-5 | 60K [A1] | INT8 [A8] | 28x28x1 image [A1] | 10-class vector [A1] | 1 [A8] | Bit-exact agreement with the golden model | 100% of outputs [A9] | [A1][A8][A9] |

## Metric definitions

- **Frames/s:** completed inferences per second for one stream at batch 1 [A3], from input in DRAM to result in DRAM, host scheduling included.
- **Accuracy relative to FP32:** the INT8 score divided by the FP32 reference score on the named dataset (ImageNet ILSVRC-2012 validation for classification, VOC2007 test for detection).
- **Inferences/J:** completed inferences divided by the energy of the accelerator IP (logic and its SRAM) over the run; DRAM and host energy excluded and stated separately.
- **DRAM bytes per frame:** bytes read plus written by the accelerator on its memory port for one inference.
- **Bit-exact agreement:** every output word of the RTL on FPGA equals the golden model's output.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-01 to WL-04 | ImageNet ILSVRC-2012 validation, top-1 | n/a | No industry inference benchmark suite with run rules existed in 2017 [A10]; vendors quoted AlexNet, GoogLeNet and Inception results under their own conditions |
| WL-05, WL-06 | PASCAL VOC2007 test, mAP | n/a | Detection network chosen for the IoT camera use case [A4] |
| WL-09 | Golden-model regression | n/a | The project's own bit-exact test |

## Sizing check

Multiply-adds per frame: MobileNet v1 about 0.569 G [A1], ResNet-50 about 3.86 G [A1], Tiny YOLOv2 about 3.49 G [A1]. Sustained compute needed at the targets: 30 frames/s × 0.569 G = 17.1 GMAC/s [A1][A4]; 5 frames/s × 3.86 G = 19.3 GMAC/s [A1][A4]; 5 frames/s × 3.49 G = 17.5 GMAC/s [A1][A4]. The ResNet-50 row sets the floor of about 19.3 GMAC/s [A1][A4]. INT8 weights of MobileNet are about 4.2 MB per frame if streamed once [A1][A2], inside the WL-08 traffic cap of 20 MB [A7].

## Pilot workload

WL-09 is the only workload the pilot runs. The pilot is the FPGA reference platform [A11]: the RTL and the Linux driver run LeNet-5 end to end and match the golden model bit for bit. It proves the data path, the driver and the compiler flow, not ASIC speed or power.

## Sources

None fetched for this file; the web budget for the run went to competitor and market evidence. Paper values are listed as assumptions below.

## Assumptions

- [A1] Model sizes, input and output shapes and multiply-add counts recalled from the MobileNets paper (arXiv:1704.04861), the ResNet paper (arXiv:1512.03385), the YOLO9000 paper and darknet model files (Tiny YOLOv2), and LeCun et al. 1998 (LeNet-5); re-read in S3 before targets freeze.
- [A2] Production numerics: INT8 weights and activations with per-layer scaling, the cheapest precision that keeps CNN accuracy; to confirm in S3.
- [A3] Batch 1: one camera stream, latency matters more than throughput.
- [A4] Frame-rate targets set by the product manager for IoT cameras: 30 frames/s classification for live video, 5 frames/s for heavier classification and for event detection.
- [A5] Accuracy loss budget for INT8 against FP32 set by the product manager.
- [A6] Energy target: 30 frames/s at no more than 100 mW of accelerator power, so 300 inferences/J.
- [A7] DRAM traffic cap so the accelerator stays well inside a share of a low-cost LPDDR interface shared with the host.
- [A8] Pilot numerics and batch equal the production ones at small scale.
- [A9] Method: the pilot passes only on exact agreement with the golden model.
- [A10] MLPerf Inference started after the concept year; recalled, not verified in this run.
- [A11] FPGA reference platform as the pilot, see ideation.md assumption on the pilot form.
