# Micro-architecture specification: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-MICROARCH-SPEC | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Product:** edge-llm-m2 NPU: the production die (DP-02, ADR-0005, ADR-0006) and its Sky130 pilot tile on TTSKY27a (ADR-0001, ADR-0004)
**Inputs:** `docs/architecture-and-plan/architecture/architecture-spec.md` (EDGELLMM2-AP-ARCHITECTURE-SPEC, Block table), `isa.md` (EDGELLMM2-AP-ISA), `numerics.md` (EDGELLMM2-AP-NUMERICS), `docs/architecture-and-plan/micro-architecture/clock-reset.md`, `power-intent.md`

## 1. Scope

This document refines every block of the selected design point DP-02 into sub-blocks and frozen ports for S6 RTL. Each block has a production instance on the 16nm-class die and, except BLK-ddr-ctrl, a pilot instance in the 8x2 Sky130 tile; pilot sub-blocks and ports carry the suffix or prefix `pilot`/`p_` and run on `clk_pilot`. Pilot sub-blocks keep their block's power-domain partition (`PD_NPU` or `PD_AON`), so the RTL partition is the same in both designs; the tile implements both partitions on its single always-on 1.8 V supply (`EDGELLMM2-AP-POWER-INTENT`). Clock names (`clk_npu`, `clk_pcie`, `clk_ref`, `clk_dfi`, `clk_osc`, `clk_tck`, `clk_pilot`) and power-domain names (`PD_AON`, `PD_NPU`) were agreed first and are the same in `EDGELLMM2-AP-CLOCK-RESET` and `EDGELLMM2-AP-POWER-INTENT`.

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-mac-array | mac_cluster | 8 clusters of 12 x 64 W4A8-capable INT8 MACs with INT32 output-stationary accumulators; clusters join as one 96 x 64 array for GEMM and CONV, run independently for GEMV | clk_npu | PD_NPU | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-NUM-001 |
| BLK-mac-array | group_scale | Multiplies each group-of-32 partial sum by its UINT8 scale before accumulation | clk_npu | PD_NPU | REQ-NUM-002 |
| BLK-mac-array | requant | 31-bit multiplier, rounding shift and saturation on write-back | clk_npu | PD_NPU | REQ-NUM-001 |
| BLK-mac-array | mac_ctrl | Descriptor decode, tiling counters and cluster mode select | clk_npu | PD_NPU | REQ-PERF-004 |
| BLK-mac-array | mac_slice_pilot | 8 W4A8 MACs with 24-bit accumulators | clk_pilot | PD_NPU | REQ-NUM-008, REQ-PERF-014 |
| BLK-nonlinear | softmax_eng | Max, base-2 exponent table with interpolation, integer normalisation | clk_npu | PD_NPU | REQ-NUM-004 |
| BLK-nonlinear | norm_eng | RMSNorm (LayerNorm mode) with integer square root and Q16 reciprocal | clk_npu | PD_NPU | REQ-NUM-004 |
| BLK-nonlinear | act_eng | SiLU and GELU tables, SwiGLU gate multiply, residual add, pooling | clk_npu | PD_NPU | REQ-NUM-004 |
| BLK-nonlinear | rope_eng | RoPE rotation from the Q1.14 cos and sin table | clk_npu | PD_NPU | REQ-NUM-004 |
| BLK-nonlinear | nl_pilot | Softmax, RMSNorm, SiLU and RoPE at model width 16 | clk_pilot | PD_NPU | REQ-NUM-004, REQ-PERF-014 |
| BLK-sram | sram_banks | 16 banks of 256 KiB, one 16-byte port each | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-sram | sram_xbar | Bank arbiter and port crossbar for the array, engines and DMA | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-sram | latch_store_pilot | 3,072-bit latch array for WL-18 activations and KV cache | clk_pilot | PD_NPU | REQ-MEM-006 |
| BLK-sram | ff_scratch_pilot | 256 flip-flops of scratch | clk_pilot | PD_NPU | REQ-MEM-006 |
| BLK-dma | desc_queues | Load, compute and nonlinear queues with the tag scoreboard (SYNC) | clk_npu | PD_NPU | REQ-PERF-003 |
| BLK-dma | dma_engine | DRAM and SRAM transfers, weight and group-scale streaming, gather, reshape | clk_npu | PD_NPU | REQ-MEM-003, REQ-MEM-005 |
| BLK-dma | wstream_pilot | Weight-stream sequencer: one 8-bit word per clock from the bidirectional pins | clk_pilot | PD_NPU | REQ-IF-006 |
| BLK-ddr-ctrl | ddr_axi_bridge | AXI slave port and asynchronous FIFOs to the controller | clk_npu | PD_AON | REQ-MEM-002 |
| BLK-ddr-ctrl | ddr_ctrl | LPDDR4X controller for two 32-bit channel pairs, refresh and self-refresh | clk_dfi | PD_AON | REQ-IF-003, REQ-MEM-001 |
| BLK-ddr-ctrl | ddr_phy | LPDDR4X PHY hard macro at 4266 MT/s | clk_dfi | PD_AON | REQ-IF-003 |
| BLK-host-if | pcie_phy | PCIe Gen3 x4 PHY hard macro, trains at x4, x2 and x1 | clk_ref | PD_AON | REQ-IF-001 |
| BLK-host-if | pcie_ctrl | PCIe endpoint controller, configuration space, ASPM L1 and L1.2 | clk_pcie | PD_AON | REQ-IF-001 |
| BLK-host-if | pcie_bridge | AXI bridge, doorbells and MSI generation | clk_npu | PD_AON | REQ-IF-001 |
| BLK-host-if | pin_port_pilot | Tiny Tapeout `ui`, `uo` and `uio` pin interface | clk_pilot | PD_AON | REQ-IF-005 |
| BLK-ctrl | ctrl_core | RISC-V control core with tightly coupled memories; fetches descriptor chains | clk_npu | PD_AON | REQ-PWR-002 |
| BLK-ctrl | otp_boot | Boot ROM, OTP key hash and signed-firmware check | clk_npu | PD_AON | REQ-SEC-001, REQ-SEC-002 |
| BLK-ctrl | csr_perf | Control and status registers of the register map and performance counters | clk_npu | PD_AON | REQ-DBG-001 |
| BLK-ctrl | pwr_mgr | Power-state controller, PD_NPU switch and isolation sequencing, thermal throttling | clk_osc | PD_AON | REQ-PWR-001, REQ-PWR-003, REQ-PWR-004, REQ-REL-002 |
| BLK-ctrl | jtag_tap | IEEE 1149.1 TAP, IDCODE, boundary scan and debug access | clk_tck | PD_AON | REQ-IF-004 |
| BLK-ctrl | cmd_fsm_pilot | Pilot command decoder, sequencer and read-back multiplexer | clk_pilot | PD_AON | REQ-DBG-002, REQ-PERF-014 |

