# NX-1 architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-AP-ARCHITECTURE-SPEC | 0.1 | Draft | 2026-12-16 | chief-architect |

> The chip's architecture at block level: what each block does, which requirements it carries, where data lives, and what runs in hardware, firmware, software or on the host. Every row and bullet marked EXAMPLE shows the format only: replace it and delete the marker. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`. S5 refines every block of this file into sub-blocks, ports and registers.

**Selected design point:** EXAMPLE: DP-03 (`design-space.md`; CAND-03 of `architecture-selection.md`; ADR-0005).

## 1. Overview

- EXAMPLE: A weight-stationary MAC array with dedicated nonlinear engines and an on-chip scheduler, fed by a wide LPDDR5X interface; the host loads a model and a descriptor ring, then sleeps while the NPU runs a whole generation (REQ-PERF-001, REQ-PWR-003).
- EXAMPLE: The architecture follows the selected candidate: a TPU-style weight-stationary array (REF-tpu-v1) with a vector-style nonlinear engine beside it (REF-coral-npu), sized by the sweep (RUN-2b3c4d5e6f).

## 2. Block diagram

```mermaid
flowchart LR
  HOST["Host"] --> PCIE["BLK-host-if: PCIe controller + PHY"]
  PCIE --> NOC["On-chip interconnect"]
  CTRL["BLK-ctrl-core: control core"] --> NOC
  NOC --> DMA["BLK-dma: DMA + scheduler"]
  DMA --> SRAM["BLK-sram: shared SRAM"]
  SRAM --> MAC["BLK-mac-array: MAC array"]
  SRAM --> NL["BLK-nonlinear: softmax, norm, activation, RoPE"]
  NOC --> DDR["BLK-ddr-ctrl: LPDDR5X controller + PHY"]
  DDR --> DRAM[("LPDDR5X DRAM")]
```

## 3. Block table

| ID | Block | Function | Interfaces | Req |
| --- | --- | --- | --- | --- |
| BLK-mac-array | MAC array | EXAMPLE: Weight-stationary GEMM on INT4 and INT8 weights with INT32 accumulation and requantization on write-back | SRAM read and write ports; descriptor port from BLK-dma | REQ-PERF-001, REQ-PERF-002, REQ-NUM-003 |
| BLK-nonlinear | Nonlinear engines | EXAMPLE: Softmax, RMSNorm and LayerNorm, GELU and SiLU, RoPE, each to the error bound in `numerics.md` | SRAM read and write ports; descriptor port | REQ-NUM-004, REQ-NUM-001 |
| BLK-sram | Shared SRAM | EXAMPLE: Banked on-chip memory for activations, weight tiles and the KV-cache window | Ports to BLK-mac-array, BLK-nonlinear and BLK-dma | REQ-MEM-002, REQ-MEM-004 |
| BLK-dma | DMA and scheduler | EXAMPLE: Descriptor fetch, dependency tracking and DRAM-SRAM transfers with in-flight weight decompression | Interconnect master; SRAM port | REQ-MEM-001 |
| BLK-ddr-ctrl | LPDDR5X controller and PHY | EXAMPLE: External memory at the design point's bandwidth | DRAM pins; interconnect slave | REQ-IF-003, REQ-MEM-001 |
| BLK-host-if | PCIe controller and PHY | EXAMPLE: Host link for model load, descriptors and results | PCIe lanes; interconnect master and slave | REQ-IF-001 |
| BLK-ctrl-core | Control core | EXAMPLE: Boot, secure boot, power-state control and interrupt handling | Interconnect master; JTAG | REQ-SEC-001, REQ-PWR-003, REQ-DBG-001 |

## 4. Memory hierarchy

| Level | Block | Size (KB) | Bandwidth (GB/s) | Holds | Req |
| --- | --- | --- | --- | --- | --- |
| L1 | BLK-sram | 8192 | 614.4 | EXAMPLE: Activations, weight tiles, KV-cache window | REQ-MEM-002 |
| DRAM | — | 8388608 | 136 | EXAMPLE: All weights and the full KV cache | REQ-MEM-001 |

- EXAMPLE: The SRAM size and the DRAM bandwidth are the selected design point's (DP-03, RUN-2b3c4d5e6f); the SRAM bandwidth is the array's operand demand at the design clock [A1].

## 5. Hardware and software partition

<!-- States: the power-states.md states the function runs in (G3 checks the names; G4 checks that the block's power domain is on in each). -->

| Function | Partition | Block | States | Rationale |
| --- | --- | --- | --- | --- |
| EXAMPLE: GEMM for every projection, FFN, attention and LM head | HW | BLK-mac-array | Active | Carries almost all operations (`workload-analysis.md`) |
| EXAMPLE: Softmax, norms, activations, RoPE | HW | BLK-nonlinear | Active | No reference architecture documents them in hardware (`sota-survey.md`); a host round trip per layer would stall decode |
| EXAMPLE: Layer sequencing and descriptor issue | FW | BLK-ctrl-core | Active, Idle | Lets the host sleep during a generation |
| EXAMPLE: Graph compilation and quantization | SW | — | — | Runs offline in the compiler |
| EXAMPLE: Tokenization and sampling | Host | — | — | Small, changes with every model family |

## 6. Interconnect and interfaces

- EXAMPLE: One on-chip interconnect with BLK-dma and BLK-host-if as masters; the DRAM path is sized for the design point's full bandwidth, the host path for model load only (REQ-IF-001).

## Sources

- [S1] EXAMPLE: N. P. Jouppi et al., "In-datacenter performance analysis of a tensor processing unit", ISCA 2017, https://arxiv.org/abs/1704.04760, accessed 2026-12-16 (weight-stationary systolic array with a unified on-chip buffer).

## Assumptions

- [A1] EXAMPLE: SRAM read bandwidth of one wide port per bank at the design clock, enough to keep the array fed on prefill tiles [S1]; confirm in the S5 sub-block design.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | EXAMPLE: chief-architect | EXAMPLE: First draft for the selected design point |
