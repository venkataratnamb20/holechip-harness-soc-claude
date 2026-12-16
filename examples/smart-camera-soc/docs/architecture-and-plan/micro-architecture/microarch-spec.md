# Micro-architecture specification: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-MICROARCH-SPEC | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Architecture:** SMARTCAMERASOC-AP-ARCHITECTURE-SPEC (16 blocks, CAND-02 at DP-03), SMARTCAMERASOC-AP-ISA, SMARTCAMERASOC-AP-NUMERICS
**Names:** clocks from SMARTCAMERASOC-AP-CLOCK-RESET, power domains from SMARTCAMERASOC-AP-POWER-INTENT

## 1. Scope

Sub-blocks and ports of every `BLK-` block of the frozen architecture, the production die and the TTIHP27a pilot slice. Sub-blocks whose name starts with `pilot_` exist only in the pilot top, which instantiates the NPU modules on the Tiny Tapeout clock and reset under one always-on 1.2 V supply [S1]; their Power-domain column names the production domain of the module they belong to (SMARTCAMERASOC-AP-POWER-INTENT, section 1).

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-npu-array | pe_grid | 32 x 32 INT8 processing elements, weight- or output-stationary per layer, INT32 accumulators [S2] | clk_npu | PD_NPU | REQ-PERF-005, REQ-NUM-001 |
| BLK-npu-array | skew_regs | Input and output skew registers that form the systolic wavefront | clk_npu | PD_NPU | REQ-PERF-001 |
| BLK-npu-array | pilot_pe_row | Pilot: 16 output-stationary PEs with INT24 accumulators [S1] | clk_pilot | PD_NPU | REQ-PERF-501, REQ-NUM-501 |
| BLK-npu-ppu | requant | 32 lanes of per-channel multiply, shift, round half away and saturate [S3] | clk_npu | PD_NPU | REQ-NUM-001 |
| BLK-npu-ppu | act_lut | 32 lanes of 256-entry tables: ReLU, SiLU, hardswish, sigmoid [S3] | clk_npu | PD_NPU | REQ-SW-002 |
| BLK-npu-ppu | maxpool | Window maximum up to 5 x 5, stride 1 or 2 [S3] | clk_npu | PD_NPU | REQ-SW-002 |
| BLK-npu-ppu | i16_combine | 40-bit two-pass INT16 combine, high times 256 plus low [S3] | clk_npu | PD_NPU | REQ-NUM-002 |
| BLK-npu-ppu | pilot_requant | Pilot: per-channel requantisation and ReLU of 16 channels [S1] | clk_pilot | PD_NPU | REQ-NUM-501 |
| BLK-npu-vector | vlane | 512-bit SIMD datapath with 64 INT8 MACs [S2] | clk_npu | PD_NPU | REQ-PERF-002 |
| BLK-npu-vector | vseq | Microcoded kernel sequencer for DWCONV, SOFTMAX, ELTWISE and VKERN | clk_npu | PD_NPU | REQ-SW-002 |
| BLK-npu-vector | vlm | 32 KiB local memory with two 32-byte ports [S2] | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-npu-buffer | spad_banks | 416 KiB scratchpad in eight 16-byte-wide banks [S2] | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-npu-buffer | acc_store | 64 KiB INT32 accumulator store [S2] | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-npu-buffer | arbiter | Bank arbiter for the array, the post-processing unit, the vector unit and the DMA | clk_npu | PD_NPU | REQ-PERF-001 |
| BLK-npu-buffer | pilot_sram | Pilot: one IHP 1024 x 16 single-port SRAM macro [S1] | clk_pilot | PD_NPU | REQ-MEM-501 |
| BLK-npu-ctrl | cmd_proc | Descriptor fetch, version check, load, compute and store queues with SYNC tokens | clk_npu | PD_NPU | REQ-SW-001 |
| BLK-npu-ctrl | dma | Load and store engines with weight decompression | clk_npu | PD_NPU | REQ-MEM-003 |
| BLK-npu-ctrl | axi_bridge | Asynchronous FIFOs to the 128-bit AXI4 manager on the interconnect clock [S4] | clk_noc | PD_NPU | REQ-MEM-003 |
| BLK-npu-ctrl | csr | AXI4-Lite register file of the NPU (SMARTCAMERASOC-AP-REGISTER-MAP) | clk_noc | PD_NPU | REQ-PERF-014 |
| BLK-npu-ctrl | pilot_spi | Pilot: SPI mode 0 slave shift register and command decoder | clk_spi | PD_NPU | REQ-IF-501 |
| BLK-npu-ctrl | pilot_seq | Pilot: WL-14 layer sequencer, busy, done and error pins, accumulator read-out mux, scan test-mode control | clk_pilot | PD_NPU | REQ-PERF-501, REQ-DBG-501 |
| BLK-isp | frontend | Black level, two-exposure HDR merge and demosaic at 2 pixels per clock [S2] | clk_isp | PD_MEDIA | REQ-PERF-006 |
| BLK-isp | tnr | 3D noise reduction with a DRAM reference frame | clk_isp | PD_MEDIA | REQ-PERF-006 |
| BLK-isp | backend | Tone mapping, colour correction, scaler for the sub-stream and the 640 x 640 NPU input [S2] | clk_isp | PD_MEDIA | REQ-PERF-006, REQ-PERF-012 |
| BLK-isp | axi_if | AXI4 manager with asynchronous FIFOs to the interconnect clock | clk_noc | PD_MEDIA | REQ-PERF-012 |
| BLK-venc | codec_core | H.265 Main and H.264 High coding pipeline at 1 pixel per clock [S2] | clk_venc | PD_MEDIA | REQ-PERF-008, REQ-PERF-009 |
| BLK-venc | jpeg_core | Baseline JPEG encoder for snapshots | clk_venc | PD_MEDIA | REQ-PERF-010 |
| BLK-venc | rc_stats | Rate-control statistics for CBR and VBR | clk_venc | PD_MEDIA | REQ-PERF-011 |
| BLK-venc | axi_if | AXI4 manager with asynchronous FIFOs to the interconnect clock | clk_noc | PD_MEDIA | REQ-PERF-012 |
| BLK-csi-rx | dphy_rx | 4-lane D-PHY v1.2 receiver macro and lane aligner [S5] | clk_csi | PD_MEDIA | REQ-IF-001 |
| BLK-csi-rx | csi2_ctrl | CSI-2 packet decoder with virtual channels for line-interleaved HDR | clk_csi | PD_MEDIA | REQ-IF-001, REQ-PERF-007 |
| BLK-csi-rx | pixel_fifo | Asynchronous pixel FIFO into the ISP clock | clk_isp | PD_MEDIA | REQ-PERF-007 |
| BLK-cpu | core | RV64GC pipeline with MMU [S5] | clk_cpu | PD_SOC | REQ-PERF-015 |
| BLK-cpu | caches | 32 KiB instruction and 32 KiB data L1, 128 KiB L2 [S2] | clk_cpu | PD_SOC | REQ-PERF-015 |
| BLK-cpu | axi_if | Asynchronous bridge to the 64-bit AXI4 manager port | clk_noc | PD_SOC | REQ-PERF-015 |
| BLK-ddr | axi_port | AXI4 subordinate port and command queue | clk_noc | PD_SOC | REQ-MEM-003 |
| BLK-ddr | ctrl | DDR3L-1866 scheduler, refresh, self-refresh and power-down [S5] | clk_ddr | PD_SOC | REQ-MEM-002, REQ-PWR-003 |
| BLK-ddr | phy | DDR3L x16 PHY | clk_ddr | PD_SOC | REQ-MEM-001 |
| BLK-noc | xbar | AXI4 crossbar with QoS classes for the ISP and encoder | clk_noc | PD_SOC | REQ-PERF-012 |
| BLK-noc | apb_bridge | AXI4-Lite to APB bridge for the register buses | clk_apb | PD_SOC | REQ-MEM-003 |
| BLK-periph | eth_mac | 10/100 Ethernet MAC with RMII [S5] | clk_rmii | PD_SOC | REQ-IF-002 |
| BLK-periph | usb_otg | USB 2.0 dual-role controller with UTMI PHY | clk_usb | PD_SOC | REQ-IF-004 |
| BLK-periph | sd_hosts | SDIO 3.0 host for Wi-Fi and SD host for recording | clk_apb | PD_SOC | REQ-IF-003, REQ-IF-005 |
| BLK-periph | qspi | Quad SPI boot-flash controller | clk_apb | PD_SOC | REQ-IF-006 |
| BLK-periph | audio | I2S port and 2-channel PDM microphone input [S5] | clk_apb | PD_SOC | REQ-IF-007 |
| BLK-periph | lowspeed | 3 I2C, 3 UART, 2 SPI, 8 PWM, 40 GPIO [S5] | clk_apb | PD_SOC | REQ-IF-008 |
| BLK-periph | dma_axi | Shared DMA AXI4 manager for Ethernet, USB and SD | clk_noc | PD_SOC | REQ-IF-002 |
| BLK-sec | bootrom | Boot ROM with ECDSA P-256 and SHA-256 verification engines [S5] | clk_apb | PD_SOC | REQ-SEC-001 |
| BLK-sec | crypto | AES-128 and AES-256, SHA-256 [S5] | clk_apb | PD_SOC | REQ-SEC-002 |
| BLK-sec | trng | True random number generator with health tests | clk_apb | PD_SOC | REQ-SEC-003 |
| BLK-sec | otp_ctrl | 8 kbit OTP, anti-rollback counter and debug-lock fuse [S5] | clk_apb | PD_SOC | REQ-SEC-004, REQ-SEC-005, REQ-SEC-006 |
| BLK-aon | rtc | Real-time clock and alarm on the 32.768 kHz crystal [S5] | clk_rtc | PD_AON | REQ-CLK-003 |
| BLK-aon | wake_ctrl | Wake sources, PMIC enables and the power-state sequencer | clk_rtc | PD_AON | REQ-PWR-003, REQ-PERF-013 |
| BLK-aon | aon_sram | 32 KiB retained SRAM [S5] | clk_apb | PD_AON | REQ-MEM-005 |
| BLK-aon | aon_regs | APB register interface of the always-on domain | clk_apb | PD_AON | REQ-PWR-002 |
| BLK-clkrst | xo_pll | 24 MHz crystal oscillator and five PLLs [S5] | clk_ref | PD_SOC | REQ-CLK-003, REQ-CLK-001, REQ-CLK-002 |
| BLK-clkrst | gates_resets | Clock dividers, clock gates and reset synchronisers | clk_ref | PD_SOC | REQ-CLK-003 |
| BLK-dbg | tap | IEEE 1149.1 TAP with IDCODE, BYPASS and boundary scan | clk_tck | PD_SOC | REQ-DBG-001 |
| BLK-dbg | dm | RISC-V debug module | clk_cpu | PD_SOC | REQ-DBG-001 |
| BLK-dbg | lock_gate | Debug-lock gate driven by BLK-sec | clk_apb | PD_SOC | REQ-SEC-006 |

