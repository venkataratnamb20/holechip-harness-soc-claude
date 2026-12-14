# Workload catalogue: EXAMPLE product name

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-WORKLOAD-CATALOGUE | 0.1 | Draft | 2026-12-14 | product-manager |

**As of:** EXAMPLE `as_of` from `npu-state show --json`; every source is dated on or before it

<!-- Template from the nlp-workload-catalogue skill. Rows and lines marked EXAMPLE show
the format only: replace or delete them. One row per (workload, metric) pair. Every
number carries an [S#] tag (listed under Sources) or an [A#] tag (listed under
Assumptions). The Workload table header must not change (contract §4). -->

## Scope

- EXAMPLE: Covers the pursued ideas IDEA-01 (laptop LLM module) and IDEA-05 (client SoC NPU IP): 8B-class chat and summarisation [S1], a small on-device model, speech recognition, question answering and text translation, an always-on keyword spotter and a vision row the IP's licensees asked for, plus the pilot tile's bit-exact workload.
- EXAMPLE (automotive): with `automotive` true, add driver-assistance vision, driver monitoring and in-cabin speech rows, each held over the AEC-Q100 Grade 1 range of -40 °C to 125 °C [S10] with a worst-case latency target.
- EXAMPLE: Classes left out: sensing and anomaly detection, because no pursued idea needs it.
- EXAMPLE: Licence note: the translation reference model is released for research under a non-commercial licence [S6]; use it for evaluation only and pick a commercially licensed model before any product demo.

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | EXAMPLE: Chat decode, laptop assistant (IDEA-01) | Llama-3.1-8B-Instruct | 8B [S1] | INT4 weights, INT8 activations [A1] | 1024 [A2] | 256 [A2] | 1 [A2] | Decode tokens/s per user | >= 20 tokens/s [A3] | [S1][A1][A2][A3] |
| WL-02 | EXAMPLE: Summarisation prefill, MLPerf-aligned (IDEA-01) | Llama-3.1-8B (MLPerf Inference llama3.1-8b) | 8B [S1] | INT4 weights, INT8 activations [A1] | <= 2048 total [S2] | within the 2048 total [S2] | 1 [S2] | TTFT | <= 1000 ms [A4] | [S1][S2][A1][A4] |
| WL-03 | EXAMPLE: Summarisation accuracy for WL-02 | Llama-3.1-8B (MLPerf Inference llama3.1-8b) | 8B [S1] | INT4 weights, INT8 activations [A1] | <= 2048 total [S2] | within the 2048 total [S2] | 1 [S2] | ROUGE relative to the FP32 reference | >= 99% of FP32 [S2] | [S1][S2][A1] |
| WL-04 | EXAMPLE: Client chat, MLPerf Client base model (IDEA-01) | Qwen3-8B | 8.2B [S7] | INT4 weights, INT8 activations [A1] | about 4K, intermediate summarisation [S8] | 256 [A2] | 1 [A2] | TTFT | <= 2000 ms [A4] | [S7][S8][A1][A2][A4] |
| WL-05 | EXAMPLE: Small on-device model, battery budget (IDEA-05) | Phi-4-mini-instruct | 3.8B [S3] | INT4 weights, INT8 activations [A1] | 1024 [A2] | 256 [A2] | 1 [A2] | Decode tokens/J | >= 10 tokens/J [A5] | [S3][A1][A2][A5] |
| WL-06 | EXAMPLE: Speech recognition, 30 s chunks (IDEA-05) | Whisper small | 244M [S4] | INT8 [A1] | 30 s audio chunk [S4] | <= 448 tokens [S4] | 1 [A2] | Real-time factor | <= 0.5 [A6] | [S4][A1][A2][A6] |
| WL-07 | EXAMPLE: Question answering encoder, MLPerf-aligned | BERT-large (MLPerf Inference bert) | 336M [S5] | INT8 [A1] | 384 [S2] | n/a (encoder) | 1 [S2] | Latency per query | <= 10 ms [A7] | [S2][S5][A1][A7] |
| WL-08 | EXAMPLE: Text translation, sentence level | NLLB-200-distilled-600M | 600M [S6] | INT8 [A1] | <= 512 tokens [S6] | <= 512 tokens [S6] | 1 [A2] | Sentences per second | >= 5 sentences/s [A8] | [S6][A1][A2][A8] |
| WL-09 | EXAMPLE: Pilot tile, bit-exact tiny transformer | Tiny decoder chosen in S1 (EXAMPLE) | <= 1M [A9] | INT8 [A9] | 64 [A9] | 16 [A9] | 1 [A9] | Bit-exact agreement with the golden model | 100% of outputs [A10] | [A9][A10] |
| WL-10 | EXAMPLE: Keyword spotting, always-on wake word (MLPerf Tiny) | DS-CNN (MLPerf Tiny keyword spotting) | n/a (the suite's reference model) [S9] | INT8 [A1] | One Speech Commands clip [S9] | One label [S9] | 1 (single stream) [S9] | Top-1 accuracy | >= 90% top-1 [S9] | [S9][A1] |
| WL-11 | EXAMPLE: Image classification, vision (MLPerf Inference Edge) | ResNet50-v1.5 (MLPerf Inference resnet50-v1.5) | n/a (the suite's reference model) [S2] | INT8 [A1] | 224 x 224 ImageNet image [S2] | One label [S2] | 1 (single stream) [S2] | Frames/s | >= 30 frames/s [A11] | [S2][A1][A11] |
| WL-12 | EXAMPLE: Image classification accuracy for WL-11 | ResNet50-v1.5 (MLPerf Inference resnet50-v1.5) | n/a (the suite's reference model) [S2] | INT8 [A1] | 224 x 224 ImageNet image [S2] | One label [S2] | 1 (single stream) [S2] | Top-1 accuracy relative to FP32 | >= 99% of FP32 [S2] | [S2][A1] |

## Metric definitions

- **TTFT:** time from submitting the prompt to receiving the first output token, at the stated input length and batch.
- **Decode tokens/s per user:** output tokens per second for one stream after the first token (the inverse of the time per output token for a single stream).
- **Tokens/J:** output tokens divided by the energy consumed over the run, with the measurement boundary (chip, module or system) stated next to the target.
- **Real-time factor:** processing time divided by audio duration; below one is faster than real time.
- **Accuracy relative to reference:** the quantised score divided by the full-precision reference score on the benchmark dataset, in the MLPerf quality-target style.
- **Frames/s and inferences/s:** completed frames or inferences per second at the stated batch and resolution.
- **Speedup over the host CPU:** the same workload's run time on the host CPU alone divided by its run time with the accelerator, both stated.
- **Bit-exact agreement:** every output word of the RTL, netlist or silicon equals the golden model's output.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| EXAMPLE: WL-02, WL-03 | MLPerf Inference Edge, summarisation, llama3.1-8b | v6.1 [S2] | Edge scenarios Single Stream and Offline carry no TTFT or TPOT limit [S2]; the WL-02 target is ours [A4] |
| EXAMPLE: WL-04 | MLPerf Client, Qwen3 8B base model | v2.5 [S8] | MLPerf Client reports TTFT and tokens per second [S8] |
| EXAMPLE: WL-07 | MLPerf Inference Edge, language processing, bert | v6.1 [S2] | SQuAD v1.1 at max sequence length 384 [S2] |
| EXAMPLE: WL-06 | MLPerf Inference Edge, speech to text, whisper | v6.1 [S2] | The benchmark uses Whisper on LibriSpeech in the Offline scenario [S2]; WL-06 uses the small model for the power budget [A6] |
| EXAMPLE: WL-10 | MLPerf Tiny, keyword spotting | v1.3 [S9] | Single stream; energy is optional in MLPerf Tiny [S9] |
| EXAMPLE: WL-11, WL-12 | MLPerf Inference Edge, image classification, resnet50-v1.5 | v6.1 [S2] | Quality target 99% of FP32 top-1 [S2]; the frames/s target is ours [A11] |

## Pilot workload

EXAMPLE: WL-09 is the only workload the pilot tile runs. It is a tiny decoder sized to the pilot SRAM [A9], run bit-exact against the Python golden model; it proves the MAC array, softmax and norm units and the data path, not production speed.

## Sources

- [S1] Meta, Llama 3.1 model card (Hugging Face), retrieved 2026-12-13: sizes 8B, 70B, 405B; 128k context; grouped-query attention; released 2024-07-23. https://huggingface.co/meta-llama/Llama-3.1-8B
- [S2] MLCommons, MLPerf Inference rules, Edge benchmark table, read 2026-12-13 (cached copy of 2026-10-27), and the inference repository README v6.1 table: summarisation on Llama3.1-8B with CNN DailyMail at max_seq_len 2048, quality 99% and 99.9% of FP32 ROUGE, Single Stream and Offline; BERT on SQuAD v1.1 at max_seq_len 384; ResNet50-v1.5 on ImageNet at 224 x 224, quality 99% of FP32 (76.46% top-1), Single Stream, Multistream and Offline; Whisper on LibriSpeech, Offline. https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc and https://github.com/mlcommons/inference
- [S3] Microsoft, Phi-4-mini-instruct model card, retrieved 2026-12-13: 3.8B parameters, 128K context, released February 2025. https://huggingface.co/microsoft/Phi-4-mini-instruct
- [S4] OpenAI, Whisper large-v3 model card, retrieved 2026-12-13: size table (small 244M parameters); 30-second receptive field; examples set max_new_tokens to 448. https://huggingface.co/openai/whisper-large-v3
- [S5] Google, BERT-large uncased model card, retrieved 2026-12-13: 336M parameters, 24 layers, hidden size 1024, 16 heads. https://huggingface.co/google-bert/bert-large-uncased
- [S6] Meta, NLLB-200-distilled-600M model card, retrieved 2026-12-13: distilled 600M variant, inputs up to 512 tokens, CC-BY-NC-4.0, research model not released for production. https://huggingface.co/facebook/nllb-200-distilled-600M
- [S7] Qwen, Qwen3-8B model card, retrieved 2026-12-13: 8.2B parameters, 36 layers, 32 query and 8 KV heads, 32,768-token native context. https://huggingface.co/Qwen/Qwen3-8B
- [S8] MLCommons, MLPerf Client page, retrieved 2026-12-13: v2.5 base models Qwen3 8B and Phi-4 Mini Instruct; metrics TTFT and tokens per second; intermediate summarisation category of about 4K tokens. https://mlcommons.org/benchmarks/client/
- [S9] MLCommons, MLPerf Tiny page, read 2026-12-13: keyword spotting on Speech Commands with a DS-CNN, quality target 90% top-1, single stream with optional energy; the page lists v1.3 as the latest version (MLCommons announced v1.3 results on 2025-09-17). https://mlcommons.org/benchmarks/inference-tiny/
- [S10] All About Circuits, "What Designers Should Know About AEC-Q100", 2020-05-29, read 2026-12-14: Grade 1 covers -40 °C to 125 °C ambient. https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/

## Assumptions

- [A1] EXAMPLE: production numerics, INT4 weights and INT8 activations for decoders, INT8 for encoders and speech; S4 numerics work confirms the accuracy rows.
- [A2] EXAMPLE: interactive operating point, batch 1, prompt and output lengths of a typical chat turn.
- [A3] EXAMPLE: decode speed the product team considers conversational; S2 replaces it with competitor evidence.
- [A4] EXAMPLE: first-token latency target set by the product team.
- [A5] EXAMPLE: energy target for battery operation; the measurement boundary is the module.
- [A6] EXAMPLE: real-time factor target for live captions with the small Whisper model.
- [A7] EXAMPLE: encoder latency target for interactive search.
- [A8] EXAMPLE: translation throughput target for conversation.
- [A9] EXAMPLE: pilot model size and lengths that fit the pilot tile SRAM; set from the shuttle area in S1.
- [A10] Method: the pilot passes only on exact agreement with the golden model.
- [A11] EXAMPLE: camera frame rate the vision use case needs.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | EXAMPLE: First draft from the template |
