# Workload catalogue: Otter open accelerator

**Project:** vta
**Revision:** r1
**Date:** 2026-12-14 (analysis as of the brief's concept year, 2018)
**Status:** Draft
**Owner:** product-manager

## Scope

- Covers IDEA-01 (open accelerator with compiler stack) and IDEA-02 (teaching kit). The brief's success test is real convolutional networks compiled and run end to end on the FPGA board with a measurable speedup over its embedded CPU, so this is a use-case catalogue of convolutional networks rather than NLP workloads. Speech and translation (IDEA-07) are parked; on-device language models are not a workload at the concept date.
- For convolutional networks, `Params` holds the compute per image (the source gives operations, not parameters), `Seq in` the input image shape and `Seq out` the output.
- Retargetability and the workstation simulator are use cases too, because the brief lists them as success criteria; their metric is pass or bit-exact agreement.

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | End-to-end ImageNet classification on the board (IDEA-01) | ResNet-18 | 1.8 GFLOPs per image [S1] | INT8 weights and activations, 32-bit accumulation [A1] | 224x224x3 image [S1] | 1000 class scores | 1 | Speedup of end-to-end latency over the board's CPU running the same compiled model | >= 3x [A2] | [S1][A1][A2] |
| WL-02 | Offloaded convolution layers of WL-01 | ResNet-18 convolution layers | 1.8 GFLOPs per image [S1] | INT8 [A1] | 224x224x3 image [S1] | feature maps | 1 | Speedup of the convolution layers over the board's CPU | >= 10x [A3] | [S1][A1][A3] |
| WL-03 | Absolute latency of WL-01 | ResNet-18 | 1.8 GFLOPs per image [S1] | INT8 [A1] | 224x224x3 image [S1] | 1000 class scores | 1 | Latency per image, end to end on the board | <= 500 ms [A5] | [S1][A1][A5] |
| WL-04 | Accuracy of WL-01 after INT8 quantisation | ResNet-18 | 1.8 GFLOPs per image [S1] | INT8 [A1] | 224x224x3 image [S1] | 1000 class scores | 1 | Top-1 accuracy relative to the FP32 reference (FP32 top-1 error 27.88% [S1]) | >= 99% of FP32 [A4] | [S1][A1][A4] |
| WL-05 | Deeper network on the board (IDEA-01) | ResNet-34 | 3.6 GFLOPs per image [S1] | INT8 [A1] | 224x224x3 image [S1] | 1000 class scores | 1 | Speedup of end-to-end latency over the board's CPU | >= 3x [A2] | [S1][A1][A2] |
| WL-06 | Bottleneck network coverage (IDEA-01) | ResNet-50 | 3.8 GFLOPs per image [S1] | INT8 [A1] | 224x224x3 image [S1] | 1000 class scores | 1 | Compiles and runs end to end without hand-written kernels | pass [A6] | [S1][A1][A6] |
| WL-07 | Retarget the accelerator parameters (IDEA-01, IDEA-02) | ResNet-18 | 1.8 GFLOPs per image [S1] | INT8 [A1] | 224x224x3 image [S1] | 1000 class scores | 1 | Parameter sets compiled and run with no compiler source change | >= 2 parameter sets [A7] | [S1][A7] |
| WL-08 | Workstation simulator agreement (IDEA-02) | ResNet-18 | 1.8 GFLOPs per image [S1] | INT8 [A1] | 224x224x3 image [S1] | 1000 class scores | 1 | Bit-exact agreement of simulator and board outputs | 100% of outputs [A8] | [S1][A8] |
| WL-09 | First board build, bit-exact single layer (pilot) | One ResNet-18 3x3 convolution layer | n/a | INT8 [A1] | 56x56x64 feature map [S1] | 56x56x64 feature map [S1] | 1 | Bit-exact agreement with the golden model | 100% of outputs [A9] | [S1][A1][A9] |

## Metric definitions

- **Speedup over the board's CPU:** CPU-only latency of the same compiled model on the board's ARM cores divided by the latency with the accelerator, at batch one, measured through the compiler's RPC workflow.
- **Latency per image:** time from input image in DRAM to class scores in DRAM.
- **Accuracy relative to reference:** quantised top-1 accuracy divided by the FP32 reference top-1 accuracy on the ImageNet validation set.
- **Bit-exact agreement:** every output value of the board equals the simulator's or golden model's value.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-01 to WL-06 | ImageNet classification with ResNet [S1] | n/a | MLPerf has no published inference round at the concept date [A11]; the comparison basis is the board's own CPU, as the brief states |

## Sizing check

- ResNet-18 needs about 1.8 × 10^9 operations per image [S1], counted as multiply-adds in the source's convention [A10].
- The board's FPGA has 220 DSP slices [S2]. At one INT8 multiply-add per DSP slice per cycle and 100 MHz [A12], DSP-only compute is about 22 × 10^9 multiply-adds per second [A12], so the convolution layers take at least about 0.08 s at full utilisation [S1][A12] and about 0.2 s at 40% utilisation [A12]. WL-03's 500 ms target is feasible only if most layers are offloaded.
- The board's CPU is a dual-core Cortex-A9 at up to 667 MHz in the -1 speed grade [S2]. If its achieved INT8 throughput is a few billion multiply-adds per second [A13], CPU-only ResNet-18 takes about 1 s or more [A13], so WL-01's 3x target needs an accelerated latency near 0.3 s [A13].

## Pilot workload

WL-09 is the first board build's acceptance workload: one ResNet-18 3x3 convolution layer at the conv2_x feature-map size [S1], bit-exact against the Python golden model. It proves the load, compute and store path before end-to-end networks.

## Sources

- [S1] K. He, X. Zhang, S. Ren, J. Sun, "Deep Residual Learning for Image Recognition", arXiv:1512.03385v1, 2015-12-10, read 2026-12-14 (stored copy): Table 1 FLOPs 1.8×10^9 (18-layer), 3.6×10^9 (34-layer), 3.8×10^9 (50-layer); conv2_x at 56x56 with 64 channels; 224×224 crops; Table 2 ResNet-18 top-1 error 27.88% (10-crop). https://arxiv.org/pdf/1512.03385
- [S2] Xilinx, "Zynq-7000 SoC Data Sheet: Overview" (DS190) v1.11.1, 2018-07-02, read 2026-12-14 (stored copy): Z-7020 has 220 DSP slices, 53,200 LUTs, 106,400 flip-flops, 4.9 Mb block RAM (140 × 36 Kb), four 64-bit AXI HP ports, Cortex-A9 up to 667 MHz at -1 speed grade. https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_SoC_Overview.pdf

## Assumptions

- [A1] Numerics: INT8 weights and activations with 32-bit accumulation, the common quantised-inference choice; S3 confirms with the WL-04 accuracy row.
- [A2] End-to-end speedup target set by the team as clearly measurable on the board, leaving CPU-side layers in the total.
- [A3] Convolution-only speedup target set by the team.
- [A4] Accuracy tolerance in the MLPerf-style relative form; team judgement.
- [A5] Absolute latency target, from the sizing check below.
- [A6] ResNet-50 is a coverage test (1x1 bottleneck layers), not a speed target.
- [A7] Retargetability test: at least two hardware parameter sets.
- [A8] The simulator must match the board exactly so results transfer.
- [A9] The first board build passes only on exact agreement.
- [A10] The ResNet paper's FLOPs column counts multiply-adds; arithmetic convention assumed.
- [A11] No MLPerf inference results existed at the concept date; to be confirmed.
- [A12] One INT8 multiply-add per DSP slice per cycle at a 100 MHz fabric clock; utilisation 40% for the second figure; engineering assumptions.
- [A13] Achieved CPU throughput of a few billion INT8 multiply-adds per second on two Cortex-A9 cores with NEON; engineering assumption to be measured in S4.
