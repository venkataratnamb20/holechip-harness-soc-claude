# Micro-architecture specification: SCS-1

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SMARTCAMERASOC-AP-MICROARCH-SPEC | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Architecture:** SMARTCAMERASOC-AP-ARCHITECTURE-SPEC (18 blocks, CAND-02 at DP-02, 500 MHz NPU clock), SMARTCAMERASOC-AP-ISA, SMARTCAMERASOC-AP-NUMERICS, ADR-0009, ADR-0010
**Names:** clocks from SMARTCAMERASOC-AP-CLOCK-RESET, power domains from SMARTCAMERASOC-AP-POWER-INTENT

## 1. Scope

Sub-blocks and ports of every `BLK-` block of the architecture, for the production die and the TTIHP27a pilot slice. Sub-blocks whose name starts with `pilot_`, and every sub-block of the pilot-only `BLK-pilot-io`, exist only in the pilot top, which instantiates the NPU modules on the Tiny Tapeout clock and reset under one always-on 1.2 V supply [S1]; their Power-domain column names the pilot die's domain `PD_PILOT` (SMARTCAMERASOC-AP-POWER-INTENT, section 4).

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-npu-array | pe_grid | 32 x 32 weight-stationary PEs: an INT8 weight times a 9-bit activation (INT8 or UINT8 operand mode), a double-buffered weight register, a 22-bit partial sum passed down each 32-row column; about 650 GE per PE [S2][A3] | clk_npu | PD_NPU | REQ-PERF-005, REQ-NUM-001 |
| BLK-npu-array | skew_regs | Input skew and output deskew registers that form the systolic wavefront | clk_npu | PD_NPU | REQ-PERF-001 |
| BLK-npu-array | acc_lanes | 32 INT32 accumulator lanes at the foot of the columns: add each column's 22-bit sum to the stored partial sum when a reduction is longer than 32 rows, bypassed otherwise [S2] | clk_npu | PD_NPU | REQ-NUM-001, REQ-NUM-002 |
| BLK-npu-array | pilot_pe_row | Pilot: 16 output-stationary PEs with INT24 accumulators, one output pixel's 16 channels at a time [S1] | clk_pilot | PD_PILOT | REQ-PERF-501, REQ-NUM-501 |
| BLK-npu-ppu | requant | 16 lanes of per-channel multiply, shift, round half away and saturate; a 32-wide array output takes two cycles [S3] | clk_npu | PD_NPU | REQ-NUM-001 |
| BLK-npu-ppu | act_lut | 16 lanes of 256-entry tables: ReLU, SiLU, hardswish, sigmoid [S3] | clk_npu | PD_NPU | REQ-SW-002 |
| BLK-npu-ppu | maxpool | Window maximum up to 5 x 5, stride 1 or 2 [S3] | clk_npu | PD_NPU | REQ-SW-002 |
| BLK-npu-ppu | pass_combine | 40-bit combine of two-pass products: INT16 activations and the UINT16 attention-value product, high times 256 plus low [S3] | clk_npu | PD_NPU | REQ-NUM-002 |
| BLK-npu-ppu | pilot_requant | Pilot: per-channel requantisation and ReLU of 16 channels [S1] | clk_pilot | PD_PILOT | REQ-NUM-501 |
| BLK-npu-vector | vlane | 256-bit SIMD datapath with 32 INT8 MACs and 32-bit lane accumulators [S2] | clk_npu | PD_NPU | REQ-PERF-002 |
| BLK-npu-vector | vseq | Microcoded kernel sequencer for DWCONV, SOFTMAX, ELTWISE, POOL and VKERN, with the microcode version the job header is checked against | clk_npu | PD_NPU | REQ-SW-001, REQ-SW-002 |
| BLK-npu-vector | vlm | 32 KiB local memory with two 32-byte ports [S2] | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-npu-buffer | spad_banks | 416 KiB scratchpad in eight 32-byte-wide single-port banks [S2] | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-npu-buffer | acc_store | 64 KiB accumulator store in eight two-port 32-byte banks, one read and one write per cycle [S2] | clk_npu | PD_NPU | REQ-MEM-004, REQ-NUM-001 |
| BLK-npu-buffer | arbiter | Bank arbiter: the array first, then the post-processing unit, the vector unit and the DMA | clk_npu | PD_NPU | REQ-PERF-001 |
| BLK-npu-buffer | pilot_sram | Pilot: one IHP 1024 x 16 single-port SRAM macro: 1,152 weight bytes, a three-row line buffer of 384 bytes, one 256-byte output row and 80 bytes of factors, 1,872 of 2,048 bytes [S1][A4] | clk_pilot | PD_PILOT | REQ-MEM-501 |
| BLK-npu-ctrl | cmd_proc | Descriptor fetch, HDR version check against VERSION, load, compute and store queues with SYNC tokens | clk_npu | PD_NPU | REQ-SW-001 |
| BLK-npu-ctrl | dma | Plain-copy load and store engines with 2-D strides, 16 bytes per cycle; no weight decompression (ADR-0010) | clk_npu | PD_NPU | REQ-MEM-003 |
| BLK-npu-ctrl | axi_bridge | Asynchronous FIFOs to the 128-bit AXI4 manager on the interconnect clock [S4] | clk_noc | PD_NPU | REQ-MEM-003 |
| BLK-npu-ctrl | csr | AXI4-Lite register file of the NPU (SMARTCAMERASOC-AP-REGISTER-MAP) | clk_noc | PD_NPU | REQ-PERF-014 |
| BLK-npu-ctrl | pilot_seq | Pilot: command sequencer of the five SPI commands, WL-14 row loop, SRAM address generation, busy, done and error, accumulator read-out mux | clk_pilot | PD_PILOT | REQ-PERF-501, REQ-DBG-501 |
| BLK-pilot-io | spi_slave | Pilot: SPI mode 0 shift register, frame decoder and MISO driver on the SPI clock | clk_spi | PD_PILOT | REQ-IF-501 |
| BLK-pilot-io | byte_cdc | Pilot: request-acknowledge handshake that moves command bytes into clk_pilot and read-back bytes into clk_spi | clk_pilot | PD_PILOT | REQ-IF-501 |
| BLK-pilot-io | pin_sync | Pilot: two-flop synchronisers of the start and debug-select pins; status and accumulator-nibble output registers | clk_pilot | PD_PILOT | REQ-DBG-501 |
| BLK-pilot-io | rst_scan | Pilot: tile reset synchroniser, clock and reset fan-out to the four NPU blocks, scan-mode entry latch (ADR-0008) | clk_pilot | PD_PILOT | REQ-IF-501 |
| BLK-isp | frontend | Black level, two-exposure HDR merge and demosaic at 2 pixels per clock [S2] | clk_isp | PD_MEDIA | REQ-PERF-006 |
| BLK-isp | tnr | 3D noise reduction in the YUV domain against the previous output frame read from DRAM (ADR-0009) | clk_isp | PD_MEDIA | REQ-PERF-006 |
| BLK-isp | backend | Tone mapping and colour correction | clk_isp | PD_MEDIA | REQ-PERF-006 |
| BLK-isp | scaler | Three outputs from one pass: the main frame, the 640 x 360 sub-stream and the 640 x 640 RGB NPU input (ADR-0009) [S2] | clk_isp | PD_MEDIA | REQ-PERF-006, REQ-PERF-012 |
| BLK-isp | stats | Auto-exposure, white-balance and focus statistics written to DRAM once per frame | clk_isp | PD_MEDIA | REQ-PERF-006 |
| BLK-isp | axi_if | AXI4 manager with asynchronous FIFOs to the interconnect clock | clk_noc | PD_MEDIA | REQ-PERF-012 |
| BLK-venc | codec_core | H.265 Main and H.264 High coding of the main stream and the sub-stream at 1 pixel per clock [S2] | clk_venc | PD_MEDIA | REQ-PERF-008, REQ-PERF-009 |
| BLK-venc | jpeg_core | Baseline JPEG encoder for snapshots | clk_venc | PD_MEDIA | REQ-PERF-010 |
| BLK-venc | rc_stats | Rate-control statistics for CBR and VBR | clk_venc | PD_MEDIA | REQ-PERF-011 |
| BLK-venc | axi_if | AXI4 manager with asynchronous FIFOs to the interconnect clock | clk_noc | PD_MEDIA | REQ-PERF-012 |
| BLK-csi-rx | dphy_rx | 4-lane D-PHY v1.2 receiver macro and lane aligner [S5] | clk_csi | PD_MEDIA | REQ-IF-001 |
| BLK-csi-rx | csi2_ctrl | CSI-2 packet decoder with virtual channels for line-interleaved HDR | clk_csi | PD_MEDIA | REQ-IF-001, REQ-PERF-007 |
| BLK-csi-rx | pixel_fifo | Asynchronous pixel FIFO into the ISP clock | clk_isp | PD_MEDIA | REQ-PERF-007 |
| BLK-cpu | core | RV64GC pipeline with MMU [S5] | clk_cpu | PD_SOC | REQ-PERF-015 |
| BLK-cpu | caches | 32 KiB instruction and 32 KiB data L1, 128 KiB L2 [S2] | clk_cpu | PD_SOC | REQ-PERF-015 |
| BLK-cpu | intc | Platform interrupt controller for 16 sources with two-flop synchronisers on every input | clk_cpu | PD_SOC | REQ-PERF-014 |
| BLK-cpu | axi_if | Asynchronous bridge to the 64-bit AXI4 manager port | clk_noc | PD_SOC | REQ-PERF-015 |
| BLK-ddr | axi_port | AXI4 subordinate port and command queue | clk_noc | PD_SOC | REQ-MEM-003 |
| BLK-ddr | ctrl | DDR3L-1866 scheduler, refresh, power-down, self-refresh entry before PD_SOC switches off and exit after it returns [S5] | clk_ddr | PD_SOC | REQ-MEM-002, REQ-PWR-003 |
| BLK-ddr | phy | Core-side DDR3L x16 PHY logic: delay lines, read and write levelling and training, ZQ calibration control | clk_ddr | PD_SOC | REQ-MEM-001, REQ-MEM-002 |
| BLK-ddr-io | io_cells | SSTL-135 drivers, receivers and on-die termination of the 48 DDR3L pins, with the IO-retention latches the UPF places on CKE and RESET_n [S5][A6] | clk_ddr | PD_DDRIO | REQ-MEM-001, REQ-PWR-003 |
| BLK-ddr-io | zq_pad | ZQ calibration resistor comparator | clk_ddr | PD_DDRIO | REQ-MEM-002 |
| BLK-noc | xbar | AXI4 crossbar: six manager ports, two AXI4 subordinate ports and the NPU's AXI4-Lite register port; QoS classes for the ISP and encoder | clk_noc | PD_SOC | REQ-PERF-012 |
| BLK-noc | width_conv | 64-to-128-bit width converters on the CPU, peripheral-DMA and security-DMA manager ports | clk_noc | PD_SOC | REQ-MEM-003 |
| BLK-noc | apb_bridge | AXI4-Lite to APB bridge for the register bus, one select per APB block | clk_apb | PD_SOC | REQ-MEM-003 |
| BLK-periph | eth_mac | 10/100 Ethernet MAC with RMII [S5] | clk_rmii | PD_SOC | REQ-IF-002 |
| BLK-periph | usb_otg | USB 2.0 dual-role controller with UTMI PHY | clk_usb | PD_SOC | REQ-IF-004 |
| BLK-periph | sd_hosts | SDIO 3.0 host for Wi-Fi and SD host for recording | clk_apb | PD_SOC | REQ-IF-003, REQ-IF-005 |
| BLK-periph | qspi | Quad SPI boot-flash controller | clk_apb | PD_SOC | REQ-IF-006 |
| BLK-periph | audio | I2S port and 2-channel PDM microphone input [S5] | clk_apb | PD_SOC | REQ-IF-007 |
| BLK-periph | lowspeed | 3 I2C, 3 UART, 2 SPI, 8 PWM and 34 GPIO; the other 6 of the 40 GPIO are the always-on wake pins of BLK-aon [S5] | clk_apb | PD_SOC | REQ-IF-008 |
| BLK-periph | dma_axi | Shared DMA AXI4 manager for Ethernet, USB and SD | clk_noc | PD_SOC | REQ-IF-002 |
| BLK-sec | bootrom | Boot ROM behind the AXI4 subordinate port; the application core runs its code at reset [S5] | clk_noc | PD_SOC | REQ-SEC-001 |
| BLK-sec | pke | ECDSA P-256 verification and SHA-256 engines for secure boot [S5] | clk_noc | PD_SOC | REQ-SEC-001 |
| BLK-sec | crypto | AES-128 and AES-256 and SHA-256 for streams and storage, keys taken from OTP or the key registers [S5] | clk_noc | PD_SOC | REQ-SEC-002 |
| BLK-sec | sec_dma | Security DMA manager that feeds the crypto engines from DRAM and writes results back | clk_noc | PD_SOC | REQ-SEC-002 |
| BLK-sec | trng | True random number generator with health tests | clk_apb | PD_SOC | REQ-SEC-003 |
| BLK-sec | otp_ctrl | 8 kbit OTP, anti-rollback counter, debug-lock fuse and the unlock-token comparator [S5] | clk_apb | PD_SOC | REQ-SEC-004, REQ-SEC-005, REQ-SEC-006 |
| BLK-aon | rtc | Real-time clock and alarm on the 32.768 kHz crystal [S5] | clk_rtc | PD_AON | REQ-CLK-003 |
| BLK-aon | wake_ctrl | Wake sources: 6 always-on GPIO, Wi-Fi host-wake and the RTC alarm [S5] | clk_rtc | PD_AON | REQ-PERF-013, REQ-PWR-004 |
| BLK-aon | pwr_seq | Hardware power-state sequencer: PMIC enables, power switches and their acknowledges, isolation, DDR IO retention, domain resets | clk_rtc | PD_AON | REQ-PWR-002, REQ-PWR-003, REQ-PWR-005 |
| BLK-aon | aon_sram | 32 KiB retained SRAM [S5] | clk_apb | PD_AON | REQ-MEM-005 |
| BLK-aon | aon_regs | APB register interface of the always-on domain | clk_apb | PD_AON | REQ-PWR-002 |
| BLK-clkrst | xo_pll | 24 MHz crystal oscillator and five PLLs (CPU, NPU, interconnect, DDR, media) [S5] | clk_ref | PD_SOC | REQ-CLK-003, REQ-CLK-001, REQ-CLK-002 |
| BLK-clkrst | gates_resets | Clock dividers, clock gates and reset synchronisers for 28 clocks and 31 resets | clk_ref | PD_SOC | REQ-CLK-003 |
| BLK-dbg | tap | IEEE 1149.1 TAP with IDCODE, BYPASS and boundary scan | clk_tck | PD_SOC | REQ-DBG-001 |
| BLK-dbg | dm | RISC-V debug module | clk_cpu | PD_SOC | REQ-DBG-001 |
| BLK-dbg | lock_gate | Debug-lock gate driven by BLK-sec | clk_apb | PD_SOC | REQ-SEC-006 |

