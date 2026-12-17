# CN-4K workload analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-WORKLOAD-ANALYSIS | 0.3 | Draft | 2026-12-17 | performance-modeler |

**Inputs:** CLIENTNPUIP-PR-WORKLOAD-CATALOGUE and CLIENTNPUIP-PR-SRS (frozen at G2), `perf/model.toml`, `perf/pilot/model.toml`, CLIENTNPUIP-AP-SOTA-SURVEY, ADR-0006.

## 1. Method

- Workload shapes come from `perf/model.toml`; each workload's `source` cites the catalogue row and the model card or configuration: WL-01 to WL-03 from the Phi-4-mini-instruct configuration [S2] (32 layers, width 3072, 24 query heads and 8 KV heads of 128, gated FFN of 8192, vocabulary 200064 with tied embeddings), at the catalogue's prompt and output lengths [S1].
- One MAC is two operations. GOP counts every operator, including softmax, norms, activations and RoPE; MB counts only traffic to and from system memory: weights once per phase pass at 4.125 bits (4-bit weights with one 16-bit scale per group of 128, ADR-0006) [A7], the KV cache at 16 bits [A1], and nothing for activations, which stay in the 2048 KiB local SRAM (REQ-MEM-001) [S7].
- Prefill covers the whole prompt with causal attention and the LM head on the last token. Decode is one generated token at the mean context, prompt plus half the generated tokens: 256 tokens for WL-01 and WL-02 and 958 tokens for WL-03 [S1][A1].
- Non-transformer workloads (WL-06, WL-07, WL-08, WL-11) are `ops` workloads with explicit operations and bytes per frame, hop or inference [A2][A3][A4]. WL-11 states its production dimensions for the golden-model size check: the longest convolution reduction, Cin × kh × kw = 512 × 3 × 3 = 4608, and the 2048-long classifier [S5][S9].
- Each workload names the precision it runs at (`precision`): W4A16 for the language models, INT8 for the others; the engines of `perf/arch.toml` run each operator at that precision's rate (CLIENTNPUIP-AP-DESIGN-SPACE).
- The pilot workload WL-13 runs on the Sky130 tile, not on the production core; it is modelled from `perf/pilot/model.toml` and its rows cite that run (section 2.3).
- Intensity is operations per byte: GOP divided by MB, scaled from giga and mega to units.

## 2. Operator table

