# Workload classes, benchmark suites, reference models, metrics and sizing formulas

Long-form guidance for the `nlp-workload-catalogue` skill. Everything below was read from the cited pages on 2026-12-13 unless a line says otherwise. Benchmarks and model cards change: re-read the page, state the round, and tag what you use as `[S#]` in your own file.

## 1. Workload classes

Pick the classes the pursued ideas need; leave the rest out and say why in `## Scope`.

| Class | Typical models | Main metrics | Benchmark that covers it (section) |
| --- | --- | --- | --- |
| Decoder LLM (chat, summarisation, agents) | Llama 3.1 8B, Qwen3-8B, Phi-4-mini | TTFT, decode tokens/s per user, tokens/J, accuracy relative to reference | MLPerf Inference `llama3.1-8b` (2), MLPerf Client (3) |
| Encoder NLP (classification, question answering, embeddings) | BERT-large | Latency per query, inferences/s, accuracy relative to reference | MLPerf Inference `bert` (2) |
| Speech recognition | Whisper | Real-time factor, latency, word error rate | MLPerf Inference `whisper` (2) |
| Translation | NLLB-200 distilled | Sentences/s, latency, translation quality | None found; use the model card's evaluation |
| Vision CNN or ViT (classification, detection) | ResNet50-v1.5, YOLO11l, MobileNet | Frames/s, latency, accuracy relative to reference | MLPerf Inference `resnet50-v1.5`, `yolo v11` (2); MLPerf Tiny (4) |
| Keyword spotting and audio events | DS-CNN | Latency per inference, energy per inference, top-1 accuracy | MLPerf Tiny (4) |
| Sensing and anomaly detection | Dense autoencoder | Latency, energy per inference, AUC | MLPerf Tiny (4) |
| Add-on accelerator for a host CPU | Any of the above | Speedup over the host CPU, plus the class metrics | None; state the host and software baseline |

## 2. MLPerf Inference: edge suite (round v6.1)

Sources:

- Rules, Edge benchmark table: https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc (read 2026-12-13; the copy served was dated 2026-10-27).
- Reference implementations and the v6.1 benchmark table: https://github.com/mlcommons/inference
- Results page (titled "MLCommons V6.1 Results"): https://mlcommons.org/benchmarks/inference-edge/

Edge tasks, as the rules table states them:

| Task (rules) | Repo identifier | Reference model | Dataset | Quality target | Edge scenarios |
| --- | --- | --- | --- | --- | --- |
| Summarization | `llama3.1-8b` (categories edge and datacenter) | Llama3.1-8B | CNN DailyMail v3.0.0, max_seq_len 2048 | 99% and 99.9% of FP32 ROUGE, plus generation length above 90% of the reference | Single Stream, Offline |
| Language processing | `bert` (edge) | BERT | SQuAD v1.1, max_seq_len 384 | 99% and 99.9% of FP32 (F1 90.874%) | Single Stream, Offline |
| Speech to text | `whisper` (edge and datacenter) | Whisper | LibriSpeech | 99% and 99.9% of FP32 (WER 2.0671%) | Offline |
| Agentic function calling | `qwen3.6-27b` (edge) | Qwen3.6-27B | BFCL v4 single-turn for accuracy; a recorded agentic-coding replay for performance | 97% of a validated Q4_K_M reference | Offline (accuracy) |
| Image classification | `resnet50-v1.5` (edge) | ResNet50-v1.5 | ImageNet at 224 × 224 | 99% of FP32 (76.46% top-1) | Single Stream, Multistream, Offline |
| Object detection | `yolo v11` (edge) | YOLO11l | COCO 2017 MLPerf subset of 1,525 images | 95% and 99% of FP32 (0.5073 and 0.5287 mAP) | Single Stream, Multistream, Offline |
| Medical image segmentation | `3d-unet` (edge) | 3D UNET | KiTS 2019 | 99% and 99.9% of FP32 (0.86330 mean DICE) | Single Stream, Offline |

