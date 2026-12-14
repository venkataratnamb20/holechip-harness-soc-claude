# Interfaces: SIM-1 secure wireless IoT MCU with always-on NPU

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-PR-INTERFACES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Reads:** `srs.md` (version 0.2) for the interface requirements and `ppa-budget.md` (version 0.1) for memory sizes and bandwidth [S4]. SIM-1 has no host bus: the radios are its link to phones and gateways, and the peripherals connect sensors.

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Bluetooth LE radio | IO | Bluetooth Core Specification 5.4 [A1] | 1 single-ended antenna port [A2] | 1 Mbit/s and 2 Mbit/s, 125 kbit/s and 500 kbit/s Coded [S1][A1] | Link to phones and gateways; +6 dBm maximum, -95 dBm sensitivity at 1M [A1][A2][S1] | REQ-IF-001, REQ-IF-003, REQ-IF-004 |
| IEEE 802.15.4 radio | IO | IEEE 802.15.4, 2.4 GHz O-QPSK [S1] | Shares the antenna port [A2] | 250 kbit/s [S1] | Thread and Zigbee networks; -99 dBm sensitivity [S1][A2] | REQ-IF-002, REQ-IF-005 |
| PDM microphone | IO | — | 2 pins (clock, data), 1 microphone [A3] | 1.024 MHz PDM clock for 16 kHz output [A3] | Audio for always-on keyword spotting (WL-07) | REQ-IF-006 |
| ADC | IO | — | 8 single-ended channels, 12 bits [A3] | up to 200 ksps [A3] | Vibration and sensor input for anomaly detection (WL-04) | REQ-IF-007 |
| SPI ×2 | IO | — | 4 pins each, controller or peripheral [A3] | up to 16 MHz [A3] | Sensors, displays, external flash | REQ-IF-008 |
| I2C ×2 | IO | I2C-bus specification (NXP UM10204) [A3] | 2 pins each [A3] | up to 400 kHz Fast-mode [A3] | Sensors | REQ-IF-008 |
| UART ×2 | IO | — | 2 pins each, 4 with flow control [A3] | up to 1 Mbit/s [A3] | Host console, Bluetooth HCI | REQ-IF-008 |
| GPIO | IO | — | 24 pins, shared with the peripherals above [A4] | — | Buttons, LEDs, interrupts, wake pins | REQ-IF-009 |
| Debug | Debug | IEEE 1149.7 cJTAG with RISC-V External Debug Support [A5] | 2 pins [A5] | up to 10 MHz [A5] | Halt, step, NVM programming; locked after lifecycle lock | REQ-DBG-001, REQ-SEC-008 |
| High-frequency crystal | Clock | — | 2 pins [A6] | 32 MHz, ±40 ppm [A6] | Radio reference and system clock | REQ-CLK-001 |
| Low-frequency crystal | Clock | — | 2 pins, or none with the internal RC oscillator [A6] | 32.768 kHz [A6] | RTC in sleep | REQ-CLK-002 |
| NPU weight port | Memory | — | 32-bit data, 20-bit address into the 1 MB NVM [S4][A7] | 32 MHz, 128 MB/s [S4] | Streams weights from NVM to the NPU (WL-04 needs at least 52.8 MB/s) [S4][A7] | REQ-MEM-003 |
| Application SRAM port | Memory | — | 32-bit data, 128 KB [S4] | 64 MHz [S4] | Core, NPU activations and radio buffers | REQ-MEM-002 |
| Secure mailbox | Memory | — | 32-bit registers, 16 KB secure SRAM behind it [S4] | 32 MHz [S4] | The only path from the application domain into the secure core | REQ-SEC-003, REQ-MEM-005 |

## 2. Pilot tile interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Data in (`ui_in`) | IO | Tiny Tapeout user pinout [S2] | 8 inputs [S2] | up to 25 MHz [A8] | Command and data bytes into the tile | REQ-IF-010 |
| Data out (`uo_out`) | IO | Tiny Tapeout user pinout [S2] | 8 outputs [S2] | up to 25 MHz [A8] | Result bytes, ciphertext, test-mode readout | REQ-IF-010, REQ-DBG-002 |
| Control (`uio`) | IO | Tiny Tapeout user pinout [S2] | 8 bidirectional [S2] | up to 25 MHz [A8] | Handshake and mode select | REQ-IF-010 |
| Clock (`clk`) | Clock | Tiny Tapeout user pinout [S2] | 1 [S2] | 25 MHz target; pads allow about 66 MHz [S3][A8] | Tile clock from the demo board | REQ-CLK-003 |
| Reset (`rst_n`) | IO | Tiny Tapeout user pinout [S2] | 1 [S2] | — | Synchronous reset from the demo board | REQ-IF-010 |

