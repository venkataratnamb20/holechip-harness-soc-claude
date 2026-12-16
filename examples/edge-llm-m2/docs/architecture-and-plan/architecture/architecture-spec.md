# edge-llm-m2 architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-ARCHITECTURE-SPEC | 0.1 | Draft | 2026-12-16 | chief-architect |

> The chip's architecture at block level: what each block does in the production die and in the Sky130 pilot tile, which requirements it carries, where data lives, and what runs in hardware, firmware, software or on the host. S5 refines every block into sub-blocks, ports and registers.

**Selected design point:** DP-02 (`EDGELLMM2-AP-DESIGN-SPACE`, sweep RUN-ef4038c86f; CAND-02 of `EDGELLMM2-AP-ARCHITECTURE-SELECTION`; ADR-0005). Production node: 16nm-class FinFET (ADR-0006).

## 1. Overview

- **Production die.** A hybrid GEMM/GEMV MAC array of 6144 MACs at 1000 MHz (12.29 TOPS INT8, RUN-ef4038c86f; 24.58 TOPS W4A8 at the double rate of ADR-0002 [A1]) organised as 8 clusters of 12 x 64 MACs: in prefill and vision the clusters form one 96 x 64 output-stationary array; in decode each cluster runs its own matrix-vector slice so the weight stream from DRAM keeps every cluster busy (TECH-03 of `EDGELLMM2-AP-SOTA-SURVEY`). Dedicated softmax, RMSNorm, SiLU and RoPE engines sit beside it (REQ-NUM-004). A 4 MiB shared SRAM, a descriptor-driven DMA and scheduler, a 64-bit LPDDR4X controller (34.1 GB/s peak [S1]) and a PCIe Gen3 x4 endpoint complete the data path; a small control core sequences a whole generation so the host can sleep.
- **Pilot tile.** The same blocks at small scale in the 8x2 Sky130 Tiny Tapeout outline (ADR-0004): an 8-MAC W4A8 slice with 24-bit accumulators, the four nonlinear engines at model width 16, 3,072 latch bits and 256 flip-flops of storage, a weight-stream sequencer on the bidirectional pins, a command decoder and read-back on the project pins [S1]. Blocks that exist only on the production die (LPDDR4X controller) have no pilot instance.

## 2. Block diagram

