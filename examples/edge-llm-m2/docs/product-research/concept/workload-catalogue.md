# Workload catalogue: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-WORKLOAD-CATALOGUE | 1.0 | Approved | 2026-12-14 | product-manager |

**As of:** 2026-12-14; every source is dated on or before it.

## Scope

- **Pursued ideas.** IDEA-01 (industrial PCs and edge boxes) and IDEA-02 (PCs without an NPU) share one module, so they share one catalogue: decoder LLM chat and summarisation in the 1 to 3B class (the brief), object detection and image classification for the camera analytics the boxes already run, one concurrent LLM-plus-vision case, energy rows, and the pilot tile's bit-exact workload.
- **Reference models.** Llama 3.2 1B and 3B (1.23B and 3.21B parameters, released 2024-09-25 [S1]) are the primary LLMs because Meta publishes 4-bit variants with accuracy against BF16 [S1][S2]. Qwen3-1.7B (Apache-2.0 [S3]) is the permissively licensed alternative. Phi-4-mini-instruct (3.8B [S4]) is an MLPerf Client v2.5 base model [S5], kept as a stretch row just above the brief's range so buyers can compare published client results. YOLO11 and ResNet50-v1.5 are the vision models; both are MLPerf Inference edge tasks in round v6.1 (`yolo v11`, `resnet50-v1.5`) [S7].
- **Classes left out.** Speech recognition and translation (IDEA-07 is parked); encoder NLP such as BERT (no pursued use case needs it); vision-language models, which Hailo demonstrates on its 2B-class claims [S12] but which add an image encoder the MVP does not size (a follow-on after S4); medical segmentation; keyword spotting (an always-on microcontroller task).
- **Licences.** Llama 3.2 is under the Llama 3.2 Community License, a custom commercial licence [S1]; Qwen3 is Apache-2.0 [S3]; Phi-4-mini is MIT [S4]; YOLO11 is AGPL-3.0 with a separate enterprise licence [S8], so a commercial demo or bundled model zoo needs that licence or another detector.
- **Feature pressure.** Decode stresses DRAM bandwidth, 4-bit weight unpacking and the KV cache; prefill stresses the INT8 MAC array; every transformer layer needs softmax, RMSNorm, rotary position embedding and SiLU, which must run on the module, not the host; vision stresses convolution data reuse and on-chip activation buffers.

## Workloads