## 3. Ports

Ports are frozen at G4; a change afterwards needs an ECO the user approves.

| Block | Port | Direction | Width | Protocol | Clock | Description |
| --- | --- | --- | --- | --- | --- | --- |
| BLK-npu-array | act_in | in | 256 | valid/ready | clk_npu | 32 INT8 activations per cycle from BLK-npu-buffer |
| BLK-npu-array | wgt_in | in | 256 | valid/ready | clk_npu | 32 INT8 weights per cycle during preload |
| BLK-npu-array | psum_out | out | 1024 | valid/ready | clk_npu | 32 INT32 partial sums to BLK-npu-ppu |
| BLK-npu-array | pilot_x_in | in | 8 | valid/ready | clk_pilot | Pilot: one INT8 activation per cycle |
| BLK-npu-array | pilot_acc_out | out | 384 | valid/ready | clk_pilot | Pilot: 16 INT24 accumulators |
| BLK-npu-ppu | psum_in | in | 1024 | valid/ready | clk_npu | 32 INT32 partial sums from BLK-npu-array |
| BLK-npu-ppu | res_out | out | 256 | valid/ready | clk_npu | 32 INT8 results to BLK-npu-buffer |
| BLK-npu-ppu | cfg_in | in | 256 | valid/ready | clk_npu | POST and LUTLD descriptor fields from BLK-npu-ctrl |
| BLK-npu-ppu | pilot_acc_in | in | 384 | valid/ready | clk_pilot | Pilot: 16 INT24 accumulators |
| BLK-npu-ppu | pilot_res_out | out | 128 | valid/ready | clk_pilot | Pilot: 16 INT8 results |
| BLK-npu-vector | cmd_in | in | 256 | valid/ready | clk_npu | DWCONV, SOFTMAX, ELTWISE and VKERN descriptors |
| BLK-npu-vector | buf_rd | in | 512 | valid/ready | clk_npu | 64 bytes per cycle from BLK-npu-buffer |
| BLK-npu-vector | buf_wr | out | 512 | valid/ready | clk_npu | 64 bytes per cycle to BLK-npu-buffer |
| BLK-npu-buffer | rd_data | out | 1024 | valid/ready | clk_npu | Eight 16-byte bank reads per cycle |
| BLK-npu-buffer | wr_data | in | 1024 | valid/ready | clk_npu | Eight 16-byte bank writes per cycle |
| BLK-npu-buffer | pilot_mem | inout | 16 | wire | clk_pilot | Pilot: SRAM macro data port |
| BLK-npu-ctrl | m_axi | out | 128 | AXI4 | clk_noc | DMA and descriptor-fetch manager port to BLK-noc |
| BLK-npu-ctrl | s_axil | in | 32 | AXI4-Lite | clk_noc | Register port from BLK-noc |
| BLK-npu-ctrl | irq | out | 1 | wire | clk_noc | Job-completion interrupt to BLK-cpu |
| BLK-npu-ctrl | desc_out | out | 256 | valid/ready | clk_npu | Decoded descriptors to the array, PPU and vector unit |
| BLK-npu-ctrl | spi_sck | in | 1 | SPI mode 0 | async | Pilot: SPI clock on ui_in[0] |
| BLK-npu-ctrl | spi_cs_n | in | 1 | SPI mode 0 | async | Pilot: chip select on ui_in[1] |
| BLK-npu-ctrl | spi_mosi | in | 1 | SPI mode 0 | clk_spi | Pilot: commands and data on ui_in[2] |
| BLK-npu-ctrl | spi_miso | out | 1 | SPI mode 0 | clk_spi | Pilot: read-back on uo_out[0] |
| BLK-npu-ctrl | pilot_start | in | 1 | wire | async | Pilot: start pin ui_in[3], synchronised into clk_pilot |
| BLK-npu-ctrl | pilot_status | out | 3 | wire | clk_pilot | Pilot: busy, done and error on uo_out[1:3] |
| BLK-npu-ctrl | pilot_dbg_sel | in | 4 | wire | async | Pilot: accumulator-bank select on ui_in[4:7] |
| BLK-npu-ctrl | pilot_acc_mirror | out | 4 | wire | clk_pilot | Pilot: accumulator nibble on uo_out[4:7] |
| BLK-isp | pix_in | in | 24 | valid/ready | clk_isp | Two 12-bit RAW pixels per cycle from BLK-csi-rx |
| BLK-isp | m_axi | out | 128 | AXI4 | clk_noc | Frame and reference traffic to BLK-noc |
| BLK-isp | s_apb | in | 32 | APB | clk_apb | Register port |
| BLK-isp | irq | out | 1 | wire | clk_isp | Frame-done and 3A-statistics interrupt |
| BLK-venc | m_axi | out | 128 | AXI4 | clk_noc | Source, reference and bitstream traffic |
| BLK-venc | s_apb | in | 32 | APB | clk_apb | Register port |
| BLK-venc | irq | out | 1 | wire | clk_venc | Frame-encoded interrupt |
| BLK-csi-rx | dphy_data | in | 4 | MIPI D-PHY | async | Four differential data lanes |
| BLK-csi-rx | dphy_clk | in | 1 | MIPI D-PHY | async | Differential clock lane |
| BLK-csi-rx | pix_out | out | 24 | valid/ready | clk_isp | Two 12-bit pixels per cycle to BLK-isp |
| BLK-csi-rx | s_apb | in | 32 | APB | clk_apb | Register port |
| BLK-cpu | m_axi | out | 64 | AXI4 | clk_noc | Instruction and data port to BLK-noc |
| BLK-cpu | irq_in | in | 32 | wire | async | External interrupts, synchronised in the core |
| BLK-cpu | dbg_in | in | 32 | handshake | clk_cpu | Debug requests from BLK-dbg |
| BLK-ddr | s_axi | in | 128 | AXI4 | clk_noc | DRAM port from BLK-noc |
| BLK-ddr | dram | inout | 16 | DDR3L | clk_ddr | Data bus to the in-package DDR3L die [S5] |
| BLK-ddr | s_apb | in | 32 | APB | clk_apb | Register port |
| BLK-ddr | cke_hold | out | 1 | wire | async | Holds CKE low through IO retention in standby |
| BLK-noc | s_axi_mgrs | in | 128 | AXI4 | clk_noc | Manager ports of the NPU, ISP, encoder, CPU and peripheral DMA |
| BLK-noc | m_axi_ddr | out | 128 | AXI4 | clk_noc | DRAM subordinate port |
| BLK-noc | m_apb | out | 32 | APB | clk_apb | Register bus to every block |
| BLK-periph | rmii | inout | 4 | RMII | clk_rmii | TXD and RXD pairs to the external Ethernet PHY |
| BLK-periph | usb | inout | 2 | USB 2.0 | async | D+ and D- |
| BLK-periph | sdio | inout | 6 | SD 3.0 | clk_apb | Wi-Fi module SDIO clock, command and 4 data bits |
| BLK-periph | sdcard | inout | 6 | SD 3.0 | clk_apb | SD card clock, command and 4 data bits |
| BLK-periph | qspi | inout | 6 | quad SPI | clk_apb | Boot flash clock, chip select and 4 data bits |
| BLK-periph | gpio | inout | 40 | wire | async | General-purpose pins [S5] |
| BLK-periph | m_axi | out | 64 | AXI4 | clk_noc | Peripheral DMA port |
| BLK-periph | s_apb | in | 32 | APB | clk_apb | Register port |
| BLK-sec | s_apb | in | 32 | APB | clk_apb | Register port |
| BLK-sec | dbg_lock | out | 1 | wire | clk_apb | Debug-lock level to BLK-dbg |
| BLK-aon | wake_gpio | in | 6 | wire | async | Always-on wake inputs (PIR, button, Wi-Fi host-wake) [S5] |
| BLK-aon | pmic_en | out | 4 | wire | clk_rtc | PMIC rail-group enables (core, DRAM, always-on, IO) |
| BLK-aon | pmic_pgood | in | 1 | wire | async | PMIC power-good |
| BLK-aon | pd_ctrl | out | 9 | wire | clk_rtc | Isolation, save and restore controls of PD_SOC, PD_MEDIA and PD_NPU |
| BLK-aon | s_apb | in | 32 | APB | clk_apb | Register port |
| BLK-clkrst | xtal24m | in | 1 | wire | async | 24 MHz crystal input |
| BLK-clkrst | clocks | out | 13 | wire | clk_ref | Generated clocks and their gates |
| BLK-clkrst | s_apb | in | 32 | APB | clk_apb | Register port |
| BLK-dbg | tck | in | 1 | JTAG | async | Test clock |
| BLK-dbg | tms | in | 1 | JTAG | clk_tck | Test mode select |
| BLK-dbg | tdi | in | 1 | JTAG | clk_tck | Test data in |
| BLK-dbg | tdo | out | 1 | JTAG | clk_tck | Test data out |
| BLK-dbg | trst_n | in | 1 | JTAG | async | Test reset |
| BLK-dbg | dmi | out | 32 | handshake | clk_cpu | Debug-module requests to BLK-cpu |
| BLK-dbg | lock_in | in | 1 | wire | clk_apb | Debug-lock level from BLK-sec |

