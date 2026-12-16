# SCS-1 state-of-the-art architecture survey

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-SOTA-SURVEY | 0.2 | Draft | 2026-12-16 | architecture-researcher |

Published and shipping NPU and accelerator architectures, and the techniques they use, surveyed before the SCS-1 NPU and SoC organisation are chosen. `n/a` means the source does not state the value; it is never a zero.

## 1. Scope and method

- **Question.** Which published architectures and techniques can carry the frozen SCS-1 specification: INT8 CNN detection (YOLO11n at 20 frames/s, SSDLite MobileNetV3 at 30 frames/s) with every YOLO11 operator on the NPU, inside a camera SoC that shares one 16-bit DDR3L with the ISP and the encoder, at 1.0 TOPS or more and within the 1,000 mW package budget (SMARTCAMERASOC-PR-SRS: REQ-PERF-001, REQ-PERF-002, REQ-PERF-005, REQ-SW-002, REQ-MEM-003, REQ-PWR-001) [S12].
- **Where we looked.** Open-source accelerator repositories (NVDLA, Gemmini, VTA, Coral NPU), architecture and chip papers (TPU v1, Eyeriss v2, Gemmini), a Hot Chips disclosure (Arm Ethos-U55) and a camera-SoC product page (Sophgo SG2002), all dated on or before the as-of date 2026-12-14.
- **Pinning.** Five sources are pinned in `docs/research/sources/` with `npu-source fetch` ([S1], [S2], [S4], [S8], [S13]). The session's network policy refused six downloads (arxiv.org, hc32.hotchips.org, stm32world.com, milkv.io); those sources were read through a web reader on 2026-12-16 and are cited by URL; the user can pin them with `npu-source add` (section "Sources not pinned").
- **Derived values.** Peak TOPS and TOPS/W are copied only when the source states them; a value derived from MACs and a clock is in prose with an assumption tag [A1].

## 2. Reference architectures

| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF-nvdla-small | NVDLA (nv_small configuration) | NVIDIA | 2017 | open-source | other | 8x8 MAC atomics (C by K), 64 INT8 MACs | INT8 features and weights | Convolution buffer 32 banks x 512 entries x 8 bytes (128 KiB) | SDP bias and batch-norm, PDP pooling, CDP normalisation engines; SDP lookup table and element-wise disabled | n/a | n/a | n/a | [S1] | High |
| REF-gemmini | Gemmini (default configuration) | UC Berkeley | 2019 | open-source | output-stationary | 16x16 systolic mesh, 256 INT8 MACs; weight- or output-stationary chosen at run time (Dataflow.BOTH) | INT8 inputs, 20-bit array outputs, INT32 accumulator | 256 KiB scratchpad and 64 KiB accumulator | Non-linear activations on the output path (has_nonlinear_activations) | n/a | n/a | Intel 22FFL (synthesis and place-and-route) | [S2], [S3] | High |
| REF-vta | VTA (default configuration) | Apache TVM | 2018 | FPGA | other | 1x16x16 GEMM intrinsic, 256 INT8 MACs | INT8 input and weight, INT32 accumulator | 32 KiB input, 256 KiB weight, 128 KiB accumulator and 32 KiB micro-op buffers | ALU for element-wise operations | n/a | n/a | n/a | [S4], [S5] | High |
| REF-eyeriss-v2 | Eyeriss v2 | MIT | 2019 | research | row-stationary | 192 PEs in 16 clusters of 12, 384 MACs (2-way SIMD), hierarchical mesh NoC | 8-bit weights and activations, 20-bit partial sums | 192 KB global buffer, 246 KB on-chip SRAM in total | none documented; compressed sparse (CSC) weights and activations processed directly | n/a | n/a | TSMC 65 nm LP | [S6] | High |
| REF-tpu-v1 | TPU v1 | Google | 2017 | ASIC | weight-stationary | Matrix unit of 65,536 8-bit MACs | 8-bit multiply | 28 MiB software-managed on-chip memory | none documented in the abstract | 92 | n/a | n/a | [S7] | Medium |
| REF-coral-npu | Coral NPU (base design) | Google Research | 2025 | open-source | vector | Matrix, 128-bit SIMD vector and scalar units on RV32IMF_Zve32x; four-way scalar, two-way vector dispatch | Integer and FP32 scalar (F extension), Zve32x vector | 8 KB ITCM and 32 KB DTCM | Vector (SIMD) unit beside the matrix unit runs element-wise and non-linear operations in software | n/a | n/a | n/a | [S8] | Medium |
| REF-ethos-u55 | Arm Ethos-U55 | Arm | 2020 | IP | other | 32, 64, 128 or 256 MACs per cycle configurations | 8- or 16-bit activations | Shared SRAM buffer used as scratch; weight decoder for compressed weights | Element-wise engine; fixed operator set; softmax falls back to the Cortex-M CPU | n/a | n/a | n/a | [S9] | Medium |
| REF-sg2002 | Sophgo SG2002 camera SoC | Sophgo | 2024 | ASIC | other | 1.0 TOPS INT8 TPU beside two RISC-V C906 cores (1 GHz and 700 MHz) and one Cortex-A53 (1 GHz) | INT8 | 256 MB DRAM in the package (SiP) | ISP 5M at 30 frames/s with HDR and 3D noise reduction; H.265 and H.264 5M at 30 frames/s; TPU operator set not documented | 1.0 | n/a | n/a | [S10] | Medium |