## 3. Ports

Ports are frozen at G4; a change afterwards needs an ECO the user approves. The Peer column names each port's counterparts, or `external` for a pin or a connection to the top level's power-management cells. A port with several counterparts either broadcasts to ports of its own width or concatenates them in the order listed.

| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-npu-array | cfg_in | in | 256 | valid/ready | clk_npu | BLK-npu-ctrl.desc_out | CONV and GEMM descriptor fields from BLK-npu-ctrl |
| BLK-npu-array | act_in | in | 256 | valid/ready | clk_npu | BLK-npu-buffer.rd_data | 32 activation bytes per cycle (INT8 or UINT8) from the scratchpad |
| BLK-npu-array | wgt_in | in | 256 | valid/ready | clk_npu | BLK-npu-buffer.rd_data | 32 INT8 weights per cycle into the shadow weight registers |
| BLK-npu-array | acc_rd | in | 1024 | valid/ready | clk_npu | BLK-npu-buffer.acc_rd_data | 32 stored INT32 partial sums per cycle from the accumulator store |
| BLK-npu-array | acc_wr | out | 1024 | valid/ready | clk_npu | BLK-npu-buffer.acc_wr_data | 32 updated INT32 partial sums per cycle to the accumulator store |
| BLK-npu-array | psum_out | out | 1024 | valid/ready | clk_npu | BLK-npu-ppu.psum_in | 32 finished INT32 sums to BLK-npu-ppu |
| BLK-npu-array | done | out | 1 | wire | clk_npu | BLK-npu-ctrl.eng_done | Completion token of the current CONV or GEMM |
| BLK-npu-array | clk_in | in | 1 | wire | async | BLK-clkrst.clk_out | clk_npu from BLK-clkrst |
| BLK-npu-array | rst_in | in | 1 | wire | async | BLK-clkrst.rst_out | rst_npu_n from BLK-clkrst |
| BLK-npu-array | pilot_op_in | in | 16 | valid/ready | clk_pilot | BLK-npu-buffer.pilot_rd | Pilot: one INT8 activation and one INT8 weight per cycle from the SRAM |
| BLK-npu-array | pilot_ctl | in | 4 | wire | clk_pilot | BLK-npu-ctrl.pilot_ctl | Pilot: clear, enable, last and ReLU controls from the sequencer |
| BLK-npu-array | pilot_acc_out | out | 384 | valid/ready | clk_pilot | BLK-npu-ppu.pilot_acc_in, BLK-npu-ctrl.pilot_acc_in | Pilot: 16 INT24 accumulators |
| BLK-npu-array | pilot_clk_in | in | 1 | wire | async | BLK-pilot-io.pclk_out | Pilot: tile clock from BLK-pilot-io |
| BLK-npu-array | pilot_rst_in | in | 1 | wire | async | BLK-pilot-io.prst_out | Pilot: tile reset from BLK-pilot-io |
| BLK-npu-ppu | cfg_in | in | 256 | valid/ready | clk_npu | BLK-npu-ctrl.desc_out | POST and LUTLD descriptor fields from BLK-npu-ctrl |
| BLK-npu-ppu | psum_in | in | 1024 | valid/ready | clk_npu | BLK-npu-array.psum_out | 32 INT32 sums from BLK-npu-array, taken 16 per cycle |
| BLK-npu-ppu | tbl_in | in | 128 | valid/ready | clk_npu | BLK-npu-buffer.ppu_rd | Factor and activation tables read from the scratchpad |
| BLK-npu-ppu | res_out | out | 128 | valid/ready | clk_npu | BLK-npu-buffer.wr_data | 16 INT8 results per cycle to the scratchpad |
| BLK-npu-ppu | done | out | 1 | wire | clk_npu | BLK-npu-ctrl.eng_done | Completion token of the current POST |
| BLK-npu-ppu | clk_in | in | 1 | wire | async | BLK-clkrst.clk_out | clk_npu from BLK-clkrst |
| BLK-npu-ppu | rst_in | in | 1 | wire | async | BLK-clkrst.rst_out | rst_npu_n from BLK-clkrst |
| BLK-npu-ppu | pilot_acc_in | in | 384 | valid/ready | clk_pilot | BLK-npu-array.pilot_acc_out | Pilot: 16 INT24 accumulators |
| BLK-npu-ppu | pilot_ctl | in | 4 | wire | clk_pilot | BLK-npu-ctrl.pilot_ctl | Pilot: clear, enable, last and ReLU controls |
| BLK-npu-ppu | pilot_factor | in | 37 | valid/ready | clk_pilot | BLK-npu-ctrl.pilot_factor | Pilot: one 31-bit multiplier and 6-bit shift per channel |
| BLK-npu-ppu | pilot_res_out | out | 128 | valid/ready | clk_pilot | BLK-npu-ctrl.pilot_res_in | Pilot: 16 INT8 results |
| BLK-npu-ppu | pilot_clk_in | in | 1 | wire | async | BLK-pilot-io.pclk_out | Pilot: tile clock from BLK-pilot-io |
| BLK-npu-ppu | pilot_rst_in | in | 1 | wire | async | BLK-pilot-io.prst_out | Pilot: tile reset from BLK-pilot-io |
| BLK-npu-vector | cmd_in | in | 256 | valid/ready | clk_npu | BLK-npu-ctrl.desc_out | DWCONV, SOFTMAX, ELTWISE, POOL and VKERN descriptors |
| BLK-npu-vector | buf_rd | in | 256 | valid/ready | clk_npu | BLK-npu-buffer.vec_rd | 32 bytes per cycle from the scratchpad |
| BLK-npu-vector | buf_wr | out | 256 | valid/ready | clk_npu | BLK-npu-buffer.vec_wr | 32 bytes per cycle to the scratchpad |
| BLK-npu-vector | done | out | 1 | wire | clk_npu | BLK-npu-ctrl.eng_done | Completion token of the current vector command |
| BLK-npu-vector | clk_in | in | 1 | wire | async | BLK-clkrst.clk_out | clk_npu from BLK-clkrst |
| BLK-npu-vector | rst_in | in | 1 | wire | async | BLK-clkrst.rst_out | rst_npu_n from BLK-clkrst |
| BLK-npu-buffer | rd_data | out | 512 | valid/ready | clk_npu | BLK-npu-array.act_in, BLK-npu-array.wgt_in | Activation and weight bytes to BLK-npu-array (32 each per cycle) |
| BLK-npu-buffer | acc_rd_data | out | 1024 | valid/ready | clk_npu | BLK-npu-array.acc_rd | 32 INT32 partial sums per cycle from the accumulator store |
| BLK-npu-buffer | acc_wr_data | in | 1024 | valid/ready | clk_npu | BLK-npu-array.acc_wr | 32 INT32 partial sums per cycle into the accumulator store |
| BLK-npu-buffer | ppu_rd | out | 128 | valid/ready | clk_npu | BLK-npu-ppu.tbl_in | Factor and activation tables to BLK-npu-ppu |
| BLK-npu-buffer | wr_data | in | 128 | valid/ready | clk_npu | BLK-npu-ppu.res_out | 16 INT8 results per cycle from BLK-npu-ppu |
| BLK-npu-buffer | vec_rd | out | 256 | valid/ready | clk_npu | BLK-npu-vector.buf_rd | 32 bytes per cycle to BLK-npu-vector |
| BLK-npu-buffer | vec_wr | in | 256 | valid/ready | clk_npu | BLK-npu-vector.buf_wr | 32 bytes per cycle from BLK-npu-vector |
| BLK-npu-buffer | dma_rd_data | out | 128 | valid/ready | clk_npu | BLK-npu-ctrl.dma_rd | STORE data to the DMA |
| BLK-npu-buffer | dma_wr_data | in | 128 | valid/ready | clk_npu | BLK-npu-ctrl.dma_wr | LOAD data from the DMA |
| BLK-npu-buffer | clk_in | in | 1 | wire | async | BLK-clkrst.clk_out | clk_npu from BLK-clkrst |
| BLK-npu-buffer | rst_in | in | 1 | wire | async | BLK-clkrst.rst_out | rst_npu_n from BLK-clkrst |
| BLK-npu-buffer | pilot_wr | in | 16 | valid/ready | clk_pilot | BLK-npu-ctrl.pilot_mem_wr | Pilot: SRAM write data from the sequencer |
| BLK-npu-buffer | pilot_addr | in | 10 | wire | clk_pilot | BLK-npu-ctrl.pilot_mem_addr | Pilot: SRAM word address (1,024 words) |
| BLK-npu-buffer | pilot_rd | out | 16 | valid/ready | clk_pilot | BLK-npu-array.pilot_op_in | Pilot: SRAM read data, an activation and a weight byte |
| BLK-npu-buffer | pilot_clk_in | in | 1 | wire | async | BLK-pilot-io.pclk_out | Pilot: tile clock from BLK-pilot-io |
| BLK-npu-buffer | pilot_rst_in | in | 1 | wire | async | BLK-pilot-io.prst_out | Pilot: tile reset from BLK-pilot-io |
| BLK-npu-ctrl | m_axi | out | 128 | AXI4 | clk_noc | BLK-noc.s_axi_npu | DMA and descriptor-fetch manager (32-bit address) to BLK-noc |
| BLK-npu-ctrl | s_axil | in | 32 | AXI4-Lite | clk_noc | BLK-noc.m_axil_npu | Register port from BLK-noc |
| BLK-npu-ctrl | irq | out | 1 | wire | clk_noc | BLK-cpu.irq_in | Job-completion interrupt |
| BLK-npu-ctrl | desc_out | out | 256 | valid/ready | clk_npu | BLK-npu-array.cfg_in, BLK-npu-ppu.cfg_in, BLK-npu-vector.cmd_in | Decoded descriptors to the array, the PPU and the vector unit |
| BLK-npu-ctrl | eng_done | in | 3 | wire | clk_npu | BLK-npu-array.done, BLK-npu-ppu.done, BLK-npu-vector.done | Completion tokens of the array, the PPU and the vector unit |
| BLK-npu-ctrl | dma_wr | out | 128 | valid/ready | clk_npu | BLK-npu-buffer.dma_wr_data | LOAD data into the scratchpad |
| BLK-npu-ctrl | dma_rd | in | 128 | valid/ready | clk_npu | BLK-npu-buffer.dma_rd_data | STORE data from the scratchpad |
| BLK-npu-ctrl | clk_in | in | 2 | wire | async | BLK-clkrst.clk_out | clk_npu and clk_noc from BLK-clkrst |
| BLK-npu-ctrl | rst_in | in | 2 | wire | async | BLK-clkrst.rst_out | rst_npu_n and rst_noc_n from BLK-clkrst |
| BLK-npu-ctrl | pilot_cmd | in | 8 | valid/ready | clk_pilot | BLK-pilot-io.cmd_out | Pilot: command and data bytes from the SPI slave |
| BLK-npu-ctrl | pilot_rsp | out | 8 | valid/ready | clk_pilot | BLK-pilot-io.rsp_in | Pilot: read-back bytes to the SPI slave |
| BLK-npu-ctrl | pilot_start | in | 1 | wire | clk_pilot | BLK-pilot-io.start_out | Pilot: synchronised start request |
| BLK-npu-ctrl | pilot_status | out | 3 | wire | clk_pilot | BLK-pilot-io.status_in | Pilot: busy, done and error |
| BLK-npu-ctrl | pilot_dbg_sel | in | 4 | wire | clk_pilot | BLK-pilot-io.dbg_sel_out | Pilot: synchronised accumulator-bank select |
| BLK-npu-ctrl | pilot_acc_nibble | out | 4 | wire | clk_pilot | BLK-pilot-io.acc_in | Pilot: selected accumulator nibble |
| BLK-npu-ctrl | pilot_mem_wr | out | 16 | valid/ready | clk_pilot | BLK-npu-buffer.pilot_wr | Pilot: SRAM write data |
| BLK-npu-ctrl | pilot_mem_addr | out | 10 | wire | clk_pilot | BLK-npu-buffer.pilot_addr | Pilot: SRAM word address |
| BLK-npu-ctrl | pilot_ctl | out | 4 | wire | clk_pilot | BLK-npu-array.pilot_ctl, BLK-npu-ppu.pilot_ctl | Pilot: clear, enable, last and ReLU to the array and the PPU |
| BLK-npu-ctrl | pilot_factor | out | 37 | valid/ready | clk_pilot | BLK-npu-ppu.pilot_factor | Pilot: per-channel requantisation factors |
| BLK-npu-ctrl | pilot_acc_in | in | 384 | valid/ready | clk_pilot | BLK-npu-array.pilot_acc_out | Pilot: raw accumulators for PREADACC |
| BLK-npu-ctrl | pilot_res_in | in | 128 | valid/ready | clk_pilot | BLK-npu-ppu.pilot_res_out | Pilot: INT8 results for PREADY |
| BLK-npu-ctrl | pilot_clk_in | in | 1 | wire | async | BLK-pilot-io.pclk_out | Pilot: tile clock from BLK-pilot-io |
| BLK-npu-ctrl | pilot_rst_in | in | 1 | wire | async | BLK-pilot-io.prst_out | Pilot: tile reset from BLK-pilot-io |
| BLK-pilot-io | spi_sck | in | 1 | SPI mode 0 | async | external | SPI clock on ui_in[0] |
| BLK-pilot-io | spi_cs_n | in | 1 | SPI mode 0 | async | external | Chip select on ui_in[1] |
| BLK-pilot-io | spi_mosi | in | 1 | SPI mode 0 | clk_spi | external | Commands and data on ui_in[2] |
| BLK-pilot-io | spi_miso | out | 1 | SPI mode 0 | clk_spi | external | Read-back on uo_out[0] |
| BLK-pilot-io | start_pin | in | 1 | wire | async | external | Start on ui_in[3]; held high at reset release enters scan mode |
| BLK-pilot-io | status_pins | out | 3 | wire | clk_pilot | external | Busy, done and error on uo_out[1:3] |
| BLK-pilot-io | dbg_sel_pins | in | 4 | wire | async | external | Accumulator-bank select on ui_in[4:7] |
| BLK-pilot-io | acc_pins | out | 4 | wire | clk_pilot | external | Accumulator nibble on uo_out[4:7] |
| BLK-pilot-io | tile_clk | in | 1 | wire | async | external | Tiny Tapeout tile clock pin (50 MHz) |
| BLK-pilot-io | tile_rst_n | in | 1 | wire | async | external | Tiny Tapeout rst_n pin |
| BLK-pilot-io | cmd_out | out | 8 | valid/ready | clk_pilot | BLK-npu-ctrl.pilot_cmd | Command and data bytes, synchronised into clk_pilot |
| BLK-pilot-io | rsp_in | in | 8 | valid/ready | clk_pilot | BLK-npu-ctrl.pilot_rsp | Read-back bytes, synchronised into clk_spi inside the block |
| BLK-pilot-io | start_out | out | 1 | wire | clk_pilot | BLK-npu-ctrl.pilot_start | Synchronised start request |
| BLK-pilot-io | status_in | in | 3 | wire | clk_pilot | BLK-npu-ctrl.pilot_status | Busy, done and error from the sequencer |
| BLK-pilot-io | dbg_sel_out | out | 4 | wire | clk_pilot | BLK-npu-ctrl.pilot_dbg_sel | Synchronised accumulator-bank select |
| BLK-pilot-io | acc_in | in | 4 | wire | clk_pilot | BLK-npu-ctrl.pilot_acc_nibble | Accumulator nibble from the sequencer |
| BLK-pilot-io | pclk_out | out | 4 | wire | async | BLK-npu-array.pilot_clk_in, BLK-npu-ppu.pilot_clk_in, BLK-npu-buffer.pilot_clk_in, BLK-npu-ctrl.pilot_clk_in | Tile clock to the four pilot NPU blocks |
| BLK-pilot-io | prst_out | out | 4 | wire | async | BLK-npu-array.pilot_rst_in, BLK-npu-ppu.pilot_rst_in, BLK-npu-buffer.pilot_rst_in, BLK-npu-ctrl.pilot_rst_in | Synchronised tile reset to the four pilot NPU blocks |
| BLK-isp | pix_in | in | 24 | valid/ready | clk_isp | BLK-csi-rx.pix_out | Two 12-bit RAW pixels per cycle from BLK-csi-rx |
| BLK-isp | m_axi | out | 128 | AXI4 | clk_noc | BLK-noc.s_axi_isp | Main, sub-stream and NPU-input writes and the noise-reduction reference read |
| BLK-isp | s_apb | in | 32 | APB | clk_apb | BLK-noc.m_apb | Register port |
| BLK-isp | irq | out | 1 | wire | clk_isp | BLK-cpu.irq_in | Frame-done and 3A-statistics interrupt |
| BLK-isp | clk_in | in | 3 | wire | async | BLK-clkrst.clk_out | clk_isp, clk_noc and clk_apb from BLK-clkrst |
| BLK-isp | rst_in | in | 3 | wire | async | BLK-clkrst.rst_out | rst_media_n, rst_noc_n and rst_apb_n from BLK-clkrst |
| BLK-venc | m_axi | out | 128 | AXI4 | clk_noc | BLK-noc.s_axi_venc | Source, reference, reconstruction, JPEG and bitstream traffic |
| BLK-venc | s_apb | in | 32 | APB | clk_apb | BLK-noc.m_apb | Register port |
| BLK-venc | irq | out | 1 | wire | clk_venc | BLK-cpu.irq_in | Frame-encoded interrupt |
| BLK-venc | clk_in | in | 3 | wire | async | BLK-clkrst.clk_out | clk_venc, clk_noc and clk_apb from BLK-clkrst |
| BLK-venc | rst_in | in | 3 | wire | async | BLK-clkrst.rst_out | rst_venc_n, rst_noc_n and rst_apb_n from BLK-clkrst |
| BLK-csi-rx | dphy_data | in | 4 | MIPI D-PHY | async | external | Four differential data lanes |
| BLK-csi-rx | dphy_clk | in | 1 | MIPI D-PHY | async | external | Differential clock lane |
| BLK-csi-rx | pix_out | out | 24 | valid/ready | clk_isp | BLK-isp.pix_in | Two 12-bit pixels per cycle to BLK-isp |
| BLK-csi-rx | s_apb | in | 32 | APB | clk_apb | BLK-noc.m_apb | Register port |
| BLK-csi-rx | irq | out | 1 | wire | clk_csi | BLK-cpu.irq_in | Packet-error and frame-start interrupt |
| BLK-csi-rx | clk_in | in | 2 | wire | async | BLK-clkrst.clk_out | clk_isp and clk_apb from BLK-clkrst |
| BLK-csi-rx | rst_in | in | 3 | wire | async | BLK-clkrst.rst_out | rst_media_n, rst_csi_n and rst_apb_n from BLK-clkrst |
| BLK-cpu | m_axi | out | 64 | AXI4 | clk_noc | BLK-noc.s_axi_cpu | Instruction and data port to BLK-noc |
| BLK-cpu | irq_in | in | 16 | wire | async | BLK-npu-ctrl.irq, BLK-isp.irq, BLK-venc.irq, BLK-csi-rx.irq, BLK-ddr.irq, BLK-noc.irq, BLK-sec.irq, BLK-aon.irq, BLK-periph.irq | Interrupt sources into the core's interrupt controller, synchronised there |
| BLK-cpu | dbg_in | in | 32 | handshake | clk_cpu | BLK-dbg.dmi | Debug-module requests from BLK-dbg |
| BLK-cpu | dbg_out | out | 32 | handshake | clk_cpu | BLK-dbg.dmi_rsp | Debug-module responses to BLK-dbg |
| BLK-cpu | clk_in | in | 2 | wire | async | BLK-clkrst.clk_out | clk_cpu and clk_noc from BLK-clkrst |
| BLK-cpu | rst_in | in | 2 | wire | async | BLK-clkrst.rst_out | rst_cpu_n and rst_noc_n from BLK-clkrst |
| BLK-ddr | s_axi | in | 128 | AXI4 | clk_noc | BLK-noc.m_axi_ddr | DRAM port from BLK-noc |
| BLK-ddr | s_apb | in | 32 | APB | clk_apb | BLK-noc.m_apb | Register port |
| BLK-ddr | irq | out | 1 | wire | clk_ddr | BLK-cpu.irq_in | Initialisation-done, self-refresh-exit and error interrupt |
| BLK-ddr | pad_tx | out | 46 | wire | clk_ddr | BLK-ddr-io.core_tx | Drive values of the 46 output-capable pins other than CKE and RESET_n |
| BLK-ddr | pad_oe | out | 2 | wire | clk_ddr | BLK-ddr-io.core_oe | Output enables of the two byte lanes (DQ, DQS and DM) |
| BLK-ddr | pad_cke | out | 1 | wire | clk_ddr | BLK-ddr-io.core_cke | CKE drive value; IO retention holds it low while PD_SOC is off |
| BLK-ddr | pad_reset_n | out | 1 | wire | clk_ddr | BLK-ddr-io.core_reset_n | RESET_n drive value; IO retention holds it high while PD_SOC is off |
| BLK-ddr | pad_cfg | out | 16 | wire | clk_ddr | BLK-ddr-io.core_cfg | Drive-strength, termination and ZQ calibration codes |
| BLK-ddr | pad_rx | in | 21 | wire | clk_ddr | BLK-ddr-io.core_rx | Receiver outputs of the 16 DQ and 4 DQS pins and the ZQ comparator |
| BLK-ddr | pad_clk | out | 2 | wire | async | BLK-ddr-io.clk_in | PHY clock and the quarter-cycle write clock to the IO ring |
| BLK-ddr-io | core_tx | in | 46 | wire | clk_ddr | BLK-ddr.pad_tx | Drive values from BLK-ddr |
| BLK-ddr-io | core_oe | in | 2 | wire | clk_ddr | BLK-ddr.pad_oe | Byte-lane output enables from BLK-ddr |
| BLK-ddr-io | core_cke | in | 1 | wire | clk_ddr | BLK-ddr.pad_cke | CKE from BLK-ddr through its IO-retention latch |
| BLK-ddr-io | core_reset_n | in | 1 | wire | clk_ddr | BLK-ddr.pad_reset_n | RESET_n from BLK-ddr through its IO-retention latch |
| BLK-ddr-io | core_cfg | in | 16 | wire | clk_ddr | BLK-ddr.pad_cfg | Drive-strength, termination and ZQ codes from BLK-ddr |
| BLK-ddr-io | core_rx | out | 21 | wire | clk_ddr | BLK-ddr.pad_rx | Receiver outputs and the ZQ comparator to BLK-ddr |
| BLK-ddr-io | clk_in | in | 2 | wire | async | BLK-ddr.pad_clk | PHY clocks from BLK-ddr |
| BLK-ddr-io | ddr_dq | inout | 16 | DDR3L | clk_ddr | external | Data bus to the in-package DDR3L die |
| BLK-ddr-io | ddr_dqs | inout | 2 | DDR3L | clk_ddr | external | Data strobes, true to the in-package DDR3L die |
| BLK-ddr-io | ddr_dqs_n | inout | 2 | DDR3L | clk_ddr | external | Data strobes, complement to the in-package DDR3L die |
| BLK-ddr-io | ddr_dm | out | 2 | DDR3L | clk_ddr | external | Data masks to the in-package DDR3L die |
| BLK-ddr-io | ddr_addr | out | 14 | DDR3L | clk_ddr | external | Row and column address A0 to A13 to the in-package DDR3L die |
| BLK-ddr-io | ddr_ba | out | 3 | DDR3L | clk_ddr | external | Bank address BA0 to BA2 to the in-package DDR3L die |
| BLK-ddr-io | ddr_ras_n | out | 1 | DDR3L | clk_ddr | external | Row address strobe to the in-package DDR3L die |
| BLK-ddr-io | ddr_cas_n | out | 1 | DDR3L | clk_ddr | external | Column address strobe to the in-package DDR3L die |
| BLK-ddr-io | ddr_we_n | out | 1 | DDR3L | clk_ddr | external | Write enable to the in-package DDR3L die |
| BLK-ddr-io | ddr_cs_n | out | 1 | DDR3L | clk_ddr | external | Chip select to the in-package DDR3L die |
| BLK-ddr-io | ddr_ck | out | 1 | DDR3L | clk_ddr | external | Clock, true to the in-package DDR3L die |
| BLK-ddr-io | ddr_ck_n | out | 1 | DDR3L | clk_ddr | external | Clock, complement to the in-package DDR3L die |
| BLK-ddr-io | ddr_cke | out | 1 | DDR3L | clk_ddr | external | Clock enable to the in-package DDR3L die; held by IO retention in Standby |
| BLK-ddr-io | ddr_odt | out | 1 | DDR3L | clk_ddr | external | On-die termination to the in-package DDR3L die |
| BLK-ddr-io | ddr_reset_n | out | 1 | DDR3L | clk_ddr | external | DRAM reset to the in-package DDR3L die; held by IO retention in Standby |
| BLK-ddr | clk_in | in | 3 | wire | async | BLK-clkrst.clk_out | clk_ddr, clk_noc and clk_apb from BLK-clkrst |
| BLK-ddr | rst_in | in | 3 | wire | async | BLK-clkrst.rst_out | rst_ddr_n, rst_noc_n and rst_apb_n from BLK-clkrst |
| BLK-noc | s_axi_npu | in | 128 | AXI4 | clk_noc | BLK-npu-ctrl.m_axi | Manager port of BLK-npu-ctrl |
| BLK-noc | s_axi_isp | in | 128 | AXI4 | clk_noc | BLK-isp.m_axi | Manager port of BLK-isp |
| BLK-noc | s_axi_venc | in | 128 | AXI4 | clk_noc | BLK-venc.m_axi | Manager port of BLK-venc |
| BLK-noc | s_axi_cpu | in | 64 | AXI4 | clk_noc | BLK-cpu.m_axi | Manager port of BLK-cpu |
| BLK-noc | s_axi_periph | in | 64 | AXI4 | clk_noc | BLK-periph.m_axi | Manager port of BLK-periph |
| BLK-noc | s_axi_secdma | in | 64 | AXI4 | clk_noc | BLK-sec.m_axi | Manager port of BLK-sec |
| BLK-noc | m_axi_ddr | out | 128 | AXI4 | clk_noc | BLK-ddr.s_axi | DRAM subordinate port |
| BLK-noc | m_axi_sec | out | 64 | AXI4 | clk_noc | BLK-sec.s_axi | Boot-ROM and crypto-data subordinate port |
| BLK-noc | m_axil_npu | out | 32 | AXI4-Lite | clk_noc | BLK-npu-ctrl.s_axil | NPU register port |
| BLK-noc | m_apb | out | 32 | APB | clk_apb | BLK-isp.s_apb, BLK-venc.s_apb, BLK-csi-rx.s_apb, BLK-ddr.s_apb, BLK-periph.s_apb, BLK-sec.s_apb, BLK-aon.s_apb, BLK-clkrst.s_apb | Register bus to every APB block (one select per block) |
| BLK-noc | irq | out | 1 | wire | clk_noc | BLK-cpu.irq_in | Decode and subordinate-error interrupt |
| BLK-noc | clk_in | in | 2 | wire | async | BLK-clkrst.clk_out | clk_noc and clk_apb from BLK-clkrst |
| BLK-noc | rst_in | in | 2 | wire | async | BLK-clkrst.rst_out | rst_noc_n and rst_apb_n from BLK-clkrst |
| BLK-periph | rmii | inout | 4 | RMII | clk_rmii | external | TXD and RXD pairs to the external Ethernet PHY |
| BLK-periph | rmii_ref | in | 1 | RMII | async | external | 50 MHz RMII reference clock from the PHY |
| BLK-periph | usb | inout | 2 | USB 2.0 | async | external | D+ and D- |
| BLK-periph | sdio | inout | 6 | SD 3.0 | clk_apb | external | Wi-Fi module SDIO clock, command and 4 data bits |
| BLK-periph | sdcard | inout | 6 | SD 3.0 | clk_apb | external | SD card clock, command and 4 data bits |
| BLK-periph | qspi | inout | 6 | quad SPI | clk_apb | external | Boot flash clock, chip select and 4 data bits |
| BLK-periph | i2s | inout | 4 | I2S | clk_apb | external | Bit clock, word select, data in and data out |
| BLK-periph | pdm | inout | 2 | PDM | clk_apb | external | Microphone clock out and data in (2 channels) |
| BLK-periph | i2c | inout | 6 | I2C | clk_apb | external | SCL and SDA of 3 controllers |
| BLK-periph | uart | inout | 6 | UART | clk_apb | external | TX and RX of 3 controllers |
| BLK-periph | spi | inout | 8 | SPI | clk_apb | external | SCK, MOSI, MISO and CS of 2 controllers |
| BLK-periph | pwm | out | 8 | wire | clk_apb | external | 8 PWM outputs (IR LEDs, IR-cut filter) |
| BLK-periph | gpio | inout | 34 | wire | async | external | General-purpose pins (6 more are always-on in BLK-aon) |
| BLK-periph | m_axi | out | 64 | AXI4 | clk_noc | BLK-noc.s_axi_periph | Peripheral DMA port |
| BLK-periph | s_apb | in | 32 | APB | clk_apb | BLK-noc.m_apb | Register port |
| BLK-periph | irq | out | 8 | wire | clk_apb | BLK-cpu.irq_in | Ethernet, USB, SDIO, SD, quad SPI, audio, low-speed and GPIO interrupts |
| BLK-periph | clk_in | in | 2 | wire | async | BLK-clkrst.clk_out | clk_noc and clk_apb from BLK-clkrst |
| BLK-periph | rst_in | in | 4 | wire | async | BLK-clkrst.rst_out | rst_noc_n, rst_apb_n, rst_rmii_n and rst_usb_n from BLK-clkrst |
| BLK-sec | s_axi | in | 64 | AXI4 | clk_noc | BLK-noc.m_axi_sec | Boot-ROM fetch and crypto data subordinate |
| BLK-sec | m_axi | out | 64 | AXI4 | clk_noc | BLK-noc.s_axi_secdma | Security DMA manager (encrypted streams, image hashing) |
| BLK-sec | s_apb | in | 32 | APB | clk_apb | BLK-noc.m_apb | Register port |
| BLK-sec | dbg_lock | out | 1 | wire | clk_apb | BLK-dbg.lock_in | Debug-lock level |
| BLK-sec | irq | out | 1 | wire | clk_apb | BLK-cpu.irq_in | Crypto-done, TRNG-ready and health-failure interrupt |
| BLK-sec | clk_in | in | 2 | wire | async | BLK-clkrst.clk_out | clk_noc and clk_apb from BLK-clkrst |
| BLK-sec | rst_in | in | 2 | wire | async | BLK-clkrst.rst_out | rst_noc_n and rst_apb_n from BLK-clkrst |
| BLK-aon | wake_gpio | in | 6 | wire | async | external | Always-on wake inputs (PIR, button, Wi-Fi host-wake) |
| BLK-aon | xtal32k | in | 1 | wire | async | external | 32.768 kHz crystal |
| BLK-aon | pmic_en | out | 4 | wire | clk_rtc | external | PMIC rail-group enables (core, DRAM, always-on, IO) |
| BLK-aon | pmic_pgood | in | 1 | wire | async | external | PMIC power-good |
| BLK-aon | pd_ctrl | out | 6 | wire | clk_rtc | external | pd_soc_iso, pd_soc_ioret, pd_media_en, pd_media_iso, pd_npu_en and pd_npu_iso to the UPF cells at the top level |
| BLK-aon | pd_ack | in | 2 | wire | async | external | Power-switch acknowledge chains of PD_MEDIA and PD_NPU, synchronised into clk_rtc |
| BLK-aon | por_n | out | 1 | wire | async | BLK-clkrst.por_n | Power-on reset, held until PMIC power-good |
| BLK-aon | soc_rst_req | out | 1 | wire | async | BLK-clkrst.aon_rst | Reset of PD_SOC during the power-up sequence |
| BLK-aon | s_apb | in | 32 | APB | clk_apb | BLK-noc.m_apb | Register port |
| BLK-aon | irq | out | 1 | wire | clk_apb | BLK-cpu.irq_in | Wake-cause and RTC-alarm interrupt |
| BLK-aon | clk_in | in | 1 | wire | async | BLK-clkrst.clk_out | clk_apb from BLK-clkrst |
| BLK-aon | rst_in | in | 1 | wire | async | BLK-clkrst.rst_out | rst_apb_n from BLK-clkrst |
| BLK-clkrst | xtal24m | in | 1 | wire | async | external | 24 MHz crystal input |
| BLK-clkrst | por_n | in | 1 | wire | async | BLK-aon.por_n | Power-on reset from BLK-aon |
| BLK-clkrst | aon_rst | in | 1 | wire | async | BLK-aon.soc_rst_req | PD_SOC reset request from BLK-aon |
| BLK-clkrst | s_apb | in | 32 | APB | clk_apb | BLK-noc.m_apb | Register port |
| BLK-clkrst | clk_out | out | 28 | wire | async | BLK-npu-array.clk_in, BLK-npu-ppu.clk_in, BLK-npu-vector.clk_in, BLK-npu-buffer.clk_in, BLK-npu-ctrl.clk_in, BLK-isp.clk_in, BLK-venc.clk_in, BLK-csi-rx.clk_in, BLK-cpu.clk_in, BLK-ddr.clk_in, BLK-noc.clk_in, BLK-periph.clk_in, BLK-sec.clk_in, BLK-aon.clk_in, BLK-dbg.clk_in | Gated clocks to every production block |
| BLK-clkrst | rst_out | out | 31 | wire | async | BLK-npu-array.rst_in, BLK-npu-ppu.rst_in, BLK-npu-vector.rst_in, BLK-npu-buffer.rst_in, BLK-npu-ctrl.rst_in, BLK-isp.rst_in, BLK-venc.rst_in, BLK-csi-rx.rst_in, BLK-cpu.rst_in, BLK-ddr.rst_in, BLK-noc.rst_in, BLK-periph.rst_in, BLK-sec.rst_in, BLK-aon.rst_in, BLK-dbg.rst_in | Released resets to every production block |
| BLK-dbg | tck | in | 1 | JTAG | async | external | Test clock |
| BLK-dbg | tms | in | 1 | JTAG | clk_tck | external | Test mode select |
| BLK-dbg | tdi | in | 1 | JTAG | clk_tck | external | Test data in |
| BLK-dbg | tdo | out | 1 | JTAG | clk_tck | external | Test data out |
| BLK-dbg | trst_n | in | 1 | JTAG | async | external | Test reset |
| BLK-dbg | dmi | out | 32 | handshake | clk_cpu | BLK-cpu.dbg_in | Debug-module requests to BLK-cpu |
| BLK-dbg | dmi_rsp | in | 32 | handshake | clk_cpu | BLK-cpu.dbg_out | Debug-module responses from BLK-cpu |
| BLK-dbg | lock_in | in | 1 | wire | clk_apb | BLK-sec.dbg_lock | Debug-lock level from BLK-sec |
| BLK-dbg | clk_in | in | 2 | wire | async | BLK-clkrst.clk_out | clk_cpu and clk_apb from BLK-clkrst |
| BLK-dbg | rst_in | in | 2 | wire | async | BLK-clkrst.rst_out | rst_cpu_n and rst_apb_n from BLK-clkrst |

