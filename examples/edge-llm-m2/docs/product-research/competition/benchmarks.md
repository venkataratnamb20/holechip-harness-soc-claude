# Benchmarks: edge-llm-m2 M.2 LLM and vision accelerator module

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-PR-BENCHMARKS | 1.0 | Approved | 2026-12-14 | competitive-analyst |

Project: edge-llm-m2 · Segment: M.2 AI accelerator modules for industrial PCs, edge boxes and PCs · As of: 2026-12-14

## Method

- Each row keeps the raw Result and Unit exactly as the source gives them; Normalized puts the result on the project basis below, or stays `n/a` when the source does not give enough to do so honestly.
- Bounds such as "over N tokens/s" are written `>N`; they are claims, not measurements.
- None of the seven competitors has an MLPerf Inference or MLPerf Client result on the pages read; every row is a vendor claim (Medium at best) or a third-party measurement (Low). Rows normalised by scaling (model size, FLOPs) drop to Low.
- Decode is memory-bound, so LLM results on other models are scaled to the WL-01 model by the bytes of weights read per token (unit `3B-eq tokens/s`, [A1]); vision results on other YOLO models are scaled by GFLOPs per frame (unit `YOLO11m-eq frames/s`, [A3]). Both scalings assume the same utilisation across models, which is only roughly true.
- `OURS` rows are the S1 targets from the workload catalogue; `BASELINE-rpi5-cpu` is the host-CPU fallback the module must beat.
- Derived metrics come from `normalize.py derive`: tokens/J = tokens/s ÷ W; speedup = result ÷ baseline.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Project basis, LLM decode (WL-01) | Llama 3.2 3B Instruct | 1024 / 256 tokens | INT4 group-wise weights, INT8 activations | at least 97% of the BF16 MMLU score (WL-03) | SingleStream, batch 1; decode tokens/s per user; target at least 8 | WL-01, WL-03 |
| Project basis, LLM energy (WL-10) | Llama 3.2 3B Instruct | 1024 / 256 tokens | as WL-01 | as WL-03 | decode tokens/J at the module boundary; target at least 2.5 | WL-10 |
| Project basis, detection (WL-11) | YOLO11m | 640 x 640 image | INT8 | at least 99% of FP32 mAP (WL-12) | SingleStream; frames/s; target at least 50 | WL-11, WL-12 |
| Project basis, detection energy (WL-16) | YOLO11m | 640 x 640 image | INT8 | as WL-12 | frames/s per W at the module boundary; target at least 15 | WL-16 |
| MLPerf Inference edge, v6.1 | YOLO11l; ResNet50-v1.5 | 640 x 640 COCO subset; 224 x 224 ImageNet | as submitted | 95% and 99% of FP32 mAP; 99% of FP32 top-1 | SingleStream, MultiStream, Offline | [S5] |
| MLPerf Client v2.5 | Qwen3 8B; Phi-4 Mini Instruct | 128 / 256 up to 3906 / 128 tokens | not fixed | set by the suite | TTFT and tokens/s, single user | [S6] |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-hailo-10h | Third-party measurement on a Raspberry Pi 5 host (CNX review) | Llama 3.2 3B | n/a | SingleStream | 2.60 | tokens/s | 2.60 [A1] | 3B-eq tokens/s | [S1] | Low |
| BM-02 | COMP-hailo-10h | Third-party measurement on a Raspberry Pi 5 host (CNX review) | Qwen 2.5 instruct 1.5B | n/a | SingleStream | 6.74 | tokens/s | n/a | n/a | [S1] | Low |
| BM-03 | COMP-hailo-10h | Vendor claim: decode rate | 2B language and vision-language models, not named | n/a | n/a | >10 | tokens/s | n/a | n/a | [S2] | Medium |
| BM-04 | COMP-hailo-10h | Vendor claim: time to first token | 2B language and vision-language models, not named | n/a | n/a | <1 | s | n/a | n/a | [S2] | Medium |
| BM-05 | COMP-hailo-10h | Third-party system power during decode (Pi 5 with the HAT) | DeepSeek R1 1.5B | n/a | SingleStream | 6.72 | tokens/s | 0.91 [A4] | tokens/J | [S1] | Low |
| BM-06 | BASELINE-rpi5-cpu | Third-party measurement, host CPU only (CNX review) | Llama 3.2 3B | n/a | SingleStream | 4.78 | tokens/s | 4.78 [A1] | 3B-eq tokens/s | [S1] | Low |
| BM-07 | COMP-hailo-10h | Speedup over the Raspberry Pi 5 CPU on the same model | Llama 3.2 3B | n/a | SingleStream | 2.60 | tokens/s | 0.54 [A5] | x | [S1] | Low |
| BM-08 | COMP-nxp-ara240 | Vendor claim: decode rate | Llama2-7B | n/a | n/a | 14 | tokens/s | 20.1 [A2] | 3B-eq tokens/s | [S3] | Low |
| BM-09 | COMP-nxp-ara240 | Vendor claim: decode energy at typical power | Llama2-7B | n/a | n/a | 14 | tokens/s | 3.1 [A6] | 3B-eq tokens/J | [S3] | Low |
| BM-10 | COMP-nxp-ara240 | Vendor claim: detection throughput | YOLOv8n | n/a | n/a | 313 | inferences/s | 40.0 [A3] | YOLO11m-eq frames/s | [S3][S7] | Low |
| BM-11 | COMP-deepx-dx-m1 | Vendor brochure: detection throughput at 640 x 640 | YOLOv8m | INT8 | n/a | 133.60 | frames/s | 154.8 [A3] | YOLO11m-eq frames/s | [S4][S7][S8] | Low |
| BM-12 | COMP-deepx-dx-m1 | Vendor brochure: detection efficiency at 2.76 W NPU power | YOLOv8m | INT8 | n/a | 48.32 | frames/s per W | 31.0 [A7] | YOLO11m-eq frames/s per W | [S4][S7][S8][S9] | Low |
| BM-13 | COMP-axelera-ai-metis | Vendor benchmark page: inference-only detection at 640 x 640 | YOLOv8m | n/a | n/a | 235 | frames/s | 272.3 [A3] | YOLO11m-eq frames/s | [S10][S7][S8] | Low |
| BM-14 | COMP-axelera-ai-metis | Vendor benchmark page: detection efficiency at the 10 W TDP | YOLOv8m | n/a | n/a | 235 | frames/s | 27.2 [A7] | YOLO11m-eq frames/s per W | [S10][S11][S7][S8] | Low |
| BM-15 | OURS | Project target WL-01 | Llama 3.2 3B Instruct | INT4 weights, INT8 activations | SingleStream | 8 | tokens/s | 8 [A1] | 3B-eq tokens/s | WL-01, [S16] | Low |
| BM-16 | OURS | Project target WL-02 | Llama 3.2 3B Instruct | INT4 weights, INT8 activations | SingleStream | 1.5 | s | 1.5 [A8] | s | WL-02, [S16] | Low |
| BM-17 | OURS | Project target WL-10 | Llama 3.2 3B Instruct | INT4 weights, INT8 activations | SingleStream | 2.5 | tokens/J | 2.5 [A8] | tokens/J | WL-10, [S16] | Low |
| BM-18 | OURS | Project target WL-11 | YOLO11m | INT8 | SingleStream | 50 | frames/s | 50 [A3] | YOLO11m-eq frames/s | WL-11, [S16] | Low |
| BM-19 | OURS | Project target WL-16 | YOLO11m | INT8 | SingleStream | 15 | frames/s per W | 15 [A7] | YOLO11m-eq frames/s per W | WL-16, [S16] | Low |

