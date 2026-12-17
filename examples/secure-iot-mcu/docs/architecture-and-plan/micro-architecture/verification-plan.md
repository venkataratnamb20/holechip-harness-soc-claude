# SIM-1 verification plan

| Document | Version | Status | Date | Owner |
| --- | --- | --- | --- | --- |
| SECUREIOTMCU-AP-VERIFICATION-PLAN | 0.3 | Draft | 2026-12-17 | dv-engineer |

## 1. Strategy

- **Reference.** The golden model (`golden-model.md`, golden run RUN-ac1cffa268, 24 functions, template version 4 with production-size vectors) is the reference for every datapath: block benches replay `model/vectors/*.jsonl` and compare bit-exact; the NIST, CAVS and RFC 6979 known-answer vectors anchor the crypto benches.
- **Block benches.** cocotb on Verilator or Icarus per block, comparing with the golden functions; register benches generated from `rtl/regs/*.rdl` check every access policy.
- **Formal.** SymbiYosys properties for the security boundary (mailbox, key slots, lifecycle debug lock) and for every crossing of `clock-reset.md`.
- **Power-aware simulation** of `constraints/upf/top.upf` for every transition of `power-intent.md`, and the end-to-end Listening loop with PD_CORE off (VP-058).
- **FPGA prototype** for the full SoC with the radio vendor's FPGA model: firmware, Zephyr, secure boot, accuracy runs and side-channel traces.
- **Analysis** for the production currents and energies (gate-level power analysis with recorded activity at S11, scaled to the production node), and for the `Must` requirements the SRS verifies by Analysis: die area (VP-055), firmware footprint (VP-056), the TRNG's entropy (VP-015) and unit cost (VP-057). The production die is not built in this program, so its silicon tests belong to the deferred commercial track.
- **Silicon** for the pilot at S14 on the TTSKY27a demo board.

## 2. Plan

