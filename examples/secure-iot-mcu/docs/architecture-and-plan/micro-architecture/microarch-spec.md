# SIM-1 micro-architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-MICROARCH-SPEC | 0.1 | Draft | 2026-12-16 | rtl-designer |

## 1. Scope

The sub-blocks and ports of every block of the architecture spec (SECUREIOTMCU-AP-ARCHITECTURE-SPEC, 16 blocks, selected point DP-02). Clock names come from `clock-reset.md`, power-domain names from `power-intent.md`, registers from `register-map.md`, areas from `block-budget.md`. The radio is licensed IP (RISK-009): only its integration ports are specified here.

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-app-core | core | RV32IMC_Zicsr pipeline, 3-cycle multiplier, PMP | clk_sys | PD_CORE | REQ-PERF-009 |
| BLK-app-core | irq | Interrupt controller and timer | clk_sys | PD_CORE | REQ-PERF-009 |
| BLK-sec-core | core | RV32IMC secure core | clk_sec | PD_SEC | REQ-PERF-010 |
| BLK-sec-core | rom | Boot ROM with the secure-boot flow | clk_sec | PD_SEC | REQ-SEC-001, REQ-PERF-004 |
| BLK-sec-core | sram | 16 KB private SRAM | clk_sec | PD_SEC | REQ-MEM-005 |
| BLK-sec-core | mailbox | Request and response registers, doorbell and interrupt towards the application domain | clk_sec | PD_SEC | REQ-SEC-003 |
| BLK-crypto | aes | First-order masked AES-128/256, 128-bit iterative datapath | clk_crypto | PD_SEC | REQ-SEC-004, REQ-PERF-005 |
| BLK-crypto | hash | SHA-256 and HMAC engine with a 32 x 32-bit message FIFO | clk_crypto | PD_SEC | REQ-SEC-005, REQ-PERF-004 |
| BLK-crypto | pke | Programmable 256-bit big-number engine with its own instruction and data memories | clk_crypto | PD_SEC | REQ-SEC-006, REQ-PERF-006 |
| BLK-crypto | trng | Entropy source with continuous health tests | clk_crypto | PD_SEC | REQ-SEC-007 |
| BLK-otp-lc | otp | 4 Kbit OTP macro and its controller | clk_sec | PD_SEC | REQ-MEM-005 |
| BLK-otp-lc | lc | Lifecycle state machine, unlock-token check, debug enable | clk_sec | PD_SEC | REQ-SEC-008 |
| BLK-otp-lc | ctr | Monotonic anti-rollback counter of 64 steps | clk_sec | PD_SEC | REQ-SEC-002 |
| BLK-npu | cmdq | Descriptor fetch, decode and layer sequencer | clk_sys | PD_NPU | REQ-PERF-001 |
| BLK-npu | mac | 16 INT8 MAC lanes, INT32 accumulators | clk_sys | PD_NPU | REQ-PERF-003, REQ-NUM-001 |
| BLK-npu | rq | Per-channel bias, requantisation and ReLU | clk_sys | PD_NPU | REQ-NUM-001 |
| BLK-npu | buf | 4 KB weight and activation buffer | clk_sys | PD_NPU | REQ-PERF-001 |
| BLK-npu | wdma | Weight reader on the NVM weight port | clk_nvm | PD_NPU | REQ-MEM-003, REQ-PERF-002 |
| BLK-nvm | array | 1 MB NVM array with sense amplifiers | clk_nvm | PD_SYS | REQ-MEM-001 |
| BLK-nvm | ctrl | Read, program and erase controller with the two read ports | clk_nvm | PD_SYS | REQ-MEM-003, REQ-REL-004 |
| BLK-sram | banks | Seven 16 KB banks that lose contents in Sleep | clk_sys | PD_SRAM | REQ-MEM-002 |
| BLK-sram | ret | 16 KB retention bank | clk_sys | PD_SRAM | REQ-MEM-004 |
| BLK-sys-bus | xbar | 32-bit crossbar with address decoding | clk_sys | PD_SYS | REQ-SEC-003 |
| BLK-sys-bus | dma | Four-channel DMA engine | clk_sys | PD_SYS | REQ-IF-008 |
| BLK-sys-bus | bridge | Bridge to the peripheral bus | clk_sys | PD_SYS | REQ-IF-008 |
| BLK-periph | serial | Two SPI, two I2C and two UART instances | clk_sys | PD_SYS | REQ-IF-008 |
| BLK-periph | gpio | 24 GPIOs with pin multiplexing | clk_sys | PD_SYS | REQ-IF-009 |
| BLK-periph | pdm | PDM microphone interface with decimation to 16 kHz | clk_sys | PD_SYS | REQ-IF-006 |
| BLK-periph | adc | 12-bit ADC controller for 8 channels | clk_sys | PD_SYS | REQ-IF-007 |
| BLK-radio | ll | Licensed modem and link layer | clk_xo32m | PD_RADIO | REQ-IF-001, REQ-IF-002 |
| BLK-radio | rf | RF front end and synthesizer | clk_xo32m | PD_RADIO | REQ-IF-003, REQ-IF-004 |
| BLK-aon | pmu | Regulators, power switches, isolation and retention controls | clk_lf | PD_AON | REQ-PWR-012, REQ-PWR-004 |
| BLK-aon | rtc | RTC and the radio wake timer | clk_lf | PD_AON | REQ-CLK-002, REQ-PWR-007 |
| BLK-aon | osc | 64 MHz RC, 32 MHz crystal and 32.768 kHz oscillators and their trimming | clk_lf | PD_AON | REQ-CLK-001, REQ-CLK-002 |
| BLK-aon | wake | Wake logic for RTC, GPIO, comparator and pin wake-up | clk_lf | PD_AON | REQ-PWR-010, REQ-PWR-008 |
| BLK-aon | glitch | Supply and clock glitch detectors, brown-out | clk_lf | PD_AON | REQ-SEC-009 |
| BLK-debug | dtm | cJTAG transport | clk_tck | PD_SYS | REQ-DBG-001 |
| BLK-debug | dm | RISC-V debug module | clk_sys | PD_SYS | REQ-DBG-001, REQ-SEC-008 |
| BLK-io | pads | 40-pin pad ring with ESD and level shifters | clk_sys | PD_IO | REQ-PKG-001, REQ-REL-003 |
| BLK-pilot-mac | lanes | Four INT8 MAC lanes, INT32 accumulators | clk_pilot | PD_PILOT | REQ-PERF-007, REQ-NUM-001 |
| BLK-pilot-mac | rq | Requantisation and ReLU | clk_pilot | PD_PILOT | REQ-PERF-007 |
| BLK-pilot-mac | buf | 32-byte flip-flop buffer | clk_pilot | PD_PILOT | REQ-MEM-006 |
| BLK-pilot-aes | aes8 | 8-bit serial AES-128 encryption | clk_pilot | PD_PILOT | REQ-PERF-008 |
| BLK-pilot-hostif | cmd | Byte-command decoder and sequencer | clk_pilot | PD_PILOT | REQ-IF-010 |
| BLK-pilot-hostif | testmux | Test-mode read-out multiplexer | clk_pilot | PD_PILOT | REQ-DBG-002 |

