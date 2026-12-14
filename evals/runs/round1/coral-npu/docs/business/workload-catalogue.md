# Workload catalogue: Wren open NPU

**Project:** coral-npu
**Revision:** r1
**Date:** 2026-12-14 (analysis as of the brief's concept year, 2025)
**Status:** Draft
**Owner:** product-manager

## Scope

- Covers the pursued ideas IDEA-01 (open NPU IP for wearable SoCs) and IDEA-06 (developer kit and pilot test die). The product is not an NLP-only NPU: the brief's workloads run from sensing, audio and vision models up to small transformers, so this catalogue is used as a use-case catalogue with the contract's Workload table. For convolutional and sensing models, `Seq in` holds the input tensor shape and `Seq out` the output, as the nlp-workload-catalogue skill's adaptation rule allows.
- Classes covered: always-on audio (keyword spotting), always-on vision (visual wake words), sensing (anomaly detection), small language model (decoder transformer), speech recognition (encoder-decoder transformer), plus the pilot's bit-exact workload. Translation is out of scope for this product generation (IDEA-03 parked).
- Licence note: Gemma terms apply to the small language model [S2]; the MLPerf Tiny reference models are published with the benchmark [S1].

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Always-on keyword spotting (IDEA-01) | DS-CNN (MLPerf Tiny KWS) | 38.6K [S1] | INT8 weights and activations [A1] | 49x10 MFCC features [S1] | class scores | 1 | Energy per inference at the NPU core | <= 10 uJ [A2] | [S1][A1][A2] |
| WL-02 | Keyword spotting accuracy for WL-01 | DS-CNN (MLPerf Tiny KWS) | 38.6K [S1] | INT8 [A1] | 49x10 MFCC features [S1] | class scores | 1 | Top-1 accuracy on Speech Commands v2 | >= 90% [S1] | [S1][A1] |
| WL-03 | Always-on visual wake words, glasses and watches (IDEA-01) | MobileNetV1 alpha 0.25 (MLPerf Tiny VWW) | 325 KB model [S1] | INT8 [A1] | 96x96 image [S1] | person or no person | 1 | Latency per inference | <= 10 ms [A3] | [S1][A1][A3] |
| WL-04 | Visual wake words energy for WL-03 | MobileNetV1 alpha 0.25 (MLPerf Tiny VWW) | 325 KB model [S1] | INT8 [A1] | 96x96 image [S1] | person or no person | 1 | Energy per inference at the NPU core | <= 100 uJ [A4] | [S1][A1][A4] |
| WL-05 | Visual wake words accuracy for WL-03 | MobileNetV1 alpha 0.25 (MLPerf Tiny VWW) | 325 KB model [S1] | INT8 [A1] | 96x96 image [S1] | person or no person | 1 | Top-1 accuracy on the VWW dataset | >= 80% [S1] | [S1][A1] |
| WL-06 | Sensor anomaly detection, IoT and health sensing (IDEA-01) | FC-AutoEncoder (MLPerf Tiny AD) | 270 KB model [S1] | INT8 [A1] | 640 inputs [S1] | reconstruction | 1 | Energy per inference at the NPU core | <= 20 uJ [A5] | [S1][A1][A5] |
| WL-07 | Anomaly detection accuracy for WL-06 | FC-AutoEncoder (MLPerf Tiny AD) | 270 KB model [S1] | INT8 [A1] | 640 inputs [S1] | reconstruction | 1 | AUC on ToyADMOS | >= 0.85 [S1] | [S1][A1] |
| WL-08 | Small language model decode, smartwatch assistant (IDEA-01) | Gemma 3 270M | 270M [S2] | INT4 weights, INT8 activations [A1] | 128 tokens [A6] | 32 tokens [A6] | 1 | Decode tokens/s per user | >= 10 tokens/s [A7] | [S2][A1][A6][A7] |
| WL-09 | Small language model prefill for WL-08 | Gemma 3 270M | 270M [S2] | INT4 weights, INT8 activations [A1] | 128 tokens [A6] | 1 token | 1 | Time to first token | <= 1000 ms [A8] | [S2][A1][A6][A8] |
| WL-10 | Small language model energy for WL-08 | Gemma 3 270M | 270M [S2] | INT4 weights, INT8 activations [A1] | 128 tokens [A6] | 32 tokens [A6] | 1 | Energy per output token, NPU plus memory | <= 15 mJ [A10] | [S2][A1][A6][A10] |
| WL-11 | Small language model accuracy for WL-08 | Gemma 3 270M | 270M [S2] | INT4 weights, INT8 activations [A1] | 128 tokens [A6] | 32 tokens [A6] | 1 | Task score relative to the BF16 reference | >= 99% of BF16 [A9] | [S2][A1][A9] |
| WL-12 | Speech recognition on hearables, 30 s chunks (IDEA-01, IDEA-03 parked) | Whisper tiny | 39M [S3] | INT8 [A1] | 30 s audio chunk [S3] | <= 448 tokens [S3] | 1 | Real-time factor | <= 0.5 [A11] | [S3][A1][A11] |
| WL-13 | Speech recognition accuracy for WL-12 | Whisper tiny | 39M [S3] | INT8 [A1] | 30 s audio chunk [S3] | <= 448 tokens [S3] | 1 | Word-error-rate score relative to FP32 | >= 99% of FP32 [A9] | [S3][A1][A9] |
| WL-14 | Pilot test die, bit-exact keyword spotting (IDEA-06) | DS-CNN (WL-01 model) | 38.6K [S1] | INT8 [A1] | 49x10 MFCC features [S1] | class scores | 1 | Bit-exact agreement with the golden model | 100% of outputs [A12] | [S1][A1][A12] |

## Metric definitions

- **Energy per inference at the NPU core:** energy drawn by the NPU block (core, vector and matrix units, local memories) for one inference, at the stated precision, measured as in the MLPerf Tiny energy method, which reports micro-joules per inference [S1].
- **Latency per inference:** time from input available in local memory to output available, at batch one.
- **Decode tokens/s per user:** output tokens per second after the first token for one stream.
- **Time to first token:** time from prompt submission to the first output token at the stated input length.
- **Energy per output token:** energy of the NPU and its external memory traffic per generated token; boundary stated with the target.
- **Real-time factor:** processing time divided by audio duration.
- **Accuracy relative to reference:** quantised score divided by the full-precision reference score on the same dataset, in the MLPerf quality-target style.
- **Bit-exact agreement:** every output word of the pilot silicon equals the golden model's output.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-01, WL-02 | MLPerf Tiny, keyword spotting (DS-CNN, Speech Commands v2) | v0.5 paper [S1] | Later rounds keep the task list [unverified]; quality target 90% top-1 [S1] |
| WL-03 to WL-05 | MLPerf Tiny, visual wake words (MobileNetV1 0.25) | v0.5 paper [S1] | Quality target 80% top-1 [S1] |
| WL-06, WL-07 | MLPerf Tiny, anomaly detection (FC-AutoEncoder, ToyADMOS) | v0.5 paper [S1] | Quality target 0.85 AUC [S1] |
| WL-08 to WL-13 | none in MLPerf Tiny | n/a | Targets are ours [A7][A8][A9][A10][A11]; no edge benchmark at this power class covers transformers [unverified] |

## Sizing check

- Gemma 3 270M has 100 million parameters in its transformer blocks and 170 million in embeddings [S2]. At INT4 [A1] the blocks hold about 50 MB and the tied embedding used as the output projection about 85 MB [S2][A13], so each decoded token reads about 135 MB [S2][A13]. At 10 tokens/s [A7] that is about 1.35 GB/s of memory traffic [A13]: decode on WL-08 needs external memory and is bandwidth-bound, which rules it out for earbuds and keeps it a `Should` for watches and glasses.
- At an assumed 10 pJ per bit of external memory access [A14], 135 MB per token costs about 11 mJ [A13][A14], inside the WL-10 target of 15 mJ [A10] with little margin.
- Prefill of 128 tokens [A6] through the blocks takes about 2 × 100 million × 128 = 25.6 GOP [S2][A13]; meeting WL-09 in 1000 ms [A8] needs about 26 GOPS sustained [A13].
- The DS-CNN of WL-01 has 38.6 thousand parameters [S1], about 38.6 KB at INT8 [A1]; it fits the pilot die's local memory [A12].

## Pilot workload

WL-14 is the only workload the pilot test die runs: the WL-01 keyword-spotting model, bit-exact against the Python golden model. It proves the core, vector and matrix datapath and the compiler path, not production energy.

## Sources

- [S1] C. Banbury et al., "MLPerf Tiny Benchmark", arXiv:2106.07597v4, 2021-08-24, read 2026-12-14 (stored copy 2026-10-11): tasks keyword spotting (DS-CNN, 38.6K parameters, 52.5 KB, 49x10 input, 90% top-1), visual wake words (MobileNetV1 0.25, 325 KB, 96x96, 80%), image classification (ResNet, 85%), anomaly detection (FC-AutoEncoder, 270 KB, 640 inputs, AUC 0.85); energy reported in micro-joules per inference. https://arxiv.org/pdf/2106.07597
- [S2] Google Developers Blog, "Introducing Gemma 3 270M", 2025-08-14, retrieved 2026-12-12 (stored copy): 270 million parameters, 170 million embedding and 100 million transformer-block parameters; 256k vocabulary; INT4 QAT checkpoints. https://developers.googleblog.com/en/introducing-gemma-3-270m/
- [S3] OpenAI, Whisper model card as listed in the nlp-workload-catalogue skill reference (read 2026-12-13): tiny 39M parameters; 30-second receptive field; examples use max_new_tokens 448. https://huggingface.co/openai/whisper-large-v3

## Assumptions

- [A1] Production numerics: INT8 weights and activations for convolutional, sensing and speech models; INT4 weights with INT8 activations for the small language model. S3 confirms against accuracy rows.
- [A2] Keyword-spotting energy target set by the product team so that one inference per second costs about 10 µW average, a small slice of the always-on budget in ideation.md.
- [A3] Visual wake-word latency target for a responsive glasses or watch experience; product team.
- [A4] Visual wake-word energy target so that one frame per second stays near 0.1 mW; product team.
- [A5] Anomaly-detection energy target for periodic sensing; product team.
- [A6] Interactive operating point for a short assistant exchange: 128 prompt tokens and 32 output tokens, batch 1.
- [A7] Decode speed the product team considers usable for short replies on a watch.
- [A8] First-token target for a short prompt; product team.
- [A9] Accuracy tolerance in the MLPerf quality-target style; product team.
- [A10] Energy-per-token target for the small language model, NPU plus external memory; set from the sizing check below.
- [A11] Real-time factor for live captions on hearables.
- [A12] Pilot die: the WL-01 model fits its local memory; the pilot passes only on exact agreement with the golden model.
- [A13] Arithmetic, not a measurement: block weights 100 million × 4 bits ÷ 8; embedding 170 million × 4 bits ÷ 8; prefill operations 2 × parameters × tokens; KV-cache traffic ignored.
- [A14] External memory access energy of about 10 pJ per bit for a low-power DRAM; order-of-magnitude engineering assumption.
