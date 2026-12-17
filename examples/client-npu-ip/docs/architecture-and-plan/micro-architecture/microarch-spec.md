# CN-4K micro-architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-MICROARCH-SPEC | 0.2 | Draft | 2026-12-17 | rtl-designer |

**Product:** CN-4K licensable client NPU IP core (DP-01) and its 4x2 Sky130 pilot tile (DP-51, ADR-0001, ADR-0007)
**Inputs:** CLIENTNPUIP-AP-ARCHITECTURE-SPEC (Block table), CLIENTNPUIP-AP-ISA, CLIENTNPUIP-AP-NUMERICS, CLIENTNPUIP-AP-CLOCK-RESET, CLIENTNPUIP-AP-POWER-INTENT, CLIENTNPUIP-PR-INTERFACES, ADR-0006, ADR-0008

## 1. Scope

- This document refines DP-01 of the architecture spec into sub-blocks and frozen ports for S6 RTL, and the pilot slice DP-51 into the sub-blocks the 4x2 tile builds.
- **Clocks** (CLIENTNPUIP-AP-CLOCK-RESET):
  - production sub-blocks run on clk_core (1.25 GHz, SPEC-070) or clk_fabric (1.0 GHz);
  - BLK-pmu runs on clk_aon, except its always-on AXI4-Lite front end, which runs on clk_fabric;
  - pilot sub-blocks run on clk_pilot (50 MHz, REQ-CLK-002) and clk_spi.
