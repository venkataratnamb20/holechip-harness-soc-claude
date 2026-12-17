# Micro-architecture specification: edge-llm-m2

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| EDGELLMM2-AP-MICROARCH-SPEC | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Product:** edge-llm-m2 NPU: the production die (DP-02 at 5,120 MACs and 1.0 GHz, ADR-0005, ADR-0006) and its Sky130 pilot tile on TTSKY27a (ADR-0001, ADR-0004)
**Inputs:** `docs/architecture-and-plan/architecture/architecture-spec.md` (EDGELLMM2-AP-ARCHITECTURE-SPEC, Block table), `isa.md` (EDGELLMM2-AP-ISA), `numerics.md` (EDGELLMM2-AP-NUMERICS), `docs/architecture-and-plan/micro-architecture/clock-reset.md`, `power-intent.md`

## 1. Scope

This document refines every block of the selected design point DP-02 into sub-blocks and frozen ports for S6 RTL. Each block has a production instance on the 16nm-class die and, except BLK-ddr-ctrl, a pilot instance in the 8x2 Sky130 tile; pilot sub-blocks and ports carry the suffix or prefix `pilot`/`p_`, run on `clk_pilot` and sit in the pilot die's single always-on domain `PD_PILOT` (`EDGELLMM2-AP-POWER-INTENT`, section 4). Clock names (`clk_npu`, `clk_pcie`, `clk_ref`, `clk_dfi`, `clk_osc`, `clk_tck`, `clk_pilot`) and power-domain names (`PD_AON`, `PD_NPU`, `PD_DDR`, `PD_PILOT`) were agreed first and are the same in `EDGELLMM2-AP-CLOCK-RESET` and `EDGELLMM2-AP-POWER-INTENT`.

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-mac-array | mac_cluster | 8 clusters of 10 x 64 PEs; each PE's 8 x 8 multiplier splits into two 4 x 8 products that share the activation and serve two adjacent output columns, with two INT32 output-stationary accumulators; an unsigned-byte activation mode for the two passes of UINT16 probabilities; clusters join as one 80 x 64 array for GEMM and CONV and run independently for GEMV | clk_npu | PD_NPU | REQ-PERF-001, REQ-PERF-002, REQ-PERF-003, REQ-NUM-001 |
| BLK-mac-array | operand_fe | Skew buffers for 80 activations, 64 weight bytes and 8 group scales per cycle into the array edges | clk_npu | PD_NPU | REQ-PERF-002 |
| BLK-mac-array | group_scale | Multiplies each group-of-32 partial sum by its UINT8 scale before accumulation, two pipeline stages | clk_npu | PD_NPU | REQ-NUM-002 |
| BLK-mac-array | requant | 31-bit multiplier, rounding shift and saturation on write-back; combines the two byte passes of the probability-value product | clk_npu | PD_NPU | REQ-NUM-001 |
| BLK-mac-array | mac_ctrl | Descriptor decode, tiling counters, `afmt` and `wfmt` select and cluster mode | clk_npu | PD_NPU | REQ-PERF-004 |
| BLK-mac-array | mac_slice_pilot | Pilot: 8 W4A8 MACs with 24-bit accumulators | clk_pilot | PD_PILOT | REQ-NUM-008, REQ-PERF-014 |
| BLK-nonlinear | softmax_eng | 128 lanes: max, base-2 exponent table with interpolation (Q30), per-lane running sums, row reciprocal with a one-step quotient correction, UINT16 output, causal mask by offset | clk_npu | PD_NPU | REQ-NUM-004 |
| BLK-nonlinear | norm_eng | RMSNorm (LayerNorm mode) with integer square root and Q16 reciprocal | clk_npu | PD_NPU | REQ-NUM-004 |
| BLK-nonlinear | act_eng | SiLU and GELU 256-entry tables and the SwiGLU gate multiply with its requantiser | clk_npu | PD_NPU | REQ-NUM-004 |
| BLK-nonlinear | eltwise_pool | Residual add with two UINT16 multipliers; max and average pooling up to 8 x 8 with a reciprocal table | clk_npu | PD_NPU | REQ-NUM-004, REQ-PERF-010 |
| BLK-nonlinear | rope_eng | RoPE rotation from the Q1.14 cos and sin rows in SRAM | clk_npu | PD_NPU | REQ-NUM-004 |
| BLK-nonlinear | nl_pilot | Pilot: softmax (UINT16, the production function with 128 lanes, so each of its at most 16 logits is its own lane), RMSNorm, SiLU, SwiGLU gate, residual add and RoPE at model width 16 | clk_pilot | PD_PILOT | REQ-NUM-004, REQ-PERF-014 |
| BLK-sram | sram_banks | 16 banks of 256 KiB, one 16-byte port each | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-sram | sram_xbar | Bank arbiter and port crossbar for the array operands, results, engines and DMA | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-sram | mbist | March C- memory self-test controller for the 16 banks | clk_npu | PD_NPU | REQ-MEM-004 |
| BLK-sram | latch_store_pilot | Pilot: 3,072-bit latch array for WL-18 activations and KV cache | clk_pilot | PD_PILOT | REQ-MEM-006 |
| BLK-sram | ff_scratch_pilot | Pilot: 256 flip-flops of scratch | clk_pilot | PD_PILOT | REQ-MEM-006 |
| BLK-dma | desc_queues | Load, compute and nonlinear queues with the tag scoreboard (SYNC) | clk_npu | PD_NPU | REQ-PERF-003 |
| BLK-dma | dma_engine | DRAM and SRAM transfers, weight and group-scale streaming, gather, reshape, RoPE table rows, context save and restore | clk_npu | PD_NPU | REQ-MEM-003, REQ-MEM-005 |
| BLK-dma | wstream_pilot | Pilot: weight-stream sequencer, one 8-bit word per clock from the bidirectional pins | clk_pilot | PD_PILOT | REQ-IF-006 |
| BLK-ddr-ctrl | ddr_port_arb | Three AXI slave ports (DMA first, then control core, then host) and asynchronous FIFOs to the controller | clk_npu | PD_DDR | REQ-MEM-002 |
| BLK-ddr-ctrl | ddr_ctrl | LPDDR4X controller for four 16-bit channels, refresh, self-refresh, training values kept for a power-gated restart | clk_dfi | PD_DDR | REQ-IF-003, REQ-MEM-001 |
| BLK-ddr-ctrl | ddr_phy | LPDDR4X PHY hard macro at 4266 MT/s; CKE and RESET_n pads with IO-retention latches | clk_dfi | PD_DDR | REQ-IF-003 |
| BLK-host-if | pcie_phy | PCIe Gen3 x4 PHY hard macro, trains at x4, x2 and x1 | clk_ref | PD_AON | REQ-IF-001 |
| BLK-host-if | pcie_ctrl | PCIe endpoint controller, configuration space, ASPM L1 and L1.2 | clk_pcie | PD_AON | REQ-IF-001 |
| BLK-host-if | pcie_bridge | AXI master into DRAM, BAR0 register path into BLK-ctrl, MSI generation | clk_npu | PD_AON | REQ-IF-001 |
| BLK-host-if | pcie_lpm | CLKREQ# and WAKE# handling while REFCLK is stopped in L1.2 | clk_osc | PD_AON | REQ-PWR-004 |
| BLK-host-if | pin_port_pilot | Pilot: Tiny Tapeout `ui`, `uo`, `uio` and `ena` pins, the pin-mode register and the scan test-mode multiplexer | clk_pilot | PD_PILOT | REQ-IF-005 |
| BLK-ctrl | ctrl_core | RISC-V control core with tightly coupled memories; fetches descriptor chains, advances the ring head and completion indices | clk_npu | PD_AON | REQ-PWR-002 |
| BLK-ctrl | otp_boot | Boot ROM, OTP key-hash fuses with their programming controller, signed-firmware check | clk_npu | PD_AON | REQ-SEC-001, REQ-SEC-002 |
| BLK-ctrl | csr_perf | Control and status registers of the register map and performance counters | clk_npu | PD_AON | REQ-DBG-001 |
| BLK-ctrl | clk_gen | NPU PLL locked to the reference clock; glitch-free divide-by-1 or 2 switch for the 0.5 GHz decode point; 16-slot pulse-swallowing throttle; integrated clock gates for D0-idle | clk_npu | PD_AON | REQ-CLK-001, REQ-REL-002, REQ-PWR-002 |
| BLK-ctrl | pwr_mgr | Power-state controller: PD_NPU and PD_DDR switch, isolation and IO-retention sequencing; thermal throttle loop; DVFS requests to clk_gen | clk_osc | PD_AON | REQ-PWR-001, REQ-PWR-003, REQ-PWR-004, REQ-REL-002 |
| BLK-ctrl | tsense | On-die thermal diode and 10-bit converter sampled every 1 ms | clk_osc | PD_AON | REQ-REL-002 |
| BLK-ctrl | jtag_tap | IEEE 1149.1 TAP, IDCODE, boundary scan and debug access | clk_tck | PD_AON | REQ-IF-004 |
| BLK-ctrl | cmd_fsm_pilot | Pilot: command decoder, P.MODE unlock sequence, sequencer and read-back multiplexer | clk_pilot | PD_PILOT | REQ-DBG-002, REQ-PERF-014 |