## 3. Ports

Ports are frozen at G4: a later change needs an ECO the user approves.

| Block | Port | Direction | Width | Protocol | Clock | Description |
| --- | --- | --- | --- | --- | --- | --- |
| BLK-mac-array | desc_in | in | 512 | valid/ready | clk_npu | GEMM, GEMV and CONV descriptors from BLK-dma |
| BLK-mac-array | opnd_in | in | 1024 | valid/ready | clk_npu | Activations and weights from BLK-sram, 128 bytes per cycle |
| BLK-mac-array | wstream_in | in | 512 | valid/ready | clk_npu | Streamed weights and group scales from BLK-dma for GEMV |
| BLK-mac-array | res_out | out | 1024 | valid/ready | clk_npu | Requantised results to BLK-sram or BLK-nonlinear |
| BLK-mac-array | done | out | 16 | pulse | clk_npu | Completed descriptor tag to BLK-dma |
| BLK-mac-array | p_act | in | 8 | valid/ready | clk_pilot | Pilot activation byte from BLK-sram |
| BLK-mac-array | p_wgt | in | 8 | valid/ready | clk_pilot | Pilot weight byte, two INT4 values, from BLK-dma |
| BLK-mac-array | p_acc | out | 24 | wire | clk_pilot | Pilot accumulator for read-back by BLK-ctrl |
| BLK-nonlinear | desc_in | in | 512 | valid/ready | clk_npu | Nonlinear descriptors from BLK-dma |
| BLK-nonlinear | x_in | in | 1024 | valid/ready | clk_npu | Inputs from BLK-sram or BLK-mac-array |
| BLK-nonlinear | y_out | out | 1024 | valid/ready | clk_npu | Results to BLK-sram |
| BLK-nonlinear | tbl_apb | in | 32 | APB | clk_npu | Table writes (SiLU, GELU, RoPE) from BLK-ctrl |
| BLK-nonlinear | p_x | in | 8 | valid/ready | clk_pilot | Pilot input byte |
| BLK-nonlinear | p_y | out | 8 | valid/ready | clk_pilot | Pilot result byte |
| BLK-sram | opnd_out | out | 1024 | valid/ready | clk_npu | Operands to BLK-mac-array |
| BLK-sram | res_in | in | 1024 | valid/ready | clk_npu | Results from BLK-mac-array |
| BLK-sram | nl_rd | out | 1024 | valid/ready | clk_npu | Inputs to BLK-nonlinear |
| BLK-sram | nl_wr | in | 1024 | valid/ready | clk_npu | Results from BLK-nonlinear |
| BLK-sram | dma_axi | inout | 512 | AXI4 | clk_npu | DMA port from BLK-dma |
| BLK-sram | p_addr | in | 9 | wire | clk_pilot | Pilot word address over 416 bytes of storage |
| BLK-sram | p_wdata | in | 8 | wire | clk_pilot | Pilot write data |
| BLK-sram | p_rdata | out | 8 | wire | clk_pilot | Pilot read data, one cycle after the address |
| BLK-dma | axi_m | inout | 512 | AXI4 | clk_npu | Crossbar master to BLK-ddr-ctrl and BLK-sram |
| BLK-dma | chain_in | in | 512 | valid/ready | clk_npu | Descriptors fetched by BLK-ctrl |
| BLK-dma | mac_desc | out | 512 | valid/ready | clk_npu | Descriptors to BLK-mac-array |
| BLK-dma | nl_desc | out | 512 | valid/ready | clk_npu | Descriptors to BLK-nonlinear |
| BLK-dma | wstream_out | out | 512 | valid/ready | clk_npu | Weight stream to BLK-mac-array |
| BLK-dma | p_uio_in | in | 8 | wire | clk_pilot | Weight byte from the `uio` pins |
| BLK-dma | p_wgt | out | 8 | valid/ready | clk_pilot | Weight byte to the pilot MAC slice |
| BLK-ddr-ctrl | axi_s | inout | 512 | AXI4 | clk_npu | Crossbar slave |
| BLK-ddr-ctrl | lpddr_dq | inout | 64 | LPDDR4X | clk_dfi | Data, two 32-bit channel pairs |
| BLK-ddr-ctrl | lpddr_dqs | inout | 16 | LPDDR4X | clk_dfi | Data strobes, differential pairs counted as two bits |
| BLK-ddr-ctrl | lpddr_ca | out | 24 | LPDDR4X | clk_dfi | Command and address, six bits per channel |
| BLK-ddr-ctrl | lpddr_ck | out | 8 | LPDDR4X | clk_dfi | Clock pairs, four channels |
| BLK-ddr-ctrl | sr_req | in | 1 | wire | clk_osc | Self-refresh request from the power manager |
| BLK-ddr-ctrl | sr_ack | out | 1 | wire | clk_osc | Self-refresh acknowledge to the power manager |
| BLK-host-if | pcie_rx | in | 4 | PCIe Gen3 | async | Receive lanes |
| BLK-host-if | pcie_tx | out | 4 | PCIe Gen3 | async | Transmit lanes |
| BLK-host-if | refclk | in | 1 | wire | async | 100 MHz PCIe reference clock from the M.2 connector |
| BLK-host-if | perst_n | in | 1 | wire | async | PCIe fundamental reset |
| BLK-host-if | clkreq_n | out | 1 | wire | clk_osc | CLKREQ# for L1.2 |
| BLK-host-if | axi_m | inout | 512 | AXI4 | clk_npu | Crossbar master for host DMA and register access |
| BLK-host-if | msi_req | in | 1 | pulse | clk_npu | Interrupt request from BLK-ctrl |
| BLK-host-if | ui_in | in | 8 | wire | clk_pilot | Pilot command inputs: opcode and count or address nibble |
| BLK-host-if | uo_out | out | 8 | wire | clk_pilot | Pilot result and status outputs |
| BLK-host-if | uio_in | in | 8 | wire | clk_pilot | Pilot data port, input direction |
| BLK-host-if | uio_out | out | 8 | wire | clk_pilot | Pilot data port, read-back direction |
| BLK-host-if | uio_oe | out | 8 | wire | clk_pilot | Pilot data-port output enables |
| BLK-host-if | clk | in | 1 | wire | async | Pilot clock pin |
| BLK-host-if | rst_n | in | 1 | wire | async | Pilot reset pin |
| BLK-ctrl | axi_m | inout | 64 | AXI4 | clk_npu | Control-core master: descriptor fetch and register access |
| BLK-ctrl | apb_m | out | 32 | APB | clk_npu | Register and table writes to the blocks |
| BLK-ctrl | irq_out | out | 1 | pulse | clk_npu | Chain-complete interrupt to BLK-host-if |
| BLK-ctrl | pd_npu_en | out | 1 | wire | clk_osc | PD_NPU power-switch enable |
| BLK-ctrl | pd_npu_iso | out | 1 | wire | clk_osc | PD_NPU isolation enable |
| BLK-ctrl | temp_code | in | 10 | wire | clk_osc | On-die temperature sensor code |
| BLK-ctrl | jtag_tck | in | 1 | JTAG | async | Test clock |
| BLK-ctrl | jtag_tms | in | 1 | JTAG | clk_tck | Test mode select |
| BLK-ctrl | jtag_tdi | in | 1 | JTAG | clk_tck | Test data in |
| BLK-ctrl | jtag_tdo | out | 1 | JTAG | clk_tck | Test data out |
| BLK-ctrl | p_cmd | in | 8 | wire | clk_pilot | Pilot command byte from BLK-host-if |
| BLK-ctrl | p_rb | out | 8 | wire | clk_pilot | Pilot read-back byte to BLK-host-if |

