# CN-4K state-of-the-art architecture survey

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-SOTA-SURVEY | 0.2 | Draft | 2026-12-16 | architecture-researcher |

**Product:** CN-4K, the MVP configuration of a licensable client NPU IP core, with a 4x2 [S13] Tiny Tapeout Sky130 pilot tile.
**Inputs:** CLIENTNPUIP-PR-SRS, CLIENTNPUIP-PR-TARGET-SPEC-SHEET, CLIENTNPUIP-PR-MRD, CLIENTNPUIP-PR-COMPETITORS (frozen at G2), the source pack `docs/research/sources/`.

## 1. Scope and method

- Question: which published and shipping NPU architectures and techniques can carry the frozen CN-4K specification: 4096 INT8 MACs per cycle at 1.25 GHz or faster on a 5 nm-class node (REQ-PERF-001, REQ-CLK-001), batch-1 small-LLM decode limited by system memory (REQ-PERF-003, REQ-MEM-003), INT4 weights with 8- and 16-bit activations (REQ-NUM-002, REQ-NUM-003), softmax, RMSNorm, GELU and SiLU without host fallback (REQ-NUM-008, REQ-NUM-009), two isolated contexts (REQ-SEC-001), power states down to Retention (REQ-PWR-005), 1.5 mm² with 2 MiB of SRAM (REQ-AREA-001, REQ-MEM-001), and a 16-MAC slice that fits a 4x2 Tiny Tapeout tile (REQ-PERF-012, REQ-AREA-002) [S13].
- Where we looked: architecture papers on arXiv (ISCA, DAC, JETCAS), Hot Chips 2024 [S10], ISSCC 2021 coverage [S12], open-source accelerator repositories (Gemmini, NVDLA, VTA, Coral NPU) and client-NPU deep dives, all dated on or before the project's as-of date of 2026-12-14 [S13].
- Open-source designs are pinned in the source pack with `npu-source add` from a sparse git checkout at a named commit dated on or before 2026-12-14 (pack names in `## Sources`). Papers and web pages on arxiv.org and press sites could not be pinned: the session's network proxy refused `npu-source fetch` for arxiv.org, so they are cited by URL and read through the web, and a user can pin them later with `npu-source add`.
- Peak TOPS and TOPS/W are copied only where the source states them; a peak derived from MACs and a clock stays in prose with an assumption tag [A1]. `n/a` means the source read does not state the value.

## 2. Reference architectures

| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF-tpu-v1 | Google TPU v1 | Google | 2017 | ASIC | weight-stationary | 65,536 8-bit MAC matrix multiply unit | 8-bit MACs | 28 MiB software-managed on-chip memory | not stated in the abstract read | 92 | n/a | n/a | [S6] | High |
| REF-gemmini | Gemmini (default configuration) | UC Berkeley | 2019 | open-source | output-stationary | 16x16 mesh, 256 INT8 MACs; weight- or output-stationary chosen at run time (Dataflow.BOTH) | SInt8 inputs, SInt32 accumulator | 256 KiB scratchpad and 64 KiB accumulator | ReLU and ReLU6, power-of-two scaling and transposition on read-out; max-pooling in the DMA writer | n/a | n/a | n/a | [S1], [S2] | High |
| REF-mxgemmini | MxGemmini (Gemmini with OCP MX formats) | UC Berkeley | 2026 | open-source | weight-stationary | 16x16 mesh; 4 MACs per PE per cycle at MXFP4, 2 at mixed FP4/FP8, 1 at MXFP8 | MXFP4, MXFP6, MXFP8 with 32-element blocks | scratchpad and accumulator as in Gemmini | BF16 vector unit for softmax and SwiGLU; on-chip requantizer | n/a | n/a | n/a | [S2] | Medium |
| REF-nvdla-small | NVDLA (nv_small) | NVIDIA | 2018 | open-source | other | 8x8 MAC atomics (C 8, K 8), 64 INT8 MACs | INT8 features and weights | 128 KB convolution buffer (32 banks of 8 bytes by 512 entries) | SDP bias and batch-norm (LUT disabled), PDP pooling, CDP normalisation | n/a | n/a | n/a | [S3] | High |
| REF-vta | VTA (default configuration) | Apache TVM | 2018 | FPGA | other | 16x16 GEMM block at batch 1, 256 INT8 MACs | INT8 inputs and weights, INT32 accumulator | 32 KiB input, 256 KiB weight, 128 KiB accumulator and 32 KiB micro-op buffers | tensor ALU through the micro-op ISA | n/a | n/a | edge-class FPGA | [S4], [S8] | High |
| REF-eyeriss-v2 | Eyeriss v2 | MIT | 2019 | research | row-stationary | flexible PE array with a hierarchical mesh network | n/a | n/a | none documented | n/a | n/a | 65 nm | [S7] | Medium |
| REF-coral-npu | Coral NPU (VmeCoreMini) | Google | 2025 | open-source | vector | 4-wide RISC-V scalar core, RVV 1.0 backend with VLEN 128 and 2 vector MAC units, experimental matrix PE array | INT8, FP32, BF16 | 8 KB ITCM and 32 KB DTCM by default, up to 1 MB each | RVV 1.0 vector unit and FP32 FPU | n/a | n/a | n/a | [S5] | High |
| REF-intel-npu4 | Intel NPU 4 (Lunar Lake) | Intel | 2024 | ASIC | other | 6 neural compute engines; 2,048 INT8 or 1,024 FP16 MACs per cycle per engine | INT8, FP16 | scratchpad RAM scaled with the engine count (size not stated) | SHAVE DSPs plus native activation functions and data conversion in the MAC array | 48 | n/a | n/a | [S9], [S10] | Medium |
| REF-amd-xdna2 | AMD XDNA 2 | AMD | 2024 | ASIC | other | spatial dataflow 2D array of 32 compute tiles | INT8, Block FP16 | SRAM buffers placed throughout the array (size not stated) | none documented | 50 | n/a | n/a | [S11] | Medium |
| REF-samsung-5nm-npu | Samsung 6K-MAC feature-map-sparsity-aware NPU (ISSCC 2021, paper 9.5) | Samsung | 2021 | ASIC | other | about 6,000 MACs | 8-bit | n/a | none documented | n/a | 13.6 | 5 nm | [S12] | Medium |

Ten references, five dataflow classes (weight-stationary, output-stationary, row-stationary, vector, other). The three non-GEMM approaches the SRS cares about are all represented: fixed-function engines (REF-nvdla-small, REF-gemmini read-out units), a programmable vector unit (REF-coral-npu, REF-intel-npu4, REF-mxgemmini) and none documented (REF-amd-xdna2, REF-samsung-5nm-npu, REF-eyeriss-v2).

## 3. Techniques

