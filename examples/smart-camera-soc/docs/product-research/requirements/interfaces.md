# Interfaces: SCS-1 smart-camera vision SoC

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-PR-INTERFACES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Reads:** `docs/product-research/requirements/srs.md` (REQ-IF, REQ-MEM, REQ-DBG, REQ-CLK rows) and `docs/product-research/requirements/ppa-budget.md` (DRAM bandwidth tree) [S1][S2]. SCS-1 has no host bus: it is the camera's main processor, so its "host" interfaces are the network and module links [S1].

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Camera input | IO | MIPI CSI-2 on MIPI D-PHY v1.2 | 4 data lanes [S1] | up to 1.5 Gbit/s per lane [S1] | One 4MP sensor in two-exposure HDR, 2.94 Gbit/s before blanking [S1] | REQ-IF-001, REQ-PERF-007 |
| In-package DRAM | Memory | JEDEC DDR3L | 16-bit data [S1] | 1866 MT/s, 3732 MB/s peak [S2] | Frame buffers, references, NPU activations, Linux; planned traffic 2294 MB/s [S2] | REQ-MEM-001, REQ-MEM-002, REQ-MEM-003 |
| Ethernet | IO | IEEE 802.3 10/100 Mbit/s over RMII to an external PHY | 2 data bits each way plus a 50 MHz reference clock [A1] | 100 Mbit/s [A1] | Wired RTSP and ONVIF streaming | REQ-IF-002 |
| Wi-Fi link | IO | SDIO 3.0 host | 4-bit [S1] | up to 50 MHz clock (SDR50) [A2] | Wi-Fi module for wireless cameras and doorbells | REQ-IF-003 |
| USB | IO | USB 2.0 dual-role (OTG) | 1 port [S1] | 480 Mbit/s high speed [S1] | Wi-Fi or LTE modules, factory programming | REQ-IF-004 |
| SD card | IO | SD 3.0 host | 4-bit [S1] | up to 50 MHz clock (SDR50) [A2] | Local recording | REQ-IF-005 |
| Boot flash | IO | Quad SPI (SPI NOR and SPI NAND) | 1, 2 or 4 data bits [A3] | up to 100 MHz [A3] | Secure boot, firmware and configuration storage | REQ-IF-006, REQ-SEC-001 |
| Audio I2S | IO | I2S | 1 port, stereo [S1] | 8 to 48 kHz sample rate, 16 kHz for voice [S1][A4] | Speaker codec or amplifier for two-way talk | REQ-IF-007 |
| PDM microphones | IO | PDM | 2 channels [S1] | 1 to 3.072 MHz PDM clock [A4] | Doorbell and camera microphones | REQ-IF-007 |
| I2C | IO | I2C | 3 instances [S1] | up to 400 kHz [A5] | Sensor control, PMIC, light sensor | REQ-IF-008 |
| UART | IO | — | 3 instances [S1] | up to 1.5 Mbit/s [A5] | Console, Bluetooth or radio modules | REQ-IF-008, REQ-DBG-001 |
| SPI | IO | — | 2 instances [S1] | up to 50 MHz [A5] | Radar, display or MCU companions | REQ-IF-008 |
| PWM | IO | — | 8 channels [S1] | — | IR-cut filter, IR LEDs, status LEDs | REQ-IF-008 |
| GPIO | IO | — | 40 or more pins [S1], of which 6 always-on [A6] | — | PIR and button wake, module resets | REQ-IF-008, REQ-PWR-003 |
| JTAG | Debug | IEEE 1149.1 | 4 signals plus reset [A7] | up to 10 MHz TCK [A7] | Bring-up and failure analysis; locked after provisioning | REQ-DBG-001, REQ-SEC-006 |
| Reference clocks | Clock | — | 24 MHz and 32.768 kHz crystal inputs [S1] | — | PLL reference; always-on RTC | REQ-CLK-003 |
| NPU DMA port (internal) | Memory | AMBA AXI4 | 128-bit data, 32-bit address, 8-bit ID, bursts up to 16 beats [A8] | 500 MHz NPU clock, 8000 MB/s port peak [A8] | NPU weights and activations to the DRAM controller; 450 MB/s planned [S2] | REQ-PERF-001, REQ-MEM-003 |
| Application core port (internal) | Memory | AMBA AXI4 | 64-bit data, 40-bit address [A8] | 1.0 GHz core clock [S1] | Core to interconnect and DRAM | REQ-PERF-015 |

## 2. Pilot tile interfaces

The TTIHP27a tile exposes 8 dedicated inputs, 8 dedicated outputs and 8 bidirectional pins, plus the clock and reset that Tiny Tapeout provides [S3].

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Slice SPI port (pilot) | Host | SPI mode 0, slave | 4 pins: SCK, CS_n, MOSI, MISO [A9] | up to 10 MHz [S1] | Load 1,152 weights and 2,048 activation bytes; read 4,096 result bytes [S1] | REQ-IF-501 |
| Status pins (pilot) | IO | — | 3 output pins: busy, done, error [A9] | — | Handshake with the dev kit's controller | REQ-DBG-501 |
| Debug select (pilot) | Debug | — | 4 input pins select which accumulator bank the SPI reads back [A9] | — | Bit-exact checks of intermediate accumulators | REQ-DBG-501 |
| Tile clock (pilot) | Clock | — | 1 pin from the Tiny Tapeout clock [S3] | 50 MHz [S1] | Slice clock | REQ-CLK-501 |
| Tile reset (pilot) | IO | — | 1 active-low reset from Tiny Tapeout [S3] | — | Reset | REQ-IF-501 |

