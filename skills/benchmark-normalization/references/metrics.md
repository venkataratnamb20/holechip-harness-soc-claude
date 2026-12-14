# Metrics, formulas and worked examples

Reference for the `benchmark-normalization` skill. Written 2026-12-13, revised 2026-12-14 (vision, tiny ML, microcontroller and baseline metrics; pixel rates, encoder streams and model-size scaling). Worked examples use vendor claims checked on 2026-12-13; they illustrate the method and are not data for your project.

## Definitions: LLM products

| Metric | Definition | Unit | Script |
| --- | --- | --- | --- |
| Decode tokens/s | Output tokens per second after the first token, per user unless stated | tokens/s | — |
| TTFT | Time from request to first output token | s or ms | `convert` |
| TPOT | Mean time between output tokens after the first; per-user tokens/s = 1000 ÷ TPOT (ms) | ms | `tokens_per_s_from_tpot` |
| tokens/J | Decode tokens/s ÷ power during that run (equals tokens/s/W) | tokens/J | `derive --watts` |
| Achieved TOPS (decode) | tokens/s × 2 × parameters ÷ 10^12; about 2N operations per token for an N-parameter model, attention-score terms ignored [S1] | TOPS | `derive --params-b` |
| Decode ceiling | Bandwidth ÷ weight bytes per token; each token reads every weight once | tokens/s | `ceiling` |

## Definitions: vision, tiny ML and microcontrollers

| Metric | Definition | Unit | Script |
| --- | --- | --- | --- |
| frames/s | Frames (images) per second; an inference rate | frames/s | `derive --unit frames/s` |
| inferences/s/W | Inferences per second ÷ W (equals inferences per joule) | inferences/s/W | `derive --unit frames/s --watts` |
| Latency per inference | SingleStream latency, the MLPerf Tiny headline [S5] | ms or us | `convert` |
| Energy per inference | W × latency ÷ batch, or the MLPerf Tiny energy result [S5] | uJ/inference | `derive --unit ms --watts` |
| CoreMark/MHz | CoreMark score ÷ clock (EEMBC CoreMark) | CoreMark/MHz | `derive --unit CoreMark --clock-mhz` |
| CoreMark/mW | CoreMark score ÷ power in mW | CoreMark/mW | `derive --unit CoreMark --watts` |
| Crypto throughput | Bytes per second for a named algorithm and key size | MB/s | `convert` |
| Sleep current | Supply current in the named low-power state, at a stated voltage and temperature | uA | `convert` |
| Pixel rate | Width × height × frames/s × streams ÷ 10^6; puts "4K30", "5MP@30" and "2 × 1080p30" on one basis (4KP30 is 248.8 MP/s) | MP/s (also written Mpixel/s or MPixel/s) | `pixel-rate` |
| Encoder throughput | Encoded pixel rate for a named codec, or the number of streams at a stated resolution and frame rate | MP/s or streams | `pixel-rate`, unit `streams` |
| Pixel efficiency | MP/s ÷ W at the reference use case | MP/s/W | `derive --unit MP/s --watts` |

## Definitions: any product

| Metric | Definition | Unit | Script |
| --- | --- | --- | --- |
| TOPS/W | TOPS ÷ W at the same precision | TOPS/W | `derive --unit TOPS --watts` |
| Per mm² | Value ÷ die area | value/mm2 | `derive --area-mm2` |
| Per dollar | Value ÷ unit price | value/USD | `derive --price-usd` |
| Utilisation | Achieved ÷ peak at the same precision | ratio | `derive --peak-tops` |
| Speedup | Result ÷ baseline for rates; baseline ÷ result for latency; the baseline is a `BASELINE` row on the same model, precision and scenario | x | `derive --baseline` |
| Model-size scaling | A rate restated at a reference size: result × measured size ÷ reference size (× measured bits ÷ reference bits when precisions differ); size is parameters for LLMs, GOPs per frame for vision. First order: attention, KV-cache traffic, batching and fixed overheads are ignored, so the result is an `[A#]` estimate with Low confidence (for example "3B-equivalent tokens/s") | the rate's unit | `scale` |

All scripts: `python3 "${CLAUDE_SKILL_DIR}/scripts/normalize.py" <command> ...`.

