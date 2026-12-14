# Benchmarks: client NPU IP (CN-4K, IDEA-01)

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-PR-BENCHMARKS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: client-npu-ip · Segment: client laptop and desktop SoCs (licensable NPU IP) · As of: 2026-12-14

## Method

- Each row keeps the raw Result and Unit exactly as the source gives them; Normalized puts the result on the basis below, or stays `n/a` when the source does not give enough to do so honestly.
- **Decode basis.** Small-LLM decode is memory-bound, so decode rates measured on different models are put on one basis as the weight-read bandwidth they imply: tokens/s × parameters × weight bits ÷ 8, in GB/s [A1]. This compares how well each NPU turns memory bandwidth into tokens, not its compute; KV-cache traffic is ignored, which slightly favours longer-context runs.
- **Vision basis.** ResNet-50 at 224 × 224 INT8 (WL-11): inferences/s, and utilisation = inferences/s × 8.2 × 10⁹ operations ÷ peak TOPS [A2]. SingleStream latency results are inverted to inferences/s and are not the same scenario as our Offline target; that difference is stated on each row.
- Derived values use `normalize.py derive` and `normalize.py ceiling`; each carries an `[A#]` tag naming its inputs.
- Confidence: High = MLPerf-audited or a datasheet that states the conditions; Medium = vendor claim or vendor-published benchmark run without full conditions; Low = third party or estimate; lowered one level when Normalized needs an assumed parameter count or precision.
- Scenarios use MLPerf names; `n/a` when a claim or suite names none. A reference the brief measures against is a `BASELINE-<slug>` row.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| MLPerf Client v2.5 | Qwen3 8B; Phi-4 Mini Instruct | 128/256 (content generation), 830/256 (structured text), 3,906/128 (summarisation) | not fixed by the suite; recorded per row | set by the suite | single user; TTFT (s) and tokens/s after the first token | [S1] |
| MLPerf Inference edge | ResNet50-v1.5 | 224 × 224 ImageNet image, one label | as submitted | 99% of FP32 (76.46% top-1) | SingleStream, MultiStream, Offline | [S2] |
| This project, decode | Phi-4-mini-instruct, 3.8B (WL-01); 8B class (WL-05) | 128/256 (WL-01); 830/256 (WL-05) | INT4 weights, 16-bit activations | at least 98% of BF16 (WL-04) | batch 1; decode tokens/s, normalised to weight-read GB/s | [S19] (WL-01, WL-04, WL-05) |
| This project, prefill | Phi-4-mini-instruct | 128 in (WL-02) | INT4 weights, 16-bit activations | WL-04 | batch 1; TTFT at most 0.5 s | [S19] (WL-02) |
| This project, vision | ResNet50-v1.5 | 224 × 224 | INT8 | 99% of FP32 (WL-12) | Offline; at least 600 inferences/s | [S19] (WL-11, WL-12) |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-intel-npu-4 | MLPerf Client v0.6, NPU, Intel-published run | Llama 2 7B | n/a (not stated) | n/a | 18.55 | tokens/s | 64.9 [A3] | GB/s | [S3] | Low |
| BM-02 | COMP-intel-npu-4 | MLPerf Client v0.6, NPU, Intel-published run | Llama 2 7B | n/a (not stated) | n/a | 1.09 | s | n/a | n/a | [S3] | Medium |
| BM-03 | COMP-qualcomm-snapdragon-x-elite | Qualcomm AI Hub, Genie runtime (GENIEX_QAIRT), NPU | Llama 3 8B Instruct | INT4 weights, 16-bit activations (w4a16) | n/a | 10.623 | tokens/s | 42.5 [A4] | GB/s | [S4] | Medium |
| BM-04 | COMP-qualcomm-snapdragon-x2-elite | Qualcomm AI Hub, Genie runtime (GENIE), NPU | Llama 3 8B Instruct | INT4 weights, 16-bit activations (w4a16) | n/a | 22.196 | tokens/s | 88.8 [A4] | GB/s | [S4] | Medium |
| BM-05 | COMP-qualcomm-snapdragon-x-elite | Qualcomm AI Hub, QNN_DLC, NPU | ResNet50 | INT8 (w8a8) | SingleStream | 0.963 | ms | 1038 [A5] | inferences/s | [S5] | Medium |
| BM-06 | COMP-qualcomm-snapdragon-x2-elite | Qualcomm AI Hub, ONNX Runtime, NPU | ResNet50 | INT8 (w8a8) | SingleStream | 0.423 | ms | 2364 [A5] | inferences/s | [S5] | Medium |
| BM-07 | COMP-amd-xdna-2 | MLPerf Client v1.0, Ryzen AI 9 HX 375, hybrid NPU and iGPU, AMD-published | Phi-3.5 mini | n/a (not stated) | n/a | >27 | tokens/s | n/a | n/a | [S6] | Low |
| BM-08 | COMP-arm-ethos-u85 | Arm demo on FPGA, 512 MACs at 32 MHz | Tiny Llama2, 15M parameters | INT8 weights [S8] | n/a | 7.5 | tokens/s | n/a | n/a | [S7] | Low |
| BM-09 | COMP-expedera-origin-e6 | Vendor claim, 7 nm test chip, configuration not stated | ResNet-50 | INT8 [S9] | n/a | 2000 | inferences/s/W | 2000 [A6] | inferences/s/W | [S9] | Low |
| BM-10 | BASELINE-phi-silica | Microsoft claim, Copilot+ PC NPU (40+ TOPS) | Phi Silica (from Phi-3.5-mini) | INT4 weights, 16-bit activations | n/a | 0.23 | s | 0.23 [A7] | s | [S10] | Medium |
| BM-11 | BASELINE-phi-silica | Microsoft claim, Copilot+ PC NPU (40+ TOPS) | Phi Silica (from Phi-3.5-mini) | INT4 weights, 16-bit activations | n/a | 20 | tokens/s | 38.0 [A7] | GB/s | [S10] | Low |
| BM-12 | BASELINE-cpu-oneplus12 | Meta model card, ExecuTorch on a phone CPU (OnePlus 12) | Llama 3.2 3B, SpinQuant | INT4 weights | n/a | 19.7 | tokens/s | 31.6 [A8] | GB/s | [S11] | Medium |
| BM-13 | OURS | Target, WL-01 | Phi-4-mini-instruct | INT4 weights, 16-bit activations | n/a | 12 | tokens/s | 22.8 [A9] | GB/s | [S19] (WL-01) | Medium |
| BM-14 | OURS | Target, WL-02 | Phi-4-mini-instruct | INT4 weights, 16-bit activations | n/a | 0.5 | s | 0.5 [A9] | s | [S19] (WL-02) | Medium |
| BM-15 | OURS | Target, WL-05 | Qwen3 8B | INT4 weights, 16-bit activations | n/a | 6 | tokens/s | 24.0 [A9] | GB/s | [S19] (WL-05) | Medium |
| BM-16 | OURS | Target, WL-11 | ResNet50-v1.5 | INT8 | Offline | 600 | inferences/s | 600 [A9] | inferences/s | [S19] (WL-11) | Medium |

