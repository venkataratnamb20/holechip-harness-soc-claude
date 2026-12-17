# edge-llm-m2 architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-ARCHITECTURE-SPEC | 0.2 | Draft | 2026-12-17 | chief-architect |

> The chip's architecture at block level: what each block does in the production die and in the Sky130 pilot tile, which requirements it carries, where data lives, and what runs in hardware, firmware, software or on the host. S5 refines every block into sub-blocks, ports and registers.

**Selected design point:** DP-02 (`EDGELLMM2-AP-DESIGN-SPACE`, sweep RUN-3055ae71f6; CAND-02 of `EDGELLMM2-AP-ARCHITECTURE-SELECTION`; ADR-0005), at the frozen operating point of 5,120 MACs and 1.0 GHz (SPEC-003, SPEC-095). Production node: 16nm-class FinFET (ADR-0006).

## 1. Overview

- **Production die.** A hybrid GEMM/GEMV MAC array of 5,120 MACs at 1000 MHz (10.24 TOPS INT8 and 20.48 TOPS W4A8, RUN-3055ae71f6) organised as 8 clusters of 10 x 64 MACs: in prefill and vision the clusters form one 80 x 64 output-stationary array; in decode each cluster runs its own matrix-vector slice so the weight stream from DRAM keeps every cluster busy (TECH-03 of `EDGELLMM2-AP-SOTA-SURVEY`). Each MAC's 8 x 8 multiplier splits into two 4 x 8 products that share one activation and use two weights of adjacent output columns (ADR-0002), and each PE holds two INT32 accumulators, so in W4A8 mode the 80 x 64 array computes an 80 x 128 output tile at twice the INT8 rate from the same operand bytes [A1]. Dedicated softmax, RMSNorm, SiLU and RoPE engines sit beside it (REQ-NUM-004). A 4 MiB shared SRAM, a descriptor-driven DMA and scheduler, a 64-bit LPDDR4X controller (34.1 GB/s peak [S1]) and a PCIe Gen3 x4 endpoint complete the data path; a small control core sequences a whole generation so the host can sleep.
- **Pilot tile.** The same blocks at small scale in the 8x2 Sky130 Tiny Tapeout outline (ADR-0004): an 8-MAC W4A8 slice with 24-bit accumulators, the four nonlinear engines at model width 16, 3,072 latch bits and 256 flip-flops of storage, a weight-stream sequencer on the bidirectional pins, a command decoder, a pin-mode register and read-back on the project pins [S1]. Blocks that exist only on the production die (LPDDR4X controller) have no pilot instance.
- **Operand bandwidth.** The array reads per cycle 80 INT8 activations (80 bytes) and 64 bytes of weights (64 INT8 weights, or 128 INT4 weights in W4A8 mode), plus 128 UINT8 group scales every 32 cycles (4 bytes per cycle): 148 bytes per cycle at either rate [A1]. The SRAM serves 256 bytes per cycle (section 4), and decode's weight stream needs 23.87 (RUN-3055ae71f6).

## 2. Block diagram