## 3. Ports

Ports are frozen at G4: a later change needs an ECO the user approves. Peer names the counterpart port in another block (`external` for a chip pin or a power-switch control net); every connection is listed from both ends with the same width and compatible directions.

| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-mac-array | desc_in | in | 512 | valid/ready | clk_npu | BLK-dma.mac_desc | GEMM, GEMV and CONV descriptors |
| BLK-mac-array | act_in | in | 640 | valid/ready | clk_npu | BLK-sram.act_out | 80 INT8 activations per cycle, or one byte of 80 UINT16 probabilities per pass |
| BLK-mac-array | wgt_in | in | 512 | valid/ready | clk_npu | BLK-sram.wgt_out | 64 INT8 weights or 128 packed INT4 weights per cycle |
| BLK-mac-array | scale_in | in | 64 | valid/ready | clk_npu | BLK-sram.scale_out | 8 UINT8 group scales per cycle (4 needed on average) |
| BLK-mac-array | wstream_in | in | 512 | valid/ready | clk_npu | BLK-dma.wstream_out | Streamed weights and group scales for GEMV |
| BLK-mac-array | res_out | out | 1024 | valid/ready | clk_npu | BLK-sram.res_in, BLK-nonlinear.mac_in | Requantised results, 128 bytes per cycle |
| BLK-mac-array | done | out | 16 | pulse | clk_npu | BLK-dma.mac_done | Completed descriptor tag |
| BLK-mac-array | apb_s | inout | 32 | APB | clk_npu | BLK-ctrl.apb_m | Register access |
| BLK-mac-array | p_ctl | in | 16 | wire | clk_pilot | BLK-ctrl.p_ctl | Pilot start, layer and mode controls |
| BLK-mac-array | p_act | in | 8 | valid/ready | clk_pilot | BLK-sram.p_rdata | Pilot activation byte |
| BLK-mac-array | p_wgt | in | 8 | valid/ready | clk_pilot | BLK-dma.p_wgt | Pilot weight byte, two INT4 values |
| BLK-mac-array | p_res | out | 8 | valid/ready | clk_pilot | BLK-sram.p_mac_wr | Pilot requantised result byte |
| BLK-mac-array | p_acc | out | 24 | wire | clk_pilot | BLK-ctrl.p_acc | Pilot accumulator for read-back |
| BLK-nonlinear | desc_in | in | 512 | valid/ready | clk_npu | BLK-dma.nl_desc | Nonlinear descriptors |
| BLK-nonlinear | x_in | in | 1024 | valid/ready | clk_npu | BLK-sram.nl_rd | Inputs from SRAM |
| BLK-nonlinear | mac_in | in | 1024 | valid/ready | clk_npu | BLK-mac-array.res_out | Inputs straight from the array (fused requantise and softmax) |
| BLK-nonlinear | y_out | out | 1024 | valid/ready | clk_npu | BLK-sram.nl_wr | Results to SRAM |
| BLK-nonlinear | done | out | 16 | pulse | clk_npu | BLK-dma.nl_done | Completed descriptor tag |
| BLK-nonlinear | apb_s | inout | 32 | APB | clk_npu | BLK-ctrl.apb_m | Register access and SiLU and GELU table writes |
| BLK-nonlinear | p_ctl | in | 16 | wire | clk_pilot | BLK-ctrl.p_ctl | Pilot start and function select |
| BLK-nonlinear | p_x | in | 8 | valid/ready | clk_pilot | BLK-sram.p_rdata | Pilot input byte |
| BLK-nonlinear | p_y | out | 8 | valid/ready | clk_pilot | BLK-sram.p_nl_wr | Pilot result byte |
| BLK-sram | act_out | out | 640 | valid/ready | clk_npu | BLK-mac-array.act_in | Activations to the array |
| BLK-sram | wgt_out | out | 512 | valid/ready | clk_npu | BLK-mac-array.wgt_in | Weights to the array |
| BLK-sram | scale_out | out | 64 | valid/ready | clk_npu | BLK-mac-array.scale_in | Group scales to the array |
| BLK-sram | res_in | in | 1024 | valid/ready | clk_npu | BLK-mac-array.res_out | Results from the array |
| BLK-sram | nl_rd | out | 1024 | valid/ready | clk_npu | BLK-nonlinear.x_in | Inputs to the engines |
| BLK-sram | nl_wr | in | 1024 | valid/ready | clk_npu | BLK-nonlinear.y_out | Results from the engines |
| BLK-sram | dma_axi | inout | 512 | AXI4 | clk_npu | BLK-dma.sram_axi | DMA port |
| BLK-sram | apb_s | inout | 32 | APB | clk_npu | BLK-ctrl.apb_m | Register access, bank enables and memory self-test |
| BLK-sram | p_ctl | in | 16 | wire | clk_pilot | BLK-ctrl.p_ctl | Pilot write strobes and source select |
| BLK-sram | p_addr | in | 9 | wire | clk_pilot | BLK-ctrl.p_addr | Pilot word address over 416 bytes of storage |
| BLK-sram | p_wdata | in | 8 | wire | clk_pilot | BLK-host-if.p_data | Pilot write data from the pins (P.LOADA) |
| BLK-sram | p_mac_wr | in | 8 | valid/ready | clk_pilot | BLK-mac-array.p_res | Pilot write data from the MAC slice |
| BLK-sram | p_nl_wr | in | 8 | valid/ready | clk_pilot | BLK-nonlinear.p_y | Pilot write data from the nonlinear units |
| BLK-sram | p_rdata | out | 8 | wire | clk_pilot | BLK-mac-array.p_act, BLK-nonlinear.p_x, BLK-ctrl.p_mem | Pilot read data, one cycle after the address |
| BLK-dma | axi_m | inout | 512 | AXI4 | clk_npu | BLK-ddr-ctrl.axi_dma | DRAM master port |
| BLK-dma | sram_axi | inout | 512 | AXI4 | clk_npu | BLK-sram.dma_axi | SRAM master port |
| BLK-dma | chain_in | in | 512 | valid/ready | clk_npu | BLK-ctrl.chain_out | Descriptors fetched by the control core |
| BLK-dma | mac_desc | out | 512 | valid/ready | clk_npu | BLK-mac-array.desc_in | Descriptors to the array |
| BLK-dma | nl_desc | out | 512 | valid/ready | clk_npu | BLK-nonlinear.desc_in | Descriptors to the engines |
| BLK-dma | wstream_out | out | 512 | valid/ready | clk_npu | BLK-mac-array.wstream_in | Weight stream to the array |
| BLK-dma | mac_done | in | 16 | pulse | clk_npu | BLK-mac-array.done | Array completion tags |
| BLK-dma | nl_done | in | 16 | pulse | clk_npu | BLK-nonlinear.done | Engine completion tags |
| BLK-dma | apb_s | inout | 32 | APB | clk_npu | BLK-ctrl.apb_m | Register access |
| BLK-dma | p_ctl | in | 16 | wire | clk_pilot | BLK-ctrl.p_ctl | Pilot weight-load start and count |
| BLK-dma | p_data | in | 8 | wire | clk_pilot | BLK-host-if.p_data | Pilot weight byte from the pins (P.LOADW) |
| BLK-dma | p_wgt | out | 8 | valid/ready | clk_pilot | BLK-mac-array.p_wgt | Pilot weight byte to the MAC slice |
| BLK-dma | p_status | out | 16 | wire | clk_pilot | BLK-ctrl.p_dma | Pilot weight-word count for read-back |
| BLK-ddr-ctrl | axi_dma | inout | 512 | AXI4 | clk_npu | BLK-dma.axi_m | DMA port, highest priority |
| BLK-ddr-ctrl | axi_host | inout | 128 | AXI4 | clk_npu | BLK-host-if.axi_m | Host port (model and firmware load) |
| BLK-ddr-ctrl | axi_ctrl | inout | 64 | AXI4 | clk_npu | BLK-ctrl.axi_m | Control-core port (descriptor fetch, context save) |
| BLK-ddr-ctrl | apb_s | inout | 32 | APB | clk_npu | BLK-ctrl.apb_m | Register access and training control |
| BLK-ddr-ctrl | sr_req | in | 1 | wire | clk_osc | BLK-ctrl.sr_req | Self-refresh request from the power manager |
| BLK-ddr-ctrl | sr_ack | out | 1 | wire | clk_osc | BLK-ctrl.sr_ack | Self-refresh acknowledge |
| BLK-ddr-ctrl | lpddr_dq | inout | 64 | LPDDR4X | clk_dfi | external | Data, four 16-bit channels |
| BLK-ddr-ctrl | lpddr_dqs | inout | 16 | LPDDR4X | clk_dfi | external | Data strobes, one differential pair per byte counted as two bits |
| BLK-ddr-ctrl | lpddr_dmi | inout | 8 | LPDDR4X | clk_dfi | external | Data mask and inversion, one per byte |
| BLK-ddr-ctrl | lpddr_ca | out | 24 | LPDDR4X | clk_dfi | external | Command and address, six bits per channel |
| BLK-ddr-ctrl | lpddr_ck | out | 8 | LPDDR4X | clk_dfi | external | Clock pairs, one per channel |
| BLK-ddr-ctrl | lpddr_cke | out | 4 | LPDDR4X | clk_dfi | external | Clock enable per channel; held low through IO retention while the DRAM self-refreshes |
| BLK-ddr-ctrl | lpddr_cs | out | 4 | LPDDR4X | clk_dfi | external | Chip select per channel |
| BLK-ddr-ctrl | lpddr_reset_n | out | 2 | LPDDR4X | clk_dfi | external | Reset per device; held high through IO retention |
| BLK-ddr-ctrl | lpddr_zq | inout | 1 | analog | async | external | Calibration resistor |
| BLK-host-if | pcie_rx | in | 4 | PCIe Gen3 | async | external | Receive lanes |
| BLK-host-if | pcie_tx | out | 4 | PCIe Gen3 | async | external | Transmit lanes |
| BLK-host-if | refclk | in | 1 | wire | async | external | 100 MHz PCIe reference clock from the M.2 connector |
| BLK-host-if | perst_n | in | 1 | wire | async | external | PCIe fundamental reset |
| BLK-host-if | clkreq_n | out | 1 | wire | clk_osc | external | CLKREQ# for L1.2 |
| BLK-host-if | pewake_n | out | 1 | wire | clk_osc | external | PCIe WAKE# to the host |
| BLK-host-if | axi_m | inout | 128 | AXI4 | clk_npu | BLK-ddr-ctrl.axi_host | Host DMA into module DRAM |
| BLK-host-if | csr_m | inout | 32 | APB | clk_npu | BLK-ctrl.csr_s | Host register access through BAR0, doorbells |
| BLK-host-if | apb_s | inout | 32 | APB | clk_npu | BLK-ctrl.apb_m | Link and MSI registers |
| BLK-host-if | msi_req | in | 1 | pulse | clk_npu | BLK-ctrl.irq_out | Interrupt request |
| BLK-host-if | pme_req | in | 1 | wire | clk_osc | BLK-ctrl.pme_req | Wake request (PME) from the power manager |
| BLK-host-if | l12_req | out | 1 | wire | clk_osc | BLK-ctrl.l12_req | Link in L1.2 (or leaving it) to the power manager |
| BLK-host-if | ui_in | in | 8 | wire | clk_pilot | external | Pilot command inputs: opcode and nibble; scan enable and scan in on ui[0] and ui[1] in test mode |
| BLK-host-if | uo_out | out | 8 | wire | clk_pilot | external | Pilot result and status outputs; scan out on uo[0] in test mode |
| BLK-host-if | uio_in | in | 8 | wire | clk_pilot | external | Pilot data port, input direction |
| BLK-host-if | uio_out | out | 8 | wire | clk_pilot | external | Pilot data port, read-back direction |
| BLK-host-if | uio_oe | out | 8 | wire | clk_pilot | external | Pilot data-port output enables |
| BLK-host-if | ena | in | 1 | wire | clk_pilot | external | Tiny Tapeout design enable: 1 whenever the design is powered (template `src/project.v`); low holds the tile idle |
| BLK-host-if | clk | in | 1 | wire | async | external | Pilot clock pin |
| BLK-host-if | rst_n | in | 1 | wire | async | external | Pilot reset pin |
| BLK-host-if | p_cmd | out | 8 | wire | clk_pilot | BLK-ctrl.p_cmd | Pilot command byte (ui after the test-mode multiplexer) |
| BLK-host-if | p_data | out | 8 | wire | clk_pilot | BLK-dma.p_data, BLK-sram.p_wdata | Pilot data byte from uio |
| BLK-host-if | p_rb | in | 8 | wire | clk_pilot | BLK-ctrl.p_rb | Pilot read-back and status byte to uo or uio |
| BLK-host-if | p_mode_wr | in | 3 | wire | clk_pilot | BLK-ctrl.p_mode_wr | Pilot pin-mode write from P.MODE: valid, data-port direction, test-mode entry |
| BLK-ctrl | axi_m | inout | 64 | AXI4 | clk_npu | BLK-ddr-ctrl.axi_ctrl | Control-core master: descriptor fetch, firmware load, context save |
| BLK-ctrl | csr_s | inout | 32 | APB | clk_npu | BLK-host-if.csr_m | Host access to the control registers |
| BLK-ctrl | apb_m | inout | 32 | APB | clk_npu | BLK-mac-array.apb_s, BLK-nonlinear.apb_s, BLK-sram.apb_s, BLK-dma.apb_s, BLK-ddr-ctrl.apb_s, BLK-host-if.apb_s | Register bus to every block |
| BLK-ctrl | chain_out | out | 512 | valid/ready | clk_npu | BLK-dma.chain_in | Descriptors to the queues |
| BLK-ctrl | irq_out | out | 1 | pulse | clk_npu | BLK-host-if.msi_req | Chain-complete interrupt |
| BLK-ctrl | sr_req | out | 1 | wire | clk_osc | BLK-ddr-ctrl.sr_req | Self-refresh request |
| BLK-ctrl | sr_ack | in | 1 | wire | clk_osc | BLK-ddr-ctrl.sr_ack | Self-refresh acknowledge |
| BLK-ctrl | pme_req | out | 1 | wire | clk_osc | BLK-host-if.pme_req | Wake request (PME) |
| BLK-ctrl | l12_req | in | 1 | wire | clk_osc | BLK-host-if.l12_req | Link L1.2 status |
| BLK-ctrl | pd_npu_en | out | 1 | wire | clk_osc | external | PD_NPU power-switch enable, to the switch cells of `constraints/upf/top.upf` |
| BLK-ctrl | pd_npu_iso | out | 1 | wire | clk_osc | external | PD_NPU isolation enable |
| BLK-ctrl | pd_ddr_en | out | 1 | wire | clk_osc | external | PD_DDR power-switch enable |
| BLK-ctrl | pd_ddr_iso | out | 1 | wire | clk_osc | external | PD_DDR isolation enable |
| BLK-ctrl | pd_ddr_ioret | out | 1 | wire | clk_osc | external | PD_DDR IO-retention enable for lpddr_cke and lpddr_reset_n |
| BLK-ctrl | jtag_tck | in | 1 | JTAG | async | external | Test clock |
| BLK-ctrl | jtag_tms | in | 1 | JTAG | clk_tck | external | Test mode select |
| BLK-ctrl | jtag_tdi | in | 1 | JTAG | clk_tck | external | Test data in |
| BLK-ctrl | jtag_tdo | out | 1 | JTAG | clk_tck | external | Test data out |
| BLK-ctrl | jtag_trst_n | in | 1 | JTAG | async | external | Test reset |
| BLK-ctrl | p_cmd | in | 8 | wire | clk_pilot | BLK-host-if.p_cmd | Pilot command byte |
| BLK-ctrl | p_rb | out | 8 | wire | clk_pilot | BLK-host-if.p_rb | Pilot read-back byte |
| BLK-ctrl | p_mode_wr | out | 3 | wire | clk_pilot | BLK-host-if.p_mode_wr | Pilot pin-mode write |
| BLK-ctrl | p_ctl | out | 16 | wire | clk_pilot | BLK-mac-array.p_ctl, BLK-nonlinear.p_ctl, BLK-sram.p_ctl, BLK-dma.p_ctl | Pilot sequencer controls to every block |
| BLK-ctrl | p_addr | out | 9 | wire | clk_pilot | BLK-sram.p_addr | Pilot storage address |
| BLK-ctrl | p_acc | in | 24 | wire | clk_pilot | BLK-mac-array.p_acc | Pilot accumulator for read-back |
| BLK-ctrl | p_mem | in | 8 | wire | clk_pilot | BLK-sram.p_rdata | Pilot storage word for read-back |
| BLK-ctrl | p_dma | in | 16 | wire | clk_pilot | BLK-dma.p_status | Pilot weight-word count for read-back |