## 4. Interfaces between blocks

- **valid/ready.** A transfer happens on a rising clock edge with both `valid` and `ready` high; `valid` never waits for `ready`, and data stays stable while `valid` is high and `ready` low. No combinational path from `ready` to `valid` across a block boundary.
- **AXI4 and AXI4-Lite.** Each of the six managers has its own crossbar port: the three 128-bit managers (NPU, ISP, encoder) directly, the three 64-bit managers (CPU, peripheral DMA, security DMA) through `width_conv`. Every manager port supports up to 16-beat bursts and 8 outstanding transactions per ID [S4][A1]; the crossbar's QoS gives the ISP and encoder the highest class. The two AXI4 subordinates are the DDR controller and the boot ROM and crypto data port of BLK-sec; the NPU's registers sit behind an AXI4-Lite port.
- **APB.** One register bus on `clk_apb` from `BLK-noc.m_apb`, one select per block, broadcast to eight subordinates; every block that is not on `clk_apb` synchronises register writes with a handshake (SMARTCAMERASOC-AP-CLOCK-RESET, CDC table).
- **Interrupts.** `BLK-cpu.irq_in` concatenates 16 sources in the order of its Peer cell: bit 0 the NPU, then the ISP, the encoder, the CSI-2 receiver, the DDR controller, the interconnect, the security subsystem and the always-on domain (bit 7), and the 8 peripheral interrupts in bits 15 to 8 [A5]. Each source is a level on its own clock; `intc` synchronises it.
- **Clocks and resets.** `BLK-clkrst.clk_out` (28 bits) and `rst_out` (31 bits) concatenate each block's `clk_in` and `rst_in` in the order of their Peer cells; the clock and reset names per bit are those of the `clk_in` and `rst_in` descriptions and SMARTCAMERASOC-AP-CLOCK-RESET [A5].
- **NPU internals.** `BLK-npu-ctrl.desc_out` broadcasts one descriptor per transfer to the array, the post-processing unit and the vector unit, each taking its own commands; their `done` tokens concatenate into `eng_done` for `SYNC`. The buffer's `rd_data` carries 32 activation bytes and 32 weight bytes per cycle; with the post-processing unit's 16 bytes, the vector unit's 32 in and 32 out and the DMA's 16, the scratchpad serves 160 of its 256 bytes per cycle (SMARTCAMERASOC-AP-ARCHITECTURE-SPEC section 4).
- **DDR3L pad bus.** `BLK-ddr` drives the IO ring of `BLK-ddr-io` with one value per pin, two byte-lane output enables and the configuration codes, and reads 21 receiver outputs; CKE and RESET_n have their own ports so the UPF can place IO-retention latches on exactly those two (SMARTCAMERASOC-AP-POWER-INTENT).
- **Power control.** The PMIC switches the core rail of PD_SOC through `BLK-aon.pmic_en`; `pd_ctrl` drives the top-level cells of the UPF (PD_SOC isolation and IO retention; PD_MEDIA and PD_NPU switch and isolation), and `pd_ack` returns the two on-die switch chains' acknowledges (SMARTCAMERASOC-AP-POWER-INTENT).
- **Pilot.** SPI mode 0: MOSI sampled on the rising SCK edge, MISO changed on the falling edge, CS_n high resets the shift register; commands of SMARTCAMERASOC-AP-ISA (0x80 to 0x84) [S1]. The 2 KiB SRAM holds the weights, a three-row line buffer and one output row, so the host runs a WL-14 layer as 16 rounds: PWRITEX writes the next 128-byte input row (the factors with the first), PSTART computes one 256-byte output row, PREADY reads it; 2,048 bytes in and 4,096 bytes out per layer, as in SMARTCAMERASOC-AP-WORKLOAD-ANALYSIS [S1][A4]. `BLK-pilot-io` owns the SPI clock domain; everything else in the pilot runs on the tile clock.