## 4. Interfaces between blocks

- **valid/ready.** A transfer happens on a rising clock edge with both `valid` and `ready` high; `valid` never waits for `ready`, and data stays stable while `valid` is high and `ready` low. No combinational path from `ready` to `valid` across a block boundary.
- **AXI4 and AXI4-Lite.** Every manager port supports up to 16-beat bursts and 8 outstanding transactions per ID [S4][A1]; the interconnect's QoS gives the ISP and encoder the highest class.
- **APB.** One register bus on `clk_apb`; every block that is not on `clk_apb` synchronises register writes with a handshake (SMARTCAMERASOC-AP-CLOCK-RESET, CDC table).
- **NPU internals.** `BLK-npu-ctrl` issues one descriptor per `desc_out` transfer; the array, PPU and vector unit return completion tokens for `SYNC`. The buffer arbiter gives the array priority, then the PPU, the vector unit and the DMA.
- **Pilot.** SPI mode 0: MOSI sampled on the rising SCK edge, MISO changed on the falling edge, CS_n high resets the shift register; commands of SMARTCAMERASOC-AP-ISA (0x80 to 0x84) [S1].

## 5. Timing and area notes

- `clk_npu` at 600 MHz (DP-03): the PE is one multiply stage and one accumulate stage; the PPU's requantisation is three pipeline stages (multiply, shift-round, saturate-and-table) [A2].
- The pilot runs at 50 MHz on IHP SG13G2 with one PE stage, comfortably inside a 20 ns period [S1][A2].
- Areas are in SMARTCAMERASOC-AP-BLOCK-BUDGET, not here.