## 4. Interfaces between blocks

- A valid/ready port transfers a word when both are high on the same rising edge of its clock; no ready may depend combinationally on its own valid. A pulse port carries a one-cycle event; a wire port is a level sampled every cycle.
- Port pairs match end to end: BLK-dma `mac_desc` and `wstream_out` drive BLK-mac-array `desc_in` and `wstream_in` (512 bits each); BLK-sram `opnd_out` and `res_in` meet BLK-mac-array `opnd_in` and `res_out` (1024 bits); BLK-sram `nl_rd` and `nl_wr` meet BLK-nonlinear `x_in` and `y_out` (1024 bits); BLK-ctrl `irq_out` drives BLK-host-if `msi_req`; the pilot `p_wgt` (8 bits) runs from BLK-dma to BLK-mac-array and `p_cmd` and `p_rb` between BLK-host-if and BLK-ctrl.
- Crossings: every port whose clock differs from the clocks of its block's sub-blocks, and every crossing between sub-blocks of one block, is listed in `EDGELLMM2-AP-CLOCK-RESET` with its synchronizer. The pilot has one clock and no crossing.
- Widths: 1024-bit operand ports carry 128 bytes per cycle, the 96 INT8 activations plus 64 INT4 weights of one prefill step [A1]; 512-bit stream and AXI ports carry 64 bytes per cycle, 64 GB/s at 1000 MHz, above the 34.1 GB/s DRAM peak [S1] [A1].

## 5. Timing and area notes

- The production array closes timing at the 1000 MHz NPU clock of REQ-CLK-001 [S1] with a register stage per PE row and two stages in the group-scale and requantiser path [A2].
- The pilot closes timing at the 20 MHz target of REQ-CLK-002 [S1]: the 24-bit accumulate and the table lookups fit one cycle in sky130_fd_sc_hd [A2].
- Areas and power per block are in `EDGELLMM2-AP-BLOCK-BUDGET`.

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-CLK-001 (1.0 GHz), REQ-CLK-002 (20 MHz), REQ-MEM-002 (34.1 GB/s), REQ-IF-005 (8 input, 8 output and 8 bidirectional pins), REQ-IF-006 (one 8-bit word per clock).

## Assumptions

- [A1] 128 bytes per cycle = 96 INT8 activations + 64 INT4 weights; 64 bytes x 1000 MHz = 64 GB/s.
- [A2] Pipeline depths are the RTL designer's estimate before synthesis; S6 synthesis confirms them.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First micro-architecture from the G3 architecture: 30 sub-blocks and 62 ports over seven blocks, production and pilot |