## 5. Timing and area notes

- `clk_npu` at 500 MHz (DP-02): the PE is one multiply-add stage per 2 ns cycle; the accumulator lanes add in one stage; the post-processing unit's requantisation is three pipeline stages (multiply, shift-round, saturate-and-table) [A2].
- The pilot runs at 50 MHz on IHP SG13G2 with one PE stage inside a 20 ns period [S1][A2].
- Areas are in SMARTCAMERASOC-AP-BLOCK-BUDGET, not here.

## 6. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | micro-architecture, ports | 2026-12-17 | Sub-blocks against SMARTCAMERASOC-AP-ARCHITECTURE-SPEC (DP-02, ADR-0009, ADR-0010); every port's counterpart, direction and width; example build, role played by the agent, pending human confirmation |
| chief-architect | micro-architecture, ports | 2026-12-17 | Manager and subordinate pairs, interrupt and reset fan-in, pilot row protocol against the 2 KiB SRAM; example build, role played by the agent, pending human confirmation |

## Sources

- [S1] Project files `docs/product-research/concept/workload-catalogue.md` (WL-14: 16 x 16 x 8 input tile, 16 kernels of 3 x 3 x 8, 1,152 weights, 16 x 16 x 16 output) and `docs/product-research/requirements/interfaces.md` (pilot pin map: SPI on ui_in[0:2], start on ui_in[3], debug select on ui_in[4:7], MISO, busy, done, error and the accumulator mirror on uo_out; 1.2 V core; 50 MHz tile clock; one 2 KiB SRAM).
- [S2] Project file `docs/architecture-and-plan/architecture/architecture-spec.md` (SMARTCAMERASOC-AP-ARCHITECTURE-SPEC): 32 x 32 weight-stationary array with 22-bit column sums and 32 accumulator lanes, 16 requantisation lanes, vector unit with 32 MACs, 512 KiB buffer split 416, 64 and 32 KiB, ISP at 2 pixels per clock with a three-output scaler, encoder at 1 pixel per clock, CPU caches.
- [S3] Project file `docs/architecture-and-plan/architecture/numerics.md` (SMARTCAMERASOC-AP-NUMERICS): requantisation, activation tables, max pooling, two-pass combine.
- [S4] Project file `docs/product-research/requirements/interfaces.md` (SMARTCAMERASOC-PR-INTERFACES): NPU DMA port AXI4 128-bit, 32-bit address, 8-bit ID, bursts up to 16 beats.
- [S5] Project file `docs/product-research/requirements/srs.md` (SMARTCAMERASOC-PR-SRS) and `interfaces.md`: CSI-2 4 lanes, DDR3L x16, RV64GC, RMII, USB 2.0, SDIO and SD, quad SPI, I2S and 2 PDM channels, 3 I2C, 3 UART, 2 SPI, 8 PWM, 40 GPIO with 6 always-on, 32 KiB always-on SRAM, 8 kbit OTP, ECDSA P-256, AES-128 and AES-256, 24 MHz and 32.768 kHz crystals.

