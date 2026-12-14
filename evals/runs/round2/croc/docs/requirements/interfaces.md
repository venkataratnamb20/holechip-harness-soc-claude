# Interfaces: Finch open teaching SoC

**Product:** Finch open teaching SoC
**Revision:** 0.1
**Date:** 2026-12-14 (as-of 2024-06-30)
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)

## 1. Peripheral selection (role checklist)

| Role | Peripheral | Instances | Reason |
| --- | --- | --- | --- |
| Console | UART | 1 [A1] | One software world, one console |
| Manufacturing and test | JTAG (shared with debug) | 0 extra [A1] | Lab chip; no separate test console |
| Management | none | 0 [A1] | Lab board has no board controller |
| Host or TPM link | none | 0 [A1] | No host platform |
| External flash | none | 0 [A1] | Program loaded over JTAG into SRAM |
| Firmware update | JTAG | 0 extra [A1] | Debug port loads programs |
| Debug | JTAG to a RISC-V debug module | 1 [A1] | REQ-DBG-001 |
| Expansion | user-area bus ports | 1 manager, 1 subordinate [A1] | Student designs (REQ-IF-005) |
| Platform signals | GPIO | 16 [A2] | LEDs, switches and student signals |
| Timekeeping | timer | 1 [A1] | Periodic interrupts; no watchdog needed in a lab chip |
| Security functions | none | 0 [A1] | Out of scope (MRD) |

## 2. Pilot interfaces (shuttle chip)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| On-chip bus | Host | OBI | 32-bit data, 32-bit address [A3] | 50 MHz system clock [A4] | Core, SRAM, peripherals and user area; crossbar | REQ-IF-001 |
| User-area ports | Host | OBI | 1 manager and 1 subordinate, 32-bit data, 32-bit address [A3] | 50 MHz [A4] | Student designs reach SRAM and peripherals | REQ-IF-005 |
| SRAM banks | Memory | open-PDK single-port macros | 2 banks of 1024 x 32 bits, 8 KiB [A5] | 50 MHz [A4] | Program and data | REQ-MEM-001 |
| UART ×1 | IO | UART 8N1 | 2 pins [A1] | 115200 baud [A6] | Console | REQ-IF-002 |
| GPIO ×16 | IO | — | 16 pins [A2] | — | LEDs, switches, student signals | REQ-IF-003 |
| Timer ×1 | IO | — | internal, 1 interrupt [A1] | system clock | Periodic interrupts | REQ-IF-004 |
| JTAG | Debug | IEEE 1149.1 to a RISC-V debug module | 5 pins [A7] | TCK at most 10 MHz [A8] | Load and debug programs | REQ-DBG-001 |
| Clock and reset | Clock | — | 1 clock, 1 active-low reset [A9] | 50 MHz [A4] | System clock and reset | REQ-CLK-001, REQ-CLK-002 |

### Pad budget

Signals: UART 2, GPIO 16, JTAG 5, clock and reset 2, plus 3 status and boot-mode pins [A9] = 28 [A1][A2][A7][A9]; with 8 supply pads [A10] the ring holds 36 pads [A1][A2][A7][A9][A10], within the 40-pad cap of REQ-IF-006 and the 48-pin package of REQ-PKG-001.

## 3. Electrical and timing notes

- IO pads use the PDK's 3.3 V thick-oxide IO cells [S1]; pad drive and frequency limits are an open item.

## 4. Open items

- OI-01: read the IHP IO cell data for drive and maximum toggle rate; owner requirements-engineer; before tape-out.

## Sources

- [S1] IHP-Open-PDK README: IO cellset; 3.3 V thick oxide. https://github.com/IHP-GmbH/IHP-Open-PDK

## Assumptions

- [A1] Instance counts from the role checklist above, requirements-engineer judgement.
- [A2] GPIO count of REQ-IF-003.
- [A3] OBI widths of REQ-IF-001 (ADR-0003).
- [A4] System clock of REQ-CLK-001.
- [A5] SRAM tree of ppa-budget.md (8 KiB, two 1024 x 32 macros).
- [A6] Console baud rate of REQ-IF-002.
- [A7] JTAG with TRST.
- [A8] TCK limit from the debug module's clock crossing, estimate.
- [A9] Clock, reset and three status or boot-mode pins.
- [A10] Supply pads for core and IO, estimate.
