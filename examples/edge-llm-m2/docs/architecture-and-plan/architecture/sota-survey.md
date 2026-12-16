# edge-llm-m2 state-of-the-art architecture survey

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-SOTA-SURVEY | 0.3 | Draft | 2026-12-16 | architecture-researcher |

> Published and shipping NPU and accelerator architectures, and the techniques they use, surveyed before the S4 architecture is chosen. `n/a` means the source does not state the value; it is never a zero. Peak TOPS and TOPS/W are copied only where the source states them.

## 1. Scope and method

- **Question.** Which published architectures and techniques can meet the frozen specification (`EDGELLMM2-PR-SRS`) for a PCIe M.2 module that decodes 1 to 3B-parameter language models at batch 1 (REQ-PERF-003: 8 tokens/s or more on WL-01 [S16]), returns the first token of a 1024-token prompt within 1.5 s (REQ-PERF-004 [S16]), runs YOLO11 detection (REQ-PERF-010, REQ-PERF-011), computes softmax, RMSNorm, RoPE and SiLU in hardware (REQ-NUM-004), uses 4-bit group-wise weights with 8-bit activations (REQ-NUM-002), works from one 64-bit LPDDR4X interface of 34.1 GB/s peak (REQ-MEM-002 [S16]) and fits a 20 mm² production die (REQ-AREA-001 [S16]) plus an 8x2 Sky130 Tiny Tapeout pilot tile (REQ-AREA-002)?
- **As of.** The project's `as_of` is 2026-12-14; every design and value below was published on or before it. Four repository files were retrieved on 2026-12-16 from their default branches; only values that their dated companion pages also state are used (assumption [A1]).
- **Where we looked.** ISCA and FPGA-symposium papers, arXiv preprints (cs.AR), a Hot Chips 2024 disclosure [S14], open-source accelerator repositories (Gemmini, NVDLA, VTA, Coral NPU) and their configuration files.
- **Source pack.** Repository files are pinned in `docs/research/sources/` with `npu-source fetch` (names in `## Sources`). The download of papers from arxiv.org and of the Hot Chips slides from hc2024.hotchips.org was refused by this session's network policy; those sources were read with the web reader and are listed under `## Sources` with their URL and the note "not pinned". The user can save each file and run `npu-source add <file> --url <url>`.

## 2. Reference architectures

| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF-tpu-v1 | Google TPU v1 | Google | 2017 | ASIC | weight-stationary | 256x256 systolic matrix unit, 65,536 8-bit MACs at 700 MHz | 8-bit multiply, 32-bit accumulate | 24 MiB unified buffer and 4 MiB of accumulators | Activation pipeline (ReLU, sigmoid, tanh) and pooling; no softmax or norm | 92 | n/a | 28 nm | [S1] | High |
| REF-gemmini | Gemmini (defaultConfig) | UC Berkeley | 2019 | open-source | output-stationary | 16x16 systolic mesh, 256 INT8 MACs; output- or weight-stationary chosen at run time | INT8 inputs, INT32 accumulator, 20-bit array output | 256 KiB scratchpad and 64 KiB accumulator | ReLU or ReLU6 and power-of-2 scaling on read-out | n/a | n/a | n/a | [S2] [S3] [S4] | High |
| REF-nvdla-small | NVDLA nv_small | NVIDIA | 2018 | open-source | other | MAC atomics C 8 x K 8, 64 INT8 MACs | INT8 feature and weight data | 128 KiB convolution buffer (32 banks of 8 B x 512) | SDP bias and batch-norm, PDP pooling, CDP; SDP lookup table disabled | n/a | n/a | n/a | [S5] [S6] | High |
| REF-vta | VTA (default configuration) | Apache TVM | 2018 | open-source | other | 1x16x16 GEMM intrinsic, 256 INT8 MACs per cycle, fetch-load-compute-store pipeline | INT8 inputs and weights, INT32 accumulator | 32 KiB micro-op, 32 KiB input, 256 KiB weight and 128 KiB accumulator buffers | Tensor ALU for activation, normalisation and pooling operators | n/a | n/a | n/a | [S7] [S8] [S15] | High |
| REF-coral-npu | Coral NPU (VME configuration) | Google | 2025 | open-source | vector | 4-wide RISC-V scalar core, RVV 1.0 vector backend (VLEN 128) and an outer-product matrix engine of 256 MACs per cycle | 4 x 8-bit multiplies into 32-bit accumulators; vector SEW 8, 16 and 32 bits; FP32 and BF16 | 8 KB ITCM and 32 KB DTCM (default configuration) | RVV vector ALUs, MACs, divider and reduction unit for activations and reductions | 0.512 | n/a | n/a | [S9] [S10] [S11] | Medium |
| REF-flightllm | FlightLLM | Tsinghua University, Shanghai Jiao Tong University, Infinigence-AI | 2024 | FPGA | other | Matrix processing engine of configurable sparse DSP chains on 6,144 DSP48 slices, two INT8 MACs packed per DSP, 225 MHz | Mixed 3-, 4- and 5-bit weights (3.5-bit average) dequantised to INT8; INT8 activations; FP16 softmax and layer norm | Activations kept on chip for decode in 792 URAM and 1,252 BRAM36 blocks of an Alveo U280 | Special function unit for softmax, layer norm, SiLU and element-wise operations | n/a | n/a | n/a | [S12] | Medium |
| REF-hsa-edge-llm | Hybrid systolic array for edge LLM inference | Chen, Mun, Meng, Abdelfattah and Seo | 2025 | research | output-stationary | 256 PEs (16x16) in 4 clusters at 500 MHz; output-stationary GEMM in prefill, independent per-cluster GEMV in decode | MXINT4 weights in decode, INT8 weights in prefill, 8-bit activations | 4 x 16 kB weight SRAM and 66 kB activation SRAM | RMSNorm folded into the next layer's scaling; RoPE unit with online sin and cos; post-processing unit for activation and quantisation | 0.256 | 2.37 | TSMC 28 nm | [S13] | Medium |
| REF-intel-npu4 | Intel NPU 4 (Lunar Lake) | Intel | 2024 | ASIC | other | 6 neural compute engines with MAC arrays and SHAVE DSPs | n/a | n/a | SHAVE DSPs for LLM and transformer operations; native activation-function and data-conversion support | 48 | n/a | n/a | [S14] | Medium |

Notes on the rows:

- REF-tpu-v1: the paper describes weights loaded from the top while data flows in from the left, and the TPU storing the weight tile while streaming the other input (pages 4 and 14 of [S1]); "weight-stationary" is the survey's name for that dataflow. The measured weight-memory bandwidth is 34 GB/s and the roofline ridge is about 1350 operations per byte; four of its six applications are memory-bound [S1].
- REF-gemmini: the dataflow column records the default (both dataflows built, chosen at run time [S3]); output-stationary is listed because the Design-point vocabulary takes one value.
- REF-coral-npu: the peak is the blog's "512 GOPS range" class [S11], hence Medium; the matrix core was "still under development" at announcement [S11]. A high-memory configuration raises both tightly coupled memories to 1 MB [S9]; the row keeps the default configuration.
- REF-flightllm: the FPGA reaches a measured 65.9 % of its 460 GB/s HBM bandwidth on decode, and 92.5 tokens/s on LLaMA2-7B on the simulated VHK158 [S12].
- REF-hsa-edge-llm: area 0.636 mm², power 0.108 W, decode energy 24.06 mJ/token on RetNet 1.3B with DDR5 at 51.2 GB/s [S13]; a conventional systolic array is estimated at 11.8 against 37.6 tokens/s for the hybrid array on long-output work [S13].

## 3. Techniques