## Baseline rows and speedup targets

Some briefs state the goal as "N times faster than the host CPU". Record the reference as its own row with Product `BASELINE-<slug>` (for example `BASELINE-arm-cortex-a9`), on the same model, precision and scenario as the products it is compared with, with its own source. Put each product's speedup in Normalized with unit `x` and an `[A#]` that names both rows. A speedup against an unnamed or differently configured baseline is not comparable.

## Decode ceiling, worked (arithmetic only)

For 100 GB/s of memory bandwidth and an 8B-parameter model stored at 4 bits per weight, the weights take 8 × 10^9 × 0.5 = 4 × 10^9 bytes per token, so decode cannot exceed 100 ÷ 4 = 25 tokens/s before KV-cache traffic (`normalize.py ceiling --bandwidth-gb-s 100 --params-b 8 --bits 4`).

## Worked examples from vendor claims (checked 2026-12-13)

**Hailo-10H decode claim.** The general-availability press release claims a first-token latency under 1 second and over 10 tokens per second on "a variety of 2B" language and vision-language models [S2]; the product page gives 2.5 W typical [S3].

- Raw rows: `>10 tokens/s` and `<1 s` TTFT, Scenario `n/a`, Precision `n/a` (not stated).
- tokens/J: 10 ÷ 2.5 gives a bound of more than 4 tokens/J, but the power is a typical figure, not measured on that workload: tag `[A#]`, Confidence Low.
- Achieved TOPS for a 2B model at 10 tokens/s: 10 × 2 × 2 × 10^9 ÷ 10^12 = 0.04 TOPS, so utilisation against the 40 INT4 TOPS peak is about 0.1%: decode on this class of device is bandwidth-bound, not compute-bound.

**NXP Ara240 decode claim.** The fact sheet claims "Llama2-7B: 14 output tokens/sec" with no precision, context length or batch, and 6.5 W typical [S4].

- tokens/J: 14 ÷ 6.5 ≈ 2.15, indicative only (typical power), Confidence Low.
- Ceiling check: at 4 bits per weight a 7B model reads 3.5 × 10^9 bytes per token, so 14 tokens/s needs at least 49 GB/s; the fact sheet gives no bandwidth, so the check stays open in `## Not comparable yet`.

## Choosing Normalized for a row

| Result unit | Normalized | Normalized unit |
| --- | --- | --- |
| tokens/s with power measured on the run | tokens/s ÷ W | tokens/J |
| tokens/s without power | tokens/s on the basis model, or `n/a` | tokens/s |
| TTFT | value in the basis unit | s |
| frames/s, samples/s or inferences/s | inferences/s ÷ W | inferences/s/W |
| Latency per inference with power | W × latency | uJ/inference |
| TOPS | TOPS ÷ W | TOPS/W |
| CoreMark | score ÷ clock | CoreMark/MHz |
| ISP or encoder claim ("4K30", "8MP@15") | width × height × frames/s × streams | MP/s |
| tokens/s or frames/s on another model size | `scale` to the catalogue's reference size, tagged `[A#]` | tokens/s or frames/s |
| Any rate or latency with a `BASELINE` row | speedup | x |

## Sources

- [S1] Kaplan et al., "Scaling Laws for Neural Language Models", arXiv:2001.08361, 2020, section 2.1 and Table 1, https://arxiv.org/abs/2001.08361
- [S2] Hailo, general-availability press release for Hailo-10H, 22 July 2025, https://hailo.ai/company-overview/newsroom/news/hailo-announces-general-availability-of-hailo-10h-edge-ai-accelerator-with-generative-ai-capabilities/ (accessed 2026-12-13)
- [S3] Hailo, "Hailo-10H AI accelerator" product page, https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/ (accessed 2026-12-13)
- [S4] NXP, "Ara240 discrete NPU" fact sheet, https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf (accessed 2026-12-13)
- [S5] MLCommons, "MLPerf Tiny" benchmark page (latency per inference, optional energy), https://mlcommons.org/benchmarks/inference-tiny/ (accessed 2026-12-14)
- [S6] EEMBC (now part of SPEC), CoreMark, https://eembc.org/coremark/ (accessed 2026-12-13)
