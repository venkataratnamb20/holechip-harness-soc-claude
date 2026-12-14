# Workload catalogue: Heron accelerator generator

**Project:** heron
**Revision:** r1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager
**Concept as-of year:** 2019 [S1]

## Scope

- Covers IDEA-01 (generator) and IDEA-02 (test-chip default configuration). The skill's NLP classes (decoder LLMs, speech, translation) did not exist as edge workloads in 2019 [A1]; per the brief, the platform must run **complete networks** end to end from a model-exchange format [S1], so the catalogue uses CNNs (ResNet-50, MobileNetV2), a transformer encoder (BERT-base), a GEMM kernel, a system-level OS/VM case and a design-space-exploration case.
- The buyer metric is **end-to-end speedup over the host CPU** on the same SoC [S1], not peak TOPS.
- Licence note: the three reference networks are published research models with open weights [A10]; no licence restriction applies to evaluation.

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Image classification, end-to-end, under Linux | ResNet-50 v1.5 | 25.6M [A10] | INT8 weights and activations, INT32 accumulate [A2] | 224x224x3 image [A10] | 1000 class scores [A10] | 1 [A3] | End-to-end speedup over the host core running the same INT8 C code | >= 100x [A4] | [S1][A2][A3][A4][A10] |
| WL-02 | Accuracy for WL-01 | ResNet-50 v1.5 | 25.6M [A10] | INT8 [A2] | 224x224x3 image [A10] | 1000 class scores [A10] | 1 [A3] | Top-1 accuracy loss versus FP32 | <= 1.0 percentage point [A5] | [A2][A5][A10] |
| WL-03 | Mobile CNN with depthwise layers, end-to-end | MobileNetV2 | 3.5M [A10] | INT8 [A2] | 224x224x3 image [A10] | 1000 class scores [A10] | 1 [A3] | End-to-end speedup over the host core | >= 20x [A6] | [S1][A2][A6][A10] |
| WL-04 | Accuracy for WL-03 | MobileNetV2 | 3.5M [A10] | INT8 [A2] | 224x224x3 image [A10] | 1000 class scores [A10] | 1 [A3] | Top-1 accuracy loss versus FP32 | <= 2.0 percentage points [A5] | [A2][A5][A10] |
| WL-05 | Transformer encoder, end-to-end | BERT-base | 110M [A10] | INT8 [A2] | 128 tokens [A7] | n/a (encoder) | 1 [A3] | End-to-end speedup over the host core | >= 50x [A7] | [S1][A2][A7][A10] |
| WL-06 | Accuracy for WL-05 | BERT-base | 110M [A10] | INT8 [A2] | 128 tokens [A7] | n/a (encoder) | 1 [A3] | Task score loss versus FP32 | <= 1.0 point [A5] | [A2][A5][A10] |
| WL-07 | Large matrix multiply kernel (hand-written C) | INT8 GEMM 512x512x512 [A8] | n/a | INT8 in, INT32 accumulate [A2] | n/a | n/a | 1 [A3] | Processing-element utilisation | >= 90% [A8] | [S1][A2][A8] |
| WL-08 | WL-01 with virtual memory and an OS versus bare metal | ResNet-50 v1.5 | 25.6M [A10] | INT8 [A2] | 224x224x3 image [A10] | 1000 class scores [A10] | 1 [A3] | Slowdown of Linux-hosted run versus bare-metal run | <= 10% [A9] | [S1][A9] |
| WL-09 | Design-space exploration turnaround | ResNet-50 v1.5 on a newly generated configuration | 25.6M [A10] | INT8 [A2] | 224x224x3 image [A10] | 1000 class scores [A10] | 1 [A3] | Wall-clock time from parameter change to end-to-end result on FPGA-accelerated simulation | <= 24 h [A11] | [S1][A11] |
| WL-10 | Test-chip bring-up kernel (pilot) | Tiled INT8 GEMM plus a small CNN layer set | n/a | INT8 [A2] | 64x64 tile [A12] | 64x64 tile [A12] | 1 [A3] | Bit-exact agreement with the golden model | 100% of outputs [A12] | [A12] |

## Metric definitions

- **End-to-end speedup:** runtime of the whole network on the host core alone divided by runtime with the accelerator, same SoC, same INT8 numerics, including layers that stay on the host.
- **Accuracy loss:** FP32 reference score minus the INT8 score on the model's standard validation set.
- **Processing-element utilisation:** useful MACs completed divided by (PEs × cycles) over the kernel.
- **Slowdown with an OS:** (Linux-hosted runtime − bare-metal runtime) ÷ bare-metal runtime.
- **Bit-exact agreement:** share of output words of RTL, FPGA or silicon equal to the golden model.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-01, WL-03 | MLPerf Inference image classification | v0.5, 2019 [S2] | The models in the v0.5 suite were not confirmed on a page read in this run `[unverified]`; targets here are our own [A4][A6] |
| WL-05 | none in 2019 | n/a | BERT entered benchmark suites later `[unverified]`; target is ours [A7] |

## Pilot workload

WL-10 is the only workload the test chip must pass for bring-up: a 64x64 tiled GEMM [A12] and a short CNN layer sequence run bit-exact against the golden model; the full networks WL-01 to WL-06 are demonstrated on silicon if the test-chip memory system allows, and always on FPGA-accelerated simulation [S1].

## Sources

- [S1] Project Heron concept brief, concept date 2019 (project input `brief.md`): full networks end to end, standard model-exchange format, low-level C interface, OS and virtual memory, FPGA-accelerated cloud simulation, large speedups over the host CPU.
- [S2] V. J. Reddi et al., "MLPerf Inference Benchmark", arXiv:1911.02549, submitted 2019-11-06, https://arxiv.org/abs/1911.02549 (accessed 2026-12-14): more than 600 measurements from 14 organizations; the abstract does not list the tasks.

## Assumptions

- [A1] Judgement at the 2019 concept date: on-device language models were not a deployment target; transformers were represented by encoders such as BERT.
- [A2] Numerics: INT8 inputs and weights with 32-bit accumulation, the common inference choice in 2019 accelerators and the format the competitors quote (see S2 files).
- [A3] Batch 1 per inference, matching an SoC running one application.
- [A4] At least two orders of magnitude end-to-end speedup is the brief's "large speedup" made measurable; host is the lab's in-order core.
- [A5] Accuracy tolerances: 1 point for ResNet-50 and BERT, 2 points for MobileNetV2 (depthwise layers quantise worse); team judgement.
- [A6] MobileNetV2 depthwise layers use a small fraction of a 2-D array, so a lower speedup target than WL-01.
- [A7] BERT-base at 128 tokens, a common fine-tuning length; speedup target between the two CNNs because softmax and normalisation may stay on the host.
- [A8] A square GEMM of size 512 fills any array up to 64x64 many times over, so utilisation measures the dataflow, not tiling edge effects.
- [A9] OS and virtual memory overhead (TLB misses, page-table walks, shared-cache contention) of at most 10% keeps system-level conclusions meaningful.
- [A10] Model sizes and input shapes are the published architectures' values (ResNet-50 about 25.6 M parameters, MobileNetV2 about 3.5 M, BERT-base about 110 M), not re-read from a model card in this run.
- [A11] One design-space point per day on cloud FPGA simulation lets a student sweep tens of points in a month.
- [A12] Bring-up kernel sized to fit any default scratchpad; exact agreement is the pass rule.