### 2.1 Language-model workloads (production core)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 | prefill | QKV projection | 128.8 | 259.5 | 496.5 | RUN-9db2c733be |
| WL-01 | prefill | attention | 3.246 | 16.78 | 193.5 | RUN-9db2c733be |
| WL-01 | prefill | softmax | 0.0317 | 0 | — | RUN-9db2c733be |
| WL-01 | prefill | output projection | 77.31 | 155.7 | 496.5 | RUN-9db2c733be |
| WL-01 | prefill | FFN | 618.5 | 1246 | 496.5 | RUN-9db2c733be |
| WL-01 | prefill | norm | 0.1022 | 0 | — | RUN-9db2c733be |
| WL-01 | prefill | activation | 0.2684 | 0 | — | RUN-9db2c733be |
| WL-01 | prefill | RoPE | 0.05033 | 0 | — | RUN-9db2c733be |
| WL-01 | prefill | LM head | 1.229 | 316.9 | 3.879 | RUN-9db2c733be |
| WL-01 | prefill | total | 829.6 | 1995 | 415.9 | RUN-9db2c733be |
| WL-01 | decode | QKV projection | 1.007 | 259.5 | 3.879 | RUN-9db2c733be |
| WL-01 | decode | attention | 0.1007 | 33.69 | 2.988 | RUN-9db2c733be |
| WL-01 | decode | softmax | 0.000983 | 0 | — | RUN-9db2c733be |
| WL-01 | decode | output projection | 0.604 | 155.7 | 3.879 | RUN-9db2c733be |
| WL-01 | decode | FFN | 4.832 | 1246 | 3.879 | RUN-9db2c733be |
| WL-01 | decode | norm | 0.0007987 | 0 | — | RUN-9db2c733be |
| WL-01 | decode | activation | 0.002097 | 0 | — | RUN-9db2c733be |
| WL-01 | decode | RoPE | 0.0003932 | 0 | — | RUN-9db2c733be |
| WL-01 | decode | LM head | 1.229 | 316.9 | 3.879 | RUN-9db2c733be |
| WL-01 | decode | total | 7.777 | 2012 | 3.866 | RUN-9db2c733be |
| WL-02 | prefill | QKV projection | 128.8 | 259.5 | 496.5 | RUN-9db2c733be |
| WL-02 | prefill | attention | 3.246 | 16.78 | 193.5 | RUN-9db2c733be |
| WL-02 | prefill | softmax | 0.0317 | 0 | — | RUN-9db2c733be |
| WL-02 | prefill | output projection | 77.31 | 155.7 | 496.5 | RUN-9db2c733be |
| WL-02 | prefill | FFN | 618.5 | 1246 | 496.5 | RUN-9db2c733be |
| WL-02 | prefill | norm | 0.1022 | 0 | — | RUN-9db2c733be |
| WL-02 | prefill | activation | 0.2684 | 0 | — | RUN-9db2c733be |
| WL-02 | prefill | RoPE | 0.05033 | 0 | — | RUN-9db2c733be |
| WL-02 | prefill | LM head | 1.229 | 316.9 | 3.879 | RUN-9db2c733be |
| WL-02 | prefill | total | 829.6 | 1995 | 415.9 | RUN-9db2c733be |
| WL-02 | decode | QKV projection | 1.007 | 259.5 | 3.879 | RUN-9db2c733be |
| WL-02 | decode | attention | 0.1007 | 33.69 | 2.988 | RUN-9db2c733be |
| WL-02 | decode | softmax | 0.000983 | 0 | — | RUN-9db2c733be |
| WL-02 | decode | output projection | 0.604 | 155.7 | 3.879 | RUN-9db2c733be |
| WL-02 | decode | FFN | 4.832 | 1246 | 3.879 | RUN-9db2c733be |
| WL-02 | decode | norm | 0.0007987 | 0 | — | RUN-9db2c733be |
| WL-02 | decode | activation | 0.002097 | 0 | — | RUN-9db2c733be |
| WL-02 | decode | RoPE | 0.0003932 | 0 | — | RUN-9db2c733be |
| WL-02 | decode | LM head | 1.229 | 316.9 | 3.879 | RUN-9db2c733be |
| WL-02 | decode | total | 7.777 | 2012 | 3.866 | RUN-9db2c733be |
| WL-03 | prefill | QKV projection | 835.5 | 259.5 | 3219 | RUN-9db2c733be |
| WL-03 | prefill | attention | 135.6 | 108.8 | 1246 | RUN-9db2c733be |
| WL-03 | prefill | softmax | 1.324 | 0 | — | RUN-9db2c733be |
| WL-03 | prefill | output projection | 501.3 | 155.7 | 3219 | RUN-9db2c733be |
| WL-03 | prefill | FFN | 4010 | 1246 | 3219 | RUN-9db2c733be |
| WL-03 | prefill | norm | 0.6629 | 0 | — | RUN-9db2c733be |
| WL-03 | prefill | activation | 1.741 | 0 | — | RUN-9db2c733be |
| WL-03 | prefill | RoPE | 0.3264 | 0 | — | RUN-9db2c733be |
| WL-03 | prefill | LM head | 1.229 | 316.9 | 3.879 | RUN-9db2c733be |
| WL-03 | prefill | total | 5488 | 2087 | 2630 | RUN-9db2c733be |
| WL-03 | decode | QKV projection | 1.007 | 259.5 | 3.879 | RUN-9db2c733be |
| WL-03 | decode | attention | 0.3767 | 125.7 | 2.997 | RUN-9db2c733be |
| WL-03 | decode | softmax | 0.003679 | 0 | — | RUN-9db2c733be |
| WL-03 | decode | output projection | 0.604 | 155.7 | 3.879 | RUN-9db2c733be |
| WL-03 | decode | FFN | 4.832 | 1246 | 3.879 | RUN-9db2c733be |
| WL-03 | decode | norm | 0.0007987 | 0 | — | RUN-9db2c733be |
| WL-03 | decode | activation | 0.002097 | 0 | — | RUN-9db2c733be |
| WL-03 | decode | RoPE | 0.0003932 | 0 | — | RUN-9db2c733be |
| WL-03 | decode | LM head | 1.229 | 316.9 | 3.879 | RUN-9db2c733be |
| WL-03 | decode | total | 8.055 | 2104 | 3.829 | RUN-9db2c733be |