Eight references cover four dataflows (`weight-stationary`, `output-stationary`, `row-stationary`, `vector`) plus four undocumented (`other`), and the three non-GEMM approaches the specification cares about: fixed-function engines (REF-nvdla-small, REF-ethos-u55), output-path activations (REF-gemmini) and a programmable vector unit (REF-coral-npu).

Derived peaks, not published figures [A1]: Gemmini's 256 MACs at the 1 GHz operating point of its paper [S3] give 0.512 TOPS; Eyeriss v2's 384 MACs at 200 MHz [S6] give 0.154 TOPS; VTA and NVDLA nv_small state no clock in the pinned configuration files [S1][S4].

## 3. Techniques

| ID | Technique | Category | Benefit | Cost | Evidence | Refs |
| --- | --- | --- | --- | --- | --- | --- |
| TECH-01 | Weight-stationary systolic INT8 array with INT32 accumulators | dataflow | Highest MAC density and weight reuse on standard convolutions and GEMMs | Low utilisation on depthwise convolutions, where each weight has little reuse | [S3], [S7] | REF-tpu-v1, REF-gemmini |
| TECH-02 | Run-time-selectable weight- or output-stationary dataflow | dataflow | One PE serves both large convolutions (weight-stationary) and small tiles with long reductions (output-stationary, as in the pilot slice) | Extra multiplexing in every PE | [S2], [S3] | REF-gemmini |
| TECH-03 | Row-stationary dataflow with a hierarchical mesh NoC | dataflow | Keeps utilisation on compact networks (MobileNet) by adapting reuse per layer | Each PE carries its own scratchpads and control; more SRAM per MAC | [S6] | REF-eyeriss-v2 |
| TECH-04 | Compressed sparse (CSC) weights and activations processed directly | sparsity | Skips zero operands for speed and energy on pruned models | Needs pruned models; decoders in every PE; dense INT8 peak unchanged | [S6] | REF-eyeriss-v2 |
| TECH-05 | Fixed-function post-processing engines (bias, batch-norm, pooling, normalisation) | non-gemm | High throughput and low energy on the convolution epilogue | No new operator types after tapeout (no softmax in nv_small) | [S1] | REF-nvdla-small |
| TECH-06 | Programmable vector (SIMD) unit beside the matrix engine | non-gemm | Softmax, sigmoid, SiLU, hardswish, upsample and concat on the NPU without a CPU round trip | Lower throughput per area than a fixed-function engine; compiler work | [S8] | REF-coral-npu |
| TECH-07 | Weight compression decoded in the NPU's weight path | memory | Fewer DRAM bytes and a smaller model image per inference | Decoder logic; compression ratio depends on the model | [S9] | REF-ethos-u55 |
| TECH-08 | Decoupled access-execute queues between load, compute and store | scheduling | Hides DMA latency behind compute | The compiler inserts the dependency tokens | [S4], [S5] | REF-vta |
| TECH-09 | Command stream run autonomously by the NPU with SRAM as scratch | scheduling | The CPU issues one job per inference and sleeps or runs other work | Command format becomes a frozen contract with the compiler | [S9] | REF-ethos-u55 |
| TECH-10 | CPU fallback for operators the NPU lacks | other | Smaller NPU | Breaks a zero-fallback requirement; adds CPU load and DRAM round trips per layer | [S9] | REF-ethos-u55 |
| TECH-11 | Large on-chip scratchpad with layer fusion so activations stay on chip | memory | Cuts activation spill to DRAM | SRAM dominates area (67.1 % of the Gemmini system area) | [S3], [S7] | REF-gemmini, REF-tpu-v1 |
| TECH-12 | Camera-SoC organisation: NPU, ISP and video codec sharing DRAM in the package | other | One package without board DRAM; shared frame buffers between ISP, codec and NPU | DRAM bandwidth is shared by every media block | [S10] | REF-sg2002 |

