# CN-4K architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-ARCHITECTURE-SPEC | 0.1 | Draft | 2026-12-16 | chief-architect |

**Selected design point:** DP-01 (CLIENTNPUIP-AP-DESIGN-SPACE; CAND-01 of CLIENTNPUIP-AP-ARCHITECTURE-SELECTION; ADR-0005). Pilot slice: DP-51 (ADR-0001).

## 1. Overview

- CN-4K is one weight-stationary 64x64 systolic array of 4096 MACs, built from 256 tiles of 4x4 processing elements, at a 1.4 GHz design clock (11.47 TOPS INT8, RUN-15fde73ddd), beside fixed-function softmax, RMSNorm, LayerNorm, activation-table and RoPE engines, a 2048 KiB local SRAM, a descriptor DMA on two 256-bit AXI4 managers, a small RISC-V control processor and a power-management unit (REQ-PERF-001, REQ-MEM-001, REQ-IF-001) [S1].
- The organisation follows the survey (CLIENTNPUIP-AP-SOTA-SURVEY): the weight-stationary array of REF-tpu-v1 and REF-gemmini, read-out requantisation and fixed post-processing engines as in REF-gemmini and REF-nvdla-small, and the decoupled task queues of REF-vta.
- The host driver queues descriptor chains per context; the control processor schedules the two contexts (REQ-SEC-001) and the DMA streams 4-bit weights from system memory layer by layer (REQ-MEM-004), so decode runs at the memory roof of 64 GB/s (CLIENTNPUIP-AP-ROOFLINE).
- The pilot tile is the same processing element and dataflow at 4x4 with the reduced non-GEMM engines and an IO front end instead of SRAM, DMA and AXI (ADR-0001); blocks marked pilot-only or production-only say so.

## 2. Block diagram

