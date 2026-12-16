# AVS-1 micro-architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-MICROARCH-SPEC | 0.1 | Draft | 2026-12-16 | rtl-designer |

## 1. Scope

Every block of ADASVISIONSOC-AP-ARCHITECTURE-SPEC (selected design point DP-03) split into the sub-blocks S6 writes as modules, and every port of every block. Clock names come from ADASVISIONSOC-AP-CLOCK-RESET and power-domain names from ADASVISIONSOC-AP-POWER-INTENT. Sub-blocks marked "pilot" exist only on the GF180MCU pilot tile, where they form the 4-lane slice of the production engine that WL-12 and WL-13 test.

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-cnn-array | pe_array_a | 64 x 40 weight-stationary INT8 PE array, copy A, INT32 accumulators | clk_cnn | PD_CNN | REQ-PERF-005, REQ-NUM-001 |
| BLK-cnn-array | pe_array_b | Lockstep copy B of the PE array, two cycles behind copy A | clk_cnn | PD_CNN | REQ-SAF-010 |
| BLK-cnn-array | weight_loader | Double-buffered weight-tile loader from the weight cache | clk_cnn | PD_CNN | REQ-PERF-001, REQ-PERF-002 |
| BLK-cnn-array | requant_out | Per-column requantisation, ReLU and INT8 write-back (`npu_golden.quant.requantize`) | clk_cnn | PD_CNN | REQ-NUM-001 |
| BLK-cnn-array | csr | Engine configuration and version registers | clk_cnn | PD_CNN | REQ-SW-001 |
| BLK-cnn-array | pilot_mac_lanes | Pilot: four INT8 MAC lanes with 24-bit accumulators, requantisation and ReLU (`npu_golden.conv.pilot_layer_i8`) | clk_pilot | PD_PILOT | REQ-NUM-005, REQ-PERF-009 |
| BLK-cnn-vector | vec_core_a | Vector DSP copy A: element-wise, pooling and reduction kernels | clk_cnn | PD_CNN | REQ-NUM-002, REQ-NUM-003 |
| BLK-cnn-vector | vec_core_b | Lockstep copy B of the vector DSP | clk_cnn | PD_CNN | REQ-SAF-010 |
| BLK-cnn-vector | lut_unit | SiLU and sigmoid 256-entry tables (`npu_golden.activation`) | clk_cnn | PD_CNN | REQ-NUM-002, REQ-NUM-004 |
| BLK-cnn-vector | vec_lsu | 64-byte load-store unit to the local memory and the SRAM | clk_cnn | PD_CNN | REQ-NUM-002 |
| BLK-cnn-dma | desc_fetch | Descriptor-ring fetch and version check | clk_cnn | PD_CNN | REQ-SW-001 |
| BLK-cnn-dma | scheduler | Dispatch to the array, the vector DSP and the DMA; SYNC tag scoreboard | clk_cnn | PD_CNN | REQ-PERF-004 |
| BLK-cnn-dma | dma_engine | Load, store and prefetch engine with SECDED encode on SRAM writes | clk_cnn | PD_CNN | REQ-MEM-003 |
| BLK-cnn-dma | axi_bridge | AXI4 manager bridge to the crossbar | clk_sys | PD_CNN | REQ-MEM-001 |
| BLK-cnn-safety | cmp_array | Comparator of the two PE-array copies, per output column | clk_cnn | PD_CNN | REQ-SAF-010 |
| BLK-cnn-safety | cmp_vector | Comparator of the two vector-DSP copies | clk_cnn | PD_CNN | REQ-SAF-010 |
| BLK-cnn-safety | fault_inject | Error injection for the SELFTEST descriptor | clk_cnn | PD_CNN | REQ-SAF-012 |
| BLK-cnn-safety | frame_watchdog | Per-frame watchdog window of the engine | clk_cnn | PD_CNN | REQ-SAF-007 |
| BLK-cnn-safety | pilot_shadow_cmp | Pilot: lockstep shadow of the four MAC lanes and its comparator with fault injection | clk_pilot | PD_PILOT | REQ-SAF-017 |
| BLK-sram | banks | 8 banks of 256 KB, 16-byte words plus check bits | clk_cnn | PD_MAIN | REQ-MEM-002 |
| BLK-sram | secded_codec | (72,64) SECDED encode and correct per word (`npu_golden.secded`) | clk_cnn | PD_MAIN | REQ-SAF-011 |
| BLK-sram | bank_arbiter | Bank arbiter with fixed priority for the image pipeline | clk_cnn | PD_MAIN | REQ-PERF-004 |
| BLK-sram | pilot_ecc_buffers | Pilot: 96 bytes of flip-flop buffers as 12 (72,64) codewords with codec | clk_pilot | PD_PILOT | REQ-MEM-005, REQ-SAF-018 |
| BLK-noc | crossbar | 256-bit AXI4 crossbar with QoS regulators | clk_sys | PD_MAIN | REQ-PERF-004, REQ-MEM-003 |
| BLK-noc | sram_port | AXI subordinate bridge into the SRAM clock | clk_cnn | PD_MAIN | REQ-MEM-002 |
| BLK-noc | apb_bridge | AXI to APB bridge for the peripherals | clk_per | PD_MAIN | REQ-IF-005 |
| BLK-ddr | axi_port | AXI4 subordinate port and reorder buffer | clk_sys | PD_AON | REQ-MEM-001 |
| BLK-ddr | ddr_ctrl | LPDDR4X scheduler, refresh and self-refresh control | clk_ddr | PD_AON | REQ-MEM-001, REQ-PWR-004 |
| BLK-ddr | inline_ecc | Inline ECC encode and check | clk_ddr | PD_AON | REQ-SAF-011 |
| BLK-ddr | ddr_phy | LPDDR4X x32 PHY with training | clk_ddr | PD_AON | REQ-MEM-001 |
| BLK-isp | hdr_merge | Three-exposure HDR merge | clk_isp | PD_MAIN | REQ-PERF-007 |
| BLK-isp | demosaic_denoise | Demosaic and denoise | clk_isp | PD_MAIN | REQ-PERF-007 |
| BLK-isp | tonemap_scaler | Tone mapping, YUV conversion and the 640 x 640 scaler | clk_isp | PD_MAIN | REQ-PERF-007 |
| BLK-isp | axi_writer | Frame writer to LPDDR4X | clk_sys | PD_MAIN | REQ-MEM-003 |
| BLK-csi2 | dphy_rx | 4-lane D-PHY receiver | clk_csi | PD_MAIN | REQ-IF-001 |
| BLK-csi2 | csi2_ctrl | Packet decoder with CRC and ECC checks | clk_csi | PD_MAIN | REQ-IF-001 |
| BLK-csi2 | pixel_fifo | Asynchronous pixel FIFO to the image pipeline | clk_isp | PD_MAIN | REQ-IF-001 |
| BLK-cpu | a55_cluster | Two Cortex-A55-class cores with L2 | clk_cpu | PD_MAIN | REQ-PERF-010 |
| BLK-cpu | axi_bridge | Cluster AXI manager bridge | clk_sys | PD_MAIN | REQ-PERF-004 |
| BLK-safety-island | r52_pair | Dual-core lockstep Cortex-R52-class pair with tightly coupled memory | clk_safe | PD_AON | REQ-SAF-009 |
| BLK-safety-island | err_aggregator | Error collection from every block and safe-state control | clk_safe | PD_AON | REQ-SAF-007, REQ-SAF-008 |
| BLK-safety-island | axi_bridge | Island AXI manager bridge | clk_sys | PD_AON | REQ-SAF-009 |
| BLK-can | can_fd | Two CAN FD controllers | clk_per | PD_AON | REQ-IF-002 |
| BLK-can | wake_detect | CAN wake-frame detector for D-Standby | clk_ref | PD_AON | REQ-PWR-004 |
| BLK-eth | mac | 1 Gbit/s Ethernet MAC with RGMII | clk_eth | PD_MAIN | REQ-IF-003 |
| BLK-eth | eth_dma | MAC DMA to memory | clk_sys | PD_MAIN | REQ-IF-003 |
| BLK-ospi | ospi_ctrl | Octal-SPI controller up to 200 MHz | clk_ospi | PD_MAIN | REQ-IF-004 |
| BLK-ospi | xip_buffer | Read buffer and AXI port | clk_sys | PD_MAIN | REQ-IF-004 |
| BLK-periph | i2c | Two I2C controllers | clk_per | PD_AON | REQ-IF-005 |
| BLK-periph | gpio | Eight GPIOs with frame-sync timer | clk_per | PD_AON | REQ-IF-005 |
| BLK-periph | pmic_spi | SPI port of the safety PMIC with question-and-answer watchdog | clk_per | PD_AON | REQ-IF-006 |
| BLK-periph | err_pin | Error output pin driver | clk_per | PD_AON | REQ-SAF-008 |
| BLK-security | boot_rom_otp | Boot ROM, OTP keys and monotonic counter | clk_sys | PD_MAIN | REQ-SEC-001, REQ-SEC-003 |
| BLK-security | crypto | AES-256, SHA-256, TRNG and public-key accelerator | clk_sys | PD_MAIN | REQ-SEC-002, REQ-SEC-006 |
| BLK-sys-ctrl | plls | PLL_CNN, PLL_SYS, PLL_CPU, PLL_DDR, PLL_ETH | clk_ref | PD_AON | REQ-CLK-002 |
| BLK-sys-ctrl | rst_pmu | Reset sequencer and power-state controller | clk_ref | PD_AON | REQ-PWR-003, REQ-PWR-004 |
| BLK-sys-ctrl | monitors | Clock-frequency and supply-voltage monitors | clk_ref | PD_AON | REQ-SAF-013 |
| BLK-debug | jtag_tap | IEEE 1149.1 TAP and boundary-scan control | tck | PD_MAIN | REQ-DBG-001 |
| BLK-debug | dap_lock | CoreSight debug access port behind the signed-token lock | clk_sys | PD_MAIN | REQ-SEC-004 |
| BLK-io-ring | pad_ring | Signal and power pads, ESD clamps, pad configuration registers | clk_per | PD_AON | REQ-REL-001, REQ-REL-002 |
| BLK-pilot-io | stream_if | Pilot: byte-stream receiver and transmitter with the in_valid, in_ready and out_valid handshake | clk_pilot | PD_PILOT | REQ-IF-007 |
| BLK-pilot-io | crc_watchdog | Pilot: stream CRC and watchdog | clk_pilot | PD_PILOT | REQ-IF-007 |
| BLK-pilot-io | status_mode | Pilot: status word with error flags and a cycle counter | clk_pilot | PD_PILOT | REQ-DBG-002 |

