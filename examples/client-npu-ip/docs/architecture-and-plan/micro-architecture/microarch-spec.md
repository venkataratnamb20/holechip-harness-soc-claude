# CN-4K micro-architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| CLIENTNPUIP-AP-MICROARCH-SPEC | 0.1 | Draft | 2026-12-16 | rtl-designer |

**Product:** CN-4K licensable client NPU IP core (DP-01) and its 4x2 Sky130 pilot tile (DP-51, ADR-0001)
**Inputs:** CLIENTNPUIP-AP-ARCHITECTURE-SPEC (Block table), CLIENTNPUIP-AP-ISA, CLIENTNPUIP-AP-NUMERICS, CLIENTNPUIP-AP-CLOCK-RESET, CLIENTNPUIP-AP-POWER-INTENT, CLIENTNPUIP-PR-INTERFACES

## 1. Scope

This document refines DP-01 of the architecture spec into sub-blocks and frozen ports for S6 RTL, and the pilot slice DP-51 into the sub-blocks the 4x2 tile builds. Production sub-blocks run on clk_core (1.4 GHz) or clk_fabric (1.0 GHz) with BLK-pmu on clk_aon; pilot sub-blocks run on clk_pilot (50 MHz) and clk_spi (CLIENTNPUIP-AP-CLOCK-RESET).

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-mac-array | pe_grid | 64x64 weight-stationary array of 256 tiles of 4x4 PEs: INT8, W4A8 at two products per PE, W4A16 and FP16 modes, INT32 accumulators | clk_core | PD_CORE | REQ-PERF-001, REQ-NUM-001, REQ-NUM-002, REQ-NUM-003, REQ-NUM-004 |
| BLK-mac-array | requant | 64 lanes of 31-bit multiplier, shift and clamp on accumulator read-out; partial-sum add for K passes | clk_core | PD_CORE | REQ-NUM-001, REQ-NUM-003 |
| BLK-mac-array | array_ctrl | GEMM and REQUANT descriptor decode, weight preload and skew sequencing | clk_core | PD_CORE | REQ-PERF-001 |
| BLK-mac-array | pilot_tile | Pilot only: one 4x4 PE tile with 24-bit accumulators and one time-multiplexed requantiser | clk_pilot | PD_PILOT | REQ-PERF-012, REQ-NUM-001, REQ-NUM-002 |
| BLK-nonlinear | softmax_norm | Fixed-point softmax, RMSNorm and LayerNorm on 64-element vectors | clk_core | PD_CORE | REQ-NUM-008, REQ-NUM-007 |
| BLK-nonlinear | act_lut | Four 256-entry activation tables (GELU, SiLU, sigmoid, tanh) and their loader | clk_core | PD_CORE | REQ-NUM-009 |
| BLK-nonlinear | rope_eltwise | RoPE, element-wise add and multiply, max and average pooling | clk_core | PD_CORE | REQ-NUM-005, REQ-PERF-009 |
| BLK-nonlinear | pilot_nl | Pilot only: reduced softmax and RMSNorm on 16-element rows | clk_pilot | PD_PILOT | REQ-NUM-008 |
| BLK-sram | banks | 1984 KiB in 16 banks of 16 bytes per cycle | clk_core | PD_CORE | REQ-MEM-001, REQ-MEM-002 |
| BLK-sram | ret_bank | 64 KiB retained bank for firmware, descriptors and saved context | clk_core | PD_RET | REQ-PWR-004 |
| BLK-sram | arbiter | Fixed-priority crossbar of the array, non-GEMM and DMA ports | clk_core | PD_CORE | REQ-MEM-001 |
| BLK-dma | desc_fetch | Descriptor ring fetch per context | clk_fabric | PD_CORE | REQ-MEM-004 |
| BLK-dma | axi_mgr | Two 256-bit AXI4 managers with read and write buffers | clk_fabric | PD_CORE | REQ-IF-001, REQ-MEM-003 |
| BLK-dma | window_chk | Per-context base and limit check on every address | clk_fabric | PD_CORE | REQ-SEC-002 |
| BLK-dma | sram_if | Asynchronous FIFOs and the SRAM port on the core clock | clk_core | PD_CORE | REQ-MEM-004 |
| BLK-ctrl | rv32_core | RV32IMC control processor running from the retained bank | clk_fabric | PD_CORE | REQ-SEC-001, REQ-SEC-003 |
| BLK-ctrl | axil_csr | AXI4-Lite subordinate and the control registers | clk_fabric | PD_CORE | REQ-IF-002 |
| BLK-ctrl | irq_ctrl | Per-context completion and error interrupts | clk_fabric | PD_CORE | REQ-IF-003 |
| BLK-ctrl | dispatch | Descriptor queues into BLK-mac-array and BLK-nonlinear | clk_core | PD_CORE | REQ-SEC-001 |
| BLK-pmu | pstate_fsm | D0-active, D0-idle, Retention and Off sequencer with the request and acknowledge handshake | clk_aon | PD_AON | REQ-PWR-005, REQ-IF-004 |
| BLK-pmu | cg_ctrl | Per-block clock-gate enables from idle flags | clk_aon | PD_AON | REQ-CLK-003, REQ-PWR-003 |
| BLK-pmu | pwr_ctrl | Isolation, power-switch and retention-mode controls | clk_aon | PD_AON | REQ-PWR-004 |
| BLK-pmu | wake_latch | Latches a doorbell while PD_CORE is off | clk_aon | PD_AON | REQ-IF-004 |
| BLK-debug | counters | Per-context cycle, MAC, stall and byte counters | clk_core | PD_CORE | REQ-DBG-001 |
| BLK-debug | apb_if | APB4 subordinate | clk_fabric | PD_CORE | REQ-DBG-001 |
| BLK-pilot-io | spi_if | SPI mode 0 shift register and command decoder | clk_spi | PD_PILOT | REQ-IF-006, REQ-DBG-002 |
| BLK-pilot-io | cmd_sync | Handshake synchroniser from clk_spi to clk_pilot | clk_pilot | PD_PILOT | REQ-IF-006 |
| BLK-pilot-io | stream_io | 8-bit operand stream in and result stream out with valid, ready, busy and error flags | clk_pilot | PD_PILOT | REQ-IF-005, REQ-MEM-005 |
| BLK-pilot-io | skew_regs | 192 bits of operand skew registers for the 4x4 tile | clk_pilot | PD_PILOT | REQ-MEM-005 |
| BLK-pilot-io | pilot_csr | Pilot registers and accumulator read-back | clk_pilot | PD_PILOT | REQ-DBG-002 |