## 3. Ports

| Block | Port | Direction | Width | Protocol | Clock | Description |
| --- | --- | --- | --- | --- | --- | --- |
| BLK-app-core | instr_m | out | 32 | OBI | clk_sys | Instruction fetch master |
| BLK-app-core | data_m | out | 32 | OBI | clk_sys | Data load and store master |
| BLK-app-core | irq_i | in | 32 | wire | clk_sys | Interrupt lines |
| BLK-app-core | dbg_req_i | in | 1 | wire | clk_sys | Debug halt request |
| BLK-sec-core | mbx_s | in | 32 | OBI | clk_sys | Mailbox slave on the system bus |
| BLK-sec-core | mbx_irq_o | out | 1 | wire | clk_sys | Mailbox response interrupt to the application core |
| BLK-sec-core | sec_m | out | 32 | OBI | clk_sec | Secure-bus master to BLK-crypto and BLK-otp-lc |
| BLK-sec-core | nvm_prog_m | out | 32 | OBI | clk_sec | Program, erase and boot reads of the NVM |
| BLK-sec-core | rst_app_o | out | 1 | wire | clk_sys | Releases the application core after secure boot |
| BLK-crypto | sec_s | in | 32 | OBI | clk_sec | Secure-bus slave |
| BLK-crypto | key_i | in | 256 | wire | clk_sec | Key slot from BLK-otp-lc |
| BLK-crypto | irq_o | out | 4 | wire | clk_sec | Engine done interrupts |
| BLK-otp-lc | sec_s | in | 32 | OBI | clk_sec | Secure-bus slave |
| BLK-otp-lc | key_o | out | 256 | wire | clk_sec | Key slot to BLK-crypto |
| BLK-otp-lc | dbg_en_o | out | 1 | wire | clk_sec | Debug enable to BLK-debug |
| BLK-otp-lc | lc_state_o | out | 8 | wire | clk_sec | Lifecycle state |
| BLK-npu | cfg_s | in | 32 | OBI | clk_sys | Doorbell and configuration slave |
| BLK-npu | act_m | out | 32 | OBI | clk_sys | Activation read and write master |
| BLK-npu | wgt_i | in | 32 | valid/ready | clk_nvm | Weight words from the NVM weight port |
| BLK-npu | irq_o | out | 1 | wire | clk_sys | Completion interrupt |
| BLK-nvm | sys_s | in | 32 | OBI | clk_sys | System read port |
| BLK-nvm | wgt_o | out | 32 | valid/ready | clk_nvm | Dedicated weight read port |
| BLK-nvm | prog_s | in | 32 | OBI | clk_sec | Program and erase from the secure core |
| BLK-sram | sys_s | in | 32 | OBI | clk_sys | Bank read and write port |
| BLK-sram | ret_i | in | 2 | wire | clk_lf | Retention-mode control |
| BLK-sys-bus | core_s | in | 32 | OBI | clk_sys | Application-core ports |
| BLK-sys-bus | npu_s | in | 32 | OBI | clk_sys | NPU activation port |
| BLK-sys-bus | mem_m | out | 32 | OBI | clk_sys | SRAM, NVM and mailbox targets |
| BLK-sys-bus | apb_m | out | 32 | APB | clk_sys | Peripheral bus |
| BLK-periph | apb_s | in | 32 | APB | clk_sys | Peripheral registers |
| BLK-periph | gpio_io | inout | 24 | pin | async | GPIO and peripheral pins |
| BLK-periph | pdm_clk_o | out | 1 | wire | clk_sys | PDM microphone clock |
| BLK-periph | pdm_dat_i | in | 1 | wire | clk_sys | PDM data, sampled on clk_sys |
| BLK-periph | dma_req_o | out | 8 | wire | clk_sys | DMA requests |
| BLK-radio | bus_s | in | 32 | OBI | clk_sys | Register and packet-buffer access |
| BLK-radio | irq_o | out | 1 | wire | clk_xo32m | Radio event interrupt |
| BLK-radio | rf_io | inout | 2 | pin | async | Antenna pins |
| BLK-aon | cfg_s | in | 32 | APB | clk_sys | RTC, wake and power configuration |
| BLK-aon | wake_irq_o | out | 1 | wire | clk_lf | Wake interrupt |
| BLK-aon | pwr_ctl_o | out | 24 | wire | clk_lf | Switch enables, isolation and retention controls |
| BLK-aon | rst_req_o | out | 1 | wire | async | Reset request from the glitch detectors |
| BLK-debug | cjtag_io | inout | 2 | cJTAG | clk_tck | Two-wire debug pins |
| BLK-debug | dbg_m | out | 32 | OBI | clk_sys | System-bus access for the debugger |
| BLK-debug | dbg_en_i | in | 1 | wire | clk_sec | Debug enable from the lifecycle controller |
| BLK-io | pad_io | inout | 40 | pin | async | Package pins |
| BLK-io | pad_ctl_i | in | 64 | wire | clk_sys | Pad direction, pull and drive controls |
| BLK-pilot-mac | data_i | in | 8 | valid/ready | clk_pilot | Weight and activation bytes |
| BLK-pilot-mac | acc_o | out | 32 | wire | clk_pilot | Accumulator read-out in test mode |
| BLK-pilot-mac | res_o | out | 8 | valid/ready | clk_pilot | Requantised results |
| BLK-pilot-aes | data_i | in | 8 | valid/ready | clk_pilot | Key and plaintext bytes |
| BLK-pilot-aes | data_o | out | 8 | valid/ready | clk_pilot | Ciphertext and state bytes |
| BLK-pilot-hostif | ui_in | in | 8 | pin | clk_pilot | Tiny Tapeout input pins |
| BLK-pilot-hostif | uo_out | out | 8 | pin | clk_pilot | Tiny Tapeout output pins |
| BLK-pilot-hostif | uio | inout | 8 | pin | clk_pilot | Tiny Tapeout bidirectional pins |
| BLK-pilot-hostif | rst_n | in | 1 | wire | async | Demo-board reset |

