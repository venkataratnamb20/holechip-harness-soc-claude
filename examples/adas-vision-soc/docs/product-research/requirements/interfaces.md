# Interfaces: AVS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-PR-INTERFACES | 1.0 | Approved | 2026-12-14 | requirements-engineer |

**Reads:** `srs.md` (REQ-IF, REQ-MEM, REQ-DBG rows) [S1] and `ppa-budget.md` (DRAM bandwidth tree) [S2]. Decisions in ADR-0004.

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Camera input | IO | MIPI CSI-2 over MIPI D-PHY | 4 data lanes and 1 clock lane [S3] | up to 2.5 Gbps per lane [S4] | One sensor up to 2048 × 1280 at 30 frames/s, RAW with up to 3 exposures [S3][S1] | REQ-IF-001 |
| External memory | Memory | JEDEC LPDDR4 / LPDDR4X | 32-bit data with inline ECC [S1] | up to 3200 MT/s, 12.8 GB/s peak [S1]; 6.4 GB/s budgeted on WL-03 [S2] | Networks, frames, activations and software; up to 2 GB [S1] | REQ-MEM-001, REQ-MEM-003, REQ-MEM-004 |
| Vehicle Ethernet | Host | IEEE 802.3 MAC with RGMII to an external automotive PHY (1000BASE-T1) | 1 port [S1] | 1 Gbit/s [S1] | Object and lane lists, calibration, diagnostics, software update | REQ-IF-003 |
| Vehicle CAN-FD × 2 | Host | ISO 11898-1 CAN FD | 2 controllers [S1] | up to 5 Mbit/s data phase [S1] | Object list to brake and steering controllers; wake frame in D-Standby | REQ-IF-002 |
| Boot flash | IO | Octal-SPI NOR flash | 8 data pins [A1] | up to 200 MHz [S1] | Secure boot images, firmware and networks of about 21 MB [S1] | REQ-IF-004, REQ-SEC-001 |
| Sensor control | IO | I2C | 2 controllers [S1] | up to 1 Mbit/s [A2] | Sensor configuration and status | REQ-IF-005 |
| Sensor GPIO | IO | — | 8 pins [S1] | — | Sensor reset, frame synchronisation, power enable | REQ-IF-005 |
| Safety PMIC link | IO | SPI | 1 port, 4 pins [A3] | up to 20 MHz [A3] | Question-and-answer watchdog, supply status | REQ-IF-006 |
| Error output | IO | — | 1 pin [A4] | — | Asserted in D-Safe | REQ-SAF-008 |
| Debug and test | Debug | IEEE 1149.1 JTAG and Arm CoreSight | 5 pins [A5] | up to 25 MHz TCK [A5] | Boundary scan and CPU debug behind the debug lock | REQ-DBG-001, REQ-SEC-004 |
| Reference clock | Clock | — | 1 crystal input [S1] | 25 MHz [S1] | All PLLs | REQ-CLK-002 |

## 2. Pilot tile interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| Stream input `ui_in[7:0]` | IO | — | 8 input pins [S5] | 25 MHz, one byte per cycle [S1] | Weights, biases and input activations of WL-12; fault-injection commands in test mode | REQ-IF-007, REQ-PERF-009 |
| Result output `uo_out[7:0]` | IO | — | 8 output pins [S5] | 25 MHz, one byte per cycle [S1] | Output feature map of WL-12; status word in status mode | REQ-IF-007, REQ-DBG-002 |
| Control and flags `uio[7:0]` | IO | — | 8 bidirectional pins [S5] | — | Handshake, mode select and error flags | REQ-IF-007, REQ-SAF-017, REQ-SAF-018 |
| Clock and reset | Clock | — | `clk` and `rst_n` [S5] | 25 MHz [S1] | Tile clock from the devkit | REQ-CLK-001 |

### Pin map