Points that matter for targets:

- **No LLM latency limit at the edge.** The rules list no TTFT or TPOT constraint for the edge Single Stream and Offline scenarios. TTFT and TPOT limits apply to the datacenter Server scenario (the rules give 2000 ms and 100 ms for datacenter summarisation). Edge TTFT targets in a catalogue are therefore your own `[A#]` choices.
- **Identifiers.** The repository table names the LLM task `llama3.1-8b` with an edge category. A form such as `llama3.1-8b-edge` was not found on the pages read; do not use it as a task name unless a current results page shows it.
- **Retired tasks.** `gpt-j` (last listed v4.1), `rnnt` (v4.0), `retinanet` and `pointpainting` (v5.1) are older; do not align new workloads with them, unless `as_of` falls in their time.

## 3. MLPerf Client v2.5

Source: https://mlcommons.org/benchmarks/client/ (read 2026-12-13; the page gives no release date).

- **Base models:** Qwen3 8B (also used in the agentic suite) and Phi-4 Mini Instruct. Llama 3.1 8B Instruct is now an extended, optional model. The page also lists experimental models.
- **LLM task categories:** content generation, creative writing, structured text, code analysis and summarisation. Intermediate summarisation (about 4K tokens) is base; substantial summarisation (about 8K tokens) is extended.
- **Agentic tasks:** SWE, data analyst, deep research and others, reported as end-to-end duration.
- **Metrics:** time to first token (seconds, lower is better) and tokens per second (higher is better).
- **Acceleration paths named:** ONNX Runtime GenAI (DirectML), WindowsML, Qualcomm native QNN, llama.cpp (CUDA and Metal), Intel native OpenVINO GPU, Apple MLX. A new NPU needs a path into one of these runtimes to appear in MLPerf Client results.

## 4. MLPerf Tiny

Source: https://mlcommons.org/benchmarks/inference-tiny/ (read 2026-12-13). The page lists v1.3 as the latest version of every task but also mentions v1.4 results, so confirm the round on the day. MLCommons announced the v1.3 results, including the new streaming wakeword task, on 2025-09-17 (https://www.globenewswire.com/news-release/2025/09/17/3151817/0/en/MLCommons-New-MLPerf-Tiny-v1-3-Benchmark-Results-Released.html).

| Task | Dataset | Reference model | Mode | Quality target |
| --- | --- | --- | --- | --- |
| Image classification | CIFAR-10 | ResNet | Single stream | 85% top-1 |
| Visual wake words (person detection) | COCO | MobileNet | Single stream | 80% top-1 |
| Keyword spotting | Speech Commands | DS-CNN | Single stream, offline | 90% top-1 |
| Anomaly detection | ToyADMOS toy-car data (listed as "ADMOS Toy Car") | Dense autoencoder | Single stream | 0.85 AUC |
| Streaming wakeword | Speech Commands plus MUSAN | 1D DS-CNN | Streaming | At most 8 false positives and 8 false negatives |

The page says every MLPerf Tiny benchmark is single stream (latency of one inference) and that energy measurement is optional. MLPerf Tiny suits the `embedded` profile and microcontroller-class accelerators; it has no transformer language task.

## 5. Metric definitions

| Metric | Definition | Unit | Classes |
| --- | --- | --- | --- |
| TTFT | Time from prompt submission to the first output token at the stated input length and batch | ms or s | LLM |
| TPOT | Mean time per output token after the first | ms | LLM |
| Decode tokens/s per user | Output tokens per second for one stream; for a single stream, one over TPOT | tokens/s | LLM |
| System throughput | Output tokens, frames or inferences per second across all streams at the stated batch | per s | All |
| Tokens/J, energy per inference | Output tokens divided by energy, or energy per inference; state the boundary (chip, module, system) and how power was measured | tokens/J, µJ or mJ | All |
| Real-time factor | Processing time divided by audio duration | ratio | Speech |
| Latency per query or inference | End-to-end time for one request | ms or µs | Encoder, vision, keyword spotting, sensing |
| Frames/s, inferences/s | Completed frames or inferences per second at the stated resolution and batch | per s | Vision, keyword spotting, sensing |
| Speedup over the host CPU | Host-CPU-only run time divided by the accelerated run time, same workload and software stack stated | ratio | Add-on accelerators |
| Accuracy relative to reference | Quantised score divided by the FP32 or BF16 reference score on the same dataset (MLPerf quality-target style) | % | All |
| Bit-exact agreement | Share of output words identical to the golden model | % | Pilot |