## Sources

- [S1] Project files `docs/product-research/concept/workload-catalogue.md` (WL-14) and `docs/product-research/requirements/interfaces.md` (pilot pin map: SPI on ui_in[0:2], start on ui_in[3], debug select on ui_in[4:7], MISO, busy, done, error and the accumulator mirror on uo_out; 1.2 V core; 50 MHz tile clock).
- [S2] Project file `docs/architecture-and-plan/architecture/architecture-spec.md` (SMARTCAMERASOC-AP-ARCHITECTURE-SPEC): 32 x 32 array, 512 KiB buffer split 416, 64 and 32 KiB, vector unit with 64 MACs, ISP at 2 pixels per clock, encoder at 1 pixel per clock, CPU caches.
- [S3] Project file `docs/architecture-and-plan/architecture/numerics.md` (SMARTCAMERASOC-AP-NUMERICS): requantisation, activation tables, max pooling, INT16 combine.
- [S4] Project file `docs/product-research/requirements/interfaces.md` (SMARTCAMERASOC-PR-INTERFACES): NPU DMA port AXI4 128-bit, 32-bit address, 8-bit ID, bursts up to 16 beats.
- [S5] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS) and `interfaces.md`: CSI-2 4 lanes, DDR3L x16, RV64GC, RMII, USB 2.0, SDIO and SD, quad SPI, I2S and 2 PDM channels, 3 I2C, 3 UART, 2 SPI, 8 PWM, 40 GPIO with 6 always-on, 32 KiB always-on SRAM, 8 kbit OTP, 24 MHz and 32.768 kHz crystals.

## Assumptions

- [A1] Up to 8 outstanding transactions per AXI ID, rtl-designer choice; enough to cover a DRAM round trip of about 100 ns at 500 MHz with 16-beat bursts.
- [A2] Pipeline depths are rtl-designer estimates for 22 nm at 600 MHz and IHP SG13G2 at 50 MHz; S6 synthesis confirms them.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First draft from the G3 architecture: 60 sub-blocks and 74 ports on 16 blocks |
