# edge-llm-m2 workload analysis

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-WORKLOAD-ANALYSIS | 0.2 | Draft | 2026-12-17 | performance-modeler |

> Operations and external-memory traffic per operator and phase for every modelled reference workload, computed by `npu-perf workload` from `perf/model.toml`. The Operator table below is pasted from RUN-eba433fee0 (engine version 3) without retyping.

## 1. Method

- Workload shapes come from `perf/model.toml`. The Llama 3.2 shapes (layers, width, query and KV heads, vocabulary) are Meta's architecture arguments [S1]: 3B has 28 layers, width 3072, 24 query and 8 KV heads; 1B has 16 layers, width 2048, 32 query and 8 KV heads; both use a vocabulary of 128,256 [S1]. This confirms the KV-cache geometry that the SRS recorded "as recalled" (REQ-MEM-005, SRS assumption A9). FFN widths follow the Llama sizing rule [A1]. Sequence lengths, batch and precisions are the catalogue rows (`EDGELLMM2-PR-WORKLOAD-CATALOGUE`) [S2].
- One MAC is two operations. GOP counts every operator, including softmax, norms, activations and RoPE; MB counts only traffic to and from external memory (weights once per phase pass, KV-cache reads and writes); activations stay on chip (technique TECH-10 of `EDGELLMM2-AP-SOTA-SURVEY`).
- Weight bytes are the bytes the datapath reads, not the released file: every linear layer is 4-bit with one UINT8 scale per group of 32 (4.25 bits, `EDGELLMM2-AP-NUMERICS`) and the LM head is 8-bit; one embedding row is gathered per token. That is 4.71 bits per weight on average for 3B and 5.05 for 1B [A2], 1,891 MB and 780 MB per pass. The engine applies one width to every weight, so each phase total is exact while the split between the FFN rows and the LM-head row uses the average width [A2]. The language models run at precision W4A8 (`perf/model.toml`): the projections and FFN at the W4A8 rate of the array, attention and the LM head at the INT8 rate (`EDGELLMM2-AP-DESIGN-SPACE`).
- Prefill covers the whole prompt with causal attention and the LM head on the last token. Decode is one generated token at the mean context, prompt plus half the generated tokens: 1152 tokens for WL-01, WL-04, WL-05 and WL-10, and 3970 tokens for WL-08 [S2].
- Vision workloads are explicit operators (`kind = "ops"`): YOLO11m needs 68.1 GOP per 640 x 640 frame, YOLO11s 21.6 GOP, ResNet50-v1.5 8.2 GOP per 224 x 224 image [S2]; their external traffic is the INT8 weights plus a feature-map spill estimate [A3]. Each states its production dimensions for the golden-model size check (`dims` in `perf/model.toml`): the longest convolution reduction is 3 x 3 x 512 = 4,608 terms in YOLO11m and ResNet50, and ResNet50's classifier reduces 2,048 inputs [A5].
- Intensity is operations per byte. `roofline.md` (`EDGELLMM2-AP-ROOFLINE`) places each phase against the design points' ridges.

## 2. Operator table

