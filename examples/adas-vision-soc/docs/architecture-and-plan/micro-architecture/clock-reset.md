# AVS-1 clocks, resets and clock-domain crossings

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-CLOCK-RESET | 0.2 | Draft | 2026-12-17 | rtl-designer |

Every clock, reset and crossing of the AVS-1 production SoC and of the GF180MCU pilot tile. The names here are used unchanged by ADASVISIONSOC-AP-MICROARCH-SPEC and ADASVISIONSOC-AP-POWER-INTENT. One operating point, no DVFS, as the S3 power states fix [S2].

## 1. Clocks

| Clock | Source | Frequency (MHz) | Blocks | Req |
| --- | --- | --- | --- | --- |
| clk_ref | 25 MHz crystal on the reference-clock pin [S1] | 25 | BLK-sys-ctrl, BLK-can | REQ-CLK-002 |
| clk_cnn | PLL_CNN from clk_ref; the selected design point's clock (DP-06) [S3] | 1000 | BLK-cnn-array, BLK-cnn-vector, BLK-cnn-dma, BLK-cnn-safety, BLK-sram, BLK-noc | REQ-PERF-005 |
| clk_sys | PLL_SYS from clk_ref; fabric clock of the 256-bit AXI crossbar [S3] | 800 | BLK-noc, BLK-cnn-dma, BLK-ddr, BLK-isp, BLK-cpu, BLK-safety-island, BLK-eth, BLK-ospi, BLK-security, BLK-debug | REQ-MEM-001 |
| clk_cpu | PLL_CPU from clk_ref [S1] | 1200 | BLK-cpu | REQ-PERF-010 |
| clk_safe | PLL_SYS divided by 2 in D-Active, D-Idle and D-Safe; clk_ref (25 MHz) in D-Standby through the glitch-free switch of BLK-sys-ctrl [A1] | 400 | BLK-safety-island | REQ-SAF-009, REQ-PWR-004 |
| clk_isp | PLL_SYS divided by 2: 2 pixels per clock [S3] | 400 | BLK-isp, BLK-csi2 | REQ-PERF-007 |
| clk_csi | D-PHY byte clock, 2.5 Gbps per lane divided by 8 [S1] | 312.5 | BLK-csi2 | REQ-IF-001 |
| clk_ddr | PLL_DDR, 1:4 of the 1600 MHz LPDDR4X-3200 clock [S1] [A2] | 400 | BLK-ddr | REQ-MEM-001 |
| clk_per | PLL_SYS divided by 8 in D-Active, D-Idle and D-Safe; clk_ref (25 MHz) in D-Standby through the glitch-free switch of BLK-sys-ctrl [A1] | 100 | BLK-periph, BLK-can, BLK-io-ring, BLK-noc, BLK-aon-bus | REQ-IF-002, REQ-IF-005, REQ-IF-006, REQ-PWR-004 |
| clk_ospi | PLL_SYS divided by 4 [S1] | 200 | BLK-ospi | REQ-IF-004 |
| clk_eth | PLL_ETH from clk_ref, RGMII transmit clock [S1] [A3] | 125 | BLK-eth | REQ-IF-003 |
| tck | JTAG test clock pin, up to 25 MHz [S1] | 25 | BLK-debug | REQ-DBG-001 |
| clk_pilot | Tiny Tapeout devkit clock pin of the pilot tile [S1] | 25 | BLK-pilot-io, BLK-cnn-array, BLK-cnn-safety, BLK-sram | REQ-CLK-001 |

- clk_pilot exists only on the pilot tile, where the pilot slices of BLK-cnn-array, BLK-cnn-safety and BLK-sram run with BLK-pilot-io on one clock; no pilot signal crosses to a production clock.
- clk_ref feeds every PLL (REQ-CLK-002) and is the reference of the clock monitors in BLK-sys-ctrl (REQ-SAF-013).
- D-Standby clocks: before D-Standby stops PLL_SYS, BLK-sys-ctrl's `clk_switch` moves clk_safe and clk_per to clk_ref with glitch-free switches, so the safety island, the always-on bus, the PMIC SPI, the error pin and the CAN controllers keep running at 25 MHz [S1] [A1]; on wake PLL_SYS locks first and the switches move back. Every other clock is stopped in D-Standby: their domains are off (ADASVISIONSOC-AP-POWER-INTENT), and LPDDR4X refreshes itself.

