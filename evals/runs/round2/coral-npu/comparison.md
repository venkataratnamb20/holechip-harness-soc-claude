# Comparison: Wren (blind run) against Coral NPU ground truth

Run: evals/runs/round2/coral-npu (project `wren`, as of 2025-01-01, pilot fpga, open-source). Ground truth: evals/socs/coral-npu/ground_truth.toml, read after G2 was recorded. One row per ground-truth row, in file order; GT parameter copied verbatim.

Recognition disclosure: the evaluator recognised the brief as Google's Coral NPU (announced October 2025) and loosely recalled "512 GOPS" and a scalar + vector + matrix design. The run derived its numbers from the brief and research, but the 256-MAC matrix engine, the 512 GOPS headline, the AXI manager/subordinate pair and the 22 nm-class node may carry recall bias. Rows where that is likely are marked "recall risk".

Verdict rule: a categorical row is `match` when its headline value is present in the run's spec sheet or SRS; partial coverage is noted. `within 2x` is used for numeric values within a factor of two.

| # | GT category | GT parameter | GT value | Run value | Run evidence | Verdict | Note |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | Compute | Matrix engine MACs per cycle | 256 MACs/cycle (8-bit multiplies) | 256 INT8 MACs per cycle | SPEC-001, REQ-PERF-001 | match | recall risk |
| 2 | Compute | Matrix engine geometry (typical) | N=8, M=8, K=4 | 16 × 16 outer product | srs.md A1 | off | same MAC count, different geometry |
| 3 | Compute | Performance class of the base design | 512 GOPS ('the 512 GOPS range') | at least 512 GOPS INT8 dense at 1 GHz | SPEC-001 | match | recall risk; the run derives it from 256 MACs at 1 GHz |
| 4 | Compute | Instruction set | RV32IMF + RISC-V Vector 1.0 (Zve32x/Zve32f), Zicsr, Zifencei, Zbb | RV32 with F; a vector unit whose ISA the S3 files do not name (ideation said RVV Zve32) | SPEC-020, target-spec-sheet section 1 | off | partial: RV32 F only; RVV, M, Zbb, Zifencei not specified in S3 |
| 5 | Compute | Pipeline and dispatch | 4-stage pipeline; 4-way scalar dispatch, 2-way vector dispatch | not specified | none | missing | micro-architecture left to S4 |
| 6 | Compute | Vector length (default, parameterizable up to 1024) | 128 bits (VLEN) | not specified in S3 (ideation assumed 256) | none | missing | VLEN was dropped between S1 and S3 |
| 7 | Numerics | Supported data types | int8, int16, FP32, FP16, BF16 | INT8, INT16 activations, INT4 weights, FP32 scalar; FP16 and BF16 rejected | SPEC-019, SPEC-020, ADR-0002 | off | 3 of 5 types; ADR-0002 rejected FP16/BF16 for always-on energy |
| 8 | Numerics | Matrix engine accumulator width | 32 bits | INT32 accumulate | SPEC-019, REQ-NUM-001 | match | |
| 9 | Memory | Instruction TCM (default) | 8 KB | 16 KiB | SPEC-016 | within 2x | 2x larger |
| 10 | Memory | Data TCM (default) | 32 KB | 256 KiB | SPEC-015 | off | 8x larger: the run sized local memory to hold WL-03 resident |
| 11 | Memory | TCM 'Highmem' sizing option | up to 1 MB ITCM / 1 MB DTCM | data memory option 64 to 1024 KiB; no instruction-memory option | SPEC-017, REQ-MEM-003 | match | DTCM half matches exactly; ITCM option absent |
| 12 | Interfaces | System interconnect | dual AXI4 128-bit (master for DMA/memory, slave for host control) | AXI4 manager 128-bit for memory; AXI4 subordinate 32-bit for host control | SPEC-022, SPEC-023, ADR-0003 | match | recall risk; subordinate width 32 vs 128 bits |
| 13 | Interfaces | Alternative interconnect variant | TileLink-UL | not specified | none | missing | |
| 14 | Power | Power class of the base design | a few milliwatts (qualitative) | peak active at most 100 mW; always-on average at most 1 mW; WL-10 at most 5 mW | SPEC-009, SPEC-006, SPEC-013 | off | active cap is 20x to 50x the class; the always-on figure is a duty-cycle average, not the same measure |
| 15 | Power | Power management feature | Wait-For-Interrupt (WFI) clock gating | Idle state with clocks gated, wake input and interrupt | SPEC-012, power-states.md | match | mechanism (WFI) not named |
| 16 | Debug | Debug infrastructure | JTAG TAP controller with GDB support | RISC-V external debug over JTAG; open debugger halt, step and memory read | SPEC-031, REQ-DBG-001 | match | |
| 17 | Software | Compilers and frameworks | IREE, TFLM and MLIR compilers; TensorFlow, JAX, PyTorch front ends | open MLIR compiler built on IREE; TensorFlow, PyTorch and JAX | SPEC-025, mrd.md differentiators | match | TFLM not named in the run's own stack |
| 18 | Security | Memory safety / compartmentalisation | CHERI support being designed (design goal, not shipping) | capability-based memory-safety extension as a Could option, plus PMP | SPEC-029, SPEC-030 | match | |
| 19 | Process | Reference implementation flows | validated on GlobalFoundries 22FDX and TSMC advanced nodes | partner 22 nm-class node (pdk other) | SPEC-002, ADR-0001 | match | recall risk; TSMC nodes not named |
| 20 | Process | Open-source physical flow PDK (repo reference flow, WIP) | ASAP7 7.5T predictive PDK | none (FPGA pilot) | ADR-0001 | post-concept | added Oct 2026 |
| 21 | Clock | Target clock, open-source OpenROAD ASAP7 flow (RvvCoreMiniAxi, WIP) | 200 MHz | 1 GHz production target; 50 MHz FPGA | SPEC-002, SPEC-502 | post-concept | |
| 22 | Area | Die footprint, open-source OpenROAD ASAP7 flow (RvvCoreMiniAxi, WIP) | 441.5 x 441.5 µm | at most 1.0 mm² at 22 nm-class | SPEC-014 | post-concept | |

## Counts

| Outcome | Rows |
| --- | --- |
| match | 10 |
| within 2x | 1 |
| off | 5 |
| missing | 3 |
| post-concept | 3 |

Accuracy = (10 + 0.5 × 1) / (22 − 3) = 0.553.

## What the run got wrong and why

- Local data memory 8x too large and active power far above the class: the run sized the memory to keep the WL-03 vision model resident and budgeted peak power for a 1 GHz clock; Coral NPU keeps small TCMs and streams over AXI.
- Floating point: ADR-0002 rejected FP16 and BF16 for always-on energy; the product supports them.
- ISA details (RVV 1.0 Zve32, M, Zbb) and VLEN were in S1 notes but did not reach the S3 spec sheet.