## 6. Reference model cards (read 2026-12-13)

| Model | Parameters (card) | Context or input limit (card) | Licence or use note | URL |
| --- | --- | --- | --- | --- |
| Llama 3.1 8B | 8B (family also 70B, 405B) | 128k; GQA | Llama community licence; check terms | https://huggingface.co/meta-llama/Llama-3.1-8B |
| Llama 3.2 1B and 3B | 1.23B and 3.21B | 128k (quantised variants 8k) | Llama community licence | https://huggingface.co/meta-llama/Llama-3.2-1B |
| Qwen3-8B | 8.2B (6.95B non-embedding); 36 layers; 32 Q and 8 KV heads | 32,768 native; 131,072 with YaRN | Check the card | https://huggingface.co/Qwen/Qwen3-8B |
| Phi-4-mini-instruct | 3.8B (metadata shows 4B) | 128K; vocabulary 200,064 | Check the card | https://huggingface.co/microsoft/Phi-4-mini-instruct |
| Whisper tiny, base, small, medium, large-v3 | 39M, 74M, 244M, 769M, 1550M | 30-second receptive field; examples use max_new_tokens 448 | Check the card | https://huggingface.co/openai/whisper-large-v3 |
| BERT-large uncased | 336M; 24 layers; hidden 1024; 16 heads | 512 tokens in pretraining | Check the card | https://huggingface.co/google-bert/bert-large-uncased |
| NLLB-200-distilled-600M | 600M variant | inputs up to 512 tokens | CC-BY-NC-4.0; research model, not for production | https://huggingface.co/facebook/nllb-200-distilled-600M |

The Llama 3.2 card also reports quantised on-device variants (SpinQuant, QLoRA) with file sizes about half of BF16 for the 1B and 3B models; useful evidence when setting INT4 memory budgets. Vision and tiny models: take parameter counts from the benchmark's reference implementation or the model's own card, and cite what you read.

## 7. Sizing formulas (use them to sanity-check targets)

Notation: P parameters, b bits per weight, L layers, H_kv key-value heads, d head dimension, S sequence length, B batch, e bytes per KV element, BW memory bandwidth in bytes/s.

- **Weight bytes:** P × b ÷ 8.
- **Decode bound (memory):** tokens/s per stream ≤ BW ÷ (weight bytes + KV bytes read per token). At batch B the weights are shared, so system throughput rises until compute binds.
- **KV-cache bytes:** 2 × L × H_kv × d × S × B × e. Take L, H_kv and d from the model's `config.json`.
- **Prefill compute:** about 2 × P × (input tokens) operations, plus attention terms that grow with S².
- **TTFT bound (compute):** prefill operations ÷ sustained operations per second.
- **Convolution work:** MACs per layer = H_out × W_out × C_out × K_h × K_w × C_in; frames/s ≤ sustained MACs/s ÷ MACs per frame.
- **Always-on energy:** average power = energy per inference × inferences per second + idle power.

Write the result of any such calculation in the catalogue as an `[A#]` assumption that states the formula and inputs, never as a measured figure.

## 8. Choosing operating points

