# NX-1 state-of-the-art architecture survey

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-SOTA-SURVEY | 0.1 | Draft | 2026-12-16 | architecture-researcher |

> Published and shipping NPU and accelerator architectures, and the techniques they use, surveyed before the architecture is chosen. Every row and bullet marked EXAMPLE shows the format only: the six references below are real designs with their published figures as of the template date, but a project surveys for its own specification and its own as-of date, pins every source with `npu-source`, and deletes the marker. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`. `n/a` means the source does not state the value; it is never a zero.

## 1. Scope and method

- EXAMPLE: Question: which published architectures and techniques can meet the frozen specification for decode-bound language-model inference at the edge, and what does each achieve where it is documented?
- EXAMPLE: Where we looked: ISCA, MICRO, HPCA and ASPLOS papers, ISSCC and VLSI chip papers, Hot Chips talks, arXiv, open-source accelerator repositories and vendor datasheets, dated on or before the project's as-of date.
- EXAMPLE: The S2 competitors are covered too: each `COMP-` row maps to a REF row or is named as a gap under `## Competitor coverage`.
- EXAMPLE: Every source is pinned in `docs/research/sources/` with `npu-source fetch` or `npu-source add` and cited by its tag; a value read from a page cites the page in `## Sources`. Peak TOPS and TOPS/W are copied only when the source states them; a value derived from MACs and a clock goes in prose with an assumption tag [A1].

## 2. Reference architectures

| ID | Architecture | Organisation | Year | Kind | Dataflow | Compute | Precision | On-chip memory | Non-GEMM support | Peak TOPS | TOPS/W | Process | Source | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| REF-tpu-v1 | EXAMPLE: Google TPU v1 | Google | 2017 | ASIC | weight-stationary | 256x256 systolic array, 65,536 INT8 MACs | INT8 multiply, INT32 accumulate | 24 MiB unified buffer and 4 MiB accumulators | Activation pipeline (ReLU, sigmoid, tanh); no softmax | 92 | n/a | 28 nm | [S1] | High |
| REF-eyeriss | EXAMPLE: Eyeriss | MIT | 2016 | research | row-stationary | 168 PEs (12x14), one 16-bit MAC each | 16-bit fixed point | 108 KB global buffer | none documented | n/a | n/a | 65 nm | [S2] | High |
| REF-gemmini | EXAMPLE: Gemmini (default configuration) | UC Berkeley | 2019 | open-source | output-stationary | 16x16 systolic array, 256 INT8 MACs; weight- or output-stationary chosen at run time | INT8 inputs, INT32 accumulator | 256 KiB scratchpad and 64 KiB accumulator | Scaling and ReLU on read-out only | n/a | n/a | Intel 22FFL (synthesis) | [S3] | High |
| REF-nvdla-small | EXAMPLE: NVDLA (nv_small) | NVIDIA | 2017 | open-source | other | 64 INT8 MACs (8x8 atomics) | INT8, INT32 accumulator | 128 KB convolution buffer | SDP, PDP and CDP engines; LUT disabled in nv_small | n/a | n/a | n/a | [S4] | High |
| REF-vta | EXAMPLE: VTA (Pynq default) | Apache TVM | 2018 | FPGA | other | 1x16x16 GEMM intrinsic, 256 INT8 MACs | INT8, INT32 accumulator | 256 KiB weight, 128 KiB accumulator and 32 KiB input buffers | ALU for element-wise operations | n/a | n/a | 28 nm FPGA (Zynq-7020) | [S5] | High |
| REF-coral-npu | EXAMPLE: Coral NPU (base design) | Google | 2025 | open-source | other | 256 MACs per cycle matrix engine and a 128-bit RISC-V vector unit | int8, int16, FP16, BF16, FP32 | 8 KB ITCM and 32 KB DTCM | RISC-V vector unit for element-wise and nonlinear operations | 0.512 | n/a | GF 22FDX and TSMC reference flows | [S6] | Medium |

## 3. Techniques

