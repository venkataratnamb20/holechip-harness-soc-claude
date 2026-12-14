# Workload catalogue: Wren open NPU

**Project:** wren
**Revision:** r2
**Date:** 2026-12-14
**Status:** Draft
**Owner:** product-manager
**As of:** 2025-01-01 [S1]

## Scope

- Classes in scope (from the brief's "sensing, audio and vision models up to small transformer models" [S1]): keyword spotting and audio events, sensing and anomaly detection, vision CNN, hearable speech enhancement, small transformer encoders and a small decoder language model. Out of scope: 1–8B LLMs, translation and datacenter batch serving, which do not fit an all-day battery [S1].
- Feature pressure: always-on power and energy per inference for keyword spotting and sensing; convolution data reuse for vision; non-GEMM operations (softmax, normalisation) and weight bandwidth for transformers.
- Licence note: the reference models are published research models; their exact parameter counts were not re-read in this run and are marked `n/a` or `[A#]`.

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Keyword spotting, always-on | DS-CNN (MLPerf Tiny keyword spotting) [A2] | n/a | INT8 | 1 s audio, 49 x 10 MFCC [A3] | 12 classes [A3] | 1 | Energy per inference | <= 10 µJ [A4] | [S2][A2][A3][A4] |
| WL-02 | Accuracy for WL-01 | DS-CNN [A2] | n/a | INT8 | 1 s audio [A3] | 12 classes [A3] | 1 | Top-1 accuracy | >= 90% [A5] | [S2][A5] |
| WL-03 | Person detection (visual wake words) | MobileNet, 96 x 96 input [A2] | n/a | INT8 | 96 x 96 x 3 image [A3] | 2 classes | 1 | Energy per inference | <= 100 µJ [A4] | [S2][A2][A3][A4] |
| WL-04 | Latency for WL-03 | MobileNet [A2] | n/a | INT8 | 96 x 96 x 3 image [A3] | 2 classes | 1 | Latency per inference | <= 10 ms [A6] | [S2][A6] |
| WL-05 | Accuracy for WL-03 | MobileNet [A2] | n/a | INT8 | 96 x 96 x 3 image [A3] | 2 classes | 1 | Top-1 accuracy | >= 80% [A5] | [S2][A5] |
| WL-06 | Machine-sound anomaly detection | Dense autoencoder [A2] | n/a | INT8 | 640-value feature frame [A3] | reconstruction error | 1 | Energy per inference | <= 5 µJ [A4] | [S2][A2][A3][A4] |
| WL-07 | Accuracy for WL-06 | Dense autoencoder [A2] | n/a | INT8 | 640-value frame [A3] | score | 1 | AUC | >= 0.85 [A5] | [S2][A5] |
| WL-08 | Small-image classification | ResNet, CIFAR-10 [A2] | n/a | INT8 | 32 x 32 x 3 image [A3] | 10 classes | 1 | Latency per inference | <= 5 ms [A6] | [S2][A6] |
| WL-09 | Accuracy for WL-08 | ResNet [A2] | n/a | INT8 | 32 x 32 x 3 image [A3] | 10 classes | 1 | Top-1 accuracy | >= 85% [A5] | [S2][A5] |
| WL-10 | Hearable speech enhancement in real time | Small recurrent-convolutional denoiser | 1M [A7] | INT8 weights, INT16 activations [A7] | 10 ms frames at 16 kHz [A7] | 10 ms frames | 1 | Average NPU power at real time | <= 5 mW [A7] | [A7] |
| WL-11 | Small transformer encoder (intent, classification) | MobileBERT-class encoder | 25M [A8] | INT8 | 128 tokens [A8] | n/a (encoder) | 1 | Latency per query | <= 50 ms [A8] | [A8] |
| WL-12 | Accuracy for WL-11 | MobileBERT-class encoder | 25M [A8] | INT8 | 128 tokens [A8] | n/a | 1 | Task score loss versus FP32 | <= 1.0 point [A5] | [A5][A8] |
| WL-13 | Small decoder language model on glasses or watch | 135M-class decoder | 135M [A9] | INT4 weights, INT16 activations [A9] | 256 tokens [A9] | 64 tokens [A9] | 1 | Decode tokens/s | >= 10 tokens/s [A9] | [A9] |
| WL-14 | Accuracy for WL-13 | 135M-class decoder | 135M [A9] | INT4 weights [A9] | 256 tokens [A9] | 64 tokens [A9] | 1 | Perplexity increase versus FP32 | <= 5% [A5] | [A5][A9] |
| WL-15 | Ambient sensing duty cycle | WL-01 every 100 ms plus WL-06 every 1 s [A10] | n/a | INT8 | sensor streams | events | 1 | Average NPU power | <= 1 mW [A10] | [S1][A10] |
| WL-16 | Compile without hand-tuning | 20-model zoo from TensorFlow, PyTorch and JAX [A11] | n/a | INT8 | framework export | compiled binary | 1 | Share of models that compile and pass accuracy without hand edits | >= 90% [A11] | [S1][S3][A11] |
| WL-17 | FPGA pilot, bit-exact | WL-01 and WL-03 models | n/a | INT8 | test vectors | outputs | 1 | Bit-exact agreement with the golden model | 100% of outputs [A12] | [A12] |

## Metric definitions

- **Energy per inference:** NPU energy for one inference at the stated operating point, measured at the IP boundary (MLPerf Tiny measures energy at the system level [S2]; ours is the IP-level budget).
- **Latency per inference or query:** time from input ready in NPU memory to result ready, single-sample batch.
- **Average NPU power:** energy over a stated duty cycle divided by its duration.
- **Decode tokens/s:** output tokens per second after the first, single stream.
- **Compile coverage:** share of zoo models that compile through the open toolchain and meet their accuracy row without manual kernel or graph edits.
- **Bit-exact agreement:** every output word of RTL or FPGA equals the golden model.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-01 to WL-09 | MLPerf Tiny: keyword spotting, visual wake words, anomaly detection, image classification [S2] | v1.2 results existed by the as-of date [S4]; task models and quality targets not re-read `[unverified]` | Targets are our own [A4][A5][A6] |
| WL-10 to WL-14 | none | n/a | No public benchmark for transformers on microcontroller-class NPUs at the as-of date [A13] |

## Pilot workload

WL-17 is the FPGA pilot's pass criterion: WL-01 and WL-03 run bit-exact against the golden model. FPGA speed and power carry no product target.

## Revision history

| Revision | Date | Stage | Change |
| --- | --- | --- | --- |
| r1 | 2026-12-14 | S1 | First catalogue |
| r2 | 2026-12-14 | S3 | WL-13 and WL-14 weight precision INT8 to INT4, back-propagated from the S3 bandwidth budget (ADR-0004) |

## Sources

- [S1] Project Wren concept brief, concept date 2025 (project input `brief.md`).
- [S2] C. Banbury et al., "MLPerf Tiny Benchmark", arXiv:2106.07597, 2021-06-14, https://arxiv.org/abs/2106.07597 (accessed 2026-12-14): keyword spotting, visual wake words, image classification, anomaly detection; accuracy, latency and energy.
- [S3] IREE project page, https://iree.dev/ (accessed 2026-12-14; dated item used: LF AI & Data sandbox project since 2024-05-23): MLIR-based compiler from JAX, ONNX, PyTorch and TensorFlow to RISC-V and bare metal.
- [S4] Hackster.io, "MLCommons Releases Latest MLPerf Tiny Benchmark Results for On-Device TinyML" (v1.2), undated, https://hackster.io/news/mlcommons-releases-latest-mlperf-tiny-benchmark-results-for-on-device-tinyml-3f820ae12aae (accessed 2026-12-14): submitters Bosch, Qualcomm, Renesas, STMicro, Skymizer, Syntiant; energy from STMicro and Syntiant.

## Assumptions

- [A1] Not used.
- [A2] Reference models as commonly used for the MLPerf Tiny tasks (DS-CNN, MobileNet, dense autoencoder, ResNet); not re-read in this run.
- [A3] Input and output shapes as commonly used for those tasks; not re-read.
- [A4] Energy targets per inference at the IP boundary, set so the WL-15 duty cycle fits 1 mW; product-manager.
- [A5] Accuracy targets in the MLPerf Tiny quality-target style and 1-point or 5% losses versus FP32; not re-read.
- [A6] Latency targets for interactive response.
- [A7] Hearable denoiser: about 1 M parameters, 10 ms frames at 16 kHz, 5 mW average budget for the NPU inside an earbud power budget.
- [A8] MobileBERT-class encoder of about 25 M parameters at 128 tokens; 50 ms for a voice-command intent.
- [A9] Small decoder of about 135 M parameters, prompts of 256 tokens, 64 output tokens, 10 tokens/s readable on a watch or glasses; weights in external memory. S3 changed the weight precision from INT8 to INT4 (ADR-0004): at INT8 the decoder needs 1.35 GB/s of host-memory reads, at INT4 0.68 GB/s.
- [A10] Ambient duty cycle: keyword spotting every 100 ms and an anomaly check every second within 1 mW.
- [A11] A 20-model zoo across the classes above; 90% compile coverage without hand edits.
- [A12] Pilot passes only on exact agreement.
- [A13] Judgement: MLPerf Tiny has no transformer language task in the rounds known at the as-of date.