## 2. Resets

| Reset | Kind | Source | Clock | Blocks |
| --- | --- | --- | --- | --- |
| por_n | por | Power-on-reset cell on the always-on supply | — | BLK-sys-ctrl |
| rst_aon_n | async-assert-sync-deassert | BLK-sys-ctrl from por_n, the PMIC reset pin and the watchdog | clk_ref | BLK-sys-ctrl, BLK-can |
| rst_per_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_per | BLK-periph, BLK-can, BLK-io-ring, BLK-aon-bus |
| rst_safe_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_safe | BLK-safety-island |
| rst_sys_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_sys | BLK-noc, BLK-security, BLK-ddr |
| rst_ddr_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_ddr | BLK-ddr |
| rst_cpu_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_cpu | BLK-cpu |
| rst_cnn_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer, or the safety island through `SW_RESET` on the always-on bus | clk_cnn | BLK-cnn-array, BLK-cnn-vector, BLK-cnn-dma, BLK-cnn-safety, BLK-sram |
| rst_isp_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_isp | BLK-isp, BLK-csi2 |
| rst_csi_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_csi | BLK-csi2 |
| rst_ospi_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_ospi | BLK-ospi |
| rst_eth_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_eth | BLK-eth |
| trst_n | async | JTAG TRST pin | tck | BLK-debug |
| rst_pilot_n | async-assert-sync-deassert | Tiny Tapeout `rst_n` pin | clk_pilot | BLK-pilot-io, BLK-cnn-array, BLK-cnn-safety, BLK-sram |

Release order: rst_aon_n, rst_per_n and rst_safe_n first (the safety island and its always-on bus must run before anything they supervise), then rst_sys_n and rst_ddr_n (LPDDR4X training inside the 20 ms cold-boot leaf), then rst_cpu_n, rst_ospi_n, rst_eth_n, rst_isp_n and rst_csi_n, and rst_cnn_n last after the start-up self-test [S2]. The safety island holds rst_cnn_n through BLK-sys-ctrl to stop the engine in D-Safe (REQ-SAF-008); its own `engine_stop` line halts the scheduler within cycles before that.

## 3. Clock-domain crossings