### 2.2 Vision, audio and benchmark workloads (production core)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-06 | single | segmentation network | 0.2 | 0.368 | 543.5 | RUN-9db2c733be |
| WL-06 | single | total | 0.2 | 0.368 | 543.5 | RUN-9db2c733be |
| WL-07 | single | segmentation network | 0.2 | 0.368 | 543.5 | RUN-9db2c733be |
| WL-07 | single | total | 0.2 | 0.368 | 543.5 | RUN-9db2c733be |
| WL-08 | single | speech enhancement hop | 0.0072 | 2.312 | 3.114 | RUN-9db2c733be |
| WL-08 | single | total | 0.0072 | 2.312 | 3.114 | RUN-9db2c733be |
| WL-11 | single | ResNet50-v1.5 inference | 8.18 | 7.346 | 1114 | RUN-9db2c733be |
| WL-11 | single | total | 8.18 | 7.346 | 1114 | RUN-9db2c733be |

### 2.3 Pilot workload (Sky130 tile)

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-13 | prefill | QKV projection | 0.00002458 | 0.000768 | 32 | RUN-229150d4da |
| WL-13 | prefill | attention | 0.000008704 | 0.000512 | 17 | RUN-229150d4da |
| WL-13 | prefill | softmax | 0.00000068 | 0 | — | RUN-229150d4da |
| WL-13 | prefill | output projection | 0.000008192 | 0.000256 | 32 | RUN-229150d4da |
| WL-13 | prefill | FFN | 0.00006554 | 0.002048 | 32 | RUN-229150d4da |
| WL-13 | prefill | norm | 0.000003072 | 0 | — | RUN-229150d4da |
| WL-13 | prefill | activation | 0.000008192 | 0 | — | RUN-229150d4da |
| WL-13 | prefill | RoPE | 0.000001536 | 0 | — | RUN-229150d4da |
| WL-13 | prefill | total | 0.0001205 | 0.003584 | 33.62 | RUN-229150d4da |
| WL-13 | decode | QKV projection | 0.000001536 | 0.000768 | 2 | RUN-229150d4da |
| WL-13 | decode | attention | 0.000001152 | 0.000608 | 1.895 | RUN-229150d4da |
| WL-13 | decode | softmax | 0.00000009 | 0 | — | RUN-229150d4da |
| WL-13 | decode | output projection | 0.000000512 | 0.000256 | 2 | RUN-229150d4da |
| WL-13 | decode | FFN | 0.000004096 | 0.002048 | 2 | RUN-229150d4da |
| WL-13 | decode | norm | 0.000000192 | 0 | — | RUN-229150d4da |
| WL-13 | decode | activation | 0.000000512 | 0 | — | RUN-229150d4da |
| WL-13 | decode | RoPE | 0.000000096 | 0 | — | RUN-229150d4da |
| WL-13 | decode | total | 0.000008186 | 0.00368 | 2.224 | RUN-229150d4da |

## 3. Findings

