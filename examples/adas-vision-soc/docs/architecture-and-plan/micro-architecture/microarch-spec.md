# AVS-1 micro-architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| ADASVISIONSOC-AP-MICROARCH-SPEC | 0.2 | Draft | 2026-12-17 | rtl-designer |

## 1. Scope

Every block of ADASVISIONSOC-AP-ARCHITECTURE-SPEC (selected design point DP-06) split into the sub-blocks S6 writes as modules, and every port of every block with its counterpart. Clock names come from ADASVISIONSOC-AP-CLOCK-RESET and power-domain names from ADASVISIONSOC-AP-POWER-INTENT (production domains in its section 1, the pilot die's PD_PILOT in its section 4). Sub-blocks and ports marked "Pilot" exist only on the GF180MCU pilot tile, where they form the 4-lane slice of the production engine that WL-12 and WL-13 test. The features are final for G4: the accumulator buffer, write-back activation, vector-DSP program memory and boot path, and descriptor format 2 of ADR-0007, the ASIL B mechanisms of ADR-0008 and the always-on bus; REQ-NUM-006 (INT16 activations, Could) is not provided (ADR-0007, RISK-022).

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-cnn-array | pe_array_a | 64 x 64 weight-stationary INT8 PE array, copy A: weights held in the PEs, activations flowing along the rows, INT32 partial sums flowing down the columns (`npu_golden.conv.conv2d_i8`, `npu_golden.gemm.gemm_i8`) [S2] | clk_cnn | PD_CNN | REQ-PERF-005, REQ-NUM-001 |
| BLK-cnn-array | pe_array_b | Lockstep copy B of the PE array with its own weight registers, inputs delayed two cycles [A4] | clk_cnn | PD_CNN | REQ-SAF-010, REQ-SAF-001, REQ-SAF-002 |
| BLK-cnn-array | weight_loader | Shadow weight registers of both copies, filled 64 bytes per cycle from the weight cache while the array computes the previous tile [S2] | clk_cnn | PD_CNN | REQ-PERF-001, REQ-PERF-002 |
| BLK-cnn-array | acc_buffer | Accumulator buffer: two banks x 256 positions x 64 columns x INT32 (128 KiB) with (39,32) SECDED and the address in the code, shared by both copies; one row of 64 adders per copy adds each 64-term pass and the comparators check both rows (`npu_golden.gemm.folded_dot_i8`) [S2] [S3] | clk_cnn | PD_CNN | REQ-NUM-001, REQ-SAF-010, REQ-SAF-011 |
| BLK-cnn-array | writeback | Per-column requantisation with folded zero points (`npu_golden.quant.requantize`), the descriptor's activation (ReLU or a 256-entry table: SiLU or sigmoid, `npu_golden.activation`) and 64 INT8 results per cycle to the SRAM; one per copy [S3] | clk_cnn | PD_CNN | REQ-NUM-001, REQ-NUM-002 |
| BLK-cnn-array | csr | Engine version, array and accumulator configuration, accumulator ECC and activation-table registers | clk_cnn | PD_CNN | REQ-SW-001 |
| BLK-cnn-array | pilot_mac_lanes | Pilot: four INT8 MAC lanes with 24-bit accumulators, requantisation and ReLU (`npu_golden.conv.pilot_layer_i8`) [S1] | clk_pilot | PD_PILOT | REQ-NUM-005, REQ-PERF-009 |
| BLK-cnn-vector | vec_core_a | Vector DSP copy A, 64 bytes per instruction: residual add, concatenation, max and average pooling, nearest upsampling, arg-max (`npu_golden.elementwise`, `npu_golden.conv.maxpool2d_i8`, `npu_golden.conv.avgpool2d_i8`) [S2] | clk_cnn | PD_CNN | REQ-NUM-002, REQ-NUM-003 |
| BLK-cnn-vector | vec_core_b | Lockstep copy B of the vector DSP, inputs delayed two cycles [A4] | clk_cnn | PD_CNN | REQ-SAF-010 |
| BLK-cnn-vector | vec_imem | 32 KiB instruction memory with SECDED, written by the DMA at boot through `imem_wr` while `PROG_CTRL.LOAD` is set; a CRC-32 over the loaded words must equal `PROG_CRC_EXP` before `PROG_CTRL.RUN` releases the cores [S2] [S3] | clk_cnn | PD_CNN | REQ-SW-001, REQ-SAF-011 |
| BLK-cnn-vector | vec_dmem | 64 KiB data memory with SECDED, shared by both copies; copy B's writes are compared, not stored [S2] | clk_cnn | PD_CNN | REQ-NUM-002, REQ-SAF-011 |
| BLK-cnn-vector | lut_unit | SiLU and sigmoid 256-entry tables for activations the write-back does not fuse (`npu_golden.activation`) | clk_cnn | PD_CNN | REQ-NUM-002, REQ-NUM-004 |
| BLK-cnn-vector | vec_lsu | 64-byte load-store unit to the data memory and the SRAM | clk_cnn | PD_CNN | REQ-NUM-002 |
| BLK-cnn-vector | csr | Program-load, CRC, status, error and table registers | clk_cnn | PD_CNN | REQ-SW-001 |
| BLK-cnn-dma | desc_fetch | Descriptor-ring fetch and format-version check against `ENGINE_VERSION.DESC_VER` | clk_cnn | PD_CNN | REQ-SW-001 |
| BLK-cnn-dma | scheduler | Dispatch to the array, the vector DSP, the safety monitor and the DMA engine; SYNC tag scoreboard; stops at the next descriptor on `halt_in` | clk_cnn | PD_CNN | REQ-PERF-004, REQ-SAF-008 |
| BLK-cnn-dma | dma_engine | Strided 3-D load and store, `DMA.STREAM` of weight blocks through the two 256 KiB halves of the weight cache, vector-DSP program load; SECDED encoding on SRAM writes [S3] | clk_cnn | PD_CNN | REQ-MEM-001, REQ-MEM-003 |
| BLK-cnn-dma | axi_bridge | AXI4 manager bridge to the crossbar, asynchronous FIFOs into clk_sys | clk_sys | PD_CNN | REQ-MEM-001 |
| BLK-cnn-dma | csr | Ring, doorbell, streaming, status and interrupt registers | clk_cnn | PD_CNN | REQ-SW-001 |
| BLK-cnn-safety | cmp_array | Comparator of the two copies' array, accumulator-adder and write-back signatures, per output column | clk_cnn | PD_CNN | REQ-SAF-010, REQ-SAF-001, REQ-SAF-002 |
| BLK-cnn-safety | cmp_vector | Comparator of the two vector-DSP copies | clk_cnn | PD_CNN | REQ-SAF-010 |
| BLK-cnn-safety | ecc_collect | Collects the accumulator-buffer and vector-memory SECDED events; uncorrectable ones are engine errors | clk_cnn | PD_CNN | REQ-SAF-011 |
| BLK-cnn-safety | selftest_seq | Start-up self-test sequencer: memory BIST of the accumulator buffer and the vector memories and logic BIST of the engine (ADASVISIONSOC-AP-DFT-PLAN), then SELFTEST descriptors with injected faults through both copies | clk_cnn | PD_CNN | REQ-SAF-012 |
| BLK-cnn-safety | fault_inject | Error injection into either copy for the SELFTEST descriptor | clk_cnn | PD_CNN | REQ-SAF-012 |
| BLK-cnn-safety | frame_watchdog | Per-frame watchdog window of the engine, kicked by the driver at each frame start | clk_cnn | PD_CNN | REQ-SAF-007 |
| BLK-cnn-safety | stop_sync | Two-flop synchroniser of the safety island's engine stop; drives `halt` to the scheduler | clk_cnn | PD_CNN | REQ-SAF-008 |
| BLK-cnn-safety | csr | Safety control, error status and enable, watchdog and injection registers | clk_cnn | PD_CNN | REQ-SAF-007 |
| BLK-cnn-safety | pilot_shadow_cmp | Pilot: lockstep shadow of the four MAC lanes and its comparator with fault injection [S1] | clk_pilot | PD_PILOT | REQ-SAF-017 |
| BLK-sram | banks | 16 banks of 122 KiB (1952 KiB), 16-byte words plus check bits: activation buffers, the 512 KiB weight cache in two halves, image-pipeline line buffers [S2] | clk_cnn | PD_MAIN | REQ-MEM-002, REQ-AREA-001 |
| BLK-sram | secded_codec | (72,64) SECDED per 8 bytes with the word address folded into the check bits (`npu_golden.secded`) | clk_cnn | PD_MAIN | REQ-SAF-011, REQ-MEM-002 |
| BLK-sram | scrubber | Background scrub of every word, rate set by `SCRUB_CTRL` | clk_cnn | PD_MAIN | REQ-SAF-011 |
| BLK-sram | bank_arbiter | Bank arbiter of the crossbar port, the array's activation and weight streams and the vector DSP; the crossbar port has fixed top priority so the image pipeline's line buffers never wait | clk_cnn | PD_MAIN | REQ-PERF-004 |
| BLK-sram | csr | ECC status, enable, address and scrub registers | clk_cnn | PD_MAIN | REQ-SAF-011 |
| BLK-sram | pilot_ecc_buffers | Pilot: 96 bytes of flip-flop buffers as 12 (72,64) codewords with codec and fault injection [S1] | clk_pilot | PD_PILOT | REQ-MEM-005, REQ-SAF-018 |
| BLK-noc | crossbar | 256-bit AXI4 crossbar of six managers and three AXI subordinates plus the APB bridge, with QoS regulators [S2] | clk_sys | PD_MAIN | REQ-PERF-004, REQ-MEM-003 |
| BLK-noc | noc_safety | SECDED check bits carried end to end on the data channels, parity on address and control, a transaction timeout per manager, duplicated arbiters compared, firewalls that keep the QM managers out of ASIL B regions | clk_sys | PD_MAIN | REQ-SAF-003, REQ-SAF-001, REQ-SAF-002 |
| BLK-noc | sram_port | AXI subordinate bridge into the SRAM clock, asynchronous FIFOs | clk_cnn | PD_MAIN | REQ-MEM-002 |
| BLK-noc | apb_bridge | AXI to APB bridge on clk_per with a request-acknowledge bridge per target clock; second manager port of the always-on bus | clk_per | PD_MAIN | REQ-IF-005, REQ-PWR-004 |
| BLK-ddr | axi_port | AXI4 subordinate port and reorder buffer | clk_sys | PD_AON | REQ-MEM-001 |
| BLK-ddr | ddr_ctrl | LPDDR4X scheduler, refresh, and the self-refresh handshake with the power controller | clk_ddr | PD_AON | REQ-MEM-001, REQ-PWR-004 |
| BLK-ddr | inline_ecc | Inline ECC encode and check with the address in the code; background scrub | clk_ddr | PD_AON | REQ-SAF-011, REQ-SAF-003 |
| BLK-ddr | ddr_phy | LPDDR4X x32 PHY with training [S1] | clk_ddr | PD_AON | REQ-MEM-001 |
| BLK-isp | hdr_merge | Three-exposure HDR merge | clk_isp | PD_MAIN | REQ-PERF-007 |
| BLK-isp | demosaic_denoise | Demosaic and denoise | clk_isp | PD_MAIN | REQ-PERF-007 |
| BLK-isp | tonemap_scaler | Tone mapping, YUV conversion and the 640 x 640 scaler [S2] | clk_isp | PD_MAIN | REQ-PERF-007 |
| BLK-isp | axi_writer | Frame writer to LPDDR4X | clk_sys | PD_MAIN | REQ-MEM-003 |
| BLK-isp | isp_safety | Two-line known pattern pushed through the pipeline in every vertical blanking, CRC-32 signature of its output compared with the island's expected value; per-frame statistics bounds; SECDED on the local line memories [S2] | clk_isp | PD_MAIN | REQ-SAF-003, REQ-SAF-001, REQ-SAF-002 |
| BLK-csi2 | dphy_rx | 4-lane D-PHY receiver [S1] | clk_csi | PD_MAIN | REQ-IF-001 |
| BLK-csi2 | csi2_ctrl | Packet decoder with CRC and header-ECC checks | clk_csi | PD_MAIN | REQ-IF-001, REQ-SAF-003 |
| BLK-csi2 | csi_monitor | Line and frame counters; captures the sensor's embedded frame counter for the island to compare | clk_csi | PD_MAIN | REQ-SAF-003, REQ-SAF-001 |
| BLK-csi2 | pixel_fifo | Asynchronous pixel FIFO to the image pipeline | clk_isp | PD_MAIN | REQ-IF-001 |
| BLK-cpu | a55_cluster | Two Cortex-A55-class cores with L2; SECDED on the L1 data cache and L2, parity on the L1 instruction cache, errors reported on `err_out` [S2] | clk_cpu | PD_MAIN | REQ-PERF-010, REQ-SAF-003 |
| BLK-cpu | gic | Interrupt controller; a two-flop synchroniser on every interrupt line into clk_cpu | clk_cpu | PD_MAIN | REQ-PERF-004 |
| BLK-cpu | axi_bridge | Cluster AXI manager bridge | clk_sys | PD_MAIN | REQ-PERF-004 |
| BLK-safety-island | r52_pair | Dual-core lockstep Cortex-R52-class pair [S2] | clk_safe | PD_AON | REQ-SAF-009 |
| BLK-safety-island | island_tcm | 96 KiB tightly coupled memory with SECDED, in the always-on domain so the island keeps running in D-Standby [S2] | clk_safe | PD_AON | REQ-MEM-002, REQ-SAF-009 |
| BLK-safety-island | err_aggregator | Two-flop synchronisers on all 21 error lines, a mask per power domain while that domain is off, the comparison of the CPUs' result hashes and the safe-state outputs (engine stop, error-pin request, list invalidation) | clk_safe | PD_AON | REQ-SAF-007, REQ-SAF-008 |
| BLK-safety-island | apb_mgr | APB manager onto the always-on bus: PMIC watchdog service, CAN and power-state requests in every state | clk_safe | PD_AON | REQ-PWR-004, REQ-IF-006 |
| BLK-safety-island | axi_bridge | Island AXI manager bridge into the crossbar (isolated while the main domain is off) | clk_sys | PD_AON | REQ-SAF-009 |
| BLK-aon-bus | apb_arbiter | Arbiter of the two managers, the safety island first; the crossbar's port is ignored while the main domain is off | clk_per | PD_AON | REQ-PWR-004 |
| BLK-aon-bus | apb_decoder | Decoder to the three always-on subordinates | clk_per | PD_AON | REQ-PWR-004, REQ-IF-006 |
| BLK-aon-bus | aon_safety | Parity per transfer and a response timeout, reported to the safety island | clk_per | PD_AON | REQ-SAF-008 |
| BLK-can | can_fd | Two CAN FD controllers [S1] | clk_per | PD_AON | REQ-IF-002 |
| BLK-can | wake_detect | CAN wake-frame detector for D-Standby | clk_ref | PD_AON | REQ-PWR-004 |
| BLK-eth | mac | 1 Gbit/s Ethernet MAC with RGMII [S1] | clk_eth | PD_MAIN | REQ-IF-003 |
| BLK-eth | eth_dma | MAC DMA to memory | clk_sys | PD_MAIN | REQ-IF-003 |
| BLK-ospi | ospi_ctrl | Octal-SPI controller up to 200 MHz [S1] | clk_ospi | PD_MAIN | REQ-IF-004 |
| BLK-ospi | xip_buffer | Read buffer and AXI port | clk_sys | PD_MAIN | REQ-IF-004 |
| BLK-periph | i2c | Two I2C controllers [S1] | clk_per | PD_AON | REQ-IF-005 |
| BLK-periph | gpio | Eight GPIOs with frame-sync timer [S1] | clk_per | PD_AON | REQ-IF-005 |
| BLK-periph | pmic_spi | SPI port of the safety PMIC with question-and-answer watchdog | clk_per | PD_AON | REQ-IF-006 |
| BLK-periph | err_pin | Error output pin driver; two-flop synchroniser of the island's request | clk_per | PD_AON | REQ-SAF-008 |
| BLK-security | boot_rom_otp | Boot ROM, OTP keys and monotonic counter | clk_sys | PD_MAIN | REQ-SEC-001, REQ-SEC-003 |
| BLK-security | crypto | AES-256, SHA-256, TRNG and public-key accelerator; the OTP key bus stays inside the block [S1] | clk_sys | PD_MAIN | REQ-SEC-002, REQ-SEC-006 |
| BLK-sys-ctrl | plls | PLL_CNN, PLL_SYS, PLL_CPU, PLL_DDR, PLL_ETH from clk_ref | clk_ref | PD_AON | REQ-CLK-002 |
| BLK-sys-ctrl | clk_switch | Glitch-free switches that move clk_safe and clk_per to clk_ref before D-Standby stops PLL_SYS, and back on wake | clk_ref | PD_AON | REQ-PWR-004 |
| BLK-sys-ctrl | rst_pmu | Reset sequencer, power-state controller, switch, isolation and self-refresh sequencing | clk_ref | PD_AON | REQ-PWR-003, REQ-PWR-004 |
| BLK-sys-ctrl | monitors | Clock-frequency monitors of every functional clock and supply-voltage monitors | clk_ref | PD_AON | REQ-SAF-013 |
| BLK-debug | jtag_tap | IEEE 1149.1 TAP and boundary-scan control | tck | PD_MAIN | REQ-DBG-001 |
| BLK-debug | dap_lock | CoreSight debug access port behind the signed-token lock | clk_sys | PD_MAIN | REQ-SEC-004 |
| BLK-io-ring | pad_ring | Signal and power pads, ESD clamps, pad configuration registers | clk_per | PD_AON | REQ-REL-001, REQ-REL-002 |
| BLK-pilot-io | stream_if | Pilot: byte-stream receiver and transmitter with the in_valid, in_ready and out_valid handshake [S1] | clk_pilot | PD_PILOT | REQ-IF-007 |
| BLK-pilot-io | crc_watchdog | Pilot: stream CRC and watchdog | clk_pilot | PD_PILOT | REQ-IF-007 |
| BLK-pilot-io | status_mode | Pilot: status word with error flags and a cycle counter | clk_pilot | PD_PILOT | REQ-DBG-002 |

Safety mechanisms by block (the diagnostic-coverage targets and the VP rows that verify them are in ADASVISIONSOC-AP-ARCHITECTURE-SPEC section 4): `pe_array_b`, `vec_core_b`, `cmp_array` and `cmp_vector` (CNN datapath, VP-008); `acc_buffer`, `vec_imem`, `vec_dmem`, `secded_codec` and `inline_ecc` (memories, VP-011, VP-014); `selftest_seq` (VP-010); `csi2_ctrl` and `csi_monitor` (VP-046); `isp_safety` (VP-047); `noc_safety` (VP-048); the caches of `a55_cluster` with the island's hash comparison (VP-049); `aon_safety`, `pmic_spi` and `monitors` (VP-023, VP-025, VP-050).

## 3. Ports

The ports below are frozen at G4: a change afterwards needs an ECO the user approves. Widths are in bits; an AXI or APB port's width is its data width, and an APB subordinate's `in` direction names the request side (its read data returns on the same port). Peer names the counterpart in another block; a port with several counterparts either broadcasts one signal to all of them (the APB manager, fault-injection selects, pilot operands) or concatenates several narrower ones (the CPUs' 12 interrupt lines, the island's 21 error lines, the two 64-bit array signatures). Clocks, resets, and the switch, isolation and retention controls of BLK-sys-ctrl are distributed as ADASVISIONSOC-AP-CLOCK-RESET and `constraints/upf/top.upf` describe and are not listed as ports [A1].

| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-cnn-array | desc_in | in | 512 | valid/ready | clk_cnn | BLK-cnn-dma.desc_array | CONV and GEMM descriptors from the scheduler |
| BLK-cnn-array | ifm_rd | in | 512 | valid/ready | clk_cnn | BLK-sram.act_rd | 64 INT8 activations per cycle from the SRAM |
| BLK-cnn-array | wgt_rd | in | 512 | valid/ready | clk_cnn | BLK-sram.wgt_rd | Weight-tile rows from the weight cache, 64 bytes per cycle |
| BLK-cnn-array | ofm_wr | out | 512 | valid/ready | clk_cnn | BLK-sram.ofm_wr | 64 requantised INT8 results per cycle to the SRAM |
| BLK-cnn-array | cmp_a | out | 64 | wire | clk_cnn | BLK-cnn-safety.cmp_in_array | Copy-A signature of the array, accumulator adders and write-back |
| BLK-cnn-array | cmp_b | out | 64 | wire | clk_cnn | BLK-cnn-safety.cmp_in_array | Copy-B signature, two cycles behind |
| BLK-cnn-array | done | out | 1 | pulse | clk_cnn | BLK-cnn-dma.array_done | Descriptor complete, for SYNC tags |
| BLK-cnn-array | fault_inj | in | 16 | wire | clk_cnn | BLK-cnn-safety.fault_inj | Self-test fault-injection selects |
| BLK-cnn-array | acc_ecc | out | 2 | level | clk_cnn | BLK-cnn-safety.acc_ecc_in | Accumulator-buffer SECDED events: corrected, uncorrectable |
| BLK-cnn-array | apb_s | in | 32 | APB | clk_cnn | BLK-noc.apb_m | Engine version, array, accumulator-ECC and activation-table registers |
| BLK-cnn-array | pilot_operands | in | 32 | valid/ready | clk_pilot | BLK-sram.pilot_buf_rd | Pilot: four INT8 operands per cycle from the ECC buffers |
| BLK-cnn-array | pilot_ctrl | in | 8 | wire | clk_pilot | BLK-pilot-io.lane_ctrl | Pilot: start, requantisation and ReLU controls |
| BLK-cnn-array | pilot_acc | out | 96 | wire | clk_pilot | BLK-cnn-safety.pilot_acc_in | Pilot: the four 24-bit lane accumulators to the shadow comparator |
| BLK-cnn-array | pilot_result | out | 8 | valid/ready | clk_pilot | BLK-pilot-io.result_in | Pilot: result bytes to the stream interface |
| BLK-cnn-vector | desc_in | in | 512 | valid/ready | clk_cnn | BLK-cnn-dma.desc_vector | Vector descriptors from the scheduler |
| BLK-cnn-vector | vec_rd | in | 512 | valid/ready | clk_cnn | BLK-sram.vec_rd | Operand reads from the SRAM |
| BLK-cnn-vector | vec_wr | out | 512 | valid/ready | clk_cnn | BLK-sram.vec_wr | Result writes to the SRAM |
| BLK-cnn-vector | imem_wr | in | 64 | valid/ready | clk_cnn | BLK-cnn-dma.prog_wr | Program words written by the DMA at boot |
| BLK-cnn-vector | cmp_out | out | 64 | wire | clk_cnn | BLK-cnn-safety.cmp_in_vector | Copy-A and copy-B signatures to the comparator |
| BLK-cnn-vector | done | out | 1 | pulse | clk_cnn | BLK-cnn-dma.vector_done | Descriptor complete, for SYNC tags |
| BLK-cnn-vector | fault_inj | in | 16 | wire | clk_cnn | BLK-cnn-safety.fault_inj | Self-test fault-injection selects |
| BLK-cnn-vector | mem_ecc | out | 2 | level | clk_cnn | BLK-cnn-safety.vec_ecc_in | Instruction and data memory SECDED events: corrected, uncorrectable |
| BLK-cnn-vector | apb_s | in | 32 | APB | clk_cnn | BLK-noc.apb_m | Program-load, status, error and table registers |
| BLK-cnn-dma | axi_m | out | 256 | AXI4 manager | clk_sys | BLK-noc.axi_s_dma | Descriptor fetch, weight streaming, activation spill and fill |
| BLK-cnn-dma | desc_array | out | 512 | valid/ready | clk_cnn | BLK-cnn-array.desc_in | Dispatched descriptors to the array |
| BLK-cnn-dma | desc_vector | out | 512 | valid/ready | clk_cnn | BLK-cnn-vector.desc_in | Dispatched descriptors to the vector DSP |
| BLK-cnn-dma | desc_safety | out | 64 | valid/ready | clk_cnn | BLK-cnn-safety.selftest_in | SELFTEST descriptors to the safety monitor |
| BLK-cnn-dma | prog_wr | out | 64 | valid/ready | clk_cnn | BLK-cnn-vector.imem_wr | Vector-DSP program load |
| BLK-cnn-dma | array_done | in | 1 | pulse | clk_cnn | BLK-cnn-array.done | Array completion |
| BLK-cnn-dma | vector_done | in | 1 | pulse | clk_cnn | BLK-cnn-vector.done | Vector DSP completion |
| BLK-cnn-dma | halt_in | in | 1 | level | clk_cnn | BLK-cnn-safety.halt | Engine stop from the safety monitor |
| BLK-cnn-dma | irq | out | 1 | level | clk_cnn | BLK-cpu.irq_in | Completion and error interrupt |
| BLK-cnn-dma | apb_s | in | 32 | APB | clk_cnn | BLK-noc.apb_m | Ring base, doorbell, streaming and status registers |
| BLK-cnn-safety | cmp_in_array | in | 128 | wire | clk_cnn | BLK-cnn-array.cmp_a, BLK-cnn-array.cmp_b | Both array signatures |
| BLK-cnn-safety | cmp_in_vector | in | 64 | wire | clk_cnn | BLK-cnn-vector.cmp_out | Both vector signatures |
| BLK-cnn-safety | acc_ecc_in | in | 2 | level | clk_cnn | BLK-cnn-array.acc_ecc | Accumulator-buffer ECC events |
| BLK-cnn-safety | vec_ecc_in | in | 2 | level | clk_cnn | BLK-cnn-vector.mem_ecc | Vector-memory ECC events |
| BLK-cnn-safety | selftest_in | in | 64 | valid/ready | clk_cnn | BLK-cnn-dma.desc_safety | SELFTEST descriptors |
| BLK-cnn-safety | fault_inj | out | 16 | wire | clk_cnn | BLK-cnn-array.fault_inj, BLK-cnn-vector.fault_inj | Fault-injection selects to the array and the vector DSP |
| BLK-cnn-safety | stop_in | in | 1 | level | clk_cnn | BLK-safety-island.engine_stop | Engine stop from the safety island |
| BLK-cnn-safety | halt | out | 1 | level | clk_cnn | BLK-cnn-dma.halt_in | Engine stop to the scheduler |
| BLK-cnn-safety | err_out | out | 4 | level | clk_cnn | BLK-safety-island.err_in | Lockstep mismatch, frame watchdog, uncorrectable engine-memory ECC and self-test failure |
| BLK-cnn-safety | apb_s | in | 32 | APB | clk_cnn | BLK-noc.apb_m | Safety control, error status and enable, injection registers |
| BLK-cnn-safety | pilot_operands | in | 32 | valid/ready | clk_pilot | BLK-sram.pilot_buf_rd | Pilot: the shadow lanes' operands |
| BLK-cnn-safety | pilot_ctrl | in | 8 | wire | clk_pilot | BLK-pilot-io.lane_ctrl | Pilot: the shadow lanes' controls |
| BLK-cnn-safety | pilot_acc_in | in | 96 | wire | clk_pilot | BLK-cnn-array.pilot_acc | Pilot: the main lanes' accumulators to compare |
| BLK-cnn-safety | pilot_inject | in | 4 | wire | clk_pilot | BLK-pilot-io.inject_cmd | Pilot: fault-injection commands |
| BLK-cnn-safety | pilot_err | out | 1 | level | clk_pilot | BLK-pilot-io.lockstep_err | Pilot: lockstep mismatch flag |
| BLK-sram | axi_s | in | 256 | AXI4 subordinate | clk_cnn | BLK-noc.axi_m_sram | Crossbar port (DMA, image pipeline, CPUs) |
| BLK-sram | act_rd | out | 512 | valid/ready | clk_cnn | BLK-cnn-array.ifm_rd | Activation stream to the array |
| BLK-sram | wgt_rd | out | 512 | valid/ready | clk_cnn | BLK-cnn-array.wgt_rd | Weight-cache stream to the array |
| BLK-sram | ofm_wr | in | 512 | valid/ready | clk_cnn | BLK-cnn-array.ofm_wr | Array results |
| BLK-sram | vec_rd | out | 512 | valid/ready | clk_cnn | BLK-cnn-vector.vec_rd | Operands to the vector DSP |
| BLK-sram | vec_wr | in | 512 | valid/ready | clk_cnn | BLK-cnn-vector.vec_wr | Vector DSP results |
| BLK-sram | ecc_err | out | 2 | level | clk_cnn | BLK-safety-island.err_in | Corrected and uncorrectable events |
| BLK-sram | irq | out | 1 | level | clk_cnn | BLK-cpu.irq_in | Corrected-error interrupt |
| BLK-sram | apb_s | in | 32 | APB | clk_cnn | BLK-noc.apb_m | ECC status, enable, address and scrub registers |
| BLK-sram | pilot_buf_wr | in | 8 | valid/ready | clk_pilot | BLK-pilot-io.buf_wr | Pilot: bytes into the ECC buffers |
| BLK-sram | pilot_buf_rd | out | 32 | valid/ready | clk_pilot | BLK-cnn-array.pilot_operands, BLK-cnn-safety.pilot_operands | Pilot: corrected operands to the lanes and the shadow |
| BLK-sram | pilot_inject | in | 4 | wire | clk_pilot | BLK-pilot-io.inject_cmd | Pilot: buffer fault-injection commands |
| BLK-sram | pilot_ecc_err | out | 2 | level | clk_pilot | BLK-pilot-io.ecc_flags | Pilot: corrected and uncorrectable flags |
| BLK-noc | axi_s_dma | in | 256 | AXI4 subordinate | clk_sys | BLK-cnn-dma.axi_m | CNN DMA manager port |
| BLK-noc | axi_s_isp | in | 256 | AXI4 subordinate | clk_sys | BLK-isp.axi_m | Image-pipeline manager port |
| BLK-noc | axi_s_cpu | in | 256 | AXI4 subordinate | clk_sys | BLK-cpu.axi_m | CPU-cluster manager port |
| BLK-noc | axi_s_island | in | 64 | AXI4 subordinate | clk_sys | BLK-safety-island.axi_m | Safety-island manager port |
| BLK-noc | axi_s_eth | in | 64 | AXI4 subordinate | clk_sys | BLK-eth.axi_m | Ethernet DMA manager port |
| BLK-noc | axi_s_dbg | in | 32 | AXI4 subordinate | clk_sys | BLK-debug.dap_axi | Debug access port |
| BLK-noc | axi_m_sram | out | 256 | AXI4 manager | clk_cnn | BLK-sram.axi_s | To BLK-sram, through the bridge into its clock |
| BLK-noc | axi_m_ddr | out | 256 | AXI4 manager | clk_sys | BLK-ddr.axi_s | To BLK-ddr |
| BLK-noc | axi_m_ospi | out | 64 | AXI4 manager | clk_sys | BLK-ospi.axi_s | To BLK-ospi |
| BLK-noc | apb_m | out | 32 | APB | clk_per | BLK-cnn-dma.apb_s, BLK-cnn-array.apb_s, BLK-cnn-vector.apb_s, BLK-cnn-safety.apb_s, BLK-sram.apb_s, BLK-ddr.apb_s, BLK-isp.apb_s, BLK-csi2.apb_s, BLK-eth.apb_s, BLK-security.apb_s, BLK-io-ring.pad_cfg | Register bus of the main and CNN domains |
| BLK-noc | apb_m_aon | out | 32 | APB | clk_per | BLK-aon-bus.apb_s_noc | Second manager of the always-on bus, isolated when the main domain is off |
| BLK-noc | err_out | out | 3 | level | clk_sys | BLK-safety-island.err_in | ECC or parity, timeout, and firewall or arbitration-compare errors |
| BLK-ddr | axi_s | in | 256 | AXI4 subordinate | clk_sys | BLK-noc.axi_m_ddr | Crossbar port |
| BLK-ddr | lpddr4x_dq | inout | 32 | LPDDR4X | clk_ddr | external | Data pins with inline ECC |
| BLK-ddr | lpddr4x_ca | out | 6 | LPDDR4X | clk_ddr | external | Command and address pins |
| BLK-ddr | sr_req | in | 1 | level | clk_ddr | BLK-sys-ctrl.sr_req | Self-refresh request from the power controller |
| BLK-ddr | sr_ack | out | 1 | level | clk_ddr | BLK-sys-ctrl.sr_ack | Self-refresh entered |
| BLK-ddr | ecc_err | out | 2 | level | clk_ddr | BLK-safety-island.err_in | Corrected and uncorrectable events |
| BLK-ddr | irq | out | 1 | level | clk_ddr | BLK-cpu.irq_in | Corrected-error interrupt |
| BLK-ddr | apb_s | in | 32 | APB | clk_ddr | BLK-noc.apb_m | Controller, ECC and self-refresh registers |
| BLK-isp | pix_in | in | 48 | valid/ready | clk_isp | BLK-csi2.pix_out | Two 24-bit RAW pixels per clock from BLK-csi2 |
| BLK-isp | axi_m | out | 256 | AXI4 manager | clk_sys | BLK-noc.axi_s_isp | Exposure buffers and YUV frames |
| BLK-isp | frame_irq | out | 1 | level | clk_isp | BLK-cpu.irq_in | End-of-frame interrupt |
| BLK-isp | err_out | out | 2 | level | clk_isp | BLK-safety-island.err_in | Signature mismatch or statistics out of bounds; line-buffer uncorrectable ECC |
| BLK-isp | apb_s | in | 32 | APB | clk_isp | BLK-noc.apb_m | Pipeline, pattern and signature registers |
| BLK-csi2 | dphy_lanes | in | 5 | MIPI D-PHY | clk_csi | external | Four data lanes and the clock lane |
| BLK-csi2 | pix_out | out | 48 | valid/ready | clk_isp | BLK-isp.pix_in | Pixel stream to BLK-isp |
| BLK-csi2 | err_out | out | 2 | level | clk_csi | BLK-safety-island.err_in | CRC or header-ECC error; frame or line counter error |
| BLK-csi2 | irq | out | 1 | level | clk_csi | BLK-cpu.irq_in | Frame-start and error interrupt |
| BLK-csi2 | apb_s | in | 32 | APB | clk_csi | BLK-noc.apb_m | Receiver, counter and error registers |
| BLK-cpu | axi_m | out | 256 | AXI4 manager | clk_sys | BLK-noc.axi_s_cpu | Cluster memory port |
| BLK-cpu | irq_in | in | 12 | level | clk_cpu | BLK-cnn-dma.irq, BLK-sram.irq, BLK-ddr.irq, BLK-isp.frame_irq, BLK-csi2.irq, BLK-eth.irq, BLK-ospi.irq, BLK-can.irq, BLK-periph.irq, BLK-security.irq, BLK-sys-ctrl.irq, BLK-safety-island.irq_cpu | Interrupt lines, synchronised inside |
| BLK-cpu | err_out | out | 2 | level | clk_cpu | BLK-safety-island.err_in | Uncorrectable cache ECC; core error |
| BLK-safety-island | axi_m | out | 64 | AXI4 manager | clk_sys | BLK-noc.axi_s_island | Island memory port into the crossbar |
| BLK-safety-island | apb_m | out | 32 | APB | clk_safe | BLK-aon-bus.apb_s_island | Island manager of the always-on bus |
| BLK-safety-island | err_in | in | 21 | level | async | BLK-cnn-safety.err_out, BLK-sram.ecc_err, BLK-ddr.ecc_err, BLK-csi2.err_out, BLK-isp.err_out, BLK-noc.err_out, BLK-cpu.err_out, BLK-sys-ctrl.mon_err, BLK-aon-bus.err_out, BLK-periph.err_out | Error lines from every block, synchronised inside |
| BLK-safety-island | engine_stop | out | 1 | level | clk_safe | BLK-cnn-safety.stop_in | Stop the CNN engine (safe state) |
| BLK-safety-island | err_pin_req | out | 1 | level | clk_safe | BLK-periph.err_req | Assert the error output pin (safe state) |
| BLK-safety-island | irq_cpu | out | 1 | level | clk_safe | BLK-cpu.irq_in | List invalidation and safe-state notice to the CPUs |
| BLK-aon-bus | apb_s_island | in | 32 | APB | clk_per | BLK-safety-island.apb_m | From the safety island |
| BLK-aon-bus | apb_s_noc | in | 32 | APB | clk_per | BLK-noc.apb_m_aon | From the crossbar while the main domain is on |
| BLK-aon-bus | apb_m_periph | out | 32 | APB | clk_per | BLK-periph.apb_s | To BLK-periph |
| BLK-aon-bus | apb_m_can | out | 32 | APB | clk_per | BLK-can.apb_s | To BLK-can |
| BLK-aon-bus | apb_m_sysctrl | out | 32 | APB | clk_per | BLK-sys-ctrl.apb_s | To BLK-sys-ctrl |
| BLK-aon-bus | err_out | out | 1 | level | clk_per | BLK-safety-island.err_in | Parity or response-timeout error |
| BLK-can | can_txrx | inout | 4 | CAN FD | clk_per | external | TX and RX of both controllers |
| BLK-can | wake_evt | out | 1 | pulse | clk_ref | BLK-sys-ctrl.wake_in | Wake event to the power controller |
| BLK-can | irq | out | 1 | level | clk_per | BLK-cpu.irq_in | Controller interrupt |
| BLK-can | apb_s | in | 32 | APB | clk_per | BLK-aon-bus.apb_m_can | Controller registers |
| BLK-eth | rgmii | inout | 12 | RGMII | clk_eth | external | RGMII data, control and clocks |
| BLK-eth | axi_m | out | 64 | AXI4 manager | clk_sys | BLK-noc.axi_s_eth | MAC DMA |
| BLK-eth | irq | out | 1 | level | clk_eth | BLK-cpu.irq_in | MAC interrupt |
| BLK-eth | apb_s | in | 32 | APB | clk_eth | BLK-noc.apb_m | MAC registers |
| BLK-ospi | ospi_pins | inout | 11 | octal SPI | clk_ospi | external | Eight data, clock, chip select and data strobe |
| BLK-ospi | axi_s | in | 64 | AXI4 subordinate | clk_sys | BLK-noc.axi_m_ospi | Read and register port |
| BLK-ospi | irq | out | 1 | level | clk_ospi | BLK-cpu.irq_in | Controller interrupt |
| BLK-periph | i2c_pins | inout | 4 | I2C | clk_per | external | Two SCL and SDA pairs |
| BLK-periph | gpio_pins | inout | 8 | wire | clk_per | external | Sensor reset, frame sync and enables |
| BLK-periph | pmic_spi | inout | 4 | SPI mode 0 | clk_per | external | Safety-PMIC link |
| BLK-periph | err_pin | out | 1 | wire | clk_per | external | Error output pin |
| BLK-periph | err_req | in | 1 | level | clk_per | BLK-safety-island.err_pin_req | Error-pin request from the safety island |
| BLK-periph | err_out | out | 1 | level | clk_per | BLK-safety-island.err_in | PMIC link error |
| BLK-periph | irq | out | 1 | level | clk_per | BLK-cpu.irq_in | I2C and GPIO interrupt |
| BLK-periph | apb_s | in | 32 | APB | clk_per | BLK-aon-bus.apb_m_periph | Register port |
| BLK-security | apb_s | in | 32 | APB | clk_sys | BLK-noc.apb_m | Register port |
| BLK-security | irq | out | 1 | level | clk_sys | BLK-cpu.irq_in | Crypto completion interrupt |
| BLK-sys-ctrl | ref_clk_in | in | 1 | clock | clk_ref | external | 25 MHz reference |
| BLK-sys-ctrl | pmic_rst_n | in | 1 | wire | async | external | Reset request from the safety PMIC |
| BLK-sys-ctrl | pmic_wake | in | 1 | wire | async | external | Wake pin from the safety PMIC |
| BLK-sys-ctrl | wake_in | in | 1 | pulse | clk_ref | BLK-can.wake_evt | CAN wake event |
| BLK-sys-ctrl | sr_req | out | 1 | level | clk_ref | BLK-ddr.sr_req | Self-refresh request to BLK-ddr |
| BLK-sys-ctrl | sr_ack | in | 1 | level | clk_ref | BLK-ddr.sr_ack | Self-refresh entered |
| BLK-sys-ctrl | mon_err | out | 2 | level | clk_ref | BLK-safety-island.err_in | Clock-monitor and supply-monitor errors |
| BLK-sys-ctrl | irq | out | 1 | level | clk_ref | BLK-cpu.irq_in | Power-state change interrupt |
| BLK-sys-ctrl | apb_s | in | 32 | APB | clk_ref | BLK-aon-bus.apb_m_sysctrl | Power-state, monitor and reset registers |
| BLK-debug | jtag | inout | 5 | IEEE 1149.1 | tck | external | TCK, TMS, TDI, TDO and TRST |
| BLK-debug | dap_axi | out | 32 | AXI4 manager | clk_sys | BLK-noc.axi_s_dbg | Debug access behind the lock |
| BLK-io-ring | pad_cfg | in | 32 | APB | clk_per | BLK-noc.apb_m | Drive-strength and pull configuration |
| BLK-pilot-io | ui_in | in | 8 | byte stream | clk_pilot | external | Weight, bias, activation or fault-injection byte |
| BLK-pilot-io | uo_out | out | 8 | byte stream | clk_pilot | external | Result byte or status byte |
| BLK-pilot-io | uio_in | in | 2 | valid/ready | clk_pilot | external | `uio[0]` in_valid and `uio[3]` mode |
| BLK-pilot-io | uio_out | out | 6 | wire | clk_pilot | external | `uio[1]` in_ready, `uio[2]` out_valid, `uio[4:7]` error flags |
| BLK-pilot-io | buf_wr | out | 8 | valid/ready | clk_pilot | BLK-sram.pilot_buf_wr | Bytes into the ECC buffers |
| BLK-pilot-io | lane_ctrl | out | 8 | wire | clk_pilot | BLK-cnn-array.pilot_ctrl, BLK-cnn-safety.pilot_ctrl | Lane start, requantisation and ReLU controls |
| BLK-pilot-io | inject_cmd | out | 4 | wire | clk_pilot | BLK-cnn-safety.pilot_inject, BLK-sram.pilot_inject | Fault-injection commands |
| BLK-pilot-io | result_in | in | 8 | valid/ready | clk_pilot | BLK-cnn-array.pilot_result | Result bytes from the lanes |
| BLK-pilot-io | lockstep_err | in | 1 | level | clk_pilot | BLK-cnn-safety.pilot_err | Lockstep mismatch flag |
| BLK-pilot-io | ecc_flags | in | 2 | level | clk_pilot | BLK-sram.pilot_ecc_err | Buffer ECC flags |

## 4. Interfaces between blocks

- valid/ready: a transfer happens on a rising clock edge with both high; `valid` never waits for `ready`; data holds while `valid` is high and `ready` low; no combinational path from `ready` to `valid` inside a block.
- AXI4 managers keep at most 16 outstanding transactions; the crossbar's QoS gives the image pipeline the highest priority so its line buffers never overflow; the CNN DMA bursts are 256 bytes [A2].
- APB: the crossbar's `apb_m` reaches the registers of the main and CNN domains through one request-acknowledge bridge per target clock; the always-on bus has two managers, the safety island (always) and the crossbar's `apb_m_aon` (while the main domain is on, isolated to idle when it is off), so the island reaches the PMIC SPI, the error pin, the CAN controllers and the power controller without crossing a switchable domain (ADR-0008).
- Lockstep: copies A and B receive identical inputs; copy B's inputs are delayed two cycles and copy A's outputs are delayed the same two cycles before the comparator; only copy A's results are written back [A4]. The accumulator buffer and the vector data memory are shared storage protected by SECDED; the adders and write-back logic around them are duplicated and compared.
- Error lines are levels held until the source's status register is cleared; the island synchronises them on `err_in` and masks those of a domain that is off. Interrupt lines are levels synchronised by the CPUs' interrupt controller.
- Vector-DSP boot: the driver sets `PROG_CTRL.LOAD`, a `DMA.LOAD` copies the program from the signed boot image into `vec_imem` through `prog_wr`, the driver writes the expected CRC-32 and sets `PROG_CTRL.RUN`; the cores start only when the computed CRC matches (ADASVISIONSOC-AP-REGISTER-MAP).
- The pilot's byte stream follows the pin map of `interfaces.md`: one byte per clock when `in_valid` and `in_ready` are both high; results stream out with `out_valid`; mode 1 switches `uo_out` to the status word [S1].

## 5. Timing and area notes

- The PE array is pipelined so the longest path is one INT8 multiply and one 32-bit add per stage at 1.0 GHz (DP-06) [S2]; the accumulator read-modify-write takes two stages per bank, the two banks alternating between accumulate and write-back; requantisation and the activation table take three stages. Closing 1.0 GHz at the 125 °C worst-case corner is RISK-023.
- The pilot runs at 25 MHz on GF180MCU, where the 24-bit accumulator path closes without pipelining [S1] [A3].
- Areas and power per block are in ADASVISIONSOC-AP-BLOCK-BUDGET.

## 6. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | micro-architecture, ports | 2026-12-17 | Sub-blocks implement every feature of ADR-0007 and ADR-0008; every port has its counterpart, direction and width checked by `npu-gate check G4` (`microarch_valid`) and its crossing in ADASVISIONSOC-AP-CLOCK-RESET (`clocks_valid`) |
| chief-architect | micro-architecture, ports | 2026-12-17 | Matches DP-06 and the Block, Memory and Partition tables of ADASVISIONSOC-AP-ARCHITECTURE-SPEC; the safe-state and D-Standby paths reach PD_AON only through PD_AON blocks; ports frozen for G4 |

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (ADASVISIONSOC-PR-INTERFACES): pilot pin map (`ui_in[7:0]`, `uo_out[7:0]`, `uio[7:0]`) at 25 MHz; CSI-2 4 lanes; LPDDR4X x32; RGMII; octal SPI 8 data pins at up to 200 MHz; I2C x2; 8 GPIOs; PMIC SPI 4 pins; JTAG 5 pins; CAN FD x2; and `srs.md` REQ-MEM-005 (96 bytes as 12 codewords), REQ-SEC-002.
- [S2] Project file `docs/architecture-and-plan/architecture/architecture-spec.md` (ADASVISIONSOC-AP-ARCHITECTURE-SPEC): DP-06, 2 x 4096 MACs (64 x 64 per copy) at 1000 MHz; accumulator 128 KiB; vector-DSP memories 32 and 64 KiB; shared SRAM 1952 KiB in 16 banks with the 512 KiB weight cache; island TCM 96 KiB; 256-bit crossbar; 640 x 640 network copy; caches with ECC and parity.
- [S3] Project file `docs/decisions/ADR-0007-cnn-engine-features.md`: accumulator of two banks x 256 positions x 64 columns, write-back activation, vector-DSP program memory loaded by the DMA and CRC-checked, `DMA.STREAM` through two 256 KiB halves.

## Assumptions

- [A1] Clock, reset and power-control nets are not ports of the Port table: they are generated by BLK-sys-ctrl and checked through the Clock and Reset tables and the UPF; S6 adds them to each module's port list.
- [A2] 16 outstanding AXI transactions and 256-byte DMA bursts: typical for a 256-bit crossbar feeding LPDDR4X; tuned with the S7 performance tests (VP-045).
- [A3] The GF180MCU 24-bit add and INT8 multiply close in one 40 ns cycle at 25 MHz; checked by S9 static timing (REQ-CLK-001).
- [A4] Two-cycle skew between lockstep copies, the usual protection against common-cause timing faults (ADASVISIONSOC-AP-CLOCK-RESET).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First micro-architecture: 63 sub-blocks and 70 ports over the 20 blocks; pilot slices marked |
| 0.2 | 2026-12-17 | rtl-designer | Rework for DP-06 and the G4 pre-review: 64 x 64 array, accumulator buffer, write-back activation, vector-DSP program memory and boot path, engine ECC and self-test sub-blocks; safety sub-blocks for CSI-2, image pipeline, crossbar, CPUs and the always-on bus; BLK-aon-bus and the island's TCM; Port table with Peer (149 ports, every counterpart named back), interrupts and error lines concatenated, separate SRAM engine ports; Sign-off table |