| ID | Feature | Block | Req | Method | Coverage goal | Stage |
| --- | --- | --- | --- | --- | --- | --- |
| VP-001 | MAC, convolutions, pointwise layer, pooling and requantisation against the golden vectors | BLK-npu | REQ-NUM-001, REQ-PERF-003 | simulation | 100% of gemm_i8, conv2d_i8, depthwise_conv_i8, pointwise_layer_i8, avgpool_i8 and requantize vectors bit-exact, including the production-size vectors (K = 640 dense, 64 x 64 pointwise over 125 positions, 25 x 5 x 64 depthwise) [S2] | S7 |
| VP-002 | WL-01 inference latency at 64 MHz | BLK-npu | REQ-PERF-001 | simulation | Cycle count of a full WL-01 inference <= 640,000 cycles (10 ms at 64 MHz) | S7 |
| VP-003 | WL-04 latency with weights streamed from the NVM model | BLK-npu | REQ-PERF-002, REQ-MEM-003 | simulation | WL-04 <= 5 ms and the weight port sustains >= 128 MB/s | S7 |
| VP-004 | WL-01 energy per inference | BLK-npu | REQ-PWR-001 | analysis | <= 60 µJ per inference from gate-level activity | S11 |
| VP-005 | WL-04 energy per inference | BLK-npu | REQ-PWR-002 | analysis | <= 45 µJ per inference from gate-level activity | S11 |
| VP-006 | Always-on listening current at 10 inferences per second | BLK-npu | REQ-PWR-003 | analysis | <= 300 µA average over 60 s | S11 |
| VP-007 | Keyword-spotting accuracy of the INT8 model on the prototype | BLK-npu | REQ-NUM-002 | fpga | >= 90% top-1 on the Speech Commands test set | S7 |
| VP-008 | Anomaly-detection quality of the INT8 model on the prototype | BLK-npu | REQ-NUM-003 | fpga | AUC >= 0.85 on ToyADMOS toy car | S7 |
| VP-009 | NPU registers, descriptor ring and version check | BLK-npu | REQ-PERF-001 | simulation | 100% of register access policies; an unknown descriptor version sets VERSION_ERR in 100% of trials | S7 |
| VP-010 | AES-128/256 in ECB, CBC, CTR and GCM (with GHASH), and CCM through the mailbox, against golden and NIST vectors | BLK-crypto | REQ-SEC-004 | simulation | 100% of aes_encrypt, aes_decrypt, cbc_encrypt, cbc_decrypt, ctr_crypt, gcm_encrypt, gcm_decrypt, ccm_encrypt and ccm_decrypt vectors and the SP 800-38A, 38C and 38D known-answer vectors of every mode and key size; a tampered GCM or CCM tag rejected in 100% of trials | S7 |
| VP-011 | First-order leakage of the masked AES | BLK-crypto | REQ-SEC-011 | fpga | max abs(t) < 4.5 over 1,000,000 fixed-versus-random traces | S7 |
| VP-012 | AES-128-CCM throughput on 251-byte packets | BLK-crypto | REQ-PERF-005 | simulation | >= 7,969 packets per second (16 Mbit/s) through MBX.CCM | S7 |
| VP-013 | SHA-256 and HMAC against the golden vectors | BLK-crypto | REQ-SEC-005 | simulation | 100% of sha256 and hmac_sha256 vectors and the NIST known-answer vectors | S7 |
| VP-014 | P-256 ECDH, ECDSA verify and ECDSA sign programs on the big-number engine | BLK-crypto | REQ-SEC-006, REQ-PERF-006 | simulation | 100% of ecdh_p256, ecdsa_verify_p256 and ecdsa_sign_p256 vectors, the CAVS ECC CDH P-256 known-answer test and the RFC 6979 A.2.5 P-256 signature known-answer tests; scalar multiplication <= 1,152,000 cycles at 64 MHz | S7 |
| VP-015 | TRNG entropy and health tests | BLK-crypto | REQ-SEC-007 | analysis | Entropy assessment report in the style of SP 800-90B; 100% of trng_health vectors bit-exact; 100% of injected health failures raise TRNG_ALERT | S7 |
| VP-016 | Secure-bus, key-select and interrupt crossings of the crypto clock | BLK-crypto | REQ-SEC-004 | formal | pass: 100% of ratio-interface properties proven | S7 |
| VP-017 | Secure-boot flow in the boot ROM | BLK-sec-core | REQ-SEC-001, REQ-PERF-004 | simulation | Unsigned and tampered images refused in 100% of 1,000 trials; reset to verified image <= 50 ms | S7 |
| VP-018 | Secure update over the radios on the prototype | BLK-sec-core | REQ-SW-003 | fpga | pass: signed update over Bluetooth LE and over Thread demonstrated | S7 |
| VP-019 | Isolation of the secure domain | BLK-sec-core | REQ-SEC-003 | formal | pass: no application-domain master can reach secure SRAM, key registers or key slots (property proven) | S7 |
| VP-020 | Mailbox crossings | BLK-sec-core | REQ-SEC-003 | formal | pass: 100% of handshake data-stability properties proven in both directions | S7 |
| VP-021 | Anti-rollback counter | BLK-otp-lc | REQ-SEC-002 | simulation | Rolled-back images refused in 100% of trials; counter monotonic over all 64 steps | S7 |
| VP-022 | Lifecycle debug lock | BLK-otp-lc | REQ-SEC-008 | formal | pass: debug closed in every locked state and open only with a valid token (property proven) | S7 |
| VP-023 | Debug over two-wire cJTAG | BLK-debug | REQ-DBG-001, REQ-SEC-008 | fpga | Halt, step and NVM programming over 2 wires; access refused when locked in 100% of trials | S7 |
| VP-024 | Debug crossings | BLK-debug | REQ-DBG-001 | formal | pass: 100% of handshake and 2-flop properties proven | S7 |
| VP-025 | NVM read ports, program and erase, staging-region protection | BLK-nvm | REQ-MEM-001, REQ-MEM-003, REQ-SW-003 | simulation | Weight port sustains >= 128 MB/s while the system port is loaded; 100% of read, program and erase commands checked; an application-domain program outside the staging region refused (PROT_ERR) in 100% of trials | S7 |
| VP-026 | Retention of the 16 KB bank | BLK-sram | REQ-MEM-004 | simulation | 16 KB retained across 1,000 sleep cycles in power-aware simulation | S7 |
| VP-027 | Power-state transitions | BLK-aon | REQ-PWR-004, REQ-PWR-010 | simulation | 100% of the transitions of power-intent.md with correct isolation, reset and restore order in power-aware simulation | S7 |
| VP-028 | Sleep and off currents | BLK-aon | REQ-PWR-004, REQ-PWR-010 | analysis | Sleep <= 1.0 µA and off <= 0.2 µA from leakage analysis at 25 °C | S11 |
| VP-029 | Supply range | BLK-aon | REQ-PWR-012 | analysis | Timing and power closed at 1.7 V and 3.6 V supply corners | S11 |
| VP-030 | Low-frequency clock sources, FLL trim and watchdog | BLK-aon | REQ-CLK-002 | simulation | RTC runs from the crystal and from the RC oscillator; both selections pass; the FLL locks clk_sys within 1 % of 64 MHz on both references; the watchdog warns, then resets, and pauses in Listening and Sleep in 100% of trials | S7 |
| VP-031 | Glitch detectors | BLK-aon | REQ-SEC-009 | simulation | Injected supply and clock glitches cause a reset in 100% of trials | S7 |
| VP-032 | Always-on crossings | BLK-aon | REQ-PWR-004 | formal | pass: 100% of handshake and 2-flop properties proven | S7 |
| VP-033 | Industrial duty-cycle current | BLK-aon | REQ-PWR-008 | analysis | <= 30 µA average over the WL-12 duty cycle | S11 |
| VP-034 | Radio integration with the vendor model | BLK-radio | REQ-IF-001, REQ-CLK-001 | fpga | Bluetooth LE links on the 1M, 2M and Coded PHYs; synthesizer locks to the 32 MHz reference | S7 |
| VP-035 | Radio currents | BLK-radio | REQ-PWR-005, REQ-PWR-006, REQ-PWR-007 | analysis | RX <= 3.5 mA, TX <= 4.7 mA at 0 dBm, beacon <= 15 µA from the vendor's data and the duty cycle | S11 |
| VP-036 | Radio crossings | BLK-radio | REQ-IF-001 | formal | pass: 100% of asynchronous-FIFO ordering and pulse properties proven | S7 |
| VP-037 | Application-core ISA compliance, interrupt controller and machine timer | BLK-app-core | REQ-PERF-009 | simulation | 100% of the RISC-V architectural tests for RV32IMC_Zicsr pass; 100% of the 17 interrupt sources routed, prioritised and claimed; mtimecmp interrupt within 1 cycle of the compare | S7 |
| VP-038 | Peripherals | BLK-periph | REQ-IF-007, REQ-IF-008, REQ-IF-009 | simulation | Every SPI, I2C, UART, timer and ADC instance passes its directed test; GPIO edge and level interrupts and pad controls on all 24 pins; 100% of register access policies | S7 |
| VP-039 | System bus and DMA | BLK-sys-bus | REQ-IF-008, REQ-SEC-003 | simulation | 100% functional coverage of master-slave pairs and DMA modes; 100% of illegal secure-range accesses fault | S7 |
| VP-040 | Pad ring | BLK-io | REQ-PKG-001, REQ-REL-003 | inspection | The 38 used pins of the QFN40 match interfaces.md; every pad has an ESD cell in the layout | S11 |
| VP-041 | Pilot MAC slice against the golden vectors | BLK-pilot-mac | REQ-PERF-007 | simulation | 100% of pointwise_layer_i8 vectors bit-exact through the pin protocol | S7 |
| VP-042 | Pilot WL-15 on silicon | BLK-pilot-mac | REQ-PERF-007, REQ-PERF-011 | silicon | 100% of WL-15 outputs equal the golden model; layer time <= 10 ms at 25 MHz | S14 |
| VP-043 | Pilot AES against the golden vectors | BLK-pilot-aes | REQ-PERF-008 | simulation | 100% of the AES-128 aes_encrypt vectors | S7 |
| VP-044 | Pilot AES on silicon | BLK-pilot-aes | REQ-PERF-008 | silicon | 100% of the FIPS 197 known-answer vectors | S14 |
| VP-045 | Pilot test-mode read-out | BLK-pilot-hostif | REQ-DBG-002 | silicon | 100% of accumulator and AES state bytes readable in test mode | S14 |
| VP-046 | Pilot timing | BLK-pilot-hostif | REQ-CLK-003 | analysis | Static timing clean at 25 MHz, typical corner | S11 |
| VP-047 | Pilot gate-level simulation | BLK-pilot-hostif | REQ-PROC-001, REQ-IF-010 | simulation | Gate-level netlist passes 100% of the pilot vectors | S9 |
| VP-048 | Separate secure core with private SRAM and OTP | BLK-sec-core | REQ-PERF-010, REQ-MEM-005 | inspection | pass: separate RV32IMC core, bus master and private SRAM in the RTL configuration; >= 16 KB private SRAM and 4 Kbit OTP in the memory map with no application-domain mapping [S1] | S6 |
| VP-049 | Application SRAM size | BLK-sram | REQ-MEM-002 | inspection | pass: 131,072 bytes of application SRAM in the memory map [S1] | S6 |
| VP-050 | Pilot 32-byte flip-flop buffer | BLK-pilot-mac | REQ-MEM-006 | inspection | pass: 32 bytes in the synthesised netlist [S1] | S9 |
| VP-051 | Pilot footprint in the 2x2 Tiny Tapeout outline | BLK-pilot-hostif | REQ-AREA-001 | inspection | post-layout cell area <= 43,286 µm² and GDS inside the 2x2 outline [S1] | S11 |
| VP-052 | Pilot on the TTSKY27a package and demo board | BLK-pilot-hostif | REQ-PKG-002 | inspection | pass: the pilot runs on the TTSKY27a demo board [S1] | S14 |
| VP-053 | Production process decision | BLK-nvm | REQ-PROC-002 | inspection | pass: 40 nm ultra-low-power node with RF devices and embedded NVM recorded in ADR-0008, accepted at G3 with foundry quotes [S1] | S6 |
| VP-054 | Security-firmware support period | BLK-sec-core | REQ-SW-004 | inspection | pass: support period >= 8 years in the product longevity statement [S1] | S14 |
| VP-055 | Production die area from the floorplan | BLK-io | REQ-AREA-002 | analysis | Die outline <= 5.0 mm² from the floorplan of the production blocks (estimate 4.82 mm² in pd-plan.md) [S3] | S11 |
| VP-056 | Firmware footprint of each SKU's reference image | BLK-nvm | REQ-MEM-007 | analysis | NVM used <= 921,600 bytes and SRAM used <= 117,965 bytes in the linker maps of the WL-13 and WL-14 reference images [S1] | S7 |
| VP-057 | Unit cost | BLK-io | REQ-PROC-003 | analysis | Unit-cost model with the floorplanned die area, the QFN40 package and test <= USD 1.05 at 1 million units a year [S1] | S11 |
| VP-058 | End-to-end Listening loop with the application core off | BLK-afe | REQ-PWR-003, REQ-NUM-002, REQ-IF-006 | simulation | In power-aware simulation of a 60 s PDM stimulus with PD_CORE off: 100% of feature windows bit-exact with npu_golden.afe, a listen chain on 100% of feat_rdy pulses, every keyword of the stimulus raises the wake and the core runs within 50 µs, no core instruction retired between wakes | S7 |
| VP-059 | Secure-domain suspend and warm restore | BLK-sec-core | REQ-SEC-003, REQ-PWR-004 | simulation | Session keys restored within 200 µs of PD_SEC power-up; a corrupted or replayed blob falls back to a cold boot in 100% of 1,000 trials; no key bit observable outside PD_SEC except inside the wrapped blob (with VP-019) | S7 |
| VP-060 | Audio front end against the golden vectors | BLK-afe | REQ-IF-006, REQ-NUM-002 | simulation | 100% of pdm_decimate and mfcc_frame vectors bit-exact; 16 kHz PCM from a PDM stimulus; 100% of register access policies | S7 |
| VP-061 | Listen sequencer and keyword decision | BLK-npu | REQ-PWR-003, REQ-NUM-002 | simulation | 100% of kws_detect vectors bit-exact; the chain at LISTEN_BASE runs to NPU.END on 100% of feat_rdy pulses; kws_wake only when the M-of-N vote passes | S7 |
| VP-062 | Weight-port and system-port crossings of the NVM | BLK-nvm | REQ-MEM-003 | formal | pass: 100% of ratio-interface properties of the clk_sys, clk_sec and clk_nvm crossings proven | S7 |
| VP-063 | Front-end crossings | BLK-afe | REQ-IF-006 | formal | pass: 100% of ratio-interface properties of the clk_pdm, clk_afe and clk_sys crossings proven | S7 |
| VP-064 | OTP provisioning and key sideload | BLK-otp-lc | REQ-MEM-005, REQ-SEC-001 | formal | pass: OTP.PROGRAM accepted only in the manufacturing and provisioning lifecycle states; no OTP key slot readable on any bus (properties proven) | S7 |

