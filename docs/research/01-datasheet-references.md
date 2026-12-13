# Research note 1: NPU datasheet references

Researched 13 December 2026 for the harness plan ([PLAN.md](../PLAN.md)). All four pages loaded directly.

None of the four is a full production NPU datasheet:

- Only the Columbia document has a pinout and an electrical table.
- The Coral URL now serves the open-source **Coral NPU (RISC-V IP)** page. It is not the Edge TPU module datasheet, so it has no electrical, pinout or thermal data and no 4 TOPS figure.

## Sources

| Key | Document | URL |
| --- | --- | --- |
| TI | Texas Instruments SDAA185, "Neural-Network Processing Unit (NPU) Guide", Feb 2026 | https://www.ti.com/lit/an/sdaa185/sdaa185.pdf |
| COL | Columbia EE6350 "NPU-MNIST Classifier" datasheet V7.1 (student team, undated) | https://www.ee.columbia.edu/~kinget/EE6350_S23/team08_npu_website/embedded_files/NPU_V7.1_Datasheet.pdf |
| GW | Gateworks wiki "venice/npu", modified 2026-03-19 | https://trac.gateworks.com/wiki/venice/npu |
| CORAL | Google for Developers "Coral NPU datasheet", updated 2026-11-10 | https://developers.google.com/coral/guides/hardware/datasheet |

## 1. TI SDAA185: NPU in the C2000 F28P55x MCU

**Compute and layers**
- Integer-only fixed point. Activations are 8-bit; weights are 2, 4 or 8-bit signed; mixed precision per layer.
- Layers: FCONV, GCONV, DWCONV, PWCONV, PWCONVRES, TCONV, FC, AVGPOOL, MAXPOOL.
- Batch size 1 only; channels must be multiples of 4.
- Best for CNNs and MLPs with ReLU. TI says LSTMs and transformers are less well supported.

**Integration and performance**
- Runs alongside the CPU. Each inference sets up DMA; completion is found by polling a flag. Weights sit in flash, buffers in shared SRAM.
- The document contradicts itself: "up to 70x" over the CPU in Sec. 1.2, but 20–30% for larger models in Sec. 14.1.
- MLP results: 64 neurons 0.2146 ms vs 0.2706 ms on the CPU; 128 neurons 0.7116 vs 1.012 ms. At 16 neurons the NPU is slower (0.0252 vs 0.0223 ms) because of transfer overhead.

**Toolchain**
- PyTorch with QAT/PTQ wrappers → ONNX → TVM-based TI MCU Neural Network Compiler. ONNX is the only model format.
- Not stated: TOPS, MAC count, memory sizes, clock, power, process, package.

**Sections:** introduction and limits; development flow; quantization; validation; testing; deployment; MCU interface; on-target test; signal-chain integration; key design decisions; benchmarks.

**Lessons**
- Prefer QAT to PTQ.
- Budget parameters against on-chip memory. 512- and 1024-neuron models (2.5–4.2 MB) did not fit.
- Find the model size at which the NPU starts beating the CPU.
- Time each pipeline stage separately.

## 2. Columbia NPU-MNIST datasheet V7.1

**Architecture**
- MLP engine: input buffer, 2 parallel MACs (8-bit multiply, 16-bit saturating add), 2 ReLU units, a 128-deep output FIFO, an argmax comparator, a debug PISO, a 16-bit config register and two FSMs.
- 8-bit in, 16-bit accumulate, 8-bit out.

**Electrical and pins**
- 6.25 MHz external clock. IO and core supplies 1.0 V; IDD max 20 mA. Typical values only.
- 64 pins: 32 data in, 8 data out, 2 flags, 3 debug, 5 control, 1 clock, 6 VDD, 7 GND.
- Not stated: process, die size, SRAM, measured power, thermal data, absolute maximum ratings, test plan, silicon results.

**Sections:** features; architecture; pinout; electrical; per-block core spec; register spec with reset values; FSM spec; timing; manual vs auto mode; debug mode.