```mermaid
flowchart LR
  HOST["Host"] --> HIF["BLK-host-if: PCIe Gen3 x4 endpoint (pilot: Tiny Tapeout pins)"]
  HIF --> XBAR["On-chip crossbar"]
  CTRL["BLK-ctrl: control core, boot, OTP, power, debug"] --> XBAR
  XBAR --> DMA["BLK-dma: DMA and scheduler"]
  DMA --> SRAM["BLK-sram: 4 MiB shared SRAM (pilot: latches)"]
  SRAM --> MAC["BLK-mac-array: 8 x 10 x 64 hybrid array"]
  SRAM --> NL["BLK-nonlinear: softmax, RMSNorm, SiLU, RoPE"]
  MAC --> NL
  XBAR --> DDR["BLK-ddr-ctrl: LPDDR4X controller and PHY"]
  DDR --> DRAM[("4 GB LPDDR4X")]
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-mac-array | MAC array | Production: 5,120 W4A8-capable INT8 MACs in 8 clusters of 10 x 64; output-stationary GEMM in prefill and vision, per-cluster GEMV in decode; two INT32 accumulators per PE for the W4A8 rate; group-scale unit for 4-bit group-wise weights; unsigned-byte activation mode for UINT16 probabilities; requantiser on write-back. Pilot: 8 W4A8 MACs with 24-bit accumulators | SRAM operand and result ports; descriptor port from BLK-dma; result port to BLK-nonlinear | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-PERF-004, REQ-PERF-006, REQ-PERF-010, REQ-PERF-011, REQ-NUM-001, REQ-NUM-002, REQ-NUM-008, REQ-CLK-001, REQ-AREA-002 |
| BLK-nonlinear | Nonlinear engines | 128 lanes: softmax to UINT16 with the causal mask, RMSNorm (LayerNorm mode), SiLU (GELU mode) with the SwiGLU gate multiply, RoPE, residual add and max and average pooling, each to the bound in `EDGELLMM2-AP-NUMERICS`; same functions at width 16 in the pilot | SRAM read and write ports; descriptor port; result port from BLK-mac-array | REQ-NUM-004, REQ-PERF-014, REQ-AREA-002 |
| BLK-sram | Shared SRAM | Production: 4 MiB in banks for the weight double buffer, prefill activations, the KV-cache window, vision feature maps and firmware data. Pilot: 3,072 latch bits and 256 flip-flops | Ports to BLK-mac-array, BLK-nonlinear and BLK-dma | REQ-MEM-004, REQ-MEM-006, REQ-AREA-002 |
| BLK-dma | DMA and scheduler | Descriptor fetch and dependency queues; weight and group-scale streaming from DRAM, KV-cache append, embedding gather. Pilot: weight-stream sequencer taking one 8-bit word per clock from the bidirectional pins | Crossbar master; SRAM port; descriptor ports to BLK-mac-array and BLK-nonlinear | REQ-MEM-003, REQ-MEM-005, REQ-IF-006, REQ-PERF-003, REQ-AREA-002 |
| BLK-ddr-ctrl | LPDDR4X controller and PHY | Two 32-bit channel pairs at 4266 MT/s, 34.1 GB/s peak; self-refresh in D0-idle and D3hot-standby. Production only | DRAM pins; crossbar slave | REQ-IF-003, REQ-MEM-001, REQ-MEM-002 |
| BLK-host-if | Host interface | Production: PCIe Gen3 x4 endpoint and PHY (trains at x2 and x1), M.2 2280 Key M, doorbells and MSI. Pilot: command inputs, data port and result outputs on the Tiny Tapeout pins | PCIe lanes or project pins; crossbar master and slave | REQ-IF-001, REQ-IF-002, REQ-IF-005, REQ-AREA-002 |
| BLK-ctrl | Control and management | Production: RISC-V control core with boot ROM and OTP (signed-firmware check), layer sequencer, power-state and thermal manager, JTAG and performance counters. Pilot: command decoder state machine and register read-back | Crossbar master; JTAG; interrupt and power-control wires to every block | REQ-PWR-001, REQ-PWR-002, REQ-PWR-007, REQ-SEC-001, REQ-SEC-002, REQ-DBG-001, REQ-DBG-002, REQ-IF-004, REQ-REL-002, REQ-AREA-002 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L0 accumulators | BLK-mac-array | 40 | 40960 | Two INT32 output-stationary accumulators per MAC (5,120 x 2 x 4 bytes) | REQ-NUM-001, REQ-NUM-002 |
| L1 shared SRAM | BLK-sram | 4096 | 256 | Weight double buffer 1024 KiB, prefill activation tiles 1536 KiB, KV-cache window 1024 KiB, vision feature buffers 256 KiB, firmware and control data 128 KiB | REQ-MEM-004, REQ-MEM-003 |
| DRAM | — | 4194304 | 34.1 | All model weights, the 4096-token KV cache, vision models and frame buffers, firmware, activation spill | REQ-MEM-001, REQ-MEM-002, REQ-MEM-005 |
| Pilot latch storage | BLK-sram | 0.375 | 0.16 | WL-18 activations (1,024 bits) and KV cache (2,048 bits) | REQ-MEM-006 |
| Pilot flip-flop scratch | BLK-sram | 0.03125 | 0.16 | 256 bits of scratch | REQ-MEM-006 |

- L0: 5,120 MACs x 2 accumulators x 4 bytes = 40 KB, read and written once per cycle at 1000 MHz: 40,960 GB/s inside the array [A2].
- L1: size from DP-02 (RUN-3055ae71f6) and the SRAM split of the PPA budget [S2]; 16 banks of 16 bytes at 1000 MHz give 256 GB/s [A2], 1.7 times the 148 bytes per cycle the 80 x 64 array reads in prefill at either rate (80 INT8 activations, 64 bytes of INT8 or packed INT4 weights, 4 bytes of group scales [A1]) and over ten times the 23.87 GB/s sustained weight stream of decode (RUN-3055ae71f6).
- DRAM: 4 GB [S1] = 4,194,304 KB; 34.1 GB/s peak [S1], 23.87 GB/s sustained in the model (RUN-3055ae71f6). It holds the 2,435 MB 3B file and the 235 MB 4096-token cache [S1].
- Pilot: 3,072 + 256 bits [S1]; 8 bytes per cycle at 20 MHz = 0.16 GB/s [A2].

## 5. Hardware and software partition

States are the names of the power-state table of `power-states.md` (EDGELLMM2-PR-POWER-STATES) in which the function runs; `EDGELLMM2-AP-POWER-INTENT` keeps each block's power domain on in those states.

| Function | Partition | Block | States | Rationale |
| --- | --- | --- | --- | --- |
| Projections, FFN, attention products, LM head, convolutions | HW | BLK-mac-array | D0-active (peak), D0-active (decode), Run (pilot) | Over 99.9 % of the operations (RUN-eba433fee0) |
| Softmax, RMSNorm, SiLU and gate multiply, RoPE, residual add, pooling | HW | BLK-nonlinear | D0-active (peak), D0-active (decode), Run (pilot) | REQ-NUM-004: no host fallback; a host round trip per layer would stall decode |
| Weight and group-scale streaming, KV-cache append, embedding gather, NPU context save and restore | HW | BLK-dma | D0-active (peak), D0-active (decode), D0-idle, Run (pilot) | Keeps the weight stream at the DRAM rate while the array computes (TECH-09, TECH-10); saves the NPU context to DRAM on the way to D3hot-standby |
| Activation tiles, weight buffers, KV-cache window and firmware data | HW | BLK-sram | D0-active (peak), D0-active (decode), D0-idle, Run (pilot) | Powered with clocks gated in D0-idle so a doorbell resumes within 1 ms (power-states.md) |
| DRAM refresh, self-refresh entry and exit, training | HW | BLK-ddr-ctrl | D0-active (peak), D0-active (decode), D0-idle | The controller is power-gated in D3hot-standby while the DRAM self-refreshes behind IO retention (EDGELLMM2-AP-POWER-INTENT) |
| PCIe link, link power management, doorbells and wake (PME) | HW | BLK-host-if | D0-active (peak), D0-active (decode), D0-idle, D3hot-standby | The host reaches the module and the module wakes the host in every state but D3cold-off |
| Layer sequencing and descriptor issue for a whole generation | FW | BLK-ctrl | D0-active (peak), D0-active (decode) | Lets the host sleep during a generation (REQ-PWR-002) |
| Signed-firmware verification at boot | FW | BLK-ctrl | D0-active (peak), D0-active (decode), D0-idle | REQ-SEC-001 with the key hash in OTP (REQ-SEC-002); runs on the first D0 entry after D3cold-off |
| Power-state entry and exit, thermal throttling, DVFS clock selection | FW | BLK-ctrl | D0-active (peak), D0-active (decode), D0-idle, D3hot-standby | Sequences of `power-states.md`; REQ-REL-002; the always-on power manager runs in every powered state |
| Pilot command decoding, pin mode and read-back | HW | BLK-ctrl | Run (pilot) | REQ-DBG-002 over the project pins |
| Graph compilation, quantisation, group-scale encoding, RoPE tables | SW | — | — | Offline in the compiler (REQ-SW-002) |
| Tokenisation and sampling | Host | — | — | Small and model-specific; cost in `EDGELLMM2-AP-ISA` |
| Detection post-processing (box decoding and non-maximum suppression) | Host | — | — | Data-dependent control flow; cost in `EDGELLMM2-AP-ISA` |

## 6. Interconnect and interfaces

- **Memory path.** BLK-ddr-ctrl has three AXI ports, one per master: BLK-dma (64 bytes, 64 GB/s at 1000 MHz [A3], 1.9 times the 34.1 GB/s DRAM peak [S1]), BLK-host-if (16 bytes) and BLK-ctrl (8 bytes); its port arbiter gives the DMA priority, so host traffic never limits the weight stream. BLK-dma reaches BLK-sram through its own 64-byte port.
- **Topology.** A multi-port memory controller rather than a separate crossbar block: three masters (BLK-dma, BLK-host-if, BLK-ctrl) share one memory system, as in the Gemmini and VTA SoCs of the survey [S3]. Registers sit on one register bus from BLK-ctrl to every block; the host reaches them through BLK-host-if's register port into BLK-ctrl.
- **Host link.** PCIe Gen3 x4 (REQ-IF-001) loads the model and descriptors and returns tokens; it does not carry weights per token. Loading the 2,435 MB 3B file at about 3.2 GB/s effective takes about 0.76 s [S2], inside the 2 s cold-start budget [S2].
- **Concurrency (WL-17, not modelled by the engine).** Decode at 6 tokens/s needs 6 x 1958 MB = 11.75 GB/s (RUN-eba433fee0 traffic) and one YOLO11s stream at 30 frames/s about 30 x 49.4 MB = 1.48 GB/s [A4]: 13.2 GB/s together, 55 % of the 23.87 GB/s sustained bandwidth (RUN-3055ae71f6). The detection compute, 21.6 GOP x 30 = 0.648 TOPS [A4], is under 11 % of the 6.144 TOPS attainable at the INT8 rate (RUN-3055ae71f6).
- **Clocks.** One NPU clock of 1000 MHz (REQ-CLK-001 [S1]) for the array, engines, SRAM and DMA, divided to 500 MHz at the decode point and throttled in steps for REQ-REL-002 (S5 `clock-reset.md`); the PHYs and the power manager run on their own clocks.

## 7. Review record

| Reviewer | Reviewed | Date | Finding |
| --- | --- | --- | --- |
| chief-architect | architecture, blocks, partition | 2026-12-17 | Seven blocks against the selected design point at the frozen MAC count and clock; every Must hardware requirement allocated; partition checked against the power states (firmware on BLK-ctrl in PD_AON) |
| performance-modeler | design point, KPIs | 2026-12-17 | Block sizes and bandwidths tie to the sweep and KPI runs cited above; the pessimistic corner is in `EDGELLMM2-AP-DESIGN-SPACE` |

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-MEM-001 (4 GB), REQ-MEM-002 (34.1 GB/s), REQ-MEM-005 (4096 tokens, about 235 MB), REQ-MEM-006 (3,072 latch bits and 256 flip-flops), REQ-CLK-001 (1.0 GHz), REQ-IF-003, REQ-IF-005, REQ-IF-006; 2,435 MB 3B file; pilot configuration of ADR-0004.
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (EDGELLMM2-PR-PPA-BUDGET, frozen): SRAM capacity tree (1024, 1536, 1024, 256 and 128 KiB); cold start with a model reload at about 3.2 GB/s effective in about 761 ms within 2 s.
- [S3] Survey `docs/architecture-and-plan/architecture/sota-survey.md` (EDGELLMM2-AP-SOTA-SURVEY): REF-gemmini and REF-vta, DMA-fed scratchpads behind one SoC memory system.

## Assumptions

- [A1] 5,120 MACs x 4 operations x 1000 MHz = 20.48 TOPS at the W4A8 rate, each 8 x 8 multiplier split into two 4 x 8 products sharing the activation (ADR-0002); the model credits it through the array's `rates` (EDGELLMM2-AP-DESIGN-SPACE). Operands per cycle: 80 activations x 1 byte + 64 output columns x 1 byte of weights (two INT4 each in W4A8 mode) + 128 scales ÷ 32 cycles = 80 + 64 + 4 = 148 bytes.
- [A2] Bandwidths: accumulators 5,120 x 2 x 4 bytes x 1000 MHz = 40,960 GB/s; SRAM 16 banks x 16 bytes x 1000 MHz = 256 GB/s; pilot storage 8 bytes per cycle at 20 MHz = 0.16 GB/s. Bank count and widths are refined in S5.
- [A3] Crossbar data width 64 bytes at the 1000 MHz NPU clock.
- [A4] One YOLO11s stream per frame: 9.4 MB of INT8 weights and about 40 MB of feature-map spill (assumption A3 of `EDGELLMM2-AP-WORKLOAD-ANALYSIS`), and 21.6 GOP (workload catalogue).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First architecture specification for DP-02: seven blocks, memory hierarchy, partition, interconnect and the WL-17 concurrency check |
| 0.2 | 2026-12-17 | chief-architect | DP-02 at the frozen 5,120 MACs (8 clusters of 10 x 64) with two accumulators per PE for the W4A8 rate and an unsigned-byte activation mode; operand bandwidth of 148 bytes per cycle; Partition table with the power states each function runs in; DDR controller with three master ports; WL-17 check with engine version 3 traffic; dated review record |