| Workload | Phase | Operator | GOP | MB | Intensity | Run |
| --- | --- | --- | --- | --- | --- | --- |
| WL-01 | prefill | QKV projection | 901.9 | 259.3 | 3479 | RUN-eba433fee0 |
| WL-01 | prefill | attention | 180.6 | 58.72 | 3075 | RUN-eba433fee0 |
| WL-01 | prefill | softmax | 1.763 | 0 | — | RUN-eba433fee0 |
| WL-01 | prefill | output projection | 541.2 | 155.6 | 3479 | RUN-eba433fee0 |
| WL-01 | prefill | FFN | 4329 | 1245 | 3479 | RUN-eba433fee0 |
| WL-01 | prefill | norm | 0.7172 | 0 | — | RUN-eba433fee0 |
| WL-01 | prefill | activation | 1.879 | 0 | — | RUN-eba433fee0 |
| WL-01 | prefill | RoPE | 0.3523 | 0 | — | RUN-eba433fee0 |
| WL-01 | prefill | LM head | 0.788 | 232 | 3.397 | RUN-eba433fee0 |
| WL-01 | prefill | total | 5959 | 1950 | 3055 | RUN-eba433fee0 |
| WL-01 | decode | QKV projection | 0.8808 | 259.3 | 3.397 | RUN-eba433fee0 |
| WL-01 | decode | attention | 0.3964 | 66.12 | 5.995 | RUN-eba433fee0 |
| WL-01 | decode | softmax | 0.003871 | 0 | — | RUN-eba433fee0 |
| WL-01 | decode | output projection | 0.5285 | 155.6 | 3.397 | RUN-eba433fee0 |
| WL-01 | decode | FFN | 4.228 | 1245 | 3.397 | RUN-eba433fee0 |
| WL-01 | decode | norm | 0.0007004 | 0 | — | RUN-eba433fee0 |
| WL-01 | decode | activation | 0.001835 | 0 | — | RUN-eba433fee0 |
| WL-01 | decode | RoPE | 0.0003441 | 0 | — | RUN-eba433fee0 |
| WL-01 | decode | LM head | 0.788 | 232 | 3.397 | RUN-eba433fee0 |
| WL-01 | decode | total | 6.828 | 1958 | 3.488 | RUN-eba433fee0 |
| WL-02 | prefill | QKV projection | 901.9 | 259.3 | 3479 | RUN-eba433fee0 |
| WL-02 | prefill | attention | 180.6 | 58.72 | 3075 | RUN-eba433fee0 |
| WL-02 | prefill | softmax | 1.763 | 0 | — | RUN-eba433fee0 |
| WL-02 | prefill | output projection | 541.2 | 155.6 | 3479 | RUN-eba433fee0 |
| WL-02 | prefill | FFN | 4329 | 1245 | 3479 | RUN-eba433fee0 |
| WL-02 | prefill | norm | 0.7172 | 0 | — | RUN-eba433fee0 |
| WL-02 | prefill | activation | 1.879 | 0 | — | RUN-eba433fee0 |
| WL-02 | prefill | RoPE | 0.3523 | 0 | — | RUN-eba433fee0 |
| WL-02 | prefill | LM head | 0.788 | 232 | 3.397 | RUN-eba433fee0 |
| WL-02 | prefill | total | 5959 | 1950 | 3055 | RUN-eba433fee0 |
| WL-02 | decode | QKV projection | 0.8808 | 259.3 | 3.397 | RUN-eba433fee0 |
| WL-02 | decode | attention | 0.3964 | 66.12 | 5.995 | RUN-eba433fee0 |
| WL-02 | decode | softmax | 0.003871 | 0 | — | RUN-eba433fee0 |
| WL-02 | decode | output projection | 0.5285 | 155.6 | 3.397 | RUN-eba433fee0 |
| WL-02 | decode | FFN | 4.228 | 1245 | 3.397 | RUN-eba433fee0 |
| WL-02 | decode | norm | 0.0007004 | 0 | — | RUN-eba433fee0 |
| WL-02 | decode | activation | 0.001835 | 0 | — | RUN-eba433fee0 |
| WL-02 | decode | RoPE | 0.0003441 | 0 | — | RUN-eba433fee0 |
| WL-02 | decode | LM head | 0.788 | 232 | 3.397 | RUN-eba433fee0 |
| WL-02 | decode | total | 6.828 | 1958 | 3.488 | RUN-eba433fee0 |
| WL-08 | prefill | QKV projection | 3440 | 259.3 | 13270 | RUN-eba433fee0 |
| WL-08 | prefill | attention | 2625 | 224 | 11720 | RUN-eba433fee0 |
| WL-08 | prefill | softmax | 25.64 | 0 | — | RUN-eba433fee0 |
| WL-08 | prefill | output projection | 2064 | 155.6 | 13270 | RUN-eba433fee0 |
| WL-08 | prefill | FFN | 16510 | 1245 | 13270 | RUN-eba433fee0 |
| WL-08 | prefill | norm | 2.736 | 0 | — | RUN-eba433fee0 |
| WL-08 | prefill | activation | 7.168 | 0 | — | RUN-eba433fee0 |
| WL-08 | prefill | RoPE | 1.344 | 0 | — | RUN-eba433fee0 |
| WL-08 | prefill | LM head | 0.788 | 232 | 3.397 | RUN-eba433fee0 |
| WL-08 | prefill | total | 24680 | 2115 | 11670 | RUN-eba433fee0 |
| WL-08 | decode | QKV projection | 0.8808 | 259.3 | 3.397 | RUN-eba433fee0 |
| WL-08 | decode | attention | 1.366 | 227.7 | 5.998 | RUN-eba433fee0 |
| WL-08 | decode | softmax | 0.01334 | 0 | — | RUN-eba433fee0 |
| WL-08 | decode | output projection | 0.5285 | 155.6 | 3.397 | RUN-eba433fee0 |
| WL-08 | decode | FFN | 4.228 | 1245 | 3.397 | RUN-eba433fee0 |
| WL-08 | decode | norm | 0.0007004 | 0 | — | RUN-eba433fee0 |
| WL-08 | decode | activation | 0.001835 | 0 | — | RUN-eba433fee0 |
| WL-08 | decode | RoPE | 0.0003441 | 0 | — | RUN-eba433fee0 |
| WL-08 | decode | LM head | 0.788 | 232 | 3.397 | RUN-eba433fee0 |
| WL-08 | decode | total | 7.807 | 2119 | 3.684 | RUN-eba433fee0 |
| WL-10 | prefill | QKV projection | 901.9 | 259.3 | 3479 | RUN-eba433fee0 |
| WL-10 | prefill | attention | 180.6 | 58.72 | 3075 | RUN-eba433fee0 |
| WL-10 | prefill | softmax | 1.763 | 0 | — | RUN-eba433fee0 |
| WL-10 | prefill | output projection | 541.2 | 155.6 | 3479 | RUN-eba433fee0 |
| WL-10 | prefill | FFN | 4329 | 1245 | 3479 | RUN-eba433fee0 |
| WL-10 | prefill | norm | 0.7172 | 0 | — | RUN-eba433fee0 |
| WL-10 | prefill | activation | 1.879 | 0 | — | RUN-eba433fee0 |
| WL-10 | prefill | RoPE | 0.3523 | 0 | — | RUN-eba433fee0 |
| WL-10 | prefill | LM head | 0.788 | 232 | 3.397 | RUN-eba433fee0 |
| WL-10 | prefill | total | 5959 | 1950 | 3055 | RUN-eba433fee0 |
| WL-10 | decode | QKV projection | 0.8808 | 259.3 | 3.397 | RUN-eba433fee0 |
| WL-10 | decode | attention | 0.3964 | 66.12 | 5.995 | RUN-eba433fee0 |
| WL-10 | decode | softmax | 0.003871 | 0 | — | RUN-eba433fee0 |
| WL-10 | decode | output projection | 0.5285 | 155.6 | 3.397 | RUN-eba433fee0 |
| WL-10 | decode | FFN | 4.228 | 1245 | 3.397 | RUN-eba433fee0 |
| WL-10 | decode | norm | 0.0007004 | 0 | — | RUN-eba433fee0 |
| WL-10 | decode | activation | 0.001835 | 0 | — | RUN-eba433fee0 |
| WL-10 | decode | RoPE | 0.0003441 | 0 | — | RUN-eba433fee0 |
| WL-10 | decode | LM head | 0.788 | 232 | 3.397 | RUN-eba433fee0 |
| WL-10 | decode | total | 6.828 | 1958 | 3.488 | RUN-eba433fee0 |
| WL-04 | prefill | QKV projection | 206.2 | 63.54 | 3244 | RUN-eba433fee0 |
| WL-04 | prefill | attention | 68.79 | 16.78 | 4100 | RUN-eba433fee0 |
| WL-04 | prefill | softmax | 1.343 | 0 | — | RUN-eba433fee0 |
| WL-04 | prefill | output projection | 137.4 | 42.36 | 3244 | RUN-eba433fee0 |
| WL-04 | prefill | FFN | 1649 | 508.3 | 3244 | RUN-eba433fee0 |
| WL-04 | prefill | norm | 0.2768 | 0 | — | RUN-eba433fee0 |
| WL-04 | prefill | activation | 1.074 | 0 | — | RUN-eba433fee0 |
| WL-04 | prefill | RoPE | 0.1258 | 0 | — | RUN-eba433fee0 |
| WL-04 | prefill | LM head | 0.5253 | 165.8 | 3.168 | RUN-eba433fee0 |
| WL-04 | prefill | total | 2065 | 796.8 | 2591 | RUN-eba433fee0 |
| WL-04 | decode | QKV projection | 0.2013 | 63.54 | 3.168 | RUN-eba433fee0 |
| WL-04 | decode | attention | 0.151 | 18.89 | 7.993 | RUN-eba433fee0 |
| WL-04 | decode | softmax | 0.002949 | 0 | — | RUN-eba433fee0 |
| WL-04 | decode | output projection | 0.1342 | 42.36 | 3.168 | RUN-eba433fee0 |
| WL-04 | decode | FFN | 1.611 | 508.3 | 3.168 | RUN-eba433fee0 |
| WL-04 | decode | norm | 0.0002703 | 0 | — | RUN-eba433fee0 |
| WL-04 | decode | activation | 0.001049 | 0 | — | RUN-eba433fee0 |
| WL-04 | decode | RoPE | 0.0001229 | 0 | — | RUN-eba433fee0 |
| WL-04 | decode | LM head | 0.5253 | 165.8 | 3.168 | RUN-eba433fee0 |
| WL-04 | decode | total | 2.627 | 799 | 3.288 | RUN-eba433fee0 |
| WL-05 | prefill | QKV projection | 206.2 | 63.54 | 3244 | RUN-eba433fee0 |
| WL-05 | prefill | attention | 68.79 | 16.78 | 4100 | RUN-eba433fee0 |
| WL-05 | prefill | softmax | 1.343 | 0 | — | RUN-eba433fee0 |
| WL-05 | prefill | output projection | 137.4 | 42.36 | 3244 | RUN-eba433fee0 |
| WL-05 | prefill | FFN | 1649 | 508.3 | 3244 | RUN-eba433fee0 |
| WL-05 | prefill | norm | 0.2768 | 0 | — | RUN-eba433fee0 |
| WL-05 | prefill | activation | 1.074 | 0 | — | RUN-eba433fee0 |
| WL-05 | prefill | RoPE | 0.1258 | 0 | — | RUN-eba433fee0 |
| WL-05 | prefill | LM head | 0.5253 | 165.8 | 3.168 | RUN-eba433fee0 |
| WL-05 | prefill | total | 2065 | 796.8 | 2591 | RUN-eba433fee0 |
| WL-05 | decode | QKV projection | 0.2013 | 63.54 | 3.168 | RUN-eba433fee0 |
| WL-05 | decode | attention | 0.151 | 18.89 | 7.993 | RUN-eba433fee0 |
| WL-05 | decode | softmax | 0.002949 | 0 | — | RUN-eba433fee0 |
| WL-05 | decode | output projection | 0.1342 | 42.36 | 3.168 | RUN-eba433fee0 |
| WL-05 | decode | FFN | 1.611 | 508.3 | 3.168 | RUN-eba433fee0 |
| WL-05 | decode | norm | 0.0002703 | 0 | — | RUN-eba433fee0 |
| WL-05 | decode | activation | 0.001049 | 0 | — | RUN-eba433fee0 |
| WL-05 | decode | RoPE | 0.0001229 | 0 | — | RUN-eba433fee0 |
| WL-05 | decode | LM head | 0.5253 | 165.8 | 3.168 | RUN-eba433fee0 |
| WL-05 | decode | total | 2.627 | 799 | 3.288 | RUN-eba433fee0 |
| WL-11 | single | YOLO11m frame | 68.1 | 100.1 | 680.3 | RUN-eba433fee0 |
| WL-11 | single | total | 68.1 | 100.1 | 680.3 | RUN-eba433fee0 |
| WL-13 | single | YOLO11s frames, 4 streams | 86.4 | 169.4 | 510 | RUN-eba433fee0 |
| WL-13 | single | total | 86.4 | 169.4 | 510 | RUN-eba433fee0 |
| WL-14 | single | ResNet50-v1.5 image | 8.2 | 25.6 | 320.3 | RUN-eba433fee0 |
| WL-14 | single | total | 8.2 | 25.6 | 320.3 | RUN-eba433fee0 |
| WL-16 | single | YOLO11m frame | 68.1 | 100.1 | 680.3 | RUN-eba433fee0 |
| WL-16 | single | total | 68.1 | 100.1 | 680.3 | RUN-eba433fee0 |