- Decode reads every weight once per token: the WL-01 decode total is 7.777 GOP and 2012 MB per token at an intensity of 3.866 operations per byte (RUN-9db2c733be). At the 64 GB/s of REQ-MEM-003 this caps decode near 31.8 tokens/s whatever the MAC count [S7][A6]; decode is memory-bound on every design point (CLIENTNPUIP-AP-ROOFLINE).
- The group scales of ADR-0006 add 3.1% to the weight bytes (4.125 against 4 bits): the WL-01 decode traffic is 2012 MB against 1952 MB with per-channel scales [A7]. They buy the accuracy that per-channel INT4 does not guarantee on a 3.8B model (CLIENTNPUIP-AP-NUMERICS).
- The LM head of a 200064-entry vocabulary is 316.9 MB of the 2012 MB per decode token (RUN-9db2c733be), about 16% [A6]; tied embeddings do not reduce it because the head is still read once per token.
- Prefill is compute-bound: the WL-02 prompt costs 829.6 GOP at an intensity of 415.9 and the WL-03 prompt 5488 GOP at 2630 (RUN-9db2c733be), with the FFN carrying 618.5 and 4010 GOP of them. The MAC array and its utilisation set the time to first token.
- Grouped-query attention (8 KV heads for 24 query heads) keeps the KV cache small: 33.69 MB of the WL-01 decode traffic at the mean context of 256 tokens and 125.7 MB for WL-03 at 958 tokens (RUN-9db2c733be). Attention operands stay 16-bit and run on the array in four byte passes (ADR-0006), a quarter of the INT8 rate on 3.246 and 135.6 GOP of the WL-02 and WL-03 prompts.
- Softmax, norms, activations and RoPE add under 0.5 GOP to the WL-02 prompt (RUN-9db2c733be) but sit on every layer's critical path; they run on the 64-lane non-GEMM unit, timed as their own engine in the sweep (CLIENTNPUIP-AP-DESIGN-SPACE).
- WL-08 moves 2.312 MB for 0.0072 GOP per 10 ms hop (intensity 3.114, RUN-9db2c733be) because its 2.31 M INT8 weights do not stay resident beside the language model [A3]; it is memory-bound but tiny. WL-06 and WL-11 have intensities of 543.5 and 1114 (RUN-9db2c733be).

## Not modelled

- WL-04: accuracy target of WL-01 to WL-03 (REQ-NUM-005), not a separate load; checked with the golden model and the quantised model in S7.
- WL-05: 8B-class decode is a Could requirement (REQ-PERF-010); it reads about twice the WL-01 weights per token [S1] and is left to the next revision once its model shape is pinned.
- WL-09: Whisper small live captions (REQ-PERF-008, Should) is an encoder-decoder with cross-attention that the builtin engine does not model; it is planned for an `ops` model in the next revision, and REQ-PERF-008 has no KPI until then (recorded in CLIENTNPUIP-AP-PERFORMANCE-MODEL).
- WL-10: accuracy target of WL-09 (REQ-NUM-007), not a separate load.
- WL-12: accuracy target of WL-11 (REQ-NUM-006), not a separate load.
- WL-14: pilot operator accuracy test of the softmax and RMSNorm unit (REQ-NUM-008), checked by the golden model's vectors, not a load.

## Sources