## 4. Gap to the specification

| Requirement | Closest reference | What the reference shows | Gap |
| --- | --- | --- | --- |
| REQ-PERF-005 peak 1.0 TOPS INT8; REQ-PERF-001 WL-01 at 20 frames/s | REF-sg2002 | A camera SoC with a 1.0 TOPS INT8 TPU [S10] | Its array is undocumented; Gemmini's 256 MACs reach 0.512 TOPS only at 1 GHz [A1], so SCS-1 needs about four times the Gemmini array at half the clock |
| REQ-SW-002 every WL-01 operator, the YOLO11 attention block included, on the NPU | REF-coral-npu | A vector unit runs operators the matrix engine lacks [S8] | REF-ethos-u55 sends softmax to the CPU [S9] and REF-nvdla-small has no softmax [S1]; YOLO11's C2PSA attention block [S13] needs softmax and matrix products, so a fixed-function-only NPU misses REQ-SW-002 |
| REQ-PERF-002 WL-03 at 30 frames/s (depthwise-heavy MobileNetV3) | REF-eyeriss-v2 | Row-stationary array sized for compact networks: 1470.6 inferences/s on sparse MobileNet at batch 1 [S6] | A systolic array alone loses most of its utilisation on depthwise layers: Gemmini reaches 18.7 frames/s on MobileNetV2 against 22.8 frames/s on ResNet50 at 1 GHz [S3]; SCS-1 needs a depthwise path beside the array |
| REQ-MEM-003 pipeline DRAM traffic at most 70 % of peak; REQ-MEM-004 512 KiB NPU SRAM | REF-gemmini | 320 KiB of scratchpad and accumulator for 256 MACs; SRAM is 67.1 % of the system area [S3] | No reference shares one 16-bit DDR3L with an ISP and an encoder; spill must be cut by fusion (TECH-11) and weight compression (TECH-07) within 512 KiB |
| REQ-NUM-001 INT8 operands, 24-bit or wider accumulators | REF-gemmini, REF-vta | INT8 inputs with INT32 accumulators [S2][S4] | None for production; Eyeriss v2's 20-bit partial sums [S6] are narrower than REQ-NUM-001 allows |
| REQ-PWR-001 1,000 mW package on WL-12 | REF-nvdla-small | The Gemmini paper measures a 256-PE TPU-like design at 3.0x the power of an NVDLA-like design [S3] | No reference publishes camera-pipeline power; the NPU's share must be shown by the performance model (performance-model.md) |
| REQ-PERF-012 concurrent ISP, encoder and detection on shared DRAM | REF-sg2002 | ISP 5M at 30 frames/s, H.265 5M at 30 frames/s and a 1.0 TOPS TPU with 256 MB SiP DRAM [S10] | No bandwidth or power figures are published for the concurrent case; SCS-1 must model it (WL-12) |

