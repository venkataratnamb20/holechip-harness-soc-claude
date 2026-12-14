# Otter open accelerator target specification

**Product:** Otter open deep-learning accelerator and compiler stack for FPGA SoC boards
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Target
**Owner:** chief-architect
**Derived from:** `docs/requirements/srs.md`, `docs/requirements/ppa-budget.md`, `docs/competition/scorecard.md`
**Chief-architect review:** PPA budget and this sheet reviewed and accepted by chief-architect on 2026-12-14; decisions in ADR-0001, ADR-0002 and ADR-0003.

> Target specification: every value is a design target traced to a `REQ-` ID. The production table describes the parameterised release; the pilot table describes the default build on the PYNQ-Z1 board (ADR-0001).

## 1. Key features

- Open, end-to-end stack: the team's compiler back end, JIT runtime, driver and RPC target the accelerator (SPEC-005).
- Editable HLS source with shapes, data widths and buffer sizes as parameters (SPEC-002 to SPEC-004, SPEC-008).
- Explicit load, GEMM, ALU and store instructions with decoupled units for studying compute and memory arbitration (SPEC-001, SPEC-507).
- At least 3 [A2] times end-to-end speedup over the board's CPU on ResNet-18 (SPEC-503).
- Runs on a low-cost FPGA SoC board, with a bit-exact workstation simulator (SPEC-524, SPEC-006).

## 2. Block diagram

```mermaid
flowchart LR
  LAPTOP["Laptop: compiler + RPC client"] -->|Ethernet RPC| ARM["ARM host: RPC server, JIT runtime, driver"]
  ARM -->|AXI4-Lite| FETCH["Instruction fetch"]
  FETCH --> LOAD["Load unit"]
  FETCH --> COMP["Compute unit: GEMM core + ALU"]
  FETCH --> STORE["Store unit"]
  LOAD <-->|dependency queues| COMP
  COMP <-->|dependency queues| STORE
  LOAD --> BUF["Input, weight, micro-op buffers"]
  COMP --> ACC["Accumulator buffer"]
  STORE --> OUT["Output buffer"]
  LOAD -->|AXI4 DMA| DDR[("Board DDR3")]
  STORE -->|AXI4 DMA| DDR
```

## 3. Production target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-001 | Compute | Instruction classes and execution model | — | load, store, GEMM and ALU instructions; decoupled load, compute and store units synchronised by dependency queues | — | — | all configurations | REQ-PERF-007 | [A1] | Medium |
| SPEC-002 | Compute | GEMM shape | — | batch, input-block and output-block sizes set by parameters | — | — | one configuration file | REQ-SW-004 | [A1] | High |
| SPEC-003 | Numerics | Data widths | — | input, weight and accumulator widths set by parameters | — | — | one configuration file | REQ-NUM-002 | [A1] | High |
| SPEC-004 | Memory | On-chip buffer sizes | — | every buffer size set by parameters | — | — | one configuration file | REQ-MEM-006 | [A1] | High |
| SPEC-005 | Software | Compiler stack | — | the team's compiler back end, JIT runtime, user-space driver, RPC server | — | — | — | REQ-SW-001, REQ-SW-002 | [A1] | High |
| SPEC-006 | Software | Simulator agreement with the board, WL-08 | 100 [A2] | — | — | % of outputs | ResNet-18 | REQ-SW-003 | WL-08 | Medium |
| SPEC-007 | Software | Licence | — | same open-source licence as the team's compiler | — | — | hardware and software | REQ-SW-005 | [A1] | High |
| SPEC-008 | Software | Hardware source language | — | C-like HLS, rebuilt with the vendor's free tool edition | — | — | — | REQ-SW-006 | [A1] | Medium |
| SPEC-009 | Software | Parameter sets running WL-07 without compiler changes | 2 [A2] | — | — | sets | ResNet-18 | REQ-SW-004 | WL-07 | Medium |
| SPEC-010 | Software | Second FPGA board family | — | WL-01 runs after a configuration change only | — | — | — | REQ-SW-008 | [A1] | Low |
| SPEC-011 | Interfaces | DMA port | — | AMBA AXI4 master | 64 [S1] | bits | high-performance port of the processing system | REQ-IF-001 | [S1] | High |
| SPEC-012 | Interfaces | Control port | — | AMBA AXI4-Lite slave, 32-bit registers | — | — | — | REQ-IF-002 | [A1] | High |
| SPEC-013 | Interfaces | Completion flag latency | — | — | 10 [A3] | cycles | after the final instruction | REQ-IF-003 | [A3] | Medium |
| SPEC-014 | Debug | Cycle counters | — | per load, compute and store unit | — | — | readable by the runtime | REQ-DBG-001 | [A1] | High |
| SPEC-015 | Debug | Simulator instruction trace | — | every executed instruction with its cycle | — | — | — | REQ-DBG-002 | [A1] | High |
| SPEC-016 | Process | Tool flow | — | vendor HLS and implementation tools, version pinned in the toolchain lock | — | — | — | REQ-PROC-002 | [A1] | Medium |
| SPEC-017 | Software | Bottleneck network coverage, WL-06 | — | ResNet-50 compiles and runs | — | — | — | REQ-SW-009 | WL-06 | Low |
| SPEC-018 | Software | Tutorials | — | installation to WL-01 on the board | — | — | — | REQ-SW-007 | [A1] | Medium |