## 3. Findings

- **Decode is memory-bound by three orders of magnitude.** WL-01 decode moves 1958 MB for 6.828 GOP per token, an intensity of 3.488 operations per byte (RUN-eba433fee0); prefill of the same model reaches 3055 operations per byte (RUN-eba433fee0). At the 34.1 GB/s peak of REQ-MEM-002 [S3], the WL-01 decode bound is about 17.4 tokens/s at full efficiency [A4], so decode throughput is bought with DRAM efficiency and bytes per token, not with MACs.
- **Weights dominate decode traffic.** The FFN moves 1245 MB per WL-01 token and the LM head 232 MB at the average width (RUN-eba433fee0; at its own 8 bits the LM head is 394 MB and the FFN correspondingly less [A2]); the KV cache at the mean context adds 66.12 MB, 3.4 % of the token (RUN-eba433fee0). Grouped-query attention with 8 KV heads keeps the cache small [S1].
- **Prefill is compute-bound and FFN-heavy.** WL-02 prefill needs 5959 GOP, of which the FFN carries 4329 GOP (RUN-eba433fee0); WL-08's 3906-token prompt needs 24680 GOP, of which causal attention is 2625 GOP (RUN-eba433fee0). The MAC array, its W4A8 rate and its utilisation set the time to first token.
- **Nonlinear operators are small but on every layer.** Softmax, norm, activation and RoPE add 4.711 GOP to WL-02 prefill (1.763 + 0.7172 + 1.879 + 0.3523, RUN-eba433fee0), under 0.1 % of its operations, and 36.89 GOP to WL-08 prefill (25.64 + 2.736 + 7.168 + 1.344, RUN-eba433fee0); each sits on the critical path of all 28 layers [S1]. REQ-NUM-004 keeps them on the chip [S3], and the design points give them their own engine so their time is counted (`EDGELLMM2-AP-DESIGN-SPACE`).
- **Vision is compute-bound** at the estimated traffic: WL-11 at 680.3, WL-13 at 510 and WL-14 at 320.3 operations per byte (RUN-eba433fee0), all above the ridge of any design point with the REQ-MEM-002 interface (see `EDGELLMM2-AP-ROOFLINE`).
- **Long context.** WL-08 decode at its 3970-token mean context moves 2119 MB per token, 227.7 MB of it KV cache (RUN-eba433fee0); the full 4096-token cache of REQ-MEM-005 adds about 235 MB of DRAM capacity [S3], which `architecture-spec.md` places in DRAM. Attention rows reach 4,034 keys on WL-08 and 4,096 at the REQ-MEM-005 limit [S3]: the softmax output width and the golden vectors are sized for them (`EDGELLMM2-AP-NUMERICS`).