## Reading the table

- **Decode.** The shipping client NPUs turn about 42 to 89 GB/s of weight reads into tokens on 7B to 8B models (BM-01, BM-03, BM-04) [A3][A4]; Phi Silica's 20 tokens/s is about 38 GB/s (BM-11) [A7], and a phone CPU already reaches about 32 GB/s on a 3B model (BM-12) [A8]. Our WL-01 target of 12 tokens/s is about 23 GB/s (BM-13) [A9]: below every shipping NPU and below the phone CPU baseline. The target is not a lead; it is the floor a single CN-4K core must clear. Decode is memory-bound: Intel NPU 4's 18.55 tokens/s uses about 0.5% of its 48 peak TOPS (`normalize.py derive`, 7B parameters) [A3], and Snapdragon X2 Elite's 22.2 tokens/s sits under the 38 tokens/s bandwidth ceiling of its 152 GB/s memory on an 8B, 4-bit model (`normalize.py ceiling`) [A4][S12].
- **Prefill.** Phi Silica reaches 230 ms to first token on a short prompt with a 40+ TOPS NPU (BM-10) [S10]; our 0.5 s target for 128 tokens (BM-14) on about a fifth of the compute is consistent with that (WL-02 sanity check) [A9]. Intel's 1.09 s (BM-02) is for a 7B model on MLPerf Client v0.6 prompts whose lengths the page does not state [S3].
- **Vision.** Snapdragon X Elite and X2 Elite run ResNet50 at 1,038 and 2,364 inferences/s in SingleStream (BM-05, BM-06) [A5], about 19% and 24% of their 45 and 80 peak TOPS [A2][A5]. Our Offline target of 600 inferences/s (BM-16) needs about 48% of 10.24 TOPS [A2][A9]; Offline batching normally reaches higher utilisation than batch-1 SingleStream, but our target has no measured evidence behind it yet.
- **Efficiency.** Expedera's claimed 2,000 ResNet-50 inferences/s/W at 7 nm (BM-09) [S9] is the only published per-watt vision figure among the IP vendors; it has no stated configuration or voltage.