## Sanity checks

- **COMP-nxp-ara240 (BM-08).** Llama2-7B at 4-bit through a 64-bit LPDDR4 bus at 4266 MT/s (34.1 GB/s) has a decode ceiling of about 10.1 tokens/s; 14 tokens/s needs about 68 GB/s (ceiling about 20.2 tokens/s), a 128-bit bus, speculative decoding or fewer bits per weight (`normalize.py ceiling`) [S3][A9]. The fact sheet states neither the bus width nor the precision, so BM-08 and BM-09 stay Low and the claim is treated as an upper reference, not a measured rate.
- **COMP-hailo-10h (BM-01).** At 2.60 tokens/s on a 3B model the Hailo-10H reaches about a quarter of the ceiling a 32-bit LPDDR4X bus would allow (about 10.6 tokens/s at 17.1 GB/s) [S1][A9]; the bus width is not published, and the review notes its figures may include prompt processing [S1]. Hailo's own claim of over 10 tokens/s on 2B models [S2] suggests the measured rate reflects early software.
- **BASELINE-rpi5-cpu (BM-06, BM-07).** The Pi 5 CPU alone ran Llama 3.2 3B at 4.78 tokens/s, faster than the Hailo-10H at 2.60 tokens/s (speedup 0.54x) in the same review [S1]: on today's software the first LLM module does not beat a host CPU on a 3B model, which is the opening the MVP targets.
- **OURS (BM-15).** The 8 tokens/s target is 57% of the 14.0 tokens/s ceiling of a 34.1 GB/s bus reading the 2,435 MB 4-bit file per token (`normalize.py ceiling` gives 21.3 tokens/s counting only the 3.21B parameters at 4 bits) [S12][A1][A9].