## 3. Ports

Ports are frozen at G4: a later change needs an ECO the user approves.

| Block | Port | Direction | Width | Protocol | Clock | Description |
| --- | --- | --- | --- | --- | --- | --- |
| BLK-mac-array | desc_in | in | 512 | valid/ready | clk_core | GEMM, GEMM.ACC and REQUANT descriptors from BLK-ctrl |
| BLK-mac-array | act_rd | in | 1024 | valid/ready | clk_core | 64 activations of up to 16 bits from BLK-sram |
| BLK-mac-array | wgt_rd | in | 512 | valid/ready | clk_core | One weight row of 64 bytes from BLK-sram |
| BLK-mac-array | res_wr | out | 2048 | valid/ready | clk_core | 64 INT32 accumulators or requantised results to BLK-sram |
| BLK-mac-array | done | out | 1 | pulse | clk_core | Descriptor complete to BLK-ctrl |
| BLK-mac-array | cg_en | in | 1 | wire | async | Clock-gate enable from BLK-pmu (quasi-static) |
| BLK-mac-array | pilot_wgt_in | in | 8 | valid/ready | clk_pilot | Pilot weight byte from BLK-pilot-io |
| BLK-mac-array | pilot_act_in | in | 8 | valid/ready | clk_pilot | Pilot activation byte from BLK-pilot-io |
| BLK-mac-array | pilot_res_out | out | 8 | valid/ready | clk_pilot | Pilot requantised result byte to BLK-pilot-io |
| BLK-nonlinear | desc_in | in | 512 | valid/ready | clk_core | SOFTMAX, NORM, ACT, ROPE, ELTWISE, POOL and LUT.LOAD descriptors |
| BLK-nonlinear | x_rd | in | 1024 | valid/ready | clk_core | 64 inputs of up to 16 bits from BLK-sram |
| BLK-nonlinear | y_wr | out | 1024 | valid/ready | clk_core | 64 results to BLK-sram |
| BLK-nonlinear | done | out | 1 | pulse | clk_core | Descriptor complete to BLK-ctrl |
| BLK-nonlinear | cg_en | in | 1 | wire | async | Clock-gate enable from BLK-pmu (quasi-static) |
| BLK-nonlinear | pilot_x_in | in | 8 | valid/ready | clk_pilot | Pilot row element from BLK-pilot-io |
| BLK-nonlinear | pilot_y_out | out | 8 | valid/ready | clk_pilot | Pilot result element to BLK-pilot-io |
| BLK-sram | mac_act_rd | out | 1024 | valid/ready | clk_core | Activation read port to BLK-mac-array |
| BLK-sram | mac_wgt_rd | out | 512 | valid/ready | clk_core | Weight read port to BLK-mac-array |
| BLK-sram | mac_res_wr | in | 2048 | valid/ready | clk_core | Result write port from BLK-mac-array |
| BLK-sram | nl_rd | out | 1024 | valid/ready | clk_core | Read port to BLK-nonlinear |
| BLK-sram | nl_wr | in | 1024 | valid/ready | clk_core | Write port from BLK-nonlinear |
| BLK-sram | dma_wr | in | 256 | valid/ready | clk_core | Write port from BLK-dma |
| BLK-sram | dma_rd | out | 256 | valid/ready | clk_core | Read port to BLK-dma |
| BLK-sram | ret_ctrl | in | 2 | wire | async | Retention-mode and periphery-off controls from BLK-pmu (quasi-static) |
| BLK-dma | axi_m0 | inout | 256 | AXI4 | clk_fabric | Manager 0: weight streaming |
| BLK-dma | axi_m1 | inout | 256 | AXI4 | clk_fabric | Manager 1: activations, KV cache, descriptors and logits |
| BLK-dma | desc_q | in | 512 | valid/ready | clk_fabric | DMA descriptors from BLK-ctrl |
| BLK-dma | sram_wr | out | 256 | valid/ready | clk_core | Data into BLK-sram |
| BLK-dma | sram_rd | in | 256 | valid/ready | clk_core | Data from BLK-sram |
| BLK-dma | win_err | out | 2 | wire | clk_fabric | Per-context window violation to BLK-ctrl |
| BLK-ctrl | axil_s | inout | 32 | AXI4-Lite | clk_fabric | Host register port |
| BLK-ctrl | irq | out | 2 | wire | clk_fabric | Level interrupt per context |
| BLK-ctrl | desc_mac | out | 512 | valid/ready | clk_core | Descriptor queue to BLK-mac-array |
| BLK-ctrl | desc_nl | out | 512 | valid/ready | clk_core | Descriptor queue to BLK-nonlinear |
| BLK-ctrl | desc_dma | out | 512 | valid/ready | clk_fabric | Descriptor queue to BLK-dma |
| BLK-ctrl | done_in | in | 2 | pulse | clk_core | Completions from BLK-mac-array and BLK-nonlinear |
| BLK-ctrl | win_err_in | in | 2 | wire | clk_fabric | Window violations from BLK-dma |
| BLK-pmu | pwr_req | in | 2 | req/ack | async | SoC power-state request (synchronised on clk_aon) |
| BLK-pmu | pwr_ack | out | 2 | req/ack | clk_aon | Acknowledge to the SoC power controller |
| BLK-pmu | pwr_state | out | 2 | wire | clk_aon | Current state to the SoC |
| BLK-pmu | doorbell_in | in | 1 | pulse | clk_fabric | Doorbell write seen on the AXI4-Lite port |
| BLK-pmu | idle_in | in | 6 | wire | clk_core | Per-block idle flags |
| BLK-pmu | cg_en | out | 6 | wire | clk_aon | Per-block clock-gate enables |
| BLK-pmu | iso_en | out | 2 | wire | clk_aon | Isolation enables of PD_CORE and PD_RET |
| BLK-pmu | sw_en | out | 2 | wire | clk_aon | Power-switch enables of PD_CORE and PD_RET |
| BLK-pmu | ret_mode | out | 1 | wire | clk_aon | Retention mode of the retained bank |
| BLK-debug | apb_s | inout | 32 | APB4 | clk_fabric | Debug and counter register port |
| BLK-debug | events | in | 16 | wire | clk_core | Busy, stall and transfer events from the other blocks |
| BLK-pilot-io | ui_in | in | 8 | valid-strobe | clk_pilot | Operand stream in (Tiny Tapeout ui_in) |
| BLK-pilot-io | uo_out | out | 8 | valid-strobe | clk_pilot | Result stream out (Tiny Tapeout uo_out) |
| BLK-pilot-io | spi_sck | in | 1 | SPI mode 0 | async | SPI clock (uio[0]) |
| BLK-pilot-io | spi_cs_n | in | 1 | SPI mode 0 | async | SPI chip select (uio[1]) |
| BLK-pilot-io | spi_mosi | in | 1 | SPI mode 0 | clk_spi | Command and data (uio[2]) |
| BLK-pilot-io | spi_miso | out | 1 | SPI mode 0 | clk_spi | Read-back data (uio[3]) |
| BLK-pilot-io | hs_flags | inout | 4 | wire | clk_pilot | Stream valid, ready, busy and error (uio[7:4]) |
| BLK-pilot-io | clk | in | 1 | wire | async | Tiny Tapeout clock pin |
| BLK-pilot-io | rst_n | in | 1 | wire | async | Tiny Tapeout reset pin |
| BLK-pilot-io | tile_wgt | out | 8 | valid/ready | clk_pilot | Weight byte to the pilot tile of BLK-mac-array |
| BLK-pilot-io | tile_act | out | 8 | valid/ready | clk_pilot | Activation byte to the pilot tile |
| BLK-pilot-io | tile_res | in | 8 | valid/ready | clk_pilot | Result byte from the pilot tile |

