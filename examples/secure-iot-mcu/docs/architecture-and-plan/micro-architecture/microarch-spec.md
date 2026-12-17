# SIM-1 micro-architecture specification

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-MICROARCH-SPEC | 0.2 | Draft | 2026-12-17 | rtl-designer |

## 1. Scope

The sub-blocks and ports of every block of the architecture spec (SECUREIOTMCU-AP-ARCHITECTURE-SPEC, 17 blocks, selected point DP-02). Clock names come from `clock-reset.md`, power-domain names from `power-intent.md`, registers from `register-map.md`, areas from `block-budget.md`. The radio is licensed IP (RISK-009, RISK-024): only its integration ports are specified here. Every port names its counterpart in the Peer column; `external` marks a port that leaves the block network (package pins, and the power-switch controls the UPF connects).

## 2. Sub-blocks

| Block | Sub-block | Function | Clock | Power domain | Req |
| --- | --- | --- | --- | --- | --- |
| BLK-app-core | core | RV32IMC_Zicsr pipeline, 3-cycle multiplier, PMP | clk_sys | PD_CORE | REQ-PERF-009, REQ-SW-001 |
| BLK-app-core | irqc | Interrupt controller for the 17 interrupt sources of section 4 (pending, enable, 2-bit priority, threshold, claim and complete) and the RISC-V machine timer (mtime, mtimecmp) | clk_sys | PD_CORE | REQ-PERF-009, REQ-SW-001 |
| BLK-sec-core | core | RV32IMC secure core | clk_sec | PD_SEC | REQ-PERF-010, REQ-SEC-010 |
| BLK-sec-core | rom | Boot ROM: cold secure boot and the warm-restore path of ADR-0012 | clk_sec | PD_SEC | REQ-SEC-001, REQ-PERF-004 |
| BLK-sec-core | sram | 16 KB private SRAM | clk_sec | PD_SEC | REQ-MEM-005 |
| BLK-sec-core | sbus | Secure-bus decoder: BLK-crypto, BLK-otp-lc, the NVM program port and the secure always-on registers | clk_sec | PD_SEC | REQ-SEC-003 |
| BLK-sec-core | mailbox | Request, response and status registers; doorbell interrupt to the secure core | clk_sec | PD_SEC | REQ-SEC-003 |
| BLK-sec-core | sysif | System-bus side of the mailbox (synchronous 2:1 bridge), the response interrupt, and the payload master whose address filter admits only the application SRAM | clk_sys | PD_SEC | REQ-SEC-003 |
| BLK-crypto | bridge | Synchronous 2:1 secure-bus bridge from clk_sec, register decode, key-slot select towards BLK-otp-lc | clk_crypto | PD_SEC | REQ-SEC-003 |
| BLK-crypto | aes | First-order masked AES-128/256 (DOM S-boxes, 128-bit iterative datapath), key register, CBC and CTR chaining in the IV registers | clk_crypto | PD_SEC | REQ-SEC-004, REQ-SEC-011, REQ-PERF-005 |
| BLK-crypto | ghash | GF(2^128) multiplier for GCM, 32-bit digit-serial (4 cycles per block), length block and tag | clk_crypto | PD_SEC | REQ-SEC-004 |
| BLK-crypto | hash | SHA-256 and HMAC engine with a 32 x 32-bit message FIFO | clk_crypto | PD_SEC | REQ-SEC-005, REQ-PERF-004 |
| BLK-crypto | pke | Programmable 256-bit big-number engine with its own instruction and data memories | clk_crypto | PD_SEC | REQ-SEC-006, REQ-PERF-006, REQ-SEC-012 |
| BLK-crypto | trng | Entropy source, repetition-count and adaptive-proportion health tests, conditioning | clk_crypto | PD_SEC | REQ-SEC-007 |
| BLK-otp-lc | otp | 4 Kbit OTP macro with its read and programming controller | clk_sec | PD_SEC | REQ-MEM-005, REQ-SEC-001 |
| BLK-otp-lc | keys | Key sideload: drives the OTP key the crypto engine selects on key_o, never onto a bus | clk_sec | PD_SEC | REQ-SEC-003, REQ-SEC-004 |
| BLK-otp-lc | lc | Lifecycle state machine, unlock-token check, debug enable | clk_sec | PD_SEC | REQ-SEC-008 |
| BLK-otp-lc | ctr | Monotonic anti-rollback counter of 64 steps | clk_sec | PD_SEC | REQ-SEC-002 |
| BLK-npu | cmdq | Descriptor fetch, decode and layer sequencer of run mode | clk_sys | PD_NPU | REQ-PERF-001 |
| BLK-npu | listen | Listen sequencer: on each feat_rdy pulse runs the chain at LISTEN_BASE up to NPU.END | clk_sys | PD_NPU | REQ-PWR-003 |
| BLK-npu | mac | 16 INT8 MAC lanes, INT32 accumulators | clk_sys | PD_NPU | REQ-PERF-003, REQ-NUM-001 |
| BLK-npu | rq | Per-channel bias, TFLM requantisation (rounding doubling high multiply, then rounding right shift), ReLU | clk_sys | PD_NPU | REQ-NUM-001 |
| BLK-npu | pool | Average pooling with TFLM rounding | clk_sys | PD_NPU | REQ-PERF-001 |
| BLK-npu | detect | Arg-max, threshold, class mask and M-of-N vote; keyword wake request | clk_sys | PD_NPU | REQ-PWR-003, REQ-NUM-002 |
| BLK-npu | buf | 4 KB weight and activation buffer with two 128-bit read ports | clk_sys | PD_NPU | REQ-PERF-001, REQ-PERF-003 |
| BLK-npu | wdma | Weight and parameter reader on the NVM weight port | clk_nvm | PD_NPU | REQ-MEM-003, REQ-PERF-002 |
| BLK-afe | pdm | PDM clock output (clk_pdm), data capture, 4th-order CIC integrators of 26 bits | clk_pdm | PD_NPU | REQ-IF-006 |
| BLK-afe | dec | CIC combs, 31-tap half-band FIR by 2, DC blocker, 800-sample PCM ring | clk_afe | PD_NPU | REQ-IF-006 |
| BLK-afe | fft | Hann window from the coefficient memory, 512-point radix-2 FFT with one complex multiplier on 34-bit values, integer square root | clk_afe | PD_NPU | REQ-PWR-003, REQ-NUM-002 |
| BLK-afe | mfcc | Mel bands from the coefficient memory, base-2 logarithm table, DCT, INT8 requantisation into a 49-frame feature ring | clk_afe | PD_NPU | REQ-PWR-003, REQ-NUM-002 |
| BLK-afe | dma | Copies the 490-byte feature window into SRAM every HOP_FRAMES frames, then pulses feat_rdy; PCM read path; interrupt | clk_sys | PD_NPU | REQ-PWR-003, REQ-IF-006 |
| BLK-afe | regs | Register file and the coefficient-memory write port | clk_sys | PD_NPU | REQ-SW-002 |
| BLK-nvm | array | 1 MB NVM array with sense amplifiers | clk_nvm | PD_SYS | REQ-MEM-001 |
| BLK-nvm | ctrl | Read controller with the system and weight ports, program and erase state machine, region protection (staging region writable from the application domain, every region from the secure core) | clk_nvm | PD_SYS | REQ-MEM-003, REQ-REL-004, REQ-SW-003 |
| BLK-sram | banks | Seven 16 KB banks, light sleep when idle, contents lost in Sleep | clk_sys | PD_SRAM | REQ-MEM-002 |
| BLK-sram | ret | 16 KB retention bank | clk_sys | PD_SRAM | REQ-MEM-004 |
| BLK-sys-bus | xbar | 32-bit crossbar of 7 masters and 9 targets with address decoding and the secure-range filter | clk_sys | PD_SYS | REQ-IF-008, REQ-SEC-003 |
| BLK-sys-bus | dma | Four-channel DMA engine with 11 peripheral request lines | clk_sys | PD_SYS | REQ-IF-008 |
| BLK-sys-bus | bridge | Two APB segments: the peripherals and the always-on registers | clk_sys | PD_SYS | REQ-IF-008 |
| BLK-periph | serial | Two SPI, two I2C and two UART instances with interrupts | clk_sys | PD_SYS | REQ-IF-008 |
| BLK-periph | gpio | 24 GPIOs: function select, pulls, input enables, edge and level interrupts | clk_sys | PD_SYS | REQ-IF-009 |
| BLK-periph | timer | Two 32-bit timers with prescaler, compare and capture | clk_sys | PD_SYS | REQ-IF-008, REQ-SW-001 |
| BLK-periph | adc | 12-bit ADC macro and controller for 8 channels with DMA | clk_sys | PD_SYS | REQ-IF-007 |
| BLK-radio | ifc | Bus wrapper: register bridge and DMA master with asynchronous FIFOs into clk_xo32m | clk_sys | PD_RADIO | REQ-IF-001 |
| BLK-radio | ll | Licensed modem and link layer | clk_xo32m | PD_RADIO | REQ-IF-001, REQ-IF-002 |
| BLK-radio | rf | RF front end and synthesizer | clk_xo32m | PD_RADIO | REQ-IF-003, REQ-IF-004 |
| BLK-aon | pmu | Buck converter, sleep LDO, power-switch drivers, analog comparator | clk_lf | PD_AON | REQ-PWR-012, REQ-PWR-004 |
| BLK-aon | psm | Power-state sequencer: switch enables, isolation, SRAM and IO retention, reset release; clocked by clk_sys from the RC oscillator, which a latched wake event starts | clk_sys | PD_AON | REQ-PWR-003, REQ-PWR-004, REQ-PWR-010 |
| BLK-aon | regs | Register file of power, wake, RTC, watchdog and oscillator control | clk_sys | PD_AON | REQ-PWR-004 |
| BLK-aon | secregs | Secure always-on registers: warm flag, blob address, restore counter, secure-boot-done flag, security alerts; reachable only from the secure core | clk_sec | PD_AON | REQ-SEC-003, REQ-SEC-009 |
| BLK-aon | osc | 64 MHz RC oscillator with its FLL trim, 32 MHz crystal and 32.768 kHz crystal and RC oscillators | clk_lf | PD_AON | REQ-CLK-001, REQ-CLK-002 |
| BLK-aon | rtc | RTC and the radio wake timer | clk_lf | PD_AON | REQ-CLK-002, REQ-PWR-007 |
| BLK-aon | wdt | Watchdog: 24-bit counter, warning interrupt, then reset; paused in Listening and Sleep | clk_lf | PD_AON | — |
| BLK-aon | wake | Wake latches and enables (RTC, GPIO, comparator, radio timer, NPU keyword, pin wake from Off) | clk_lf | PD_AON | REQ-PWR-010, REQ-PWR-008, REQ-PWR-003 |
| BLK-aon | glitch | Supply and clock glitch detectors, brown-out | clk_lf | PD_AON | REQ-SEC-009 |
| BLK-debug | dtm | cJTAG transport | clk_tck | PD_SYS | REQ-DBG-001 |
| BLK-debug | dm | RISC-V debug module | clk_sys | PD_SYS | REQ-DBG-001, REQ-SEC-008 |
| BLK-io | pads | 38 signal and supply pads with ESD, level shifters, pulls and IO-retention latches | clk_sys | PD_IO | REQ-PKG-001, REQ-REL-003, REQ-IF-009 |
| BLK-io | pdm | PDM clock and data override on GPIO 22 and 23 | clk_pdm | PD_IO | REQ-IF-006 |
| BLK-pilot-mac | lanes | Four INT8 MAC lanes, INT32 accumulators | clk_pilot | PD_PILOT | REQ-PERF-007, REQ-NUM-001 |
| BLK-pilot-mac | rq | Requantisation (TFLM rounding) and ReLU | clk_pilot | PD_PILOT | REQ-PERF-007, REQ-NUM-001 |
| BLK-pilot-mac | buf | 32-byte flip-flop buffer | clk_pilot | PD_PILOT | REQ-MEM-006 |
| BLK-pilot-aes | aes8 | 8-bit serial AES-128 encryption | clk_pilot | PD_PILOT | REQ-PERF-008 |
| BLK-pilot-hostif | cmd | Byte-command decoder and sequencer | clk_pilot | PD_PILOT | REQ-IF-010 |
| BLK-pilot-hostif | testmux | Test-mode read-out multiplexer | clk_pilot | PD_PILOT | REQ-DBG-002 |