Ports are frozen at G4: a change after G4 needs an ECO the user approves.

## 4. Interfaces between blocks

- **OBI** (the PULP bus of the Croc reference): request and grant, then response valid; one outstanding transaction per master in this version; no combinational path from a response to a new request [A1].
- **valid/ready**: a word moves on a clock edge where both are high; data is stable while valid is high and ready low; the NVM weight port delivers one 32-bit word per clk_nvm cycle at full rate (REQ-MEM-003).
- **Crossings.** Ports on a clock their block does not run on (mbx_s, sec_s, key_i, sys_s and prog_s of BLK-nvm, ret_i, bus_s of BLK-radio, cfg_s of BLK-aon, dbg_en_i) pass through the synchronizers of `clock-reset.md`.
- **Security boundary.** Nothing in the application domain reaches sec_m, key_o or the secure SRAM; the only path in is mbx_s (ADR-0006, REQ-SEC-003). key_o is a direct wire from BLK-otp-lc to BLK-crypto on the secure side.

## 5. Timing and area notes

- clk_sys at 64 MHz gives 15.6 ns per cycle [A2]; the MAC lane's 8 x 8 multiply and 32-bit accumulate fit one cycle at 40 nm with margin, so `mac` is a single stage with a registered requantisation stage after it.
- The masked AES's domain-oriented S-box has a latency of 5 cycles and an AES-128 block takes 56 cycles [S2], so its critical path is one S-box share stage at 64 MHz.
- The pilot at 25 MHz gives 40 ns per cycle [A2] on Sky130; one MAC lane per cycle step is within the shuttle's timing (REQ-CLK-003).
- Areas are in `block-budget.md`, not here.

## Sources

- [S1] PULP platform, Croc README, https://raw.githubusercontent.com/pulp-platform/croc/main/README.md, source pack `croc-readme` (OBI interconnect), accessed 2026-12-16.
- [S2] lowRISC, OpenTitan AES theory of operation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md, source pack `opentitan-aes` ("The DOM S-Box has a latency of 5 clock cycles"; 56 cycles per masked AES-128 block), accessed 2026-12-16.

## Assumptions

- [A1] One outstanding OBI transaction per master suffices for the modelled bandwidths (0.256 GB/s per port at 64 MHz, `architecture-spec.md`); a later version can add outstanding transactions without changing the ports' widths.
- [A2] Cycle time = 1 ÷ frequency: 1 ÷ 64 MHz = 15.6 ns; 1 ÷ 25 MHz = 40 ns.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First micro-architecture: 45 sub-blocks and 55 ports over 16 blocks |