## 4. Interfaces between blocks

- A valid/ready port transfers a word when both are high on the same rising edge of its clock; no ready may depend combinationally on its own valid. A pulse port carries a one-cycle event; a wire port is a level sampled every cycle. An `inout` bus port (AXI4, APB) is the whole bus, request and response channels together.
- **Operand ports.** The array's operand ports carry 148 bytes per cycle at either rate: `act_in` 80 bytes (80 INT8 activations, or one byte of 80 UINT16 probabilities per pass), `wgt_in` 64 bytes (64 INT8 weights, or 128 INT4 weights that the 64 columns split into 128 outputs), and 4 of the 8 bytes of `scale_in` (128 group scales every 32 cycles) [A1]. At the W4A8 rate a PE's two 4 x 8 products share one activation and use the two weights of one byte, so the double rate needs no more operand bytes than INT8 x INT8 [A1]. The previous revision's single 1,024-bit port (128 bytes) fed neither INT8 x INT8 (144 bytes for an 80 x 64 array) nor the W4A8 rate.
- **Memory system.** BLK-ddr-ctrl has one AXI port per master (DMA 512 bits, host 128, control core 64); there is no separate crossbar block. Registers sit on one 32-bit register bus from BLK-ctrl (`apb_m`) to every block; the host reaches the control registers through `csr_m` and BLK-ctrl forwards other blocks' windows onto `apb_m`.
- **Crossings.** Every connection joins two ports on the same clock; each block synchronises a foreign clock inside it, and every such crossing is a row of `EDGELLMM2-AP-CLOCK-RESET`. The pilot has one clock and no crossing.
- **Power.** The outputs of PD_NPU and PD_DDR into PD_AON are clamped while their domain is off; `lpddr_cke` and `lpddr_reset_n` are held by IO-retention cells so the DRAM keeps self-refreshing (`EDGELLMM2-AP-POWER-INTENT`). The power-switch, isolation and retention controls leave BLK-ctrl as `external` nets to the cells the UPF inserts.
- **Pilot test mode.** P.MODE writes the pin-mode register in `pin_port_pilot` through `p_mode_wr`; after the two-command unlock sequence of `EDGELLMM2-AP-DFT-PLAN` the register's TEST_MODE bit routes `ui[0]` to scan enable, `ui[1]` to scan in and the chain end to `uo[0]` until `rst_n` (`EDGELLMM2-AP-DFT-PLAN`). The register is not on the scan chain, so shifting cannot leave test mode. `ena` low holds the tile idle and blocks pin commands.