## 3. Ports

| Block | Port | Direction | Width | Protocol | Clock | Peer | Description |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BLK-app-core | instr_m | out | 32 | OBI | clk_sys | BLK-sys-bus.core_i_s | Instruction fetch master |
| BLK-app-core | data_m | out | 32 | OBI | clk_sys | BLK-sys-bus.core_d_s | Data load and store master |
| BLK-app-core | cfg_s | in | 32 | OBI | clk_sys | BLK-sys-bus.irqc_m | Interrupt-controller and machine-timer registers |
| BLK-app-core | irq_i | in | 17 | wire | clk_sys | BLK-npu.irq_o, BLK-afe.irq_o, BLK-sec-core.mbx_irq_o, BLK-radio.irq_o, BLK-aon.irq_o, BLK-periph.irq_o, BLK-sys-bus.dma_irq_o, BLK-nvm.irq_o | Interrupt sources, bit order as listed (section 4) |
| BLK-app-core | dbg_req_i | in | 1 | wire | clk_sys | BLK-debug.halt_o | Debug halt request |
| BLK-sec-core | mbx_s | in | 32 | OBI | clk_sys | BLK-sys-bus.mbx_m | Mailbox slave on the system bus |
| BLK-sec-core | mbx_irq_o | out | 1 | wire | clk_sys | BLK-app-core.irq_i | Mailbox response interrupt |
| BLK-sec-core | pay_m | out | 32 | OBI | clk_sys | BLK-sys-bus.sec_s | Payload master, filtered to the application SRAM |
| BLK-sec-core | crypto_m | out | 32 | OBI | clk_sec | BLK-crypto.sec_s | Secure-bus master to the crypto engines |
| BLK-sec-core | otp_m | out | 32 | OBI | clk_sec | BLK-otp-lc.sec_s | Secure-bus master to the OTP and lifecycle controller |
| BLK-sec-core | nvm_m | out | 32 | OBI | clk_sec | BLK-nvm.prog_s | Program, erase and region set-up of the NVM |
| BLK-sec-core | aon_m | out | 32 | APB | clk_sec | BLK-aon.sec_s | Secure always-on registers |
| BLK-sec-core | crypto_irq_i | in | 4 | wire | clk_sec | BLK-crypto.irq_o | Engine done and TRNG alert interrupts |
| BLK-sec-core | boot_ok_o | out | 1 | wire | clk_sec | BLK-aon.boot_ok_i | Secure boot verified: lets the sequencer release rst_app_n |
| BLK-sec-core | alert_i | in | 1 | wire | clk_sec | BLK-aon.sec_alert_o | Glitch, brown-out or debug-unlock event for the secure core |
| BLK-crypto | sec_s | in | 32 | OBI | clk_sec | BLK-sec-core.crypto_m | Secure-bus slave |
| BLK-crypto | key_i | in | 256 | wire | clk_sec | BLK-otp-lc.key_o | Sideloaded OTP key |
| BLK-crypto | key_sel_o | out | 4 | wire | clk_crypto | BLK-otp-lc.key_sel_i | Key slot the engine asks for |
| BLK-crypto | irq_o | out | 4 | wire | clk_crypto | BLK-sec-core.crypto_irq_i | AES, hash and big-number done; TRNG alert |
| BLK-otp-lc | sec_s | in | 32 | OBI | clk_sec | BLK-sec-core.otp_m | Secure-bus slave |
| BLK-otp-lc | key_o | out | 256 | wire | clk_sec | BLK-crypto.key_i | Selected OTP key, zero for an empty or locked slot |
| BLK-otp-lc | key_sel_i | in | 4 | wire | clk_sec | BLK-crypto.key_sel_o | Key-slot select |
| BLK-otp-lc | dbg_en_o | out | 1 | wire | clk_sec | BLK-debug.dbg_en_i | Debug enable by lifecycle state or unlock token |
| BLK-npu | cfg_s | in | 32 | OBI | clk_sys | BLK-sys-bus.npu_m | Doorbell, listen and decision registers |
| BLK-npu | act_m | out | 32 | OBI | clk_sys | BLK-sys-bus.npu_s | Descriptor fetch and activation read and write master |
| BLK-npu | wgt_req_o | out | 32 | valid/ready | clk_nvm | BLK-nvm.wgt_req_i | Weight-port read addresses |
| BLK-npu | wgt_i | in | 32 | valid/ready | clk_nvm | BLK-nvm.wgt_o | Weight words from the NVM weight port |
| BLK-npu | feat_rdy_i | in | 1 | wire | clk_sys | BLK-afe.feat_rdy_o | Feature window written: start the listen chain |
| BLK-npu | irq_o | out | 1 | wire | clk_sys | BLK-app-core.irq_i | Completion, error and keyword interrupt |
| BLK-npu | kws_wake_o | out | 1 | wire | clk_sys | BLK-aon.npu_wake_i | Keyword wake request |
| BLK-afe | cfg_s | in | 32 | OBI | clk_sys | BLK-sys-bus.afe_m | Registers and coefficient memory |
| BLK-afe | dma_m | out | 32 | OBI | clk_sys | BLK-sys-bus.afe_s | Feature-window writes into SRAM |
| BLK-afe | pdm_clk_o | out | 1 | wire | clk_pdm | BLK-io.pdm_clk_i | PDM microphone clock |
| BLK-afe | pdm_sel_o | out | 1 | wire | clk_sys | BLK-io.pdm_sel_i | Gives GPIO 22 and 23 to the PDM microphone |
| BLK-afe | pdm_dat_i | in | 1 | wire | clk_pdm | BLK-io.pdm_dat_o | PDM data, captured on the selected clk_pdm edge |
| BLK-afe | feat_rdy_o | out | 1 | wire | clk_sys | BLK-npu.feat_rdy_i | Pulse after each window copy |
| BLK-afe | irq_o | out | 1 | wire | clk_sys | BLK-app-core.irq_i | Feature, PCM and overrun interrupt |
| BLK-nvm | sys_s | in | 32 | OBI | clk_sys | BLK-sys-bus.nvm_m | System read port and application program window |
| BLK-nvm | wgt_req_i | in | 32 | valid/ready | clk_nvm | BLK-npu.wgt_req_o | Weight-port read addresses |
| BLK-nvm | wgt_o | out | 32 | valid/ready | clk_nvm | BLK-npu.wgt_i | Dedicated weight read port |
| BLK-nvm | prog_s | in | 32 | OBI | clk_sec | BLK-sec-core.nvm_m | Secure program, erase and region window |
| BLK-nvm | irq_o | out | 1 | wire | clk_nvm | BLK-app-core.irq_i | Program or erase done |
| BLK-sram | sys_s | in | 32 | OBI | clk_sys | BLK-sys-bus.sram_m | Bank read and write port |
| BLK-sram | ret_i | in | 2 | wire | clk_sys | BLK-aon.ret_o | Retention of the 16 KB bank and light sleep of the others |
| BLK-sys-bus | core_i_s | in | 32 | OBI | clk_sys | BLK-app-core.instr_m | Application-core instruction port |
| BLK-sys-bus | core_d_s | in | 32 | OBI | clk_sys | BLK-app-core.data_m | Application-core data port |
| BLK-sys-bus | npu_s | in | 32 | OBI | clk_sys | BLK-npu.act_m | NPU master |
| BLK-sys-bus | afe_s | in | 32 | OBI | clk_sys | BLK-afe.dma_m | Front-end DMA master |
| BLK-sys-bus | dbg_s | in | 32 | OBI | clk_sys | BLK-debug.dbg_m | Debug system-bus access |
| BLK-sys-bus | radio_s | in | 32 | OBI | clk_sys | BLK-radio.dma_m | Radio packet DMA |
| BLK-sys-bus | sec_s | in | 32 | OBI | clk_sys | BLK-sec-core.pay_m | Secure-core payload master, application SRAM only |
| BLK-sys-bus | sram_m | out | 32 | OBI | clk_sys | BLK-sram.sys_s | SRAM target |
| BLK-sys-bus | nvm_m | out | 32 | OBI | clk_sys | BLK-nvm.sys_s | NVM target |
| BLK-sys-bus | mbx_m | out | 32 | OBI | clk_sys | BLK-sec-core.mbx_s | Mailbox target |
| BLK-sys-bus | npu_m | out | 32 | OBI | clk_sys | BLK-npu.cfg_s | NPU register target |
| BLK-sys-bus | afe_m | out | 32 | OBI | clk_sys | BLK-afe.cfg_s | Front-end register target |
| BLK-sys-bus | radio_m | out | 32 | OBI | clk_sys | BLK-radio.bus_s | Radio register and packet-buffer target |
| BLK-sys-bus | irqc_m | out | 32 | OBI | clk_sys | BLK-app-core.cfg_s | Interrupt-controller target |
| BLK-sys-bus | periph_m | out | 32 | APB | clk_sys | BLK-periph.apb_s | Peripheral APB segment |
| BLK-sys-bus | aon_m | out | 32 | APB | clk_sys | BLK-aon.cfg_s | Always-on APB segment |
| BLK-sys-bus | dma_req_i | in | 11 | wire | clk_sys | BLK-periph.dma_req_o | DMA requests |
| BLK-sys-bus | dma_irq_o | out | 1 | wire | clk_sys | BLK-app-core.irq_i | DMA done |
| BLK-periph | apb_s | in | 32 | APB | clk_sys | BLK-sys-bus.periph_m | Peripheral registers |
| BLK-periph | pin_o | out | 24 | wire | clk_sys | BLK-io.pin_out_i | GPIO and serial output levels after the function select |
| BLK-periph | pin_oe_o | out | 24 | wire | clk_sys | BLK-io.pin_oe_i | Output enables |
| BLK-periph | pad_ctl_o | out | 72 | wire | clk_sys | BLK-io.pad_ctl_i | Pull-up, pull-down and input enable per pin |
| BLK-periph | pin_i | in | 24 | wire | async | BLK-io.pin_in_o | Pin levels, synchronised in BLK-periph |
| BLK-periph | adc_i | in | 8 | analog | async | BLK-io.adc_ana_o | ADC channel inputs |
| BLK-periph | dma_req_o | out | 11 | wire | clk_sys | BLK-sys-bus.dma_req_i | UART, SPI, I2C and ADC DMA requests |
| BLK-periph | irq_o | out | 10 | wire | clk_sys | BLK-app-core.irq_i | UART, SPI, I2C, GPIO, timer and ADC interrupts |
| BLK-radio | bus_s | in | 32 | OBI | clk_sys | BLK-sys-bus.radio_m | Register and packet-buffer access |
| BLK-radio | dma_m | out | 32 | OBI | clk_sys | BLK-sys-bus.radio_s | Packet DMA master |
| BLK-radio | irq_o | out | 1 | wire | clk_xo32m | BLK-app-core.irq_i | Radio event interrupt |
| BLK-radio | rf_io | inout | 1 | analog | async | BLK-io.rf_io | Antenna |
| BLK-aon | cfg_s | in | 32 | APB | clk_sys | BLK-sys-bus.aon_m | Power, wake, RTC, watchdog and oscillator registers |
| BLK-aon | sec_s | in | 32 | APB | clk_sec | BLK-sec-core.aon_m | Secure always-on registers |
| BLK-aon | boot_ok_i | in | 1 | wire | clk_sec | BLK-sec-core.boot_ok_o | Sets the sticky secure-boot-done flag |
| BLK-aon | sec_alert_o | out | 1 | wire | clk_sec | BLK-sec-core.alert_i | Security event to the secure core |
| BLK-aon | npu_wake_i | in | 1 | wire | clk_sys | BLK-npu.kws_wake_o | Keyword wake |
| BLK-aon | gpio_wake_i | in | 24 | wire | async | BLK-io.pin_in_o | GPIO wake levels; GPIO 0 is also the wake pin from Off |
| BLK-aon | cmp_i | in | 1 | analog | async | BLK-io.cmp_ana_o | Analog comparator input |
| BLK-aon | rst_pin_i | in | 1 | wire | async | BLK-io.rst_pin_o | Reset pin |
| BLK-aon | irq_o | out | 1 | wire | clk_sys | BLK-app-core.irq_i | RTC, watchdog warning, wake and glitch interrupt |
| BLK-aon | ret_o | out | 2 | wire | clk_sys | BLK-sram.ret_i | SRAM retention and light sleep |
| BLK-aon | io_ret_o | out | 1 | wire | clk_sys | BLK-io.io_ret_i | Holds the GPIO pads while PD_SYS is off |
| BLK-aon | pwr_ctl_o | out | 12 | wire | clk_sys | external | Switch enable and isolation enable of the six switchable domains, to the cells the UPF inserts |
| BLK-aon | xtal_io | inout | 4 | analog | async | BLK-io.xtal_io | 32 MHz and 32.768 kHz crystal pins |
| BLK-aon | dcdc_io | inout | 2 | analog | async | BLK-io.dcdc_io | Buck converter switch node and feedback |
| BLK-debug | cjtag_io | inout | 2 | cJTAG | clk_tck | BLK-io.cjtag_io | Two-wire debug |
| BLK-debug | dbg_m | out | 32 | OBI | clk_sys | BLK-sys-bus.dbg_s | System-bus access for the debugger |
| BLK-debug | halt_o | out | 1 | wire | clk_sys | BLK-app-core.dbg_req_i | Halt request |
| BLK-debug | dbg_en_i | in | 1 | wire | clk_sec | BLK-otp-lc.dbg_en_o | Debug enable from the lifecycle controller |
| BLK-io | pad_io | inout | 38 | pin | async | external | Package pins (QFN40, 38 used) |
| BLK-io | pin_in_o | out | 24 | wire | async | BLK-periph.pin_i, BLK-aon.gpio_wake_i | GPIO pin levels |
| BLK-io | pin_out_i | in | 24 | wire | clk_sys | BLK-periph.pin_o | GPIO output levels |
| BLK-io | pin_oe_i | in | 24 | wire | clk_sys | BLK-periph.pin_oe_o | GPIO output enables |
| BLK-io | pad_ctl_i | in | 72 | wire | clk_sys | BLK-periph.pad_ctl_o | Pad controls |
| BLK-io | io_ret_i | in | 1 | wire | clk_sys | BLK-aon.io_ret_o | IO retention |
| BLK-io | pdm_clk_i | in | 1 | wire | clk_pdm | BLK-afe.pdm_clk_o | PDM clock to GPIO 22 |
| BLK-io | pdm_sel_i | in | 1 | wire | clk_sys | BLK-afe.pdm_sel_o | PDM override of GPIO 22 and 23 |
| BLK-io | pdm_dat_o | out | 1 | wire | clk_pdm | BLK-afe.pdm_dat_i | PDM data from GPIO 23 |
| BLK-io | rst_pin_o | out | 1 | wire | async | BLK-aon.rst_pin_i | Reset pin level |
| BLK-io | cjtag_io | inout | 2 | cJTAG | async | BLK-debug.cjtag_io | Debug pins |
| BLK-io | rf_io | inout | 1 | analog | async | BLK-radio.rf_io | RF pin |
| BLK-io | xtal_io | inout | 4 | analog | async | BLK-aon.xtal_io | Crystal pins |
| BLK-io | dcdc_io | inout | 2 | analog | async | BLK-aon.dcdc_io | DC-DC pins |
| BLK-io | adc_ana_o | out | 8 | analog | async | BLK-periph.adc_i | GPIO 8 to 15 as ADC inputs |
| BLK-io | cmp_ana_o | out | 1 | analog | async | BLK-aon.cmp_i | GPIO 1 as comparator input |
| BLK-pilot-mac | data_i | in | 8 | valid/ready | clk_pilot | BLK-pilot-hostif.mac_o | Weight and activation bytes |
| BLK-pilot-mac | res_o | out | 8 | valid/ready | clk_pilot | BLK-pilot-hostif.mac_i | Requantised results |
| BLK-pilot-mac | acc_o | out | 32 | wire | clk_pilot | BLK-pilot-hostif.acc_i | Accumulator read-out in test mode |
| BLK-pilot-aes | data_i | in | 8 | valid/ready | clk_pilot | BLK-pilot-hostif.aes_o | Key and plaintext bytes |
| BLK-pilot-aes | data_o | out | 8 | valid/ready | clk_pilot | BLK-pilot-hostif.aes_i | Ciphertext and state bytes |
| BLK-pilot-hostif | mac_o | out | 8 | valid/ready | clk_pilot | BLK-pilot-mac.data_i | Bytes to the MAC slice |
| BLK-pilot-hostif | mac_i | in | 8 | valid/ready | clk_pilot | BLK-pilot-mac.res_o | Results from the MAC slice |
| BLK-pilot-hostif | acc_i | in | 32 | wire | clk_pilot | BLK-pilot-mac.acc_o | Accumulators for the test multiplexer |
| BLK-pilot-hostif | aes_o | out | 8 | valid/ready | clk_pilot | BLK-pilot-aes.data_i | Bytes to the AES core |
| BLK-pilot-hostif | aes_i | in | 8 | valid/ready | clk_pilot | BLK-pilot-aes.data_o | Bytes from the AES core |
| BLK-pilot-hostif | ui_in | in | 8 | pin | clk_pilot | external | Tiny Tapeout input pins |
| BLK-pilot-hostif | uo_out | out | 8 | pin | clk_pilot | external | Tiny Tapeout output pins |
| BLK-pilot-hostif | uio | inout | 8 | pin | clk_pilot | external | Tiny Tapeout bidirectional pins |
| BLK-pilot-hostif | rst_n | in | 1 | wire | async | external | Demo-board reset |