## Not comparable yet

- **Licensable IP performance on our workloads.** Cadence, MIPS, Ceva, VeriSilicon and Quadric publish peak TOPS and efficiency claims but no LLM tokens/s, TTFT or ResNet-50 result on a stated configuration in the sources read [S13][S14][S15][S16][S17]. They cannot be placed on the decode or vision basis.
- **AMD hybrid results.** AMD's MLPerf Client v1.0 figures (over 27 tokens/s on a Ryzen AI 9 HX 375; 61 tokens/s and under 0.7 s to first token on a Ryzen AI Max+ 395) run decode on the iGPU in hybrid mode [S6]; they are not NPU results. AMD's Ryzen AI 1.3 documentation gives only speedups over a CPU baseline, not absolute figures [S18].
- **Qualcomm TTFT ranges.** AI Hub gives TTFT ranges (0.21 to 6.68 s on X Elite, 0.14 to 4.40 s on X2 Elite for Llama 3 8B) without the prompt length of each end [S4].
- **Ethos-U85 LLM demo.** 7.5 to 8 tokens/s on a 15M-parameter model on an FPGA at 32 MHz [S7] says nothing about client-class models; Arm projects up to ten times faster in an SoC, which is a projection, not a measurement.
- **Camera and audio effects.** No vendor publishes Studio Effects frame rates or energy, so WL-06 to WL-08 have no competitor rows.
- **Power and energy.** No client NPU publishes power during a benchmark, so no tokens/J or inferences/s/W can be derived for them.

## Sources