```mermaid
flowchart LR
  SOC["SoC fabric and system memory"] <--> DMA["BLK-dma: descriptor DMA, 2x AXI4 managers"]
  HOSTCPU["Host CPU"] --> CTRL["BLK-ctrl: RISC-V control processor, AXI4-Lite CSRs, interrupts"]
  CTRL --> DMA
  DMA <--> SRAM["BLK-sram: 2048 KiB local SRAM"]
  SRAM <--> MAC["BLK-mac-array: 64x64 WS array, requantisation"]
  SRAM <--> NL["BLK-nonlinear: softmax, norms, activation tables, RoPE"]
  PMC["SoC power controller"] <--> PMU["BLK-pmu: power states, clock gating"]
  DBG["Debug host"] <--> DEBUG["BLK-debug: counters, APB4"]
  DEVKIT["Pilot dev kit"] <--> PIO["BLK-pilot-io: SPI, 8-bit streams, skew registers"]
  PIO <--> MAC
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-mac-array | MAC array | Weight-stationary 64x64 array of 4x4 PE tiles: INT8 by INT8, INT4 by INT8 at twice the rate, INT4 by INT16 and FP16 at half the rate, INT32 accumulators and requantisation on read-out; the pilot builds one 4x4 tile with 24-bit accumulators | SRAM operand and result ports; descriptor port from BLK-ctrl; operand stream from BLK-pilot-io in the pilot | REQ-PERF-001, REQ-PERF-002, REQ-PERF-011, REQ-PERF-012, REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-NUM-004, REQ-CLK-001 |
| BLK-nonlinear | Non-GEMM unit | Fixed-point softmax, RMSNorm and LayerNorm, 256-entry activation tables (GELU, SiLU, sigmoid, tanh), RoPE, pooling and element-wise add and multiply, each to the bound in CLIENTNPUIP-AP-NUMERICS; the pilot keeps softmax and RMSNorm only | SRAM read and write ports; descriptor port from BLK-ctrl | REQ-NUM-005, REQ-NUM-006, REQ-NUM-007, REQ-NUM-008, REQ-NUM-009, REQ-PERF-006, REQ-PERF-007 |
| BLK-sram | Local SRAM | 2048 KiB in banks (1024, 2048 or 4096 KiB by configuration) holding weight tiles, activations and the KV-cache window; a 64 KiB bank of firmware and descriptors is retained (production only) | Ports to BLK-mac-array, BLK-nonlinear and BLK-dma; retention control from BLK-pmu | REQ-MEM-001, REQ-MEM-002, REQ-PWR-004 |
| BLK-dma | Descriptor DMA | Descriptor fetch, weight streaming, gathers and stores between system memory and SRAM, per-context memory windows that block cross-context access (production only) | Two 256-bit AXI4 managers; SRAM port; descriptor queue from BLK-ctrl | REQ-IF-001, REQ-MEM-003, REQ-MEM-004, REQ-SEC-002, REQ-PERF-003 |
| BLK-ctrl | Control processor | RV32 control core with its firmware: boots authenticated firmware, schedules the two contexts' descriptor chains, raises the per-context interrupts; AXI4-Lite register port (production only) | 32-bit AXI4-Lite subordinate; two interrupt lines; descriptor queues to BLK-dma, BLK-mac-array and BLK-nonlinear | REQ-IF-002, REQ-IF-003, REQ-SEC-001, REQ-SEC-003 |
| BLK-pmu | Power-management unit | D0-active, D0-idle, Retention and Off sequencing, request and acknowledge handshake, per-block clock gating, power switches, isolation and retention control (production only) | Power-state handshake with the SoC; clock-gate enables; switch and isolation controls | REQ-PWR-003, REQ-PWR-004, REQ-PWR-005, REQ-IF-004, REQ-CLK-003 |
| BLK-debug | Debug and counters | Per-context cycle, MAC, stall and byte counters and trace readout (production only) | APB4 subordinate; event inputs from every block | REQ-DBG-001 |
| BLK-pilot-io | Pilot IO front end | Pilot-only: SPI command and read-back port, 8-bit operand stream in and result stream out, 192 bits of skew registers, handshake flags, clock and reset of the 4x2 tile | 24 Tiny Tapeout pins; operand and result paths to BLK-mac-array and BLK-nonlinear | REQ-IF-005, REQ-IF-006, REQ-MEM-005, REQ-DBG-002, REQ-AREA-002, REQ-CLK-002, REQ-PWR-006, REQ-PWR-008 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L0 | BLK-mac-array | 20 | 716.8 | Stationary weights and accumulators in the 4096 PEs | REQ-PERF-001, REQ-NUM-001 |
| L1 | BLK-sram | 2048 | 358.4 | Weight double buffer, activations, KV-cache window | REQ-MEM-001, REQ-MEM-004 |
| L1 retained | BLK-sram | 64 | 22.4 | Firmware and descriptors kept in Retention | REQ-PWR-004 |
| DRAM | — | 4194304 | 64 | All weights, the full KV cache and spilled activations | REQ-MEM-003, REQ-MEM-004 |

- L0: each PE holds a weight byte and a 4-byte accumulator, 4096 × 5 bytes = 20 KB [A1]; operands enter at 64 lanes of 8 bytes per cycle at 1.4 GHz, 716.8 GB/s [A1].
- L1: the array's demand of 64 activations of 2 bytes in and 64 requantised bytes out per cycle is 192 bytes, provisioned as 256 bytes per cycle at 1.4 GHz, 358.4 GB/s across 16 banks [A2]; the split follows the PPA budget's SRAM capacity tree (1024 KiB weight double buffer, 768 KiB activations, 128 KiB KV window, 64 KiB retained) [S2].
- DRAM: two 256-bit AXI4 managers at 1.0 GHz give 64 GB/s (REQ-IF-001, REQ-MEM-003) [S1]; the size is the system memory a licensee maps to the NPU, at least 4 GiB for the 1.95 GB of WL-01 weights and its KV cache [A3].

## 5. Hardware and software partition

| Function | Partition | Block | Rationale |
| --- | --- | --- | --- |
| QKV, output projection, FFN, attention products, LM head and convolutions (lowered to GEMM) | HW | BLK-mac-array | Carry almost every operation of the workloads (CLIENTNPUIP-AP-WORKLOAD-ANALYSIS) |
| Requantisation of accumulators | HW | BLK-mac-array | INT32 sums leave the array as INT8 or INT16 without a second pass (TECH-13) |
| Softmax, RMSNorm, LayerNorm, GELU, SiLU, sigmoid, tanh, RoPE, pooling, residual add | HW | BLK-nonlinear | REQ-NUM-008 and REQ-NUM-009 forbid host fallback; a round trip per layer would stall decode |
| Weight streaming, embedding gathers, KV-cache appends | HW | BLK-dma | Decode is memory-bound; transfers overlap compute (TECH-06) |
| Context scheduling, descriptor dispatch, error handling | FW | BLK-ctrl | Lets the host sleep through a generation and keeps two contexts apart |
| Rare operators without an engine (top-k on device, new layer types) | FW | BLK-ctrl | Correct but slow; the compiler reports their cost |
| Power-state sequencing | HW | BLK-pmu | The SoC power controller drives it through the handshake (REQ-IF-004) |
| Firmware signature check | Host | — | The SoC root of trust verifies it before BLK-ctrl boots (REQ-SEC-003) |
| Graph compilation and quantisation | SW | — | Runs offline in the compiler (REQ-SW-004) |
| Tokenisation and sampling | Host | — | Small and model-specific; the logits of one token are 0.4 MB at 16 bits [A4] |

## 6. Interconnect and interfaces

- System memory: BLK-dma owns both AXI4 managers, one for weight streaming and one for activations, KV cache and descriptors, as ADR-0004 decided; 2 × 32 bytes × 1.0 GHz = 64 GB/s, the DRAM bandwidth of DP-01 [S1][S3].
- Inside the core: a banked SRAM crossbar with fixed ports for BLK-mac-array, BLK-nonlinear and BLK-dma; no NoC, because there is one array and three masters (noc-and-interconnect guidance; REF-gemmini uses the same scratchpad organisation).
- Control: the host writes descriptors and doorbells through the 32-bit AXI4-Lite port of BLK-ctrl; each context has its own interrupt line (REQ-IF-002, REQ-IF-003). Debug counters sit on a separate APB4 port (REQ-DBG-001).
- Pilot: BLK-pilot-io maps the 24 Tiny Tapeout pins as in CLIENTNPUIP-PR-INTERFACES (8 operand-in, 8 result-out, 4 SPI, 4 handshake) [S4].

## 7. Requirements no block carries

- REQ-PWR-001, REQ-PWR-002, REQ-PERF-003, REQ-PERF-004, REQ-PERF-005, REQ-PERF-006, REQ-PERF-007 and REQ-PERF-009 are whole-core properties carried by KPI rows in CLIENTNPUIP-AP-PERFORMANCE-MODEL; REQ-PERF-013 is a pilot KPI (KPI-54).
- REQ-SW-, REQ-PROC- and REQ-REL- rows are carried by the software, flow and implementation plans of later stages.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PERF-001, REQ-MEM-001, REQ-MEM-003, REQ-IF-001 (two 256-bit AXI4 managers, 64 GB/s at a 1.0 GHz fabric clock).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): SRAM capacity tree 1024, 768, 128 and 64 KiB under a 2048 KiB root.
- [S3] Project file `docs/decisions/ADR-0004-integration-interface.md`: two 256-bit AXI4 managers, AXI4-Lite control, APB4 debug.
- [S4] Project file `docs/product-research/requirements/interfaces.md` (CLIENTNPUIP-PR-INTERFACES): pilot pin map.

## Assumptions

- [A1] One weight byte and one INT32 accumulator per PE; 64 rows each take 8 bytes per cycle (activation and weight-load lanes) at 1.4 GHz: 64 × 8 × 1.4 = 716.8 GB/s.
- [A2] 256 bytes per cycle at 1.4 GHz = 358.4 GB/s from 16 banks of 16 bytes; confirmed in the S5 sub-block design. The retained bank reads 16 bytes per cycle, 22.4 GB/s.
- [A3] 4 GiB = 4,194,304 KB of system memory mapped to the NPU, enough for the 1.952 GB of 4-bit WL-01 weights per decode pass (CLIENTNPUIP-AP-WORKLOAD-ANALYSIS) and the KV cache; licensee policy.
- [A4] 200,064 vocabulary logits × 2 bytes ≈ 0.4 MB per generated token, moved by BLK-dma to host memory for sampling.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First draft for DP-01: eight blocks, memory hierarchy, partition and interconnect |
