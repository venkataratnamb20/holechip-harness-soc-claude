# Interfaces: Lynx open inference accelerator

**Product:** Lynx open CNN inference accelerator IP, smallest configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)

The product is soft IP inside a host SoC, so its "external" interfaces are on-chip bus ports (interface-spec: AXI for an IP block). There are no package pins and no pin map; the pilot's interfaces are the same ports on the FPGA board's interconnect.

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Memory master | Memory | AMBA AXI4 | 64-bit data [A1] | core clock, 500 MHz reference [A2] | Weight and activation reads, result writes to shared DRAM | REQ-IF-001, REQ-MEM-002, REQ-MEM-003, REQ-SEC-001 |
| Register slave | Host | AMBA APB | 32-bit data [A1] | register-bus clock, asynchronous to the core [A3] | Host CPU programs layers, starts tasks, reads status and counters | REQ-IF-002, REQ-DBG-001, REQ-CLK-002 |
| Interrupt | IO | — | 1 line [A4] | — | Task done or fault to the host interrupt controller | REQ-IF-003 |
| Core clock and reset | Clock | — | 1 clock, 1 active-low reset [A4] | 500 MHz reference [A2] | Accelerator core | REQ-CLK-001 |
| Register-bus clock and reset | Clock | — | 1 clock, 1 active-low reset [A4] | set by the SoC [A3] | Register slave | REQ-CLK-002 |
| SRAM macro ports | Memory | single-port SRAM from the integrator's compiler | 128 KB in total [A5] | core clock [A2] | On-chip buffer | REQ-MEM-001, REQ-PROC-001 |

## 2. Pilot interfaces (FPGA reference platform)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Memory master (pilot) | Memory | AMBA AXI4 to the board's DDR controller | 64-bit data [A1] | 100 MHz FPGA core clock [A6] | Same as production | REQ-IF-001, REQ-PROC-002 |
| Register slave (pilot) | Host | AMBA APB behind the board's host bridge | 32-bit data [A1] | board peripheral clock [A3] | Driver access from the board's host processor | REQ-IF-002, REQ-SW-001 |
| Interrupt (pilot) | IO | — | 1 line [A4] | — | To the board's interrupt controller | REQ-IF-003 |
| Clock and reset (pilot) | Clock | — | 1 clock, 1 reset [A4] | 100 MHz [A6] | FPGA core clock | REQ-CLK-003 |

## 3. Electrical and timing notes

- Peak memory-port bandwidth = 64 bits ÷ 8 × 500 MHz = 4.0 GB/s [A1][A2]; the sustained need of at most 1.0 GB/s (REQ-MEM-003) uses 25% of it [A1][A2], so a 50% [A7] effective-efficiency assumption still leaves headroom.
- Electrical levels, pads and ESD belong to the integrating SoC.

## 4. Open items

- OI-01: confirm that the reference FPGA board's interconnect exposes an AXI4 slave to DDR at 64 bits [A1]; owner requirements-engineer; before the pilot build.

## Sources

None; bus standards are named, not quoted for numbers.

## Assumptions

- [A1] Bus widths of REQ-IF-001 and REQ-IF-002 (ADR-0003).
- [A2] Reference core clock of REQ-CLK-001.
- [A3] Register bus clocked by the SoC; asynchronous crossing per REQ-CLK-002.
- [A4] Signal counts of a single-interrupt, single-reset-per-domain IP block.
- [A5] Buffer size of REQ-MEM-001.
- [A6] Pilot clock of REQ-CLK-003.
- [A7] AXI effective efficiency on a shared interconnect, chief-architect estimate.
