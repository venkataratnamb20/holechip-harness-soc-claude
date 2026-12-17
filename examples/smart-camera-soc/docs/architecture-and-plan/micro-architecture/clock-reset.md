# Clocks, resets and clock-domain crossings: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-CLOCK-RESET | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Inputs:** SMARTCAMERASOC-AP-MICROARCH-SPEC (sub-block and port clocks, Peer connections), SMARTCAMERASOC-AP-ARCHITECTURE-SPEC, SMARTCAMERASOC-PR-INTERFACES, SMARTCAMERASOC-PR-POWER-STATES

## 1. Clocks

| Clock | Source | Frequency (MHz) | Blocks | Req |
| --- | --- | --- | --- | --- |
| clk_ref | 24 MHz crystal oscillator in BLK-clkrst [S1] | 24 | BLK-clkrst | REQ-CLK-003 |
| clk_rtc | 32.768 kHz crystal in BLK-aon [S1] | 0.032768 | BLK-aon | REQ-CLK-003 |
| clk_cpu | PLL0 from clk_ref [S1] | 1000 | BLK-cpu, BLK-dbg | REQ-CLK-001 |
| clk_npu | PLL1 from clk_ref, DP-02; re-locked at 250 MHz for the DVFS point while the interconnect stays at 500 MHz [S2][S3] | 500 | BLK-npu-array, BLK-npu-ppu, BLK-npu-vector, BLK-npu-buffer, BLK-npu-ctrl | REQ-CLK-002 |
| clk_noc | PLL2 from clk_ref [S2] | 500 | BLK-noc, BLK-ddr, BLK-npu-ctrl, BLK-isp, BLK-venc, BLK-cpu, BLK-periph, BLK-sec | REQ-MEM-003 |
| clk_ddr | PLL3 from clk_ref, DDR3L-1866 clock; BLK-ddr passes it to the IO ring of BLK-ddr-io [S1] | 933 | BLK-ddr, BLK-ddr-io | REQ-MEM-002 |
| clk_isp | PLL4 (600 MHz) divided by 4 [A1] | 150 | BLK-isp, BLK-csi-rx | REQ-PERF-006 |
| clk_venc | PLL4 (600 MHz) divided by 3 [A1] | 200 | BLK-venc | REQ-PERF-008 |
| clk_csi | D-PHY byte clock, 1.5 Gbit/s per lane divided by 8 [S1] | 187.5 | BLK-csi-rx | REQ-IF-001 |
| clk_apb | PLL2 divided by 5 [A1] | 100 | BLK-noc, BLK-periph, BLK-sec, BLK-aon, BLK-dbg, BLK-clkrst, BLK-isp, BLK-venc, BLK-csi-rx, BLK-ddr | — |
| clk_rmii | 50 MHz RMII reference from the external PHY [S1] | 50 | BLK-periph | REQ-IF-002 |
| clk_usb | 60 MHz UTMI clock from the USB 2.0 PHY [A1] | 60 | BLK-periph | REQ-IF-004 |
| clk_tck | JTAG TCK pin, up to 10 MHz [S1] | 10 | BLK-dbg | REQ-DBG-001 |
| clk_pilot | Tiny Tapeout tile clock pin, fanned out by BLK-pilot-io (pilot top only) [S1] | 50 | BLK-npu-array, BLK-npu-ppu, BLK-npu-buffer, BLK-npu-ctrl, BLK-pilot-io | REQ-CLK-501 |
| clk_spi | Pilot SPI SCK on ui_in[0], up to 10 MHz (pilot top only) [S1] | 10 | BLK-pilot-io | REQ-IF-501 |

The 28 bits of `BLK-clkrst.clk_out` carry each block's `clk_in` clocks (SMARTCAMERASOC-AP-MICROARCH-SPEC); `clk_rtc`, `clk_csi`, `clk_rmii`, `clk_usb`, `clk_tck`, `clk_pilot` and `clk_spi` come from crystals, PHYs or pins.

## 2. Resets