## Not modelled

- WL-03: accuracy target of the WL-01 model (MMLU of quantised Llama 3.2 3B); covered by `numerics.md` (`EDGELLMM2-AP-NUMERICS`), not by the performance model.
- WL-06: accuracy target of the WL-04 model (MMLU of quantised Llama 3.2 1B); covered by `numerics.md`.
- WL-12: accuracy target of the WL-11 detector (YOLO11m mAP); covered by `numerics.md`.
- WL-15: accuracy target of the WL-14 classifier (ResNet50 top-1); covered by `numerics.md`.
- WL-07 (Qwen3-1.7B decode, a `Should` row): its width, FFN and vocabulary are not yet pinned in the source pack; the catalogue's sizing puts its decode bound at about 31 tokens/s against a 15 tokens/s target [S2], above WL-01's margin, so it does not size the architecture.
- WL-09 (Phi-4-mini, a `Could` stretch row): above the 3B class the architecture is sized for; its shape is not pinned.
- WL-17 (concurrent chat and camera, a `Should` row): the engine models one workload at a time; the DRAM-bandwidth budget for the concurrent case is checked in `architecture-spec.md` from the WL-01 and WL-13 rows.
- WL-18 (pilot tile, bit-exact kernels): it has no speed or energy target [S2]; it is proven by the golden model (`EDGELLMM2-AP-GOLDEN`) and the verification plan, not by the production performance model.