## 3. Ports

The ports below are frozen at G4: a change afterwards needs an ECO the user approves. Widths are in bits; an AXI port's width is its data width.

| Block | Port | Direction | Width | Protocol | Clock | Description |
| --- | --- | --- | --- | --- | --- | --- |
| BLK-cnn-array | desc_in | in | 512 | valid/ready | clk_cnn | CONV and GEMM descriptors from the scheduler |
| BLK-cnn-array | ifm_rd | in | 512 | valid/ready | clk_cnn | 64 INT8 activations per cycle from the SRAM |
| BLK-cnn-array | wgt_rd | in | 512 | valid/ready | clk_cnn | Weight-tile words from the weight cache |
| BLK-cnn-array | ofm_wr | out | 320 | valid/ready | clk_cnn | 40 requantised INT8 results per cycle to the SRAM |
| BLK-cnn-array | cmp_a | out | 64 | wire | clk_cnn | Copy-A signature to the comparator |
| BLK-cnn-array | cmp_b | out | 64 | wire | clk_cnn | Copy-B signature to the comparator |
| BLK-cnn-array | apb_s | in | 32 | APB | clk_cnn | Configuration registers |
| BLK-cnn-array | pilot_data_in | in | 8 | valid/ready | clk_pilot | Pilot: weight, bias and activation bytes from BLK-pilot-io |
| BLK-cnn-array | pilot_data_out | out | 8 | valid/ready | clk_pilot | Pilot: result bytes to BLK-pilot-io |
| BLK-cnn-vector | desc_in | in | 512 | valid/ready | clk_cnn | Vector descriptors from the scheduler |
| BLK-cnn-vector | vec_rd | in | 512 | valid/ready | clk_cnn | Operand reads from the SRAM |
| BLK-cnn-vector | vec_wr | out | 512 | valid/ready | clk_cnn | Result writes to the SRAM |
| BLK-cnn-vector | cmp_out | out | 64 | wire | clk_cnn | Copy-A and copy-B signatures to the comparator |
| BLK-cnn-dma | axi_m | out | 256 | AXI4 manager | clk_sys | Descriptor fetch, weight and activation transfers |
| BLK-cnn-dma | desc_out | out | 512 | valid/ready | clk_cnn | Dispatched descriptors to the array and the vector DSP |
| BLK-cnn-dma | apb_s | in | 32 | APB | clk_cnn | Ring base, doorbell and status registers |
| BLK-cnn-dma | irq | out | 1 | level | clk_cnn | Completion and error interrupt to BLK-cpu |
| BLK-cnn-safety | cmp_in_array | in | 128 | wire | clk_cnn | Both array signatures |
| BLK-cnn-safety | cmp_in_vector | in | 64 | wire | clk_cnn | Both vector signatures |
| BLK-cnn-safety | err_out | out | 4 | level | clk_cnn | Mismatch, watchdog, ECC and self-test errors to the safety island |
| BLK-cnn-safety | apb_s | in | 32 | APB | clk_cnn | Safety registers |
| BLK-cnn-safety | pilot_err | out | 1 | level | clk_pilot | Pilot: lockstep mismatch flag to BLK-pilot-io |
| BLK-sram | axi_s | in | 256 | AXI4 subordinate | clk_cnn | Crossbar port |
| BLK-sram | eng_port | inout | 512 | valid/ready | clk_cnn | Engine operand and result port |
| BLK-sram | ecc_err | out | 2 | level | clk_cnn | Corrected and uncorrectable error events |
| BLK-sram | pilot_buf_port | inout | 8 | valid/ready | clk_pilot | Pilot: buffer byte port |
| BLK-sram | pilot_ecc_err | out | 2 | level | clk_pilot | Pilot: corrected and uncorrectable flags |
| BLK-noc | axi_mgr_ports | in | 256 | AXI4 subordinate | clk_sys | Ports for the DMA, image pipeline, CPUs, island, Ethernet and debug managers |
| BLK-noc | axi_sram | out | 256 | AXI4 manager | clk_cnn | To BLK-sram |
| BLK-noc | axi_ddr | out | 256 | AXI4 manager | clk_sys | To BLK-ddr |
| BLK-noc | apb_m | out | 32 | APB | clk_per | To the peripherals |
| BLK-ddr | axi_s | in | 256 | AXI4 subordinate | clk_sys | Crossbar port |
| BLK-ddr | lpddr4x_dq | inout | 32 | LPDDR4X | clk_ddr | Data pins with inline ECC |
| BLK-ddr | lpddr4x_ca | out | 6 | LPDDR4X | clk_ddr | Command and address pins |
| BLK-ddr | ecc_err | out | 2 | level | clk_ddr | Corrected and uncorrectable events |
| BLK-isp | pix_in | in | 48 | valid/ready | clk_isp | Two 24-bit RAW pixels per clock from BLK-csi2 |
| BLK-isp | axi_m | out | 256 | AXI4 manager | clk_sys | Exposure buffers and YUV frames |
| BLK-isp | frame_irq | out | 1 | level | clk_isp | End-of-frame interrupt |
| BLK-csi2 | dphy_lanes | in | 5 | MIPI D-PHY | clk_csi | Four data lanes and the clock lane |
| BLK-csi2 | pix_out | out | 48 | valid/ready | clk_isp | Pixel stream to BLK-isp |
| BLK-csi2 | err_out | out | 2 | level | clk_csi | CRC and header-ECC errors |
| BLK-cpu | axi_m | out | 256 | AXI4 manager | clk_sys | Cluster memory port |
| BLK-cpu | irq_in | in | 64 | level | clk_cpu | Interrupt lines |
| BLK-safety-island | axi_m | out | 64 | AXI4 manager | clk_sys | Island memory port |
| BLK-safety-island | err_in | in | 32 | level | async | Error lines from every block, synchronised inside |
| BLK-safety-island | safe_state | out | 3 | level | clk_safe | Engine stop, list invalidation and error-pin request |
| BLK-can | can_txrx | inout | 4 | CAN FD | clk_per | TX and RX of both controllers |
| BLK-can | wake_evt | out | 1 | pulse | clk_ref | Wake event to the power controller |
| BLK-eth | rgmii | inout | 12 | RGMII | clk_eth | RGMII data, control and clocks |
| BLK-eth | axi_m | out | 64 | AXI4 manager | clk_sys | MAC DMA |
| BLK-ospi | ospi_pins | inout | 11 | octal SPI | clk_ospi | Eight data, clock, chip select and data strobe |
| BLK-ospi | axi_s | in | 64 | AXI4 subordinate | clk_sys | Read and register port |
| BLK-periph | i2c_pins | inout | 4 | I2C | clk_per | Two SCL and SDA pairs |
| BLK-periph | gpio_pins | inout | 8 | wire | clk_per | Sensor reset, frame sync and enables |
| BLK-periph | pmic_spi | inout | 4 | SPI mode 0 | clk_per | Safety-PMIC link |
| BLK-periph | err_pin | out | 1 | wire | clk_per | Error output pin |
| BLK-periph | apb_s | in | 32 | APB | clk_per | Register port |
| BLK-security | apb_s | in | 32 | APB | clk_sys | Register port |
| BLK-security | key_bus | out | 256 | wire | clk_sys | OTP key to the crypto engines, never readable by software |
| BLK-sys-ctrl | ref_clk_in | in | 1 | clock | clk_ref | 25 MHz reference |
| BLK-sys-ctrl | pmic_rst_n | in | 1 | wire | async | Reset request from the safety PMIC |
| BLK-sys-ctrl | pwr_ctrl | out | 4 | level | clk_ref | Switch enables, isolation and self-refresh requests |
| BLK-sys-ctrl | apb_s | in | 32 | APB | clk_ref | Power-state and monitor registers |
| BLK-debug | jtag | inout | 5 | IEEE 1149.1 | tck | TCK, TMS, TDI, TDO and TRST |
| BLK-debug | dap_axi | out | 32 | AXI4 manager | clk_sys | Debug access behind the lock |
| BLK-io-ring | pad_cfg | in | 32 | APB | clk_per | Drive-strength and pull configuration |
| BLK-pilot-io | ui_in | in | 8 | byte stream | clk_pilot | Weight, bias, activation or fault-injection byte |
| BLK-pilot-io | uo_out | out | 8 | byte stream | clk_pilot | Result byte or status byte |
| BLK-pilot-io | uio_in | in | 2 | valid/ready | clk_pilot | `uio[0]` in_valid and `uio[3]` mode |
| BLK-pilot-io | uio_out | out | 6 | wire | clk_pilot | `uio[1]` in_ready, `uio[2]` out_valid, `uio[4:7]` error flags |

