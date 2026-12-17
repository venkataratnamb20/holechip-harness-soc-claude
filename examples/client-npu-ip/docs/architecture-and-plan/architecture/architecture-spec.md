# CN-4K architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-ARCHITECTURE-SPEC | 0.2 | Draft | 2026-12-17 | chief-architect |

**Selected design point:** DP-01 (CLIENTNPUIP-AP-DESIGN-SPACE; CAND-01 of CLIENTNPUIP-AP-ARCHITECTURE-SELECTION; ADR-0005, ADR-0006). Pilot slice: DP-51 (ADR-0001, ADR-0007). Four-core configuration: DP-07 (ADR-0008).

## 1. Overview

- CN-4K is one weight-stationary 64x64 systolic array of 4096 MACs, built from 256 tiles of 4x4 processing elements, at the 1.25 GHz of SPEC-070 (10.24 TOPS INT8, RUN-08a454b4ed), beside a fixed-function non-GEMM unit, a 1984 KiB local SRAM and a 64 KiB retained bank, a descriptor DMA on two 256-bit AXI4 managers, a small RISC-V control processor, an always-on power and control front end, and debug counters (REQ-PERF-001, REQ-MEM-001, REQ-IF-001) [S1].
- **Formats and rates (ADR-0003, ADR-0006).** INT8 by INT8 at 2 operations per MAC per cycle; INT4 weights by INT8 activations at twice that rate (two products per PE); INT4 weights by INT16 activations at the INT8 rate (each PE's 9 x 9-bit multiplier splits into the signed high byte and the unsigned low byte of the activation); FP16 at half the INT8 rate (one binary32 adder per PE pair); 16-bit attention operands in four byte passes, a quarter of the INT8 rate. Group-scaled INT4 weights (one 15-bit scale per 128) and per-channel requantisation are applied in a 48-bit read-out stage at the bottom of the array.
- The organisation follows the survey (CLIENTNPUIP-AP-SOTA-SURVEY): the weight-stationary array of REF-tpu-v1 and REF-gemmini, read-out requantisation and fixed post-processing engines as in REF-gemmini and REF-nvdla-small, the wide read-out accumulator of REF-arm-ethos-u85, the group-scaled 4-bit weights of TECH-14 and the decoupled task queues of REF-vta.
- The host driver queues descriptor chains per context; the control processor schedules the two contexts (REQ-SEC-001) and the DMA streams 4-bit weights from system memory layer by layer (REQ-MEM-004). Decode runs at the 64 GB/s memory roof, and the 1024-bit weight-load path keeps the batch-1 matrix-vector ceiling at twice that roof (CLIENTNPUIP-AP-ROOFLINE).
- The pilot tile is the same processing element and dataflow at 4x4 with the reduced non-GEMM engines and an IO front end instead of SRAM, DMA and AXI (ADR-0001); the pilot's non-GEMM unit uses the requantiser's multiplier (ADR-0007). Blocks marked pilot-only or production-only say so.

## 2. Block diagram

```mermaid
flowchart LR
  SOC["SoC fabric and system memory"] <--> DMA["BLK-dma: descriptor DMA, 2x AXI4 managers"]
  HOSTCPU["Host CPU and SoC root of trust"] --> PMU["BLK-pmu: always-on AXI4-Lite front end, doorbells, wake, power states"]
  PMC["SoC power controller"] <--> PMU
  PMU --> CTRL["BLK-ctrl: RISC-V control processor, registers, interrupts, cluster events"]
  CTRL --> DMA
  CTRL <--> RET["BLK-ret-sram: 64 KiB retained bank"]
  DMA --> RET
  DMA <--> SRAM["BLK-sram: 1984 KiB local SRAM"]
  SRAM <--> MAC["BLK-mac-array: 64x64 WS array, 48-bit read-out"]
  SRAM <--> NL["BLK-nonlinear: softmax, norms, activations, RoPE, element-wise, pooling"]
  DBG["Debug host"] <--> DEBUG["BLK-debug: counters, APB4"]
  CORES["Other CN-4K cores (four-core configuration)"] <--> CTRL
  DEVKIT["Pilot dev kit"] <--> PIO["BLK-pilot-io: SPI, 8-bit streams, skew registers"]
  PIO <--> MAC
  PIO <--> NL
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-mac-array | MAC array | Weight-stationary 64x64 array of 4x4 PE tiles: INT8 by INT8, INT4 by INT8 at twice the rate, INT4 by INT16 at the INT8 rate, FP16 at half the rate, 16-bit attention operands in byte passes; 1024-bit weight-load path with shadow weight registers; INT32 per K tile, 48-bit read-out with group scales and per-channel requantisation; im2col read addressing for convolutions; the pilot builds one 4x4 tile with 24-bit accumulators and one time-multiplexed requantiser | SRAM operand and result ports; descriptor port from BLK-ctrl; operand streams and the shared multiplier port in the pilot | REQ-PERF-001, REQ-PERF-002, REQ-PERF-011, REQ-PERF-012, REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-NUM-004, REQ-NUM-005, REQ-NUM-006, REQ-CLK-001, REQ-PROC-002 |
| BLK-nonlinear | Non-GEMM unit | Fixed-point softmax (INT8 and INT16 logits, causal valid length), RMSNorm and LayerNorm, activation tables (GELU, SiLU, sigmoid, tanh, interpolated INT16 SiLU), RoPE (INT8 and INT16), residual add, gated multiply, depthwise multiply-accumulate and pooling, each to the bound in CLIENTNPUIP-AP-NUMERICS; the pilot keeps softmax and RMSNorm only | SRAM read and write ports; descriptor port from BLK-ctrl; pilot row streams | REQ-NUM-003, REQ-NUM-005, REQ-NUM-006, REQ-NUM-007, REQ-NUM-008, REQ-NUM-009, REQ-PERF-006, REQ-PERF-007 |
| BLK-sram | Local SRAM | 1984 KiB in 16 banks (15 of 128 KiB and one of 64 KiB; with the retained bank, 1024, 2048 or 4096 KiB by configuration) holding weight tiles, activations and the KV-cache window, behind a crossbar of 256 bytes per cycle (production only) | Ports to BLK-mac-array, BLK-nonlinear and BLK-dma | REQ-MEM-001, REQ-MEM-002, REQ-MEM-004, REQ-PROC-002 |
| BLK-ret-sram | Retained bank | 64 KiB bank of firmware, descriptors and saved context that keeps its contents in Retention while everything else is power-gated (production only) | Port to the control processor; firmware write port from BLK-dma; retention controls from BLK-pmu | REQ-MEM-001, REQ-PWR-004, REQ-SEC-003, REQ-PROC-002 |
| BLK-dma | Descriptor DMA | Descriptor fetch, weight streaming, gathers and stores between system memory and SRAM, the firmware copy into the retained bank, per-context memory windows that block cross-context access (production only) | Two 256-bit AXI4 managers; SRAM and retained-bank ports; descriptor and register ports from BLK-ctrl | REQ-IF-001, REQ-MEM-003, REQ-MEM-004, REQ-SEC-002, REQ-PERF-003 |
| BLK-ctrl | Control processor | RV32 control core running authenticated firmware from the retained bank: schedules the two contexts' descriptor chains, raises the per-context interrupts, holds the core's control registers, and exchanges cross-core events in the four-core configuration (production only) | Register port from BLK-pmu; two interrupt lines; descriptor queues to BLK-dma, BLK-mac-array and BLK-nonlinear; retained-bank port; cluster event wires | REQ-IF-002, REQ-IF-003, REQ-SEC-001, REQ-SEC-003, REQ-PERF-011 |
| BLK-pmu | Always-on control | Always-on AXI4-Lite subordinate (doorbells, power and wake registers, forwarding of every other register to BLK-ctrl), wake latch, D0-active, D0-idle, Retention and Off sequencing, request and acknowledge handshake, per-block clock gating, power switches, isolation and retention control (production only) | 32-bit AXI4-Lite subordinate; power-state handshake with the SoC; clock-gate, idle and retention signals; register and doorbell ports to BLK-ctrl | REQ-IF-002, REQ-IF-004, REQ-PWR-003, REQ-PWR-004, REQ-PWR-005, REQ-CLK-003 |
| BLK-debug | Debug and counters | Per-context cycle, MAC, stall and byte counters with a 64-bit snapshot, trace readout (production only) | APB4 subordinate; event inputs from the other blocks | REQ-DBG-001 |
| BLK-pilot-io | Pilot IO front end | Pilot-only: SPI command and read-back port, 8-bit operand stream in and result stream out, 192 bits of skew registers, handshake flags, clock and reset of the 4x2 tile | 24 Tiny Tapeout pins; operand, result and configuration paths to BLK-mac-array and BLK-nonlinear | REQ-IF-005, REQ-IF-006, REQ-MEM-005, REQ-DBG-002, REQ-AREA-002, REQ-CLK-002, REQ-PWR-006, REQ-PWR-008 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L0 | BLK-mac-array | 24 | 320 | Stationary and shadow weights and the INT32 tile accumulators of the 4096 PEs | REQ-PERF-001, REQ-NUM-001 |
| L0 accumulator | BLK-mac-array | 64 | 480 | 48-bit read-out partial sums across K tiles, group scales and byte passes | REQ-NUM-003, REQ-NUM-005 |
| L1 | BLK-sram | 1984 | 320 | Weight double buffer, activations, KV-cache window | REQ-MEM-001, REQ-MEM-004 |
| L1 retained | BLK-ret-sram | 64 | 32 | Firmware, descriptors and context saved for Retention | REQ-MEM-001, REQ-PWR-004 |
| DRAM | — | 4194304 | 64 | All weights, group scales, RoPE tables, the full KV cache and spilled activations | REQ-MEM-003, REQ-MEM-004 |

- L0: each PE holds a weight byte, a shadow weight byte and a 4-byte tile accumulator, 4096 × 6 bytes = 24 KB; each cycle 64 activations of 2 bytes enter and the 1024-bit weight-load path brings 128 bytes, 256 bytes × 1.25 GHz = 320 GB/s [A1].
- L0 accumulator: 64 lanes read and write a 6-byte partial sum per cycle, 64 × 6 × 1.25 GHz = 480 GB/s each way, from a dual-port 64 KiB SRAM inside BLK-mac-array [A1].
- L1: the array's demand of 128 bytes of activations and 128 bytes of weights per cycle is served by a 256-byte-per-cycle crossbar, 320 GB/s at 1.25 GHz [A2]; the split follows the PPA budget's SRAM capacity tree (1024 KiB weight double buffer, 768 KiB activations, 128 KiB KV window, and the 64 KiB retained bank, now its own block) [S2].
- L1 retained: 32 bytes per cycle at the 1.0 GHz fabric clock for the firmware copy, 32 GB/s; the control core reads it 8 bytes at a time [A2].
- DRAM: two 256-bit AXI4 managers at 1.0 GHz give 64 GB/s (REQ-IF-001, REQ-MEM-003) [S1]; the size is the system memory a licensee maps to the NPU, at least 4 GiB for the 2.01 GB per WL-01 decode pass and its KV cache [A3].

## 5. Hardware and software partition

States are the power states of CLIENTNPUIP-PR-POWER-STATES in which the function runs.

| Function | Partition | Block | States | Rationale |
| --- | --- | --- | --- | --- |
| QKV, output projection, FFN, LM head, attention products and convolutions | HW | BLK-mac-array | D0-active | Carry almost every operation of the workloads (CLIENTNPUIP-AP-WORKLOAD-ANALYSIS) |
| Group scales and per-channel requantisation on read-out | HW | BLK-mac-array | D0-active | Accumulators leave the array as INT8 or INT16 without a second pass (TECH-13, TECH-14) |
| Softmax, norms, activations, RoPE, residual add, gated multiply, depthwise convolution and pooling | HW | BLK-nonlinear | D0-active | REQ-NUM-008 and REQ-NUM-009 forbid host fallback; a round trip per layer would stall decode |
| Weight streaming, embedding gathers, KV-cache appends, firmware copy | HW | BLK-dma | D0-active | Decode is memory-bound; transfers overlap compute (TECH-06) |
| Context scheduling, descriptor dispatch, error handling | FW | BLK-ctrl | D0-active | Lets the host sleep through a generation and keeps two contexts apart |
| Context save before Retention and restore after it | FW | BLK-ctrl | D0-active | The firmware writes context to the retained bank, so no PD_CORE flop needs a retention latch |
| Cross-core synchronisation in the four-core configuration | FW | BLK-ctrl | D0-active | EVT.SIGNAL and EVT.WAIT order the cores at layer boundaries (ADR-0008) |
| Rare operators without an engine (top-k on device, new layer types) | FW | BLK-ctrl | D0-active | Correct but slow; the compiler reports their cost |
| Keeping firmware, descriptors and saved context | HW | BLK-ret-sram | D0-active, D0-idle, Retention | The 64 KiB of SPEC-031 survive Retention, so Retention exit needs no firmware reload |
| Doorbell decode, wake from D0-idle and Retention, power-state sequencing | HW | BLK-pmu | D0-active, D0-idle, Retention, Off | The SoC power controller drives the handshake (REQ-IF-004); a doorbell must reach the wake latch while PD_CORE is off |
| Clock gating of idle blocks | HW | BLK-pmu | D0-active, D0-idle | REQ-CLK-003 |
| Performance counters | HW | BLK-debug | D0-active, D0-idle | Read by the profiler between jobs (REQ-DBG-001) |
| Firmware signature check | Host | — | — | The SoC root of trust verifies the image before BLK-ctrl boots (REQ-SEC-003) |
| Graph compilation, quantisation, group scales and RoPE tables | SW | — | — | Run offline in the compiler (REQ-SW-004) |
| Tokenisation and sampling | Host | — | — | Small and model-specific; the logits of one token are 0.4 MB at 16 bits [A4] |
| Pilot GEMM and requantisation | HW | BLK-mac-array | Active (pilot) | Proves the production PE and dataflow bit-exact (REQ-PERF-012) |
| Pilot softmax and RMSNorm | HW | BLK-nonlinear | Active (pilot) | Proves the fixed-point non-GEMM methods (REQ-NUM-008) |
| Pilot SPI commands, operand streaming and read-back | HW | BLK-pilot-io | Active (pilot) | The dev kit drives the tile (REQ-IF-006) |
| Pilot register retention with the clock stopped | HW | BLK-pilot-io | Clock-stopped (pilot) | Bring-up pauses between vector sets (REQ-PWR-008) |
| Pilot GELU, SiLU, RoPE, residual adds and LayerNorm | Host | — | — | Not in the 4x2 fit; the dev kit computes them with the golden functions (ADR-0001) |

## 6. Interconnect and interfaces

- System memory: BLK-dma owns both AXI4 managers, one for weight streaming and one for activations, KV cache, descriptors and firmware, as ADR-0004 decided; 2 × 32 bytes × 1.0 GHz = 64 GB/s, the DRAM bandwidth of DP-01 [S1][S3].
- Inside the core: a banked SRAM crossbar with fixed ports for BLK-mac-array, BLK-nonlinear and BLK-dma; no NoC, because there is one array and three masters (REF-gemmini uses the same scratchpad organisation).
- Control: the host and the SoC root of trust reach the core through the 32-bit AXI4-Lite port, which terminates in BLK-pmu in the always-on domain. BLK-pmu decodes the doorbells and its own registers and forwards every other register access to BLK-ctrl; while PD_CORE is off it answers such an access at once with an error response instead of stalling the bus, and a doorbell write wakes the core (REQ-IF-002, REQ-IF-004). Each context has its own interrupt line (REQ-IF-003). Debug counters sit on a separate APB4 port (REQ-DBG-001).
- Pilot: BLK-pilot-io maps the 24 Tiny Tapeout pins as in CLIENTNPUIP-PR-INTERFACES (8 operand-in, 8 result-out, 4 SPI, 4 handshake) [S4].

## 7. Four-core configuration

REQ-PERF-011 asks for a four-core configuration of at least 40.96 TOPS built with the same driver and compiler [S1]. It is a configuration of the IP, not a different core (ADR-0008):

- Four CN-4K cores at 1.25 GHz, 4 × 10.24 = 40.96 TOPS, modelled as DP-07 (RUN-08a454b4ed). Each core keeps its own two AXI4 managers, AXI4-Lite port, interrupts and 2048 KiB of SRAM; the integrator's SoC fabric gives the cluster its memory bandwidth (96 GB/s assumed in DP-07).
- A 2-bit core-number strap and 4-bit cluster event wires per core (wired core to core by the integrator) let the compiler split a model across the cores and order them with EVT.SIGNAL and EVT.WAIT (CLIENTNPUIP-AP-ISA, ADR-0008); partial results meet in system memory. In a one-core build the event wires are tied off.
- One driver and compiler build serve one to four cores; the core count is a register the driver reads. REQ-PERF-011 is verified by analysis at G4 (CLIENTNPUIP-AP-VERIFICATION-PLAN).

## 8. Requirements no block carries

- REQ-PWR-001, REQ-PWR-002, REQ-PERF-003, REQ-PERF-004, REQ-PERF-005, REQ-PERF-006, REQ-PERF-007, REQ-PERF-009 and REQ-AREA-001 are whole-core properties carried by KPI rows in CLIENTNPUIP-AP-PERFORMANCE-MODEL; REQ-PERF-013 is a pilot KPI (KPI-54).
- REQ-SW-, REQ-REL- and the remaining REQ-PROC- rows are carried by the software, flow and implementation plans of later stages; REQ-PROC-002 (synthesisable on 5 nm-class and 6 nm-class nodes) sits on the three blocks that hold technology macros (the SRAMs and the accumulator SRAM), the only parts that change with the node.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (CLIENTNPUIP-PR-SRS): REQ-PERF-001, REQ-PERF-011, REQ-MEM-001, REQ-MEM-003, REQ-IF-001 (two 256-bit AXI4 managers, 64 GB/s at a 1.0 GHz fabric clock).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md` (CLIENTNPUIP-PR-PPA-BUDGET): SRAM capacity tree 1024, 768, 128 and 64 KiB under a 2048 KiB root.
- [S3] Project file `docs/decisions/ADR-0004-integration-interface.md`: two 256-bit AXI4 managers, AXI4-Lite control, APB4 debug.
- [S4] Project file `docs/product-research/requirements/interfaces.md` (CLIENTNPUIP-PR-INTERFACES): pilot pin map.

## Assumptions

- [A1] One weight byte, one shadow weight byte and one INT32 tile accumulator per PE; 64 rows of 2-byte activations per cycle plus a 1024-bit (128-byte) weight-load path at 1.25 GHz: (128 + 128) × 1.25 = 320 GB/s. The accumulator SRAM moves 64 × 6 bytes per cycle each way: 480 GB/s.
- [A2] 256 bytes per cycle at 1.25 GHz = 320 GB/s from 16 banks of 16 bytes; the retained bank reads 32 bytes per cycle at 1.0 GHz, 32 GB/s; confirmed in the S6 bank design.
- [A3] 4 GiB = 4,194,304 KB of system memory mapped to the NPU, enough for the 2012 MB per WL-01 decode pass (RUN-9db2c733be) and the KV cache; licensee policy.
- [A4] 200,064 vocabulary logits × 2 bytes ≈ 0.4 MB per generated token, moved by BLK-dma to host memory for sampling.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | chief-architect | First draft: eight blocks, memory hierarchy, partition and interconnect |
| 0.2 | 2026-12-17 | chief-architect | Rework after the independent review: DP-01 at the specified 1.25 GHz; W4A16 at the INT8 rate stated without ambiguity (ADR-0006); group scales, 48-bit read-out and 1024-bit weight load; BLK-ret-sram split out of BLK-sram so each block sits in one power domain; the AXI4-Lite front end moves to the always-on BLK-pmu so a doorbell wakes the core from Retention; Partition table with States; four-core configuration (ADR-0008); pilot shared multiplier (ADR-0007) |