| ID | Workload | Model | Params | Precision | Seq in | Seq out | Batch | Metric | Target | Source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| WL-01 | Chat decode, operator assistant (IDEA-01, IDEA-02) | Llama 3.2 3B Instruct | 3.21B [S1] | INT4 group-wise weights, INT8 activations [A1] | 1024 tokens [A2] | 256 tokens [A2] | 1 [A2] | Decode tokens/s per user | >= 8 tokens/s [A3] | [S1][S10][A1][A2][A3] |
| WL-02 | Chat first token, operator assistant | Llama 3.2 3B Instruct | 3.21B [S1] | INT4 group-wise weights, INT8 activations [A1] | 1024 tokens [A2] | 256 tokens [A2] | 1 [A2] | TTFT | <= 1.5 s [A4] | [S1][A1][A2][A4] |
| WL-03 | Accuracy of the quantised 3B model | Llama 3.2 3B Instruct | 3.21B [S1] | INT4 group-wise weights, INT8 activations [A1] | MMLU 5-shot prompts [S2] | One answer [S2] | 1 [A2] | MMLU relative to BF16 | >= 97% of the BF16 score of 63.4 [S2] | [S2][A1] |
| WL-04 | Chat decode, small assistant | Llama 3.2 1B Instruct | 1.23B [S1] | INT4 group-wise weights, INT8 activations [A1] | 1024 tokens [A2] | 256 tokens [A2] | 1 [A2] | Decode tokens/s per user | >= 18 tokens/s [A3] | [S1][S10][A1][A2][A3] |
| WL-05 | Chat first token, small assistant | Llama 3.2 1B Instruct | 1.23B [S1] | INT4 group-wise weights, INT8 activations [A1] | 1024 tokens [A2] | 256 tokens [A2] | 1 [A2] | TTFT | <= 0.6 s [A4] | [S1][A1][A2][A4] |
| WL-06 | Accuracy of the quantised 1B model | Llama 3.2 1B Instruct | 1.23B [S1] | INT4 group-wise weights, INT8 activations [A1] | MMLU 5-shot prompts [S2] | One answer [S2] | 1 [A2] | MMLU relative to BF16 | >= 95% of the BF16 score of 49.3 [S2] | [S2][A1] |
| WL-07 | Chat decode, permissively licensed model | Qwen3-1.7B | 1.7B [S3] | INT4 group-wise weights, INT8 activations [A1] | 1024 tokens [A2] | 256 tokens [A2] | 1 [A2] | Decode tokens/s per user | >= 15 tokens/s [A3][A12] | [S3][S10][A1][A2][A3][A12] |
| WL-08 | Document summarisation, MLPerf Client intermediate length | Llama 3.2 3B Instruct | 3.21B [S1] | INT4 group-wise weights, INT8 activations [A1] | 3906 tokens [S5] | 128 tokens [S5] | 1 [A2] | TTFT | <= 6 s [A4] | [S1][S5][A1][A4][A5] |
| WL-09 | Content generation, MLPerf Client base model (stretch, above 3B) | Phi-4-mini-instruct | 3.8B [S4] | INT4 group-wise weights, INT8 activations [A1] | 128 tokens [S5] | 256 tokens [S5] | 1 [A2] | Decode tokens/s per user | >= 7 tokens/s [A3][A12] | [S4][S5][S10][A1][A3][A12] |
| WL-10 | Energy of 3B chat decode, module boundary | Llama 3.2 3B Instruct | 3.21B [S1] | INT4 group-wise weights, INT8 activations [A1] | 1024 tokens [A2] | 256 tokens [A2] | 1 [A2] | Decode tokens/J | >= 2.5 tokens/J [A6] | [S1][A1][A2][A6] |
| WL-11 | Object detection, one camera | YOLO11m | 20.1M [S8] | INT8 [A1] | 640 x 640 image [S8] | Boxes and classes [S8] | 1 (single stream) [A7] | Frames/s | >= 50 frames/s [A7] | [S8][A1][A7] |
| WL-12 | Accuracy of quantised detection | YOLO11m | 20.1M [S8] | INT8 [A1] | 640 x 640 COCO val image [S8] | Boxes and classes [S8] | 1 [A7] | mAP 50-95 relative to FP32 | >= 99% of the FP32 mAP of 51.5 [S8][A10] | [S8][A1][A10] |
| WL-13 | Multi-camera detection, edge box | YOLO11s | 9.4M [S8] | INT8 [A1] | 4 streams of 640 x 640 images [A7] | Boxes and classes [S8] | 4 streams [A7] | Frames/s per stream | >= 30 frames/s per stream [A7] | [S8][A1][A7] |
| WL-14 | Image classification, MLPerf Inference edge task | ResNet50-v1.5 | 25.6M [S9] | INT8 [A1] | 224 x 224 ImageNet image [S6] | One label [S6] | Offline scenario [S6] | Images/s | >= 400 images/s [A7] | [S6][S7][S9][A1][A7] |
| WL-15 | Accuracy of quantised classification | ResNet50-v1.5 | 25.6M [S9] | INT8 [A1] | 224 x 224 ImageNet image [S6] | One label [S6] | Offline scenario [S6] | Top-1 relative to FP32 | >= 99% of FP32 (76.46% top-1) [S6] | [S6][A1] |
| WL-16 | Energy of detection, module boundary | YOLO11m | 20.1M [S8] | INT8 [A1] | 640 x 640 image [S8] | Boxes and classes [S8] | 1 (single stream) [A7] | Frames/s per watt | >= 15 frames/s per W [A6] | [S8][A1][A6] |
| WL-17 | Concurrent assistant and camera, edge box | Llama 3.2 3B Instruct with YOLO11s | 3.21B and 9.4M [S1][S8] | INT4 weights and INT8 activations; INT8 [A1] | 1024 tokens; one 640 x 640 stream at 30 frames/s [A11] | 256 tokens; boxes [A11] | 1 chat and 1 stream [A11] | Decode tokens/s per user while detection holds 30 frames/s | >= 6 tokens/s [A11] | [S1][S8][A1][A11] |
| WL-18 | Pilot tile, bit-exact transformer kernels | Single-head attention and feed-forward block, model width 16, generated in-house | 2,048 [A8] | INT4 weights, INT8 activations [A8] | 8 tokens [A8] | 4 tokens [A8] | 1 [A8] | Bit-exact agreement with the golden model | 100% of output words [A9] | [S11][A8][A9] |

