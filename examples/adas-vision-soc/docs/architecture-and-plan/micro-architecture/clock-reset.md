# AVS-1 clocks, resets and clock-domain crossings

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-CLOCK-RESET | 0.1 | Draft | 2026-12-16 | rtl-designer |

Every clock, reset and crossing of the AVS-1 production SoC and of the GF180MCU pilot tile. The names here are used unchanged by ADASVISIONSOC-AP-MICROARCH-SPEC and ADASVISIONSOC-AP-POWER-INTENT. One operating point, no DVFS, as the S3 power states fix [S2].

## 1. Clocks

| Clock | Source | Frequency (MHz) | Blocks | Req |
| --- | --- | --- | --- | --- |
| clk_ref | 25 MHz crystal on the reference-clock pin [S1] | 25 | BLK-sys-ctrl, BLK-can | REQ-CLK-002 |
| clk_cnn | PLL_CNN from clk_ref; the selected design point's clock (DP-03) [S3] | 1000 | BLK-cnn-array, BLK-cnn-vector, BLK-cnn-dma, BLK-cnn-safety, BLK-sram, BLK-noc | REQ-PERF-005 |
| clk_sys | PLL_SYS from clk_ref; fabric clock of the 256-bit AXI crossbar [S3] | 800 | BLK-noc, BLK-cnn-dma, BLK-ddr, BLK-isp, BLK-cpu, BLK-safety-island, BLK-eth, BLK-ospi, BLK-security, BLK-debug | REQ-MEM-001 |
| clk_cpu | PLL_CPU from clk_ref [S1] | 1200 | BLK-cpu | REQ-PERF-010 |
| clk_safe | PLL_SYS divided by 2 [A1] | 400 | BLK-safety-island | REQ-SAF-009 |
| clk_isp | PLL_SYS divided by 2: 2 pixels per clock [S3] | 400 | BLK-isp, BLK-csi2 | REQ-PERF-007 |
| clk_csi | D-PHY byte clock, 2.5 Gbps per lane divided by 8 [S1] | 312.5 | BLK-csi2 | REQ-IF-001 |
| clk_ddr | PLL_DDR, 1:4 of the 1600 MHz LPDDR4X-3200 clock [S1] [A2] | 400 | BLK-ddr | REQ-MEM-001 |
| clk_per | PLL_SYS divided by 8 [A1] | 100 | BLK-periph, BLK-can, BLK-io-ring, BLK-noc | REQ-IF-002, REQ-IF-005, REQ-IF-006 |
| clk_ospi | PLL_SYS divided by 4 [S1] | 200 | BLK-ospi | REQ-IF-004 |
| clk_eth | PLL_ETH from clk_ref, RGMII transmit clock [S1] [A3] | 125 | BLK-eth | REQ-IF-003 |
| tck | JTAG test clock pin, up to 25 MHz [S1] | 25 | BLK-debug | REQ-DBG-001 |
| clk_pilot | Tiny Tapeout devkit clock pin of the pilot tile [S1] | 25 | BLK-pilot-io, BLK-cnn-array, BLK-cnn-safety, BLK-sram | REQ-CLK-001 |

- clk_pilot exists only on the pilot tile, where the pilot slices of BLK-cnn-array, BLK-cnn-safety and BLK-sram run with BLK-pilot-io on one clock; no pilot signal crosses to a production clock.
- clk_ref feeds every PLL (REQ-CLK-002) and is the reference of the clock monitors in BLK-sys-ctrl (REQ-SAF-013).

## 2. Resets

| Reset | Kind | Source | Clock | Blocks |
| --- | --- | --- | --- | --- |
| por_n | por | Power-on-reset cell on the always-on supply | — | BLK-sys-ctrl |
| rst_aon_n | async-assert-sync-deassert | BLK-sys-ctrl from por_n, the PMIC reset pin and the watchdog | clk_ref | BLK-sys-ctrl, BLK-can |
| rst_per_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_per | BLK-periph, BLK-can, BLK-io-ring |
| rst_safe_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_safe | BLK-safety-island |
| rst_sys_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_sys | BLK-noc, BLK-security, BLK-ddr |
| rst_ddr_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_ddr | BLK-ddr |
| rst_cpu_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_cpu | BLK-cpu |
| rst_cnn_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer and the safety island's engine reset | clk_cnn | BLK-cnn-array, BLK-cnn-vector, BLK-cnn-dma, BLK-cnn-safety, BLK-sram |
| rst_isp_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_isp | BLK-isp, BLK-csi2 |
| rst_csi_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_csi | BLK-csi2 |
| rst_ospi_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_ospi | BLK-ospi |
| rst_eth_n | async-assert-sync-deassert | BLK-sys-ctrl reset sequencer | clk_eth | BLK-eth |
| trst_n | async | JTAG TRST pin | tck | BLK-debug |
| rst_pilot_n | async-assert-sync-deassert | Tiny Tapeout `rst_n` pin | clk_pilot | BLK-pilot-io, BLK-cnn-array, BLK-cnn-safety, BLK-sram |