```mermaid
flowchart LR
  HOST["Host"] --> HIF["BLK-host-if: PCIe Gen3 x4 endpoint (pilot: Tiny Tapeout pins)"]
  HIF --> XBAR["On-chip crossbar"]
  CTRL["BLK-ctrl: control core, boot, OTP, power, debug"] --> XBAR
  XBAR --> DMA["BLK-dma: DMA and scheduler"]
  DMA --> SRAM["BLK-sram: 4 MiB shared SRAM (pilot: latches)"]
  SRAM --> MAC["BLK-mac-array: 8 x 12 x 64 hybrid array"]
  SRAM --> NL["BLK-nonlinear: softmax, RMSNorm, SiLU, RoPE"]
  MAC --> NL
  XBAR --> DDR["BLK-ddr-ctrl: LPDDR4X controller and PHY"]
  DDR --> DRAM[("4 GB LPDDR4X")]
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-mac-array | MAC array | Production: 6144 W4A8-capable INT8 MACs in 8 clusters; output-stationary GEMM in prefill and vision, per-cluster GEMV in decode; group-scale unit for 4-bit group-wise weights; INT32 accumulators; requantiser on write-back. Pilot: 8 W4A8 MACs with 24-bit accumulators | SRAM operand and result ports; descriptor port from BLK-dma; result port to BLK-nonlinear | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-004, REQ-PERF-006, REQ-PERF-010, REQ-PERF-011, REQ-NUM-001, REQ-NUM-002, REQ-NUM-008, REQ-CLK-001, REQ-AREA-002 |
| BLK-nonlinear | Nonlinear engines | Softmax, RMSNorm (LayerNorm mode), SiLU (GELU mode) with the SwiGLU gate multiply, RoPE and element-wise add, each to the bound in `EDGELLMM2-AP-NUMERICS`; same engines at width 16 in the pilot | SRAM read and write ports; descriptor port; result port from BLK-mac-array | REQ-NUM-004, REQ-PERF-014, REQ-AREA-002 |
| BLK-sram | Shared SRAM | Production: 4 MiB in banks for the weight double buffer, prefill activations, the KV-cache window, vision feature maps and firmware data. Pilot: 3,072 latch bits and 256 flip-flops | Ports to BLK-mac-array, BLK-nonlinear and BLK-dma | REQ-MEM-004, REQ-MEM-006, REQ-AREA-002 |
| BLK-dma | DMA and scheduler | Descriptor fetch and dependency queues; weight and group-scale streaming from DRAM, KV-cache append, embedding gather. Pilot: weight-stream sequencer taking one 8-bit word per clock from the bidirectional pins | Crossbar master; SRAM port; descriptor ports to BLK-mac-array and BLK-nonlinear | REQ-MEM-003, REQ-MEM-005, REQ-IF-006, REQ-PERF-003, REQ-AREA-002 |
| BLK-ddr-ctrl | LPDDR4X controller and PHY | Two 32-bit channel pairs at 4266 MT/s, 34.1 GB/s peak; self-refresh in D0-idle and D3hot-standby. Production only | DRAM pins; crossbar slave | REQ-IF-003, REQ-MEM-001, REQ-MEM-002 |
| BLK-host-if | Host interface | Production: PCIe Gen3 x4 endpoint and PHY (trains at x2 and x1), M.2 2280 Key M, doorbells and MSI. Pilot: command inputs, data port and result outputs on the Tiny Tapeout pins | PCIe lanes or project pins; crossbar master and slave | REQ-IF-001, REQ-IF-002, REQ-IF-005, REQ-AREA-002 |
| BLK-ctrl | Control and management | Production: RISC-V control core with boot ROM and OTP (signed-firmware check), layer sequencer, power-state and thermal manager, JTAG and performance counters. Pilot: command decoder state machine and register read-back | Crossbar master; JTAG; interrupt and power-control wires to every block | REQ-PWR-001, REQ-PWR-002, REQ-PWR-007, REQ-SEC-001, REQ-SEC-002, REQ-DBG-001, REQ-DBG-002, REQ-IF-004, REQ-REL-002, REQ-AREA-002 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L0 accumulators | BLK-mac-array | 24 | 24576 | One INT32 output-stationary accumulator per MAC (6144 x 4 bytes) | REQ-NUM-001, REQ-NUM-002 |
| L1 shared SRAM | BLK-sram | 4096 | 256 | Weight double buffer 1024 KiB, prefill activation tiles 1536 KiB, KV-cache window 1024 KiB, vision feature buffers 256 KiB, firmware and control data 128 KiB | REQ-MEM-004, REQ-MEM-003 |
| DRAM | — | 4194304 | 34.1 | All model weights, the 4096-token KV cache, vision models and frame buffers, firmware, activation spill | REQ-MEM-001, REQ-MEM-002, REQ-MEM-005 |
| Pilot latch storage | BLK-sram | 0.375 | 0.16 | WL-18 activations (1,024 bits) and KV cache (2,048 bits) | REQ-MEM-006 |
| Pilot flip-flop scratch | BLK-sram | 0.03125 | 0.16 | 256 bits of scratch | REQ-MEM-006 |

- L0: 6144 accumulators x 4 bytes = 24 KB, read and written once per cycle at 1000 MHz: 24,576 GB/s inside the array [A2].
- L1: size from DP-02 (RUN-ef4038c86f) and the SRAM split of the PPA budget [S2]; 16 banks of 16 bytes at 1000 MHz give 256 GB/s [A2], twice the 128 bytes per cycle the 96 x 64 array reads in prefill (96 INT8 activations and 64 INT4 weights) and over ten times the 23.87 GB/s sustained weight stream of decode (RUN-ef4038c86f).
- DRAM: 4 GB [S1] = 4,194,304 KB; 34.1 GB/s peak [S1], 23.87 GB/s sustained in the model (RUN-ef4038c86f). It holds the 2,435 MB 3B file and the 235 MB 4096-token cache [S1].
- Pilot: 3,072 + 256 bits [S1]; 8 bytes per cycle at 20 MHz = 0.16 GB/s [A2].

## 5. Hardware and software partition

| Function | Partition | Block | Rationale |
| --- | --- | --- | --- |
| Projections, FFN, attention products, LM head, convolutions | HW | BLK-mac-array | Over 99.9 % of the operations (RUN-a8a9ff5eb3) |
| Softmax, RMSNorm, SiLU and gate multiply, RoPE, residual add | HW | BLK-nonlinear | REQ-NUM-004: no host fallback; a host round trip per layer would stall decode |
| Weight and group-scale streaming, KV-cache append, embedding gather | HW | BLK-dma | Keeps the weight stream at the DRAM rate while the array computes (TECH-09, TECH-10) |
| Layer sequencing and descriptor issue for a whole generation | FW | BLK-ctrl | Lets the host sleep during a generation (REQ-PWR-002) |
| Signed-firmware verification at boot | FW | BLK-ctrl | REQ-SEC-001 with the key hash in OTP (REQ-SEC-002) |
| Power-state entry and exit, thermal throttling | FW | BLK-ctrl | Sequences of `power-states.md`; REQ-REL-002 |
| Graph compilation, quantisation, group-scale encoding, RoPE tables | SW | — | Offline in the compiler (REQ-SW-002) |
| Tokenisation and sampling | Host | — | Small and model-specific; cost in `EDGELLMM2-AP-ISA` |
| Detection post-processing (box decoding and non-maximum suppression) | Host | — | Data-dependent control flow; cost in `EDGELLMM2-AP-ISA` |

## 6. Interconnect and interfaces

- **Memory path.** A 64-byte crossbar port at 1000 MHz carries 64 GB/s [A3], 1.9 times the 34.1 GB/s DRAM peak [S1], so arbitration with host DMA never limits the weight stream.
- **Topology.** One crossbar with three masters (BLK-dma, BLK-host-if, BLK-ctrl) and two slaves (BLK-ddr-ctrl and the SRAM's crossbar port), as in the Gemmini and VTA SoCs of the survey, where a few masters share one memory system [S3].
- **Host link.** PCIe Gen3 x4 (REQ-IF-001) loads the model and descriptors and returns tokens; it does not carry weights per token. Loading the 2,435 MB 3B file at about 3.2 GB/s effective takes about 0.76 s [S2], inside the 2 s cold-start budget [S2].
- **Concurrency (WL-17, not modelled by the engine).** Decode at 6 tokens/s needs 6 x 2476 MB = 14.86 GB/s (RUN-a8a9ff5eb3 traffic) and one YOLO11s stream at 30 frames/s about 30 x 49.4 MB = 1.48 GB/s [A4]: 16.3 GB/s together, 68 % of the 23.87 GB/s sustained bandwidth (RUN-ef4038c86f). The detection compute, 21.6 GOP x 30 = 0.648 TOPS [A4], is under 9 % of the 7.373 TOPS attainable (RUN-ef4038c86f).
- **Clocks.** One NPU clock of 1000 MHz (REQ-CLK-001 [S1]) for the array, engines, SRAM and DMA; the PHYs and the control core run on their own clocks (S5 `clock-reset.md`).

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-MEM-001 (4 GB), REQ-MEM-002 (34.1 GB/s), REQ-MEM-005 (4096 tokens, about 235 MB), REQ-MEM-006 (3,072 latch bits and 256 flip-flops), REQ-CLK-001 (1.0 GHz), REQ-IF-003, REQ-IF-005, REQ-IF-006; 2,435 MB 3B file; pilot configuration of ADR-0004.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): SRAM capacity tree (1024, 1536, 1024, 256 and 128 KiB); cold start with a model reload at about 3.2 GB/s effective in about 761 ms within 2 s.
- [S3] Survey `docs/architecture-and-plan/architecture/sota-survey.md` (EDGELLMM2-AP-SOTA-SURVEY): REF-gemmini and REF-vta, DMA-fed scratchpads behind one SoC memory system.

## Assumptions

- [A1] 6144 MACs x 4 operations x 1000 MHz = 24.58 TOPS at the W4A8 rate, each 8 x 8 multiplier split into two 4 x 8 products (ADR-0002); the model credits only the INT8 rate.
- [A2] Bandwidths: accumulators 6144 x 4 bytes x 1000 MHz = 24,576 GB/s; SRAM 16 banks x 16 bytes x 1000 MHz = 256 GB/s; pilot storage 8 bytes per cycle at 20 MHz = 0.16 GB/s. Bank count and widths are refined in S5.
- [A3] Crossbar data width 64 bytes at the 1000 MHz NPU clock.
- [A4] One YOLO11s stream per frame: 9.4 MB of INT8 weights and about 40 MB of feature-map spill (assumption A3 of `EDGELLMM2-AP-WORKLOAD-ANALYSIS`), and 21.6 GOP (workload catalogue).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First architecture specification for DP-02: seven blocks, memory hierarchy, partition, interconnect and the WL-17 concurrency check |