| ID | Technique | Category | Benefit | Cost | Evidence | Refs |
| --- | --- | --- | --- | --- | --- | --- |
| TECH-01 | Weight-stationary systolic GEMM array | dataflow | High weight reuse on large GEMMs (prefill, CNN layers); simple, dense PEs that compose from small tiles | Low utilisation on batch-1 matrix-vector work (decode) | [S6], [S1] | REF-tpu-v1, REF-gemmini, REF-mxgemmini |
| TECH-02 | Run-time selectable weight- or output-stationary dataflow | dataflow | One array serves square and skinny GEMM shapes | Extra muxing and a transposer per array | [S1], [S2] | REF-gemmini |
| TECH-03 | Row-stationary dataflow with a hierarchical mesh network | dataflow | Minimises data movement for convolutions and compact networks | Complex PE control and mapping; little benefit on transformer GEMMs | [S7] | REF-eyeriss-v2 |
| TECH-04 | Fixed-function post-processing engines (bias, normalisation, pooling, activation) | non-gemm | High throughput and low energy on known operators, no host round trip | No new operator types after tape-out | [S3], [S2] | REF-nvdla-small, REF-gemmini |
| TECH-05 | Programmable vector unit beside the matrix engine | non-gemm | Softmax, norms, activations and new operators run on the NPU | Lower throughput and more area per operation than fixed-function engines | [S5], [S9] | REF-coral-npu, REF-intel-npu4, REF-mxgemmini |
| TECH-06 | Decoupled access-execute with a task ISA and descriptor-driven loads and stores | scheduling | Hides DMA latency behind compute; the host only queues tasks | The compiler places the dependency tokens | [S8], [S4] | REF-vta |
| TECH-07 | Spatial array of compute tiles with per-column power gating and isolated streams | power | Power scales with the work; up to 8 isolated concurrent streams | Run-time programmable interconnect; more control area | [S11] | REF-amd-xdna2 |
| TECH-08 | Several engines sharing a scaled scratchpad and a DMA | interconnect | Throughput scales by replicating engines; one software model | Shared-memory bandwidth and arbitration grow with the engine count | [S9], [S10] | REF-intel-npu4 |
| TECH-09 | Feature-map zero skipping | sparsity | Fewer effective MACs and less energy on post-ReLU activations | Little gain on transformer activations, which are rarely zero; skip logic per PE | [S12] | REF-samsung-5nm-npu |
| TECH-10 | Precision-scaled MAC rate (more products per PE at narrower formats) | numerics | Doubles or quadruples throughput at 4-bit operands in the same PE | Wider PE datapath and per-format verification | [S2] | REF-mxgemmini |
| TECH-11 | Block floating-point formats for FP16-class accuracy at INT8-like cost | numerics | FP16 accuracy without retraining at near-INT8 cost | Shared-exponent logic; format support in the compiler | [S11], [S2] | REF-amd-xdna2, REF-mxgemmini |
| TECH-12 | Large software-managed on-chip buffer with weights streamed from DRAM | memory | Activations stay on chip; DMA streams weights layer by layer | Decode stays bound by DRAM bandwidth once weights exceed the buffer | [S6], [S1] | REF-tpu-v1, REF-gemmini |
| TECH-13 | Requantisation of accumulators on read-out | numerics | INT32 sums leave the array as INT8 without a host pass | One multiplier and shifter per output lane | [S1], [S3] | REF-gemmini, REF-nvdla-small |

## 4. Gap to the specification

| Requirement | Closest reference | What the reference shows | Gap |
| --- | --- | --- | --- |
| REQ-PERF-001 4096 INT8 MACs per cycle, at least 10.24 TOPS | REF-intel-npu4 | 2,048 INT8 MACs per engine and 48 TOPS from six engines [S9][S10]; a single CN-4K core equals two such engines | None in compute density; the clock must be proven on the reference node (RISK-015) |
| REQ-PERF-003 12 tokens/s decode on WL-01 | none | No surveyed reference reports batch-1 language-model decode | Decode must be proven by the performance model (CLIENTNPUIP-AP-PERFORMANCE-MODEL); it is bound by DRAM bandwidth, not by the array |
| REQ-NUM-003 INT4 weights with 16-bit activations | REF-mxgemmini | Precision-scaled MAC rates at 4-bit operands [S2]; no reference documents INT4-by-INT16 products | A W4A16 path in the PE is a differentiator to design and verify, not a copy |
| REQ-NUM-008, REQ-NUM-009 softmax, RMSNorm, GELU, SiLU in hardware | REF-coral-npu, REF-mxgemmini | A programmable vector unit (RVV [S5]) or a BF16 vector unit for softmax and SwiGLU [S2]; NVDLA's fixed engines cover only bias, batch-norm, pooling and LRN [S3] | No reference documents a fixed-point softmax and RMSNorm engine; it is the pilot's differentiator (ADR-0001) |
| REQ-SEC-001 two isolated contexts | REF-amd-xdna2 | Up to eight concurrent isolated streams [S11] | Two contexts with separate memory windows is within the state of the art |
| REQ-PWR-004, REQ-PWR-005 Retention and Off states | REF-amd-xdna2 | Per-column power gating [S11] | Retention of 64 KiB with everything else gated needs its own power intent (S5) |
| REQ-AREA-001 1.5 mm² with 2 MiB SRAM on 5 nm | REF-samsung-5nm-npu | A shipping 5 nm NPU with about 6,000 MACs at 13.6 TOPS/W [S12]; area not stated | Area stays a model estimate until reference synthesis (RISK-015) |
| REQ-PERF-012, REQ-AREA-002 16-MAC pilot slice in a 4x2 tile | REF-nvdla-small | 64 INT8 MACs with a 128 KB buffer is the smallest surveyed engine [S3] | Only a 4x4 slice without a buffer fits the tile (ADR-0001) |

