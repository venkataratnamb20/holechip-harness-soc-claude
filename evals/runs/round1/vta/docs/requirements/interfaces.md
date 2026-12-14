# Interfaces: Otter open accelerator

**Product:** Otter open deep-learning accelerator and compiler stack for FPGA SoC boards
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)

The accelerator sits in the FPGA fabric of a Zynq SoC; its interfaces are on-chip ports to the ARM processing system, plus the board's own ports for the RPC link (ADR-0003).

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| DMA master | Memory | AMBA AXI4 | 64 bits [S1] | one beat per fabric clock [A1] | Explicit loads of inputs, weights and micro-ops; stores of outputs | REQ-IF-001, REQ-MEM-005 |
| Control slave | Host | AMBA AXI4-Lite | 32 bits [A2] | fabric clock [A1] | Instruction-stream address, start, completion flag, counters | REQ-IF-002, REQ-IF-003, REQ-DBG-001 |
| Fabric clock and reset | Clock | — | 2 signals [A3] | 100 MHz [A1] | Clock and reset from the processing system | REQ-CLK-001 |

## 2. Pilot tile interfaces

The pilot is the PYNQ-Z1 build; its external interfaces are the board's.

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Gigabit Ethernet | Host | IEEE 802.3 1000BASE-T | 1 port [S2] | 1 Gb/s [S2] | RPC link from the laptop | REQ-IF-004 |
| Board DRAM | Memory | DDR3 through the processing system | 512 MB [S2] | set by the processing system | Model, activations, instruction streams | REQ-IF-001, REQ-MEM-005 |
| Micro-USB | Debug | USB with JTAG and UART | 1 port [S2] | — | Power, bitstream download, console | REQ-PKG-001 |

### Pin map

No custom pins: the accelerator uses only on-chip ports and the board's standard connectors (Ethernet, micro-USB).

## 3. Electrical and timing notes

- The DMA master and control slave run in the fabric clock domain; the processing system's AXI ports bridge to its own clock.
- Sustained DMA bandwidth is lower than one beat per clock; REQ-MEM-005 sets the sustained target.

## 4. Open items

- IO-01: measure sustained DMA bandwidth on the board (owner chief-architect, due G3, RISK-007).

## Sources

- [S1] Xilinx DS190 v1.11.1, 2018-07-02: four 64-bit AXI HP ports on the Z-7020. https://ranger.uta.edu/~jlosh/Xilinx/Zynq-7000_SoC_Overview.pdf
- [S2] CNX Software, PYNQ-Z1 article, 2018-06-15: 512 MB DDR3, Gigabit Ethernet, micro-USB for programming and power. https://cnx-software.com/2018/06/15/pynq-z1-fpga-python-board

## Assumptions

- [A1] Fabric clock from SRS assumption A2.
- [A2] Control registers are 32-bit.
- [A3] One clock and one reset signal.