## Metric definitions

- **TTFT:** time from submitting the prompt to the first output token at the stated input length and batch 1, measured on the host through the module's runtime.
- **Decode tokens/s per user:** output tokens per second for one stream after the first token (one over the time per output token).
- **Decode tokens/J:** output tokens divided by the energy the module draws from its 3.3 V M.2 supply over the decode phase; the boundary is the module, host energy excluded.
- **Frames/s, images/s, frames/s per stream:** completed inferences per second at the stated input size; multi-stream rows report the slowest stream.
- **Frames/s per watt:** single-stream frames/s divided by the average module power over the run.
- **Relative accuracy:** the quantised score divided by the full-precision (BF16 or FP32) reference score on the same benchmark, in the MLPerf quality-target style [S6].
- **Bit-exact agreement:** every output word of the RTL, netlist or pilot silicon equals the Python golden model's output.

## Benchmark alignment

| Workload | Benchmark task | Round | Note |
| --- | --- | --- | --- |
| WL-08, WL-09 | MLPerf Client, intermediate summarisation (3906 in, 128 out) and content generation (128 in, 256 out) | v2.5 [S5] | MLPerf Client reports TTFT and tokens per second; its base models are Qwen3 8B and Phi-4 Mini Instruct [S5]. A result needs one of its runtime paths (ONNX Runtime GenAI, WindowsML, Qualcomm QNN, llama.cpp, OpenVINO or MLX) [S5]; the module's Linux runtime is not one of them yet, so these rows are internal targets aligned with the task shapes |
| WL-11, WL-12 | MLPerf Inference edge, object detection, `yolo v11` | v6.1 [S7] | The benchmark uses YOLO11l on a 1,525-image COCO subset with quality targets of 95% and 99% of FP32 [S6]; WL-11 uses YOLO11m to fit the MVP compute [A7] |
| WL-14, WL-15 | MLPerf Inference edge, image classification, `resnet50-v1.5` | v6.1 [S7] | Quality target 99% of FP32 (76.46% top-1); Single Stream, Multistream and Offline scenarios [S6]; the images/s target is ours [A7] |
| WL-01 to WL-07, WL-10 | None | MLPerf Inference edge summarisation uses Llama3.1-8B with no TTFT or TPOT limit at the edge [S6] | The 1 to 3B models are below the MLPerf Inference LLM size, so these rows align with model-card evaluations (MMLU) [S2] |
| WL-18 | None | Not applicable | Pilot correctness only |

## Pilot workload

WL-18 is the only workload the pilot tile runs. It is a single-head attention and feed-forward block of model width 16 with about 2,048 weights [A8], generated and trained in-house so its test vectors can be published. The tile has 8 input, 8 output and 8 bidirectional pins [S11], so weights stream in over the pins from the Tiny Tapeout demo board while activations stay in on-tile registers. The pilot proves the INT4 x INT8 MAC slice, the softmax, RMSNorm and SiLU units and the data path bit-exact against the Python golden model; it has no speed or energy target.

## Sizing checks

