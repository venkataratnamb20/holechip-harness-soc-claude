# Interfaces: Finch teaching SoC

**Product:** Finch minimal RISC-V teaching microcontroller SoC
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)

Microcontroller adaptation of the interface-spec skill: the "host" of a teaching chip is the bench computer through JTAG and UART, and the on-chip bus is listed because students attach their blocks to it. The Tiny Tapeout pin-budget method is applied to the chip's own pad ring instead of a tile.

## 1. Production interfaces (platform, inside the SoC)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| On-chip bus | Host | OpenHW OBI | 32-bit [A1] address and data | 1 transfer per cycle [A1] at 50 MHz [A2] | Core, debug module and student manager to SRAM, peripherals and student subordinate | REQ-IF-001 |
| SRAM banks | Memory | On-chip SRAM macros | 2 banks of 1024 x 32 bits [A3] | 1 access per bank per cycle [A3] | Program and data | REQ-MEM-001 |
| Student-area ports | Host | OpenHW OBI plus interrupt | 1 manager, 1 subordinate, 1 interrupt [A4] | as the bus | Student blocks and accelerators | REQ-IF-005 |

## 2. Pilot tile interfaces (first chip pads)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| JTAG debug | Debug | IEEE 1149.1 TAP with RISC-V debug transport | 5 pins (TCK, TMS, TDI, TDO, TRST_N) [A5] | up to 10 MHz TCK [A5] | Program load, halt, step, memory access | REQ-DBG-001, REQ-DBG-002 |
| UART | IO | Asynchronous serial | 2 pins [A6] | 115200 baud [A6] | Console | REQ-IF-002 |
| GPIO | IO | — | 16 pins [A7] | — | Lab IO with per-pin direction | REQ-IF-003 |
| Student IO | IO | — | 4 pins [A4] | — | Dedicated pads for the student area | REQ-IF-005 |
| Clock and reset | Clock | — | 2 pins [A8] | 50 MHz [A2] clock | System clock and active-low reset | REQ-CLK-001, REQ-CLK-002 |
| Control | IO | — | 3 pins [A8] | — | Fetch enable, status output, test mode | REQ-IF-006, REQ-DBG-002 |
| Power and ground | IO | — | 16 pads [A9] | — | 1.2 V [S1] core and 3.3 V [S1] IO supplies | REQ-IF-006, REQ-PWR-001 |

### Pin map

| Pins | Direction | Signal | Notes |
| --- | --- | --- | --- |
| 5 [A5] | in/out | TCK, TMS, TDI, TDO, TRST_N | JTAG |
| 2 [A6] | out/in | UART TX, RX | Console |
| 16 [A7] | in/out | GPIO[15:0] | Per-pin direction |
| 4 [A4] | in/out | USER_IO[3:0] | Student area |
| 2 [A8] | in | CLK, RST_N | — |
| 3 [A8] | in/out | FETCH_EN, STATUS, TEST_MODE | Boot hold, heartbeat, scan or test mode |
| 16 [A9] | — | VDD, VSS, VDDIO, VSSIO | Four pairs each |

Pins used: 32 [A10] signal pads and 16 [A9] power pads, 48 [A10] in total, the full ring of a 1.4 mm die (srs.md section 4).

## 3. Electrical and timing notes

- IO runs from the 3.3 V thick-oxide supply and core logic from 1.2 V [S1]; IHP IO-cell timing and drive data were not read in this run, so the 50 MHz [A2] clock pad rate is an assumption until the IO library is checked (open item OI-01).

## 4. Open items

- OI-01: read the IHP SG13G2 IO-cell library data and confirm pad size [A10] and clock-pad rate [A2]; owner requirements-engineer; due G3; RISK-009.

## Sources

- [S1] IHP, IHP-Open-PDK README, https://github.com/IHP-GmbH/IHP-Open-PDK (accessed 2026-12-14): 1.2 V logic and 3.3 V thick oxide; IO cellset views exist.

## Assumptions

- [A1] 32-bit OBI, one transfer per cycle.
- [A2] Clock target from REQ-CLK-001.
- [A3] SRAM organisation from REQ-MEM-001.
- [A4] Student-area ports and 4 dedicated pads from REQ-IF-005.
- [A5] Five JTAG pins including TRST_N; 10 MHz TCK for bench probes.
- [A6] UART at 115200 baud from REQ-IF-002.
- [A7] 16 GPIO from REQ-IF-003.
- [A8] Clock, reset and three control pins.
- [A9] Four pairs of core and IO supply pads.
- [A10] 48-pad ring for a 1.4 mm die with about 80 µm IO cells (srs.md section 4).