## Sources

- [S1] Meta, llama-stack v0.1.9 `llama_stack/models/llama/sku_list.py`, `llama3_2_base_models` (1B: dim 2048, 16 layers, 32 heads, 8 KV heads, ffn_dim_multiplier 1.5; 3B: dim 3072, 28 layers, 24 heads, 8 KV heads, ffn_dim_multiplier 1.0; multiple_of 256; vocabulary 128,256), source pack `llama-stack-sku-list`, page 1, lines 28 and 294 to 330, https://raw.githubusercontent.com/meta-llama/llama-stack/v0.1.9/llama_stack/models/llama/sku_list.py, retrieved 2026-12-16.
- [S2] Project file `docs/product-research/concept/workload-catalogue.md`, document EDGELLMM2-PR-WORKLOAD-CATALOGUE (frozen at G2): WL-01 to WL-18 rows (1024 in and 256 out; 3906 in and 128 out; batch 1; W4A8 and KV8; INT8 vision), SpinQuant files of 2,435 MB (3B) and 1,083 MB (1B), YOLO11m 68.1 GFLOPs and 20.1M parameters, YOLO11s 21.6 GFLOPs and 9.4M parameters, ResNet50-v1.5 8.2 GOPS and 25.6M parameters, WL-07 bound of about 31 tokens/s.
- [S3] Project file `docs/product-research/requirements/srs.md`, document EDGELLMM2-PR-SRS (frozen at G2): REQ-MEM-002 (34.1 GB/s), REQ-MEM-005 (4096-token KV cache, about 235 MB), REQ-NUM-004.

