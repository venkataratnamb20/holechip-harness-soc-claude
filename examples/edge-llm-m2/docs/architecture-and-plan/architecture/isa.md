# edge-llm-m2 instruction and descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-ISA | 0.2 | Draft | 2026-12-17 | compiler-engineer |

> The contract between the compiler, the runtime and the hardware of the selected architecture (DP-02, ADR-0005): every command the NPU accepts, what it does, which numerics row of `EDGELLMM2-AP-NUMERICS` defines its arithmetic and which block of `EDGELLMM2-AP-ARCHITECTURE-SPEC` executes it, for the production die and for the pilot tile.

## 1. Programming model

- **Production: descriptor rings.** The host driver writes chains of 64-byte descriptors into a submission ring in module DRAM and writes the new tail index to the `DOORBELL` register of BLK-ctrl [A1]. The control core fetches each descriptor, advances the device-side head index (`RING_HEAD`, read-only to the host) once the descriptor is issued, and issues it to one of three queues, load (BLK-dma), compute (BLK-mac-array) and nonlinear (BLK-nonlinear), which run decoupled and synchronise through tags (TECH-09 of `EDGELLMM2-AP-SOTA-SURVEY`). A chain ends with TOKEN.OUT and IRQ: TOKEN.OUT writes its results and a 16-byte completion record into the completion ring in host memory, and the device advances `COMPL_TAIL`; the host frees ring entries up to `RING_HEAD` and consumes completions up to `COMPL_TAIL` (register map, `EDGELLMM2-AP-REGISTER-MAP`). A whole generation, the prefill and every decode step, is one chain set, so the host sleeps from the doorbell to the completion interrupt (REQ-PWR-002).
- **Descriptor header.** Every descriptor starts with an 8-bit opcode, an 8-bit ISA version (1 for this document [A2]), 16 flag bits, a 16-bit tag and a 16-bit wait mask [A1]. The hardware refuses a descriptor whose version differs from its `VERSION` register, and the runtime checks the same register at open, so compiler, runtime and hardware never run with different contracts. After G3 a change is an ECO.
- **Formats in operands.** `wfmt` selects the weight format of GEMM and GEMV: `INT8`, `INT4` (W4A8), `INT4G32` (W4A8 with UINT8 scales per group of 32, scales at `scale_addr`) [S4]. `afmt` selects the activation format: `INT8`, or `UINT16` for the probability-value product, which the array runs as two unsigned-byte passes (`EDGELLMM2-AP-NUMERICS`). `requant` points at the per-column 31-bit multipliers and shifts of the write-back [S4].
- **RoPE table.** The compiler writes one cos and sin table per model into module DRAM at the address in the `ROPE_BASE` register of BLK-nonlinear: 4,096 positions × (head_dim / 2) pairs × 2 values × 2 bytes (Q1.14), 1 MiB for Llama 3.2 3B (head 128) and 512 KiB for 1B (head 64) [A3]. Before a ROPE command, DMA.LOAD copies the rows of the positions it needs into SRAM (256 bytes per position for 3B), and ROPE's `table` operand is that SRAM address. The 256-entry SiLU and GELU tables are written through `TABLE_SEL` and `TABLE_DATA`; RoPE does not use that path.
- **Pilot: pin commands.** The pilot tile has no DRAM and no host link; the shuttle board drives a 4-bit command on `ui[3:0]` with a count, address or mode nibble on `ui[7:4]`, data on `uio[7:0]` and results on `uo[7:0]` [S1]. The pilot commands below carry opcodes 0x80 to 0x85 in this table; the 4-bit pin code is the low nibble. P.MODE writes the pilot's pin-mode register, which selects the data-port direction and enters the scan test mode (`EDGELLMM2-AP-DFT-PLAN`).

## 2. ISA table

| Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0x01 | DMA.LOAD | descriptor | dram_addr, sram_addr, bytes, tag | Copy a tile from DRAM to SRAM: weights with their group scales, activations, KV-cache window, RoPE table rows | — | BLK-dma | REQ-MEM-003 |
| 0x02 | DMA.STORE | descriptor | sram_addr, dram_addr, bytes, tag | Copy a tile from SRAM to DRAM: KV-cache append, activation spill, outputs | — | BLK-dma | REQ-MEM-005 |
| 0x03 | DMA.GATHER | descriptor | table_addr, index_addr, rows, row_bytes, sram_addr | Gather embedding rows by token index | — | BLK-dma | REQ-PERF-003 |
| 0x04 | DMA.STREAM | descriptor | dram_addr, bytes, cluster_mask, tag | Stream weights and group scales straight into the clusters' weight buffers for decode | — | BLK-dma | REQ-PERF-003, REQ-MEM-003 |
| 0x05 | DMA.RESHAPE | descriptor | src, dst, h, w, c, mode | Nearest upsample, concatenation and transpose by strided copies | — | BLK-dma | REQ-PERF-010 |
| 0x10 | GEMM | descriptor | a_addr, b_addr, scale_addr, c_addr, m, n, k, afmt, wfmt, group, requant | Matrix multiply: INT8, W4A8 or group-scaled W4A8 weights; INT8 activations or UINT16 probabilities in two byte passes; INT32 accumulation; requantised write-back | GEMM (INT8); GEMM (W4A8); GEMM (W4A8 group 32); GEMM (probability x value); requantize | BLK-mac-array | REQ-PERF-002, REQ-PERF-004, REQ-PERF-006, REQ-NUM-001, REQ-NUM-002 |
| 0x11 | GEMV | descriptor | x_addr, stream_tag, scale_addr, y_addr, n, k, afmt, wfmt, requant | Matrix-vector product per cluster in decode: streamed group-scaled W4A8 weights, INT8 keys for the score product, or UINT16 probabilities times INT8 values | GEMM (W4A8 group 32); GEMM (INT8); GEMM (probability x value); requantize | BLK-mac-array | REQ-PERF-003, REQ-NUM-002, REQ-NUM-003 |
| 0x12 | CONV | descriptor | ifm_addr, w_addr, ofm_addr, h, w, c_in, c_out, kernel, stride, pad, groups, requant | INT8 convolution tiled onto the array, with zero padding, stride and channel groups (groups = c_in for depthwise) | CONV; requantize | BLK-mac-array | REQ-PERF-010, REQ-PERF-011, REQ-NUM-001 |
| 0x20 | SOFTMAX | descriptor | src, dst, rows, cols, scale, causal, offset | Row-wise softmax to UINT16 probabilities; with `causal` set, row r sees keys 0 to offset + r and later keys return 0 | softmax; softmax (causal mask) | BLK-nonlinear | REQ-NUM-004 |
| 0x21 | NORM | descriptor | src, dst, rows, cols, gamma, beta, mode | RMSNorm or LayerNorm per row | RMSNorm; LayerNorm | BLK-nonlinear | REQ-NUM-004 |
| 0x22 | ACT | descriptor | src, gate, dst, count, func, requant | SiLU or GELU by table; with `gate` set, the SwiGLU gate multiply silu(gate) x src, requantised | SiLU; GELU; SwiGLU gate | BLK-nonlinear | REQ-NUM-004 |
| 0x23 | ROPE | descriptor | src, dst, rows, head_dim, pos, table | Rotary position embedding on query and key rows, from the cos and sin rows at SRAM address `table` | RoPE | BLK-nonlinear | REQ-NUM-004 |
| 0x24 | EWADD | descriptor | a, b, dst, count, mult_a, mult_b | Element-wise (residual) add with requantisation | EWADD | BLK-nonlinear | REQ-NUM-004 |
| 0x25 | POOL | descriptor | src, dst, h, w, c, kernel, stride, pad, mode | Max or average pooling (average over the real values of each window, up to 8 x 8) | max pool; average pool | BLK-nonlinear | REQ-PERF-010 |
| 0x30 | SYNC | descriptor | wait_mask, signal_tag | Wait for tagged descriptors before issuing the next | — | BLK-dma | — |
| 0x31 | IRQ | descriptor | vector, status | Raise an MSI to the host when a chain completes | — | BLK-ctrl | REQ-IF-001 |
| 0x32 | TOKEN.OUT | descriptor | src, ring_addr, bytes | Return logits or results and a completion record to the host's completion ring | — | BLK-host-if | REQ-IF-001 |
| 0x33 | PERF.SAMPLE | descriptor | counter_mask, dst | Snapshot the cycle, MAC and DRAM-byte counters for the layer | — | BLK-ctrl | REQ-DBG-001 |
| 0x80 | P.LOADW | pin command | count | Load weights from `uio` at one 8-bit word per clock | — | BLK-dma | REQ-IF-006, REQ-IF-005 |
| 0x81 | P.LOADA | pin command | count | Load activations into the latch storage | — | BLK-sram | REQ-MEM-006, REQ-IF-005 |
| 0x82 | P.RUN | pin command | layer | Run one WL-18 attention or feed-forward layer on the pilot's MAC slice and nonlinear units | GEMM (pilot W4A8 24-bit); requantize; softmax; softmax (causal mask); RMSNorm; SiLU; SwiGLU gate; RoPE; EWADD | BLK-ctrl | REQ-PERF-014, REQ-NUM-008 |
| 0x83 | P.READ | pin command | address | Read back any accumulator or buffer word on the output pins | — | BLK-ctrl | REQ-DBG-002 |
| 0x84 | P.STATUS | pin command | — | Return the status byte (busy, done, error) | — | BLK-host-if | REQ-IF-005 |
| 0x85 | P.MODE | pin command | mode | Write the pin-mode register: data-port direction, and scan test mode after the unlock sequence (until reset) | — | BLK-host-if | REQ-IF-005, REQ-DBG-002 |