## 5. Clocking, timing and area notes

- **DVFS and throttle.** `clk_gen` divides the PLL's 1000 MHz by 1 or 2 through a glitch-free switch (two flip-flops per leg, switching on the low phase) for the 0.5 GHz decode point of the frozen DVFS table, and swallows k of every 16 pulses (k = 0 to 12) for the stepped throttle of REQ-REL-002; `pwr_mgr` raises k by one per millisecond while the junction is above the limit and lowers it after the hysteresis (`EDGELLMM2-AP-CLOCK-RESET`, `EDGELLMM2-AP-REGISTER-MAP`) [A2]. Swallowing pulses keeps every clock edge at the 1.0 GHz timing, so throttling needs no other timing corner.
- The production array closes timing at the 1000 MHz NPU clock of REQ-CLK-001 [S1] with a register stage per PE row, two stages in the group-scale and requantiser path and two in the accumulator update [A3]; RISK-023 tracks it and VP-047 proves it by STA.
- The pilot closes timing at the 20 MHz target of REQ-CLK-002 [S1]: the 24-bit accumulate and the table lookups fit one cycle in sky130_fd_sc_hd [A3].
- Areas and power per block are in `EDGELLMM2-AP-BLOCK-BUDGET`.

## 6. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | micro-architecture, ports | 2026-12-17 | 36 sub-blocks and 115 ports over seven blocks; every Peer names the port back with the same width and a compatible direction; operand ports sized for 148 bytes per cycle at both rates; LPDDR4X CKE, CS, RESET_n, DMI and ZQ pins and the Tiny Tapeout `ena` pin added |
| chief-architect | micro-architecture, ports | 2026-12-17 | Checked against the frozen Block table, the W4A8 rate of ADR-0002, the power states (PD_DDR gated with IO retention in D3hot-standby) and the DVFS table; no block or requirement left without a sub-block |

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (EDGELLMM2-PR-SRS, frozen): REQ-CLK-001 (1.0 GHz), REQ-CLK-002 (20 MHz), REQ-MEM-002 (34.1 GB/s), REQ-IF-005 (8 input, 8 output and 8 bidirectional pins), REQ-IF-006 (one 8-bit word per clock), REQ-REL-002 (105 °C).