- **Decode bound (WL-01, WL-04, WL-07, WL-09):** at the 34.1 GB/s of a 64-bit LPDDR4X bus at 4266 MT/s [S10][A3], reading the whole 4-bit model per token bounds Llama 3.2 3B at about 14.0 tokens/s (2,435 MB [S1]) and 1B at about 31.5 tokens/s (1,083 MB [S1]); Qwen3-1.7B at about 31 tokens/s and Phi-4-mini at about 15.5 tokens/s [A12]. Each target is about 50% to 57% of its bound [A3].
- **TTFT bound (WL-02, WL-05, WL-08):** prefill needs about 2 × P × N operations: 6.6 × 10^12 for 3B at 1024 tokens, 2.5 × 10^12 for 1B at 1024 tokens and 25.1 × 10^12 for 3B at 3906 tokens [S1][S5][A4]. At 50% of a 10 TOPS INT8 array that is about 1.3 s, 0.5 s and 5.0 s [A4], inside the targets.
- **KV cache (WL-08):** 2 × 28 layers × 8 KV heads × 128 head dimension × 4096 tokens × 1 byte ≈ 235 MB at INT8 [A5], which fits beside the 2,435 MB 3B model [S1] in 4 GB.
- **Vision (WL-11, WL-13, WL-14):** YOLO11m needs 68.1 GFLOPs per 640 x 640 frame [S8], so 50 frames/s needs about 3.4 TOPS sustained; four YOLO11s streams at 30 frames/s need about 2.6 TOPS (21.6 GFLOPs per frame [S8]); ResNet50-v1.5 at 8.2 GOPS per image [S9] needs about 3.3 TOPS for 400 images/s. Each is at most 34% of a 10 TOPS INT8 array [A7].
- **Context:** the first LLM-capable M.2 modules show where these targets sit. Hailo claims first-token latency under 1 second and over 10 tokens/s on 2B models [S12]; a January 2026 review measured a Hailo-10H at 2.60 tokens/s on Llama 3.2 3B [S13]. S2 replaces this context with normalised `COMP-` benchmarks.

## Sources

- [S1] Meta, Llama 3.2 1B model card, read 2026-12-14: 1.23B (1B) and 3.21B (3B) parameters; released 2024-09-25; Llama 3.2 Community License; quantised variants use 4-bit group-wise weights (group size 32) and 8-bit per-token dynamic activations; SpinQuant files of 1,083 MB (1B) and 2,435 MB (3B). https://huggingface.co/meta-llama/Llama-3.2-1B
- [S2] Meta, Llama 3.2 3B Instruct model card, read 2026-12-14: MMLU 5-shot, BF16 against SpinQuant and QLoRA: 3B 63.4, 62 and 62.4; 1B 49.3, 47.3 and 49.0. https://huggingface.co/meta-llama/Llama-3.2-3B-Instruct
- [S3] Qwen, Qwen3-1.7B model card, read 2026-12-14: 1.7B parameters (1.4B non-embedding), 28 layers, 16 query and 8 KV heads, 32,768-token context, Apache-2.0. https://huggingface.co/Qwen/Qwen3-1.7B
- [S4] Microsoft, Phi-4-mini-instruct model card, read 2026-12-14: 3.8B parameters, 128K context, vocabulary of 200,064 tokens, MIT licence, released February 2025. https://huggingface.co/microsoft/Phi-4-mini-instruct
- [S5] MLCommons, MLPerf Client page, read 2026-12-14: version 2.5; base models Qwen3 8B and Phi-4 Mini Instruct; content generation 128 in and 256 out; intermediate summarisation 3906 in and 128 out; metrics TTFT and tokens per second; runtime paths ONNX Runtime GenAI, WindowsML, Qualcomm NativeQNN, llama.cpp, Intel OpenVINO and Apple MLX. https://mlcommons.org/benchmarks/client/
- [S6] MLCommons, MLPerf Inference rules, edge benchmark table, read 2026-12-14 (copy of 2026-10-27): ResNet50-v1.5 on ImageNet 224 x 224 at 99% of FP32 (76.46%), Single Stream, Multistream and Offline; YOLO11l on a 1,525-image COCO 2017 subset at 95% and 99% of FP32; Llama3.1-8B summarisation; no TTFT or TPOT limits in the edge table. https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc
- [S7] MLCommons, inference repository README, read 2026-12-14: MLPerf Inference v6.1 benchmark table with `llama3.1-8b` (edge and datacenter), `resnet50-v1.5` and `yolo v11` (edge). https://github.com/mlcommons/inference
- [S8] Ultralytics, YOLO11 documentation, read 2026-12-14: at 640 x 640, YOLO11s 9.4M parameters, 21.6 GFLOPs, mAP 47.0; YOLO11m 20.1M parameters, 68.1 GFLOPs, mAP 51.5; released 2024-09-27; AGPL-3.0 and enterprise licences. https://docs.ultralytics.com/models/yolo11/
- [S9] Reddi et al., "MLPerf Inference Benchmark", arXiv 1911.02549, read 2026-12-14: ResNet-50 v1.5 has 25.6M parameters and 8.2 GOPS per 224 x 224 input. https://ar5iv.labs.arxiv.org/html/1911.02549
- [S10] Micron, LPDDR4X/LPDDR4 SDRAM datasheet (z42m), Rev. I 04/2023, read 2026-12-14: 4266 Mb/s per pin; each die 2 channels x 16 I/O. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/8606/z42m-embedded-lpddr4x-lpddr4.pdf
- [S11] Tiny Tapeout, ttsky-verilog-template `info.yaml`, read 2026-12-14: eight input, eight output and eight bidirectional pins per project; tiles of about 167 x 108 µm. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S12] Hailo, Hailo-10H general availability press release, 2025-07-22, read 2026-12-14: first-token latency under 1 second and over 10 tokens per second on 2B language and vision-language models. https://hailo.ai/?p=26236
- [S13] CNX Software, Raspberry Pi AI HAT+ 2 review, 2026-01-20, read 2026-12-14: Hailo-10H measured 2.60 tokens/s on Llama3.2 3B and 6.74 tokens/s on Qwen 2.5 instruct 1.5B. https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/

