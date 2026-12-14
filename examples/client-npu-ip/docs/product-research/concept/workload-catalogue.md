# Workload catalogue: client NPU IP (CN-4K, IDEA-01)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-WORKLOAD-CATALOGUE | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14 (current project); every source is dated on or before it.

## Scope

- **Product.** IDEA-01, the scalable client NPU IP, in its MVP single-core configuration (CN-4K: 10.24 TOPS INT8 peak [A14]). Targets are set for one CN-4K core inside a licensee's laptop SoC on a commercial node, at batch 1, with the licensee's shared LPDDR memory. The four-core licence option is not the MVP and has no row here.
- **Classes covered.** The brief's three feature families: (1) local small language models for Copilot-class assistants (Phi Silica is the Windows reference [S2]); (2) camera effects (Windows Studio Effects background effects, eye contact and framing, which run on NPUs below 40 TOPS [S9]); (3) audio effects and speech (voice focus and live captions [S9]). MLPerf-aligned rows (MLPerf Client v2.5 LLM tasks [S3]; MLPerf Inference edge ResNet-50 and Whisper [S7]) let S2 compare published results. The pilot row is the bit-exact proof on the 4x2 Sky130 tile.
- **Classes left out.** Image generation (MLPerf Client v2.5 moved FLUX.2 Klein 4B to its base suite [S3]) is a GPU-class workload for a 10 TOPS core and is left to the four-core option; translation, encoder question answering, keyword spotting and anomaly detection are not in the brief; training is out of scope.
- **Feature pressure.** Small-LLM decode stresses memory bandwidth and 4-bit weight handling (Phi Silica uses 4-bit weights with 16-bit activations [S2]); prefill stresses the MAC array; attention, normalisation and activation stress non-GEMM operations, which the MVP runs in a fixed-function unit; camera and audio effects stress always-on energy, because they run for a whole call.
- **CPU baseline.** A 4-bit Llama 3.2 3B already decodes at 19.7 tokens/s on a phone CPU (OnePlus 12, ExecuTorch, SpinQuant) [S8], so the NPU's value on small LLMs is energy and CPU offload more than raw decode speed; Microsoft reports the NPU token iterator uses 56% less power than the CPU [S2].
- **Licences.** Phi-4-mini-instruct is MIT-licensed [S1]; Llama 3.2 uses a custom community licence [S8]; DeepFilterNet3 is published under MIT [S5]. All are usable for licensee demos; check Llama terms before shipping a Llama-based demo.

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Local assistant chat decode (IDEA-01) | Phi-4-mini-instruct | 3.8B [S1] | INT4 weights, 16-bit activations [S2] | 128 tokens [S3] | 256 tokens [S3] | 1 [A1] | Decode tokens/s per user | >= 12 tokens/s [A2] | [S1][S2][S3][A1][A2] |
| WL-02 | Local assistant time to first token, short prompt (MLPerf Client content generation) | Phi-4-mini-instruct | 3.8B [S1] | INT4 weights, 16-bit activations [S2] | 128 tokens [S3] | 256 tokens [S3] | 1 [A1] | TTFT | <= 0.5 s [A3] | [S1][S2][S3][A1][A3] |
| WL-03 | Local assistant time to first token, document prompt (MLPerf Client structured text) | Phi-4-mini-instruct | 3.8B [S1] | INT4 weights, 16-bit activations [S2] | 830 tokens [S3] | 256 tokens [S3] | 1 [A1] | TTFT | <= 3.0 s [A3] | [S1][S2][S3][A1][A3] |
| WL-04 | Accuracy of the quantised assistant model for WL-01 to WL-03 | Phi-4-mini-instruct | 3.8B [S1] | INT4 weights, 16-bit activations [S2] | 830 tokens [S3] | 256 tokens [S3] | 1 [A1] | Task score relative to the BF16 reference | >= 98% of BF16 [A4] | [S1][S2][S3][A4] |
| WL-05 | 8B-class chat decode, MLPerf Client base model | Qwen3 8B (MLPerf Client v2.5 base LLM) | 8B class [S3] | INT4 weights, 16-bit activations [S2] | 830 tokens [S3] | 256 tokens [S3] | 1 [A1] | Decode tokens/s per user | >= 6 tokens/s [A5] | [S2][S3][A1][A5] |
| WL-06 | Camera background effects (Studio Effects class) | MediaPipe selfie segmentation | 106K [S4] | INT8 [A6] | 256 x 256 RGB frame [S4] | One person mask [S4] | 1 (single stream) [A1] | Frames/s | >= 30 frames/s [A6] | [S4][S9][A1][A6] |
| WL-07 | Camera background effects energy for WL-06 | MediaPipe selfie segmentation | 106K [S4] | INT8 [A6] | 256 x 256 RGB frame [S4] | One person mask [S4] | 1 (single stream) [A1] | NPU energy per frame | <= 1 mJ [A7] | [S4][A1][A6][A7] |
| WL-08 | Voice focus noise suppression | DeepFilterNet3 | n/a (not stated on the card read) [S5] | INT8 weights, 16-bit activations [A8] | 10 ms hop of 48 kHz audio (480 samples) [S5] | One enhanced 10 ms hop [S5] | 1 (single stream) [A1] | Real-time factor | <= 0.2 [A8] | [S5][S9][A1][A8] |
| WL-09 | Live captions, 30 s chunks | Whisper small | 244M [S6] | INT8 [A9] | 30 s audio chunk [S6] | <= 448 tokens [S6] | 1 [A1] | Real-time factor | <= 0.25 [A9] | [S6][A1][A9] |
| WL-10 | Live-caption accuracy for WL-09 (MLPerf whisper quality style) | Whisper small | 244M [S6] | INT8 [A9] | 30 s audio chunk [S6] | <= 448 tokens [S6] | 1 [A1] | Word accuracy relative to the FP32 reference | >= 99% of FP32 [S7] | [S6][S7][A9] |
| WL-11 | Image classification, MLPerf Inference edge | ResNet50-v1.5 (MLPerf Inference resnet50-v1.5) | n/a (the suite's reference model) [S7] | INT8 [A10] | 224 x 224 ImageNet image [S7] | One label [S7] | Offline scenario [S7] | Inferences/s | >= 600 inferences/s [A10] | [S7][A10] |
| WL-12 | Image classification accuracy for WL-11 | ResNet50-v1.5 (MLPerf Inference resnet50-v1.5) | n/a (the suite's reference model) [S7] | INT8 [A10] | 224 x 224 ImageNet image [S7] | One label [S7] | Offline scenario [S7] | Top-1 accuracy relative to FP32 | >= 99% of FP32 (76.46% top-1) [S7] | [S7][A10] |
| WL-13 | Pilot tile, bit-exact transformer block | Tiny single-head decoder block (attention, RMSNorm, MLP) trained in-house on a public text set | <= 4K [A11] | INT8, INT4 weights in one layer [A11] | 16 tokens [A11] | 4 tokens [A11] | 1 [A11] | Bit-exact agreement with the golden model | 100% of output words [A12] | [A11][A12] |
| WL-14 | Pilot non-GEMM accuracy for WL-13 | Fixed-point softmax and RMSNorm of the pilot | n/a (operator test) [A13] | INT8 in, 16-bit internal [A13] | 16-element rows [A13] | 16-element rows [A13] | 1 [A13] | Mean absolute error relative to FP32 softmax | <= 1/256 [A13] | [A13] |

## Metric definitions

- **TTFT:** time from submitting the prompt to receiving the first output token, at the stated input length and batch; MLPerf Client reports it in seconds, lower is better [S3].
- **Decode tokens/s per user:** output tokens per second for one stream after the first token; MLPerf Client's tokens per second is the average rate for all tokens after the first [S3].
- **Task score relative to the BF16 reference:** the quantised model's score on the team's assistant evaluation set divided by the BF16 model's score on the same set.
- **Frames/s:** completed segmentation masks per second at the stated input size and batch.
- **NPU energy per frame:** energy drawn by the NPU power domain (core, local SRAM, its share of the interconnect) per completed frame, measured at the licensee's NPU supply rail; DRAM energy excluded and reported separately.
- **Real-time factor:** processing time divided by audio duration; below one is faster than real time.
- **Word accuracy relative to the FP32 reference:** (1 − WER) of the quantised model divided by (1 − WER) of the FP32 model on LibriSpeech, in the MLPerf quality-target style [S7].
- **Inferences/s:** completed inferences per second in the MLPerf Offline scenario [S7].
- **Top-1 accuracy relative to FP32:** quantised top-1 accuracy divided by the FP32 reference of 76.46% [S7].
- **Bit-exact agreement:** share of output words of RTL, netlist or silicon identical to the golden model.
- **Mean absolute error relative to FP32 softmax:** average over all outputs of the absolute difference between the fixed-point result and the FP32 result, in probability units.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-02, WL-03 | MLPerf Client LLM categories content generation (128 in, 256 out) and structured text (830 in, 256 out) | v2.5 [S3] | MLPerf Client's base LLMs are Qwen3 8B and Phi-4 Mini Instruct [S3]; our TTFT targets are ours [A3] |
| WL-05 | MLPerf Client base model Qwen3 8B | v2.5 [S3] | MLPerf Client lists Intel, AMD and Qualcomm NPU drivers among its paths [S3]; a new NPU must reach one of its runtimes to appear in results |
| WL-09, WL-10 | MLPerf Inference edge, speech to text, whisper | v6.1 rules [S7] | LibriSpeech, Offline only; quality 99% of FP32 at WER 2.0671% [S7]; WL-09 uses Whisper small for the power budget [A9] |
| WL-11, WL-12 | MLPerf Inference edge, image classification, resnet50-v1.5 | v6.1 rules [S7] | ImageNet at 224 x 224; quality 99% of FP32 (76.46%); Single Stream, Multistream and Offline [S7]; NPU IP vendors commonly quote ResNet-50 throughput, so S2 normalises to it |
| WL-01, WL-04, WL-06 to WL-08 | None | — | No public benchmark covers Windows Studio Effects or Phi Silica-class decode; targets are ours [A2][A4][A6][A7][A8] |

## Pilot workload

WL-13 and WL-14 are the only workloads the pilot runs. The owner fixed the pilot at 4x2 Tiny Tapeout tiles, about 0.144 mm² of Sky130 (8 tiles of about 167 × 108 µm [S10]), so the pilot holds a 4 × 4 INT8 MAC array, a reduced softmax and RMSNorm unit and the operand staging registers, with weights and activations streamed through the tile IO (fit plan in the NRE model's tile fit). The block runs bit-exact against the Python golden model; it proves the MAC datapath, the INT4-weight mode, the fixed-point non-GEMM operators and the dataflow, not production speed. The tiny model is trained in-house on a public dataset so its weights and test vectors can be published with the pilot [A11].

## Sanity checks

- **Decode bandwidth (WL-01).** Weight bytes = 3.8 × 10⁹ × 4 bits ÷ 8 = 1.9 GB per token [S1][A15]; 12 tokens/s needs about 23 GB/s of DRAM reads for weights [S1][A2][A15], well within a 128-bit LPDDR5X-8533 interface's 136.5 GB/s peak (8,533 MT/s × 16 bytes) [A15]. KV-cache traffic at 384 tokens adds little at this size [A15].
- **Prefill compute (WL-02, WL-03).** About 2 × 3.8 × 10⁹ × 128 = 0.97 × 10¹² operations for the short prompt and 6.3 × 10¹² for the 830-token prompt [S1][S3][A15]. If 4-bit-weight, 16-bit-activation products run at half the INT8 MAC rate (5.12 TOPS peak) at 50% utilisation (2.56 TOPS sustained) [A14][A15], TTFT is about 0.38 s and 2.5 s, inside the 0.5 s and 3.0 s targets [A3].
- **8B decode (WL-05).** 8 × 10⁹ × 4 bits ÷ 8 = 4 GB per token [S3][A15]; 6 tokens/s needs about 24 GB/s [A5][A15].
- **ResNet-50 (WL-11).** About 4.1 × 10⁹ multiply-accumulates, 8.2 × 10⁹ operations, per 224 × 224 image [A10]; at 10.24 TOPS peak and 50% utilisation, about 620 inferences/s [A10][A14], so 600 inferences/s holds with little margin.
- **Camera effects (WL-06, WL-07).** At 30 frames/s and 1 mJ per frame the NPU draws 30 mW for background effects [A6][A7], small beside a laptop's call-time power.

## Sources

- [S1] Microsoft, Phi-4-mini-instruct model card (Hugging Face), retrieved 2026-12-14: 3.8B parameters, 128K context, vocabulary 200,064, released February 2025, MIT licence. https://huggingface.co/microsoft/Phi-4-mini-instruct
- [S2] Microsoft Windows Experience Blog, "Phi Silica, small but mighty on-device SLM", 2024-12-06, retrieved 2026-12-14: 4-bit weights and 16-bit activations; 230 ms time to first token for short prompts; up to 20 tokens/s; token iterator 56% lower power than on the CPU. https://blogs.windows.com/windowsexperience/2024/12/06/phi-silica-small-but-mighty-on-device-slm/
- [S3] MLCommons, MLPerf Client page, retrieved 2026-12-14: version 2.5; base LLMs Qwen3 8B and Phi-4 Mini Instruct; categories content generation 128 in and 256 out, structured text 830 in and 256 out, intermediate summarisation 3,906 in and 128 out; metrics TTFT (s) and tokens per second; FLUX.2 Klein 4B in the base suite; Intel, AMD and Qualcomm NPU drivers listed. https://mlcommons.org/benchmarks/client/
- [S4] Qualcomm AI Hub, MediaPipe Selfie Segmentation model page, retrieved 2026-12-14: 106K parameters; inputs 256 × 256 square or 144 × 256 landscape; 447 KB float model. https://aihub.qualcomm.com/compute/models/mediapipe_selfie
- [S5] DeepFilterNet3 ONNX export README (Hugging Face, aufklarer), retrieved 2026-12-14: 48,000 Hz sample rate; 960-point FFT with a 480-sample hop (10 ms at 48 kHz); MIT licence. https://huggingface.co/aufklarer/DeepFilterNet3-ONNX/blob/main/README.md
- [S6] OpenAI, Whisper large-v3 model card (Hugging Face), retrieved 2026-12-14: model sizes tiny 39M, base 74M, small 244M, medium 769M, large 1,550M; 30-second receptive field; examples set max_new_tokens to 448. https://huggingface.co/openai/whisper-large-v3
- [S7] MLCommons, MLPerf Inference rules (inference_policies, master), retrieved 2026-12-14: edge ResNet50-v1.5 on ImageNet 224 × 224, quality 99% of FP32 (76.46%), Single Stream, Multistream and Offline; Whisper on LibriSpeech, quality 99% of FP32 at WER 2.0671%, Offline. https://raw.githubusercontent.com/mlcommons/inference_policies/master/inference_rules.adoc
- [S8] Meta, Llama 3.2 3B model card (Hugging Face), retrieved 2026-12-14: 3.21B parameters; SpinQuant 4-bit 3B model decodes at 19.7 tokens/s with 0.7 s TTFT on a OnePlus 12 CPU (ExecuTorch); released 2024-09-25; Llama 3.2 Community License. https://huggingface.co/meta-llama/Llama-3.2-3B
- [S9] Microsoft Support, "Windows Studio Effects", retrieved 2026-12-14: Studio Effects require an NPU; below 40 TOPS, background effects, standard eye contact, automatic framing and voice focus are available. https://support.microsoft.com/en-us/windows/ai/ai-features/windows-studio-effects
- [S10] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, retrieved 2026-12-14: a single tile is about 167 × 108 µm; valid tiles 1x1 to 8x2. https://raw.githubusercontent.com/TinyTapeout/ttsky-verilog-template/main/info.yaml

## Assumptions

- [A1] Interactive client operating point: batch 1, one user or one stream, as in MLPerf Client's single-user tasks.
- [A2] Decode target for a single CN-4K core: 12 tokens/s, below Phi Silica's "up to 20 tokens/s" on 40+ TOPS Copilot+ NPUs [S2] because the MVP is a fifth of their compute, and above a comfortable reading speed. S2 replaces it with competitor evidence where it exists.
- [A3] TTFT targets set by the product manager: 0.5 s for a 128-token prompt (Phi Silica reaches 230 ms on short prompts with 40+ TOPS [S2]) and 3.0 s for an 830-token document prompt.
- [A4] Accuracy floor for 4-bit weights: 98% of the BF16 model's task score; looser than MLPerf's 99% because 4-bit weights are more aggressive than MLPerf's INT8 submissions.
- [A5] 8B-class decode target: 6 tokens/s, half of WL-01, since the weights are about twice as large [A15].
- [A6] Camera effects run INT8 at the 30 frames/s camera rate.
- [A7] Energy target for background effects: 1 mJ per frame at the NPU rail, so the effect costs about 30 mW at 30 frames/s; S3 checks it against the power budget.
- [A8] Voice focus at 8-bit weights and 16-bit activations, processed five times faster than real time (real-time factor 0.2) so a 10 ms hop leaves time for the rest of the audio chain.
- [A9] Live captions with Whisper small at INT8 and a real-time factor of 0.25, so a 30 s chunk is transcribed in 7.5 s and captions keep up.
- [A10] ResNet-50 v1.5 has about 4.1 × 10⁹ multiply-accumulates per 224 × 224 image (the commonly quoted figure, not re-read for this file); the target of 600 inferences/s is set from 10.24 TOPS at about 50% utilisation [A14].
- [A11] Pilot model chosen to fit the 4x2 tile with weights streamed through the IO: one decoder block, model width 16, one head, 16-token context, at most 4K parameters, INT8 with one INT4-weight layer, trained in-house on a public dataset.
- [A12] Method: the pilot passes only on exact agreement with the golden model.
- [A13] Pilot operator test: 16-element INT8 rows through the fixed-point softmax and RMSNorm with 16-bit internal precision; a mean error of 1/256 equals one least-significant bit of an 8-bit probability.
- [A14] CN-4K configuration from the ideation (project file `docs/product-research/concept/ideation.md`, version 0.1, assumption A2): 4,096 INT8 MACs at 1.25 GHz = 10.24 TOPS INT8; INT4 weights with 8-bit activations at twice that rate; 4-bit weights with 16-bit activations taken at half the INT8 rate (5.12 TOPS) for the sanity checks.
- [A15] Sizing arithmetic from the workload method (weight bytes = parameters × bits ÷ 8; prefill operations ≈ 2 × parameters × input tokens); the 128-bit LPDDR5X-8533 interface is an example licensee memory system, not a CN-4K requirement.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: 14 workload rows for small LLMs, camera and audio effects, live captions, MLPerf-aligned rows and the 4x2 pilot |
| 1.0 | 2026-12-14 | example product owner | Approved for G1 (auto) |