| Reset | Kind | Source | Clock | Blocks |
| --- | --- | --- | --- | --- |
| por_n | por | Always-on power-on-reset cell in BLK-aon, held until the PMIC power-good | — | BLK-aon, BLK-clkrst |
| rst_rtc_n | async-assert-sync-deassert | por_n | clk_rtc | BLK-aon |
| rst_ref_n | async-assert-sync-deassert | por_n, or the PD_SOC power-up request of BLK-aon (`soc_rst_req`) | clk_ref | BLK-clkrst |
| rst_cpu_n | async-assert-sync-deassert | rst_ref_n after PLL0 lock, or a watchdog | clk_cpu | BLK-cpu, BLK-dbg |
| rst_npu_n | async-assert-sync-deassert | rst_ref_n after PLL1 lock, or the PD_NPU power-up sequence | clk_npu | BLK-npu-array, BLK-npu-ppu, BLK-npu-vector, BLK-npu-buffer, BLK-npu-ctrl |
| rst_noc_n | async-assert-sync-deassert | rst_ref_n after PLL2 lock | clk_noc | BLK-noc, BLK-ddr, BLK-npu-ctrl, BLK-isp, BLK-venc, BLK-cpu, BLK-periph, BLK-sec |
| rst_ddr_n | async-assert-sync-deassert | rst_ref_n after PLL3 lock | clk_ddr | BLK-ddr |
| rst_media_n | async-assert-sync-deassert | rst_ref_n after PLL4 lock, or the PD_MEDIA power-up sequence | clk_isp | BLK-isp, BLK-csi-rx |
| rst_venc_n | async-assert-sync-deassert | rst_media_n | clk_venc | BLK-venc |
| rst_csi_n | async-assert-sync-deassert | rst_media_n | clk_csi | BLK-csi-rx |
| rst_apb_n | async-assert-sync-deassert | rst_noc_n | clk_apb | BLK-noc, BLK-periph, BLK-sec, BLK-aon, BLK-clkrst, BLK-dbg, BLK-isp, BLK-venc, BLK-csi-rx, BLK-ddr |
| rst_rmii_n | async-assert-sync-deassert | rst_apb_n | clk_rmii | BLK-periph |
| rst_usb_n | async-assert-sync-deassert | rst_apb_n | clk_usb | BLK-periph |
| trst_n | async | JTAG TRST_n pin | clk_tck | BLK-dbg |
| rst_pilot_n | async-assert-sync-deassert | Tiny Tapeout rst_n pin, synchronised in BLK-pilot-io (pilot top only) | clk_pilot | BLK-npu-array, BLK-npu-ppu, BLK-npu-buffer, BLK-npu-ctrl, BLK-pilot-io |
| rst_spi_n | async | Pilot SPI CS_n high (pilot top only) | clk_spi | BLK-pilot-io |

Release order: por_n, then rst_rtc_n and rst_ref_n; each PLL's reset releases after its lock; rst_noc_n before rst_apb_n, rst_cpu_n last, so the CPU's first fetch finds the boot ROM and the interconnect out of reset. The 31 bits of `BLK-clkrst.rst_out` carry each block's `rst_in` resets (SMARTCAMERASOC-AP-MICROARCH-SPEC).

## 3. Clock-domain crossings

| From clock | To clock | Signal | Synchronizer | Block |
| --- | --- | --- | --- | --- |
| clk_npu | clk_noc | DMA write data, read and write requests | async-fifo | BLK-npu-ctrl |
| clk_noc | clk_npu | AXI read data and responses | async-fifo | BLK-npu-ctrl |
| clk_noc | clk_npu | Register writes and the job doorbell | handshake | BLK-npu-ctrl |
| clk_npu | clk_noc | Register read data and job status | handshake | BLK-npu-ctrl |
| clk_npu | clk_noc | Job-completion interrupt | pulse | BLK-npu-ctrl |
| clk_spi | clk_pilot | Pilot command and data bytes | handshake | BLK-pilot-io |
| clk_pilot | clk_spi | Pilot read-back bytes | handshake | BLK-pilot-io |
| clk_isp | clk_noc | ISP main, sub-stream, NPU-input and statistics writes | async-fifo | BLK-isp |
| clk_noc | clk_isp | Noise-reduction reference read data | async-fifo | BLK-isp |
| clk_apb | clk_isp | ISP register writes | handshake | BLK-isp |
| clk_isp | clk_apb | ISP register read data | handshake | BLK-isp |
| clk_venc | clk_noc | Encoder reconstruction and bitstream writes, read requests | async-fifo | BLK-venc |
| clk_noc | clk_venc | Encoder source and reference read data | async-fifo | BLK-venc |
| clk_apb | clk_venc | Encoder register writes | handshake | BLK-venc |
| clk_venc | clk_apb | Encoder register read data | handshake | BLK-venc |
| clk_csi | clk_isp | Pixel stream | async-fifo | BLK-csi-rx |
| clk_apb | clk_csi | CSI-2 register writes | handshake | BLK-csi-rx |
| clk_csi | clk_apb | CSI-2 register read data and error counters | handshake | BLK-csi-rx |
| clk_cpu | clk_noc | CPU instruction and data requests and write data | async-fifo | BLK-cpu |
| clk_noc | clk_cpu | CPU read data and responses | async-fifo | BLK-cpu |
| clk_noc | clk_ddr | DRAM commands and write data | async-fifo | BLK-ddr |
| clk_ddr | clk_noc | DRAM read data | async-fifo | BLK-ddr |
| clk_apb | clk_ddr | DDR controller register writes, self-refresh request | handshake | BLK-ddr |
| clk_ddr | clk_apb | DDR controller register read data, self-refresh acknowledge | handshake | BLK-ddr |
| clk_noc | clk_apb | AXI4-Lite to APB register requests | handshake | BLK-noc |
| clk_apb | clk_noc | APB read data and responses | handshake | BLK-noc |
| clk_rmii | clk_noc | Ethernet receive frames | async-fifo | BLK-periph |
| clk_noc | clk_rmii | Ethernet transmit frames | async-fifo | BLK-periph |
| clk_usb | clk_noc | USB receive packet data | async-fifo | BLK-periph |
| clk_noc | clk_usb | USB transmit packet data | async-fifo | BLK-periph |
| clk_apb | clk_noc | SD and quad SPI DMA write data | async-fifo | BLK-periph |
| clk_noc | clk_apb | SD and quad SPI DMA read data | async-fifo | BLK-periph |
| clk_apb | clk_rmii | Ethernet MAC register writes | handshake | BLK-periph |
| clk_apb | clk_usb | USB controller register writes | handshake | BLK-periph |
| clk_apb | clk_noc | Security register writes, OTP keys and TRNG seed into the crypto engines | handshake | BLK-sec |
| clk_noc | clk_apb | Crypto engine status and done | handshake | BLK-sec |
| clk_apb | clk_rtc | Always-on register writes (wake enables, alarm, power-state request) | handshake | BLK-aon |
| clk_rtc | clk_apb | RTC count | gray | BLK-aon |
| clk_rtc | clk_apb | Wake-status and power-sequencer status bits | 2-flop | BLK-aon |
| clk_apb | clk_ref | PLL and clock-gate configuration | handshake | BLK-clkrst |
| clk_ref | clk_apb | PLL lock status | 2-flop | BLK-clkrst |
| clk_rtc | clk_ref | PD_SOC reset request from the power sequencer | 2-flop | BLK-clkrst |
| clk_tck | clk_cpu | Debug-module requests | handshake | BLK-dbg |
| clk_cpu | clk_tck | Debug-module responses | handshake | BLK-dbg |
| clk_apb | clk_tck | Debug-lock level | 2-flop | BLK-dbg |