| ID | Technique | Category | Benefit | Cost | Evidence | Refs |
| --- | --- | --- | --- | --- | --- | --- |
| TECH-01 | Weight-stationary systolic GEMM | dataflow | High weight reuse on large GEMMs such as prefill; simple PEs | Low utilisation on batch-1 matrix-vector work, where every weight is used once per token | [S1] | REF-tpu-v1, REF-gemmini |
| TECH-02 | Run-time-selectable output- or weight-stationary dataflow | dataflow | One array serves several GEMM shapes | Extra muxing and a transposer in the array path | [S3] | REF-gemmini |
| TECH-03 | Hybrid array: clusters run GEMM together in prefill and independent GEMV in decode | dataflow | Keeps the PEs busy at batch 1, where decode has no weight reuse | A weight SRAM and control per cluster | [S13] | REF-hsa-edge-llm |
| TECH-04 | Block-scaled low-bit weights dequantised in the datapath (MXINT4 shift scales; 2- to 4-bit to INT8 dequantisation unit) | numerics | Fewer DRAM bytes per token, so a higher decode bound for the same bandwidth | Scale storage and dequantisation logic per lane | [S12] [S13] | REF-hsa-edge-llm, REF-flightllm |
| TECH-05 | Fixed-function post-processing engines (bias, batch-norm, pooling, activation) | non-gemm | High throughput at small area on a known operator set | No new operator after tapeout; softmax absent in both references | [S1] [S5] | REF-tpu-v1, REF-nvdla-small |
| TECH-06 | Dedicated transformer units: RMSNorm folded into the next layer's scale, RoPE with online sin and cos | non-gemm | No host round trip; the RoPE unit takes about 4 % of the accelerator area | Design effort per operator | [S13] | REF-hsa-edge-llm |
| TECH-07 | Special function unit for softmax, layer norm and SiLU | non-gemm | Covers the transformer's nonlinear operators in one unit | FP16 datapath area beside an integer array | [S12] | REF-flightllm |
| TECH-08 | Programmable vector unit (RISC-V RVV or DSP) beside the matrix engine | non-gemm | New operators run without a respin | Lower throughput per mm² than fixed-function units | [S9] [S14] | REF-coral-npu, REF-intel-npu4 |
| TECH-09 | Decoupled access-execute pipeline (fetch, load, compute, store) | scheduling | Hides DMA latency behind compute | The compiler places dependency tokens | [S8] | REF-vta |
| TECH-10 | Always-on-chip decode: activations stay on chip, only weights and the KV cache come from DRAM | memory | DRAM traffic per token close to the weight bytes | On-chip buffer capacity for one layer's activations | [S12] | REF-flightllm |
| TECH-11 | Explicitly managed banked scratchpad and accumulator SRAM fed by a DMA | memory | Predictable bandwidth, no cache misses | The compiler manages every transfer | [S3] [S7] | REF-gemmini, REF-vta |

## 4. Gap to the specification

| Requirement | Closest reference | What the reference shows | Gap |
| --- | --- | --- | --- |
| REQ-PERF-003 decode 8 tokens/s on WL-01 | REF-flightllm | Decode is bandwidth-bound; it sustains 65.9 % of peak DRAM bandwidth [S12] | No reference runs a 3B model from 64-bit LPDDR4X; decode must be proven by the performance model with a stated DRAM efficiency (risk RISK-016) |
| REQ-PERF-001, REQ-PERF-002 peak 10.24 TOPS INT8 and 20.48 TOPS W4A8 | REF-intel-npu4, REF-tpu-v1 | 48 and 92 TOPS on shipping ASICs [S14] [S1]; 0.256 TOPS on the edge-LLM research array [S13] | Within the range of shipping arrays; a few thousand MACs at 1 GHz, sized by the model |
| REQ-NUM-002 4-bit group-wise weights, group 32 | REF-hsa-edge-llm | MXINT4 weights with shift scales in decode [S13] | Group-wise scales of the SRS format need their own golden function and datapath (TECH-04) |
| REQ-NUM-004 softmax, RMSNorm, RoPE and SiLU in hardware | REF-hsa-edge-llm, REF-flightllm | RMSNorm and RoPE units [S13]; softmax, layer norm and SiLU in a special function unit [S12] | No single reference has all four in fixed-function hardware: combining TECH-06 and TECH-07 is a differentiator |
| REQ-AREA-002 pilot in an 8x2 Sky130 tile | REF-hsa-edge-llm | 0.636 mm² in 28 nm for 256 PEs [S13] | No reference fits a 0.31 mm² Sky130 outline; the pilot keeps only a slice of 8 MACs (ADR-0004) |
| REQ-MEM-004 4 MiB on-chip SRAM | REF-tpu-v1, REF-gemmini | 24 MiB unified buffer [S1]; 256 KiB scratchpad [S2] | Inside the surveyed range; sized from the workloads |
| REQ-PWR-002 3 W typical module power on WL-01 | REF-hsa-edge-llm | 0.108 W for the 28 nm array [S13] | References report core power only; module power needs the DRAM and PCIe terms of the performance model |