Release order: rst_aon_n and rst_safe_n first (the safety island must run before anything it supervises), then rst_sys_n and rst_ddr_n (LPDDR4X training inside the 20 ms cold-boot leaf), then rst_cpu_n, rst_per_n, rst_ospi_n, rst_eth_n, rst_isp_n and rst_csi_n, and rst_cnn_n last after the start-up self-test [S2]. The safety island can hold rst_cnn_n to stop the engine in D-Safe (REQ-SAF-008).

## 3. Clock-domain crossings

| From clock | To clock | Signal | Synchronizer | Block |
| --- | --- | --- | --- | --- |
| clk_cnn | clk_sys | DMA AXI read and write channels | async-fifo | BLK-cnn-dma |
| clk_sys | clk_cnn | DMA register writes and doorbell | handshake | BLK-cnn-dma |
| clk_sys | clk_cnn | SRAM AXI subordinate channels | async-fifo | BLK-noc |
| clk_sys | clk_per | APB bridge to the peripherals | handshake | BLK-noc |
| clk_sys | clk_ddr | AXI to the LPDDR4X controller | async-fifo | BLK-ddr |
| clk_isp | clk_sys | Image-pipeline AXI write channel | async-fifo | BLK-isp |
| clk_csi | clk_isp | Pixel stream after CSI-2 unpacking | async-fifo | BLK-csi2 |
| clk_cpu | clk_sys | CPU cluster AXI manager | async-fifo | BLK-cpu |
| clk_safe | clk_sys | Safety-island AXI manager | async-fifo | BLK-safety-island |
| clk_cnn | clk_safe | Engine error lines (compare mismatch, watchdog, ECC) | 2-flop | BLK-safety-island |
| clk_per | clk_safe | Error-pin and PMIC watchdog status | 2-flop | BLK-safety-island |
| clk_eth | clk_sys | Ethernet MAC DMA | async-fifo | BLK-eth |
| clk_ospi | clk_sys | Octal-SPI read data | async-fifo | BLK-ospi |
| tck | clk_sys | Debug access port transactions | handshake | BLK-debug |
| clk_ref | clk_per | CAN wake-frame detect event | pulse | BLK-can |
| clk_cnn | clk_ref | Clock-monitor edge counter of clk_cnn | gray | BLK-sys-ctrl |
| clk_cpu | clk_ref | Clock-monitor edge counter of clk_cpu | gray | BLK-sys-ctrl |

## 4. Rules

- Every multi-bit crossing goes through an asynchronous FIFO with Gray-coded pointers or a request-acknowledge handshake with the data held stable; single-bit levels use two flops; events use pulse synchronisers. No bus passes through parallel two-flop synchronisers.
- The lockstep copies of the CNN engine share clk_cnn and rst_cnn_n but are fed through separate clock-tree branches with a two-cycle skew between copies, so a clock glitch cannot hit both identically [A4].
- The pilot tile has one clock and one reset; its inputs are driven by the devkit microcontroller from the same clock [S1] [A5], and its `uio` control inputs still pass two flops before use.
- Each CDC row becomes a formal property in ADASVISIONSOC-AP-VERIFICATION-PLAN (FIFO ordering, handshake data stability, Gray-code single-bit change).

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (ADASVISIONSOC-PR-INTERFACES): 25 MHz reference clock; CSI-2 at up to 2.5 Gbps per lane; LPDDR4X at up to 3200 MT/s; octal SPI at up to 200 MHz; 1 Gbit/s RGMII; JTAG TCK up to 25 MHz; pilot clock 25 MHz on the Tiny Tapeout pins; and `srs.md` REQ-PERF-010 (1.2 GHz CPUs).
- [S2] Project files `docs/product-research/requirements/power-states.md` (one operating point, no DVFS) and `ppa-budget.md` (cold-boot tree: LPDDR4X training 20 ms, self-test 50 ms).
- [S3] Project file `docs/architecture-and-plan/architecture/architecture-spec.md` (ADASVISIONSOC-AP-ARCHITECTURE-SPEC): DP-03 at 1.0 GHz; 256-bit AXI at 800 MHz; image pipeline at 2 pixels per clock and 400 MHz.

## Assumptions

- [A1] Divider choices: 400 MHz for the Cortex-R52-class pair and 100 MHz for the APB peripherals, common rates for these classes of IP at 16 nm; confirmed by the IP vendors' timing in S6.
- [A2] LPDDR4X controller at a 1:4 ratio to the PHY clock: 3200 MT/s ÷ 2 = 1600 MHz, ÷ 4 = 400 MHz.
- [A3] RGMII at 1 Gbit/s uses a 125 MHz clock with double data rate on 4 data lines.
- [A4] Two-cycle skew between lockstep copies, the usual protection against common-cause timing faults; the comparator delays copy A by the same two cycles.
- [A5] The devkit microcontroller drives `ui_in` and `uio` from the clock it supplies to the tile, so the data inputs are synchronous; the protocol nevertheless holds data for one cycle after `in_valid`.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First plan: 13 clocks, 14 resets, 17 crossings, rules |