- **Power domains.** Every block sits in one production power domain; three blocks also have a pilot sub-block in the pilot die's domain (CLIENTNPUIP-AP-POWER-INTENT).

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-mac-array | pe_grid | 64x64 weight-stationary array of 256 tiles of 4x4 PEs with 9 x 9-bit multipliers: INT8, W4A8 at two products per PE, W4A16 as two byte products at the INT8 rate, FP16 at half rate (PE pairs share a binary32 adder), 16-bit attention operands in four byte passes; INT32 tile accumulators; shadow weight registers loaded over the 1024-bit weight path | clk_core | PD_CORE | REQ-PERF-001, REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-NUM-004, REQ-CLK-001 |
| BLK-mac-array | readout | 64 read-out lanes: 48-bit accumulation across K tiles in a 64 KiB dual-port accumulator SRAM, group-scale multiply (one 15-bit scale per 128 weights), per-channel multiplier and shift from the REQUANT table, rounding, ReLU clamp and INT8 or INT16 output | clk_core | PD_CORE | REQ-NUM-001, REQ-NUM-003, REQ-NUM-005, REQ-NUM-006, REQ-PROC-002 |
| BLK-mac-array | array_ctrl | GEMM, GEMM.I16, CONV and REQUANT descriptor decode, im2col read addressing for CONV, weight preload into the shadow registers, skew sequencing, idle and event flags | clk_core | PD_CORE | REQ-PERF-001, REQ-PERF-009 |
| BLK-mac-array | pilot_tile | Pilot only: one 4x4 PE tile with 24-bit accumulators and one time-multiplexed requantiser whose 16 x 16 multiplier BLK-nonlinear's pilot unit shares through a 16-bit input multiplexer pair (ADR-0007) | clk_pilot | PD_PILOT | REQ-PERF-012, REQ-NUM-001, REQ-NUM-002 |
| BLK-nonlinear | softmax_norm | Fixed-point softmax on INT8 or INT16 logits to UINT8 or UINT16 probabilities with a causal valid length per row; RMSNorm (INT8, INT16) and LayerNorm on 64-element vectors | clk_core | PD_CORE | REQ-NUM-008, REQ-NUM-007 |
| BLK-nonlinear | act_lut | Four 256-entry INT8 activation tables (GELU, SiLU, sigmoid, tanh), the 513-entry interpolated INT16 SiLU table, and their loader | clk_core | PD_CORE | REQ-NUM-009 |
| BLK-nonlinear | rope_eltwise | RoPE (INT8 and INT16 tables), residual add and gated multiply with 16-bit multipliers, depthwise multiply-accumulate over a window, max and average pooling; idle and event flags | clk_core | PD_CORE | REQ-NUM-005, REQ-NUM-009, REQ-PERF-006, REQ-PERF-009 |
| BLK-nonlinear | pilot_nl | Pilot only: reduced softmax and RMSNorm on rows of at most 16 elements, using the requantiser's multiplier of BLK-mac-array (ADR-0007) | clk_pilot | PD_PILOT | REQ-NUM-008 |
| BLK-sram | banks | 1984 KiB in 16 banks (15 of 128 KiB and one of 64 KiB) of 16 bytes per cycle each | clk_core | PD_CORE | REQ-MEM-001, REQ-MEM-002, REQ-PROC-002 |
| BLK-sram | xbar | Crossbar of 256 bytes per cycle with fixed-priority arbitration between the array, non-GEMM and DMA ports; idle flag | clk_core | PD_CORE | REQ-MEM-001, REQ-MEM-004 |
| BLK-ret-sram | ret_bank | 64 KiB retained bank holding firmware, descriptors and saved context; retention mode keeps the array powered with the periphery off | clk_fabric | PD_RET | REQ-PWR-004, REQ-MEM-001, REQ-PROC-002 |
| BLK-ret-sram | ret_port | Two-port arbiter: the control core's 64-bit fetch and data port first, the DMA's 256-bit firmware write port second | clk_fabric | PD_RET | REQ-SEC-003 |
| BLK-dma | desc_fetch | Descriptor ring fetch per context from system memory into BLK-ctrl's queue | clk_fabric | PD_CORE | REQ-MEM-004, REQ-SEC-001 |
| BLK-dma | axi_mgr | Two 256-bit AXI4 managers with read and write buffers | clk_fabric | PD_CORE | REQ-IF-001, REQ-MEM-003 |
| BLK-dma | window_chk | Per-context base and limit check on every address, with the window lock | clk_fabric | PD_CORE | REQ-SEC-002 |
| BLK-dma | fw_copy | FW.BOOT engine: copies the authenticated firmware image from system memory into BLK-ret-sram | clk_fabric | PD_CORE | REQ-SEC-003 |
| BLK-dma | dma_csr | Window, lock and AXI configuration registers, reached through BLK-ctrl | clk_fabric | PD_CORE | REQ-SEC-002, REQ-IF-002 |
| BLK-dma | sram_if | Asynchronous FIFOs and the SRAM port on the core clock; idle and transfer-event flags | clk_core | PD_CORE | REQ-MEM-004 |
| BLK-ctrl | rv32_core | RV32IMC control processor fetching from BLK-ret-sram; released from reset by BLK-pmu only after an authenticated firmware copy | clk_fabric | PD_CORE | REQ-SEC-001, REQ-SEC-003 |
| BLK-ctrl | csr | Control registers (rings, heads, completions, errors, core number) behind the register port that BLK-pmu forwards; forwards BLK-dma's registers | clk_fabric | PD_CORE | REQ-IF-002 |
| BLK-ctrl | irq_ctrl | Per-context completion and error interrupts | clk_fabric | PD_CORE | REQ-IF-003 |
| BLK-ctrl | evt | Cluster event outputs and inputs for EVT.SIGNAL and EVT.WAIT, and the core-number strap (four-core configuration) | clk_fabric | PD_CORE | REQ-PERF-011 |
| BLK-ctrl | dispatch | Descriptor queues into BLK-mac-array and BLK-nonlinear, completion collection, idle and event flags | clk_core | PD_CORE | REQ-SEC-001 |
| BLK-pmu | aon_axil | Always-on AXI4-Lite subordinate: decodes the doorbells and the power and firmware registers, forwards every other register access to BLK-ctrl, and returns an error response at once while PD_CORE is off | clk_fabric | PD_AON | REQ-IF-002, REQ-IF-004, REQ-SEC-003 |
| BLK-pmu | pstate_fsm | D0-active, D0-idle, Retention and Off sequencer with the request and acknowledge handshake; releases the control core after the firmware copy | clk_aon | PD_AON | REQ-PWR-005, REQ-IF-004 |
| BLK-pmu | cg_ctrl | Per-block clock-gate enables from idle flags | clk_aon | PD_AON | REQ-CLK-003, REQ-PWR-003 |
| BLK-pmu | pwr_ctrl | Isolation, power-switch and retention-mode controls | clk_aon | PD_AON | REQ-PWR-004 |
| BLK-pmu | wake_latch | Latches a doorbell or a power request while PD_CORE is off and starts the wake sequence | clk_aon | PD_AON | REQ-IF-004 |
| BLK-debug | counters | Per-context cycle, MAC, stall and byte counters with a 64-bit snapshot taken in one cycle | clk_core | PD_CORE | REQ-DBG-001 |
| BLK-debug | apb_if | APB4 subordinate | clk_fabric | PD_CORE | REQ-DBG-001 |
| BLK-pilot-io | spi_if | SPI mode 0 shift register and command decoder | clk_spi | PD_PILOT | REQ-IF-006, REQ-DBG-002 |
| BLK-pilot-io | cmd_sync | Handshake synchroniser from clk_spi to clk_pilot | clk_pilot | PD_PILOT | REQ-IF-006 |
| BLK-pilot-io | stream_io | 8-bit operand stream in and result stream out with valid, ready, busy and error flags | clk_pilot | PD_PILOT | REQ-IF-005, REQ-MEM-005 |
| BLK-pilot-io | skew_regs | 192 bits of operand skew registers for the 4x4 tile | clk_pilot | PD_PILOT | REQ-MEM-005 |
| BLK-pilot-io | pilot_csr | Pilot registers, including the non-GEMM parameters and the accumulator read-back | clk_pilot | PD_PILOT | REQ-DBG-002 |

