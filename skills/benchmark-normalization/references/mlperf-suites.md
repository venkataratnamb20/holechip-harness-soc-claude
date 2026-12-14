# MLPerf suites for NPU competitor analysis

Reference for the `benchmark-normalization` skill. Checked 2026-12-13 (MLPerf Tiny and the vision tasks on 2026-12-14) against the MLCommons pages cited below. Rounds, tasks and models change; re-check before every use and cite the page you read. In as-of mode use the round that existed on the project's `as_of` date; before a suite's first round, there is no suite to cite.

## Which suite for which product

| Product (profile) | Suite | What it measures |
| --- | --- | --- |
| Edge accelerator, edge IP (`edge`), LLM | MLPerf Inference: Edge | Llama3.1-8B summarization in SingleStream and Offline [S1] [S2] |
| Edge accelerator, edge IP (`edge`), vision/CNN | MLPerf Inference: Edge | ResNet50-v1.5 classification and YOLO11l detection, SingleStream, MultiStream and Offline [S2] [S8] |
| PC NPU or client SoC (`client`) | MLPerf Client | TTFT and tokens/s on Qwen3-8B and Phi-4 Mini prompts, agentic end-to-end time [S3] |
| Phone SoC | MLPerf Mobile | LLM tests with Llama 3.2 1B, Llama 3.2 3B and Llama 3.1 8B Instruct (v6.0) [S4] |
| Microcontroller-class or always-on ML (`embedded`) | MLPerf Tiny | Latency per inference on keyword spotting, visual wake words, image classification, anomaly detection and streaming wakeword; optional energy [S9] |
| Datacenter (`datacenter`) | MLPerf Inference: Datacenter | Server and Interactive scenarios with TTFT and TPOT limits [S2] [S5] |
| Secure microcontroller, root of trust | No MLPerf suite | CoreMark/MHz (EEMBC CoreMark), crypto throughput and sleep current from datasheets |

## MLPerf Inference: Edge (rules as read on 2026-12-13)

The results page shows the v6.1 round [S1]. The edge benchmark table in the rules lists [S2]:

| Task | Model | Dataset | Quality target | Required scenarios |
| --- | --- | --- | --- | --- |
| Image classification | ResNet50-v1.5 | ImageNet, 224 × 224 | 99% of FP32 | SingleStream, MultiStream, Offline |
| Object detection | YOLO11l | COCO 2017 MLPerf subset (1,525 images, 80 classes) | 95% and 99% of the reference mAP | SingleStream, MultiStream, Offline |
| Medical image segmentation | 3D UNET | KiTS 2019 | 99% and 99.9% of FP32 | SingleStream, Offline |
| Automotive 3D object detection | PointPainting | Waymo Open Dataset | 99.9% of FP32 | SingleStream (99.9% tail latency) |
| Summarization | Llama3.1-8B | CNN DailyMail, max_seq_len 2048 | 99% and 99.9% of the FP32 reference (ROUGE), generation length above 90% of reference | SingleStream, Offline |
| Language processing | BERT | SQuAD v1.1, max_seq_len 384 | 99% and 99.9% of FP32 | SingleStream, Offline |
| Speech to text | Whisper | LibriSpeech | 99% and 99.9% of FP32 | Offline |
| Agentic function calling | Qwen3.6-27B | BFCL v4 single-turn | 97% of a validated reference | Offline (accuracy only) |

YOLO11l replaced RetinaNet as the edge object-detection model in MLPerf Inference v6.0; its accuracy metric is mAP@50-95 [S8]. The edge suite uses a 5,000-sample subset of CNN DailyMail for Llama3.1-8B, per the reference implementation's README [S6].

## MLPerf Tiny [S9]

The page shows v1.4 results, while its benchmark table labels the tasks "v1.3"; cite the round you use.

| Task | Dataset | Model | Mode | Quality target |
| --- | --- | --- | --- | --- |
| Image classification | CIFAR-10 | ResNet | SingleStream | 85% top-1 |
| Person detection (visual wake words) | COCO | MobileNet | SingleStream | 80% top-1 |
| Keyword spotting | Speech Commands | DS-CNN | SingleStream and Offline | 90% top-1 |
| Anomaly detection | ADMOS ToyCar | Dense autoencoder | SingleStream | 0.85 AUC |
| Streaming wakeword | Speech Commands with MUSAN noise | 1D DS-CNN | Streaming | at most 8 false positives and 8 false negatives |

