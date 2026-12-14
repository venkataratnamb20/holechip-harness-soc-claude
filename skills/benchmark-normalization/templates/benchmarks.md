# Benchmarks: <product name>

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-BENCHMARKS | 0.1 | Draft | <YYYY-MM-DD> | competitive-analyst |

Project: <project> · Segment: <segment from the MRD> · As of: <as_of from npu-state show --json>

<!-- Template from the benchmark-normalization skill. The rows of the Benchmark
     table are EXAMPLE rows: real vendor claims, checked against the cited pages
     on 2026-12-13, kept to show how unconditioned claims are recorded and
     discounted. Re-verify or replace them, and replace every <placeholder>,
     before gate G1. MLPerf suite details change every round: re-check them. -->

## Method

- Each row keeps the raw Result and Unit exactly as the source gives them; Normalized puts the result on the basis below, or stays `n/a` when the source does not give enough to do so honestly.
- Bounds such as "over N tokens/s" are written `>N`; they are claims, not measurements.
- Derived metrics: tokens/J = tokens/s ÷ W at that workload; TOPS/W; inferences/s/W; per mm²; per dollar; utilisation = achieved ÷ peak, with achieved TOPS ≈ tokens/s × 2 × parameters for decode [S6]. Every Normalized value carries an `[A#]` tag naming its inputs.
- Confidence: the source's confidence (High = MLPerf-audited or a datasheet that states the conditions; Medium = vendor claim without conditions; Low = third party or estimate), lowered one level when Normalized combines figures measured under different conditions.
- Scenarios use MLPerf names: SingleStream, MultiStream, Offline, Server, Interactive, plus Streaming for MLPerf Tiny; `n/a` when a claim or suite names none [S4].
- A reference the brief measures against (for example a host CPU) is a `BASELINE-<slug>` row; speedups over it go in Normalized with unit `x`.
- Vision, tiny ML and microcontroller products use the same table with frames/s, latency per inference, uJ/inference, CoreMark/MHz or MB/s, on a basis row for their own suite or workload.

## Normalisation basis

| Benchmark | Model | Sequence lengths (in / out) | Precision | Accuracy target | Scenarios and metric | Source |
| --- | --- | --- | --- | --- | --- | --- |
| MLPerf Inference Edge, v6.1 round | Llama3.1-8B (summarization) | CNN DailyMail, max_seq_len 2048 | as submitted; record it per row | 99% and 99.9% of the FP32 reference, plus generation length above 90% of reference | SingleStream (90th-percentile latency) and Offline (throughput) required | [S4], [S5] |
| MLPerf Client v2.5 | Qwen3-8B; Phi-4 Mini Instruct | about 128/256, 512/512, 830/256 and 1856/128 tokens (scored categories) | not fixed by the suite; record it per row | set by the suite | single user; TTFT (s) and tokens/s after the first token | [S7] |
| This project's basis | <WL-NN model from workload-catalogue.md> | <in / out from that WL row> | <precision from that WL row> | <accuracy delta vs FP16 from the MRD> | SingleStream, batch 1; SLO <TTFT and tokens/s from the MRD> | <WL-NN> |

## Benchmark table

| ID | Product | Benchmark | Model | Precision | Scenario | Result | Unit | Normalized | Normalized unit | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BM-01 | COMP-hailo-10h | Vendor claim: decode rate (EXAMPLE) | 2B LLMs and VLMs, not named | n/a | n/a | >10 | tokens/s | >4.0 [A1] | tokens/J | [S1] | Low |
| BM-02 | COMP-hailo-10h | Vendor claim: time to first token (EXAMPLE) | 2B LLMs and VLMs, not named | n/a | n/a | <1 | s | n/a | n/a | [S1] | Medium |
| BM-03 | COMP-nxp-ara240 | Vendor claim: decode rate (EXAMPLE) | Llama2-7B | n/a | n/a | 14 | tokens/s | 2.15 [A2] | tokens/J | [S3] | Low |

## Not comparable yet

- BM-01 and BM-02 name no model, sequence lengths or precision, so they sit outside every basis above [S1].
- BM-03 names the model but not precision, context length or batch [S3]; Llama2-7B is not in either MLPerf suite above.

## Sources

- [S1] Hailo, "Hailo announces general availability of Hailo-10H edge AI accelerator with generative AI capabilities", press release, 22 July 2025, https://hailo.ai/company-overview/newsroom/news/hailo-announces-general-availability-of-hailo-10h-edge-ai-accelerator-with-generative-ai-capabilities/ (accessed 2026-12-13)
- [S2] Hailo, "Hailo-10H AI accelerator" product page (2.5 W typical), https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/ (accessed 2026-12-13)
- [S3] NXP, "Ara240 discrete NPU" fact sheet (Llama2-7B claim; 6.5 W typical), https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf (accessed 2026-12-13)
- [S4] MLCommons, MLPerf inference rules (edge benchmarks and scenarios), https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc (accessed 2026-12-13)
- [S5] MLCommons, "MLPerf Inference: Edge" results page (v6.1; power reporting), https://mlcommons.org/benchmarks/inference-edge/ (accessed 2026-12-13)
- [S6] Kaplan et al., "Scaling Laws for Neural Language Models", arXiv:2001.08361, 2020, section 2.1 (forward pass ≈ 2N operations per token), https://arxiv.org/abs/2001.08361
- [S7] MLCommons, "MLPerf Client" benchmark page (v2.5), https://mlcommons.org/benchmarks/client/ (accessed 2026-12-13)

## Assumptions

- [A1] Normalized = Result ÷ the 2.5 W typical power of COMP-hailo-10h [S2]; the power was not measured during this workload, so the value is indicative only and the row drops from Medium to Low.
- [A2] Normalized = 14 tokens/s ÷ the 6.5 W typical power of COMP-nxp-ara240 [S3]; same caveat as [A1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | <YYYY-MM-DD> | competitive-analyst | First draft (EXAMPLE) |
