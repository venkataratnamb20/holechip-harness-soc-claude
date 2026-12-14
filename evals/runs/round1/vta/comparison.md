# Comparison: vta run vs ground truth

Run: `evals/runs/round1/vta` (blind brief "Project Otter", concept year 2018). Ground truth: `evals/socs/vta/ground_truth.toml` (VTA default Pynq configuration), read only after G2 was recorded.

**Contamination warning.** The evaluator recognised the brief as TVM's VTA on first reading. The spec rows were written with a stated derivation (DSP and block-RAM budget of the XC7Z020 from Xilinx DS190, the PYNQ-Z1 board article, ResNet operation counts), but the exact buffer split (32, 256, 128 and 32 KB) and the 16 by 16 GEMM tile coincide with the real design, and prior knowledge very likely steered those choices. The high agreement below therefore says little about the plugin's skills; it is recorded for completeness. The scorer's 97/100 is unaffected by values in any case (it scores categories only).

Verdicts: match, within 2x, off, missing, n/a (as in the coral-npu comparison).

| GT category | GT parameter | GT value + unit | our SPEC row | our value | verdict | reason |
| --- | --- | --- | --- | --- | --- | --- |
| Compute | GEMM intrinsic shape | (1 x 16) x (16 x 16) | SPEC-501 | 256 INT8 MACs/cycle, 16 by 16 tile at batch one | match | DSP-budget derivation (SRS A1); recognition likely helped |
| Compute | Pipeline modules | fetch, load, compute, store | SPEC-001 | instruction fetch plus decoupled load, compute and store units with dependency queues | match | The brief names DMA loads and stores and compute/memory arbitration |
| Compute | Instruction width | 128 bits | — | not specified | missing | No skill asks for an ISA encoding at S3 |
| Compute | Micro-op width | 32 bits | SPEC-515 | micro-op storage size only | missing | Same; the spec stops at storage size |
| Compute | ResNet-18 speedup over Cortex-A9 | 4.4x | SPEC-503 | >= 3x | within 2x | Target set below the eventual result; CPU baseline was an estimate |
| Numerics | Input width | 8 bits | SPEC-508 | 8-bit inputs | match | Common quantised format (ADR-0002) |
| Numerics | Weight width | 8 bits | SPEC-508 | 8-bit weights | match | Same |
| Numerics | Accumulator width | 32 bits | SPEC-508 | 32-bit accumulators | match | Same |
| Memory | Micro-op buffer | 32 KiB | SPEC-515 | 32 KB | match | Budget split; recognition likely helped |
| Memory | Input buffer | 32 KiB | SPEC-512 | 32 KB | match | Same |
| Memory | Weight buffer | 256 KiB | SPEC-513 | 256 KB | match | Same |
| Memory | Accumulator buffer | 128 KiB | SPEC-514 | 128 KB | match | Same |
| Interfaces | DMA AXI bus width | 64 bits | SPEC-011 | 64-bit AXI4 master | match | From the device's 64-bit HP ports (DS190) |
| Interfaces | Host and memory interfaces | AXI master DMA, AXI-Lite control, AXI-Stream FIFOs between modules | SPEC-011, SPEC-012, SPEC-001 | AXI4 master, AXI4-Lite slave, dependency queues between units | match | Queue implementation (AXI-Stream) not named |
| Clock | FPGA clock | 100 MHz | SPEC-520 | >= 100 MHz | match | HLS on the -1 speed grade (SRS A2) |
| Process | FPGA device | xc7z020clg484-1 | SPEC-524, SPEC-525 | Zynq-7020, XC7Z020-1CLG400C (PYNQ-Z1) | match | Same device; the package differs because the board article names CLG400 |
| Process | Fabric node | 28 nm | SPEC-525 | 28 nm family | match | From the Zynq product brief |
| Software | Compiler and runtime | TVM back end; driver and JIT runtime; RPC | SPEC-005 | compiler back end, JIT runtime, driver, RPC server | match | Given by the brief |
| Software | Hardware description and toolchain | Vivado HLS C++ (Xilinx only) | SPEC-008 | C-like HLS rebuilt with the vendor's free tool edition | match | Given by the brief |

Verdict counts (19 rows): match 16, within 2x 1, off 0, missing 2, n/a 0.

## Which skill caused each miss

- **Instruction and micro-op widths (missing).** Neither `system-requirements-spec` nor `target-spec-sheet` asks for an ISA or encoding at S3 for an accelerator that exposes an instruction set to a compiler; the NPU template's Compute rows are throughput rows. For a compiler-driven accelerator, the instruction format is a product-level interface (the brief makes the compiler the customer), so the skills should prompt for it.
- **Speedup (within 2x, conservative).** `nlp-workload-catalogue` targets are `[A#]` in S1 and the benchmark-normalization skill has no way to obtain a CPU baseline when no published benchmark exists; the CPU throughput stayed an estimate (BM-05), so the target was set cautiously.
- **What the skills did not cause.** Most matches follow from the brief and two cited documents (DS190, the PYNQ-Z1 article) plus recognition; the FPGA-first adaptations were made against the skills (see the findings list in the hand-back report), not with their help.