## 4. Pilot tile target

| ID | Category | Parameter | Min | Typ | Max | Unit | Conditions | Req | Basis | Confidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SPEC-501 | Compute | GEMM core width | — | 256 [A4] | — | INT8 MACs/cycle | default configuration, 16 by 16 tile at batch one | REQ-PERF-004 | [A4] | Medium |
| SPEC-502 | Compute | Peak INT8 compute | 51.2 [A4] | — | — | GOPS | 100 [A4] MHz | REQ-PERF-005 | [A4] | Medium |
| SPEC-503 | Compute | End-to-end speedup over the board CPU, WL-01 | 3 [A2] | — | — | x | ResNet-18, batch one, over RPC | REQ-PERF-001 | WL-01 | Low |
| SPEC-504 | Compute | Convolution-layer speedup, WL-02 | 10 [A2] | — | — | x | ResNet-18 convolution layers | REQ-PERF-002 | WL-02 | Low |
| SPEC-505 | Compute | Latency per image, WL-03 | — | — | 500 [A2] | ms | ResNet-18, batch one | REQ-PERF-003 | WL-03 | Low |
| SPEC-506 | Compute | End-to-end speedup, WL-05 | 3 [A2] | — | — | x | ResNet-34 | REQ-PERF-006 | WL-05 | Low |
| SPEC-507 | Compute | Load, compute and store overlap | — | all three units active in the same cycle | — | — | WL-09 simulation | REQ-PERF-007 | [A1] | Medium |
| SPEC-508 | Numerics | Default data types | — | 8-bit inputs and weights, 32-bit accumulators | — | — | ADR-0002 | REQ-NUM-001 | [A4] | High |
| SPEC-509 | Numerics | Top-1 accuracy relative to FP32, WL-04 | 99 [A2] | — | — | % | ImageNet validation | REQ-NUM-003 | WL-04 | Medium |
| SPEC-510 | Numerics | Golden-model agreement, WL-09 | 100 [A2] | — | — | % of outputs | one ResNet-18 3x3 layer | REQ-NUM-004 | WL-09 | High |
| SPEC-511 | Numerics | ALU operations | — | ReLU, max-pooling, shift-based requantisation | — | — | — | REQ-NUM-005 | [A1] | Medium |
| SPEC-512 | Memory | Input buffer | — | 32 [A4] | — | KB | — | REQ-MEM-001 | [A4] | Medium |
| SPEC-513 | Memory | Weight buffer | — | 256 [A4] | — | KB | — | REQ-MEM-002 | [A4] | Medium |
| SPEC-514 | Memory | Accumulator buffer | — | 128 [A4] | — | KB | 32-bit entries | REQ-MEM-003 | [A4] | Medium |
| SPEC-515 | Memory | Micro-op storage and output buffer | — | 32 [A4] each | — | KB | — | REQ-MEM-004 | [A4] | Medium |
| SPEC-516 | Memory | Sustained DMA read bandwidth | 0.8 [A4] | — | — | GB/s | streaming test | REQ-MEM-005 | [A4] | Low |
| SPEC-517 | Area | DSP slices used | — | — | 198 [A5] | slices | of 220 [S1] | REQ-AREA-001 | [S1] | Medium |
| SPEC-518 | Area | LUTs used | — | — | 42560 [A5] | LUTs | of 53200 [S1] | REQ-AREA-002 | [S1] | Medium |
| SPEC-519 | Area | Block RAM used | — | — | 490 [A5] | KB | of 4.9 [S1] Mb | REQ-AREA-003 | [S1] | Medium |
| SPEC-520 | Clock | Fabric clock | 100 [A4] | — | — | MHz | -1 speed grade, post-route | REQ-CLK-001 | [A4] | Medium |
| SPEC-521 | Power | Board power running WL-01 | — | — | 5000 [A5] | mW | at the board supply | REQ-PWR-001 | [A5] | Low |
| SPEC-522 | Power | Power states | — | active, idle, unconfigured, off | — | — | power-states.md | REQ-PWR-002 | [A1] | Medium |
| SPEC-523 | Interfaces | RPC link | — | compiler RPC over Gigabit Ethernet | — | — | — | REQ-IF-004 | [S2] | High |
| SPEC-524 | Package | Board and device package | — | PYNQ-Z1 board, XC7Z020-1CLG400C | — | — | — | REQ-PKG-001 | [S2] | High |
| SPEC-525 | Process | Target device | — | Xilinx Zynq-7020, 28 nm family | — | — | — | REQ-PROC-001 | [S1] | High |
| SPEC-526 | Thermal | Operating ambient | — | 25 [A6] | — | °C | laboratory, passive cooling | REQ-REL-001 | [A6] | Medium |
| SPEC-527 | Reliability | Qualification | — | research prototype, no qualification | — | — | — | REQ-REL-001 | [A1] | High |