### Pin map

| Tile pin | Direction | Signal |
| --- | --- | --- |
| ui_in[0] | in | SPI SCK |
| ui_in[1] | in | SPI CS_n |
| ui_in[2] | in | SPI MOSI |
| ui_in[3] | in | Start |
| ui_in[4] to ui_in[7] | in | Debug select |
| uo_out[0] | out | SPI MISO |
| uo_out[1] | out | Busy |
| uo_out[2] | out | Done |
| uo_out[3] | out | Error |
| uo_out[4] to uo_out[7] | out | Accumulator nibble mirror for logic-analyser capture |
| uio[0] to uio[7] | unused | Kept as inputs |

## 3. Electrical and timing notes

- Production IO voltages and drive strengths wait for the 22 nm IO library in S4; camera boards of this class use 1.8 V and 3.3 V IO banks [A10].
- The pilot IO runs at the IHP SG13G2 3.3 V IO supply through the Tiny Tapeout pad ring; the core runs at 1.2 V [S4].
- SPI at 10 MHz loads 3,200 bytes in 2.56 ms [S1], well inside one bring-up test step.

## 4. Open items

| Item | Owner | Due | Risk |
| --- | --- | --- | --- |
| Confirm DDR3L-1866 timing on the in-package die and the 2294 MB/s plan with a DRAM traffic model [S2] | chief-architect | G3 | RISK-010 |
| Choose MIPI D-PHY, DDR3L PHY and USB 2.0 PHY suppliers that meet REQ-PROC-002 | program-manager | G3 | RISK-009 |

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md`, version 1.0 (approved at G2): REQ-IF-001 (4 lanes, 1.5 Gbit/s per lane), REQ-IF-002 to REQ-IF-008 (SDIO 3.0 4-bit, USB 2.0 480 Mbit/s, SD 4-bit, 1 I2S port, 2 PDM channels, 16 kHz voice, 3 I2C, 3 UART, 2 SPI, 8 PWM, 40 GPIO), REQ-IF-501 (SPI up to 10 MHz), REQ-CLK-001 (1.0 GHz), REQ-CLK-003 (24 MHz, 32.768 kHz), REQ-CLK-501 (50 MHz), REQ-MEM-001 (16-bit), section 5 sizing (2.94 Gbit/s); SRS [A14] (3,200 bytes in 2.56 ms).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md`, version 1.0 (approved at G2): DRAM bandwidth tree, 3,732 MB/s peak, 2,294 MB/s planned, NPU 450 MB/s.
- [S3] Tiny Tapeout, ttihp-verilog-template `info.yaml`, read 2026-12-14: 8 inputs, 8 outputs, 8 bidirectional pins. https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
- [S4] IHP, IHP-Open-PDK README, read 2026-12-14: digital core 1.2 V; IO 3.3 V. https://github.com/IHP-GmbH/IHP-Open-PDK

## Assumptions

- [A1] RMII: 2 data bits each way with a 50 MHz reference clock carries 100 Mbit/s Ethernet; requirements-engineer reading of the common RMII arrangement, standard not re-read in this run.
- [A2] SDIO and SD at SDR50 (50 MHz clock on 4 bits, about 25 MB/s), enough for a Wi-Fi module and 4MP recording at up to 16 Mbit/s; requirements-engineer choice.
- [A3] Quad SPI flash at up to 100 MHz on 1, 2 or 4 data bits; requirements-engineer choice.
- [A4] I2S at 8 to 48 kHz and PDM clocks of 1 to 3.072 MHz, common voice and audio settings; requirements-engineer choice.
- [A5] I2C up to 400 kHz (fast mode), UART up to 1.5 Mbit/s, SPI up to 50 MHz; requirements-engineer choice.
- [A6] Six GPIOs in the always-on domain for wake sources (PIR, button, Wi-Fi host-wake, power button and two spare).
- [A7] JTAG with TCK, TMS, TDI, TDO and TRST_n at up to 10 MHz; requirements-engineer choice.
- [A8] Internal ports chosen by the chief architect: NPU DMA on AXI4 with 128-bit data at 500 MHz (16 bytes x 500 MHz = 8,000 MB/s peak, above the DRAM peak so the port never limits it), 32-bit address for a 4 GiB space, 8-bit ID, bursts up to 16 beats; application core port 64-bit data, 40-bit address.
- [A9] Pilot pin use chosen by the requirements engineer within the 8 inputs and 8 outputs of the tile [S3].
- [A10] IO banks of 1.8 V and 3.3 V, the usual camera-board levels; the 22 nm IO library decides in S4.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 18 production interfaces with internal port widths, 5 pilot interfaces with pin map |
| 1.0 | 2026-12-14 | example-product-owner | Approved for G2 (auto) |