### Pin map

| Pin | Direction | Function |
| --- | --- | --- |
| `ui_in[7:0]` | in | Byte bus: command opcode, then weights, activations, AES key and plaintext |
| `uo_out[7:0]` | out | Byte bus: requantised outputs, ciphertext, or the test-mode readout of accumulators and AES state |
| `uio[0]` | in | `in_valid`: host has a byte on `ui_in` |
| `uio[1]` | out | `in_ready`: tile accepts the byte |
| `uio[2]` | out | `out_valid`: tile has a byte on `uo_out` |
| `uio[3]` | in | `out_ready`: host takes the byte |
| `uio[5:4]` | in | Mode: 00 NPU layer, 01 AES, 10 test readout, 11 reserved |
| `uio[6]` | out | `busy` |
| `uio[7]` | out | `error` (illegal command or overflow) |

## 3. Electrical and timing notes

- QFN40 pin budget [A4]: 24 GPIOs, 1 RF pin, 2 high-frequency crystal pins, 2 low-frequency crystal pins, 4 supply pins, 2 DC-DC pins, 1 reset pin and 2 debug pins make 38, inside the 40 leads, with ground on the exposed pad; the debug and low-frequency crystal pins may also be muxed as GPIOs.
- IO supply range is the device supply, 1.7 V to 3.6 V [S4] (REQ-PWR-012).
- The pilot's byte bus moves one byte per clock with valid and ready handshakes; 20,096 transfers per WL-15 layer take about 0.80 ms at 25 MHz [S4].

## 4. Open items

- Radio-IP vendor, antenna matching and the exact RF pin-out: S4 (RISK-009).
- Whether the second SPI also supports quad mode for external flash: S4.

## Sources

- [S1] Silicon Labs, EFR32MG24 product page, read 2026-12-14: Bluetooth LE GFSK at 125 kbit/s, 1 Mbit/s and 2 Mbit/s; 802.15.4 at 250 kbit/s O-QPSK DSSS. https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-socs
- [S2] Tiny Tapeout, `ttsky-verilog-template` `info.yaml`, read 2026-12-14: 8 inputs (`ui`), 8 outputs (`uo`), 8 bidirectional (`uio`) pins. https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S3] Tiny Tapeout, clock specification page, read 2026-12-14: maximum project clock about 66 MHz, limited by the IO pad. https://www.tinytapeout.com/specs/clock/
- [S4] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1, and `srs.md`, version 0.2: SRAM capacity (128 KiB, 16 KiB secure), NVM capacity (1024 KiB), NPU weight bandwidth (128 MB/s from a 32-bit port at 32 MHz), clocks, pilot layer timing.

## Assumptions

- [A1] Bluetooth LE 5.4 as the qualification baseline (SRS assumption A8); the 500 kbit/s Coded rate (S=2) is part of the Coded PHY alongside the 125 kbit/s (S=8) rate listed in [S1]; not re-read from the core specification in this round.
- [A2] One single-ended antenna port shared by both radios, as on the reference parts; the matching network is external.
- [A3] Peripheral set and rates chosen by the requirements engineer from the use cases (SRS assumption A15): one PDM microphone with a 1.024 MHz clock decimated by 64 to 16 kHz; 8-channel 12-bit ADC at 200 ksps; SPI up to 16 MHz; I2C Fast-mode at 400 kHz per the NXP I2C-bus specification (UM10204, not re-read); UART up to 1 Mbit/s.
- [A4] Pin budget of the QFN40 estimated by the requirements engineer; S4 fixes the pin-out.
- [A5] Two-pin cJTAG (IEEE 1149.7) carrying RISC-V external debug, chosen to save QFN40 pins; the 10 MHz rate is a planning value.
- [A6] 32 MHz ±40 ppm radio crystal and 32.768 kHz RTC crystal (SRS assumption A21).
- [A7] 20 address bits cover the 1 MB NVM (2^20 bytes).
- [A8] Pilot clock of 25 MHz chosen with margin under the pad limit of [S3] (SRS assumption A10).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 14 production and 5 pilot interfaces, pilot pin map, pin budget, open items |
| 0.2 | 2026-12-14 | requirements-engineer | Evidence tags carried into the purpose cells; supply range tagged |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