| ID | Technique | Category | Benefit | Cost | Evidence | Refs |
| --- | --- | --- | --- | --- | --- | --- |
| TECH-01 | EXAMPLE: Weight-stationary systolic GEMM | dataflow | High weight reuse on large GEMMs (prefill); simple PEs | Low utilisation on matrix-vector work (batch-1 decode) | [S1] | REF-tpu-v1, REF-gemmini |
| TECH-02 | EXAMPLE: Row-stationary dataflow | dataflow | Minimises data-movement energy across weights, activations and partial sums | Complex PE control and mapping | [S2] | REF-eyeriss |
| TECH-03 | EXAMPLE: Run-time-selectable dataflow | dataflow | One array serves several GEMM shapes | Extra muxing in every PE | [S3] | REF-gemmini |
| TECH-04 | EXAMPLE: Programmable vector unit beside the matrix engine | non-gemm | Softmax, norms and activations without a host round trip | Lower throughput than fixed-function engines | [S6] | REF-coral-npu |
| TECH-05 | EXAMPLE: Fixed-function post-processing engines | non-gemm | High throughput on known operations | No new operation types after tapeout | [S4] | REF-nvdla-small |
| TECH-06 | EXAMPLE: Decoupled access-execute queues | scheduling | Hides DMA latency behind compute | The compiler places the dependency tokens | [S5] | REF-vta |

## 4. Gap to the specification

| Requirement | Closest reference | What the reference shows | Gap |
| --- | --- | --- | --- |
| EXAMPLE: REQ-NUM-004 nonlinear operators in hardware | REF-coral-npu | A programmable vector unit; none of the six documents softmax in fixed-function hardware | A dedicated nonlinear engine is a differentiator, not a copy |
| EXAMPLE: REQ-PERF-001 decode throughput | REF-tpu-v1 | Large-GEMM throughput; no reference reports language-model decode | Decode must be proven by the performance model (`performance-model.md`) |
| EXAMPLE: REQ-MEM-001 DRAM bandwidth | none | No surveyed design targets bandwidth-bound decode | Size the memory interface from the roofline, not from a reference |

## 5. Findings for the candidates

- EXAMPLE: Every surveyed GEMM engine is a systolic or matrix array of a few hundred to tens of thousands of INT8 MACs; the weight-stationary array (TECH-01) is the proven base for prefill, and decode is limited by memory, not by array shape.
- EXAMPLE: Non-GEMM support is the widest spread: none, fixed-function engines (TECH-05) or a vector unit (TECH-04). The candidates in `architecture-selection.md` should cover at least two of these choices.
- EXAMPLE: Published peak TOPS exist for only two of the six references; where a candidate needs a peak, the performance model computes it from MACs and clock [A1].

## Competitor coverage

Every product of the S2 Competitor table (`competitors.md`) is covered here or in a REF row: as a reference architecture when its architecture is disclosed, otherwise with what S2 recorded and why it is a gap. Cite the S2 row IDs and add no number without a tag.

- EXAMPLE: COMP-google-coral-npu (Coral NPU): surveyed as REF-coral-npu; the repository and the matrix-engine guide disclose its compute and memory [S6].
- EXAMPLE: COMP-hailo-10h (Hailo-10H): a gap. S2 holds product figures only (its COMP row and BM rows); no paper, talk or datasheet found discloses its dataflow or memory hierarchy, so it informs the targets, not the candidates.

## Sources

- [S1] EXAMPLE: N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017, https://arxiv.org/abs/1704.04760, source pack `tpu-v1-isca2017`, pp. 1-3, accessed 2026-12-16.
- [S2] EXAMPLE: Y.-H. Chen, T. Krishna, J. Emer and V. Sze, "Eyeriss: an energy-efficient reconfigurable accelerator for deep convolutional neural networks", IEEE JSSC 52(1), 2017, https://doi.org/10.1109/JSSC.2016.2616357, accessed 2026-12-16.
- [S3] EXAMPLE: H. Genc et al., "Gemmini: enabling systematic deep-learning architecture evaluation via full-stack integration", DAC 2021, https://arxiv.org/abs/1911.09925, and the default configuration in https://github.com/ucb-bar/gemmini/blob/master/src/main/scala/gemmini/Configs.scala, accessed 2026-12-16.
- [S4] EXAMPLE: NVDLA nv_small configuration, https://github.com/nvdla/hw/blob/master/spec/defs/nv_small.spec, and the NVDLA primer, https://nvdla.org/primer.html, accessed 2026-12-16.
- [S5] EXAMPLE: VTA default configuration, https://github.com/apache/tvm-vta/blob/main/config/vta_config.json, and T. Moreau et al., https://arxiv.org/abs/1807.04188, accessed 2026-12-16.
- [S6] EXAMPLE: Google, Coral NPU matrix engine and product brief, https://developers.google.com/coral/guides/hardware/arch_ml, accessed 2026-12-16.

## Assumptions

- [A1] EXAMPLE: A peak derived as two operations per MAC per cycle at a stated clock is an estimate, not a published figure; it is never copied into the Peak TOPS column.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: architecture-researcher | EXAMPLE: First survey for S4 |