| Pin | Direction | Function |
| --- | --- | --- |
| `ui_in[7:0]` | in | Data byte: weight, bias, activation or fault-injection command |
| `uo_out[7:0]` | out | Result byte, or status byte in status mode |
| `uio[0]` | in | `in_valid`: a data byte is present |
| `uio[1]` | out | `in_ready`: the tile accepts a byte |
| `uio[2]` | out | `out_valid`: a result byte is present |
| `uio[3]` | in | `mode`: 0 compute, 1 status and test |
| `uio[4]` | out | `err_lockstep`: lockstep mismatch |
| `uio[5]` | out | `err_ecc_corr`: single-bit buffer error corrected |
| `uio[6]` | out | `err_ecc_uncorr`: double-bit buffer error |
| `uio[7]` | out | `err_stream`: stream CRC or watchdog error |

## 3. Electrical and timing notes

- Camera link: CSI-2 frames carry a CRC per packet; REQ-IF-001's acceptance soak counts CRC errors over 1 hour [S1].
- LPDDR4X: inline ECC takes part of the 12.8 GB/s peak [S1]; the DRAM bandwidth tree leaves 0.66 GB/s of headroom under its 15% margin [S2].
- Pilot: GF180MCU IO voltage and the devkit's supply are set by the Tiny Tapeout template; at 25 MHz [S1] the byte stream gives 25 MB/s in each direction.

## 4. Open items

- IO-01: confirm the internal bus widths (CNN engine and CPU ports of the interconnect) in S4; owner chief-architect; due G3; linked RISK-015.
- IO-02: confirm the octal-SPI boot-time budget against the flash part chosen in S4; owner requirements-engineer; due G3.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md`, version 0.2: REQ-IF-001 to REQ-IF-007, REQ-MEM-001 (32-bit LPDDR4/4X at 3200 MT/s, 12.8 GB/s, inline ECC), REQ-MEM-004 (2 GB), REQ-IF-002 (two CAN-FD at 5 Mbit/s), REQ-IF-003 (1 Gbit/s Ethernet), REQ-IF-004 (octal-SPI at 200 MHz, about 21 MB), REQ-IF-005 (two I2C, eight GPIO), REQ-CLK-001 (25 MHz pilot), REQ-CLK-002 (25 MHz reference).
- [S2] Project file `docs/product-research/requirements/ppa-budget.md`, version 0.1: DRAM bandwidth tree, 6.4 GB/s root, 4.78 GB/s allocated.
- [S3] onsemi, AR0233AT product brief (DigiKey copy), read 2026-12-14: 2048 × 1280, 4-lane MIPI CSI-2. https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7169/AR0233AT-3688810.pdf
- [S4] Texas Instruments, TDA4VM-Q1 product page, read 2026-12-14: CSI-2 RX at 2.5 Gbps per lane. https://www.ti.com/product/TDA4VM-Q1
- [S5] Tiny Tapeout, `ttgf-verilog-template` `info.yaml`, read 2026-12-14: pins `ui[0]` to `ui[7]`, `uo[0]` to `uo[7]`, `uio[0]` to `uio[7]`, plus clock and reset. https://github.com/TinyTapeout/ttgf-verilog-template/blob/main/info.yaml

## Assumptions

- [A1] Octal-SPI uses 8 data pins plus clock, chip select and data strobe; the part is chosen in S4.
- [A2] I2C fast-mode plus at up to 1 Mbit/s for sensor configuration; requirements-engineer choice.
- [A3] SPI to the safety PMIC: 4 pins at up to 20 MHz, a common PMIC interface rate; confirmed with the PMIC in S4.
- [A4] One dedicated error output pin, open-drain, read by the PMIC or a vehicle ECU.
- [A5] JTAG with 5 pins (TCK, TMS, TDI, TDO, TRST) at up to 25 MHz TCK; requirements-engineer choice.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | First draft: 11 production interfaces, 4 pilot interfaces with pin map, from the SRS and the DRAM bandwidth budget |
| 1.0 | 2026-12-14 | product-owner | Approved for G2 (auto) |