## Not comparable yet

- BM-02 (Qwen 2.5 1.5B) and BM-03 and BM-04 (unnamed 2B models) have no model file size on the pages read, so they are not scaled to the 3B basis [S1][S2].
- COMP-edgecortix-sakura-ii, COMP-hailo-8 and COMP-memryx-mx3 publish no LLM or YOLO frame rate with conditions on the pages read [S13][S14][S15]; COMP-hailo-8 and COMP-memryx-mx3 cannot hold a 3B model at all (no DRAM).
- COMP-axelera-ai-metis publishes no LLM rate; the M.2 Max claims "double the token/second" of the M.2 without an absolute figure [S11].
- Axelera's YOLOv8l figure (181 frames/s) scales to a YOLO11m-equivalent rate far above its YOLOv8m figure, showing that GFLOP scaling across model sizes is rough [S10][A3]; only the YOLOv8m rows are used.
- No product has an MLPerf Inference edge or MLPerf Client result; a public result would need one of the MLPerf Client runtime paths [S6].

## Sources

- [S1] CNX Software, "Raspberry Pi AI HAT+ 2 review: a 40 TOPS AI accelerator tested with computer vision, LLM and VLM workloads", 2026-01-20, https://www.cnx-software.com/2026/01/20/raspberry-pi-ai-hat-2-review-a-40-tops-ai-accelerator-tested-with-computer-vision-llm-and-vlm-workloads/ (accessed 2026-12-14)
- [S2] Hailo, "Hailo Announces General Availability of Hailo-10H Edge AI Accelerator with Generative AI Capabilities", press release, 2025-07-22, https://hailo.ai/?p=26236 (accessed 2026-12-14)
- [S3] NXP, "Ara240 discrete NPU" fact sheet (Llama2-7B at 14 output tokens/s, YOLOv8n at 313 IPS, ResNet34 at 660 IPS, 6.5 W typical, up to 16 GB LPDDR4), undated, https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf (accessed 2026-12-14)
- [S4] DEEPX, "AI Accelerator Products" brochure, 2025-04-11 (YOLOv8m at 133.60 frames/s, 2.76 W NPU power, 48.32 frames/s per W, 640 x 640), https://deepx.ai/wp-content/uploads/2025/04/11164950/DEEPX-AI-Accelerator-Products-E-Brochure_2025-0411.pdf (accessed 2026-12-14)
- [S5] MLCommons, MLPerf Inference rules, edge benchmark table (copy of 2026-10-27), https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc (accessed 2026-12-14)
- [S6] MLCommons, "MLPerf Client" benchmark page (v2.5), https://mlcommons.org/benchmarks/client/ (accessed 2026-12-14)
- [S7] Ultralytics, YOLOv8 documentation (YOLOv8n 8.7, YOLOv8m 78.9 and YOLOv8l 165.1 GFLOPs at 640), undated, https://docs.ultralytics.com/models/yolov8/ (accessed 2026-12-14)
- [S8] Ultralytics, YOLO11 documentation (YOLO11m 68.1 GFLOPs at 640; YOLO11 released 2024-09-27), https://docs.ultralytics.com/models/yolo11/ (accessed 2026-12-14)
- [S9] DigiKey, "DX-M1 M.2 AI Acceleration Module" product highlight (5 W maximum module power), 2025-10-17, https://www.digikey.com/en/product-highlight/d/deepx/dx-m1-m2-ai-acceleration-module (accessed 2026-12-14)
- [S10] Axelera AI, "Metis AIPU benchmarks" page (YOLOv8m 235 frames/s inference-only; competitor data as of August 2026), https://axelera.ai/metis-aipu-benchmarks (accessed 2026-12-14)
- [S11] Axelera AI, "Metis M.2 datasheet", AX-000542-DS-9, 2025-07-25 (TDP 10 W), and the M.2 Max announcement of 2025-09-08 ("double the token/second"), https://docs.axelera.ai/assets/files/metis-m2-datasheet-7aaabc0fd72cba4edff377cbbe276c09.pdf and https://axelera.ai/news/axelera-ai-boosts-llms-at-the-edge-by-2x-with-metis-m.2-max-introduction (accessed 2026-12-14)
- [S12] Meta, Llama 3.2 1B model card (3.21B parameters; SpinQuant 3B file 2,435 MB), https://huggingface.co/meta-llama/Llama-3.2-1B (accessed 2026-12-14)
- [S13] EdgeCortix, "SAKURA-II modules and cards" page, undated, https://edgecortix.com/en/products/sakura-modules-and-cards (accessed 2026-12-14)
- [S14] Hailo, "Hailo-8 M.2 AI acceleration module" product page (performance shown as a chart only), undated, https://hailo.ai/products/ai-accelerators/hailo-8-m2-ai-acceleration-module/ (accessed 2026-12-14)
- [S16] Project file `docs/product-research/concept/workload-catalogue.md`, version 0.1: targets WL-01 (at least 8 tokens/s), WL-02 (at most 1.5 s), WL-10 (at least 2.5 tokens/J), WL-11 (at least 50 frames/s) and WL-16 (at least 15 frames/s per W).
- [S15] Tom's Hardware, "MemryX launches USD 149 MX3 AI Accelerator Module capable of 24 TOPS", 2024-12-20, https://www.tomshardware.com/tech-industry/artificial-intelligence/memryx-launches-usd149-mx3-m-2-ai-accelerator-module-capable-of-24-tops-compute-power (accessed 2026-12-14)

