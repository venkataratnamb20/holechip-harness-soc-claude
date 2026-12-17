# CN-4K instruction and descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-ISA | 0.3 | Draft | 2026-12-17 | compiler-engineer |

**Inputs:** CLIENTNPUIP-AP-WORKLOAD-ANALYSIS (operators), CLIENTNPUIP-AP-ARCHITECTURE-SPEC (Block table), CLIENTNPUIP-AP-NUMERICS (formats and golden functions), ADR-0006, ADR-0008, CLIENTNPUIP-PR-SRS (`REQ-SW-`, `REQ-NUM-`), CLIENTNPUIP-PR-INTERFACES.

## 1. Programming model

- The driver writes descriptor chains into one ring per context in system memory and rings that context's doorbell through the AXI4-Lite port (REQ-IF-002). The doorbell decoder sits in the always-on domain, so a doorbell also wakes the core from D0-idle or Retention (CLIENTNPUIP-AP-POWER-INTENT). The control processor fetches the chain through BLK-dma, resolves `SYNC` dependencies and dispatches each descriptor to its block; `IRQ` ends a chain with the context's interrupt (REQ-IF-003, REQ-SEC-001). The ring head the hardware has consumed and the last completed descriptor are readable per context (CLIENTNPUIP-AP-REGISTER-MAP).
- Formats: `descriptor` is a fixed-size 64-byte command record read from a ring [A1]; `CSR` is a register sequence through AXI4-Lite; `SPI` is a pilot command frame on the tile's SPI port. Bit layouts go to CLIENTNPUIP-AP-REGISTER-MAP and the TRM in S6.
- Versioning: every descriptor carries a format version that the compiler, the runtime and the control-processor firmware check; a mismatch stops the chain with an error interrupt instead of misreading a command [A2]. After G3 a format change is an ECO.
- Contexts: each descriptor carries its context number; BLK-dma checks every address against that context's memory window and raises the error interrupt on a violation (REQ-SEC-002). The windows are written only by firmware or by the host before it sets the window lock, which only a reset clears.
- Firmware: the SoC root of trust verifies the image in system memory, writes its address and length, and sets the authentication flag; `FW.BOOT` then copies it into the retained bank and releases the control core (REQ-SEC-003). Firmware that the root of trust has not flagged never runs.
- Four-core configuration (REQ-PERF-011, ADR-0008): each core keeps its own rings, windows and interrupts; the compiler splits a model across the cores (attention heads and output columns of every GEMM) and orders the cores with `EVT.SIGNAL` and `EVT.WAIT` over the cluster event wires. One driver and one compiler build serve one to four cores; the core count is read from a register.

## 2. ISA table

Every command that transforms data names the Numerics rows it computes (CLIENTNPUIP-AP-NUMERICS), and every such row has a golden function in RUN-9e3b4cdf33; `—` marks commands that only move, configure or synchronise data.

| Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0x01 | DMA.LOAD | descriptor | sys_addr, sram_addr, bytes, stride, tag | Copy a tile from system memory into SRAM (weight streaming, activations) | — | BLK-dma | REQ-MEM-004, REQ-IF-001 |
| 0x02 | DMA.STORE | descriptor | sram_addr, sys_addr, bytes, stride, tag | Copy a tile from SRAM to system memory (KV-cache append, logits, outputs) | — | BLK-dma | REQ-MEM-003 |
| 0x03 | DMA.GATHER | descriptor | table_addr, index_addr, rows, row_bytes, sram_addr | Gather embedding rows by token index | — | BLK-dma | REQ-MEM-004 |
| 0x10 | GEMM | descriptor | a_addr, b_addr, c_addr, m, n, k, wfmt, afmt, scale_addr, group | Weight-stationary matrix multiply: INT8 or INT4 weights by INT8 activations, INT4 by INT16 with per-channel or per-128 group scales, or FP16; K tiles accumulate in the 48-bit read-out | GEMM (INT8); GEMM (W4A8); GEMM (W4A16); GEMM (W4A16 g128); GEMM (FP16) | BLK-mac-array | REQ-PERF-001, REQ-PERF-002, REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-NUM-004 |
| 0x12 | REQUANT | descriptor | c_addr, dst, count, table_addr, ofmt | Requantise read-out accumulators to INT8 or INT16 with a per-channel multiplier and shift table (one scalar pair for the pilot's per-tensor mode) | requantize; requantize (per channel) | BLK-mac-array | REQ-NUM-001, REQ-NUM-003, REQ-NUM-006 |
| 0x13 | CONV | descriptor | ifm_addr, w_addr, ofm_addr, h, w, cin, cout, kh, kw, stride, pad | Dense convolution: the array controller reads the input map in im2col order and runs it as an INT8 GEMM | conv2d | BLK-mac-array | REQ-NUM-006, REQ-PERF-009 |
| 0x14 | GEMM.I16 | descriptor | a_addr, b_addr, c_addr, m, n, k, a_unsigned | Attention products in four byte passes: INT16 queries by INT16 keys, UINT16 probabilities by INT16 values | GEMM (INT16) | BLK-mac-array | REQ-NUM-003, REQ-NUM-005 |
| 0x20 | SOFTMAX | descriptor | src, dst, rows, cols, frac_bits, ifmt, ofmt, valid_base | Row-wise softmax of INT8 or INT16 logits to UINT8 or UINT16 probabilities, with a causal valid length per row (`valid_base` + row index) | softmax; softmax (long rows); softmax (INT16 masked) | BLK-nonlinear | REQ-NUM-008 |
| 0x21 | NORM | descriptor | src, dst, rows, cols, gamma, beta, mode, fmt | RMSNorm (INT8 or INT16) or LayerNorm per row | RMSNorm; RMSNorm (INT16); LayerNorm | BLK-nonlinear | REQ-NUM-008, REQ-NUM-007 |
| 0x22 | ACT | descriptor | src, dst, count, table, fmt | Activation by a 256-entry INT8 table (GELU, SiLU, sigmoid, tanh) or the interpolated INT16 SiLU table | GELU; SiLU; SiLU (INT16); sigmoid; tanh | BLK-nonlinear | REQ-NUM-009 |
| 0x23 | ROPE | descriptor | src, dst, rows, head_dim, pos, table, fmt | Rotary position embedding on query and key rows (INT8 with a Q1.14 table, INT16 with a Q2.30 table) | RoPE; RoPE (INT16) | BLK-nonlinear | REQ-NUM-005 |
| 0x24 | ELTWISE | descriptor | a, b, dst, count, op, mult_a, mult_b, shift, fmt | Residual add, gated multiply (SwiGLU, GRU gates) or depthwise multiply-accumulate over a window, one channel per lane | residual add; gated multiply; depthwise conv | BLK-nonlinear | REQ-NUM-009, REQ-PERF-006 |
| 0x25 | POOL | descriptor | src, dst, h, w, c, window, stride, mode | Max or average pooling | max pool; average pool | BLK-nonlinear | REQ-PERF-009 |
| 0x26 | LUT.LOAD | descriptor | sys_addr, table | Load an activation table from system memory | — | BLK-nonlinear | REQ-NUM-009 |
| 0x30 | SYNC | descriptor | wait_mask, signal_tag | Wait for tagged descriptors before issuing the next | — | BLK-ctrl | — |
| 0x31 | IRQ | descriptor | context, cause | Raise the context's completion or error interrupt | — | BLK-ctrl | REQ-IF-003 |
| 0x32 | CTX.YIELD | descriptor | context | Yield the array to the other context at a layer boundary | — | BLK-ctrl | REQ-SEC-001 |
| 0x33 | EVT.SIGNAL | descriptor | core_mask, event | Raise a cross-core event on the cluster event wires to the cores in the mask (four-core configuration) | — | BLK-ctrl | REQ-PERF-011 |
| 0x34 | EVT.WAIT | descriptor | event_mask | Wait until every event in the mask has arrived from the other cores, then clear them | — | BLK-ctrl | REQ-PERF-011 |
| 0x40 | PERF.SNAP | descriptor | context, dst | Freeze the context's 64-bit counters into the snapshot registers and copy them to memory | — | BLK-debug | REQ-DBG-001 |
| 0x50 | PILOT.WLOAD | SPI | tile, count | Load 16 stationary weights of the 4x4 tile from the operand stream | — | BLK-pilot-io | REQ-IF-006, REQ-MEM-005 |
| 0x51 | PILOT.RUN | SPI | rows, mode | Stream activation rows through the pilot tile and return requantised outputs (INT8 or INT4 weights) | GEMM (INT8); GEMM (W4A8); requantize | BLK-mac-array | REQ-IF-006, REQ-PERF-012, REQ-NUM-001, REQ-NUM-002 |
| 0x52 | PILOT.READ | SPI | address | Read back a configuration register or accumulator | — | BLK-pilot-io | REQ-DBG-002 |
| 0x53 | PILOT.NL | SPI | rows, cols, nl_sel | Stream rows of at most 16 elements through the pilot's softmax or RMSNorm and return the results | softmax; RMSNorm | BLK-nonlinear | REQ-NUM-008 |
| 0x60 | FW.BOOT | CSR | fw_base, fw_len | After the root of trust sets the authentication flag, copy the image into the retained bank and release the control core (registers FW_BASE, FW_LEN, FW_AUTH and FW_BOOT of the always-on front end) | — | BLK-pmu | REQ-SEC-003 |

Opcode 0x11 (GEMM.ACC in version 0.1, for a W4A16 K split) is retired: the 48-bit read-out holds K = 8192 without a split (ADR-0006).

## 3. Compiler mapping

- **Language models (WL-01 to WL-03):** QKV projection, output projection, FFN and LM head map onto `GEMM` in the W4A16 g128 mode and `REQUANT` (per channel, INT16 out); Q·K^T and P·V onto `GEMM.I16` with `SOFTMAX` (INT16 logits, causal valid length) between them; norms onto `NORM` (RMSNorm, INT16); SiLU and the SwiGLU gate onto `ACT` (SiLU, INT16) and `ELTWISE` (gated multiply); residuals onto `ELTWISE` (residual add); RoPE onto `ROPE` (INT16); embeddings onto `DMA.GATHER`; weight streaming onto `DMA.LOAD` per layer; the KV-cache append onto `DMA.STORE` (operators of RUN-9db2c733be).
- **WL-06 and WL-07 (MobileNetV3-based segmentation):** dense convolutions onto `CONV`, depthwise ones onto `ELTWISE` (depthwise), hard-swish and sigmoid onto `ACT` tables, pooling onto `POOL`.
- **WL-08 (DeepFilterNet):** convolutional and linear layers onto `CONV` and `GEMM`, GRU gates onto `ACT` (sigmoid, tanh) and `ELTWISE` (gated multiply, residual add).
- **WL-11 (ResNet50-v1.5):** convolutions onto `CONV`, ReLU folded into `REQUANT` clamping, residual adds onto `ELTWISE`, max and average pooling onto `POOL`, the classifier onto `GEMM`.
- **Four-core configuration:** the same commands on every core, with `EVT.SIGNAL` and `EVT.WAIT` at layer boundaries where the cores exchange partial results through system memory (ADR-0008).
- **Host work, production:** tokenisation and sampling of the 200,064 logits per token run on the host CPU, about 0.4 MB of logits per token [A3]; no operator of the workload analysis runs on the host, so no KPI depends on a fallback.
- **Pilot host fallbacks (ADR-0001):** the 4x2 tile computes GEMM, requantisation, softmax and RMSNorm only. The dev kit's microcontroller computes WL-13's GELU or SiLU, RoPE, residual adds and LayerNorm between `PILOT.RUN` and `PILOT.NL` passes, with the golden functions of CLIENTNPUIP-AP-NUMERICS as its reference, so the pilot's outputs stay bit-exact to the golden model end to end.

## Sources

- [S1] T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization" (VTA), 2019, https://arxiv.org/abs/1807.04188 (task ISA with decoupled load, compute and store queues).

## Assumptions

- [A1] 64-byte descriptors hold the largest operand list (CONV and GEMM) with a version, context and tag field; fixed in S6 [S1].
- [A2] One descriptor-format version for the production core; the pilot uses its own SPI command set with its own version.
- [A3] 200,064 × 2 bytes ≈ 0.4 MB of 16-bit logits per generated token.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | compiler-engineer | First draft: 20 commands on seven blocks, compiler mapping of every workload operator |
| 0.2 | 2026-12-17 | compiler-engineer | Rework after the independent review: Numerics column mapping every data-transforming command to its golden function; GEMM with group scales and FP16; GEMM.I16 for 16-bit attention operands; CONV; per-channel REQUANT table; INT16 and masked SOFTMAX; EVT.SIGNAL and EVT.WAIT for the four-core configuration (ADR-0008); FW.BOOT; PILOT.NL; GEMM.ACC retired; pilot host fallbacks named |
| 0.3 | 2026-12-17 | compiler-engineer | Re-recorded golden run RUN-4d67b85c11 as RUN-9e3b4cdf33 after formatting the golden model (ruff format and docstring fixes, no code change); results unchanged |