- [S1] Project file `docs/product-research/concept/workload-catalogue.md` (CLIENTNPUIP-PR-WORKLOAD-CATALOGUE): WL-01 to WL-14 with models, precisions (INT4 weights and 16-bit activations for WL-01 to WL-05), prompt and output lengths (128 and 256; 830 and 256), batch 1, the DeepFilterNet3 10 ms hop at 48 kHz and the ResNet50-v1.5 Offline scenario.
- [S2] Microsoft, Phi-4-mini-instruct `config.json` (Hugging Face), https://huggingface.co/microsoft/Phi-4-mini-instruct/blob/main/config.json: num_hidden_layers 32, hidden_size 3072, num_attention_heads 24, num_key_value_heads 8, intermediate_size 8192, vocab_size 200064, tie_word_embeddings true, hidden_act silu; accessed 2026-12-16; not pinned (the session proxy blocks downloads from this host; read through the web).
- [S3] H. Schröter et al., "DeepFilterNet2: towards real-time speech enhancement on embedded devices for full-band audio", 2022, https://arxiv.org/abs/2205.05474, Table 1: DeepFilterNet2 2.31 M parameters and 0.36 G multiply-accumulates per second of audio; accessed 2026-12-16; not pinned.
- [S4] H. Schröter et al., "DeepFilterNet: perceptually motivated real-time speech enhancement", 2023, https://arxiv.org/abs/2305.08227: DeepFilterNet3 at 48 kHz with 20 ms windows and a 10 ms hop; no parameter or MAC count stated; accessed 2026-12-16; not pinned.
- [S5] PyTorch, torchvision `resnet50` documentation, https://docs.pytorch.org/vision/main/models/generated/torchvision.models.resnet50.html: 25,557,032 parameters and 4.09 GFLOPS per 224 x 224 image; accessed 2026-12-16; not pinned.
- [S6] MediaPipe Selfie Segmentation solution page, https://chuoling.github.io/mediapipe/solutions/selfie_segmentation: based on MobileNetV3, general model input 256x256x3; parameter count 106K from the catalogue's Qualcomm AI Hub source [S1]; accessed 2026-12-16; not pinned.
- [S7] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-MEM-001 2048 KiB local SRAM, REQ-MEM-003 64 GB/s of system-memory reads, REQ-NUM-003 4-bit weights with 16-bit activations.
- [S8] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md` and CLIENTNPUIP-PR-WORKLOAD-CATALOGUE assumption A11: WL-13 is one decoder block of width 16 with one head, a 16-token context and at most 4K parameters.
- [S9] PyTorch torchvision, `torchvision/models/resnet.py` at commit 4252acb (2026-06-01), https://github.com/pytorch/vision/blob/4252acbef3d7f37380860b0edb0f44424dcdfc0c/torchvision/models/resnet.py, source pack `torchvision-resnet`: the ResNet-50 v1.5 bottleneck (stride on the 3 x 3 convolution, channel widths up to 512 in the 3 x 3 layers and 2048 at the classifier), accessed 2026-12-17.

## Assumptions

- [A1] Batch 1 decode at the mean context; the KV cache is kept at the 16-bit activation precision (the catalogue fixes weights and activations, not the KV cache), which is the conservative choice for traffic; 8-bit KV would cut the 33.69 MB attention traffic of WL-01 in half.
- [A2] WL-06 and WL-07: at most 0.2 GOP per 256 x 256 frame, an upper bound set by the performance modeler for a MobileNetV3-based segmentation network of 106K parameters [S6]; per frame 0.197 MB of RGB input, 0.066 MB of INT8 mask output and 0.106 MB of INT8 weights re-read, 0.368 MB in all. The KPIs keep more than an order of magnitude of margin, so a larger operation count does not change any decision.
- [A3] WL-08: DeepFilterNet2's complexity [S3] stands in for DeepFilterNet3, which refines the same network [S4]; 0.36 G MACs per second of audio is 0.0036 G MACs, 0.0072 GOP, per 10 ms hop; its 2.31 M INT8 weights (2.31 MB) are re-read every hop because they do not fit beside the WL-01 working set in 2 MiB of SRAM, plus 0.002 MB of 16-bit audio in and out.
- [A4] WL-11: torchvision's 4.09 GFLOPS counts one multiply-add as one operation [S5], so 4.09 G MACs are 8.18 GOP per image (the mapping run RUN-b3fbeb82e3 counts 4.089 G MACs layer by layer from the v1.5 layout [S9]); in the Offline scenario the 25.56 MB of INT8 weights are amortised over batches of 8 images (3.195 MB per image), plus 0.151 MB of input and about 4.0 MB of activation spills of the early 56 x 56 x 256 feature maps that exceed the 768 KiB activation buffer of the PPA budget, 7.346 MB per image in all.
- [A5] WL-02 and WL-03 run the WL-01 model at the catalogue's prompt lengths; only their prefill phase carries a requirement (REQ-PERF-004, REQ-PERF-005).
- [A6] Ratios and caps in the findings are arithmetic on the run's rows: 64 GB/s ÷ 2012 MB ≈ 31.8 tokens/s, and 316.9 ÷ 2012 ≈ 16%.
- [A7] Group-scaled 4-bit weights: 4 bits plus a 16-bit scale per 128 weights, 4 + 16 ÷ 128 = 4.125 bits, the INT4-g128 layout of AWQ (CLIENTNPUIP-AP-SOTA-SURVEY, TECH-14). The per-channel equivalent of the WL-01 decode traffic: the 2012 − 33.69 = 1978.3 MB of weights at 4.125 bits are 1918.4 MB at 4 bits, plus the 33.69 MB of KV cache, 1952.1 MB (RUN-9db2c733be).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First analysis from the first production and pilot workload runs |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 runs RUN-9db2c733be and RUN-229150d4da; 4.125-bit group-scaled weights and W4A16 precision (ADR-0006); WL-11 production dimensions; findings rewritten from the new rows |
| 0.3 | 2026-12-17 | performance-modeler | Re-recorded mapping import RUN-8584d6d199 as RUN-b3fbeb82e3 after formatting the mapping script `perf/mapping/ws_map.py` (ruff format, no code change; `ws-util.csv` unchanged); results unchanged |