Ports are frozen at G4: a change after G4 needs an ECO the user approves.

## 4. Interfaces between blocks

- **OBI** (the PULP bus of the Croc reference [S1]): request and grant, then response valid; one outstanding transaction per master in this version; no combinational path from a response to a new request [A1]. A bus port is listed once, by the direction of its requests. **APB** for the two register segments. **valid/ready**: a word moves on a clock edge where both are high; data is stable while valid is high and ready low; the NVM weight port takes one address and returns one 32-bit word per clk_nvm cycle at full rate (REQ-MEM-003).
- **Crossbar.** Masters: the two application-core ports, the NPU, the front-end DMA, the debugger, the radio DMA and the secure core's payload port (the DMA engine is inside BLK-sys-bus). Targets: SRAM, NVM, mailbox, NPU, front end, radio, interrupt controller and the two APB segments. The filter answers an access to the secure range from any master with a bus error and records it (`FILTER_ERR`, REQ-SEC-003); the payload port reaches the application SRAM and nothing else.
- **Interrupts.** irq_i of BLK-app-core concatenates its 17 sources in Peer order: bit 0 NPU, 1 front end, 2 mailbox, 3 radio, 4 always-on, 5 to 14 the peripherals (UART 0 and 1, SPI 0 and 1, I2C 0 and 1, GPIO, timer 0 and 1, ADC), 15 DMA, 16 NVM.
- **Keys.** Key slot 0 is the AES key register the secure core writes (`AES_KEY0` to `AES_KEY7`), loaded from its key cache in the private SRAM; slots 1 to 3 are OTP keys (device key, key-wrapping key, storage key) that BLK-otp-lc drives on key_o when the engine selects them and the lifecycle state allows it; other slots are refused (`AES_STATUS.ERR`). No OTP key is readable on a bus (ADR-0006).
- **Listening loop** (ADR-0010). BLK-afe produces a 10-feature frame every 20 ms; every HOP_FRAMES = 5 frames its DMA copies the 49-frame window (490 bytes, 123 bus writes, about 2 µs at 64 MHz [A2]) to FEAT_DST and pulses feat_rdy; the listen sequencer runs the WL-01 chain in 2.893 ms (RUN-d7dfb43097), NPU.DETECT updates the vote and, on a keyword, raises kws_wake_o; BLK-aon's sequencer powers PD_CORE up within the 50 µs listening exit [S2]. No core and no bus transaction of a core takes part. The chain, its parameters and DET_HISTORY live in the retained bank and the NPU registers; the weights in NVM.
- **Secure warm restore** (ADR-0012). MBX.SUSPEND makes the secure core wrap its session keys into the retained bank through pay_m and record the blob address and counter in `SEC_BLOB` and `SEC_CNT` over aon_m. On power-up the boot ROM reads `SEC_WARM`, unwraps the blob and resumes; the application core does not wait (boot_ok stays set in BLK-aon from the cold boot).
- **NVM regions.** The application domain programs only the staging region the secure core sets (`STAGE_CFG`) through sys_s; the secure core reaches every region through prog_s and verifies a staged image (MBX.VERIFY) before it copies it into the boot region (REQ-SW-003, REQ-SEC-001).
- **Crossings.** Ports on a clock their block's sub-blocks do not run on (sec_s and key_i of BLK-crypto, sys_s and prog_s of BLK-nvm, dbg_en_i) and connected ports on different clocks (the crypto, NVM and radio interrupts, key_sel_o) pass through the synchronizers of `clock-reset.md`; asynchronous pin inputs are synchronised in the receiving block (`clock-reset.md`, section 4).
- **Security boundary.** Nothing in the application domain reaches crypto_m, otp_m, nvm_m, aon_m, key_o or the secure SRAM; the only ways in are mbx_s and the NVM staging region, which the secure core verifies before use (ADR-0006, REQ-SEC-003).