- Edge, client and embedded: batch 1 per user or stream; reuse benchmark settings where a benchmark exists; otherwise one chat turn (a prompt of about a thousand tokens and a few hundred output tokens) as an `[A#]` choice.
- Long context: add a separate row (for example several thousand input tokens) rather than stretching the base row; it sizes the KV cache.
- Vision: the camera resolution and frame rate of the use case; keep the benchmark resolution as a second row if it differs.
- Speech and keyword spotting: chunk or clip length from the model card or benchmark; real-time factor below one for live use; always-on rows state the duty cycle.
- Accuracy rows: one per quantised workload, against the full-precision reference on the benchmark dataset.

## 9. Pilot workload

- The pilot runs one small model bit-exact against the golden model. On an open shuttle its weights and activations must fit the tile's SRAM (see `shuttle-selection`); on an FPGA pilot they must fit the board's memory.
- Prefer a model you can regenerate and license freely (for example one trained in-house on a public dataset), so test vectors can be published with an open-source design.
- The pilot metric is bit-exact agreement; speed and energy on the pilot are reported but carry no product target.

## 10. Adapting to a non-ML SoC: use-case catalogue

Lead with the brief's own success criteria, then add generic benchmarks:

1. List what the brief says success looks like (for a teaching SoC: a design students can read and modify, a die that fits the shuttle area; for a root of trust: the security functions and boot time a certification needs).
2. Ask which algorithms the certification target and its likely successor standards require (crypto agility), not only the ones in use today.
3. Only then add generic benchmarks (CoreMark per MHz, crypto throughput) as secondary rows; they must not set the instruction set or the architecture on their own.

### Rank conflicting criteria

Success criteria often pull against each other: minimal area or a design students can read against CoreMark performance; a small boot ROM against a feature-rich boot loader. When they conflict:

