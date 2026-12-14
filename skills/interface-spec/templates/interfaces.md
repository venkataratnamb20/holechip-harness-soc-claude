# Interfaces: NX-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| {{DOC_PREFIX}}-PR-INTERFACES | 0.1 | Draft | 2026-12-14 | requirements-engineer |

**Product:** EXAMPLE: NX-1 edge NLP inference NPU
**Numbers:** chief-architect
**Numbers from:** `docs/product-research/requirements/ppa-budget.md` (DRAM bandwidth and SRAM capacity trees), `docs/product-research/requirements/srs.md`

> Template from the `interface-spec` skill. Every row, pin and assumption marked EXAMPLE shows the format only: replace it and delete the marker. Keep the Interface table header exactly, link every row to `REQ-` IDs, and give every number an `[S#]` or `[A#]` tag. Replace `{{DOC_PREFIX}}` with the document prefix recorded in the project's `CLAUDE.md`.

## 1. Production interfaces

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: Host link | Host | PCI Express 4.0 [S1] | 4 lanes [A1] | 16 GT/s per lane [S1] | Commands, weights and activations from the host; interrupts | REQ-IF-001 |
| EXAMPLE: DRAM | Memory | LPDDR5X, JEDEC JESD209-5B [S2] | 128-bit data [A2] | up to 8533 Mbps per pin [S2] | Model weights and KV cache | REQ-IF-003, REQ-MEM-001 |
| EXAMPLE: Boot flash | Memory | Serial NOR flash, quad mode | 4 data lines [A3] | 50 MHz [A3] | Signed firmware image read at boot | REQ-SEC-001 |
| EXAMPLE: JTAG | Debug | IEEE 1149.1 [S3] | TDI, TDO, TCK, TMS and optional TRST [S3] | 25 MHz TCK [A4] | Boundary scan, debug access, locked after lifecycle lock | REQ-DBG-001, REQ-SEC-002 |
| EXAMPLE: Status and throttle pins | IO | — | 3 pins [A5] | — | Thermal throttle input, wake output, fault output | REQ-PWR-003 |

## 2. Pilot tile interfaces (Tiny Tapeout)

| Interface | Type | Standard | Width/lanes | Rate | Purpose | Req |
| --- | --- | --- | --- | --- | --- | --- |
| EXAMPLE: SPI target | Host | SPI mode 0 | 4 pins on uio[3:0] [A6] | <= 10 MHz [A7] | Load weights and inputs; read results and stopped-clock debug state | REQ-IF-002, REQ-DBG-002 |
| EXAMPLE: Mode and handshake inputs | IO | Tiny Tapeout ui_in [S4] | 8 inputs [S4] | — | Mode select, start, single-step | REQ-IF-002 |
| EXAMPLE: Status outputs | IO | Tiny Tapeout uo_out [S4] | 8 outputs [S4] | — | Done, error, busy and a debug byte | REQ-IF-002, REQ-DBG-002 |
| EXAMPLE: Clock and reset | Clock | Tiny Tapeout clk and rst_n [S4] | 2 pins [S5] | 20 MHz [A8] | Core clock from the demo board; active-low reset | REQ-CLK-001 |

### Pin map

| Pins | Direction | Signal | Notes |
| --- | --- | --- | --- |
| ui[0] | in | MODE | EXAMPLE: low selects run, high selects debug |
| ui[1] | in | START | EXAMPLE: rising edge starts a forward pass |
| ui[2] | in | STEP | EXAMPLE: single-step in debug mode |
| ui[7:3] | in | unused | EXAMPLE: tied off in RTL |
| uo[0] | out | DONE | EXAMPLE: forward pass finished |
| uo[1] | out | ERROR | EXAMPLE: sticky error flag |
| uo[2] | out | BUSY | EXAMPLE: high while computing |
| uo[7:3] | out | DBG[4:0] | EXAMPLE: debug byte selected over SPI |
| uio[0] | in | SPI CS_N | EXAMPLE: Pmod SPI pin order from the Tiny Tapeout pinout page [S6] |
| uio[1] | in | SPI MOSI | EXAMPLE: as above |
| uio[2] | out | SPI MISO | EXAMPLE: uio_oe[2] driven high |
| uio[3] | in | SPI SCK | EXAMPLE: as above |
| uio[7:4] | in | unused | EXAMPLE: uio_oe driven low |

EXAMPLE: Pins used are 3 inputs, 8 outputs and 4 bidirectional, plus clock and reset, within the 26 IO pins of a project [S5].

## 3. Electrical and timing notes

- Pilot pad limits on the Tiny Tapeout GPIO page are for the sky130 pad: 33 MHz maximum output, 66 MHz maximum input, 4 mA drive [S5]. They apply to the Sky130 shuttle; a shuttle on another PDK needs its own pad data (section 4).
- EXAMPLE: Production electrical limits (IO voltages, termination, ESD) are set with the PHY and package choices at S5 and S13.

## 4. Open items

- EXAMPLE: OI-01: confirm the pad limits for the chosen shuttle against its current GPIO page and confirm [A7] and [A8]; owner requirements-engineer; due before G2.

## Sources

- [S1] D. Das Sharma, "What's the Difference Going from PCIe 3.0 to PCIe 6.0?", Electronic Design (PCIe 4.0 at 16 GT/s), https://www.electronicdesign.com/industrial-automation/article/21136215/whats-the-difference-going-from-pcie-30-to-pcie-60
- [S2] JEDEC JESD209-5B announcement (LPDDR5X, 8533 Mbps), https://www.businesswire.com/news/home/20210728005691/en/JEDEC-Publishes-New-and-Updated-Standards-for-Low-Power-Memory-Devices-Used-in-5G-and-AI-Applications
- [S3] M. Williams, "Low Pin-count Debug Interfaces for Multi-device Systems", ARM, 2009 (IEEE 1149.1 pins), https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Low_Pin-Count_Debug_Interfaces_for_Multi-device_Systems.pdf
- [S4] Tiny Tapeout Sky130 template, `src/project.v` (ui_in, uo_out, uio_in, uio_out, uio_oe, ena, clk, rst_n), https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/src/project.v
- [S5] Tiny Tapeout GPIO specification (26 IO pins; sky130 pad limits), https://tinytapeout.com/specs/gpio
- [S6] Tiny Tapeout Pmod pinouts (SPI on uio), https://tinytapeout.com/specs/pinouts/

## Assumptions

- [A1] EXAMPLE: Four lanes, matching competitor M.2 modules in `docs/product-research/competition/competitors.md`.
- [A2] EXAMPLE: Width from the DRAM bandwidth budget root: a 128-bit bus at 8533 Mbps gives about 136 GB/s peak, enough for the 100 GB/s sustained root if efficiency stays above about 73%.
- [A3] EXAMPLE: Quad-mode boot flash at 50 MHz loads the firmware within the D3cold exit budget.
- [A4] EXAMPLE: TCK rate taken from the debug module's timing constraint, not a bench guess.
- [A5] EXAMPLE: Three sideband pins for platform power management.
- [A6] EXAMPLE: SPI on uio[3:0]; confirm against the Pmod pin order [S6] before RTL.
- [A7] EXAMPLE: SPI clock well below the sky130 pad output limit.
- [A8] EXAMPLE: Pilot core clock equals the REQ-CLK-001 target.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-14 | requirements-engineer | EXAMPLE: First draft from PPA budget version 0.1 |