## 3. Ports

Ports are frozen at G4: a later change needs an ECO the user approves. Peer names the counterpart port of another block; `external` leaves the core (the integrator's SoC, or a Tiny Tapeout pin).

| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-mac-array | desc_in | in | 512 | valid/ready | clk_core | BLK-ctrl.desc_mac | GEMM, GEMM.I16, CONV and REQUANT descriptors |
| BLK-mac-array | act_rd | in | 1024 | valid/ready | clk_core | BLK-sram.mac_act_rd | 64 activations of up to 16 bits |
| BLK-mac-array | wgt_rd | in | 1024 | valid/ready | clk_core | BLK-sram.mac_wgt_rd | Weight-load path: 128 bytes per cycle into the shadow registers |
| BLK-mac-array | res_wr | out | 2048 | valid/ready | clk_core | BLK-sram.mac_res_wr | 64 read-out results of up to 32 bits |
| BLK-mac-array | done | out | 1 | pulse | clk_core | BLK-ctrl.done_in | Descriptor complete |
| BLK-mac-array | idle | out | 1 | wire | clk_core | BLK-pmu.idle_in | Block idle (clamped to 1 while PD_CORE is off) |
| BLK-mac-array | cg_en | in | 1 | wire | async | BLK-pmu.cg_en | Clock-gate enable, synchronised to clk_core inside the block |
| BLK-mac-array | events | out | 4 | wire | clk_core | BLK-debug.events | Busy, stall, MAC-issue and weight-load events |
| BLK-mac-array | pilot_wgt_in | in | 8 | valid/ready | clk_pilot | BLK-pilot-io.tile_wgt | Pilot weight byte |
| BLK-mac-array | pilot_act_in | in | 8 | valid/ready | clk_pilot | BLK-pilot-io.tile_act | Pilot activation byte |
| BLK-mac-array | pilot_res_out | out | 8 | valid/ready | clk_pilot | BLK-pilot-io.tile_res | Pilot requantised result byte |
| BLK-mac-array | pilot_cfg | in | 24 | wire | clk_pilot | BLK-pilot-io.tile_cfg | INT4-weight mode, ReLU, 16-bit multiplier, 5-bit shift and run strobe |
| BLK-mac-array | pilot_acc_sel | in | 4 | wire | clk_pilot | BLK-pilot-io.acc_sel | PE whose accumulator is read back |
| BLK-mac-array | pilot_acc_rd | out | 24 | wire | clk_pilot | BLK-pilot-io.acc_rd | Selected 24-bit accumulator |
| BLK-mac-array | pilot_mul_req | in | 32 | valid/ready | clk_pilot | BLK-nonlinear.pilot_mul_req | Two 16-bit operands for the shared multiplier (ADR-0007) |
| BLK-mac-array | pilot_mul_rsp | out | 32 | wire | clk_pilot | BLK-nonlinear.pilot_mul_rsp | Product of the shared multiplier |
| BLK-nonlinear | desc_in | in | 512 | valid/ready | clk_core | BLK-ctrl.desc_nl | SOFTMAX, NORM, ACT, ROPE, ELTWISE, POOL and LUT.LOAD descriptors |
| BLK-nonlinear | x_rd | in | 1024 | valid/ready | clk_core | BLK-sram.nl_rd | 64 inputs of up to 16 bits |
| BLK-nonlinear | y_wr | out | 1024 | valid/ready | clk_core | BLK-sram.nl_wr | 64 results of up to 16 bits |
| BLK-nonlinear | done | out | 1 | pulse | clk_core | BLK-ctrl.done_in | Descriptor complete |
| BLK-nonlinear | idle | out | 1 | wire | clk_core | BLK-pmu.idle_in | Block idle (clamped to 1 while PD_CORE is off) |
| BLK-nonlinear | cg_en | in | 1 | wire | async | BLK-pmu.cg_en | Clock-gate enable, synchronised to clk_core inside the block |
| BLK-nonlinear | events | out | 4 | wire | clk_core | BLK-debug.events | Busy, stall, element and table-load events |
| BLK-nonlinear | pilot_x_in | in | 8 | valid/ready | clk_pilot | BLK-pilot-io.nl_x | Pilot row element or RMSNorm gain |
| BLK-nonlinear | pilot_y_out | out | 8 | valid/ready | clk_pilot | BLK-pilot-io.nl_y | Pilot result element |
| BLK-nonlinear | pilot_cfg | in | 22 | wire | clk_pilot | BLK-pilot-io.nl_cfg | Operator select, row length (5 bits) and the 16-bit NL_PARAM fields |
| BLK-nonlinear | pilot_mul_req | out | 32 | valid/ready | clk_pilot | BLK-mac-array.pilot_mul_req | Operands for the shared multiplier |
| BLK-nonlinear | pilot_mul_rsp | in | 32 | wire | clk_pilot | BLK-mac-array.pilot_mul_rsp | Product from the shared multiplier |
| BLK-sram | mac_act_rd | out | 1024 | valid/ready | clk_core | BLK-mac-array.act_rd | Activation read port |
| BLK-sram | mac_wgt_rd | out | 1024 | valid/ready | clk_core | BLK-mac-array.wgt_rd | Weight read port |
| BLK-sram | mac_res_wr | in | 2048 | valid/ready | clk_core | BLK-mac-array.res_wr | Result write port |
| BLK-sram | nl_rd | out | 1024 | valid/ready | clk_core | BLK-nonlinear.x_rd | Non-GEMM read port |
| BLK-sram | nl_wr | in | 1024 | valid/ready | clk_core | BLK-nonlinear.y_wr | Non-GEMM write port |
| BLK-sram | dma_wr | in | 256 | valid/ready | clk_core | BLK-dma.sram_wr | DMA write port |
| BLK-sram | dma_rd | out | 256 | valid/ready | clk_core | BLK-dma.sram_rd | DMA read port |
| BLK-sram | idle | out | 1 | wire | clk_core | BLK-pmu.idle_in | No port active (clamped to 1 while PD_CORE is off) |
| BLK-sram | cg_en | in | 1 | wire | async | BLK-pmu.cg_en | Clock-gate enable, synchronised to clk_core inside the block |
| BLK-ret-sram | cpu_req | in | 89 | valid/ready | clk_fabric | BLK-ctrl.ret_req | 64-bit write data, 16-bit byte address, 8 byte strobes and a write flag |
| BLK-ret-sram | cpu_rsp | out | 64 | valid/ready | clk_fabric | BLK-ctrl.ret_rsp | 64-bit read data |
| BLK-ret-sram | dma_wr | in | 272 | valid/ready | clk_fabric | BLK-dma.fw_wr | 256-bit firmware write data and its 16-bit byte address |
| BLK-ret-sram | ret_ctrl | in | 2 | wire | async | BLK-pmu.ret_ctrl | Retention mode and periphery off (quasi-static) |
| BLK-dma | axi_m0 | inout | 256 | AXI4 | clk_fabric | external | Manager 0: weight streaming |
| BLK-dma | axi_m1 | inout | 256 | AXI4 | clk_fabric | external | Manager 1: activations, KV cache, descriptors, firmware and logits |
| BLK-dma | desc_q | in | 512 | valid/ready | clk_fabric | BLK-ctrl.desc_dma | DMA descriptors |
| BLK-dma | ring_data | out | 512 | valid/ready | clk_fabric | BLK-ctrl.ring_in | Descriptors fetched from the context rings |
| BLK-dma | sram_wr | out | 256 | valid/ready | clk_core | BLK-sram.dma_wr | Data into BLK-sram |
| BLK-dma | sram_rd | in | 256 | valid/ready | clk_core | BLK-sram.dma_rd | Data from BLK-sram |
| BLK-dma | fw_wr | out | 272 | valid/ready | clk_fabric | BLK-ret-sram.dma_wr | Firmware image into the retained bank |
| BLK-dma | fw_cmd | in | 96 | valid/ready | clk_fabric | BLK-pmu.fw_cmd | FW.BOOT: 64-bit image base and 32-bit length |
| BLK-dma | fw_done | out | 1 | pulse | clk_fabric | BLK-pmu.fw_done_in | Firmware copy complete |
| BLK-dma | win_err | out | 2 | wire | clk_fabric | BLK-ctrl.win_err_in | Per-context window violation |
| BLK-dma | csr_req | in | 49 | valid/ready | clk_fabric | BLK-ctrl.dma_csr_req | Register access: 16-bit offset, 32-bit data, write flag |
| BLK-dma | csr_rsp | out | 33 | valid/ready | clk_fabric | BLK-ctrl.dma_csr_rsp | Register read data and an error flag |
| BLK-dma | idle | out | 1 | wire | clk_core | BLK-pmu.idle_in | No transfer in flight on either clock (clamped to 1 while PD_CORE is off) |
| BLK-dma | cg_en | in | 1 | wire | async | BLK-pmu.cg_en | Clock-gate enable, synchronised to clk_core inside the block |
| BLK-dma | events | out | 4 | wire | clk_core | BLK-debug.events | Read bytes, write bytes, stall and window-error events, counted at the SRAM side |
| BLK-ctrl | csr_in | in | 49 | valid/ready | clk_fabric | BLK-pmu.csr_fwd | Forwarded register access: 16-bit offset, 32-bit data, write flag |
| BLK-ctrl | csr_rsp | out | 33 | valid/ready | clk_fabric | BLK-pmu.csr_rsp_in | Register read data and an error flag |
| BLK-ctrl | doorbell_in | in | 2 | pulse | clk_fabric | BLK-pmu.doorbell_out | Doorbell per context, after the always-on decode |
| BLK-ctrl | cpu_rst_n | in | 1 | wire | clk_fabric | BLK-pmu.cpu_rst_n | Control-core reset release after the authenticated firmware copy |
| BLK-ctrl | irq | out | 2 | wire | clk_fabric | external | Level interrupt per context |
| BLK-ctrl | desc_mac | out | 512 | valid/ready | clk_core | BLK-mac-array.desc_in | Descriptor queue to the array |
| BLK-ctrl | desc_nl | out | 512 | valid/ready | clk_core | BLK-nonlinear.desc_in | Descriptor queue to the non-GEMM unit |
| BLK-ctrl | desc_dma | out | 512 | valid/ready | clk_fabric | BLK-dma.desc_q | Descriptor queue to the DMA |
| BLK-ctrl | ring_in | in | 512 | valid/ready | clk_fabric | BLK-dma.ring_data | Descriptors fetched from the rings |
| BLK-ctrl | done_in | in | 2 | pulse | clk_core | BLK-mac-array.done, BLK-nonlinear.done | Completions |
| BLK-ctrl | win_err_in | in | 2 | wire | clk_fabric | BLK-dma.win_err | Window violations |
| BLK-ctrl | ret_req | out | 89 | valid/ready | clk_fabric | BLK-ret-sram.cpu_req | Instruction fetch, loads and stores into the retained bank |
| BLK-ctrl | ret_rsp | in | 64 | valid/ready | clk_fabric | BLK-ret-sram.cpu_rsp | Read data from the retained bank |
| BLK-ctrl | dma_csr_req | out | 49 | valid/ready | clk_fabric | BLK-dma.csr_req | Forwarded access to BLK-dma's registers |
| BLK-ctrl | dma_csr_rsp | in | 33 | valid/ready | clk_fabric | BLK-dma.csr_rsp | BLK-dma's register response |
| BLK-ctrl | evt_out | out | 4 | wire | clk_fabric | external | Cluster event outputs to the other cores (EVT.SIGNAL) |
| BLK-ctrl | evt_in | in | 4 | wire | async | external | Cluster event inputs from the other cores, 2-flop synchronised (EVT.WAIT) |
| BLK-ctrl | core_id | in | 2 | wire | async | external | Core-number strap (static) |
| BLK-ctrl | idle | out | 1 | wire | clk_core | BLK-pmu.idle_in | Queues empty (clamped to 1 while PD_CORE is off) |
| BLK-ctrl | cg_en | in | 1 | wire | async | BLK-pmu.cg_en | Clock-gate enable, synchronised to clk_core inside the block |
| BLK-ctrl | events | out | 4 | wire | clk_core | BLK-debug.events | Dispatch, completion, context-switch and error events |
| BLK-pmu | axil_s | inout | 32 | AXI4-Lite | clk_fabric | external | Host and root-of-trust register port (always on) |
| BLK-pmu | pwr_req | in | 2 | req/ack | async | external | SoC power-state request, 2-flop synchronised on clk_aon |
| BLK-pmu | pwr_ack | out | 2 | req/ack | clk_aon | external | Acknowledge to the SoC power controller |
| BLK-pmu | pwr_state | out | 2 | wire | clk_aon | external | Current state to the SoC |
| BLK-pmu | iso_en | out | 2 | wire | clk_aon | external | Isolation enables of PD_CORE and PD_RET |
| BLK-pmu | sw_en | out | 2 | wire | clk_aon | external | Power-switch enables of PD_CORE and PD_RET |
| BLK-pmu | ret_ctrl | out | 2 | wire | clk_aon | BLK-ret-sram.ret_ctrl | Retention mode and periphery off of the retained bank |
| BLK-pmu | cg_en | out | 6 | wire | clk_aon | BLK-mac-array.cg_en, BLK-nonlinear.cg_en, BLK-sram.cg_en, BLK-dma.cg_en, BLK-ctrl.cg_en, BLK-debug.cg_en | Per-block clock-gate enables |
| BLK-pmu | idle_in | in | 6 | wire | clk_core | BLK-mac-array.idle, BLK-nonlinear.idle, BLK-sram.idle, BLK-dma.idle, BLK-ctrl.idle, BLK-debug.idle | Per-block idle flags, 2-flop synchronised on clk_aon |
| BLK-pmu | csr_fwd | out | 49 | valid/ready | clk_fabric | BLK-ctrl.csr_in | Register accesses outside BLK-pmu's own range |
| BLK-pmu | csr_rsp_in | in | 33 | valid/ready | clk_fabric | BLK-ctrl.csr_rsp | Response to a forwarded access |
| BLK-pmu | doorbell_out | out | 2 | pulse | clk_fabric | BLK-ctrl.doorbell_in | Doorbell per context once PD_CORE is on |
| BLK-pmu | fw_cmd | out | 96 | valid/ready | clk_fabric | BLK-dma.fw_cmd | FW_BASE and FW_LEN when FW_BOOT is written with FW_AUTH set |
| BLK-pmu | fw_done_in | in | 1 | pulse | clk_fabric | BLK-dma.fw_done | Firmware copy complete |
| BLK-pmu | cpu_rst_n | out | 1 | wire | clk_fabric | BLK-ctrl.cpu_rst_n | Releases the control core after the copy, only with FW_AUTH set |
| BLK-debug | apb_s | inout | 32 | APB4 | clk_fabric | external | Debug and counter register port |
| BLK-debug | events | in | 16 | wire | clk_core | BLK-mac-array.events, BLK-nonlinear.events, BLK-dma.events, BLK-ctrl.events | Events of the four active blocks |
| BLK-debug | idle | out | 1 | wire | clk_core | BLK-pmu.idle_in | No snapshot or APB4 access pending (clamped to 1 while PD_CORE is off) |
| BLK-debug | cg_en | in | 1 | wire | async | BLK-pmu.cg_en | Clock-gate enable, synchronised to clk_core inside the block |
| BLK-pilot-io | ui_in | in | 8 | valid-strobe | clk_pilot | external | Operand stream in (Tiny Tapeout ui_in) |
| BLK-pilot-io | uo_out | out | 8 | valid-strobe | clk_pilot | external | Result stream out (Tiny Tapeout uo_out) |
| BLK-pilot-io | spi_sck | in | 1 | SPI mode 0 | async | external | SPI clock (uio[0]) |
| BLK-pilot-io | spi_cs_n | in | 1 | SPI mode 0 | async | external | SPI chip select (uio[1]) |
| BLK-pilot-io | spi_mosi | in | 1 | SPI mode 0 | clk_spi | external | Command and data (uio[2]) |
| BLK-pilot-io | spi_miso | out | 1 | SPI mode 0 | clk_spi | external | Read-back data (uio[3]) |
| BLK-pilot-io | hs_flags | inout | 4 | wire | clk_pilot | external | Stream valid, ready, busy and error (uio[7:4]) |
| BLK-pilot-io | clk | in | 1 | wire | async | external | Tiny Tapeout clock pin |
| BLK-pilot-io | rst_n | in | 1 | wire | async | external | Tiny Tapeout reset pin |
| BLK-pilot-io | tile_wgt | out | 8 | valid/ready | clk_pilot | BLK-mac-array.pilot_wgt_in | Weight byte to the pilot tile |
| BLK-pilot-io | tile_act | out | 8 | valid/ready | clk_pilot | BLK-mac-array.pilot_act_in | Skewed activation byte to the pilot tile |
| BLK-pilot-io | tile_res | in | 8 | valid/ready | clk_pilot | BLK-mac-array.pilot_res_out | Result byte from the pilot tile |
| BLK-pilot-io | tile_cfg | out | 24 | wire | clk_pilot | BLK-mac-array.pilot_cfg | CFG, REQ_MULT and REQ_SHIFT registers and the run strobe |
| BLK-pilot-io | acc_sel | out | 4 | wire | clk_pilot | BLK-mac-array.pilot_acc_sel | ACC_SEL register |
| BLK-pilot-io | acc_rd | in | 24 | wire | clk_pilot | BLK-mac-array.pilot_acc_rd | Accumulator for ACC_DATA |
| BLK-pilot-io | nl_x | out | 8 | valid/ready | clk_pilot | BLK-nonlinear.pilot_x_in | Row element or gain to the pilot's non-GEMM unit |
| BLK-pilot-io | nl_y | in | 8 | valid/ready | clk_pilot | BLK-nonlinear.pilot_y_out | Result element from the pilot's non-GEMM unit |
| BLK-pilot-io | nl_cfg | out | 22 | wire | clk_pilot | BLK-nonlinear.pilot_cfg | CFG.NL_SEL, NL_LEN and NL_PARAM registers |

## 4. Interfaces between blocks

- **Handshakes.** A valid/ready port transfers a word when both signals are high on the same rising edge of its clock; no port may depend combinationally on its own ready. Descriptor ports carry the 64-byte descriptor of CLIENTNPUIP-AP-ISA in one beat [S3].
- **Peers.** Every port between two blocks names its peer, and the peer names it back with the opposite direction and the same width, or with several narrower counterparts whose widths sum to it: done_in, idle_in, cg_en and events.
- **Crossings.** Crossings between clk_fabric and clk_core sit inside BLK-dma, BLK-ctrl and BLK-debug; between clk_core, clk_fabric and clk_aon inside BLK-pmu; between clk_spi and clk_pilot inside BLK-pilot-io. All are listed in CLIENTNPUIP-AP-CLOCK-RESET.
- **Doorbells and register access.**
  - The host's AXI4-Lite port ends in BLK-pmu's always-on front end. A doorbell write sets the wake latch even while PD_CORE is off, and is passed to BLK-ctrl once the core is on.
  - Any other register access is forwarded to BLK-ctrl in D0, and answered with an AXI4-Lite SLVERR while PD_CORE is off, so the bus never hangs (CLIENTNPUIP-AP-POWER-INTENT, Path table).
- **Firmware.** BLK-ctrl's control core fetches from BLK-ret-sram, which survives Retention. After Off, BLK-pmu holds the core in reset until FW_AUTH is set and BLK-dma has copied the image (ADR-0008).
- **Pilot pins.** The 24 Tiny Tapeout pins map as in CLIENTNPUIP-PR-INTERFACES: 8 operand-in, 8 result-out, 4 SPI and 4 handshake pins (REQ-IF-005) [S1].

## 5. Timing and area notes

- pe_grid runs one MAC per PE per cycle with a pipeline register between PEs, which is what lets a 64-wide systolic array close 1.25 GHz on a 5 nm-class node [A1]. readout is pipelined over four stages: tile sum, group-scale multiply, 48-bit accumulate, requantise.
- The pilot tile closes the 20 ns clk_pilot period with one register stage per PE, as Tiny Tapeout's earlier 4x4 systolic array did at 50 MHz [S2]. The shared multiplier adds one multiplexer level to the requantiser's path (ADR-0007). Block areas and power are in CLIENTNPUIP-AP-BLOCK-BUDGET.

## 6. Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | micro-architecture, ports | 2026-12-17 | Sub-blocks and all 114 ports reviewed: every Peer names its counterpart back with matching direction and width; pilot, firmware, doorbell, idle, clock-gate and event paths complete |
| chief-architect | micro-architecture, ports | 2026-12-17 | Consistent with DP-01 at 1.25 GHz, ADR-0006, ADR-0007 and ADR-0008; one production power domain per block |

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (CLIENTNPUIP-PR-INTERFACES): pilot pin map.
- [S2] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md`, source S4: a 4x4 8-bit systolic array with 20-bit accumulators submitted to Tiny Tapeout at 50 MHz.
- [S3] Project file `docs/architecture-and-plan/architecture/isa.md` (CLIENTNPUIP-AP-ISA): 64-byte descriptors (512 bits).

## Assumptions

- [A1] One pipeline register per PE keeps the critical path to one 9 x 9-bit multiply and add; 1.25 GHz is confirmed by synthesis of one 4x4 tile in S6 (RISK-015).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First split of the eight blocks into 30 sub-blocks and 60 frozen ports |
| 0.2 | 2026-12-17 | rtl-designer | Rework after the independent review: clk_core at 1.25 GHz; BLK-ret-sram split out of BLK-sram (one power domain per block); BLK-pmu owns the always-on AXI4-Lite front end so doorbells wake the core from Retention; Peer column with every counterpart (idle, clock-gate, event, doorbell, register-forward, firmware, retained-bank and pilot non-GEMM paths); 1024-bit weight path, 48-bit read-out and group scales (ADR-0006); shared pilot multiplier (ADR-0007); cluster events and core-number strap (ADR-0008); Sign-off table |
