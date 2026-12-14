# Interfaces: Heron accelerator generator

**Product:** Heron open DNN accelerator generator and its default configuration
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)

The accelerator is an IP block inside the lab's RISC-V SoC, not a chip with its own host bus, so the interface-spec skill's PCIe, LPDDR and Tiny Tapeout pin-budget patterns do not apply; the block's ports and the test chip's bring-up IO are listed instead (ADR-0003).

## 1. Production interfaces (block ports of the default configuration)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Coprocessor command port | Host | Lab core generator's tightly coupled coprocessor interface | 2 source operands of 64 bits [A1] per custom instruction | 1 command per cycle [A2] | Configure, move data, compute, read counters; responses and busy signal back to the core | REQ-IF-001, REQ-DBG-001 |
| System-bus DMA master | Memory | SoC coherent system bus to the shared L2 | 128 bits [A3] | 16 B per cycle at 1 GHz [A3] | Inputs, weights and outputs between memory and the scratchpad or accumulator | REQ-IF-002, REQ-MEM-003, REQ-SEC-001 |
| Page-table-walker request port | Memory | Host core's page-table walker interface | 1 request per TLB miss [A4] | — | Fills the 4-entry [A4] private TLB; reports page faults | REQ-IF-003, REQ-SEC-001 |
| Clock and reset | Clock | Host tile clock and reset | 2 signals [A5] | 1 GHz [A6] | Same domain as the host tile | REQ-CLK-001, REQ-CLK-003 |

## 2. Pilot tile interfaces (test-chip bring-up IO)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| JTAG debug | Debug | IEEE 1149.1 TAP into the SoC debug module | 4 pins plus optional reset [A7] | 10 MHz TCK [A7] | Halt the host, load programs, read accelerator status | REQ-DBG-002, REQ-IF-004 |
| UART console | IO | Asynchronous serial | 2 pins [A7] | 115200 baud [A7] | Linux and bare-metal console | REQ-IF-004 |
| Serial off-chip memory link | Memory | Lab serialized memory-bus link to an FPGA holding DRAM | 4 data bits each way [A8] | 100 MHz [A8] | Backing memory for programs and network weights | REQ-IF-004, REQ-PKG-001 |
| Reference clock and reset pins | Clock | — | 2 pins [A7] | — | Clock source for the on-chip clock generator and chip reset | REQ-CLK-002 |

### Pin map

| Pins | Direction | Signal | Notes |
| --- | --- | --- | --- |
| 4 [A7] | in/out | TCK, TMS, TDI, TDO | JTAG |
| 2 [A7] | in/out | UART TX, RX | Console |
| 10 [A8] | in/out | Memory-link data and clock, each direction | Serial memory link |
| 2 [A7] | in | Reference clock, reset | — |

Pins used: 18 [A7][A8] signal pins plus supplies, inside the lab package's signal budget [A9].

## 3. Electrical and timing notes

- Test-chip IO voltages and pad limits come from the commercial PDK under NDA and stay out of this repository (ADR-0001).
- The serial memory link bandwidth (about 100 MB/s [A8] per direction) limits full-network runs on silicon; WL-10 is the silicon pass criterion, full networks run on FPGA simulation.

## 4. Open items

- OI-01: confirm the coprocessor operand width and per-cycle issue rate against the host core generator release in S4; owner requirements-engineer; due G3.

## Sources

- None external; port facts come from the lab's existing core generator as described in the concept brief and are restated as assumptions.

## Assumptions

- [A1] The core's coprocessor port passes two 64-bit register operands per custom instruction (64-bit RISC-V host).
- [A2] At most one accelerator command accepted per cycle.
- [A3] 128-bit system-bus beat, 16 bytes per cycle at the 1 GHz target clock (SRS section 4).
- [A4] 4-entry private TLB; one walker request per miss (REQ-IF-003).
- [A5] One clock and one reset input from the host tile.
- [A6] Target clock from REQ-CLK-001.
- [A7] Bring-up IO of the lab's test chips: 4 JTAG pins, 2 UART pins at 115200 baud, 10 MHz TCK, 2 clock and reset pins; program-manager estimate from earlier lab chips.
- [A8] Serial memory link of 4 data bits per direction at 100 MHz plus clock and valid pins (10 pins), about 50 to 100 MB/s per direction.
- [A9] The lab's shared package offers more than 18 signal pins to one project; to confirm with the tapeout coordinator.