## 4. Interfaces between blocks

- A valid/ready port transfers a word when both signals are high on the same rising edge of its clock; no port may depend combinationally on its own ready. Descriptor ports carry the 64-byte descriptor of CLIENTNPUIP-AP-ISA in one beat [S3].
- Every port between two blocks appears on both blocks with the same width and protocol. Crossings between clk_fabric and clk_core sit inside BLK-dma and BLK-ctrl, and between clk_spi and clk_pilot inside BLK-pilot-io; all are listed in CLIENTNPUIP-AP-CLOCK-RESET.
- `idle_in` of BLK-pmu is driven on clk_core and synchronised by BLK-pmu's 2-flop row in the CDC table; `doorbell_in` is a pulse synchronised the same way.
- The 24 Tiny Tapeout pins map as in CLIENTNPUIP-PR-INTERFACES: 8 operand-in, 8 result-out, 4 SPI and 4 handshake pins (REQ-IF-005) [S1].

## 5. Timing and area notes

- pe_grid runs one MAC per PE per cycle with a pipeline register between PEs, which is what lets a 64-wide systolic array close 1.4 GHz on a 5 nm-class node [A1]; requant is pipelined over three stages.
- The pilot tile closes the 20 ns clk_pilot period with one register stage per PE, as Tiny Tapeout's earlier 4x4 systolic array did at 50 MHz [S2]. Block areas and power are in CLIENTNPUIP-AP-BLOCK-BUDGET.

## Sources

- [S1] Project file `docs/product-research/requirements/interfaces.md` (CLIENTNPUIP-PR-INTERFACES): pilot pin map.
- [S2] Project file `docs/decisions/ADR-0001-pilot-fit-plan-for-4x2-tiles.md`, source S4: a 4x4 8-bit systolic array with 20-bit accumulators submitted to Tiny Tapeout at 50 MHz.
- [S3] Project file `docs/architecture-and-plan/architecture/isa.md` (CLIENTNPUIP-AP-ISA): 64-byte descriptors (512 bits).

## Assumptions

- [A1] One pipeline register per PE keeps the critical path to one multiply-add; the 1.4 GHz target is confirmed by synthesis of one 4x4 tile in S6 (RISK-015).

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First split of the eight blocks into 30 sub-blocks and 60 frozen ports |