## 5. Findings for the candidates

- Every surveyed matrix engine is a systolic array or a MAC array of 64 to 65,536 INT8 MACs; a weight-stationary array composed of small tiles (TECH-01) is the proven base, and the 64x64 core array decomposes into 4x4 tiles, which is exactly the pilot slice of REQ-PERF-012 [S13].
- Non-GEMM support splits three ways: fixed-function engines (TECH-04), a programmable vector unit (TECH-05), or nothing documented. Candidates should cover at least the first two; the SRS asks for fixed-point softmax and RMSNorm (REQ-NUM-008) and GELU and SiLU without host fallback (REQ-NUM-009), so a candidate with neither is ruled out.
- Client NPUs scale by replicating engines around a shared scratchpad (TECH-08, REF-intel-npu4) or by a spatial tile array with fine-grained power gating (TECH-07, REF-amd-xdna2); one candidate should test that organisation for REQ-SEC-001 and REQ-PWR-005.
- A programmable RISC-V vector machine (REF-coral-npu) gives the widest operator coverage; a candidate built on it tests whether flexibility can reach the 1.25 GHz, 4096-MAC peak of REQ-PERF-001.
- Sparsity skipping (TECH-09) helps CNNs after ReLU but not transformer activations; it is ruled out for the MVP. Decode throughput comes from bytes per token (4-bit weights, REQ-NUM-002) and DRAM bandwidth (REQ-MEM-003), not from MACs.

## Competitor coverage

Every product of the S2 Competitor table [S14] is accounted for here. Four map to surveyed REF rows; for the other eleven the S2 sources give peaks, formats and at most buffer sizes, not the compute organisation or dataflow, so they are gaps that set targets (scorecard and benchmarks) rather than candidates.

- COMP-intel-npu-4 (Intel NPU 4): surveyed as REF-intel-npu4; S2 adds that its scratchpad size is not published and that it shares the on-package LPDDR5X [S14].
- COMP-intel-npu-5 (Intel NPU 5): the successor of REF-intel-npu4, the nearest disclosed design; S2 records FP8 support, a 4.5 MB scratchpad and a 256 KB L2 [S14], but not how its engines changed.
- COMP-amd-xdna-2 and COMP-amd-xdna-2-400 (XDNA 2 in Ryzen AI 300 and 400): surveyed as REF-amd-xdna2, the spatial tile array of TECH-07 with Block FP16 (TECH-11); S2 adds on-chip SRAM 1.6 times XDNA 1 without a size, and a higher peak on the 400 series [S14].
- COMP-qualcomm-snapdragon-x2-elite and COMP-qualcomm-snapdragon-x-elite (Hexagon NPU): INT8 on the X2 Elite, sharing a 128-bit LPDDR5X [S14]. Gap: the Hexagon NPU's organisation is not described in the sources read.
- COMP-apple-m5-neural-engine (M5 Neural Engine): 16 cores sharing the unified memory [S14]. Gap: core organisation, formats and peak are not disclosed.
- COMP-cix-p1-npu (CIX P1): an NPU of undisclosed origin supporting INT4 to TF32 [S14]. Gap: no organisation disclosed.
- COMP-arm-ethos-u85 (Ethos-U85): 2,048 MACs, INT8 weights with INT8 or INT16 activations, 2:4 weight sparsity and 29 to 267 KB of internal SRAM [S14]. Gap: an edge IP whose dataflow is not described in the S2 sources; its sparsity is weight sparsity, not the feature-map skipping of TECH-09.
- COMP-cadence-neo-npu (Neo NPU): 32K MACs in the configuration S2 lists, INT4 to BF16 options and a local buffer of 16 kB to 32 MB [S14]. Gap: array organisation not described.
- COMP-mips-arc-npx6 (ARC NPX6): 96K MACs in one engine, an L1 per core and a shared L2 [S14], comparable to the replicated engines of TECH-08. Gap: core-internal dataflow not described in the S2 sources.
- COMP-ceva-neupro-m (NeuPro-M): peak only, precision not stated [S14]. Gap: no organisation disclosed.
- COMP-verisilicon-mobile-npu (VeriSilicon Mobile NPU): mixed precision, not itemised [S14]. Gap: no organisation disclosed.
- COMP-quadric-chimera-qc-perform (Chimera QC Perform): a general-purpose NPU with a tightly coupled L2 of user-selected size and optional 4-bit weights [S14]. Gap: the array of processing elements is not described in the S2 sources.
- COMP-expedera-origin-e6 (Origin E6): 18K MACs, INT8, a 7 nm test chip [S14]. Gap: no organisation disclosed.

