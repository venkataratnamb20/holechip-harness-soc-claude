# Competitive landscape for NLP and LLM inference silicon

Researched 13 December 2026 for stage S2 of the harness plan ([PLAN.md](../../PLAN.md)).

- "n/s" means the cited source doesn't state the value. Treat it as a data gap, not a zero.
- Source numbers in [brackets] point to the list at the end.

## 1. Edge and embedded NPU IP and chips

| Vendor | Product | Year | Peak (INT8/INT4/FP8) | Power / efficiency | Memory | Precisions | I/F | LLM claim | Software | Src |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Hailo | Hailo-10H | GA Jul 2025 | 20 INT8 / 40 INT4 TOPS | 2.5 W typ | LPDDR4/4X, 4–8 GB on M.2 | INT4, INT8 | PCIe Gen3 x4 | 2B LLMs/VLMs >10 tok/s, first token <1 s | Dataflow Compiler, HailoRT | [1] |
| Arm | Ethos-U85 (IP) | 2024 | 0.256–4 TOPS @1 GHz (128–2048 MACs) | 20% better energy efficiency vs U55/U65 | n/s | n/s | n/s | "native transformer support", no figures | TOSA, Ethos-U toolchain | [2] |
| Cadence | Neo NPU (IP) | 2023 | up to 80 TOPS (page also says 100); 256–32K MACs | n/s | 16 KB–32 MB local buffer | INT4/8/16, FP16, BF16 | AXI 128/256/512 | LLM support, no figures | NeuroWeave SDK | [3] |
| MIPS (GF), formerly Synopsys | ARC NPX6 (IP) | databook 2.10a | >250 TOPS per engine; 3,500 TOPS sparse (8-NPU cluster) | ≤30 TOPS/W | L1 per core + shared L2 | optional FP16/BF16, OCP MX | n/s | gen-AI transformers, no figures | MetaWare MX | [4] |
| Ceva | NeuPro-M (IP) | n/s | 2–256 TOPS per core | 1,500–3,500 tok/s/W on Llama (page contradicts itself) | weight compression | INT4 to FP16 | AXI | up to 5,500 tok/s (model n/s) | NeuPro Studio, TVM/ONNX | [5] |
| NXP (ex-Kinara) | Ara240 DNPU | n/s | 40 eTOPS | 6.5 W typ | ≤16 GB LPDDR4 | n/s | PCIe Gen4 x4, USB 3.2 | Llama2-7B 14 tok/s | Ara SDK, eIQ | [6] |
| Axelera | Europa (Metis: 214 TOPS, 3.5–9 W) | 2026 | 629 TOPS (precision n/s) | 45 W TDP per card | ≤64 GB per chip | n/s | PCIe | Qwen3-30B-A3B 53.5 tok/s | Voyager SDK | [7] |
| SiMa.ai | Modalix | brief rev 2026.6 | 50 TOPS (precision n/s) | <10 W for GenAI | LPDDR5-6400 128-bit; 8 MB on-chip | n/s | PCIe Gen5 x8, 4×10GbE | LLM support, no figures | Palette | [8] |
| DEEPX | DX-M1 (DX-M2 at 2 nm in development) | n/s | 25 TOPS INT8 | n/s | DX-M2: ≤96 GB, 153.6 GB/s | INT8 | n/s | some 8B models >10 tok/s | DXNN SDK | [9] |
| Google | Coral Edge TPU (baseline) | 2019–21 | 4 TOPS INT8 | 2 TOPS/W | none | INT8 | PCIe Gen2 x1 / USB 2.0 | none | TFLite | [10] |

## 2. Client, PC and mobile NPUs

