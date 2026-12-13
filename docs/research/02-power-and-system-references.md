# Research note 2: power and system references

Researched 13 December 2026 for the harness plan ([PLAN.md](../PLAN.md)). This note covers provided references 5–8 and the attached Intel Core Ultra 200S datasheet, Volume 1 (doc 832586, rev 007, March 2026).

From the Intel PDF, about 75 pages were read: the table of contents and the NPU, power-management, power-delivery and thermal chapters.

## 5. CSEM: "Neural Processing Unit (NPU): Accelerating neural network inference"

White paper by S. Emery, January 2026 (v2.05, NPU IP v2.1). The demo chip is called FIBONACCI.
URL: https://yoda.csem.ch/server/api/core/bitstreams/956a75f5-83d2-4405-8ef4-f82bca633c27/content

**Architecture**
- Configurable processing elements (PEs): PE count, MACs per PE, memory ports, bus width (8 to 256+ bits), banks and outstanding transactions.
- Single clock. The host configures it over APB; memory is read through OBI ports.
- The NPU fetches its own layer settings from memory.

**Precision and operations**
- 8-bit and/or 16-bit weights and activations.
- Ops: conv, depthwise conv, FC, residual, pointwise, pooling, scale/shift, bias, ReLU.
- **SoftMax runs on the host.** Transformer support is not stated.

**Performance and silicon**
- 910 GOP/s measured; 3.5 TOPS/W (conditions not stated).
- 22 nm chip with two design points:
  - NPU_A: 0.65 V, 4 PEs, 100 MACs, 16-bit, 200 MHz.
  - NPU_B: 0.80 V, 16 PEs, 800 MACs, 8-bit, 600 MHz.
- NPU_B peak works out to 800 × 2 × 600 MHz = 960 GOPS, consistent with the 910 measured.

**Software:** ONNX compiler; a performance and energy estimator trained on cycle-accurate simulation, used for design-space exploration and NAS; bit-accurate validation.

**Lessons**
- One parameterised RTL covers a low-voltage 16-bit point and a high-throughput 8-bit point.
- A calibrated estimator enables early exploration.
- Unsupported ops fall back to the host.

## 6. NXP AN14700: "i.MX RT700 eIQ Neutron NPU Enablement and Performance"

Rev. 2.0, 10 November 2025. URL: https://www.nxp.com/docs/en/application-note/AN14700.pdf

**NPU and host dependency**
- eIQ Neutron N3-64: 64 INT8 MACs/cycle, 41.6 GOPS peak at 325 MHz. It shares the clock of Cortex-M33 CPU0.
- The NPU cannot run alone: CPU0 must stay awake during inference, and interrupts on CPU0 slow the NPU.

**Memory**
- The tensor arena must sit in internal SRAM (up to 5.5 MB is reachable).
- Constants in external flash run 1.52–1.95x slower.

**Power**
- The NPU sits in power domain VDD2_COMP, and firmware clock-gates it around each `Invoke()`.
- 325 MHz needs 1.1 V from an external PMIC.
- Lower clocks save energy per inference: 0.955 ms and 3.7 µJ at 45 MHz, versus 0.134 ms and 7.9 µJ at 325 MHz.

**Software**
- INT8 TFLite → Neutron Converter → LiteRT Micro. Unsupported ops fall back to the M33.
- Converter and SDK versions must match exactly, or the runtime fails.

**Benchmarks** (MLPerf Tiny v1.0, not verified by MLCommons)
- 17.5x to 169x faster than the CPU, with 12.7x to 83x less energy.

**Lessons:** peak GOPS is not real throughput; host wake time limits the power benefit; on-chip SRAM sets the largest deployable model.

## 7. Intel EDC page: "System Power States, ACPI"

Core Ultra 200S datasheet Vol. 1, doc 832586, rev 007, 17 March 2026. It matches PDF pages 75–78.
URL: https://edc.intel.com/content/www/us/en/design/products/platforms/details/arrow-lake-s/core-ultra-200s-series-processors-datasheet-volume-1-of-2/system-power-states-advanced-configuration-and-power-interface-acpi/

- States: G0/S0/C0, G0/S0/Cx, G0/S0ix/Cx, G1/S4, G2/S5, G3.
- Transitions are triggered by SLP_EN, power-button override, wake events or power failure.
- NPU power: not stated.

## 8. Gateworks: "Choosing the Right AI Accelerator | NPU or TPU"

Published November 2024, modified March 2026.
URL: https://www.gateworks.com/choosing-the-right-ai-accelerator-npu-or-tpu-for-edge-and-cloud-applications/

- **NPU:** low-latency edge inference, built into an SoC or on an M.2 card.
  - Examples: NXP i.MX 8M Plus, a Hailo card at 26 TOPS, an NXP Ara240 card at 40 "eTOPS".
- **TPU:** Google's systolic INT8 design for cloud training and inference. The Coral Edge TPU is rated at 4 TOPS.
- **Selection criteria:** edge vs cloud, inference vs training, power, latency, TOPS, vendor software.

## Intel Core Ultra 200S datasheet, Volume 1 (attached PDF)