## Assumptions

- [A1] Up to 8 outstanding transactions per AXI ID, rtl-designer choice; enough to cover a DRAM round trip of about 100 ns at 500 MHz with 16-beat bursts.
- [A2] Pipeline depths are rtl-designer estimates for 22 nm at 500 MHz and IHP SG13G2 at 50 MHz; S6 synthesis confirms them.
- [A3] About 650 GE per production PE: the pilot's 625 GE per MAC plus the second weight register and the wider partial-sum register (ADR-0010); Low confidence until S6 synthesis.
- [A4] Pilot SRAM use: 1,152 weight bytes; a line buffer of 3 rows x 16 pixels x 8 channels = 384 bytes; an output row of 16 pixels x 16 channels = 256 bytes; 16 factors of 31 + 6 bits stored in 5 bytes each = 80 bytes; 1,872 bytes in all, 176 bytes spare of 2,048.
- [A5] Bit order of the concatenated interrupt, clock and reset ports, rtl-designer choice; the register map's interrupt numbers and the device tree follow it.
- [A6] DDR3L pins of a 2 Gb x16 die: 16 DQ, 2 DQS pairs, 2 DM, 14 address, 3 bank address, RAS_n, CAS_n, WE_n, CS_n, a CK pair, CKE, ODT and RESET_n, 48 in all; the IO ring is a separate block because it sits on the DRAM rail, which stays on in Standby while the core rail is off.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First draft from the G3 architecture: 60 sub-blocks and 74 ports on 16 blocks |
| 0.2 | 2026-12-17 | rtl-designer | Review round 2: DP-02 at 500 MHz; weight-stationary PE with UINT8 operand mode, 32 accumulator lanes, 16 requantisation lanes, 32-lane vector unit, no weight decompression (ADR-0010); ISP scaler, noise-reduction reference and statistics (ADR-0009); Peer column for every port: per-manager AXI ports with width converters, BLK-sec AXI subordinate and security DMA, interrupt fan-in, clock and reset outputs, DDR3L pins on the new IO-ring block BLK-ddr-io with CKE and RESET_n on their own ports, power-control ports; pilot SPI slave split into BLK-pilot-io and the pilot layer run row by row to fit the 2 KiB SRAM; pilot sub-blocks in PD_PILOT; dated sign-off |