## Assumptions

- [A1] Production numerics: LLM weights at 4-bit group-wise (group 32) with 8-bit activations, as Meta's quantised Llama 3.2 variants use [S1]; KV cache at 8-bit; vision at INT8. S4 numerics work confirms the accuracy rows.
- [A2] Interactive operating point: batch 1, a chat turn of 1024 input and 256 output tokens; one user per module.
- [A3] Decode targets set at about 50% to 57% of the memory bound: 34.1 GB/s (4266 MT/s × 64 bits ÷ 8) divided by the bytes read per token (the whole 4-bit model file). 3B: 14.0 tokens/s bound, target 8; 1B: 31.5 bound, target 18; Qwen3-1.7B: about 31 bound, target 15; Phi-4-mini: about 15.5 bound, target 7. The 64-bit bus is the MVP scope declared in the ideation.
- [A4] TTFT targets from prefill arithmetic: 2 × parameters × input tokens operations at 50% utilisation of a 10 TOPS INT8 array (the MVP compute in the ideation), with margin for attention terms and host overhead.
- [A5] KV-cache arithmetic for Llama 3.2 3B: 28 layers, 8 KV heads, head dimension 128 (from the model's config.json as recalled, not re-read; S4 verifies), 4096 tokens, 1 byte per element.
- [A6] Energy targets at the module boundary: 8 tokens/s within about 3 W gives about 2.7 tokens/J, target 2.5; 50 frames/s within about 3.3 W gives 15 frames/s per W. The 3 W typical power is the MVP scope declared in the ideation.
- [A7] Vision operating points: 30 frames/s per camera, four cameras per edge box, YOLO11m for the single-camera row and YOLO11s for multi-camera; targets need at most 34% of a 10 TOPS INT8 array sustained.
- [A8] Pilot model: one attention and feed-forward block, model width 16, about 2,048 INT4 weights (4 × 16 × 16 attention plus 2 × 16 × 32 feed-forward), 8 input and 4 output tokens, trained in-house on a public dataset; sized so activations fit on-tile registers.
- [A9] Method: the pilot passes only on exact agreement of every output word with the golden model.
- [A10] Detection accuracy target of 99% of FP32, mirroring the stricter MLPerf `yolo-99` quality level [S6].
- [A11] Concurrency case of the edge-box job: one chat stream with one camera at 30 frames/s; the decode target drops from 8 to 6 tokens/s to leave DRAM bandwidth for detection.
- [A12] Model sizes at 4-bit body and 8-bit embeddings, estimated: Qwen3-1.7B about 1.1 GB (1.4B non-embedding parameters at 4 bits plus about 0.3B embedding parameters at 8 bits [S3]); Phi-4-mini about 2.2 GB (3.8B parameters with a 200,064-token vocabulary [S4]; an embedding width of 3072 is recalled, not read, so about 0.6B embedding parameters at 8 bits and 3.2B at 4 bits). Recompute from the exported files in S4.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | product-manager | First draft: 18 workloads (LLM chat and summarisation, vision detection and classification, energy, concurrency, pilot) with sizing checks |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