The suite reports latency per inference and model quality; energy measurement is optional. Record Scenario `SingleStream`, `Offline` or `Streaming` as the result states, or `n/a` when a vendor quotes a Tiny task without a mode.

## Scenarios (rules, section 3) [S2]

| Scenario | Query pattern | Reported metric |
| --- | --- | --- |
| SingleStream | Next query issued when the previous one completes; 1 sample per query | 90th-percentile latency |
| MultiStream | Same pattern, 8 samples per query | 99th-percentile latency |
| Server | Poisson arrivals, 1 sample per query, latency bound | Maximum queries per second within the bound |
| Interactive | Server with tighter LLM latency limits | As Server |
| Offline | All samples in one query | Throughput |

LLM benchmarks also collect TTFT (latency of the first token) and TPOT (average time between later tokens) [S2]. Datacenter limits for Llama3.1-8B: Server TTFT 2,000 ms and TPOT 100 ms; Interactive TTFT 500 ms and TPOT 30 ms [S2].

## Power

MLPerf power results are average AC power at the wall for the whole system during the performance run: system power for Server and Offline, energy per stream for SingleStream and MultiStream. Only full-system power is measured; TDP and supply ratings are not validated [S1].

## MLPerf Client v2.5 [S3]

- Base models: Qwen3-8B and Phi-4 Mini Instruct; Llama 3.1 8B Instruct is optional; several other models are experimental.
- Scored prompt categories (approximate input/output tokens): content generation 128/256, creative writing 512/512, structured text 830/256, code analysis 1856/128. Longer summarization categories are extended and not scored.
- Metrics: TTFT in seconds; tokens/s after the first token; end-to-end time for agentic tasks.
- Precision is not fixed by the suite; record the one the submitter used.

## Reading a result row

| Field | Why it matters |
| --- | --- |
| Division | Closed keeps the reference model; Open may change it. Do not mix them [S7]. |
| Category | Available (buyable, software released), Preview (must become available within the rules' window), or RDI (research, development, internal) [S7] |
| System and accelerator count | Normalise per accelerator only when the result is for one accelerator or scales linearly by rule |
| Precision and accuracy target | 99% and 99.9% variants are separate benchmarks |
| Power column | Present only for power submissions; whole-system wall power |

## Sources

- [S1] MLCommons, "MLPerf Inference: Edge" results page (v6.1), https://mlcommons.org/benchmarks/inference-edge/ (accessed 2026-12-13)
- [S2] MLCommons, MLPerf inference rules, https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc (read 2026-12-13; copy retrieved 2026-10-27)
- [S3] MLCommons, "MLPerf Client" benchmark page (v2.5), https://mlcommons.org/benchmarks/client/ (accessed 2026-12-13)
- [S4] MLCommons, "MLPerf Mobile v6.0", 15 June 2026, https://mlcommons.org/2026/06/mlperf-mobile-v6/ (accessed 2026-12-13)
- [S5] MLCommons, "MLPerf Inference: Datacenter" results page (v6.1), https://mlcommons.org/benchmarks/inference-datacenter/ (accessed 2026-12-13)
- [S6] MLCommons, Llama3.1-8B reference implementation README, https://raw.githubusercontent.com/mlcommons/inference/master/language/llama3.1-8b/README.md (accessed 2026-12-13)
- [S7] MLCommons, submission rules, https://github.com/mlcommons/policies/blob/master/submission_rules.adoc (accessed 2026-12-13)
- [S8] MLCommons, "YOLO for the MLPerf Inference v6.0 edge suite", 12 March 2026, https://mlcommons.org/2026/03/yolo-inference/ (accessed 2026-12-14)
- [S9] MLCommons, "MLPerf Tiny" benchmark page, https://mlcommons.org/benchmarks/inference-tiny/ (accessed 2026-12-14)
