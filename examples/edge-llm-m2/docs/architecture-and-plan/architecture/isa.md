# edge-llm-m2 instruction and descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-ISA | 0.1 | Draft | 2026-12-16 | compiler-engineer |

> The contract between the compiler, the runtime and the hardware of the selected architecture (DP-02, ADR-0005): every command the NPU accepts, what it does and which block of `EDGELLMM2-AP-ARCHITECTURE-SPEC` executes it, for the production die and for the pilot tile.

## 1. Programming model

- **Production: descriptor chains.** The host driver writes chains of 64-byte descriptors into a ring in module DRAM and rings a doorbell on BLK-host-if [A1]. The control core (BLK-ctrl) fetches each chain and issues its descriptors to three queues, load (BLK-dma), compute (BLK-mac-array) and nonlinear (BLK-nonlinear), which run decoupled and synchronise through tags (TECH-09 of `EDGELLMM2-AP-SOTA-SURVEY`). A whole generation, the prefill and every decode step, is one chain set, so the host sleeps from the doorbell to the completion interrupt (REQ-PWR-002).
- **Descriptor header.** Every descriptor starts with an 8-bit opcode, an 8-bit ISA version (1 for this document [A2]), 16 flag bits, a 16-bit tag and a 16-bit wait mask [A1]. The hardware refuses a descriptor whose version differs from its `VERSION` register (S5 register map), and the runtime checks the same register at open, so compiler, runtime and hardware never run with different contracts. After G3 a change is an ECO.
- **Pilot: pin commands.** The pilot tile has no DRAM and no host link; the shuttle board drives a 4-bit command on `ui[3:0]` with a count or address nibble on `ui[7:4]`, data on `uio[7:0]` and results on `uo[7:0]` [S1]. The pilot commands below carry opcodes 0x80 to 0x84 in this table; the 4-bit pin code is the low nibble.

## 2. ISA table

| Opcode | Mnemonic | Format | Operands | Operation | Block | Req |
| --- | --- | --- | --- | --- | --- | --- |
| 0x01 | DMA.LOAD | descriptor | dram_addr, sram_addr, bytes, tag | Copy a tile from DRAM to SRAM: weights with their group scales, activations, KV-cache window | BLK-dma | REQ-MEM-003 |
| 0x02 | DMA.STORE | descriptor | sram_addr, dram_addr, bytes, tag | Copy a tile from SRAM to DRAM: KV-cache append, activation spill, outputs | BLK-dma | REQ-MEM-005 |
| 0x03 | DMA.GATHER | descriptor | table_addr, index_addr, rows, row_bytes, sram_addr | Gather embedding rows by token index | BLK-dma | REQ-PERF-003 |
| 0x04 | DMA.STREAM | descriptor | dram_addr, bytes, cluster_mask, tag | Stream weights and group scales straight into the clusters' weight buffers for decode | BLK-dma | REQ-PERF-003, REQ-MEM-003 |
| 0x05 | DMA.RESHAPE | descriptor | src, dst, h, w, c, mode | Nearest upsample, concatenation and transpose by strided copies | BLK-dma | REQ-PERF-010 |
| 0x10 | GEMM | descriptor | a_addr, b_addr, scale_addr, c_addr, m, n, k, wfmt, group, requant | Matrix multiply: INT8 or W4A8 weights with group-32 scales, INT32 accumulation, requantised write-back | BLK-mac-array | REQ-PERF-004, REQ-PERF-006, REQ-NUM-001, REQ-NUM-002 |
| 0x11 | GEMV | descriptor | x_addr, stream_tag, scale_addr, y_addr, n, k, requant | Matrix-vector product per cluster on streamed W4A8 weights (decode) | BLK-mac-array | REQ-PERF-003, REQ-NUM-002 |
| 0x12 | CONV | descriptor | ifm_addr, w_addr, ofm_addr, h, w, c_in, c_out, kernel, stride, requant | INT8 convolution tiled onto the array | BLK-mac-array | REQ-PERF-010, REQ-PERF-011, REQ-NUM-001 |
| 0x20 | SOFTMAX | descriptor | src, dst, rows, cols, scale, causal | Row-wise softmax with optional causal mask | BLK-nonlinear | REQ-NUM-004 |
| 0x21 | NORM | descriptor | src, dst, rows, cols, gamma, beta, mode | RMSNorm or LayerNorm per row | BLK-nonlinear | REQ-NUM-004 |
| 0x22 | ACT | descriptor | src, gate, dst, count, func | SiLU or GELU by table, optionally times a gate (SwiGLU) | BLK-nonlinear | REQ-NUM-004 |
| 0x23 | ROPE | descriptor | src, dst, rows, head_dim, pos, table | Rotary position embedding on query and key rows | BLK-nonlinear | REQ-NUM-004 |
| 0x24 | EWADD | descriptor | a, b, dst, count, requant | Element-wise (residual) add with requantisation | BLK-nonlinear | — |
| 0x25 | POOL | descriptor | src, dst, h, w, c, kernel, stride, mode | Max or average pooling | BLK-nonlinear | REQ-PERF-010 |
| 0x30 | SYNC | descriptor | wait_mask, signal_tag | Wait for tagged descriptors before issuing the next | BLK-dma | — |
| 0x31 | IRQ | descriptor | vector, status | Raise an MSI to the host when a chain completes | BLK-ctrl | REQ-IF-001 |
| 0x32 | TOKEN.OUT | descriptor | src, ring_addr, bytes | Return logits or results to the host's completion ring | BLK-host-if | REQ-IF-001 |
| 0x33 | PERF.SAMPLE | descriptor | counter_mask, dst | Snapshot the cycle, MAC and DRAM-byte counters for the layer | BLK-ctrl | REQ-DBG-001 |
| 0x80 | P.LOADW | pin command | count | Load weights from `uio` at one 8-bit word per clock | BLK-dma | REQ-IF-006, REQ-IF-005 |
| 0x81 | P.LOADA | pin command | count | Load activations into the latch storage | BLK-sram | REQ-MEM-006, REQ-IF-005 |
| 0x82 | P.RUN | pin command | layer | Run one WL-18 attention or feed-forward layer | BLK-ctrl | REQ-PERF-014, REQ-NUM-008 |
| 0x83 | P.READ | pin command | address | Read back any accumulator or buffer word on the output pins | BLK-ctrl | REQ-DBG-002 |
| 0x84 | P.STATUS | pin command | — | Return the status byte (busy, done, error) | BLK-host-if | REQ-IF-005 |