## Assumptions

- [A1] The unit `3B-eq tokens/s` is decode tokens/s scaled to the bytes of the WL-01 model: tokens/s × (weight bytes of the measured model ÷ 2,435 MB) [S12]. Rows on Llama 3.2 3B itself are copied unchanged. Decode is memory-bound, so equal weight-bytes per second is equal capability.
- [A2] Ara240: 14 tokens/s × (6.74B parameters of Llama2-7B × 4 bits ÷ 8 ≈ 3.5 GB) ÷ 2.435 GB ≈ 20.1 3B-eq tokens/s; the precision is not stated, so 4-bit weights are assumed (the most favourable reading for the claim).
- [A3] The unit `YOLO11m-eq frames/s` is frames/s × (GFLOPs per 640 x 640 frame of the measured model ÷ 68.1 GFLOPs of YOLO11m) [S7][S8]: YOLOv8n 8.7, YOLOv8m 78.9. Ara240 313 × 8.7 ÷ 68.1 ≈ 40.0; DX-M1 133.6 × 78.9 ÷ 68.1 ≈ 154.8; Metis 235 × 78.9 ÷ 68.1 ≈ 272.3.
- [A4] BM-05: 6.72 tokens/s ÷ 7.4 W, the middle of the 7.2 to 7.6 W system power the review measured for the Pi 5 with the HAT [S1]; whole-system power, so the module alone does better.
- [A5] Speedup = 2.60 ÷ 4.78 tokens/s on the same model and review [S1] (`normalize.py derive`).
- [A6] Ara240: 20.1 3B-eq tokens/s ÷ 6.5 W typical [S3] ≈ 3.1 in the unit `3B-eq tokens/J` (tokens/J scaled as in [A1]); typical power was not measured during the run.
- [A7] The unit `YOLO11m-eq frames/s per W` divides the YOLO11m-equivalent rate by module power: DX-M1 154.8 ÷ 5 W maximum module power [S9] ≈ 31.0 (the brochure's 2.76 W is NPU power only [S4]); Metis 272.3 ÷ 10 W TDP [S11] ≈ 27.2.
- [A10] The unit `frames/s per W` is frames per second divided by the power in watts stated with the row (NPU power for BM-12, module power for BM-19).
- [A8] OURS rows copy the workload-catalogue targets (WL-02, WL-10); they are targets, not results.
- [A9] Bus widths assumed for the sanity checks only: a 64-bit or 128-bit LPDDR4 bus at 4266 MT/s for Ara240 and a 32-bit LPDDR4X bus at 4266 MT/s for Hailo-10H; neither vendor publishes the width.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | competitive-analyst | First draft: 19 rows (LLM decode, energy, detection), project basis, sanity checks |
| 1.0 | 2026-12-14 | product-owner | Approved for G1 (auto) |