`clk_pilot` and `clk_spi` exist only in the pilot top and never meet the production clocks; inside the pilot, `BLK-pilot-io` is the only block on `clk_spi`, so the SPI clock crosses nowhere else.

## 4. Rules

- Every reset is asserted asynchronously and released through a two-flop synchroniser in its own clock (`async-assert-sync-deassert`), except `trst_n` and `rst_spi_n`, which act on logic clocked only by their pin clocks.
- Multi-bit values cross through asynchronous FIFOs with gray-coded pointers, a handshake with the data held stable, or a gray-coded counter; never through parallel two-flop synchronisers.
- Ports marked `async` in SMARTCAMERASOC-AP-MICROARCH-SPEC are synchronised by their receiver: each interrupt is a level that `BLK-cpu.intc` takes through two flops in `clk_cpu`; `BLK-aon.pd_ack`, the wake pins and `pmic_pgood` through two flops in `clk_rtc`; the pilot's start and debug-select pins through two flops in `clk_pilot` (`BLK-pilot-io.pin_sync`); clock and reset outputs of `BLK-clkrst` are released by the reset rules above.
- Every row above becomes a formal property in SMARTCAMERASOC-AP-VERIFICATION-PLAN (FIFO ordering and no loss, handshake data stability, single-bit pulse capture), and the whole design gets a structural CDC check (VP-042).
- Clock gates are integrated clock-gating cells only; no clock is built from logic. The NPU's DVFS change gates `clk_npu`, re-locks PLL1 and ungates it; the asynchronous FIFOs of `BLK-npu-ctrl` keep the interconnect side running.

## Sources

- [S1] Project files `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS) and `interfaces.md` (SMARTCAMERASOC-PR-INTERFACES): 24 MHz and 32.768 kHz crystals, 1.0 GHz application core, DDR3L-1866, 1.5 Gbit/s per CSI-2 lane, 50 MHz RMII reference, 10 MHz JTAG TCK, 50 MHz pilot clock, 10 MHz pilot SPI.
- [S2] Project file `docs/architecture-and-plan/architecture/architecture-spec.md` (SMARTCAMERASOC-AP-ARCHITECTURE-SPEC): NPU at 500 MHz (DP-02) on its own PLL behind an asynchronous FIFO, interconnect at 500 MHz, ISP at 150 MHz, encoder at 200 MHz.
- [S3] Project file `docs/product-research/requirements/power-states.md` (SMARTCAMERASOC-PR-POWER-STATES): NPU DVFS points of 500 and 250 MHz.

## Assumptions

- [A1] PLL plan by the rtl-designer: a 600 MHz media PLL divided by 4 and 3 gives the 150 MHz ISP and 200 MHz encoder clocks of the architecture; the 100 MHz register clock is the 500 MHz interconnect PLL divided by 5; the USB 2.0 UTMI PHY supplies its own 60 MHz clock.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First draft: 15 clocks, 16 resets and 26 crossings |
| 0.2 | 2026-12-17 | rtl-designer | Review round 2: clk_npu at 500 MHz (DP-02) with the 250 MHz DVFS re-lock; BLK-sec on clk_noc; BLK-ddr-io on clk_ddr; BLK-pilot-io owns clk_spi and the pilot clock and reset fan-out; read-back directions of every register handshake and AXI read path; debug-module responses, PLL lock status and the power sequencer's reset request; rule for asynchronous ports; 45 crossings |