## 4. Interfaces between blocks

- valid/ready: a transfer happens on a rising clock edge with both high; `valid` never waits for `ready`; data holds while `valid` is high and `ready` low; no combinational path from `ready` to `valid` inside a block.
- AXI4 managers keep at most 16 outstanding transactions; the crossbar's QoS gives the image pipeline the highest priority so its line buffers never overflow; the CNN DMA bursts are 256 bytes [A1].
- Lockstep: copies A and B receive identical inputs; copy A's outputs are delayed two cycles before the comparator; only copy A's results are written back.
- The pilot's byte stream follows the pin map of `interfaces.md`: one byte per clock when `in_valid` and `in_ready` are both high; results stream out with `out_valid`; mode 1 switches `uo_out` to the status word [S1].

## 5. Timing and area notes

- The PE array is pipelined so the longest path is one INT8 multiply and one 32-bit add per stage at 1.0 GHz (DP-03) [S2]; requantisation takes three pipeline stages.
- The pilot runs at 25 MHz on GF180MCU, where the 24-bit accumulator path closes without pipelining [S1] [A2].
- Areas and power per block are in ADASVISIONSOC-AP-BLOCK-BUDGET.

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (ADASVISIONSOC-PR-INTERFACES): pilot pin map (`ui_in[7:0]`, `uo_out[7:0]`, `uio[7:0]`) at 25 MHz; CSI-2 4 lanes; LPDDR4X x32; RGMII; octal SPI 8 data pins; I2C x2; 8 GPIOs; PMIC SPI 4 pins; JTAG 5 pins.
- [S2] Project file `docs/architecture-and-plan/architecture/design-space.md` (ADASVISIONSOC-AP-DESIGN-SPACE): DP-03 at 1000 MHz.

## Assumptions

- [A1] 16 outstanding AXI transactions and 256-byte DMA bursts: typical for a 256-bit crossbar feeding LPDDR4X; tuned with the S7 performance tests.
- [A2] The GF180MCU 24-bit add and INT8 multiply close in one 40 ns cycle at 25 MHz; checked by S9 static timing (REQ-CLK-001).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First micro-architecture: 63 sub-blocks and 70 ports over the 20 blocks; pilot slices marked |