## 5. Timing and area notes

- clk_sys at 64 MHz gives 15.6 ns per cycle [A3]; the MAC lane's 8 x 8 multiply and 32-bit accumulate fit one cycle at 40 nm with margin, so `mac` is a single stage with a registered requantisation stage after it; `rq`'s 32 x 31-bit high multiply is two pipeline stages.
- The masked AES's domain-oriented S-box has a latency of 5 cycles and an AES-128 block takes 56 cycles [S2], so its critical path is one S-box share stage at 64 MHz (RISK-022).
- The front end at 4 MHz (250 ns per cycle [A3]) runs one FFT butterfly every 4 cycles: 2,304 butterflies take 9,216 cycles, 2.3 ms of each 20 ms frame [A4].
- The pilot at 25 MHz gives 40 ns per cycle [A3] on Sky130; one MAC lane per cycle step is within the shuttle's timing (REQ-CLK-003).
- Areas are in `block-budget.md`, not here.

## Sign-off

| Role | Scope | Date | Note |
| --- | --- | --- | --- |
| rtl-designer | micro-architecture, ports | 2026-12-17 | Every block has sub-blocks; every port names its counterpart with matching direction and width; signed by the role agent in the example's rework, to be confirmed by the product owner at G4 |
| chief-architect | micro-architecture, ports | 2026-12-17 | Reviewed against the architecture spec, the Listening partition (ADR-0010) and the secure warm restore (ADR-0012); signed by the role agent, to be confirmed by the product owner at G4 |
| compiler-engineer | ports | 2026-12-17 | Firmware-facing ports reviewed: interrupt map, mailbox, NVM staging window, front-end and listen paths |