- [S1] MLCommons, MLPerf Client page, version 2.5, undated: base LLMs Qwen3 8B and Phi-4 Mini Instruct; category token lengths; TTFT and tokens per second. https://mlcommons.org/benchmarks/client/ (accessed 2026-12-14)
- [S2] MLCommons, MLPerf Inference rules (inference_policies, master), undated: ResNet50-v1.5 at 224 × 224, quality 99% of FP32 (76.46%), SingleStream, MultiStream and Offline. https://raw.githubusercontent.com/mlcommons/inference_policies/master/inference_rules.adoc (accessed 2026-12-14)
- [S3] Intel Newsroom, "Intel Achieves First, Only Full NPU Support in MLPerf Client v0.6 Benchmark", 2025-05-05: Llama 2 7B; NPU first token in 1.09 s; NPU throughput 18.55 tokens/s; Core Ultra 9 288V. https://www.intel.com/content/www/us/en/newsroom/news/artificial-intelligence/intel-achieves-first-only-full-npu-support-mlperf-client-v0-6-benchmark.html (accessed 2026-12-14)
- [S4] Qualcomm, Llama-v3-8B-Instruct model card (Hugging Face, AI Hub Models v0.66.0), undated: w4a16, context 4,096; Snapdragon X Elite 10.623 tokens/s (GENIEX_QAIRT), TTFT 0.21 to 6.68 s; Snapdragon X2 Elite 22.196 tokens/s (GENIE), TTFT 0.14 to 4.40 s. https://huggingface.co/qualcomm/Llama-v3-8B-Instruct (accessed 2026-12-14)
- [S5] Qualcomm, ResNet50 model card commit v0.47.0 (Hugging Face), committed 26 February (year not shown): w8a8 on the NPU, Snapdragon X Elite 0.963 ms (QNN_DLC), Snapdragon X2 Elite 0.423 ms (ONNX). https://huggingface.co/qualcomm/ResNet50/commit/49ca8f8a8b70c03d10e8eec6f0c17eca26868aa8 (accessed 2026-12-14)
- [S6] AMD, "Unlocking Peak AI Performance with MLPerf Client v1.0 on AMD Ryzen AI Processors", 2025-08-15: Ryzen AI 9 HX 375 hybrid NPU and iGPU over 27 tokens/s on Phi-3.5; Ryzen AI Max+ 395 up to 61 tokens/s and first token under 0.7 s. https://www.amd.com/en/developer/resources/technical-articles/2025/unlocking-peak-ai-performance-with-mlperf-client-on-ryzen-ai-.html (accessed 2026-12-14)
- [S7] Arm Newsroom, small language models at the edge, 2024-11-13: Tiny Llama2 with 15 million parameters at 7.5 to 8 tokens/s on a 512-MAC Ethos-U85 on an FPGA at 32 MHz; up to ten times faster projected in an SoC. https://newsroom.arm.com/blog/small-language-model-generative-ai-edge (accessed 2026-12-14)
- [S8] Arm Newsroom, "Arm Ethos-U85", 2024-04-09: INT8 weights with INT8 or INT16 activations. https://newsroom.arm.com/blog/ethos-u85 (accessed 2026-12-14)
- [S9] Design & Reuse (Expedera press release), 2021-04-19: up to 18 TOPS/W at 7 nm; 2,000 ResNet-50 inferences/s/W; 7 nm test chip; INT8 MAC configurations. https://us.design-reuse.com/news/49825/expedera-neural-engine-ip-ai-inference.html (accessed 2026-12-14)
- [S10] Microsoft Windows Experience Blog, "Phi Silica, small but mighty on-device SLM", 2024-12-06: derived from Phi-3.5-mini; 230 ms first token for short prompts; up to 20 tokens/s; 4-bit weights, 16-bit activations. https://blogs.windows.com/windowsexperience/2024/12/06/phi-silica-small-but-mighty-on-device-slm/ (accessed 2026-12-14)
- [S11] Meta, Llama 3.2 3B model card (Hugging Face), 2024-09-25: 3.21B parameters; SpinQuant 4-bit model at 19.7 tokens/s on a OnePlus 12 CPU with ExecuTorch. https://huggingface.co/meta-llama/Llama-3.2-3B (accessed 2026-12-14)
- [S12] Tom's Hardware, Snapdragon X2 Elite, 2025-09-24: LPDDR5X-9523, 128-bit, 152 GB/s on X2 Elite. https://www.tomshardware.com/pc-components/cpus/qualcomms-new-snapdragon-x2-elite-extreme-and-elite-chips-for-pcs-stretch-up-to-a-record-5-ghz-3nm-arm-chips-sport-new-oryon-prime-cores (accessed 2026-12-14)
- [S13] Cadence, Neo NPU product page, 2024-03-06: efficiency claims without numbers. https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html (accessed 2026-12-14)
- [S14] MIPS, ARC NPX6 product page, modified 2026-06-03: up to 30 TOPS/W, no workload result. https://mips.com/processor-solutions/arc-npx6/ (accessed 2026-12-14)
- [S15] Design & Reuse, Ceva NeuPro-M listing, undated: up to 350 TOPS/W, no workload result. https://us.design-reuse.com/sip/npu-ip-family-for-generative-and-classic-ai-with-highest-power-efficiency-scalable-and-future-proof-ip-50318/ (accessed 2026-12-14)
- [S16] VeriSilicon, press release, 2025-06-09: LLaMA-7B and Stable Diffusion supported, no rates. https://verisilicon.com/en/PressRelease/mobileNPU (accessed 2026-12-14)
- [S17] Edge AI and Vision Alliance (Quadric press release), 2024-07-16: TOPS ranges, no workload result. https://www.edge-ai-vision.com/2024/07/quadrics-3rd-generation-chimera-gpnpu-product-family-expands-to-864-tops-adds-automotive-grade-safety-enhanced-versions/ (accessed 2026-12-14)
- [S18] AMD, Ryzen AI Software 1.3 documentation, LLM overview, 2024-07-29: hybrid execution on a Ryzen AI 9 HX 375, 1,024 input and 64 output tokens; speedups over a CPU baseline only. https://ryzenai.docs.amd.com/en/1.3/llm/overview.html (accessed 2026-12-14)
- [S19] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.1: targets WL-01 (12 tokens/s), WL-02 (0.5 s), WL-05 (6 tokens/s) and WL-11 (600 inferences/s).

