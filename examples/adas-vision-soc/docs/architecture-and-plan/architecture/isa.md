# AVS-1 CNN-engine descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-ISA | 0.3 | Draft | 2026-12-17 | compiler-engineer |

AVS-1 has no instruction set of its own: its CNN engine is programmed with descriptors. This document is the contract between the compiler, the runtime and the hardware: every descriptor the engine accepts, its operands, the numerics it computes (ADASVISIONSOC-AP-NUMERICS) and the block that executes it (ADASVISIONSOC-AP-ARCHITECTURE-SPEC).

## 1. Programming model

- The driver on BLK-cpu builds one descriptor chain per network at load time and writes it into a ring in DRAM; per frame it only patches the input and output addresses and rings a doorbell. The scheduler in BLK-cnn-dma fetches descriptors, resolves `SYNC` tags and dispatches each descriptor to BLK-cnn-array, BLK-cnn-vector or itself, so a whole network runs without a CPU round trip per layer (TECH-10 of ADASVISIONSOC-AP-SOTA-SURVEY, REF-vta).
- Formats: `descriptor` is a fixed-size 64-byte record read from the ring [A1]; `CSR` is a register access by the driver or the safety island. Field widths and bit layouts are in the S5 register map and descriptor layout.
- Long reductions: a `CONV` or `GEMM` whose reduction exceeds the array's 64 rows runs in 64-term passes; the array adds each pass into its 128 KiB accumulator buffer (256 positions x 64 columns of INT32, two banks), and the write-back requantises a position only after its last pass. The compiler orders the loops column fold outer, position chunk of at most 256, row fold inner, so one column fold's weights (at most 4,608 x 64 bytes = 288 KiB) stay in the weight cache while every chunk streams (RUN-2c9dfdb0d9).
- Write-back: `CONV` and `GEMM` requantise to INT8 and apply one activation per descriptor (none, ReLU, SiLU or sigmoid by table), so YOLOX's SiLU after every convolution costs no vector-DSP pass.
- Lockstep is invisible to software: both copies of the array and of the vector DSP execute every descriptor, and BLK-cnn-safety compares them (ADR-0006).
- Versioning: every descriptor carries a 4-bit format version that the hardware checks against its `ENGINE_VERSION` register; the compiler and the runtime refuse to run when their versions differ, so a stale compiler fails loudly instead of misreading a command [A2]. This version of the table is descriptor format 2 (format 1 lacked the pad, stride and streaming operands).

## 2. Descriptor table

| Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0x01 | DMA.LOAD | descriptor | dram_addr, sram_addr, size[3], dram_stride[2], sram_stride[2], tag | Copy a strided 3-D tile from DRAM to SRAM (weights, spilled activations, input frame, vector-DSP program), SECDED-encoded on write | — | BLK-cnn-dma | REQ-MEM-001, REQ-MEM-002 |
| 0x02 | DMA.STORE | descriptor | sram_addr, dram_addr, size[3], sram_stride[2], dram_stride[2], tag | Copy a strided 3-D tile from SRAM to DRAM (activation spill, network outputs) | — | BLK-cnn-dma | REQ-MEM-001, REQ-MEM-003 |
| 0x03 | DMA.STREAM | descriptor | dram_addr, buf_addr, half_bytes, halves, tag | Stream a weight block larger than the weight cache through two halves of it: fill one half while the consumer drains the other, handing halves over by tag | — | BLK-cnn-dma | REQ-PERF-004 |
| 0x10 | CONV | descriptor | ifm_addr, ofm_addr, w_addr, bias_addr, h, w, c, k, kh, kw, stride, pad, pad_value, multiplier, shift, act, act_table | INT8 x INT8 convolution with INT32 accumulation over 64-term passes, padding by pad_value, requantisation to INT8 and the write-back activation | convolution; convolution (pilot WL-12); requantize; ReLU; SiLU; sigmoid | BLK-cnn-array | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-NUM-001 |
| 0x11 | GEMM | descriptor | a_addr, b_addr, c_addr, bias_addr, m, n, k, multiplier, shift, act | INT8 matrix product with INT32 accumulation and requantisation (fully connected layers) | GEMM; requantize; ReLU | BLK-cnn-array | REQ-PERF-002, REQ-NUM-001 |
| 0x20 | ACT.LUT | descriptor | src, dst, count, table_id | SiLU (INT8 out) or sigmoid (UINT8 out) by 256-entry table on the vector DSP, for a tensor not produced by a write-back | SiLU; sigmoid | BLK-cnn-vector | REQ-NUM-002, REQ-NUM-004 |
| 0x21 | POOL | descriptor | src, dst, h, w, c, size, stride, pad, mode, multiplier, shift | Max pooling with -128 padding, or average pooling of the window sum with one requantisation | max pool; average pool | BLK-cnn-vector | REQ-NUM-003 |
| 0x22 | RESIZE | descriptor | src, dst, h, w, c, factor | Nearest-neighbour upsampling of INT8 tensors | nearest upsample | BLK-cnn-vector | REQ-NUM-002 |
| 0x23 | CONCAT | descriptor | src_a, src_b, dst, h, w, c_a, c_b, multiplier_a, shift_a, multiplier_b, shift_b | Channel concatenation with per-input requantisation to a common scale | concatenation | BLK-cnn-vector | REQ-NUM-002 |
| 0x24 | ADD | descriptor | src_a, src_b, dst, count, multiplier_a, multiplier_b, shift | Residual addition of two INT8 tensors with requantisation | residual add | BLK-cnn-vector | REQ-NUM-002, REQ-NUM-003 |
| 0x25 | ARGMAX | descriptor | src, dst, rows, cols, row_stride | Index of the largest INT8 value per row (sign class, lane grid cell, ImageNet class) | arg-max | BLK-cnn-vector | REQ-NUM-003, REQ-PERF-003 |
| 0x30 | SYNC | descriptor | wait_mask, signal_tag | Wait for tagged descriptors to finish before issuing the next | — | BLK-cnn-dma | — |
| 0x31 | IRQ | descriptor | vector | Raise a completion interrupt to BLK-cpu at the end of a network | — | BLK-cnn-dma | REQ-PERF-004 |
| 0x32 | SELFTEST | descriptor | pattern_id, inject_mask | Run a known-answer pattern on both lockstep copies, optionally injecting a fault, and report only the compare flag | — | BLK-cnn-safety | REQ-SAF-010, REQ-SAF-012 |

`SELFTEST` writes no tensor: its result is a pass or fail flag in `ERR_STATUS`, so it names no numerics row. The vector DSP's program is data to the engine: `DMA.LOAD` copies it into the DSP's instruction memory at boot, and the DSP's registers check and start it (ADASVISIONSOC-AP-REGISTER-MAP).

## 3. Compiler mapping

| Network | Operators | Descriptors | Host fallback and cost |
| --- | --- | --- | --- |
| WL-01 YOLOX-S | Focus stem, 3 x 3 and 1 x 1 convolutions with SiLU, bottleneck shortcuts, SPP max pools 5, 9 and 13, CSP and PAFPN concatenations, 2x upsampling, head sigmoid | `CONV` (Focus as one 6 x 6 / 2 / 2 convolution with permuted weights; SiLU and the head sigmoid at write-back), `ADD`, `POOL` (5 x 5 / 1 / 2, either 9 / 1 / 4 and 13 / 1 / 6 or two and three cascaded 5 x 5 pools), `CONCAT`, `RESIZE`, `DMA.*` | Box decoding and non-maximum suppression on BLK-cpu, inside the 5 ms post-processing leaf of the S3 latency tree [S1] |
| WL-04 lane network | ResNet-18 7 x 7 / 2 / 3 stem, 3 x 3 / 2 / 1 max pool, convolutions with ReLU, residual adds, 1 x 1 pool convolution, two fully connected layers, arg-max per row anchor | `CONV`, `POOL`, `ADD`, `GEMM` with its 33.35 MB of weights through `DMA.STREAM` (RUN-91badfb362), `ARGMAX` over 72 rows of 201 cells (the compiler permutes the second layer's output rows so a row anchor's cells are contiguous) | The softmax and expected position over 72 x 200 cells and the lane fit on BLK-cpu, same 5 ms leaf [S1] [S3] |
| WL-06 sign CNN | Three convolutions, pooling, two fully connected layers, class choice | `CONV`, `POOL`, `GEMM`, `ARGMAX` | None |
| WL-10 ResNet50-v1.5 | Convolutions, ReLU, 3 x 3 / 2 / 1 max pool, residual adds, global 7 x 7 average pool, fully connected layer | `CONV`, `POOL` (max and average), `ADD`, `GEMM`, `ARGMAX` | None |
| WL-12 pilot layer | 3 x 3 x 3 x 8 convolution, requantisation, ReLU | `CONV` (the pilot accepts this one form over its byte stream) | Streaming by the devkit microcontroller |