## Assumptions

- [A1] Operand bytes per cycle for the 80 x 64 array: 80 activations x 1 byte = 80; 64 columns x 1 byte of weights = 64 (two INT4 weights per byte in W4A8 mode); 128 output columns x 1 scale ÷ 32 cycles of a group = 4. Total 148 bytes; `act_in` 640 bits, `wgt_in` 512 bits, `scale_in` 64 bits; 512-bit stream and AXI ports carry 64 bytes per cycle, 64 GB/s at 1000 MHz, above the 34.1 GB/s DRAM peak [S1].
- [A2] Throttle steps of 1/16 of 1000 MHz down to 4/16 (250 MHz average); one step per 1 ms sample of `tsense`; hysteresis 3 °C. The RTL designer's choice; S6 confirms the PLL and switch cells.
- [A3] Pipeline depths are the RTL designer's estimate before synthesis; S6 synthesis confirms them.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First micro-architecture from the G3 architecture: 30 sub-blocks and 62 ports over seven blocks, production and pilot |
| 0.2 | 2026-12-17 | rtl-designer | DP-02 at 5,120 MACs; Peer column; operand ports of 148 bytes per cycle for INT8 and W4A8; multi-port DDR controller in its own power domain with IO retention; LPDDR4X CKE, CS, RESET_n, DMI and ZQ pins; Tiny Tapeout `ena`; clock generator for DVFS and throttle; thermal sensor; P.MODE path and scan test mode; register bus to every block; pilot sub-blocks in PD_PILOT; sign-off table |