**Chapters:** revision history, introduction, IDs, package, memory map, security, virtualization, ISA, PECI, GNA 3.5, **NPU (11)**, **power management (12)**, power delivery, electrical, **thermal (15)**, clocks, memory, USB-C, VMD, PCIe, graphics, display, GPIO, interrupts, DMI, eSPI, testability, miscellaneous signals.

### NPU (pp. 71–75)

**Integration**
- Appears to the host as a PCIe device controlled through registers.
- A 32-bit LeonRT microcontroller runs the command and response queues, and is the first core out of reset.

**Compute and memory**
- Two compute tiles, each with 2K MACs and two ACT-SHAVE DSPs (128-bit vector) for ops the MAC array can't map.
- 2 MB SRAM per tile.
- Each tile delivers 4 TOPS INT8 or 2 TFLOPS FP16 at 1 GHz, so about 8 TOPS INT8 for both tiles at 1 GHz (derived). 1 GHz is not the maximum clock.

**Features**
- DMA engines decompress weights on the fly.
- Hardware barriers and FIFOs; a LeonNN scheduler.
- Exploits activation and weight sparsity.
- Listed ops are CNN, LSTM and LRN. Transformer support is not stated.

**Not stated:** NPU power domains, rail, DVFS, D-states and TOPS/W. The rail table lists no NPU rail.

### Power management

**System and core states**
- System states (p. 21): S0ix (Modern Standby), S3, S4, S5.
- Core C-states (p. 82): C1 clock-gates. C6–C10 flush L1/L2, save state to SRAM and drop voltage, possibly to 0 V.
- Intel warns that long-term reliability is not assured unless all idle states are enabled (p. 80).

**Package C-states (pp. 82–87)**

| State | What it adds |
| --- | --- |
| PC3 | Last-level cache flushed; memory in self-refresh |
| PC6 | Base clock off |
| PC8 | Cache voltage removed |
| PC10 | Regulators in low-power mode; crystal off |

- Entry depends on device latency tolerance reports (LTR).
- Modern Standby means PC10 with devices in runtime D3.

**Power delivery**
- On-die linear regulators power-gate cores (p. 110).
- Voltage-droop detection triggers throttling.
- SVID uses 8-bit voltage codes on a per-part calibrated V/F curve.

### Thermal (pp. 179–192)

**Power limits**
- PL1, PL2, PL3 and PL4, with a time constant Tau.
- Platform Psys limits and configurable TDP modes.

**Throttling**
- The thermal control circuit lowers voltage and frequency. Voltage rises before frequency, and frequency falls before voltage.
- If that isn't enough, clocks are duty-cycled at 25% on over a 32 µs period.

**Sensors:** several per tile, accurate to ±5 °C. PROCHOT# can be an input, an output or both.

## Synthesis

### Power requirements a production NPU should specify

1. **State model.**
    - D0 active, D0 idle (clock-gated), D3hot (power-gated, with or without retention) and D3cold.
    - Map these to host S0ix and S3/S4/S5. The device must reach runtime D3 so the host can enter PC10.
    - Report accurate LTR so the device doesn't block deep package states.
2. **Gating hierarchy:** automatic clock gating per tile; power gating per tile; SRAM retention for weights and context; on-die regulators for fast gating.
3. **DVFS:**
    - A voltage-first V/F table with per-part calibration.
    - Publish energy per inference against frequency.
    - Define the supply rails.
4. **Latency budgets:** entry and exit latency and energy per state, including firmware boot and context restore.
5. **Host independence:** an on-chip scheduler, so the host can sleep during inference (avoiding NXP's always-on CPU0).
6. **Budget and protection:**
    - Take part in the package power budget (PL1/PL2/Tau).
    - Accept throttle inputs.
    - Include on-NPU thermal sensors.
    - Detect voltage droop on large MAC-array current steps.
7. **Verification:** cover every state transition, and validate with all low-power states enabled.

### Positioning points for competitor analysis

- **NPU vs TPU:** NPUs are low-power edge inference parts. TPUs are systolic INT8 arrays for cloud training and inference.
- **TOPS ladder:** NXP N3-64 0.04, Coral Edge TPU 4, Intel NPU tile 4 (about 8 for both tiles), Hailo 26, Ara240 40 "eTOPS".
- **Better metrics than peak TOPS:** TOPS/W, µJ per inference, MLPerf results.
- **The gap:** none of these sources claims transformer support. Differentiators for an NLP NPU are:
    - hardware softmax, layernorm and GELU;
    - FP16 alongside INT8;
    - large near-compute SRAM;
    - on-the-fly weight decompression.

### Edge software-stack requirements

- **Model import:** ONNX and INT8 TFLite, with TensorFlow and PyTorch front ends.
- **Compiler:** graph partitioning with CPU fallback; DSP kernels for ops off the MAC array; a memory planner for SRAM vs flash.
- **Quantization:** INT8 PTQ as the baseline, with FP16 or 16-bit paths; batch-norm folding.
- **Runtime:** firmware command queues behind a driver, or an MCU runtime; strict version locking between compiler, microcode and driver.
- **Tooling:** a calibrated performance and energy estimator, a bit-accurate model, and reports at several frequencies.
