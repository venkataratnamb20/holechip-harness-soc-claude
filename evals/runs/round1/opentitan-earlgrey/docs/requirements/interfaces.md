# Interfaces: Kestrel open silicon root of trust

**Product:** Kestrel open root-of-trust chip and IP
**Revision:** 0.1
**Date:** 2026-12-14
**Status:** Draft
**Owner:** requirements-engineer (numbers: chief-architect)

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Host SPI device | Host | SPI, quad-capable | 4 data lines [A1] | up to 50 MHz [A1] | Host commands; flash interposition for the host | REQ-IF-001, REQ-SEC-002 |
| Flash SPI host | Memory | SPI, quad-capable | 4 data lines [A1] | up to 50 MHz [A1] | Reads and protects the host boot flash | REQ-IF-002, REQ-PERF-002 |
| I2C | IO | I2C | 2 pins [A2] | up to 400 kHz [A2] | Platform management controller link | REQ-IF-003 |
| UART | IO | UART | 2 pins [A2] | up to 115200 baud [A2] | Console and manufacturing | REQ-IF-003 |
| GPIO | IO | — | 16 pins [A3] | — | Host reset gate, power-good, straps, status | REQ-IF-003, REQ-SEC-002 |
| JTAG | Debug | IEEE 1149.1 | 5 pins [A4] | up to 10 MHz TCK [A4] | Debug module access, locked in production | REQ-DBG-001, REQ-SEC-008 |
| Clock and reset | Clock | — | 1 external clock input, 1 power-on reset [A5] | internal 100 MHz oscillator [A5] | Core clock; external clock optional | REQ-CLK-001 |
| IP host bus | Host | AMBA AXI4-Lite | 32-bit data [A6] | host bus clock [A6] | Mailbox for the IP form | REQ-IF-004 |

### Pin budget

Signals: host SPI 6, flash SPI 6, I2C 2, UART 2, GPIO 16, JTAG 5, clock and reset 2 = 39 [A1][A2][A3][A4][A5]; with supplies and grounds this fits the 64-pin cap of REQ-PKG-001 [A7].

## 2. Pilot interfaces (FPGA prototype)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Flash SPI host (pilot) | Memory | SPI | 4 data lines [A1] | 25 MHz [A8] | Reads test images for WL-09 | REQ-PROC-002, REQ-NUM-002 |
| UART (pilot) | IO | UART | 2 pins [A2] | 115200 baud [A2] | Test results | REQ-PROC-002 |
| JTAG (pilot) | Debug | IEEE 1149.1 | 5 pins [A4] | 10 MHz [A4] | Debug | REQ-DBG-001 |
| Clock (pilot) | Clock | — | 1 board clock [A5] | 50 MHz [A9] | Core clock | REQ-CLK-002 |

## 3. Electrical and timing notes

- IO voltage is set by the partner's library and package; 3.3 V and 1.8 V IO are typical for platform SPI flash [A10].
- The flash SPI port reads 25 MB/s at 50 MHz quad [A1], the rate the WL-02 budget assumes.

## 4. Open items

- OI-01: confirm whether platform owners need an eSPI or LPC host path in addition to SPI; owner requirements-engineer; before the architecture gate.

## Sources

None; standards are named, numbers are assumptions.

## Assumptions

- [A1] Quad SPI at 50 MHz on both SPI ports (REQ-IF-001, REQ-IF-002).
- [A2] Standard-mode I2C and UART rates; two pins each.
- [A3] GPIO count of REQ-IF-003.
- [A4] JTAG with TRST; TCK rate for the debug probe.
- [A5] Internal oscillator per REQ-CLK-001, optional external clock and power-on reset.
- [A6] 32-bit AXI4-Lite mailbox for the IP form.
- [A7] Pin cap of REQ-PKG-001.
- [A8] Pilot SPI rate on the FPGA board.
- [A9] Pilot clock of REQ-CLK-002.
- [A10] IO voltages typical of platform SPI flash; partner to confirm.