## 5. Findings for the candidates

- Build the main engine from a systolic INT8 array with INT32 accumulators (TECH-01, REF-tpu-v1, REF-gemmini). At the about 1,024 MACs the 1.0 TOPS target implies, a clock of 550 MHz or more is needed for a 10 % margin [A1][A2].
- Rule out a fixed-function-only NPU (TECH-05 or TECH-10 alone): YOLO11's attention block needs softmax and matrix products on the NPU (REQ-SW-002) [S9][S13]. At least one candidate should carry a programmable vector unit (TECH-06, REF-coral-npu).
- Give every candidate a depthwise strategy: a vector-unit path beside the array (TECH-06) or a row-stationary array (TECH-03, REF-eyeriss-v2); a plain systolic array is the weak point on WL-03 [S3][S6].
- Keep the NPU SRAM at 512 KiB and cut DRAM traffic with layer fusion (TECH-11) and compressed weights (TECH-07) rather than more SRAM; a row-stationary array's per-PE scratchpads push SRAM above that budget [S6].
- Reuse one PE for the pilot and production: Gemmini's run-time weight- or output-stationary PE (TECH-02) matches the pilot slice, which computes WL-14 output-stationary on 16 MACs (SMARTCAMERASOC-PR-PPA-BUDGET, latency tree) [S12].

## Competitor coverage

Every product of the S2 Competitor table [S14] is accounted for here. All nine are camera SoCs that put an NPU, an ISP and a video encoder on one die and share DRAM between them, the organisation of TECH-12, whose surveyed instance is REF-sg2002. None of the S2 sources describes the NPU array, its dataflow or its buffers, so the NPU of each is a gap: the products set targets (scorecard and benchmarks), the REF rows set the candidates.

- COMP-rockchip-rv1106g2 and COMP-rockchip-rv1106g3 (RV1106G2, RV1106G3): DDR3L in the package on a 16-bit bus, 256 KB of on-chip shared memory, INT4, INT8 and INT16 supported [S14]: the in-package-DRAM organisation of REF-sg2002 (TECH-12) and the closest match to this design's shared 16-bit DDR3L. Gap: the NPU's array and dataflow are not described.
- COMP-allwinner-v861 (V861): DDR3 in the package, INT8, an NPU beside RISC-V application cores [S14]: the same in-package organisation (TECH-12), read from one Low-confidence source. Gap: NPU organisation not described.
- COMP-ambarella-cv25s and COMP-ambarella-cv72s (CV25S, CV72S): the vendor's CVflow CNN engine with external 32-bit LPDDR memory and no TOPS figure [S14]. Gap: CVflow's structure is not disclosed in the sources read in S2 or S4.
- COMP-rockchip-rv1126b (RV1126B): INT8 with a peak quoted only with sparsity, INT4, INT16 and FP16 also supported, external 32-bit DRAM [S14]. The sparsity claim points to TECH-04, but the dense figure and the mechanism are not stated, so it is a gap.
- COMP-texas-instruments-am62a3 (AM62A3): an INT8 vision processor with external LPDDR4 and inline ECC, beside Cortex-A53 and Cortex-R5F cores [S14]. Gap: the accelerator's organisation is not described in the S2 sources.
- COMP-amlogic-c305x (C305X): an 11 nm camera SoC with external 32-bit DRAM [S14], from one Low-confidence source. Gap: no NPU detail beyond its peak.
- COMP-hailo-15l (Hailo-15L): a vision processor with external DRAM and the vendor's Dataflow Compiler [S14]. Gap: the compute fabric is not described in the sources read.

## Sources