## 5. Comparison with top competitors

Top alternatives by adjusted total in `docs/competition/scorecard.md`. Throughput values are on the ResNet-50, 100 [A4] MHz basis of `docs/competition/benchmarks.md`.

| Parameter | OURS (target) | COMP-nvidia-nvdla | COMP-xilinx-zynq-7020-cortex-a9 |
| --- | --- | --- | --- |
| ResNet-50 inferences/s at 100 MHz | 0.95 [S3] | 4.6 [S3] (256 MACs, scaled ASIC estimate) | 0.47 [S3] (estimate) |
| Compiler from the team's stack | yes (SPEC-005) | no; own Caffe-based compiler [S3] | yes, CPU back end [S3] |
| Hardware editable as HLS with parameters | yes (SPEC-002 to SPEC-004) | Verilog, configurable [S3] | no |
| Runs on a student board | yes (SPEC-524) | validation-only FPGA platform [S3] | yes |

## 6. Open items

| ID | Question | Owner | Due gate | Risk |
| --- | --- | --- | --- | --- |
| OI-01 | Measure the CPU baseline that SPEC-503 and SPEC-504 divide by | chief-architect | G3 | RISK-007 |
| OI-02 | Confirm DSP packing of two INT8 MACs per slice in HLS (SPEC-501, SPEC-517) | chief-architect | G3 | RISK-008 |

## 7. Revision history

| Revision | Date | Change |
| --- | --- | --- |
| 0.1 | 2026-12-14 | First target sheet from SRS 0.1 and PPA budget 0.1 |

## Sources

- [S1] Xilinx DS190 v1.11.1, 2018-07-02: Z-7020 with 220 DSP slices, 53,200 LUTs, 4.9 Mb block RAM, 64-bit AXI HP ports; Zynq-7000 family on 28 nm. https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_SoC_Overview.pdf
- [S2] CNX Software, PYNQ-Z1 article, 2018-06-15: XC7Z020-1CLG400C, Gigabit Ethernet. https://cnx-software.com/2018/06/15/pynq-z1-fpga-python-board
- [S3] Project files `docs/competition/benchmarks.md` and `docs/competition/competitors.md`, revision r1.

## Assumptions

- [A1] Architecture and stack choices from the MRD's `Must` needs and the SRS; qualitative.
- [A2] Workload targets copied from the SRS rows, which cite the workload catalogue.
- [A3] Completion-flag latency from SRS assumption A11.
- [A4] GEMM width, clock, peak compute, buffer sizes and DMA bandwidth from SRS assumptions A1 to A4 and A7.
- [A5] Resource and power caps from SRS assumptions A5 and A6 and the PPA budget roots.
- [A6] Laboratory ambient from SRS assumption A12.