## 3. Compiler mapping

| Operator (`EDGELLMM2-AP-WORKLOAD-ANALYSIS`) | Prefill | Decode |
| --- | --- | --- |
| Embedding | DMA.GATHER | DMA.GATHER |
| QKV projection, output projection | GEMM (wfmt INT4G32) | DMA.STREAM, GEMV (wfmt INT4G32) |
| attention (scores and value product) | GEMM (wfmt INT8 keys), GEMM (afmt UINT16 probabilities, INT8 values), DMA.STORE (KV append) | DMA.LOAD (KV window), GEMV (INT8 keys), GEMV (afmt UINT16), DMA.STORE |
| softmax | SOFTMAX (causal) | SOFTMAX |
| FFN | GEMM, ACT (SiLU with gate), GEMM | DMA.STREAM, GEMV, ACT (SiLU with gate), GEMV |
| norm | NORM (RMSNorm) | NORM |
| activation | ACT | ACT |
| RoPE | DMA.LOAD (table rows), ROPE | DMA.LOAD (one table row), ROPE |
| residual | EWADD | EWADD |
| LM head | GEMM (wfmt INT8) on the last token | DMA.STREAM, GEMV (wfmt INT8) |
| Vision layers (WL-11, WL-13, WL-14) | CONV (depthwise with groups), ACT (SiLU), POOL, DMA.RESHAPE, EWADD, GEMM (classifier) | — |