## 3. Compiler mapping

| Operator (`EDGELLMM2-AP-WORKLOAD-ANALYSIS`) | Prefill | Decode |
| --- | --- | --- |
| Embedding | DMA.GATHER | DMA.GATHER |
| QKV projection, output projection | GEMM | DMA.STREAM, GEMV |
| attention (scores and value product) | GEMM, DMA.STORE (KV append) | DMA.LOAD (KV window), GEMV, DMA.STORE |
| softmax | SOFTMAX (causal) | SOFTMAX |
| FFN | GEMM, ACT (SiLU times gate), GEMM | DMA.STREAM, GEMV, ACT, GEMV |
| norm | NORM (RMSNorm) | NORM |
| activation | ACT | ACT |
| RoPE | ROPE | ROPE |
| residual | EWADD | EWADD |
| LM head | GEMM on the last token | DMA.STREAM, GEMV |
| Vision layers (WL-11, WL-13, WL-14) | CONV, ACT (SiLU), POOL, DMA.RESHAPE, EWADD | — |

- **Host fallbacks.** (1) Tokenisation and sampling: TOKEN.OUT returns the 128,256 INT16 logits of a token, 256.5 KB [S2] [A3], in about 0.08 ms at 3.2 GB/s [S3]; sampling on the host takes well under a millisecond [A3]; together inside the 1 ms token-return leaf of the decode-time budget [S3], so REQ-PERF-003 is unaffected. (2) YOLO box decoding and non-maximum suppression on the host: about 1 ms per frame [A3], pipelined with the next frame's CONV chain, below the 20 ms frame period of 50 frames/s (REQ-PERF-010), so it does not limit throughput.
- **No other fallback.** Every operator of the reference language models and every REQ-NUM-004 operator runs on the chip [S2].

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen): pilot pin map (`ui[3:0]` opcode, `ui[7:4]` address or count nibble, `uio[7:0]` data, `uo[7:0]` results and status).
- [S2] Project files `docs/architecture-and-plan/architecture/workload-analysis.md` (EDGELLMM2-AP-WORKLOAD-ANALYSIS: operators per phase) and `docs/research/sources/llama-stack-sku-list.py` via the workload analysis (vocabulary of 128,256).
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): about 3.2 GB/s effective PCIe Gen3 x4 throughput; 1 ms token-return leaf of the 125 ms decode-time tree.

## Assumptions

- [A1] Descriptor size and header layout chosen by the compiler engineer: 64 bytes, header of opcode (8 bits), version (8), flags (16), tag (16) and wait mask (16), operands in the remaining 56 bytes.
- [A2] ISA version 1 is this document's first approved contract; every incompatible change raises it.
- [A3] Logits returned as INT16: 128,256 x 2 bytes = 256.5 KB per token, 0.08 ms at 3.2 GB/s; host sampling and YOLO post-processing times are estimates for an x86-64 or Arm64 edge host, to be measured with the runtime in S13.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First descriptor set for DP-02 and the pilot pin commands; operator mapping and costed host fallbacks |