## Sources

- [S1] PULP platform, Croc README, https://raw.githubusercontent.com/pulp-platform/croc/main/README.md, source pack `croc-readme` (OBI interconnect), accessed 2026-12-16.
- [S2] lowRISC, OpenTitan AES theory of operation, https://raw.githubusercontent.com/lowRISC/opentitan/master/hw/ip/aes/doc/theory_of_operation.md, source pack `opentitan-aes` ("The DOM S-Box has a latency of 5 clock cycles"; 56 cycles per masked AES-128 block), accessed 2026-12-16. Also project file `docs/product-research/requirements/ppa-budget.md` (SECUREIOTMCU-PR-PPA-BUDGET): listening exit latency 50 µs.

## Assumptions

- [A1] One outstanding OBI transaction per master suffices for the modelled bandwidths (0.256 GB/s per port at 64 MHz, `architecture-spec.md`); a later version can add outstanding transactions without changing the ports' widths.
- [A2] 490 bytes are 123 32-bit writes; at one write per 64 MHz cycle plus arbitration, about 2 µs.
- [A3] Cycle time = 1 ÷ frequency: 1 ÷ 64 MHz = 15.6 ns; 1 ÷ 4 MHz = 250 ns; 1 ÷ 25 MHz = 40 ns.
- [A4] A radix-2 512-point FFT has 9 stages of 256 butterflies (2,304); one complex multiplier does a butterfly's four real multiplies in 4 cycles; 9,216 cycles at 4 MHz are 2.3 ms.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | rtl-designer | First micro-architecture: 45 sub-blocks and 55 ports over 16 blocks |
| 0.2 | 2026-12-17 | rtl-designer | Rework after the independent review: BLK-afe (PDM, decimation, FFT, MFCC, DMA) and the NPU's listen, pooling and detect sub-blocks for the core-free Listening loop (ADR-0010); timers, watchdog, GHASH, OTP programming, key sideload, the secure always-on registers and the power sequencer as sub-blocks; Peer column with true counterparts (radio DMA master, seven crossbar master ports and nine target ports, interrupt concatenation, wake inputs to BLK-aon, NVM weight-port request, pin paths through BLK-io); ret_i moved to clk_sys; key slots, NVM staging region and warm restore described; Sign-off table |