| Vendor | Product | Year | Peak | Power / efficiency | Memory | Precisions | Node | LLM claim | Software | Src |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Intel | Lunar Lake NPU 4 (6 NCEs) | 2024 | 48 TOPS | 2× perf at same power vs Meteor Lake | shared SoC memory | INT8 basis | n/s | transformer ops, no figures | OpenVINO | [11] |
| Intel | Panther Lake NPU 5 | Jan 2026 | ≤50 TOPS | n/s | LPDDR5x-9600 / DDR5 | adds native FP8 | Intel 18A | n/s | OpenVINO | [12][13] |
| AMD | XDNA 2 (Ryzen AI 300 / 400) | 2024 / Q1 2026 | 50 / ≤60 TOPS | ≤2× efficiency vs XDNA 1 | LPDDR5X-8000 / ≤8533 | INT8, Block FP16 | TSMC N4X (400) | n/s | n/s | [14][15] |
| Qualcomm | Snapdragon X2 Elite Hexagon | 2025–26 | 80–85 TOPS | n/s | LPDDR5x, 152–228 GB/s | n/s | n/s | n/s | QNN | [16] |
| Qualcomm | Snapdragon 8 Elite Gen 6 Hexagon | 2026 | n/s (+14% vs Gen 5) | +20% perf/W | LPDDR5x/6, ≤24 GB | INT2/4/8/16, FP8, FP16 | 2 nm | n/s | Qualcomm AI Stack | [17] |
| Apple | M5 (16-core ANE + GPU neural accelerators) | Oct 2025 | ANE n/s; GPU AI >4× M4 | n/s | 153 GB/s unified, 32 GB | n/s | 3 nm | n/s | Core ML, Metal 4 | [18] |
| MediaTek | Dimensity 9500 NPU 990 (compute-in-memory) | 2025 | n/s (2× prior gen) | ≤56% lower peak power | LPDDR5X-10667, 10 MB SLC | n/s | TSMC N3P | ">2× faster token generation" | n/s | [19] |

Arrow Lake's NPU is covered in [power and system references](../references/power-and-system.md): 2 tiles × 4 TOPS INT8 at 1 GHz.

## 3. Datacenter LLM inference

| Vendor | Product | Year | Peak | Power | Memory | Precisions | Node | Interconnect | LLM claim | Src |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NVIDIA | GB300 (Blackwell Ultra) | 2025 | rack 720 PF FP8 / 1,440 PF FP4 (≈10/20 PF per GPU, derived) | n/s | ≈278 GB HBM3e, ≈8 TB/s per GPU | FP4–FP64 | n/s | NVLink ≈1.8 TB/s | MLPerf v5.1 debut | [20][21] |
| NVIDIA | Rubin GPU | 2026 | 50 PF NVFP4 | n/s | 288 GB HBM4, 22 TB/s | NVFP4, FP8 | n/s | NVLink 6 3.6 TB/s | ≤5× inference vs Blackwell | [22] |
| NVIDIA (Groq IP) | Groq 3 LPU / LPX rack | Q3 2026 | 1.23 PF FP8 | n/s | ~500 MB SRAM, 150 TB/s | FP8 | Samsung 4 nm | 2.5 TB/s scale-up | ≤35× throughput/MW paired with VR NVL72 (projection) | [23][24] |
| Google | Ironwood TPU | 2025 | 4,614 TF FP8 | 2× perf/W vs Trillium | 192 GB HBM, 7.37 TB/s | FP8 | n/s | ICI 1.2 TB/s; 9,216-chip pods | none | [25] |
| AWS | Trainium3 | Dec 2025 | 2.52 PF MXFP8; 0.67 PF BF16 | ~4× energy efficiency vs Trn2 | 144 GB HBM3E, 4.9 TB/s | MXFP4/8, FP16, BF16 | 3 nm-class | NeuronLink-v4 | none | [26] |
| Cerebras | WSE-3 / CS-4 | 2024 / Aug 2026 | 125 / 250 PF per wafer | n/s | 44 GB on-wafer SRAM | n/s | TSMC 5 nm | RoCE v2 | GPT-OSS-120B >4,400 tok/s per user | [27][28] |
| Tenstorrent | Blackhole p150 | 2025 | 664 TF BlockFP8 | 300 W | 32 GB GDDR6, 512 GB/s; 180 MB SRAM | BlockFP8 | n/s | 4× QSFP-DD 800G | none | [29] |
| d-Matrix | Corsair | 2025 | n/s; 38 TOPS/W | ~275 W | 2 GB SRAM + 256 GB LPDDR5X | block FP, INT8, INT4 | TSMC 6 nm | PCIe 5 x16 | Llama3-70B ~2 ms per output token | [30] |
| FuriosaAI | RNGD | 2024 | 512 INT8 / 1,024 INT4 TOPS; 512 TF FP8 | 180 W | 48 GB HBM3, 1.5 TB/s; 256 MB SRAM | BF16, FP8, INT8, INT4 | TSMC 5 nm | PCIe Gen5 x16 | none | [31] |
| Rebellions | REBEL-Quad | 2025 | 2,048 TF FP8 | ≤600 W | 144 GB HBM3E, 4.8 TB/s | FP8, FP16 | Samsung SF4X | PCIe Gen5, UCIe-A | Llama-3.3-70B 35.5 ms per token (demo) | [32][33] |
| SambaNova | SN50 RDU | n/s | 3,200 TF FP8 | n/s | 432 MB SRAM + 64 GB HBM2E + ≤512 GB DDR5 | BF16, FP8 | TSMC 5 nm | ≤256 RDUs | none | [34] |
| Positron | Asimov | expected 2027 | n/s (512×512 systolic @2 GHz) | 400 W | 864 GB–2.3 TB LPDDR5x, ~3 TB/s | FP16/BF16, FP8, NVFP4, INT4 | n/s | 16 Tb/s | 5× tokens/$ vs Rubin (claim) | [35] |