- [S1] NVIDIA, NVDLA hardware repository, `spec/defs/nv_small.spec`, https://raw.githubusercontent.com/nvdla/hw/master/spec/defs/nv_small.spec, source pack `nvdla-nv-small-spec`, page 1 (lines 3-37: INT8 data types, MAC_ATOMIC_C_SIZE_8, MAC_ATOMIC_K_SIZE_8, CBUF_BANK_NUMBER_32, CBUF_BANK_WIDTH_8, CBUF_BANK_DEPTH_512, SDP_LUT_DISABLE, SDP_EW_DISABLE, PDP_ENABLE, CDP_ENABLE), accessed 2026-12-16.
- [S2] UC Berkeley, Gemmini repository, `src/main/scala/gemmini/Configs.scala`, https://raw.githubusercontent.com/ucb-bar/gemmini/master/src/main/scala/gemmini/Configs.scala, source pack `gemmini-configs-scala`, page 1 (lines 24-58: inputType SInt(8), accType SInt(32), spatialArrayOutputType SInt(20), meshRows 16, meshColumns 16, dataflow BOTH, sp_capacity 256 KB, acc_capacity 64 KB, has_nonlinear_activations), accessed 2026-12-16.
- [S3] H. Genc et al., "Gemmini: enabling systematic deep-learning architecture evaluation via full-stack integration", DAC 2021, https://arxiv.org/abs/1911.09925 (read at https://ar5iv.arxiv.org/html/1911.09925): Sec. IV.A Intel 22nm FFL; Fig. 6(a) spatial array 116K µm², scratchpad 544K µm², accumulator 146K µm², SRAMs 67.1 % of area; Sec. IV.B ResNet50 22.8 frames/s and MobileNetV2 18.7 frames/s at 1 GHz; Sec. III.A weight- or output-stationary PEs and a TPU-like design at 3.0x the power of an NVDLA-like design. Accessed 2026-12-16. Not pinned (download refused).
- [S4] Apache TVM, tvm-vta repository, `config/vta_config.json`, https://raw.githubusercontent.com/apache/tvm-vta/main/config/vta_config.json, source pack `vta-config-json`, page 1 (LOG_INP_WIDTH 3, LOG_WGT_WIDTH 3, LOG_ACC_WIDTH 5, LOG_BATCH 0, LOG_BLOCK 4, LOG_UOP_BUFF_SIZE 15, LOG_INP_BUFF_SIZE 15, LOG_WGT_BUFF_SIZE 18, LOG_ACC_BUFF_SIZE 17), accessed 2026-12-16.
- [S5] T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization" (VTA), 2018, https://arxiv.org/abs/1807.04188: decoupled access-execute load, compute and store modules with an ALU for element-wise operations. Accessed 2026-12-16. Not pinned (download refused).
- [S6] Y.-H. Chen, T.-J. Yang, J. Emer and V. Sze, "Eyeriss v2: a flexible accelerator for emerging deep neural networks on mobile devices", IEEE JETCAS 2019, https://arxiv.org/abs/1807.07928 (read at https://ar5iv.arxiv.org/html/1807.07928): Table IV 192 PEs, 192 KB global buffer, 246 KB on-chip SRAM, TSMC 65 nm LP, 200 MHz; Table V 384 MACs; 8-bit weights and activations, 20-bit partial sums; CSC sparse processing; hierarchical mesh NoC; sparse MobileNet 1470.6 inferences/s and 2560.3 inferences/J at batch 1. Accessed 2026-12-16. Not pinned (download refused).
- [S7] N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017, https://arxiv.org/abs/1704.04760, abstract: 65,536 8-bit MAC matrix multiply unit, 92 TOPS peak, 28 MiB software-managed on-chip memory. Accessed 2026-12-16. Not pinned (download refused).
- [S8] Google, Coral NPU repository README, https://raw.githubusercontent.com/google-coral/coralnpu/main/README.md, source pack `coralnpu-readme`, page 1 (lines 1-33: matrix, vector (SIMD) and scalar components; RV32IMF_Zve32x; 128-bit SIMD; 8 KB ITCM; 32 KB DTCM; AXI4), accessed 2026-12-16.
- [S9] Arm, "Arm Cortex-M55 and Ethos-U55", Hot Chips 32 (2020) slides, https://www.hc32.hotchips.org/assets/program/conference/day1/HotChips2020_Edge_Computing_Arm_Cortex-M55.pdf: slide 11 (32, 64, 128 or 256 MAC/cc; 8- or 16-bit activations; efficient weight compression; weight decoder and element-wise engine), slide 12 (autonomous command execution with SRAM as scratch), slide 14 (fixed operator set; softmax falls back to the CPU). Accessed 2026-12-16. Not pinned (download refused).
- [S10] Milk-V, SG2002 chip page, https://milkv.io/chips/sg2002: 1 x C906 at 1 GHz, 1 x C906 at 700 MHz, 1 x Cortex-A53 at 1 GHz; TPU 1 TOPS at INT8; SiP DRAM 256M; ISP 5M at 30 frames/s with HDR and 3D noise reduction; H.265 and H.264 5M at 30 frames/s; 4-lane MIPI CSI. Accessed 2026-12-16. Not pinned (download refused).
- [S11] Project files `docs/product-research/competition/competitors.md` and `benchmarks.md` (SMARTCAMERASOC-PR-COMPETITORS, SMARTCAMERASOC-PR-BENCHMARKS): COMP-rockchip-rv1106g3, COMP-rockchip-rv1126b, BM-01, BM-05, BM-07.
- [S12] Project files `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS) and `ppa-budget.md` (SMARTCAMERASOC-PR-PPA-BUDGET): REQ-PERF-001, REQ-PERF-002, REQ-PERF-005, REQ-PERF-012, REQ-SW-002, REQ-MEM-003, REQ-MEM-004, REQ-NUM-001, REQ-PWR-001; the pilot latency tree.
- [S13] Ultralytics, ultralytics repository, `ultralytics/cfg/models/11/yolo11.yaml`, https://raw.githubusercontent.com/ultralytics/ultralytics/main/ultralytics/cfg/models/11/yolo11.yaml, source pack `yolo11-yaml`, page 1 (backbone layers 0-10 with SPPF and C2PSA; head with nearest upsample, concat and Detect), accessed 2026-12-16.

### Sources not pinned

The session's network policy refused the downloads of [S3], [S5], [S6], [S7] (arxiv.org), [S9] (hc32.hotchips.org) and [S10] (milkv.io); the SG2002 datasheet (https://stm32world.com/images/3/39/SG2002_Datasheet_V1.0_EN.pdf) was refused as well and is not cited. To pin them, save each file in a browser and run `npu-source add <file> --url <url>`.

- [S14] Project file `docs/product-research/competition/competitors.md`, document SMARTCAMERASOC-PR-COMPETITORS (frozen at G2): the Competitor table and the camera pipeline facts.

## Assumptions

- [A1] Derived peaks: two operations per MAC per cycle times the MAC count and a clock; an estimate, never copied into the Peak TOPS column. 1,024 MACs at 550 MHz give 1.126 TOPS, 12.6 % above the 1.0 TOPS of REQ-PERF-005.
- [A2] Years of undated repository sources are the first public release of the design (NVDLA 2017, Gemmini 2019 from its arXiv posting, VTA 2018, Coral NPU 2025); the SG2002 year is its first public product listing (2024). The pinned repository files are the main branch as accessed; their parameters are assumed unchanged since before the as-of date 2026-12-14.
- [A3] The TPU v1 dataflow (weight-stationary systolic) is from the body of [S7], not re-read in this session; row confidence Medium.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | architecture-researcher | First survey for S4: 8 references, 12 techniques, gap to the specification and findings |
| 0.2 | 2026-12-16 | architecture-researcher | Competitor coverage: the nine S2 competitors mapped to the camera-SoC organisation of TECH-12 and REF-sg2002 or named as gaps from the frozen Competitor table [S14] |