## 3. Coverage and sign-off

- S7 closes at 100% code coverage and 100% functional coverage of this table with justified waivers [A2]; every VP row maps to a cover group or a proven property.
- Every testable `Must` requirement of the SRS has at least one row; `npu-trace allocation` shows the REQ → VP chain.
- The analysis rows at S11 rest on gate-level activity at the pilot node scaled to the production node until production silicon exists (RISK-001, RISK-017).

## Sources

- [S1] Project file `docs/product-research/requirements/srs.md` (SECUREIOTMCU-PR-SRS): acceptance criteria and verification methods of every requirement.
- [S2] Project file `model/vectors/manifest.toml` and golden run RUN-ac1cffa268: the 24 golden functions, their vectors and the production-size cases.
- [S3] Project file `docs/architecture-and-plan/micro-architecture/pd-plan.md` (SECUREIOTMCU-AP-PD-PLAN): production die estimate.

## Assumptions

- [A1] Cycle budgets in the goals are the SRS targets times the clock: 10 ms × 64 MHz = 640,000 cycles; 20 ms × 64 MHz = 1,280,000 cycles less the G3 margin of 10 % = 1,152,000 cycles.
- [A2] The S7 exit bar set by the DV engineer: full code and functional coverage with justified waivers.

## Revision history

| Version | Date | Author | Change |
| --- | --- | --- | --- |
| 0.1 | 2026-12-16 | dv-engineer | First verification plan: 47 items over 16 blocks, golden vectors as the reference |
| 0.2 | 2026-12-16 | dv-engineer | VP rows for Inspection-verified Must requirements |
| 0.3 | 2026-12-17 | dv-engineer | Rework after the independent review: golden run RUN-ac1cffa268 with every golden function (conv2d, pooling, keyword decision, front end, AES modes, CCM decrypt, ECDSA sign with RFC 6979 known answers, TRNG health); analysis rows for REQ-AREA-002 (VP-055), REQ-MEM-007 (VP-056) and REQ-PROC-003 (VP-057); end-to-end Listening loop with the core off (VP-058); secure warm restore (VP-059); front end, listen sequencer, crossings and OTP provisioning (VP-060 to VP-064); watchdog, FLL, timers, interrupt controller and NVM staging protection added to existing rows; PDM moved from the peripherals to the front end |