## Sources

- [S1] UC Berkeley, Gemmini, `src/main/scala/gemmini/Configs.scala` at commit 27e74cd (2026-12-09), https://github.com/ucb-bar/gemmini/blob/27e74cd9b676e24a904fd876fd841a81a9c9f429/src/main/scala/gemmini/Configs.scala, source pack `gemmini-configs`, lines 23-46 (default configuration: 16x16 mesh, Dataflow.BOTH, SInt8 input, SInt32 accumulator, 256 KiB scratchpad, 64 KiB accumulator), accessed 2026-12-16.
- [S2] UC Berkeley, Gemmini and MxGemmini, `README.md` at commit 27e74cd (2026-12-09), https://github.com/ucb-bar/gemmini/blob/27e74cd9b676e24a904fd876fd841a81a9c9f429/README.md, source pack `gemmini-readme`, lines 8-24 (MX formats, MACs per PE per cycle, BF16 vector unit for softmax and SwiGLU) and lines 183-241 (ReLU, scaling, transposer, max-pooling), accessed 2026-12-16.
- [S3] NVIDIA, NVDLA hw, `spec/defs/nv_small.spec` on branch nv_small at commit 771f20c (2018-06-21), https://github.com/nvdla/hw/blob/771f20cc9e69759d7277978eb41e8d47f1547374/spec/defs/nv_small.spec, source pack `nvdla-nv-small-spec` (MAC_ATOMIC_C_SIZE_8, MAC_ATOMIC_K_SIZE_8, CBUF_BANK_NUMBER_32, CBUF_BANK_WIDTH_8, CBUF_BANK_DEPTH_512, SDP_LUT_DISABLE, PDP_ENABLE, CDP_ENABLE, PRIMARY_MEMIF_WIDTH_64), accessed 2026-12-16.
- [S4] Apache TVM, VTA, `config/vta_config.json` at commit d4a15f6 (2022-01-27), https://github.com/apache/tvm-vta/blob/d4a15f627d5cc9762a82270d1be60a136e6af9c2/config/vta_config.json, source pack `vta-config` (LOG_INP_WIDTH 3, LOG_ACC_WIDTH 5, LOG_BATCH 0, LOG_BLOCK 4, buffer sizes 2^15, 2^18, 2^17 and 2^15 bytes), accessed 2026-12-16.
- [S5] Google, Coral NPU, `doc/overview.md` at commit 239d6df (2026-12-14), https://github.com/google-coral/coralnpu/blob/239d6dfb49dbea701dc280cfcc868de58173a573/doc/overview.md, source pack `coralnpu-overview`, configuration table and sections 2-3 (VLEN 128, 2 vector MAC units, matrix PE array with INT8, FP32 and BF16, 8 KB ITCM and 32 KB DTCM up to 1 MB), accessed 2026-12-16.
- [S6] N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017, https://arxiv.org/abs/1704.04760, abstract (65,536 8-bit MAC matrix multiply unit, 92 TOPS peak, 28 MiB software-managed on-chip memory), accessed 2026-12-16; not pinned (proxy refused arxiv.org).
- [S7] Y.-H. Chen, T.-J. Yang, J. Emer and V. Sze, "Eyeriss v2: a flexible accelerator for emerging deep neural networks on mobile devices", 2019, https://arxiv.org/abs/1807.07928, abstract (65 nm CMOS; 1470.6 inferences/s and 2560.3 inferences/J on sparse MobileNet), accessed 2026-12-16; not pinned (proxy refused arxiv.org). Row-stationary dataflow from the Eyeriss line of work, Medium confidence because the part read does not restate it.
- [S8] T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization" (VTA), 2019, https://arxiv.org/abs/1807.04188, abstract (task ISA that orchestrates concurrent compute and memory tasks; micro-op ISA; edge-class FPGAs), accessed 2026-12-16; not pinned (proxy refused arxiv.org).
- [S9] TechPowerUp, "Intel Lunar Lake technical deep dive", page 6, https://techpowerup.com/review/intel-lunar-lake-technical-deep-dive/6.html (6 neural compute engines; 2,048 INT8 or 1,024 FP16 MACs per cycle; SHAVE DSPs; scratchpad scaled with the engines; 48 TOPS), accessed 2026-12-16; not pinned.
- [S10] Intel, A. Gihon, "Lunar Lake", Hot Chips 2024, https://www.hc2024.hotchips.org/assets/program/conference/day1/56_HC2024.Intel.AGihon.final.pdf, NPU 4 slide and appendix slide 37 (6 neural compute engines, 48 TOPS, native activation functions and data conversion), accessed 2026-12-16; not pinned.
- [S11] Tom's Hardware, AMD deep dive on Zen 5, RDNA 3.5 and XDNA 2, page 5, 2024, https://www.tomshardware.com/pc-components/cpus/amd-deep-dives-zen-5-ryzen-9000-and-strix-point-cpu-rdna-35-gpu-and-xdna-2-architectures/5 (spatial dataflow 2D array, 32 tiles, 50 TOPS INT8, Block FP16, per-column power gating, up to eight isolated streams), accessed 2026-12-16; not pinned.
- [S12] EE Times Japan, ISSCC 2021 preview, 2021-01-18, https://eetimes.itmedia.co.jp/ee/articles/2101/18/news105_2.html (Samsung paper 9.5: 5 nm mobile SoC NPU with about 6,000 MACs, 8-bit, 13.6 TOPS/W, 623 inferences/s), accessed 2026-12-16; not pinned. Secondary source, hence Medium confidence.
- [S13] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PERF-001, REQ-PERF-003, REQ-PERF-012, REQ-NUM-002, REQ-NUM-003, REQ-NUM-008, REQ-NUM-009, REQ-SEC-001, REQ-PWR-005, REQ-AREA-001, REQ-AREA-002, REQ-MEM-001, REQ-MEM-003, REQ-CLK-001.

- [S14] Project file `docs/product-research/competition/competitors.md`, document CLIENTNPUIP-PR-COMPETITORS (frozen at G2): the Competitor table.

## Assumptions

- [A1] A peak derived as two operations per MAC per cycle at a clock is an estimate, not a published figure; for example REF-intel-npu4's 48 TOPS [S9] over 6 × 2,048 MACs implies a MAC clock near 1.95 GHz, which is used in `architecture-selection.md` only as evidence that a client NPU clock above 1.25 GHz is reachable on a recent node. It is never copied into the Peak TOPS column.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | architecture-researcher | First survey for S4: ten references, thirteen techniques, gap to the frozen specification and findings for the candidates |
| 0.2 | 2026-12-16 | architecture-researcher | Competitor coverage: the fifteen S2 competitors mapped to REF-intel-npu4 and REF-amd-xdna2 or named as gaps from the frozen Competitor table [S14] |
