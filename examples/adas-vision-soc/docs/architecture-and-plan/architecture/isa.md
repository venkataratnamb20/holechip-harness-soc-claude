# AVS-1 CNN-engine descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-ISA | 0.1 | Draft | 2026-12-16 | compiler-engineer |

AVS-1 has no instruction set of its own: its CNN engine is programmed with descriptors. This document is the contract between the compiler, the runtime and the hardware: every descriptor the engine accepts, its operands, and the block that executes it (ADASVISIONSOC-AP-ARCHITECTURE-SPEC).

## 1. Programming model

- The driver on BLK-cpu builds one descriptor chain per network at load time and writes it into a ring in DRAM; per frame it only patches the input and output addresses and rings a doorbell. The scheduler in BLK-cnn-dma fetches descriptors, resolves `SYNC` tags and dispatches each descriptor to BLK-cnn-array, BLK-cnn-vector or itself, so a whole network runs without a CPU round trip per layer (TECH-10 of ADASVISIONSOC-AP-SOTA-SURVEY, REF-vta).
- Formats: `descriptor` is a fixed-size 64-byte record read from the ring [A1]; `CSR` is a register access by the driver or the safety island. Field widths and bit layouts go to the S5 register map.
- Lockstep is invisible to software: both copies of the array and of the vector DSP execute every descriptor, and BLK-cnn-safety compares them (ADR-0006).
- Versioning: every descriptor carries a 4-bit format version that the hardware checks against its `ENGINE_VERSION` register; the compiler and the runtime refuse to run when their versions differ, so a stale compiler fails loudly instead of misreading a command [A2].

## 2. Descriptor table

| Opcode | Mnemonic | Format | Operands | Operation | Block | Req |
| --- | --- | --- | --- | --- | --- | --- |
| 0x01 | DMA.LOAD | descriptor | dram_addr, sram_addr, bytes, tag | Copy a tile from DRAM to SRAM (weights, spilled activations, input frame), SECDED-encoded on write | BLK-cnn-dma | REQ-MEM-001, REQ-MEM-002 |
| 0x02 | DMA.STORE | descriptor | sram_addr, dram_addr, bytes, tag | Copy a tile from SRAM to DRAM (activation spill, network outputs) | BLK-cnn-dma | REQ-MEM-001, REQ-MEM-003 |
| 0x03 | DMA.PREFETCH | descriptor | dram_addr, sram_addr, bytes, tag | Stream the next layer's weights into the weight cache while the current layer computes | BLK-cnn-dma | REQ-PERF-004 |
| 0x10 | CONV | descriptor | ifm_addr, ofm_addr, w_addr, bias_addr, h, w, c, k, kh, kw, stride, pad, multiplier, shift, relu | INT8 x INT8 convolution with INT32 accumulation, requantisation to INT8 and optional ReLU on write-back | BLK-cnn-array | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-NUM-001 |
| 0x11 | GEMM | descriptor | a_addr, b_addr, c_addr, bias_addr, m, n, k, multiplier, shift, relu | INT8 matrix product with INT32 accumulation and requantisation (fully connected layers) | BLK-cnn-array | REQ-PERF-002, REQ-NUM-001 |
| 0x20 | ACT.LUT | descriptor | src, dst, count, table_id | SiLU (INT8 out) or sigmoid (UINT8 out) by 256-entry table | BLK-cnn-vector | REQ-NUM-002, REQ-NUM-004 |
| 0x21 | POOL | descriptor | src, dst, h, w, c, size, stride | Max pooling of INT8 tensors | BLK-cnn-vector | REQ-NUM-003 |
| 0x22 | RESIZE | descriptor | src, dst, h, w, c, factor | Nearest-neighbour upsampling of INT8 tensors | BLK-cnn-vector | REQ-NUM-002 |
| 0x23 | CONCAT | descriptor | src_a, src_b, dst, h, w, c_a, c_b | Channel concatenation with per-input requantisation to a common scale | BLK-cnn-vector | REQ-NUM-002 |
| 0x24 | ADD | descriptor | src_a, src_b, dst, count, multiplier_a, multiplier_b, shift | Residual addition of two INT8 tensors with requantisation | BLK-cnn-vector | REQ-NUM-002, REQ-NUM-003 |
| 0x25 | ARGMAX | descriptor | src, dst, rows, cols | Index of the largest INT8 value per row (sign class, lane grid cell) | BLK-cnn-vector | REQ-NUM-003, REQ-PERF-003 |
| 0x30 | SYNC | descriptor | wait_mask, signal_tag | Wait for tagged descriptors to finish before issuing the next | BLK-cnn-dma | — |
| 0x31 | IRQ | descriptor | vector | Raise a completion interrupt to BLK-cpu at the end of a network | BLK-cnn-dma | REQ-PERF-004 |
| 0x32 | SELFTEST | descriptor | pattern_id, inject_mask | Run a known-answer pattern on both lockstep copies, optionally injecting a fault, and report the compare result | BLK-cnn-safety | REQ-SAF-010, REQ-SAF-012 |