## 5. Findings for the candidates

- Build one candidate on a weight-stationary systolic array with fixed-function post-processing (REF-tpu-v1, REF-gemmini, REF-nvdla-small; TECH-01, TECH-05, TECH-11). It is the proven base for prefill and vision, but the TPU evidence shows that more MACs do not help memory-bound phases [S1].
- Build one candidate on a hybrid GEMM/GEMV array with block-scaled 4-bit weights dequantised in the datapath and dedicated transformer units (REF-hsa-edge-llm, REF-flightllm; TECH-03, TECH-04, TECH-06, TECH-07, TECH-10): it is the only surveyed approach designed for batch-1 decode.
- Build one candidate on a programmable vector-matrix cluster (REF-coral-npu, REF-intel-npu4, REF-vta; TECH-08, TECH-09): it covers new operators and model families without a respin, at lower throughput per area.
- Rule out fixed-function post-processing without softmax as the only non-GEMM support (NVDLA nv_small disables its lookup table [S5] and TPU v1 has no softmax [S1]): it would send softmax to the host and break REQ-NUM-004.
- Size bandwidth, not MACs, for decode: every candidate shares the 34.1 GB/s interface of REQ-MEM-002, so decode throughput differs between candidates only through DRAM efficiency and bytes per token.

## Competitor coverage

Every product of the S2 Competitor table [S17] is accounted for here. None of the seven is a REF row: neither the S2 sources nor the sources read for this survey describe its compute array, dataflow or on-chip memory, so each is a gap for the candidates and a reference for the targets (benchmarks [S18], scorecard). What S2 recorded about each architecture:

- COMP-hailo-10h (Hailo-10H): LLM-capable, with external LPDDR4/4X of 4 or 8 GB on the module and INT4 and INT8 support; process node and memory bus width are not stated [S17]. Decode results are BM-01 to BM-07 [S18]. Gap: no source read in S2 or S4 discloses its compute organisation.
- COMP-hailo-8 (Hailo-8): vision only, on-die memory and no external DRAM [S17]. Gap: compute organisation not disclosed in the sources read; an on-chip-weights design is also the opposite of the DRAM-streaming decode that REQ-MEM-002 fixes.
- COMP-axelera-ai-metis (Metis): 12 nm according to a third-party article, LPDDR4X of 1 GB (M.2) or up to 16 GB (M.2 Max), peak quoted without a precision [S17]; detection results BM-13 and BM-14 [S18]. Gap: the datasheet read in S2 gives module figures only, and no architecture disclosure was read in S4.
- COMP-deepx-dx-m1 (DX-M1): INT8, LPDDR5 of 4 GB and NAND on the module [S17]; detection results BM-11 and BM-12 [S18]. Gap: the brochure and distributor pages describe the module, not the NPU.
- COMP-nxp-ara240 (Ara240, formerly Kinara Ara-2): LPDDR4 up to 16 GB; precision, process and the meaning of its "eTOPS" are not stated [S17]; vendor decode claims BM-08 and BM-09 [S18]. Gap: the fact sheet discloses no compute or memory organisation.
- COMP-edgecortix-sakura-ii (SAKURA-II): INT8 and BF16 with LPDDR4 of 16 GB at up to 68 GB/s [S17], the memory system closest to this design's interface (REQ-MEM-002). Gap: the product page read in S2 does not describe the compute fabric.
- COMP-memryx-mx3 (MX3): four chips on one module without DRAM, holding up to 42 million 8-bit parameters on chip [S17], read from a press report only. Gap: no architecture source was read; an on-chip-weights design cannot hold the WL-01 model, so it is outside the candidate space for decode.