1. Rank the criteria, and write the reason next to each rank (the brief's own wording, the sponsor's stated priority, the certification's demands).
2. Let the top-ranked criterion decide instruction-set and feature choices. A lower-ranked criterion may set targets within what the top-ranked one allows, but may not add an extension or block against it (for a teaching SoC that ranks readability and area first, a compressed or multiply extension needs its own reason beyond a better CoreMark score).
3. Record each such choice as a decision (ADR) in S4, citing the ranking.

### Program size and memory footprint

Add one use case that sizes on-chip memory from the software the chip must hold, instead of guessing:

| Column | Meaning | Example |
| --- | --- | --- |
| Workload | Program size and memory footprint | Boot code plus the largest course lab |
| Model | The target software build | Firmware image, test programs |
| Params | Code size and data size (stack, heap, buffers) | Bytes from the linker map |
| Metric | Bytes of instruction and data memory needed, with margin | Instruction and data SRAM |
| Source | A build of the software (linker map), or a tagged estimate from comparable programs | `[S#]` build report or `[A#]` estimate |

Size the instruction and data memories from this row plus a stated margin; S3 turns it into `REQ-MEM` requirements.

### Column mapping

Keep the Workload table header; reinterpret the columns:

| Column | Meaning for a non-ML SoC | Secure-microcontroller example |
| --- | --- | --- |
| Workload | Use case | Contactless payment transaction |
| Model | Algorithm or firmware kernel | AES-GCM, ECDSA P-256 |
| Params | Key or data size | 256-bit key |
| Precision | Word width | 32-bit |
| Seq in / Seq out | Message sizes | Request and response bytes |
| Batch | Concurrent sessions | 1 |
| Metric | Throughput, latency, energy, area or certification pass | Transaction time |
| Target | Tagged target | Tagged target |
| Source | Standard or assumption | Payment-scheme specification tag |

## 11. Automotive workloads (`automotive` true)

- **Functions:** driver-assistance vision (detection, segmentation), driver and occupant monitoring, in-cabin speech and voice assistants. Align vision rows with the MLPerf Inference vision tasks (section 2) where they existed at `as_of`.
- **Operating conditions:** AEC-Q100 temperature grades set the ambient range the targets must hold over: Grade 0 is -40 °C to 150 °C, Grade 1 -40 °C to 125 °C, Grade 2 -40 °C to 105 °C, Grade 3 -40 °C to 85 °C (All About Circuits, 2020-05-29, read 2026-12-14: https://www.allaboutcircuits.com/news/what-designers-should-know-about-aec-q100/).
- **Latency:** safety functions need a worst-case latency target, not only an average.
- **Safety:** record the ASIL each function carries; S3 turns it into `REQ-SAF` requirements and a Safety row in the spec sheet.
- **Lifetime:** automotive parts stay in production for many years; keep the workloads' models and runtimes supportable for the lifetime the market sizing assumes.

## 12. As-of dates and research budget

- **Past concept date.** When `as_of` lies in the past, check each suite's results page for the round that existed then; if none did, align with the datasets and models the papers of that time reported (for example ImageNet top-1 for CNNs) and say that no benchmark suite applied.
- **Budget.** Spend web calls on the benchmark rules and the model cards of the rows that set targets; record the rest as `[A#]` with the reason, and list them as items to verify later.
- **No archived copy.** When an archived copy of a page as it stood at `as_of` cannot be fetched, cite the current page for the older fact, recording the page's access date and the fact's own date. This is sound when the page itself dates the fact (release notes, dated results tables, changelogs, model-card release dates). When the page does not date the fact, lower its confidence one step (High to Medium, Medium to Low).

## 13. Vision and camera workloads

The Workload table was written for language models; vision and camera rows reuse its columns as follows.

| Column | Vision or camera row |
| --- | --- |
| Workload | The use case: object detection on the main stream, ISP for the sensor, video encode of the record and preview streams |
| Model | The network (YOLO11n, ResNet50-v1.5), or the pipeline block (ISP, H.265 encoder) for a non-ML row |
| Params | Parameters, or GOPs per frame at the row's resolution (state which) |
| Precision | Weights and activations for the network; bit depth (for example 12-bit RAW, 8-bit YUV) for ISP and encoder rows |
| Seq in | Input resolution, for example 640 × 640 for the network or 2560 × 1440 for the sensor |
| Seq out | Detections, one label, or the encoded stream (codec and profile) |
| Batch | Concurrent streams (a camera with a record and a preview stream has 2) |
| Metric | frames/s per stream, latency per frame, MP/s, or encoder streams at a resolution and frame rate |
| Target | The number, with its tag |

- **Pixel rate.** ISP and encoder throughput are pixel rates: width × height × frames/s × streams. 4KP30 (3840 × 2160 at 30 frames/s) is 248.8 MP/s; two 1080p30 streams are 124.4 MP/s. Compute them with `normalize.py pixel-rate` in the `benchmark-normalization` skill, so "4K30", "5MP@30" and "2 × 1080p30" compare on one basis (MP/s).
- **Network throughput.** frames/s on the detection or classification model at the stated input resolution, per stream; a camera that runs the network on every second frame states that duty in the row.
- **Encoder.** One row per codec and stream set (for example H.265 main stream 2560 × 1440 at 30 frames/s plus H.264 sub-stream 640 × 360 at 15 frames/s), with the encode MP/s as the target; vendors quote "4K30" or "8MP@15", which `pixel-rate` turns into MP/s.
- **Power.** Whole-SoC power at the reference use case (sensor, ISP, encoder and network running together), not the NPU alone.
- **Accuracy.** As for any quantised network: mAP or top-1 relative to the full-precision reference on the benchmark dataset.

## 14. Model-size scaling for comparisons

Vendors quote tokens/s on different model sizes and frames/s on different networks. To compare them, restate each result at the catalogue's reference size with `normalize.py scale` (benchmark-normalization skill): a decode rate scales with the ratio of parameter counts (and of stored bits per weight when the precisions differ), a frame rate with the ratio of GOPs per frame. For example, 20 tokens/s on an 8B model is about 53 "3B-equivalent" tokens/s. This is first order (it ignores attention over long contexts, KV-cache traffic, batching and fixed overheads), so the scaled value carries an `[A#]` and Low confidence, and the catalogue states its reference size (for example "3B-equivalent tokens/s") in `## Metric definitions`.