## Assumptions

- [A1] FFN width from the Llama FeedForward rule, `multiple_of × ceil(ffn_dim_multiplier × floor(2 × 4 × dim / 3) / multiple_of)` with the arguments of [S1]: 3B gives 8192, 1B gives 8192. SwiGLU (three matrices) as in every Llama 3 model.
- [A2] Bits per weight the datapath reads per pass: linear layers 4 bits plus one UINT8 scale per 32 weights = 4.25 bits; LM head 8 bits; the embedding table is not streamed (one row per token). Llama 3.2 3B: (2,818,572,288 × 4.25 + 394,002,432 × 8) ÷ 3,212,574,720 = 4.71 bits, 1,891 MB; 1B: (973,078,528 × 4.25 + 262,668,288 × 8) ÷ 1,235,746,816 = 5.05 bits, 780 MB (layer shapes of [S1]). The released files (2,435 MB and 1,083 MB [S2]) are larger because they store BF16 group scales and a separate 8-bit embedding table; the compiler re-encodes the scales as UINT8 (`EDGELLMM2-AP-NUMERICS`). The previous revision spread the file size over every weight (6 and 7 bits), which overstated decode traffic by about 26 %.
- [A3] Vision traffic per inference: INT8 weights read once (YOLO11m 20.1 MB, YOLO11s 9.4 MB, ResNet50 25.6 MB [S2]) plus feature maps that do not fit the 256 KiB vision buffer of the PPA budget written and read once: about 80 MB per YOLO11m frame and 40 MB per YOLO11s frame (four YOLO11s frames share one weight pass: 9.4 + 4 × 40 = 169.4 MB). ResNet50's largest map fits on chip. Estimates, Medium confidence; replace with the compiler's tiling report.
- [A4] 34.1 GB/s ÷ 1958 MB per token ≈ 17.4 tokens/s, an upper bound at 100 % DRAM efficiency; `design-space.md` applies the sustained efficiency.
- [A5] Production reductions of the vision models: the 3 x 3 convolutions over 512 channels in the YOLO11m backbone and in ResNet50's last stage give 3 × 3 × 512 = 4,608 terms; the ResNet50 classifier reduces 2,048 inputs; the YOLO11 detect head's depthwise 3 x 3 convolutions reduce 9. Medium confidence, from the published layer configurations.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | performance-modeler | First analysis (engine version 1 workload run, superseded): six decoder and four vision workloads, not-modelled list |
| 0.2 | 2026-12-17 | performance-modeler | Engine version 3 (RUN-eba433fee0): weight bytes the datapath reads (4.71 and 5.05 bits instead of the file-size average), W4A8 precision on the language models, production `dims` on the vision workloads, long-context softmax rows |
