# Interfaces: Wren open NPU IP

**Product:** Wren, open RISC-V NPU IP for always-on edge devices
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)
**Numbers from:** `docs/requirements/ppa-budget.md` (AXI read bandwidth and SRAM capacity trees), `docs/requirements/srs.md`

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| AXI manager | Memory | AMBA AXI4 [S1] | 128-bit data [S2] | >= 1.0 GB/s sustained reads [S2] | Weight streaming, input and output DMA to SoC memory | REQ-IF-001, REQ-MEM-002 |
| AXI subordinate | Host | AMBA AXI4 [S1] | 32-bit data [S2] | — | Host loads programs and models into the 272 KiB local memory [S2], starts jobs, reads results | REQ-IF-002, REQ-MEM-001 |
| Interrupt | IO | level interrupt | 1 line [S2] | — | Job done and fault to the host | REQ-IF-003 |
| Wake | IO | level input | 1 line [S2] | — | Host wakes the NPU from Idle or Retention | REQ-IF-003, REQ-PWR-005 |
| Debug | Debug | RISC-V external debug over IEEE 1149.1 JTAG [S1] | 4 signals [A1] | — | Halt, step and memory access on the control core | REQ-DBG-001 |
| Clock and reset | Clock | one core clock domain | 2 signals [A1] | 1 GHz [S2] | Core clock and active-low reset | REQ-CLK-001 |

## 2. Pilot interfaces (FPGA)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| AXI manager and subordinate (pilot) | Host | AMBA AXI4 [S1] | 128-bit and 32-bit data [S2] | — | Connect to the board's processor system and memory | REQ-IF-001, REQ-IF-002 |
| Clock (pilot) | Clock | FPGA clocking | 1 signal [A1] | >= 50 MHz [S2] | Pilot core clock | REQ-CLK-002 |
| JTAG (pilot) | Debug | IEEE 1149.1 [S1] | 4 signals [A1] | — | Control-core debug on the board | REQ-DBG-001 |

## 3. Electrical and timing notes

Wren is soft IP: electrical levels and pads belong to the host SoC. The AXI manager's 1.0 GB/s budget allocates 0.68 GB/s to WL-13 INT4 weight streaming [S2].

## 4. Open items

- Burst lengths and outstanding transactions for the AXI manager are set in S4.

## Sources

- [S1] Standards named by their published titles: Arm AMBA AXI and ACE Protocol Specification (AXI4); RISC-V External Debug Support; IEEE 1149.1 (JTAG). Not re-read in this run.
- [S2] Project files `docs/requirements/ppa-budget.md` and `docs/requirements/srs.md`, revision 0.1 (2026-12-14): AXI read bandwidth root 1.0 GB/s with 0.68 GB/s for WL-13; local memory 272 KiB; REQ-IF-001 128-bit, REQ-IF-002 32-bit; REQ-CLK-001 1 GHz; REQ-CLK-002 50 MHz; one interrupt and one wake line (REQ-IF-003).

## Assumptions

- [A1] Signal counts: JTAG TCK, TMS, TDI and TDO; clock plus reset; one FPGA clock input.