- Every operator of the four networks' layer tables (RUN-2c9dfdb0d9, built from the pinned network sources [S3] [S4]) maps onto a descriptor or a chain; the only host work is the post-processing above, which the S3 latency tree already budgets at 5 ms [S1], so no KPI changes.
- Batch normalisation is folded into the convolution weights and biases by the compiler. Asymmetric activations (a post-ReLU tensor with zero point -128) use `pad_value` and a bias correction, bit-exact against the unsigned convolution (ADASVISIONSOC-AP-NUMERICS).
- The DMA's strides cover every layout change the networks need (channel-first copies, crops for the sign CNN, the lane network's 1800-element flattening [S3]); no network needs a transpose on the vector DSP.

## 4. Compiler review

Reviewed on 2026-12-17 by the compiler-engineer against the layer tables of WL-01, WL-04, WL-06 and WL-10 (RUN-2c9dfdb0d9) and the pilot's WL-12: every layer maps; the operand lists carry what the compiler must set (pads, pad values, strides, activation modes, requantisation pairs); the 64-byte descriptor holds the longest operand list, `CONV` with 17 fields [A1]. Open for S6: the bit layout of each descriptor and the firmware ABI of the vector-DSP kernels.

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): latency leaf "Post-processing and tracking on the CPUs", 5 ms.
- [S2] T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization" (VTA), arXiv:1807.04188, https://arxiv.org/abs/1807.04188 (task-level ISA overlapping compute and memory tasks), read 2026-12-16.
- [S3] cfzd, Ultra-Fast-Lane-Detection `demo.py` and `model/model.py` (source packs `ufld-demo-py`, `ufld-model-py`), retrieved 2026-12-16: softmax over the first 200 cells, expected position and arg-max over 201 cells per row anchor; `fea.view(-1, 1800)`.
- [S4] Megvii, YOLOX repository at tag 0.3.0, `network_blocks.py` and `darknet.py` (source packs `yolox-network-blocks-0-3-0`, `yolox-darknet-0-3-0`), retrieved 2026-12-17: `Focus` (space-to-depth then a 3 x 3 convolution), `SPPBottleneck` with max pools 5, 9 and 13 at stride 1, `CSPLayer` concatenation.

## Assumptions

- [A1] 64-byte descriptors: enough for the longest operand list (`CONV`, 17 fields, the address fields at most 32 bits and the shape fields at most 16 bits) plus the opcode, the version and a tag; confirmed when S6 lays out the fields.
- [A2] One descriptor-format version shared by the production engine and the pilot's `CONV` form; a format change after G3 needs an ECO, a new version number and matching compiler and runtime releases [S2].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First draft: 14 descriptors on four blocks; mapping of WL-01, WL-04, WL-06, WL-10 and WL-12 |
| 0.2 | 2026-12-17 | compiler-engineer | Descriptor format 2: Numerics column; `POOL` padding and average mode (ResNet 3 x 3 / 2 / 1, YOLOX SPP, ResNet-50 global pool); `CONV` pad value and write-back activation; Focus mapped as a 6 x 6 / 2 / 2 `CONV`; strided `DMA.LOAD` and `DMA.STORE`; `DMA.PREFETCH` replaced by `DMA.STREAM` for the lane head; accumulator passes; compiler review |
| 0.3 | 2026-12-17 | compiler-engineer | Re-recorded RUN-376a8c24c0 as RUN-2c9dfdb0d9 after formatting the mapping script; results unchanged |