- **Every data-transforming command has a golden function.** The Numerics column names the rows of `EDGELLMM2-AP-NUMERICS`; every row's golden function is in the golden run RUN-6803e23f42 with vectors at production size. Commands with `—` only move data, synchronise, signal or configure.
- **YOLO11 attention blocks** (C2PSA) map to GEMM, SOFTMAX on rows of up to 400 positions (a 20 x 20 map) and EWADD [A4].
- **Host fallbacks.** (1) Tokenisation and sampling: TOKEN.OUT returns the 128,256 INT16 logits of a token, 256.5 KB [S2] [A3], in about 0.08 ms at 3.2 GB/s [S3]; sampling on the host takes well under a millisecond [A3]; together inside the 1 ms token-return leaf of the decode-time budget [S3], so REQ-PERF-003 is unaffected. The host runs in D0-active, where it is awake to receive the completion. (2) YOLO box decoding and non-maximum suppression on the host: about 1 ms per frame [A3], pipelined with the next frame's CONV chain, below the 20 ms frame period of 50 frames/s (REQ-PERF-010), so it does not limit throughput.
- **No other fallback.** Every operator of the reference language models and every REQ-NUM-004 operator runs on the chip [S2].
- **ISA version 2 candidates** (not in version 1) [A2]: an arbitrary attention mask for the tree attention of speculative decoding (`EDGELLMM2-AP-SOTA-SURVEY`), and a block-sparse mask for long-context models.

## 4. Review record

| Reviewer | Reviewed | Date | Finding |
| --- | --- | --- | --- |
| compiler-engineer | ISA, compiler mapping | 2026-12-17 | Every operator of `EDGELLMM2-AP-WORKLOAD-ANALYSIS` maps to a command or a costed fallback; CONV padding and groups cover the depthwise kernels of the vision workloads; GEMV has a weight format; every data-transforming command names its Numerics row |
| chief-architect | ISA | 2026-12-17 | Commands and blocks agree with `EDGELLMM2-AP-ARCHITECTURE-SPEC` |

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (EDGELLMM2-PR-INTERFACES, frozen): pilot pin map (`ui[3:0]` opcode, `ui[7:4]` address or count nibble, `uio[7:0]` data, `uo[7:0]` results and status).
- [S2] Project files `docs/architecture-and-plan/architecture/workload-analysis.md` (EDGELLMM2-AP-WORKLOAD-ANALYSIS: operators per phase) and `docs/research/sources/llama-stack-sku-list.py` via the workload analysis (vocabulary of 128,256).
- [S3] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): about 3.2 GB/s effective PCIe Gen3 x4 throughput; 1 ms token-return leaf of the 125 ms decode-time tree.
- [S4] Project file `docs/architecture-and-plan/architecture/numerics.md` (EDGELLMM2-AP-NUMERICS): 4-bit weights in groups of 32 with an unsigned 8-bit scale per group; requantisation by a 31-bit multiplier and right shift.

## Assumptions

- [A1] Descriptor size and header layout chosen by the compiler engineer: 64 bytes, header of opcode (8 bits), version (8), flags (16), tag (16) and wait mask (16), operands in the remaining 56 bytes; ring indices of 16 bits.
- [A2] ISA version 1 is this document's first approved contract; every incompatible change raises it.
- [A3] Logits returned as INT16: 128,256 x 2 bytes = 256.5 KB per token, 0.08 ms at 3.2 GB/s; host sampling and YOLO post-processing times are estimates for an x86-64 or Arm64 edge host, to be measured with the runtime in S13. RoPE table: 4,096 × 64 × 2 × 2 bytes = 1,048,576 bytes (3B), 4,096 × 32 × 2 × 2 = 524,288 bytes (1B).
- [A4] YOLO11's C2PSA block applies self-attention on the 20 x 20 map of a 640 x 640 input (stride 32), 400 positions.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First descriptor set for DP-02 and the pilot pin commands; operator mapping and costed host fallbacks |
| 0.2 | 2026-12-17 | compiler-engineer | Numerics column for every command; `afmt` and `wfmt` on GEMM and GEMV (UINT16 probabilities, INT8 keys); padding and groups on CONV; offset on the causal SOFTMAX; requantisation multipliers on EWADD; padding on POOL; RoPE table in DRAM at ROPE_BASE with its size; ring head and completion indices; P.MODE pin command for the pilot's data port and scan test mode; REQ-PERF-002 on GEMM; dated review record |