## Assumptions

- [A1] Decode normalisation: weight-read bandwidth = tokens/s × parameters × weight bits ÷ 8, in GB/s; KV-cache and activation traffic ignored. The unit `GB/s` here means implied weight-read bandwidth, not measured memory traffic.
- [A2] ResNet-50 v1.5 takes about 8.2 × 10⁹ operations (4.1 × 10⁹ multiply-accumulates) per 224 × 224 image, the commonly quoted figure, not re-read for this file; utilisation = inferences/s × 8.2 × 10⁹ ÷ peak TOPS from `competitors.md`.
- [A3] Llama 2 7B taken as 7 × 10⁹ parameters at 4-bit weights, as client NPU runs of MLPerf Client use; the Intel page does not state the precision: 18.55 × 7 × 0.5 = 64.9 GB/s; achieved compute 18.55 × 2 × 7 × 10⁹ = 0.26 TOPS, 0.5% of 48 TOPS (`normalize.py derive`).
- [A4] Llama 3 8B taken as 8 × 10⁹ parameters at the card's 4-bit weights: 10.623 × 8 × 0.5 = 42.5 GB/s; 22.196 × 8 × 0.5 = 88.8 GB/s, under the 38 tokens/s ceiling of 152 GB/s on 4 GB of weights (`normalize.py ceiling`).
- [A5] SingleStream latency inverted to inferences/s: 1,000 ÷ 0.963 ms = 1,038; 1,000 ÷ 0.423 ms = 2,364. Utilisation: 1,038 × 8.2 × 10⁹ ÷ 45 × 10¹² = 19%; 2,364 × 8.2 × 10⁹ ÷ 80 × 10¹² = 24%. Qualcomm's ResNet50 is taken as the 224 × 224 model of the MLPerf basis.
- [A6] Expedera's figure is kept as claimed; it is the same unit as the basis but its configuration, voltage and clock are not stated.
- [A7] Phi Silica's parameter count is not stated; it is derived from Phi-3.5-mini, taken as 3.8 × 10⁹ parameters at 4-bit weights: 20 × 3.8 × 0.5 = 38.0 GB/s. Its short-prompt TTFT is compared with our 128-token WL-02 prompt.
- [A8] 19.7 × 3.21 × 0.5 = 31.6 GB/s for the 4-bit Llama 3.2 3B on a phone CPU.
- [A9] Our targets from `docs/product-research/concept/workload-catalogue.md` version 0.1: 12 × 3.8 × 0.5 = 22.8 GB/s (WL-01); 6 × 8 × 0.5 = 24.0 GB/s (WL-05); WL-02 0.5 s; WL-11 600 inferences/s, about 600 × 8.2 × 10⁹ ÷ 10.24 × 10¹² = 48% utilisation of a CN-4K core.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: 16 rows on a decode-bandwidth basis and a ResNet-50 basis; licensable IP results listed as not comparable |
| 1.0 | 2026-12-14 | example product owner | Approved for G1 (auto) |