| From clock | To clock | Signal | Synchronizer | Block |
| --- | --- | --- | --- | --- |
| clk_cnn | clk_sys | CNN DMA AXI write and read-address channels | async-fifo | BLK-cnn-dma |
| clk_sys | clk_cnn | CNN DMA AXI read-data and write-response channels | async-fifo | BLK-cnn-dma |
| clk_sys | clk_cnn | SRAM AXI subordinate request channels | async-fifo | BLK-noc |
| clk_cnn | clk_sys | SRAM AXI read data and responses | async-fifo | BLK-noc |
| clk_sys | clk_per | AXI to APB bridge | handshake | BLK-noc |
| clk_per | clk_cnn | APB to the registers of the CNN engine blocks and the SRAM | handshake | BLK-noc |
| clk_per | clk_ddr | APB to the LPDDR4X controller registers | handshake | BLK-noc |
| clk_per | clk_isp | APB to the image-pipeline registers | handshake | BLK-noc |
| clk_per | clk_csi | APB to the CSI-2 receiver registers | handshake | BLK-noc |
| clk_per | clk_eth | APB to the Ethernet MAC registers | handshake | BLK-noc |
| clk_per | clk_sys | APB to the security block registers | handshake | BLK-noc |
| clk_sys | clk_ddr | AXI to the LPDDR4X controller | async-fifo | BLK-ddr |
| clk_ddr | clk_sys | LPDDR4X read data and responses | async-fifo | BLK-ddr |
| clk_ref | clk_ddr | Self-refresh request | handshake | BLK-ddr |
| clk_ddr | clk_ref | Self-refresh acknowledge | handshake | BLK-sys-ctrl |
| clk_isp | clk_sys | Image-pipeline AXI write channel | async-fifo | BLK-isp |
| clk_csi | clk_isp | Pixel stream after CSI-2 unpacking | async-fifo | BLK-csi2 |
| clk_cpu | clk_sys | CPU cluster AXI manager | async-fifo | BLK-cpu |
| clk_cnn | clk_cpu | CNN DMA and SRAM interrupt lines | 2-flop | BLK-cpu |
| clk_ddr | clk_cpu | LPDDR4X controller interrupt line | 2-flop | BLK-cpu |
| clk_isp | clk_cpu | End-of-frame interrupt line | 2-flop | BLK-cpu |
| clk_csi | clk_cpu | CSI-2 interrupt line | 2-flop | BLK-cpu |
| clk_eth | clk_cpu | Ethernet MAC interrupt line | 2-flop | BLK-cpu |
| clk_ospi | clk_cpu | Octal-SPI interrupt line | 2-flop | BLK-cpu |
| clk_per | clk_cpu | CAN and sensor-peripheral interrupt lines | 2-flop | BLK-cpu |
| clk_sys | clk_cpu | Crypto interrupt line | 2-flop | BLK-cpu |
| clk_ref | clk_cpu | Power-state interrupt line | 2-flop | BLK-cpu |
| clk_safe | clk_cpu | Safety-island notice (list invalidation, safe state) | 2-flop | BLK-cpu |
| clk_safe | clk_sys | Safety-island AXI manager | async-fifo | BLK-safety-island |
| clk_cnn | clk_safe | Engine and SRAM error lines | 2-flop | BLK-safety-island |
| clk_sys | clk_safe | Crossbar error lines | 2-flop | BLK-safety-island |
| clk_ddr | clk_safe | LPDDR4X ECC error lines | 2-flop | BLK-safety-island |
| clk_csi | clk_safe | CSI-2 error lines | 2-flop | BLK-safety-island |
| clk_isp | clk_safe | Image-pipeline error lines | 2-flop | BLK-safety-island |
| clk_cpu | clk_safe | CPU cache and core error lines | 2-flop | BLK-safety-island |
| clk_ref | clk_safe | Clock and supply monitor error lines | 2-flop | BLK-safety-island |
| clk_per | clk_safe | Always-on bus and PMIC-link error lines | 2-flop | BLK-safety-island |
| clk_safe | clk_per | Island APB requests onto the always-on bus | handshake | BLK-aon-bus |
| clk_per | clk_safe | Always-on bus read data and responses to the island | handshake | BLK-aon-bus |
| clk_per | clk_ref | APB to the power-controller registers | handshake | BLK-sys-ctrl |
| clk_safe | clk_cnn | Engine stop | 2-flop | BLK-cnn-safety |
| clk_safe | clk_per | Error-pin request | 2-flop | BLK-periph |
| clk_eth | clk_sys | Ethernet MAC DMA | async-fifo | BLK-eth |
| clk_ospi | clk_sys | Octal-SPI read data | async-fifo | BLK-ospi |
| tck | clk_sys | Debug access port transactions | handshake | BLK-debug |
| clk_ref | clk_per | CAN wake-frame detect status to the controller | pulse | BLK-can |
| clk_cnn | clk_ref | Clock-monitor edge counter of clk_cnn | gray | BLK-sys-ctrl |
| clk_sys | clk_ref | Clock-monitor edge counter of clk_sys | gray | BLK-sys-ctrl |
| clk_cpu | clk_ref | Clock-monitor edge counter of clk_cpu | gray | BLK-sys-ctrl |
| clk_safe | clk_ref | Clock-monitor edge counter of clk_safe | gray | BLK-sys-ctrl |
| clk_isp | clk_ref | Clock-monitor edge counter of clk_isp | gray | BLK-sys-ctrl |
| clk_csi | clk_ref | Clock-monitor edge counter of clk_csi | gray | BLK-sys-ctrl |
| clk_ddr | clk_ref | Clock-monitor edge counter of clk_ddr | gray | BLK-sys-ctrl |
| clk_per | clk_ref | Clock-monitor edge counter of clk_per | gray | BLK-sys-ctrl |
| clk_ospi | clk_ref | Clock-monitor edge counter of clk_ospi | gray | BLK-sys-ctrl |
| clk_eth | clk_ref | Clock-monitor edge counter of clk_eth | gray | BLK-sys-ctrl |

## 4. Rules

