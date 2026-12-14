# Interface catalogue

Facts for `interface-spec`, with sources. Source tags [S#] refer to the list at the end of this file. Check the current edition of any standard before G2; the figures here are what the cited pages state.

## 1. Host bus

| Option | When | Facts to cite |
| --- | --- | --- |
| PCIe | Module or card (M.2, add-in card) | Per-lane rates: PCIe 3.0 8 GT/s, 4.0 16 GT/s, 5.0 32 GT/s, 6.0 64 GT/s; 128b/130b encoding from 3.0; PAM4 and FLITs in 6.0 [S1]. Power management: D-states and L1 substates, see `power-state-spec`. |
| AXI, OBI, APB, TileLink | IP block inside an SoC | Data width, address width, ID width, burst support and protocol version are integration choices; competitor IP lists AXI at 128/256/512 bits (plugin note `${CLAUDE_PLUGIN_ROOT}/docs/research/competition/nlp-inference-silicon.md`). Write every bus port as "`<D>`-bit data, `<A>`-bit address", plus ID width and bursts for AXI, and say whether it is a manager or subordinate. |
| USB | Plug-in accelerator stick | Competitor modules pair USB with PCIe (for example NXP Ara240: PCIe Gen4 x4 and USB 3.2, same research note). |
| SPI | Pilot tile, microcontroller companion | Fits the Tiny Tapeout pin budget (section 4). |

## 2. Memory

| Option | Facts to cite |
| --- | --- |
| LPDDR5 / LPDDR5X | JEDEC JESD209-5B covers LPDDR5 and the LPDDR5X extension and raises the data rate to 8533 Mbps per pin [S2]. Peak bandwidth = data rate per pin × bus width ÷ 8; sustained bandwidth is lower and must be an `[A#]` or measured figure. |
| On-chip SRAM | Size from the memory-hierarchy decision (S4); the pilot uses shuttle SRAM macros (section 4). |
| Flash for boot | Holds the signed firmware image (`REQ-SEC-*`); interface width and clock are product choices. |

## 3. Debug and test

| Option | Pins | Facts to cite |
| --- | --- | --- |
| IEEE 1149.1 (JTAG) | TDI, TDO, TCK, TMS, optional TRST | Two unidirectional data pins, a clock, a state-machine control pin and an optional reset [S3] |
| IEEE 1149.7 (two-pin operation) | TCKC, TMSC | In two-pin operation 1149.7 uses only the TCK and TMS pins, named TCKC and TMSC [S3] |
| Arm Serial Wire Debug | SWDIO, SWCLK | SWDIO and SWCLK can be overlaid on JTAG TMS and TCK [S3] |
| Scan and IJTAG | through the TAP | IEEE 1500 and 1687 access belong to the DFT plan (S5, S8); list the TAP here |

## 4. Pilot tile on Tiny Tapeout

| Item | Fact | Source |
| --- | --- | --- |
| Project ports | `ui_in[7:0]` dedicated inputs, `uo_out[7:0]` dedicated outputs, `uio_in[7:0]`, `uio_out[7:0]` and `uio_oe[7:0]` (active-high output enable) for the bidirectional pins, plus `ena`, `clk` and `rst_n` (active low) | [S4] |
| IO count | 26 IO pins: clk, rst_n, 8 inputs, 8 outputs, 8 bidirectional | [S5] |
| Pad limits | Maximum output frequency 33 MHz, maximum input frequency 66 MHz, 4 mA drive, IO supply 1.71 V to 5.5 V, inputs not 5 V tolerant; these figures are for the sky130 pad | [S5] |
| Clock | From outside the chip; the demo board's RP2040 generates it; estimated project limit around 66 MHz from the sky130 pad rating | [S6] |
| Tile size and shapes | Sky130 (default PDK): a single tile is about 167 × 108 µm, valid shapes 1x1 to 8x2 [S7]; IHP: about 202 × 155 µm, shapes up to 8x4 [S11]; GF180MCU: about 340 × 160 µm, shapes up to 4x4 (block outlines for every shape: section 5 of the `ppa-budget` skill's `references/pdk-anchors.md`) | [S7], [S11] |
| Analog | Up to 6 analog pins `ua[0]`–`ua[5]`, used in order; analog projects are two tiles high | [S8] |
| Peripherals | SPI, UART, I2C and QSPI Pmod pinouts use `uio[0]`–`uio[7]` | [S9] |
| External memory | QSPI Pmod with a 16 MB flash and two 8 MB PSRAM chips; SPI RAM through the RP2040 (64 kB, slowest option) | [S10] |

**Design consequence.** The pilot's whole host link, debug access, status and clocking must fit in 24 user pins plus clock and reset. A serial host link (SPI target on `uio`) leaves the dedicated inputs and outputs for mode, handshake and status. On a shuttle whose pads differ from sky130 (for example IHP), for any pad limit not on these pages write an `[A#]` assumption and an open item.

## 5. Microcontroller and root-of-trust peripherals

A brief that says "the usual microcontroller IO" does not mean one of each. List the roles the chip plays, give each role the peripheral type it needs, and count instances: roles that must work at the same time get separate instances; a role on another board or in another product variant adds one; pin multiplexing lets the chip have more instances than pads.

| Role | Typical peripheral | Question that sets the instance count |
| --- | --- | --- |
| Console | UART | Is there a separate console for each software world (boot ROM, firmware, secure monitor)? |
| Manufacturing and test | UART or JTAG | Must the test console stay separate from the user console? |
| Management (board controller, side-band) | I2C or SMBus, host and device modes | How many management buses meet the chip on the target boards (power, sensors, the board controller)? |
| Host or TPM link | SPI device | Does the chip sit between a host and its boot flash (pass-through or interposition)? |
| External boot or data flash | SPI host (single, quad) | How many flash parts, and must one be reachable while another is in pass-through? |
| Firmware update and provisioning | USB device or a network port | Is there a path to update firmware without a debug probe? |
| Debug | JTAG or SWD | Is debug locked in production, and is a second debug path needed for manufacturing? |
| Expansion | spare UART, SPI, I2C | Which add-on boards or variants does the MRD name? |
| Platform signals | GPIO | Count straps, resets, interrupts, LEDs and power-good lines on the target boards, then add spares |
| Timekeeping and safety | timers, watchdog, real-time clock | Which watchdogs and periodic tasks run in parallel? |
| Security functions | crypto engines (AES, SHA-2, SHA-3/KMAC, public key, entropy source) | Which algorithms does each use case and certification target need, and which may change? (SRS crypto-agility prompt) |

For every bus the chip exposes or masters (AXI, APB, OBI, TileLink), also record the address width: it fixes the reachable memory map and the register space.

## Sources

- [S1] D. Das Sharma, "What's the Difference Going from PCIe 3.0 to PCIe 6.0?", Electronic Design, 2020, https://www.electronicdesign.com/industrial-automation/article/21136215/whats-the-difference-going-from-pcie-30-to-pcie-60
- [S2] JEDEC JESD209-5B announcement, Business Wire, https://www.businesswire.com/news/home/20210728005691/en/JEDEC-Publishes-New-and-Updated-Standards-for-Low-Power-Memory-Devices-Used-in-5G-and-AI-Applications
- [S3] M. Williams, "Low Pin-count Debug Interfaces for Multi-device Systems", ARM, 2009, https://developer.arm.com/-/media/Arm%20Developer%20Community/PDF/Low_Pin-Count_Debug_Interfaces_for_Multi-device_Systems.pdf
- [S4] Tiny Tapeout Sky130 template, `src/project.v`, https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/src/project.v
- [S5] Tiny Tapeout GPIO specification, https://tinytapeout.com/specs/gpio
- [S6] Tiny Tapeout clock specification, https://tinytapeout.com/specs/clock/
- [S7] Tiny Tapeout Sky130 template, `info.yaml` ("A single tile is about 167x108 uM"), https://github.com/TinyTapeout/ttsky-verilog-template/blob/main/info.yaml
- [S8] Tiny Tapeout analog specification, https://tinytapeout.com/specs/analog/
- [S9] Tiny Tapeout Pmod pinouts, https://tinytapeout.com/specs/pinouts/
- [S10] Tiny Tapeout memory specification, https://tinytapeout.com/specs/memory/
- [S11] Tiny Tapeout IHP template, `info.yaml` ("A single tile is about 202x155 uM"), https://github.com/TinyTapeout/ttihp-verilog-template/blob/main/info.yaml
