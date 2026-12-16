# AVS-1 state-of-the-art architecture survey

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-SOTA-SURVEY | 0.3 | Draft | 2026-12-16 | architecture-researcher |

Published and shipping CNN accelerator architectures, and the techniques they use, surveyed before the AVS-1 CNN engine is chosen. `n/a` means the source does not state the value; it is never a zero. Peak TOPS and TOPS/W are copied only where the source states them; values derived from MACs and a clock are in prose with an assumption tag.

## 1. Scope and method

- Question: which published CNN engines and techniques can meet the frozen AVS-1 specification (ADASVISIONSOC-PR-SRS): at least 4 TOPS of dense INT8 compute (REQ-PERF-005), the YOLOX-S, lane and sign networks concurrently at 30 frames/s (REQ-PERF-001 to REQ-PERF-003), a 50 ms worst-case perception latency (REQ-PERF-004), 2 MB of on-chip SRAM (REQ-MEM-002), 2.5 W worst-case SoC power (REQ-PWR-001), a 25 mm² die at 16 nm (REQ-AREA-001), and a CNN datapath protected by lockstep or redundant execution with at least 90% diagnostic coverage (REQ-SAF-010) [S16].
- As-of date 2026-12-14: every source below is dated on or before it, or is an undated repository file whose design dates are given in the Assumptions.
- Where we looked: the TPU [S1] and Simba [S10] papers, the Eyeriss JSSC paper [S2], the Tesla Hot Chips talk [S11], arXiv, the NVDLA, Gemmini and VTA repositories, TI's TDA4VM documents and the Synopsys ARC NPX6FS page. Repository configuration files are pinned in the source pack (`docs/research/sources/`); pages on hosts the session's download proxy refused were read with the web reader and are listed in section 6.
- The S2 product comparison (ADASVISIONSOC-PR-COMPETITORS) is not repeated: only products whose engine organisation is documented appear here.

## 2. Reference architectures

| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF-tpu-v1 | Google TPU v1 | Google | 2017 | ASIC | weight-stationary | 65,536 8-bit MACs in a systolic matrix unit, weights preloaded, 700 MHz | 8-bit multiply, 32-bit accumulators | 24 MiB unified buffer and 4 MiB accumulators | Activate unit (ReLU, sigmoid) and pooling | 92 | n/a | 28 nm | [S1] | High |
| REF-eyeriss | Eyeriss | MIT | 2016 | research | row-stationary | 168 PEs (12 x 14), one 16-bit MAC each, 200 MHz | 16-bit fixed point | 108 kB global buffer; per-PE spads of 224 x 16 b filter, 12 x 16 b ifmap, 24 x 16 b psum | Zero data gating; run-length compression of feature maps | n/a | n/a | 65 nm | [S2] | High |
| REF-nvdla-full | NVDLA (nv_full configuration) | NVIDIA | 2017 | open-source | other | Direct-convolution MAC atomics, atomic-C 64 x atomic-K 32 (2048 MACs in the primer's sizing table) | INT8 (primer sizing table) | 512 KB convolution buffer (16 banks x 64 B x 512) | SDP with LUT (sigmoid, tanh), ReLU, bias and batch norm; PDP pooling; CDP; reshape engine; bridge DMA; weight compression; Winograd | n/a | n/a | 16 nm and 28 nm area estimates | [S3] [S5] | High |
| REF-nvdla-small | NVDLA (nv_small configuration) | NVIDIA | 2017 | open-source | other | MAC atomics 8 x 8 (64 MACs) | INT8 features and weights | 128 KB convolution buffer (32 banks x 8 B x 512) | SDP without LUT; PDP; CDP; no weight compression, no Winograd | n/a | n/a | n/a | [S4] [S5] | High |
| REF-gemmini | Gemmini (default configuration) | UC Berkeley | 2019 | open-source | output-stationary | 16 x 16 mesh of 1 x 1 tiles; weight- or output-stationary chosen at run time (Dataflow.BOTH) | INT8 inputs, INT32 accumulator, 20-bit array output | 256 KiB scratchpad (4 banks) and 64 KiB accumulator (2 banks) | Scaling and activation on read-out | n/a | n/a | n/a | [S6] [S7] | High |
| REF-vta | VTA (default configuration) | Apache TVM | 2018 | open-source | other | 16 x 16 GEMM block, batch 1 (256 INT8 MACs) | INT8 inputs and weights, INT32 accumulator | 32 KiB micro-op, 32 KiB input, 256 KiB weight and 128 KiB accumulator buffers | Microcode tensor operations; task-ISA overlaps compute and memory tasks | n/a | n/a | n/a | [S8] [S9] | High |
| REF-simba | Simba | NVIDIA | 2019 | research | weight-stationary | 36 chiplets of 16 PEs, each PE 8 vector MACs of width 8; 0.16 to 2.0 GHz | 8-bit inputs and weights, 24-bit partial sums | Per PE 32 KiB weight, 8 KiB input and 3 KiB accumulation buffers; 64 KiB global PE buffer per chiplet | n/a | 128 | 6.1 | 16 nm FinFET | [S10] | High |
| REF-tesla-fsd-npu | Tesla FSD chip neural network accelerator | Tesla | 2019 | ASIC | other | Two NNA instances of 96 x 96 MACs, 2 GHz design | 8b x 8b with 30-bit accumulation | 32 MB SRAM per instance | Hardware SIMD (argmax, exponential, sigmoid, tanh), ReLU and 96 poolers | 36.8 | n/a | 14 nm FinFET | [S11] | High |
| REF-ti-tda4vm | TI TDA4VM deep-learning accelerator (C71 DSP and MMA) | Texas Instruments | 2022 | ASIC | other | MMA of 4K 8-bit MACs per cycle at up to 1.0 GHz, beside a C71 vector DSP | 8-bit fixed point | Up to 8 MB on-chip L3 RAM with ECC; accelerator memory subsystem with a 4D DMA | Programmable C71 vector DSP (256 GOPS) | 8 | n/a | 16 nm FinFET | [S12] [S13] | High |
| REF-arc-npx6fs | Synopsys ARC NPX6FS | Synopsys | 2026 | IP | other | 4,096 to 98,304 MACs per cycle in nine configurations | n/a | n/a | n/a | n/a | n/a | n/a | [S14] | Medium |
| REF-sparse-sta-abft | Sparse systolic tensor array with ABFT checking | Democritus University of Thrace | 2024 | research | weight-stationary | R x C sparse tensor PEs, evaluated at 8 x 32, 16 x 64 and 32 x 128 | INT8 inputs and weights, 24-bit outputs | n/a | none documented | n/a | n/a | 45 nm (synthesis) | [S15] | Medium |

## 3. Techniques

| ID | Technique | Category | Benefit | Cost | Evidence | Refs |
| --- | --- | --- | --- | --- | --- | --- |
| TECH-01 | Weight-stationary systolic matrix unit | dataflow | Weights loaded once per tile and reused across many activations; simple PEs; systolic execution avoids wide SRAM reads | Utilisation drops on layers with few output channels or small spatial size | [S1] [S10] | REF-tpu-v1, REF-simba, REF-sparse-sta-abft |
| TECH-02 | Row-stationary dataflow | dataflow | 1.4 to 2.5 times more energy-efficient than earlier dataflows on AlexNet | Per-PE scratchpads and complex mapping and control | [S2] | REF-eyeriss |
| TECH-03 | Run-time selectable weight- or output-stationary mesh | dataflow | One array serves convolution and matrix shapes with different reuse | Extra muxing and registers in every PE | [S6] | REF-gemmini |
| TECH-04 | Direct-convolution MAC atomics fed by a banked convolution buffer | dataflow | No im2col expansion; buffer banks shared between weights and features | MAC count fixed to atomic sizes (C 8 to 64, K 4 to 64) | [S3] [S5] | REF-nvdla-full, REF-nvdla-small |
| TECH-05 | Fixed-function post-processing engines (bias, batch norm, LUT activation, pooling) | non-gemm | Activation and pooling at array rate without a processor round trip | No new operation types after tapeout | [S5] [S11] | REF-nvdla-full, REF-nvdla-small, REF-tesla-fsd-npu |
| TECH-06 | Programmable vector DSP or SIMD unit beside the matrix engine | non-gemm | Any element-wise or reduction operator (exponential, argmax, resize) without the host | Lower throughput than fixed-function units; a second programming model | [S11] [S12] | REF-ti-tda4vm, REF-tesla-fsd-npu, REF-vta |
| TECH-07 | Weight compression decoded in the DMA path | memory | Less DRAM traffic for weights | Decoder area; gain depends on weight sparsity | [S5] | REF-nvdla-full |
| TECH-08 | Feature-map run-length compression and zero data gating | sparsity | Less DRAM traffic and 45% lower PE power with gating | Gains depend on activation sparsity | [S2] | REF-eyeriss |
| TECH-09 | Large on-chip SRAM keeping activations and programs resident | memory | Removes activation spill and most DRAM traffic | Tens of MB of SRAM area | [S1] [S11] | REF-tpu-v1, REF-tesla-fsd-npu |
| TECH-10 | Overlapped compute and memory tasks under a task instruction set | scheduling | Hides DMA latency behind compute | The compiler inserts the dependencies | [S9] | REF-vta |
| TECH-11 | Multi-chiplet or multi-core tiling on a mesh network | interconnect | Scales one PE design across sizes; core pairs can be grouped | Per-PE buffers and network traffic | [S10] | REF-simba |
| TECH-12 | Lockstep of safety-critical modules with safety monitors and diagnostic error injection | other | Detects datapath faults inside the NN engine for ASIL B and D | Duplicated logic area and power | [S14] | REF-arc-npx6fs |
| TECH-13 | Algorithm-based fault tolerance (checksum) checking in a systolic array | other | Online fault checking at 1.1% to 5% area overhead | 7.4% to 9% power; 74% to 81% of single faults detected | [S15] | REF-sparse-sta-abft |
| TECH-14 | Winograd convolution | dataflow | Fewer multiplications for 3 x 3 filters | Transform logic; numerics differ from direct convolution | [S5] | REF-nvdla-full |
| TECH-15 | INT8 multiply with wide (24 to 32 bit) accumulation | numerics | INT8 area and energy with exact sums | Accumulator and requantisation width | [S1] [S10] [S11] | REF-tpu-v1, REF-simba, REF-tesla-fsd-npu |

## 4. Gap to the specification

| Requirement | Closest reference | What the reference shows | Gap |
| --- | --- | --- | --- |
| REQ-PERF-005 at least 4 TOPS dense INT8 | REF-ti-tda4vm | 4K 8-bit MACs per cycle, 8 TOPS at 1.0 GHz on 16 nm [S12] [S13] | AVS-1 needs about half the TDA4VM engine; NVDLA's 2048-MAC configuration at 1 GHz is about 4.1 TOPS [A1], at the requirement with no margin |
| REQ-PERF-001 to REQ-PERF-004 networks at 30 frames/s within 50 ms | REF-ti-tda4vm | YOLOX-S-lite at 640 x 640 in 11.50 ms on the 8 TOPS TDA4VM, about 29% utilisation [S16] [A2] | No reference reports YOLOX-S, Ultra-Fast-Lane-Detection and a sign CNN together; the performance model (ADASVISIONSOC-AP-PERFORMANCE-MODEL) must show it |
| REQ-PERF-008 at least 40% sustained utilisation | REF-nvdla-full | ResNet-50 at 269 frames/s on 2048 MACs at 1 GHz, about 54% [S5] [A2] | The TDA4VM measures about 17% on ResNet-50 and 29% on YOLOX-S-lite [S16] [A2]; the 40% target sits between two published points and is the model's main assumption |
| REQ-SAF-010 lockstep or redundant execution with at least 90% coverage | REF-arc-npx6fs | Lockstep capabilities for safety-critical NPU modules, ASIL B and D [S14] | No surveyed engine publishes full-engine lockstep coverage; ABFT detects 74% to 81% of single faults [S15], below 90%; a lockstep CNN engine is a differentiator (MRD) and a cost |
| REQ-MEM-002 2 MB SRAM with SECDED ECC | REF-ti-tda4vm | Up to 8 MB of L3 RAM with ECC [S13]; Tesla 32 MB per NNA [S11] | A quarter of the TDA4VM's L3: activations of the 640 x 640 detector spill to DRAM (ADASVISIONSOC-AP-WORKLOAD-ANALYSIS) |
| REQ-AREA-001 die at most 25 mm² | REF-nvdla-full | 2048 MACs with a 512 KB buffer in 3.3 mm² at 16 nm [S5] | The only 16 nm area anchor found; it replaces the unanchored S3 estimate (RISK-015) |
| REQ-PWR-001 at most 2.5 W worst case | REF-nvdla-full | 766 mW peak and 291 mW average on ResNet-50 at 16 nm for 2048 MACs [S5] | Lockstep doubles datapath switching; the engine leaf is tight (ADASVISIONSOC-AP-PERFORMANCE-MODEL) |
| REQ-SW-001 ONNX compiler without hand-written kernels | REF-vta | JIT compiler and runtime in Apache TVM [S9]; NVDLA ships open software for its headless mode [S5] | An open flow exists for TVM-style and NVDLA-style engines; none for a row-stationary array |

## 5. Findings for the candidates

- Every credible engine for 4 TOPS at 16 nm is an INT8 array of a few thousand MACs at about 1 GHz with 24 to 32-bit accumulation (TECH-15): NVDLA's 16 nm sizing table [S5] is the best-documented area and power anchor and should set the model's technology constants; the TDA4VM [S12] [S13] proves the class in an automotive part.
- Non-GEMM support splits into fixed-function engines (TECH-05, NVDLA) and a programmable vector unit (TECH-06, TDA4VM C71, Tesla SIMD). The detection network uses SiLU and sigmoid outputs (ADASVISIONSOC-AP-WORKLOAD-ANALYSIS), which a LUT engine covers; candidates should cover both approaches.
- Safety: lockstep (TECH-12) is the only NN-engine mechanism a vendor documents [S14]; ABFT (TECH-13) detects 74% to 81% of single faults [S15], so it can only supplement lockstep against REQ-SAF-010. Every candidate keeps a lockstep engine, which the MRD names as a differentiator and the pilot (WL-13) proves.
- Dataflow candidates: a weight-stationary systolic array (TECH-01) is the proven base; row-stationary (TECH-02) wins on energy [S2] but needs per-PE scratchpads and has no production compiler; multi-core tiles (TECH-11) scale but carry per-PE buffers of 43 KiB per 64 MACs in Simba [S10] [A3].
- Rule out a design that keeps all activations on chip (TECH-09): Tesla and TPU use 28 MiB to 32 MB [S1] [S11], more than ten times the 2 MB REQ-MEM-002 budget; AVS-1 must plan activation spill to LPDDR4X instead.

## 6. Pinned and refused sources

- Pinned with `npu-source fetch`: `nvdla-nv-full-spec`, `nvdla-nv-small-spec`, `gemmini-configs`, `vta-config` (and, for the workloads, the YOLOX, Ultra-Fast-Lane-Detection and torchvision files cited in ADASVISIONSOC-AP-WORKLOAD-ANALYSIS).
- Not pinned: the session's download proxy refused nvdla.org (HTTP 403) and only repository hosts were used for downloads in this run; the papers and vendor pages [S1], [S2], [S5], [S7], [S9] to [S15] were read with the web reader. To pin them, save each from a browser and run `npu-source add <file> --url <url>`.

## Competitor coverage

Every product of the S2 Competitor table [S17] is accounted for here. One is surveyed as a REF row and a second shares its vendor platform; for the other nine the S2 sources name the engines and the safety cores but not the accelerator's organisation, so the accelerator is a gap and the product sets targets, not candidates. The safety-core organisation the S2 rows describe is the lockstep pattern of TECH-12 throughout.

- COMP-texas-instruments-tda4vm (TDA4VM): surveyed as REF-ti-tda4vm, the MMA beside the C7x vector DSP with up to 8 MB of on-chip L3 [S17], with Cortex-R5F safety cores.
- COMP-texas-instruments-tda4vl (TDA4VL): same vendor, SDK and Cortex-A72 plus Cortex-R5F processors as TDA4VM, a smaller INT8 peak and up to 4 MB of L3 [S17]; mapped to REF-ti-tda4vm as the nearest disclosed design, although the S2 sources do not state its accelerator organisation.
- COMP-mobileye-eyeq6-lite and COMP-mobileye-eyeq6-high (EyeQ6 Lite, EyeQ6 High): 7 nm, INT8 deep-learning TOPS quoted by the vendor; the Lite has two CPU cores and five accelerators [S17]. Gap: the accelerator types and their organisation are not disclosed in the sources read.
- COMP-ambarella-cv2fs, COMP-ambarella-cv22fs and COMP-ambarella-cv3-ad685 (CV2FS, CV22FS, CV3-AD685): the vendor's CVflow CNN engine with no TOPS or precision stated, beside dual-core lockstep Cortex-R52 safety cores (TECH-12) [S17]. Gap: CVflow's structure is not disclosed in the sources read in S2 or S4.
- COMP-renesas-r-car-v3m and COMP-renesas-r-car-v4m (R-Car V3M, R-Car V4M): the IMP-X5 engine (V3M) and an unnamed accelerator (V4M) beside lockstep Cortex-R7 or Cortex-R52 cores (TECH-12) [S17]. Gap: the engines' organisation is not disclosed.
- COMP-horizon-robotics-journey-3 and COMP-horizon-robotics-journey-2 (Journey 3, Journey 2): camera-count and power figures only; precision, CPU and accelerator are not stated [S17]. Gap: no architecture disclosure was read.

## Sources

- [S1] N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017, arXiv:1704.04760 submitted 2017-04-16, https://arxiv.org/abs/1704.04760 (PDF read 2026-12-16): 65,536 8-bit MACs, 92 TOPS, 700 MHz, 28 nm (Table 2), 24 MiB unified buffer, 4 MiB of 32-bit accumulators, weights preloaded into the systolic matrix unit, Activate (ReLU, sigmoid) and pooling.
- [S2] Y.-H. Chen, T. Krishna, J. Emer and V. Sze, "Eyeriss: an energy-efficient reconfigurable accelerator for deep convolutional neural networks", IEEE JSSC, accepted 2016-09-28, https://eems.mit.edu/wp-content/uploads/2016/11/eyeriss_jssc_2017.pdf (read 2026-12-16): 168 PEs (12 x 14), 108 kB global buffer, 200 MHz, 65 nm, row stationary 1.4 to 2.5 times more energy-efficient in AlexNet, data gating saves 45% of PE power, run-length compression.
- [S3] NVIDIA, NVDLA hardware repository, `spec/defs/nv_full.spec` (nvdlav1 branch), https://raw.githubusercontent.com/nvdla/hw/nvdlav1/spec/defs/nv_full.spec, source pack `nvdla-nv-full-spec`, page 1, retrieved 2026-12-16: MAC_ATOMIC_C_SIZE_64, MAC_ATOMIC_K_SIZE_32, CBUF 16 banks x 64 B x 512, weight compression, Winograd, SDP LUT, PDP, CDP, BDMA, RUBIK enabled.
- [S4] NVIDIA, NVDLA hardware repository, `spec/defs/nv_small.spec` (master branch), https://raw.githubusercontent.com/nvdla/hw/master/spec/defs/nv_small.spec, source pack `nvdla-nv-small-spec`, page 1, retrieved 2026-12-16: INT8 features and weights, MAC atomics 8 x 8, CBUF 32 banks x 8 B x 512, SDP LUT, weight compression and Winograd disabled.
- [S5] NVIDIA, "NVDLA Primer", https://nvdla.org/primer.html (read 2026-12-16 with the web reader; download refused by the session proxy): MAC array width C 8 to 64 and depth K 4 to 64; sizing table at 1 GHz, INT8 ResNet-50: 2048 MACs and 512 KB buffer, 5.5 mm² at 28 nm, 3.3 mm² at 16 nm, 269 frames/s, 766 mW peak and 291 mW average at 16 nm; rows for 1024 to 32 MACs; SDP, PDP, CDP, BDMA; weight compression; Winograd; headless and headed programming.
- [S6] UC Berkeley, Gemmini repository, `src/main/scala/gemmini/Configs.scala`, https://raw.githubusercontent.com/ucb-bar/gemmini/master/src/main/scala/gemmini/Configs.scala, source pack `gemmini-configs`, page 1, retrieved 2026-12-16: defaultConfig meshRows 16, meshColumns 16, Dataflow.BOTH, SInt(8) inputs, SInt(32) accumulators, SInt(20) array output, 256 KiB scratchpad in 4 banks, 64 KiB accumulator in 2 banks.
- [S7] H. Genc et al., "Gemmini: enabling systematic deep-learning architecture evaluation via full-stack integration", arXiv:1911.09925 submitted 2019-11-22, https://arxiv.org/abs/1911.09925 (read 2026-12-16): open-source full-stack DNN accelerator generator.
- [S8] Apache TVM, VTA repository, `config/vta_config.json`, https://raw.githubusercontent.com/apache/tvm-vta/main/config/vta_config.json, source pack `vta-config`, page 1, retrieved 2026-12-16: LOG_INP_WIDTH 3, LOG_WGT_WIDTH 3, LOG_ACC_WIDTH 5, LOG_BATCH 0, LOG_BLOCK 4, LOG_UOP_BUFF_SIZE 15, LOG_INP_BUFF_SIZE 15, LOG_WGT_BUFF_SIZE 18, LOG_ACC_BUFF_SIZE 17 (buffers of 2^15, 2^15, 2^18 and 2^17 bytes).
- [S9] T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization", arXiv:1807.04188 submitted 2018-07-11, https://arxiv.org/abs/1807.04188 (read 2026-12-16): task-ISA for concurrent compute and memory tasks, microcode tensor operations, JIT compiler and runtime in Apache TVM.
- [S10] Y. S. Shao et al., "Simba: scaling deep-learning inference with multi-chip-module-based architecture", MICRO 2019, https://research.nvidia.com/sites/default/files/pubs/2019-10_Simba%3A-Scaling-Deep-Learning/shao2019-micro.pdf (read 2026-12-16): 16 nm FinFET, 36 chiplets, 16 PEs per chiplet, 8 vector MACs of width 8, 8-bit inputs, 24-bit partial sums, 32 KiB weight, 8 KiB input and 3 KiB accumulation buffers per PE, 64 KiB global PE buffer, weight-stationary, 4 TOPS per chiplet at 2 GHz, 128 TOPS and up to 6.1 TOPS/W for the package, 0.11 pJ/op at 0.42 V, 6 mm² chiplets (Table 2, sections 1 and 3).
- [S11] Tesla, "Compute and redundancy solution for the Full Self-Driving computer", Hot Chips 31, 2019, https://old.hotchips.org/hc31/HC31_2.3_Tesla_Hotchips_ppt_Final_0817.pdf (read 2026-12-16): two NNA instances, 96 x 96 MACs, 36.8 TOPS per NNA, 2 GHz design, 32 MB SRAM per instance, 8b x 8b with 30-bit accumulation, hardware SIMD, ReLU and pool units, 14 nm FinFET, AEC-Q100, dual redundant SoCs (slides "NNA accelerator", "Compute scheme", "FSD chip").
- [S12] Texas Instruments, SPRY344A white paper (January 2022, revised March 2023), https://www.ti.com/document-viewer/lit/html/SPRY344/GUID-A605292E-E4B2-4F65-8F64-F1C3D01D09C3 (read 2026-12-16): MMA with 4K 8-bit fixed multiply-accumulates per cycle bolted to a programmable C71 DSP; 8 TOPS accelerator; ResNet-50 V1.5 at 162 frames/s on one 32-bit LPDDR4.
- [S13] Texas Instruments, TDA4VM-Q1 product page, https://www.ti.com/product/TDA4VM-Q1 (read 2026-12-16): MMA up to 8 TOPS (8b) at 1.0 GHz, C7x vector DSP 256 GOPS, up to 8 MB of L3 RAM with ECC, 16-nm FinFET, ASIL B for the main domain.
- [S14] Synopsys (now MIPS-hosted page), ARC NPX6FS NPU IP, https://mips.com/processor-solutions/arc-npx6fs/ (page modified 2026-06-01, read 2026-12-16): 4,096 to 98,304 MACs per cycle; ASIL B and ASIL D; safety monitors and lockstep capabilities for safety-critical modules; diagnostic error injection; windowed watchdogs.
- [S15] C. Peltekis, D. Filippas and G. Dimitrakopoulos, "Error checking for sparse systolic tensor arrays", arXiv:2402.10850 submitted 2024-02-16, https://arxiv.org/html/2402.10850v1 (read 2026-12-16): weight-stationary sparse tensor arrays of 8 x 32 to 32 x 128 PEs, INT8 inputs, 24-bit outputs, 45 nm synthesis, ABFT area overhead 5% to 1.1%, power overhead 7.4% to 9%, single-fault detection 74.15% to 81.11% (Table I).
- [S16] Project files `docs/product-research/requirements/srs.md` (ADASVISIONSOC-PR-SRS) and `docs/product-research/concept/workload-catalogue.md` (ADASVISIONSOC-PR-WORKLOAD-CATALOGUE): the requirement values in section 1; YOLOX-S-lite at 640 x 640 in 11.50 ms on the 8 TOPS TDA4VM and ResNet-50 at 162 frames/s (sizing check and S2 rows).

- [S17] Project file `docs/product-research/competition/competitors.md`, document ADASVISIONSOC-PR-COMPETITORS (frozen at G2): the Competitor table and the "Safety, qualification and CPU" table.

## Assumptions

- [A1] Derived, not published: 2048 MACs x 2 operations x 1 GHz = 4.096 TOPS for the NVDLA 2048-MAC sizing row [S5]; the Peak TOPS column keeps `n/a`.
- [A2] Derived utilisations, operations divided by time and peak: NVDLA 269 frames/s x 8.18 G operations (2 x 4.089 G MACs of ResNet-50) ÷ 4.096 TOPS ≈ 54% [S5]; TDA4VM 162 frames/s x 8.18 G ÷ 8 TOPS ≈ 17% and YOLOX-S-lite 26.8 G ÷ 11.50 ms ÷ 8 TOPS ≈ 29% [S12] [S16].
- [A3] Simba per-PE buffers 32 + 8 + 3 = 43 KiB for 8 x 8 = 64 MACs [S10].
- [A4] Years of undated repository files: NVDLA 2017 (first public hardware release, nvdlav1 branch); Gemmini 2019 from its arXiv date [S7]; VTA 2018 from its arXiv date [S9]. NPX6FS is dated by the page's 2026 modification date [S14] because the source gives no announcement date.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | architecture-researcher | First survey for S4: 11 references (4 dataflows), 15 techniques, gaps to eight key requirements, findings for the candidates |
| 0.2 | 2026-12-16 | architecture-researcher | REF-vta: added the 32 KiB micro-op buffer of the pinned configuration, which the first version left out |
| 0.3 | 2026-12-16 | architecture-researcher | Competitor coverage: the eleven S2 competitors mapped to REF-ti-tda4vm and TECH-12 or named as gaps from the frozen Competitor table [S17] |
