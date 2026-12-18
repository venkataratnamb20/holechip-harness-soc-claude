# NX-1 instruction and descriptor set

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-ISA | 0.1 | Draft | 2026-12-16 | compiler-engineer |

> The contract between the compiler and the hardware: every command the NPU accepts, its format, its operands and the block that executes it. Every row and bullet marked EXAMPLE shows the format only: replace it and delete the marker. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`. Every `Block` names a `BLK-` ID of `architecture-spec.md`.

## 1. Programming model

- EXAMPLE: The host driver writes descriptors into a command ring in DRAM; the scheduler in BLK-dma fetches them, resolves the `SYNC` dependencies and dispatches each descriptor to its block. Descriptors are fixed-size records; a layer is a short descriptor chain built by the compiler.
- EXAMPLE: Formats: `descriptor` is a fixed-size command record read from the ring; `CSR` is a register access by the control core. Field widths and the exact bit layout go to the register map and the TRM in S5.
- EXAMPLE: Versioning: the descriptor format carries a version field that the runtime and the compiler both check, so a compiler and a driver of different versions refuse to run rather than misread a command [A1].

## 2. ISA table

| Opcode | Mnemonic | Format | Operands | Operation | Numerics | Block | Req |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0x01 | DMA.LOAD | descriptor | dram_addr, sram_addr, bytes, tag | EXAMPLE: Copy a tile from DRAM to SRAM, optionally decompressing weights | — | BLK-dma | REQ-MEM-001 |
| 0x02 | DMA.STORE | descriptor | sram_addr, dram_addr, bytes, tag | EXAMPLE: Copy a tile from SRAM to DRAM (KV-cache append, outputs) | — | BLK-dma | REQ-MEM-002 |
| 0x10 | GEMM | descriptor | a_addr (a), b_addr (b, packed_b), c_addr, m, n, k, wfmt, afmt, multiplier, shift, zero_point | EXAMPLE: Matrix multiply with INT4 or INT8 weights, INT8 activations and INT32 accumulation, requantized on write-back | GEMM; GEMM (W4A8); requantize | BLK-mac-array | REQ-PERF-001, REQ-NUM-003 |
| 0x20 | SOFTMAX | descriptor | src (logits), dst, rows, cols, frac_bits | EXAMPLE: Row-wise softmax with causal masking | softmax; softmax (long rows) | BLK-nonlinear | REQ-NUM-004 |
| 0x21 | NORM | descriptor | src (x), dst, rows, cols, gamma, mode | EXAMPLE: RMSNorm per row | RMSNorm | BLK-nonlinear | REQ-NUM-004 |
| 0x22 | ACT | descriptor | src (x), dst, count, func, in_frac_bits, out_frac_bits | EXAMPLE: GELU or SiLU by lookup table | GELU; SiLU | BLK-nonlinear | REQ-NUM-004 |
| 0x23 | ROPE | descriptor | src (x), dst, rows, head_dim, pos, table | EXAMPLE: Rotary position embedding on query and key rows, from the table at `table` | RoPE | BLK-nonlinear | REQ-NUM-004 |
| 0x30 | SYNC | descriptor | wait_mask, signal_tag | EXAMPLE: Wait for tagged descriptors to finish before issuing the next | — | BLK-dma | — |
| 0x31 | IRQ | descriptor | vector | EXAMPLE: Raise an interrupt to the host when a chain completes | — | BLK-ctrl-core | — |

Every operand names the golden-function parameter it supplies, in brackets when the names differ. The operand widths and where each is carried (descriptor field, register, table in memory) are listed here and fixed bit by bit in S5.

## Operands not carried

Golden-function parameters that no operand carries, per command, each with its reason. G3 `isa_operands_complete` fails a parameter that is neither in the Operands cell nor here.

- EXAMPLE: GEMM: acc is the accumulator, produced by the multiply inside the command and never visible to the compiler; acc_bits, a_bits, b_bits, bits and signed are fixed by the formats that `wfmt` and `afmt` select [A1].
- EXAMPLE: NORM: gamma_frac_bits, out_frac_bits and eps are constants of the norm unit, fixed in hardware at the golden function's defaults [A1].
- EXAMPLE: ROPE: frac_bits is the fixed binary point of the rotation table [A1].

## 3. Compiler mapping

- EXAMPLE: Every operator of `workload-analysis.md` maps onto one opcode or a chain: QKV, output projection, FFN and LM head onto `GEMM`; attention onto `GEMM`, `SOFTMAX` and `GEMM`; norms onto `NORM`; activations onto `ACT`; RoPE onto `ROPE`. An operator without an opcode runs on the host CPU and is listed here with its cost.
- EXAMPLE: Weight compression, when the design point uses it, is invisible to the compiler: `DMA.LOAD` decompresses in flight.

## Sources

- [S1] EXAMPLE: T. Moreau et al., "A hardware-software blueprint for flexible deep learning specialization" (VTA), IEEE Micro 2019, https://arxiv.org/abs/1807.04188, accessed 2026-12-16 (decoupled load, compute and store queues).

## Assumptions

- [A1] EXAMPLE: A single descriptor-format version for the pilot and the production target; a format change after G3 needs an ECO, a new version number and matching compiler and driver releases [S1].

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: compiler-engineer | EXAMPLE: First draft of the descriptor set |