**Lessons**
- A debug scan chain freezes the datapath and shifts out its state for post-silicon debug.
- A manual fallback mode bypasses the FSM.
- Document the register map with reset values and all pin multiplexing.

## 3. Gateworks Venice NPU wiki

**Hardware and software**
- NXP i.MX8M Plus with a VeriSilicon VIP8000 NPU, rated 2.3 TOPS.
- Drivers: proprietary galcore, or the open etnaviv driver in Linux 6.10+.
- Runtimes: Mesa Teflon delegate, NXP VX delegate, NNStreamer.
- Model format: quantized `.tflite`. Python 3.9–3.11 only; numpy below 2.0.

**MobileNet v1 results**

| Stack | CPU | NPU |
| --- | --- | --- |
| Mesa, classification.py | 175 ms | 7.65 ms |
| Mesa, label_image | 176 ms | 14.1 ms |
| NXP stack | 170.5 ms | 3.2 ms |

**Lessons**
- On the same silicon, the driver and runtime stack changes latency by 2–4x.
- Report warm-up separately from steady state.
- Pin dependency versions.

## 4. Google Coral NPU (open RISC-V IP)

**Architecture**
- Scalar core: RV32IMF with a 4-stage pipeline.
- Vector engine: Zve32f, 32 registers of 128 bits. VLEN can be raised to 1024 for LLM-class workloads.
- Matrix engine: quantized outer product, 256 MACs/cycle.
- Memory: 8 KB ITCM and 32 KB DTCM. Bus: AXI4.
- Data types: int8, int16, FP32, FP16, BF16.
- Target workloads include transformers.

**Design and verification**
- RTL in Chisel, with the vector core in SystemVerilog.
- cocotb test suites, an MPACT behavioral simulator, and GDB debug.
- Not stated: clock (so no TOPS), power, process, package.

**Lessons**
- An IP datasheet is organised by engine, ISA, register files, memories, bus and data types.
- A behavioral simulator runs alongside the RTL.
- Vector width is a parameter so the design scales to transformers.

## Synthesis

### What a production NPU datasheet must contain

1. Document ID, revision, date, status.
2. Feature summary: MACs, precision, clock, I/O.
3. Target workloads, plus unsupported ops and limits.
4. Block diagram with a spec per block, including memory sizes.
5. Data types per tensor role and mixed-precision rules.
6. Operator support table with constraints.
7. Register map with reset values.
8. Host interfaces, DMA, interrupt vs polling, debug access.
9. Pin or ball table.
10. Electrical tables with min/typ/max values.
11. Timing diagrams.
12. Operating modes.
13. Benchmarks on named models: warm-up vs steady state, CPU baseline, accuracy after quantization.
14. Software: compiler, runtime API, drivers, model formats, OS versions.
15. Missing from all four sources (industry practice): power and TOPS/W tables, thermal data, absolute maximum ratings, temperature range, package drawing, process, ESD and latch-up, qualification, ordering information, revision history.

### Metrics an edge NPU requirements spec should pin down

- **Throughput:** peak TOPS (MACs × 2 × clock) at a stated precision, and sustained utilisation on target transformer models.
- **Precision:** widths for activations, weights and accumulators; allowed accuracy loss.
- **Op coverage:** MatMul, softmax, LayerNorm, GELU, attention.
- **Memory:** SRAM size and bandwidth, maximum parameter count, external memory bandwidth.
- **Latency:** batch-1 latency or tokens/s, warm-up time, and the model size where NPU transfer overhead stops making the CPU faster.
- **Power:** active and idle mW, TOPS/W, supply rails, IDD max.
- **Interfaces:** host bus, DMA, interrupts.
- **Physical:** process, area, package, temperature and voltage range.
- **Toolchain:** input formats, runtime API, upstream vs vendor driver.
- **Debug and test:** DFT, observability, verification coverage.