## 3. Compiler mapping

| Network | Operators | Descriptors | Host fallback and cost |
| --- | --- | --- | --- |
| WL-01 YOLOX-S | 3 x 3 and 1 x 1 convolutions, SiLU, bottleneck shortcuts, upsampling, concatenation, head sigmoid | CONV, ACT.LUT, ADD, RESIZE, CONCAT, DMA.* | Box decoding and non-maximum suppression on BLK-cpu, inside the 5 ms post-processing leaf of the S3 latency tree [S1] |
| WL-04 lane network | ResNet-18 convolutions with ReLU, max pool, residual adds, 1 x 1 pool convolution, two fully connected layers, arg-max per row anchor | CONV, POOL, ADD, GEMM, ARGMAX, DMA.PREFETCH for the 33.35 M head weights (RUN-182a0807b9) | Lane point extraction from the arg-max indices on BLK-cpu, same 5 ms leaf [S1] |
| WL-06 sign CNN | Three convolutions, pooling, two fully connected layers, class choice | CONV, POOL, GEMM, ARGMAX | None |
| WL-10 ResNet50-v1.5 | Convolutions, ReLU, max pool, residual adds, fully connected layer | CONV, POOL, ADD, GEMM, ARGMAX | None |
| WL-12 pilot layer | 3 x 3 x 3 x 8 convolution, requantisation, ReLU | CONV (the pilot accepts this one form over its byte stream) | Streaming by the devkit microcontroller |

- Every operator of ADASVISIONSOC-AP-WORKLOAD-ANALYSIS maps onto a descriptor or a chain; the only host work is the post-processing above, which the S3 latency tree already budgets at 5 ms [S1], so no KPI changes.
- Batch normalisation is folded into the convolution weights and biases by the compiler; SiLU could later be fused into CONV's write-back if the vector DSP becomes the bottleneck (an ECO after G3).

## Sources

- [S1] Project file `docs/product-research/requirements/ppa-budget.md` (ADASVISIONSOC-PR-PPA-BUDGET): latency leaf "Post-processing and tracking on the CPUs", 5 ms.
- [S2] T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization" (VTA), arXiv:1807.04188, https://arxiv.org/abs/1807.04188 (task-level ISA overlapping compute and memory tasks), read 2026-12-16.

## Assumptions

- [A1] 64-byte descriptors: enough for the largest operand list (CONV, 15 fields of at most 32 bits) plus the opcode, the version and a tag; confirmed when S5 lays out the fields.
- [A2] One descriptor-format version shared by the production engine and the pilot's CONV form; a format change after G3 needs an ECO, a new version number and matching compiler and runtime releases [S2].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First draft: 14 descriptors on four blocks; mapping of WL-01, WL-04, WL-06, WL-10 and WL-12 |