- Every multi-bit crossing goes through an asynchronous FIFO with Gray-coded pointers or a request-acknowledge handshake with the data held stable; single-bit levels (interrupts, error lines, engine stop, self-refresh request and acknowledge) use two flops; events use pulse synchronisers. No bus passes through parallel two-flop synchronisers. A handshake row covers both its request and its acknowledge; a bridge's return path has its own row where it carries data (AXI read data, the always-on bus's responses).
- The connected ports of ADASVISIONSOC-AP-MICROARCH-SPEC on different clocks all have a row above: the APB manager of the crossbar into every target clock, every interrupt line into clk_cpu, the island's APB manager and error-pin request into clk_per, its engine stop into clk_cnn, the self-refresh handshake, and the always-on bus into clk_ref. The island's error lines arrive on an `async` port and are synchronised inside the island, one row per source clock.
- The clock switch of D-Standby is glitch-free; the clk_per and clk_safe crossings above stay valid when both run from clk_ref, because a handshake or two-flop synchroniser does not assume unrelated clocks.
- The lockstep copies of the CNN engine share clk_cnn and rst_cnn_n but are fed through separate clock-tree branches with a two-cycle skew between copies, so a clock glitch cannot hit both identically [A4].
- The pilot tile has one clock and one reset; its inputs are driven by the devkit microcontroller from the same clock [S1] [A5], and its `uio` control inputs still pass two flops before use.
- Each CDC row becomes a formal property in ADASVISIONSOC-AP-VERIFICATION-PLAN (VP-013: FIFO ordering, handshake data stability, Gray-code single-bit change); RISK-024 tracks the crossings and isolation of the third-party IP that S6 integrates.

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (ADASVISIONSOC-PR-INTERFACES): 25 MHz reference clock; CSI-2 at up to 2.5 Gbps per lane; LPDDR4X at up to 3200 MT/s; octal SPI at up to 200 MHz; 1 Gbit/s RGMII; JTAG TCK up to 25 MHz; pilot clock 25 MHz on the Tiny Tapeout pins; and `srs.md` REQ-PERF-010 (1.2 GHz CPUs).
- [S2] Project files `docs/product-research/requirements/power-states.md` (one operating point, no DVFS; D-Standby keeps the safety island, CAN wake and LPDDR4X self-refresh) and `ppa-budget.md` (cold-boot tree: LPDDR4X training 20 ms, self-test 50 ms); `srs.md` REQ-PWR-004 (100 mW standby).
- [S3] Project file `docs/architecture-and-plan/architecture/architecture-spec.md` (ADASVISIONSOC-AP-ARCHITECTURE-SPEC): DP-06 at 1.0 GHz; 256-bit AXI at 800 MHz; image pipeline at 2 pixels per clock and 400 MHz.

## Assumptions

- [A1] Divider choices: 400 MHz for the Cortex-R52-class pair and 100 MHz for the APB peripherals, common rates for these classes of IP at 16 nm; confirmed by the IP vendors' timing in S6. In D-Standby both run from the 25 MHz reference: enough for the PMIC watchdog service, CAN wake handling and the island's monitoring, at a fraction of the active switching power inside the 100 mW standby budget [S2].
- [A2] LPDDR4X controller at a 1:4 ratio to the PHY clock: 3200 MT/s ÷ 2 = 1600 MHz, ÷ 4 = 400 MHz.
- [A3] RGMII at 1 Gbit/s uses a 125 MHz clock with double data rate on 4 data lines.
- [A4] Two-cycle skew between lockstep copies, the usual protection against common-cause timing faults; the comparator delays copy A by the same two cycles.
- [A5] The devkit microcontroller drives `ui_in` and `uio` from the clock it supplies to the tile, so the data inputs are synchronous; the protocol nevertheless holds data for one cycle after `in_valid`.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First plan: 13 clocks, 14 resets, 17 crossings, rules |
| 0.2 | 2026-12-17 | rtl-designer | Rework for the G4 pre-review: DP-06; D-Standby clocks defined (clk_safe and clk_per on clk_ref through glitch-free switches); BLK-aon-bus; 57 crossings: APB into every target clock, all interrupt lines into clk_cpu, island error lines per source clock, always-on bus, engine stop, error pin, self-refresh handshake, clock monitors of every functional clock |