## Sources

- [S1] N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017, arXiv 1704.04760, https://arxiv.org/pdf/1704.04760, pages 2 to 7, 13 and 14 (Table 2: 92 TOPS, 700 MHz, 28 nm, 34 GB/s; section 2: 24 MiB unified buffer, 4 MiB accumulators). Not pinned: arxiv.org download refused by the session's network policy; read 2026-12-16.
- [S2] UC Berkeley, Gemmini `Configs.scala` (defaultConfig: SInt(8) inputs, SInt(32) accumulator, 16x16 mesh, Dataflow.BOTH, 256 KiB scratchpad, 64 KiB accumulator), source pack `gemmini-configs`, page 1, lines 24 to 47, https://raw.githubusercontent.com/ucb-bar/gemmini/master/src/main/scala/gemmini/Configs.scala, retrieved 2026-12-16.
- [S3] UC Berkeley, Gemmini README, architecture section (both dataflows selectable at run time; explicitly managed scratchpad and accumulator; DMA; ReLU and power-of-2 scaling), source pack `gemmini-readme`, page 1, lines 176 to 252, https://raw.githubusercontent.com/ucb-bar/gemmini/master/README.md, retrieved 2026-12-16.
- [S4] H. Genc et al., "Gemmini: enabling systematic deep-learning architecture evaluation via full-stack integration", arXiv 1911.09925 (November 2019; DAC 2021), https://arxiv.org/abs/1911.09925. Not pinned (arxiv.org refused); cited for the year only.
- [S5] NVIDIA, NVDLA `spec/defs/nv_small.spec` (MAC_ATOMIC_C_SIZE_8, MAC_ATOMIC_K_SIZE_8, CBUF 32 banks x 8 B x 512, INT8 data, SDP_LUT_DISABLE, PDP and CDP enabled), source pack `nvdla-nv-small-spec`, page 1, https://raw.githubusercontent.com/nvdla/hw/master/spec/defs/nv_small.spec, retrieved 2026-12-16.
- [S6] NVDLA updates page, entry of 2018-04-19 "First release of NVDLA V2 – the configurable NVDLA" (nv_small), https://nvdla.org/updates.html, read 2026-12-16. Not pinned.
- [S7] Apache TVM VTA `config/vta_config.json` (LOG_BATCH 0, LOG_BLOCK 4, 8-bit inputs and weights, 32-bit accumulator, micro-op and input buffers 2^15 bytes, weight buffer 2^18 bytes, accumulator buffer 2^17 bytes), source pack `vta-config`, page 1, https://raw.githubusercontent.com/apache/tvm-vta/main/config/vta_config.json, retrieved 2026-12-16.
- [S8] Apache TVM, VTA hardware guide (fetch, load, compute and store modules; tensor ALU for activation, normalisation and pooling), https://tvm.apache.org/docs/topic/vta/dev/hardware.html, read 2026-12-16. Not pinned.
- [S9] Google, Coral NPU repository `doc/overview.md` (4-wide RV32 core, RVV 1.0 backend with VLEN 128, experimental matrix PE array for INT8, FP32 and BF16, 8 KB ITCM and 32 KB DTCM default, up to 1 MB), source pack `coralnpu-overview`, page 1, lines 39 to 89, https://raw.githubusercontent.com/google-coral/coralnpu/main/doc/overview.md, retrieved 2026-12-16.
- [S10] Google, Coral NPU matrix engine guide (outer-product engine of 256 MACs per cycle; VDOT with 4 x 8-bit multiplies into 32-bit accumulators), last updated 2026-09-29, https://developers.google.com/coral/guides/hardware/arch_ml, read 2026-12-16. Not pinned.
- [S11] Google Developers Blog, "Introducing Coral NPU: a full-stack platform for edge AI", 2025-10-15 ("the 512 giga operations per second (GOPS) range"; "a few milliwatts"; matrix core still under development), https://developers.googleblog.com/en/introducing-coral-npu-a-full-stack-platform-for-edge-ai/, read 2026-12-16. Not pinned.
- [S12] S. Zeng et al., "FlightLLM: efficient large language model inference with a complete mapping flow on FPGAs", FPGA 2024, arXiv 2401.03868, https://arxiv.org/abs/2401.03868 (sections 4 to 6: 6,144 DSPs, two INT8 MACs per DSP48, 225 MHz, 3.5-bit average weights, special function unit, 65.9 % HBM bandwidth utilisation, 92.5 tokens/s on VHK158). Not pinned (arxiv.org refused); read 2026-12-16.
- [S13] C.-T. Chen, H. Mun, J. Meng, M. S. Abdelfattah and J. Seo, "Hybrid systolic array accelerator with optimized dataflow for edge large language model inference", arXiv 2507.09010v1, 2025-07-11, https://arxiv.org/abs/2507.09010 (section IV and Table II: 256 PEs, 500 MHz, TSMC 28 nm, 0.636 mm², 0.108 W, 0.256 TOPS, 2.37 TOPS/W, DDR5 51.2 GB/s). Not pinned (arxiv.org refused); read 2026-12-16.
- [S14] Intel, "Lunar Lake" Hot Chips 2024 presentation, NPU 4 slides (6 neural compute engines, 48 TOPS, enhanced SHAVE DSPs for LLM and transformer operations) and appendix slide 37, https://www.hc2024.hotchips.org/assets/program/conference/day1/56_HC2024.Intel.AGihon.final.pdf. Not pinned: hc2024.hotchips.org download refused by the session's network policy; read 2026-12-16.
- [S15] T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization" (VTA), arXiv 1807.04188 (July 2018), https://arxiv.org/abs/1807.04188. Not pinned; cited for the year only.
- [S16] Project file `docs/product-research/requirements/srs.md`, document EDGELLMM2-PR-SRS (frozen at G2): REQ-PERF-001 to REQ-PERF-004, REQ-MEM-002, REQ-AREA-001 and their targets.

- [S17] Project file `docs/product-research/competition/competitors.md`, document EDGELLMM2-PR-COMPETITORS (frozen at G2): the Competitor table and its "Gaps and conflicts" section.
- [S18] Project file `docs/product-research/competition/benchmarks.md`, document EDGELLMM2-PR-BENCHMARKS (frozen at G2): rows BM-01 to BM-14.

## Assumptions

- [A1] Repository files on a default branch change over time; the values used from [S2], [S3] and [S9] are the long-standing configuration and architecture text, matching the evaluation records dated before `as_of`. The MX-format extension now described at the top of the Gemmini README is undated and is not used as evidence.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | architecture-researcher | First survey for S4: eight reference architectures, eleven techniques, gap to the specification, findings for the candidates |
| 0.2 | 2026-12-16 | architecture-researcher | REF-vta adds the 32 KiB micro-op buffer; REF-coral-npu keeps the default memory configuration only (after the Phase 2 eval's survey check) |
| 0.3 | 2026-12-16 | architecture-researcher | Competitor coverage: each of the seven S2 competitors named as a gap with what the frozen S2 documents record ([S17], [S18]) |