Left out because no verifiable specs were found:

- **Etched Sohu:** existed only as an FPGA emulation as of 2024 [36].
- **MatX One:** no specs have been published [37].

## Technical differentiators for NLP and LLM inference

1. **Memory bandwidth per TOPS.** Decode is bandwidth-bound: tokens/s ≈ bandwidth ÷ bytes read per token.
2. **Memory capacity and tiering** (SRAM, HBM, LPDDR, DDR, CXL). This sets the largest model and KV cache that fit.
3. **On-chip SRAM size and bandwidth.** This drives per-user latency, but limited capacity forces sharding across chips.
4. **KV-cache handling.** Quantization, paging, offload and compression decide long-context cost.
5. **Low-bit numerics** (INT4/INT2, FP8, OCP MX, NVFP4, block FP). The real test is accuracy retention.
6. **Sparsity and weight compression.** Be wary of "sparse TOPS" headlines, which inflate peak numbers.
7. **Native non-GEMM ops** (softmax, norms, activations, RoPE). Without them, work falls back to a DSP or CPU.
8. **Prefill and decode balance.** Prefill is compute-bound, decode bandwidth-bound; some systems disaggregate the two.
9. **Scale-up and scale-out interconnect.** Tensor and expert parallelism for MoE models depend on it.
10. **Compiler and runtime maturity.** vLLM, SGLang, PyTorch, ONNX and ExecuTorch integration often decides real results.
11. **Measured tokens per joule** at realistic utilisation, rather than peak TOPS/W.
12. **Edge factors:** AXI/PCIe/M.2 integration, functional safety (ASIL-B, AEC-Q100) and security.

## Benchmarks and methodology

