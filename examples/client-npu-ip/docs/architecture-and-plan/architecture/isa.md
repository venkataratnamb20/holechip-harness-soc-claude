# CN-4K instruction and descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-ISA | 0.1 | Draft | 2026-12-16 | compiler-engineer |

**Inputs:** CLIENTNPUIP-AP-WORKLOAD-ANALYSIS (operators), CLIENTNPUIP-AP-ARCHITECTURE-SPEC (Block table), CLIENTNPUIP-AP-NUMERICS (formats), CLIENTNPUIP-PR-SRS (`REQ-SW-`, `REQ-NUM-`), CLIENTNPUIP-PR-INTERFACES.

## 1. Programming model

- The driver writes descriptor chains into one ring per context in system memory and rings that context's doorbell through the AXI4-Lite port of BLK-ctrl. The control processor fetches the chain through BLK-dma, resolves `SYNC` dependencies and dispatches each descriptor to its block; `IRQ` ends a chain with the context's interrupt (REQ-IF-002, REQ-IF-003, REQ-SEC-001).
- Formats: `descriptor` is a fixed-size 64-byte command record read from a ring [A1]; `CSR` is a register access through AXI4-Lite; `SPI` is a pilot command frame on the tile's SPI port. Bit layouts go to CLIENTNPUIP-AP-REGISTER-MAP and the TRM in S5.
- Versioning: every descriptor carries a format version that the compiler, the runtime and the control-processor firmware check; a mismatch stops the chain with an error interrupt instead of misreading a command [A2]. After G3 a format change is an ECO.
- Contexts: each descriptor carries its context number; BLK-dma checks every address against that context's memory window and raises the error interrupt on a violation (REQ-SEC-002).

## 2. ISA table

| Opcode | Mnemonic | Format | Operands | Operation | Block | Req |
| --- | --- | --- | --- | --- | --- | --- |
| 0x01 | DMA.LOAD | descriptor | sys_addr, sram_addr, bytes, stride, tag | Copy a tile from system memory into SRAM (weight streaming, activations) | BLK-dma | REQ-MEM-004, REQ-IF-001 |
| 0x02 | DMA.STORE | descriptor | sram_addr, sys_addr, bytes, stride, tag | Copy a tile from SRAM to system memory (KV-cache append, logits, outputs) | BLK-dma | REQ-MEM-003 |
| 0x03 | DMA.GATHER | descriptor | table_addr, index_addr, rows, row_bytes, sram_addr | Gather embedding rows by token index | BLK-dma | REQ-MEM-004 |
| 0x10 | GEMM | descriptor | a_addr, b_addr, c_addr, m, n, k, wfmt, afmt, ws_mode | Weight-stationary matrix multiply with INT8 or INT4 weights and INT8, INT16 or FP16 activations into INT32 accumulators | BLK-mac-array | REQ-PERF-001, REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-NUM-004 |
| 0x11 | GEMM.ACC | descriptor | a_addr, b_addr, c_addr, m, n, k, wfmt, afmt | Add another K pass into the held accumulators (W4A16 with K above 4096) | BLK-mac-array | REQ-NUM-003 |
| 0x12 | REQUANT | descriptor | c_addr, dst, count, multiplier, shift, ofmt | Requantise INT32 accumulators to INT8 or INT16 on read-out | BLK-mac-array | REQ-NUM-001, REQ-NUM-006 |
| 0x20 | SOFTMAX | descriptor | src, dst, rows, cols, frac_bits, causal | Row-wise fixed-point softmax with optional causal mask | BLK-nonlinear | REQ-NUM-008 |
| 0x21 | NORM | descriptor | src, dst, rows, cols, gamma, beta, mode | RMSNorm or LayerNorm per row | BLK-nonlinear | REQ-NUM-008, REQ-NUM-007 |
| 0x22 | ACT | descriptor | src, dst, count, table | Activation by a 256-entry table (GELU, SiLU, sigmoid, tanh) | BLK-nonlinear | REQ-NUM-009 |
| 0x23 | ROPE | descriptor | src, dst, rows, head_dim, pos, table | Rotary position embedding on query and key rows | BLK-nonlinear | REQ-NUM-005 |
| 0x24 | ELTWISE | descriptor | a, b, dst, count, op | Element-wise add or multiply (residuals, gated FFN, GRU gates) | BLK-nonlinear | REQ-NUM-009 |
| 0x25 | POOL | descriptor | src, dst, h, w, c, window, mode | Max or average pooling | BLK-nonlinear | REQ-PERF-009 |
| 0x26 | LUT.LOAD | descriptor | sys_addr, table | Load an activation table from system memory | BLK-nonlinear | REQ-NUM-009 |
| 0x30 | SYNC | descriptor | wait_mask, signal_tag | Wait for tagged descriptors before issuing the next | BLK-ctrl | — |
| 0x31 | IRQ | descriptor | context, cause | Raise the context's completion or error interrupt | BLK-ctrl | REQ-IF-003 |
| 0x32 | CTX.YIELD | descriptor | context | Yield the array to the other context at a layer boundary | BLK-ctrl | REQ-SEC-001 |
| 0x40 | PERF.SNAP | descriptor | context, dst | Copy the context's counters to memory | BLK-debug | REQ-DBG-001 |
| 0x50 | PILOT.WLOAD | SPI | tile, count | Load 16 stationary weights of the 4x4 tile from the operand stream | BLK-pilot-io | REQ-IF-006, REQ-MEM-005 |
| 0x51 | PILOT.RUN | SPI | rows, mode | Stream activation rows through the tile and return requantised outputs | BLK-pilot-io | REQ-IF-006, REQ-PERF-012 |
| 0x52 | PILOT.READ | SPI | address | Read back a configuration register or accumulator | BLK-pilot-io | REQ-DBG-002 |

## 3. Compiler mapping

- Language models (WL-01 to WL-03): QKV projection, output projection, FFN and LM head map onto `GEMM` (with `GEMM.ACC` for the K = 8192 down-projection in W4A16) and `REQUANT`; attention onto `GEMM`, `SOFTMAX` and `GEMM`; norms onto `NORM`; SiLU and the gate onto `ACT` and `ELTWISE`; RoPE onto `ROPE`; embeddings onto `DMA.GATHER`; weight streaming onto `DMA.LOAD` per layer; the KV-cache append onto `DMA.STORE` (operators of RUN-635189023e).
- WL-06 and WL-07 (MobileNetV3-based segmentation): convolutions lowered to `GEMM` by DMA address generation, hard-swish and sigmoid by `ACT` tables, pooling by `POOL`.
- WL-08 (DeepFilterNet): linear and convolutional layers on `GEMM`, GRU gates on `ACT` (sigmoid, tanh) and `ELTWISE`.
- WL-11 (ResNet50-v1.5): convolutions on `GEMM`, ReLU folded into `REQUANT` clamping, pooling on `POOL`.
- Host fallbacks: tokenisation and sampling of the 200,064 logits per token run on the host CPU, about 0.4 MB of logits per token [A3]; no operator of the workload analysis runs on the host, so no KPI depends on a fallback.

## Sources

- [S1] T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization" (VTA), 2019, https://arxiv.org/abs/1807.04188 (task ISA with decoupled load, compute and store queues).

## Assumptions

- [A1] 64-byte descriptors hold the largest operand list (GEMM) with a version, context and tag field; fixed in S5 [S1].
- [A2] One descriptor-format version for the production core; the pilot uses its own SPI command set with its own version.
- [A3] 200,064 × 2 bytes ≈ 0.4 MB of 16-bit logits per generated token.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First draft: 20 commands on seven blocks, compiler mapping of every workload operator |