- **[MLPerf Inference Datacenter v6.1](https://mlcommons.org/benchmarks/inference-datacenter/) (September 2026).** Tasks: gpt-oss-120b, llama2-70b, llama3.1-8b, deepseek-r1 and a Qwen3 VLM. Scenarios carry TTFT and TPOT limits.
- **[MLPerf Inference Edge](https://mlcommons.org/benchmarks/inference-edge/).** llama3.1-8b (edge category), plus an agentic edge task.
- **[MLPerf Client v2.5](https://mlcommons.org/benchmarks/client/).** Qwen3-8B and Phi-4-mini; measures TTFT, tokens/s and agentic end-to-end time.
- **MLPerf Tiny v1.1.** MCU baseline only; it has no transformer task.
- **Energy:** [MLPerf Power paper](https://arxiv.org/abs/2410.12032).
- **Reference code:** [LoadGen and reference implementations](https://github.com/mlcommons/inference).
- **Normalisation rule.** Compare at a fixed model, input/output lengths, precision, accuracy target, batch size and latency SLO. Report tokens/J and tokens/s per user alongside system throughput.

## Suggested scorecard

Score each criterion 1–5. Weights sum to 100 per segment.

| Criterion | Edge/IP | Client | DC | Why |
| --- | --- | --- | --- | --- |
| LLM performance (decode tok/s/user, TTFT, throughput) | 20 | 20 | 25 | The primary buyer metric |
| Energy efficiency (measured tok/J) | 20 | 20 | 15 | Battery and thermal limits; TCO in the datacenter |
| Memory system (bandwidth per TOPS, capacity, KV support, SRAM) | 20 | 15 | 20 | Sets the decode ceiling and maximum model size |
| Numerics (INT4/FP8/MX, accuracy retention) | 10 | 10 | 10 | Multiplies effective bandwidth |
| Software and model coverage | 15 | 20 | 15 | Time to deploy |
| Integration and scale | 10 | 5 | 10 | Design wins and MoE scaling |
| Cost, area and availability | 5 | 10 | 5 | BOM and roadmap risk |

Multiply each score by an evidence-confidence factor:

| Evidence | Factor |
| --- | --- |
| MLPerf-audited result | 1.0 |
| Vendor figure with full setup disclosed | 0.8 |
| Bare vendor claim | 0.5 |
| Pre-silicon | 0.3 |

## Caveats

- **Ownership changes:**
  - ARC NPX6 is now marketed by MIPS (GF).
  - Groq's technology now ships as the NVIDIA Groq 3 LPU.
  - Kinara Ara-2 is now NXP Ara240.
- **No Ethos newer than U85** was found as of March 2026.
- **Status conflicts:** the Axelera Europa page still says early access.
- **Inconsistent vendor pages:** Cadence and Ceva each give conflicting figures.
- **Derived figures:** the GB300 per-GPU numbers are rack ÷ 72 arithmetic.

## Sources

1. https://hailo.ai/products/ai-accelerators/hailo-10h-ai-accelerator/
2. https://www.arm.com/products/silicon-ip-cpu/ethos/ethos-u85 ; https://newsroom.arm.com/blog/arm-embedded-world-2026
3. https://www.cadence.com/en_US/home/tools/ip/ai-ip-platform/neo-npu.html
4. https://mips.com/processor-solutions/arc-npx6/
5. https://www.ceva-ip.com/product/ceva-neupro-m/
6. https://www.nxp.com/docs/en/fact-sheet/ARA240DNPUFS.pdf
7. https://axelera.ai/ai-accelerators
8. https://sima.ai/wp-content/uploads/2026/06/Modalix-MLSoC-Product-Brief_v1.3.pdf
9. https://newsroom.deepx.ai/insights/deepx-products-explained-simply
10. https://www.coral.ai/static/files/Coral-Accelerator-Module-datasheet.pdf
11. https://www.hc2024.hotchips.org/assets/program/conference/day1/56_HC2024.Intel.AGihon.final.pdf
12. https://www.tomshardware.com/pc-components/cpus/intel-doubles-down-on-gaming-with-panther-lake-claims-76-percent-faster-gaming-performance-new-x-series-chips-deliver-up-to-12-xe3-cores
13. https://www.jonpeddie.com/techwatch/intel-npu5-in-panther-lake/
14. https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5
15. https://www.tomshardware.com/pc-components/cpus/amds-ryzen-ai-400-series-includes-the-first-copilot-desktop-cpu-team-red-refreshes-zen-5-apus-and-strix-halo
16. https://www.qualcomm.com/laptops/products/snapdragon-x2-elite
17. https://www.qualcomm.com/content/dam/qcomm-martech/dm-assets/documents/Snapdragon-8-Elite-Gen-6-Product-Brief.pdf
18. https://www.apple.com/newsroom/2025/10/apple-unleashes-m5-the-next-big-leap-in-ai-performance-for-apple-silicon/
19. https://www.mediatek.com/products/smartphones/mediatek-dimensity-9500
20. https://www.nvidia.com/en-us/data-center/gb300-nvl72/
21. https://blogs.nvidia.com/blog/mlperf-inference-blackwell-ultra
22. https://developer.nvidia.com/blog/inside-the-nvidia-rubin-platform-six-new-chips-one-ai-supercomputer/
23. https://www.nvidia.com/en-us/data-center/lpx/
24. https://www.tomshardware.com/tech-industry/semiconductors/nvidias-20-billion-groq-deal-produces-its-first-chip
25. https://blog.google/innovation-and-ai/infrastructure-and-cloud/google-cloud/ironwood-tpu-age-of-inference/
26. https://www.tomshardware.com/tech-industry/artificial-intelligence/amazon-launches-trainium3-ai-accelerator-competing-directly-against-blackwell-ultra-in-fp8-performance-new-trn3-gen2-ultraserver-takes-vertical-scaling-notes-from-nvidias-playbook
27. https://www.cerebras.ai/press-release/cerebras-announces-third-generation-wafer-scale-engine
28. https://investors.cerebras.ai/news-releases/news-release-details/cerebras-unveils-cs-4-30-times-faster-gpu-based-solutions
29. https://tenstorrent.com/hardware/blackhole
30. https://www.servethehome.com/d-matrix-corsair-in-memory-computing-for-ai-inference-at-hot-chips-2025/
31. https://developer.furiosa.ai/latest/en/overview/rngd.html
32. https://rebellions.ai/wp-content/uploads/2025/08/RebellionsREBEL-Quad_brochure_v1.2.pdf
33. https://www.servethehome.com/rebellions-rebel-quad-ucie-and-144gb-hbm3e-accelerator-at-hot-chips-2025/
34. https://sambanova.ai/products/rdu-ai-chips
35. https://www.theregister.com/2026/02/04/positron_hbm_no_need/
36. https://www.theregister.com/2024/06/26/etched_asic_ai/
37. https://matx.com/research/series_b
